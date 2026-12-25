from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from engram_core.api import create_app
from engram_core.config import Settings
from engram_core.models import EngramCreate, TraceCreate
from engram_core.storage import EngramDB


def test_temporal_supersede_and_lineage(tmp_path: Path) -> None:
    db = EngramDB(tmp_path / "test.db")

    t1 = db.insert_trace(
        TraceCreate(
            raw_text="先考虑用 Postgres 搭配 Milvus 作为服务端存储底座。",
            edge_tags=["存储选型"],
            captured_at="2026-11-01T10:00:00Z",
            auto_extract=False,
        )
    )
    v1 = db.add_engram(
        EngramCreate(
            kind="plan",
            topic="存储引擎演进",
            statement="计划采用 Postgres 搭配 Milvus 作为存储底座",
            source_trace_ids=[t1.id],
            valid_from=t1.captured_at,
        )
    )

    t2 = db.insert_trace(
        TraceCreate(
            raw_text="改主意了，个人工具不宜引入重型运维，改为单文件 SQLite 结合 FTS5 与 sqlite-vec。",
            edge_tags=["存储选型", "SQLite"],
            captured_at="2026-12-01T10:00:00Z",
            auto_extract=False,
        )
    )
    v2 = db.supersede_engram(
        v1.id,
        EngramCreate(
            kind="plan",
            topic="存储引擎演进",
            statement="改为单文件 SQLite 结合 FTS5 与 sqlite-vec 作为存储底座",
            source_trace_ids=[t2.id],
            valid_from=t2.captured_at,
        ),
    )

    # Current active recall must return ONLY v2, not the outdated v1
    active_hits = db.search_engrams("现在的存储引擎演进方案是什么", include_superseded=False)
    assert [e.id for e in active_hits] == [v2.id]
    assert active_hits[0].evolved_from == v1.id

    # Temporal evolution recall returns both v2 and v1
    evolution_hits = db.search_engrams("之前的存储引擎演进方案是怎么变化的", include_superseded=True)
    assert {e.id for e in evolution_hits} == {v1.id, v2.id}

    # Lineage inspection reconstructs v1 -> v2 and both supporting raw traces
    lineage = db.get_engram_lineage(v2.id)
    assert lineage is not None
    assert [e.id for e in lineage.lineage] == [v1.id, v2.id]
    assert [t.id for t in lineage.supporting_traces] == [t1.id, t2.id]


@pytest.mark.asyncio
async def test_api_end_to_end_offline(tmp_path: Path) -> None:
    cfg = Settings(
        engram_db_path=tmp_path / "api.db",
        engram_llm_api_key="",
    )
    app = create_app(cfg)
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r_trace = await client.post(
            "/v1/traces",
            json={
                "raw_text": "嗯……我觉得 Engram 端侧可以用 FoundationModels 先做一层过滤。",
                "clean_text": "Engram 端侧可以用 FoundationModels 先做一层过滤。",
                "source": "ios_voice",
                "edge_tags": ["端侧AI", "Engram"],
                "worth_extracting": True,
                "auto_extract": False,
            },
        )
        assert r_trace.status_code == 200
        trace_id = r_trace.json()["trace"]["id"]

        r_eng = await client.post(
            "/v1/engrams",
            json={
                "kind": "idea",
                "topic": "端侧架构",
                "statement": "使用 Apple FoundationModels 在端侧进行闪念预处理与 Gatekeeper 过滤",
                "source_trace_ids": [trace_id],
            },
        )
        assert r_eng.status_code == 200
        eng_id = r_eng.json()["id"]

        r_chat = await client.post(
            "/v1/chat",
            json={"message": "我们端侧架构打算怎么做过滤？"},
        )
        assert r_chat.status_code == 200
        body = r_chat.json()
        recalled_ids = [e["id"] for e in body["memory_snapshot"]["recalled_engrams"]]
        assert eng_id in recalled_ids
