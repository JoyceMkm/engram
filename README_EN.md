<p align="center">
  <img src="./docs/assets/banner.svg" alt="Engram Banner" width="100%" />
</p>

<p align="center">
  <strong>Edge-Assisted Bi-Temporal Memory Engine for Fleeting Thoughts &amp; Evolving Reasoning</strong><br />
  <sub>Capture immutable <code>Trace</code> streams on iOS &amp; macOS · Consolidate versioned <code>Engram</code> lineages in SQLite · Recall with white-box provenance &amp; agentic readback</sub>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Release-v0.1.0--alpha-6366F1?style=flat-square" alt="Release v0.1.0-alpha" />
  <img src="https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.12+" />
  <img src="https://img.shields.io/badge/Swift-6.0-F05138?style=flat-square&logo=swift&logoColor=white" alt="Swift 6.0" />
  <img src="https://img.shields.io/badge/Apple-FoundationModels-111827?style=flat-square&logo=apple&logoColor=white" alt="Apple FoundationModels" />
  <img src="https://img.shields.io/badge/SQLite-Local--First-003B57?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite Local-First" />
  <img src="https://img.shields.io/badge/MCP-2.0-0EA5E9?style=flat-square" alt="MCP 2.0" />
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-10B981?style=flat-square" alt="License: MIT" /></a>
</p>

<p align="center">
  <a href="./README.md">简体中文</a> · <strong>English</strong>
  &nbsp;&nbsp;|&nbsp;&nbsp;
  <a href="#architecture--memory-lifecycle">Architecture</a> ·
  <a href="#core-capabilities--api-showcase">Core Capabilities</a> ·
  <a href="#quickstart--development">Quickstart</a> ·
  <a href="#mcp-20-integration">MCP Integration</a> ·
  <a href="#evaluation-benchmark">Evaluation</a>
</p>

---

## Why Engram?

> [!IMPORTANT]
> **The Fleeting Thought Paradox:** Your sharpest insights rarely arrive in tidy markdown documents. They surface mid-walk as noisy voice fragments, contradict decisions you made two weeks ago, and only click together months later. Today's AI memory stacks either stuff raw history into naive vector chunks—polluting prompts with stale contradictions—or destructively overwrite past facts, erasing how and why your thinking evolved.

**Engram** (`印迹`) is a local-first temporal memory engine purpose-built for **evolving beliefs** and **auditable provenance**. It separates immutable raw evidence (`Trace`) from versioned cognitive state (`Engram`), runs on a single `SQLite` file with zero external infrastructure, offloads capture cleanup to Apple's on-device `FoundationModels`, and bridges mobile fleeting notes straight into Claude Code and Cursor via **MCP 2.0**.

### Paradigm Comparison

| Capability | Stateless Chat / Naive Vector RAG | Destructive-Overwrite Memory | **Engram Bi-Temporal Provenance Engine** |
| :--- | :--- | :--- | :--- |
| **Belief Evolution & Contradictions** | Retrieves conflicting old and new chunks side by side, confusing downstream reasoning | Overwrites prior state in place (`UPDATE`), permanently destroying intellectual history | **Atomic `SUPERSEDE` transactions** maintaining bidirectional `active / superseded_by / evolved_from` chains and bi-temporal `valid_from / valid_until` windows |
| **Source Provenance & Fidelity** | Fixed-size chunking slices context arbitrarily | Compresses thoughts into lossy summaries; exact numbers, stack traces, and phrasing vanish | **Fact–cognition separation:** raw `Trace` records are append-only and immutable; the agent calls `read_raw_trace` on demand to inspect verbatim wording |
| **Temporal-Intent Recall** | No distinction between current intent and abandoned hypotheses | Cannot reconstruct how a technical stance evolved over time | **Intent-routed retrieval:** recalls `active` engrams by default, and widens to `superseded` lineages automatically when temporal cues are detected |
| **Edge Friction & Token Cost** | Ships every filler-heavy voice ramble directly to cloud LLMs | Burns extraction tokens on low-signal daily chatter | **On-device Gatekeeper:** Apple `FoundationModels` (`@Generable`) on iOS 26 / macOS 26 cleans fillers, extracts micro-tags, and filters noise at zero cloud cost—with instant heuristic fallback & offline queuing |
| **Explainability (White-Box UX)** | Opaque top-k injection; hard to tell why an answer drifted | Hidden system-prompt mutation with poor auditability | **Explicit `MemorySnapshot`:** every response surfaces `recalled_engrams`, `temporal_intent_detected`, and `inspected_traces` in a live inspector drawer |
| **Infrastructure Footprint** | External vector DB + embedding sync workers | Multi-store stack (graph DB + vector store + cache) | **Zero-ops single binary / file:** single-process FastAPI + single-file SQLite (`WAL` + `FTS5` + optional `sqlite-vec`) |
| **IDE & Agent Portability** | Siloed inside a standalone chat app | Proprietary APIs with fragmented desktop reach | **Built-in MCP 2.0 Server (`engram-mcp`):** query lineages and capture traces directly from Claude Code & Cursor |

