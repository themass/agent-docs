# OpenHuman 模块手册

> **版本**: 3.0 · 2026-12-03
> **源码基线**：OpenHuman `dd1077e9f5`（核查 2026-12-03；vendor 论断以 CHANGES §5.3 的 tip pin 为准）
> **定位**: 目录在哪、每层干什么、端到端流程、vendor `tiny-*` 对照 — **三合一**，不丢内容
> **架构概念**: [ARCHITECTURE.md](./ARCHITECTURE.md) · **实现图册**: [IMPLEMENTATION.md](./IMPLEMENTATION.md)

> **本轮重写口径**：Rust 化重构（`11a2b7969d` #6237）后 **没有 `src/` 单包** 了。业务域在 `crates/openhuman-core/src/`（`lib.rs` 声明 **43** 个 `pub mod`），传输/服务器在 `crates/openhuman-rpc/`，桌面壳在 `crates/openhuman-app/`，嵌入 API 在 `crates/openhuman-embed/`，TUI 在 `crates/openhuman-tui/`。第二篇的目录表已按 tip `lib.rs` 重做。

---

# 第一篇 · 分层与流程（按运行时层）

> 原 `MODULES_AND_FLOWS.md` 的骨架保留；正文按 tip 重写。

本文把产品拆成 **运行表面 → 传输网关 → 聊天编排 → Agent 内核 → 记忆 / 沙箱 / 工具**，每层写清：职责边界、内部子模块、关键类型、主流程。

---

## 0. 一页纸：真实分层（不是 tinybus 幻想图）

OpenHuman **不是**「21 个 tiny-* 包全靠事件总线互调」。运行时是：

```text
app/（React + Tauri 壳 crates/openhuman-app）
  ├─ gatewayService：选「连哪一个 core」（desktop / remote URL / ssh / docker / box / passthrough）
  ├─ JSON-RPC：受理（立刻 request_id）
  └─ Socket.IO：正文（text_delta / tool_* / chat_done）

crates/openhuman-rpc/   ← JSON-RPC 服务器、Socket.IO、auth、SSE、keyring（feature `server`）
crates/openhuman-core/  ← core 运行框架（core/）+ 全部业务域（43 mods）
crates/openhuman-embed/ ← 嵌入式 Agent API（唯一的 `pub struct Agent`）
crates/openhuman-tinyhumans/ ← 托管后端客户端（hosted：billing / team 等）
crates/openhuman-modules-linked/ ← 静态链入的 vendor 模块（tinychannels / tinymcp / tinywallet）
crates/openhuman-cli/ / openhuman-tui/ ← CLI 与终端表面
vendor/tiny*            ← 21 个 submodule，被宿主直接链接（不是独立进程网状网）
```

```mermaid
flowchart TB
  subgraph SURF["运行表面"]
    APP[app React]
    SHELL[openhuman-app 壳]
    TUI[openhuman-tui / cli]
    EMB[openhuman-embed]
    IM[channels providers]
  end

  subgraph GATE["openhuman-rpc 网关"]
    RPC["/rpc JSON-RPC"]
    SIO[Socket.IO + SSE]
    AUTH[auth / origin / dev_connect]
  end

  subgraph CORE["openhuman-core"]
    CTX[core/ CoreBuilder DomainSet]
    ALL[core/all.rs Controller 表]
    WC[web_chat]
    AG[agent/ session_host + tinyagents 适配]
    MEM[memory/ + storage/]
    SBX[sandbox/ + security/policy]
    TH[threads/]
  end

  subgraph VEND["vendor tiny-*"]
    TA[tinyagents-harness / runtime / session]
    TCH[tinychannels]
    TM[tinymemory-api]
    TSD[tinystoragedrivers]
  end

  APP --> SHELL --> RPC
  TUI --> RPC
  EMB --> CTX
  IM --> WC
  RPC --> ALL --> CTX
  ALL --> WC
  WC --> AG --> TA
  AG --> MEM --> TSD
  AG --> SBX
  AG --> TH
  TA --> SIO --> APP
  CTX --> VEND
```

**硬规则**（`scripts/ci/check-crate-chain.mjs` 机械保证）：crate 依赖链是
`openhuman-core → openhuman-embed → openhuman-tinyhumans → openhuman-rpc → app / cli / tui`；
core 永远不依赖上层；RPC 只回凭证，完成看 Socket。

---

## 1. App（呈现层）`app/`

### 1.1 职责

无状态视图 + 传输客户端。不跑 LLM、不持沙箱、不写 MEMORY.md。发送走 RPC，渲染走 Socket 事件按 `request_id` 分轨。

### 1.2 内部拆分

| 区域 | 路径 | 做什么 |
|------|------|--------|
| 页面 | `app/src/pages/`、`app/src/features/` | Chat、Flows、Settings、Memory UI |
| 聊天运行时 | `services/chatService.ts`（:176–213 订阅事件）+ `chatWire.ts` | `openhuman.channel_web_chat`；订 `text_delta` / `chat_done` |
| RPC | `services/coreRpcClient.ts`、`rpcMethods.ts` | `callCoreRpc` → 当前 gateway 的 `/rpc` |
| Socket | `services/socketService.ts` / `coreSocket.ts` | `client_id` **必须等于** `socket.id` |
| Gateway | `services/gatewayService.ts` | 选 core 端点；凭证在壳层（keyring），不进 renderer localStorage |
| 进程控制 | `coreProcessControl.ts`、`coreHealthMonitor.ts` | 本机 core 起停与探活 |
| 其它 | `keyringApi.ts`、`artifactDownloadService.ts`、`walletApi.ts` | 钥匙串、制品、钱包 |

> 旧表里的 `harnessInitService` 在 tip 不存在（`harness_init` 这个名字全仓 0 命中）。壳层 Rust 在 **`crates/openhuman-app/src/`**（不是 `app/src-tauri/`；后者只有 `src-tauri-mobile` / `src-tauri-web` 两个变体目录）。

### 1.3 Gateway 内部细节

`gatewayService` 的「gateway」= **如何到达一个 OpenHuman core**。tip 的 `GatewaySpec`（`app/src/services/gatewayService.ts:32–58`）：

| kind | 含义 |
|------|------|
| `desktop` | 桌面壳内嵌/本机进程 core |
| `remote { url, token }` | 别人已起的 HTTP core |
| `reach.kind: 'ssh'` | 远端机器上的 core |
| `confinement.kind: 'docker'` | 本机容器起 core |
| `box` | 托管 box |
| `passthrough { binary }` | 直接透传到某个二进制 |

激活 gateway 后，`core_rpc_url` + token 对 **所有** RPC 生效；壳层实现见 `crates/openhuman-app/src/core_rpc.rs`、`core_process.rs`，鉴权与 origin 校核在 `crates/openhuman-rpc/src/{server/auth.rs,origin.rs}`。

### 1.4 主流程（桌面聊天）

```text
用户点发送
  → chatService.channel_web_chat({ thread_id, message, queue_mode, client_id })
  → RPC 立刻 { accepted, request_id }   // 不是回答
  → socketService 收 inference_start / text_delta / tool_call / chat_done
  → 同一 thread 第二条消息：queue_mode 决定打断/转向/排队/旁路（见 ARCHITECTURE I.6）
```

### 1.5 桌面专用域 `src/openhuman/desktop/`

路径 `crates/openhuman-core/src/desktop/`，`DomainGroup::Desktop`。

| 子模块 | 职责 |
|--------|------|
| `app_state` | 桌面持久状态 |
| `dashboard` | 聚合面板 RPC |
| `notifications` | 系统通知 |
| `provider_surfaces` | 提供商 UI 描述 |
| `control` | 桌面控制面 |

> 旧表里的 `overlay`、`accessibility` 不再是 `desktop/` 子目录（accessibility 挪到 `modules/accessibility.rs`）。Headless / embedded **不需要** 这组。

---

## 2. API / Gateway（传输层）`src/core/`

> 旧标题写作 `src/core/`。**tip 拆成两处**：`crates/openhuman-core/src/core/`（进程内运行框架 + Controller 注册表，**无 HTTP 服务器**）与 `crates/openhuman-rpc/`（JSON-RPC/Socket.IO/HTTP 服务器、auth、keyring、CLI host）。feature `http-server` 在 core 侧只开 **域自有 HTTP 表面**（`/v1` OpenAI 兼容、MCP Streamable-HTTP，#5048）；`/rpc` 本体在 openhuman-rpc 的 `server` feature。

产品里常说的 **API** 就是 JSON-RPC 2.0；**进程内网关** 是 `CoreBuilder` + Controller 表。没有单独的「REST 业务 API」主路径。

### 2.1 文件地图

| 文件（tip） | 职责 |
|------|------|
| `crates/openhuman-rpc/src/server/http/rpc_handler.rs` 等（`server/http/`） | `/rpc` 分发、SSE、CORS |
| `crates/openhuman-rpc/src/server/socketio.rs` + `socketio_events.rs` | Socket.IO 桥：房间 `client_id`、`thread:*` |
| `crates/openhuman-rpc/src/server/{auth.rs, classify.rs, dev_connect.rs, saas_gateway.rs, serve.rs}` | 鉴权、错误归类、开发连接、SaaS 网关 |
| `crates/openhuman-core/src/core/all.rs:286` | `build_registered_controllers`：**全部** `RegisteredController`；`DomainGroup` 与目录家族 1:1（`core/all/namespaces.rs`） |
| `crates/openhuman-core/src/core/invoke.rs:302` | `invoke_method_inner`（桌面与 HTTP 共用） |
| `crates/openhuman-core/src/core/dispatch.rs` + `slots.rs` | 分发上下文 `DispatchCtx` 与 per-context slot（`thread_sessions` 就住在 slot 里） |
| `crates/openhuman-core/src/core/cli.rs` | CLI 子命令走同一套 controller |
| `crates/openhuman-core/src/core/auth.rs` | RPC 认证策略 |
| `crates/openhuman-core/src/core/{bus.rs, events.rs}` | 进程内 DomainEvent（旧 `event_bus/` 目录名不再存在） |
| `crates/openhuman-core/src/core/runtime/builder.rs:192` | `CoreBuilder`：`ServiceSet` × `DomainSet` × `host_kind` |
| `crates/openhuman-core/src/core/runtime/{domain_set.rs, saas.rs}` | 预设；`CoreContext` 由 `build()` 合成 |

