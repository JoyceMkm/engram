<p align="center">
  <img src="./docs/assets/banner.svg" alt="Engram Banner" width="100%" />
</p>

<p align="center">
  <strong>面向个人闪念演化的端云协同双时间轴记忆引擎</strong><br />
  <sub>捕捉零散原迹（Trace） · 沉淀带版本链的认知印迹（Engram） · 白盒溯源与按需原话回读（Agentic Readback）</sub>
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
  <strong>简体中文</strong> · <a href="./README_EN.md">English</a>
  &nbsp;&nbsp;|&nbsp;&nbsp;
  <a href="#系统架构与记忆生命周期">架构设计</a> ·
  <a href="#核心能力与-api-示例">核心能力</a> ·
  <a href="#快速开始与本地开发">快速开始</a> ·
  <a href="#mcp-20-生态集成">MCP 集成</a> ·
  <a href="#离线评测基准">离线评测</a>
</p>

---

## 为什么选择 Engram？

> [!IMPORTANT]
> **闪念悖论（The Fleeting Thought Paradox）**：人类最具价值的洞察往往在散步、通勤或深夜随口浮现——它们高度碎片化、充满口语噪音、且会随着时间不断推翻重演。现有的 AI 记忆方案要么把整段历史粗暴塞进上下文窗口，要么在更新偏好时直接覆盖旧记录；前者被噪音和过期结论污染，后者则彻底抹去了思考是如何一步步演化的证据链。

**Engram（印迹）** 专注解决长期个人思考中的**时间演化（Temporal Evolution）**与**可验证溯源（Verifiable Provenance）**问题。它将不可变事实（`Trace`）与演化认知（`Engram`）彻底解耦，以单文件 `SQLite` 替代重型分布式基建，并通过 Apple 端侧模型预处理与原生 MCP 2.0 出口，让手机上随手捕获的闪念沉淀为桌面开发工具与 AI Agent 可直接检验的长期记忆基础设施。

### 范式对比：三种记忆架构

| 能力维度 | 无状态对话 / 朴素向量 RAG | 破坏性覆盖式记忆（Overwrite Memory） | **Engram 双时间轴溯源引擎** |
| :--- | :--- | :--- | :--- |
| **观点改口与演化处理** | 新旧冲突片段同时召回，上下文自相矛盾 | 直接 `UPDATE` 覆写旧值，丢失演进脉络 | **原子化 `SUPERSEDE` 事务**：维护 `active / superseded_by / evolved_from` 双向版本链与 `valid_from / valid_until` 双时间轴 |
| **原话证据与细节保真** | 仅靠固定切块（Chunking），易割裂语境 | 仅保留压缩摘要，丢弃具体数字、报错名与原话措辞 | **事实与认知分离**：原始 `Trace` 永不篡改，Agent 通过 `read_raw_trace` 按需回读支撑原话 |
| **时间演化意图识别** | 无时间状态感知，无法区分“当前意图”与“过去想法” | 无法回答“我之前的架构判断是怎么一步步演变的？” | **双阶段意图路由**：默认仅召回 `active` 印迹；检测到时间演化意图时自动展开 `superseded` 演化链 |
| **端侧成本与捕获摩擦** | 每次闲聊与口语碎念均全量上报云端推理 | 依赖云端全量抽取，日常噪音消耗大量 Token | **Apple 端侧 Gatekeeper**：iOS 26 / macOS 26 `FoundationModels`（`@Generable`）零成本去水词、打微标签与入库过滤，旧系统自动启发式降级 + 离线队列 |
| **记忆透明度（可解释性）** | 黑盒检索，用户无从判断模型依据了什么 | 隐式注入系统提示词，难以审计和纠偏 | **白盒记忆快照（`MemorySnapshot`）**：每次回复同步返回 `recalled_engrams` 与 `inspected_traces`，前端抽屉透明透视 |
| **部署与运维复杂度** | 常需外部向量库 + Embedding 同步管线 | 多组件服务栈（图库 + 向量库 + 缓存） | **零重基建 Local-First**：单进程 FastAPI + 单文件 SQLite（`WAL` + `FTS5` + 可选 `sqlite-vec`） |
| **桌面生产力与 Agent 互通** | 封闭在单一聊天界面内 | 缺少标准化跨工具协议 | **原生 MCP 2.0 Server（`engram-mcp`）**：即插即用接入 Claude Code / Cursor 等桌面 AI 工具 |

