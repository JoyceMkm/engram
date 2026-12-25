from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from engram_core.config import settings
from engram_core.models import TraceCreate
from engram_core.storage import EngramDB

mcp = MCPServer("Engram")


def _db() -> EngramDB:
    return EngramDB(settings.engram_db_path)


@mcp.tool()
def search_engrams(query: str, include_superseded: bool = False, limit: int = 8) -> list[dict]:
    """检索用户的个人认知印迹（灵感、计划、长期偏好与思考轨迹）。"""
    results = _db().search_engrams(
        query=query,
        include_superseded=include_superseded,
        limit=limit,
    )
    return [e.model_dump() for e in results]


@mcp.tool()
def get_engram_lineage(engram_id: str) -> dict:
    """查看某条印迹的前后想法演化版本链（v1 -> v2）以及支撑它的原始闪念原话。"""
    lineage = _db().get_engram_lineage(engram_id)
    if lineage is None:
        return {"error": f"Engram {engram_id} not found"}
    return lineage.model_dump()


@mcp.tool()
def capture_trace(text: str, tags: list[str] | None = None) -> dict:
    """从桌面 AI 会话中随手存入一条新的个人闪念（Trace）。"""
    trace = _db().insert_trace(
        TraceCreate(
            raw_text=text,
            clean_text=text,
            source="mcp",
            edge_tags=tags or [],
            worth_extracting=True,
        )
    )
    return trace.model_dump()


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
