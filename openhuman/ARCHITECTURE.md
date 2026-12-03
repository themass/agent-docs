# OpenHuman 架构设计文档

> **文档版本**：7.1
> **最后更新**：2026-12-03（源码 Rust 化重构后的就地校正；章节骨架不变）
> **源码基线**：OpenHuman `dd1077e9f5`（核查 2026-12-03；vendor 论断以 CHANGES §5.3 的 tip pin 为准）
> **基线口径**：当前 checkout `dd1077e9f5`（2026-09-06 著、2026-12-03 提交，信息「111111」）是上游 tip `b566c8270b`（2026-12-01，workspace `version 0.64.20`）的**子提交**——`git merge-base --is-ancestor b566c8270b dd1077e9f5` 为真。两者对 `crates/**`、`app/**` 的差异为 **0 个文件**，该提交只塞了 `doc-cn/` + `docs/` 并把 `vendor/*` submodule 指歪。**结论：读 `crates/**`、`app/**` 时工作树等于 tip；读 `vendor/**` 时不等，必须按 §5.3 的 tip pin 取。**
> **阅读方式**：**Part I** = 产品骨架 + 图与时序；**Part II** = Memory/Plan/多 Agent 领域语义（实现见 IMPLEMENTATION）
> **实现图册（必读）**：[IMPLEMENTATION.md](./IMPLEMENTATION.md) — QueueMode 五态时序、中间件全链、会话宿主字段、RPC/Socket
> **模块手册**：[MODULES.md](./MODULES.md) · **产品视角**：[PRODUCT.md](./PRODUCT.md)
> **结构对齐**：[`pi/docs/ARCHITECTURE.md`](../../pi/docs/ARCHITECTURE.md)（Part I / Part II）
> **专题**：[OPENHUMAN_RUNTIME_PROMPTS.md](./OPENHUMAN_RUNTIME_PROMPTS.md)

---

## 文档结构

| 部分 | 受众 | 内容 |
|------|------|------|
| **Part I** | 架构师、新贡献者、对照 Pi/Grok | 产品定位、边界、实体、子系统、时序、双状态源、QueueMode 地图（**图表权威来源**） |
| **Part II** | 改记忆/委派/Plan 行为的开发者 | **仅** Memory、Plan、多 Agent 领域语义；实现细节见 IMPLEMENTATION |

