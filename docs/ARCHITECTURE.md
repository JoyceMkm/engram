# Engram（印迹）系统架构设计说明书

## 1. 设计哲学与边界（Scope Razor）

Engram 聚焦于**个人闪念捕获与长期演化记忆**。为了保证架构纯粹、个人长期自用零运维负担，严格遵循以下取舍：

1. **零重基建单体存储**：全部服务端状态收敛于单个 `SQLite` 文件（开启 `WAL` 并发读写模式，结合 `FTS5` BM25 全文索引与 `sqlite-vec` 向量索引），不引入 Postgres / Milvus / Neo4j / Redis。
2. **端云算力明确分工**：
   - **端侧（iOS / macOS 原生层）** 负责“快与省”：离线语音转写、口语顺滑、微标签提取、离线暂存队列，以及判断是否值得触发云端记忆整理的 **Gatekeeper**。
   - **核心层（Python `engram-core`）** 负责“深与准”：结构化印迹提炼、新旧想法版本演化与冲突消解、混合检索重排、按需回读原话（`read_raw_trace`）以及异步回响（`Echo`）发现。
3. **事实与认知分离（Trace vs. Engram）**：原始记录（`Trace`）永远只增不改；提炼出的认知/计划/偏好（`Engram`）通过时间版本链演化，任何一条印迹都必须能一键回溯到支撑它的原话。

---

## 2. 端到端数据流转架构

```mermaid
flowchart TD
    subgraph Edge["Apple 端侧 (iOS & macOS SwiftUI)"]
        Input["语音闪记 / 短文本输入"] --> Speech["端侧转写 (Speech / WhisperKit)"]
        Speech --> Triage["端侧预处理 (FoundationModels @Generable)<br/>去水词 · 微标签 · Gatekeeper 路由"]
        Triage --> Queue["本地离线队列 (Offline-First Queue)"]
    end

    subgraph Core["Python 记忆与 Agent 内核 (engram-core)"]
        Queue -- "POST /v1/traces" --> TraceStore[("SQLite: traces + traces_fts")]
        TraceStore -- "worth_extracting = true" --> Extractor["印迹抽取与版本消解器<br/>(ADD / SUPERSEDE / LINK)"]
        Extractor --> EngramStore[("SQLite: engrams + synapses")]
        EngramStore --> EchoWorker["异步回响检测器 (Echo Spark)"]
        EchoWorker --> EchoStore[("SQLite: echoes")]

        ChatReq["POST /v1/chat (讨论请求)"] --> Retriever["混合检索器<br/>(FTS5 BM25 + Vector + 版本/时间重排)"]
        EngramStore --> Retriever
        Retriever --> AgentLoop["Agent Loop (带白盒记忆快照)"]
        AgentLoop -- "摘要细节不足时调用 read_raw_trace" --> TraceStore
    end

    subgraph Ecosystem["桌面生产力出口"]
        EngramStore --> MCP["内置 MCP Server (engram-mcp)"]
        TraceStore --> MCP
        MCP --> IDE["Cursor / Claude Code / 桌面 AI"]
    end
```

---

## 3. 三层记忆模型与 SQLite 表结构

数据库定义位于 `src/engram_core/storage/schema.sql`，核心由 5 张基础表和 1 张 `FTS5` 虚拟表组成：

### 3.1 `traces`（原迹表 —— 不可变事实流）
保存用户每一次随口录下或写下的原始闪念及端侧预处理元数据：
- `id` (`TEXT PRIMARY KEY`): `trc_<uuid>`
- `raw_text` (`TEXT NOT NULL`): 原始转写或输入文本（永不覆写）
- `clean_text` (`TEXT`): 端侧去水词/顺滑后的文本
- `source` (`TEXT`): `ios_voice` | `ios_text` | `macos_hotkey` | `mcp`
- `edge_tags_json` (`TEXT`): 端侧模型秒打的标签数组（如 `["架构选型", "Agent系统"]`）
- `worth_extracting` (`INTEGER`): 端侧 Gatekeeper 标记是否需要深度提炼印迹（`1` 或 `0`）
- `captured_at` / `created_at` (`TEXT`): ISO-8601 时间戳（支持离线补传保留真实记录时间 `captured_at`）

### 3.2 `engrams`（印迹表 —— 带时间版本链的认知单元）
从一条或多条 `traces` 中提炼出的原子化陈述（观点、目标、计划、长期偏好、项目构想）：
- `id` (`TEXT PRIMARY KEY`): `eng_<uuid>`
- `kind` (`TEXT NOT NULL`): `idea`（灵感构想）| `plan`（计划目标）| `preference`（个人偏好）| `belief`（观点认知）
- `topic` (`TEXT NOT NULL`): 归属主题域（如 `"存储引擎演进"`、`"架构选型"`），加速同主题冲突检测
- `statement` (`TEXT NOT NULL`): 规范化、可独立理解的一句话印迹陈述
- `status` (`TEXT NOT NULL`):
  - `active`: 当前生效的最新认知
  - `superseded`: 已被更新的想法替代（保留在演化历史中，默认不作为当前偏好注入，但在询问“我之前的想法是怎么变的”时可被唤醒）
  - `archived`: 用户手动停用或归档