---

## Architecture & Memory Lifecycle

<p align="center">
  <img src="./docs/assets/lifecycle.svg" alt="Engram Architecture & Memory Lifecycle" width="100%" />
</p>

Engram splits work cleanly across the Apple edge layer and the Python memory kernel so capture feels instantaneous while consolidation remains inspectable and deterministic. For complete SQL schemas and state transitions, see [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md).

### 1. Four-Entity Bi-Temporal Data Model (Single-File SQLite)

All server state lives in one `SQLite` database configured with `PRAGMA journal_mode = WAL`, enforced foreign keys, and trigger-synced `FTS5` (`unicode61`) virtual tables (`traces_fts`, `engrams_fts`):

```text
Trace (immutable raw stream, trc_*)
  └─▶ Engram (versioned belief unit, eng_*)  ──[active / superseded_by / evolved_from]──▶ Bidirectional Evolution Lineage
        ├─▶ Synapse (cross-topic semantic edge: supports | tensions | extends)
        └─▶ Echo (proactive reflection spark, ech_*: unread | discussed | dismissed)
```

| Entity | Prefix | Role & Key Fields |
| :--- | :--- | :--- |
| **`Trace`** | `trc_` | **Immutable evidence stream:** stores verbatim `raw_text` (never mutated), on-device `clean_text`, `source` (`ios_voice`, `ios_text`, `macos_hotkey`, `macos_app`, `mcp`, `eval`), `edge_tags`, Gatekeeper flag `worth_extracting`, and true offline `captured_at` timestamp. |
| **`Engram`** | `eng_` | **Versioned cognitive unit:** typed as `idea`, `plan`, `preference`, or `belief`; tracks `status` (`active`, `superseded`, `archived`), bidirectional pointers `superseded_by` and `evolved_from`, bi-temporal bounds `valid_from` / `valid_until`, `confidence`, and grounding `source_trace_ids`. |
| **`Synapse`** | `id` (`TEXT PK`) | **Lightweight semantic graph:** connects related engrams across topics or weeks via typed relations (`supports`, `tensions`, `extends`) with a concise explanatory `note`. |
| **`Echo`** | `ech_` | **Proactive reflection card:** generated when a new trace resonates or conflicts with prior thinking, surfacing an actionable `prompt_question` tracked across `unread`, `discussed`, and `dismissed` states. |

### 2. On-Device Edge Triage & Offline-First Capture (`EngramClient`)

The Swift 6.0 multiplatform package in [apps/EngramClient](./apps/EngramClient/README.md) (base deployment targets iOS 18+ / macOS 15+) keeps capture zero-friction even in subways or airplanes:

- **`EdgeTriageService` (`FoundationModels` + Fallback):** On **iOS 26 / macOS 26+**, conditionally imports `FoundationModels` (`#if canImport(FoundationModels)`) and invokes `LanguageModelSession` against a `@Generable` `GeneratedTriage` struct (`@Guide`-constrained `cleanText`, 1–3 `tags`, and boolean `worthExtracting`) completely offline at zero cloud token cost. On earlier OS releases or simulators, it falls back seamlessly to a sub-millisecond `heuristicFallback` that strips spoken fillers and gates short noise.
- **`EngramAPIClient` (Offline-First Swift `actor`):** `captureTrace(_:)` posts immediately when reachable and buffers `TraceCreatePayload` items in an `offlineQueue` (preserving original `captured_at` timestamps) whenever offline, automatically draining via `flushOfflineQueue()` on reconnect.
- **`EngramWorkspaceView` (SwiftUI `NavigationSplitView`):** Minimal three-part workspace combining Quick Capture, Discussion Stream, and a live **White-Box Memory Inspector** showing active vs. superseded engrams alongside agent-inspected raw traces.

