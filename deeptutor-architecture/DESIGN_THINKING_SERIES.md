# DeepTutor 设计思想导读

> **阅读方式**：先读本导读（~35 分钟）→ [README.md](./README.md) → 需要改代码时再打开 PART / ENTITY  
> **写法标准**：[PROGRESSIVE_ARCH_DOC_METHODOLOGY.md](../agent-doc-template/PROGRESSIVE_ARCH_DOC_METHODOLOGY.md)  
> **跨项目对照**：[CROSS_AGENT_CONCEPT_MAP.md](../agent-doc-template/CROSS_AGENT_CONCEPT_MAP.md) · [Codex 导读](../codex-architecture/DESIGN_THINKING_SERIES.md)
> **源码基线**：DeepTutor `1284116f9`（v1.7.4-1，核查 2026-12-03）  

---

## 先建立一条运行路径

Web / CLI / SDK 看起来入口不同，但 **能力执行链是同一条**：

```text
客户端提交（消息 + capability + 工具开关）
  → DeepTutorApp.start_turn（CLI/SDK）或 unified_ws start_turn（Web/桌面）
  → TurnRuntimeManager.start_turn（55 行门面 → turns/ 六个服务）
  → ContextBuilder 拼历史 + Memory/学习日志快照 + workspace 绑定 + turn lease
  → TurnEngine.execute()（runtime/turn_engine.py:11；唯一的执行缝）
  → ChatOrchestrator 按 active_capability 路由（默认 chat；capability_routing 可自动改路由）
  → Capability.run（chat / deep_solve / deep_research / immersive_reading / …）
  → AgentLoop 或 run_agentic_loop（内层 tool loop；可选 TS 引擎 packages/chat-engine）
  → StreamEvent 流式推出（seq 由 runtime 赋值，单调递增）
  → 落库：turn_events（全量轨迹）+ messages（完整答案，含工具前讲解）
```

入口不止 Web/CLI/SDK：v1.7 起还有 **`apps/desktop/`（Open DeepTutor，macOS/Intel/Windows）** 与可选的 **TypeScript 引擎**（`packages/chat-engine` + `deeptutor/runtime/ts_engine/`，靠 `DEEPTUTOR_CHAT_ENGINE=typescript[-native]` 启用）。

```mermaid
sequenceDiagram
    participant C as 客户端
    participant TRM as TurnRuntimeManager
    participant TE as TurnEngine
    participant OR as ChatOrchestrator
    participant CAP as Capability
    participant AG as AgentLoop / agentic_loop
    participant LLM as LLM
    participant DB as SQLite

    C->>TRM: start_turn
    TRM->>TRM: ContextBuilder + Memory + workspace + lease
    TRM->>TE: execute(UnifiedContext)
    TE->>OR: ChatOrchestrator.handle(context)
    OR->>CAP: run(ctx, StreamBus)
    loop 内层循环
        CAP->>AG: 采样轮次
        AG->>LLM: messages + tools
        LLM-->>AG: content / tool_calls
        AG->>AG: dispatch_tool_calls
    end
    AG-->>OR: RESULT / DONE
    OR-->>TRM: StreamEvent 流
    TRM-->>C: subscribe / 推送
    TRM->>DB: turn_events + messages
```

后面每一节在这条路径上 **加一个透镜**；不是按 Python 包名列模块。

---

## 第 1 步：七层架构 — 谁该知道什么

**一句话**：**表现层只传意图；编排层只路由能力；Agent 层只跑 loop；数据层记三种不同真相。**