---

## 系统架构与记忆生命周期

<p align="center">
  <img src="./docs/assets/lifecycle.svg" alt="Engram Architecture & Memory Lifecycle" width="100%" />
</p>

Engram 将端侧低延迟预处理、单文件双时间轴内核与按需回读 Agent Loop 组织为一条清晰的四阶段流水线（完整表结构与状态流转请参阅 [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md)）：

### 1. 四实体双时间轴数据模型（Single-File SQLite）

全部状态收敛于单个 `SQLite` 文件（启用 `PRAGMA journal_mode = WAL` 与外键约束，并维护 `traces_fts`、`engrams_fts` 两张 `FTS5` `unicode61` 自动同步虚拟表）：

```text
Trace (不可变原迹, trc_*)
  └─▶ Engram (版本化认知单元, eng_*)  ──[active / superseded_by / evolved_from]──▶ 双向思想演化链
        ├─▶ Synapse (跨主题语义联结: supports | tensions | extends)
        └─▶ Echo (主动回响讨论卡, ech_*: unread | discussed | dismissed)
```

| 实体 | ID 前缀 | 核心职责与关键字段 |
| :--- | :--- | :--- |
| **`Trace`** | `trc_` | **不可变事实流**：保存 `raw_text`（永不覆写）、`clean_text`、`source`（`ios_voice` / `ios_text` / `macos_hotkey` / `macos_app` / `mcp` / `eval`）、`edge_tags`、`worth_extracting` 以及离线保留的真实记录时间 `captured_at`。 |
| **`Engram`** | `eng_` | **带时间版本链的认知单元**：类型覆盖 `idea` / `plan` / `preference` / `belief`；通过 `status`（`active` / `superseded` / `archived`）、`superseded_by`、`evolved_from`、`valid_from`、`valid_until` 与 `source_trace_ids` 实现可追溯的版本演化。 |
| **`Synapse`** | `id` (`TEXT PK`) | **轻量语义联结图**：记录跨周期或跨主题印迹间的 `supports`（支撑）、`tensions`（张力/冲突）或 `extends`（延伸）关系及一句话说明 `note`。 |
| **`Echo`** | `ech_` | **主动回响卡片**：当新闪念与历史印迹产生呼应或张力时，由 `MemoryExtractor` 生成带 `prompt_question` 的待讨论卡片，状态流转为 `unread` → `discussed` / `dismissed`。 |

### 2. 端侧预处理与离线优先队列（`EdgeTriageService` & `EngramAPIClient`）

位于 [apps/EngramClient](./apps/EngramClient/README.md) 的 Swift 6.0 Multiplatform 模块（基线支持 iOS 18+ / macOS 15+）负责极低摩擦的端侧输入与算力卸载：

- **Apple `FoundationModels` 结构化预处理**：在 **iOS 26 / macOS 26+** 设备上自动通过 `#if canImport(FoundationModels)` 与 `@available(iOS 26.0, macOS 26.0, *)` 启用 `LanguageModelSession` 与 `@Generable` 结构体（`GeneratedTriage`），以 **0 云端 Token 成本** 在本地完成口语去水词（`cleanText`）、1–3 个微标签提取（`tags`）以及 Gatekeeper 价值路由（`worthExtracting`）。
- **零失败启发式降级（`heuristicFallback`）**：在旧系统或无端侧模型环境下自动切换至毫秒级本地规则，去除常见口语填充词并基于有效长度执行 Gatekeeper 过滤。
- **离线优先同步（`EngramAPIClient`）**：Swift `actor` 封装本地 `offlineQueue`——断网时先缓存带原始 `captured_at` 的 `TraceCreatePayload`，网络恢复后自动触发 `flushOfflineQueue()` 顺序补传。

### 3. 两阶段白盒召回与 `read_raw_trace` 原话回读

