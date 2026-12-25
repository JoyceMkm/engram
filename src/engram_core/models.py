from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


TraceSource = Literal["ios_voice", "ios_text", "macos_hotkey", "macos_app", "mcp", "eval"]
EngramKind = Literal["idea", "plan", "preference", "belief"]
EngramStatus = Literal["active", "superseded", "archived"]
SynapseRelation = Literal["supports", "tensions", "extends"]
EchoStatus = Literal["unread", "discussed", "dismissed"]


class TraceCreate(BaseModel):
    raw_text: str = Field(..., min_length=1, description="Immutable original transcript or note")
    clean_text: str | None = Field(
        default=None,
        description="On-device cleaned text (falls back to raw_text when omitted)",
    )
    source: TraceSource = "macos_app"
    edge_tags: list[str] = Field(default_factory=list)
    worth_extracting: bool = True
    captured_at: str | None = None
    auto_extract: bool = Field(
        default=True,
        description="Whether to run Engram memory extraction immediately if LLM is configured",
    )


class Trace(BaseModel):
    id: str
    raw_text: str
    clean_text: str
    source: TraceSource
    edge_tags: list[str]
    worth_extracting: bool
    captured_at: str
    created_at: str


class EngramCreate(BaseModel):
    kind: EngramKind = "idea"
    topic: str = Field(..., min_length=1)
    statement: str = Field(..., min_length=1)
    source_trace_ids: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)
    valid_from: str | None = None


class Engram(BaseModel):
    id: str
    kind: EngramKind
    topic: str
    statement: str
    status: EngramStatus
    superseded_by: str | None = None
    evolved_from: str | None = None
    source_trace_ids: list[str]
    confidence: float
    valid_from: str
    valid_until: str | None = None
    created_at: str


class Synapse(BaseModel):
    id: str
    source_engram_id: str
    target_engram_id: str
    relation: SynapseRelation
    note: str
    created_at: str


class Echo(BaseModel):
    id: str
    trigger_trace_id: str
    related_engram_ids: list[str]
    prompt_question: str
    status: EchoStatus
    created_at: str


class ExtractionDecision(BaseModel):
    action: Literal["NOOP", "ADD", "SUPERSEDE"]
    kind: EngramKind = "idea"
    topic: str = ""
    statement: str = ""
    target_engram_id: str | None = None
    confidence: float = 0.85
    echo_question: str | None = None


class TraceIngestResponse(BaseModel):
    trace: Trace
    created_engrams: list[Engram] = Field(default_factory=list)
    superseded_engram_ids: list[str] = Field(default_factory=list)
    created_echo: Echo | None = None


class EngramLineageResponse(BaseModel):
    focus: Engram
    lineage: list[Engram]
    supporting_traces: list[Trace]


class MemorySnapshot(BaseModel):
    recalled_engrams: list[Engram] = Field(default_factory=list)
    inspected_traces: list[Trace] = Field(default_factory=list)
    temporal_intent_detected: bool = False


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    history: list[ChatMessage] = Field(default_factory=list)
    top_k: int = Field(default=6, ge=1, le=20)


class ChatResponse(BaseModel):
    reply: str
    memory_snapshot: MemorySnapshot
    llm_used: bool
