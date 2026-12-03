# OpenHuman 产品架构（长生命周期陪伴）

> **版本**：4.0 · 2026-12-03（源码 Rust 化 + memory-v2 后的就地校正；章节骨架不变）  
> **源码基线**：OpenHuman `dd1077e9f5`（核查 2026-12-03；vendor 论断以 CHANGES §5.3 的 tip pin 为准）  
> **定位**：陪伴型产品的 **为什么** 与 **用户可感知行为**；实现见 [ARCHITECTURE.md](./ARCHITECTURE.md) · [IMPLEMENTATION.md](./IMPLEMENTATION.md) · [MODULES.md](./MODULES.md)。

---

## 1. 产品是什么

OpenHuman 是 **本地优先** 的个人 Agent：不只回答一次问题，而是 **跨天记住你**、在后台消化邮件/聊天/文档、用 memory-v2 引擎（CortexDB / TinyHumans）沉淀，并在桌面与 IM 上持续在场。

| 特质 | 用户可感知 | 实现锚点（源码） |
|------|------------|------------------|
| 长生命周期 | 昨天聊过的偏好今天仍记得 | memory-v2 引擎召回（`<memory>` 块 + ephemeral pack） |
| 陪伴在场 | 吉祥物状态、通知、托盘 | Socket 事件 → `mascotService` |
| 后台思考 | 空闲时同步邮件、后台整理 | `cron/` + `memory/sources` + 记忆 jobs（旧 `subconscious` 模块名 tip 0 命中） |
| 多源记忆 | 不只聊天，还有 Gmail/Slack | `memory/sources` ingest |
| 可委派 | 复杂事先规划再写码 | `spawn_subagent` / 合成 `delegate_*` + **Plan 模式**（`RunMode{Build,Plan}`） |
| 隐私本地 | 数据在 workspace，非纯云会话 | `workspace_dir` / vault |