### 2.2 DomainGroup（裁剪轴）

`core/domain_group.rs:43` 的完整枚举（tip 有 **19** 个变体，旧文档漏了 `Operator`，且 Inference 等族是 #5328 后才剖出来的）：

| 组 | 何时开 | 目录 |
|----|--------|------|
| `Agent` `Memory` `Threads` `Config` `Security` | `DomainSet::harness()`（:106） | 对应同名目录 |
| `Flows` `Skills` `Mcp` `Channels` `Web3` `Voice` `Media` | gate families；Cargo feature 再收窄 | 同名目录 |
| `Inference` | #5328 剖出 | `inference/` |
| `Integrations` | 同上 | `integrations/` |
| `Automation` | 配 `ServiceSet::cron` | `cron/` |
| `Runtimes` | 工具执行与沙箱substrate | `tools/`、`sandbox/` |
| `Desktop` | 桌面壳专用 | `desktop/` |
| `Hosted` | **不在 core**：由 `openhuman-tinyhumans::hosted` 经 `register_controller_extension` 注册 | — |
| `Modules` | 可加载模块 | `modules/` |
| `Platform` | 兜底（`full()` 才全开） | 其余 |
| `Operator` | 仅 `DomainSet::saas()`：profiles 的 provisioning | `profiles/` |

`web_chat` **始终编译**；聊天 RPC 挂在 Channels 组但不被「关掉聊天」。
Feature 口径另有两处：Cargo `[features] default` 只是 **贡献者集合**；产品实际集合在 `scripts/ci/product-features.txt`（含 `voice`、`web3`、`hosting`、`storage-sqlite`、`inbound-queues` 等），由 `check-feature-forwarding.mjs` 双向断言。

### 2.3 HTTP 表面（feature `http-server`）

| 路由 | 在哪 | 作用 |
|------|------|------|
| `POST /rpc` | openhuman-rpc `server/http/` | JSON-RPC |
| `/events` | openhuman-rpc `server/http/events.rs` | SSE（与 Socket.IO 同一投影） |
| `/schema` | core `all.rs` 表 | 活着的 controller 列表 |
| `/v1/chat/completions` | core `inference/http/` | OpenAI 兼容网关（#5048） |
| health | `http_server_status.rs` 等 | 探活 |

`http_host` 这个名字现在属于 **openhuman-rpc 的宿主侧**（`crates/openhuman-rpc/src/http_host/`：本机 core 进程管理、doctor CLI、secret storage），**不是**「给目录起临时静态文件服务」。旧文档那句已失效。

### 2.4 调用链

```text
HTTP POST /rpc（openhuman-rpc）
  → core::invoke::invoke_method_inner(method, params)   // core/invoke.rs:302
  → core/all.rs 查 RegisteredController
  → DomainSet.allows(DomainGroup) 否则 unknown-method
  → handler(params) 注入 DispatchCtx（workspace、tenant scope、slots）
  → 聊天：channel_web_chat → start_chat → TurnRunner 受理 → 立刻返回 request_id
```

桌面壳同样打 `http://127.0.0.1:<port>/rpc`（`crates/openhuman-app/src/core_rpc.rs`；`HTTP_SERVER_COMPILED_IN` 编译断言）。

---

## 3. 聊天编排 `web_chat/`（Session 的「交通指挥」）

路径：`crates/openhuman-core/src/web_chat/`。

### 3.1 子模块

| 文件 | 职责 |
|------|------|
| `ops.rs` + `ops/start_chat.rs` | `start_chat`、`channel_web_chat` / `_cancel` / queue_*；`parse_mode`(:183) → `disposition`(:209) |
| `ops/state.rs` | `ThreadSessions`（:16/:19，**ctx slot，非进程 static**）、`key_for`、失效 API；测试访问器 :171/:185 |
| `ops/budget_correlation.rs` | 欠费误分类防护信号 |
| `runner.rs` | 接 vendor `TurnRunner`（turn 生命周期在 harness） |
| `turn_host.rs` | `WebHost` 端口：session checkout、progress bridge（capacity 256 at :62） |
| `turn_events.rs` / `turn_close.rs` / `failure_details.rs` | 投递、收口、错误分类文案 |
| `turn_guards/backstop.rs` | 外层 wall-clock：默认 **3600s**（:53），wind-down / hard-stop 由此推导 |
| `types.rs` | `SessionCacheFingerprint`(:20)、`SessionEntry`(:43) |
| `event_bus.rs` / `event_bus_channel.rs` | `WebChannelEvent` broadcast(512) |
| `progress*.rs` / `presentation.rs` | harness 事件 → Socket 可消费投影、分段、`chat_done` |
| `session_checkout*` / `session_routing.rs` | 租户化 session 取还与路由 |
| `web_errors/` | 错误分类（预算、限流、provider） |

> **旧表里的 `run_task.rs` 已不存在**：`fn run_chat_task` 0 命中，其职责被 vendor `TurnRunner` + `turn_host` 取代（旧名只剩注释与遥测标签 `web_channel.run_chat_task`）。

### 3.2 进程内状态（不落盘）

| 结构 | 粒度 | 含义 |
|------|------|------|
| `thread_sessions(ctx)` | tenant+thread → `{ agent: OpenHumanSessionHost, fingerprint }` | 主 turn 缓存脑子；`Mutex<HashMap<…>>` 存在 DispatchCtx slot |
| 主 turn / 旁路 turn | vendor `TurnRunner` 内部（`live_turns()`、`is_in_flight`） | 旧 `IN_FLIGHT` / `PARALLEL_IN_FLIGHT` static **都不存在**（基线备查 `ops_part_01.rs:321/:328`） |
| 队列 | vendor `RunQueue`（Steer / Followup / Collect lanes） | steer/followup/collect 积压 |
| budget correlation | `ops/budget_correlation.rs` | provider_binding scoped；旧名 `THREAD_BUDGET_SIGNALS` 0 命中 |

Fingerprint 变（model_override / effective_model / temperature / target_agent / provider_binding / autonomy / model_registry / **workspace_dir**）→ **必须重建**。旧表里的 `profile_signature` 字段已不存在。
Parallel（fork）**禁止** 读写 `thread_sessions`。

### 3.3 QueueMode 五态（产品语义）

**名字先行**：wire `QueueMode`（五态）在 tinychannels `web/types.rs:189`；harness 侧对应 `QueueDisposition`（五态，tinyagents `turn_runner/types.rs:194`）；另有 **同名异义** 的 `run_queue::QueueMode{OneAtATime, All}`（:98，host 传 `All`）与 `RunMode{Build,Plan}`（工具门控）。详见 [IMPLEMENTATION §1](./IMPLEMENTATION.md)。

| 模式 | 行为 |
|------|------|
| Interrupt（默认） | cancel 旧 turn，开新 turn |
| Steer | 注入当前 harness 下一 checkpoint（前缀 `[User steering message]: `） |
| Collect | 同上，前缀 `[Additional context from user]: ` |
| Followup | 当前 turn **自然收尾**后由 harness 取 Followup lane 再跑一轮 |
| Parallel | fork 历史快照，独立 `request_id` 流；完成后 append 会话 |

