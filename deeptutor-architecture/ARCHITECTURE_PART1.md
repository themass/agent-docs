# DeepTutor 完整架构设计文档（第一部分）

> **版本**: 2.0 · **整理**: 2026-09-01  
> **设计原理导读（图表为主，推荐先读）**：[DESIGN_THINKING_SERIES.md](./DESIGN_THINKING_SERIES.md) · [CONTEXT_AND_PROJECTION.md](./CONTEXT_AND_PROJECTION.md)  
> **本文档定位**：源码级深潜（含字段表与实现锚点），改代码时查阅。  
> **体例参照**: [`docs/codex-architecture`](../codex-architecture/ARCHITECTURE_PART1.md)
> **源码基线**：DeepTutor `1284116f9`（v1.7.4-1，核查 2026-12-03）  

---

## 目录

- [第1章：项目定位与设计哲学](#第1章项目定位与设计哲学)
- [第2章：启动与配置](#第2章启动与配置)
- [第3章：ChatOrchestrator — 统一编排入口](#第3章chatorchestrator--统一编排入口)
- [第4章：TurnRuntimeManager — Turn 执行与持久化边界](#第4章turnruntimemanager--turn-执行与持久化边界)
- [第5章：双层插件：Tool vs Capability](#第5章双层插件tool-vs-capability)
- [第6章：Message 与 StreamEvent 三层投影](#第6章message-与-streamevent-三层投影)
- [第7章：AgentLoop — narration / finish 语义](#第7章agentloop--narration--finish-语义)
- [第8章：dispatch_tool_calls — 并行工具分发](#第8章dispatch_tool_calls--并行工具分发)
- [第9章：ContextBuilder — 历史裁剪与 LLM 摘要](#第9章contextbuilder--历史裁剪与-llm-摘要)
- [第10章：Memory L1–L3 体系](#第10章memory-l1l3-体系)
- [第11章：run_agentic_loop — 标签驱动第二引擎](#第11章run_agentic_loop--标签驱动第二引擎)
- [第12章：Session 与 Turn 持久化](#第12章session-与-turn-持久化)
- [第13章：端到端流程总览](#第13章端到端流程总览)

---

## 第1章：项目定位与设计哲学

### 1.1 核心定位

DeepTutor（HKUDS）是面向 **个性化学习** 的 Agent-Native 系统。与通用编码 Agent 的本质差异不在「有没有工具」，而在 **任务本体** 与 **上下文契约**：

| 维度 | DeepTutor | Codex | Prime Agent |
|------|-----------|-------|-------------|
| 默认任务 | 讲解、出题、研究、可视化 | 写代码、改仓库 | 长时编码/研究 |
| 知识来源 | KB/RAG、论文、笔记、Memory | 仓库文件、shell | IPython 变量 + 文件 |
| 用户画像 | L1/L2/L3 Memory 跨会话 | AGENTS.md + thread memory | Continual Harness |
| 模式切换 | **Capability**（deep_solve 等） | CollaborationMode（Plan） | RLM `rlm.run()` |
| 主循环 | `AgentLoop` / `run_agentic_loop` | `run_turn` | `runAgentLoop` |
| 流协议 | `StreamEvent` + `turn_events` | `EventMsg` + Rollout | Daemon JSONL v7 |

### 1.2 分层架构

本节分六层阅读：**运行时分层总览** → **全栈实体全景**（含 Web/桌面/CLI/WS 与外部 LLM）→ **源码级核心实体** → **实体属性速查** → **`deeptutor/` 目录树** → **控制面/数据面**。

三大设计支柱贯穿各层：**Agent-Native**（Capability 接管整轮，非 UI 皮肤）· **UnifiedContext**（单对象贯穿编排链）· **Persistent Learning Profile**（L1–L3 Memory + Notebook + Mastery）。

> 实体字段与时序深潜另见 [ENTITY_AND_SEQUENCES.md §1–2](./ENTITY_AND_SEQUENCES.md#第一篇-实体模型)。

#### 1.2.1 运行时分层总览

L7 表现层已不止 Web/CLI/SDK/Partners：v1.7.1 起新增 **桌面端 `apps/desktop/`**（macOS Apple Silicon / Intel、Windows；内嵌 Python + Node 服务，直接打开完整 Web UI），以及 **TypeScript 聊天引擎 `packages/chat-engine/`**（由 `deeptutor/runtime/ts_engine/` 以私有 Node 子进程承载，见 DESIGN 导读 §1）。

```mermaid
graph TB
    subgraph L7["L7 表现层"]
        WEB["web/ Next.js"]
        DESK["apps/desktop/<br/>Open DeepTutor 桌面壳"]
        CLI["deeptutor_cli/ Typer"]
        SDK["app/facade.py DeepTutorApp"]
        PTN["partners/ IM 通道"]
    end
    subgraph L6["L6 传输层"]
        WS["api/routers/unified_ws.py"]
        HTTP["api/routers/* REST"]
    end
    subgraph L5["L5 编排层"]
        TRM["TurnRuntimeManager<br/>（门面，见 §4）"]
        ORCH["ChatOrchestrator"]
        BUS["StreamBus + register_bus<br/>runtime/stream_bus.py"]
        TE["TurnEngine<br/>runtime/turn_engine.py"]
    end
    subgraph L4["L4 能力层"]
        CAP["Capabilities<br/>chat | deep_solve | deep_research | ..."]
        REG_CAP["CapabilityRegistry"]
        MOD["modules/manifests/*.json<br/>+ modules/catalog.py"]
    end
    subgraph L3["L3 Agent 层"]
        AL["AgentLoop<br/>agents/loop/"]
        RAL["run_agentic_loop + LabelProtocol<br/>runtime/agentic/loop.py"]
        TSE["TS chat-engine<br/>packages/chat-engine"]
        BA["BaseAgent 管线 agents/*"]
    end
    subgraph L2["L2 工具与服务层"]
        TR["ToolRegistry + dispatch_tool_calls"]
        SVC["services/ llm | memory | rag | session | mcp | sandbox | workspace"]
    end
    subgraph L1["L1 数据层"]
        SQLITE["SQLiteSessionStore<br/>sessions | messages | turns | turn_events"]
        FILES["KB files | memory markdown | attachments"]
    end

    WEB --> WS
    DESK --> WEB
    CLI --> TE
    SDK --> TRM
    PTN --> TRM
    WS --> TRM
    HTTP --> TRM
    TRM --> TE
    TE --> ORCH
    ORCH --> REG_CAP
    MOD --> REG_CAP
    REG_CAP --> CAP
    CAP --> AL
    CAP --> RAL
    CAP --> BA
    AL --> TSE
    AL --> TR
    RAL --> TR
    BA --> TR
    AL --> SVC
    BA --> SVC
    CAP --> SVC
    TRM --> SVC
    ORCH --> BUS
    TRM --> BUS
    SVC --> SQLITE
    SVC --> FILES
```

#### 1.2.2 全栈实体全景（客户端 · 运行时 · 服务）

> **重要**：下图覆盖 Next.js Web、桌面壳、Typer CLI、统一 WS、编排链、Capability/Agent/Tool 插件、模块清单、服务层与 SQLite/文件存储的**完整实体边界与调用链**。后续精简文档时**不得删除**；若需更新，应在本节增补而非挪走。
>
> 图中 `source:` 均为 `DeepTutor/deeptutor/` 下的现行路径（HEAD `1284116f9`）。`core/agentic/*`、`core/stream_bus.py`、`agents/chat/agent_loop.py` 这三个旧锚点已在 v1.6.3（`02ba56793`）与 v1.6.5（`04040a2c0`）两次重构中迁走。

```mermaid
classDiagram
    class NextJsWebUI {
        <<Frontend>>
        source: web/
        +startTurn(payload)
        +subscribeTurn(after_seq)
        +submitUserReply()
        +regenerate()
    }
    class DesktopShell {
        <<Tauri/Electron 壳>>
        source: apps/desktop/
        安装内嵌 runtime
        起 Python + Node(loopback)
        打开完整 Web UI
    }
    class TyperCLI {
        <<EntryPoint>>
        source: deeptutor_cli/main.py
        +chat()
        +run(capability, message)
        +serve()
        +start()
    }
    class DeepTutorApp {
        <<Python SDK>>
        source: deeptutor/app/facade.py:57
        +chat(message)
        +run_capability(name)
    }
    class PartnerChannel {
        <<IM Adapter>>
        source: partners/channels/*
        +onInboundMessage()
        +formatStreamEvent()
    }
    class UnifiedWebSocket {
        <<FastAPI Router>>
        source: api/routers/unified_ws.py
        transport: /api/v1/ws
        +start_turn()
        +subscribe_turn()
        +cancel_turn()
        +submit_user_reply()
    }
    class TurnRuntimeManager {
        <<Session I/O 门面>>
        source: services/session/turn_runtime.py:26
        仅 55 行；继承六个 turns/* 专职服务
        +start_turn(payload)
        +subscribe_turn(turn_id, after_seq)
        +regenerate_last_turn()
        +cancel_turn()
        +submit_user_reply()
    }
    class TurnEngine {
        <<统一执行入口>>
        source: runtime/turn_engine.py:11
        +execute(UnifiedContext)
    }
    class ChatOrchestrator {
        <<Capability Router>>
        source: runtime/orchestrator.py:54
        +handle(UnifiedContext)
        +list_capabilities()
    }
    class StreamBus {
        <<Per-Turn Fan-out>>
        source: runtime/stream_bus.py:32
        +emit(StreamEvent)
        +subscribe()
        +stage(name)
        +close()
    }
    class CapabilityRegistry {
        source: runtime/registry/capability_registry.py:58
        内置项来自 modules/manifests
    }
    class ModuleCatalog {
        <<声明式模块清单>>
        source: modules/catalog.py:25
        25 份 manifests/*.json
        +manifests()
        +module_enabled(name)
    }
    class TurnCapability {
        <<Abstract L2>>
        source: core/capability_protocol.py:46
        +run(ctx, stream)
    }
    class ChatCapability {
        source: agents/chat/capability.py:12
        stages: exploring, responding
    }
    class DeepSolveCapability {
        source: capabilities/solve/capability.py:62
        loop extension: capabilities/solve/loop.py
    }
    class DeepResearchCapability {
        source: agents/research/capability.py:37
        stages: rephrasing..reporting
    }
    class AgentLoop {
        source: agents/loop/agent_loop.py:173
        +run()
    }
    class AgenticChatPipeline {
        source: agents/chat/agentic_pipeline.py:36
        基类 agents/loop/pipeline.py:217
    }
    class TSChatEngine {
        <<可选引擎 profile>>
        source: packages/chat-engine/
        桥 deeptutor/runtime/ts_engine/client.py:34
    }
    class RunAgenticLoop {
        source: runtime/agentic/loop.py:178
        +run_agentic_loop()
    }
    class BaseAgent {
        source: agents/base_agent.py:33
        +process()
    }
    class ToolRegistry {
        source: runtime/registry/tool_registry.py:58
        +execute(name, **kwargs)
    }
    class BaseTool {
        source: core/tool_protocol.py:261
        +execute(**kwargs)
    }
    class DispatchToolCalls {
        source: runtime/agentic/tool_dispatch.py:127
        +dispatch_tool_calls()
    }
    class ContextBuilder {
        source: services/session/context_builder.py:292
        +build()
    }
    class LLMFactory {
        source: services/llm/factory.py
        +create_client()
    }
    class MemoryStore {
        source: services/memory/store.py:69
        +emit()
        +read_l3_concat()
    }
    class MCPConnectionManager {
        source: services/mcp/manager.py:235
        适配类 MCPToolAdapter:105
    }
    class UnifiedContext {
        source: core/context.py:100
    }
    class StreamEvent {
        source: core/stream.py
    }
    class SQLiteSessionStore {
        source: services/session/sqlite_store.py:246
        +append_turn_event()
        +add_message()
    }

  DesktopShell --> NextJsWebUI
  NextJsWebUI --> UnifiedWebSocket
  TyperCLI --> TurnEngine
  TyperCLI --> TurnRuntimeManager
  DeepTutorApp --> TurnRuntimeManager
  PartnerChannel --> TurnRuntimeManager
  UnifiedWebSocket --> TurnRuntimeManager
  TurnRuntimeManager --> TurnEngine
  TurnEngine --> ChatOrchestrator
  TurnRuntimeManager --> ContextBuilder
  TurnRuntimeManager --> SQLiteSessionStore
  ChatOrchestrator --> CapabilityRegistry
  ChatOrchestrator --> StreamBus
  ModuleCatalog --> CapabilityRegistry
  CapabilityRegistry --> TurnCapability
  TurnCapability <|-- ChatCapability
  TurnCapability <|-- DeepSolveCapability
  TurnCapability <|-- DeepResearchCapability
  ChatCapability --> AgenticChatPipeline
  AgenticChatPipeline --> AgentLoop
  AgentLoop --> TSChatEngine
  DeepResearchCapability --> RunAgenticLoop
  DeepSolveCapability --> AgenticChatPipeline
  AgentLoop --> DispatchToolCalls
  RunAgenticLoop --> DispatchToolCalls
  DispatchToolCalls --> ToolRegistry
  ToolRegistry --> BaseTool
  MCPConnectionManager --> ToolRegistry
  TurnRuntimeManager --> MemoryStore
  AgentLoop --> LLMFactory
  StreamBus --> StreamEvent
```

#### 1.2.3 运行时核心实体（源码级 classDiagram）

下图与 §1.2.2 互补：只画 **`DeepTutor/deeptutor/` 进程内** 的真实 Python 类型与字段关系。`UnifiedContext` 在 v1.7.x 已从「一袋 metadata」拆成 **可序列化字段 + 三个显式子对象**（`runtime` / `interaction` / `capability_output`）+ `extension_state`；物理路径只活在 `runtime.workspace` 里，绝不进模型消息。

```mermaid
classDiagram
    direction TB
    class UnifiedContext {
        +str session_id
        +str user_message
        +list conversation_history
        +list|None enabled_tools
        +list|None allowed_builtin_tools
        +str|None active_capability
        +list knowledge_bases
        +list~Attachment~ attachments
        +dict config_overrides
        +str language
        +str memory_context
        +str learning_journal_context
        +str persona_context
        +str sidebar_context
        +str skills_manifest
        +str source_manifest
        +TurnRuntimeContext runtime
        +InteractionState interaction
        +CapabilityOutput capability_output
        +dict~str,dict~ extension_state
        +dict metadata
        +extension(namespace) dict
    }
    class Attachment {
        +str type
        +str id
        +str extracted_text
        +bool historical
        +str source_message_id
    }
    class TurnRuntimeContext {
        +dict loop_extensions
        +str turn_id
        +wait_for_user_reply()
        +drain_user_inputs() list
        +dict provider_response_state
        +list model_history
        +int min_loop_rounds
        +WorkspaceRuntimeContext workspace
    }
    class WorkspaceRuntimeContext {
        +str workspace_id
        +str root
        +str output_dir
        +str logical_output_dir
        +str security_level
        +str instructions
    }
    class InteractionState {
        +bool end_loop
        +list user_answers
    }
    class CapabilityOutput {
        +str agent_output
        +dict event_metadata
        +bool answer_published
    }
    class TurnRuntimeManager {
        +SessionStoreProtocol store
        -dict~str,_TurnExecution~ _executions
        -dict~str,Queue~ _reply_queues
        -dict~str,TurnInbox~ _inboxes
        +start_turn()
        +subscribe_turn()
        +submit_user_reply()
    }
    class _TurnExecution {
        +str turn_id
        +str session_id
        +Task task
        +list events
        +int next_seq
        +TurnLease lease
        +bool lease_lost
    }
    class ChatOrchestrator {
        +handle(context) AsyncIterator
    }
    class StreamBus {
        +emit(event)
        +subscribe()
        +close()
    }
    class StreamEvent {
        +StreamEventType type
        +str source
        +dict metadata
        +int seq
    }
    class TurnCapability {
        +CapabilityManifest manifest
        +run(context, stream)*
    }
    class AgentLoop {
        +run()
        -_run_loop()
        -_call_llm()
        -_forced_finish()
    }
    class AgentLoopState {
        +int rounds
        +int settlement_rounds
        +list sources
    }
    class BaseTool {
        +get_definition()*
        +execute(**kwargs)*
    }
    class ToolResult {
        +str content
        +dict|None pause_for_user
    }
    class DispatchOutcome {
        +bool pause
        +list tool_messages
    }
    class ContextBuilder {
        +build()
    }
    class SQLiteSessionStore {
        +begin_turn()
        +transition_turn()
        +append_turn_event()
        +get_messages_for_context()
    }
    class MemoryStore {
        +emit(TraceEvent)
        +read_l3_concat()
    }

  UnifiedContext --> Attachment
  UnifiedContext --> TurnRuntimeContext
  UnifiedContext --> InteractionState
  UnifiedContext --> CapabilityOutput
  TurnRuntimeContext --> WorkspaceRuntimeContext
  TurnRuntimeManager --> _TurnExecution
  TurnRuntimeManager ..> ChatOrchestrator
  TurnRuntimeManager ..> ContextBuilder
  TurnRuntimeManager ..> SQLiteSessionStore
  ChatOrchestrator --> StreamBus
  StreamBus --> StreamEvent
  ChatOrchestrator --> TurnCapability
  TurnCapability ..> AgentLoop
  AgentLoop --> AgentLoopState
  AgentLoop ..> DispatchOutcome
  BaseTool ..> ToolResult
  TurnRuntimeManager ..> MemoryStore
```

#### 1.2.4 核心实体属性速查

| 实体 | 源码 | 核心属性 / 方法 | 关系 |
|------|------|-----------------|------|
| **UnifiedContext** | `core/context.py:100` | `session_id`, `user_message`, `conversation_history`, `active_capability`, `enabled_tools`, `capability_output`, `metadata.turn_id` | Turn 输入契约 |
| **Attachment** | `core/context.py:17` | `type`, `id`, `url`/`base64`, `extracted_text`, `historical` | N:1 UnifiedContext |
| **TurnRuntimeManager** | `services/session/turn_runtime.py:26`（55 行门面） | 真实状态在 `turns/lifecycle.py:34` 的 `_executions` / `_reply_queues` / `_inboxes`；`start_turn` 在 `turns/request_preparer.py:182` | Web/API 组合根 |
| **_TurnExecution** | `services/session/_turn_runtime_shared.py:1467` | `turn_id`, `events[]`, `next_seq`, `task`, `subscribers`, `lease` | 进程内 live turn |
| **TurnEngine** | `runtime/turn_engine.py:11` | `execute(context)`；`get_turn_engine()` 单例 | 适配器与 Orchestrator 之间唯一的执行缝 |
| **ChatOrchestrator** | `runtime/orchestrator.py:54` | `_cap_registry`, `_tool_registry`; `handle()` | 薄路由 + StreamBus 生命周期 |
| **StreamBus** | `runtime/stream_bus.py:32` | `_history`, `emit`, `subscribe`, `stage`, `close` | `register_bus(turn_id)`（`:408`）供 WS 重连 |
| **StreamEvent** | `core/stream.py` | `type`, `source`, `stage`, `content`, `metadata`, `seq` | UI/审计投影 |
| **TurnCapability** | `core/capability_protocol.py:46` | `manifest`; `run(ctx, stream)` | L2；拥有整轮（`BaseCapability` 仅为弃用别名，`:85`） |
| **AgentLoop** | `agents/loop/agent_loop.py:173` | `run()`, `_run_loop()`, `_call_llm()`, `_forced_finish()` | narration/finish 语义 |
| **BaseTool** | `core/tool_protocol.py:261` | `get_definition()`, `execute()` → `ToolResult` | L1；单次调用 |
| **dispatch_tool_calls** | `runtime/agentic/tool_dispatch.py:127` | → `DispatchOutcome` | 并行上限 **15**（`:53`） |
| **ContextBuilder** | `services/session/context_builder.py:292` | `build()` → `ContextBuildResult` | turn 开始前摘要 |
| **SQLiteSessionStore** | `services/session/sqlite_store.py:246` | `sessions`, `messages`, `turns`, `turn_events` | 默认持久化 |
| **MemoryStore** | `services/memory/store.py:69` | `emit`, `read_l3_concat`, `update_l2/l3` | L1–L3 |
| **UnifiedWebSocket** | `api/routers/unified_ws.py` | `start_turn`, `subscribe_turn`, `regenerate` | `/api/v1/ws` |

**会话数据四概念**（勿称 L0–L3，避免与 Memory L1–L3、运行时 L7–L1、Tool L1 冲突）：

```mermaid
erDiagram
    sessions ||--o{ messages : contains
    sessions ||--o{ turns : has
    turns ||--o{ turn_events : streams
    messages ||--o{ messages : "parent_message_id branch"

    sessions {
        TEXT id PK
        TEXT preferences_json
        TEXT compressed_summary
        INT summary_up_to_msg_id
    }
    messages {
        INT id PK
        TEXT session_id FK
        INT parent_message_id
    }
    turns {
        TEXT id PK
        TEXT session_id FK
        TEXT status
    }
    turn_events {
        TEXT turn_id FK
        INT seq
        TEXT metadata_json
    }
```

| 概念 | 源码锚点 | 持久化 | 关系与用途 |
|------|----------|--------|------------|
| **Session** | `session_id` | `sessions` + `preferences_json` + 摘要水位 | 根；KB、mastery_path、语言 |
| **Turn** | `turn_id` | `turns` + **`turn_events` 全流** | Session 1:N；执行边界、subscribe、regenerate |
| **Message** | `messages.id`, `parent_message_id` | `messages` | Session 1:N **树**，**跨 Turn**；ContextBuilder、分支 |
| **Agent round（trace）** | `call_id`, `call_role` in metadata | **`turn_events` 子集** | Turn 内 trace；全部已发布答案段 → `messages.content` |

完整字段见 [ENTITY §3](./ENTITY_AND_SEQUENCES.md#3-持久化-ersqlite)；整合叙述见 [all.md §1](./all.md#深入一层会话数据四概念勿与-memory-l1l3--运行时-l7l1--tool-l1-混淆)。

#### 1.2.5 `deeptutor/` 仓库分层目录

顶层包对比 `v1.5.9`（20 个目录）→ 现行（27 个）：**新增 7 个** `modules/ notes/ reading/ textbook_struct/ video_learning/ visualizers/ plugins/`；无整体删除的顶层包，但包**内部**大规模搬迁（`core/agentic/` → `runtime/agentic/`、`core/stream_bus.py` → `runtime/stream_bus.py`、`agents/chat/agent_loop.py` → `agents/loop/`）。

```text
DeepTutor/
├── deeptutor_cli/              # Typer CLI（chat / run / serve / kb / partner）
├── web/                        # Next.js（消费 unified_ws）
├── apps/desktop/               # Open DeepTutor 桌面壳（macOS arm64/x64、Windows）
├── packages/chat-engine/       # 实验性 TypeScript chat engine
└── deeptutor/
    ├── app/                    # DeepTutorApp SDK（facade.py，非 app.py）
    ├── api/routers/            # unified_ws, settings, system, auth, modules…
    ├── modules/                # ★ 声明式模块清单：catalog.py / lifecycle.py / services.py / manifests/
    ├── runtime/                # orchestrator, turn_engine, capability_routing, launcher,
    │                           # registry, bootstrap, stream_bus, ts_engine, coordination,
    │                           # agentic/  ← 原 core/agentic/
    ├── core/                   # context, stream, capability/tool protocol, trace（无 agentic/、无 stream_bus.py）
    ├── capabilities/           # L2 插件 + prompts/{en,zh}/（注意 watch/ 已空，见 PART2 §4）
    ├── agents/                 # loop/（chat loop 全家）、chat/（capability + pipeline）、
    │                           # research/ question/ visualize/ math_animator/ video_lesson/
    ├── tools/                  # 扁平化的内置工具实现（tools/builtin/ 只剩聚合 __init__.py）
    ├── services/
    │   ├── session/            # turns/（六个专职服务）+ context_builder + sqlite_store + _shared
    │   ├── llm/ memory/ rag/ mcp/ config/ skill/ sandbox/ workspace/
    ├── knowledge/ skills/ learning/ book/ co_writer/ partners/
    ├── notes/ reading/ textbook_struct/ video_learning/ visualizers/ plugins/
    ├── i18n/                   # ← 原 core/i18n.py（另见 services/i18n.py）
    ├── multi_user/ events/ config/
```

#### 1.2.6 控制面与数据面分离

| 平面 | 载体 | 谁读写 |
|------|------|--------|
| **控制面** | WS `start_turn` / `submit_user_reply` / `cancel` / `regenerate` | 前端写、TurnRuntime 读 |
| **数据面（模型）** | OpenAI `messages[]` in `UnifiedContext` | AgentLoop / pipeline 追加 |
| **数据面（UI）** | `StreamEvent` 流 | StreamBus → WS / CLI |
| **审计** | `turn_events` 表 + `messages` 表 | TurnRuntime 双写 |

Web 路径唯一执行入口：`TurnRuntimeManager.start_turn` → `ChatOrchestrator.handle`。CLI `deeptutor run` 可直调 Orchestrator（无 TRM 持久化）。

### 1.3 设计不变量（源码级）

| # | 不变量 | 违反时的症状 | 源码锚点 |
|---|--------|--------------|----------|
| 1 | **单一编排入口** — CLI/WS/SDK 均经 `ChatOrchestrator.handle` | 双路径行为分叉、事件格式不一致 | `runtime/orchestrator.py` |
| 2 | **Turn 与 Stream 绑定** — `turn_id` 注册 `StreamBus`，支持重连补发 | WS 断线后 UI 状态错乱 | `runtime/stream_bus.py:408` `register_bus` |
| 3 | **call_role 只标阶段，不删文本** — 每一轮已发布的 content 都进持久化答案（见 §4.5） | 前端把工具前言当最终回复、或答案缺段落 | `agents/loop/agent_loop.py:1249`、`_turn_runtime_shared.py:40` |
| 4 | **Tool 与 Capability 正交** — Tool 单次调用；Capability 拥有整轮 | 在 chat 里硬编码 deep_solve 阶段 | `tool_protocol` / `capability_protocol` |
| 5 | **上下文预算与截断分离** — `context_budget` 仅信息性；截断在 `ContextBuilder` | 误以为 budget 会自动裁剪 | `context_builder.py` |
| 6 | **Memory 可编辑** — L2/L3 为 Markdown + 脚注，用户可手改 | 黑盒向量记忆无法审计 | `services/memory/document.py` |

---

## 第2章：启动与配置

### 2.1 入口点

| 入口 | 路径 | 启动方式 |
|------|------|----------|
| CLI | `deeptutor_cli/main.py` | `deeptutor chat` / `deeptutor run <cap> "..."` |
| API | `deeptutor/api/` + `unified_ws.py` | `deeptutor serve` / `deeptutor start` |
| SDK | `deeptutor/app/facade.py:57` `DeepTutorApp`（`app/` 是包，不是 `app.py`） | `pip install deeptutor` 后 Python 调用 |
| 组合启动 | `runtime/launcher.py` | 后端端口发现 + 前端一起起 |

**关键路径**：Web/CLI 的「发消息」**不**直接调 Capability，而是 `TurnRuntimeManager.start_turn` → 后台 task → `ChatOrchestrator.handle`。

### 2.2 配置原则

**运行时设置** → `data/user/settings/*.json`（`services/config/runtime_settings.py`）

- 项目根 `.env` **故意忽略**（避免与多用户/容器部署冲突）
- 进程环境变量可覆盖 JSON（文档见 `AGENTS.md`）

### 2.3 依赖分层

```
pip install deeptutor       # CLI + Web + 打包前端
pip install deeptutor-cli     # 仅 CLI + LLM + RAG
.[server] / .[partners] / .[math-animator]  # 可选 extra
```

---

## 第3章：ChatOrchestrator — 统一编排入口

### 3.1 设计原理

| 原理 | 含义 |
|------|------|
| **薄编排** | Orchestrator 不做 LLM 调用、不做持久化；只路由 Capability + 管理 StreamBus 生命周期 |
| **默认 chat** | `active_capability is None` → `"chat"`（`runtime/orchestrator.py:113`） |
| **失败可观测** | 未知 capability 仍走完整 Stream 协议（ERROR + DONE），前端无需特殊分支 |
| **完成广播** | `EventBus.CAPABILITY_COMPLETE` 供 Partners / 分析模块订阅 |
| **执行缝只有一条** | 适配器不直接调 Orchestrator，而经 `TurnEngine.execute()`（`runtime/turn_engine.py:11`） |

**TurnEngine（v1.7.x 新增，文档此前缺位）**：`TurnEngine` 是「所有应用适配器共用的下层执行引擎」——它只负责懒加载 `ChatOrchestrator`（避免进程启动期的 provider/plugin import 副作用）并留出一个稳定的测试/嵌入打桩点，包一层 `interactive_memory_scope()`。`get_turn_engine()`（`:36`）是进程级单例；`TurnRuntimeManager` 在 `turns/lifecycle.py:54` 持有它，`turns/executor.py:1122` 用它 `async for event in self.turn_engine.execute(context)`。CLI 同样走这一层，因此「Web 经 TRM、CLI 直调 Orchestrator」的说法不再准确——**两条路都汇聚到 TurnEngine → ChatOrchestrator**。

**自动 capability 路由（此前完全缺位）**：`runtime/capability_routing.py` 在 **建 turn 之前** 做一次纯规则的路由，与 Orchestrator 无关：

| 元素 | 位置 | 语义 |
|------|------|------|
| `CapabilityRoute` | `runtime/capability_routing.py:11` | `requested_capability` / `capability` / `confidence` / `strategy` / `reason`，`as_metadata()` 直接进 DONE 事件 |
| `auto_routed` | `:28` | `capability != requested_capability` 才为真 |
| `route_explicit_quiz_request` | `:49` | 唯一现行规则：中英「生成/给我出…测验题」→ `deep_question`（`confidence=0.96`，`strategy="rule"`） |

两条刻意的边界写在该函数 docstring 里：**已选 capability 时绝不改写**（`requested != "chat"` 直接返回 `None`）；**处在 workspace 里的会话绝不改写**——workspace 是一个「 standing commitment」（掌握度路径、正在读的文档），自动路由会把 tutor loop 与目标地图丢掉。命中的 route 会由 `turns/executor.py` 塞进 `DONE` 事件的 `metadata.capability_route`，便于观测「用户其实想要什么」。开关来自 `payload["auto_route"]`，缺省时读 `load_system_settings()`（`turns/request_preparer.py:212` 起）。

### 3.2 职责（源码）

```54:72:DeepTutor/deeptutor/runtime/orchestrator.py
class ChatOrchestrator:
    """
    Routes a ``UnifiedContext`` to the correct capability, manages
    the ``StreamBus`` lifecycle, and publishes completion events.
    """

    def __init__(self, capability_registry=None) -> None:  # noqa: ANN001
        self._cap_registry = capability_registry or get_capability_registry()
        self._tool_registry = get_tool_registry()

    async def handle(self, context: UnifiedContext) -> AsyncIterator[StreamEvent]:
        """
        Execute a single user turn and yield streaming events.

        If ``context.active_capability`` is set, the corresponding capability
        handles the turn. Otherwise, the default ``chat`` capability is used.
        """
```

### 3.3 控制流

```mermaid
flowchart TD
    IN["UnifiedContext<br/>(已由 TurnRuntime 填充)"] --> SID{session_id?}
    SID -->|空| GEN["uuid4()"]
    SID -->|有| CAP
    GEN --> CAP{active_capability}
    CAP -->|None| CHAT["chat"]
    CAP -->|deep_solve| DS["CapabilityRegistry.get"]
    CAP -->|其他| CX["CapabilityRegistry.get"]
    CHAT --> LOOKUP{capability exists?}
    DS --> LOOKUP
    CX --> LOOKUP
    LOOKUP -->|否| ERR["bus.error + DONE failed"]
    LOOKUP -->|是| SESS["yield SESSION event"]
    SESS --> REG["register_bus(turn_id)"]
    REG --> TASK["asyncio.create_task(capability.run)"]
    TASK --> SUB["async for bus.subscribe"]
    SUB --> OUT["yield StreamEvent"]
    TASK --> DONE["bus DONE + close + unregister"]
    DONE --> EVT["EventBus CAPABILITY_COMPLETE"]
```

### 3.4 StreamBus 生命周期

```mermaid
sequenceDiagram
    participant TRM as TurnRuntimeManager
    participant TE as TurnEngine
    participant ORCH as ChatOrchestrator
    participant BUS as StreamBus
    participant CAP as TurnCapability
    participant WS as WebSocket Client

    TRM->>TE: execute(UnifiedContext)
    TE->>ORCH: handle(context)
    ORCH->>BUS: create + register_bus(turn_id)
    ORCH->>CAP: create_task(run(ctx, bus))
    loop subscribe
        ORCH->>WS: yield StreamEvent
    end
    CAP->>BUS: stage/content/tool_* / RESULT / DONE
    ORCH->>BUS: unregister_bus
    ORCH->>TRM: _publish_completion
```

阶段约定：

1. 创建 `StreamBus`（`runtime/stream_bus.py:32`），若 `metadata.turn_id` 存在则 `register_bus(turn_id)`（`runtime/stream_bus.py:408`，支持 WS 中途 `subscribe_turn`）
2. Capability 内 `async with stream.stage(...)` 发 `STAGE_START/END`
3. `finally` 块发 `DONE`（`metadata.status` = completed/failed），`close()`，`unregister_bus`
4. 外层 `await task` 确保 capability 完全结束后再发 `CAPABILITY_COMPLETE`

### 3.5 与 TurnRuntime 的分工

| 组件 | 负责 | 不负责 |
|------|------|--------|
| `TurnRuntimeManager`（门面） | 建 turn、持久化事件、组装 `UnifiedContext`、ask_user 队列 | Capability 选择逻辑 |
| `TurnEngine` | 懒建 Orchestrator、memory scope、统一打桩点 | 路由细节、持久化 |
| `ChatOrchestrator` | Capability 路由、StreamBus、完成事件 | 用户消息入库、历史裁剪 |

---

## 第4章：TurnRuntimeManager — Turn 执行与持久化边界

### 4.1 设计原理

TurnRuntime 是 **Web/API 路径的「Session Io」**：把一次用户提交变成后台 asyncio 任务，并把 `StreamEvent` **同时** 推给 live 订阅者与 SQLite `turn_events`。

**但它已经不是一个千行大类。** `services/session/turn_runtime.py` 现在只有 **55 行**，文件头一行 docstring 就写明「Compatibility facade for the decomposed v2 turn services」：

```26:33:DeepTutor/deeptutor/services/session/turn_runtime.py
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

即 `TurnRuntimeManager` = **六个专职服务的多重继承组合**（全部来自 `services/session/turns/`）+ 一个 PEP 562 的 `__getattr__`（`:19`），把私有 helper 转发到 `_turn_runtime_shared`，以免把 1,200 行的取值层复制回兼容模块。六个服务：

| 服务 | 文件 | 职责 |
|------|------|------|
| `TurnRequestPreparer` | `turns/request_preparer.py:130` | `start_turn`（`:182`）、`regenerate_last_turn`（`:1014`）：payload 规范化（`TurnRequest.model_validate`）、persona/语言/KB 合并、多用户 LLM 授权、capability config 校验、auto-route 决策 |
| `TurnContextAssembler` | `turns/context_assembler.py:11` | `_create_context_builder(tutoring=…)`：把 ContextBuilder 的构造与档位选择收在一处 |
| `LearningTurnAdapter` | `turns/learning_adapter.py:22` | 掌握度学习闭环：path lease 获取/释放、卡片答案提交与判分、跳题、组内拒绝发布 |
| `TurnExecutor` | `turns/executor.py:70` | `_run_turn`（`:143`）主路径：附件、事件 fanout、答案段累积、memory emit、终态 |
| `TurnLifecycle` | `turns/lifecycle.py:34` | **真正持有状态**：`store` / `coordinator` / `owner_id` / `turn_engine` / `_executions` / `_inboxes` / `_reply_queues`；`cancel_turn`（`:311`）、`subscribe_turn`（`:382`）、`close()` |
| `SessionTitleService` | `turns/title_service.py:25` | `_maybe_generate_session_title`（`:35`） |

`turns/` 里还有两个 **不** 被门面继承的协作者：`TurnInbox`（`turns/inbox.py:17`，ask_user 回复的按 `command_id` 结构化收件箱）与 `apply_resource_reuse`（`turns/resource_reuse.py:6`）。

| 原理 | 含义 |
|------|------|
| **进程本地 liveness** | `running` 状态以 `_executions` 为准；跨进程真相由 `runtime/coordination/`（`TurnLease` / fencing token / `RuntimeCoordinator`）裁决——`transition_turn` 带 `expected_status` 与 `fencing_token`，令牌过期直接拒 |
| **双通道事件** | 内存 `execution.events` + DB `append_turn_event`，`seq` 单调递增 |
| **答案与轨迹分离（语义已反转）** | 见 §4.5：现行 **每一轮已发布的文本都进答案**，不再丢弃 narration 段 |
| **暂停可恢复** | `ask_user` 通过 `_reply_queues[turn_id]` + `_inboxes[turn_id]` 与 WS `submit_user_reply` 对接 |

### 4.2 核心数据结构

`_TurnExecution` 已随拆分搬到 `services/session/_turn_runtime_shared.py`（`:1467`），并长出协调字段：

```1466:1484:DeepTutor/deeptutor/services/session/_turn_runtime_shared.py
@dataclass
class _TurnExecution:
    turn_id: str
    session_id: str
    capability: str
    payload: dict[str, Any]
    task: asyncio.Task[None] | None = None
    # True while the turn is parked inside ``ask_user`` waiting for a learner
    # reply. Such a turn holds its resources (notably a mastery path lease)
    # but is doing no work, so another turn may take over from it.
    awaiting_user_reply: bool = False
    subscribers: list[_LiveSubscriber] = field(default_factory=list)
    events: list[dict[str, Any]] = field(default_factory=list)
    next_seq: int = 1
    flush_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    flush_task: asyncio.Task[None] | None = None
    events_persisted: bool = False
    persisted_events: list[dict[str, Any]] = field(default_factory=list)
    events_flushed: bool = False
```

（`:1485` 往后还有 `lease: TurnLease | None`、`coordination_task`、`lease_lost`、`shutdown_requested`。）状态字典本身不再写在门面里：`_executions` / `_reply_queues` / `_inboxes` 在 `turns/lifecycle.py:65-73` 的 `TurnLifecycle.__init__` 初始化，各服务通过 `if TYPE_CHECKING` 声明它们（如 `turns/executor.py:76-77`）。

### 4.3 `start_turn` 阶段表

| 阶段 | 行为 | 源码要点 |
|------|------|----------|
| S0 | `_ensure_accepting_turns()`、workspace 已归档则拒绝 | `turns/request_preparer.py:189-197` |
| S1 | `TurnRequest.model_validate` 规范化 payload（剥 `type` 等 runtime-only 键）、`validate_capability_config` | `:200`；校验在 `runtime/request_contracts.py` |
| S2 | 缺省 `language` 取 `get_response_language()`；拆 `_resource_reuse` / `_persistent_knowledge_bases` / `auto_route` | `:203-215` |
| S3 | `ensure_session`、合并 preferences（persona、llm_selection、tools、KB）；多用户 `apply_allowed_llm_selection` | |
| S4 | `begin_turn`（store 侧；`create_turn` 现只是它的薄封装，`sqlite_store.py:1593`）、注册 `_TurnExecution`、发 `SESSION` 事件 | 孤儿恢复改由 coordinator/lease 判定，见 §4.6 |
| S5 | `asyncio.create_task(_run_turn)` | 后台执行 |

### 4.4 `_run_turn` 主路径

```mermaid
sequenceDiagram
    participant TRM as TurnExecutor._run_turn
    participant CB as ContextBuilder
    participant MS as MemoryStore
    participant TE as TurnEngine
    participant ORCH as ChatOrchestrator
    participant STORE as SessionStore

    TRM->>TRM: reply_queue/_inboxes[turn_id] 建立（executor.py:179）
    TRM->>TRM: 附件入库 + 文档抽取
    TRM->>CB: build(session_id, llm_config)
    CB-->>TRM: conversation_history + summary events
    TRM->>MS: read_snapshot / memory_context 注入
    TRM->>TRM: 构造 UnifiedContext
    TRM->>TE: async for turn_engine.execute(context)
    TE->>ORCH: handle(context)
    loop 每个 StreamEvent
        TRM->>TRM: _publish_live_event (seq++) + _stamp_content_offset
        TRM->>TRM: 累积 assistant_events / content_segments
    end
    TRM->>STORE: add_message(user/assistant)
    TRM->>STORE: transition_turn / update_turn_status
    TRM->>STORE: flush turn_events
```

### 4.5 narration 过滤与持久化答案

**这一节此前写的机制已被推翻。** 旧文档描述的 `_narration_marker_call_id`（识别 narration 轮并在拼答案时排除其 `call_id`）在现行源码中 **已不存在**（全仓 `grep -rn narration_marker` 无命中）。

替换它的是提交 `541b7f4f1`（2026-09-11，"feat(chat): let a turn read as a running account instead of an answer with hidden working"）：**每一轮已发布的文本都属于答案，按书写顺序保留**，工具调用只是插在文本之间的卡片。判据从「角色」换成「这段 content 是不是已发布的 answer 段」：

```40:47:DeepTutor/deeptutor/services/session/_turn_runtime_shared.py
def _should_capture_assistant_content(event: StreamEvent) -> bool:
    if event.type != StreamEventType.CONTENT:
        return False
    metadata = event.metadata or {}
    call_id = metadata.get("call_id")
    if not call_id:
        return True
    return metadata.get("call_kind") in _ANSWER_CONTENT_CALL_KINDS
```

其中 `_ANSWER_CONTENT_CALL_KINDS = frozenset({"llm_final_response", "agent_loop_round"})`（`_turn_runtime_shared.py:36`）。收集与拼接在 `turns/executor.py:1145-1147` / `:164`：

```103:107:DeepTutor/deeptutor/services/session/_turn_runtime_shared.py
def _assemble_persisted_answer(
    content_segments: Sequence[tuple[str | None, str]],
) -> str:
    """Replay all published answer text, including commentary before tool calls."""
    return clean_thinking_tags("".join(text for _call_id, text in content_segments))
```

`call_role` 仍在发，但语义降为 **阶段标注**（`agents/loop/agent_loop.py:1249`），不再决定去向；`answer_visible` 现在 **恒为 `True`**（`:1254`），只为兼容保留——loop docstring 明说「a capability finish check must never retract it」。附带变化：每个非 `done/session` 事件在入库前会被 `_stamp_content_offset`（`_turn_runtime_shared.py:266`）打上「它落在答案文本的第几个字符处」，让重载后的 turn 能把卡片/工具摆在流式时相同的位置。

### 4.6 `subscribe_turn` 与重连

```mermaid
flowchart TD
    A["get_turn_events(after_seq)"] --> B["注册 live subscriber"]
    B --> C["replay execution.events > last_seq"]
    C --> D{execution 仍存在?}
    D -->|否| E["DB catchup + lease 判定"]
    D -->|是| F["queue.get() 直到 None"]
    E --> G["合成 DONE 若缺失"]
    F --> G
```

- `subscribe_turn` 实现在 `turns/lifecycle.py:382`；`after_seq` 支持 WS 断线续传
- 若 live 结束未见 `DONE`，对 **已终止** turn 合成 `synthesized: true` 的 DONE（`ask_user` 暂停中的 running turn **不**合成，避免 UI 误判完成）
- **孤儿 turn 的判定已换机制**：旧的 `_recover_orphan_running_turns_for_session` / `_fail_orphan_running_turn` 两个函数名在现行源码中都不存在。现在由 `runtime/coordination/` 的 lease + fencing token 决定（`TurnLease`、`types.py:45`），store 只提供 `list_active_turns`（`sqlite_store.py:1655`）与 `list_orphaned_failed_turns`（`:1672`）；`_INTERRUPTED_TURN_ERROR` 文案仍在 `_turn_runtime_shared.py:327`。具体恢复策略本轮 **未逐一验证**。

### 4.7 Regenerate / Cancel / ask_user

| API | 语义 | 位置 |
|-----|------|------|
| `regenerate_last_turn` | 删尾部 assistant、新 `turn_id`、`_persist_user_message=False` | `turns/request_preparer.py:1014` |
| `cancel_turn` | `task.cancel()` + status `cancelled` | `turns/lifecycle.py:311` |
| `submit_user_reply` | 向 `_reply_queues[turn_id]` 投递（v2 结构走 `_inboxes[turn_id]`），AgentLoop 内 `await` 恢复 | `turns/lifecycle.py` |

---

## 第5章：双层插件：Tool vs Capability

### 5.1 设计原理

```mermaid
graph LR
    subgraph L1["Level 1 — Tool"]
        T["单次函数调用<br/>LLM 在 loop 内选择"]
    end
    subgraph L2["Level 2 — Capability"]
        C["多阶段管线<br/>拥有整轮 Turn"]
    end
    U["用户/CLI active_capability"] --> C
    C --> AL["AgentLoop / Pipeline"]
    AL --> T
```

| | Tool | Capability |
|--|------|------------|
| **协议** | `core/tool_protocol.py` `BaseTool`（`:261`） | `core/capability_protocol.py` **`TurnCapability`**（`:46`） |
| **注册** | `runtime/registry/tool_registry.py:58` `load_builtins()` ← `tools/builtin_specs.py:44` ← `modules/manifests/*.json` | `runtime/registry/capability_registry.py:58` ← `runtime/bootstrap/builtin_capabilities.py:17` ← 同一批 manifest |
| **声明处** | manifest 的 `"tools"` 段（`class_path` + `order`） | manifest 的 `"capabilities"` / `"loops"` 段 |
| **粒度** | 一次 `execute()` | `run(ctx, stream)` 多 stage |
| **用户感知** | Settings 开关 / `--tool` | `deeptutor run <cap>` / UI 模式 |
| **结束契约** | 返回 `ToolResult` | `emit_capability_result()` 统一信封（`agents/_shared/capability_result.py:21`） |

> **改名要点**：抽象基类现在叫 **`TurnCapability`**。`BaseCapability` 只剩 PEP 562 的兼容别名（`core/capability_protocol.py:85`-`:93`），取用时会发 `DeprecationWarning`：「BaseCapability is deprecated; use TurnCapability. It will be removed in v3.」。旧文档全篇写的 `BaseCapability` 都应读作 `TurnCapability`。

### 5.2 Level 1 — Tools

```77:91:DeepTutor/deeptutor/core/tool_protocol.py
@dataclass
class ToolDefinition:
    """
    Metadata that describes a tool to the LLM (OpenAI function-calling format).

    ``raw_parameters`` carries a complete JSON-Schema object verbatim and
    takes precedence over ``parameters`` — used by adapter tools (e.g. MCP)
    whose upstream schemas are arbitrary JSON Schema that would be lossy to
    re-encode as :class:`ToolParameter` rows.
    """

    name: str
    description: str
    parameters: list[ToolParameter] = field(default_factory=list)
    raw_parameters: dict[str, Any] | None = None
```

**条件挂载**（`agents/_shared/tool_composition.py`；`_CONDITIONAL_MOUNT_FLAGS` 在 `:48`，`ToolMountFlags` 在 `:163`，`compose_enabled_tools` 在 `:192`）。现行条目比旧文档多得多，且 **`code_execution` / `has_code` 已整体下线**：

```48:69:DeepTutor/deeptutor/agents/_shared/tool_composition.py
_CONDITIONAL_MOUNT_FLAGS: dict[str, str] = {
    "preprint": "has_scientific_research",
    "research_audit": "has_scientific_research",
    "research_lit": "has_scientific_research",
    "rag": "has_kb",
    "kb_files": "has_kb",
    "knowledge_frontier": "has_kb",
    "read_source": "has_sources",
    "propose_book_edit": "has_book_authoring",
    "read_memory": "has_memory",
    "list_favorites": "has_notebooks",
    "save_favorite": "has_notebooks",
    "question_bank": "has_question_bank",
    "read_skill": "has_skills",
    "load_tools": "has_deferred_tools",
    # The single execution surface for source code and shell scripts.
    "exec": "has_exec",
    "mastery_topics": "has_mastery_topics",
    "mastery_sessions": "has_mastery_nav",
    "mastery_open_session": "has_mastery_nav",
    "mastery_new_session": "has_mastery_nav",
}
```

`compose_enabled_tools(user_toggles, ToolMountFlags)` = 用户 toggles ∪ 上下文门控 ∪ `--tool` 强制。注意 `load_tools` 的门已从 `has_skills` 改成 **`has_deferred_tools`**。

### 5.3 Level 2 — Capabilities

下表的 Stages 与引擎都取自 manifest 的 `manifest.stages` 与 capability/loop 实现（HEAD `1284116f9`）。**注意：`deep_solve` 已经不是「多 BaseAgent 三阶段管线」**——它复用 chat agent loop，只加一条确定性脊柱。

| Capability | manifest stages | 引擎（实测） | 类路径 |
|------------|-----------------|--------------|--------|
| `chat` | `exploring`, `responding` | `AgenticChatPipeline` → `AgentLoop` | `agents/chat/capability.py:12` |
| `mastery_path` | `responding` | 同上 + mastery 工具 + `MasteryLoopCapability` | `capabilities/mastery/capability.py` |
| `deep_solve` | `responding` | **`AgenticChatPipeline` + SolveLoopCapability + 3 个 solve 工具** | `capabilities/solve/capability.py:62` |
| `deep_research` | rephrasing → decomposing → researching → reporting | `ResearchPipeline` + `run_agentic_loop` | `agents/research/capability.py:37` |
| `deep_question` | `ideation`, `generation` | 自研 pipeline（+ `FollowupAgent`） | `agents/question/capability.py:29` |
| `visualize` | analyzing / generating / reviewing（+ manim 段） | `VisualizationLoopCapability`（走 chat engine）/ manim 分支 | `agents/visualize/capability.py:89` |
| `math_animator` | concept_* → render_output | 6 个 `BaseAgent` 长 pipeline | `agents/math_animator/capability.py:19` |
| `immersive_reading` | `responding` | `AgenticChatPipeline` + reading 工具面 | `capabilities/reading/mode.py:41` |
| `video_lesson` | code_generation / render_check / render_output | Remotion 渲染管线 | `agents/video_lesson/capability.py` |
| `audio_overview` | retrieving / script_writing / voice_generation / publishing | pipeline | `capabilities/audio_overview/capability.py` |

**统一结果信封**：`agents/_shared/capability_result.py:21` → `emit_capability_result(...)`。（旧文档写的 `capabilities/_shared.py` **从未存在过**，属文档自身错误。）

**两类 L2 挂载要分清**（这是文档此前缺位的关键区分）：

| 挂载 | manifest 段 | 基类/协议 | 作用 |
|------|-------------|-----------|------|
| **Turn capability** | `"capabilities"` | `TurnCapability` | 拥有整轮，Orchestrator 直接 `run()` |
| **Loop capability** | `"loops"` | `LoopExtension`（`capabilities/registry.py:29` 描述符） | 寄生在 chat loop 上：注入 system block、augment kwargs、owned tools |

`loops` 里共 **15** 项：`ask_questions` `subagent` `explore_context` `setup` `creator`（core）、`obsidian` `marginnote4` `ima`（knowledge）、`mastery`、`solve`、`immersive_reading`、`visualization_generation`、`notes`、`partner_authoring` `partner_group`。

### 5.4 何时用哪种引擎

```mermaid
flowchart TD
    Q{"active_capability?"}
    Q -->|chat / mastery / solve / reading| AL["AgentLoop<br/>OpenAI tool_calls<br/>（loop capability 挂脊柱）"]
    Q -->|deep_research blocks/report| RAL["run_agentic_loop<br/>runtime/agentic/loop.py:178<br/>首行 label"]
    Q -->|math_animator / visualize manim| BA["BaseAgent.process<br/>YAML prompt 管线"]
    Q -->|chat-engine profile| TSE["TS scheduler<br/>packages/chat-engine"]
```

---

## 第6章：Message 与 StreamEvent 三层投影

### 6.1 两套协议

```mermaid
flowchart LR
    subgraph LLM["LLM 层 messages[]"]
        SYS["system: PromptBlocks 拼接"]
        USR["user / assistant / tool"]
    end
    subgraph STREAM["流层 StreamEvent"]
        SE["STAGE_START | CONTENT | TOOL_CALL | ..."]
    end
    subgraph STORE["持久化"]
        MSG["session messages 表"]
        TE["turn_events 表 seq"]
    end

    LLM -->|"回合结束摘要"| MSG
    STREAM --> TE
    STREAM -->|"WebSocket"| UI
```

### 6.2 StreamEventType

`core/stream.py:17-33` 共 15 个枚举值，与 ENTITY §2.3 清单逐项一致：`STAGE_START/END`、`THINKING`、`OBSERVATION`、`CONTENT`、`TOOL_CALL/TOOL_RESULT`、`PROGRESS`、`SOURCES`、`RESULT`、`ERROR`、`SESSION`、`SESSION_META`、`DONE`、`WAIT_FOR_INPUT`。

| 类型 | 用途 |
|------|------|
| `STAGE_START/END` | Capability 阶段边界 |
| `THINKING/CONTENT` | 模型输出分流 |
| `TOOL_CALL/TOOL_RESULT` | 工具轨迹 |
| `RESULT` | capability 结束信封 |
| `WAIT_FOR_INPUT` | `ask_user` 暂停 |
| `DONE` | Turn 终止（含 status；可带 `metadata.capability_route`） |

`StreamEvent` 含 `session_id`、`turn_id`、`seq`（有序回放）。

### 6.3 Chat PromptBlocks

`LoopPromptAssembler`（`agents/loop/prompt_blocks.py:43`；`ChatPromptAssembler` 是其向后兼容别名，`:331`）将 blocks 排序拼接为 **单一 system string**。基础 preamble 见 `:200-205`（`general` → `runtime_context` → `runtime_policy` → `loop`），其余 block 按内容有无追加：

| PromptBlock.name | 段落 |
|----------------|------|
| `general` / `runtime_context` / `runtime_policy` / `loop` | 固定 preamble |
| `persona_style` | Persona |
| `memory` | memory_context |
| `learning_journal` | 学习日志快照（新） |
| `tools` / `extended_tools` | 工具清单 / 延迟工具清单 |
| `skills` | skills_manifest |
| `sources` | 附件源 manifest |
| `notebooks` / `workspace` / `workspace_instructions` | 笔记本与 workspace（新） |
| `knowledge_base_note` | KB 说明 |
| `capability` | 独占 capability playbook |

`context_budget.py`（`agents/loop/context_budget.py:145` `build_context_budget`，`:37` `_BLOCK_SEGMENTS`）在每轮 LLM 调用后统计 token 占用（**信息性**，不阻断）。

---

## 第7章：AgentLoop — narration / finish 语义

**文件已搬家**：`agents/chat/agent_loop.py` → **`agents/loop/agent_loop.py`**（`class AgentLoop` 在 `:173`）。`agents/loop/` 是一个独立包：`agent_loop.py` `pipeline.py` `loop_host.py` `loop_state.py` `prompt_blocks.py` `context_budget.py` `reasoning_recovery.py` `dsml_tool_calls.py` `native_*.py` `python_scheduler.py` `ask_user_drafts.py`；`agents/chat/` 只剩 `capability.py`、`agentic_pipeline.py`、`prompts/`。

### 7.1 设计声明（源码注释）

```1:16:DeepTutor/deeptutor/agents/loop/agent_loop.py
"""Single-loop chat agent.

One chat turn = ONE agent loop over a single growing conversation:

* each round is one LLM call; its text streams to the user as a ``content``
  block, and its tool calls are dispatched with their ``role=tool`` results
  appended back into the conversation;
* every round's text is part of the answer, in the order it was written. A
  round that DOES call tools has written *commentary* — what it is about to do
  and why — and the loop continues; the reader keeps that text, with the tool
  work rendered inline beneath it, the way a terminal agent reads;
* a round that calls NO tools is the ``finish``: its text closes the answer and
  the loop ends (the model deciding it is done; a first round without tool
  calls is the "no exploration needed" fast path);
* if the exploration budget runs out while work is still in protocol, a
  small bounded settlement phase keeps tools available for already-started
```

**无单独 respond pass** — 每轮文本 **实时流式** 且 **一律保留**。轮次结束时 `call_role` 只描述「本轮处于哪个阶段」，不再决定文本去向（见 §4.5 与 §7.4）。

### 7.2 设计原理

| 原理 | 含义 |
|------|------|
| **流式即真相** | 不猜测「这段文字是中间态还是最终答案」；已流出的就是答案的一部分 |
| **单会话增长** | 同一 `messages[]` 贯穿 exploration + settlement + finish |
| **预算分层** | exploration 预算 + `MAX_SETTLEMENT_ROUNDS=3`（`agents/loop/agent_loop.py:104`）+ 一次 forced finish |
| **可恢复失败** | 非首轮 LLM 失败 → `_forced_finish`（`:408`）salvage，而非丢 turn |
| **双调度器** | 默认 Python scheduler（`loop/python_scheduler.py`）；`DEEPTUTOR_CHAT_ENGINE=typescript[-native]` 时经 `loop/native_adapter.py:164 run_native_turn` 走 TS 引擎 |

### 7.3 状态机

```mermaid
stateDiagram-v2
    [*] --> Round: 构建 messages
    Round --> HasTools: tool_calls 非空
    Round --> Truncated: finish_reason length
    Round --> Finish: 无 tool_calls
    Truncated --> Round: 追加 continue 指令
    HasTools --> Dispatch: dispatch_tool_calls
    Dispatch --> AskUser: pause
    Dispatch --> Terminate: terminate tool
    Dispatch --> Round: tool results 追加
    AskUser --> [*]: WAIT_FOR_INPUT 未完成
    Terminate --> [*]: emit_capability_result
    Round --> Settlement: exploration 预算用尽
    Settlement --> Round: settlement_rounds < 3
    Settlement --> ForceFinish: settlement 用尽仍要 tools
    ForceFinish --> [*]
    Finish --> [*]: call_role=finish
```

### 7.4 `call_role` 发射逻辑

```1242:1254:DeepTutor/deeptutor/agents/loop/agent_loop.py
        completion_metadata: dict[str, Any] = {
            "trace_kind": "call_status",
            "call_state": "complete",
            # ``call_role`` states this round's PHASE, not whether its text is
            # shown: ``narration`` is mid-turn commentary (more work follows),
            # ``finish`` is the terminal round. Token-truncated output is
            # visible but not terminal, so it stays ``narration``.
            "call_role": "narration" if tool_calls or truncated_round else "finish",
            # Every round's prose belongs to the answer, in the order it was
            # written. Commentary written before a tool call is what the reader
            # is told while the work happens, not an internal preamble to hide,
            # and a capability finish check must never retract it.
            "answer_visible": True,
```

| `call_role` | 条件 | UI / 持久化 |
|-------------|------|-------------|
| `narration` | 本轮有 tool_calls，或 token 截断续写中 | **文本仍进答案**；仅表示「后面还有活」 |
| `finish` | 无 tool_calls 且非截断续写 | 文本收尾答案 |
| `answer_visible` | 现 **恒 `True`** | 兼容字段；finish 检查不得撤回已发布文本 |

### 7.5 Settlement 与 Forced Finish

- **Exploration rounds** — `effective_max_rounds(context)`，默认来自 chat params
- **Settlement** — 预算用尽后注入 settle 指令（`_settle_exhausted_instruction`），仍允许 tools（含 ask_user 边界）
- **Forced finish** — settlement 用尽后 `tool_schemas=None` 强制无工具一轮（`agents/loop/agent_loop.py:408`）

### 7.6 Context Checkpoint

工具可通过 `metadata._context_checkpoint.summary` 触发 `_fold_context_checkpoint`（`agents/loop/agent_loop.py`）：将 checkpoint 之前 messages 折叠为一条 system `[Context checkpoint]`，防止长工具输出撑爆窗口。`solve_finish_step` 就是靠它做「每步收尾折叠」（取代旧 pipeline 的每步消息重置）。

---

## 第8章：dispatch_tool_calls — 并行工具分发

### 8.1 设计原理

**搬家**：`core/agentic/tool_dispatch.py` → **`runtime/agentic/tool_dispatch.py`**（`dispatch_tool_calls` 在 `:127`，`DispatchOutcome` 在 `:104`）。它仍是 capability 无关原语：

| 原理 | 含义 |
|------|------|
| **并行默认** | `asyncio.gather`，上限 **`MAX_PARALLEL_TOOL_CALLS = 15`**（`:53`；基线 v1.5.9 为 8） |
| **批内去重** | 相同 (tool, args) 只执行一次；`ask_user` 更严：批内第二个一律 stub |
| **子轨迹隔离** | 每个 tool call 独立 `call_id` trace |
| **失败可恢复** | 单工具失败用 `progress`+`call_state=error`，不升维为 turn 级 ERROR |
| **pause 优先** | 第一个 `pause_for_user` 获胜；其他 parallel 工具仍执行 |

### 8.2 DispatchOutcome

```103:124:DeepTutor/deeptutor/runtime/agentic/tool_dispatch.py
@dataclass(frozen=True)
class DispatchOutcome:
    """Aggregated result of one iteration's tool dispatch.

    * ``terminate`` — a tool requested the loop end after this iteration; its
      content becomes the terminal assistant artefact. No built-in chat tool
      currently uses this; ``ask_user`` switched to ``pause`` instead.
    * ``pause`` (e.g. ``ask_user``) — the turn stays alive; the caller awaits
      a user reply, substitutes it into the matching ``role=tool`` message,
      and resumes iterating. The first tool to request pause wins; other
      parallel tools still execute and their results ride along.
    """

    sources: list[dict[str, Any]] = field(default_factory=list)
    tool_messages: list[dict[str, Any]] = field(default_factory=list)
    model_messages: list[dict[str, Any]] = field(default_factory=list, repr=False)
    tool_metadata_by_id: dict[str, dict[str, Any]] = field(default_factory=dict)
    terminate: bool = False
    terminate_payload: dict[str, Any] | None = None
    pause: bool = False
    pause_payload: dict[str, Any] | None = None
    pause_tool_call_id: str | None = None
```

`model_messages` 是新增字段：给模型的表示与给 UI/存储的 `tool_messages` 分离。

### 8.3 执行流

```mermaid
sequenceDiagram
    participant AL as AgentLoop
    participant DT as dispatch_tool_calls
    participant REG as ToolRegistry
    participant BUS as StreamBus

    AL->>DT: tool_calls[], context, stream
    DT->>DT: _prepare_tool_args (kwarg_augmenter)
    DT->>DT: _detect_duplicate_calls
    loop 每个 tool (parallel, ≤15)
        DT->>BUS: tool_call event
        DT->>REG: execute(event_sink=...)
        REG-->>DT: ToolResult
        DT->>BUS: tool_result / progress terminal
    end
    DT-->>AL: DispatchOutcome
    AL->>AL: messages.extend(tool_messages)
```

超出上限的调用不会被静默丢弃：`:152` 起把溢出部分标成「本轮最多 N 个工具调用」的说明性结果，模型下一轮可续。

### 8.4 可注入钩子

| 钩子 | 用途 |
|------|------|
| `kwarg_augmenter` | chat 注入 `source_index` 等服务端字段；loop capability 的 `augment_kwargs` 也走这条 |
| `retrieve_meta_factory` | RAG 类工具 UI 显示为 Retrieve 子轨迹（chat 侧见 `agents/loop/pipeline.py:1279`） |
| `unknown_error_message_factory` | i18n 错误文案 |
| `_provider_of`（`:716`） | 派发时写入 `metadata.tool_provider`，用于 MCP 来源识别 |

`execute_tool_call` 也可被 capability **单工具**路径直接调用（不经并行批）。

---

## 第9章：ContextBuilder — 历史裁剪与 LLM 摘要

### 9.1 设计原理

| 原理 | 含义 |
|------|------|
| **预算比例制** | `history_budget = context_window × 0.35`（`services/session/context_builder.py:302`）；summary 占 budget 的 40% |
| **水位线** | `summary_up_to_msg_id` 标记已摘要消息；仅成功摘要后推进 |
| **分支安全** | edit-branch 时若水位线不在祖先链上，丢弃旧 summary 重建 |
| **抗漂移** | 前缀仍 fit `rebuild_source_budget` 时从 **原始消息** 重摘要，非 summary-of-summary |
| **降级** | 摘要失败 → 保留旧 summary + 硬 pop 最旧消息直到 fit |

### 9.2 算法流

```mermaid
flowchart TD
    A["get_messages_for_context(leaf)"] --> B{"tokens <= budget?"}
    B -->|是| C["返回 stored_summary + unsummarized"]
    B -->|否| D["_select_recent_messages(recent_budget)"]
    D --> E{"prefix fit rebuild_budget?"}
    E -->|是| F["从原始 transcript 摘要"]
    E -->|否| G["fold: old summary + older turns"]
    F --> H["_summarize (ContextSummaryAgent)"]
    G --> H
    H --> I{"成功?"}
    I -->|是| J["update_summary + watermark"]
    I -->|否| K["降级: 不推进 watermark"]
    J --> L["_build_history"]
    K --> L
    L --> M{"仍超 budget?"}
    M -->|是| N["pop 最旧 user/assistant"]
    M -->|否| O["ContextBuildResult"]
    N --> O
```

### 9.3 与 AgentLoop 的关系

- `TurnExecutor._run_turn` 开头调用 `ContextBuilder.build()` → 填入 `UnifiedContext.conversation_history`（构造档位由 `turns/context_assembler.py` 的 `_create_context_builder(tutoring=…)` 决定）
- AgentLoop 每轮 `_guard_context_window` 是 **第二轮防线**（针对单 turn 内 messages 膨胀）
- `on_event` 回调可将摘要阶段 progress 流入 live turn（source 过滤为 `context_builder` 以外）

### 9.4 关键 API

```629:644:DeepTutor/deeptutor/services/session/context_builder.py
    async def build(
        self,
        *,
        session_id: str,
        llm_config: LLMConfig,
        language: str = "en",
        on_event: Callable[[StreamEvent], Awaitable[None]] | None = None,
        leaf_message_id: int | None = None,
    ) -> ContextBuildResult:
        session = await self.store.get_session(session_id)
        # When ``leaf_message_id`` is given (edit-branch turn), only the
        # ancestor path of that message is included in context — sibling
        # branches at any depth are excluded.
        messages = await self.store.get_messages_for_context(
            session_id, leaf_message_id=leaf_message_id
        )
```

`leaf_message_id` 支持 **消息树分支**：只取该叶节点祖先链上的消息。`ContextBuilder` 类在 `:292`，`ContextBuildResult` 在 `:250`。

---

## 第10章：Memory L1–L3 体系

### 10.1 三层模型

```mermaid
flowchart TB
    subgraph L1["L1 Trace — JSONL"]
        T["按 surface / 日期的原始事件"]
    end
    subgraph L2["L2 Document — 每 surface 一份"]
        D["结构化段落 + 脚注引用"]
    end
    subgraph L3["L3 Slots — recent | profile | scope | preferences"]
        S["跨会话槽位 Markdown"]
    end
    CONS["consolidator 子包<br/>L1→L2, L2→L3 ops"]
    TOOLS["read_memory / write_memory"]

    T --> CONS --> D
    D --> CONS --> S
    TOOLS --> D
    TOOLS --> S
    S --> CTX["UnifiedContext.memory_context"]
```

`L3Slot = Literal["recent", "profile", "scope", "preferences"]`（`services/memory/paths.py:57`）与基线一致。consolidator 现为 **子包** `services/memory/consolidator/`（不再是单文件）。

```1:12:DeepTutor/deeptutor/services/memory/__init__.py
"""Three-layer memory subsystem.

- ``trace``   : L1 raw event capture (append-only JSONL per surface per day)
- ``document``: L2/L3 markdown + footnote-citation parser/serializer (pure)
- ``ops``     : add/edit/delete batch applier (pure)
- ``paths``   : per-user path resolution
- ``ids``     : ULID-style trace and entry id generators
- ``store``   : public facade — :class:`MemoryStore`
- ``consolidator``: LLM-driven L1→L2 and L2→L3 ops

The v1 two-file `MemoryService` is gone. All callers go through
:func:`get_memory_store` and the :class:`MemoryStore` facade.
```

### 10.2 MemoryStore 门面

```69:95:DeepTutor/deeptutor/services/memory/store.py
class MemoryStore:
    """Stateless facade. Safe to call as a process-wide singleton."""

    def __init__(self) -> None:
        self._write_locks: dict[str, asyncio.Lock] = {}

    # ── L1 ────────────────────────────────────────────────────────────────

    async def emit(self, event: TraceEvent) -> None:
        await trace.append(event)

    # ── L2 / L3 read ──────────────────────────────────────────────────────

    def read_doc(self, layer: Layer, key: str) -> Document:
        path = self._path(layer, key)
        if not path.exists():
            return Document(title=_default_title(layer, key))
        return parse(path.read_text(encoding="utf-8"))

    def read_raw(self, layer: Layer, key: str) -> str:
        path = self._path(layer, key)
        if not path.exists():
            return ""
        return path.read_text(encoding="utf-8")

    def read_l3_concat(self) -> str:
```

| API | 层 | 位置 | 用途 |
|-----|-----|------|------|
| `emit(TraceEvent)` | L1 | `store.py:77` | 追加原始 trace |
| `read_doc` / `read_raw` | L2/L3 | `:82` / `:88` | 读 Markdown |
| `read_l3_concat` | L3 | `:94` | 注入 system / `read_memory` 工具 |
| `update_l2` / `update_l3` | L2/L3 | `:126` / `:145` | consolidator 合并 |
| `apply_ops_payload` | L2/L3 | `:166` | Workbench 预览→应用 ops |
| `write_preference` | L3 preferences | `:195` | 用户显式偏好写入 |

另有 `services/memory/snapshot/__init__.py:36 read_snapshot(surface)` —— turn 注入用的是它（返回 entity 列表），不是 `MemoryStore` 的方法。

### 10.3 文档格式与可解释性

`document.py` — Markdown + 脚注 `[^1]` + HTML comment entry id `<!--m_xxx-->`，round-trip 幂等。用户可在 Memory 页面直接编辑 L2/L3。

### 10.4 Turn 集成

`TurnExecutor._run_turn` 中：

1. 经 `services/memory/snapshot` 取 surface 快照 → `memory_context`
2. 客户端 `memory_references` 可选择性提示 L3 slot（`read_l3_concat` 返回四槽全量）
3. Turn 结束且非 regenerate 时触发 L1 emit + 可选 async consolidate

### 10.5 工具接口

| Tool | 行为 |
|------|------|
| `read_memory` | 读当前 L3 快照进上下文（门控 `has_memory`） |
| `write_memory` | 经 ops 写 L2/L3（guards） |
| **`partner_read` / `partner_memorize`** | Partners 独立 surface（`tools/partner_memory.py:27-28`、`:93`、`:133`） |

> 旧文档写的 `partner_read_memory` / `partner_write_memory` **从未在源码中出现**（基线与现行都没有）；现行工具名是 `partner_read` / `partner_memorize`，且 `partner_read` 返回「own + 非 admin legacy」两层拼接（`tools/partner_memory.py:9`）。

---

## 第11章：run_agentic_loop — 标签驱动第二引擎

**搬家**：`core/agentic/loop.py` → **`runtime/agentic/loop.py`**（`run_agentic_loop` 在 `:178`，`LabelProtocol` 在 `:45`，`LoopHost` 在 `:84`）。`runtime/agentic/` 是整包搬迁 + 扩充：`client.py` `labeled_step.py` `labels.py` `loop.py` `messages.py` `think_stream.py` `tool_arg_guard.py` `tool_call_stream.py` `tool_dispatch.py` `usage.py`。

### 11.1 为何需要第二引擎

| | `AgentLoop` (chat) | `run_agentic_loop` |
|--|-------------------|---------------------|
| 协议 | OpenAI `tool_calls` / DSML | **首行 label** + 正文 |
| 终止 | 无 tool_calls | `terminal` 标签集 |
| 违例 | provider 错误 | protocol repair message 再采样 |
| 典型用途 | 默认对话 | deep_research block/report |

### 11.2 LabelProtocol

```44:69:DeepTutor/deeptutor/runtime/agentic/loop.py
@dataclass(frozen=True)
class LabelProtocol:
    """Declarative description of a capability's label vocabulary.

    * ``allowed``      — every label the LLM may emit on the first line.
    * ``terminal``     — labels that exit the loop. The outcome's
      ``final_label`` reflects which one fired.
    * ``intermediate`` — labels that keep the loop running (the post-label
      prose is appended as assistant context).
    * ``final``        — labels whose post-label text should be emitted as
      body content via the host's ``emit_final``. ``final`` is independent
      of ``terminal`` / ``intermediate``: a terminal label may opt out of
      body emission (e.g. ``REPLAN`` bubbles up text without streaming),
      and an intermediate label may opt **in** to body emission so its
      text appears in the user-facing chat bubble while the loop continues
      (e.g. chat's ``PAUSE`` — narrate to the user mid-reasoning without
      ending the turn).
    * ``tool_label``   — the single label that means "call tools this
      round" (or ``None`` to disable native tool calling for this loop).
    """

    allowed: tuple[str, ...]
    terminal: frozenset[str]
    intermediate: frozenset[str]
    final: frozenset[str]
    tool_label: str | None
```

- `terminal` — 退出循环
- `intermediate` — 保留 prose 为 assistant context，继续迭代
- `final` — **与 terminal/intermediate 正交**：决定该标签的 post-label 文本是否经 host `emit_final` 流出
- `tool_label` — 本轮走 `dispatch_tools`

### 11.3 LoopHost 回调

```84:112:DeepTutor/deeptutor/runtime/agentic/loop.py
class LoopHost(Protocol):
    """Capability-supplied hooks the loop calls back into.

    Implementations bundle all chat-/solve-/etc.-specific behavior (trace
    metadata, tool dispatch, prompt copy) so the loop core stays generic.
    """

    async def guard_context_window(self, messages: list[dict[str, Any]]) -> None:
        """Optionally trim ``messages`` to keep within the model's window."""

    def build_iteration_trace_meta(self, iteration: int) -> tuple[dict[str, Any], dict[str, Any]]:
        """Allocate ``(iter_meta, final_meta)`` for one iteration."""

    async def dispatch_tools(
        self,
        *,
        iteration: int,
        tool_calls: list[dict[str, Any]],
    ) -> DispatchOutcome:
        """Execute the iteration's tool calls in parallel."""

    async def resolve_pause(self, dispatch: DispatchOutcome) -> bool:
        """Handle a ``pause_for_user`` request. Return ``True`` to resume."""

    async def emit_terminator(self, payload: dict[str, Any] | None) -> None:
        """Emit the terminating tool's content as a final-response event."""

    async def emit_final(self, text: str, final_meta: dict[str, Any]) -> None:
        """Emit body content for a label in :attr:`LabelProtocol.final`."""
```

`LoopHost` 比旧文档列的五个方法多得多：还有 `validate_terminal`（`:114`）、`protocol_retry_notice`（`:122`）、`protocol_repair_message`（`:125`）、`force_finalize`（`:128`）、`before_iteration`（`:138`），以及 **可选** 的 `on_intermediate`（`:156`；主循环用 `getattr(host, "on_intermediate", None)` 探测，`:363`）。

`agents/research/pipeline.py` 为 rephrase / decompose / block / report 各 stage 定义独立 `LabelProtocol`（`_PROTOCOL_BLOCK` 在 `:174`）；`_BlockLoopHost.on_intermediate`（`:2689`）在 `APPEND` 标签时扩展动态队列。

### 11.4 主循环流

```mermaid
stateDiagram-v2
    [*] --> Step: run_labeled_step
    Step --> Violation: protocol 违例
    Violation --> Step: repair user message
    Step --> Terminal: label in terminal
    Step --> Tool: label == tool_label
    Step --> Intermediate: label in intermediate
    Terminal --> [*]: emit_final (optional)
    Tool --> Step: dispatch_tools + append results
    Intermediate --> Step: on_intermediate hook
    Step --> Force: max_iterations
    Force --> [*]: host.force_finalize
```

协议违例类型：`missing_label`、`multiple_labels`、`tool_without_calls`、`{label}_with_tools`。

---

## 第12章：Session 与 Turn 持久化

### 12.1 双存储代际

> 本节标题保留原有编号与措辞；结论已变：**双存储代际已收敛为单代**，下表两行都是历史。

| 旧说法 | 现行事实 |
|--------|----------|
| Legacy `SessionManager`（JSON `…/chat/sessions.json`） | **已删除**。`agents/chat/session_manager.py` 在基线 v1.5.9 存在，现行不存在 |
| `UnifiedSessionManager` | 源码中 **无此类**（全仓 grep 无命中；`services/partners/` 也没有） |

现行只有三种 store 实现，全部满足同一个协议：

| 实现 | 位置 |
|------|------|
| `SQLiteSessionStore`（默认） | `services/session/sqlite_store.py:246` |
| `PocketBaseSessionStore` | `services/session/pocketbase_store.py:171` |
| `SessionStoreProtocol` = `SessionRepository` + `TurnRepository` + `MessageRepository` | `services/session/protocol.py:159`（三个子协议在 `:48 / :95 / :140`） |

协议方法（按子协议分组，行号取 `protocol.py`）：

| 子协议 | 方法 |
|--------|------|
| `SessionRepository` | `create_session`(`:51`)、`ensure_session`(`:59`) |
| `TurnRepository` | `begin_turn`(`:96`)、`transition_turn`(`:116`)、`list_active_turns`(`:110`)、`list_orphaned_failed_turns`(`:112`)、`get_events`(`:136`) |
| `MessageRepository` | `add_message`(`:143`)、`get_messages_for_context`(`:237`) |

> **改名要点**：`insert_message` → **`add_message`**（`sqlite_store.py:2178`）；`list_messages_for_context` → **`get_messages_for_context`**（`:2965`）。turn 生命周期的主 API 是 **`begin_turn`**（`:1573`）与 **`transition_turn`**（`:1741`，带 `expected_status` + `fencing_token` 的 CAS）；`create_turn`（`:1593`）只是 `begin_turn` 的薄封装。`append_turn_event(turn_id, event)`（`:1884`）不再收 `seq` 参数——seq 由 store 侧 `MAX(seq)+1` 派生，另有批量版 `append_turn_events`（`:1888`）。终态写入是 `update_turn_status(turn_id, status, error)`（`:1763`）。

### 12.2 ER 模型

```mermaid
erDiagram
    SESSION ||--o{ TURN : has
    TURN ||--o{ TURN_EVENT : streams
    SESSION ||--o{ MESSAGE : stores

    SESSION {
        string session_id
        string mode
        json preferences
        string compressed_summary
        int summary_up_to_msg_id
    }
    TURN {
        string turn_id
        string capability
        string status
        int fencing_token
    }
    TURN_EVENT {
        int seq
        string type
        json payload
        int content_offset
    }
    MESSAGE {
        int id
        int parent_message_id
        string role
        json events
    }
```

`fencing_token` 支撑多进程协调（`runtime/coordination/types.py:45 TurnLease`）；`content_offset` 由 `_stamp_content_offset`（`services/session/_turn_runtime_shared.py:266`）写入，记录该事件落在答案文本的哪个字符位置。

### 12.3 Regenerate 与分支

- **Regenerate** — 保留 user message，新 turn，跳过重复 memory emit；实现见 `turns/request_preparer.py:1014`
- **Edit branch** — `parent_message_id` 创建兄弟节点；ContextBuilder 只沿祖先链取历史（`leaf_message_id`）

---

## 第13章：端到端流程总览

### 13.1 WebSocket 第一问

```mermaid
sequenceDiagram
    participant FE as Frontend
    participant WS as unified_ws
    participant TRM as TurnRuntimeManager
    participant TE as TurnEngine
    participant ORCH as ChatOrchestrator
    participant AL as AgentLoop

    FE->>WS: start_turn(payload)
    WS->>TRM: start_turn（turns/request_preparer.py:182）
    TRM-->>FE: session_id, turn_id
    FE->>WS: subscribe_turn(after_seq=0)
    TRM->>TRM: _run_turn（turns/executor.py:143）→ ContextBuilder + UnifiedContext
    TRM->>TE: turn_engine.execute(context)
    TE->>ORCH: handle(context)
    ORCH->>AL: AgenticChatPipeline → AgentLoop.run
    loop StreamEvent
        TRM->>TRM: _publish_live_event + _stamp_content_offset
        TRM->>FE: seq events
    end
    TRM->>TRM: persist messages + turn status
```

### 13.2 CLI `deeptutor run deep_research`

`active_capability=deep_research` → **不**经过 `AgentLoop` → `agents/research/pipeline.py` 多阶段 `run_agentic_loop`。CLI 与 Web 的差别只在 **有没有 `TurnRuntimeManager` 这层持久化**：两者都经 `TurnEngine` → `ChatOrchestrator`（`runtime/turn_engine.py` 的 docstring 就写着「Shared lower-level execution engine used by every application adapter」）。

### 13.3 与 Codex 对照

| 步骤 | DeepTutor | Codex |
|------|-----------|-------|
| 路由 | `active_capability` + `runtime/capability_routing.py` | CollaborationMode |
| 循环 | `agents/loop/AgentLoop` / `runtime/agentic/run_agentic_loop`（或 TS chat-engine） | `run_turn` |
| 暂停 | `WAIT_FOR_INPUT` + `submit_user_reply` | `UserInputAnswer` Op |
| 压缩 | `ContextBuilder` 摘要 | `run_auto_compact` |
| 事件 | `StreamEvent.seq` + `content_offset` | `EventMsg` + Rollout |
| 工具并行 | ≤15/轮 | — |

---

**下一章**: [ARCHITECTURE_PART2.md](./ARCHITECTURE_PART2.md) — KB/RAG、Skills、Capability 管线深潜、包地图