- `superseded_by` (`TEXT REFERENCES engrams(id)`): 指向替代它的新印迹 ID
- `evolved_from` (`TEXT REFERENCES engrams(id)`): 指向上一版印迹 ID，构成双向可追溯的思想演化链
- `source_trace_ids_json` (`TEXT NOT NULL`): 支撑该印迹的 `trace.id` 列表（原文溯源凭据）
- `confidence` (`REAL`): 提取置信度
- `valid_from` / `valid_until` (`TEXT`): 双时间轴生效区间

### 3.3 `synapses`（联结表 —— 印迹间的轻量语义图）
连接不同主题或跨周期的两条印迹：
- `source_engram_id`, `target_engram_id`
- `relation` (`TEXT`): `supports`（互补支撑）| `tensions`（存在张力/矛盾）| `extends`（延伸细化）
- `note` (`TEXT`): 一句话解释两者为何关联

### 3.4 `echoes`（回响卡片表 —— 主动思维碰撞）
当新入库的闪念与历史印迹产生跨时间呼应或张力时，后台生成的待讨论卡片：
- `id` (`TEXT PRIMARY KEY`): `ech_<uuid>`
- `trigger_trace_id` (`TEXT`): 触发本次回响的新闪念
- `related_engram_ids_json` (`TEXT`): 关联的历史旧印迹 ID 列表
- `prompt_question` (`TEXT`): 抛给用户的启发式追问（例如：*“你两周前担心做客户端会分散精力，今天想到了用极薄 SwiftUI 配合 Python 内核，要把这两条合并为你的技术选型结论吗？”*）
- `status` (`TEXT`): `unread` | `discussed` | `dismissed`

---

## 4. 关键机制设计

### 4.1 想法改口与演化消解（Temporal Superseding）
当新 `Trace` 进入 `Extractor` 时：
1. 先按新闪念的关键词与主题词检索当前 `status = 'active'` 的相关旧 `Engram`（Top-8）。
2. 将「新原话 + 相关活跃旧印迹」一并交给提取模型，要求输出结构化决策动作：
   - `NOOP`: 纯情绪宣泄或已有印迹完全覆盖；
   - `ADD`: 全新的独立想法或偏好；
   - `SUPERSEDE(target_engram_id)`: 用户想法发生改变、修正或推进（在同一 SQLite 事务中将旧印迹标为 `superseded`、写入 `valid_until` 与 `superseded_by`，并插入带 `evolved_from` 的新印迹）。

### 4.2 白盒检索 + `read_raw_trace` 原文回读工具
对话回答遵循**“摘要进上下文，细节按需查原话”**的两阶段设计：
1. **第一阶段（确定性混合预检索）**：检索相关 `active` 印迹（当用户问题包含“以前/之前/怎么变”等时间演化意图时，连同 `superseded` 演化链一并召回），生成本轮**白盒记忆快照（`MemorySnapshot`）**返回给前端抽屉展示。
2. **第二阶段（Agentic Readback Tool）**：每条注入上下文的印迹都附带 `source_trace_ids`。若印迹摘要不足以回答细节问题，模型可主动调用 `read_raw_trace(trace_id)` 工具读取当时的完整原话，再给出有据可查的回复。

---

## 5. 双端通信 API 契约（REST + SSE）

| 方法与路径 | 用途 | 核心请求/响应字段 |
| :--- | :--- | :--- |
| `GET /health` | 服务健康与统计检查 | 返回 `trace_count`、`active_engram_count`、`unread_echo_count` |
| `POST /v1/traces` | 提交一条闪记（支持离线队列批量/补传） | 输入 `raw_text`, `clean_text`, `edge_tags`, `worth_extracting`, `captured_at`；可同步或后台触发印迹提取 |
| `GET /v1/traces` | 分页浏览闪念时间流或全文搜索 | 支持 `?q=` FTS5 搜索与 `?limit=` |
| `GET /v1/engrams` | 查看当前生效或历史演化的印迹 | 支持 `?status=active` / `all`、`?topic=` |
| `GET /v1/engrams/{id}/lineage` | 查看某条印迹的完整前后演化链与支撑原话 | 返回 `lineage`（`v1 -> v2 -> v3`）及关联 `traces` |
| `POST /v1/chat` | 与 Engram 讨论（返回回答 + 本轮唤醒的白盒记忆快照） | 返回 `reply`, `recalled_engrams`, `inspected_trace_ids`（及 SSE 流式事件） |
| `GET /v1/echoes` | 获取待讨论的主动回响卡 | 返回 `unread` 状态的 `Echo` 卡片列表 |

---

## 6. 离线评测基准（`engram-eval`）

评测集采用时间线事件重放（Timeline Replay）范式，每道评测样本由一段按时间排序的 `traces` 序列与若干测试问题组成，重点考核四项指标：
1. **Temporal Update Accuracy（改口更新准确率）**：想法多次变更后，能否准确按最新意图作答，同时在被问及心路历程时还原旧版本。
2. **Provenance Recall（原话细节回查率）**：当浓缩印迹丢失具体数字/书名/人名时，Agent 是否懂得调用 `read_raw_trace` 找回细节。
3. **Cross-Week Synthesis（跨周期串联度）**：能否把相隔数周的两条零散灵感关联起来。
4. **Token & Latency Efficiency（上下文成本比）**：对比 `Full-History` 直塞的 Token 节省比例。