### 3. Two-Stage White-Box Recall & `read_raw_trace` Agentic Readback

1. **Temporal Consolidation (`MemoryExtractor`):** For traces marked `worth_extracting = true`, Engram retrieves the top-8 related `active` engrams and prompts the extraction model for structured `ExtractionDecision` objects (`NOOP`, `ADD`, or `SUPERSEDE`). On `SUPERSEDE`, `EngramDB.supersede_engram` runs inside a single SQLite transaction—inserting the new `active` engram with `evolved_from` while marking the prior record `superseded` with `superseded_by` and `valid_until`.
2. **Stage 1 — Deterministic White-Box Recall (`MemoryRetriever.recall`):** Executes bilingual lexical + CJK bigram scoring over SQLite and checks bilingual `TEMPORAL_HINTS` (such as `"previously"`, `"used to"`, `"changed"`, `"evolution"`, `"以前"`, `"之前"`, `"怎么变"`, `"演化"`). Ordinary queries see only `active` engrams so outdated beliefs cannot leak into answers; temporal-evolution queries expand recall to include `superseded` versions, producing an inspectable `MemorySnapshot`.
3. **Stage 2 — Agentic Provenance Readback (`DiscussionAgent.chat`):** Every engram injected into the system prompt exposes its `source_trace_ids`. When a compressed one-line statement omits exact figures, error messages, or original phrasing, the model autonomously calls the `read_raw_trace(trace_id)` tool (up to 3 tool-call rounds) to read verbatim `Trace` records. Every trace inspected by the agent is recorded in `memory_snapshot.inspected_traces`.

---

## Core Capabilities & API Showcase

`engram-core` exposes a clean FastAPI REST interface (default `http://127.0.0.1:8765`, interactive Swagger UI at `http://127.0.0.1:8765/docs`). When `ENGRAM_API_TOKEN` is configured in `.env`, every `/v1/*` route enforces `Authorization: Bearer <token>` authentication automatically.

| Endpoint | Purpose | Key Parameters / Response Model |
| :--- | :--- | :--- |
| `GET /health` | Health check & store telemetry | Returns `status`, `llm_configured`, and `stats` (`trace_count`, `active_engram_count`, `superseded_engram_count`, `unread_echo_count`) |
| `POST /v1/traces` | Ingest a fleeting trace & optionally consolidate | Body: `TraceCreate` · Returns `TraceIngestResponse` (`trace`, `created_engrams`, `superseded_engram_ids`, `created_echo`) |
| `GET /v1/traces` | List raw traces ordered by `captured_at DESC` | Query: `?limit=50` (`1..200`) |
| `GET /v1/engrams` | Browse or search cognitive engrams | Query: `?status=active\|superseded\|archived`, `?topic=`, `?q=`, `?limit=50` |
| `POST /v1/engrams` | Manually insert a structured engram | Body: `EngramCreate` · Returns `Engram` |
| `GET /v1/engrams/{engram_id}/lineage` | Reconstruct full `v1 → vN` evolution chain & raw traces | Returns `EngramLineageResponse` (`focus`, `lineage`, `supporting_traces`) |
| `POST /v1/chat` | Discuss with white-box recall & `read_raw_trace` readback | Body: `ChatRequest` (`message`, `history`, `top_k`) · Returns `ChatResponse` (`reply`, `memory_snapshot`, `llm_used`) |
| `GET /v1/echoes` | Fetch proactive reflection spark cards | Query: `?status=unread\|discussed\|dismissed`, `?limit=20` |

### 1. Capture a Fleeting Trace & Trigger Superseding (`POST /v1/traces`)

```bash
curl -sS -X POST http://127.0.0.1:8765/v1/traces \
  -H "Content-Type: application/json" \
  -d '{
    "raw_text": "Re-evaluated our local storage stack on my walk: drop Milvus completely and stick to single-file SQLite with FTS5 plus sqlite-vec so steady-state RAM stays under 40MB.",
    "clean_text": "Drop Milvus and standardize local storage on single-file SQLite with FTS5 and sqlite-vec to keep RAM under 40MB.",
    "source": "ios_voice",
    "edge_tags": ["storage", "sqlite", "architecture"],
    "worth_extracting": true,
    "captured_at": "2026-12-12T18:15:00Z",
    "auto_extract": true
  }'
```

