from __future__ import annotations

import json
import re
import sqlite3
import uuid
from pathlib import Path

from engram_core.models import (
    Echo,
    EchoStatus,
    Engram,
    EngramCreate,
    EngramLineageResponse,
    EngramStatus,
    Trace,
    TraceCreate,
    utc_now_iso,
)

SCHEMA_PATH = Path(__file__).with_name("schema.sql")
CJK_RE = re.compile(r"[\u4e00-\u9fff]{2,}")
WORD_RE = re.compile(r"[A-Za-z0-9_+#.-]{2,}")


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def extract_query_terms(text: str) -> list[str]:
    """Extract English tokens and overlapping CJK bigrams for resilient bilingual matching."""
    terms: list[str] = [w.lower() for w in WORD_RE.findall(text)]
    for chunk in CJK_RE.findall(text):
        if len(chunk) <= 3:
            terms.append(chunk)
        else:
            for i in range(len(chunk) - 1):
                terms.append(chunk[i : i + 2])
    # Deduplicate while preserving order
    return list(dict.fromkeys(terms))


class EngramDB:
    """Single-file SQLite storage engine with WAL mode, FTS5, and temporal versioning."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def init_schema(self) -> None:
        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        with self._connect() as conn:
            conn.executescript(schema_sql)

    # ---- Trace Operations ----

    def insert_trace(self, payload: TraceCreate) -> Trace:
        now = utc_now_iso()
        captured_at = payload.captured_at or now
        clean_text = (payload.clean_text or payload.raw_text).strip()
        trace = Trace(
            id=_new_id("trc"),
            raw_text=payload.raw_text.strip(),
            clean_text=clean_text,
            source=payload.source,
            edge_tags=payload.edge_tags,
            worth_extracting=payload.worth_extracting,
            captured_at=captured_at,
            created_at=now,
        )
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO traces (
                    id, raw_text, clean_text, source, edge_tags_json,
                    worth_extracting, captured_at, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    trace.id,
                    trace.raw_text,
                    trace.clean_text,
                    trace.source,
                    json.dumps(trace.edge_tags, ensure_ascii=False),
                    int(trace.worth_extracting),
                    trace.captured_at,
                    trace.created_at,
                ),
            )
        return trace

    def get_trace(self, trace_id: str) -> Trace | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM traces WHERE id = ?", (trace_id,)).fetchone()
        return self._row_to_trace(row) if row else None

    def get_traces_by_ids(self, trace_ids: list[str]) -> list[Trace]:
        if not trace_ids:
            return []
        placeholders = ",".join("?" for _ in trace_ids)
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM traces WHERE id IN ({placeholders}) ORDER BY captured_at ASC",
                trace_ids,
            ).fetchall()
        return [self._row_to_trace(r) for r in rows]

    def list_traces(self, limit: int = 50) -> list[Trace]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM traces ORDER BY captured_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [self._row_to_trace(r) for r in rows]

    # ---- Engram & Temporal Versioning Operations ----

    def add_engram(
        self,
        payload: EngramCreate,
        evolved_from: str | None = None,
    ) -> Engram:
        now = utc_now_iso()
        engram = Engram(
            id=_new_id("eng"),
            kind=payload.kind,
            topic=payload.topic.strip(),
            statement=payload.statement.strip(),
            status="active",
            superseded_by=None,
            evolved_from=evolved_from,
            source_trace_ids=payload.source_trace_ids,
            confidence=payload.confidence,
            valid_from=payload.valid_from or now,
            valid_until=None,
            created_at=now,
        )
        with self._connect() as conn:
            self._insert_engram_row(conn, engram)
        return engram

    def supersede_engram(self, target_engram_id: str, new_payload: EngramCreate) -> Engram:
        """Atomically supersede an active engram and link the new version in a bidirectional chain."""
        now = utc_now_iso()
        valid_from = new_payload.valid_from or now
        with self._connect() as conn:
            old_row = conn.execute(
                "SELECT * FROM engrams WHERE id = ?",
                (target_engram_id,),
            ).fetchone()
            if old_row is None:
                raise ValueError(f"Target engram {target_engram_id} not found")

            new_engram = Engram(
                id=_new_id("eng"),
                kind=new_payload.kind,
                topic=new_payload.topic.strip() or old_row["topic"],
                statement=new_payload.statement.strip(),
                status="active",
                superseded_by=None,
                evolved_from=target_engram_id,
                source_trace_ids=new_payload.source_trace_ids,
                confidence=new_payload.confidence,
                valid_from=valid_from,
                valid_until=None,
                created_at=now,
            )
            self._insert_engram_row(conn, new_engram)
            conn.execute(
                """
                UPDATE engrams
                SET status = 'superseded',
                    superseded_by = ?,
                    valid_until = ?
                WHERE id = ?
                """,
                (new_engram.id, valid_from, target_engram_id),
            )
        return new_engram

    def get_engram(self, engram_id: str) -> Engram | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM engrams WHERE id = ?", (engram_id,)).fetchone()
        return self._row_to_engram(row) if row else None

    def list_engrams(
        self,
        status: EngramStatus | None = "active",
        topic: str | None = None,
        limit: int = 50,
    ) -> list[Engram]:
        clauses: list[str] = []
        params: list[object] = []
        if status is not None:
            clauses.append("status = ?")
            params.append(status)
        if topic:
            clauses.append("topic = ?")
            params.append(topic)
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM engrams {where_sql} ORDER BY valid_from DESC LIMIT ?",
                params,
            ).fetchall()
        return [self._row_to_engram(r) for r in rows]

    def get_engram_lineage(self, engram_id: str) -> EngramLineageResponse | None:
        focus = self.get_engram(engram_id)
        if focus is None:
            return None

        # Walk backward to the earliest ancestor
        ancestors: list[Engram] = []
        cursor_id = focus.evolved_from
        visited = {focus.id}
        while cursor_id and cursor_id not in visited:
            visited.add(cursor_id)
            prev = self.get_engram(cursor_id)
            if prev is None:
                break
            ancestors.append(prev)
            cursor_id = prev.evolved_from
        ancestors.reverse()

        # Walk forward to the latest descendant
        descendants: list[Engram] = []
        cursor_id = focus.superseded_by
        while cursor_id and cursor_id not in visited:
            visited.add(cursor_id)
            nxt = self.get_engram(cursor_id)
            if nxt is None:
                break
            descendants.append(nxt)
            cursor_id = nxt.superseded_by

        lineage = [*ancestors, focus, *descendants]
        trace_ids: list[str] = []
        for item in lineage:
            for tid in item.source_trace_ids:
                if tid not in trace_ids:
                    trace_ids.append(tid)

        return EngramLineageResponse(
            focus=focus,
            lineage=lineage,
            supporting_traces=self.get_traces_by_ids(trace_ids),
        )

    def search_engrams(
        self,
        query: str,
        include_superseded: bool = False,
        limit: int = 8,
    ) -> list[Engram]:
        """Hybrid lexical + CJK bigram search over engrams with temporal status filtering."""
        statuses = ("active", "superseded") if include_superseded else ("active",)
        placeholders = ",".join("?" for _ in statuses)
        with self._connect() as conn:
            candidates = [
                self._row_to_engram(r)
                for r in conn.execute(
                    f"SELECT * FROM engrams WHERE status IN ({placeholders}) ORDER BY valid_from DESC LIMIT 300",
                    statuses,
                ).fetchall()
            ]

        terms = extract_query_terms(query)
        if not terms:
            return candidates[:limit]

        scored: list[tuple[float, Engram]] = []
        for eng in candidates:
            haystack = f"{eng.topic} {eng.statement}".lower()
            hits = sum(1 for term in terms if term in haystack)
            topic_bonus = sum(0.5 for term in terms if term in eng.topic.lower())
            status_bonus = 0.25 if eng.status == "active" else 0.0
            score = hits + topic_bonus + status_bonus
            if hits > 0:
                scored.append((score, eng))

        scored.sort(key=lambda pair: (pair[0], pair[1].valid_from), reverse=True)
        if scored:
            return [eng for _, eng in scored[:limit]]
        return candidates[: min(limit, 3)]

    # ---- Echo Operations ----

    def insert_echo(
        self,
        trigger_trace_id: str,
        related_engram_ids: list[str],
        prompt_question: str,
    ) -> Echo:
        echo = Echo(
            id=_new_id("ech"),
            trigger_trace_id=trigger_trace_id,
            related_engram_ids=related_engram_ids,
            prompt_question=prompt_question.strip(),
            status="unread",
            created_at=utc_now_iso(),
        )
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO echoes (
                    id, trigger_trace_id, related_engram_ids_json,
                    prompt_question, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    echo.id,
                    echo.trigger_trace_id,
                    json.dumps(echo.related_engram_ids, ensure_ascii=False),
                    echo.prompt_question,
                    echo.status,
                    echo.created_at,
                ),
            )
        return echo

    def list_echoes(self, status: EchoStatus | None = "unread", limit: int = 20) -> list[Echo]:
        with self._connect() as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM echoes WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                    (status, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM echoes ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
        return [self._row_to_echo(r) for r in rows]

    def stats(self) -> dict[str, int]:
        with self._connect() as conn:
            trace_count = conn.execute("SELECT COUNT(*) FROM traces").fetchone()[0]
            active_engrams = conn.execute(
                "SELECT COUNT(*) FROM engrams WHERE status = 'active'"
            ).fetchone()[0]
            superseded_engrams = conn.execute(
                "SELECT COUNT(*) FROM engrams WHERE status = 'superseded'"
            ).fetchone()[0]
            unread_echoes = conn.execute(
                "SELECT COUNT(*) FROM echoes WHERE status = 'unread'"
            ).fetchone()[0]
        return {
            "trace_count": trace_count,
            "active_engram_count": active_engrams,
            "superseded_engram_count": superseded_engrams,
            "unread_echo_count": unread_echoes,
        }

    # ---- Helpers ----

    @staticmethod
    def _insert_engram_row(conn: sqlite3.Connection, engram: Engram) -> None:
        conn.execute(
            """
            INSERT INTO engrams (
                id, kind, topic, statement, status, superseded_by, evolved_from,
                source_trace_ids_json, confidence, valid_from, valid_until, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                engram.id,
                engram.kind,
                engram.topic,
                engram.statement,
                engram.status,
                engram.superseded_by,
                engram.evolved_from,
                json.dumps(engram.source_trace_ids, ensure_ascii=False),
                engram.confidence,
                engram.valid_from,
                engram.valid_until,
                engram.created_at,
            ),
        )

    @staticmethod
    def _row_to_trace(row: sqlite3.Row) -> Trace:
        return Trace(
            id=row["id"],
            raw_text=row["raw_text"],
            clean_text=row["clean_text"],
            source=row["source"],
            edge_tags=json.loads(row["edge_tags_json"]),
            worth_extracting=bool(row["worth_extracting"]),
            captured_at=row["captured_at"],
            created_at=row["created_at"],
        )

    @staticmethod
    def _row_to_engram(row: sqlite3.Row) -> Engram:
        return Engram(
            id=row["id"],
            kind=row["kind"],
            topic=row["topic"],
            statement=row["statement"],
            status=row["status"],
            superseded_by=row["superseded_by"],
            evolved_from=row["evolved_from"],
            source_trace_ids=json.loads(row["source_trace_ids_json"]),
            confidence=row["confidence"],
            valid_from=row["valid_from"],
            valid_until=row["valid_until"],
            created_at=row["created_at"],
        )

    @staticmethod
    def _row_to_echo(row: sqlite3.Row) -> Echo:
        return Echo(
            id=row["id"],
            trigger_trace_id=row["trigger_trace_id"],
            related_engram_ids=json.loads(row["related_engram_ids_json"]),
            prompt_question=row["prompt_question"],
            status=row["status"],
            created_at=row["created_at"],
        )