1. **记忆沉淀与冲突消解（`MemoryExtractor`）**：收到 `worth_extracting = true` 的新 `Trace` 时，先召回同领域 Top-8 `active` 旧印迹，由模型输出结构化 `ExtractionDecision`（`NOOP` / `ADD` / `SUPERSEDE`）。执行 `SUPERSEDE` 时，在单次 SQLite 事务内（`EngramDB.supersede_engram`）插入带 `evolved_from` 的新印迹，并同步将旧印迹标记为 `superseded`、写入 `superseded_by` 与 `valid_until`。
2. **第一阶段 —— 确定性白盒预检索（`MemoryRetriever.recall`）**：结合中英文词元与 CJK 二元组（Bigram）进行双语检索，并检测中英文时间演化触发词（如 `以前`、`之前`、`怎么变`、`演化`、`previously`、`used to`、`changed`、`evolution`）。常规提问仅注入 `active` 印迹以杜绝过期信息干扰；识别到时间演化意图时自动将 `superseded` 历史节点纳入召回，并组装透明的 `MemorySnapshot`。
3. **第二阶段 —— Agentic 原话回读（`DiscussionAgent.chat`）**：每条注入提示词的印迹都显式附带 `source_trace_ids`。当浓缩摘要丢失具体指标、参数、书名或上下文细节时，Agent 可自主调用 `read_raw_trace(trace_id)` 工具（最多 3 轮工具调用）回读原始 `Trace`，并将所有回查过的原话写入 `memory_snapshot.inspected_traces` 供客户端透明展示。

---

## 核心能力与 API 示例

`engram-core` 通过 FastAPI 暴露简洁的 REST 接口（默认监听 `http://127.0.0.1:8765`，完整 OpenAPI 交互文档见 `http://127.0.0.1:8765/docs`）。若在 `.env` 中设置了 `ENGRAM_API_TOKEN`，所有 `/v1/*` 接口将自动校验 `Authorization: Bearer <token>` 请求头。

| 方法与端点 | 用途说明 | 主要参数 / 响应结构 |
| :--- | :--- | :--- |
| `GET /health` | 健康检查与库统计 | 返回 `status`、`llm_configured`、`stats`（`trace_count`、`active_engram_count`、`superseded_engram_count`、`unread_echo_count`） |
| `POST /v1/traces` | 写入新闪念并可选触发印迹演化提取 | 请求：`TraceCreate`；响应：`TraceIngestResponse`（`trace`、`created_engrams`、`superseded_engram_ids`、`created_echo`） |
| `GET /v1/traces` | 按 `captured_at` 倒序浏览原迹时间流 | 查询参数：`?limit=50`（1–200） |
| `GET /v1/engrams` | 浏览或检索认知印迹 | 查询参数：`?status=active\|superseded\|archived`、`?topic=`、`?q=`、`?limit=50` |
| `POST /v1/engrams` | 手动写入一条结构化印迹 | 请求：`EngramCreate`；响应：`Engram` |
| `GET /v1/engrams/{engram_id}/lineage` | 回溯指定印迹的完整前后版本链与原话证据 | 响应：`EngramLineageResponse`（`focus`、`lineage`、`supporting_traces`） |
| `POST /v1/chat` | 白盒记忆对话（支持离线无 Key 检索预览） | 请求：`ChatRequest`（`message`、`history`、`top_k`）；响应：`ChatResponse`（`reply`、`memory_snapshot`、`llm_used`） |
| `GET /v1/echoes` | 拉取主动思维回响卡片 | 查询参数：`?status=unread\|discussed\|dismissed`、`?limit=20` |

### 1. 捕获闪念并触发演化消解：`POST /v1/traces`

```bash
curl -sS -X POST http://127.0.0.1:8765/v1/traces \
  -H "Content-Type: application/json" \
  -d '{
    "raw_text": "嗯……重新评估了一下本地检索方案，放弃重型 Milvus，改用单文件 SQLite 配合 FTS5 和 sqlite-vec，常驻内存可以压在 40MB 以内。",
    "clean_text": "放弃重型 Milvus，改用单文件 SQLite 配合 FTS5 和 sqlite-vec，常驻内存可控制在 40MB 以内。",
    "source": "ios_voice",
    "edge_tags": ["存储选型", "SQLite", "架构演进"],
    "worth_extracting": true,
    "captured_at": "2026-12-12T18:15:00Z",
    "auto_extract": true
  }'
```

<details>
<summary>示例响应（<code>TraceIngestResponse</code>）</summary>