<details>
<summary>Example Response (<code>TraceIngestResponse</code>)</summary>

```json
{
  "trace": {
    "id": "trc_9a3f1c20b4e1",
    "raw_text": "Re-evaluated our local storage stack on my walk: drop Milvus completely and stick to single-file SQLite with FTS5 plus sqlite-vec so steady-state RAM stays under 40MB.",
    "clean_text": "Drop Milvus and standardize local storage on single-file SQLite with FTS5 and sqlite-vec to keep RAM under 40MB.",
    "source": "ios_voice",
    "edge_tags": ["storage", "sqlite", "architecture"],
    "worth_extracting": true,
    "captured_at": "2026-12-12T18:15:00Z",
    "created_at": "2026-12-12T18:15:02.410291+00:00"
  },
  "created_engrams": [
    {
      "id": "eng_7c2e8a14d902",
      "kind": "plan",
      "topic": "Storage Engine",
      "statement": "Standardize local storage on single-file SQLite with FTS5 and sqlite-vec instead of Milvus",
      "status": "active",
      "superseded_by": null,
      "evolved_from": "eng_3b109f4e2a77",
      "source_trace_ids": ["trc_9a3f1c20b4e1"],
      "confidence": 0.94,
      "valid_from": "2026-12-12T18:15:00Z",
      "valid_until": null,
      "created_at": "2026-12-12T18:15:03.105812+00:00"
    }
  ],
  "superseded_engram_ids": ["eng_3b109f4e2a77"],
  "created_echo": {
    "id": "ech_5f8a21c90d44",
    "trigger_trace_id": "trc_9a3f1c20b4e1",
    "related_engram_ids": ["eng_7c2e8a14d902", "eng_3b109f4e2a77"],
    "prompt_question": "Two weeks ago you leaned toward a dedicated vector service; now that you converged on single-file SQLite, should we benchmark FTS5 + sqlite-vec hybrid reranking next?",
    "status": "unread",
    "created_at": "2026-12-12T18:15:03.112004+00:00"
  }
}
```

</details>

### 2. Inspect Bidirectional Belief Lineage (`GET /v1/engrams/{id}/lineage`)

```bash
curl -sS http://127.0.0.1:8765/v1/engrams/eng_7c2e8a14d902/lineage
```

<details>
<summary>Example Response (<code>EngramLineageResponse</code> with ordered <code>v1 → v2</code> lineage &amp; <code>supporting_traces</code>)</summary>

```json
{
  "focus": {
    "id": "eng_7c2e8a14d902",
    "topic": "Storage Engine",
    "statement": "Standardize local storage on single-file SQLite with FTS5 and sqlite-vec instead of Milvus",
    "status": "active",
    "superseded_by": null,
    "evolved_from": "eng_3b109f4e2a77",
    "source_trace_ids": ["trc_9a3f1c20b4e1"]
  },
  "lineage": [
    {
      "id": "eng_3b109f4e2a77",
      "kind": "plan",
      "topic": "Storage Engine",
      "statement": "Initially planned to run a standalone Milvus container for vector retrieval",
      "status": "superseded",
      "superseded_by": "eng_7c2e8a14d902",
      "evolved_from": null,
      "source_trace_ids": ["trc_1e08a7c3d210"],
      "valid_from": "2026-11-28T09:10:00Z",
      "valid_until": "2026-12-12T18:15:00Z"
    },
    {
      "id": "eng_7c2e8a14d902",
      "kind": "plan",
      "topic": "Storage Engine",
      "statement": "Standardize local storage on single-file SQLite with FTS5 and sqlite-vec instead of Milvus",
      "status": "active",
      "superseded_by": null,
      "evolved_from": "eng_3b109f4e2a77",
      "source_trace_ids": ["trc_9a3f1c20b4e1"],
      "valid_from": "2026-12-12T18:15:00Z",
      "valid_until": null
    }
  ],
  "supporting_traces": [
    {
      "id": "trc_1e08a7c3d210",
      "raw_text": "Thinking of spinning up a local Milvus container to handle semantic recall.",
      "captured_at": "2026-11-28T09:10:00Z"
    },
    {
      "id": "trc_9a3f1c20b4e1",
      "raw_text": "Re-evaluated our local storage stack on my walk: drop Milvus completely and stick to single-file SQLite with FTS5 plus sqlite-vec so steady-state RAM stays under 40MB.",
      "captured_at": "2026-12-12T18:15:00Z"
    }
  ]
}
```