**架构范式（实现）**：双通路记忆（短时 transcript（storage v2）vs 长效 memory-v2 引擎）+ orchestrator 委派 + 异步 ingest — 见 [ARCHITECTURE §I.9](./ARCHITECTURE.md#i9-记忆双通路短期对话-vs-长期知识库)。

---

## 2. 用户眼里的一条消息（端到端）

```mermaid
sequenceDiagram
    autonumber
    participant U as 用户
    participant UI as 桌面 UI
    participant RPC as JSON-RPC
    participant WC as web_chat
    participant AG as Agent
    participant MEM as 记忆
    participant SIO as Socket

    U->>UI: 发送
    UI->>UI: mascot → thinking
    UI->>RPC: channel_web_chat
    RPC-->>UI: request_id（立刻返回）
    RPC->>WC: start_chat / QueueMode 决策
    WC->>AG: turn
    AG->>MEM: pre_turn：取/刷记忆 pack
    MEM-->>AG: <memory> system 块 + ephemeral pack
    loop 流式
        AG-->>SIO: text_delta / tool_*
        SIO-->>UI: 更新气泡
    end
    AG-->>SIO: chat_done
    SIO-->>UI: mascot → idle
    Note over AG,MEM: 异步记忆 jobs / sources ingest（不阻塞 UI）
```

**关键**：UI `await` RPC **拿不到回答**；回答只在 Socket 上。第二条消息默认 **Interrupt** 打断上一轮，不是自动排队续写。

---

## 3. UI 表现层：Backend-Driven

前端 **无业务真源**：不持久化 transcript、不跑推理。路径：`app/`（非旧稿 `ui/`）。

```mermaid
stateDiagram-v2
    [*] --> idle
    idle --> listening: 语音 PTT / 唤醒
    listening --> thinking: 已送 RPC
    thinking --> talking: TTS 播放
    thinking --> idle: chat_done
    talking --> idle: 播报结束
    idle --> dreaming: 后台同步/潜意识且前台空闲
    dreaming --> idle: 后台任务减少
    thinking --> surprised: 高优先级通知
    surprised --> idle
```

| 状态 | 典型驱动事件 |
|------|----------------|
| thinking | `inference_start`、工具进行中 |
| talking | TTS + viseme 帧 |
| dreaming | 后台同步 / 记忆 jobs 活跃（**该状态名在 tip 前端未验证**；产品叙事保留） |
| surprised | 紧急通知、审批待处理 |

约束：**状态只能由内核事件改**，前端不自行从 idle 切 thinking。

---

## 4. 通信：双通道，不是「总线包办一切」

| 通道 | 承载 | 特点 |
|------|------|------|
| **JSON-RPC** `POST /rpc` | 命令、设置、**聊天受理** | `channel_web_chat` 只回 `request_id` |
| **Socket.IO** | 流式正文、工具时间线、审批 | `client_id` = `socket.id` |

```mermaid
flowchart LR
    UI[React] -->|命令| RPC[/rpc]
    UI -->|订阅| SIO[Socket.IO]
    RPC --> CORE[openhuman-rpc → core 分发]
    CORE --> OH[openhuman 域]
    OH --> SIO
    SIO --> UI
```

**Gateway**（Tauri）：切换「连哪个 core」（本机 / 远程 URL / Docker / SSH）。切换后 RPC 基址变、Socket 重连、对方进程内会话缓存为空。

---

## 5. Agent 编排：一个脑子，三种并行语义

```mermaid
flowchart TB
    O[orchestrator 主聊天]

    O --> D[delegate_* 子会话<br/>工具内 harness]
    O --> Q[QueueMode<br/>同 thread 用户消息策略]
    O --> P[flows / background completions<br/>产品级任务图]

    D --> R[结果 collapse 回父 tool_result]
    Q --> I[Interrupt / Steer / Parallel…]
    P --> L[storage v2 可恢复]
```

| 场景 | 用哪种 | 用户可见现象 |
|------|--------|----------------|
| 「帮我调研并写总结」 | `spawn_subagent`（或 packed 技能面的 `delegate_<toolkit>`） | 主聊天气泡内出现工具时间线 |
| 边等回答边问另一个问题 | `queue_mode=parallel` | **两条** request_id 流并行 |
| 回答过程中改要求 | `steer` | 当前 turn 下一 checkpoint 改向 |
| 跨天项目协作 | `flows` + background completions（`agent_teams` / `meetings` 已删，#5139） | 任务板 / thread 目标，非普通单聊 |

规划：OpenHuman **有 Plan 模式**——`agent.set_run_mode` 把 **该 thread** 切到 `RunMode::Plan`，由 `plan_mode_middleware` 门控工具面（**per-thread 工具门控，不是整仓「只能改 plan 文件」的编辑闸**；类名 `PlanReviewGate` tip 0 命中，闸在 harness，host 只有 `PlanReviewHost/Store`）。详见 [ARCHITECTURE §I.10](./ARCHITECTURE.md#i10-多-agent-三轨选型一张表)。

---

## 6. 记忆：陪伴感的来源

### 6.1 双通路（必记）

```mermaid
flowchart TB
    CHAT[当下对话] --> H[Agent.history 滑动窗口]
    H --> LLM[模型]

    CHAT --> ING[异步 ingest]
    EXT[邮件/Slack/文件] --> ING
    ING --> V[(memory-v2 引擎)]

    V -->|检索| INJ[当次请求临时注入]
    INJ --> LLM
    V -->|记忆 pack| SYS[<memory> 块（新 transcript generation）]
    SYS --> LLM
```

- **聊天原文**走 `runtime_session` history；被 compact 裁掉后，原文仍在 **storage v2** 的 transcript 行里，靠 **检索摘要** 捞回。  
- **用户说「记住这个」**：orchestrator 调 `memory` 工具写入引擎（旧 `memory_store` + `update_memory_md` 对账已退役，tip 0 命中）。  
- Prompt 中文全文：[OPENHUMAN_RUNTIME_PROMPTS.md](./OPENHUMAN_RUNTIME_PROMPTS.md)。

### 6.2 后台消化（长生命周期核心）

```mermaid
flowchart LR
    CRON[cron / 系统 jobs] --> SRC[拉取外部源 memory/sources]
    SRC --> Q[ServiceSet::memory_queue + memory/lifecycle/jobs]
    INB[Composio triggers / webhooks] --> EQ[inbound queues（tinyeventqueues）]
    EQ --> TRI[triage：escalate / silence]
    Q --> CHUNK[切块 / 打分 / embedding]
    CHUNK --> ENGINE[memory 引擎索引（CortexDB / TinyHumans）]
```

不阻塞正在进行的聊天；吉祥物 `dreaming` 可反映此阶段活跃。

---

## 7. 安全与沙箱（用户信任）

```mermaid
sequenceDiagram
    participant M as 模型
    participant G as ApprovalGate
    participant S as sandbox
    participant U as 用户

    M->>G: 危险工具（写盘/shell/外网）
    G->>U: Socket 审批卡片
    U->>G: 批准/拒绝
    alt 批准
        G->>S: Local jail 或 Docker
        S-->>M: 结果
    end
```

写代码、跑命令走 **委派（worker tier `spawn_subagent`）** + 沙箱（`SandboxBackendKind` 五后端）；orchestrator 本身不直接持写仓库工具。

---

## 8. 与旧版本文档的差异（勘误）

| 旧稿描述 | 更正 |
|----------|------|
| `ui/src/store/state.ts` | 现为 `app/src/` + `mascotService` 等 |
| `crates/rpc` + 全局 `SystemEvent` 总线 | **`crates/openhuman-rpc`**（JSON-RPC + Socket.IO）+ 域内 `DomainEvent`；聊天不靠总线 |
| `AgentSession` + `InboxQueue` 持久队列 | 进程内会话宿主 `OpenHumanSessionHost` + vendor `TurnRunner` / `RunQueue`；入站另有 inbound queues（Composio/webhook） |
| SQLite `messages` 表驱动 LLM | `tinyagents_runtime::Session` history + **storage v2** transcript 行；memory 走引擎 |
| tinyhosts 独立潜意识服务 | `cron/` + `ServiceSet::memory_queue` + inbound queues（无 `subconscious` 模块） |

---

## 9. 阅读路径

| 你想… | 读 |
|--------|-----|
| QueueMode / 中间件 / Agent 字段 / RPC | **[IMPLEMENTATION.md](./IMPLEMENTATION.md)** |
| 改聊天/队列/Steer | IMPLEMENTATION §1 |
| 改记忆注入（memory-v2，无 MEMORY.md） | [ARCHITECTURE II.4.1](./ARCHITECTURE.md#ii41-memory长短期怎么分怎么读写怎么个性化) |
| 改委派/子代理 | [ARCHITECTURE I.5.4](./ARCHITECTURE.md#i54-委派子-agentdelegate_) |
| 查目录 / 分层流程 | [MODULES.md](./MODULES.md) |
| tiny-* 概念对照 | [MODULES.md](./MODULES.md) 第三篇 |

**维护**：产品行为变更时先改 ARCHITECTURE Part I 图，再回写本节表格。

**核查方法（重要）**：源码仓 `vendor/*` 的本机 checkout **不等于** tip。对 vendor 的任何论断必须用 `git -C vendor/<name> show <tip-pin>:<path>`。tip pins：tinyagents `28cf21e3d9`、tinychannels `a1d0cfffc8`、tinymemory `54c08b4742`、tinycomputer `6fcd5f5302`、tinysecurity `0254d54d64`（见 [CHANGES_2026-12.md §5.3](./CHANGES_2026-12.md)）。