```json
{
  "trace": {
    "id": "trc_9a3f1c20b4e1",
    "raw_text": "嗯……重新评估了一下本地检索方案，放弃重型 Milvus，改用单文件 SQLite 配合 FTS5 和 sqlite-vec，常驻内存可以压在 40MB 以内。",
    "clean_text": "放弃重型 Milvus，改用单文件 SQLite 配合 FTS5 和 sqlite-vec，常驻内存可控制在 40MB 以内。",
    "source": "ios_voice",
    "edge_tags": ["存储选型", "SQLite", "架构演进"],
    "worth_extracting": true,
    "captured_at": "2026-12-12T18:15:00Z",
    "created_at": "2026-12-12T18:15:02.410291+00:00"
  },
  "created_engrams": [
    {
      "id": "eng_7c2e8a14d902",
      "kind": "plan",
      "topic": "存储引擎选型",
      "statement": "本地存储底座放弃 Milvus，改用单文件 SQLite 结合 FTS5 与 sqlite-vec",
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
    "prompt_question": "两周前你曾倾向为高维检索引入独立向量服务，如今收敛为单文件 SQLite；后续是否需要制定 FTS5 与 sqlite-vec 的混合重排评估基线？",
    "status": "unread",
    "created_at": "2026-12-12T18:15:03.112004+00:00"
  }
}
```

</details>

### 2. 回溯双向思想演化链与原话证据：`GET /v1/engrams/{id}/lineage`

```bash
curl -sS http://127.0.0.1:8765/v1/engrams/eng_7c2e8a14d902/lineage
```

<details>
<summary>示例响应（<code>EngramLineageResponse</code>：完整 <code>v1 → v2</code> 演化链与关联 <code>supporting_traces</code>）</summary>

```json
{
  "focus": {
    "id": "eng_7c2e8a14d902",
    "topic": "存储引擎选型",
    "statement": "本地存储底座放弃 Milvus，改用单文件 SQLite 结合 FTS5 与 sqlite-vec",
    "status": "active",
    "superseded_by": null,
    "evolved_from": "eng_3b109f4e2a77",
    "source_trace_ids": ["trc_9a3f1c20b4e1"]
  },
  "lineage": [
    {
      "id": "eng_3b109f4e2a77",
      "kind": "plan",
      "topic": "存储引擎选型",
      "statement": "初期考虑使用独立向量数据库 Milvus 承担语义检索",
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
      "topic": "存储引擎选型",
      "statement": "本地存储底座放弃 Milvus，改用单文件 SQLite 结合 FTS5 与 sqlite-vec",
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
      "raw_text": "本地语义检索最初打算直接起一个 Milvus 容器配合向量召回。",
      "captured_at": "2026-11-28T09:10:00Z"
    },
    {
      "id": "trc_9a3f1c20b4e1",
      "raw_text": "嗯……重新评估了一下本地检索方案，放弃重型 Milvus，改用单文件 SQLite 配合 FTS5 和 sqlite-vec，常驻内存可以压在 40MB 以内。",
      "captured_at": "2026-12-12T18:15:00Z"
    }
  ]
}
```

</details>

### 3. 白盒记忆对话与 `read_raw_trace` 原话回读：`POST /v1/chat`

```bash
curl -sS -X POST http://127.0.0.1:8765/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "我之前对存储引擎选型的想法是怎么变化的？最终预计常驻内存压在多少以内？",
    "history": [],
    "top_k": 6
  }'
```

<details>
<summary>示例响应（<code>ChatResponse</code>：同时返回时间演化意图标记、唤醒印迹与 Agent 回读原话）</summary>