</details>

### 3. Discuss with White-Box Recall & Agentic Readback (`POST /v1/chat`)

```bash
curl -sS -X POST http://127.0.0.1:8765/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "How has my storage engine architecture changed, and what RAM budget did I target?",
    "history": [],
    "top_k": 6
  }'
```

<details>
<summary>Example Response (<code>ChatResponse</code> with <code>memory_snapshot</code> &amp; agent-inspected raw trace)</summary>

```json
{
  "reply": "Your storage plan simplified substantially: on Nov 28 you planned to deploy a standalone Milvus container, then on Dec 12 you superseded that decision in favor of single-file SQLite with FTS5 and sqlite-vec. Reading back your original Dec 12 voice trace confirms your target steady-state RAM budget is under 40MB.",
  "memory_snapshot": {
    "temporal_intent_detected": true,
    "recalled_engrams": [
      {
        "id": "eng_7c2e8a14d902",
        "topic": "Storage Engine",
        "statement": "Standardize local storage on single-file SQLite with FTS5 and sqlite-vec instead of Milvus",
        "status": "active",
        "evolved_from": "eng_3b109f4e2a77",
        "source_trace_ids": ["trc_9a3f1c20b4e1"]
      },
      {
        "id": "eng_3b109f4e2a77",
        "topic": "Storage Engine",
        "statement": "Initially planned to run a standalone Milvus container for vector retrieval",
        "status": "superseded",
        "superseded_by": "eng_7c2e8a14d902",
        "source_trace_ids": ["trc_1e08a7c3d210"]
      }
    ],
    "inspected_traces": [
      {
        "id": "trc_9a3f1c20b4e1",
        "raw_text": "Re-evaluated our local storage stack on my walk: drop Milvus completely and stick to single-file SQLite with FTS5 plus sqlite-vec so steady-state RAM stays under 40MB.",
        "captured_at": "2026-12-12T18:15:00Z"
      }
    ]
  },
  "llm_used": true
}
```

</details>

---

## MCP 2.0 Integration

Engram ships a native **MCP 2.0 server (`engram-mcp`)** built on `mcp>=2.0.0`. Ideas captured on the go via iPhone or macOS become immediately queryable inside **Claude Code**, **Cursor**, or any MCP-compatible desktop agent over local `stdio` transport—with zero cloud intermediary.

### Claude Code / Cursor Configuration

Add the following block to `.mcp.json` (Claude Code) or `~/.cursor/mcp.json` (Cursor), replacing `/path/to/engram` with your local repository path:

```json
{
  "mcpServers": {
    "engram": {
      "command": "uv",
      "args": [
        "run",
        "--directory",
        "/path/to/engram",
        "engram-mcp"
      ]
    }
  }
}
```

### Exposed MCP Tools (`src/engram_core/mcp_server.py`)

| Tool | Signature | Behavior |
| :--- | :--- | :--- |
| **`search_engrams`** | `search_engrams(query: str, include_superseded: bool = False, limit: int = 8)` | Searches personal cognitive engrams (ideas, plans, preferences, beliefs); set `include_superseded=True` to include historical versions. |
| **`get_engram_lineage`** | `get_engram_lineage(engram_id: str)` | Traverses `evolved_from` and `superseded_by` links to return the full `v1 → vN` evolution chain plus all grounding raw traces. |
| **`capture_trace`** | `capture_trace(text: str, tags: list[str] \| None = None)` | Captures a new fleeting thought directly from an IDE or desktop AI session (`source="mcp"`) into the local SQLite trace stream. |

---

## Quickstart & Development

### Prerequisites