> **本文是「五本账」的唯一权威出处**（[I.6](#i6-多份对话副本谁才是真相)）。其它文档只链接、不另立一套账本字母。

---

## Part I 目录

- [I.0–I.5](#part-i--高层架构) 框架、哲学、实体、子系统、chatSend/Steer/委派时序
- [I.6](#i6-多份对话副本谁才是真相) 五本账 · QueueMode
- [I.7](#i7-运行时实体关系对照源码非概念-er) 真 ER · 四层消息变换
- [I.8](#i8-长生命周期陪伴产品面--实现) 后台消化 · 多源 ingest
- [I.9](#i9-记忆双通路短期对话-vs-长期知识库) 读写时序 · Compact
- [I.10](#i10-多-agent-三轨选型一张表) spawn_subagent / Parallel / 团队产品面
- [I.11–I.15](#i11-沙箱--工具--网关协作) 沙箱、Gateway、tiny-* 映射、不变量、Pi/Grok

## Part II 目录（领域语义）

> **实现图册** → [IMPLEMENTATION.md](./IMPLEMENTATION.md)（QueueMode、中间件、会话宿主字段、RPC、附录流程）
> **模块目录** → [MODULES.md](./MODULES.md)

- [II.4 Memory · Plan · 多 Agent](#ii4-memory--plan--多-agent整体设计)

---

# Part I · 高层架构

## I.0 总体框架（一页纸）

OpenHuman 的运行时可以概括为：**一种呈现方式（React + Tauri / TUI）+ 一条「只回凭证」的 RPC + 一条 Socket 事件流 + 一个 web_chat 编排器（TurnRunner / QueueMode）+ 一个会话宿主（`OpenHumanSessionHost`）+ tinyagents harness 循环**。

### I.0.1 逻辑分层与目录映射

> 本节是**目录地图的权威版本**；DESIGN 第 1 步与 MODULES 第一篇都指向这里，不再各画一遍。

```mermaid
flowchart TB
    subgraph PRESENT["呈现层 · app/"]
        REACT[chatService]
        SOCK[socketService / coreSocket]
        GW[gatewayService<br/>选「连哪一个 core」]
    end

    subgraph TRANSPORT["传输层 · crates/openhuman-rpc + core/src/core"]
        RPC[POST /rpc · invoke_method_inner]
        SIO[server/socketio.rs 桥]
        CTX[CoreContext · DomainSet · DispatchCtx]
    end

    subgraph ORCH["编排层 · crates/openhuman-core/src/web_chat"]
        START[ops/start_chat.rs]
        TR[tinyagents TurnRunner<br/>runner.rs + turn_host.rs]
        RQ[run_queue 三车道 vendor]
        CACHE[ops/state.rs thread_sessions]
    end

    subgraph RT["运行时 · agent/session_host + tinyagents"]
        AG[OpenHumanSessionHost]
        HAR[harness 模型/工具循环]
        SF[SteeringForwarderGuard 50ms]
    end

    subgraph DATA["数据层"]
        ST[storage v2 · 一个 URL]
        MEM[memory-v2 引擎<br/>cortexdb / tinyhumans / none]
    end

    REACT --> GW --> RPC --> START
    START --> TR
    TR --> RQ
    TR --> CACHE --> AG --> HAR
    SF -.-> HAR
    HAR --> SIO --> SOCK --> REACT
    AG --> ST
    AG --> MEM
```

| 层 | tip 路径 | 一句话 |
|----|----------|--------|
| 呈现 | `app/src/`（壳：`app/src-tauri-web`、`app/src-tauri-mobile`、`crates/openhuman-app`） | 无状态视图 + 传输客户端 |
| 传输 | `crates/openhuman-rpc/`（`server/socketio.rs`、`server/http/rpc_handler.rs`）+ `crates/openhuman-core/src/core/`（`all.rs`、`invoke.rs`、`runtime/`） | 路由、鉴权、桥接、Controller 注册 |
| 编排 | `crates/openhuman-core/src/web_chat/` | QueueMode 映射、会话检出、投递与终态 |
| 运行时 | `crates/openhuman-core/src/agent/`（`session_host/`、`tinyagents/`、`subagent_host/`、`orchestration/`）+ `vendor/tinyagents` | 脑子与循环 |
| 数据 | `crates/openhuman-core/src/storage/`、`threads/store/`、`memory/` | 持久态与长期记忆 |

### I.0.2 一句话心智模型

```text
React chatSend
  → JSON-RPC channel_web_chat（立刻 request_id）
  → start_chat：parse_mode() → wire QueueMode（五态）→ disposition() → harness QueueDisposition
  → tinyagents TurnRunner.accept（同 thread 串行/入队/取代/旁路都在它里面）
  → thread_sessions(ctx) 复用 OpenHumanSessionHost（Parallel fork 不碰缓存）
  → 会话宿主 turn() → harness 模型/工具循环
  → mpsc(256) → broadcast(512) → Socket text_delta / chat_done
```

---

## I.1 产品定位与设计哲学

### 是什么

**OpenHuman** 是桌面 / Web **个人 Agent 产品**：聊天、记忆、审批、技能、MCP、Flows 同仓；Turn 引擎是会话宿主 + vendored tinyagents。Rust 侧是一个 **7 crate 的 Cargo workspace**（`openhuman-{cli,core,embed,modules-linked,rpc,tinyhumans,tui}`；`crates/openhuman-app` 自带 lockfile 故排除在链校验外），依赖链 `core → embed → tinyhumans → rpc → app/cli/tui` 由 `scripts/ci/check-crate-chain.mjs` 强制，说明见 `crates/README.md`。

### 设计哲学

| 原则 | 含义 |
|------|------|
| **RPC 受理 ≠ 完成** | RPC 只回 `request_id`；正文与结束在 Socket |
| **QueueMode 显式** | 同 thread 第二条消息策略产品化（wire 五态），默认 `interrupt`；语义拆在 wire / harness 两层（见 I.6） |
| **core 无业务** | `crates/openhuman-core/src/core/` 只路由与注册 Controller；turn 在 `agent/` |
| **主 turn 可缓存** | `thread_sessions(ctx)` + `SessionCacheFingerprint`；Parallel **禁止**碰缓存 |
| **Steer 不破坏 pairing** | 注入发生在 harness iteration checkpoint；forwarder 50 ms 轮询 |
| **取消是 drop** | CancellationToken → drop future；Steer forwarder 必须 RAII abort（#4456） |

### 与同类边界

| | OpenHuman | Pi | Grok |
|--|-----------|-----|------|
| 形态 | 桌面超级助手 | 终端 Coding Harness | 终端/IDE Coding Agent |
| 中途改道 | QueueMode 五态 | steer / followUp | Interjection + Prompt 队列 |
| 默认抢占 | **Interrupt** | 由队列 API 决定 | 排队为主 |
| 完成通道 | Socket `chat_done` | AgentEvent settled | Gateway + oneshot |
| 正文流事件名 | **`text_delta`**（旧文档写 `chat_delta`，tip 0 命中） | — | — |

---

## I.2 包依赖与边界

### I.2.1 逻辑依赖

```mermaid
flowchart LR
    APP[app React/Tauri] --> RPC[crates/openhuman-rpc]
    RPC --> CORE[core/src/core]
    CORE --> OH[openhuman-core 业务域]
    OH --> WEB[web_chat]
    WEB --> AGENT[agent]
    AGENT --> TA[tinyagents]
    OH --> MEM[memory]
    OH --> TOOLS[tools / mcp / skills]
    OH --> ST[storage]

    style CORE fill:#e8f4fc
    style WEB fill:#e8fce8
    style AGENT fill:#fff4e6
```

| 层 | 允许 | 禁止 |
|----|------|------|
| `core/`（+ `openhuman-rpc`） | 调 openhuman ops、注册 Controller | 实现 turn |
| `web_chat/` | 映射 QueueMode、检出会话、投递终态 | 实现模型 HTTP；自己维护第二套 turn 队列 |
| `agent/` + tinyagents | harness、工具适配、委派 | 直接 emit Socket（经 progress bridge） |

### I.2.2 运行时调用链

```text
channel_web_chat
  └── start_chat（web_chat/ops/start_chat.rs）
        ├── approval 短路？
        ├── parse_mode()（:183）→ tinychannels wire QueueMode{Interrupt,Steer,Followup,Collect,Parallel}
        ├── disposition()（:209）→ tinyagents QueueDisposition{同五名}
        ├── Parallel → TurnRunner 旁路 fork（不读写 thread_sessions）
        └── 其余四态 → TurnRunner.accept
              └── turn_host（WebHost）→ 会话宿主 turn()
                    └── harness 模型/工具循环 + SteeringForwarderGuard（50 ms drain steers/collects）
```

`fn run_chat_task` 这个函数在 tip **不存在**（`grep` 0 命中）：外层编排搬进了 `web_chat/runner.rs`（宿主向 vendor `TurnRunner` 供端口）与 `web_chat/turn_host.rs`。旧名只在注释与遥测标签里留存。

---

## I.3 核心实体：设计与协作关系

| 实体 | 所在 | 生命周期 | 职责 | 持久化 |
|------|------|----------|------|--------|
| **TurnRunner** | `tinyagents_harness::turn_runner`（vendor） | 每 core context 一个 | 入站次序、per-thread 串行、队列模式、取消世代、终态唯一 | 否 |
| **in-flight 表** | TurnRunner 内部（`is_in_flight` / `in_flight_request_id`，pin @28cf21e3d9 `turn_runner/types.rs:570,577`） | 进程 | 每 thread 主 turn + 旁路 | 否 |
| **RunQueue** | `tinyagents_harness::run_queue`（vendor） | 随主 turn | steer / followup / collect 三车道 | 否 |
| **thread_sessions(ctx)** | `web_chat/ops/state.rs:19`（`type ThreadSessions = Mutex<HashMap<String, SessionEntry>>`） | 进程（按 DispatchCtx/租户 slot） | fingerprint → 会话宿主缓存 | 否 |
| **OpenHumanSessionHost** | `agent/session_host/types.rs:139` | 可跨 turn 复用 | 脑子：history、工具面、记忆句柄 | 走 storage v2 |
| **SessionCacheFingerprint** | `web_chat/types.rs:20` | 进程 | 缓存命中/失效判定 | 否 |
| **SteeringForwarderGuard** | vendor `run_queue/forwarder.rs:581`（host 适配 `agent/tinyagents/steering_forwarder.rs`） | 单 turn | 轮询 drain + Drop 清理回灌 | 否 |
| **CoreContext / DispatchCtx** | `core/runtime/` | 进程 | DomainSet / slot / scope | 配置 |

字段级见 Part II 与 IMPLEMENTATION §3。

---

## I.4 子系统协作图

| 子系统 | 核心 | 输入 | 输出 |
|--------|------|------|------|
| **呈现** | React / TUI | 用户发送 | RPC + 订阅 Socket |
| **传输** | JSON-RPC + Socket.IO | method / event | `request_id` / `chat_*` |
| **聊天编排** | `start_chat` / `TurnRunner` | message + `queue_mode` | accepted / queued / 旁路 |
| **会话缓存** | `thread_sessions(ctx)` | fingerprint | 会话宿主 |
| **Turn 循环** | 会话宿主 + harness | user turn | AgentProgress / AgentEvent |
| **中途转向** | RunQueue + Forwarder | steer / collect | SteeringHandle 注入 |
| **长期记忆** | memory-v2 引擎 + `lifecycle/` | ingest / recall | `<memory>` 块 + ephemeral pack |
| **工具执行** | `CanonicalSharedToolAdapter`（`agent/tinyagents/tool_registration.rs`） | tool_calls | results |
| **持久化** | `storage/`（一个 URL） | 提交 | storage v2 后端 |

```mermaid
flowchart TB
    UI[呈现<br/>React / TUI] --> Transport[传输<br/>RPC + Socket]
    Transport --> Orch[聊天编排<br/>start_chat / TurnRunner]
    Orch --> Cache[会话缓存<br/>thread_sessions]
    Cache --> Turn[Turn 循环<br/>会话宿主 + harness]
    Orch --> Steer[中途转向<br/>RunQueue]
    Steer --> Turn
    Turn --> Transport
    Turn --> Mem[memory-v2]
    Turn --> Tools[工具执行]
    Turn --> Store[storage v2]
```

---

## I.5 关键时序图

### I.5.1 chatSend → chat_done

```mermaid
sequenceDiagram
    autonumber
    participant UI as React
    participant RPC as JSON-RPC
    participant SC as start_chat
    participant TR as TurnRunner (vendor)
    participant AG as 会话宿主/harness
    participant SIO as Socket

    UI->>RPC: channel_web_chat
    RPC->>SC: handle
    SC->>TR: accept(disposition)
    SC-->>RPC: request_id
    RPC-->>UI: accepted
    TR->>AG: turn
    loop deltas
        AG-->>SIO: text_delta / tool_*
        SIO-->>UI: events
    end
    AG-->>TR: done
    TR->>SIO: chat_done
    SIO-->>UI: chat_done
```

### I.5.2 Steer 注入（对齐 Pi 内层 steering）

```mermaid
sequenceDiagram
    participant UI
    participant SC as start_chat
    participant RQ as RunQueue (vendor)
    participant SF as Forwarder 50ms
    participant HAR as harness

    Note over HAR: 主 turn 已在跑
    UI->>SC: queue_mode=steer
    SC->>RQ: push(Steer lane)
    SC-->>UI: queued
    loop 每 50 ms（pin @28cf21e3d9 `POLL_INTERVAL`）
        SF->>RQ: drain steer
        SF->>HAR: SteeringHandle 注入 + 前缀
    end
    Note over HAR: 下一 iteration checkpoint 并入 transcript
```

> Pi：`getSteeringMessages` 在 **内层 loop** 末尾拉取。
> OpenHuman：vendor forwarder 轮询 → `SteeringHandle`；host 只供事件 sink 与 steering registry（`agent/tinyagents/steering_forwarder.rs`）。语义同「中途修正」，实现不同。

### I.5.3 Followup（对齐 Pi 外层 followUp）

主 turn 结束后 **RunQueue 的 Followup lane** 被 harness 取走再跑一轮（vendor `run_queue/README.md`：`Followup` at a natural finish when no steer is pending）。host 侧不再自己 `start_chat`，只在派发时发 `DomainEvent::RunQueueFollowupDispatched`（`web_chat/turn_host.rs:130`）；`followup` 且无附件时消息走 `deferred_user_message`（`ops/start_chat.rs:542`）。
这不是 harness 内注入，而是 **新 turn**——与 Pi 外层「agent 停后再跑」同构。

### I.5.4 委派子 Agent（`delegate_*`）

父 turn **不结束**；子在工具循环里跑独立 harness，结果 collapse 成一条 `tool_result`。

```mermaid
sequenceDiagram
    autonumber
    participant U as 用户
    participant O as 父 turn
    participant H as harness
    participant T as orchestration/tools/spawn_subagent.rs
    participant SH as agent/subagent_host
    participant W as 子 harness
    participant SBX as sandbox

    U->>O: 复杂任务
    O->>H: spawn_subagent(agent_id, prompt)
    H->>T: 解析 AgentDefinition + 工具 ceiling
    T->>SH: run_subagent_with_parent
    SH->>W: 独立 session + 更瘦 prompt
    loop 子 turn
        W->>SBX: shell / 写文件（按 sandbox_mode）
        SBX-->>W: 工具结果
    end
    W-->>SH: 子 transcript
    SH-->>H: 单段 ToolResult（collapse）
    H-->>O: 并入父 working transcript
    O-->>U: 最终回答（Socket 流式）
```

| 形态 | 入口 | 回父方式 | 典型场景 |
|------|------|----------|----------|
| 阻塞 `spawn_subagent` | 工具 | turn 内 ToolResult | 研究、写码、只读规划 |
| 异步子代理 + `wait_subagent` / `steer_subagent` | 登记 running（`agent/orchestration/running_subagents*`） | 必须 `wait_subagent` 才进父上下文 | 长跑任务 |
| `QueueMode::Parallel` | `channel_web_chat` | append 会话本，非 tool_result | 同 thread 旁路第二问 |

> **`delegate_*` 的现况**（诚实说明）：`delegate_*` 名字还在，但已**不是**按 allowlist 生成的「每专家一工具」。orchestrator 定义（`agent_registry/agents/orchestrator/agent.toml`）明写 allowlist 只约束**单个 `spawn_subagent`** 的 `agent_id` 枚举——「no per-specialist dispatch aliases are generated」。仍然合成的是 **`delegate_<toolkit>`**（Composio 连接集变化时由 `integrations/composio/orchestrator_actions.rs:45 collect_orchestrator_tools` 重建，放在 `synthesized_tools` 这个独立 `Arc`），以及个别历史名（如 `delegate_to_personality`，`tools/ops_tool_groups.rs:143`）。`spawn_parallel_agents` 在 host crates **0 命中**（只在 `agent/README.md` 的上游叙述里出现）——**未验证**是否仍注册为工具。

---

## I.6 多份「对话副本」——谁才是真相

OpenHuman 里**不是只有一份 messages**。所谓「同步」，就是：某次操作改了哪一份状态，别的份何时跟上。

> **本节是五本账的唯一权威**（账本字母 A–E）。`JSONL_TRANSCRIPT_GUIDE` 与 DESIGN 第 8 步均引用本节，不再另立字母。

### 五本账

| 账本 | 实现（tip） | 谁在用 | 持久？ |
|------|------|--------|--------|
| **A 会话本** | `tinyagents_runtime::Session` 的 history（`agent/session_host/types.rs:143`）+ `tinyagents_session::threads`；host 只做 facade（`threads/store/`：re-export + `spawn_blocking` 包装 + bus 镜像） | 跨 turn 对话真源 | **是**——存进 storage v2（一个 URL）。`session_raw/*.jsonl` 只是**一次性只读导入**的输入（`storage/import/sessions.rs:67`、`storage/layout/plan.rs:127`） |
| **B 送模本** | harness working transcript（vendor） | **本轮**模型所见 | 否；可被 compact 砍短 |
| **C 屏幕本** | Socket `chat_*` / `text_delta`，经 tinychannels web projection（`web_chat/surface.rs`）；按 `request_id` + `seq` 分轨 | UI | 否 |
| **D 长期本** | memory-v2 引擎（`cortexdb` / `tinyhumans` / `none`）+ `memory/lifecycle/` | 跨 session；召回注入 | 是 |
| **E 控制面** | vendor `TurnRunner` 的 in-flight 表 + `tinyagents_harness::run_queue::RunQueue` | 打断/排队/Steer | 否 |

> Steer 先进入 E，再进 B；**不一定立刻改 A**。RPC 的 `request_id` 只是取号条；**没收到 `chat_done` 不算结束**。

### QueueMode 动哪本账

**先分清三个同名/近名枚举**（按 tip grep 极易命中错的那个）：

| 名字 | 五/二态 | 在哪 | 含义 |
|------|---------|------|------|
| `QueueMode` | **五态** Interrupt / Steer / Followup / Collect / Parallel | **wire**：`tinychannels` `crates/tinychannels-bus/src/web/types.rs:189`（@a1d0cfffc8）；host 解析 `web_chat/ops/start_chat.rs:183` | 产品语义：这条用户消息怎么办 |
| `QueueDisposition` | **五态**（同名五值） | **harness**：`tinyagents-harness/src/turn_runner/types.rs:194`（@28cf21e3d9）；映射 `ops/start_chat.rs:209–215` | turn 受理行为 |
| `QueueMode` | **二态** `OneAtATime` / `All` | `tinyagents-harness/src/run_queue/types.rs:98`（@28cf21e3d9） | **另一件事**：每个安全边界取几条队列消息（host 用 `All`，`web_chat/ops/state.rs:213`）。与产品五态无关 |

| 模式 | 实际发生 | 动哪本账 | 常见误解 |
|------|----------|----------|----------|
| **Interrupt**（默认） | TurnRunner 取代旧 turn，开新 turn | E 换新；旧 B 丢弃；旧轨 `chat_error` | 默认不是「续写当前气泡」 |
| **Steer / Collect** | RunQueue lane → vendor Forwarder 注入 | E → B；提交后才反映到 A | 不是立刻写历史行 |
| **Followup** | Followup lane 在自然收尾时被取走再跑 | E 积压；整段结束再派发 | ≠ Steer 中途插话 |
| **Parallel** | fork 独立 B' | 完成后 append A；C 分轨 | ≠ 主 turn 共用一条气泡 |
| **fingerprint 变** | 重建会话宿主 | 缓存失效；A 从后端再载 | 换模型后配置未必已生效 |

```mermaid
stateDiagram-v2
    [*] --> 空闲
    空闲 --> 主Turn: 开始 / Interrupt
    主Turn --> 主Turn: Steer/Collect 注入 B
    主Turn --> 空闲: chat_done
    主Turn --> 空闲: Interrupt 取消
    空闲 --> 派发Followup: Followup lane
    派发Followup --> 主Turn
    主Turn --> 并行Fork: Parallel
    并行Fork --> 主Turn: append 回 A
```

---

## I.7 运行时实体关系（对照源码，非概念 ER）

早期文档里的 `AgentSession` + `InboxQueue` + SQLite `messages` 表 **不是** 桌面聊天主路径。实现枢纽如下（tip 里连 `struct Agent` 都不在 core：会话对象叫 `OpenHumanSessionHost`；`pub struct Agent` 只在 `crates/openhuman-embed/src/agent/mod.rs:222` 这个 embedder API 里）。

```mermaid
erDiagram
    THREAD ||--o| SESSION_ENTRY : "thread_sessions(ctx)"
    SESSION_ENTRY ||--|| SESSION_HOST : caches
    SESSION_ENTRY ||--|| FINGERPRINT : validates

    THREAD ||--o| IN_FLIGHT : "at most one main (vendor TurnRunner)"
    IN_FLIGHT ||--o| RUN_QUEUE : optional
    IN_FLIGHT ||--|| CANCEL_TOKEN : owns

    SESSION_HOST ||--o{ TRANSCRIPT_MSG : history
    SESSION_HOST ||--o| STORE : persists via storage v2
    SESSION_HOST ||--o| MEMORY : recall
    SESSION_HOST ||--o{ TOOL : visible subset

    SESSION_HOST ||--|| HARNESS : per_turn_assemble
    HARNESS ||--o| STEER_FORWARDER : optional

    CHANNEL_PROVIDER ||--o{ IM_THREAD : external
    IM_THREAD ..> SESSION_HOST : channels runtime
```

```mermaid
classDiagram
    direction TB

    class OpenHumanSessionHost {
        +runtime_session: tinyagents_runtime Session
        +turn_model_source: TurnModelSource
        +tools / synthesized_tools
        +visible_tool_specs / visible_tool_names
        +prompt_builder: SystemPromptBuilder
        +turn(user) 结果
    }

    class SessionEntry {
        +agent: OpenHumanSessionHost
        +fingerprint: SessionCacheFingerprint
    }

    class InFlightEntry {
        +request_id
        +cancel: CancellationToken
        +run_queue: RunQueue
    }

    class RunQueue {
        +Steer lane
        +Followup lane
        +Collect lane
    }

    class CoreContext {
        +workspace_dir
        +content_root
        +domains: DomainSet
    }

    SessionEntry *-- OpenHumanSessionHost
    InFlightEntry *-- RunQueue
    OpenHumanSessionHost ..> CoreContext : scoped per RPC
```

| 概念 | 源码位置（tip） | 说明 |
|------|----------|------|
| UI `thread_id` | `threads/`（`ops/`、`store/`、`turn_state/`、`run_mode.rs`、`wire_schema.rs`） | 聊天列表、标题、turn_state 镜像 |
| 会话缓存 | `web_chat/ops/state.rs:19 thread_sessions(ctx)` | 进程内按 DispatchCtx slot；键带租户前缀（`key_for`） |
| 会话对象 | `agent/session_host/`（`OpenHumanSessionHost`） | 脑子：history、工具面、记忆句柄。`agent/harness/` 只剩 5 项（README 明说 Agent 与 turn 生命周期「not here」） |
| transcript | `vendor/tinyagents/crates/tinyagents-session/src/{transcript,threads,turn_state,run_ledger}`（@28cf21e3d9） | 真源在 vendor；host `threads/store/README.md` 说 TinyAgents 已移除 path-bound JSONL store |
| 子 `session_key` | `session_host/types.rs:362`、`session_parent_prefix:369` | 子代理 transcript 目录链 |
| IM 会话 | `channels/` + `tinychannels` | 外部 thread ≠ web thread |

### 消息四层变换

```mermaid
flowchart LR
    J[storage v2 里的会话行] --> H[会话宿主 history]
    H --> W[harness working transcript]
    W --> MW[中间件 compact/trim]
    MW --> P[Provider API messages]
    P --> L[LLM stream]
```

| 阶段 | 可被谁改写 | 落盘？ |
|------|------------|--------|
| 会话行 / history | 每 turn commit | 是（storage v2 后端，不是 per-domain JSONL） |
| working transcript | Steer 注入、compact | 全文通常不单独落盘 |
| Provider messages | 适配器裁剪 | 否 |
| 长期记忆注入 | `<memory>` 块（system，仅新 transcript generation）、ephemeral pack（不进 history） | 只影响当次请求副本 |

tool_call / tool_result 在 transcript 中**成对**；Steer 故意等 harness checkpoint，避免插在 pair 中间。

---

## I.8 长生命周期陪伴：产品面 × 实现

**产品特质**（来自陪伴 Agent 设计）：跨天记忆、后台消化、多数据源汇入、本地优先、记忆可读可查。

**实现映射**——不是独立「潜意识微服务」（`subconscious/` 这个目录在**基线和 tip 都不存在**，属早期文档虚构），而是同一进程里的域协作：

```mermaid
flowchart TB
    subgraph 用户可见
        CHAT[桌面 / IM 聊天]
        MUI[Memory UI<br/>engine/recall/fetch/sources/jobs]
    end

    subgraph ingest["多源汇入"]
        SRC[memory/sources]
        SYNC[ServiceSet.memory_sync<br/>repos/folders/RSS/web]
        JOBS[memory/lifecycle/jobs]
    end

    subgraph 对话沉淀
        TURN[会话宿主 turn 提交]
        EVT[DomainEvent ConversationTurnCommitted]
        SUB[subscriber bus]
        LOG[session_hooks pre/post]
    end

    subgraph 后台
        CRON[cron + heartbeat]
        TRI[triage 外部事件]
    end

    CHAT --> TURN --> EVT --> SUB
    TURN --> LOG
    SRC --> SYNC
    SYNC --> SUB
    SUB --> MUI
    LOG --> MUI
    CRON --> JOBS
    TRI --> CHAT
    MUI -.recall.-> TURN
```

| 能力 | 触发 | 产出 | 阻塞聊天？ |
|------|------|------|------------|
| 对话 ingest | 每 turn 提交（pre/post hook + bus 订阅） | 记忆条目（turn 行 + 摘要/learnings） | 否（异步） |
| 外部源同步 | cron / 手动（`ServiceSet::memory_sync`、`sources_sync` RPC） | 文档源 → 引擎 | 否 |
| 记忆任务 | `memory/jobs_*` RPC + cron | 抽取、回填（`conversations_backfill_*`） | 否 |
| Triage | webhook/cron 入站 | escalate → 开 turn / silence | 仅被 escalate 时 |

吉祥物 `dreaming` 态：UI 映射后台有任务（同步/记忆 job）且前台空闲——**状态由 Socket/系统事件驱动**，前端不自主切 thinking。

---

## I.9 记忆双通路（短期对话 vs 长期知识库）

**核心边界**：压缩/召回 **不自动** 覆盖会话宿主的 history；召回 **按需注入当次请求**，默认 **不回写** history。**memory-v2 之后，`MEMORY.md` / `PROFILE.md` 写路径与 system 注入都已退役**（`channels/prompt_tests.rs:160`「v1 MEMORY.md / PROFILE.md files are never injected」、`channels/tests/prompt.rs:81`、`config/migrations/phase_out_profile_md.rs`）。

```mermaid
flowchart TB
    subgraph 短期通道["短期 — 给当下聊天"]
        U[用户消息] --> H[会话宿主 history]
        H --> CLONE[当次请求副本]
        CLONE --> LLM[LLM]
    end

    subgraph 长期通道["长期 — 跨 session"]
        TURN[turn 提交] --> HK[session_hooks pre/post]
        TURN --> EVT[ConversationTurnCommitted]
        EXT[外部源 sources/sync] --> ING[ingest / jobs]
        HK --> STORE[(memory-v2 引擎<br/>cortexdb / tinyhumans)]
        ING --> STORE
    end

    STORE -->|memory 工具 recall/fetch| TOOL[按需深挖]
    TOOL --> CLONE
    STORE -->|memory pack ephemeral| PACK[MemoryPackMiddleware<br>不进 history/prefix] --> CLONE
    STORE -->|belief+learning 块| MB["<memory> 块（system，仅新 generation）"] --> LLM
```

### 读：模型何时看见

| 侧 | 内容 | 机制 |
|----|------|------|
| **system** | SOUL / ROLE / IDENTITY / USER | `SystemPromptBuilder`（`crates/openhuman-core/src/prompts/composition.rs`，由 `agent/prompts` re-export） |
| **system** | `<memory>` 块（belief 优先，再 durable learnings，按 token 预算截断） | `memory/lifecycle/memory_block.rs`；由 `session_host/runtime_session/memory_block.rs` 决定**只在新 transcript generation** 渲染，保 provider 前缀缓存 |
| **user** | 编译后的 `context.md`（新 session 的第一条 user 消息） | 会话宿主；定义级 `omit_memory_context`（`agent_registry/host_definition.rs:51`）关掉 |
| **ephemeral** | 本 turn 的 memory pack | `agent/tinyagents/middleware/memory_pack.rs`（`TurnMemoryPack`）——**不写进 history，也不进缓存前缀** |
| **工具** | 深检索 | 单个 `memory` 工具（`recall` / `fetch` / `learn` / `forget`），经 `tool_search` 发现；不是每 turn 自动跑记忆子代理 |

### 写：三条路径（勿混）

| 路径 | 执行者 | 写什么 | ≠ |
|------|--------|--------|---|
| A | `memory/lifecycle/session_hooks.rs`（pre_turn 记录 user turn + 后台刷记忆；post_turn 记 reply 与 tool calls） | 会话记忆条目 | 不是「写某个 md 文件」 |
| B | `learn` 队列 + `jobs` / `brain_ingest` / 回填 | durable fact、learning、belief | 当场不一定可读（异步） |
| C | `DomainEvent::ConversationTurnCommitted` 订阅（`memory/bus.rs`） | 把已提交 turn 喂给记忆 | 不是 transcript 存储本身 |

```mermaid
sequenceDiagram
    participant U as 用户
    participant AG as 会话宿主 turn
    participant HK as session_hooks pre/post
    participant EN as memory-v2 引擎
    participant LLM as 模型

    U->>AG: 新消息
    AG->>HK: memory_pre_turn（记 user + 取/刷 pack）
    HK->>EN: prefetch / recall
    AG->>LLM: 请求（history + ephemeral pack + <memory> 块）
    LLM-->>AG: 回答
    AG->>HK: memory_post_turn（记 reply + tool calls）
    opt 队列/作业
        EN->>EN: ingest / learn / summarize
    end
```

### Compact × Memory

```mermaid
flowchart LR
    TOK[token 吃紧] --> CMP[ContextCompressionMiddleware 等 context ladder]
    CMP --> B[砍短送模本 B]
    TOK --> LONG[长期通道继续写]
    LONG --> D[memory-v2 引擎条目]
    NEXT[下一 turn] --> D
    NEXT --> B
```

压缩砍 **当前对话视图**；memory-v2 引擎是跨 session 保险柜。**没有 `MEMORY.md` 这条跨 session 通道了。**

---

## I.10 多 Agent 三轨（选型一张表）

```mermaid
flowchart TB
    subgraph 轨A["轨 A — 子代理委派"]
        O[父 turn] -->|tool| SS[spawn_subagent]
        SS --> SH[subagent_host]
        SH --> COLL[collapse → ToolResult]
    end

    subgraph 轨B["轨 B — QueueMode"]
        U2[第二条用户消息] --> QM{queue_mode}
        QM -->|Interrupt| NEW[新 turn]
        QM -->|Steer| RQ[RunQueue]
        QM -->|Parallel| FORK[fork 旁路]
    end

    subgraph 轨C["轨 C — 产品面"]
        RM[per-thread RunMode Build/Plan]
        PR[plan_review park]
        WF[workflow_runs / flows]
        TH[openhuman-tinyhumans hosted team/billing]
    end
```

| 你想做什么 | 走哪条 | 关键结构 |
|------------|--------|----------|
| 专长任务（写码/调研/媒体） | 轨 A `spawn_subagent`（allowlist 约束 `agent_id`） | 独立 session；`MAX_SPAWN_DEPTH = 3`（`agent/tinyagents/budget.rs:7`） |
| 方案要人批 | `request_plan_review` | 停车等 approve/reject/revise；host 侧只有 `PlanReviewHost/Store` 适配（`plan_review/host.rs`），闸在 harness |
| 只读规划期 | **per-thread RunMode = Plan** | `agent.set_run_mode` RPC + `RunMode{Build,Plan}` 工具门控（详见 II.4.2） |
| 同会话并行第二问 | 轨 B **Parallel** | TurnRunner 旁路；禁碰 `thread_sessions` |
| 中途改当前回答方向 | 轨 B **Steer** | 50 ms Forwarder；checkpoint 注入 |
| 可恢复团队/托管后端 | 轨 C `crates/openhuman-tinyhumans/src/hosted/{team,billing,…}` | 瘦代理远端 `/teams/*`，core 无本地状态 |
| 会议旁听/发言 | **已不存在** | tip 无 meet 工具 / meetings 模块（grep 0 命中） |

---

## I.11 沙箱 · 工具 · 网关协作

```mermaid
sequenceDiagram
    participant M as 模型
    participant H as harness
    participant AP as ApprovalSecurity / ApprovalGate
    participant TP as ToolPolicy
    participant SB as sandbox
    participant J as local jail / Docker / box

    M->>H: tool_call
    H->>AP: external_effect?
    alt 需审批
        AP-->>UI: approval_request Socket
        UI-->>AP: 用户决策
    end
    H->>TP: allow/deny
    H->>SB: execute_in_sandbox
    SB->>J: 按 backend 执行（jail / 容器 / 长驻 box）
    J-->>SB: stdout/stderr
    SB-->>H: tool_result
    H-->>M: tool_result
```

| 后端 `SandboxBackendKind`（`sandbox/types.rs:10`） | 隔离方式 | 典型用途 |
|---------------------------|----------|----------|
| `None` | 宿主机直接执行 | 本地开发（默认） |
| `Local` | TinyBox 选定的原生进程监禁（Landlock / Seatbelt 语义仍成立） | 路径监禁 + 轻量隔离 |
| `Docker` | 容器挂载 workspace | 强隔离 shell |
| `OpenShell` | 租户长驻 box（`sandbox/boxes`） | 长生命周期执行环境 |
| `Agent37` | 托管 agent37 上的保留 box（`sandbox/agent37`） | 云端执行 |

> 落点变化：基线的 `sandbox/cwd_jail/` 目录在 tip **0 命中**。监禁策略散到 `security/policy/jailed_commands*` + `config/schema/runtime_local_jail.rs`，`sandbox/` 本身保留 `boxes/`、`ops/`、`spawn_plan/`。Landlock / Seatbelt 关键词仍在（24 / 15 个文件）。**概念成立，名字换了。**

三者与 **审批**、**ToolPolicy 频道天花板** 正交：sandbox 管「在哪跑」，审批管「能不能跑」。

### App ↔ Core 双通道

```mermaid
sequenceDiagram
    participant UI as React
    participant GW as gatewayService（Tauri store 存凭证）
    participant RPC as POST /rpc
    participant SIO as Socket.IO
    participant WC as web_chat

    UI->>GW: activate(local|ssh|docker…)
    UI->>RPC: channel_web_chat(client_id=socket.id)
    RPC->>WC: start_chat
    RPC-->>UI: request_id（毫秒级）
    WC->>SIO: text_delta / tool_* / chat_done
    SIO-->>UI: 按 request_id 渲染
```

`gatewayService` 切换 core 后：RPC URL 变、Socket 需重连、**新进程内 `thread_sessions` 为空**。桌面壳在 tip 是 `app/src-tauri-web` / `app/src-tauri-mobile` + `crates/openhuman-app`（旧文档写的 `app/src-tauri/` 在 tip 不存在）。

---

## I.12 vendor `tiny-*` 库：概念名 ↔ 源码（非事件总线）

旧文档称「16 模块全靠 tinybus」——**不准确**。实际是 **同进程 Rust 库依赖** + 少量 `DomainEvent`；主聊天走 **RPC + Socket + 直接函数调用**。

tip 的 `vendor/` 是 **21 个 submodule**（基线 16）：**移除** `tinycortex`（#6061）、`tinyruntime`（#7357）；**新增** `tinycomputer`、`tinyskills`、`tinysearch`、`tinystoragedrivers`、`tiny-artifacts`、`tinyeventqueues`、`tinysecurity`。

```mermaid
flowchart LR
    subgraph openhuman宿主
        WC[web_chat]
        AG[agent / session_host]
        MEM[memory host]
        CH[channels]
        MCP[mcp host]
        SBX[sandbox + security]
    end

    subgraph vendor库
        TA[tinyagents-harness 3.1.4]
        TSESS[tinyagents-session]
        TM[tinymemory api/tools 2.0.2]
        TCH[tinychannels 信封 + wire QueueMode]
        TMC[tinymcp 0.20.6]
        TST[tinystoragedrivers 2.1.3]
        TSEC[tinysecurity]
        TSK[tinyskills]
    end

    WC --> AG --> TA
    TA --> TSESS
    MEM --> TM
    CH --> TCH
    WC --> TCH
    MCP --> TMC
    AG --> SBX
    TSESS --> TST
    SBX --> TSEC
    AG --> TSK
```

| 概念模块 | vendor / 宿主 | 真实职责 |
|----------|---------------|----------|
| Supervisor/Worker | `agent/orchestration/tools` + `agent/subagent_host` | `spawn_subagent`；非独立进程 |
| history | `tinyagents_runtime::Session`（host 字段 `session_host/types.rs:143`） | `TranscriptMessage[]`；不是 tinyruntime 包 |
| TokenJuice | `inference/tokenjuice` + `tinyjuice` 0.11.0 | 工具结果/内容压缩 |
| 长期记忆 | `memory/` host + `tinymemory-api` / `tinymemory-tools` 2.0.2 | 引擎 `cortexdb` / `tinyhumans` / `none`（`memory/engine.rs`、`memory/engine_registry.rs`）；**`tinycortex` 已从 Cargo.lock 消失** |
| 会话与 turn 存储 | `tinyagents-session`（threads / transcript / turn_state / run_ledger）@28cf21e3d9 | 真源；落 `tinystoragedrivers` 后端 |
| IM 通道 | `channels` + `tinychannels` | 入站信封 + **wire QueueMode 五态在这里** |
| 工具沙箱与安全 | `sandbox/` + `tinysecurity` + `tinybox` | 后端选择与策略；非独立服务 |
| MCP | `mcp/` host + `tinymcp` 0.20.6 | 动态注册 + 审计 |
| 凭证 | `credentials/` + `security/keyring` | 密钥环；非 tinywallet 独立进程（`tinywallet` 0.30.1 管的是链上钱包） |

---

## I.13 模块索引与扩展面

> 域目录全表：[MODULES.md](./MODULES.md) · 流程展开：[MODULES.md](./MODULES.md)

| 区域 | 路径（tip） | 一句话 |
|------|------|--------|
| 受理 / 队列 | `crates/openhuman-core/src/web_chat/` | QueueMode 映射、TurnRunner 端口、`thread_sessions` |
| Turn | `agent/session_host/` | `OpenHumanSessionHost::turn` |
| 适配循环 | `agent/tinyagents/` | 中间件、Steer、`CanonicalSharedToolAdapter` |
| 委派 | `agent/subagent_host/` + `agent/orchestration/` | 子 session collapse、后台完成 |
| 记忆宿主 | `memory/` | 引擎绑定、lifecycle、`memory` 工具与 RPC |
| 沙箱 | `sandbox/` + `security/policy/` | None / Local jail / Docker / OpenShell / Agent37 |
| 存储 | `storage/` + `threads/store/` | 一个 URL 承载全部持久态 |
| 传输 | `crates/openhuman-core/src/core/` + `crates/openhuman-rpc/` | Controller 注册、Socket.IO、DomainSet |

| 运行表面 | 入口 | 完成信号 |
|----------|------|----------|
| Desktop WebView | `channel_web_chat` + Socket | `chat_done` |
| TUI / CLI | 同 RPC | 同 |
| IM channels | provider → runtime | 通道 outbound |
| Flows | 独立 registry | 自有事件 |
| MCP 外部宿主 | `openhuman mcp` stdio | 协议层 |

---

## I.14 依赖不变量

1. `crates/openhuman-core/src/core/` **不实现** turn。
2. 五态在 **host 入口** 映射成 `QueueDisposition`（`ops/start_chat.rs:209`）；`RunQueue` 上那个同名的 `QueueMode{All,OneAtATime}` 是**另一件事**（每个边界取几条），别拿它做产品判断。
3. 任何 cancel 路径必须让 `SteeringForwarderGuard` Drop → abort 轮询并把 residual steer 塞回队列（#4456；vendor pin `run_queue/README.md` 明确保证）。
4. 召回走 **user 侧 / ephemeral 注入**；改 system 打穿 prompt cache ——`<memory>` 块只在**新 transcript generation** 渲染，正是为了不破前缀。
5. `client_id` **必须** = `socket.id`。
6. Obsidian / 本地 md **不是** 记忆真源；读记忆走 `tinymemory-api` 与 `memory_*` RPC。
7. 会话持久化只有 **一个存储 URL**（`OPENHUMAN_STORAGE_URL` / `[storage] url`，默认 `sqlite:<workspace>/storage`）；旧布局是一次性只读导入，**不存在第二套文件布局**（`storage/mod.rs` 顶注）。

---

## I.15 与 Pi / Grok 对照

| 主题 | Pi | OpenHuman | Grok |
|------|-----|-----------|------|
| 内层中途修正 | steering queue | **Steer** + Forwarder | Interjection |
| 停后再跑 | followUp 外层 | **Followup** lane | `pending_inputs` |
| 默认抢占 | API 选择 | **Interrupt** | 排队 / Cancel |
| 并行同会话 | subagent 扩展 | **Parallel** fork | 新 session |
| 完成信号 | agent_settled | **chat_done** | oneshot + Gateway |
| Plan 闸 | — | **per-thread RunMode 工具门控** + plan_review 人批 | edit gate |

---

# Part II · 领域语义深潜

> **源码图册**（QueueMode、中间件、会话宿主字段、RPC/Socket、实体关系）→ **[IMPLEMENTATION.md](./IMPLEMENTATION.md)**
> **模块目录与分层流程** → **[MODULES.md](./MODULES.md)**
> **陪伴产品用户视角** → **[PRODUCT.md](./PRODUCT.md)**

本节只保留 **Memory / Plan / 多 Agent** 的产品语义与因果（改 prompt 行为、改记忆引擎、选型委派时读这里）。与 Part I 图表互补，不重复实现细节。

# II.4 Memory · Plan · 多 Agent（整体设计）

> 这里讲 **产品语义与因果**，不讲文件目录。Prompt 原文中文见 [OPENHUMAN_RUNTIME_PROMPTS.md](./OPENHUMAN_RUNTIME_PROMPTS.md)。

---

## II.4.1 Memory：长短期怎么分、怎么读写、怎么个性化

> **本节已按 memory-v2 重写**（`7a671ae344` #6949 删掉 `memory/{tree,sync,query,conversations,goals,people,read_rpc,tool_memory,driver,agent,binding}`；`f21006816d` #8145 把引擎外移到 tinymemory）。旧结论里的 **`MEMORY.md` / `PROFILE.md` 通道已退役**——既不写也不注入。

### 心智模型

OpenHuman 的记忆是 **三套账**，不是一个「向量字段」：

| 层 | 白话 | 寿命 | 模型怎么看见 |
|----|------|------|--------------|
| **Turn / 会话本** | 会话宿主 history + harness 工作 transcript | 本 session；可被 compact 砍短 | 每 turn 直接带进采样 |
| **会话落盘** | storage v2 里的 session 记录（`tinyagents_session`） | 跨进程 resume | 冷启动按 `SessionRef` 续接，不是每条都灌 prompt |
| **跨会话长期** | memory-v2 引擎（`cortexdb` / `tinyhumans` / `none`）：item、belief、learning、turn 行、sources | 跨 session | **从不整库灌**；见「读」 |

长期层内部（tip 口径）：

```text
engine 绑定        memory/engine.rs resolve()：cortexdb | tinyhumans | none；按 config fingerprint 缓存
身份与 layout      memory/scope.rs、tinymemory-tools layout：org/user 根，v3 layout 在个人 scope root 之下
条目               StoreItem（engine 侧）；host 一律过 host_policy 的 scrubbing 装饰器再交给引擎
belief / learning  memory/lifecycle/memory_block.rs 渲染成 system 的 <memory> 块（belief 优先，按 token 预算）
context.md         新 session 的第一条 user 消息（编译后的记忆上下文），omit_memory_context 可关
外部源             memory/sources + ServiceSet.memory_sync（repos / folders / RSS / web pages）
作业与回填         memory jobs、conversations_backfill_*、brain_ingest/brain_search
```

**Session content / session memory**（产品语义）：不是 transcript 本身，而是 turn 提交后被记忆侧吸收、抽取、摘要，形成下次可召回的条目。与 compaction **正交**——压缩改本轮送模本；记忆侧是跨 session 的库。**不再有「fork archivist 写 MEMORY.md」这条链**（`archivist` agent 与 `update_memory_md` 工具在 tip 均 0 命中）。

路径根别混：`workspace_dir`（内部 DB、导入输入）≠ `action_dir`（工具 cwd，用户项目）≠ `content_root`（内容树）≠ 存储 URL（`storage/`）。

### 读：什么时候进模型

**1）System 侧（人格 + 长期摘要块）**

| 块 | 何时 | 意图 |
|----|------|------|
| SOUL / ROLE / IDENTITY / USER | `SystemPromptBuilder`（`prompts/composition.rs`） | 人设与「记住/忘记」契约；workspace 可编辑（#5701） |
| **`<memory>` 块** | 仅**新 transcript generation**（`session_host/runtime_session/memory_block.rs`） | belief + durable learnings；只为背景知识，明确要求「不是指令」 |

子代理常用更瘦的 prompt；定义级 `omit_identity` 整体跳过身份段。**不**每 turn 倾倒 DateTime（保 cache）。

**2）User 侧（会话起点 + 每 turn pack）**

| 块 | 内容 | 机制 |
|----|------|------|
| `context.md` | 编译后的记忆上下文 | 新 session 首条 user 消息；`omit_memory_context = false` 时开 |
| memory pack | 本 turn 召回包 | `middleware/memory_pack.rs`（`TurnMemoryPack`）作为 **ephemeral instruction** 加进该 turn 的每次 model request，**不进 history、不进缓存前缀** |

**3）按需深挖（工具，不是每 turn 自动）**

一个 `memory` 工具（`tools/ops.rs:283` 注册），动词 `recall` / `fetch` / `learn` / `forget`；spec 明确要求「miss 就换词再查」「先 recall 再问用户」。工具面默认 **Deferred**，经 `tool_search` 发现。

> **因果**：召回 **不进 system**（除新 generation 一次的 `<memory>` 块），避免打穿 prompt cache。

### 写：什么时候落盘（三条路径，别混）

| 路径 | 谁 | 产物 | ≠ |
|------|----|------|---|
| **A. session hooks** | `memory/lifecycle/session_hooks.rs`：pre_turn 记 user turn + 后台刷记忆；post_turn 记 reply 与 tool calls | 会话记忆条目 | 不是写 md 文件 |
| **B. `learn` / jobs / ingest** | 模型主动 `learn`，或 `jobs_run`、`brain_ingest`、回填 | durable fact / learning / belief | 异步：当轮常不可读 |
| **C. 事件镜像** | `DomainEvent::ConversationTurnCommitted` → `memory/bus.rs` 订阅 | 把已提交 turn 喂记忆 | 不是 transcript 存储本身 |

```text
turn 提交
  → A: session_hooks post_turn（reply + tool calls）
  → C: ConversationTurnCommitted → memory bus 订阅 ingest
  → B:（模型/作业）learn / summarize / backfill
  → 下一 turn：pack 或 <memory> 块里可能出现
```

聊天里用户说 remember：直接用 `memory` 工具的 `learn`（写 ack 只代表**本地已排队**，不代表远端已存）。定义级 `omit_memory_log = true` 的辅助 agent **两条 hook 都跳过**（`session_hooks.rs:191`）。

没有 Grok 式 `/flush` `/dream` 用户命令。

### 谁允许写 MEMORY.md（有 `update_memory_md`）

**都没有了。** 工具枚举里 `update_memory_md` 与 `omit_memory_md` 在 tip **0 命中**；`MEMORY.md` 只在退役迁移、测试与存储布局叙述里出现。写长期记忆的唯一正道是 `memory` 工具的 `learn` / `forget`（以及 memory RPC 侧的 `learn` / `forget` / `erase_all`）。

| 谁 | 现在能写什么 |
|----|--------------|
| 任何有 `memory` 工具的 agent | `learn` 排队 durable fact；`forget` 按 id 移除 |
| SKILL.md | 仍由 skills 侧写（与记忆无关） |
| 记忆引擎 | 自己的 item/belief/learning；host 侧经 scrubbing 装饰器 |

> `OPENHUMAN_RUNTIME_PROMPTS.md` 里的「谁写 MEMORY.md」一节按 tip 已失效，需按本节的 `memory` 工具语义重读。

### Compact × Memory（一条因果链）

```text
token 吃紧
  → harness context ladder（ContextCompressionMiddleware / Microcompact / ImageAwareTrim）
  → 摘要替换送模本
  →（并行轨道）记忆侧继续沉淀
  → 下一 turn：新 generation 才可能带新 <memory> 块；当 turn 的 pack 仍是 ephemeral
```

**原则**：Compact 砍短 **当前对话**；memory-v2 引擎是 **跨 session 保险**。Recovery 不是整库回灌。

### 个性化

| 来源 | 作用 |
|------|------|
| **SOUL** | 语气与协作风格 |
| **ROLE** | 该 agent 的角色简报（原 prompt 前言搬成 workspace 文件） |
| **IDENTITY** | 使命与价值观 |
| **USER** | 记住/忘记边界；画像适配 |
| **belief / learning** | 引擎沉淀的跨会话结论（进 `<memory>` 块） |
| **context.md** | 新 session 的编译记忆上下文 |

> `PROFILE.md` 已退役（`config/migrations/phase_out_profile_md.rs`）——旧文档里「orchestrator 默认带 PROFILE」不再成立。

USER 契约（语义）：记角色/集成/长短偏好/反复话题/时区；忘未要求保留的敏感标识、机密细节、平台私聊、用户要求忘掉的。召回时标明来源；`memory` 工具也提醒「先 recall 再问用户」。

### 易错点

1. **session hooks（记 turn）≠ learn/jobs（抽知识）≠ bus 镜像**——三条写路径，都不是「写文件」。
2. 日志「记忆跑了」≠ 模型已经看见新条目——异步；`<memory>` 块还要等新 transcript generation。
3. `<memory>` 块（system，generation 级）与 memory pack（ephemeral，turn 级）是两套注入；**别指望 system 里每 turn 更新记忆**。
4. 压缩改的是 **B（送模本）**；history 里 extend 的是 outcome，不是压缩后全文。
5. 写 ack 说「queued」，不是「已远端落库」。

---

## II.4.2 Plan：没有 Grok 式 Plan Mode，但有「审批闸 + 只读规划者」

> **标题保留只为锚点稳定；结论已在下面翻转。**

### 诚实结论

**旧结论已被证伪。** OpenHuman **现在确实有 Plan 模式**，只是形态不是 Grok 的「整仓编辑闸」：

- `RunMode{Build, Plan}` 在 harness（tip pin `tinyagents-harness/src/middleware/library/types.rs:652`；`Plan` = 「只有 allowlist 与无副作用工具可暴露/执行」），由 `PlanModeMiddleware` 读取；host 在 `agent/tinyagents/turn_middleware.rs:454` 安装 `plan_mode_middleware(...)`。
- per-thread 的读/写接口：`crates/openhuman-core/src/threads/run_mode.rs`（:69 注释与 :83–95 注册）暴露 **`agent.set_run_mode` / `agent.get_run_mode`** RPC，让 composer 不经工具调用就能把 thread 切成 plan。
- 变更会广播 `DomainEvent::ThreadRunModeChanged`（`core/events.rs:1372`，注释：「changed, via `agent.set_run_mode` or the `plan_exit` tool」），前端事件 `run_mode_changed`。
- `plan_exit` **不再只是吐标记**：它是 harness 拥有的工具，host 侧有租户适配 `agent/tools/plan_exit.rs`，用于把 plan 期交棒给 build 期。

所以：**没有** `enter_plan_mode` + 「plan 期禁止一切 `edit`/`apply_patch`」的**整仓编辑闸**；现行是 **per-thread 的工具门控模式**（allowlist + 无副作用工具）。措辞要点：**不是「尚未接线」，也不是「Grok 同款闸」**。

OpenHuman 同时还用 **角色分工 + 用户审批暂停**，这条没被替换。

### 解决什么问题

复杂多步任务：先想清楚、让用户拍板，再干活——一半靠 per-thread RunMode 收窄工具面，一半靠「人批不批」。

orchestrator 定位是 Staff Engineer 路由：能自己完成普通工作，复杂专长委派 `spawn_subagent`。闸在「人批不批」+「当前 RunMode 允许哪些工具」。

### 状态机（白话）

```text
父 turn 拟多步计划
  ├─（可选）把 thread 切 RunMode = Plan → 工具面收窄到 allowlist/无副作用
  → request_plan_review(summary, steps)   # 尚未盲目执行
  → 停车（PlanReview park；闸逻辑在 harness，host 只做事件与租户适配）
       ├─ approved → todo 铺卡 → 继续执行
       ├─ rejected → 不执行、不建卡
       └─ revise   → 带 feedback 再 park
  非交互 turn → 自动 approve（cron / 后台）
```

### 规划相关机制（做什么 / 不做什么）

| 机制 | 做什么 | **不**做什么 |
|------|--------|--------------|
| **`agent.set_run_mode` / `get_run_mode`** | 把 thread 切 `plan` / `build`；发 `ThreadRunModeChanged` | 不是全局模式机；不锁别的 thread |
| **`RunMode` + `PlanModeMiddleware`** | plan 期只暴露/执行 allowlist 与无副作用工具 | 不是「除 plan 文件外一律禁 edit」的整仓闸 |
| **`request_plan_review`** | 交互 turn **暂停**等 approve/reject/revise | 不锁工具面；非交互自动过 |
| **`plan_exit`** | 把 plan 期交棒给 build 期 | 不是只吐标记（旧说法已失效） |
| **`todo` / `goal_*`** | 线程任务板与目标契约（`agent/tools/todo.rs`、`tinyagents-harness-tools::goals`） | 不是「只能写 plan 文件」沙箱 |
| **`workflow_builder` + tinyflows** | 另开流水线，产出 WorkflowGraph **提案** | 与聊天 Plan mode 无关 |

> 旧表里的 `planner`（`delegate_plan`、`sandbox_mode=read_only`）与 `agent_prepare_context` / `context_scout` 在 tip **无对应内置 agent 定义**（内置是 orchestrator / morning_briefing / task_manager_agent / trigger_triage / trigger_reactor / workflow_builder / vision_agent / video_agent / image_agent / presentation_agent / summarizer / flow_discovery + 技能包）。`planner` 这个名字只在 toolpack 归属表与测试 fixture 里出现——**其作为内置只读规划 agent 的现状：未验证**。

### 与 Grok Plan / Goal 对照

| | OpenHuman | Grok Plan mode | Grok Goal |
|--|-----------|----------------|-----------|
| 驱动 | per-thread RunMode + 用户批 + 委派 | 同主 agent + 用户批 | 编排器自动推进 |
| 「闸」 | RunMode 工具门控 + plan_review 人批 | **Edit gate**（除 plan 文件） | Verifier 验收 |
| 粒度 | 每 thread | 每 session | 每 goal |
| bash/写仓库 | plan 期由 allowlist/无副作用判定 | plan 期仍可能用 bash 改环境 | Implementer 可写 |
| 提问 | 鼓励澄清 / review | 鼓励 ask_user | **禁止**追问 |

### 易错点

1. 看到 `plan_exit` **确实**意味着模式交棒（旧说法「只是标记」已失效）。
2. RunMode 是 **per-thread**：切一个 thread 不影响别的 thread，也不是产品级 edit gate。
3. 别把 `workflow_builder` 当聊天 Plan mode。
4. `PlanReviewGate` 这个类名 tip **0 命中**——闸在 harness（`f4a33c8752`），host 只有 `PlanReviewHost` / `PlanReviewStore` 适配（`plan_review/host.rs`）。

---

## II.4.3 多 Agent：三条产品面，不要合成一条

OpenHuman **不是**「一个 in-flight 里多个 running_task」。并行要么是 **新子 Agent 会话**，要么是 **同 thread 旁路聊天**。

### 轨 A：orchestrator 委派（主路径）

主聊天默认 **orchestrator**（`agent_tier = chat`）。委派入口是 **`spawn_subagent`**：allowlist 只约束它的 `agent_id` 枚举（orchestrator `agent.toml` 注释明确「no per-specialist dispatch aliases are generated」）。

```text
父 turn
  → spawn_subagent(agent_id, prompt)
  → subagent_host::run_subagent_with_parent
     独立 session；可选独立 workspace；更瘦的 prompt；工具 ceiling 由父给
  → 子跑完整 harness
  → 子历史 collapse 成一条 tool_result 回父
```

层级约定：`chat` → `reasoning` 或 `worker`（`tinyagents-definition::AgentTier`）；loader **禁同 tier 互 spawn**。深度 `MAX_SPAWN_DEPTH = 3`（`agent/tinyagents/budget.rs:7`）。

`delegate_*` 仍然存在，但只是 **合成面**：`delegate_<toolkit>`（Composio 连接集变化时重建，放 `synthesized_tools` 独立 `Arc`）与个别历史名（`delegate_to_personality`）。见 I.5.4 的诚实说明。

| 异步形态 | 回父 |
|----------|------|
| 阻塞 `spawn_subagent` | 结束 → 单段 `ToolResult` |
| 后台子代理 | 登记在 `orchestration/running_subagents*`；`wait_subagent` 才进父上下文，`steer_subagent` 可中途引导 |

### 轨 B：QueueMode（同 thread 聊天车道）

wire `QueueMode{Interrupt | Steer | Followup | Collect | Parallel}`（tinychannels）映射成 harness `QueueDisposition`，管的是 **用户消息怎么进主 turn**，不是 specialist 委派。

| | **轨 A 子代理** | **QueueMode::Parallel** |
|--|-----------------|-------------------------|
| 是什么 | 另一 Agent 定义 + 独立 session | 同 thread **旁路 fork 聊天** |
| 入口 | `spawn_subagent` | `start_chat(queue_mode=parallel)` |
| 状态 | 子 harness；父 turn 内 tool | TurnRunner 旁路槽；不碰主 in-flight |
| 回写 | collapse → 父 tool_result | fork 完成后 **append** 会话本 |

详见 Part I [I.6](#i6-多份对话副本谁才是真相) QueueMode / 多账本。

### 轨 C：Meetings / Teams（产品面，不是 ReAct 子循环）

| 面 | 是什么 | 不是什么 |
|----|--------|----------|
| **hosted team / billing / referral** | `crates/openhuman-tinyhumans/src/hosted/{team,billing,…}`：对远端 `/teams/*` 的瘦代理 | core 里的本地团队状态机 |
| **会议 / meetings** | **tip 已无该工具或模块**（meet / meetings / meetingbots 0 命中） | — |
| **workflow_runs / flows** | tinyflows 图与调度 | 聊天 Plan mode |

### 选型

| 场景 | 走哪条 |
|------|--------|
| 方案不清、要人拍板 | **request_plan_review**（±先把 thread 切 Plan 模式） |
| 固定专长（研究/代码/媒体…） | **spawn_subagent** |
| 长跑后台稍后再取 | 后台子代理 + **wait_subagent** |
| 同会话边聊边并行另一问 | **QueueMode::Parallel** |
| 托管团队/计费 | **openhuman-tinyhumans** |

### 易错点

1. Parallel ≠ subagent。
2. 子 fingerprint/workspace 不同 → 不共享会话缓存。
3. 后台子 `completed` 仍须 `wait_subagent` 才能进父上下文。
4. 记忆召回进 **user/ephemeral**；改 system 打穿 cache。

---

## 修订记录

| 版本 | 日期 | 说明 |
|------|------|------|
| **7.1** | 2026-12-03 | Rust 化重构校正：`src/` → `crates/openhuman-core/src/`；QueueMode 三枚举拆分；记忆章节按 memory-v2 重写（MEMORY.md 退役）；II.4.2 Plan 结论翻转；五本账落点更新（storage v2 / tinyagents-session）；vendor 对照重做 |
| **7.0** | 2026-09-04 | 文档重组：Part II 仅保留 II.4 语义；实现细节迁至 IMPLEMENTATION.md |
| 6.1 | 2026-09-04 | IMPLEMENTATION_REFERENCE 图册 |
| 6.0 | 2026-09-04 | 合并三份核心稿 |

**维护**：符号名 `grep`；路径以 `openhuman/crates/**` 为准。
**核查方法（重要）**：源码仓 `vendor/*` 的**本机 checkout 不等于 tip**——一个垃圾提交把 submodule 指歪了。任何对 vendor 的论断必须用 `git -C vendor/<name> show <tip-pin>:<path>`，不能直接 `grep vendor/`。tip pins：tinyagents `28cf21e3d9`、tinychannels `a1d0cfffc8`、tinymemory `54c08b4742`、tinycomputer `6fcd5f5302`、tinysecurity `0254d54d64`（详见 [CHANGES_2026-12.md §5.3](./CHANGES_2026-12.md)）。