```json
{
  "reply": "你的存储选型经历了从重到轻的收敛：11 月底曾打算用独立的 Milvus 容器做向量召回，但 12 月 12 日推翻了该方案，确定改用单文件 SQLite 配合 FTS5 与 sqlite-vec 扩展。根据当时录下的原话记录，你预计这套方案可以把常驻内存控制在 40MB 以内。",
  "memory_snapshot": {
    "temporal_intent_detected": true,
    "recalled_engrams": [
      {
        "id": "eng_7c2e8a14d902",
        "topic": "存储引擎选型",
        "statement": "本地存储底座放弃 Milvus，改用单文件 SQLite 结合 FTS5 与 sqlite-vec",
        "status": "active",
        "evolved_from": "eng_3b109f4e2a77",
        "source_trace_ids": ["trc_9a3f1c20b4e1"]
      },
      {
        "id": "eng_3b109f4e2a77",
        "topic": "存储引擎选型",
        "statement": "初期考虑使用独立向量数据库 Milvus 承担语义检索",
        "status": "superseded",
        "superseded_by": "eng_7c2e8a14d902",
        "source_trace_ids": ["trc_1e08a7c3d210"]
      }
    ],
    "inspected_traces": [
      {
        "id": "trc_9a3f1c20b4e1",
        "raw_text": "嗯……重新评估了一下本地检索方案，放弃重型 Milvus，改用单文件 SQLite 配合 FTS5 和 sqlite-vec，常驻内存可以压在 40MB 以内。",
        "captured_at": "2026-12-12T18:15:00Z"
      }
    ]
  },
  "llm_used": true
}
```

</details>

---

## MCP 2.0 生态集成

Engram 内置基于官方 `mcp>=2.0.0` 构建的本地 **MCP Server（`engram-mcp`）**，通过标准 `stdio` 协议将你的个人印迹库直接暴露给 **Claude Code**、**Cursor** 或其他 MCP 兼容客户端。你在移动端语音记录的架构洞察，在电脑端写代码时即可被 AI 编程助手直接检索与追溯。

### Claude Code / Cursor 配置示例

将以下配置添加到项目根目录 `.mcp.json`（Claude Code）或 `~/.cursor/mcp.json`（Cursor），并将 `/path/to/engram` 替换为本地仓库的绝对路径：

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

### 暴露的 MCP 工具清单（`src/engram_core/mcp_server.py`）

| 工具名 | 函数签名 | 能力说明 |
| :--- | :--- | :--- |
| **`search_engrams`** | `search_engrams(query: str, include_superseded: bool = False, limit: int = 8)` | 检索个人认知印迹（灵感、计划、长期偏好与思考轨迹）；设置 `include_superseded=True` 可同时召回已演进的历史版本。 |
| **`get_engram_lineage`** | `get_engram_lineage(engram_id: str)` | 沿 `evolved_from` / `superseded_by` 完整还原指定印迹的 `v1 → vN` 演化链，并返回全部支撑原话（`supporting_traces`）。 |
| **`capture_trace`** | `capture_trace(text: str, tags: list[str] \| None = None)` | 在桌面 AI 对话中随手写入一条 `source="mcp"` 的个人闪念（`Trace`），即时进入本地 SQLite 记忆流。 |

---

## 快速开始与本地开发

### 环境前置要求

