# OpenHuman 实现手册（源码图册）

> **版本**: 3.0 · 2026-12-03
> **源码基线**：OpenHuman `dd1077e9f5`（核查 2026-12-03；vendor 论断以 CHANGES §5.3 的 tip pin 为准）
> **定位**: 改 Rust/前端时的 **唯一实现入口** — QueueMode、中间件、会话宿主字段、RPC/Socket、实体、附录流程
> **概念层**: [ARCHITECTURE.md](./ARCHITECTURE.md) Part I
> **领域语义**（Memory/Plan/多 Agent 因果）: [ARCHITECTURE.md](./ARCHITECTURE.md#part-ii--领域语义深潜) Part II
> **模块目录**: [MODULES.md](./MODULES.md)

本文是 **改代码时的图册**：QueueMode 五态、中间件全链、会话宿主字段、RPC/Socket 事件、审批与委派。

> **本轮已按 Rust workspace 重写**：源码根从 `src/openhuman/` 迁到 `crates/openhuman-core/src/`（`11a2b7969d` #6237），`src/core/` → `crates/openhuman-core/src/core/`；Socket.IO 与 HTTP 服务器在 **`crates/openhuman-rpc/`**。旧路径本文一律不再使用。

---

## 1. QueueMode 五态（`start_chat`）

**入口**: `crates/openhuman-core/src/web_chat/ops.rs` → `ops/start_chat.rs::start_chat`
**参数**: RPC `queue_mode`：`interrupt` | `steer` | `followup` | `collect` | `parallel`（默认 `interrupt`）

**三个名字必须先分清**（tip 上按名字 grep 一定命中错的那个）：

| 名字 | 态数 | 位置 | 含义 |
|------|------|------|------|
| `QueueMode` | 五态（同名五值） | **wire**：`vendor/tinychannels` `crates/tinychannels-bus/src/web/types.rs:189`（@a1d0cfffc8）；host 解析 `ops/start_chat.rs:183 parse_mode()` | 产品语义 |
| `QueueDisposition` | 五态（同名五值） | **harness**：`vendor/tinyagents` `crates/tinyagents-harness/src/turn_runner/types.rs:194`（@28cf21e3d9）；映射 `ops/start_chat.rs:209–215 disposition()` | turn 受理行为 |
| `QueueMode` | **二态** `OneAtATime` / `All` | `vendor/tinyagents` `crates/tinyagents-harness/src/run_queue/types.rs:98`（@28cf21e3d9） | 「每个安全边界取几条队列消息」；host 传 `All`（`ops/state.rs:213`）。**与产品五态无关** |

`threads/run_mode.rs` 里的 `RunMode{Build,Plan}` 是**第四个**东西（per-thread 工具门控模式，见 §6.2），也别混。

### 1.1 总决策图

```mermaid
flowchart TD
    IN[channel_web_chat] --> SC[start_chat]
    SC --> APR{审批回复?}
    APR -->|是| GATE[ApprovalGate 短路]
    APR -->|否| PARSE[parse_mode :183 → wire QueueMode]
    PARSE --> DISP[disposition :209 → QueueDisposition]

    DISP -->|parallel| PF[TurnRunner fork 旁路<br/>不读写 thread_sessions]
    DISP -->|steer/followup/collect| QCHK{该 thread 有主 turn?}
    DISP -->|interrupt 默认| INT[取代旧 turn]

    QCHK -->|是| PUSH[RunQueue lane push<br/>return queued]
    QCHK -->|否| NEW[当作新 turn 启动]

    INT --> ACC[TurnRunner.accept]
    NEW --> ACC
    PF --> ACC2[TurnRunner.accept fork]
    ACC --> RUN[turn_host WebHost → 会话宿主 turn]
    ACC2 --> RUN2[fork：历史快照建新宿主]
```

> **turn 生命周期不在 host**：入站次序、per-thread 串行、队列模式、取消世代、回复落库、**唯一一个终态事件**都由 vendor `tinyagents_harness::turn_runner::TurnRunner` 负责（`web_chat/runner.rs` 顶注）。host 只供端口：`turn_host`（检出会话并跑）、`ingress`（门口 prompt 策略）、`turn_events`（投递/失败文案/收尾）。

### 1.2 五态对照（产品 × 实现 × 账本）

| 模式 | abort 当前 turn | 消息何时进模型 | 核心结构 | 动哪本账（见 [ARCHITECTURE I.6](./ARCHITECTURE.md#i6-多份对话副本谁才是真相)） |
|------|-----------------|----------------|----------|--------------------------------|
| **interrupt** | ✅ cancel token | 新 turn 的 user | TurnRunner 取代主 turn | E 换新；旧 B 丢；旧轨 `chat_error` |
| **steer** | ❌ | 当前 turn **下一 checkpoint** | `QueueLane::Steer` → vendor Forwarder（50 ms） | E→B；A 滞后 |
| **collect** | ❌ | 同上，前缀「额外上下文」 | `QueueLane::Collect` | 同 steer |
| **followup** | ❌ | **整段 turn 自然收尾后** | `QueueLane::Followup`；无 pending steer 时多跑一轮 | E 积压 |
| **parallel** | ❌ 旁路 | 独立 fork；历史快照 | TurnRunner 旁路槽 | 独立 B'；append A |

### 1.3 Interrupt 时序

```mermaid
sequenceDiagram
    participant UI
    participant SC as start_chat
    participant TR as TurnRunner
    participant OLD as 旧 turn
    participant NEW as 新 turn

    Note over OLD: 主 turn 正在跑 request_id=R1
    UI->>SC: 第二条消息 queue_mode=interrupt
    SC->>TR: accept(disposition=Interrupt)
    TR->>OLD: cancel + drop future
    OLD-->>UI: chat_error(cancelled) R1
    SC->>NEW: request_id=R2
    NEW-->>UI: text_delta… chat_done R2
```

### 1.4 Steer 时序（#4456 Forwarder）

```mermaid
sequenceDiagram
    participant UI
    participant SC as start_chat
    participant RQ as RunQueue (vendor)
    participant SF as SteeringForwarderGuard 50ms
    participant H as harness

    Note over H: 主 turn 已在跑
    UI->>SC: steer 消息
    SC->>RQ: push(Steer lane)
    SC-->>UI: queued
    loop POLL_INTERVAL = 50 ms
        SF->>RQ: drain steer
        SF->>H: SteeringHandle 注入 + 前缀
    end
    Note over H: 下一 iteration checkpoint 并入 transcript
    Note over SF: Drop 时 abort + residual steer 同步塞回队列
```

- vendor 保证（pin `run_queue/README.md`）：guard Drop 后，**未被应用**的 steer 已在队列里可读。
- host 侧只剩适配层：`agent/tinyagents/steering_forwarder.rs`（`queue_feed` 发 `DomainEvent::RunQueueMessageDelivered` / `RunQueueSteerRequeued`；`SharedSteeringRegistrar` 为 `steer_subagent` 发布子 handle）。**轮询循环本体在 vendor / `tinyagents_runtime::turn_driver`。**
- 前缀（embed 侧测试固定）：steer `[User steering message]: `；collect `[Additional context from user]: `。

### 1.5 Followup 时序

```mermaid
sequenceDiagram
    participant UI
    participant SC as start_chat
    participant RQ as RunQueue
    participant T as 主 turn

    UI->>SC: followup 消息（turn 进行中）
    SC->>RQ: push(Followup lane)
    SC-->>UI: queued
    T-->>T: turn 自然收尾（且无 pending steer）
    RQ->>T: 取 Followup lane → 再跑一轮
    T->>T: 发 DomainEvent::RunQueueFollowupDispatched
```

host 不再自己 `start_chat`：lane 的取用发生在 harness（pin `run_queue/README.md`：Followup at a natural finish when no steer is pending）。`followup` 且无暂存附件时该消息走 `deferred_user_message`（`ops/start_chat.rs:542` → `turn_host.rs:288`）。

### 1.6 Parallel 时序

```mermaid
sequenceDiagram
    participant UI
    participant SC as start_chat
    participant MAIN as 主 turn
    participant PAR as 旁路 turn
    participant TS as thread_sessions(ctx)

    Note over MAIN: 主 turn R1 进行中
    UI->>SC: parallel 消息
    SC->>PAR: accept(fork)
    Note over TS: Parallel 禁止读写 thread_sessions
    PAR-->>UI: 独立 request_id=R2 流
    MAIN-->>UI: R1 流继续
    Note over UI: 必须按 request_id 分轨渲染
```

### 1.7 相关 RPC

| RPC 方法 | 作用 |
|----------|------|
| `openhuman.channel_web_chat` | 发送；返回 `request_id` |
| `openhuman.channel_web_cancel` | cancel；可指定 `request_id` |
| `openhuman.channel_web_queue_status` | 查看队列深度（`QueueStatus`） |
| `openhuman.channel_web_queue_clear` | 清空队列 |
| `openhuman.channel_web_queue_remove` | 移除单条（tip 新增） |
| `openhuman.channel_web_chat_with_attachments` / `_with_stored_attachments` | 带附件发送（`web_chat/ops.rs:22`） |
| `openhuman.channel_voice_note_store` / `_read` | PTT 语音笔记（`web_chat/schemas.rs:25–29`） |

命名空间与注册见 `web_chat/schemas.rs:2–3,25–27`。**正文流事件名是 `text_delta`，不是 `chat_delta`**（后者 tip 0 命中）。

### 1.8 `SessionCacheFingerprint`（何时重建 Agent）

`web_chat/types.rs:20`（`SessionEntry` 在 :43，字段 `agent: OpenHumanSessionHost`）。缓存命中就是**一个** `entry.fingerprint == current_fingerprint` 比较。

| 字段 | 变了则重建 |
|------|------------|
| `model_override` | ✅ |
| `effective_model` | ✅（含托管默认模型） |
| `temperature` | ✅ |
| `target_agent_id` | ✅ |
| `provider_binding` | ✅ |
| `autonomy_signature` | ✅ |
| `model_registry_signature` | ✅（含 vision 开关） |
| `workspace_dir` | ✅（换登录用户 / 嵌入式 agent 换 workspace） |

> 旧表里的 `profile_signature` 字段**已不存在**（tip 该结构体没有这个名字）；取而代之的是 `workspace_dir`。

**Parallel (`fork`)**：永不碰 `thread_sessions`，始终从历史快照建新宿主。

---

## 2. 中间件全链（`assemble_turn_harness`）

**源码**: `crates/openhuman-core/src/agent/tinyagents/`（`turn_middleware.rs` 735 行，`install_turn_middleware` 在 :149；`context_wiring.rs`；`live_harness.rs`；`middleware/`）

> ⚠️ **`harness_assembly.rs` 在 tip 的工作树里不存在**（`find` 0 命中）。`assemble_turn_harness` 这个名字只剩 3 处引用：`agent/tinyagents/README.md`（**上游 README 自己也 stale**）与 `agent_runs/schemas.rs:447` 的 doc 注释。实际安装点是 `turn_middleware.rs` + `context_wiring.rs`。

### 2.1 一图看全栈

```mermaid
flowchart TB
    subgraph MODEL["model / wrap-model 中间件（host 安装，本体多在 vendor）"]
        M1[PromptCacheGuardMiddleware]
        M2[ContextCompressionMiddleware]
        M3[ImageAwareMessageTrimMiddleware]
        M4[MicrocompactMiddleware]
        M5[TranscriptSnapshotMiddleware]
        M6[MemoryPackMiddleware（turn 记忆包）]
        M7[PlanModeMiddleware（RunMode 门控）]
        M8[BudgetMiddleware + BudgetLimits]
        M9[TurnClockMiddleware / wind-down / wrap-up]
    end

    subgraph RUN["run 级守卫（vendor middleware::library）"]
        R1[RepeatedToolFailureMiddleware host 版]
        R2[RepeatProgressMiddleware]
        R3[StopHookMiddleware（tinyagents-hooks）]
        R4[MemoryProtocolMiddleware（vendor 里有，host 未装）]
    end

    subgraph TOOL["Tool 中间件"]
        TM1[ApprovalSecurityMiddleware host]
        TM2[ApprovalGateMiddleware vendor]
        TM3[CliRpcOnlyMiddleware]
        TM4[ToolPolicyMiddleware / TaToolPolicyMiddleware]
        TM5[CredentialScrubMiddleware]
        TM6[ToolOutputMiddleware after_tool]
        TM7[ToolOutcomeCaptureMiddleware]
    end

    MODEL --> CALL[ChatModel 调用]
    CALL --> TOOL
    TOOL --> IMPL[Tool::execute / sandbox]
```

### 2.2 Graph 中间件明细

| # | 中间件 | 钩子 | 在哪 | 做什么 | 失败/暂停语义 |
|---|--------|------|------|--------|----------------|
| 1 | MemoryProtocolMiddleware / Tracker | after_tool | **vendor**（pin `middleware/library/memory_protocol{,_middleware}.rs`）——**host 未安装**：`crates/**` 对 `MemoryProtocol*` **0 引用**，且其词表围绕已退役的 `update_memory_md` | 观察 memory 读→写→索引协议，违规追加 `[memory-protocol]` 纠正注 | 不 halt |
| 2 | RepeatedToolFailureMiddleware | tool/model 边界 | host `middleware/repeated_failure.rs:89` | 按错误类别给恢复预算 → halt 或 nudge | 暂停 run |
| 3 | RepeatProgressMiddleware | after_tool | vendor `middleware::library::repeat_progress`（host 传 `wait_subagent` 豁免） | 相同成功 tool+args 循环 → halt/evict | 暂停 run |
| 4 | StopHookMiddleware | after_model | `tinyagents_hooks::stop`（host `turn_middleware.rs:341`） | stop_hooks 投票 | 暂停 run |
| 5 | PromptCacheGuardMiddleware | before_model | vendor（host `turn_middleware.rs:143,394`） | 跨 model call diff 可缓存前缀，检测 cache 破坏 | 记录事件 |
| 6 | ToolOutcomeCaptureMiddleware | after_tool | host `middleware/tool_outcome_capture.rs` | 捕获**最终** cap 后结果供 UI/记录 | 须在其它 after_tool 之后 |
| 7 | TurnContextMiddleware | before/after | host `middleware/turn_context.rs` | 打包 config + 安装启用的 hooks（含压缩开关） | — |
| 8 | BudgetMiddleware / BudgetLimits | before/after_model | vendor `middleware::library::budget`；`BudgetLimits` = token/cost/warn_fraction | 预算门 | 拒绝 model call |
| 9 | ContextCompressionMiddleware | before_model | vendor（host `turn_middleware.rs:25,140` 决定是否启用） | 超窗口 → LLM 摘要旧消息 | 改 working transcript |
| 10 | ImageAwareMessageTrimMiddleware | before_model | vendor `library::image_trim`；host `context_wiring.rs:185` | 硬 cap，保护 system，图片 flat token | 删头部消息 |
| 11 | MicrocompactMiddleware | before_model | vendor | 清空旧 tool body 占位 | — |
| 12 | TranscriptSnapshotMiddleware | before_model | host `middleware/turn_context.rs` | 快照 transcript 供 handoff/进度 | — |
| 13 | MemoryPackMiddleware | before_model | host `middleware/memory_pack.rs`（`TurnMemoryPack`） | 把本 turn 记忆包作为 **ephemeral instruction** 加进每次 model request | **不进 history，不进缓存前缀** |
| 14 | PlanModeMiddleware + RunModeHandle | before_model/tool | vendor `library::types.rs:652`（@28cf21e3d9）；host `turn_middleware.rs:454` | Plan 期只允许 allowlist / 无副作用工具 | 工具不可见/被拒 |
| 15 | ArgRecoveryMiddleware | before_tool | vendor；host `live_harness.rs:120` | 修复畸形 JSON args | 可 coerce `{}` |

> **旧表里已消失的名字**（tip 0 命中）：`SuperContextMiddleware`、`HandoffMiddleware`、`PromptCacheSegmentMiddleware`（只在 golden test 注释里提）、`CostBudgetMiddleware`（`agent/tinyagents/README.md` 提到 `cost_budget.rs`，但**该文件不存在** —— 上游 README 亦 stale）。权威清单看 `agent/tinyagents/README.md` + `turn_middleware.rs` 的实际 `push_*` 调用。

### 2.3 TurnContext 子链

| 子中间件 | 阶段 | 作用 | 落点 |
|----------|------|------|------|
| TranscriptSnapshotMiddleware | before_model | 快照 transcript 供 handoff | host `middleware/turn_context.rs` |
| MicrocompactMiddleware | before_model | 清空旧 tool body 占位 | vendor |
| ToolOutputMiddleware | after_tool | payload summarizer + TokenJuice + 字节 cap | host `middleware/tool_output.rs` + `payload_summarizer.rs` |
| ShellYield / FetchedSite / SkillDisclosure / PackedToolRoute | after_tool / before_tool | tip 新增的 host 中间件（`middleware/shell_yield.rs`、`fetched_site.rs`、`skill_disclosure.rs`、`packed_tool_route.rs`） | host |

**ToolOutput 四步**（对非 exempt 工具）：

1. 可选 **PayloadSummarizer**（超大结果 LLM 摘要）
2. **TokenJuice** 压缩（agent 级 `tokenjuice_compression`，`tinyjuice` 0.11.0）
3. 单工具 char cap
4. 共享 byte budget 回退

**豁免**：proposal 类工具 compaction+truncation 全豁免；`get_tool_output_sample` 仅豁免 compaction。

### 2.4 Tool 中间件明细

| # | 中间件 | 顺序 | 落点 | 作用 |
|---|--------|------|------|------|
| 1 | ApprovalSecurityMiddleware | 最外 | host `middleware/approval.rs`（`turn_middleware.rs:571`、`live_harness.rs:97`） | `external_effect` → `ApprovalGate` → Socket `approval_request` |
| 2 | ApprovalGateMiddleware | | vendor（与 1 二选一，避免二次审批） | 闸本体 |
| 3 | CliRpcOnlyMiddleware | | vendor | CLI/RPC 专用工具禁止模型 loop 调用 |
| 4 | ToolPolicyMiddleware / `TaToolPolicyMiddleware` | | vendor + host `middleware/tool_policy.rs`；`turn_middleware.rs:554` 用 `.require_sandbox(true)` | `ToolPolicy` + 频道 session 权限 + 沙箱要求 |
| 5 | CredentialScrubMiddleware | 最内 | host `middleware/credential_scrub.rs` | 结果脱敏（原始结果先 scrub） |

```mermaid
sequenceDiagram
    participant H as harness
    participant A as ApprovalSecurity
    participant P as ToolPolicy
    participant C as CredentialScrub
    participant T as Tool::execute
    participant UI as Socket

    H->>A: before_tool
    alt external_effect
        A->>UI: approval_request
        UI-->>A: 用户决策
    end
    A->>P: before_tool
    P->>C: before_tool
    C->>T: execute
    T-->>C: raw result
    C-->>H: scrubbed
    Note over H: after_tool 逆序：cap/summarize 在外层
```

### 2.5 RunPolicy（harness 硬限制）

| 字段 | OpenHuman 默认 | 含义 |
|------|----------------|------|
| `max_iterations` | config 默认 **10**（`config/schema/agent.rs:399`）；**orchestrator 定义里 = 200**（`agent_registry/agents/orchestrator/agent.toml`，#6958） | 模型调用轮数上限 |
| 覆盖 | `[agent] max_tool_iterations_override` / `OPENHUMAN_AGENT_MAX_TOOL_ITERATIONS` | 运维统一收口 |
| `max_depth` | `MAX_SPAWN_DEPTH` = **3**（`agent/tinyagents/budget.rs:7`） | 子代理嵌套深度 |
| `BudgetLimits` | `max_input/output/total/reasoning_tokens`、`max_cost`、`warn_fraction` | token/成本预算（vendor） |
| 墙钟 | 见 [附录 D.1](#d1-双层超时)：web backstop 默认 **3600s**，wind-down 与 hard-stop 由它推导 | turn 墙钟 |

环境变量：`OPENHUMAN_AGENT_TURN_TIMEOUT_SECS`（内层，`0` = 无上限；对 local provider 另有 `local_turn_backstop_secs`）· `OPENHUMAN_WEB_TURN_TIMEOUT_SECS`（外层 backstop，`0` = 关）· `OPENHUMAN_MODEL_CALL_TIMEOUT_SECS` / `OPENHUMAN_STREAM_IDLE_TIMEOUT_SECS` / `OPENHUMAN_STREAM_FIRST_EVENT_TIMEOUT_SECS`。

---

## 3. Agent 字段全表

**定义**: `crates/openhuman-core/src/agent/session_host/types.rs:139` · **`OpenHumanSessionHost`**
**构建**: `SessionHostBuilder`（`session_host/builder/`，`from_config` 工厂）→ `thread_sessions(ctx)` 复用

> tip 上 core 里**没有** `struct Agent`（那个名字现在只属于 embedder API：`crates/openhuman-embed/src/agent/mod.rs:222`）。会话对象的历史、transcript、前缀稳定性由 `tinyagents_runtime::Session` 持有（字段 `runtime_session`），host 只提供模型/工具执行、prompt 策略与 hooks。

### 3.1 模型与采样

| 字段 | 类型 | 消费者 | 说明 |
|------|------|--------|------|
| `turn_model_source` | `TurnModelSource` | tinyagents | 每 turn 建 tiered ChatModel 集（取代裸 `Arc<dyn Provider>`） |
| `model_name` | `String` | 路由、UI | 用户可见名 |
| `model_vision` | `bool` | image gate | BYOK vision 开关 |
| `temperature` | `f64` | ChatModel | profile 可覆盖 |

### 3.2 工具面（最易改错）

| 字段 | 说明 |
|------|------|
| `tools` | 全量 `Arc<Vec<Box<dyn Tool>>>`（durable；子代理从这里取） |
| `synthesized_tools` | **独立 `Arc`**：`delegate_<toolkit>` 与 archetype 委派——唯一 mid-session 会变的半区（#6145 的教训：塞进 `tools` 里 reconcile 会因 reader 持 clone 而失败） |
| `tool_specs` / `durable_tool_specs` / `visible_tool_specs` | 三个视图**共享** `Arc<ToolSpec>` 叶子（#6218 省 ~1.1 MiB）；断言指针同一性 |
| `visible_tool_names` | 主 agent 可见名；空 = 全部 |
| `deferred_tool_names` / `permanent_tool_names` / `requested_deferred_tools` / `discovery_enabled` | `tool_search` 延迟暴露面 |
| `subagent_tool_ceiling_names` | 委派 specialist 上限 |
| `tool_policy_session` | 频道权限快照 |
| `tool_dispatcher` | `Arc<dyn ToolDialect>`：native vs prose 菜单 |
| `tool_policy` | 异步策略 |
| `pack_registry_handle` | `use_skill` 的安全重绑句柄（每次 delegation refresh 后必须重绑，见 `tools/toolpacks/ops.rs:51 bind_pack_registry`） |

**规则**：改可见性先动 `visible_tool_*`，再动 harness `CapabilityRegistry`；只改 `tools` 模型可能仍看不见。

### 3.3 记忆与上下文

| 字段 | 说明 |
|------|------|
| `last_memory_context` | 本 turn recall 文本 |
| `omit_memory_context` | 是否给新 session 注入 `context.md`（定义镜像，`host_definition.rs:51`） |
| `omit_memory_log` | 定义镜像（`host_definition.rs:58`）：设 true 则**两条记忆 hook 都跳过**（执行点 `memory/lifecycle/session_hooks.rs:191`） |
| `post_turn_hooks` | `Vec<Arc<dyn LearningSink>>` |
| `prompt_builder` | `Arc<SystemPromptBuilder>`（`prompts/composition.rs`） |
| `context_config` | `ContextConfig`：compact / 记忆触发 |
| `tokenjuice_compression` | 工具结果 TokenJuice 配置 |
| `payload_summarizer` | orchestrator 超大 tool 结果摘要器 |

> 旧表里的 `memory: Arc<dyn Memory>`、`shared_experience_memory`、`memory_loader`、`pending_citations`、`trigger_memory_agent` 在 tip 均**不是该结构体字段**；记忆走引擎 + `lifecycle/session_hooks`（见 ARCHITECTURE II.4.1）。

### 3.4 对话与 transcript

| 字段 | 真源角色 |
|------|----------|
| `runtime_session` | `tinyagents_runtime::Session<OpenHumanRunContext>`：**唯一** history / lossless transcript 行 / 前缀稳定 / 每 turn 不可变工具快照的所有者 |
| `session` | `tinyagents_session::transcript::SessionRef`（:379）：durable 身份 = thread id + agent id，**无时间戳**，所以同一对话永远解析到同一份记录 |
| `session_key` / `session_parent_prefix` | :362 / :369：子代理 transcript 目录链（旧注释仍写 `session_raw/DDMMYYYY/…`，**实际落 storage v2**） |
| `session_history_locator` | 可注入测试 locator（替身 transcript 后端） |
| `runtime_state` | host 侧准备/收尾可变状态，与 runtime hooks 共享；不含通用 session 机制 |

### 3.5 身份与 profile

| 字段 | 可变性 | 用途 |
|------|--------|------|
| `agent_definition_id` | **不可变**（:329） | registry、`refresh_delegation_tools` |
| `agent_definition_name` | 可变（:318） | transcript 路径 `{agent}` 组件 |
| `definition` | `Option<Arc<AgentDefinition>>` | 定义镜像（tier / sandbox / allowlist / omit_* 开关） |
| `host_only` / `untrusted_input` | 标志位 | 宿主专用 / 输入不可信标记 |
| `workspace_descriptor` | optional | dedicated cwd |

> `personality_soul_md` / `personality_memory_md` / `memory_subdir` / `omit_profile` / `omit_memory_md` **都不再是字段**：身份改为 workspace 里的 SOUL.md / ROLE.md（#5701），MEMORY.md/PROFILE.md 已退役。

### 3.6 Turn 运行时与控制

| 字段 | 说明 |
|------|------|
| `on_progress` | `mpsc::Sender<AgentProgress>` → Socket |
| `run_queue` | `Option<Arc<RunQueue<QueuedTurn>>>`（vendor 类型） |
| `event_session_id` / `event_channel` | 遥测 |
| `task_recency_window` / `autonomous_iter_cap` | briefing 任务新鲜度 / 自主轮数上限 |
| `host_env` | `HostTurnEnv` |
| `settle_headless_descendants` / `scheduled_actions` | 子代理收敛 / 计划动作 |
| `thread_id` | 会话绑定的 thread |

### 3.7 集成公告（mid-session）

| 字段 | 触发 |
|------|------|
| `connected_integrations` | Composio 工具包 |
| `connected_integrations_initialized` | 是否已预热 |
| `last_seen_integrations_hash` | 变更时 `refresh_delegation_tools` |
| `composio_integrations_rx` | 中途 connect 事件 |
| `hosted_base` | 托管后端基址 |
| `workflows` | Skill/工作流目录（`Vec<tinyskills::Skill>`） |

### 3.8 路径与配置

| 字段 | 含义 |
|------|------|
| `workspace_dir` | 内部 DB、导入输入、记忆根 |
| `action_dir` | 工具默认 cwd（用户项目） |
| `config` | `AgentConfig` |
| `runtime_config` | Composio cache 热路径 |

### 3.9 公开方法

| 方法 | 作用 | 位置 |
|------|------|------|
| `turn()` | 主入口 | `session_host/runtime_session.rs` |
| `run_single` | headless 单轮 | `session_host/runtime/` |
| `set_run_queue` | Steer/Followup 车道 | `web_chat/ops/system_turn.rs:128` 有用到 |
| `refresh_delegation_tools` | Composio 变更后重合成 delegate 面 | `session_host/types.rs:456` 附近 |
| `set_agent_definition_name` | 改 transcript 名（不改 id） | session host |

---

## 4. RPC 与 Socket 事件面

### 4.1 Web 聊天 RPC（完整参数）

**`openhuman.channel_web_chat`**

| 参数 | 必填 | 说明 |
|------|------|------|
| `client_id` | ✅ | **必须** = `socket.id` |
| `thread_id` | ✅ | UI 线程 id |
| `message` | ✅ | 用户正文 |
| `queue_mode` | | interrupt / steer / followup / collect / parallel |
| `model_override` | | 覆盖模型 |
| `temperature` | | 覆盖温度 |
| `profile_id` | | Agent profile |
| `locale` | | BCP-47；驱动回复语言 system 指令 |
| `speak_reply` | | TTS 播报最终回复 |
| `source` | | ptt / dictation / type |
| `session_id` | | PTT 关联 id |

**返回**（同步）：`{ accepted, request_id }` 或 `{ queued: true }` — **不是回答正文**。

**`openhuman.channel_web_cancel`**: `client_id`, `thread_id`, `request_id?`
**`openhuman.channel_web_queue_status`** / **`_clear`** / **`_remove`**: `thread_id`

### 4.2 Socket 事件目录（`chatService.ts` 订阅）

| 事件名 | 阶段 | UI 用途 |
|--------|------|---------|
| `inference_start` | turn 开始 | loading / mascot thinking |
| `inference_heartbeat` | 周期性 | 长推理存活（`web_chat/progress.rs`） |
| `iteration_start` | harness 新 iteration | 迭代指示 |
| **`text_delta`** | 流式 | **主气泡文字**（旧文档写 `chat_delta`：tip 0 命中） |
| `thinking_delta` | 流式 | 思考块 |
| `tool_call` / `tool_args_delta` / `tool_result` | 工具 | 时间线 |
| `subagent_{spawned,completed,failed,awaiting_user,iteration_start,tool_call,tool_result,text_delta,thinking_delta}` | 委派 | 子代理进度面板 |
| `chat_segment` / `chat_interim` | 分段 / 中间态 | 多气泡、临时 UI |
| `approval_request` / `approval_decided` | 审批 | 卡片停车 |
| `plan_review_request` / `plan_review_decided` | 计划审批 | plan review UI |
| `thread_todos_changed` | todo | 任务板（**不是** `task_board_updated`：tip 0 命中） |
| `thread_goal_updated` / `thread_goal_cleared` | goal | 目标契约 |
| **`run_mode_changed`** | Plan/Build 切换 | tip 新增：对应 `DomainEvent::ThreadRunModeChanged` |
| `context_compacting` | 压缩中 | 提示 |
| `proactive_message` | 主动推送 | 非请求消息 |
| `artifact_pending/ready/failed` | 制品 | 下载/预览 |
| `external_transfer_pending` | 外部转账 | 确认 |
| `chat_cancelled` | 取消 | 旧流收口 |
| **`chat_done`** | **成功终点** | 结束 loading；usage footer |
| **`chat_error`** | **失败终点** | 错误分类展示 |

**分轨键**：`request_id` + `seq`（由 tinychannels 的 web projection 生成）。

### 4.3 事件管道

```mermaid
flowchart LR
    H[harness AgentProgress] --> EB[OpenhumanEventBridge]
    EB --> M[mpsc 256 PROGRESS_CHANNEL_CAPACITY]
    M --> PB[ProgressProjection turn_host]
    PB --> SC[ScopedWebEvent]
    SC --> BUS[EVENT_BUS broadcast 512]
    BUS --> SIO[Socket.IO]
    BUS --> SSE[/events SSE]
    BUS --> TUI[TUI]
    BUS --> RELAY[hosted channel subscriber]
    SIO --> R[room: client_id]
    SIO --> T[room: thread:*]
```

| 要点 | 说明 |
|------|------|
| `TurnCompleted` progress | ≠ UI 结束 |
| **`chat_done`** | 由 TurnRunner 的**唯一终态**驱动，host 在 `turn_events` 投递 |
| sync `on_event` | 不 await harness |
| 事件 wire 类型 | 由 **tinychannels** 编译期生成/共享（`web_chat/surface.rs`），host 不自己映射 web 输出事件 |

容量：`PROGRESS_CHANNEL_CAPACITY = 256`（`web_chat/turn_host.rs:62`）、`broadcast::channel(512)`（`web_chat/event_bus_channel.rs:10`）。

### 4.4 其它常见 RPC 族（按 DomainGroup）

| 前缀 | 域 | 示例 |
|------|-----|------|
| `openhuman.memory_*` | Memory | `engines_list`、`recall`、`fetch`、`learn`、`forget`、`sources_*`、`jobs_*`、`import_*`（共 35 个，`memory/schemas/defs.rs:5`） |
| `openhuman.threads_*` | Threads | 列表、消息、标题、`turn_state_*`、`run_mode` |
| `openhuman.agent_*` | Agent | `set_run_mode` / `get_run_mode`、`agent_registry`、`agent_runs` |
| `openhuman.config_*` | Config | 设置、profile |
| `openhuman.mcp_*` | MCP | registry、setup |
| `openhuman.skills_*` | Skills | 发现、运行 |
| `openhuman.flows_*` | Flows | 工作流图 |
| `openhuman.channel_*` | Channels | web + IM 配置 |
| `openhuman.approval_*` | Security | 审批决策写回 |

完整列表：`GET /schema`，或 `crates/openhuman-core/src/core/all.rs:286 build_registered_controllers` + `core/all/namespaces.rs`。

---

## 5. web_chat 进程内实体

```mermaid
classDiagram
    class SessionEntry {
        +OpenHumanSessionHost agent
        +SessionCacheFingerprint fingerprint
    }

    class InFlightEntry {
        +String request_id
        +bool parallel
        +CancellationToken cancel_token
    }

    class RunQueue {
        +QueueLane Steer
        +QueueLane Followup
        +QueueLane Collect
    }

    class WebRuntime {
        +TurnRunner runner
        +ThreadSessions sessions
        +每 core context 一个
    }

    class WebChannelEvent {
        +enum variant
    }

    WebRuntime --> SessionEntry
    WebRuntime --> InFlightEntry
    InFlightEntry --> RunQueue
```

| 状态 | 类型 / 取法 | 职责 |
|------|------|------|
| `thread_sessions(ctx)` | `ops/state.rs:19` → `slot_for::<ThreadSessions>(ctx)`，`type ThreadSessions = Mutex<HashMap<String, SessionEntry>>` | Agent 缓存，**按 DispatchCtx slot**（不再是进程级 static） |
| 缓存键 | `key_for(ctx, thread_id)` = `tenant_key(...)` 前缀 + thread id | 租户/嵌入式 agent 隔离；thread id 只 per-tenant 唯一 |
| in-flight 表 | vendor `TurnRunner`（`live_turns()`；pin `turn_runner/types.rs:570 is_in_flight`、`:577 in_flight_request_id`） | 主 turn 与旁路 turn |
| 队列 | vendor `RunQueue` + `QueueStatus` | steer/followup/collect |
| `budget correlation` 信号 | `ops/budget_correlation.rs`（`record_budget_signal` / `has_fresh_budget_signal` / `clear_budget_signal` / `classify_budget_correlation`） | 欠费误分类防护（旧名 `THREAD_BUDGET_SIGNALS` 0 命中） |
| `EVENT_BUS` | `static EVENT_BUS: Lazy<broadcast::Sender<ScopedWebEvent>>`（`event_bus_channel.rs:9`） | `WebChannelEvent` |

> **旧表里的三个进程级 static**（`THREAD_SESSIONS` / `IN_FLIGHT` / `PARALLEL_IN_FLIGHT`）在 tip **都不存在**。基线位置备查：`ops_part_01.rs:22 / :321 / :328`。tip 只剩**测试**访问器：`ops/state.rs:171 in_flight_entries_for_test`、`:185 parallel_in_flight_entries_for_test`。

---

## 6. 委派与 Plan（实现速查）

### 6.1 `delegate_*` 合成规则

```text
orchestrator agent.toml [subagents] allowlist
  → 约束的是单个 spawn_subagent 工具的 agent_id 枚举
     （agent.toml 注释：「no per-specialist dispatch aliases are generated」）
  → collect_orchestrator_tools（integrations/composio/orchestrator_actions.rs:45）
  → 合成 delegate_<toolkit>（技能包）+ 历史名 delegate_to_personality（tools/ops_tool_groups.rs:143）
  → 放进独立的 synthesized_tools Arc
  → refresh_delegation_tools 随 Composio 连接集整体替换该 Arc
  → 每次替换后必须 bind_synthesized_pack_registry（tools/toolpacks/ops.rs:70）
```

子代理 **禁止** 拿到委派工具：`session_host/runtime/accessors/registry.rs:63`（子只拿 `durable_tool_specs`，永远不会被递 `delegate_*`），harness 侧再断言一次。

`spawn_subagent` 家族入口在 `agent/orchestration/tools/`（`spawn_subagent_surface.rs` 等），执行落到 `agent/subagent_host/`。`spawn_parallel_agents` 在 host crates **0 命中**（只在 `agent/README.md` 的上游叙述里）——**未验证**。

### 6.2 PlanReviewGate

```mermaid
stateDiagram-v2
    [*] --> 拟计划
    拟计划 --> 停车: request_plan_review
    停车 --> 执行: approved
    停车 --> 放弃: rejected
    停车 --> 拟计划: revise + feedback
    执行 --> [*]: spawn_subagent + todo
    放弃 --> [*]
```

非交互 turn（cron）→ 自动 approve。

**tip 口径**：类名 `PlanReviewGate` **0 命中**。闸在 harness（`f4a33c8752`），host 只有 `PlanReviewHost` / `PlanReviewStore` 的事件与租户适配（`crates/openhuman-core/src/plan_review/host.rs`，顶层模块，不再是 `agent/plan_review/`）。

**并且**：OpenHuman **现在确实有 Plan 模式**（旧文档说「尚未接线」已被证伪）：

```text
agent.set_run_mode { thread_id, mode } / agent.get_run_mode
  → threads/run_mode.rs:69（注释）/:83–95（注册）
  → tinyagents_harness_tools::run_mode::{mode_label, parse_mode_label}
  → RunMode{Build, Plan}（pin middleware/library/types.rs:652）
  → PlanModeMiddleware 门控该 thread 的工具面
  → DomainEvent::ThreadRunModeChanged（core/events.rs:1372）→ Socket run_mode_changed
```

`plan_exit` 是 harness 拥有的工具，host 侧有租户适配 `agent/tools/plan_exit.rs`。注意粒度是 **per-thread 工具门控**，不是整仓 edit gate。

### 6.3 内置 Agent 角色

tip 实际 ship 的内置定义（`agent_registry/agents/`，`load_builtins()`）：

| id | 备注 |
|----|------|
| `orchestrator` | `agent_tier = chat`；`max_iterations = 200`；`sandbox_mode = "sandboxed"`；`omit_identity = false`、`omit_memory_context = false`、`omit_safety_preamble = true` |
| `morning_briefing` | 简报 |
| `task_manager_agent` | 任务管理 |
| `trigger_triage` / `trigger_reactor` | 触发器分诊与反应 |
| `workflow_builder` | 工作流图提案 |
| `vision_agent` / `video_agent` / `image_agent` / `presentation_agent` | 媒体面 |
| `summarizer` | 摘要 |
| `flow_discovery` | 工作流发现 |

> 旧表里的 `planner` / `code_executor` / `researcher` / `archivist` / `skill_creator` **都不是内置定义**（`archivist` 全仓 0 命中；`planner` 只在 toolpack 归属表与 vendor 测试 fixture 出现）。专长型 specialist 现在多走 **inline skills / toolpacks**（`tools/toolpacks/registry.rs` 的 `owners`），工具是 `ToolExposure::Deferred`，playbook 是 `use_skill` 打印的 pack guide。**「写 MEMORY.md」这一列整体作废**（该工具已退役）。

---

## 7. `run_chat_task` 逐步因果

> **函数名已不存在**（`fn run_chat_task` 0 命中）。下面描述的是 tip 的等价路径：`start_chat` → vendor `TurnRunner` → host 端口。旧名只在注释与遥测标签（`web_channel.run_chat_task`）里留存。

```mermaid
flowchart TD
    A[start_chat：校验/附件信任/注入扫描] --> B[parse_mode + disposition]
    B --> C{fork?}
    C -->|否| D[session checkout<br/>thread_sessions(ctx) 复用或重建]
    C -->|是| E[历史快照建新宿主<br/>不碰缓存]
    D --> F[progress bridge mpsc 256]
    E --> F
    F --> G[TurnRunner.accept：串行/入队/取代]
    G --> H[turn_host WebHost：RunQueue + steering feed]
    H --> I[会话宿主 turn → harness 循环]
    I --> J{结果}
    J -->|成功| K[deliver → chat_done + reply 落库]
    J -->|失败| L[classify → chat_error]
    K --> M[Followup lane：自然收尾时再跑]
    L --> M
```

关键差异（相对旧文档）：**入站排队与终态唯一性由 TurnRunner 保证**，host 不再自己 spawn turn、也不再自己 drain followup。

---

## 8. 易错点清单（改代码前扫一眼）

| # | 现象 | 根因 |
|---|------|------|
| 1 | await RPC 没回答 | 应订 Socket |
| 2 | 第二条消息掐掉第一条 | 默认 Interrupt |
| 3 | Steer 没立刻改回答 | 等 harness checkpoint |
| 4 | 取消后下条 Steer 乱套 | Forwarder 未 Drop（#4456） |
| 5 | 换模型配置没变 | fingerprint 未变/缓存未重建 |
| 6 | 收不到流式 | `client_id` ≠ `socket.id`；或订了不存在的 `chat_delta` |
| 7 | 模型看不到新工具 | 只改了 `tools` 未改 `visible_tool_*`；或 synthesized 半区未重绑 pack registry |
| 8 | Parallel 气泡串线 | 未按 `request_id` 分轨 |
| 9 | async 子完成但父不知道 | 未 `wait_subagent` |
| 10 | 当轮看不见新记忆 | 记忆写入异步；`<memory>` 块还要等新 transcript generation |
| 11 | 按名字 grep `QueueMode` 改错代码 | tip 上**两个** `QueueMode`：wire 五态（tinychannels）与 run_queue 二态（`All`/`OneAtATime`） |
| 12 | 以为 `src/...` 找不到 = 功能没了 | 全量迁到 `crates/openhuman-core/src/`；vendor 还要按 tip pin 读 |

---

## 修订记录

| 版本 | 日期 | 说明 |
|------|------|------|
| 1.0 | 2026-09-04 | 首版：QueueMode、中间件、Agent 字段、RPC/Socket |
| 2.0 | 2026-09-04 | 合并 ARCHITECTURE Part II 技术附录；独立为 IMPLEMENTATION.md |
| **3.0** | 2026-12-03 | Rust workspace 校正：路径前缀、TurnRunner 取代 run_chat_task、`OpenHumanSessionHost` 字段表、三枚举澄清、内置角色与 Plan 接线、事件名 `text_delta` |

---

# 附录 D · 双层超时与 CoreBuilder 细节

## D.1 双层超时

| 层 | 默认 | 环境变量 | 断什么 |
|----|------|----------|--------|
| **内层 harness** | provider 相关；`OPENHUMAN_AGENT_TURN_TIMEOUT_SECS`（`0` = 无上限） | 同左 | hung model/tool/subagent **mid-call** |
| **外层 web backstop** | **3600s**（`turn_guards/backstop.rs:53 DEFAULT_WEB_TURN_BACKSTOP_SECS`） | `OPENHUMAN_WEB_TURN_TIMEOUT_SECS`（`0` = 关） | 整个 web turn 的兜底 |

外层不是单点，而是从 backstop 推导的两个点（`web_chat/turn_guards/backstop.rs:17–27`）：

- **wind-down** = `backstop - min(120s, backstop/5)`（默认 3480s）：开始收尾，用已有结果交付。
- **hard stop** = `backstop - min(60s, backstop/10)`（默认 3540s）：抛 typed `Timeout`，赶在 backstop 丢弃 turn 之前。
- 恒有 `wind_down < hard_stop < backstop`。
- local provider 另有 `local_turn_backstop_secs`（内层上限 + grace），`#6042`。

```mermaid
flowchart TD
    FUT["web turn future"] --> BS["web backstop 3600s"]
    BS --> WD["wind-down backstop − min(120s, /5)"]
    BS --> HS["hard stop backstop − min(60s, /10)"]
    HS --> CALL["per-call / stream idle 超时"]
```

## D.2 CoreBuilder 与 CoreContext

**CoreBuilder**（`crates/openhuman-core/src/core/runtime/builder.rs:192`）在 `build()` 时合成 `CoreContext`：

| 字段/方法 | 职责 |
|-----------|------|
| `services: ServiceSet`（`builder.rs:40`） | 起哪些后台与服务器 |
| `domains: DomainSet`（`core/runtime/domain_set.rs:22`） | 哪些 `DomainGroup` 的 Controller / store / tools live |
| `host_kind: HostKind` | Desktop / Headless / Embedded — 影响默认预设 |
| `tool_groups` / `extensions` / `boot_mode` | 工具组、slot 扩展、启动模式 |
| `token` / `host` / `port` / `config` / `workspace` | 绑定参数 |
| `build()` / `serve()` | 注册 Controller、种子 token、init store；按 ServiceSet 起后台 |

`ServiceSet` 字段（tip）：`rpc_http`、`socketio`、`cron`、`channels`、`login_gated`、`update_scheduler`、`memory_queue`、`skill_catalog_refresh`、`mcp_boot`、`integrations`、`memory_sync`。预设：`desktop()` / `headless_api()` / `embedded()` / `none()`（`builder.rs:67/85/103/140`）。**`harness_init` 这个服务在 tip 不存在**（0 命中）。

**CoreContext** 被每个 RPC handler `scope()` 注入：`workspace_dir` / `content_root`、多租户 `scope`；`invoke_method_inner` 在 `core/invoke.rs:302`（Tauri 与 HTTP 共用）。Socket.IO 桥与 HTTP 服务器在 **`crates/openhuman-rpc/src/server/`**（`socketio.rs`、`http/rpc_handler.rs`、`auth.rs`）。

`web_chat` 域 **始终编译**；RPC 在 `DomainGroup::Channels`，注册不 gate。

## D.3 THREAD_SESSIONS 与 Budget 信号

```rust
// tip: 不再是进程级 static，而是 DispatchCtx 的 slot
type ThreadSessions = Mutex<HashMap<String, SessionEntry>>;      // web_chat/ops/state.rs:16
pub(crate) fn thread_sessions(ctx: &DispatchCtx) -> Arc<ThreadSessions> { … }  // :19
```

| 概念 | 说明 |
|------|------|
| `map_key` | `key_for(ctx, thread_id)` = 租户前缀（`tenant_key`）+ thread id；桌面裸 id |
| `SessionEntry` | `{ agent: OpenHumanSessionHost, fingerprint: SessionCacheFingerprint }`（`types.rs:43`） |
| 复用条件 | `entry.fingerprint == current_fp` |
| 失效 | model/profile/provider/temperature/target_agent/**workspace** 变 → 重建 |
| `fork` | Parallel：不碰缓存，从 history 快照建新宿主 |
| 失效 API | `invalidate_thread_sessions(ctx, thread_id)`（:91）、`invalidate_thread_sessions_for_tenant`（:127） |

**Budget 信号**（`web_chat/ops/budget_correlation.rs`，旧名 `THREAD_BUDGET_SIGNALS` 已不在）：

- managed 路由 credit 耗尽后 SSE 可能「空 200」
- 后续同 thread 空 turn 在 TTL 内可被重分类为 out-of-credits
- 信号按 **provider_binding** scoped，避免误伤已换 local/BYO 的 thread

## D.4 SharedToolAdapter 调用链

tip 的名字是 **`CanonicalSharedToolAdapter`**（来自 `tinyagents_harness::tool`；host 装配在 `agent/tinyagents/tool_registration.rs`，另有 `SpawnSubagentDispatch`、`UseSkillDispatch` 等 typed dispatch）。

```mermaid
sequenceDiagram
    participant Har as harness Tool::call
    participant STA as CanonicalSharedToolAdapter
    participant TM as tool middleware 链
    participant T as Tool::execute_with_options
    participant Gate as ApprovalGate

    Har->>STA: call(name, args)
    STA->>TM: ApprovalSecurity
    alt external_effect
        TM->>Gate: intercept_audited
        Gate-->>UI: approval_request Socket
    end
    TM->>T: execute
    T-->>Har: TaToolResult
```

| 类型 | 文件 | 角色 |
|------|------|------|
| Agent `ToolPolicy` | `session_host/types.rs:448` 字段 + `agent/tool_policy` 相关 | async check → Allow/Deny/RequireApproval |
| `ToolPolicyMiddleware` | host `agent/tinyagents/middleware/tool_policy.rs` + vendor | 频道天花板 + policy；把 block 记进 `tools::registry::denials` |
| `ApprovalGate` | `security/approval/` | 全局 HITL；`OPENHUMAN_APPROVAL_GATE=0` 可关（`core/types.rs:118,139`） |

## D.5 与 Grok Build 对照（传输层）

| | OpenHuman | Grok Build |
|--|-----------|------------|
| 同步完成通道 | **无**（仅 RPC ack） | oneshot `PromptTurnResult` |
| 流式通道 | Socket.IO（+ `/events` SSE、TUI 同一投影） | ACP gateway SessionUpdate |
| 编排单元 | `web_chat` + vendor `TurnRunner` + 会话缓存 | `SessionActor` 队列 |
| 内层引擎 | vendored **tinyagents** harness | 自研 `process_conversation_turn` |

# 附录 A · 端到端流程（自 ARCHITECTURE Part II 迁入）

## A.1 全参与者 chatSend 时序

```mermaid
sequenceDiagram
    autonumber
    participant UI as React chatSend
    participant RPC as JSON-RPC /rpc
    participant SC as start_chat
    participant TR as TurnRunner (vendor)
    participant TH as turn_host WebHost
    participant Turn as OpenHumanSessionHost::turn
    participant Har as harness loop
    participant Bridge as OpenhumanEventBridge
    participant PB as progress bridge mpsc 256
    participant Bus as broadcast EVENT_BUS 512
    participant SIO as Socket.IO emit
    participant UI2 as subscribeChatEvents

    UI->>RPC: channel_web_chat<br/>client_id=socket.id
    RPC->>SC: handle
    SC->>SC: 校验 / injection / approval 短路
    SC->>TR: accept(disposition)
    SC-->>RPC: Ok(request_id) 同步返回
    RPC-->>UI: accepted + request_id

    TR->>TH: 端口调用（session checkout）
    TH->>TH: thread_sessions(ctx) 复用/重建
    TH->>PB: spawn progress bridge
    TH->>Turn: turn

    loop harness 内层 model/tool loop
        Turn->>Har: 模型与工具往返
        Har->>Bridge: AgentProgress
        Bridge->>PB: try_send
        PB->>Bus: publish ScopedWebEvent
        Bus->>SIO: emit
        SIO-->>UI2: inference_start / text_delta / tool_call
    end

    Turn-->>TR: reply + outcome
    TR->>TR: reply 落库 + 唯一终态
    TR->>Bus: chat_done / chat_segment
    Bus->>SIO: emit
    SIO-->>UI2: chat_done
```

## A.2 异步边界

| ID | 类型 | 位置 | 载荷 / 语义 |
|----|------|------|-------------|
| A1 | `TurnRunner.accept` | `web_chat/runner.rs` | 整 turn future 的受理与串行 |
| A2 | cancel 世代 + wall-clock/idle guard | vendor TurnRunner | cancel **或** turn 结果 |
| A3 | web backstop / wind-down / hard stop | `web_chat/turn_guards/backstop.rs` | 外层 **3600s** 兜底 |
| A4 | `CancellationToken` | per-turn | `channel_web_cancel`、Interrupt |
| A5 | `mpsc(256)` | `turn_host.rs:62,249` | `AgentProgress` |
| A6 | `broadcast(512)` | `event_bus_channel.rs:10` | `ScopedWebEvent` |
| A7 | `Mutex`（`ThreadSessions`） | `ops/state.rs:16` | Agent 缓存（按 ctx slot） |
| A8 | sync `on_event` | `OpenhumanEventBridge` | harness → mpsc **不 await** |
| A9 | task-local / `DispatchCtx` | `core/runtime` | 审批、租户、子 agent cancel |

## A.3 `Agent::turn` 外层阶段

> 标题保留锚点；tip 的等价物是 **`OpenHumanSessionHost::turn()`**（`session_host/runtime_session.rs`），通用 session 机制在 `tinyagents_runtime::Session`。

| 阶段 | 行为 |
|------|------|
| resume | 按 `SessionRef` 续接（`ResumeMode::Session`）；**prompt 与工具列表冻结**（保 provider 前缀缓存） |
| prelude / prompt | 首 turn 全量；`refresh_prompt_on_resume` 的定义才重渲染 prompt |
| memory pre_turn | `session_hooks.rs`：记 user turn + 取/刷记忆 pack |
| `<memory>` 块 | 仅新 transcript generation 渲染（`runtime_session/memory_block.rs`） |
| MemoryPackMiddleware | 本 turn pack 作为 ephemeral instruction（不进 history） |
| harness loop | 模型/工具循环（vendor） |
| commit | `CommitReceipt`；history/transcript 落 storage v2 |
| memory post_turn | 记 reply 与 tool calls；发 `ConversationTurnCommitted` |
| `post_turn_hooks` | `LearningSink` 等 |

## A.4 Steer/Collect 实现要点（#4456）

1. `SteeringForwarderGuard`（vendor `run_queue/forwarder.rs:581`；`POLL_INTERVAL = 50ms` at :80）
2. Steer 前缀 `[User steering message]: `；Collect 前缀 `[Additional context from user]: `
3. **Drop 一律** abort 轮询 + residual steer **同步塞回** `RunQueue`（vendor README 保证）
4. `RunQueue::push` 只收 Steer/Followup/Collect 三车道；Interrupt/Parallel 在 **`start_chat` 入口**处理（不进 lane）
5. host 侧只实现 `queue_feed` 事件 sink 与 `SharedSteeringRegistrar`（`agent/tinyagents/steering_forwarder.rs`）

## A.5 实体关系（实现向）

```mermaid
erDiagram
    CoreContext ||--o{ Controller : registers
    THREAD_SESSIONS ||--|| SessionEntry : key
    SessionEntry ||--|| SESSION_HOST : owns
    SessionEntry ||--|| SessionCacheFingerprint : validates
    SESSION_HOST ||--o{ Tool : Arc Vec
    SESSION_HOST ||--o{ SYNTH_TOOLS : synthesized Arc
    SESSION_HOST ||--|| RuntimeSession : tinyagents_runtime Session
    SESSION_HOST ||--|| SystemPromptBuilder : owns
    InFlightEntry ||--|| RunQueue : optional
    InFlightEntry ||--|| CancellationToken : cancel
```

## A.6 CoreBuilder 与 DomainSet 预设

| 预设 | 典型场景 |
|------|----------|
| `DomainSet::full()`（`domain_set.rs:77`） | 桌面全功能 |
| `DomainSet::harness()`（:106） | 嵌入式无 UI，仅进程内 invoke（开 Agent/Memory/Threads/Config/Security） |
| `DomainSet::embedded()`（:152） | 嵌入式：按 #5328 后拆出的 families 精确开关（`Inference` / `Integrations` / `Automation` / `Runtimes` / `Desktop` / `Hosted` / `Modules` / `Platform` / SaaS 面） |

> 旧表里 embedded 预设「含 medulla」已失效：`medulla` 模块在 tip 不存在（#6682 删）。

## A.7 TurnStateStore 与 UI

`TurnStateStore` 这个类型 tip **0 命中**。等价机制：

| 概念 | tip 落点 |
|------|----------|
| 持久层 | `tinyagents_session::port::TurnStates`（经 `storage::sessions::turn_states_for`），一 turn 一条快照，**重启存活** |
| 写者 | `tinyagents_session::turn_state::TurnStateMirror`，由 host `threads/turn_state/mirror/ObserveProgress` 驱动（把 `AgentProgress` 翻成 `TurnState` 变更，在 iteration/tool 边界 flush，**不是每个 delta**） |
| host 目录 | `threads/turn_state/{mirror, rpc_types}` |
| 冷启动 | `mark_all_interrupted` 标记上次未干净关闭的快照 |
| 读回 RPC | `turn_state_get` / `_list` / `_history` / `_get_turn` / `_clear` |

| Phase | UI 表现 |
|-------|---------|
| assembling | 「准备中」 |
| inferencing | 流式 delta |
| tool_running | 工具时间线 |
| done / error | 结束态 |

RPC **不**携带 phase — Socket 事件更新前端 store。

## A.8 TinyagentsTurnOutcome

`agent/tinyagents/turn_outcome.rs:96`：

| 字段 | 消费者 |
|------|--------|
| `text` | UI 正文 |
| `history: Vec<TranscriptMessage>` | 全 transcript 回落成 openhuman 消息（flat；tool call 渲染成文本） |
| `conversation: Vec<TranscriptEntry>` | **typed** 的「本 turn append 了什么」（AssistantToolCalls / ToolResults / 最终 Chat）——落库以保结构化工具调用保真 |
| `model_calls` / `tool_calls` | 遥测 |
| `resolved_route` | 最终成功 model call 的实际路由（显式传给 channel/bus，不从 task-local 恢复） |
| `deferred_terminal` | 会话宿主在标 completed 前要先发 wind-down 事实 |
| usage / cost / hit_cap / early_exit | 由 `LastTurnUsage`（`agent/tinyagents/host/run_context.rs`）与错误分类承载 |

---

# 附录 B · Skill / MCP / Grok 对照

## B.1 Skill 体系

| 阶段 | 机制 |
|------|------|
| 发现 | `skills/ops_discover/`（`load_workflow_metadata` → `discover_filtered`）：顺序 builtin → `~/.openhuman/skills/`、`~/.agents/skills/` → user/project；便携机制在 vendored **tinyskills** |
| 注入 | orchestrator prompt 里一份紧凑的 `## Installed Skills` 目录；**skill 正文永不拼进 chat turn** |
| 执行 | `run_workflow` 启动**独立 agent run**；`use_skill` 打印 pack guide（`middleware/skill_disclosure.rs` 做 session 级渲染与路由） |
| 重绑 | 每次 delegation refresh 后重绑 `pack_registry_handle`，否则 packed delegate 报「no tool in skill」 |

## B.2 MCP 与集成

| 层 | 工具示例 |
|----|----------|
| 静态 MCP | `mcp_list_servers`、`mcp_call_tool` |
| 动态 registry | `mcp_registry_*` |
| Composio | `composio_*`；`searches_connected_mcp = true` 让连接到的 MCP 工具进 deferred catalogue |
| Orchestrator prompt | `## Connected MCP Servers` 块（`agent_registry/agents/orchestrator/prompt.rs:335,375`） |

`ServiceSet.mcp_boot` — 桌面启动 MCP server 进程并监管重连。工具注册与 DomainGroup 归属：`tools/ops.rs`、`tools/ops_tool_groups.rs`（旧名 `build_agent_tools` 0 命中）。

## B.3 与 Grok Tool 对照

| | OpenHuman | Grok |
|--|-----------|------|
| 执行引擎 | tinyagents harness + middleware 栈 | Session `execute_tool_calls` |
| 适配器 | `CanonicalSharedToolAdapter` | ToolBridge |
| 审批 | ApprovalSecurity/ApprovalGate middleware | Permission reverse-request |
| Skill | system 目录 + `run_workflow` 独立 run | prompt_body 注入 |
| MCP | mcp_registry 动态 | McpState + register_mcp_tools |

---

# 附录 C · chatSend 叙事（白话）

1. **前端点发送**：RPC 很快回 `request_id`；字在 Socket 上（事件名 `text_delta`）。
2. **`start_chat`**：默认 Interrupt；Steer/Collect/Followup/Parallel 见 §1（wire 五态 → harness `QueueDisposition`）。
3. **受理**：vendor `TurnRunner` 负责排队/取代/旁路与唯一终态；非 Parallel 复用 `thread_sessions(ctx)` 里的会话宿主，Parallel 永远新建。
4. **Turn 内**：harness 转，Socket 播；Steer 有 50 ms forwarder；记忆 pack 只以 ephemeral 注入。
5. **结束**：`chat_done` 或 `chat_error`；Followup lane 可能在自然收尾时再多跑一轮。

| 现象 | 原因 |
|------|------|
| await RPC 很久才「有字」 | 等错了通道 |
| 发第二条把第一条掐了 | 默认 Interrupt |
| 取消后 Steer 乱套 | Forwarder 未 Drop |
| 按 `src/` 找不到文件 | 已迁 `crates/openhuman-core/src/`；vendor 要按 tip pin 读 |

**核查方法（重要）**：`vendor/*` 的本机 checkout **不等于** tip（垃圾提交把 submodule 指歪了）。对 vendor 的任何论断必须用 `git -C vendor/<name> show <tip-pin>:<path>`。tip pins：tinyagents `28cf21e3d9`、tinychannels `a1d0cfffc8`、tinymemory `54c08b4742`、tinycomputer `6fcd5f5302`、tinysecurity `0254d54d64`（见 [CHANGES_2026-12.md §5.3](./CHANGES_2026-12.md)）。
