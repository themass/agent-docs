# DeepTutor — 实体模型、时序与模块深潜

> **设计原理（图表为主，推荐先读）**：[DESIGN_THINKING_SERIES.md](./DESIGN_THINKING_SERIES.md)  
> **本文档定位**：字段级 / 函数级深潜，含模块锚点。  
> **配套**: [PART1](./ARCHITECTURE_PART1.md) · [WALKTHROUGH](./CORE_RUNTIME_WALKTHROUGH.md)
> **源码基线**：DeepTutor `1284116f9`（v1.7.4-1，核查 2026-12-03）  

---

## 导读：阅读顺序

| 你想搞清… | 跳转 |
|-----------|------|
| `UnifiedContext` 有哪些字段 | [§2.1](#21-unifiedcontext单-turn-输入) |
| WS 消息类型 | [§12.1 unified_ws](#121-unified_ws-传输层) |
| `start_turn` 到落库 | [§12.2 TurnRuntimeManager](#122-turnruntimemanager-全生命周期) |
| Chat 单轮怎么 loop | [§12.6 AgentLoop](#126-agentloop-轮次状态机) |
| 工具怎么并行派发 | [§12.7 dispatch_tool_calls](#127-dispatch_tool_calls) |
| Research 与 Chat 差异 | [§5](#5-chat-vs-research-两套-loop) + [§12.11](#1211-run_agentic_loop--labelprotocol) |
| 记忆 L1/L2/L3 | [§12.12 MemoryStore](#1212-memorystore-三层) |

---

## 完整目录

**第一篇 实体模型** — §1–5  
**第二篇 端到端时序** — §6–10  
**第三篇 模块深潜** — §12（12.1–12.13）  
**第四篇 JSON 实例** — §11

---

# 第一篇 实体模型

## 1. 实体总览与分层

> **与 PART1 §1.2 对齐**：全栈 classDiagram 见 [ARCHITECTURE_PART1.md §1.2.2–1.2.3](./ARCHITECTURE_PART1.md#122-全栈实体全景客户端--运行时--服务)；本节为字段级速查与时序锚点。

```mermaid
flowchart TB
    subgraph Transport["传输层"]
        WS[unified_ws router]
        CLI[deeptutor_cli / DeepTutorApp]
        DESK[apps/desktop]
    end
    subgraph Runtime["运行时"]
        TRM["TurnRuntimeManager<br/>55 行门面"]
        TE["TurnEngine<br/>runtime/turn_engine.py:11"]
        OR[ChatOrchestrator]
        SB["StreamBus<br/>runtime/stream_bus.py:32"]
        MOD["ModuleCatalog<br/>modules/catalog.py"]
    end
    subgraph Capability["能力层 L2"]
        CHAT[ChatCapability]
        RES[ResearchCapability]
        SUB[其他 TurnCapability<br/>合计 11 个 turn capability / 15 个 loop capability]
    end
    subgraph Agent["Agent 层"]
        AL[AgentLoop]
        RAL[run_agentic_loop + LabelProtocol]
    end
    subgraph Tool["工具层 L1"]
        TR[ToolRegistry]
        BT[BaseTool plugins]
    end
    subgraph Persist["持久化"]
        SS[SessionStore]
        MS[MemoryStore L1/L2/L3]
    end
    WS --> TRM
    DESK --> WS
    CLI --> OR
    TRM --> TE --> OR
    MOD --> OR
    OR --> CHAT
    OR --> RES
    CHAT --> AL
    RES --> RAL
    AL --> TR
    RAL --> TR
    TRM --> SS
    AL --> SB
    TRM --> SB
```

**不变量**：

- 所有消费者最终都经 `TurnEngine.execute()` → `ChatOrchestrator.handle(UnifiedContext)`。差别在**外面套几层**：WS 与 CLI/SDK 都走 `TurnRuntimeManager.start_turn`（`DeepTutorApp.start_turn` `app/service.py:113` → `runtime.start_turn`；`deeptutor run <cap>` 也是同一个 `run_turn_and_render`），因此都有 `turn_events` 持久化；**只有 Partners（`services/partners/runtime.py:558`）与 cron（`services/cron/executor.py:186`）绕过 TurnRuntime**，自建 `UnifiedContext` 后直接吃 `TurnEngine` 的事件流，自己攒 `turn_events`。
- `ChatOrchestrator` 的实例化点只有 `runtime/turn_engine.py:22-28`（惰性 import）与测试；没有任何产品入口直接 new 它 —— 旧文档「CLI 可跳过 TurnRuntime 直接 `orchestrator.handle`」在现行源码里 **不成立**。
- **流式真相** = `StreamEvent`（带 `seq`）；**对话真相** = `messages` 表；**回合元数据** = `turns` + `turn_events`。
- **capability/tool 的存在性由 manifest 决定**（`modules/manifests/*.json` → `modules/catalog.py`），不是启动期硬注册；`modules/catalog.py` 同时驱动打包、运行时装配与前端导航。

---

## 2. 核心实体字段表

### 2.1 `UnifiedContext`（单 Turn 输入）

`core/context.py:100`（dataclass），字段声明在 `:144-164`：

| 字段 | 类型 | 含义 |
|------|------|------|
| `session_id` | `str` | 会话 ID；空则 orchestrator 生成 UUID |
| `user_message` | `str` | 当前用户文本 |
| `conversation_history` | `list[dict]` | OpenAI 格式历史（ContextBuilder 产出） |
| `enabled_tools` | `list[str] \| None` | L1 工具开关；`None`=未指定，`[]`=全关 |
| `allowed_builtin_tools` | `list[str] \| None` | 内置 auto-mount 工具白名单；`None`=不门控（product chat），partners 用它按 companion 拒绝内置 |
| `active_capability` | `str \| None` | L2 能力名；默认 `chat` |
| `knowledge_bases` | `list[str]` | RAG KB |
| `attachments` | `list[Attachment]` | 附件 |
| `config_overrides` | `dict` | 温度、模型、预算等 |
| `language` | `str` | `en` / `zh`（UI 与回答语言） |
| `memory_context` | `str` | 注入 system 的记忆快照（最新 runtime-context 快照） |
| **`learning_journal_context`** | `str` | **新增**：任务与 handoff 快照（turn 开始时取）→ system 的 `learning_journal` 块 |
| `persona_context` | `str` | Persona 指令（必须从第一个 token 起塑造语气，故 eager 注入） |
| **`sidebar_context`** | `str` | **新增**：隔离侧栏导师的高优先 grounding（例如另一会话里选中的原文段落） |
| `skills_manifest` | `str` | Skills 清单块（每能力一行 + `always` skill 全文） |
| `source_manifest` | `str` | 附件 source 纯文本清单；喂 `read_source` |
| **`runtime`** | `TurnRuntimeContext` | **新增**：不可序列化的私有执行状态（见下） |
| **`interaction`** | `InteractionState` | **新增**：loop ↔ 交互工具的可变状态 |
| **`capability_output`** | `CapabilityOutput` | **新增**：capability 发布的结构化终态输出 |
| **`extension_state`** | `dict[str, dict]` | **新增**：每个 loop extension 的独立可变命名空间（经 `context.extension(ns)`，`:166`） |
| `metadata` | `dict` | 可序列化的兼容字段。**新的可变扩展状态必须放 `extension_state`**，不要再往 metadata 里塞（docstring 明说） |

配套类型（同文件）：

| 类型 | 行 | 关键字段 |
|------|----|----------|
| `Attachment` | `:17` | `type/url/base64/filename/mime_type/id/extracted_text` + **`historical`**、**`source_message_id`**（见 §2.2） |
| `WorkspaceRuntimeContext` | `:43` | `workspace_id/root/output_dir/logical_output_dir/security_level/instructions`（frozen；物理路径**绝不**进 model messages / 持久化 metadata / 公开 URL） |
| `TurnRuntimeContext` | `:59` | `loop_extensions/turn_id/wait_for_user_reply/drain_user_inputs/provider_response_state/model_history/model_turn/previous_model_turn/subagent_consult_budget/consult_partner_id/partner_discussion_group_id/answer_by/min_loop_rounds/workspace` |
| `InteractionState` | `:83` | `end_loop: bool`、`user_answers: list[dict]` |
| `CapabilityOutput` | `:91` | `agent_output`、`event_metadata`、`answer_published` |

> `model_history` / `model_turn` / `previous_model_turn` 是 **模型私有历史**，与展示历史分开：非 loop capability 与公开 API 保持自己的视图。`drain_user_inputs` 让 loop 在步骤之间读取「本轮运行时 learner 又发的消息」。

### 2.2 `Attachment`

| 字段 | 说明 |
|------|------|
| `type` | `image` / `file` / `pdf` |
| `url`, `base64`, `filename`, `mime_type` | 载荷 |
| `id` | 稳定 id；同时作为 AttachmentStore 里保存原始字节的目录段 |
| `extracted_text` | 二进制文档（PDF/DOCX/XLSX/PPTX）的纯文本渲染，供前端预览「LLM 看到了什么」 |
| `historical` | `True` = 这条图片**不是**本轮上传，而是从同会话早先消息重新挂上（#2632）；多模态层据此标注，避免模型当新上传 |
| `source_message_id` | 附件原始所属消息 id；本轮上传为空 |

### 2.3 `StreamEvent`

| 字段 | 说明 |
|------|------|
| `type` | `StreamEventType` 枚举 |
| `source` | 产出方（`chat`、`rag`、`orchestrator`…） |
| `stage` | 子阶段 |
| `content` | 文本载荷 |
| `metadata` | 结构化扩展（`call_id`、`turn_terminal`、`call_kind`、`assistant_content_offset`…） |
| `session_id`, `turn_id` | 关联（由 runtime 适配器补齐，见 §12.9） |
| `seq` | 单 turn 内单调递增 —— **由 `TurnLifecycle._publish_live_event` 赋值**（`services/session/turns/lifecycle.py:700-715`），不是 StreamBus |
| `timestamp` | Unix 秒 |

`StreamEventType` 全集（`core/stream.py:17-33`，共 15 个）：`STAGE_START`, `STAGE_END`, `THINKING`, `OBSERVATION`, `CONTENT`, `TOOL_CALL`, `TOOL_RESULT`, `PROGRESS`, `SOURCES`, `RESULT`, `ERROR`, `SESSION`, `SESSION_META`, `DONE`, `WAIT_FOR_INPUT`。字段声明在 `core/stream.py:38` 起，未变。

源码：`deeptutor/core/stream.py`（事件模型）+ `deeptutor/runtime/stream_bus.py`（总线）。

### 2.4 `_TurnExecution`（进程内）

定义在 **`services/session/_turn_runtime_shared.py:1467`**（不在 `turn_runtime.py` —— 门面只剩 55 行组合）：

| 字段 | 说明 |
|------|------|
| `turn_id`, `session_id`, `capability`, `payload` | 标识 + WS/HTTP 原始请求 dict |
| `task` | `asyncio.Task` 跑 `_run_turn` |
| `awaiting_user_reply` | 是否停在 `ask_user` 等回复：**停等期间仍持有资源（尤其 mastery path lease）但不干活**，因此另一个 turn 可以接手 |
| `subscribers: list[_LiveSubscriber]` | 实时 WS 订阅队列（`_LiveSubscriber` `:1462`，只有一个 `queue` 字段） |
| `events` / `persisted_events` | 内存缓冲 / 已落盘前缀 |
| `next_seq` | 事件序号游标（默认 1） |
| `flush_lock` / `flush_task` | 落盘串行化 + 周期性 flush（`_flush_live_prefix`，250ms 节奏） |
| `events_persisted` / `events_flushed` | 落盘状态位 |
| `lease: TurnLease \| None` | **新增**：`runtime/coordination/types.py:45`，带 `fencing_token`（`:49`）—— 旧版靠「孤儿 turn 修复」，现在靠租约 + fencing |
| `coordination_task` / `lease_lost` / `shutdown_requested` | 协调心跳、租约丢失、优雅停机 |

六个 turn 服务共享的进程内字典（在 `TurnLifecycle.__init__`，`turns/lifecycle.py:35`）：`_executions`、`_reply_queues`、`_inboxes`（`TurnInbox`，`turns/inbox.py:17`）。

### 2.5 `BaseCapability` / `BaseTool`

| 层级 | 基类 | 注册 | 执行入口 |
|------|------|------|----------|
| L2 | **`TurnCapability`**（`core/capability_protocol.py:46`） | `CapabilityRegistry.load_builtins()`（`runtime/registry/capability_registry.py:85`）读 manifest | `async def run(context: UnifiedContext, stream: StreamBus)` |
| L2′ | **loop capability**（`capabilities/registry.py`） | manifest 的 `loops` 段 | 挂工具/prompt block，不自己 `run()` |
| L1 | `BaseTool`（`core/tool_protocol.py`） | `ToolRegistry.load_builtins()`（`runtime/registry/tool_registry.py:58`） | `async def execute(**kwargs) -> ToolResult` |

`BaseCapability` **只是弃用别名**：`core/capability_protocol.py:85-93` 的 `__getattr__` 转发，注释写明「BaseCapability is deprecated; use TurnCapability. It will be removed in v3.」。新代码写 `TurnCapability`。

`CapabilityManifest` 字段（manifest 里的 `manifest` 子对象）：`name`, `description`, `stages[]`, `tools_used[]`, `cli_aliases[]`；类型侧另有 `class_path` 与 `config_model`（`runtime/request_contracts.py:*RequestConfig`）。

`compose_enabled_tools()`（`agents/_shared/tool_composition.py:192`）根据 `enabled_tools` + `ToolMountFlags`（`:163`）合并最终工具面；capability 的 `owned_tools` 只是**加**，`exclusive=True`（知识类 capability）才反过来只留 owned + `ask_user` 地板。

### 2.6 编排层关键方法（源码签名）

| 类 | 方法 | 文件:行 |
|----|------|---------|
| `TurnRuntimeManager`（门面） | 继承六个服务，自身无方法体 | `services/session/turn_runtime.py:26` |
| `TurnRequestPreparer` | `start_turn(payload, *, replace_assistant_message_id=None, persist_llm_selection_only=False) -> (turn_dict, first_event)` | `turns/request_preparer.py:182` |
| | `regenerate_last_turn(...)` | `turns/request_preparer.py:1014` |
| `TurnExecutor` | `_run_turn(execution)` | `turns/executor.py:143` |
| `TurnLifecycle` | `subscribe_turn(turn_id, after_seq=0)` | `turns/lifecycle.py:382` |
| | `cancel_turn(turn_id) -> bool` | `turns/lifecycle.py:311` |
| | `submit_user_reply(...)` / `deliver_user_input(...)` | `turns/lifecycle.py:353` / `:331` |
| | `has_live_execution(turn_id)` / `close(drain_timeout_seconds=…)` | `turns/lifecycle.py:113` / `:75` |
| `TurnContextAssembler` | 组装 `UnifiedContext`（history / memory / attachments / workspace） | `turns/context_assembler.py:11` |
| `LearningTurnAdapter` | mastery 卡片答案打分、path lease、模式切换 | `turns/learning_adapter.py:22` |
| `SessionTitleService` | 标题生成 | `turns/title_service.py:25` |
| `TurnEngine` | `execute(context) -> AsyncIterator[StreamEvent]`（惰性构造 `ChatOrchestrator`） | `runtime/turn_engine.py:11` / `:18`；单例 `get_turn_engine()` `:36` |
| `ChatOrchestrator` | `handle(context) -> AsyncIterator[StreamEvent]`；`list_tools()` / `list_capabilities()` | `runtime/orchestrator.py:54` |
| `StreamBus` | `emit(event)`, `subscribe()`, `close()`；`stage(name)`；`wait_for_input(prompt)` | `runtime/stream_bus.py:32` |
| | `register_bus(turn_id, bus)` / `unregister_bus(turn_id)` | `runtime/stream_bus.py:408` / `:413`（调用点 `runtime/orchestrator.py:148` / `:229`） |
| `AgentLoop` | `run() -> None`；`_run_loop()`, `_call_llm()`, `_forced_finish()` | `agents/loop/agent_loop.py:173` |
| `SQLiteSessionStore` | `ensure_session` `:1432`；`begin_turn` `:1573`（`create_turn` 是薄封装 `:1593`）；`append_turn_event` `:1884` / `append_turn_events` `:1888`；`get_events(turn_id, after_seq=0)` `:1924`；`transition_turn` `:1741`；`update_turn_status` `:1763`；`list_active_turns(session_id)` `:1655`；`add_message` `:2178`；`get_messages_for_context(leaf_message_id?)` `:2965` | `services/session/sqlite_store.py` |
| `ContextBuilder` | `build(session_id, llm_config, ...) -> ContextBuildResult` | `services/session/context_builder.py:292` / `:629` |

### 2.7 `DispatchOutcome` / `ToolResult`（工具层）

| 类型 | 关键字段 | 语义 |
|------|----------|------|
| `ToolResult`（`core/tool_protocol.py:167`） | `content`, `sources`, `pause_for_user`, `terminate_turn` | 单工具返回；`pause_for_user` 触发 ask_user |
| `DispatchOutcome`（`runtime/agentic/tool_dispatch.py:104-124`） | `tool_messages`, `pause`, `terminate`, `sources` | 并行批聚合；第一个 pause 获胜 |
| `MAX_PARALLEL_TOOL_CALLS` | **15**（`tool_dispatch.py:53`；基线为 8） | 超出部分收「not-executed」结果，文案在 YAML `notices.too_many_tool_calls` |

`_provider_of(registry, tool_name)`（`tool_dispatch.py:716`）解析 `tool_provider` 标签，供 trace 区分 MCP / CLI app / 内置。

---

## 3. 持久化 ER（SQLite）

```mermaid
erDiagram
    sessions ||--o{ messages : contains
    sessions ||--o{ turns : has
    turns ||--o{ turn_events : streams
    sessions ||--o{ notebook_entries : optional
    messages ||--o{ messages : "parent_message_id branch"

    sessions {
        TEXT id PK
        TEXT title
        REAL created_at
        TEXT compressed_summary
        INT summary_up_to_msg_id
        TEXT preferences_json
    }
    messages {
        INT id PK
        TEXT session_id FK
        TEXT role
        TEXT content
        TEXT capability
        TEXT events_json
        TEXT attachments_json
        TEXT metadata_json
        INT parent_message_id
    }
    turns {
        TEXT id PK
        TEXT session_id FK
        TEXT capability
        TEXT status
        TEXT error
        REAL created_at
        REAL updated_at
        REAL finished_at
        INT last_seq
    }
    turn_events {
        INT id PK
        TEXT turn_id FK
        INT seq
        TEXT type
        TEXT source
        TEXT stage
        TEXT content
        TEXT metadata_json
        REAL timestamp
    }
```

**状态机**：`runtime/coordination/types.py:12` 的 `TurnStatus` = `queued` / `running` / `waiting_input` / `completed` / `failed` / `cancelled`；活跃集合 `ACTIVE_TURN_STATUSES = {queued, running, waiting_input}`（`sqlite_store.py:121`）。写入走 `begin_turn`（`:1573`）与 `transition_turn`（`:1741`），`update_turn_status`（`:1763`）是带 error 文本的终态便捷口。

失败原因有枚举：`TurnFailureCode`（`types.py:21`）= `worker_lost` / `lease_lost` / `coordination_unavailable` / `provider_error` / `internal_error` / `rejected` / `server_shutdown`。旧的「进程重启时 `_fail_orphan_running_turn` 把 stale running 标 failed」已换成**租约 + fencing token**：`TurnRecoveryService`（`runtime/coordination/recovery.py:16`）回收租约失效的 turn，停机文案见 `_INTERRUPTED_TURN_ERROR`（`services/session/_turn_runtime_shared.py:327`）。

**消息分支**：`parent_message_id` 非空时形成编辑树；regenerate 走新 sibling 分支。

---

## 4. 运行时对象关系

```mermaid
sequenceDiagram
    participant C as Client
    participant TRM as TurnRuntimeManager
    participant Store as SessionStore
    participant OR as ChatOrchestrator
    participant Cap as Capability
    participant Bus as StreamBus

    C->>TRM: start_turn(payload)
    TRM->>Store: ensure_session + begin_turn（acquire_turn lease）
    TRM->>TRM: spawn _run_turn task（turns/executor.py:143）
    TRM->>TE: get_turn_engine().execute(UnifiedContext)
    TE->>OR: ChatOrchestrator.handle(context)
    OR->>Bus: register_bus(turn_id)（orchestrator.py:148）
    OR->>Cap: capability.run(ctx, bus)
    Cap->>Bus: emit StreamEvents
    Bus->>TRM: subscriber + persist turn_events
    TRM-->>C: WS frames {seq, type, ...}
```

`StreamBus`：`deeptutor/runtime/stream_bus.py`（`class StreamBus:32`；`core/stream_bus.py` 已删除）— 单 turn 一个实例，关闭后 `unregister_bus`（`orchestrator.py:229` → `stream_bus.py:413`）。

---

## 5. Chat vs Research 两套 Loop

| | **Chat** `AgentLoop` | **Research** `run_agentic_loop` |
|--|----------------------|----------------------------------|
| 文件 | `agents/loop/agent_loop.py`（`class AgentLoop:173`） | `runtime/agentic/loop.py`（`run_agentic_loop:178`；`core/agentic/` 已删） |
| 协议 | OpenAI tool calls；round = narration 或 finish | 首行 **Label**（`THINK`/`TOOL`/…），`LabelProtocol:45` |
| 终止 | 无 tool 的 round = finish | `LabelProtocol.terminal` |
| Host | `AgenticLoopPipeline`（`agents/loop/pipeline.py:217`；`agents/chat/agentic_pipeline.py` 只是改名 shim） | `LoopHost` Protocol（`loop.py:84`），由 research pipeline 实现 |
| 暂停 | `ask_user` + `reply_queue` / `TurnInbox` | 依 capability 的 `PAUSE` label |
| 谁在用 | chat、deep_solve、reading、mastery、visualize… 共 15 个 loop capability | research（及其标签协议家族） |

> 可选第三套：**TypeScript 引擎** `packages/chat-engine` + `deeptutor/runtime/ts_engine/`（`DEEPTUTOR_CHAT_ENGINE=typescript[-native]`；`agents/loop/pipeline.py:446-452` 走 `run_native_turn`），语义靠 `agents/loop/native_seed.py` 与 Python 侧 YAML 对齐。

```mermaid
flowchart LR
    subgraph ChatPath["capability=chat"]
        ACP[AgenticChatPipeline]
        AL[AgentLoop._run_loop]
        ACP --> AL
    end
    subgraph ResearchPath["capability=research"]
        RP[ResearchPipeline]
        RAL[run_agentic_loop]
        LP[LabelProtocol]
        RP --> RAL
        LP --> RAL
    end
```

---

# 第二篇 端到端时序

## 6. 端到端时序 A：WebSocket start_turn → chat 工具轮

**场景**：用户问 *Explain backprop*，模型先 `rag_search` 再流式回答。

```mermaid
sequenceDiagram
    autonumber
    participant FE as Frontend WS
    participant TRM as TurnRuntimeManager
    participant Store as SQLiteStore
    participant CB as ContextBuilder
    participant OR as ChatOrchestrator
    participant Pipe as AgenticChatPipeline
    participant AL as AgentLoop
    participant LLM as LLM service
    participant RAG as rag tool（工具名 rag，不是 rag_search）

    FE->>TRM: start_turn {session_id, content, capability:chat}
    TRM->>Store: ensure_session + begin_turn(status=running)
    TRM->>TRM: coordinator.acquire_turn → TurnLease(fencing_token)
    TRM->>CB: build history（ContextBuilder）+ memory + persona + workspace
    CB-->>TRM: UnifiedContext
    TRM->>TE: get_turn_engine().execute(context)
    TE->>OR: ChatOrchestrator.handle(context) via async gen
    OR->>Pipe: ChatCapability.run
    Pipe->>AL: run loop (exploration budget N)
    AL->>LLM: round 1 + tools schema
    LLM-->>AL: tool_call rag_search
    AL-->>FE: TOOL_CALL / CONTENT (narration)
    AL->>RAG: execute
    RAG-->>AL: chunks
    AL-->>FE: TOOL_RESULT / SOURCES
    AL->>LLM: round 2 (messages + tool result)
    LLM-->>AL: text only (finish)
    AL-->>FE: CONTENT + call_role=finish
    AL-->>FE: RESULT
    Note over TRM: 两轮 narration/finish 的文本都进答案<br/>（call_kind=agent_loop_round）
    TRM->>Store: append_turn_events（批量 flush）
    TRM->>Store: add_message(完整答案)
    TRM->>Store: transition_turn / update_turn_status(completed)
    OR-->>FE: DONE
```

**AgentLoop 轮次语义**（文件头注释）：

1. 有 tool call 的 round → **narration**（commentary），循环继续；**这段文本留在答案里**  
2. 无 tool call 的 round → **finish**，循环结束  
3. 预算耗尽 → **settlement**（`MAX_SETTLEMENT_ROUNDS = 3`，`agents/loop/agent_loop.py:104`）→ settlement 用尽才强制无 tool 终轮  

> 「narration 只是前言、落库时丢掉」是 `541b7f4f1` 之前的语义；见 §12.6.3。

---

## 7. 端到端时序 B：同 Session 第二问

```mermaid
sequenceDiagram
    participant FE
    participant TRM
    participant Store
    participant AL as AgentLoop

    Note over Store: messages 含 turn1 user+assistant
    FE->>TRM: start_turn {content: "Give me a quiz"}
    TRM->>Store: get_messages_for_context（沿 parent_message_id 祖先链）
    TRM->>AL: conversation_history 含上轮
    AL->>AL: compose_enabled_tools（可能变化：capability_routing 自动路由 /<br/>「Give me a quiz」命中 route_explicit_quiz_request）
    AL-->>FE: stream + RESULT
    TRM->>Store: new user + assistant rows
```

`ContextBuilder` 负责压缩摘要边界：`sessions.compressed_summary` + `summary_up_to_msg_id`。

---

## 8. 端到端时序 C：regenerate 分支

```mermaid
sequenceDiagram
    participant FE
    participant WS as unified_ws
    participant RP as TurnRequestPreparer
    participant Store

    FE->>WS: {type: regenerate, session_id, overrides?}
    WS->>RP: regenerate_last_turn(session_id, overrides)（:1014）
    RP->>Store: get_active_turn → 有活跃 turn 直接 regenerate_busy
    RP->>Store: get_last_message(role=user) / get_last_message()
    Note over RP: 取 last_user.metadata.request_snapshot<br/>（overrides.replay_snapshot=true 时按其重放）
    RP->>Store: 删除尾部 assistant 消息
    RP->>RP: start_turn(persist_user_message=False, regenerate=True,<br/>regenerated_from_message_id=last_user.id,<br/>superseded_turn_id=previous_turn_id)
    RP->>Store: begin_turn + 新 assistant sibling
```

字段是 **payload 顶层**（`request_preparer.py:1238-1243`），不是 `config._regenerate`。config 层的 `_persist_user_message` / `_regenerate` 提取器仍在 `_turn_runtime_shared.py:1259` / `:1270`，只为兼容旧客户端；新路径不依赖它们。

---

## 9. 端到端时序 D：ask_user 暂停恢复

```mermaid
sequenceDiagram
    participant FE
    participant TRM
    participant AL as AgentLoop
    participant Q as reply_queue

    Note over TRM: _run_turn（turns/executor.py）建 reply_queue / TurnInbox
    TRM->>AL: context.runtime.wait_for_user_reply = <callable>（core/context.py:64）
    AL->>AL: ask_user tool
    AL-->>FE: WAIT_FOR_INPUT
    AL->>Q: await get()
    FE->>TRM: submit_user_reply(turn_id, answers)
    TRM->>Q: put({text, answers})
    Q-->>AL: resume
    AL->>AL: append tool result, continue loop
    AL-->>FE: RESULT + DONE
```

`submit_user_reply`（`turns/lifecycle.py:353`）在 turn 非 awaiting / 队列已清理时返回 `False`（WS 侧回 `turn_not_active` ack）。`awaiting_user_reply` 为真的 turn **仍持有租约与 mastery path lease 但不干活**，因此别的 turn 可以从它手上接手（`_TurnExecution` 注释，`_turn_runtime_shared.py:1474-1477`）。

---

## 10. 端到端时序 E：切换 capability（research）

```mermaid
sequenceDiagram
    participant FE
    participant OR as ChatOrchestrator
    participant RC as DeepResearchCapability<br/>agents/research/capability.py
    participant RAL as run_agentic_loop
    participant Host as Research LoopHost

    FE->>OR: active_capability=deep_research
    OR->>RC: run(ctx, bus)
    RC->>RAL: LabelProtocol(TOOL, DONE, ...)
    loop until terminal label
        RAL->>Host: run_labeled_step
        Host-->>RAL: LabeledStepResult
        alt TOOL label
            RAL->>Host: dispatch_tools
        else DONE terminal
            RAL->>Host: emit_final
        end
    end
    RAL-->>OR: LoopOutcome
```

Research 不走 `AgentLoop` 的 narration/finish 启发式，而走 **label 协议**。capability 名是 `deep_research`，其类经 `modules/manifests/research.json` 的 `class_path = deeptutor.agents.research.capability:DeepResearchCapability` 注册（不在 `capabilities/` 目录下）。

---

# 第三篇 模块深潜

> 自外向内：WS → TurnRuntime → Orchestrator → Capability → Agent Loop → Tool。

## 12.1 unified_ws 传输层

**文件**: `api/routers/unified_ws.py` — 单端点 `@router.websocket("/ws")`（`:44`）。router 由 manifest `server.json` 挂载（`auth: "public"`，无 `prefix`；前端实际访问的 `/api/v1/ws` 里的 `/api/v1` 来自部署层 base，源码里 **未验证**）。

每条命令必须带 `protocol_version`（字面量 `"2.0"`，`api/contracts/turn_protocol.py:12`；`:195` 不符即 `unsupported_protocol_version`），命令对象先过 `_CLIENT_COMMAND_ADAPTER`（`:202`）再分派：

| 客户端 `type` | 服务端行为（行） |
|---------------|------------|
| `message` / `start_turn` | `turns.start_turn(payload − {type, protocol_version})`（`:221`）→ 成功后 `subscribe_turn(turn["id"])`；`NoLlmAccess` → `no_llm_access`，其他 → `start_turn_rejected`（terminal） |
| `ping` | `pong`（`:248`） |
| `subscribe_turn` / `resume_from` | 同一个 handler（`:252`）；游标取 `resume_from` 的 `seq` 或 `subscribe_turn` 的 `after_seq` |
| `subscribe_session` | `turns.subscribe_session(session_id, after_seq)`（`:263`）——订阅该 session 当前活跃 turn |
| `check_active_turn` | `turns.check_active_turn(session_id)`（`:271`）→ 回 `{turn_id, status, owner_id}`（给前端判断「这台设备的 turn 是不是我的」） |
| `unsubscribe` | `:287` |
| `cancel_turn` | `:296` → `TurnLifecycle.cancel_turn` |
| `submit_user_reply` | `:316` → `lifecycle.py:353`（`ask_user` 答案，走 `reply_queue`） |
| `regenerate` | `:339` → **直接 `turns.regenerate_last_turn(session_id, overrides=…)`**（`turns/request_preparer.py:1014`），不是「自己拼 `_regenerate` config 再 start_turn」 |
| `user_input` | `:358` → `turns.submit_user_input(turn_id, content, command_id, withdraw)` —— 本轮运行中 learner 续发的消息，进 `TurnInbox`（`turns/inbox.py:17`），loop 经 `context.runtime.drain_user_inputs` 读 |

> 旧文档把 `submit_user_reply` 与 `user_input` 混成一条：两者不同 —— 前者回答 `ask_user`（暂停中的 turn），后者是**没有暂停**时 learner 追加的话。

```mermaid
sequenceDiagram
    participant FE as Frontend
    participant WS as unified_ws
    participant TRM as TurnRuntimeManager

    FE->>WS: {type: start_turn, session_id, content, capability}
    WS->>TRM: start_turn
    TRM-->>WS: turn row + ack
    WS-->>FE: stream frames (seq, type, ...)
    FE->>WS: {type: subscribe_turn, turn_id, after_seq: 12}
    WS->>TRM: subscribe_turn
    TRM-->>FE: replay seq 13..
```

---

## 12.2 TurnRuntimeManager 全生命周期

**门面**: `services/session/turn_runtime.py`（**全文 55 行**）：

```python:26:33:services/session/turn_runtime.py
class TurnRuntimeManager(
    TurnRequestPreparer,
    TurnContextAssembler,
    LearningTurnAdapter,
    TurnExecutor,
    TurnLifecycle,
    SessionTitleService,
):
    """Backward-compatible composition of the focused v2 turn services."""
```

真正的实现分散在 `services/session/turns/`（六个专职类）+ `services/session/_turn_runtime_shared.py`（约 1,500 行的**值层**：`_TurnExecution`、normalization helper、`_assemble_persisted_answer:103`、`_stamp_content_offset:266`、`_INTERRUPTED_TURN_ERROR:327`）。门面还留了一个 `__getattr__`（`:18`）把旧的私有 helper 导入转发到 `_shared`，以及按 store scope 缓存的单例 `get_turn_runtime_manager()`（`:43`）。

| 服务 | 文件 | 管什么 |
|------|------|--------|
| `TurnRequestPreparer` | `turns/request_preparer.py:130` | `start_turn:182`、`regenerate_last_turn:1014`：校验/归一化 payload、workspace 绑定、legacy `immersive_watching` 迁移、权限门控、preferences、取 turn lease |
| `TurnContextAssembler` | `turns/context_assembler.py:11` | 组装 `UnifiedContext`（attachments、ContextBuilder 历史、memory、persona、skills、KB、book refs） |
| `LearningTurnAdapter` | `turns/learning_adapter.py:22` | mastery 卡片答案打分、path lease、模式/路径变更事件 |
| `TurnExecutor` | `turns/executor.py:70` | `_run_turn:143`：跑 `TurnEngine`、捕获答案段、`add_message`、终态 |
| `TurnLifecycle` | `turns/lifecycle.py:34` | `subscribe_turn:382`、`subscribe_session:620`、`cancel_turn:311`、`submit_user_reply:353`、`_publish_live_event:683`、flush、`close:75` |
| `SessionTitleService` | `turns/title_service.py:25` | 会话标题 |

六个类通过 `if TYPE_CHECKING:` 声明彼此调用的私有方法（如 `TurnExecutor` 声明 `_publish_live_event`/`_run_turn`，`executor.py:82`/`:177`），运行期靠 MRO 在同一个 `TurnRuntimeManager` 实例上解析 —— 读调用链必须按实例看，不能按文件看。

### 12.2.1 进程内对象

见 §2.4（`_TurnExecution` 现在在 `_turn_runtime_shared.py:1467`，含 `lease`/`awaiting_user_reply`/flush 字段）。三个共享字典：`_executions`、`_reply_queues`、`_inboxes`（`TurnInbox`，`turns/inbox.py:17` —— learner 在本轮运行中续发的消息走这里，loop 经 `context.runtime.drain_user_inputs` 读）。

### 12.2.2 `start_turn` 阶段表

| 步骤 | 位置 | 内容 | 副作用 |
|------|------|------|--------|
| S0 | `:190` | `_ensure_accepting_turns()` | 停机/托管更新期间拒绝新 turn |
| S1 | `:199` | `TurnRequest.model_validate(...)` → `to_payload()` | 剥 `type`；未校验的命令在此抛 |
| S2 | `:207-225` | 剥 `linked_task_ids` `:208` / `_resource_reuse` `:209` / `_persistent_knowledge_bases` `:210`；`language` 缺省取 `get_response_language()` `:219-225` | 内部键不会流到公开 config |
| S3 | `:216-223` | `auto_route` 或系统设置 `capability_routing_enabled` → `routing_enabled` | 自动 capability 路由开关（PART1 §3） |
| S4 | `:224-231` | `get_session` 存在性检查（跨 workspace 直接报错）→ `store.ensure_session` | 无 session_id 则创建 |
| S5 | `:236-244` | `reply_language_override`（会话级优先于账号默认，#1511）→ `_reply_language_fixed` | 固定回答语言 |
| S6 | `:246-301` | workspace 绑定冻结：连接 scope 与 payload/preferences 三方对齐 | `_content_workspace_id`、`_workspace_instructions` |
| S7 | `:292-301` | `knowledge_bases` 缺省时从 workspace 继承 | `inherited_chat_knowledge_bases` |
| S8 | `:303-348` | legacy `immersive_watching` → `WatchingToReadingMigration` | 改写 payload + preferences 为 `immersive_reading` |
| S9 | `:349+` | 解析 requested capability / workspace_mode，**路由决策在 workspace 判定之后** | `capability_route` 元数据 |
| S10 | `:490-616` | 权限：`apply_allowed_llm_selection` `:542/:549`、`merge_personal_llm_profiles` `:577/:590`、`allowed_optional_tools` `:614-616` | 非 admin 不能选未授权模型/工具 |
| S11 | `:779-786` | preferences 更新（含显式 `mastery_path_id`） | `store.update_session_preferences` |
| S12 | `:807-817` | `coordinator.acquire_turn(turn_id, scope, owner_id)` | 拿不到租约 → `ActiveTurnConflict` |
| S13 | 后续 | 建 `_TurnExecution` + `asyncio.create_task(_run_turn)` + `_coordinate_execution` | 返回 `(turn_dict, first_event)`，WS 立即 ack |

### 12.2.3 `_run_turn` 阶段表（L1199+）

> 标题里的「L1199+」是旧锚点，保留只为让老读者对上号；实现现在在 **`services/session/turns/executor.py:143`**。


| 阶段 | 内容 |
|------|------|
| R0 | 局部 `content_segments: list[tuple[call_id, text]]`（`:157` 注释：「Keep every published answer segment, **including commentary before tools**」）+ `_persisted_answer()` `:161` |
| R1 | `_workspace_mode(...)`、`mastery_path_lease_managed` 判定 |
| R2 | attachments → `AttachmentStore` 字节持久化；`historical` 重新挂载的附件带 `source_message_id` |
| R3 | `ContextBuilder.build` → bounded history + 可选 summary（`context_builder.py:629`） |
| R4 | memory / persona / skills / KB / notebook / book references 组装（在 `TurnContextAssembler`） |
| R5 | `get_turn_engine().execute(context)` → `ChatOrchestrator.handle` 事件流 |
| R6 | 每个 `StreamEvent`：`_publish_live_event`（seq + fanout + 批量落盘）→ `_stamp_content_offset(payload_event, _persisted_answer)`（`:1143`）→ `assistant_events.append` |
| R7 | `_should_capture_assistant_content(event)` 为真则 `content_segments.append(...)`（`:1146-1148`） |
| R8 | exec 产出的文件经 `artifact_attachments(event)` 变成 assistant 消息附件（去重 by URL） |
| R9 | `store.add_message(...)` 写入完整答案（`:1221`/`:1232`/`:1247`/`:1258` 分支对应不同终态） |
| R10 | `transition_turn` / `update_turn_status`（`sqlite_store.py:1741` / `:1763`）+ `finally` 清 queue/inbox/lease |

```mermaid
sequenceDiagram
    participant EX as _run_turn<br/>turns/executor.py
    participant CB as ContextBuilder
    participant TE as TurnEngine
    participant LC as TurnLifecycle
    participant Store as SessionStore
    participant Sub as WS subscribers

    EX->>CB: build(session_id, llm_config)
    CB-->>EX: conversation_history + summary events
    EX->>TE: async for event in get_turn_engine().execute(ctx)
    loop each StreamEvent
        TE-->>EX: event
        EX->>LC: _publish_live_event(execution, event)
        LC->>LC: seq = execution.next_seq++（lifecycle.py:700-715）
        LC->>Store: _flush_buffered_events → append_turn_events（批量）
        LC->>Sub: queue.put_nowait(frame)
        EX->>EX: _stamp_content_offset + content_segments
    end
    EX->>Store: add_message(_assemble_persisted_answer(...))
    EX->>Store: transition_turn / update_turn_status(completed)
```

### 12.2.4 断线重连与孤儿 Turn

旧机制（`_recover_orphan_running_turns_for_session` / `_fail_orphan_running_turn`）已被 **租约 + fencing token** 取代：

| 机制 | 位置 | 说明 |
|------|------|------|
| `TurnLease`（`fencing_token`） | `runtime/coordination/types.py:45` | turn 所有权凭证；每次状态转移带 token，过期写入被拒 |
| `RuntimeCoordinator` | `runtime/coordination/{protocol,memory,redis}.py` | 内存实现（单进程）与 Redis 实现（多进程）；journal 提供共享事件流（`journal.py`） |
| `TurnRecoveryService` | `runtime/coordination/recovery.py:16`（`recover_once:26`、`_recover_turn:61`），由 `app/container.py:205` 起 | 周期性把租约失效的 turn 收回来，标失败 |
| `_coordinate_execution` | `turns/lifecycle.py:233` | 心跳 + 租约丢失检测（`execution.lease_lost` 后 flush 会停） |
| `ACTIVE_TURN_STATUSES` | `sqlite_store.py:121` = `{queued, running, waiting_input}` | `list_active_turns(session_id)` `:1655` 按此查活跃 turn |
| `check_active_turn` | `app/service.py:421`，WS `api/routers/unified_ws.py:271` | 前端问「这个 session 现在有没有活跃 turn」，回 `{turn_id,status,owner_id}` |
| 停机文案 | `_INTERRUPTED_TURN_ERROR`（`_turn_runtime_shared.py:327`） | 「Turn interrupted by server restart. Please retry your message.」 |
| `close(drain_timeout_seconds=…)` | `turns/lifecycle.py:75` | 优雅 drain：`shutdown_requested` → 落盘已 flush 前缀 |

`subscribe_turn(turn_id, after_seq)`（`lifecycle.py:382`）：先 replay DB `turn_events`（`get_events(turn_id, after_seq)`，`sqlite_store.py:1924`）或读 coordinator journal，再挂 live subscriber；若 turn 已无 live execution，走 `_synthesize_done_event`（`:548`）/ `_synthesize_error_event`（`:592`）兜底，避免前端永远等不到终态。

---

## 12.3 ContextBuilder（历史预算）

**文件**: `services/session/context_builder.py`

| 参数 | 默认 | 含义 |
|------|------|------|
| `history_budget_ratio` | 0.35 | 历史占 context window 比例 |
| `summary_target_ratio` | 0.40 | 摘要目标长度 |

**流程**:

```mermaid
flowchart TD
    LOAD[load messages from store] --> TOK{token_count > budget?}
    TOK -->|否| RET[返回完整 history]
    TOK -->|是| SUM[调用 context_summary_agent]
    SUM --> UPD[更新 sessions.compressed_summary<br/>summary_up_to_msg_id]
    UPD --> RET2[返回 recent + system summary 行]
```

`ContextBuildResult` 含 `conversation_history`、`context_text`、`events`（可能含 `THINKING`/`PROGRESS` 追踪摘要进度）。

---

## 12.4 ChatOrchestrator

**文件**: `runtime/orchestrator.py`

| 步骤 | 行为 |
|------|------|
| 1 | `session_id` 空则 `uuid4()` |
| 2 | `cap_registry.get(active_capability or "chat")` |
| 3 | yield 合成 `SESSION` StreamEvent（带 turn_id） |
| 4 | `StreamBus()` + `register_bus(turn_id, bus)` |
| 5 | `asyncio.create_task(_run)`：`capability.run(ctx, bus)` |
| 6 | `async for event in bus.subscribe(): yield` |
| 7 | `await task`；`_publish_completion` → 全局 `EventBus` |

未知 capability：**不抛异常**，在 bus 上 `ERROR` + `DONE` 后关闭。

---

## 12.5 AgenticChatPipeline

**文件**: `agents/chat/agentic_pipeline.py` —— 现在只是**改名 shim**：`class AgenticChatPipeline(AgenticLoopPipeline)`，主体在 `agents/loop/pipeline.py`（`class AgenticLoopPipeline:217`）。shim 的 docstring 说清了分工：chat 就是「基类 host 所描述的那个 loop」，所以它只贡献名字；**协议不同的模式继承 host**（如 `capabilities/mastery/pipeline.py:64 MasteryLoopPipeline`），协议相同只改预算/命名空间的模式（solve、ask_questions、reading、visualize…）**直接构造这个类**。

| 子阶段 | 职责 | 位置 |
|--------|------|------|
| 组装 system | `LoopPromptAssembler.blocks()/render()` + persona + memory + learning_journal + skills + sources + workspace | `agents/loop/prompt_blocks.py:43` |
| 工具列表 | `_compose_enabled_tools` → `compose_enabled_tools` + partner `forced`/`suppressed` + `drop_unconfigured_generation_tools` | `pipeline.py:789-867` |
| Mount flags | `has_kb / has_memory / has_notebooks / has_question_bank / has_skills / has_deferred_tools / has_exec / has_mastery_nav / has_mastery_topics / has_book_authoring / has_scientific_research` | `pipeline.py:815-846` |
| Provider 视图 | `build_tool_view`（`:674`）+ `DeferredToolLoader`（`_deferred_loader` `:275`） | `runtime/providers/view.py` |
| 预算快照 | `LLMRequestSnapshot` + `build_context_budget` | `agents/loop/context_budget.py:59/:145` |
| 创建 Loop | `AgentLoop(pipeline=self, ...)` | `pipeline.py:459` |
| 运行 | `await loop.run(context, bus)`；TS 引擎分支 `run_native_turn` | `pipeline.py:446-452` |

`CHAT_OPTIONAL_TOOLS = LOOP_OPTIONAL_TOOLS`（`agentic_pipeline.py:32`）= `default_optional_tools(excluded=LOOP_EXCLUDED_TOOLS)`（`pipeline.py:101`，源自 `USER_TOGGLEABLE_TOOL_NAMES`）。partner 模式 force-mount `partner_read/partner_memorize/partner_search` 并 suppress chat 的 `read_memory/write_memory`。

---

## 12.6 AgentLoop 轮次状态机

**文件**: `agents/loop/agent_loop.py`（`class AgentLoop:173`；旧路径 `agents/chat/agent_loop.py` 已随 `agents/loop/` 拆分移走）

> **答案语义在 `541b7f4f1`（2026-09-11）反转过一次**，旧文档写的是反转前。文件头 docstring 就是现行契约：「**every round's text is part of the answer, in the order it was written**… `answer_visible` remains true for compatibility; published answer text is never retracted by a finish check.」

### 12.6.1 轮次分类

| 本轮 LLM 输出 | `call_role`（`:1249`） | 循环 | 文本归属 |
|---------------|-------------|------|----------|
| 含 `tool_calls` | `narration` | 继续 exploration | **进答案**（commentary）+ 工具卡渲染在其下方 |
| 无 `tool_calls` | `finish` | **结束** | 进答案，收尾 |
| 预算耗尽仍在协议内 | settlement（`MAX_SETTLEMENT_ROUNDS = 3`，`:104`） | 仍允许 tool | 进答案 |
| settlement 用尽 | 强制无 tool 终轮 | 结束 | 进答案 |

`call_role` 只说明「本轮处于什么阶段」，**不**决定文本要不要；决定权在 `call_kind ∈ ANSWER_BEARING_CALL_KINDS = {llm_final_response, agent_loop_round}`（`core/trace.py:17`）。首轮就无 tool call = 「不需要探索」的快速路径。

### 12.6.2 单轮内部时序

```mermaid
sequenceDiagram
    participant AL as AgentLoop
    participant LLM
    participant F as InlineThinkFilter<br/>runtime/agentic/think_stream.py:39
    participant TD as dispatch_tool_calls<br/>runtime/agentic/tool_dispatch.py:127
    participant Bus

    AL->>LLM: stream(messages, tools)
    loop deltas
        LLM-->>AL: content chunk
        AL->>F: feed(chunk)（agent_loop.py:1013）
        F-->>AL: (thinking|content)
        AL->>Bus: THINKING / CONTENT
    end
    AL->>F: flush()（:1149）
    alt tool_calls present
        AL->>Bus: TOOL_CALL + metadata.call_role=narration
        AL->>TD: parallel（MAX_PARALLEL_TOOL_CALLS=15）
        TD-->>AL: DispatchOutcome
        alt outcome.pause (ask_user)
            AL->>Bus: WAIT_FOR_INPUT
            AL->>AL: await context.runtime.wait_for_user_reply()
        end
        AL->>Bus: TOOL_RESULT
        AL->>AL: append tool messages（+ model_messages），continue
    else no tools
        AL->>Bus: metadata.call_role=finish
        AL->>Bus: RESULT
    end
```

Round 之间还会读取 learner 续发的消息：`context.runtime.drain_user_inputs`（`core/context.py:67`）→ `TurnInbox`（`services/session/turns/inbox.py:17`）；文案 `notices.user_sent_while_working`。

### 12.6.3 与持久化的关系

`TurnExecutor._run_turn` 维护 `content_segments: list[tuple[call_id, text]]`（`turns/executor.py:157`），只有 `_should_capture_assistant_content(event)` 为真的事件才 append（`:1146-1148`）。门控看 `call_kind`，**不看 `call_role`**：

```python:103:107:services/session/_turn_runtime_shared.py
def _assemble_persisted_answer(
    content_segments: Sequence[tuple[str | None, str]],
) -> str:
    """Replay all published answer text, including commentary before tool calls."""
    return clean_thinking_tags("".join(text for _call_id, text in content_segments))
```

所以 `messages.content` = **完整答案（含工具调用前的讲解）**，与前端 bubble 一致；旧文档说的「丢弃 narration 段」不再成立。附带两件事：`_stamp_content_offset()`（`_turn_runtime_shared.py:266`）在每个事件上写 `assistant_content_offset` = 该文本在最终答案里的位置（`executor.py:1143`），刷新后卡片与讲解能对回原位；`clean_thinking_tags` 是第二道防线，防止 provider 把 `<think>` 混进 content 通道时被当成答案落库。

---

---

## 12.7 dispatch_tool_calls

**文件**: `runtime/agentic/tool_dispatch.py`（旧路径 `core/agentic/tool_dispatch.py` 已删）

| 字段 / 常量 | 值 |
|-------------|-----|
| `MAX_PARALLEL_TOOL_CALLS` | **15**（`:53`；基线 `core/agentic/tool_dispatch.py:43` = 8） |
| `DispatchOutcome` | `:104-124`：`sources`, `tool_messages`, `model_messages`, `tool_metadata_by_id`, `terminate`/`terminate_payload`, `pause`/`pause_payload`/`pause_tool_call_id` |
| `pause` | `ask_user` 首个 pause 胜出；**其余并行工具照常执行**，结果一并带回 |
| `terminate` | 预留；注释明说 chat 内建工具目前都不用它（`ask_user` 已改用 `pause`） |
| `model_messages` | 与 `tool_messages` 分开：给模型的回填可不同于展示用的事件文本 |
| 超出上限 | 未执行的调用收到「not-executed」`role=tool` 结果；文案 YAML `notices.too_many_tool_calls`（含 `{requested}`/`{limit}`） |

```mermaid
sequenceDiagram
    participant TD as dispatch_tool_calls<br/>:127
    participant REG as ToolRegistry / scoped lookup
    participant T1 as tool A
    participant T2 as tool B
    participant Bus

    TD->>TD: asyncio.gather per call（capped at 15）
    par
        TD->>T1: execute(ctx, **augmented args)
        T1->>Bus: PROGRESS / sub-trace
        T1-->>TD: ToolResult
    and
        TD->>T2: execute
        T2-->>TD: ToolResult
    end
    TD->>TD: _provider_of() :716 → tool_provider 标签
    TD-->>TD: 合并 tool_messages + model_messages + sources
```

**KwargAugmenter**（类型别名 `:63`，参数位 `:136`）：chat pipeline 注入 `source_index`、`_mastery_path_id` 等；capability 可自定义。capability 声明的 `rebinding_tools`（如 mastery 的 `mastery_switch` / `mastery_mode`）会先执行，因为同一 round 的所有调用在任何一个跑之前就已 bind —— 没有这个排序，`mastery_switch` + `mastery_build` 会去重建**离开的那条路径**的地图。  
**参数校验**：`missing_required_args` → 合成 error `role=tool` 消息，不抛到 WS 层。

---

## 12.8 compose_enabled_tools

**文件**: `agents/_shared/tool_composition.py`

```mermaid
flowchart LR
    U["enabled_tools<br/>用户开关（USER_TOGGLEABLE_TOOL_NAMES）"] --> M[ToolMountFlags :163]
    C["capability owned_tools<br/>+ exclusive 判定"] --> M
    P["partner allowed_builtin_tools<br/>（只减不加）"] --> M
    MF["user_has_memory / user_has_notebooks /<br/>user_has_mastery_topics / user_has_question_bank<br/>全部 fail-closed"] --> M
    M --> COMPOSE["compose_enabled_tools :192"]
    COMPOSE --> FIN["_finalize :358<br/>forced → dedupe → suppressed"]
    FIN --> SCHEMA["OpenAI function schemas"]
```

| `enabled_tools` | 语义 |
|-----------------|------|
| `None` | 未指定 → 默认 optional 全集（受 partner admin 全局开关 `admin_enabled_optional_tools()` 相交） |
| `[]` | 显式关闭所有 optional（内建 auto-mount 仍按条件挂） |
| `["web_search", …]` | 白名单；名字必须存在于 registry 且在 `optional_whitelist` 内 |

组合顺序（`compose_enabled_tools` docstring 与实现 `:300-312`）：① 用户开关过的工具 ∩ `optional_whitelist`；② `_CONDITIONAL_MOUNT_FLAGS`（`:48`，含 `"exec": "has_exec"`，无 `code_execution`）；③ capability `owned_tools`；④ `_ALWAYS_ON_TOOLS`（`:74`：`write_memory` / `learning_status` / `learning_update` / `web_fetch` / `github` / `ask_user` / `cron`）；最后前置 `WORKSPACE_BASELINE_TOOLS`（`:91`：`workspace_list/read/search/present`、`write_note`、`search_notes`）。

`exclusive=True`（激活了 `KnowledgeCapability`，如 obsidian / ima / marginnote4）时反过来：`WORKSPACE_BASELINE_TOOLS + owned + (_KB_COEXISTING_TOOLS if has_kb) + coexisting + ask_user`（`:261-295`）。`coexisting` 是 capability 自己声明「我独占时仍允许这些内建」（#2612），每个名字保持原有门（用户开关 / flag / always-on），partner 白名单再减一层。

> 工具名要写对：是 `rag`（不是 `rag_search`）。`RAGTool` 类在 `tools/builtin/__init__.py:246`，工具名 `rag` 由 `tools/rag_tool.py` 提供实现。

---

## 12.9 StreamBus

**文件**: `runtime/stream_bus.py`（`class StreamBus:32`；`core/stream_bus.py` 已删除）

| 机制 | 说明 |
|------|------|
| `_history` | 已 emit 事件；新 subscriber 先 replay 再挂队列 |
| `close()` | 向所有 subscriber 发 `None` 哨兵 |
| `register_bus(turn_id)` / `unregister_bus` | `:408` / `:413`；`ask_user` 等按 turn_id 找 bus。调用点在 orchestrator（`:148` / `:229`） |
| helpers | `content()`、`error()`、`stage()` 上下文管理器、`wait_for_input()`、`result()` |

**seq 赋值**：不在 bus 里。`TurnLifecycle._publish_live_event`（`services/session/turns/lifecycle.py:700-715`）在 `payload` 上取/赋 `seq`：`seq<=0` 时用 `execution.next_seq++`；若事件自带 seq（多进程 coordinator journal 的规范 payload）则把游标抬到 `max(current, seq+1)`。因此 **以 runtime 写入的 seq 为准**，bus 内事件可能 seq=0。

多进程下同一 payload 会经 `coordinator.publish_event(turn_id, payload)`（`lifecycle.py:699`）落到共享 journal，Redis 订阅者读的就是这份，因此 seq 不会分叉。

---

## 12.10 SessionStore（SQLite）

**文件**: `services/session/sqlite_store.py`（`class SQLiteSessionStore:246`）

| API | 位置 | 用途 |
|-----|------|------|
| `ensure_session` | `:1432` | upsert session + preferences |
| `begin_turn` | `:1573` | 新 turn（`status=running`）；**主入口** |
| `create_turn` | `:1593` | 薄封装，保留兼容 |
| `transition_turn` | `:1741` | 状态机转移（配 `TurnStatus` + `TurnFailureCode`） |
| `update_turn_status` | `:1763` | 终态 + error 文本 |
| `append_turn_event` / `append_turn_events` | `:1884` / `:1888` | `UNIQUE(turn_id, seq)`；**批量口**是 runtime 实际用的（flush） |
| `get_events(turn_id, after_seq=0)` | `:1924` | 重放：`subscribe_turn` 的 DB 侧数据源 |
| `add_message` | `:2178` | user/assistant；支持 `parent_message_id` 分支 |
| `get_messages_for_context` | `:2965` | 按分支祖先链取 history |
| `list_active_turns(session_id)` | `:1655` | 活跃 turn 查询（`ACTIVE_TURN_STATUSES:121`） |

> 方法名对照（旧文档 → 现行）：`insert_message` → **`add_message`**；`list_messages_for_context` → **`get_messages_for_context`**；`append_turn_event(turn_id, seq, …)` → `append_turn_event(turn_id, event)`（seq 在 event dict 里，不再是位置参数）。旧文档里的 legacy `SessionManager`（`agents/chat/session_manager.py`，JSON 存储）与 `UnifiedSessionManager` **都不存在**：现行只有 `SQLiteSessionStore` + `PocketBaseSessionStore`（`pocketbase_store.py:171`）+ `SessionStoreProtocol`（`protocol.py:159`，方法声明在 `:96`/`:116`/`:143`/`:237`/`:265`）。`services/partners/sessions.py` 里那个同名 `UnifiedSessionManager` 是另一回事（partner 会话），别串。

**编辑树**：`parent_message_id` 指向分支点；regenerate 在相同 parent 下新建 assistant sibling；`get_messages_for_context(leaf_message_id=…)` 沿祖先链回溯。

---

## 12.11 run_agentic_loop + LabelProtocol

**文件**: `runtime/agentic/loop.py`（`run_agentic_loop:178`、`LabelProtocol:45`、`LoopOutcome:73`、`LoopHost:84`）、`agents/research/pipeline.py`（示例 Host）

```python:45:70:runtime/agentic/loop.py
@dataclass(frozen=True)
class LabelProtocol:
    allowed: tuple[str, ...]        # 首行允许出现的标签全集
    terminal: frozenset[str]        # 退出循环；LoopOutcome.final_label 反映哪个触发
    intermediate: frozenset[str]    # 继续，post-label prose 进 context
    final: frozenset[str]           # 其 post-label 文本经 host.emit_final 作为正文流式 emit
    tool_label: str | None          # 唯一可带 tool_calls 的标签（None = 关掉原生 tool calling）
```

docstring 特别澄清了 `final` 与 `terminal`/`intermediate` **正交**：terminal 标签可以不流正文（`REPLAN` 只气泡不流），intermediate 标签也可以**选择流正文**（chat 的 `PAUSE`：边推理边给用户看，turn 不结束）。

```mermaid
sequenceDiagram
    participant L as run_agentic_loop
    participant S as run_labeled_step
    participant H as LoopHost（capability 实现）

    loop iterations < max
        L->>S: LLM stream, parse first-line label
        S-->>L: LabeledStepResult
        alt label in terminal
            L->>H: emit_final?（protocol.final 决定）
            L-->>L: LoopOutcome
        else label == tool_label
            L->>H: dispatch_tools → DispatchOutcome
            L->>H: resolve_pause / emit_terminator
        else intermediate
            L->>L: append assistant prose
        else protocol violation
            L->>H: repair_message
        end
    end
```

`LoopHost` 可见的方法（`loop.py:84` 起）：`guard_context_window`、`build_iteration_trace_meta`、`dispatch_tools`、`resolve_pause`、`emit_terminator`，以及 `on_intermediate` 等钩子。Research 的 `TOOL` / `DONE` / `THINK` 标签与 Chat 的 OpenAI native tool_calls 是**互斥路径** —— 同一产品内按 capability 选型；chat 早在 `46093e5e`（2026-06-11）就离开了标签协议。

---

## 12.12 MemoryStore 三层

**文件**: `services/memory/store.py`（门面）、`services/memory/trace.py`（L1）、`services/memory/consolidator/`（**子包**：`chunker.py`、`guards.py`、`line_doc.py`、`meta.py`、`parse.py`、`modes/`、`prompts/`）、`services/memory/paths.py`（路径与层名）

| 层 | 存储 | 写入 | 读取注入 |
|----|------|------|----------|
| **L1** | `memory_root()/trace/<surface>/<YYYY-MM-DD>.jsonl`（`paths.py:69`/`:73`） | `MemoryStore.emit(TraceEvent)`（`store.py:77`） | 后台 consolidator 消费 |
| **L2** | `L2/<surface>.md` | consolidator / `write_memory` tool | `read_doc(L2, surface)`（`:82`）/ `read_raw`（`:88`） |
| **L3** | 四 slot Markdown：`L3Slot = "recent" \| "profile" \| "scope" \| "preferences"`（`paths.py:57`） | ops API / tool（`store.py` 的 `update_l2` / `update_l3` / `apply_ops_payload` / `write_preference`） | `read_l3_concat()`（`:94`）→ system |

```mermaid
flowchart LR
    TURN[Turn 结束 / 工具写记忆] --> L1["L1 trace append<br/>store.py:77"]
    L1 --> CONS["consolidator 子包"]
    CONS --> L2["L2 surface docs"]
    CONS --> L3["L3 四 slot"]
    L3 --> CTX["context.memory_context"]
    CTX --> SYS["system 的 memory 块<br/>+ learning_journal 块"]
```

`TurnContextAssembler`（`services/session/turns/context_assembler.py:11`）在组装 `UnifiedContext` 时调 `get_memory_store()` 填 `context.memory_context`，并把跨会话的学习态快照填进 `context.learning_journal_context`。Partner 侧记忆走独立工具 `partner_read` / `partner_memorize` / `partner_search`（`tools/partner_memory.py`；`PARTNER_BUILTIN_TOOL_NAMES`，`tools/builtin_specs.py`），它们被 **force-mount**，同时 chat 的 `read_memory`/`write_memory` 被 suppress —— 「自己的 workspace 可写、owner 的记忆只读」这条分割活在这三个工具里。

---

## 12.13 Registry（Capability / Tool）

| 注册表 | 文件 | 发现方式 |
|--------|------|----------|
| `CapabilityRegistry` | `runtime/registry/capability_registry.py:58` | `load_builtins()` `:85` 遍历 `BUILTIN_CAPABILITY_SPECS`（由 `modules/manifests/*.json` 的 `capabilities` 段生成，见 `runtime/bootstrap/builtin_capabilities.py:17`），按 `contribution_enabled()` 过滤、按 catalog 去重；`config_model` 来自 `CAPABILITY_CONFIG_MODELS` |
| Loop capability | `capabilities/registry.py:51` | manifest 的 `loops` 段 → 15 个 loop capability |
| `ToolRegistry` | `runtime/registry/tool_registry.py:29` | `load_builtins()` `:58` 用 `BUILTIN_TOOL_SPECS`（`tools/builtin_specs.py`，同样由 manifest 生成，按 `order` 排序）惰性 import 类 |
| 第三方插件 | 同上 `load_plugins()` `:105` | entry point group `deeptutor.extensions`（capability）与 `deeptutor.tools`（tool），`plugins/entry_points.py`；再加 `deeptutor.plugins.loader` 的一版兼容通道 |

所以「内置能力从哪来」的答案是 **manifest**，不是 entry points；entry points 只服务外部插件。`ChatOrchestrator.get_capability_manifests()` / `get_tool_schemas()` 供前端与 OpenAI 请求组装使用。

> 校验在 `modules/catalog.py`：依赖必须存在、contribution 必须是 subset、owner 重复会被拒。这使「某能力没注册」变成启动期可见错误，而不是运行到那一 turn 才炸。

---

# 第四篇 JSON 实例

## 11. 对象实例示例

### 11.1 WS `start_turn` payload

```json
{
  "type": "start_turn",
  "protocol_version": "2.0",
  "session_id": "sess_9c2f",
  "content": "Explain backpropagation simply",
  "capability": "chat",
  "language": "en",
  "tools": ["web_search"],
  "knowledge_bases": ["kb_nn"],
  "config": { "temperature": 0.7 },
  "attachments": []
}
```

命令对象由 `core/turn_request.py:162 TurnRequest`（`extra="forbid"`）校验：**用户开关是顶层 `tools`，不是 `config.enabled_tools`**；`config` 只放 capability 选项。其他常用顶层字段：`client_submission_id`（重试去重）、`reply_language_override`、`persona`、`create_target`、`llm_selection`、`workspace_mode`/`workspace_id`、`mastery_path_id`/`mastery_session_mode`、`reading_material_id`/`reading_viewport`、`parent_message_id`、`skills`/`mcp`（会话级收窄，只 intersect 不扩大）、`notebook_references`/`book_references`/`memory_references`。

### 11.2 持久化的 `turn_events` 行（逻辑）

```json
{
  "turn_id": "turn_a1b2",
  "seq": 14,
  "type": "tool_result",
  "source": "rag",
  "content": "Found 3 chunks...",
  "metadata_json": "{\"call_id\":\"call_xyz\",\"call_kind\":\"tool_call\",\"trace_group\":\"tool_call\",\"assistant_content_offset\":118,\"turn_terminal\":false}"
}
```

### 11.3 `StreamEvent` RESULT

chat 侧由 `AgentLoop` 收尾调 `emit_capability_result(self.stream, payload, source=…, usage=pipeline.usage)`（`agents/loop/agent_loop.py:299-304`，开关 `pipeline.emit_result`，`pipeline.py:257/:290`）。payload 带 `response/completed/engine:"agent_loop"/rounds/settlement_rounds/tool_steps`，`metadata.cost_summary` 来自 `UsageTracker.summary()`，`metadata.usage_summary` 来自 `services/llm/metrics.current_usage`（`agents/_shared/capability_result.py:28-47`）。

```json
{
  "type": "result",
  "source": "chat",
  "content": "Backpropagation adjusts weights by...",
  "metadata": {
    "answer": "Backpropagation adjusts weights by...",
    "sources": [{"title": "NN Chapter 4", "url": "..."}],
    "turn_terminal": true,
    "cost_summary": { "model": "...", "prompt_tokens": 0, "completion_tokens": 0 },
    "usage_summary": { "tokens": 0, "cache": 0, "elapsed_ms": 0 }
  },
  "session_id": "sess_9c2f",
  "turn_id": "turn_a1b2",
  "seq": 28
}
```

### 11.4 `UnifiedContext` 片段（`_run_turn` 构建后）

> `runtime` / `interaction` / `capability_output` / `extension_state` 是**新增的四组运行时字段**（§2.1）；`wait_for_user_reply` 已从旧的 `metadata` 迁到 `context.runtime`。

```json
{
  "session_id": "sess_9c2f",
  "user_message": "Explain backpropagation simply",
  "active_capability": "chat",
  "conversation_history": [
    {"role": "user", "content": "Hi"},
    {"role": "assistant", "content": "Hello!"}
  ],
  "memory_context": "## Long-term memory\nUser prefers concise answers.",
  "learning_journal_context": "## Mission\n...（turn 开始时的学习态快照）",
  "runtime": {
    "turn_id": "turn_a1b2",
    "wait_for_user_reply": "<callable>",
    "drain_user_inputs": "<callable>",
    "workspace": { "workspace_id": "ws_general", "security_level": "hard" },
    "model_history": "[私有模型历史]"
  },
  "extension_state": { "mastery": {} },
  "metadata": { "mastery_mode": false }
}
```

### 11.5 OpenAI 消息（Loop 内一轮后）

```json
[
  {"role": "user", "content": "Explain backpropagation simply"},
  {
    "role": "assistant",
    "content": "Let me search your materials first.",
    "tool_calls": [{
      "id": "call_xyz",
      "type": "function",
      "function": {"name": "rag", "arguments": "{\"query\":\"backprop\"}"}
    }]
  },
  {"role": "tool", "tool_call_id": "call_xyz", "content": "[chunk1] ..."}
]
```

---

返回 [文档中心](./README.md)