- **Python 3.12+** 与 [`uv`](https://docs.astral.sh/uv/)（用于核心引擎、单测与 MCP 服务）
- **Swift 6.0 / Xcode**（可选，仅在构建或预览 `EngramClient` 双端原生包时需要）
- **任意 OpenAI 兼容模型 API Key**（可选，支持 OpenAI / OpenRouter / DeepSeek / Qwen / 本地 Ollama）

> [!TIP]
> **零密钥离线预览模式**：未在 `.env` 中配置 `ENGRAM_LLM_API_KEY` 时，Engram 依然完整支持原迹入库、手动印迹与版本替换、`GET /v1/engrams/{id}/lineage` 演化链回溯、白盒检索预览（`llm_used: false`）、全部单元测试以及离线评测基准。

### 1. 安装依赖并启动 `engram-core`

```bash
git clone <your-repo-url> engram
cd engram

cp .env.example .env
# 按需编辑 .env 配置 ENGRAM_LLM_BASE_URL / ENGRAM_LLM_API_KEY / ENGRAM_CHAT_MODEL

# 安装核心依赖与开发测试工具（如需提前安装 sqlite-vec 可追加 --extra vec）
uv sync --extra dev

# 启动 FastAPI 服务（默认监听 http://127.0.0.1:8765，API 文档位于 /docs）
uv run engram-server
```

<details>
<summary>核心环境变量一览（详见 <code>.env.example</code> 与 <code>src/engram_core/config.py</code>）</summary>

| 环境变量 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `ENGRAM_HOST` | `127.0.0.1` | FastAPI 监听地址 |
| `ENGRAM_PORT` | `8765` | FastAPI 监听端口 |
| `ENGRAM_DB_PATH` | `./data/engram.db` | 单文件 SQLite 数据库路径（自动建表并开启 WAL 模式） |
| `ENGRAM_API_TOKEN` | `""`（空） | 可选静态 Bearer Token，用于局域网 / Tailscale / 个人服务器鉴权 |
| `ENGRAM_LLM_BASE_URL` | `https://api.openai.com/v1` | OpenAI 兼容协议接口地址（兼容 OpenRouter / DeepSeek / Qwen / Ollama） |
| `ENGRAM_LLM_API_KEY` | `""` | LLM 密钥；留空或保持 `sk-replace-me` 时自动运行离线预览模式 |
| `ENGRAM_CHAT_MODEL` | `gpt-4.1-mini` | `DiscussionAgent` 对话与工具调用模型 |
| `ENGRAM_EXTRACT_MODEL` | `gpt-4.1-mini` | `MemoryExtractor` 印迹提炼与冲突消解模型 |
| `ENGRAM_EMBEDDING_MODEL` | `text-embedding-3-small` | 混合向量检索阶段使用的 Embedding 模型标识 |

</details>

### 2. 构建与集成 Apple 原生客户端（`EngramClient`）

```bash
cd apps/EngramClient
swift build
```

你也可以直接在 Xcode 中打开 [apps/EngramClient/Package.swift](./apps/EngramClient/Package.swift) 预览 `EngramWorkspaceView`，或将其作为 Local Swift Package 引入 iOS / macOS Multiplatform App Target（完整集成指南见 [apps/EngramClient/README.md](./apps/EngramClient/README.md)）。

### 3. 运行单元测试、代码检查与离线评测

```bash
# 运行全部核心存储、版本演化链与 API 端到端单测
uv run pytest

# 运行 Ruff 代码风格与静态检查
uv run ruff check src tests eval

# 运行时间线重放离线评测基准
uv run python eval/run_eval.py
```

---

## 离线评测基准

`engram-eval`（位于 [eval/](./eval/README.md)）采用**时间线事件重放（Timeline Replay）**范式验证记忆内核在真实演进场景下的检索准确性与证据完整性。每个样本（[eval/sample_cases.jsonl](./eval/sample_cases.jsonl)）在独立的临时 SQLite 实例中按时间戳重放 `ADD` / `SUPERSEDE` 序列，并从四个维度进行自动化校验：

| 评测维度 | 核心考核目标 | 验证信号 |
| :--- | :--- | :--- |
| **`temporal_update`** | 观点多次改口后的时序一致性 | 常规提问只命中最新 `active` 印迹（排除已过期陈述）；时间演化提问准确触发 `temporal_intent_detected = true` 并还原新旧演进链 |
| **`provenance_readback`** | 压缩摘要丢失细节时的原话可溯源性 | 召回印迹绑定的 `source_trace_ids` 能精确回查到原话中的关键数字、扩展名与原始语境 |
| **`cross_week_synthesis`** | 跨周期零散灵感的主题关联能力 | 跨越数周、用词迥异但语义互补的闪念能否被召回并串联 |
| **`noise_resistance`** | 日常低信息量碎碎念的抗干扰能力 | 混入大量日常情绪噪音时，检验 Gatekeeper 过滤效率与有效召回信噪比 |

运行当前基线检查：

```bash
uv run python eval/run_eval.py
```

---

## 项目目录结构

```text
engram/
├── README.md                                  # 中文主页文档
├── README_EN.md                               # English Documentation
├── LICENSE                                    # MIT 开源许可证
├── pyproject.toml                             # Python 项目配置、依赖组与 CLI 入口（engram-server / engram-mcp）
├── .env.example                               # 服务与 LLM 环境变量模板
├── docs/
│   ├── ARCHITECTURE.md                        # 系统架构设计、SQLite 表结构与演化状态流转
│   └── assets/
│       ├── banner.svg                         # 项目顶部视觉横幅
│       └── lifecycle.svg                      # 四阶段端云记忆生命周期架构图
├── src/engram_core/                           # Python 记忆与 Agent 核心引擎
│   ├── api.py                                 # FastAPI REST 接口与 Bearer 鉴权
│   ├── mcp_server.py                          # 本地 MCP 2.0 Server（search_engrams / get_engram_lineage / capture_trace）
│   ├── config.py                              # Pydantic Settings 环境配置管理
│   ├── models.py                              # 领域模型（Trace / Engram / Synapse / Echo / MemorySnapshot）
│   ├── storage/
│   │   ├── schema.sql                         # SQLite 表定义与 FTS5 同步触发器
│   │   └── db.py                              # EngramDB：WAL 事务、原子 SUPERSEDE、版本链遍历与双语检索
│   └── agent/
│       ├── llm.py                             # 轻量异步 OpenAI 兼容客户端（httpx）
│       ├── extractor.py                       # MemoryExtractor：NOOP / ADD / SUPERSEDE 决策与 Echo 生成
│       ├── retriever.py                       # MemoryRetriever：时间演化意图路由与 read_raw_trace 工具定义
│       └── loop.py                            # DiscussionAgent：两阶段白盒召回与自主原话回读循环
├── apps/EngramClient/                         # Swift 6.0 Multiplatform 双端共享包（iOS & macOS）
│   ├── Package.swift                          # SwiftPM 清单（iOS 18+ / macOS 15+，支持 iOS/macOS 26 FoundationModels）
│   ├── README.md                              # Xcode 集成说明
│   └── Sources/EngramClient/
│       ├── EdgeTriageService.swift            # FoundationModels @Generable 端侧预处理与启发式降级
│       ├── EngramAPIClient.swift              # 离线优先队列（offlineQueue）与 HTTP 同步 Actor
│       ├── Models.swift                       # Swift 端到端数据协议模型
│       └── Views/EngramWorkspaceView.swift    # 三合一极简工作台（Capture / Discuss / 白盒印迹透视抽屉）
├── eval/                                      # 离线评测基准（engram-eval）
│   ├── README.md                              # 四维评测说明
│   ├── run_eval.py                            # 时间线重放评测运行脚本
│   └── sample_cases.jsonl                     # 演化与溯源基准用例集
└── tests/
    └── test_storage_and_api.py                # 存储演化链、原子替换与离线 API 端到端测试
```

---

## 发布路线图

Engram 按核心架构能力分阶段演进，保持小而精的单体内核边界：

### `v0.1 Foundation` *(当前版本)*

- [x] 单文件 SQLite（`WAL` + `FTS5`）四实体双时间轴存储底座（`Trace` / `Engram` / `Synapse` / `Echo`）
- [x] 原子级 `SUPERSEDE` 演化替换事务与双向 `v1 → vN` 版本链溯源（`GET /v1/engrams/{id}/lineage`）
- [x] 结构化印迹提取器（`MemoryExtractor`：`NOOP` / `ADD` / `SUPERSEDE`）与两阶段白盒召回 + `read_raw_trace` 原话回读循环
- [x] FastAPI 核心服务、原生 MCP 2.0 Server（`engram-mcp`）、Swift 6 `EngramClient`（`FoundationModels` `@Generable` + 离线队列）与基线 `engram-eval`

### `v0.2 Hybrid Vector & Reranking`

- [ ] 集成 `sqlite-vec` 稠密向量索引（`uv sync --extra vec`），构建 **FTS5 BM25 + Vector + 时间衰减/版本状态** 混合重排管线
- [ ] `POST /v1/chat` 原生 SSE 流式输出（逐步推送 `memory_snapshot`、`tool_call` 状态与增量回复）
- [ ] 客户端白盒抽屉升级：可视化 `v1 → v2` 版本 Diff 时间轴与一键展开原话溯源卡片
- [ ] 扩充多领域 `engram-eval` 基准集，补充 Full History / Naive RAG / Engram 消融对比指标（准确率、Token 成本、P95 延迟）

### `v0.3 Proactive Echo & System Intents`

- [ ] 独立异步 `Echo` 后台调度器与跨主题 `Synapse` 自动联结发现（捕捉跨周张力与互补灵感）
- [ ] 深度系统级闪记入口：iOS Action Button / App Intents 语音直录（Speech / WhisperKit）与 macOS `MenuBarExtra` 全局快捷键（`⌥ + Space`）悬浮窗
- [ ] 面向个人自托管场景的端到端加密同步与 Tailscale / LAN 一键连接预设

---

## 开源协议

本项目基于 [MIT License](./LICENSE) 开源。欢迎通过 Issue 与 Pull Request 共同打磨面向个人长期思考的时间演化记忆基础设施。