- **Python 3.12+** and [`uv`](https://docs.astral.sh/uv/) for `engram-core`, MCP, tests, and evaluation
- **Swift 6.0 / Xcode** *(optional)* to build or preview the Apple multiplatform package
- **OpenAI-compatible LLM API key** *(optional)* — works with OpenAI, OpenRouter, DeepSeek, Qwen, or local Ollama

> [!TIP]
> **Zero-Key Offline Preview Mode:** Leaving `ENGRAM_LLM_API_KEY` unset lets you run trace ingestion, manual engram versioning, lineage traversal, deterministic white-box recall preview (`llm_used: false`), the full `pytest` suite, and offline evaluation immediately with no external API calls.

### 1. Run the Core Engine (`engram-core`)

```bash
git clone <your-repo-url> engram
cd engram

cp .env.example .env
# Optionally set ENGRAM_LLM_BASE_URL, ENGRAM_LLM_API_KEY, and model IDs in .env

# Install core & development dependencies (add --extra vec to include sqlite-vec)
uv sync --extra dev

# Launch FastAPI server (http://127.0.0.1:8765 · OpenAPI docs at /docs)
uv run engram-server
```

<details>
<summary>Environment Variables Reference (<code>.env.example</code> / <code>src/engram_core/config.py</code>)</summary>

| Variable | Default | Description |
| :--- | :--- | :--- |
| `ENGRAM_HOST` | `127.0.0.1` | FastAPI bind host |
| `ENGRAM_PORT` | `8765` | FastAPI bind port |
| `ENGRAM_DB_PATH` | `./data/engram.db` | Single-file SQLite database path (auto-initialized in WAL mode) |
| `ENGRAM_API_TOKEN` | `""` | Optional static Bearer token for LAN / Tailscale / remote personal deployments |
| `ENGRAM_LLM_BASE_URL` | `https://api.openai.com/v1` | OpenAI-compatible base URL (OpenAI, OpenRouter, DeepSeek, Qwen, Ollama) |
| `ENGRAM_LLM_API_KEY` | `""` | API key; empty or `sk-replace-me` activates offline preview mode |
| `ENGRAM_CHAT_MODEL` | `gpt-4.1-mini` | Model used by `DiscussionAgent` for dialogue & `read_raw_trace` tool calling |
| `ENGRAM_EXTRACT_MODEL` | `gpt-4.1-mini` | Model used by `MemoryExtractor` for structured JSON consolidation |
| `ENGRAM_EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model identifier for hybrid vector retrieval |

</details>

### 2. Build the Apple Native Client (`EngramClient`)

```bash
cd apps/EngramClient
swift build
```

You can also open [apps/EngramClient/Package.swift](./apps/EngramClient/Package.swift) directly in Xcode to preview `EngramWorkspaceView`, or add `apps/EngramClient` as a local Swift Package inside an iOS / macOS Multiplatform App target (see [apps/EngramClient/README.md](./apps/EngramClient/README.md)).

### 3. Run Tests, Linting & Offline Evaluation

```bash
# Run storage, temporal superseding, lineage, and offline API tests
uv run pytest

# Lint codebase with Ruff
uv run ruff check src tests eval

# Run the offline timeline-replay benchmark
uv run python eval/run_eval.py
```

---

## Evaluation Benchmark

`engram-eval` (see [eval/README.md](./eval/README.md)) evaluates temporal memory quality through deterministic **Timeline Replay**. Each test case in [eval/sample_cases.jsonl](./eval/sample_cases.jsonl) replays a chronological sequence of `ADD` and `SUPERSEDE` events into an isolated temporary SQLite store and scores four core dimensions:

| Dimension | What It Tests | Acceptance Signal |
| :--- | :--- | :--- |
| **`temporal_update`** | Belief revision & contradiction resolution | Current-state queries recall only the latest `active` engram (excluding stale beliefs); temporal-history queries flip `temporal_intent_detected = true` and surface the complete evolution chain |
| **`provenance_readback`** | Verbatim detail recovery beyond compressed summaries | Grounding `source_trace_ids` resolve cleanly to raw traces preserving exact figures, extension names, and original context |
| **`cross_week_synthesis`** | Long-horizon thematic synthesis | Connects complementary thoughts logged weeks apart using differing vocabulary |
| **`noise_resistance`** | Resilience against low-signal chatter | Measures Gatekeeper rejection and retrieval signal-to-noise ratio under heavy conversational noise |

Run the baseline suite locally:

```bash
uv run python eval/run_eval.py
```

---

## Project Layout

```text
engram/
├── README.md                                  # Chinese Documentation
├── README_EN.md                               # English Documentation
├── LICENSE                                    # MIT License
├── pyproject.toml                             # Package metadata, optional extras & CLI scripts (engram-server / engram-mcp)
├── .env.example                               # Server & OpenAI-compatible provider configuration template
├── docs/
│   ├── ARCHITECTURE.md                        # System architecture, SQLite schema & agent state transitions
│   └── assets/
│       ├── banner.svg                         # Repository hero banner
│       └── lifecycle.svg                      # Four-stage edge-to-core memory lifecycle diagram
├── src/engram_core/                           # Python memory & agent core
│   ├── api.py                                 # FastAPI REST routes & Bearer token guard
│   ├── mcp_server.py                          # Local MCP 2.0 server (search_engrams, get_engram_lineage, capture_trace)
│   ├── config.py                              # Pydantic Settings loader
│   ├── models.py                              # Domain schemas (Trace, Engram, Synapse, Echo, MemorySnapshot)
│   ├── storage/
│   │   ├── schema.sql                         # SQLite tables & trigger-synced FTS5 virtual tables
│   │   └── db.py                              # EngramDB: WAL storage, atomic SUPERSEDE, lineage walk & bilingual search
│   └── agent/
│       ├── llm.py                             # Dependency-light async OpenAI-compatible client (httpx)
│       ├── extractor.py                       # MemoryExtractor: NOOP / ADD / SUPERSEDE decisions & Echo sparks
│       ├── retriever.py                       # MemoryRetriever: temporal-intent routing & read_raw_trace tool schema
│       └── loop.py                            # DiscussionAgent: two-stage white-box recall & agentic readback loop
├── apps/EngramClient/                         # Swift 6.0 Multiplatform package (iOS & macOS)
│   ├── Package.swift                          # SwiftPM manifest (iOS 18+ / macOS 15+, FoundationModels on 26+)
│   ├── README.md                              # Xcode integration guide
│   └── Sources/EngramClient/
│       ├── EdgeTriageService.swift            # FoundationModels @Generable triage with millisecond heuristic fallback
│       ├── EngramAPIClient.swift              # Offline-first capture actor with automatic queue flushing
│       ├── Models.swift                       # Codable Sendable API models
│       └── Views/EngramWorkspaceView.swift    # Three-pane SwiftUI workspace (Capture, Discuss, Memory Inspector)
├── eval/                                      # Offline temporal & provenance benchmark (engram-eval)
│   ├── README.md                              # Benchmark methodology & dimensions
│   ├── run_eval.py                            # Timeline-replay evaluation runner
│   └── sample_cases.jsonl                     # Evaluation scenarios
└── tests/
    └── test_storage_and_api.py                # Unit & end-to-end offline API tests
```

---

## Public Release Roadmap

Engram evolves in focused architectural milestones while keeping its single-file local-first core intact:

### `v0.1 Foundation` *(Current)*

- [x] Single-file SQLite (`WAL` + `FTS5`) bi-temporal store modeling `Trace`, `Engram`, `Synapse`, and `Echo`
- [x] Atomic `SUPERSEDE` transactions with bidirectional `v1 → vN` lineage reconstruction (`GET /v1/engrams/{id}/lineage`)
- [x] Structured `MemoryExtractor` (`NOOP` / `ADD` / `SUPERSEDE`) and two-stage white-box `MemoryRetriever` + `read_raw_trace` readback loop
- [x] FastAPI server, native MCP 2.0 server (`engram-mcp`), Swift 6 `EngramClient` (`FoundationModels` `@Generable` + offline queue), and baseline `engram-eval`

### `v0.2 Hybrid Vector & Reranking`

- [ ] `sqlite-vec` dense vector indexing (`uv sync --extra vec`) fused with FTS5 BM25 via Reciprocal Rank Fusion (RRF) and time-decay / status-aware reranking
- [ ] Native SSE streaming on `POST /v1/chat` for incremental white-box snapshots, tool-call traces, and token streaming
- [ ] Enhanced client White-Box Inspector with visual `v1 → v2` lineage diffs and inline raw-trace provenance expansion
- [ ] Expanded multi-domain `engram-eval` ablation suite benchmarking Engram against Full History and Naive Vector RAG on accuracy, token savings, and latency

### `v0.3 Proactive Echo & System Intents`

- [ ] Background asynchronous `Echo` spark scheduler and cross-topic `Synapse` graph discovery for long-horizon tension & synthesis detection
- [ ] Native OS capture triggers: iOS Action Button / App Intents voice pipeline (Apple Speech / WhisperKit) and macOS `MenuBarExtra` global hotkey (`⌥ + Space`) quick-capture popover
- [ ] End-to-end encrypted personal sync presets for Tailscale and private LAN deployments

---

## License

Engram is released under the [MIT License](./LICENSE). Issues and pull requests are welcome.
