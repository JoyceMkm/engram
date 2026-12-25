from __future__ import annotations

from engram_core.models import MemorySnapshot
from engram_core.storage import EngramDB

TEMPORAL_HINTS = (
    "以前",
    "之前",
    "原本",
    "起初",
    "最早",
    "变化",
    "演化",
    "改主意",
    "怎么变",
    "历程",
    "used to",
    "previously",
    "changed",
    "evolution",
)

READ_RAW_TRACE_TOOL = {
    "type": "function",
    "function": {
        "name": "read_raw_trace",
        "description": (
            "根据 trace_id 回读用户当时记录的完整闪念原话与时间戳。"
            "当印迹摘要缺少具体细节、原话措辞、具体数字或上下文背景时调用。"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "trace_id": {
                    "type": "string",
                    "description": "印迹 source_trace_ids 中关联的原迹 ID，如 trc_xxxxxxxxxxxx",
                }
            },
            "required": ["trace_id"],
        },
    },
}


def has_temporal_intent(query: str) -> bool:
    lowered = query.lower()
    return any(hint in lowered for hint in TEMPORAL_HINTS)


class MemoryRetriever:
    """Selects active (and optionally superseded) Engrams for white-box context assembly."""

    def __init__(self, db: EngramDB) -> None:
        self.db = db

    def recall(self, query: str, top_k: int = 6) -> MemorySnapshot:
        temporal = has_temporal_intent(query)
        recalled = self.db.search_engrams(
            query=query,
            include_superseded=temporal,
            limit=top_k,
        )
        return MemorySnapshot(
            recalled_engrams=recalled,
            inspected_traces=[],
            temporal_intent_detected=temporal,
        )
