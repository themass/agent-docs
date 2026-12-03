# OpenHuman 设计思想导读

> **版本**: 3.0 · 2026-12-03
> **源码基线**：OpenHuman `dd1077e9f5`（核查 2026-12-03；vendor 论断以 CHANGES §5.3 的 tip pin 为准）
> **阅读方式**：先读本导读（~40 分钟）→ [ARCHITECTURE.md Part I](./ARCHITECTURE.md#part-i--高层架构) → [IMPLEMENTATION.md](./IMPLEMENTATION.md)  
> **树形 / Transcript**：[JSONL_TRANSCRIPT_GUIDE.md](./JSONL_TRANSCRIPT_GUIDE.md)  
> **图解速览**：[diagrams/design-thinking-series.html](./diagrams/design-thinking-series.html)（浏览器打开；**该 HTML 本轮未更新**，见文末）  
> **写法标准 / Pi 对照 / 跨项目**：原文引的 `PROGRESSIVE_ARCH_DOC_METHODOLOGY.md`、`pi/docs/DESIGN_THINKING_SERIES.md`、`CROSS_AGENT_CONCEPT_MAP.md` 在本 docs 树里**已不存在**（链接坏死，故删去；不是 OpenHuman 源码里的文件）

> **本轮重写口径**：源码已从单包 `src/` 迁到 Cargo workspace（`crates/openhuman-core/src/` 等，`11a2b7969d` #6237）。turn 编排与循环的**本体在 vendored tinyagents**，host 只实现端口。

---

## 先建立一条运行路径

在打开 IMPLEMENTATION 图册之前，先把 **一次 chatSend** 的路径背下来：

```text
React chatSend
  → openhuman-rpc /rpc（channel_web_chat，立刻返回 request_id）
  → start_chat：注入扫描 + parse_mode(:183) → QueueDisposition(:209)
  → vendor TurnRunner.accept：串行 / 入队 / 取代 / fork（终态唯一）
  → thread_sessions(ctx) 复用会话宿主（Parallel 时 fork，不碰缓存）
  → OpenHumanSessionHost::turn → tinyagents harness loop
  → mpsc(256) → broadcast(512) → Socket text_delta / chat_done
```

**一句话记忆**：**RPC 只回凭证；正文走 Socket；编排归 web_chat（决策）+ TurnRunner（执行）；循环归 harness。**

---

## 第 1 步：先认识真实源码全景

**一句话**：OpenHuman 不是「React 套壳调 API」，而是 **呈现层 + 传输双通道 + web_chat 编排 + tinyagents harness + 记忆双通路**。

**为什么先看这里**：`crates/openhuman-core/src/core/`（运行框架，**无业务 turn**）与 43 个业务 `pub mod` 刻意分离；真正的 HTTP/Socket 服务器又在 **`crates/openhuman-rpc/`**。先认目录，才不会在错误层改 turn 逻辑。

### 目录地图

```text
openhuman/                          Cargo workspace（crates/openhuman-app 除外，自带 lockfile）
├── app/                            React：chatService、coreRpcClient、gatewayService
├── crates/openhuman-rpc/           /rpc + Socket.IO + SSE + auth + keyring（feature server）
├── crates/openhuman-core/src/      core/（框架）+ 43 个业务 mods
│   ├── web_chat/                   start_chat、TurnRunner 接线、progress 投影
│   ├── agent/                      session_host、tinyagents 适配、subagent_host、orchestration
│   ├── threads/                    对话 facade（真源在 vendor tinyagents-session）
│   ├── memory/                     宿主层（引擎 cortexdb/tinyhumans/none）
│   └── storage/                    单一 storage v2
├── crates/openhuman-{embed,tinyhumans,modules-linked,cli,tui}/
└── vendor/tiny*                    21 个 submodule（被直接链接，不是网状微服务）
```

| 层 | 职责 | 关键位置 |
|----|------|----------|
| **呈现** | UI、发 RPC、收 Socket | `app/src/` |
| **传输** | 路由、鉴权、桥接 | `crates/openhuman-rpc/` |
| **运行框架** | Controller 表、DomainSet、事件 | `crates/openhuman-core/src/core/` |
| **编排** | QueueMode 决策、会话缓存 | `web_chat/` |
| **运行时** | LLM + 工具循环 | vendor `tinyagents-harness` + `agent/` |
| **数据** | 短对话 + 长记忆 | `threads/`、`memory/`、`storage/` |

### 深潜

→ [ARCHITECTURE.md §I.0](./ARCHITECTURE.md#i0-总体框架一页纸)（**目录图唯一权威：I.0.1**）· [MODULES.md 第二篇](./MODULES.md)

---

## 第 2 步：编排 vs 执行

**一句话**：**`web_chat` 决定「这条消息怎么排队」**；**vendor `TurnRunner` + `harness` 决定「这一轮 turn 怎么跑完」**——与 Pi 的 AgentSession vs Agent Loop 同构。

**为什么先看这里**：QueueMode 五态在 `start_chat` 只做 **决策与映射**；取代/排队/取消/终态由 `TurnRunner` 执行。若误以为 harness 自己处理「第二条消息」，会看不懂 Steer / Interrupt 时序。

| | web_chat 编排 | TurnRunner + harness |
|--|---------------|-----------------|
| **职责** | 注入扫描、`parse_mode`/`disposition`、会话缓存、progress 投影 | per-thread 串行、队列模式、取消世代、回复落库、**唯一终态** |
| **入口** | `ops/start_chat.rs` | `web_chat/runner.rs` → `turn_host.rs` |
| **状态** | `ThreadSessions`（ctx slot）、`SessionEntry` | vendor in-flight 表 + `RunQueue` lanes |
| **类比 Pi** | AgentSession | Agent Loop |
| **类比 Codex** | `submission_loop` + 邮箱 | `run_turn` |

```mermaid
flowchart LR
    RPC[channel_web_chat] --> SC[start_chat 决策]
    SC --> TR[TurnRunner.accept]
    TR --> AG[OpenHumanSessionHost]
    AG --> HAR[harness loop（vendor）]
    HAR --> SOCK[Socket 事件]
```

### 深潜

→ [IMPLEMENTATION.md §1](./IMPLEMENTATION.md)（§1.1 总决策图就是这条边界的展开）· [ARCHITECTURE.md §I.6](./ARCHITECTURE.md#i6-多份对话副本谁才是真相)

---

## 第 3 步：一次聊天任务的双层结构

**一句话**：**外层** 是 `start_chat → TurnRunner → turn_host`（thread 级生命周期与缓存）；**内层** 是 harness 的单 turn LLM ↔ 工具往返。

**为什么先看这里**：Parallel 模式旁路会话缓存、Steer 在 iteration checkpoint 注入——都发生在这两层之间的边界上。

### 外层：`run_chat_task`

> **该函数已不存在**（`fn run_chat_task` 0 命中；旧代码块引用的 `web_chat/run_task.rs` 已删）。tip 的等价物：

```text
crates/openhuman-core/src/web_chat/ops/start_chat.rs
  · fork: bool —— true 时从 thread 历史快照建新宿主，
    绝不读写共享 thread_sessions（防并发 same-thread 互相踩）
  · parse_mode(:183) → wire QueueMode
  · disposition(:209–215) → tinyagents_harness::turn_runner::QueueDisposition

crates/openhuman-core/src/web_chat/turn_host.rs   // WebHost 端口：checkout 会话、跑 turn
crates/openhuman-core/src/web_chat/runner.rs      // 接 vendor TurnRunner
```

| 模式 | 外层行为 |
|------|----------|
| **默认 / Steer / Followup** | 复用 `thread_sessions(ctx)` 里的会话宿主 |
| **Parallel** | `fork: true`，历史快照 + 独立宿主，**禁止**碰共享缓存 |
| **Interrupt** | TurnRunner 取代旧 turn（旧轨 `chat_error`） |

### 内层：harness tool_loop

```text
harness loop（vendor tinyagents-harness）
  → before_model 链（prompt cache / compression / memory pack / plan mode…）
  → LLM 流式
  → tool_calls → CanonicalSharedToolAdapter → tool 中间件 → Tool::execute
  → 结果回注 → 直到无 tool 或撞 max_iterations
```

### 深潜

→ [ARCHITECTURE.md §I.0.2](./ARCHITECTURE.md#i02-一句话心智模型) · `agent/session_host/runtime_session.rs`

---

## 第 4 步：双通道依赖与装配

**一句话**：**JSON-RPC 受理**；**Socket.IO 推送正文**——两条通道必须分开想，不能指望 RPC 返回 assistant 文本。

**为什么先看这里**：前端 bug 里最常见的是「RPC 成功了但界面没字」——因为字在 Socket 上。

```mermaid
flowchart TB
    React -->|chatSend| Shell[openhuman-app 壳]
    Shell -->|JSON-RPC /rpc| RPC[openhuman-rpc]
    RPC -->|request_id| React
    RPC --> web_chat[start_chat]
    web_chat --> TR[TurnRunner]
    TR --> harness
    harness --> SIO[EVENT_BUS → Socket.IO]
    SIO --> React
```

| 通道 | 返回/推送 | 典型事件 |
|------|-----------|----------|
| **RPC** | `request_id`、错误码 | 受理成功 ≠ turn 完成 |
| **Socket** | 流式正文、生命周期 | `text_delta`（**不是** `chat_delta`）、`chat_done`、`chat_error` |
| **harness 内部** | turn 事件 | tool 开始/结束、审批 |

### 设计哲学（产品级）

| 原则 | 含义 |
|------|------|
| **RPC 受理 ≠ 完成** | 用户立刻拿到 `request_id`，用于关联 Socket |
| **core 无业务** | turn 逻辑只在 `crates/openhuman-core/src/` 的业务域；`core/` 只有框架 |
| **取消是 drop** | `CancellationToken` → drop future → `chat_error` |

### 深潜

→ [IMPLEMENTATION.md §4](./IMPLEMENTATION.md) · [ARCHITECTURE.md §I.1](./ARCHITECTURE.md#i1-产品定位与设计哲学)

---

## 第 5 步：工具调用经过中间件链

**一句话**：LLM 的 `tool_calls` 不直达文件系统，而是 **Registry → 审批中间件 → Tool::execute（按沙箱后端）→ 结果回注 harness**。

**为什么先看这里**：OpenHuman 是陪伴产品，**审批与可观测**与 Pi/Codex 同级重要；改工具可见性、改 block 策略都在这条链上。

```text
LLM tool_calls
  → CanonicalSharedToolAdapter（agent/tinyagents/tool_registration.rs）
  → 中间件链（ApprovalSecurity → CliRpcOnly → ToolPolicy → CredentialScrub）
  → Tool::execute_with_options（sandbox 后端决定在哪跑）
  → after_tool 逆序（cap / summarize / TokenJuice）
  → harness 消息列表 → 下一轮 LLM 或 turn 结束
```

| 阶段 | 产品含义 |
|------|----------|
| **review** | 用户点批准才执行（`approval_request` Socket） |
| **block** | 直接拒绝并回注模型（记进 `tools::registry::denials`） |
| **delegate** | 走多 Agent 轨（见第 9 步） |

### 深潜

→ [IMPLEMENTATION.md §2](./IMPLEMENTATION.md) · [ARCHITECTURE.md §I.11](./ARCHITECTURE.md#i11-沙箱--工具--网关协作)

---

## 第 6 步：事件流与 UI 投影

**一句话**：用户在 React 里看到的 **每一个字**，都来自 Socket 对 harness 流的 **投影**，不是 RPC 响应体。

**为什么先看这里**：调试时要同时开「RPC 日志」和「Socket 日志」；只看 RPC 会以为 turn 卡住。

### 典型 Socket 序

```text
（RPC 已返回 request_id）
inference_start        turn 开始
text_delta*            assistant 片段（旧文档写 chat_delta：tip 0 命中）
tool_call / tool_result 工具时间线
approval_request       需用户确认
run_mode_changed       Plan/Build 切换
thread_todos_changed   任务板（不是 task_board_updated）
chat_done              本 request_id 正常结束（唯一终态）
chat_error             取消 / 推理失败 / 预算超限
```

### 四层消息变换（与持久化对照）

```text
用户输入
  → start_chat 规范化（附件、注入扫描）
  → 会话宿主 turn 输入
  → harness API 消息形
  → transcript 落 storage v2（不再写 session_raw jsonl）
  → Socket 投影（UI 所见）
```

**权威顺序**：以 vendor `tinyagents-session` + `threads/` facade 为准；UI 是最后一层投影。

### 深潜

→ [IMPLEMENTATION.md §4](./IMPLEMENTATION.md) · [JSONL_TRANSCRIPT_GUIDE.md](./JSONL_TRANSCRIPT_GUIDE.md)

---

## 第 7 步：QueueMode 五态 — 同 thread 的「第二条消息」

**一句话**：OpenHuman 把 Pi 的 steer/follow-up **产品化**为显式 RPC 参数；**默认 Interrupt**（取消当前 turn），与 Grok Interjection（不 abort）相反。

**为什么先看这里**：五态决定 **动哪本账**（见第 8 步）、是否 cancel、是否旁路并发——是 OpenHuman 相对 Pi/Codex **最有产品特色**的一层。

### 源码定义

> 旧版本这里贴的是 `src/openhuman/agent/harness/run_queue/types.rs` 里的五态 `enum QueueMode`——**该文件在 tip 已删**（#6361），照抄会指到不存在的路径。tip 的定义分两层：

```text
wire（产品语义，五态同名）：
  vendor/tinychannels  crates/tinychannels-bus/src/web/types.rs:189   （@a1d0cfffc8）
  Interrupt / Steer / Followup / Collect / Parallel
  host 解析：web_chat/ops/start_chat.rs:183  parse_mode()

harness（受理行为，五态同名）：
  vendor/tinyagents  crates/tinyagents-harness/src/turn_runner/types.rs:194  （@28cf21e3d9）
  type QueueDisposition（Interrupt / Steer / Followup / Collect / Parallel）
  host 映射：web_chat/ops/start_chat.rs:209–215

另有两个**同名/近名但不同事**的枚举，别混：
  run_queue::QueueMode { OneAtATime, All }（pin types.rs:98）——每个安全边界取几条队列消息（host 用 All）
  threads/run_mode.rs 的 RunMode { Build, Plan }——per-thread 工具门控模式
```

### 五态对照（产品 × 实现 × Pi）

| 模式 | abort 当前 turn | 消息何时进模型 | 类比 Pi |
|------|-----------------|----------------|---------|
| **interrupt**（默认） | ✅ cancel | 新 turn 的 user | abort + 新 prompt |
| **steer** | ❌ | harness **下一 checkpoint** | `steeringQueue` |
| **collect** | ❌ | 同 steer，前缀「额外上下文」 | steer 变体 |
| **followup** | ❌ | **整段 turn 自然收尾后**再跑一轮 | `followUpQueue` |
| **parallel** | ❌ 旁路 | 独立 fork + 历史快照 | 独立 lane |

Steer 注入前缀：`[User steering message]: `（见 IMPLEMENTATION §1.4 时序图）。

### 决策流（简图）

```text
start_chat
  → 审批回复? → ApprovalGate 短路
  → parse_mode / disposition
  → parallel? → TurnRunner fork（不读写会话缓存）
  → steer/followup/collect + 该 thread 有主 turn? → RunQueue lane push，return queued
  → interrupt? → TurnRunner 取代旧 turn（cancel + drop）
  → TurnRunner.accept → turn_host → 会话宿主 turn
```

### 校正 / 易错点

| 误解 | 事实 |
|------|------|
| QueueMode 是 subagent | **同 thread 聊天车道**；委派走 `spawn_subagent` / `delegate_*` 轨（Part II） |
| Steer = 立刻打断工具 | 在 **harness iteration checkpoint** 注入，不破坏 pairing |
| Parallel 复用会话缓存 | **`fork: true`**，禁止碰共享缓存 |
| RPC 返回 queued 表示完成 | 只表示 **入队**；结束仍看 Socket |
| 按名字 grep `QueueMode` 就能改对 | tip 上 **两个** `QueueMode`（wire 五态 / run_queue 二态）+ `QueueDisposition` + `RunMode` |

### 深潜

→ [IMPLEMENTATION.md §1](./IMPLEMENTATION.md) · [MODULES.md §3.3](./MODULES.md) · [ARCHITECTURE.md §I.6](./ARCHITECTURE.md#i6-多份对话副本谁才是真相)

---

## 第 8 步：五本账与记忆双通路

**一句话**：**短时在 history/transcript**；**长效在 memory-v2 引擎**；QueueMode 改的是 **哪本账在动**，不是同一棵树上的节点类型。

**为什么先看这里**：长生命周期陪伴产品的核心是 **对话压缩 ≠ 长期记忆丢失**；compact 只动短时账，记忆 ingest 走另一通路。

### 五本账

> **唯一权威是 [ARCHITECTURE I.6](./ARCHITECTURE.md#i6-多份对话副本谁才是真相)（字母 A–E）**。本节只做导读式复述，不再另立字母（旧版本这里自设一套 A/B/E/V/T，与 ARCHITECTURE 冲突，已废弃）。

| 账（I.6 字母） | 一句话 | QueueMode 影响 |
|----|--------|----------------|
| **A 会话本** | `tinyagents_runtime::Session` history + vendor `tinyagents-session`，落 **storage v2** | Interrupt 换新；Parallel 快照后 append |
| **B 送模本** | harness working transcript（内存） | Steer/Collect 注入此层 |
| **C 屏幕本** | Socket 投影（`text_delta` 等），按 `request_id` 分轨 | 随 request 生命周期 |
| **D 长期本** | memory-v2 引擎（cortexdb / tinyhumans / none） | ingest 异步，非 steer 目标 |
| **E 控制面** | vendor `TurnRunner` in-flight + `RunQueue` lanes | 五态直接改这层 |

### 记忆双通路

```text
通路 A — 短时对话
  transcript / history → compact → 仍属对话语义

通路 B — 长效知识
  sources / jobs ingest → memory 引擎（CortexDB / TinyHumans）
    → pre_turn 记忆 pack → <memory> system 块（仅新 transcript generation）
    + TurnMemoryPack 以 ephemeral instruction 注入每次 model request
```

**校正**：对话 compact **不替代** 引擎库；后台 cron / `memory_queue` / inbound queues 可在用户无感知时更新长期知识。**MEMORY.md / PROFILE.md 注入已退役**（memory-v2）。

### 深潜

→ [JSONL_TRANSCRIPT_GUIDE.md](./JSONL_TRANSCRIPT_GUIDE.md) · [ARCHITECTURE.md §I.9 / II.4.1](./ARCHITECTURE.md#i9-记忆双通路短期对话-vs-长期知识库)

---

## 第 9 步：tinyagents 核心与产品边界

**一句话**：**turn 引擎在 vendored tinyagents harness**；OpenHuman 的价值在 **QueueMode、记忆、审批、陪伴产品层**，不在重写 loop。

**为什么先看这里**：改 loop 语义应优先查 tiny-* 与 harness；改「用户第二条消息怎么办」在 web_chat。

| 边界 | OpenHuman 职责 |
|------|------|
| **tinyagents** | harness 协议、turn_runner、run_queue、middleware、session |
| **Composio / MCP** | 外部工具与 OAuth |
| **多 Agent** | `spawn_subagent` / `delegate_<toolkit>` / Parallel / background completions |
| **Plan** | `RunMode{Build,Plan}` + `plan_mode_middleware`（per-thread 工具门控；与 Codex `ModeKind::Plan` 不是同一物） |
| **Flows / Skills** | 产品编排与 prompt 资产 |

### 与 Pi / Codex / Grok 一行对照

| 问题 | OpenHuman |
|------|-----------|
| 第二条消息默认行为 | **Interrupt**（cancel 重开） |
| 运行中改道 | **Steer**（checkpoint 注入） |
| turn 后再做 | **Followup**（harness 在自然收尾时取 lane） |
| 并发旁路 | **Parallel**（fork + 快照） |
| RPC vs 流 | **双通道**（Codex 是 SQ/EQ 单协议不同投影） |

### 深潜

→ [ARCHITECTURE.md Part II §II.4](./ARCHITECTURE.md#part-ii--领域语义深潜) · [PRODUCT.md](./PRODUCT.md) · [MODULES.md 第三篇 tiny-*](./MODULES.md)

---

## 阅读路径建议

```text
1. 本导读（运行路径 + QueueMode）
2. ARCHITECTURE Part I（图表与五本账权威）
3. IMPLEMENTATION（改代码图册，含时序图）
4. JSONL_TRANSCRIPT_GUIDE（五本账专题）
5. Part II（记忆 / Plan / 委派领域语义）
6. MODULES（目录索引）
```

## 按任务速查

| 我要… | 打开 |
|--------|------|
| 理解 chatSend 全链路 | 本导读「先建立一条运行路径」 |
| 改 QueueMode / Interrupt | IMPLEMENTATION §1 |
| 改审批 / 中间件 | IMPLEMENTATION §2 |
| 对接前端 Socket | IMPLEMENTATION §4 |
| 改记忆注入 | ARCHITECTURE Part II §4.1（memory-v2） |
| 改委派 | Part II §4.2–4.3 + IMPLEMENTATION §6 |

> **本轮未做**：`diagrams/design-thinking-series.html` 未同步（内嵌的仍是旧 `src/` 路径与 `chat_delta` 说法）；HTML 与本文冲突时以本文为准。

---

**核查方法（重要）**：源码仓 `vendor/*` 的本机 checkout **不等于** tip。对 vendor 的任何论断必须用 `git -C vendor/<name> show <tip-pin>:<path>`。tip pins：tinyagents `28cf21e3d9`、tinychannels `a1d0cfffc8`、tinymemory `54c08b4742`、tinycomputer `6fcd5f5302`、tinysecurity `0254d54d64`（见 [CHANGES_2026-12.md §5.3](./CHANGES_2026-12.md)）。
