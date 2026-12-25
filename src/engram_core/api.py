from __future__ import annotations

from typing import Annotated

import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException, Query

from engram_core.agent import DiscussionAgent, MemoryExtractor
from engram_core.config import Settings, settings
from engram_core.models import (
    ChatRequest,
    ChatResponse,
    Echo,
    EchoStatus,
    Engram,
    EngramCreate,
    EngramLineageResponse,
    EngramStatus,
    Trace,
    TraceCreate,
    TraceIngestResponse,
)
from engram_core.storage import EngramDB


def create_app(cfg: Settings = settings) -> FastAPI:
    db = EngramDB(cfg.engram_db_path)
    extractor = MemoryExtractor(db)
    agent = DiscussionAgent(db)

    app = FastAPI(
        title="Engram Core API",
        description="Edge-assisted temporal memory agent for fleeting thoughts.",
        version="0.1.0",
    )

    def verify_token(
        authorization: Annotated[str | None, Header()] = None,
    ) -> None:
        if not cfg.engram_api_token:
            return
        expected = f"Bearer {cfg.engram_api_token}"
        if authorization != expected:
            raise HTTPException(status_code=401, detail="Invalid bearer token")

    @app.get("/health")
    def health() -> dict[str, object]:
        return {
            "status": "ok",
            "llm_configured": cfg.llm_configured,
            "stats": db.stats(),
        }

    @app.post(
        "/v1/traces",
        response_model=TraceIngestResponse,
        dependencies=[Depends(verify_token)],
    )
    async def ingest_trace(payload: TraceCreate) -> TraceIngestResponse:
        trace = db.insert_trace(payload)
        created_engrams: list[Engram] = []
        superseded_ids: list[str] = []
        created_echo: Echo | None = None
        if payload.auto_extract and payload.worth_extracting:
            created_engrams, superseded_ids, created_echo = await extractor.process_trace(trace)
        return TraceIngestResponse(
            trace=trace,
            created_engrams=created_engrams,
            superseded_engram_ids=superseded_ids,
            created_echo=created_echo,
        )

    @app.get(
        "/v1/traces",
        response_model=list[Trace],
        dependencies=[Depends(verify_token)],
    )
    def list_traces(
        limit: Annotated[int, Query(ge=1, le=200)] = 50,
    ) -> list[Trace]:
        return db.list_traces(limit=limit)

    @app.get(
        "/v1/engrams",
        response_model=list[Engram],
        dependencies=[Depends(verify_token)],
    )
    def list_engrams(
        status: Annotated[EngramStatus | None, Query()] = "active",
        topic: Annotated[str | None, Query()] = None,
        q: Annotated[str | None, Query()] = None,
        limit: Annotated[int, Query(ge=1, le=200)] = 50,
    ) -> list[Engram]:
        if q:
            return db.search_engrams(
                query=q,
                include_superseded=(status != "active"),
                limit=limit,
            )
        return db.list_engrams(status=status, topic=topic, limit=limit)

    @app.post(
        "/v1/engrams",
        response_model=Engram,
        dependencies=[Depends(verify_token)],
    )
    def create_manual_engram(payload: EngramCreate) -> Engram:
        return db.add_engram(payload)

    @app.get(
        "/v1/engrams/{engram_id}/lineage",
        response_model=EngramLineageResponse,
        dependencies=[Depends(verify_token)],
    )
    def get_lineage(engram_id: str) -> EngramLineageResponse:
        lineage = db.get_engram_lineage(engram_id)
        if lineage is None:
            raise HTTPException(status_code=404, detail="Engram not found")
        return lineage

    @app.post(
        "/v1/chat",
        response_model=ChatResponse,
        dependencies=[Depends(verify_token)],
    )
    async def chat(req: ChatRequest) -> ChatResponse:
        return await agent.chat(req)

    @app.get(
        "/v1/echoes",
        response_model=list[Echo],
        dependencies=[Depends(verify_token)],
    )
    def list_echoes(
        status: Annotated[EchoStatus | None, Query()] = "unread",
        limit: Annotated[int, Query(ge=1, le=100)] = 20,
    ) -> list[Echo]:
        return db.list_echoes(status=status, limit=limit)

    return app


app = create_app()


def main() -> None:
    uvicorn.run(
        "engram_core.api:app",
        host=settings.engram_host,
        port=settings.engram_port,
        reload=False,
    )


if __name__ == "__main__":
    main()