详情与「五本账」见 [ARCHITECTURE I.6](./ARCHITECTURE.md#i6-多份对话副本谁才是真相)。

### 3.4 超时

| 层 | 默认 | 环境变量 |
|----|------|----------|
| 内层 harness per-call/墙钟 | provider 相关（`0` = 无上限） | `OPENHUMAN_AGENT_TURN_TIMEOUT_SECS` |
| 外层 web backstop | **3600s**（`turn_guards/backstop.rs:53`） | `OPENHUMAN_WEB_TURN_TIMEOUT_SECS`（0=关） |
| wind-down / hard stop | `backstop − min(120s, /5)` = 3480s；`backstop − min(60s, /10)` = 3540s | 由 backstop 推导 |
| 流式 | first-event / idle | `OPENHUMAN_STREAM_{FIRST_EVENT,IDLE}_TIMEOUT_SECS` |

> 旧表「600s / 900s」两个数字在 tip 都不成立。取消：`CancellationToken` drop future；steer forwarder 的 Drop abort 语义在 vendor（#4456）。

---

## 4. 核心 Agent `agent/`

路径：`crates/openhuman-core/src/agent/`。这是「脑子」，不是 IM Channel。

### 4.1 顶层子模块

| 模块 | 职责 |
|------|------|
| `session_host/` | **会话对象 `OpenHumanSessionHost`**（`types.rs:139`）+ `SessionHostBuilder` + `runtime_session*`（对 `tinyagents_runtime::Session` 的适配） |
| `tinyagents/` | 适配 vendored harness：`turn_middleware.rs`（安装中间件）、`context_wiring.rs`、`live_harness.rs`、`tool_registration.rs`（`CanonicalSharedToolAdapter`）、`steering_forwarder.rs` |
| `harness/` | **只剩 5 项**（`mod.rs`、`artifact_offload/`、`tool_result_artifacts/`、`test_support.rs`、README）——旧 `harness/session`、`harness/run_queue`、`harness/subagent_runner` 都不在了：前两者上移 vendor，subagent 改名 `subagent_host/` |
| `subagent_host/` | 子代理执行：`lifecycle*`、`ops*`、`tool_prep*`、`fork_context` |
| `orchestration/` | 产品控制面：`running_subagents`、`background_completions/delivery`、`spawn_parallel`、`subagent_sessions`、`tools/`（**不是** ReAct 内循环） |
| `agent_registry`（顶层同级） | 内置 Agent TOML 定义与 `load_builtins()` |
| `prompts/` | `SystemPromptBuilder`（顶层 `prompts/` 域）：SOUL / IDENTITY / ROLE / STYLE / USER + `agents_md` |
| `tools/` | 内置 agent 工具只剩 `plan_exit.rs`、`todo.rs`（其余按域散布在 `tools/`、`agent/tools` 之外） |
| `tool_policy` / `turn_policy` | Allow / Deny / RequireApproval |
| `progress*` / `hooks` | 流式进度与 hooks |
| `goals/` | thread goal 契约 |
| `bus.rs` | `pub history: Vec<TranscriptMessage>` 等事件桥 |
| `messages` / `message_convert` / `multimodal` | 消息形与附件 |
| `context/`、`cost.rs`、`reaper`（在 tinyagents/） | 上下文与成本、泄漏回收 |

> 旧表中已消失的名字：`harness/session`、`harness/subagent_runner`、`harness/run_queue`、`harness/definition*`、`harness/archivist`（archivist 全仓 0 命中）、`registry/agents/`（改 `agent_registry/`）、`plan_review/`（提升为顶层 `plan_review/`）、`session_db`（并入 `storage`/vendor run ledger）、`turn_origin`、`task_dispatcher`、`host_runtime`、`triage/`（提升为顶层 `triage/`）、`profiles`（提升为顶层 `profiles/`）。

### 4.2 `Agent` 内部（进程内会话对象）

> 名字校正：core 里 **没有** `struct Agent`（该名字属于 `openhuman-embed`）。会话对象是 **`OpenHumanSessionHost`**（`agent/session_host/types.rs:139`）。

定义分组（字段全表在 [IMPLEMENTATION §3](./IMPLEMENTATION.md)）：

| 组 | 关键字段 | 注意 |
|----|----------|------|
| 模型 | `turn_model_source`, `model_name`, `model_vision`, `temperature` | 每 turn 再建 ChatModel |
| 工具 | `tools`（durable）与 `synthesized_tools`（独立 Arc）；`visible_tool_*` 才是发给模型的 | 只改 `tools` 模型可能看不见 |
| 记忆 | `last_memory_context`、`omit_memory_context`、`omit_memory_log`、`post_turn_hooks` | 注入走引擎 + `memory/lifecycle`，**不再拼 MEMORY.md** |
| 对话 | `runtime_session`（`tinyagents_runtime::Session`）为唯一 history/transcript 所有者 | 旧 `history` + `cached_transcript_messages.take()` 说法作废 |
| 身份 | `agent_definition_id` 不可变；`agent_definition_name` 可变 | transcript 路径用 name |
| 路径 | `workspace_dir` ≠ `action_dir` | 别混 |
| 上下文 | `context_config`、`tokenjuice_compression`、`payload_summarizer` | 旧 `ContextManager` 名字不在该结构体 |

公开入口：`turn()`（`session_host/runtime_session.rs`）、`run_single`、`set_run_queue`、`refresh_delegation_tools`。

### 4.3 单 turn 流程（外层 + 内层）

**外层** `OpenHumanSessionHost::turn()`：

```text
resume / SessionRef 解析（prompt 与工具列表冻结，保 provider 前缀缓存）
  → 首 turn 渲染 system；定义要求时 refresh_prompt_on_resume
  → memory pre_turn hook（session_hooks.rs：记 user + 取/刷记忆 pack）
  → <memory> 块：仅新 transcript generation 渲染
  → tinyagents_runtime::Session 驱动 harness loop
  → CommitReceipt：history/transcript 落 storage v2（不再写 session_raw jsonl）
  → memory post_turn hook + post_turn_hooks（LearningSink）
```

**内层** tinyagents loop（vendor）：

```text
before_model 中间件链
  → ChatModel 流式
  → 若 tool_calls：CanonicalSharedToolAdapter → tool 中间件 → Tool::execute
  → after_tool 逆序
  → 直到无 tool 或撞 max_iterations（config 默认 10；orchestrator 定义 200）
```

中间件全表见 [IMPLEMENTATION §2](./IMPLEMENTATION.md#2-中间件全链assemble_turn_harness)。

### 4.4 内置 Agent 角色（主聊天默认 orchestrator）

tip `agent_registry/agents/` 实际内置：

| 定义 | 典型能力 | 写仓库？ |
|------|----------|----------|
| `orchestrator` | 路由、`spawn_subagent`/合成 `delegate_<toolkit>`、计划审批、记忆对账；`max_iterations = 200`、`sandbox_mode = "sandboxed"` | 自己不 shell/写码 |
| `morning_briefing` / `task_manager_agent` | 简报、任务管理 | 否 |
| `trigger_triage` / `trigger_reactor` | 触发器分诊与反应 | 否 |
| `workflow_builder` / `flow_discovery` | 工作流图提案与发现 | 否 |
| `vision_agent` / `video_agent` / `image_agent` / `presentation_agent` | 媒体面 | 是（进沙箱/后端） |
| `summarizer` | 摘要 | 否 |

> 旧表里的 `planner` / `code_executor` / `researcher` / `archivist` / `skill_creator` **都不是内置定义**（archivist 0 命中；planner 只在 toolpack owners 与 vendor 测试 fixture 出现）。专长走 **inline skills / toolpacks**（`tools/toolpacks/registry.rs` 的 `owners`，工具 `ToolExposure::Deferred`）。「写 MEMORY.md」一列整体作废。

层级：`AgentTier{chat, reasoning, worker}`（`agent_registry` 定义字段）；深度 `MAX_SPAWN_DEPTH = 3`（`agent/tinyagents/budget.rs:7`）。

---

## 5. 多 Agent（三条产品轨，不要合成一条）

### 5.1 轨 A：委派（主路径）

入口：**单一** `spawn_subagent` 工具（`agent/orchestration/tools/spawn_subagent_surface.rs`），其 `agent_id` 参数枚举由 orchestrator `agent.toml [subagents]` allowlist 约束（toml 注释明说「no per-specialist dispatch aliases are generated」）；技能包面另有合成的 `delegate_<toolkit>` 与历史名 `delegate_to_personality`（`integrations/composio/orchestrator_actions.rs:45` `collect_orchestrator_tools` → 独立 `synthesized_tools` Arc → `refresh_delegation_tools`）。

```text
父 turn 调 spawn_subagent(agent_id, task) / delegate_<toolkit>
  → agent/subagent_host（lifecycle + tool_prep + fork_context）
       独立 session_key（session_parent_prefix 链）、可选独立 workspace
       更瘦的 prompt（definition 镜像 + omit_* 开关）
  → 子跑完整 harness（vendor tinyagents-orchestration）
  → 子结果 collapse 成一条 ToolResult 回父
```

异步变体：

| API | 回父时机 |
|-----|----------|
| 阻塞 `spawn_subagent` / `delegate_*` | 结束即一段 ToolResult |
| 后台子（`orchestration/background_completions` + `background_delivery`） | 完成公告走 `subagent_*` Socket 事件；`settle_headless_descendants` 收敛 |
| `wait_subagent` / `steer_subagent` | 进父上下文 / 中途改道（`SharedSteeringRegistrar`，`agent/tinyagents/steering_forwarder.rs`） |

`spawn_parallel_agents` 在 host crates **0 命中**（只在 `agent/README.md` 的上游叙述里）——**未验证**是否为注册工具。

### 5.2 轨 B：QueueMode::Parallel

同 thread **旁路聊天**，不是 specialist。状态在 vendor `TurnRunner` 的旁路槽（host 只剩测试访问器 `parallel_in_flight_entries_for_test`）。UI 必须按 `request_id` 分气泡。

### 5.3 轨 C：会议 / 团队产品面

| tip 状态 | 说明 |
|----------|------|
| `agent_meetings` / `meet` feature | **已消失**：全仓 0 命中（#5139） |
| `orchestration/agent_teams` | **已消失**：团队图不在 host；长任务用 `background_completions` + `running_subagents` |
| `Hosted`（team/billing） | 挪到 **`crates/openhuman-tinyhumans/src/hosted/`**（team、billing 是托管后端客户端，不是本地会议） |
| `orchestration/workflow_runs` → `flows/runs_adapter.rs` | tinyflows 阶段 DAG 调度 |

选型表见 [ARCHITECTURE II.4.3](./ARCHITECTURE.md#ii43-多-agent三条产品面不要合成一条)。

---

## 6. Session 概念对照（最容易混）

| 名字 | 真源 | 寿命 | 用途 |
|------|------|------|------|
| **UI thread** | `threads/`（facade；真表在 vendor `tinyagents-session` + storage v2） | 跨进程 | 聊天列表、标题、turn_state 镜像 |
| **`thread_sessions(ctx)`** | `web_chat/ops/state.rs`（ctx slot HashMap） | 进程 | 复用 `OpenHumanSessionHost` |
| **会话对象** | `agent/session_host/` | 可跨 turn | runtime_session + 工具 + 记忆句柄 |
| **transcript** | **storage v2**（`OPENHUMAN_STORAGE_URL` / 默认 `sqlite:<workspace>/storage`） | 跨进程 | cold resume；`session_raw/*.jsonl` 只是 **导入输入**（`storage/import/sessions.rs:67`） |
| **子代理 session_key** | `session_key` + `session_parent_prefix`（types.rs:362/:369） | 随子任务 | 隔离 transcript |
| **IM Conversation** | `channels` + tinychannels | 外部会话 | Slack/Telegram thread ≠ web thread |

`threads/` 内部（tip）：`ops/`、`schemas/`、`store/`（facade + `spawn_blocking`）、`turn_state/`（mirror + rpc_types）、`run_mode.rs`、`attachments/`、`artifact_rows.rs`、`channel_projection.rs`、`envelope.rs`。
**没有** `transcript_view/`（该目录已上移为 vendor `tinyagents-session`）；`TurnStateStore` 这个类型名 0 命中（等价机制是 `tinyagents_session::port::TurnStates` + `TurnStateMirror`，见 IMPLEMENTATION A.7）。`ConversationMessage` 现为 `ThreadMessage` 别名。

---

## 7. Memory

### 7.1 宿主 vs 引擎

| 层 | 路径 | 职责 |
|----|------|------|
| 宿主 | `crates/openhuman-core/src/memory/` | RPC、Agent 工具、guard、engine 绑定、host policy、PII scrub |
| 契约 | `tinymemory-api`（2.0.2，vendor tinymemory @`54c08b4742`） | 新代码依赖此 crate |
| 工具契约 | `tinymemory-tools` | 记忆工具 schema |
| 引擎 | `memory/engine.rs` + `engine_registry.rs`：`cortexdb` / `tinyhumans` / `none`（:398–405） | 向量/检索/任务；hosted 引擎由上层注册 |

宿主子模块（tip）：`ops`、`tools`、`schemas/defs`（**35** 个 `memory_*` RPC）、`sources/`、`lifecycle/`（`session_hooks`、`memory_block`、`jobs`、`prefetch`…）、`parameters/`、`layout_migration/`、`engine*`、`scope`、`brain`、`billing`、`import`、`state_store`、`run_slots`。

> 旧表里的 `read_rpc`、`query`、`driver`、`agent`（记忆 agent）、`conversations`/`people`/`goals`、`safety`、`source_scope` 都不是 tip 的子模块名。

### 7.2 产品三套账（实现口径）

| 层 | 存储 | 模型怎么看见 |
|----|------|----------------|
| Turn / 会话 | `runtime_session` 的 history + harness 工作副本 | 每 turn 采样 |
| Session 落盘 | **storage v2**（transcript 表） | resume 续接，不是每条灌 prompt |
| 跨会话 | 记忆引擎（CortexDB / TinyHumans）+ jobs/sources | **`<memory>` system 块**（仅新 transcript generation 渲染）+ `TurnMemoryPack` ephemeral 注入 |

读：

- pre_turn hook 取/刷记忆 pack（`memory/lifecycle/session_hooks.rs`）
- `<memory>` 块渲染进 system（`memory/lifecycle/memory_block.rs` + `session_host/runtime_session` 的 memory_block 步骤）
- 深挖：单一的 `memory` 工具（`memory/tools.rs:23` `MEMORY_TOOL_NAME = "memory"`；注册在 `tools/ops.rs:283`），**不是每 turn 自动子代理**。vendor 的 `MemoryProtocolMiddleware` 在 tip **未被 host 安装**（`crates/**` 0 引用）。

写（tip 口径）：

1. post_turn hook 记 reply/tool calls，发 `ConversationTurnCommitted`
2. 记忆 jobs（`memory/lifecycle/jobs.rs` + `ServiceSet::memory_queue`）异步消化 sources
3. `memory` 工具写入引擎

> **已退役**：`MEMORY.md` / `PROFILE.md` 注入与 `update_memory_md` / `omit_memory_md` / `ArchivistHook` / `archivist` / `transcript_ingest` 在 tip **0 命中**（memory-v2；`phase_out_profile_md` 迁移）。`omit_memory_context` / `omit_memory_log` 仍在，但语义是「是否注入记忆上下文/是否跑记忆日志 hook」（执行点 `session_hooks.rs:191`）。压缩改 **送模本**，不改长期库。

个性化块中文全文：[OPENHUMAN_RUNTIME_PROMPTS.md](./OPENHUMAN_RUNTIME_PROMPTS.md)。

### 7.3 与「三层记忆树」概念稿的关系

`sub_modle.md`（已归档 stub）与旧 ARCHITECTURE 后半的 SourceTree/TopicTree/GlobalTree、TokenJuice 改 `Message.markdown`、Inbox 重启丢失等，是 **产品愿景/早期模型**。实现以 `memory/`（引擎 + lifecycle + sources）+ **storage v2** 为准；后台消化走 cron / `ServiceSet::memory_queue` / inbound queues。旧 `subconscious` 模块名 tip 0 命中。

---

## 8. Sandbox

路径：`crates/openhuman-core/src/sandbox/`（`DomainGroup::Runtimes`）。

### 8.1 三件事分开

| 问题 | 谁负责 |
|------|--------|
| 工具 **在哪跑** | sandbox backend（`sandbox/types.rs:10`） |
| 工具 **允不允许** | `security/policy/`（`jailed_commands*`、`workspace_scope`、`path_checks`）+ `tool_policy` + ApprovalGate |
| 要不要 **逃到宿主机** | 旧 `ElevatedOp` 名字 0 命中（**未验证**其替代物名称） |

Gateway/core **永远在宿主机**。shell / fs / process 等进沙箱。

### 8.2 后端

`SandboxBackendKind`（tip 五值，`sandbox/types.rs:10–25`）：

| 值 | 行为 |
|----|------|
| `None`（default） | 直接宿主机 |
| `Local` | **模块拥有的原生进程 jail，由 TinyBox 选择**（旧 `cwd_jail/` 目录已不存在；Landlock/Seatbelt 语义搬进 vendored TinyBox + `security/policy/jailed_commands*`、`config/schema/runtime_local_jail.rs`） |
| `Docker` | 容器 + workspace mount |
| `OpenShell` | 租户长驻 box（`sandbox/boxes`） |
| `Agent37` | 托管 agent37 服务的保留 box（`sandbox/agent37`） |

`Local`/`Docker`/`OpenShell`/`Agent37` 中，`OpenShell` 与 `Agent37` 按租户保盒（文件留在 box），其余不保。
Agent 定义里的 `sandbox_mode`（orchestrator 为 `"sandboxed"`）经定义镜像进当轮策略。
RPC：`sandbox.*`（`sandbox/{ops,schemas}.rs`）给 UI 看状态、切策略。

### 8.3 与 Runtime 池

旧 `runtime/{node,python,pool}` 不在 core 顶层：语言运行时现在走 **可加载模块**（`modules/runtime.rs`、`DomainGroup::Runtimes`）与 TinyBox。policy → sandbox → runtime 的顺序仍成立，只是落点变了。

---

## 9. Tools · Skills · MCP · Inference

### 9.1 Tools `tools/`

| 子模块（tip） | 职责 |
|--------|------|
| `ops.rs` | 工具注册入口：`default_tools` / `default_tools_with_runtime`（**没有** `build_agent_tools`）；`MemoryTool` 在 :283 |
| `ops_tool_groups.rs` | 按 DomainGroup 分组注册（goal 工具在 :98，`delegate_to_personality` 在 :143） |
| `registry/` | 元数据、denials |
| `toolpacks/` | 分组打包 + `owners` 归属表 + guides |
| `schemas/`、`per_call.rs`、`user_filter.rs`、`sources.rs`、`timeout/`、`rules/` | 参数 schema、每次调用策略、用户过滤、来源 |
| 具体 Tool | **不在 `impl/*`**：按域散布（`agent/tools/`、`memory/tools.rs`、`cron/tools.rs`、`artifacts/tools/`…） |

执行链：harness → `CanonicalSharedToolAdapter`（`agent/tinyagents/tool_registration.rs`）→ ApprovalSecurity → CliRpcOnly → ToolPolicy → CredentialScrub → `Tool::execute_with_options`。

### 9.2 Skills `skills/`（feature `skills`）

发现：`ops_discover/`（builtin → `~/.openhuman/skills/`、`~/.agents/skills/` → user/project；便携机制在 vendored **tinyskills**）。
注入：orchestrator system 里一份紧凑的 `## Installed Skills` 目录，**不**把 SKILL 全文塞进 chat turn（#781 精神仍在）。
执行：`run_workflow.rs` 起 **独立 agent run**；`use_skill` 打印 pack guide（`agent/tinyagents/middleware/skill_disclosure.rs` 做 session 级渲染/路由）。`skill_runtime` / `skill_registry` 两个旧模块名不存在。

### 9.3 MCP `mcp/`

| 子模块 | 职责 |
|--------|------|
| `host/` | 本进程 tinymcp 服务、配置转换、代理策略（`host_sandbox`） |
| `registry/` | 动态安装 RPC + agent 工具 + 远程描述注入扫描 |
| `audit.rs` | 写操作审计 RPC |
| `server/` | 把 OpenHuman **自己**暴露成 MCP Server（stdio/HTTP） |
| `module_client/` + `module_port/` | 走可加载 tinymcp 模块的端口（feature `modules`） |

工具面：`mcp_list_servers`、`mcp_call_tool`、`mcp_registry_*`。协议客户端在 `tinymcp` crate。

### 9.4 Inference `inference/`

| 子模块 | 职责 |
|--------|------|
| `provider/` + `provider_model.rs` | 云 ChatModel 路由、鉴权、错误 |
| `turn_models.rs` | 每 turn 的 tiered ChatModel 集（`TurnModelSource`） |
| `http/` | OpenAI 兼容 `/v1` 表面（#5048） |
| `context_window.rs` + `model_context.rs` | 窗口与模型上下文发现 |
| `tokenjuice/` | 压缩配置面（本体在 vendored **tinyjuice** 0.11.0） |
| `embedding_host/` | 向量（引擎本体在 tinyinference-embeddings） |
| `reasoning.rs`、`readiness.rs`、`registry.rs` | 推理档位、可用性、注册表 |

> 旧表里的 `local/`、`embeddings/`、`voice/` 子目录名不成立：本地引擎与语音实现分别在 tinyinference-local、tinyinference-embeddings、tinyinference-voice（vendor），产品语音域是顶层 `voice/`。

---

## 10. Channels（IM 网关，不是 web_chat）

路径：`crates/openhuman-core/src/channels/`，feature `channels`；**provider 实现本体在 vendored tinychannels**（经 `crates/openhuman-modules-linked` 静态链入：tinychannels / tinymcp / tinywallet）。

| 子模块 | 职责 |
|--------|------|
| `providers/relay/` | host 侧只剩 relay 适配；Telegram/Discord/Slack/WhatsApp/iMessage… 的适配器在 tinychannels |
| `runtime/` | 入站 → thread/session_key → turn |
| `host/` | 通道进程生命周期（`ServiceSet::channels`） |
| `bus.rs` | DomainEvent 入站/出站信封 |
| `proactive.rs` / `prompt.rs` / `system_prompt.rs` | 主动推送与通道 prompt |
| `routes.rs` / `controllers/` | RPC 面 |
| `capabilities.rs` / `contract_schema.rs` | provider 能力协商 |

> 旧表里的 `relay_runtime`、`cli`（stdin REPL 常开）已不在该目录；`webview_accounts` 等 CEF 桥也不在 core（tip 未见）。与 web 聊天 **平行**：IM 不走同一套 UI 缓存；共享 Agent/harness 内核。入站事件队列（`inbound/` + vendored **tinyeventqueues**）在 #5328 后承担 Composio triggers / agent webhook 的持久、去重、限速。

---

## 11. 其它横切模块（补齐地图）

| 家族 | 路径（tip） | 要点 |
|------|------|------|
| 配置 | `config/`、`profiles/` | 用户设置、workspace、profile registry（`Operator` 面） |
| 安全 | `security/{approval,policy,prompt_injection,scrub,credentials,devices,encryption}` | HITL 闸、`OPENHUMAN_APPROVAL_GATE`（`core/types.rs:118,139`） |
| 调度 | `cron/`、`inbound_debounce/` | 定时 job、入站去抖；旧 `heartbeat`/`subconscious` 不是模块名 |
| 存储 | `storage/`（**单一 storage v2**） | `OPENHUMAN_STORAGE_URL` / `[storage] url` / 默认 `sqlite:<workspace>/storage`；旧 per-domain `.db`/JSONL 只读导入一次（`storage/import/`） |
| 平台 | `platform/` | doctor、health、socket、update、cost、llm_gate、resource_admission |
| 托管 | `hosting/`（工具）+ **`crates/openhuman-tinyhumans/`**（hosted 后端：billing/team） | 旧 `hosted/` 顶层目录已不在 core |
| Medulla | — | **已删除**（#6682）：`medulla` 全仓 0 命中 |
| Flows | `flows/` + tinyflows | 与聊天 Plan **正交** |
| Web3 | `web3/`（wallet/swap/dapp/x402/bridge） | 产品集含 `web3` gate |
| Voice/Media | `voice/`、`media/generation/` | feature 门控；**meet 已消失** |
| Search | `search/` | 搜索工具与 provider |
| Integrations | `integrations/{composio,gmail,task_sources}` | 第三方能力折叠进 orchestrator |
| Hooks | `hooks/` | hooks 观察/闸（`prompt_eval`、`shell`） |
| Modules | `modules/` | 可加载模块 host：browser、tinybox、documents、tokenjuice_host、wallet_host、voice、event_queues…（feature `modules`） |
| 其余顶层 mods | `artifacts`、`attachments`、`commands`、`credentials`、`doctor`、`plan_review`、`progress.rs`、`prompts`、`sessions`、`triage`、`util`、`test_support` | 见第二篇全表 |

---

## 12. 端到端流程清单

### 12.1 桌面 chatSend

见 §1.4 + IMPLEMENTATION §1 / 附录 A.1。

### 12.2 工具调用 + 审批

```text
模型 tool_call
  → ApprovalSecurityMiddleware（agent/tinyagents/middleware/approval.rs）
  → 若 external_effect：ApprovalGate 停车（security/approval/）
  → Socket approval_request
  → 用户 RPC 决策
  → 若消息是审批回复：start_chat 短路，不进 QueueMode（ops/start_chat.rs）
  → Tool::execute（按 SandboxBackendKind 决定在哪跑）
  → after_tool → 下一 iteration
```

### 12.3 委派子代理

见 §5.1。父 turn **不结束**；子是工具调用。

### 12.4 记忆读写（一轮对话）

```text
turn 前：session_hooks 取/刷记忆 pack；<memory> 块仅在新 transcript generation 渲染
turn 中：TurnMemoryPack 以 ephemeral instruction 注入每次 model request；
        模型可主动调 memory 工具
turn 后：post_turn hook 记 reply/tool calls；jobs 队列异步消化 sources
下一 turn：pack 更新；新引擎内容要等新 transcript generation 才进 <memory> 块
```

**没有**「archivist fork 改 MEMORY.md」这一步（已退役）。

### 12.5 IM 入站

```text
Provider webhook/poll（tinychannels provider）
  → channels runtime / inbound queues 标准化信封
  → 映射 thread / conversation（tenant scope）
  → harness 一轮（triage 可 silence；cron 可触发）
  → outbound intent → Provider send
  → 记忆 ingest 异步
```

### 12.6 换 Gateway

```text
gatewayService.activate
  → 壳层存凭证（keyring）
  → 之后所有 callCoreRpc 打新 URL
  → Socket 需重连；thread_sessions 在 **新 core 进程** 里是空的
```

---

## 13. 读源码顺序（建议）

1. `app/src/services/{chatService.ts,coreRpcClient.ts,gatewayService.ts}`
2. `crates/openhuman-rpc/src/server/`（入口）+ `core/all.rs:286`（DomainGroup 表）
3. `core/invoke.rs:302` → `web_chat/ops/start_chat.rs` → `web_chat/runner.rs`（TurnRunner）
4. `agent/session_host/{types.rs,runtime_session.rs}`
5. `agent/tinyagents/{turn_middleware.rs,context_wiring.rs,live_harness.rs}`
6. `agent/subagent_host/` + `agent/orchestration/`
7. `memory/{engine.rs,lifecycle/session_hooks.rs}` + `storage/mod.rs`
8. `sandbox/{types.rs,ops.rs}` + `security/policy/`
9. `security/approval/`（闸；旧 `gate.rs` 的确切文件名**未验证**，见到的是 `gate_intercept.rs`）
10. `channels/runtime`（若做 IM）

核对符号：在 `crates/openhuman-core/src/` 下 `grep`；涉及 `vendor/**` 时**必须**按 tip pin 用 `git -C vendor/<name> show <pin>:<path>`（本机 checkout 被垃圾提交指歪了）。

---

## 14. 文档边界（避免再混）

| 文档 | 用途 |
|------|------|
| **本文** | 模块边界 + 内部拆分 + 流程（实现）；第二篇是目录全表；第三篇是 vendor 对照 |
| ARCHITECTURE.md | QueueMode、记忆/Plan、Pi/Grok 对照；**五本账唯一权威 = I.6（字母 A–E）** |
| IMPLEMENTATION.md | 五态时序、中间件全链、会话宿主字段、RPC/Socket |
| JSONL_TRANSCRIPT_GUIDE.md | 五本账专题（字母向 I.6 对齐） |
| OPENHUMAN_RUNTIME_PROMPTS.md | 模型看见的中文 prompt |
| `sub_modle.md` / `PACKAGE_MODULES.md` 等旧文件名 | **跳转 stub（已归档）**；与本文冲突时以本文 + 源码为准 |
---

# 第二篇 · 域目录索引（按 `src/openhuman/`）

> 标题里的路径与括号内数量是 **旧口径锚点**（`src/openhuman/` 已不存在，数量也随 #5328 目录重组变化）；下面正文按 tip `lib.rs` 的 43 个 `pub mod` 重列。

> 原 `PACKAGE_MODULES.md` 的骨架保留。**权威列表 = tip `lib.rs` 的 43 个 `pub mod`**（下面逐节列全）。旧表里那一大票 `xxx` 模块名（`memory_store`、`memory_tree`、`agent_memory`、`tool_registry`、`cwd_jail`、`runtime_node`、`skill_runtime`、`mcp_server`、`session_db`、`subconscious`、`medulla`…）在 tip **都不是 crate 内模块名** —— 它们或上移到 vendor、或改名、或被删；凡本轮无法定位替代物的，直接标 **「已消失」**，不做臆测映射。

**43 个 `pub mod`（tip `lib.rs:58–119`，按字母）**：
`agent` · `agent_registry` · `agent_runs` · `artifacts` · `attachments` · `channels` · `commands` · `config` · `core` · `credentials` · `cron` · `desktop` · `doctor` · `flows` · `hooks` · `hosting` · `inbound` · `inbound_debounce` · `inference` · `integrations` · `mcp` · `media` · `memory` · `modules` · `plan_review` · `platform` · `profiles` · `progress` · `prompts` · `sandbox` · `search` · `security` · `sessions` · `skills` · `storage` · `test_support` · `threads` · `tools` · `triage` · `util` · `voice` · `web3` · `web_chat`

---

## 1. Agent 与编排（15+）

| 模块（tip） | 路径 | 职责 |
|------|------|------|
| `agent` | `agent/` | 会话宿主 `OpenHumanSessionHost`、turn 适配、子代理 host、编排控制面、进度与消息形 |
| ↳ `agent/session_host` | | 会话对象 + builder + runtime_session（对 `tinyagents_runtime::Session` 的适配） |
| ↳ `agent/tinyagents` | | 中间件安装、工具注册、steering forwarder、turn outcome、reaper |
| ↳ `agent/harness` | | **只剩 5 项**：artifact offload / tool_result_artifacts / test_support（旧 session、run_queue、subagent_runner 已上移 vendor 或改名） |
| ↳ `agent/subagent_host` | | 子代理 lifecycle、ops、tool_prep、fork_context、autonomous |
| ↳ `agent/orchestration` | | `running_subagents`、`background_completions`/`background_delivery`、`spawn_parallel`、`subagent_sessions`、tools |
| ↳ `agent/prompts` | | SOUL / IDENTITY / ROLE / STYLE / USER 资源与 `agents_md` |
| ↳ `agent/tools` | | 只剩 `plan_exit`、`todo` |
| `agent_registry` | `agent_registry/` | 内置 Agent TOML（内置 id 见 §第一篇 4.4）+ `host_definition` + library |
| `agent_runs` | `agent_runs/` | 运行中心：`agent_chat`、`command_center`、`replay`、`context_breakdown`、subagent control/finalize |
| `plan_review` | `plan_review/` | 计划审批的 **host 适配**（`PlanReviewHost`/`Store`；闸本体在 harness；**无** `PlanReviewGate` 类） |
| `triage` | `triage/` | webhook/cron 入站分类 escalate/silence（`evaluator`、`escalation`、`routing`、`trigger_*_prompt`） |
| `hooks` | `hooks/` | hooks 观察/闸：`host`、`ops`、`prompt_eval`、`shell` |
| `progress`（`progress.rs`） | | 再导出 `tinyagents_harness::progress::AgentProgress`（事件词表归 vendor） |

**已消失（旧表有、tip 无）**：`agent_orchestration`（独立模块）、`agent_memory`、`agent_experience`、`agent_meetings`、`agent_tool_policy`（并入 `agent/tool_policy`）、`agentbox`、`harness_init`、`team`、`thread_goals`（并入 `agent/goals`）、`todos`（并入 `agent/tools/todo`）、`subconscious`、`subconscious_triggers`。

---

## 2. Memory 栈（12）

| 模块（tip） | 路径/位置 | 职责 |
|------|------|------|
| `memory` | `memory/` | 宿主编排：`ops`、`tools`、`schemas/defs`（35 个 `memory_*` RPC）、`engine*`、`lifecycle/`、`sources/`、`parameters/`、`import`、`layout_migration`、`scope`、`brain`、`billing`、`state_store`、`run_slots` |
| 引擎契约 | vendor `tinymemory-api` / `tinymemory-tools`（2.0.2 @`54c08b4742`） | 新代码依赖的契约 |
| 引擎选择 | `memory/engine.rs:398–405` | `cortexdb` / `tinyhumans` / `none` |
| 落盘 | `storage/`（见 §3） | 单一 storage v2 |

**已消失**：`memory_store`、`memory_tree`、`memory_sync`、`memory_tools`、`memory_sources`、`memory_queue`（作为 **服务** 仍在 `ServiceSet::memory_queue`，但不是模块名）、`memory_diff`、`memory_goals`、`memory_conversations`、`memory_search`、`tinycortex`、`embeddings`（→ `inference/embedding_host` + tinyinference-embeddings）、`learning`、`archivist`。

---

## 3. 工具与运行时（12）

| 模块（tip） | 路径 | 职责 |
|------|------|------|
| `tools` | `tools/` | `Tool` 注册（`ops.rs`、`ops_tool_groups.rs`）、`registry/`、`toolpacks/`、`schemas/`、`per_call`、`user_filter`、`timeout/`、`rules/`、`native_ops` |
| `sandbox` | `sandbox/` | 五后端（None/Local/Docker/OpenShell/Agent37）、`boxes/`、`agent37`、`docker`、`native_jail`、`shell_*`、`spawn_plan` |
| `security` | `security/` | `approval/`、`policy/`（`jailed_commands*`、`workspace_scope`、`path_checks`）、`prompt_injection/`、`scrub`、`credentials`、`devices`、`encryption`、`keyring_consent` |
| `storage` | `storage/` | storage v2：`config`（URL 解析）、`layout/`、`import/`、`sessions/`、`lease`、`fence`、`schema`、`scope_move`、`secrets` |
| `modules` | `modules/` | 可加载模块 host：`browser*`、`tinybox`、`documents`、`tokenjuice_host`、`wallet_host`、`voice`、`event_queues`、`connectors`、`runtime` |
| `attachments` | `attachments/` | 附件 host/provider/secure_open |
| `artifacts` | `artifacts/` | 制品 store/publisher/preview/tools |
| `search` | `search/` | 搜索工具与 provider |

**已消失**：`tool_registry`、`tool_status`、`tool_timeout`（并入 `tools/timeout`）、`cwd_jail`（→ `security/policy/jailed_commands*` + TinyBox）、`runtime_node`、`runtime_python*`、`runtime_pool`（→ `modules/runtime` + TinyBox）、`javascript`、`tokenjuice`（→ vendor tinyjuice + `inference/tokenjuice` 配置面）。

---

## 4. Skills 与 Flows（6，feature 门控）

| 模块 | Feature | 职责 |
|------|---------|------|
| `skills` | `skills` | SKILL.md 发现（`ops_discover`）、安装（`ops_install`）、registry、catalog、`run_workflow`、webhooks、bundled；解析机制在 vendored **tinyskills** |
| `flows` | `flows` | 保存的 tinyflows 图：`builder_*`、`runs_adapter`、`catalogue`、`store`、`agent_route`、`memory_tools` |

**已消失**：`skill_runtime`、`skill_registry`、`tinyflows`（core 内模块名；vendor crate 仍在）、`rhai_workflows`（`rhai` 由 flows 直接依赖，见 `crates/openhuman-core/Cargo.toml` 注释）。

---

## 5. 推理与模型（2）

| 模块（tip） | 职责 |
|------|------|
| `inference` | ChatModel 构造（`turn_models`）、provider 路由、`http`（`/v1` OpenAI 兼容）、`context_window`/`model_context`、`tokenjuice` 配置、`embedding_host`、`readiness`/`reasoning`/`registry` |
| `provider_surfaces` | **不是顶层模块**：在 `desktop/provider_surfaces` |

模型/嵌入/语音的引擎本体都在 vendored **tinyinference**（`vendor/tinyagents/vendor/tinyinference`）：`-llm`、`-core`、`-embeddings`、`-local`、`-providers`、`-voice`、`-decisions`。

---

## 6. MCP（4，feature `mcp`）

| 模块（tip） | 职责 |
|------|------|
| `mcp/host` | 本进程 tinymcp 服务与配置转换 |
| `mcp/registry` | 动态安装（Smithery）+ 注入扫描 |
| `mcp/audit` | 写操作审计 |
| `mcp/server` | 把 OpenHuman 暴露成 MCP Server（stdio + Streamable-HTTP） |
| `mcp/module_client` / `module_port` | 走可加载 tinymcp 模块端口 |

（旧 `mcp_server` / `mcp_registry` / `mcp_client` / `mcp_audit` 四个平级模块名 → 全部收敛为 `mcp/` 的子模块。）

---

## 7. 通道与 Web（8+）

| 模块 | Feature | 职责 |
|------|---------|------|
| `web_chat` | 常开 | 应用内聊天 RPC `channel_web_*`、编排与投影 |
| `channels` | `channels` | IM 通道 host：runtime、host、bus、routes、proactive；**provider 本体在 vendored tinychannels** |
| `inbound` | `inbound-queues` | 入站事件队列（Composio triggers / agent webhooks → vendored tinyeventqueues） |
| `inbound_debounce` | 常开 | 按 conversation key 的去抖批处理状态机（无 timer） |
| `integrations` | — | `composio`（含 `orchestrator_actions`）、`gmail`、`task_sources`、`connected_identities` |
| `credentials` | — | 凭证：api_key、jwt、openai_oauth、profiles、session_state |
| `hosting` | `hosting` | 托管工具（经 vendored tinyhosts 模块） |

> `composio` 不再是顶层模块（在 `integrations/composio`）；`webhooks` 不再是顶层模块（在 `skills/webhooks` + `inbound`）；`webview_*`、`whatsapp_data` 在 core 未见（**已消失/在 vendor**）。

---

## 8. 会话与线程（5）

| 模块（tip） | 职责 |
|------|------|
| `threads` | 对话线程 facade：`ops`、`schemas`、`store/`（blocking + bus mirror + legacy_import）、`turn_state/`、`run_mode`、`attachments`、`artifact_rows`、`channel_projection`；**真源在 vendor `tinyagents-session`**（threads/transcript/turn_state/run_ledger） |
| `sessions` | **只剩 RPC**：durable run ledger 的 controller schema 与 handler；store 在 `tinyagents_session::run_ledger`（模块注释明说「不要经此模块取存储」） |
| `storage` | 所有落盘（含 sessions 表） |
| `prompts` | system prompt 组装（`composition`、`sections`、`section_renderers`、`workspace_files`） |

**已消失**：`session_db`（→ vendor run ledger + storage）、`session_import`（→ `storage/import/sessions.rs`）、`context`（→ `agent/context` + 中间件）。

---

## 9. Web3 / 计费（6，feature `web3` 等）

| 模块（tip） | 职责 |
|------|------|
| `web3` | `wallet/`、`swap/`、`dapp/`、`x402/`、`bridge/`、`tools`（feature `web3`） |
| `platform/cost` | 成本面 |
| hosted billing / team | **不在 core**：`crates/openhuman-tinyhumans/src/hosted/` |

**已消失**：顶层 `wallet`（→ `web3/wallet` + `modules/wallet_host`）、`x402`（→ `web3/x402`）、`tinyplace`（tip 无该 submodule）、独立 `billing`（→ `memory/billing.rs` 与 hosted）。

---

## 10. Meet / Voice / Media（feature 门控）

| 模块 | Feature | 职责 |
|------|---------|------|
| `voice` | `voice` | STT/TTS、reply speech、`realtime_harness`（live voice）、`local_speech`、`postprocess` |
| `media` | `media` | `media/generation`：`media_generate_*` 工具 |

**已消失**：`meet` / `meet_agent`（#5139）、`audio_toolkit`（tip 无该模块名）。

---

## 11. 平台与横切（40+）

| 类别 | 模块（tip） |
|------|----------|
| 配置 | `config`（含 `schema/`、`migrations/`）、`profiles`（registry、fence、lease、turn_gate） |
| 健康与诊断 | `doctor`、`platform/{health,connectivity,resource_admission,proc_metrics}` |
| 更新与壳 | `platform/update`、`platform/service`、`platform/socket`、`platform/about_app`、`platform/llm_gate` |
| 桌面 | `desktop/{app_state,control,dashboard,notifications,provider_surfaces}` |
| 运行框架 | `core/`（`all`、`invoke`、`dispatch`、`slots`、`runtime/`、`events`、`bus`、`auth`、`logging`、`observability`、`shutdown`、`structured_error`） |
| 其它 | `commands`（composer 斜杠命令只读列表）、`util`（text/retry/tls/tinytools::sanitize）、`test_support` |

**已消失**：`app_state`（→ `desktop/app_state`）、`dev_paths`、`scheduler_gate`（→ feature `scheduler-gate` + `profiles/turn_gate`）、`heartbeat`、`file_storage`/`file_state`/`workspace`（→ `storage/`）、`monitor`、`migration(s)`（→ `config/migrations`、`memory/layout_migration`、`storage/layout`）、`notifications`（→ `desktop/notifications`）、`announcements`（→ hosted）、`overlay`、`devices`（→ `security/devices`）、`people`、`referral`（→ hosted）、`recall_calendar`、`tls`（→ `util`）、`socket`（→ `platform/socket`）、`startup`、`service`（→ `platform/service`）。

---

## 12. `src/core` 传输模块（非 openhuman）

> 旧标题「`src/core` 传输模块」。**tip 把服务器搬出 core**：

| 位置 | 职责 |
|------|------|
| `crates/openhuman-rpc/src/server/` | JSON-RPC `/rpc`、Socket.IO、auth、classify、dev_connect、saas_gateway、serve |
| `crates/openhuman-rpc/src/http_host/` | 本机 core 进程宿主：ops、handlers、schemas、doctor CLI、secret storage |
| `crates/openhuman-rpc/src/{client.rs,envelope.rs,origin.rs,keyring/}` | 客户端、信封、origin 策略、钥匙串（feature `os-keyring`） |
| `crates/openhuman-core/src/core/` | 进程内框架：Controller 注册表、invoke、DomainSet/ServiceSet、事件、日志与可观测 |
| `crates/openhuman-cli` / `openhuman-tui` / `openhuman-app` | CLI、终端、桌面壳 |

---

## 13. 如何读一个新域

1. 读该目录 `README.md`（若有；多数业务域有）
2. `schemas.rs` / `schemas/` → RPC 方法名与参数
3. `ops.rs` / `ops/` → 业务逻辑
4. `store*` / `storage_schema.rs` → 持久化（都经 **storage v2**）
5. `tools.rs` → Agent 工具
6. `bus.rs` → 订阅了哪些 `DomainEvent`（`core/events.rs`）

注册点：`core/all.rs:286 build_registered_controllers` + `core/all/namespaces.rs`；扩展注册 `register_controller_extension`（hosted 走这条）。

```mermaid
flowchart LR
A[React chatSend] --> B[openhuman.channel_web_chat]
B --> C[start_chat：注入扫描 + 附件信任]
C --> D[parse_mode → QueueDisposition]
D --> E[TurnRunner.accept：串行 / 入队 / 取代 / fork]
E --> F[thread_sessions(ctx) 复用或重建 OpenHumanSessionHost]
F --> G[memory pre_turn + <memory> 块 + TurnMemoryPack]
G --> H[harness loop：model ⇄ tool 中间件]
H --> I[progress → mpsc256 → EVENT_BUS512 → Socket text_delta]
H --> J[CommitReceipt → transcript 落 storage v2]
I --> K[唯一终态 chat_done / chat_error]
J --> K
```

## OpenHuman 完整数据流（入站 + 出站）

### 入站链路（用户上行）

```
IM 平台事件（tinychannels provider，经 openhuman-modules-linked 链入）
→ channels runtime / inbound queues 标准化信封（去抖：inbound_debounce）
→ 映射 thread / conversation（tenant scope 前缀）
→ web_chat start_chat（同一入口）或 cron/triage 触发
→ TurnRunner 串行 → OpenHumanSessionHost turn
→ Agent 执行（子代理走 spawn_subagent：独立 session_key + parent prefix）
```

### 出站链路（Agent 下行回复）

```
AgentProgress / reply
→ web_chat 投影 + TurnRunner 落 reply（storage v2）
→ 唯一终态事件 + channel outbound intent
→ tinychannels provider 发送回 IM → 送达用户
```
---

# 第三篇 · vendor `tiny-*` 概念对照

> 原 `sub_modle.md` 的骨架保留。**tip submodule 共 21 个**（`git ls-tree b566c8270b vendor/` 与 `.gitmodules` 各 21，且一一对应）。
 > **基线口径（实测）**：CHANGES 定的基线 `5de21b7e00` 有 **16 个 submodule gitlink**，`.gitmodules` 也声明 **16** 条 —— 两口径一致。`git ls-tree 5de21b7e00 vendor/` 会数出 **17 个条目**，多出来的第 17 项是 `vendor/motosan-ai-oauth`，它是 `040000 tree`（9 个文件直接跟踪在 superproject 里），**从来不是 submodule**，别按 gitlink 计入。区间内 **删 2 加 7**：删 `tinycortex`、`tinyruntime`；加 `tinycomputer`、`tinyskills`、`tinysearch`、`tinystoragedrivers`、`tiny-artifacts`、`tinyeventqueues`、`tinysecurity` → 16−2+7 = **21**，tip 两口径一致（`ls-tree -r` 21 / `.gitmodules` 21）。`motosan-ai-oauth` 的移除（#7329，`648baa4152`）确在区间内，但属 vendored 目录移除，不计入 submodule 增删。复现基线数必须 `git show 5de21b7e00:.gitmodules`—— 当前 checkout 的 `.gitmodules` 已被垃圾提交改成 tip 的 21 条。
> ⚠ 注意：当前 checkout 的 HEAD `dd1077e9f5`（垃圾提交）的 `.gitmodules` 已经 **等于 tip 的 21 条**，所以「基线只有 16/17 条」只能用 `git show 5de21b7e00:.gitmodules` 复现，不能拿工作树比。

## 先纠正一个常见误解

| 旧说法（本文档 v1） | 实际情况 |
|---------------------|----------|
| 16/21 个 tiny-* **独立微服务** | 同仓库 **Rust 库 / TinyBus 模块**（`vendor/`），被宿主 **直接链接**（`crates/openhuman-modules-linked` 静态链入 tinychannels / tinymcp / tinywallet） |
| 模块间 **只靠 tinybus**，禁止函数调用 | 主路径：**JSON-RPC + Socket + 函数链**；`DomainEvent` 仅部分域（channels、memory、inbound） |
| `tinyruntime` 持有 `agent.history` | history 在 **`tinyagents_runtime::Session`**（host 侧字段 `runtime_session`） |
| `tinybox` 独立沙箱进程 | `SandboxBackendKind::Local` = **TinyBox 选择的模块内原生进程 jail**（`sandbox/` 选后端） |
| IM 消息先进 InboxQueue 再推理 | **web_chat**：`start_chat` → vendor `TurnRunner`；**channels**：runtime 直接开 turn |
| turn 循环在 host | **turn 生命周期在 vendor `tinyagents_harness::turn_runner::TurnRunner`**（入站次序、per-thread 串行、队列模式、取消世代、回复落库、唯一终态） |

---

## 真实分层（一图）

```mermaid
flowchart TB
    subgraph 表面
        APP[app React + openhuman-app 壳]
        TUI[openhuman-tui / cli]
        EMB[openhuman-embed]
    end

    subgraph 传输["openhuman-rpc"]
        RPC["/rpc + SSE"]
        SIO[Socket.IO]
    end

    subgraph 宿主["openhuman-core"]
        WC[web_chat 端口实现]
        AG[agent/session_host + tinyagents 适配]
        MEM[memory host]
        ST[storage v2]
        SBX[sandbox 后端选择]
    end

    subgraph vendor
        TA[tinyagents-harness / -runtime / -session / -orchestration / -hooks / -tools]
        TI[ tinyinference（tinyagents 的 submodule）]
        TT[ tinytools（tinyagents 的 submodule）]
        TCH[tinychannels（web 事件 + IM provider）]
        TM[tinymemory-api / -tools]
        TSD[tinystoragedrivers]
        TB[tinybus（模块 ABI）]
    end

    APP --> RPC --> WC --> AG
    TUI --> RPC
    EMB --> AG
    AG --> TA
    TA --> TI
    TA --> TT
    MEM --> TM
    ST --> TSD
    WC --> TCH
    AG --> SBX
    TA --> SIO --> APP
    TB -.模块 ABI.-> TCH
```

**依赖方向**：宿主 → vendor；vendor 永不 import `web_chat`。crate 依赖链由 `scripts/ci/check-crate-chain.mjs` 保证：`core → embed → tinyhumans → rpc → app/cli/tui`。

---

## 概念名 → 源码映射表

| 概念 | 读哪里（tip） | 干什么 |
|---------------------|--------|------|
| Supervisor / Worker | `agent/subagent_host` + vendor `tinyagents-orchestration` | `spawn_subagent` / 合成 `delegate_<toolkit>` → 子 harness；`MAX_SPAWN_DEPTH = 3` |
| 「Planner」 | **无内置 planner 定义**；Plan 是 `RunMode{Build,Plan}` + `plan_mode_middleware`（pin `middleware/library/types.rs:652`） | per-thread 工具门控；`plan_exit` 是 harness 工具 |
| agent.history | `tinyagents_runtime::Session`（host 字段 `runtime_session`） | 唯一 history / lossless transcript 行 / 前缀稳定 |
| turn 编排 | `tinyagents_harness::turn_runner::{TurnRunner, QueueDisposition}`（pin :194） | 五态受理、per-thread 串行、终态唯一 |
| 队列 lane | `tinyagents_harness::run_queue::{RunQueue, QueueLane, QueueMode}`（pin :98） | Steer/Followup/Collect；`QueueMode{OneAtATime,All}`（host 用 `All`），50 ms forwarder |
| durable session / run ledger | `tinyagents-session`（threads / transcript / turn_state / run_ledger） | 真源；host `threads/`、`sessions/` 只是 facade + RPC |
| wire 事件与 IM | tinychannels（`tinychannels-bus` web types：`QueueMode` :189） | Socket 事件词表编译期共享；provider 适配器 |
| 记忆 | `tinymemory-api` / `tinymemory-tools` 2.0.2 + `memory/engine.rs` | CortexDB / TinyHumans / none |
| 存储 | `tinystoragedrivers` 2.1.3（+ `-fence`、`-secrets`） | 单一 storage v2：kv/document/blob/queue/secrets |
| TokenJuice | vendored **tinyjuice** 0.11.0（配置面 `inference/tokenjuice`、`tools/…`） | 工具结果与上下文压缩；**不**改写 memory 树 |
| Skills | vendored **tinyskills** | SKILL.md 解析/发现（host 只做注入与 run_workflow） |
| 工作流 | vendored **tinyflows** | 保存的 DAG；与聊天 Plan **正交** |
| 入站队列 | vendored **tinyeventqueues**（`inbound/`） | 持久、去重、限速后回调 host 跑 triage |
| 计算机/设备面 | vendored **tinycomputer**（`tinycomputer-bus`） | 麦克风权限、输入设备、screen/computer 能力 |
| 安全端点/搜索 | vendored **tinysecurity**（`tinysecurity-bus`）、**tinysearch**（`tinysearch-bus`） | URL/端点策略、搜索 |
| 制品 | vendored **tiny-artifacts**（`artifacts/`） | 制品存储与发布 |
| 连接器 | vendored **tinyconnectors**（`integrations/`） | OAuth connector 线协议 |
| 托管 SDK/后端 | vendored **tinyhumans-sdk** + `crates/openhuman-tinyhumans` | hosted：billing、team、hosted memory 引擎注册 |
| 宿主/部署 | vendored **tinyhosts**（`hosting/`） | workspace 上云与部署生命周期 |
| 模块 ABI | vendored **tinybus**（`-module`、`-macros`） | cdylib 模块加载、manifest、SHA-256 闸 |
| 沙箱 | `sandbox/` + vendored **tinybox** | None / Local(TinyBox) / Docker / OpenShell / Agent37 |
| 凭证 | `security/keyring`（openhuman-rpc `keyring/`）+ **tinywallet**（模块） | OS keychain（feature `os-keyring`）与钱包 |
| 文档 | vendored **tinydocs**（`modules/documents`） | `.docx`/`.pptx`/PDF 合成在模块里 |
| 语音 | vendored **tinyvoice** + tinyinference-voice + `voice/` | STT/TTS/live |

**tip 的 21 个 submodule**：tinyagents · tinyflows · tinychannels · tinyhumans-sdk · tinybus · tinymemory · tinywallet · tinyhosts · tinymcp · tinybox · tinydocs · tinyvoice · tinyjuice · tinyconnectors · tinyskills · tinycomputer · tinysearch · tinystoragedrivers · tiny-artifacts · tinyeventqueues · tinysecurity。
（`tinymemes` 确实存在过：`7599b0ae58`(#7189) 加、`fccd1b0263`(#8371) 删，两个 merge **都在区间内**，所以 CHANGES 把它列为区间内增删项是 **对的**；只是它在基线与 tip 两个端点都看不到，别拿端点树去否证。另外 `tinyagents` 下还有 **嵌套 submodule**：`vendor/tinyagents/vendor/{tinytools,tinyinference}`，不计入那 21 个。）

---

## 三条核心流程（校正版）

### 1. 用户聊天（桌面）

```mermaid
sequenceDiagram
    participant UI as app
    participant RPC as /rpc
    participant WC as start_chat
    participant TR as TurnRunner (vendor)
    participant AG as OpenHumanSessionHost::turn
    participant SIO as Socket

    UI->>RPC: channel_web_chat
    RPC-->>UI: request_id
    RPC->>WC: handle
    WC->>TR: accept(QueueDisposition)
    TR->>AG: WebHost 端口 → turn
    AG-->>SIO: text_delta / tool_* / chat_done（唯一终态）
    SIO-->>UI: 流式渲染
```

### 2. 委派子 Agent

```mermaid
sequenceDiagram
    participant O as orchestrator
    participant H as harness tool 调用
    participant S as agent/subagent_host
    participant W as 子 harness

    O->>H: spawn_subagent / delegate_<toolkit>
    H->>S: 独立 session_key + parent prefix
    S->>W: 定义镜像 + 更瘦 prompt
    W-->>S: 子 transcript（可 wait/steer）
    S-->>H: collapse ToolResult
```

### 3. 记忆：对话结束后的异步沉淀

```mermaid
sequenceDiagram
    participant AG as session host
    participant HK as memory/lifecycle/session_hooks
    participant EN as 引擎（CortexDB / TinyHumans）
    participant JQ as memory jobs + ServiceSet::memory_queue

    AG->>HK: pre_turn：记 user + 取/刷记忆 pack
    AG->>AG: <memory> 块（仅新 transcript generation）+ TurnMemoryPack ephemeral
    AG->>HK: post_turn：记 reply/tool calls → ConversationTurnCommitted
    JQ->>EN: 异步消化 sources / jobs
    Note over AG: 引擎新内容要等新 transcript generation 才进 <memory> 块
```

**没有** ArchivistHook / archivist fork / `MEMORY.md` 写入（memory-v2 已退役）。

---

## 依赖约束（仍成立）

1. **记忆引擎不反向拉起聊天 turn**（ingest 是队列/worker，不是 `delegate` 回环）。
2. **Obsidian md 不作真源**；读记忆走 API/引擎，落盘走 **storage v2**。
3. **底层库不依赖** `web_chat` 编排细节（依赖方向：宿主 → vendor；crate 链由 CI 断言）。
4. 长任务用 **`orchestration/background_completions` + `running_subagents`** 或 async 子代理，不要假设 Supervisor「挂起让出 CPU」——父 turn 在等 tool_result。
5. **五本账的权威定义只有一处**：[ARCHITECTURE I.6](./ARCHITECTURE.md#i6-多份对话副本谁才是真相)（字母 A–E）。本系列其它文档只引用，不再各自编号。

---

## 源码阅读顺序（精简）

1. `app/src/services/chatService.ts`
2. `web_chat/ops/start_chat.rs` → `web_chat/runner.rs`（TurnRunner 接线）
3. `agent/session_host/runtime_session.rs`
4. `agent/tinyagents/{turn_middleware,context_wiring,live_harness}.rs`
5. `agent/subagent_host/`
6. `memory/lifecycle/session_hooks.rs` + `storage/mod.rs`
7. `sandbox/types.rs`

详细字段与中间件链 → [IMPLEMENTATION.md](./IMPLEMENTATION.md)；领域语义 → [ARCHITECTURE.md Part II](./ARCHITECTURE.md#part-ii--领域语义深潜)。

---

**核查方法（重要）**：源码仓 `vendor/*` 的本机 checkout **不等于** tip（垃圾提交把 submodule 指针指歪了）。对 vendor 的任何论断必须用 `git -C vendor/<name> show <tip-pin>:<path>`（submodule 的对象不在 superproject 里，直接 `git show <pin>:<path>` 会报 unknown revision）。tip pins：tinyagents `28cf21e3d9`、tinychannels `a1d0cfffc8`、tinymemory `54c08b4742`、tinycomputer `6fcd5f5302`、tinysecurity `0254d54d64`（见 [CHANGES_2026-12.md §5.3](./CHANGES_2026-12.md)）。
