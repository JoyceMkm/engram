from __future__ import annotations

import json
import tempfile
from pathlib import Path

from engram_core.agent.retriever import MemoryRetriever
from engram_core.models import EngramCreate, TraceCreate
from engram_core.storage import EngramDB

CASES_PATH = Path(__file__).with_name("sample_cases.jsonl")


def run_offline_retrieval_eval() -> None:
    cases = [
        json.loads(line)
        for line in CASES_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    total_queries = 0
    passed_queries = 0

    for case in cases:
        with tempfile.TemporaryDirectory() as tmpdir:
            db = EngramDB(Path(tmpdir) / "eval.db")
            retriever = MemoryRetriever(db)
            latest_by_topic: dict[str, str] = {}

            for step in case["timeline"]:
                trace = db.insert_trace(
                    TraceCreate(
                        raw_text=step["raw_text"],
                        source="eval",
                        captured_at=step["captured_at"],
                        auto_extract=False,
                    )
                )
                payload = EngramCreate(
                    kind="plan",
                    topic=step["topic"],
                    statement=step["statement"],
                    source_trace_ids=[trace.id],
                    valid_from=step["captured_at"],
                )
                if step["action"] == "SUPERSEDE" and step["topic"] in latest_by_topic:
                    eng = db.supersede_engram(latest_by_topic[step["topic"]], payload)
                else:
                    eng = db.add_engram(payload)
                latest_by_topic[step["topic"]] = eng.id

            for q in case["queries"]:
                total_queries += 1
                snap = retriever.recall(q["question"], top_k=5)
                combined_statements = " | ".join(e.statement for e in snap.recalled_engrams)

                temporal_ok = snap.temporal_intent_detected == q["expect_temporal"]
                include_ok = all(kw in combined_statements for kw in q["must_include"])
                exclude_ok = all(
                    kw not in combined_statements for kw in q.get("must_exclude_active", [])
                )

                raw_ok = True
                if "raw_trace_keywords" in q:
                    trace_ids = [
                        tid for e in snap.recalled_engrams for tid in e.source_trace_ids
                    ]
                    traces = db.get_traces_by_ids(trace_ids)
                    raw_blob = " ".join(t.raw_text for t in traces)
                    raw_ok = all(kw in raw_blob for kw in q["raw_trace_keywords"])

                ok = temporal_ok and include_ok and exclude_ok and raw_ok
                passed_queries += int(ok)
                status = "PASS" if ok else "FAIL"
                print(
                    f"[{status}] {case['case_id']} :: {q['question']} "
                    f"(recalled={len(snap.recalled_engrams)}, temporal={snap.temporal_intent_detected})"
                )

    print(f"\nOffline Temporal & Provenance Recall Score: {passed_queries}/{total_queries}")


if __name__ == "__main__":
    run_offline_retrieval_eval()