```mermaid
flowchart TB
    subgraph L7["L7 表现"]
        WEB["Web UI"]
        CLI["CLI / SDK"]
        DESK["apps/desktop/（macOS / Intel / Windows）"]
    end
    subgraph L6["L6 传输"]
        WS["统一 WebSocket /api/v1/ws"]
    end
    subgraph L5["L5 编排"]
        TRM["TurnRuntimeManager<br/>55 行门面 + turns/ 六服务"]
        TE["TurnEngine<br/>runtime/turn_engine.py:11"]
        OR["ChatOrchestrator"]
        BUS["StreamBus<br/>runtime/stream_bus.py:32"]
        MOD["modules/manifests + catalog<br/>capability/tool 的声明式来源"]
    end
    subgraph L4["L4 能力 L2"]
        CAP["Capabilities<br/>chat · solve · research · …"]
    end
    subgraph L3["L3 Agent"]
        AL["AgentLoop"]
        RAL["run_agentic_loop"]
    end
    subgraph L2["L2 工具 L1"]
        TR["ToolRegistry"]
    end
    subgraph L1["L1 数据"]
        SQL["SQLite sessions / turns / messages"]
        MEM["Memory L1–L3 文件"]
    end

    DESK --> WS
    WEB --> WS --> TRM --> TE --> OR --> CAP
    MOD --> OR
    CAP --> AL
    CAP --> RAL
    AL --> TR
    RAL --> TR
    TRM --> SQL
    OR --> BUS
    TRM --> MEM
```

| 层 | 设计问题 | 不该做的事 |
|----|----------|------------|
| L5 编排 | 这一轮走哪个 Capability？（含 `runtime/capability_routing.py` 的自动路由） | 在 Orchestrator 里写研究管线细节 |
| L4 能力 | 整轮 UX 阶段（planning → writing） | 直接调 LLM 而不经 Agent 抽象 |
| L3 Agent | 单轮内多步 tool loop | 关心 WebSocket 重连 |
| L1 数据 | 轨迹 vs 对话 vs 记忆分层 | 把 StreamEvent 当 LLM history 唯一来源 |

