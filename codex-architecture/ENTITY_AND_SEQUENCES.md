# Codex — 实体模型、时序与模块深潜（源码级）

> **配套**: [PART1](./ARCHITECTURE_PART1.md) 原理 · [WALKTHROUGH](./CORE_RUNTIME_WALKTHROUGH.md) 叙事实例  
> **源码根**: `codex/codex-rs/`  
> **源码基线**：codex `c3bef1e9cc`（核查 2026-12-03）  
> **图示公约**: 全文档 Mermaid / 时序图须遵守 [PART1 §1.2.0](./ARCHITECTURE_PART1.md#120-图示与术语公约全文档强制)（`run_turn` = async fn，经 `RunningTask` → `RegularTask::run` 执行；禁止 `spawn run_turn` 扁平画法）。

本文档是 **单文件完整参考**：实体字段与 ER 关系、端到端时序、**按源码模块展开的深潜**（函数级阶段、状态机、时序图、JSON 示例）。设计取舍见 PART1，此处只写「代码里是什么」。

---

## 导读：阅读顺序

| 你想搞懂… | 跳转到 |
|-----------|--------|
| Thread / Session / Turn 谁包含谁 | [§1 实体总览](#1-实体总览与包含关系) |
| SQ/EQ、`Op` 有哪些 | [§3 协议实体](#3-协议实体sqeq) |
| 冷启动到工具再到第二问 | [§6–8 端到端时序](#6-端到端时序-a冷启动--第一问--shell-工具) |
| `submission_loop` 怎么分发 | [§9.1 submission_loop](#91-submission_loopop-全量分发) |
| `run_turn` 内层在干什么 | [§9.3 run_turn 分阶段](#93-run_turn-分阶段源码-turnrs) |
| 工具审批与沙箱升级 | [§9.6 ToolOrchestrator](#96-toolorchestrator-与审批) |
| 压缩何时触发 | [§9.8 Compact](#98-compact-子系统) |
| 子 Agent 怎么 spawn | [§9.10 多 Agent](#910-多-agentagentcontrol) |

---

## 完整目录

**第一篇 实体模型** — §1–5  
**第二篇 端到端时序** — §6–8  
**第三篇 模块深潜** — §9（9.1–9.12）  
**第四篇 JSON 实例** — §10

---

# 第一篇 实体模型

## 1. 实体总览与包含关系

### 1.1 进程级包含（1:N）

```mermaid
erDiagram
    ThreadManager ||--o{ CodexThread : owns
    CodexThread ||--|| Session : wraps
    Session ||--o| ActiveTurn : "0..1 concurrent"
    Session ||--|| SessionState : "Mutex"
    Session ||--|| SessionConfiguration : frozen_at_spawn
    ActiveTurn ||--|| TurnState : "Arc Mutex"
    ActiveTurn ||--o| RunningTask : "RegularTask::run"
    SessionState ||--|| ContextManager : history
    SessionState ||--|| AutoCompactWindow : token_window
    TurnState ||--o| TurnContext : current_turn
    TurnContext ||--o{ StepContext : "many per turn"
    StepContext ||--|| ToolRouter : tools_snapshot
    StepContext ||--|| McpBinding : mcp_snapshot
    ContextManager ||--o{ ResponseItemEnvelope : append_only
    CodexThread ||--o{ Event : "rx_event fanout"
    Session ||--o{ RolloutItem : "RolloutRecorder"
    ThreadManager ||--|| AgentControl : spawn_tree
```

### 1.2 身份 ID 对照

| ID 类型 | Rust 类型 | 文件 | 生命周期 |
|---------|-----------|------|----------|
| Thread | `ThreadId` | `protocol/src/thread_id.rs` | 持久化；Resume/Fork 的主键 |
| Session（协议） | `SessionId` | `protocol/src/session_id.rs` | 一次进程内 Session 实例；wire 上与 thread 常同现 |
| Submission | `Submission.id: String`（UUID v7，`new_submission_id()`） | `core/src/session/submission.rs`（**已不在 protocol**；`core/src/session/mod.rs:1390`） | 单次队列消息，关联 EQ 事件 |
| Turn（逻辑） | `TurnStartedEvent.turn_id` 等 | 事件载荷 | 一轮用户问题；无独立全局 ID 类型 |
| Response item | `ResponseItemId` | `protocol/src/response_item_id.rs` | 模型历史条目的稳定 id |
| Tool call | `call_id: String` | `FunctionCall` | 配对 `FunctionCallOutput` |
| Compact window | `Uuid` v7 | `AutoCompactWindowIds.window_id` | 压缩换窗后递增 `window_number` |

### 1.3 三层投影（再次强调关系）

```mermaid
flowchart TB
    subgraph PERSIST["持久化 RolloutItem"]
        R1[SessionMeta]
        R2[ResponseItem 序列]
        R3[TurnStarted / TurnComplete]
        R4[Compaction checkpoint]
    end
    subgraph MODEL["SessionState.history ContextManager"]
        H[ResponseItemEnvelope 只追加]
    end
    subgraph WIRE["客户端 Event"]
        E[EventMsg 投影]
        T[TurnItem 投影]
    end
  PERSIST -->|resume replay| MODEL
  MODEL -->|build Prompt.input| LLM[Responses API]
  MODEL -->|parse_turn_item| T
  MODEL -->|stream mapping| E
```

**不变量**：`ContextManager` 是模型真相；`Event` 是 UI 真相；`Rollout` 是磁盘真相。三者通过 `record_*` / `emit` / `RolloutRecorder` 同步，禁止 UI 直接改 `history`。

---

## 2. 核心实体字段表

### 2.1 `ThreadManager` / `CodexThread`

| 实体 | 关键字段 | 源码 |
|------|----------|------|
| `ThreadManager` | `state: ThreadManagerState`（含 `HashMap<ThreadId, Arc<CodexThread>>`）、`agent_control: AgentControl` | `core/src/thread_manager.rs` |
| `CodexThread` | `thread_id`, `session: Arc<Session>`, `io: SessionIo`, `rx_event: broadcast::Receiver<Event>`, `rollout_path` | `core/src/codex_thread.rs` |
| `SessionIo` | `tx_sub: Sender<Box<Submission>>`（boxed 降低有界通道常驻内存，容量 512）, `session_loop_termination` | `core/src/session/mod.rs:483`、`:620` |

`CodexThread::submit(op)` → `SessionIo::submit`（`mod.rs:1247`）→ 包装 `Submission { id, op: op.into(), … }`（协议 `Op` 经 `From<Op>` 转成 `SubmissionOp::Protocol(Box<Op>)`）→ `tx_sub.send`（`mod.rs:1287`）。turn 输入走专用入口 `submit_turn_input`（`mod.rs:1302`，`SubmissionOp::TurnInput` 在 `:1316`）。

### 2.2 `Session`

```76:130:codex/codex-rs/core/src/session/session.rs
pub(crate) struct Session {
    pub(crate) thread_id: ThreadId,
    pub(crate) context_ids: ThreadContextIds,
    pub(crate) agent_runtime: AgentRuntimeServices,
    pub(crate) installation_id: String,
    pub(super) tx_event: Sender<Event>,
    pub(super) agent_status: watch::Sender<AgentStatus>,
    pub(super) state: Mutex<SessionState>,
    pub(super) features: ManagedFeatures,
    pub(super) isolation: codex_extension_api::SessionIsolation,
    pub(crate) tool_policy: Arc<codex_extension_api::ToolPolicy>,
    pub(crate) conversation: Arc<RealtimeConversationManager>,
    pub(crate) active_turn: Mutex<Option<ActiveTurn>>,
    pub(crate) input_queue: InputQueue,
    pub(crate) services: SessionServices,
    // mcp_refresh / realtime_history / fork_persistence / guardian_* ...
}
```

注：`installation_id` 字段仍在 `Session` 上，但其解析函数 `resolve_installation_id` 已由 `runtime-agent-instance` crate 提供并从 core 根 re-export（`core/src/lib.rs:304`）；core 顶层 `installation_id.rs` 已删除。

`tx_event` | EQ 出口；所有 `EventMsg` 经此广播 |
| `state` | `SessionState`：history、compact window、rate limits |
| `active_turn` | 当前 `run_turn` 任务 + `TurnState` |
| `input_queue` | Turn 运行中用户 steer 排队 |
| `services` | `ModelClient`, `McpManager`, `Hooks`, analytics, extensions |

### 2.3 `SessionState`

```75:128:codex/codex-rs/core/src/state/session.rs
pub(crate) struct SessionState {
    pub(crate) session_configuration: SessionConfiguration,
    pub(crate) guardian_config_snapshots: Vec<Weak<Config>>,
    pub(crate) persisted_dynamic_tools: Arc<[DynamicToolSpec]>,
    pub(crate) history: ContextManager,
    pub(crate) latest_rate_limits: Option<RateLimitSnapshot>,
    pub(crate) latest_token_usage_record: Option<TokenUsageRecord>,
    pub(crate) last_started_turn_id: Option<String>,
    pub(crate) async_compaction: AsyncCompactionState,
    // auto_compact_window（私有）/ turn_attribution / history_reset / ...
}
```

`ContextManager`（`core/src/context_manager/history.rs`）持有 `Vec<ResponseItemEnvelope>`，提供 `record`、`replace_compacted_history`、`items_for_prompt` 等。

### 2.4 `ActiveTurn` / `TurnState`

```39:50:codex/codex-rs/core/src/state/turn.rs
pub(crate) struct ActiveTurn {
    /// The slot's owner, retained after its task detaches to emit the terminal event.
    pub(crate) turn_id: Option<String>,
    /// Set only after execution admission succeeds; retained through finishing.
    pub(crate) admitted: bool,
    pub(crate) task: Option<RunningTask>,
    pub(crate) sampling_interrupt: Option<SamplingInterrupt>,
    /// Present when input admission is closed; cancelled when the final batch is recorded.
    pub(crate) finishing: Option<CancellationToken>,
    pub(crate) turn_state: Arc<Mutex<TurnState>>,
}
```

`TurnState` 内含：pending exec approvals、dynamic tool waiters、`TokenUsage` 累计、`MailboxDeliveryPhase`（子 Agent 邮件是否并入本轮采样）等。

### 2.5 `TurnContext` vs `StepContext`

| | `TurnContext` | `StepContext` |
|--|---------------|---------------|
| 粒度 | 一整轮用户 Turn | 一次 LLM 采样 |
| 文件 | `session/turn_context.rs` | `session/step_context.rs` |
| 典型字段 | `model_info`, `collaboration_mode`, `environments`, `auth_manager` | `tool_router`, `mcp`, `loaded_agents_md`, `model_info`（可随 step 变） |
| 创建 | Turn 开始时 | 每次采样前 `capture_step_context*` |

```38:78:codex/codex-rs/core/src/session/step_context.rs
pub(crate) struct StepContext {
    pub(crate) sampled_through_sequence: Option<u64>,
    pub(crate) serving_assessment: Option<Arc<crate::guardian::ServingAssessment>>,
    pub(crate) turn: Arc<TurnContext>,
    pub(crate) turn_cancellation: CancellationToken,
    pub(crate) realtime: RealtimeConversationSnapshot,
    pub(crate) settings: Arc<ResolvedStepSettings>,
    pub(crate) active_collaboration_mode: Option<ModeKind>,
    pub(crate) token_budget: Option<TokenBudgetConfig>,
    pub(crate) environments: TurnEnvironmentSnapshot,
    pub(crate) mcp: Arc<McpBinding>,
    pub(crate) tool_router: Arc<ToolRouter>,
    pub(crate) loaded_agents_md: Option<Arc<LoadedAgentsMd>>,
    // extension_data / hook_rewrote_input / worker_self_stop / ...
}
```

### 2.6 `SessionServices`（依赖注入容器）

概念上包含（见 `session/session.rs` 附近组装）：

- `model_client: ModelClient`
- `mcp_manager: McpManager`
- `hooks: Hooks`
- `analytics_events_client`
- `rollout_recorder: RolloutRecorder`
- `extensions: ExtensionRegistry`
- `thread_extension_data` / `session_extension_data`

---

## 3. 协议实体（SQ/EQ）

### 3.1 `Submission` / `Event`

**`Submission` 已不在 `protocol`**：2026-09-22 起它是 **core 私有**的队列元数据（`codex-rs/core/src/session/submission.rs`，移动 commit `acc20df49f` #47240）。HEAD 的 `protocol/src/protocol.rs` 里已无 `pub struct Submission`。

```61:75:codex/codex-rs/core/src/session/submission.rs
#[derive(Debug)]
pub(crate) struct Submission {
    pub id: String,
    pub op: SubmissionOp,
    /// Accepted with settings, never separately from the request that supplied them.
    pub turn_extension_init: Option<ExtensionDataInit>,
    /// Optional W3C trace carrier propagated across async submission handoffs.
    pub trace: Option<W3cTraceContext>,
    pub parent_turn_id: Option<String>,
    pub root_turn_id: Option<String>,
    /// Keeps a V2 recipient resident until this submission is handled or dropped.
    pub residency_guard: Option<OwnedRwLockReadGuard<()>>,
    /// Owns delivery until dispatch; failed or abandoned submissions discard it.
    pub message_delivery: Option<crate::agent_communication::MessageDelivery>,
}
```

`op` 的类型是 **core 私有的 `SubmissionOp`（三支）**，协议 `Op` 只是其中一支（`submission.rs:15-23`）：

```14:23:codex/codex-rs/core/src/session/submission.rs
/// Turn input crosses this queue only after the submitting host has resolved its attachments.
pub(crate) enum SubmissionOp {
    Protocol(Box<Op>),
    StopWorker(oneshot::Sender<std::sync::Arc<super::worker_stop::WorkerSlots>>),
    TurnInput {
        request: Box<TurnInputRequest<ResolvedUserInput>>,
        mode: TurnInputMode,
        reply: oneshot::Sender<CodexResult<TurnInputSubmission>>,
    },
}
```

三个要点：

1. **turn 输入不是协议 `Op`**。`Op::UserInput` 先被统一成 `Op::TurnInput`（commit `cbb7e82a8b`，2026-08-12，#38275），随后连 `TurnInput` 也移出协议 Op（commit `d8d840d32a`，2026-11-17，#61962）。HEAD 的 `Op` 里既无 `UserInput` 也无 `TurnInput`。
2. **附件在入队前解析**：队列里携带的是 `TurnInputRequest<ResolvedUserInput>`（`ResolvedUserInput` 来自 `user-input` crate，`submission.rs:10`），不是原始 `UserInput`。
3. **SQ 载荷是 `Box<Submission>`**：`SessionIo.tx_sub: Sender<Box<Submission>>`（`core/src/session/mod.rs:483`），boxed 是为压低有界通道（容量 512，`mod.rs:620`）的常驻内存。

`Event` 仍在 protocol，未变：

```1535:1542:codex/codex-rs/protocol/src/protocol.rs
/// Event Queue Entry - events from agent
#[derive(Debug, Clone, Deserialize, Serialize)]
pub struct Event {
    /// Submission `id` that this event is correlated with.
    pub id: String,
    /// Payload
    pub msg: EventMsg,
}
```


### 3.2 `Op` 与 Turn 相关的变体（关系）

```mermaid
flowchart LR
    subgraph SQ["SQ 载荷：Box&lt;Submission&gt;"]
        TIW["SubmissionOp::TurnInput<br/>TurnInputRequest&lt;ResolvedUserInput&gt; + oneshot"]
        SW["SubmissionOp::StopWorker"]
        PTO["SubmissionOp::Protocol(Box&lt;Op&gt;)"]
    end
    subgraph Loop["submission_loop 分发"]
        AD[turn_input::admit]
        SI["SamplingInterrupt::request"]
        HND["Op 分支 handler（§9.1 表）"]
    end
    subgraph Turn["Turn 侧"]
        RT[run_turn]
        AB[abort / suspend]
        AP[approval 唤醒]
    end
    TIW --> AD
    SW --> SI
    PTO --> HND
    AD -->|Started| RT
    AD -->|Steered| PEND["TurnState.pending_input"]
    PEND --> RT
    HND -->|Interrupt| AB
    HND -->|ExecApproval / PatchApproval| AP
```

协议 `Op` 现有 **36 个变体**（`protocol/src/protocol.rs:702`，A 基线为 26 个）；`InterruptAgent`、`InterruptIfNoPendingInput`、`RecoverTurn`、`SuspendTurnAndShutdown`、`ReplaceDynamicTools`、`TurnSettings`、`CancelPatchApproval`、`DynamicToolResult`、`RealtimeConversationAttach/AttachStream/Detach/End` 为新增，`UserInput`、`ThreadRollback` 已删除（见 §9.1）。


### 3.3 `SessionConfiguredEvent`（首包）

Resume/新建 Thread 后第一个 EQ 事件，字段见 `protocol/src/protocol.rs:4474`：`session_id`, `thread_id`, `model`, `cwd`, `permission_profile`, `rollout_path`, `initial_messages?`…

---

## 4. 模型历史实体

### 4.1 `Prompt`（一次 HTTP 采样请求）

```19:37:codex/codex-rs/core/src/client_common.rs
pub struct Prompt {
    pub input: Vec<ResponseItem>,
    pub(crate) tools: Arc<[ToolSpec]>,
    pub(crate) parallel_tool_calls: bool,
    pub base_instructions: BaseInstructions,
    pub output_schema: Option<Value>,
    pub output_schema_strict: bool,
}
```

### 4.2 `ResponseItem` 主要变体

| 变体 | 用途 | 写入时机 |
|------|------|----------|
| `Message { role, content, phase? }` | user/assistant/developer 文本与图 | 用户输入、fragment 注入、assistant 终稿 |
| `FunctionCall { name, arguments, call_id }` | 工具请求 | SSE `OutputItemDone` |
| `FunctionCallOutput { call_id, output }` | 工具结果 | `ToolOutput::to_response_item` |
| `Reasoning { summary, encrypted_content? }` | 思维链 | 模型输出 |
| `AgentMessage { author, recipient, content }` | 多 Agent | `InterAgentCommunication` |

### 4.3 `ContextualUserFragment`

实现体在 `core/src/context/*.rs`，通过 trait 渲染为 `Message` 里的 `InputText`，带 XML 标签。`is_contextual_user_fragment()` 用于 UI 剥离与压缩时识别。

---

## 5. 持久化实体

| 实体 | 存储 | 内容 |
|------|------|------|
| `RolloutItem` | `~/.codex/sessions/.../*.jsonl` 每行 | meta、history item、lifecycle event |
| `StoredThread` | `thread-store` / State DB | 索引、标题、path |
| `SessionMeta` | jsonl 首行 | model、cwd、history_mode、parent_thread_id |

Resume：`InitialHistory::Resumed` → replay jsonl → `SessionState.history`。

---

# 第二篇 端到端时序

## 6. 端到端时序 A：冷启动 + 第一问 + shell 工具

**场景**：`codex` TUI，用户问 *Fix flaky test*，模型先 `rg` 再回答。

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant TUI as codex-tui
    participant TM as ThreadManager
    participant CT as CodexThread
    participant SL as submission_loop
    participant AD as turn_input::admit
    participant S as Session
    participant RK as RegularTask::run
    participant RT as run_turn
    participant MC as ModelClient
    participant OR as ToolOrchestrator
    participant R as LiveThread/RolloutRecorder

    U->>TUI: 启动 codex
    TUI->>TM: start_thread(InitialHistory::New)
    TM->>S: spawn Session
    S->>R: write SessionMeta
    SL-->>TUI: Event SessionConfigured
    U->>TUI: "Fix flaky test"
    TUI->>CT: start_or_steer_turn(text)
    CT->>CT: resolve_client_turn_input（附件先解析）
    CT->>SL: Box&lt;Submission&gt; op=SubmissionOp::TurnInput
    SL->>AD: admit(sess, request, mode, sub.id)
    AD->>S: spawn_task(RegularTask)
    AD-->>CT: oneshot TurnInputSubmission
    S->>RK: RunningTask tokio::spawn
    RK->>RT: run_turn(...)
    RT->>S: run_pre_sampling_compact (skip)
    RT->>S: capture_step_context
    RT->>S: record user + fragments
    RT->>MC: stream Prompt #1
    MC-->>RT: FunctionCall shell
    RT-->>TUI: ExecCommandBegin
    RT->>OR: execute shell
    OR-->>RT: FunctionCallOutput
    RT-->>TUI: ExecCommandEnd
    RT->>MC: stream Prompt #2 (prefix unchanged)
    MC-->>RT: Message assistant only
    RT-->>TUI: AgentMessage / TurnComplete
    RT->>R: append items + TurnComplete
```

```text
tui → CodexThread::start_or_steer_turn（codex_thread.rs:664）
    → resolve_client_turn_input（附件解析，#61962 起在入队前）
    → SessionIo::submit_turn_input → SubmissionOp::TurnInput（session/mod.rs:1302、:1316）
    → submission_loop（handlers.rs:715）→ turn_input::admit（handlers.rs:842；turn_input.rs:304）
    → spawn_task(RegularTask) → RegularTask::run → session/turn.rs::run_turn（:229）
    → tools/orchestrator.rs::ToolOrchestrator::run
    → client.rs ModelClientSession::stream
```

**与 2026-08 快照的差别**：旧链路里这一步写作 `Submission Op::TurnInput` / `Op::UserInput`。现行 SQ 里它 **不是协议 `Op`**，而是 core 私有的 `SubmissionOp::TurnInput`；协议 `Op` 只有在 `SubmissionOp::Protocol(Box<Op>)` 分支才进入 §9.1 的 `match op`。

---

## 7. 端到端时序 B：同 Thread 第二问

```mermaid
sequenceDiagram
    autonumber
    participant TUI
    participant CT as CodexThread
    participant SL as submission_loop
    participant TI as turn_input::admit
    participant S as Session
    participant RK as RegularTask::run
    participant RT as run_turn
    participant MC as ModelClient

    Note over S: Turn1 结束 history = [fragments, user1, call, output, asst1]
    TUI->>CT: start_or_steer_turn "Also add regression test"
    CT->>SL: Box&lt;Submission&gt; SubmissionOp::TurnInput
    SL->>TI: admit (idle → Start)
    TI->>S: spawn_task(RegularTask)
    S->>RK: RunningTask
    RK->>RT: run_turn(...)
    RT->>RT: run_pre_sampling_compact (maybe)
    RT->>S: world_state diff — 仅追加 user2
    RT->>S: items = history + user2
  Note over MC: Prompt.input 前缀 bytes 与 Turn1 结束时相同
    RT->>MC: stream
    MC-->>RT: apply_patch or assistant
    RT-->>TUI: TurnComplete
```

**设计点**：`record_context_updates` 比较 `WorldState` / `reference_context_item`，环境未变则不重贴整段 `<environment_context>`。

---

## 8. 端到端时序 C：Resume + 预压缩

```mermaid
sequenceDiagram
    autonumber
    participant CLI
    participant TM as ThreadManager
    participant TS as ThreadStore
    participant S as Session
    participant RT as run_turn
    participant CMP as run_auto_compact

    CLI->>TM: resume(thread_id)
    TM->>TS: read rollout path
    TS-->>TM: jsonl lines
    TM->>S: rebuild ContextManager
    S-->>CLI: SessionConfigured
    CLI->>S: TurnInput (4th question)
    S->>RT: run_turn
    RT->>CMP: token_limit_reached
    CMP->>S: replace_compacted_history + ContextCompacted event
    RT->>RT: 注入 initial context + user4
    RT->>CLI: TurnComplete
```

---

# 第三篇 模块深潜

> 按 **调用顺序** 排列：从进程入口到单次工具执行。每节含：职责、关键类型、阶段表、时序图、源码路径。

## 9.1 submission_loop（Op 全量分发）

**文件**: `core/src/session/handlers.rs::submission_loop`（`:715`）  
**线程模型**: 每个 `Session` 一个 Tokio task，从 `rx_sub: Receiver<Box<Submission>>` 读取，直到 `Op::Shutdown`、`rx_sub` 关闭或本地 agent runtime 被取消。

**先分发 `SubmissionOp`，再分发 `Op`**（2026-08 快照里这两层是合一的）：

```mermaid
flowchart TD
    RX["rx_sub.recv Box&lt;Submission&gt;"] --> SEL{"tokio::select! biased<br/>735–819"}
    SEL -->|"submissions.next() 776"| DISP{"match sub.op<br/>831"}
    SEL -->|"local_agent_runtime.shutdown.cancelled() 737"| TREE["等待子 Agent 收尾 + drain mail<br/>stop_tree_member → break"]
    SEL -->|"catalog_updates 763"| MC["model_catalog_settings::apply"]
    SEL -->|"pending_work_wake 780"| PW["maybe_start_turn_for_pending_work"]
    SEL -->|"admission_updates 784"| PW
    SEL -->|"mailbox 799"| MB["input_queue.notify_mailbox<br/>(WakeOnAgentMessages / durable sleep)"]
    DISP -->|TurnInput| AD["turn_input::admit 842<br/>oneshot 回 TurnInputSubmission"]
    DISP -->|StopWorker| SI["SamplingInterrupt::request 855"]
    DISP -->|Protocol(Box&lt;Op&gt;)| OP["match op 860–1139"]
    OP --> EVT["tx_event 广播 Event"]
    AD --> EVT
```

`select!` 共 **6 臂**（local-agent-runtime 收尾 / model catalog / `submissions.next()` / pending-work wake / turn-start admission / mailbox）。对照两个历史基线：A 基线（`56b82e67`，`handlers.rs:710`）里**根本没有 `select!`**，只有 `while let Ok(sub) = rx_sub.recv()`；B 基线（`b7ba02f8`，`handlers.rs:452`）才有 runtime-cancel、队列接收、mailbox 三臂。**model catalog、pending-work、turn-start admission 三臂为 B→HEAD 新增**，runtime 臂的实现也从直接 `shutdown` 换成 `wait_for_children` + drain mail + `stop_tree_member`（`:737-762`）。队列读取现为 `submissions = rx_sub.clone().peekable()`（`:720-721`），不再是直接 `rx_sub.recv()`。`mailbox` 实际由 `input_queue.mailbox_updates()`（`session/input_queue.rs:210`）驱动，不是独立的「邮件队列」。

**第一层：`SubmissionOp`（core 私有，非协议）**

| `SubmissionOp` | 处理 | 说明 |
|---|---|---|
| `TurnInput { request, mode, reply }` | `turn_input::admit`（`handlers.rs:842`） | 附件已解析；oneshot 回 `TurnInputSubmission`（见 §3.1） |
| `StopWorker(reply)` | `SamplingInterrupt::request`（`:855`；arm 在 `:854`） | worker 自停，带 slot 回传 |
| `Protocol(Box<Op>)` | 下表 | 协议操作走 `handlers.rs:860` 的 `match op` |

**第二层：协议 `Op`（36 变体，`protocol/src/protocol.rs:702`）**

| `Op` 变体（arm 行） | Handler / 方法 | 是否新开 Turn | 备注 |
|---|---|---|---|
| `Interrupt` (`861`) | `interrupt` | 中止当前 | `TurnAborted` |
| `InterruptAgent` (`865`) | `SamplingInterrupt::request` | 否 | 尊重子 Agent 采样边界 |
| `InterruptIfNoPendingInput {turn_id,reply}` (`869`) | `interrupt_turn_if_no_pending_input` | 否 | 无排队输入时才中断；不加合成 `<turn_aborted>` |
| `CleanBackgroundTerminals` (`874`) | `clean_background_terminals` | 否 | 终止常驻后台 shell |
| `RealtimeConversationStart/Attach/AttachStream/End/Detach` (`878–927`) | `handle_realtime_*` | 否 | 并行子系统 |
| `RealtimeConversationAudio/Text/Speech/Close/ListVoices` (`929–947`) | 同上 | 否 | |
| `RecoverTurn` (`949`) | `turn_input::handle_recovery`（`:954`） | 恢复中断 Turn | oneshot 回 `TurnInputSubmission` |
| `SuspendTurnAndShutdown` (`967`) | `turn_suspension::suspend_turn_and_shutdown`（`turn_suspension.rs:15`） | 挂起而非终止 | 返回 `SuspendTurnOutcome`；可 break loop |
| `ThreadSettings` (`980`) | `thread_settings::update`（持 persistence lock） | 否 | 与 turn start 共用 SQ 保证顺序 |
| `ReplaceDynamicTools` (`1036`) | `sess.replace_dynamic_tools` | 否 | 写 `RolloutItem::DynamicToolsUpdated` |
| `TurnSettings` (`1040`) | `sess.apply_turn_settings` | 否 | 只更新命名中的运行 Turn |
| `InterAgentCommunication` (`1049`) | `inter_agent_communication` | 视 `trigger_turn` | 投递由 `Submission.message_delivery` 拥有 |
| `ExecApproval` (`1059`) | `sess.resolve_exec_approval` | 否 | 唤醒挂起的 tool future |
| `CancelPatchApproval` (`1068`) | `cancel_patch_approval` | 否 | |
| `PatchApproval` (`1072` / `1079`) | `Abort` 分支走 `cancel_patch_approval`；其余 `sess.notify_approval` | 否 | 两个 arm |
| `ResolveElicitation` (`1122`) | `resolve_elicitation` | 否 | MCP |
| `UserInputAnswer` (`1083`) | `request_user_input_response` | 否 | `request_user_input` 工具 |
| `RequestPermissionsResponse` (`1087`) | `request_permissions_response` | 否 | |
| `DynamicToolResponse` (`1091`) / `DynamicToolResult` (`1095`) | `dynamic_tool_response` | 否 | 后者为结构化结果 |
| `RefreshMcpServers` (`1099`) | `refresh_mcp_servers` | 否 | |
| `ReloadUserConfig` (`1103`) | `reload_user_config` | 否 | |
| `Compact` (`1107`) | `compact` | 独立 CompactTask | |
| `SetThreadMemoryMode` (`1111`) | `set_thread_memory_mode` | 否 | |
| `Review` (`1134`) | `review` | Review 子任务 | |
| `ApproveGuardianDeniedAction` (`1138`) | `approve_guardian_denied_action` | 否 | |
| `RunUserShellCommand` (`1115`) | `run_user_shell_command` | 可挂 ActiveTurn | |
| `Shutdown` (`1133`) | `shutdown` → 退出 loop | — | `SessionIo::shutdown_and_wait` 等此 task |
| `_` (`1142`) | 忽略 | — | `Op` 是 `#[non_exhaustive]` |

> 已删除的变体：`UserInput`（→ #38275 统一、#61962 移出协议）、`ThreadRollback`（`3052bbcf8c` #44915，改走 `thread/revert`，见 PART3 第 2 章）。

**不变量**: `Submission.id` 由 `new_submission_id()` 生成（UUID v7，`session/mod.rs:1390`），常作为对外 **turn id** 暴露给 app-server；EQ 里 `Event.id` 与触发它的 `Submission.id` 关联。`TurnInputSubmission` 的三种结果（`Started / Steered / NotSubmitted`）见 PART1 §3.4。

---

## 9.2 ThreadManager 与 CodexThread

**文件**: `core/src/thread_manager.rs`、`core/src/codex_thread.rs`

| 公开 API | 作用 |
|----------|------|
| `start_thread(...)` | `InitialHistory::New` → 新 `Session` + jsonl |
| `resume_thread(thread_id)` | 读 `ThreadStore` + replay rollout → `Session` |
| `fork_thread(...)` | 复制 history 子集到新 Thread |
| `get_thread(thread_id)` | `Arc<CodexThread>` 句柄 |
| `agent_control()` | 克隆 `AgentControl` 供 `spawn_agent` |

`CodexThread` 是对外的 **薄包装**：

```text
CodexThread
  ├── thread_id: ThreadId
  ├── session: Arc<Session>      # 真正状态
  ├── io: SessionIo              # submit / next_event / shutdown
  ├── rx_event: broadcast::Receiver<Event>
  └── rollout_path: PathBuf
```

`start_or_steer_turn`（`codex_thread.rs:664`）：经 `TurnInputMode::StartOrSteer` 提交，**先在客户端解析附件**（`resolve_client_turn_input`），再以 `SubmissionOp::TurnInput` 入队；**空闲**时 `spawn_task(RegularTask)` 开新 Turn；**繁忙**且可 steer 时写入 **`TurnState.pending_input`**（不是 `Session.input_queue` 邮箱）。客户端 follow-up 排队见 PART1 §3.1 PI 对照（TUI `queued_user_messages`）。

```mermaid
sequenceDiagram
    participant TUI
    participant CT as CodexThread
    participant TI as turn_input::admit
    participant S as Session
    participant P as TurnState.pending_input
    participant RK as RegularTask::run
    participant RT as run_turn

    TUI->>CT: start_or_steer_turn(text)
    CT->>TI: SubmissionOp::TurnInput StartOrSteer
    alt idle
        TI->>S: spawn_task(RegularTask)
        S->>RK: RunningTask
        RK->>RT: run_turn(...)
    else busy + steer allowed
        TI->>S: steer_input
        S->>P: extend pending_input
        Note over RT: 已在跑的 Step loop drain
    else busy + not steerable
        TI-->>TUI: NotSubmitted
    end
```

---

## 9.3 run_turn 分阶段（源码 turn.rs）

**入口**: `session/turn.rs::run_turn`（`:229`；签名已扩 `mcp_startup_requirements` / `prewarmed_client_session`）

`run_turn` 是 **单轮用户问题的总编排**。下面按 **实际执行顺序** 拆阶段（非独立函数名，便于对照源码）：

| 阶段 | 代码位置（HEAD） | 输入 → 输出 | 失败行为 |
|------|------------------|-------------|----------|
| P0 钩子排水 | `:266 drain_async_hook_results(…, before_user_prompt=true)` | 上轮异步 hook 结果 → history | — |
| P1 预采样压缩 | `:281 run_pre_sampling_compact`（TODO 在 `:271`） | token 超限 → 换窗 history | `TurnAborted` 则仍 record input 后返回 |
| P2 MCP 需求解析 | `:335 required_mcp_servers_for_input` | user text → required_servers | cancel 则 record 后返回 |
| P3 首 StepContext | `:360 capture_step_context_with_required_mcp_servers` | TurnContext → StepContext | — |
| P4 环境 diff | `:388 record_context_updates_and_set_reference_context_item` | WorldState → 增量 fragments | — |
| P5 SessionStart hooks | `:392 run_pending_session_start_hooks` | 可能中止 Turn | return Ok(None) |
| P6 记录用户输入 | `:442 run_hooks_and_record_input_entries(…, PersistContext::TurnStart)` | TurnInput → history + rollout | — |
| P7 Skills/Plugins 注入 | `:468 build_skills_and_plugins` | mention → injection ResponseItems | — |
| **P8 采样主循环** | `:558 loop { … }` | 见下 | break on assistant-only |

（P5/P7 顺序与 2026-08 快照相反：现行源码先跑 SessionStart hooks、先记录输入，再注入 skills/plugins。）
| P9 Turn 收尾 | loop 后 | TurnComplete、stop hooks、analytics | — |

**P8 主循环核心逻辑**（`:558+`）：

```mermaid
sequenceDiagram
    participant RT as run_turn loop
    participant PIN as pending_input
    participant SC as StepContext
    participant MC as ModelClientSession
    participant H as ContextManager
    participant TO as tools

    loop each sample
        RT->>PIN: get_pending_input? (可 defer)
        RT->>SC: capture_step_context (首轮用 first，后续重建)
        RT->>H: items_for_prompt()
        RT->>MC: stream(Prompt)
        alt tool calls
            MC-->>RT: FunctionCall*
            RT->>H: record calls
            RT->>TO: ToolOrchestrator parallel
            TO-->>RT: outputs → record
            Note over RT: can_drain_pending_input 可能变 true
        else assistant only
            MC-->>RT: Message
            RT->>H: record
            RT->>RT: break
        end
    end
```

**关键局部变量**（读源码时对照）：

| 变量 | 含义 |
|------|------|
| `client_session: ModelClientSession` | Turn 内复用 WS + sticky routing |
| `can_drain_pending_input` | 首轮 false，避免 steer 抢在首条 user 前 |
| `next_step_context: Option<StepContext>` | 压缩后可能预置下一步 context |
| `turn_diff_tracker` | 用户视角的一 Turn 的文件 diff 聚合 |

---

## 9.4 ContextManager 与 WorldState diff

**文件**: `core/src/context_manager/history.rs`、`core/src/context/*.rs`

| API | 作用 |
|-----|------|
| `record(item)` | 追加 `ResponseItemEnvelope`（只增不改） |
| `items_for_prompt()` | 构建 `Prompt.input` |
| `replace_compacted_history(...)` | 压缩后 **整窗替换**（非原地编辑） |
| `is_contextual_user_fragment(item)` | 识别 `<environment_context>` 等 |

**WorldState diff**（`record_context_updates_and_set_reference_context_item`）：

```mermaid
flowchart LR
    WS[当前 WorldState] --> CMP{与 reference 相同?}
    CMP -->|是| SKIP[不注入 environment fragment]
    CMP -->|否| INJ[追加 ContextualUserFragment]
    INJ --> REF[更新 reference_context_item]
```

第二问时若 cwd、git、shell 环境未变，**不会**重复发送整段 environment XML——这是 Prompt 前缀可缓存的前提。

---

## 9.5 StepContext、ToolRouter、McpBinding

**文件**: `session/step_context.rs`、`tools/router.rs`、`mcp/binding.rs`

每次采样前 `capture_step_context*` 冻结一帧 **工具与 MCP 视图**：

| 字段 | 为何 per-step 快照 |
|------|-------------------|
| `tool_router: Arc<ToolRouter>` | 用户 mid-turn 改 enabled tools |
| `mcp: Arc<McpBinding>` | MCP server 连接状态变化 |
| `model_info` | 中途换模型 slug |
| `loaded_agents_md` | AGENTS.md 热加载 |

```mermaid
sequenceDiagram
    participant RT as run_turn
    participant S as Session
    participant TR as ToolRouter
    participant MCP as McpManager

    RT->>S: capture_step_context(turn_context)
    S->>TR: build from config + extensions
    S->>MCP: bind servers for required_servers
    S-->>RT: StepContext snapshot
```

---

## 9.6 ToolOrchestrator 与审批

**文件**: `core/src/tools/orchestrator.rs`

```mermaid
sequenceDiagram
    participant OR as ToolOrchestrator
    participant AP as ApprovalEngine
    participant SB as SandboxManager
    participant EX as ExecRuntime / MCP

    OR->>AP: requirement_for(tool, ctx)
    alt AskUser / Rules
        AP-->>Client: ExecApprovalRequest (Event)
        Client->>Session: Op::ExecApproval
        AP->>AP: oneshot resume
    end
    OR->>SB: run in sandbox tier 1
    alt sandbox denied + escalatable
        OR->>SB: tier 2 (不再问用户)
    end
    OR->>EX: execute
    EX-->>OR: ToolOutput → FunctionCallOutput item
```

| 概念 | 说明 |
|------|------|
| `ExecApprovalRequirement` | 由规则引擎 + 用户 policy 决定 |
| 双次 sandbox | 第一次严格；失败可自动放宽 **不重复审批** |
| `PatchApproval` | `apply_patch` 走独立 `Op::PatchApproval` 通道 |
| 并行 | 同一采样内多个 `FunctionCall` 可 `join` 并行 |

---

## 9.7 InputQueue 与 mid-turn steer

**文件**: `core/src/session/input_queue.rs`（及 session 内 enqueue API）

用户在模型仍在跑时提交的文字进入 `input_queue`，在 `run_turn` 循环内 **drain 进 history**，再参与下一次采样。

| 时机 | `can_drain_pending_input` |
|------|---------------------------|
| Turn 刚开始、首条 user 尚未采样 | `false`（L265–266） |
| 工具执行后、压缩恢复后 | `true` |

Steer **不**保证模型一定立即响应——只是保证进入 history 的顺序正确。

---

## 9.8 Compact 子系统

**文件**: `core/src/compact.rs`、`session/turn.rs` 内联调用

| 触发点 | 函数 | `InitialContextInjection` |
|--------|------|---------------------------|
| Turn 第一次采样前 | `run_pre_sampling_compact` | `DoNotInject`（用户消息随后单独进） |
| 采样循环中途 token 爆 | inline compact task | `BeforeLastUserMessage` |
| 用户显式 `Op::Compact` | 独立 compact 任务 | 视配置 |

```mermaid
sequenceDiagram
    participant RT as run_turn
    participant PCS as run_pre_sampling_compact
    participant CMP as compact task
    participant MC as summarization model
    participant H as ContextManager

    RT->>PCS: before loop
    PCS->>PCS: context_window_token_status
    alt over threshold
        PCS->>CMP: summarize slice
        CMP->>MC: SUMMARIZATION_PROMPT
        MC-->>CMP: summary Message
        CMP->>H: replace_compacted_history
        CMP-->>Client: ContextCompacted Event
        Note over H: window_id++, window_number++
    end
```

压缩后 **旧 items 不再进入 Prompt**，但 rollout 保留 checkpoint 行供审计。

---

## 9.9 RolloutRecorder 与 Resume

**文件**: `codex-rollout/`、`core/src/session` 内 `ensure_rollout_materialized`

`RolloutItem` 现定义在 **`history` crate**（`history/src/lib.rs:435`），共 13 个变体（完整速查见 [JSONL_TREE_GUIDE §4](./JSONL_TREE_GUIDE.md#4-rolloutitem-变体速查)）：

| `RolloutItem` 种类 | 写入时机 |
|--------------------|----------|
| `SessionMeta(Box<…>)` | Thread 创建（首行） |
| `ResponseItem(ResponseItemEnvelope)` | 每次 `record_conversation_items` |
| `EventMsg { event, metadata }` | Turn 生命周期（`TurnStarted` / `TurnComplete`） |
| `Compacted(Box<…>)` | 换窗后 checkpoint |
| `DynamicToolsUpdated { thread_id, tools }` | `Op::ReplaceDynamicTools`（`session/thread_settings.rs:46`） |
| `SecurityRiskScore` / `RetainedContext` / `InterAgentCommunicationMetadata` | Guardian 异步评分 / 保留上下文 / MA 投递元数据 |

Resume 路径：`ThreadManager::resume` → 读 jsonl → `ContextManager` 重放（`session/rollout_reconstruction.rs`）→ `SessionConfiguredEvent.initial_messages` 可选给 UI。`ensure_rollout_materialized` 在 `session/mod.rs:1756` 与 `codex_thread.rs:592`。

---

## 9.10 多 Agent（AgentControl）

**文件**: `core/src/agent/control.rs`、`core/src/tools/handlers/multi_agents/spawn.rs`（V1；V2 在 `multi_agents_v2/`）。角色文件加载见 `agent-roles` crate。

```mermaid
sequenceDiagram
    participant P as Parent run_turn
    participant SH as spawn_agent handler
    participant AC as AgentControl
    participant TM as ThreadManager
    participant C as Child Session

    P->>SH: FunctionCall spawn_agent
    SH->>AC: spawn(role, instructions, fork?)
    AC->>TM: start_thread(parent_id, sub_agent_source)
    TM->>C: SessionConfigured
    C->>C: run_turn(child task)
    C-->>P: Op::InterAgentCommunication
    P->>P: AgentMessage in parent history
```

子 Thread 有 **独立** `Session` / rollout；父子通信用协议 `InterAgentCommunication`，不是共享内存。投递现由 `Submission.message_delivery`（`MessageDelivery`）拥有：**失败或被丢弃的 submission 直接丢弃该投递**，不再回退到共享队列。本地子 Agent 支持 parent-aware thread id，V1 工具强制 session ownership。看板式（board）多 Agent 见 `message-board` / `agent-message-board-host`，本轮文档未展开。

---

## 9.11 Guardian 熔断

**文件**: 熔断器本体在 `ext/guardian-reviewer/src/circuit_breaker.rs`（`GuardianRejectionCircuitBreaker`），core 侧由 `core/src/guardian/` 调用（详见 [SECURITY §8](./SECURITY_ARCHITECTURE.md#8-审批与-guardian)）。

| 常量（`circuit_breaker.rs:3-7`） | 值 |
|----------------------------------|----|
| `MAX_CONSECUTIVE_GUARDIAN_DENIALS_PER_TURN` | 3 |
| `MAX_CONSECUTIVE_CYBER_GUARDIAN_DENIALS_PER_TURN` | 1 |
| `MAX_RECENT_AUTO_REVIEW_DENIALS_PER_TURN` | 10（窗口 `AUTO_REVIEW_DENIAL_WINDOW_SIZE = 50`） |
| `MAX_RECENT_CYBER_AUTO_REVIEW_DENIALS_PER_TURN` | 1 |
| `REVIEW_TIMEOUT` | 90 s（`ext/guardian-reviewer/src/lib.rs:95`） |
| `MAX_REVIEW_ATTEMPTS` | 3（同上 `:93`） |

`record_non_denial`（`:86`）重置 consecutive 计数；策略取自 `ModelInfo`（Standard vs CyberModel）。触发后由宿主执行 `InterruptTurn`，避免模型在持续被拒时空转。

---

## 9.12 Hooks 与 Event 投影

| 钩子时机 | 函数 |
|----------|------|
| Turn 开始前 | `run_pending_session_start_hooks` |
| 记录输入后 | `run_hooks_and_record_inputs` |
| Turn 结束 | `run_turn_stop_hooks` |
| Interrupt | `run_turn_interrupt_hooks` |

**Event 投影**：`ResponseItem` → `EventMsg`（流式）+ `TurnItem`（结构化回合 UI）。解析在 `session/` 与 `protocol` 映射层；**禁止** UI 反写 `ContextManager`。

---

# 第四篇 JSON 实例

## 10. 对象实例示例（JSON 形状）

### 10.1 客户端提交

**注意**：SQ 里的 `Submission` / `SubmissionOp` 是 **core 私有**类型，不是 wire 类型（见 §3.1）。客户端实际发的是 JSON-RPC `turn/start`（`app-server-protocol/src/protocol/common.rs:1145`，参数 `v2::TurnStartParams`，`app-server-protocol/src/protocol/v2/turn.rs:181`，`camelCase`）：

```json
{
  "method": "turn/start",
  "params": {
    "threadId": "thr_01J...",
    "input": [
      { "type": "text", "text": "Fix the flaky auth test" }
    ],
    "parentTurnId": null,
    "clientUserMessageId": "ui-42"
  }
}
```

`input[]` 元素是 `UserInput`（`protocol/src/user_input.rs:17`，`#[serde(tag = "type", rename_all = "snake_case")]`）：`text` / `image` / `local_image` 等。app-server 收到后在 **入队前**解析附件（#61962），再包成 `SubmissionOp::TurnInput { request: TurnInputRequest<ResolvedUserInput>, mode, reply }`。core 内部该队列消息的形状（概念，非 wire）：

```jsonc
// core/src/session/submission.rs — Box<Submission>，仅进程内
{
  "id": "019452a7-…",              // new_submission_id(): UUID v7
  "op": { "TurnInput": { "request": { "…": "ResolvedUserInput" }, "mode": "StartOrSteer" } },
  "turn_extension_init": null,
  "trace": null, "parent_turn_id": null, "root_turn_id": null,
  "residency_guard": null, "message_delivery": null
}
```

`turn/start` 的应答是 `TurnStartResponse`；路由结果 `TurnInputSubmission`（`Started { turn_id, root_turn_id }` / `Steered` / `NotSubmitted { reason }`）通过 oneshot 回到调用方，全集见 PART1 §3.4。

### 10.2 第一次采样的 Prompt（逻辑）

```json
{
  "base_instructions": { "text": "<codex system preset...>" },
  "tools": [{ "name": "shell", "parameters": { "...": "..." } }],
  "parallel_tool_calls": true,
  "input": [
    { "type": "message", "role": "user", "content": [
      { "type": "input_text", "text": "<environment_context>...</environment_context>" }
    ]},
    { "type": "message", "role": "user", "content": [
      { "type": "input_text", "text": "## My request for Codex:\nFix the flaky auth test" }
    ]}
  ]
}
```

### 10.3 FunctionCall 配对

```json
{
  "call": {
    "type": "function_call",
    "name": "shell",
    "call_id": "call_abc",
    "arguments": "{\"command\":\"rg -n flaky tests/auth\"}"
  },
  "output": {
    "type": "function_call_output",
    "call_id": "call_abc",
    "output": "Exit code: 0\nWall time: 0.3 seconds\nOutput:\ntests/auth.spec.ts:42:..."
  }
}
```

### 10.4 EQ 事件片段

```json
{
  "id": "sub_7f3a",
  "msg": {
    "type": "turn_complete",
    "turn_id": "turn_01",
    "last_agent_message": "I added a regression test in ..."
  }
}
```

---

返回 [文档中心](./README.md)