→ 实体关系深潜：[ENTITY_AND_SEQUENCES §1](./ENTITY_AND_SEQUENCES.md#第一篇-实体模型) · 分层详图：[PART1 §1.2](./ARCHITECTURE_PART1.md#12-分层架构)

---

## 第 2 步：控制面 vs 执行面

**一句话**：**TurnRuntimeManager = 会话 I/O 总控**；**ChatOrchestrator = 能力路由器**；**Capability = 真正跑模型的地方**。

| | TurnRuntimeManager | ChatOrchestrator |
|--|-------------------|------------------|
| **输入** | HTTP/WS payload | 已组好的 `UnifiedContext` |
| **输出** | `turn_events` 持久化 + live 订阅 | `StreamEvent` 流 |
| **管** | session、regenerate、ask_user 队列 | capability 选择、StreamBus 生命周期 |
| **不管** | Agent 内 tool 并行策略 | 用户消息是否入库（TRM 做） |

```mermaid
flowchart LR
    subgraph 控制["控制面"]
        TRM["TurnRuntimeManager<br/>建 turn · 持久化 · 订阅"]
    end
    subgraph 执行["执行面"]
        OR["ChatOrchestrator"]
        CAP["Capability.run"]
        LOOP["Agent 内层 loop"]
    end
    TRM -->|UnifiedContext| OR --> CAP --> LOOP
    LOOP -->|StreamEvent| TRM
```

**校正（现行源码）**：`ChatOrchestrator` **没有**产品入口直接调它 —— 唯一的实例化点是 `runtime/turn_engine.py:22-28` 的惰性构造。Web、桌面、CLI、SDK 都经 `TurnRuntimeManager`（`DeepTutorApp.start_turn` `app/service.py:113`），因此都有 `turn_id` / `seq` / 断线重订阅 / `turn_events`。真正 **绕过** TurnRuntime 的只有 Partners（`services/partners/runtime.py:558`）与 cron（`services/cron/executor.py:186`）：它们自建 `UnifiedContext`，直接吃 `TurnEngine.execute()` 的事件流并自行攒事件。

TRM 内部也已不是一个大类：`turn_runtime.py` 只有 55 行，把 `TurnRequestPreparer / TurnContextAssembler / LearningTurnAdapter / TurnExecutor / TurnLifecycle / SessionTitleService` 组合起来（PART1 §4、ENTITY §12.2）。

→ [PART1 §3–§4](./ARCHITECTURE_PART1.md#第3章chatorchestrator--统一编排入口)

---

## 第 3 步：双层插件 — Tool vs Capability

**一句话**：**L1 Tool = 单步副作用**；**L2 Capability = 接管整轮编排**（可多阶段、换引擎、换协议）。

```mermaid
flowchart TB
    UC["UnifiedContext<br/>active_capability + enabled_tools"]
    OR["ChatOrchestrator"]
    UC --> OR

    OR -->|chat| CH["ChatCapability"]
    OR -->|deep_solve| SO["DeepSolveCapability"]
    OR -->|deep_research| RE["DeepResearchCapability"]

    CH --> AL["AgentLoop<br/>OpenAI tool_calls"]
    RE --> RAL["run_agentic_loop<br/>Label 协议"]
    SO --> AL2["同一个 AgentLoop（chat loop）<br/>+ SolveLoopCapability spine（solve_* 工具 + SolveSession）"]

    AL --> TR["ToolRegistry"]
    RAL --> TR
    AL2 --> TR
```

| 对比 | L1 Tool | L2 Capability |
|------|---------|---------------|
| 粒度 | 一次 `execute` | 一整轮 Turn |
| 注册 | manifest 的 `tools` 段 → `ToolRegistry.load_builtins()`（`runtime/registry/tool_registry.py:58`） | manifest 的 `capabilities` 段 → `CapabilityRegistry.load_builtins()`（`capability_registry.py:85`）；另有 `loops` 段挂 loop capability（15 个） |
| 用户感知 | 工具开关 | 模式切换（解题 / 研究 / 聊天） |
| 流式阶段 | 无 | `STAGE_START/END`（planning、writing…） |

**设计原因**：教育场景需要 **长管线**（重述 → 检索 → 写报告），不宜塞进单次 tool call；Capability 是 **产品模式**，Tool 是 **原子能力**。基类名是 **`TurnCapability`**（`core/capability_protocol.py:46`）；`BaseCapability` 只剩弃用别名（`:85-93`，v3 删除）。

注意第二层插件：**loop capability**（`capabilities/registry.py`）既不接管整轮也不自己 `run()`，它只往 chat loop 上 **加**工具与 prompt 块（solve、mastery、reading、obsidian…）。它和 TurnCapability 的区别是文档最容易写错的地方。

→ [PART1 §5](./ARCHITECTURE_PART1.md#第5章双层插件tool-vs-capability) · [PART2 §4 Capability 管线](./ARCHITECTURE_PART2.md)

---

## 第 4 步：两条 Agent 引擎

**一句话**：默认聊天走 **OpenAI tool_calls**；研究/部分解题走 **首行 Label + 正文** 的第二协议。

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Sample: AgentLoop
    Sample --> HasTools: tool_calls?
    HasTools --> Dispatch: dispatch_tool_calls
    Dispatch --> Sample: 继续轮次
    HasTools --> Done: 无 tool_calls
    Done --> [*]

    state "run_agentic_loop" as RAL {
        [*] --> ParseLabel
        ParseLabel --> Terminal: terminal 标签?
        Terminal --> [*]: 结束
        ParseLabel --> ToolLabel: tool_label
        ToolLabel --> Dispatch2: dispatch_tools
        Dispatch2 --> ParseLabel
        ParseLabel --> Intermediate: intermediate
        Intermediate --> ParseLabel
    }
```

| | AgentLoop | run_agentic_loop |
|--|-----------|------------------|
| 协议 | `tool_calls` JSON | 首行 `LABEL` + 正文 |
| 终止 | 模型不再调工具 | `terminal` 标签集 |
| 违例处理 | Provider 报错 | protocol repair 再采样 |
| 典型能力 | `chat`、**`deep_solve`**、mastery、reading、visualize（15 个 loop capability 全走这条） | `deep_research`、`deep_question`（四个 LabelProtocol：explore/plan/quiz/repair） |

**易错**：不是「研究用 AgentLoop、聊天用 agentic」——以 **Capability 实现** 为准。deep_solve **不是** BaseAgent 多阶段管线（源码里没有 Planner/Solver/Writer 三个类），它就是 chat loop + solve spine；deep_question 里唯一的 BaseAgent 是 `FollowupAgent`，其余是 label loop。

→ [PART1 §7、§11](./ARCHITECTURE_PART1.md#第7章agentloop--narration--finish-语义)

---

## 第 5 步：三层投影 — UI ≠ 模型 ≠ 落库

**一句话**：同一次 Turn 在系统里有 **三条消费者链**，不能混成一种「消息」。

```mermaid
flowchart TB
    TURN["一次 Turn 执行"]

    TURN --> SE["① StreamEvent 流<br/>seq · stage · content_delta · tool_*"]
    TURN --> MSG["② messages 表<br/>user + assistant 最终答案"]
    TURN --> TE["③ turn_events 表<br/>完整轨迹回放"]

    SE --> UI["Web 实时 UI / 断线重订阅"]
    MSG --> HIST["下轮 conversation_history"]
    TE --> AUDIT["审计 / regenerate / 重放出答案<br/>（_assemble_persisted_answer + content_offset）"]

    subgraph LLM["发给模型的第 N 轮"]
        SYS["system：persona + memory + tools 清单"]
        H["OpenAI messages[]"]
    end

    HIST --> H
    SYS --> H
```

| 投影 | 存什么 | 谁消费 | 常见误解 |
|------|--------|--------|----------|
| **StreamEvent** | 流式增量、阶段、工具中间态 | 前端、`subscribe_turn` | ≠ 直接等于 LLM messages |
| **messages** | 回合级 user/assistant 终稿 = **完整答案（含工具调用前的讲解文本）** | 下一轮 `ContextBuilder` | 旧说法「narration 段被丢弃」已失效（`541b7f4f1`）；现在的过滤器只看 `call_kind`，不看 `call_role` |
| **turn_events** | 与 StreamEvent 同构持久化 | regenerate、审计 | 体积大，不整包喂模型 |

**设计原因**：UI 要丝滑增量；模型要干净上下文；合规要全轨迹——三者目标冲突，故 **故意分裂**。

→ 专文：[CONTEXT_AND_PROJECTION.md](./CONTEXT_AND_PROJECTION.md)

---

## 第 6 步：Memory L1–L3 — 学习画像怎么长出来

**一句话**：**L1 记发生过什么 → consolidator 提炼 → L2 结构化档案 → L3 槽位注入下轮 system**。

```mermaid
flowchart LR
    T["Turn 结束"] --> L1["L1 Trace<br/>原始事件"]
    L1 --> C["Consolidator LLM"]
    C --> L2["L2 Document<br/>PROFILE.md 等"]
    C --> L3["L3 Slots<br/>SUMMARY · PREFERENCES · …"]
    L3 --> INJ["UnifiedContext.memory_context"]
    INJ --> SYS["system prompt"]
    TOOLS["read_memory / write_memory"] --> L2
    TOOLS --> L3
```

| 层 | 形态 | 跨会话 | 用户可编辑 |
|----|------|--------|------------|
| L1 | 追加 trace | 是 | 否（原始日志） |
| L2 | Markdown + 脚注 | 是 | 是（Workbench） |
| L3 | 固定槽位摘要 | 是 | 是 |

与 Codex Memories 对照：DeepTutor 更偏 **教育画像**（偏好、掌握度），不是编码仓库蒸馏。

→ [PART1 §10](./ARCHITECTURE_PART1.md#第10章memory-l1l3-体系) · [PART3 Mastery](./ARCHITECTURE_PART3.md)

---

## 第 7 步：WebSocket Turn 生命周期

**一句话**：`start_turn` 点火后台任务；客户端用 `subscribe_turn(after_seq)` **追事件**；`ask_user` 用 **reply 队列** 暂停 loop。

```mermaid
sequenceDiagram
    participant UI as Web UI
    participant WS as unified_ws
    participant TRM as TurnRuntimeManager
    participant Q as reply_queue

    UI->>WS: start_turn（必须带 protocol_version "2.0"）
    WS->>TRM: start_turn → begin_turn + acquire_turn lease
    TRM-->>UI: SESSION { turn_id }

    UI->>WS: subscribe_turn(after_seq=0)
    loop 流式
        TRM-->>UI: CONTENT / STAGE / TOOL_*
    end

    alt ask_user 工具
        TRM-->>UI: WAIT_FOR_INPUT（StreamEventType，不是 ASK_USER）
        UI->>WS: submit_user_reply
        WS->>Q: put({text, answers})
        Q-->>TRM: 唤醒 AgentLoop
    end
    opt learner 在本轮运行中又发一句
        UI->>WS: user_input {turn_id, content, command_id}
        WS->>TRM: submit_user_input → TurnInbox
        TRM-->>UI: loop 在下一步之间读到它（drain_user_inputs）
    end

    TRM-->>UI: DONE
```

| 操作 | 语义 |
|------|------|
| `cancel_turn` | 取消后台 task（`turns/lifecycle.py:311`） |
| `regenerate_last_turn` | 删尾部 assistant，再用 **同一条 user 消息** 起新 turn（`persist_user_message=False`；`overrides.replay_snapshot` 才按保存的请求快照重放） |
| `submit_user_reply` | 仅 ask_user 暂停态；否则回 `turn_not_active` |
| `check_active_turn` | 问「这个 session 现在有没有活跃 turn、归谁」，给多设备/多标签页判断用 |

停等中的 turn（`awaiting_user_reply`）**仍持有 lease 但不干活**，所以别的 turn 可以接手；租约与 fencing token 取代了旧的「重启时把 stale running 标 failed」。

→ [CORE_RUNTIME_WALKTHROUGH](./CORE_RUNTIME_WALKTHROUGH.md) · [ENTITY §12.2](./ENTITY_AND_SEQUENCES.md)

---

## 第 8 步：工具并行与 Context 裁剪

**一句话**：**同轮多 tool_calls 并行派发**；**超长历史由 ContextBuilder 裁剪或 LLM 摘要**，不阻塞 StreamEvent。

```mermaid
flowchart LR
    LLM["模型返回 N 个 tool_calls<br/>（单轮上限 MAX_PARALLEL_TOOL_CALLS = 15，<br/>runtime/agentic/tool_dispatch.py:53；旧值 8）"] --> D["dispatch_tool_calls :127"]
    D --> T1["Tool A"]
    D --> T2["Tool B"]
    D --> T3["Tool C"]
    T1 & T2 & T3 --> MERGE["合并 tool_messages + model_messages + sources<br/>超出 15 的调用收 not-executed 结果"]
    MERGE --> NEXT["下一轮采样"]

    HIST["messages 历史"] --> CB["ContextBuilder"]
    CB -->|超 token| SUM["LLM 摘要 / 截断"]
    SUM --> PROMPT["本轮 messages[]"]
```

→ [PART1 §8–§9](./ARCHITECTURE_PART1.md)

---

## 第 9 步：最小核心与扩展边界

| 在核心 | 在扩展 |
|--------|--------|
| `UnifiedContext` 契约 | Partners IM 通道 |
| `TurnEngine` + `ChatOrchestrator` 路由 | 单个 Capability 业务细节 |
| `AgentLoop` / `run_agentic_loop` | 具体 Tool 插件 |
| `StreamEvent` 协议 | MCP 连接器实现 |
| Memory L1–L3 模型 | 单个 KB/RAG 索引策略 |
| `modules/manifests/*.json` + `modules/catalog.py`（25 份分发：打包路径、capability/loop/tool 注册、导航、服务起停） | 各 `deeptutor-<x>` 分发自己的实现 |

核心与扩展的边界现在是**机器校验**的：manifest 的 `requires`/`optional` 声明依赖，`catalog.py` 检查依赖存在、contribution 必须是 subset、owner 重复即拒。`grep "from deeptutor.agents|from deeptutor.capabilities" deeptutor/core/` 无命中 —— `core/` 不 import 垂直能力，这条不变量有源码可证。

**与 Codex / Prime 各记一句**：

| 项目 | 会话真相 | 模式切换 |
|------|----------|----------|
| **DeepTutor** | SQLite turns + messages | Capability |
| **Codex** | Rollout JSONL + ContextManager | CollaborationMode / spawn_agent |
| **Prime** | Session JSONL 树 | `rlm.run()` 子 Session |

→ [README 对照表](./README.md#与-codex--sdk-对照)

---

## 阅读路径

```text
DESIGN_THINKING_SERIES（本文）
  → CONTEXT_AND_PROJECTION（三层投影专文）
  → CORE_RUNTIME_WALKTHROUGH（CLI/WS 实例）
  → PART1 / PART2（改代码时）
  → ENTITY_AND_SEQUENCES（字段级 + 函数级）
```
