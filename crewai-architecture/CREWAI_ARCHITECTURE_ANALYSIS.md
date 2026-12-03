# CrewAI 架构设计与执行流程深度分析

> **版本**: 2.7（2026-07-20）
> **源码根目录**: `lib/crewai/src/crewai/`
> **建议阅读顺序**: 先读 **§0**（导航 + 四层栈 + **能力循环**），再按需跳 **§5**（Agent 执行）、**§10**（Crew kickoff）、**§6.5**（Planning）、**§7–§8**（Memory/Skill 细节）、**§11**（用户 Flow）。
> **可运行对照**: [`examples/crewai-hermes-demo`](../../examples/crewai-hermes-demo/)（Flow → Crew → Agent → memory/skill/planning/主子委托）。

---

## 0. 阅读导航与高层架构

读完仍晕，多半是 **缺一张总地图**：CrewAI 不是「一个 loop」，而是 **三条用户入口** 共用 **一套 Flow 运行时** 与 **事件总线**。

### 0.1 一句话心智模型

```text
用户代码
  ├── Crew.kickoff()        → Task 顺序循环 → Agent.execute_task() → AgentExecutor.invoke() → Flow.kickoff()
  ├── crewai.flow.Flow      → 用户自定义 @start/@listen/@router 图（可内嵌 Crew.kickoff）
  └── Agent.kickoff()       → 单 Agent，仍走 AgentExecutor Flow

共享底座：event bus、hooks、LLM providers、memory、checkpoint、Flow runtime（flow/runtime/）
```

| 你要找的东西 | 先读章节 | 关键文件 |
|--------------|----------|----------|
| **核心实体：抽象 / 依赖 / 引用 / 源码** | [CREWAI_CORE_ENTITIES.md](./CREWAI_CORE_ENTITIES.md) §1.5 | Flow/Crew/Process/Task/Agent 五元关系 |
| **核心实体：10 实体详解** | [CREWAI_CORE_ENTITIES.md](./CREWAI_CORE_ENTITIES.md) | 依赖 + 三条 kickoff 链路 |
| **四层栈：Flow/Crew/Process/Task/Agent/Executor** | §0.3–§0.4、§0.13、§2 | `flow/runtime/`、`crew.py`、`task.py`、`process.py` |
| **端到端一次 run 怎么走** | §0.14 | 全链路时序图 |
| Crew 怎么跑完所有 Task | §0.5、§10.2 | `crew.py` → `crews/utils.py` |
| 单个 Agent 怎么调 tool | §5.0、§5.1 | `agents/agent_executor.py` |
| Sequential vs Hierarchical | §0.5.2、§0.12 | `crew.py` `_get_agent_to_use` |
| **Hierarchical + Crew.planning 有/无** | [CORE §3.3.1](./CREWAI_CORE_ENTITIES.md#331-hierarchical-完整链路--crewplanning-有无对比)、§0.6.13 | `planning_handler.py` + `crew.py` |
| **主子 Agent / 委托** | §0.12 | `tools/agent_tools/delegate_work_tool.py` |
| 两种 Planning（Crew vs Agent） | §0.6、§6.5 | `planning_handler.py` / `reasoning_handler.py` |
| **Memory 何时存/何时取** | §0.10、§7 | `memory/unified_memory.py` |
| **Knowledge RAG 何时索引/检索** | §0.10.1 | `knowledge/`、`agent/utils.py` |
| **Skill 如何进 Prompt** | §0.11、§8 | `skills/loader.py`、`utilities/prompts.py` |
| 用户 Flow vs Agent 内 Flow | §0.4、§0.13、§11.2 | `flow/runtime/` vs `agent_executor.py` |
| **`@router` 分支编排** | **§11.3** | `flow/dsl/_router.py`、`runtime/_execute_listeners` |
| MCP / Hooks / Checkpoint | §6 | `mcp/`、`hooks/`、`state/` |

### 0.2 Monorepo 与代码包

```
crewAI/
├── docs/                          # Mintlify 文档 + 本架构分析
└── lib/
    ├── crewai/                    # ★ 核心 SDK（pip install crewai）
    │   └── src/crewai/
    ├── cli/                       # crewai CLI（create / run / deploy）
    │   └── src/crewai_cli/
    ├── crewai-tools/              # 可选第三方工具适配（搜索、AWS、MCP 等）
    ├── crewai-files/              # 多模态文件输入类型
    ├── crewai-core/               # 内部共享（printer、telemetry、Plus API）
    └── devtools/                  # 文档版本等开发工具
```

**布局约定**：`lib/<package>/src/<import_name>/`，不是仓库根下单一 `src/`。

| 包 | import 名 | 职责 |
|----|-----------|------|
| **crewai** | `from crewai import Agent, Crew, Task, Flow` | 多 Agent 编排、执行、记忆、事件 |
| **crewai_cli** | `crewai` 命令 | 脚手架、运行 crew/flow、AMP 部署 |
| **crewai_tools** | `crewai_tools` | 可选工具集成（与核心解耦） |
| **crewai_files** | `crewai_files` | `FileInput`、多模态附件 |
| **crewai_core** | `crewai_core` | 低层打印、遥测钩子 |

**`crewai` 包内一级目录（按层分组）**：

| 层 | 目录 | 职责 |
|----|------|------|
| **领域模型** | `agent/`、`task.py`、`crew.py`、`process.py` | Agent / Task / Crew / Process 枚举 |
| **执行引擎** | `agents/agent_executor.py`（1.15.29 起从 `experimental/` 迁来；旧路径只剩 22 行 deprecation shim） | ReAct + Plan-and-Execute Flow 图 |
| **工作流** | `flow/`（`dsl/`、`runtime/`、`persistence/`） | 用户级 Flow + 共用运行时 |
| **编排辅助** | `crews/`、`utilities/planning_handler.py`、`utilities/reasoning_handler.py` | kickoff 准备、Crew 预规划、Agent 推理规划 |
| **横切** | `events/`、`hooks/`、`state/`、`memory/` | 事件总线、拦截、checkpoint、记忆 |
| **扩展** | `tools/`、`mcp/`、`skills/`、`knowledge/`、`a2a/` | 工具、MCP、SKILL.md、RAG、A2A |
| **项目化** | `project/crew_base.py` | `@CrewBase` 装饰器项目 |

### 0.3 分层架构（抽象设计）

```mermaid
flowchart TB
    subgraph L0["L0 用户 API / 工作流"]
        UF[Flow.kickoff<br/>用户 @start/@listen 图]
        CK[Crew.kickoff]
        AK[Agent.kickoff]
    end

    subgraph L1["L1 Crew 编排层"]
        CR["Crew<br/>agents + tasks"]
        PR[Process<br/>sequential / hierarchical]
        TL[Task 循环<br/>_execute_tasks]
        TK[Task<br/>description + context + agent]
        CR --> PR
        CR --> TL
        TL --> TK
    end

    subgraph L2["L2 Agent 执行层"]
        AG[Agent<br/>role / tools / skills]
        ET[Task.execute_sync]
        EX[AgentExecutor.invoke]
        IF[Flow.kickoff 内置图]
    end

    subgraph L3["L3 横切 Cross-cutting"]
        EB[crewai_event_bus]
        HK[hooks dispatch]
        MEM[memory / knowledge]
        CP[checkpoint]
    end

    subgraph L4["L4 基础设施"]
        LLM[llms/ providers]
        TOOL[tools/ + mcp/]
        PRM[prompts.py]
    end

    UF -->|可内嵌| CK
    CK --> CR
    PR -->|"_get_agent_to_use(task)"| AG
    TK --> ET
    ET --> AG
    AG --> EX --> IF
    AK --> EX

    TL -.-> EB
    EX -.-> EB
    EX -.-> HK
    EX -.-> MEM
    CK -.-> CP
    IF --> LLM
    IF --> TOOL
    ET --> PRM
```

**实体在图中的位置**：

| 实体 | 层 | 说明 |
|------|-----|------|
| **Flow** | L0 | 用户业务阶段；可多次调用 Crew |
| **Crew** | L1 | 持有 `agents[]` + `tasks[]` |
| **Process** | L1 | 挂在 Crew 上的**策略枚举**（非独立引擎） |
| **Task** | L1→L2 | Crew 内**单个任务**；`tasks[]` 有序列表，逐项 `execute_sync` 交给 Agent |
| **Agent** | L2 | 执行 `execute_task(task)` |
| **AgentExecutor** | L2→L3 | 内层 Flow，单 Task 的 ReAct/plan 循环 |

**设计原则（读源码时对照）**：

1. **Crew 不负责 ReAct**——只编排 Task 顺序、选 Agent、合并 tools/MCP；真正 loop 在 `AgentExecutor`。
2. **Flow 是共用引擎**——用户 `Flow` 与 `AgentExecutor` 继承同一 `flow.runtime.Flow`；后者 `suppress_flow_events=True` 避免 agent 内层刷屏。
3. **Process 不是独立调度器**——sequential / hierarchical 共用 `_execute_tasks` 线性循环；差异在 **每 Task 用哪个 Agent** 与 **委托工具如何注入**。
4. **Planning 两条轨**——`Crew.planning`（kickoff 前 enrich description）与 `planning_config`（AgentExecutor 内 Plan-and-Execute）可叠加。

### 0.4 三大入口与「两种 Flow」

```mermaid
flowchart LR
    subgraph entries["三条入口"]
        C[Crew.kickoff]
        F[用户 Flow.kickoff]
        A[Agent.kickoff]
    end

    subgraph shared["共用 Flow runtime"]
        RT[flow/runtime Flow.kickoff_async]
    end

    subgraph graphs["两种图"]
        UG["用户图<br/>@start @listen @router"]
        AG["AgentExecutor 固定图<br/>generate_plan / ReAct / StepExecutor"]
    end

    C --> TaskLoop[Task 循环] --> AE[AgentExecutor.invoke] --> RT --> AG
    F --> RT --> UG
    A --> AE

    UG -.->|可调用| C
```

| | **用户 `crewai.flow.Flow`** | **`AgentExecutor(Flow)`** |
|--|----------------------------|---------------------------|
| **状态** | 用户自定义 Pydantic / dict | 固定 `AgentExecutorState`（messages、todos、plan…） |
| **图** | 业务工作流（ETL、分支、人工） | ~30 个 `@router`：规划 / ReAct / todo 步进 |
| **事件** | 完整 `FlowStarted` / `FlowFinished` | `suppress_flow_events=True` |
| **典型用途** | 跨 Crew、条件分支、持久化 state | 单次 Task 或 `agent.kickoff()` 的 tool loop |

### 0.5 多 Agent 协作

#### 0.5.1 Sequential（顺序）

**语义**：Task 列表 **线性执行**；后序 Task 通过 `context` 拿到前序 `TaskOutput`（或 `task.context` 显式依赖）。

```mermaid
sequenceDiagram
    participant U as 用户
    participant C as Crew
    participant P as prepare_kickoff
    participant T1 as Task 1
    participant A1 as Agent A
    participant T2 as Task 2
    participant A2 as Agent B
    participant EX as AgentExecutor

    U->>C: kickoff(inputs)
    C->>P: interpolate / setup_agents / optional CrewPlanner
    P-->>C: ready

    loop _execute_tasks 按序
        C->>T1: execute_sync agent=A1 context empty
        T1->>A1: execute_task
        A1->>EX: invoke Flow ReAct
        EX-->>A1: output
        A1-->>T1: TaskOutput
        T1-->>C: output1

        C->>T2: execute_sync agent=A2 context prior output
        T2->>A2: execute_task
        A2->>EX: invoke
        EX-->>C: output₂
    end

    C-->>U: CrewOutput
```

- **执行单元**：每个 Task 绑定的 `task.agent`（X3 Task + X1 内层 loop）。
- **可选委托**：`allow_delegation=True` 时向 **当前 task.agent** 注入 peer delegation tools（非 Manager）。

#### 0.5.2 Hierarchical（层级）

> **易错点**：不是 Manager 先 `plan_tasks()` 再派子任务图；而是 **每个 Task 仍顺序执行**，但 **执行者恒为 `manager_agent`**，Manager 通过 **委托工具** 调用 Worker。
>
> **Manager 身份**：只传 `manager_llm` 时，Manager 是 `_create_manager_agent()` **自动创建**的 **"Crew Manager"**（`agents[]` 里的 researcher/writer/reviewer 只是 Worker，不是 Manager）。

```mermaid
flowchart TB
    subgraph kickoff["kickoff 准备"]
        M[_create_manager_agent]
        M --> MT["AgentTools 委托工具指向各 Worker"]
    end

    subgraph exec_loop["_execute_tasks 同一循环"]
        T1[Task 1] --> MA[manager_agent.execute_task]
        T2[Task 2] --> MA
        MA -->|Delegate to coworker| W1[Worker A]
        MA -->|Delegate to coworker| W2[Worker B]
        W1 --> MA
        W2 --> MA
    end

    kickoff --> exec_loop
```

```mermaid
sequenceDiagram
    participant C as Crew
    participant M as Manager Agent
    participant EX as AgentExecutor
    participant W as Worker Agent
    participant DT as Delegation Tool

    C->>C: _create_manager_agent + AgentTools
    C->>M: Task.execute_sync(manager, task.description)

    loop Manager ReAct
        M->>EX: invoke
        EX-->>M: tool_calls
        alt 委托 Worker
            M->>DT: Delegate to coworker
            DT->>W: execute_task(subtask)
            W->>EX: invoke
            EX-->>DT: Worker 摘要
            DT-->>M: Observation
        else 直接回答
            M-->>C: TaskOutput
        end
    end
```

> **与 Crew.planning 的关系**：上图从 `_create_manager_agent` 开始，**未画出** `prepare_kickoff` 里可选的 `CrewPlanner` 阶段。`planning=True` 时，在 `_create_manager_agent()` **之前**已完成 `task.description += plan`；之后 Manager 委托链路与上图**完全相同**，只是 Manager prompt 更长。
> **完整对比（有/无 plan、图 1 + 图 2）**：[CREWAI_CORE_ENTITIES.md §3.3.1](./CREWAI_CORE_ENTITIES.md#331-hierarchical-完整链路--crewplanning-有无对比)。

| 维度 | Sequential | Hierarchical |
|------|------------|--------------|
| `_get_agent_to_use` | `task.agent` | `manager_agent` |
| 委托工具 | 注入到 task.agent（若 allow_delegation） | Manager 的 `AgentTools(agents=...)` |
| Task 顺序 | 线性相同 | 线性相同 |
| 「计划」从哪来 | Task.description（+ 可选 Crew.planning） | 同上；Manager **运行时**决定派谁 |

#### 0.5.3 Parallel？

`Process` 枚举 **仅有** `sequential` 与 `hierarchical`（`process.py`）。**没有** `Process.parallel`；并行靠 **单 Task 的 `async_execution=True`** 在 `_execute_tasks` 里 `execute_async` + `gather`，不是第三种 Process。
# CrewAI Hierarchical 模式 Manager 完整解答

## 1. Manager 是什么？作用是什么？

`Hierarchical`（层级模式）会生成一个**管理者 Agent**（经理），充当整个团队的**调度总指挥**CSDN博...。

>
> 两种创建方式：
>
>
> 1. 自动生成：你只填 `manager_llm`，框架内部自动创建一个隐藏 Manager Agent
> 2. 手动指定：传入你自己写好的 `manager_agent`

### Manager 的 4 项核心职责

1. **任务规划拆解**：接收顶层目标，把大任务拆成多个子任务；
2. **动态委派任务**：在运行时挑选合适的 worker‑agent 去干活；
3. **结果审核校验**：拿到 worker 输出，判断质量是否达标；不合格就打回去重跑；
4. **结果汇总合成**：收集全部 worker 产出，整合生成最终答案返回。

>
> ⚠️ **关键点：Manager 默认不亲自干活，只做调度**。
> 和 `sequential` 最大区别：
>
>
> - sequential：**你在代码写死 Task → Agent 的绑定关系**，执行顺序固定；
> - hierarchical：**代码里不需要预先给 Task 指定 Agent，由 Manager 运行时动态分配**。

---

## 2. 是否由 Manager 选择 Agent 执行 Task？

✅ **是的，完全由 Manager 在运行时动态选择**。

执行对比：

表格

| 模式 | 谁分配任务给谁 | 任务是否预先绑定 Agent |
| --- | --- | --- |
| Sequential | 开发者（写代码时） | 必须指定`agent=xxx` |
| Hierarchical | Manager Agent（运行时） | 不需要绑定 Agent |

```
# hierarchical下，task不要写agent参数
task = Task(description="市场调研", expected_output="调研报告")
# manager会自己挑researcher agent来执行它
```

---

## 3. 根据什么标准选择 Agent？

**没有硬编码的调度算法，全部靠 Manager 背后的 LLM 大模型推理决策**。
LLM 做选择时，能看到所有 Worker Agent 的全部元信息：

1. `role` 角色名称（研究员、文案、律师）
2. `goal` 该 agent 的工作目标
3. `backstory` 背景故事、擅长领域
4. 该 agent 绑定了哪些工具（搜索工具、代码工具）
5. 当前子任务的描述、预期输出
6. 历史执行结果、上下文信息

>
> **本质提示词逻辑**（简化版）：
>
>
> >
> > 你是项目经理，现在需要完成任务【xxx】。团队成员列表：
> > Agent A：role = 市场研究员，擅长互联网行业调研
> > Agent B：role = 文案撰稿人，擅长写报告
> > 请选出最合适的 Agent 来执行这个任务。

### 影响选择质量的关键坑点

- 如果各个 Agent 的`role/backstory`描述模糊、职责重叠，LLM 就容易选错人；
- 想要稳定路由：**每个 worker 职责边界一定要写清晰、互不重叠**。

---

## 4. Manager 是不是把 Agent 当做 Tool 工具来使用？

### 结论：**逻辑上像调用工具，但底层本质不是普通 Tool**

#### 1）底层实现原理

Manager 会被框架自动注入一个内置特殊工具：`DelegateWorkTool`（委派工具）CSDN博...。
当 LLM 决定委派任务时，Manager 就调用这个委派工具，框架内部再把任务转发给选中的 worker agent。

#### 2）Agent vs 普通 Tool 的核心区别

表格

| 对比项 | 普通 Tool（搜索、计算器） | 被委派的 Worker‑Agent |
| --- | --- | --- |
| 执行主体 | 工具函数，无自主思考 | 独立 Agent，可以自主思考、调用自己的工具、拥有记忆 |
| 返回值 | 直接返回函数结果 | Agent 完整执行一轮推理 + 工具调用，再返回结果 |
| 权限 | 只能做固定动作 | 可以继续二次委派（如果`allow_delegation=True`） |

>
> 通俗比喻：
>
>
> - Tool = 你电脑上一个计算器按钮，点一下就出结果；
> - Worker Agent = 你的下属员工，你（Manager）派给他一份工作，他自己思考完成再交回报告。

#### 3）重要配置参数 `allow_delegation`

- Manager：`allow_delegation=True`（必须开启，才有委派能力）
- Worker Agents：**一般设置 `allow_delegation=False`**

>
> 如果 worker 也开启委派，就会出现员工又把活派给别人，无限空转循环的问题。

---

# 完整流程图（Mermaid）



```mermaid
flowchart LR
    A[用户顶层目标] --> B[Manager Agent]
    B --> C[拆解子任务]
    C --> D{LLM决策:选哪个Worker?}
    D --> E[Worker‑Agent1 执行任务]
    D --> F[Worker‑Agent2 执行任务]
    E --> G[结果返回Manager审核]
    F --> G
    G --> H{是否合格?}
    H --否--> D
    H --是--> I[Manager汇总全部结果,输出最终答案]
```


### 0.6 Planning 双轨（与编排 / 执行单元的关系）

> **完整流程 + 协作图**：[`CREWAI_CORE_ENTITIES.md` §3.9](./CREWAI_CORE_ENTITIES.md#39-planning-双轨详解crewplan-vs-agentplan)

```mermaid
flowchart TB
    subgraph crew_plan["路径 A：Crew.planning=True"]
        CP[CrewPlanner] --> APP[append 到 task.description]
        APP --> KICK[Crew kickoff Task 循环]
    end

    subgraph agent_plan["路径 B：Agent.planning_config"]
        GP[generate_plan @start] --> AR[AgentReasoning]
        AR --> ST[state.plan + todos]
        ST --> SE[StepExecutor 按步]
        SE --> PO["PlannerObserver replan?"]
    end

    crew_plan -.->|可叠加| agent_plan
```

| | **Crew 预规划** | **Agent planning_config** |
|--|-----------------|---------------------------|
| 开关 | `Crew(planning=True)` | `Agent(planning_config=PlanningConfig(...))` |
| 时机 | `prepare_kickoff` **末尾**，任何 Task 前 | `AgentExecutor` Flow **每次 invoke** 的 `@start` |
| 产物 | 文本 append `task.description` | `state.plan` + `TodoList`（不改 description） |
| 规划 Agent | 临时 `Task Execution Planner`（不在 agents[]） | 当前 Task 的 Agent 自身 |
| 执行中 replan | ❌ | ✅ `PlannerObserver` + `handle_replan_now` |
| 编排者 | L1 Crew `prepare_kickoff` | L3 AgentExecutor `@router` 图 |
#### 0.6.1 更正记录：本节原有的 `Agent(plan=True)` 伪代码从未对应真实源码（核查 2026-12-03）

> 本节原先用一整节「分步源码还原」描述 `Agent(..., plan=True)`：
> `execute_task()` 里 `if self.plan:` → `self._create_task_plan(task, context)` →
> `PlannedTask(raw=plan_text)` → `self._append_plan_to_context(...)` → `self.agent_plans.append(...)`。
> **这套 API 在 crewAI 的任何版本里都不存在，已整段移除。** 核查过程：

| 核查项 | 结果 |
|---|---|
| 现行 `Agent` 字段 | grep `plan: bool = Field(` → **0 命中**。真实字段是 `planning_config`（`agent/core.py:347`）、`planning: bool = False`（`:351`）、`reasoning: bool = False`（`:355`，已标 `deprecated=True`） |
| `_create_task_plan` / `PlannedTask` / `agent_plans` / `_append_plan_to_context` | 对 `HEAD` 与**整个 git 历史**（`git log --all -S`）检索只有两个提交命中：`a82ac951d`、`3d5890896` —— 即把本仓库文档拷进源码仓的 `111111` 污染提交，改动文件正是 `docs/CREWAI_ARCHITECTURE_ANALYSIS.md` **自身**。无任何 Python 实现 |
| 自称基线 0.100.0 | `src/crewai/agent.py`（463 行）中 `plan` / `planning` / `reasoning` **一次都没出现**；该 tag 也没有 `planning_types.py` / `reasoning_handler.py` / `planner_observer.py` |
| 能力实际引入点 | `32d7b4a8d Lorenze/feat/plan execute pattern (#4817)`（2026-03-15）一次性引入 `planning`/`reasoning` 字段 + `PlanningConfig` + `planning_types.py` + `planner_observer.py`，**首个正式 tag 1.11.0**；`1.0.0` 的 `agent.py` 只有 `reasoning: bool`（`:165`） |
| 结论 | 「crewai >= 0.100.x 新版架构」与「`Agent(..., plan=True)`」两个前提**都不成立**；该节描述的是一个不存在的中间态 |

> 原文唯一方向正确的论断——「Plan 不是控制执行的程序，是否按计划执行取决于 LLM」——
> 实际对应**路径 A（`Crew.planning`）**：计划文本被 append 进 `task.description`
> （§0.6.8、`crew.py:1500`）。**路径 B 恰恰相反**：`TodoList` 由 Flow 硬调度（§0.6.2 / §0.7）。
> 本节之后凡出现「`plan=True`」都应读作 `planning=True`（或已废弃的 `reasoning=True`）。
#### 0.6.2 路径 B 的真实调用栈（`planning` / `reasoning` 开启）

| 参数 | 状态 | 本质 |
|---|---|---|
| `Agent.planning_config`（`agent/core.py:347`） | **现行写法** | 传入 `PlanningConfig` 即启用规划（类文档字符串："The presence of a PlanningConfig enables planning"） |
| `Agent.planning: bool = False`（`:351`） | 现行简写 | 裸开等价于 `PlanningConfig(reasoning_effort="low", max_attempts=1)`（`core.py:485-491`） |
| `Agent.reasoning: bool = False`（`:355`） | **已 `deprecated=True`** | 触发 `DeprecationWarning` 并转成 `PlanningConfig(**kwargs)`（`core.py:474-483`） |
| ~~`Agent.plan`~~ | **不存在** | 见 §0.6.1 |
| `Agent.planning_enabled`（`:496-498`） | 只读属性 | `AgentExecutor.generate_plan` 用它做闸门（`agents/agent_executor.py:582`） |

```text
Crew.kickoff()
  └─ prepare_kickoff(crew, inputs)                      crews/utils.py:243
  └─ Task 执行 → Agent.execute_task(...)                agent/core.py（入口不变）
       └─ AgentExecutor.invoke()                       agents/agent_executor.py（Flow，不是 while 循环）
            ├─ @start() generate_plan                  :572-616
            │    ├─ 闸门 agent.planning_enabled          :582
            │    └─ AgentReasoning.handle_agent_reasoning()   utilities/reasoning_handler.py:187
            │         └─ _execute_planning :244
            │              ├─ _create_initial_plan :256
            │              └─ _refine_plan_if_needed :278
            │         → state.plan / plan_ready          :600-601
            │         → _create_todos_from_plan          :617-634
            ├─ @router(generate_plan) check_todos_available   :1280
            ├─ @router("has_todos") get_ready_todos_method    :1295
            ├─ @router("single_todo_ready") execute_todo_sequential :1330
            │    └─ StepExecutor.execute()             agents/step_executor.py:132
            │         └─ 隔离上下文 _build_isolated_messages :253
            ├─ @router("step_executed") observe_step_result   :870
            │    └─ PlannerObserver.observe()          agents/planner_observer.py:113
            │         （effort="low" → heuristic_observation :88，不多调一次 LLM）
            └─ low / medium / high 三档 router
                 → continue_plan | refine_and_continue | replan_now | goal_achieved
```

> ⚠️ **没有 `ReasoningAgentExecutor` 这个类**（全仓 0 命中）。开不开 planning **都走同一个
> `AgentExecutor` Flow**；差别只在 `generate_plan` 是否产出计划，以及随后走 `has_todos` 分支
> 还是 `planning_disabled` 分支（`check_todos_available`，`:1280-1293`）。

组件 → 真实源码位置：

| 组件 | 位置 | 关键方法 |
|------|------|----------|
| `AgentReasoning` | `utilities/reasoning_handler.py:107` | `handle_agent_reasoning()` :187 |
| `StepExecutor` | `agents/step_executor.py:69` | `execute()` :132；隔离消息 :253 |
| `PlannerObserver` | `agents/planner_observer.py:39` | `observe()` :113 · `heuristic_observation()` :88 · `apply_refinements()` :236 |
| `TodoList` / `TodoItem` | `utilities/planning_types.py:45 / :27` | `get_ready_todos()` :133 · `replace_pending_todos()` :182 |

> 「PR#6618 是 `PlannerObserver` 的开发提交」**未验证**：`git log --all --grep 6618` 0 命中。
> 本仓库可复现的引入提交是 `32d7b4a8d (#4817)`（2026-03-15）。

`TodoItem` / `StepObservation` 真实字段（旧表写的 `step_id`、`risk_level` 均 0 命中）：

| 对象 | 字段（源码行） |
|---|---|
| `TodoItem`（`planning_types.py:27-42`） | `id`(uuid4) · `step_number` · `description` · `tool_to_use` · `status: pending\|running\|completed\|failed`（`TodoStatus` `:10`） · `depends_on: list[int]` · `result` |
| `StepObservation`（`:212-283`） | `step_completed_successfully` · `key_information_learned` · `remaining_plan_still_valid` · `suggested_refinements: list[StepRefinement]` · `needs_full_replan` · `replan_reason` · `goal_already_achieved` |

两条 planning 路径的分工（**都在源码里，非虚构**）：

| | 路径 A `Crew.planning` | 路径 B `Agent.planning_config` |
|--|------------------------|-------------------------------|
| 开关 | `Crew(planning=True)`（`crew.py:349`） | `Agent(planning_config=…)`（`core.py:347`） |
| 规划者 | 临时 `CrewPlanner` + 临时 planning Agent（`planning_handler.py:38` / `:83`，role = `"Task Execution Planner"` `:89`） | 该 Task 的 Agent 自身（`reasoning_handler.py:107`） |
| 规划 LLM | `Crew.planning_llm` 默认 `None`（`crew.py:353-362`）；兜底在 `CrewPlanner` 内：`planning_agent_llm or "gpt-6-luna"`（`planning_handler.py:56`；1.15.5 同处为 `"gpt-5.4-mini"`） | `PlanningConfig.llm` 默认 `None`（`planning_config.py:143-149`）→ 回退 Agent 自己的 LLM（`planner_observer.py:69` `_resolve_llm`） |
| 产物落点 | **写回 `task.description`**：`task._append_model_text(plan)`（`crew.py:1500`，`task.py:1220-1223`） | **只写 `state`**；注释明令 "Do NOT mutate task.description"（`agent_executor.py:607-609`） |
| 时机 | `prepare_kickoff` 中 `setup_agents` 之后、任何 Task 执行之前（`crews/utils.py:375-377`） | 每次 `invoke` 的 `@start` |
| 约束力 | 软：只是 prompt 文本 | 硬：Flow 按 `TodoList` 逐条派活 |
| 运行中 replan | ❌ | ✅ 三档 `reasoning_effort` |
#### 0.6.3 状态模型 `AgentExecutorState`

> 逐项核对自 `agents/agent_executor.py:165-200`（1.15.39）；本节结论保留，补上行号。

所有运行时上下文全部收敛到这个 Pydantic State 对象，Flow 无额外局部变量。

| 字段 | 用途 | 源码 |
| --- | --- | --- |
| `messages` | LLM 对话历史消息列表 | `:173` |
| `iterations` | ReAct 迭代轮次计数器 | `:174` |
| `current_answer` | 上一轮 LLM 输出 `AgentAction / AgentFinish` | `:175` |
| `is_finished` | 是否已经产出最终答案 | `:176` |
| `ask_for_human_input` / `use_native_tools` | HITL 标记 / 原生工具开关 | `:177` / `:178` |
| `pending_tool_calls` | 原生函数调用模式下待执行工具列表 | `:179` |
| `plan` | 生成的文本执行计划（`str \| None`） | `:180` |
| `plan_ready` | 计划是否生成成功 | `:181` |
| `todos: TodoList` | 拆解后的执行步骤清单（Plan‑and‑Execute 核心） | `:184` |
| `replan_count` | 动态重规划次数计数器 | `:187` |
| `last_replan_reason` | 最近一次重规划触发原因 | `:190` |
| `observations` | 每步完成后的观测字典 `{step_number: StepObservation}` | `:193` |
| `execution_log` | 审计调试日志（源码注释明确 **NOT used for LLM calls**） | `:197` |

#### 0.6.4 完整 Flow 状态跳转流程图（Mermaid）



```mermaid
flowchart TD
    A["@start() generate_plan :572"] --> B{"check_todos_available :1280"}

    B -->|has_todos| D{"get_ready_todos_method :1295"}
    B -->|"no_todos / planning_disabled"| C["initialize_reasoning :1603"]

    D -->|single_todo_ready| E["execute_todo_sequential :1330"]
    D -->|multiple_todos_ready| F["execute_todos_parallel :1447"]
    D -->|all_todos_complete| Z
    D -->|needs_replan| REP["handle_replan_now :1238"]

    E -->|step_executed| OBS{"observe_step_result :870"}
    E -->|todo_injected| C
    OBS -->|step_observed_low| LOW["handle_step_observed_low :937"]
    OBS -->|step_observed_medium| MED["handle_step_observed_medium :1009"]
    OBS -->|step_observed_high| HIGH["decide_next_action :1075"]

    LOW -->|continue_plan| D
    LOW -->|replan_now| REP
    MED -->|continue_plan| D
    MED -->|replan_now| REP
    HIGH -->|goal_achieved| GA["handle_goal_achieved :1212"]
    HIGH -->|replan_now| REP
    HIGH -->|refine_and_continue| RF["handle_refine_and_continue :1159"]
    HIGH -->|continue_plan| D
    GA --> Z
    RF --> D

    F --> PAR{"after_parallel_execution :1585"}
    PAR -->|has_todos| D
    PAR -->|all_todos_complete| Z
    PAR -->|needs_replan| REP
    REP -->|has_todos| D
    REP -->|all_todos_complete| Z

    C -->|initialized| CI["continue_iteration :2513"]
    CI --> MI{"check_max_iterations :2519"}
    MI -->|force_final_answer| FF["ensure_force_final_answer :1618"]
    MI -->|continue_reasoning| LLM1["call_llm_and_parse :1642"]
    MI -->|continue_reasoning_native| LLM2["call_llm_native_tools :1723"]
    FF -->|agent_finished| Z

    LLM1 -->|parsed| RA{"route_by_answer_type :1905"}
    LLM1 -->|parser_error| PARSER["recover_from_parser_error :3093"]
    LLM1 -->|context_error| CONTEXT["recover_from_context_length :3116"]
    RA -->|execute_tool| TOOL["execute_tool_action :1919"]
    RA -->|todo_satisfied| TC["mark_todo_complete :2565"]
    RA -->|agent_finished| Z
    TOOL -->|tool_completed| CK{"check_todo_completion :2534"}
    TOOL -->|tool_result_is_final| Z
    CK -->|todo_satisfied| TC
    CK -->|todo_not_satisfied| INC["increment_and_continue :2645"]
    TC --> CM{"check_more_todos :2626"}
    CM -->|has_todos| D
    CM -->|all_todos_complete| Z
    CM -->|needs_replan| REP

    LLM2 -->|native_tool_calls| NT["execute_native_tool :2009"]
    LLM2 -->|native_finished| Z
    LLM2 -->|todo_satisfied| TC
    LLM2 -->|continue_reasoning| LLM1
    LLM2 -->|context_error| CONTEXT
    NT -->|native_tool_completed| CN{"check_native_todo_completion :2497"}
    NT -->|tool_result_is_final| Z
    CN -->|todo_satisfied| TC
    CN -->|todo_not_satisfied| INC
    INC -->|initialized| CI
    PARSER -->|initialized| CI
    CONTEXT -->|initialized| CI

    Z["finalize :2663<br/>@listen(or_(all_todos_complete, agent_finished,<br/>tool_result_is_final, native_finished)) :2655"]
```

> 图上每个节点 = 一个真实 `@start/@router/@listen` 方法，每条边标签 = 该方法的
> `Literal[...]` 返回值（`agents/agent_executor.py`，逐条核对）。
> **旧图错在这几处**：`execute_tool_action` 返回 `tool_completed` / `tool_result_is_final`
> 而非 `todo_satisfied`（判定由独立的 `check_todo_completion` `:2534` 做）；
> `execute_todo_sequential` 还会走 `todo_injected`；native 分支缺 `native_tool_completed` /
> `native_finished` / `continue_reasoning` 三条出口；并行分支漏了 `after_parallel_execution`
> 这个节点（旧图把它当边标签）；`recover_*` 与 `increment_and_continue` 都路由回
> `initialized`，而不是直接回到循环顶。



#### 0.6.5 三大推理强度（`reasoning_effort`）

代码核心的分层决策逻辑，由 `agent.planning_config.reasoning_effort` 控制：

##### 1. `low`

- **无额外 LLM 观测调用**，使用启发式 `heuristic_observation`
- 步骤失败**默认继续往下跑**；只有观测标记 `needs_full_replan=True` 才触发重规划
- 最低 Token 开销

##### 2. `medium`

- 每一步后调用 LLM 做观测（PlannerObserver）
- **仅步骤失败并且标记需要重规划时才 replan**
- 不支持计划微调 (refine)、不支持提前目标达成检测

##### 3. `high`（最强自适应）

完整决策流水线，观测完成后可选择：

1. `goal_achieved`：任务目标提前达成，跳过剩余步骤直接结束
2. `replan_now`：全盘作废剩余计划，生成全新步骤列表
3. `refine_and_continue`：**轻量微调后续待执行步骤，不重做全部计划**（`suggested_refinements`）
4. `continue_plan`：计划有效，正常执行下一步

>
> 微调（refine）≠ 重规划 (replan)
>
>
> - refine：仅修改**pending 未执行的 todo 描述文本**，已完成结果保留，无完整计划重生成，低成本
> - replan：调用 Planner LLM，生成一套全新剩余任务清单

#### 0.6.6 并行步骤执行 `execute_todos_parallel` 关键点

```
@router("multiple_todos_ready")
async def execute_todos_parallel(self)
```

1. 筛选**无依赖冲突**的就绪任务 `get_ready_todos()`
2. 使用 `asyncio.to_thread` 在线程池中调用同步的 `StepExecutor.execute`
3. **所有并行步骤跑完以后，再逐个串行执行观测**
>
> ⚠️ 重要限制：观测逻辑无法并行，因为观测会修改共享的 AgentExecutorState
4. 每一个并行任务都拥有**隔离的 StepExecutionContext**，仅传入依赖步骤最终结果，**不会共享 LLM message 历史**。
>
> 这就是 Plan‑and‑Execute 的隔离特性：每个步骤独立执行，消息不会互相污染。

##### 并行禁用条件（`_should_parallelize_native_tool_calls`）

只要待执行工具满足任一条件就强制串行：

1. `result_as_answer=True`：工具输出即最终答案，可以短路结束
2. 设置了 `max_usage_count`：有调用次数上限

#### 0.6.7 Planning 相关类图（逐符号核对版）

```mermaid
classDiagram
    direction TB
    class BaseModel["pydantic.BaseModel"]
    class Process{
        <<enumeration>>
        sequential
        hierarchical
    }

%%===== ReAct 值对象（agents/parser.py:26 / :37）=====
    class AgentAction{
        +str thought
        +str tool
        +str tool_input
        +str text
        +str result
    }
    class AgentFinish{
        +str thought
        +str output
        +str text
    }
%%===== 原生工具调用信封（events/types/llm_events.py:177）=====
    class ToolCall{
        +str id
        +FunctionCall function
        +str type
        +int index
    }

%%===== 计划与待办（utilities/planning_types.py）=====
    class PlanStep{
        +int step_number
        +str description
        +str tool_to_use
        +list_int depends_on
    }
    class TodoItem{
        +str id
        +int step_number
        +str description
        +str tool_to_use
        +TodoStatus status
        +list_int depends_on
        +str result
    }
    class TodoList{
        +list_TodoItem items
        +get_ready_todos()
        +replace_pending_todos(new_items)
        +mark_completed(step_number, result)
        +mark_failed(step_number, result)
    }
    class StepObservation{
        +bool step_completed_successfully
        +str key_information_learned
        +bool remaining_plan_still_valid
        +list_StepRefinement suggested_refinements
        +bool needs_full_replan
        +str replan_reason
        +bool goal_already_achieved
    }
    class AgentExecutorState{
        +list messages
        +int iterations
        +plan / plan_ready
        +TodoList todos
        +int replan_count
        +str last_replan_reason
        +dict observations
        +list execution_log
    }

%%===== 执行三件套 =====
    class AgentExecutor{
        +AgentExecutorState state
        +generate_plan() start
        +invoke(inputs) dict
    }
    class AgentReasoning{
        +handle_agent_reasoning() AgentReasoningOutput
    }
    class StepExecutor{
        +execute() StepResult
    }
    class PlannerObserver{
        +observe() StepObservation
        +heuristic_observation() StepObservation
        +apply_refinements()
    }
    class CrewPlanner{
        +_handle_crew_planning() PlannerTaskPydanticOutput
        +_create_planning_agent() Agent
        +_create_tasks_summary() str
    }

%%===== 顶层业务模型 =====
    class Task{
        +str description
        +Agent agent
        +TaskOutput output
        +execute_sync() TaskOutput
        +_append_model_text(text)
    }
    class Agent{
        +str role
        +PlanningConfig planning_config
        +bool planning
        +bool reasoning_deprecated
        +planning_enabled() bool
        +execute_task() TaskOutput
    }
    class Crew{
        +List_Agent agents
        +List_Task tasks
        +Process process
        +bool planning
        +planning_llm
        +kickoff() CrewOutput
        +_handle_crew_planning()
    }
    class Memory
    class BaseTool
    class TaskOutput
    class CrewOutput

%%===== 继承 =====
    BaseModel <|-- Task
    BaseModel <|-- Crew
    BaseModel <|-- TodoItem
    BaseModel <|-- TodoList
    BaseModel <|-- PlanStep
    BaseModel <|-- StepObservation
    BaseModel <|-- AgentExecutorState
    BaseModel <|-- CrewPlanner
%%  注意：AgentAction / AgentFinish 是 @dataclass（parser.py:25 / :36），不继承 BaseModel

%%===== 真实关联 =====
    Task "*" -- "1" Agent : assigned to
    Crew "1" o-- "*" Task
    Crew "1" o-- "*" Agent
    Agent "1" ..> "1" AgentExecutor : invoke 时构造
    AgentExecutor "1" *-- "1" AgentExecutorState
    AgentExecutor ..> AgentReasoning : generate_plan
    AgentExecutor ..> StepExecutor : _ensure_step_executor :714
    AgentExecutor o-- PlannerObserver : _ensure_planner_observer :733
    AgentExecutor ..> TodoList : state.todos
    TodoList "1" o-- "*" TodoItem
    PlanStep ..> TodoItem : _create_todos_from_plan :617
    PlannerObserver ..> StepObservation : observe / heuristic
    Crew ..> CrewPlanner : crews/utils.py:377
    CrewPlanner ..> Task : _append_model_text crew.py:1500
    Agent ..> Memory : 见 §7.3

> 与旧图的差异全部是**删除虚构**：`Plan` 类、`CallbackHandler`、`KnowledgeSource`、
> `AgentExecutor._react_loop`、`AgentReasoning.generate_thought`、`StepExecutor.execute_step` /
> `fire_step_callbacks`、`PlannerObserver.runtime_plan` / `on_step_finished` / `update_plan`、
> `Crew._run_planning`、`CrewPlanner.create_plan`、`Task.execute` —— 全部 0 命中。
> crewAI 不使用 `CallbackHandler` 体系：跨切面通知走 `crewai_event_bus`（`events/` 包）与
> `BaseAgent.callbacks: list[SerializableCallable]`（`agents/agent_builder/base_agent.py:367`）。

#### 0.6.8 `Crew.planning` 时序（路径 A）

```mermaid
sequenceDiagram
    participant Crew
    participant Prep as prepare_kickoff
    participant CP as CrewPlanner
    participant PA as Planner Agent
    participant T as task_list

    Crew->>Prep: kickoff 准备
    Prep->>Prep: setup_agents
    Prep->>CP: crew.planning _handle_crew_planning
    CP->>PA: 临时 Agent 汇总全部 Task
    PA->>PA: execute_sync Pydantic plans
    CP->>T: description += plan_text
    Prep-->>Crew: ready _execute_tasks
```

#### 0.6.9 `Agent.planning_config` 时序（路径 B）

> **完整五张时序图**：[CREWAI_CORE_ENTITIES.md §3.9.7](./CREWAI_CORE_ENTITIES.md#397-agentplan-完整时序小白版)（端到端 / 规划 / 单步循环 / replan / 收尾 / ReAct 回退）。**LLM 调用点与两层 loop 详图**见本文 **§0.7**。

```mermaid
sequenceDiagram
    participant Task
    participant Agent
    participant EX as AgentExecutor
    participant AR as AgentReasoning
    participant SE as StepExecutor
    participant PO as PlannerObserver

    Task->>Agent: execute_task
    Agent->>EX: invoke → Flow kickoff
    EX->>AR: generate_plan → handle_agent_reasoning
    AR-->>EX: steps → TodoList

    loop 每个 ready todo
        EX->>SE: execute(todo) 隔离上下文
        SE-->>EX: step result
        EX->>PO: observe_step_result
        alt medium/high 且需 replan
            PO->>AR: handle_replan_now
            AR-->>EX: 新 pending todos
        else 继续
            EX->>EX: mark complete → 下一 todo
        end
    end

    EX-->>Task: AgentFinish / TaskOutput
```

> **更正（2026-12-03）**：此处原本接了第二张同主题时序图与一段 55 行的
> `def kickoff(self)`「主执行控制器」伪代码，含 `_reason_generate_plan` /
> `_validate_self_plan` / `_react_get_next_action` / `_need_replan`。`AgentExecutor`
> **没有 `kickoff` 方法**，这四个方法在全仓与整个 git 历史中均 0 命中（唯一命中的是
> §0.6.1 说的 `111111` 污染提交）。真实流程见 §0.6.11 与 §0.7.1。
#### 0.6.10 两条路径对比（planning 开 / 关）

| 对比维度 | 关闭 planning（默认） | 开启 planning（`planning=True` 或 `PlanningConfig`） |
|---|---|---|
| 前置规划 | `generate_plan` 立即 return（`agent_executor.py:582-583`） | `AgentReasoning.handle_agent_reasoning()`（`reasoning_handler.py:187`） |
| `state.plan` / `plan_ready` | 恒为 `None` / `False` | 被写入（`:600-601`） |
| `state.todos` | 空 `TodoList` | `PlanStep` → `TodoItem` 全量列表（`:617-634`） |
| 执行导航 | 无锚点，每轮 ReAct 现想 | `get_ready_todos_method`（`:1295`）按 `depends_on` 逐条派活 |
| 单步后观测 | 无 | `StepObservation`（`planning_types.py:212`）；是否调 LLM 由 `reasoning_effort` 决定 |
| 重规划 | 无 | `replan_now`（`:1238`）· `refine_and_continue`（`:1159`）· `goal_achieved`（`:1212`） |
| 循环结构 | `initialize_reasoning → check_max_iterations → call_llm_*` 一条链 | 同一条链 + todo 驱动分支；**不是** 外层 while 套内层 while |
| 计划落点 | — | 只进 `state`；源码禁止改 `task.description`（注释 `:607-609`） |

---

#### 0.6.11 两条路径的真实形态（同一个 Flow，不是两套执行器）

**路径 1 —— 默认（planning 关闭）**

```text
generate_plan :572                  # planning_enabled=False → 直接 return（:582-583）
  → check_todos_available :1280     # → "planning_disabled"
  → initialize_reasoning :1603      # @router(or_("todo_injected","no_todos","planning_disabled"))
  → continue_iteration :2513 → check_max_iterations :2519
       ├─ continue_reasoning        → call_llm_and_parse :1642（文本 ReAct）
       ├─ continue_reasoning_native → call_llm_native_tools :1723（原生工具调用）
       └─ force_final_answer        → ensure_force_final_answer :1618 → finalize
```

`state.plan` 全程 `None`、`state.todos` 保持空 `TodoList()` —— 走一步看一步。

**路径 2 —— `planning=True` / `PlanningConfig`**

```text
generate_plan :572 → AgentReasoning.handle_agent_reasoning()
  → state.plan / plan_ready（:600-601）→ state.todos = TodoList(items=…)（:617-634）
  → check_todos_available → "has_todos"
  → get_ready_todos_method :1295
       ├─ single_todo_ready    → execute_todo_sequential :1330 → step_executed
       ├─ multiple_todos_ready → execute_todos_parallel :1447 → parallel_todos_complete
       ├─ all_todos_complete   → finalize :2663
       └─ needs_replan         → handle_replan_now :1238
  → observe_step_result :870 → low / medium / high
       → continue_plan | refine_and_continue | replan_now | goal_achieved
```

> **不存在「前置 while 循环」。** 原文把路径 2 写成 `while(not plan_ready)` + `while(not finished)`
> 双层循环。现行实现是 LangGraph 式 Flow：计划生成只有一次 `@start`，重规划靠 `replan_now` /
> `needs_replan` 两条路由回到 `has_todos`，由 `replan_count` 与 `_get_max_replans()`（:759）封顶。

todo 状态机（`utilities/planning_types.py`）：

```text
pending → running → completed / failed              TodoStatus :10
mark_running :85 / mark_completed :93 / mark_failed :102
依赖判定 _dependencies_satisfied :113（completed 或 failed 都算「已结束」，避免永久阻塞下游）
get_ready_todos :133 → 决定本轮串行还是并行
replace_pending_todos :182 → replan 时只替换 pending，保留 completed / failed / running
```
---

#### 0.6.12 叠加协作（A + B 同一次 kickoff）

```text
prepare_kickoff:  CrewPlanner → task.description 含 Crew 级计划
_execute_tasks:   每个 Task → AgentExecutor
                  → AgentReasoning 读已 enrich 的 description
                  → 生成 Agent 级 TodoList → StepExecutor 逐步执行
```

横向对比见本仓库 [框架对比 05-plan-mode.md §13](../框架对比/framework-comparison/_archive/05-plan-mode.md#13-crewai--三路径规划无-writetodos)——该 CrewAI 专章已随长版一起归档，其中的「三路径」口径与 §0.6 不一致（现行只有路径 A `Crew.planning` 与路径 B `Agent.planning_config`，§13.3 的「路径 ③ Process 编排」不是一条独立规划路径），以 §0.6 为准。

#### 0.6.13 Hierarchical + Crew.planning（有/无对比摘要）

| | 无 `Crew.planning` | 有 `Crew.planning` |
|---|-------------------|-------------------|
| kickoff 前 | 直接进入 `_run_hierarchical_process` | `CrewPlanner` 先 append 各 `task.description` |
| Manager 创建 | `_create_manager_agent()` | 同上（Planner 不是 Manager） |
| 委托机制 | `DelegateWorkTool` → Worker | **不变** |
| Worker 子 Task | Manager 写的委托文本 | **不变**（通常不含 CrewPlanner 全文） |

```mermaid
sequenceDiagram
    participant Prep as prepare_kickoff
    participant CP as CrewPlanner
    participant Hier as _run_hierarchical_process
    participant M as Manager
    participant W as Worker

    Prep->>Prep: setup_agents
    opt planning=True
        Prep->>CP: _handle_crew_planning
        CP->>CP: task.description += plan
    end
    Prep->>Hier: ready
    Hier->>M: _create_manager_agent
    loop 每个 Crew Task
        Hier->>M: execute_task(enriched description)
        M->>W: DelegateWorkTool
        W-->>M: Observation
    end
```

详情与两张完整时序图：[CREWAI_CORE_ENTITIES.md §3.3.1](./CREWAI_CORE_ENTITIES.md#331-hierarchical-完整链路--crewplanning-有无对比)。

### 0.7 AgentExecutor 内 Flow 详图（ReAct vs Plan-and-Execute + LLM 调用）

> **与 §0.6 的关系**：§0.6.9 是路径 B 的**时序**；本节补 §0.6 图里没画出来的 **LLM 调用点** 与 **两层 loop**。
> **注意**：本节仅指 `Agent(planning_config=...)`（L3），不是 `Crew.planning`（L1 kickoff 前 enrich）。

#### 0.7.1 路由简图（仅 Flow `@router`，无 LLM）

```mermaid
flowchart TD
    START(["invoke → kickoff"]) --> GP["@start generate_plan"]
    GP --> RT["check_todos_available"]
    RT -->|has_todos| READY["get_ready_todos"]
    RT -->|no_todos / planning_disabled| INIT["initialize_reasoning"]
    READY --> EXEC["execute_todo_sequential"]
    EXEC --> OBS["observe_step_result"]
    OBS -->|continue_plan| READY
    OBS -->|replan_now| REPLAN["handle_replan_now"]
    REPLAN --> READY
    OBS -->|all_todos_complete| FIN["finalize"]
    INIT --> REACT["check_max_iterations"]
    REACT --> LLM["call_llm / native tools"]
    LLM -->|tool| TOOL["execute_tool"]
    TOOL --> REACT
    LLM -->|finish| FIN
    FIN --> END(["AgentFinish"])
```

#### 0.7.2 详图（标注 LLM 调用与 loop）

Plan 模式 = **外层 todo 调度 Flow** + **每步 StepExecutor 内小 ReAct** + **可选每步 PlannerObserver**；不是一个大 `state.messages` 从头跑到尾。

```mermaid
flowchart TD
    START(["invoke → kickoff"]) --> GP["@start generate_plan"]

    GP --> LLM1["LLM-1 AgentReasoning<br/>function create_reasoning_plan<br/>或文本解析；ready 前可 refine 循环"]
    LLM1 --> RT["check_todos_available"]

    RT -->|has_todos| READY["get_ready_todos"]
    RT -->|no_todos / planning_disabled| INIT["initialize_reasoning → ReAct 路径"]

    READY --> EXEC["execute_todo_sequential"]
    EXEC --> LLM2["LLM-2 StepExecutor 内循环<br/>for max_step_iterations 默认 15<br/>llm.call → tool 或 Final Answer"]
    LLM2 --> OBS["observe_step_result"]

    OBS --> EFF{"reasoning_effort?"}
    EFF -->|low| H["启发式 observation<br/>无额外 LLM"]
    EFF -->|medium / high| LLM3["LLM-3 PlannerObserver<br/>response_model=StepObservation"]
    H --> DECIDE["continue / replan / goal_achieved"]
    LLM3 --> DECIDE

    DECIDE -->|continue_plan| READY
    DECIDE -->|replan_now| LLM4["LLM-4 AgentReasoning 再规划<br/>_trigger_replan 保留已完成 todo"]
    LLM4 --> READY
    DECIDE -->|all_todos_complete| FIN["finalize 合成 AgentFinish"]

    INIT --> REACT["check_max_iterations"]
    REACT --> LLM5["LLM-5 get_llm_response / native<br/>共享 state.messages"]
    LLM5 -->|tool| TOOL["execute_tool"]
    TOOL --> REACT
    REACT -->|max_iter| FIN
    LLM5 -->|finish| FIN
    FIN --> END(["AgentFinish"])
```

#### 0.7.3 LLM 调用一览

| ID | 阶段 | 触发节点 | 调用方 | API | 用哪个 LLM | 循环 |
|----|------|----------|--------|-----|------------|------|
| **LLM-1** | 初始规划 | `generate_plan` | `AgentReasoning` | `llm.call` + `create_reasoning_plan` function；fallback 纯文本 | `planning_config.llm` 或 `agent.llm` | `ready=False` 时 `_refine_plan_if_needed`（最多 `max_attempts`） |
| **LLM-2** | 单步执行 | `execute_todo_sequential` | `StepExecutor` | `llm.call` → `process_llm_response` → tool / finish | **执行 LLM**（`executor.llm`） | 每 todo 最多 `max_step_iterations`（默认 15） |
| **LLM-3** | 单步观察 | `observe_step_result` | `PlannerObserver` | `llm.call(..., response_model=StepObservation)` | `planning_config.llm` 或 `agent.llm` | 每 todo 至多 1 次（medium/high） |
| **LLM-4** | 动态重规划 | `handle_replan_now` | `AgentReasoning` | 同 LLM-1，带已完成步骤上下文 | 同 LLM-1 | 受 `max_replans` 限制（默认 3） |
| **LLM-5** | ReAct 回退 | `call_llm_and_parse` / `call_llm_native_tools` | `AgentExecutor` | `get_llm_response` 或 native tool_calls | `executor.llm` | 直到 `AgentFinish` 或 `max_iter` |

**源码入口**：

| 组件 | 路径 |
|------|------|
| Flow 路由 | `agents/agent_executor.py`（`@start` / `@router` / `@listen`） |
| 规划 | `utilities/reasoning_handler.py` → `handle_agent_reasoning` |
| 单步执行 | `agents/step_executor.py` → `execute` / `_execute_text_parsed` |
| 观察 | `agents/planner_observer.py` → `observe` |
| 配置 | `agent/planning_config.py` → `PlanningConfig` |

#### 0.7.4 两层 loop 与上下文隔离

| Loop | 范围 | 消息列表 | 终止条件 |
|------|------|----------|----------|
| **外层** | `has_todos` → execute → observe → continue/replan | `AgentExecutorState.todos` + `execution_log`（审计用，**不**喂给 LLM） | 全部 todo 完成 / `goal_achieved` / `max_replans` |
| **内层（Plan）** | `StepExecutor.execute` 单步 | **每步新建** `messages`（system + user）；只注入依赖步骤的 **result 字符串** | `AgentFinish` 或 `max_step_iterations` |
| **内层（ReAct）** | `initialize_reasoning` 路径 | **共享** `state.messages`（跨迭代累积） | `AgentFinish` 或 `max_iter` |

```text
Plan 路径上下文边界：
  StepExecutor 不读写 AgentExecutor.state.messages
  依赖传递：todo.depends_on → StepExecutionContext.dependency_results（仅最终 result）
  观察输入：completed_step + result + remaining_todos（非完整 tool trace）
```

#### 0.7.5 `reasoning_effort` 与观察行为

| `reasoning_effort` | 每步 LLM-3 观察 | 失败后 | 成功后 |
|--------------------|-----------------|--------|--------|
| **low** | ❌ 启发式（除非 `observe_steps=True`） | 仅 `needs_full_replan` 时 `replan_now` | 标完成 → `continue_plan` |
| **medium**（默认） | ✅ | `replan_now` | 标完成 → 继续（无 refine） |
| **high** | ✅ | 完整 decide 管道 | 可 refine 剩余 todo / `goal_achieved` 提前结束 |

`observe_steps=False` 可在任意 effort 下关闭 LLM-3。

#### 0.7.6 何时走 ReAct 而非 Plan 步进

| 条件 | 路径 |
|------|------|
| 无 `planning_config`（`planning_enabled=False`） | 直接 `initialize_reasoning` → LLM-5 |
| 有 planning 但 `generate_plan` 未产出 steps | `check_todos_available` → `no_todos` → ReAct |
| Legacy `todo_injected`（旧模式注入 todo 到 messages） | ReAct + 可选 `mark_todo_complete` |

与 §0.6.9 时序图对照阅读：[CREWAI_CORE_ENTITIES.md §3.9.7](./CREWAI_CORE_ENTITIES.md#397-agentplan-完整时序小白版)。

### 0.8 正交维度速查（读晕时回来对表）

与 [框架对比 05-plan-mode.md §1.5](../框架对比/framework-comparison/_archive#15-正交四维plan--编排者--执行单元--execute) 的 O/X taxonomy 对齐（现行精简版把同一维度收在 [§3 正交四维](../框架对比/framework-comparison/05-plan-mode.md#3-正交四维选型用) 但不再编号，下表沿用归档版编号）：

| 维度 | CrewAI 典型落点 |
|------|-----------------|
| **Plan** | Crew.planning / planning_config / Task 图 |
| **编排者** | Crew Process（O3/O4）、AgentExecutor Flow（O2）、用户 Flow（O2） |
| **执行单元** | Task→Agent（X3+X1）；Manager 委托 Worker（X3）；`delegate` tool |
| **Execute** | Native `tool_calls` + `role=tool`（§5.0.5） |

### 0.9 能力地图（Memory / Skill / 委托 / Planning / Loop）

读完全文前，用这张表定位「能力落在哪一层」：

| 能力 | 配置入口 | 生效层级 | 运行时行为 | 源码入口 |
|------|----------|----------|------------|----------|
| **Memory** | `Crew(memory=True)` / `Agent(memory=...)` / `Flow` 自带 memory | L1 Crew + L2 Agent + L0 Flow | kickoff 后 `extract_memories` → 向量存储；下轮 `recall` 注入 prompt 或 `recall`/`remember` 工具 | `crew.create_crew_memory()`、`unified_memory.py` |
| **Knowledge** | `Crew/Agent(knowledge_sources=...)` | L1 Crew + L2 Agent | 构造时 `add_sources`；Task 前 LLM 改写 query → `knowledge.query` → append `task_prompt` | `knowledge/`、`agent/utils.py` `handle_knowledge_retrieval` |
| **Skill** | `Agent(skills=[Path])` / `Crew(skills=...)` | L2 Prompt 组装 | `discover_skills` → `activate_skill` → `Prompts._build_skill_block()` → system `<skills>` | `skills/loader.py` |
| **Planning（Crew）** | `Crew(planning=True)` | L1 kickoff 前 | `CrewPlanner` append `task.description` | `planning_handler.py` |
| **Planning（Agent）** | `Agent(planning_config=...)` | L3 AgentExecutor Flow | `generate_plan` → todos → `StepExecutor` → `PlannerObserver`（**§0.7** LLM-1～4 + 两层 loop） | `reasoning_handler.py`、`agent_executor.py` |
| **Peer 委托** | `Agent(allow_delegation=True)` + sequential | L2 同 Task 的 agent | 注入 `Delegate work to coworker` → 调另一 Agent `execute_task` | `delegate_work_tool.py` |
| **Manager 委托** | `Process.hierarchical` + `manager_llm` | L1 Manager 执行 Task | Manager 的 `AgentTools` → 同上委托工具 → Worker | `crew._create_manager_agent()` |
| **Tool loop** | `Agent(tools=[...])` + MCP | L3 | `call_llm` → `tool_calls` → `role=tool` → 循环 | `agent_executor.py` |
| **用户 Flow** | `class X(Flow)` + `@start/@listen` | L0 | `kickoff_async` 跑 listener 图；可内嵌 `Crew.kickoff()` | `flow/runtime/` |
| **Checkpoint** | `Crew/Flow/Agent(checkpoint=...)` | 各层 | 事件驱动写盘；`from_checkpoint()` 恢复 | `state/checkpoint_config.py` |

### 0.10 Memory 流程设计

> **本节已按现行源码重写**：crewAI `1.15.39-1-g83d7407aa`，核查日期 2026-12-03。旧版描述的「短期 / 长期 / 实体 / 外部」四类记忆体系在 v1.10 已被整体删除，逐条失效对照见 [CHANGES_2026-12.md](./CHANGES_2026-12.md)。

**一句话**：v1.15 只有**一个** `Memory` 类（`memory/unified_memory.py`，1117 行）+ **一个** LanceDB 向量库。四类记忆、`ContextualMemory` 调度层、Chroma/SQLite 记忆后端**都不存在**（`grep -rn "class LongTermMemory\|ShortTermMemory\|EntityMemory\|ExternalMemory"` → 0 命中）。原来靠「记忆类型」划分职责，现在改由 **scope 路径** + **`MemoryScope` / `MemorySlice` 视图**承担。

**四种挂载形态**：

| 挂载 | 字段类型与默认 | 谁创建 | root scope |
|------|----------------|--------|-----------|
| `Crew(memory=True)` | `bool \| Memory \| MemoryScope \| MemorySlice \| None`，默认 **`False`**（`crew.py:258-270`） | `create_crew_memory()`（`@model_validator(mode="after")`，`crew.py:666-701`） | `/crew/<sanitize_scope_name(name)>` |
| `Crew(memory=<实例>)` | 同上 | 用户自配 | **不覆盖**用户给的 root_scope（`crew.py:695-698`） |
| `Agent(memory=...)` | 同类型，默认 **`None`**（`agents/agent_builder/base_agent.py:385-399`） | `resolve_memory()`（`:639-651`；`True` → `Memory(llm=self.llm)`） | 无；写入时挂到 `{crew root}/agent/<role>`（`agents/agent_builder/base_agent_executor.py:57-58`） |
| `Flow` | `Memory \| MemoryScope \| MemorySlice \| None`，默认 `None`，**类型里没有 `bool`**（`flow/runtime/__init__.py:613-620`） | `_flow_post_init` **自动创建**（`:893-897`），除非 `_skip_auto_memory` | `/flow/<definition.name>` |

> 默认值不对称，是常见踩坑点：**Crew 默认关，Flow 默认开**。

**旧 → 新 关键差异**：

| 旧文档说法 | 现行事实 | 证据 |
|-----------|---------|------|
| 四类记忆 + `ContextualMemory` 调度层 | 单一 `Memory`；scope 树代替类型划分 | `ls memory/`、`memory/unified_memory.py:86` |
| 存 Chroma（短期/实体）+ SQLite（长期） | LanceDB 默认；可选 `"qdrant-edge"`；SQLite 只剩 kickoff 输出 | `memory/unified_memory.py:92-95`、`:237-256`、`memory/storage/kickoff_task_outputs_storage.py:20` |
| `LongTermMemory.save()/search()` | `remember()` / `remember_many()` / `recall()` / `update()` / `forget()` | `unified_memory.py:435-909` |
| 记忆类型自动隔离 | 用 `root_scope` + `/agent/<role>` 路径隔离；另有 `source` + `private` 可见性隔离 | `crew.py:676`、`base_agent_executor.py:58`、`memory/types.py:60-73` |
| 写记忆是「后台线程」（未说细节） | 单 worker 线程池 + 读屏障，见下 | `unified_memory.py:170-174`、`:718` |

**Crew 路径（最常见）**：

```text
Crew 构造期
  → _ensure_memory_kind 给 legacy dict 回填 memory_kind 判别式（memory/memory_scope.py:20-36）
  → create_crew_memory()：memory is True →
       Memory(embedder=build_embedder(crew.embedder), llm=crew._memory_llm(),
              root_scope=f"/crew/{sanitize_scope_name(name)}")            # crew.py:674-694
  → 存入 PrivateAttr _memory（crew.py:219）；**从不赋值给 agent.memory**
kickoff
  → 每个 Task：Agent._prepare_task_execution（agent/core.py:708-734）
       └─ _retrieve_memory_context（:803-869）
            memory = agent.memory or crew._memory                         # :830-832
            matches = memory.recall(task.description, limit=5)            # :835
            task_prompt += "# Memories from past conversations:\n…"       # :837-841
  → _prepare_tools → _add_memory_tools：memory 解析到就**自动**挂 Search memory / Save to memory
       （crew.py:1709-1711、:1818-1830；没有 opt-in/opt-out 开关）
  → AgentExecutor Re-Act 循环
  → AgentFinish → _save_to_memory（base_agent_executor.py:31-70）
       跳过条件：memory 为 None / 无 task / memory.read_only / 输出是 Delegate work to coworker
       extracted = memory.extract_memories("Task:…\nAgent:…\nResult:…")   # :52  LLM 抽取
       memory.remember_many(extracted, agent_role=…,
                            root_scope=f"{base}/agent/{sanitize(role)}")   # :58-62  提交后台，立即返回
kickoff 结束
  → _create_crew_output 内、发 CrewKickoffCompletedEvent **之前**：_drain_memory_writes()（crew.py:1992 → 1917-1946）
  → 异常路径兜底：kickoff()/akickoff() 的 finally（crew.py:1101、:1323）
```

```mermaid
sequenceDiagram
    participant C as Crew
    participant A as Agent
    participant EX as AgentExecutor
    participant M as Memory(单一)
    participant DB as LanceDB

    C->>C: memory=True → create_crew_memory()（root_scope=/crew/x）
    C->>A: execute_task（tools 自动含 Search memory / Save to memory）
    A->>M: recall(task.description, limit=5)
    M->>M: drain_writes() 读屏障
    M->>DB: 向量检索（scope 前缀 /crew/x）
    DB-->>M: (record, score)
    M-->>A: MemoryMatch[]（composite 重排）
    A->>A: task_prompt += "# Memories from past conversations:"
    A->>EX: Re-Act 工具循环
    EX-->>A: AgentFinish
    A->>M: extract_memories(output) → remember_many(root_scope=/crew/x/agent/role)
    M--)M: 提交 memory-save 单线程池（EncodingFlow，立即返回）
    C->>M: _drain_memory_writes()（发 CrewKickoffCompletedEvent 前）
    M->>DB: 后台编码：去重→合并→delete/update/insert
```

**写入是异步的，读取有屏障**（旧文档只说「后台线程」，这里是精确机制）：

| 机制 | 现行实现 | 证据 |
|------|---------|------|
| 执行器 | `ThreadPoolExecutor(max_workers=1, thread_name_prefix="memory-save")` → 同一 `Memory` 实例的所有写入（含 LLM 调用）**全局串行** | `unified_memory.py:170-174` |
| contextvar 传播 | `ctx = copy_context()` → `ctx.run(fn, ...)`，事件总线 scope / hooks 可跨线程续上 | `:310-314` |
| 池已关闭兜底 | `except RuntimeError:` → 在调用线程**同步执行**，包成已完成 Future，不登记 pending | `:315-323` |
| `remember()` | 同一个池，但 `future.result()` **阻塞** | `:490-501` |
| `remember_many()` | **非阻塞，且永远返回 `[]`**——不能把返回值当写入结果 | `:566`、`:584` |
| 读屏障 | `recall()` 第一行 `drain_writes()`；内部用 `future.exception()` 阻塞而**不重抛** | `:718`、`:355-368` |
| 失败上报 | done-callback 里 emit `MemorySaveFailedEvent`，整个回调用 `except Exception: pass` 包住（退出期安全） | `:329-353` |

**与 Flow.state 的区别**（旧结论仍成立）：`Flow.state` 是**同一次 flow run 内的 Python 状态**；`Memory` 是**跨 run 持久化**。补充两点：`@persist` 只持久化 flow state，与 `Memory` **无耦合**（`flow/persistence/decorators.py`）；Flow 侧唯一自动写记忆的路径是 HITL 的 `learn`（`flow/human_feedback.py:342`、`:404`、`:433`）。

**Flow 路径与 Crew 的三点差异**：

| | Crew | Flow |
|---|---|---|
| 默认 | 关（`False`） | 开（自动 `Memory(root_scope="/flow/…")`） |
| 是否自动注入 prompt / 挂工具 | 是 | **否**——只暴露 `Flow.recall()` / `remember()` / `extract_memories()` 给用户手调（`flow/runtime/__init__.py:1005-1081`） |
| drain 时机 | `_create_crew_output` + finally | `FlowFinishedEvent` 前（`:1687`、`:2555`）+ finally（`:2587`）+ `_emit_flow_failed`（`:2749`） |

详见 **§7**；Memory / Knowledge 导读见 [06-memory.md](../框架对比/framework-comparison/06-memory.md)（该导读按 M1–M5 分层做横切，**其 §4「框架设计画像」表未收录 crewAI**——crewAI 的对应画像见本节与 §7）。现行源码：`memory/unified_memory.py`、`memory/encoding_flow.py`、`memory/recall_flow.py`、`memory/analyze.py`、`memory/memory_scope.py`、`memory/types.py`、`memory/storage/{backend,factory,lancedb_storage,qdrant_edge_storage}.py`、`translations/en.json`。

---

### 0.10.1 Knowledge（RAG）流程设计

> 按 crewAI `1.15.39-1-g83d7407aa` 校准（2026-12-03）。`file:line` 相对 `crewAI/lib/crewai/src/crewai/`。

**与 Memory 正交**：`knowledge_sources` 索引 **静态文档 chunk**；每个 Task 前 **LLM 改写 query → 向量检索 → append 到 `task_prompt` 尾部**。不进 `messages`，**不写回 Memory**（`Memory.remember()` 无任何 knowledge 调用点）。

| 挂载 | 构造 | collection 名 | 检索入口 |
|------|------|---------------|----------|
| `Crew(knowledge_sources=...)` | `create_crew_knowledge()`（`@model_validator(mode="after")`，`crew.py:713-733`）→ `Knowledge(...).add_sources()` | **`knowledge_crew`**（`collection_name="crew"`，`crew.py:726`；前缀在 `knowledge/storage/knowledge_storage.py:71-73`） | `Crew.query_knowledge()`（`crew.py:2190-2199`）/ `aquery_knowledge()`（`:2200-2208`） |
| `Agent(knowledge_sources=...)` | `set_knowledge(crew_embedder)`（`agent/core.py:604-621`） | **`knowledge_<role>`**（`collection_name=self.role`，`agent/core.py:617`） | `agent.knowledge.query()` |
| 两者都没有 collection 名 | — | **`knowledge`**（无 collection_name 时的兜底，`knowledge_storage.py:73`） | — |

**Task 内顺序**（`Agent.execute_task`，`agent/core.py`，逐行）：

```text
:1038  task_prompt = self._prepare_task_execution(task, context)
            └─ :734  return self._retrieve_memory_context(task, task_prompt)   ← Memory
:1041  task_prompt = handle_knowledge_retrieval(...)                          ← Knowledge（agent + crew 两级都查）
:1053  task_prompt = self._finalize_task_prompt(task_prompt, tools, task)      ← Skill / tools
```

即 **Memory 先、Knowledge 后**，两者都是往同一个 `task_prompt` 尾部追加（`agent/utils.py:163-181`：先 `task_prompt += agent.agent_knowledge_context`，再 `+= agent.crew_knowledge_context`——所以 agent 私有知识在前，crew 共享知识在后）。异步路径同构（`:1198 → :1201 → :1206`）。

**改写 query 这一步**（`agent/core.py:1618-1650` `_get_knowledge_search_query`）：模板取自 i18n，**不是硬编码**：

| 键（`translations/en.json`） | 内容 |
|---|---|
| `knowledge_search_query`（`:35`） | `The original query is: {task_prompt}.` |
| `knowledge_search_query_system_prompt`（`:36`） | 「rewrite the user query so that it is optimized for retrieval from a vector database… Do not include any other text than the rewritten query… There will be some extra context provided that might need to be removed such as expected_output formats structured_outputs and other instructions.」 |

LLM 不是 `BaseLLM` 时记 warning 并放弃改写（`:1632-1636`）。检索失败发 `KnowledgeSearchQueryFailedEvent`；**`HookAborted` 上抛终止任务，其它异常降级为「无知识」**（`agent/utils.py:190-206`）。

**默认参数**：`KnowledgeConfig`（`knowledge/knowledge_config.py:12-16`）= `results_limit=5`、`score_threshold=0.6`；`get_knowledge_config()` 直接 `model_dump()`（`agent/utils.py:113-122`），未配置时传 `{}` → 落到 `Knowledge.query(query, results_limit=5, score_threshold=0.6)` 的默认值（`knowledge/knowledge.py:135-137`）。

**默认存储：仍是 ChromaDB**（这点与 Memory 不同，Memory 已换 LanceDB，Knowledge 没换）：
- `KnowledgeStorage._init_client` 直接用 `crewai.rag.chromadb.config.ChromaDBConfig`（`knowledge/storage/knowledge_storage.py:10-11,79-88`）；
- 无 embedder 时走进程级 RAG client，默认配置模块 `crewai.rag.chromadb.config`（`rag/config/constants.py:8` → `rag/config/utils.py:40-59,62-82`）；
- 可插拔 seam：`set_knowledge_storage_factory()`（`knowledge/storage/factory.py:35-45`，注释自陈与 `crewai_core.lock_store.set_lock_backend` 同构，只对**之后构造**的 `Knowledge` 生效，显式 `storage=` 实例永远优先）；`rag/` 下另有 `qdrant/` provider。

**`knowledge_sources` 传 dict 列表已被支持**：`_resolve_knowledge_sources`（`BeforeValidator`，`crew.py:371-378`）按 `source_type` 查 `_KNOWN_SOURCES` 反序列化，未知 tag 直接 `ValueError`（`knowledge/knowledge.py:34-56`）——旧文档若说「必须传实例」已不实。

**与 Memory 的边界（常被混）**：

| | Memory | Knowledge |
|---|---|---|
| 内容来源 | 运行时写入（`_save_to_memory` / `Save to memory` 工具） | 启动时索引的静态文件 |
| 向量库 | LanceDB（默认）/ Qdrant Edge | ChromaDB（默认）/ rag provider |
| 注入位置 | `en.json:10` 片段 → `{input}` 内 | 直接 append 到 `task_prompt` |
| 写回 | 有 | **无** |
| 相似度阈值 | `min_score`（存储层）+ composite（重排） | `score_threshold=0.6` |

深潜与跨框架对照见 [06-memory.md](../框架对比/framework-comparison/06-memory.md)。

### 0.11 Skill 流程设计

CrewAI Skill **不是**独立 tool，而是 **Prompt 注入**（与 Cursor/Hermes skill tool 不同）。

```text
Agent(skills=[path]) 或 Crew(skills=[...])
  → setup_agents() / Agent.set_skills()
  → load_skills() → discover_skills() 扫描 SKILL.md
  → activate_skill() 提升到 INSTRUCTIONS 级（crew 级 skill 常自动 activate）
  → Prompts._build_skill_block() → system 内 <skill name="...">...</skill>
  → 进入 AgentExecutor loop（模型按 skill 正文行事，无单独 "load_skill" tool）
```

| 披露级别 | 注入内容 |
|----------|----------|
| `METADATA` | name + description（默认 discover） |
| `INSTRUCTIONS` | 完整 SKILL.md 正文 |
| `RESOURCES` | 含 references 等（视 loader） |

```mermaid
flowchart LR
    S[SKILL.md 目录] --> D[discover_skills]
    D --> A[activate_skill]
    A --> F[format_skill_context]
    F --> P[Prompts system 块]
    P --> EX[AgentExecutor loop]
```

详见 **§8**；可运行示例：`examples/crewai-hermes-demo/skills/brief-writer/`。

### 0.12 主子 Agent / 委托（两种模式）

CrewAI **没有** deepagents 式 `task` 子 graph；多 Agent 协作靠 **Task 图 + 委托工具**。

| 模式 | 何时用 | 谁执行 Task | 如何调用「子 Agent」 |
|------|--------|-------------|----------------------|
| **Sequential** | 线性流水线 | `task.agent` | 可选 **peer 委托**：`allow_delegation=True` → `Delegate work to coworker` |
| **Hierarchical** | Manager 协调 | **恒为 `manager_agent`** | Manager 的 `AgentTools(agents=workers)` → 同一委托工具调 Worker |

**委托工具内部**（`delegate_work_tool.py`）：

```text
Manager/Agent 调用 Delegate work to coworker
  → 解析 coworker role + task 描述
  → target_agent.execute_task(临时 Task)
  → Worker 完整走 AgentExecutor loop
  → 结果字符串返回 Manager 的 Observation
```

**主子 vs 平级**：

- **主子（Hierarchical）**：外层编排者是 Manager；Worker **不**直接接 Task 循环，只被委托调用。
- **平级（Sequential + delegation）**：各 Task 仍由绑定 agent 执行；delegation 是 loop 内的 **可选 shortcut**。

横向对比：[框架对比 04-multi-agent.md](../框架对比/framework-comparison/04-multi-agent.md)（现行版第 64 行即「crewAI | MA4 | Process 定义 | —」；CrewAI = MA4 + 委托工具，非 MA1 `task` thread）。

### 0.13 Flow、Crew、Agent 引用与调用关系

**层级（上 → 下）**：

```text
L0 用户 Flow          ConceptsDemoFlow / ResearchFlow
L1  Crew              crew.kickoff()
L2  Agent             agent.execute_task()
L3  AgentExecutor     executor.invoke() → 内层 Flow.kickoff()
```

**谁引用谁**：

| 从 | 到 | 典型写法 |
|----|-----|----------|
| **Flow → Crew** | `@listen` 方法内 | `Crew(...).kickoff(inputs={...})` |
| **Flow → Agent** | 少见；一般经 Crew 或 | `agent.kickoff("...")` |
| **Crew → Agent** | Task 循环 | `task.execute_sync(agent=...)` |
| **Agent → AgentExecutor** | 每次 task | `create_agent_executor().invoke(...)` |
| **Agent → Agent（委托）** | tool call | `Delegate work to coworker` |
| **Crew / Agent → Flow 上下文** | `FlowTrackable` | 在 Flow 内 `Crew()` 自动带 `_flow_id` |

**用户 Flow 嵌 Crew 最小模式**：

```python
from crewai import Agent, Crew, Task
from crewai.flow import Flow, listen, start

class AppFlow(Flow):
    @start()
    def init(self, topic: str):
        self.state["topic"] = topic
        return topic

    @listen(init)
    def run_crew_phase(self, topic: str):
        agent = Agent(role="Analyst", goal="Summarize", backstory="...")
        task = Task(description="Summarize: {topic}", agent=agent)
        crew = Crew(agents=[agent], tasks=[task], memory=True)
        return crew.kickoff(inputs={"topic": topic}).raw

AppFlow().kickoff(inputs={"topic": "..."})
```

**两种 Flow 别混**：

| | 用户 `crewai.flow.Flow` | `AgentExecutor(Flow)` |
|--|-------------------------|------------------------|
| 你写吗？ | ✅ `@start` / `@listen` | ❌ 框架固定 ~30 个 router |
| 调用 | `MyFlow().kickoff()` | `Agent.execute_task()` 内部自动 |
| 状态 | `self.state` 业务字段 | `AgentExecutorState.messages/todos` |

### 0.14 端到端时序（一次完整 run）

下面把 **Flow + Crew + Memory + Skill + Planning + 委托 + tool loop** 叠在一张图里（虚线 = 可选路径）：

```mermaid
sequenceDiagram
    participant U as 用户
    participant F as 用户 Flow L0
    participant C as Crew L1
    participant M as Memory
    participant T as Task
    participant A as Agent L2
    participant P as Prompts+Skill
    participant EX as AgentExecutor L3
    participant LLM as LLM
    participant W as Worker Agent

    U->>F: Flow.kickoff(inputs)
    F->>F: @start 写 state

    F->>C: @listen 内 Crew.kickoff()
    C->>M: create_crew_memory / recall 可选
    C->>C: prepare_kickoff / Crew.planning 可选

    loop 每个 Task
        C->>T: execute_sync
        T->>A: execute_task
        A->>P: build system+user（含 skills 块）
        P->>M: recall 注入 可选
        A->>EX: invoke
        EX->>EX: generate_plan 可选
        loop tool loop
            EX->>LLM: messages + tools
            LLM-->>EX: tool_calls / final
            alt 普通 tool
                EX->>EX: execute_tool
            else 委托 Worker 可选
                EX->>W: execute_task
                W-->>EX: 摘要
            end
        end
        EX-->>A: AgentFinish
        A->>M: extract_memories / save 可选
        T-->>C: TaskOutput
    end

    C-->>F: CrewOutput
    F->>F: @listen 下一阶段 可选
    F-->>U: 最终结果
```

**读代码顺序（一次 kickoff）**：

```text
flow/runtime/__init__.py     kickoff_async（若用用户 Flow）
crew.py                      kickoff → _execute_tasks
crews/utils.py               prepare_kickoff / prepare_task_execution
task.py                      execute_sync
agent/core.py                execute_task → create_agent_executor
agents/agent_executor.py      invoke（:3132）→ generate_plan / ReAct routers
utilities/prompts.py         skill + memory 块进 system
memory/unified_memory.py     recall / extract / remember
knowledge/knowledge.py       add_sources / query（Task 前 RAG）
```

### 0.15 章节索引（本文档结构）

| 章节 | 内容 | 与 §0 关系 |
|------|------|------------|
| **§0** | 导航、四层栈、协作、Memory/Skill/委托、端到端图 | **先读** |
| §1–2 | 产品概述、组件鸟瞰 | 背景 |
| §3–4 | Agent 模型、Prompt 组装 | L2 细节 |
| §5 | AgentExecutor loop、Native tools | L3 细节 |
| §6 | MCP、Hooks、Checkpoint、Planning 展开 | 横切 |
| §7–8 | Memory、Knowledge、Skill 源码级 | §0.10–§0.11 深潜；跨框架分层见 [框架对比 06-memory.md](../框架对比/framework-comparison/06-memory.md)，CrewAI 的 Knowledge/Memory 源码细节在已归档的 [_archive/06-memory.md](../框架对比/framework-comparison/_archive/06-memory.md) |
| §9 | Tools | L3 工具层 |
| §10 | Crew kickoff、Process | L1 深潜 |
| §11 | 事件总线、用户 Flow、**@router 分支** | L0 深潜 |
| §12 | Lite `agent.kickoff()` | 无 Crew 入口 |
| §14–15 | 框架对比、源码索引 | 查阅 |

---

## 1. 系统概述

CrewAI 是一个**多智能体协作框架**,专注于让多个 Agent 协同工作完成复杂任务。与单 Agent 框架不同,CrewAI 强调**角色分工、层级管理和团队协作**。

### 1.1 核心特性

- **角色驱动设计**:每个 Agent 有明确的 role(角色)、goal(目标)、backstory(背景故事)
- **多 Agent 协作**:支持 Sequential(顺序)、Hierarchical(层级)；Task 级 `async_execution` 并行（**非**独立 `Process.parallel`）
- **工具生态系统**:丰富的内置工具和自定义工具支持
- **记忆系统**:单一 `Memory` 门面 + LanceDB 向量库，按 scope 路径隔离（§0.10 / §7）；run 内对话在 `AgentExecutorState.messages`，不属于记忆库
- **技能系统**:可复用的 Skills 模块
- **人类反馈循环**:Human-in-the-loop 机制
- **MCP 集成**:Model Context Protocol 支持
- **事件总线**:基于 `crewai_event_bus` 的事件驱动架构
- **Guardrails**:输出验证和质量控制
- **Checkpointing**:执行状态持久化和恢复

### 1.2 技术栈

- **Python 3.10+**：主开发语言
- **Pydantic**：数据验证和配置管理
- **LangChain**：底层 LLM 抽象（可选）
- **Asyncio**：异步执行支持
- **ChromaDB/Faiss**：向量数据库（记忆系统）

### 1.3 架构要点（对齐 `lib/crewai/src/crewai/`）

- **默认执行器**：`AgentExecutor`（`agent/core.py` → `executor_class=AgentExecutor`）；`CrewAgentExecutor` 已 deprecated
- **Loop**：`while not AgentFinish` + `iterations` 计数；或 `AgentExecutor` 的 Flow `@router` 图
- **消息追加（现代默认）**：`assistant.tool_calls` + `role=tool`（OpenAI Chat Completions 规范）；ReAct 文本路径仅作 legacy fallback
- **Skills**：`Agent.skills` / `Crew.skills` + `SKILL.md` → system prompt `<skills>` 块
- **MCP**：`Agent.mcps` → `MCPToolResolver.resolve()` → 合并进 task tools
- **Checkpoint**：`CheckpointConfig(on_events=...)` 事件驱动；`from_checkpoint()` / `fork()`
- **Hooks**：legacy `register_*_hook` + 新 `@on(InterceptionPoint)` / `HookAborted`

---

## 2. 整体架构

> **高层总图见 §0.3**；五元关系（Flow/Crew/Process/Task/Agent）见 [CREWAI_CORE_ENTITIES.md](./CREWAI_CORE_ENTITIES.md) §1.5。
> 本节：**核心实体** 与组件依赖鸟瞰（与源码一致）。

### 2.1 核心实体关系（含 Task、Process）

```mermaid
flowchart TB
    subgraph L0["L0 Flow 用户工作流"]
        Flow[Flow<br/>state + @start/@listen]
    end

    subgraph L1["L1 Crew 团队编排"]
        Crew[Crew<br/>kickoff 入口]
        Process[Process<br/>sequential / hierarchical]
        Task1[Task 1]
        Task2[Task 2]
        Crew --> Process
        Crew --> Task1
        Crew --> Task2
        Task2 -.->|context| Task1
    end

    subgraph L2["L2 Agent 工人"]
        A1[Agent A<br/>task.agent]
        A2[Agent B]
        Mgr[Manager Agent<br/>仅 hierarchical]
    end

    subgraph L3["L3 单 Task 内循环"]
        Exec[AgentExecutor<br/>内层 Flow]
    end

    subgraph X["横切 + 基础设施"]
        Mem[Memory]
        Skill[Skill]
        LLM[LLM]
        Tools[Tools / MCP]
    end

    Flow -->|crew.kickoff| Crew

    Process -->|sequential| A1
    Process -->|sequential| A2
    Process -->|hierarchical| Mgr
    Mgr -->|DelegateWorkTool| A1
    Mgr -->|DelegateWorkTool| A2

    Task1 -->|execute_sync| A1
    Task2 -->|execute_sync| A2
    Task1 -->|hierarchical 时| Mgr
    Task2 -->|hierarchical 时| Mgr

    A1 --> Exec
    A2 --> Exec
    Mgr --> Exec

    Crew --> Mem
    A1 --> Skill
    Exec --> LLM
    Exec --> Tools
```

**读图要点**：

1. **Task** 是 Crew 内的**单个工作单**；`tasks[]` 是有序列表，`_execute_tasks()` 按顺序逐个取出 Task 交给 Agent 执行（Task 本身不是队列）。
2. **Process** 是 Crew 上的**策略字段**（`process.py` 枚举），决定每个 Task 调用 `_get_agent_to_use()` 时返回 `task.agent` 还是 `manager_agent`。
3. **Flow** 在 L0，可串多个 Crew；**Task** 在 L1，不跨 Crew（跨阶段用 `Flow.state`）。
4. hierarchical 时 **Task 仍线性执行**，但执行者是 Manager；Worker 通过委托工具在 Manager 的 `execute_task` 内被调用。

### 2.2 组件与集成层（鸟瞰）

```mermaid
graph TB
    subgraph UI["User Interface"]
        CLI[CLI]
        SDK[Python SDK]
    end

    subgraph Core["核心实体（用户代码直接构造）"]
        FlowE[Flow]
        CrewE[Crew + Process]
        TaskE[Task]
        AgentE[Agent]
    end

    subgraph Runtime["运行时引擎"]
        Prep[prepare_kickoff]
        Loop[_execute_tasks]
        Executor[AgentExecutor]
    end

    subgraph Support["横切组件"]
        Prompt[Prompt Builder]
        Memory[Memory System]
        Tools[Tool Registry]
    end

    subgraph External["外部集成"]
        LLM[LLM Providers]
        VectorDB[Vector DB]
        MCP[MCP Servers]
    end

    CLI --> FlowE
    SDK --> CrewE

    FlowE --> CrewE
    CrewE --> Prep --> Loop
    Loop --> TaskE
    TaskE --> AgentE --> Executor

    AgentE --> Prompt
    AgentE --> Memory
    AgentE --> Tools

    Executor --> LLM
    Memory --> VectorDB
    Tools --> MCP
```

### 2.3 实体对照表

| 实体 | 源码 | 在架构中的角色 |
|------|------|----------------|
| **Flow** | `flow/` | L0 业务编排；`kickoff(inputs)` → state |
| **Crew** | `crew.py` | L1 容器：`agents[]` + `tasks[]` + `memory` |
| **Process** | `process.py` | L1 策略：每 Task 用哪个 Agent 执行 |
| **Task** | `task.py` | L1 工作单：description、`context[]`、`task.agent` |
| **Agent** | `agent/core.py` | L2 执行者：`execute_task(task)` |
| **AgentExecutor** | `agents/agent_executor.py` | L3 内层 Flow：ReAct / plan-and-execute |

---

## 3. Agent 核心设计

### 3.1 Agent 定义

```python
# crewai/agent/core.py:147-300

class Agent(BaseAgent):
    """
    Represents an agent in a system.

    Each agent has a role, a goal, a backstory, and an optional language model (llm).
    The agent can also have memory, can operate in verbose mode, and can delegate tasks to other agents.

    Attributes:
        role: The role of the agent.
        goal: The objective of the agent.
        backstory: The backstory of the agent.
        llm: The language model that will run the agent.
        tools: Tools at agents disposal
        allow_delegation: Whether the agent is allowed to delegate tasks to other agents.
        memory: Whether the agent should have memory enabled.
        knowledge: The knowledge base of the agent.
    """

    # 核心属性
    role: str = Field(..., description="The role of the agent")
    goal: str = Field(..., description="The objective of the agent")
    backstory: str = Field(..., description="The backstory of the agent")

    # LLM 配置
    llm: str | BaseLLM | None = Field(
        default=None,
        description="Language model that will run the agent"
    )
    function_calling_llm: str | BaseLLM | None = Field(
        default=None,
        description="Language model for tool calling"
    )

    # 行为控制
    max_iter: int = Field(
        default=25,
        description="Maximum number of iterations for an agent to execute a task"
    )
    max_rpm: int | None = Field(
        default=None,
        description="Maximum number of requests per minute"
    )
    verbose: bool = Field(
        default=False,
        description="Whether the agent execution should be in verbose mode"
    )
    allow_delegation: bool = Field(
        default=True,
        description="Whether the agent is allowed to delegate tasks"
    )

    # 工具与知识
    tools: list[BaseTool] = Field(
        default_factory=list,
        description="Tools at agents disposal"
    )
    knowledge_sources: list[BaseKnowledgeSource] = Field(
        default_factory=list,
        description="Knowledge sources for the agent"
    )

    # 记忆系统
    memory: bool = Field(
        default=False,
        description="Whether the agent should have memory enabled"
    )

    # 高级功能
    planning: bool = Field(
        default=False,
        description="Whether the agent should plan before executing"
    )
    reasoning: bool = Field(
        default=False,
        deprecated=True,
        description="[DEPRECATED] Use planning_config instead"
    )
```

**关键设计理念**：
- ✅ **Role-Playing**：通过 role + goal + backstory 塑造 Agent 人格
- ✅ **职责单一**：每个 Agent 专注特定领域
- ✅ **可组合性**：多个 Agent 组成 Crew 协同工作

---

## 4. Prompt 系统设计

### 4.1 Prompt 组成结构

CrewAI 的 Prompt 采用**模块化组装**策略，由以下组件构成：

```mermaid
graph LR
    A[Role Playing<br/>角色设定] --> E[Complete Prompt<br/>完整提示词]
    B[Tools<br/>工具说明] --> E
    C[Task<br/>任务描述] --> E
    D[Context<br/>上下文信息] --> E

    style A fill:#e1f5ff
    style B fill:#fff4e1
    style C fill:#e8f5e9
    style D fill:#fce4ec
```

### 4.2 完整的 Prompt 模板（翻译为中文）

#### 组件 1: Role Playing（角色扮演）

```markdown
你是 {role}。{backstory}
你的个人目标是：{goal}
```

**实际示例**：
```markdown
你是 Senior Software Engineer。你是一位经验丰富的软件工程师，擅长编写高质量、可维护的代码。你对最佳实践和设计模式有深入的理解。
你的个人目标是：为项目实现一个高性能的数据处理管道
```

---

#### 组件 2: Tools（工具说明 - ReAct 模式）

```markdown
你只能使用以下工具，永远不要编造未列出的工具：

{tools}

重要：在你的响应中使用以下格式：

```
Thought: 你应该始终思考下一步该做什么
Action: 要采取的行动，只能是 [{tool_names}] 中的一个名称，完全按照书写方式
Action Input: 行动的输入，一个简单的 JSON 对象，用花括号包裹，使用双引号包裹键和值
Observation: 行动的结果
```

一旦收集到所有必要信息，返回以下格式：

```
Thought: 我现在知道最终答案了
Final Answer: 对原始输入问题的最终答案
```
```

**实际示例**：
```markdown
你只能使用以下工具，永远不要编造未列出的工具：

- search_web: Search the web for information
- read_file: Read content from a file
- write_file: Write content to a file

重要：在你的响应中使用以下格式：

```
Thought: 我应该先搜索最新的信息
Action: search_web
Action Input: {"query": "Python async best practices 2026"}
Observation: Found 5 relevant articles about async patterns...
```

一旦收集到所有必要信息，返回以下格式：

```
Thought: 我现在知道最终答案了
Final Answer: 基于搜索结果，推荐使用 asyncio.gather() 进行并发操作...
```
```

---

#### 组件 3: Task（任务描述）

```markdown
当前任务：{input}

开始！这对你非常重要，使用可用的工具并给出你最好的最终答案，你的工作取决于此！

Thought:
```

**实际示例**：
```markdown
当前任务：分析 GitHub 仓库 https://github.com/example/repo 的代码质量，并提供改进建议

开始！这对你非常重要，使用可用的工具并给出你最好的最终答案，你的工作取决于此！

Thought:
```

---

#### 组件 4: No Tools（无工具模式）

```markdown
当前任务：{input}

提供你的完整回答：
```

用于不需要工具调用的简单问答场景。

---

#### 组件 5: Native Tools（原生工具调用）

当 LLM 支持原生 Function Calling 时，不使用 ReAct 格式，而是直接注入工具 Schema：

```markdown
当前任务：{input}
```

工具定义通过 OpenAI Function Calling 格式传递，不在 Prompt 中显示。

---

### 4.3 Prompt 组装流程

```python
# crewai/utilities/prompts.py:75-120

def task_execution(self) -> SystemPromptResult | StandardPromptResult:
    """
    生成任务执行的标准 Prompt

    返回：
        包含构建的 Prompt 的字典
    """
    slices: list[COMPONENTS] = ["role_playing"]

    # 根据是否有工具选择对应的指令
    if self.has_tools:
        if not self.use_native_tool_calling:
            # ReAct 模式：添加工具说明
            slices.append("tools")
    else:
        # 无工具模式
        slices.append("no_tools")

    # 构建 System Prompt
    system: str = self._build_prompt(slices)

    # 确定任务部分使用哪个模板
    task_slice: COMPONENTS
    if self.use_native_tool_calling:
        task_slice = "native_task"  # 原生工具调用
    elif self.has_tools:
        task_slice = "task"  # ReAct 模式
    else:
        task_slice = "task_no_tools"  # 无工具

    slices.append(task_slice)

    # 如果使用 System Prompt 模式，分离 system 和 user
    if (
        not self.system_template
        and not self.prompt_template
        and self.use_system_prompt
    ):
        return SystemPromptResult(
            system=system,  # System message
            user=self._build_prompt([task_slice]),  # User message
            prompt=self._build_prompt(slices),  # 完整 Prompt
        )

    # 否则返回单个 Prompt
    return StandardPromptResult(
        prompt=self._build_prompt(
            slices,
            self.system_template,
            self.prompt_template,
            self.response_template,
        )
    )
```

**组装逻辑**：
1. **始终包含**：`role_playing`（角色设定）
2. **条件包含**：
   - 有工具 + ReAct 模式 → `tools`
   - 有工具 + 原生调用 → `native_tools`（空字符串）
   - 无工具 → `no_tools`（空字符串）
3. **任务部分**：
   - 原生调用 → `native_task`
   - ReAct → `task`
   - 无工具 → `task_no_tools`

---

### 4.4 运行时完整的 Prompt 示例

假设我们有一个 Research Agent：

```python
from crewai import Agent, Task, Crew

researcher = Agent(
    role="Senior Research Analyst",
    goal="Uncover cutting-edge developments in AI",
    backstory="""You are an experienced research analyst with a keen eye for
    identifying emerging trends. You have a PhD in Computer Science and have
    published numerous papers on AI topics.""",
    tools=[search_web, read_file],
    verbose=True
)
```

**生成的完整 System Prompt**：

```markdown
你是 Senior Research Analyst。你是一位经验丰富的研究分析师，擅长识别新兴趋势。你拥有计算机科学博士学位，并发表了大量关于 AI 主题的论文。
你的个人目标是：Uncover cutting-edge developments in AI

你只能使用以下工具，永远不要编造未列出的工具：

- search_web: Search the web for information using various search engines
  Arguments: {"query": {"type": "string", "description": "Search query"}}

- read_file: Read content from a file
  Arguments: {"file_path": {"type": "string", "description": "Path to the file"}}

重要：在你的响应中使用以下格式：

```
Thought: 你应该始终思考下一步该做什么
Action: 要采取的行动，只能是 [search_web, read_file] 中的一个名称，完全按照书写方式
Action Input: 行动的输入，一个简单的 JSON 对象，用花括号包裹，使用双引号包裹键和值
Observation: 行动的结果
```

一旦收集到所有必要信息，返回以下格式：

```
Thought: 我现在知道最终答案了
Final Answer: 对原始输入问题的最终答案
```
```

**生成的 User Prompt**：

```markdown
当前任务：Research the latest developments in large language models and summarize key findings

开始！这对你非常重要，使用可用的工具并给出你最好的最终答案，你的工作取决于此！

Thought:
```

---

### 4.5 Prompt 缓存与优化

#### 尊重上下文窗口

```python
# crewai/agent/core.py:215-218

respect_context_window: bool = Field(
    default=True,
    description="Keep messages under the context window size by summarizing content"
)
```

当对话历史接近模型上下文限制时，自动触发摘要：

```python
# crewai/utilities/agent_utils.py

def handle_context_length(messages: list[LLMMessage]) -> list[LLMMessage]:
    """
    处理上下文长度超限

    策略：
    1. 保留最近的 N 条消息
    2. 将早期消息压缩为摘要
    3. 保留重要的工具调用结果
    """

    # 计算当前 token 数
    current_tokens = count_tokens(messages)

    if current_tokens > MAX_CONTEXT_TOKENS * 0.8:  # 80% 阈值
        # 触发摘要
        summarized = summarize_early_messages(messages)
        return summarized

    return messages
```

---

## 5. Agent 执行流程

### 5.0 执行引擎、Loop 与消息追加（源码对齐）

#### 5.0.1 用哪个 Executor？

```python
# lib/crewai/src/crewai/agent/core.py

class Agent(BaseAgent):
    executor_class: type[CrewAgentExecutor] | type[AgentExecutor] = Field(
        default=AgentExecutor,  # ← 默认
        ...
    )
```

`Agent.create_agent_executor()` 实例化 `executor_class`。Crew 内 `setup_agents()` 会为每个 agent 调用它。`CrewAgentExecutor` 仍可用，但启动时会打 `DeprecationWarning`。

#### 5.0.2 端到端调用链

```text
crew.kickoff()
  → Crew._run_sequential / hierarchical / ...
    → Task.execute_sync / execute_async
      → Agent.execute_task(task)
        → create_agent_executor(tools, task)
        → agent_executor.invoke({"task": prompt, ...})
```

`invoke()` 共性步骤（`CrewAgentExecutor` 与 `AgentExecutor` 一致）：

1. **重置状态**：`messages = []`，`iterations = 0`（resume 时跳过）
2. **`_setup_messages(inputs)`**：写入初始 LLM 消息
3. **`_inject_multimodal_files`**（如有文件）
4. **进入 loop / Flow**
5. **`_save_to_memory`** → 返回 `{"output": ...}`

#### 5.0.3 初始消息如何构建（`_setup_messages`）

```python
# agents/agent_executor.py（旧 crew_agent_executor.py 已删除，非「逻辑相同」的两份实现）

# SystemPromptResult（有 system + user 两段）
messages.append(format_message_for_llm(system_prompt, role="system"))  # + cache breakpoint
messages.append(format_message_for_llm(user_prompt))                    # role 默认 user

# StandardPromptResult（仅一段 prompt）
messages.append(format_message_for_llm(user_prompt))
```

`user_prompt` 来自 `Prompts.build()`，包含 role/goal/backstory、工具说明、任务描述、上下文、记忆片段，以及 **`<skills>...</skills>` 块**（若 agent 配置了 skills）。

#### 5.0.4 Loop 结构对比

**A. `CrewAgentExecutor`（deprecated，但逻辑最直观）**

```python
def _invoke_loop(self) -> AgentFinish:
    if llm.supports_function_calling() and self.original_tools:
        return self._invoke_loop_native_tools()
    return self._invoke_loop_react()

def _invoke_loop_react(self) -> AgentFinish:
    formatted_answer = None
    while not isinstance(formatted_answer, AgentFinish):
        if has_reached_max_iterations(self.iterations, self.max_iter):
            return handle_max_iterations_exceeded(...)  # 额外 LLM 调用要最终答案
        answer = get_llm_response(llm, messages=self.messages, ...)
        formatted_answer = process_llm_response(answer, ...)
        if isinstance(formatted_answer, AgentAction):
            tool_result = execute_tool_and_check_finality(...)
            formatted_answer = self._handle_agent_action(formatted_answer, tool_result)
        self._invoke_step_callback(formatted_answer)
        self._append_message(formatted_answer.text)   # 默认 role=assistant
        ...
        finally:
            self.iterations += 1
```

要点：

- 循环条件是 **`while not AgentFinish`**，不是 `for range(max_iter)`
- **`iterations` 在 `finally` 里 +1**，与 `has_reached_max_iterations(iterations, max_iter)` 配合（`iterations >= max_iter` 时触发强制收尾）

**B. `AgentExecutor`（默认，基于 Flow）**

Flow 节点（简化）：

```text
generate_plan (可选)
  → initialize_reasoning
  → check_max_iterations ─┬→ force_final_answer
                          ├→ continue_reasoning_native (native tools)
                          └→ continue_reasoning (ReAct 文本)
  → call_llm_* → route_by_answer_type
      ├→ execute_tool_action → check_todo_completion → ...
      └→ agent_finished → finalize
  → increment_and_continue → check_max_iterations (下一轮)
```

状态保存在 `AgentExecutorState.messages`，通过 `self.state.messages` 与 `self.messages` 属性同步。

#### 5.0.5 每轮迭代中 messages 如何增长（Native 为主）

> **对比基线（2026）**：主流模型（GPT-4o+、Claude 3.5+、Gemini 2+ 等）均支持 **Native Tool Calling**。下文以 OpenAI Chat Completions 消息规范为对照；跨框架对比见 **§5.0.8**。

**Native 路径（`supports_function_calling()` 且 agent 有 tools 时默认）**

| 场景 | 追加方式 | role | 源码位置 |
|------|---------|------|---------|
| LLM 决定调工具 | `assistant` 含 `tool_calls: [{id, name, arguments}]` | `assistant` | `execute_native_tool` |
| 工具执行完成 | `{tool_call_id, name, content}` | `tool` | `execute_native_tool` |
| 最终答案 | `content` 文本，无 `tool_calls` | `assistant` | `AgentFinish` |
| 解析/校验失败 | 错误提示 | `user` 或 `tool` | `handle_output_parser_exception` |
| 超 iter 强制收尾 | 带 `force_final_answer` 的 assistant | `assistant` | `handle_max_iterations_exceeded` |

**典型一轮（与 Hermes / LangGraph 一致）**：

```text
[0] system:   role/goal/tools/skills/记忆…
[1] user:     任务描述
[2] assistant: { tool_calls: [{ id: "call_1", name: "web_search", arguments: {...} }] }
[3] tool:      { tool_call_id: "call_1", name: "web_search", content: "..." }
[4] assistant: Final Answer: ...
```

**Legacy ReAct 文本路径（仅 fallback）**

| 场景 | 追加方式 | role |
|------|---------|------|
| ReAct 工具执行后 | `action.text` + `\nObservation: {result}` 拼成一段再 append | `assistant` |
| ReAct 后再推理 | `post_tool_reasoning` | `user` |

CrewAI 在 native 不可用或 `_downgrade_to_text_tool_calling` 时才走 ReAct；**生产环境应确保走 Native**（`function_calling_llm`、模型支持 tools schema）。

#### 5.0.6 完整工具调用示例（Native）

```python
"""最小可运行示例：Agent + Tool + Crew.kickoff()"""
from crewai import Agent, Crew, Task
from crewai.tools import tool


@tool("Search the web for current information")
def web_search(query: str) -> str:
    """Run a web search and return snippets."""
  # 生产环境替换为真实搜索 API
    return f"[mock] Top results for '{query}': (1) CrewAI docs (2) Agent patterns"


researcher = Agent(
    role="Senior Researcher",
    goal="Gather accurate, cited facts",
    backstory="You verify claims before writing.",
    tools=[web_search],
    verbose=True,
    max_iter=5,
)

research_task = Task(
    description="Research the state of multi-agent frameworks in 2026.",
    expected_output="Bullet list of 3 trends with one sentence each.",
    agent=researcher,
)

crew = Crew(agents=[researcher], tasks=[research_task])
result = crew.kickoff()
print(result.raw)
```

**运行时消息演变（Native，推荐）**：

```text
[2] assistant: tool_calls=[{id, name: web_search, arguments}]
[3] tool:      tool_call_id=…, content="[mock] Top results…"
[4] assistant: Final Answer: 1. …
```

<details>
<summary>Legacy ReAct 文本路径（fallback，不推荐）</summary>

```text
[2] assistant: Thought… Action… Action Input… \nObservation: …
[3] user:    <post_tool_reasoning>
[4] assistant: Thought… Final Answer…
```

</details>

#### 5.0.7 Skills

Agent / Crew 支持 `skills` 字段，在 system prompt 注入 `<skills>` 块（非独立 tool）。详见 **§8 Skills 系统**。

#### 5.0.8 Native Tool Calling 跨框架对比（2026 基线）

> **前提**：对比统一假设模型与 Provider **已支持 Native Tool Calling**（`tools` JSON Schema + `tool_calls` 响应）。ReAct 纯文本解析、GPTs 后台 Actions、Assistants 托管线程等 **不纳入主矩阵**（见脚注）。

##### 规范消息形态（OpenAI Chat Completions 族）

```mermaid
sequenceDiagram
    participant Runner as Agent Loop
    participant API as LLM API
    participant T as Tools

    Runner->>API: messages + tools schema
    API-->>Runner: assistant with tool_calls
    loop each tool call
        Runner->>T: execute(name, args)
        T-->>Runner: result
        Runner->>Runner: append role=tool message
    end
    Runner->>API: updated messages
    API-->>Runner: assistant final text
```

**硬性约束**（各框架压缩/恢复时都要维护）：

- 每条 `assistant.tool_calls[i]` 必须有对应 `role=tool` 且 `tool_call_id` 匹配
- 不允许把 `tool_calls` 与工具结果塞进同一条 `assistant.content`（会与 Provider 校验冲突）
- `thinking` / `reasoning` 与 `tool_calls` 是 **不同字段**（Claude extended thinking、OpenAI reasoning 等），不能当 ReAct 文本混用

##### Thinking / Reasoning 与 messages 生命周期

> **结论先行**：thinking 是 **本轮模型的推理输出**，不是 tool result；**是否写回下一轮请求** 因 Provider 而异；**计费**上先生成算 **输出**，若保留在 history 里则后续轮次再算 **输入**。

**和 tool 的本质区别**

| | `tool_calls` + `tool` | `thinking` / `reasoning` |
|--|----------------------|---------------------------|
| 语义 | 调用外部工具 + 执行结果 | 模型内部推理轨迹 |
| 副作用 | ✅ 有（跑 shell、读文件…） | ❌ 无 |
| 下轮是否必带 | ✅ `tool_call_id` 必须配对 | ⚠️ **看 Provider / 框架** |
| 能否当普通 `content` 省略 | ❌ 会破坏 tool 链 | ⚠️ 部分 Provider 允许省略，部分会 400 |

**Provider：是否回传给下一轮 API**

| Provider / 模式 | 下轮是否需带回 | 典型形态 | 说明 |
|-------------------|----------------|----------|------|
| **Claude extended thinking** | **是** | `content` 内 `thinking` 块 + 正文 / `tool_use` | 多轮时 assistant 消息需 **结构完整**，缺 thinking 块可能报错 |
| **OpenAI reasoning（o 系列等）** | **否（应用层）** | `usage.completion_tokens_details.reasoning_tokens` | 推理在服务端完成，**不暴露**给你拼进 `messages` |
| **DeepSeek / Moonshot 等** | **常是** | 独立字段 `reasoning_content` | 带 `tool_calls` 的 assistant 若缺 `reasoning_content`，部分 API 会拒收 |
| **Gemini thinking** | **视配置** | `thinkingConfig` / thought parts | 可只返回 summary；是否持久化进 history 依 SDK 与 `includeThoughts` |
| **普通模型无 thinking** | — | 无 | 仅 `content` + 可选 `tool_calls` |

**成本归属（两轮示例）**

```text
Round 1 请求
  输入计费：system + user + tools schema + history
  输出计费：assistant.content + tool_calls 字段
           + reasoning / thinking tokens（若 Provider 单列，仍属「模型生成」）

Round 2 请求（history 含上一轮 assistant + tool + 可选 reasoning）
  输入计费：上述全部再次计入 input（history 越长越贵）
  输出计费：本轮新生成内容
```

| 阶段 | 计费桶 | 备注 |
|------|--------|------|
| 模型 **生成** thinking | **Output**（或 `reasoning_tokens` 子项） | 与可见正文分开计价时，单价可能不同 |
| thinking **留在 SessionDB / messages** | 下轮变为 **Input** | 压缩策略常会剥旧 reasoning 以省 input |
| tools schema 每轮重传 | **Input** | 与 thinking 无关，但同样占上下文 |

**框架行为（Native 基线）**

| 框架 | 持久化 | 下轮回传 API | 压缩 / 观测 |
|------|--------|--------------|-------------|
| **Hermes** | `reasoning` 写入 trajectory；部分嵌入 `<think>` | `_copy_reasoning_content_for_api()` **对所有 assistant 消息** 复制到 `reasoning_content`（Moonshot 等硬性要求） | `llm_thinking_chunk` / `reasoning.available` 流式事件；压缩时与 tool pair 一并治理 |
| **CrewAI** | 流式 `llm_thinking_chunk` 事件 | 依底层 LLM 适配器；无统一 thinking 块规范 | 观测为主，compress 路径弱于 Hermes |
| **deepagents / LangChain** | `AIMessage.additional_kwargs` / provider 字段 | `bind_tools` + provider 自动处理 | SummarizationMiddleware 可能摘要旧轮 |
| **OpenAI Agents SDK** | reasoning items 在 run 内 | SDK 管理，应用层通常不手拼 | `reasoning` 与 `function_call` 分轨 |

**设计建议（写 Agent 框架时）**

1. **不要把 reasoning 拼进 `tool` 消息或 Observation 文本**——与 Native tool 规范正交。
2. **按 Provider 决定是否在 `api_messages` 中回传** `reasoning_content` / thinking 块，不要假设「思考一次就扔」。
3. **压缩时单独策略**：可剥旧 reasoning 降 input，但勿破坏 **tool_call ↔ tool** 配对。
4. **账单展示**：对用户说明 reasoning 多为 **输出成本**；长会话若保留全量 thinking，**后续 input 会涨**。

##### 主矩阵

| 维度 | CrewAI | Hermes | deepagents / deer-flow | OpenAI Agents SDK | AutoGen AgentChat |
|------|--------|--------|------------------------|-------------------|-------------------|
| **工具 Schema 注入** | 每轮 `tools` 参数（native 路径） | 每轮 `tools` in completion | LangChain `bind_tools` → API | `tools` on run | `tools` on model client |
| **调用表达** | `assistant.tool_calls[]` | 同左 | `AIMessage.tool_calls` | `response.output` tool items | `FunctionCall` in message |
| **结果表达** | `role=tool` + `tool_call_id` | 同左 | `ToolMessage` | `function_call_output` | `FunctionExecutionResultMessage` |
| **并行多工具** | ✅ 单条 assistant 多个 `tool_calls` | ✅ | ✅ | ✅（batch executor） | ✅ |
| **MCP 桥接** | 解析为普通 tool schema 合并 | runtime MCP → dict tools | LangChain MCP 适配 | MCP server tools | `McpWorkbench` |
| **tool 配对修复** | 依赖 messages 完整性 | `_sanitize_tool_pairs` 压缩后 | `PatchToolCallsMiddleware` | SDK 内置 | 上下文裁剪需注意 |
| **Thinking 分离** | `llm_thinking_chunk` 流式；回传依 LLM 适配器 | `reasoning_content` 回传 API（§5.0.8） | provider / kwargs | reasoning items | 视 model client |
| **Legacy fallback** | ReAct 文本（Observation 拼 assistant） | ❌ 无 | ❌ 无 | ❌ 无 | 部分旧示例仍用文本 |

##### CrewAI 在 Native 基线下的位置

| 项 | 评价 |
|----|------|
| **与规范对齐** | Native 路径与 Hermes/LangGraph **同构**，无「Observation 拼 assistant」问题 |
| **差异点** | 仍保留 ReAct fallback；Prompt 层还有 `tools` / `native_tools` 双模板（§4） |
| **选型建议** | 确认 `llm.supports_function_calling()`；必要时 `function_calling_llm` 单独指定；禁用或避免触发 `_downgrade_to_text_tool_calling` |
| **与 GPTs 区别** | GPTs = ChatGPT 产品内预配助手；Native = **每次 API 请求**由框架传入 `tools`，非 OpenAI 后台保存 |

##### 脚注：不纳入主矩阵的模式

| 模式 | 说明 |
|------|------|
| **ReAct 文本** | `Action:` / `Observation:` 写在 `content` 里；仅老模型或无 tools API 时使用 |
| **GPTs / ChatGPT Actions** | 用户在 OpenAI 产品 UI 配置，非运行时 `tools` 参数 |
| **OpenAI Assistants API** | 服务端 Thread + 预注册 tools；与 Chat Completions 一轮一传不同 |
| **Cursor Skill tool** | Skill 以 tool 形式按需加载；语义层不同，底层仍多为 native tool_calls |

---

### 5.1 核心执行循环（Native Tool Calling）

> 下图以 **Native 路径** 为主；ReAct fallback 见 §5.0.5 Legacy 表。

```mermaid
sequenceDiagram
    participant User as 用户
    participant Crew as Crew Manager
    participant Agent as Agent
    participant Executor as AgentExecutor
    participant LLM as LLM Provider
    participant Tools as Tool Registry

    User->>Crew: kickoff(task)
    Crew->>Agent: execute_task(task)

    Note over Agent: 构建 Prompt + create_agent_executor
    Agent->>Executor: invoke(inputs)
    Executor->>Executor: _setup_messages (system/user)

    loop while not AgentFinish and iterations < max_iter
        Executor->>LLM: chat(messages, tools=schema)
        LLM-->>Executor: assistant + tool_calls 或 final text

        alt tool_calls 非空
            Executor->>Executor: append assistant(tool_calls)
            Executor->>Tools: execute (可并行)
            Tools-->>Executor: results
            Executor->>Executor: append tool(role=tool) × N
        else Final Answer
            Executor-->>Agent: AgentFinish
        end

        Executor->>Executor: iterations += 1
    end

    Agent-->>Crew: task_output
    Crew-->>User: CrewOutput
```

---
### 5.2 多 Agent 协作流程

#### Sequential Process（顺序流程）

```mermaid
graph LR
    A[Task 1<br/>Researcher] --> B[Task 2<br/>Writer]
    B --> C[Task 3<br/>Reviewer]
    C --> D[Final Output]
```

```python
from crewai import Agent, Task, Crew

researcher = Agent(role="Researcher", goal="Research topic")
writer = Agent(role="Writer", goal="Write article")
reviewer = Agent(role="Reviewer", goal="Review and improve")

tasks = [
    Task(description="Research AI trends", agent=researcher),
    Task(description="Write blog post", agent=writer, context=[tasks[0]]),
    Task(description="Review article", agent=reviewer, context=[tasks[1]]),
]

crew = Crew(agents=[researcher, writer, reviewer], tasks=tasks, process="sequential")
result = crew.kickoff()
```

---

#### Hierarchical Process（层级流程）

> **Manager 是谁**：只传 `manager_llm` 时，Manager **不是** `agents[]` 中的 researcher/writer/reviewer，而是 `kickoff()` 里 `_create_manager_agent()` **自动创建**的 **"Crew Manager"**（`manager_llm` 驱动）；`agents[]` 仅为 Worker 池，经委托工具被调用。也可传 `manager_agent=` 自定义 Manager（不得出现在 `agents[]`）。

```mermaid
flowchart TB
    subgraph workers["agents 列表 — Worker 池"]
        A[researcher]
        B[writer]
        C[reviewer]
    end

    subgraph manager["manager_agent — 执行所有 Task"]
        M["Crew Manager<br/>llm = manager_llm"]
        MT["AgentTools 委托工具"]
    end

    T1[Task 1] --> M
    T2[Task 2] --> M
    T3[Task 3] --> M
    M --> MT
    MT --> A
    MT --> B
    MT --> C
    M --> Final[Final Output]
```

```python
crew = Crew(
    agents=[researcher, writer, reviewer],  # Worker，不直接 execute_task(crew task)
    tasks=tasks,
    process="hierarchical",
    manager_llm=ChatOpenAI(model="gpt-4"),  # 自动 Manager 的 LLM
)
```

Manager Agent 在运行时负责：

1. **执行** Crew 的每个 Task（`_get_agent_to_use` 恒返回 `manager_agent`）
2. 通过 **Delegate work to coworker** 把子工作派给合适的 Worker
3. 整合 Worker 返回的 Observation，产出 Task 最终答案
4. **不是** kickoff 前单独 `plan_tasks()` 生成子任务 DAG


---

## 6. 扩展能力（MCP / Hooks / Checkpoint / Streaming 等）

> 源码根目录：`lib/crewai/src/crewai/`。本章为 2026-07 源码对齐版。

#### 6.1 MCP（Model Context Protocol）

CrewAI 将 MCP 工具 **在任务执行前动态合并** 进 agent tools，而不是单独的 MCP runtime。

**配置入口**

| 层级 | 字段 / API | 说明 |
|------|-----------|------|
| Agent | `mcps: list[str \| MCPServerConfig]` | 每个 agent 声明要连的 MCP |
| Crew 项目类 | `mcp_server_params` + `get_mcp_tools()` | `@CrewBase` 装饰器项目，用 `crewai_tools.MCPServerAdapter` |
| 解析器 | `MCPToolResolver` | `crewai/mcp/tool_resolver.py` |

**三种引用形式**（`MCPToolResolver.resolve`）：

```python
from crewai import Agent, Crew, Task
from crewai.mcp.config import MCPServerStdio, MCPServerHTTP

agent = Agent(
    role="Ops",
    goal="Use external tools",
    backstory="...",
    mcps=[
        # 1) 原生配置对象（Stdio / HTTP / SSE）
        MCPServerStdio(command="npx", args=["-y", "@modelcontextprotocol/server-filesystem", "/tmp"]),
        MCPServerHTTP(url="https://mcp.example.com/mcp", headers={"Authorization": "Bearer ..."}),
        # 2) 外部 HTTPS URL
        "https://mcp.example.com/api",
        # 3) CrewAI AMP 已连接集成（bare slug 或 legacy crewai-amp: 前缀）
        "notion",           # 全部工具
        "notion#search",    # 仅 search 工具
    ],
)
```

**执行时注入链**

```text
Crew._prepare_task_execution()
  → 若 task.agent.mcps 非空：Crew._add_mcp_tools()
    → Agent.get_mcp_tools(mcps)
      → MCPToolResolver.resolve()  # 连接、list_tools、包装为 BaseTool
    → Crew._merge_tools(task_tools, mcp_tools)
  → Agent.execute_task()  # MCP 工具与本地 @tool 无差别参与 loop
```

传输实现：`mcp/transports/{stdio,sse,http}.py` + `MCPClient`。连接/工具执行超时可配置（resolver 内 `MCP_CONNECTION_TIMEOUT=10s` 等）。事件：`mcp_connection_*`、`mcp_tool_execution_*`、`mcp_config_fetch_failed`。

**完整示例（本地 stdio MCP + 任务）**

```python
from crewai import Agent, Crew, Task
from crewai.mcp.config import MCPServerStdio

researcher = Agent(
    role="File Analyst",
    goal="Read and summarize files",
    backstory="You use MCP filesystem tools.",
    mcps=[MCPServerStdio(command="npx", args=["-y", "@modelcontextprotocol/server-filesystem", "/tmp"])],
    verbose=True,
)

task = Task(
    description="List files in the workspace and summarize README if present.",
    expected_output="Short bullet summary.",
    agent=researcher,
)

result = Crew(agents=[researcher], tasks=[task]).kickoff()
print(result.raw)
```

> `@CrewBase` 项目还可在类上设 `mcp_server_params`，`after_kickoff` 自动 `close_mcp_server` 清理连接。

---

#### 6.2 Hooks（LLM / Tool 拦截）

两套 API **并存**，底层统一到 `hooks/dispatch.py`：

| 风格 | 注册方式 | 阻断方式 |
|------|---------|---------|
| Legacy | `register_before_llm_call_hook(fn)` / `register_before_tool_call_hook(fn)` | LLM：`return False` 或抛 `ValueError`；Tool：`ToolCallHookContext` + `return True` 阻断 |
| 新拦截层 | `@on(InterceptionPoint.PRE_MODEL_CALL)` 等 | `raise HookAborted(reason=...)` |

拦截点枚举（`InterceptionPoint`）：

- `EXECUTION_START` / `INPUT` / `OUTPUT` / `EXECUTION_END`
- `PRE_MODEL_CALL` / `POST_MODEL_CALL`
- `PRE_TOOL_CALL` / `POST_TOOL_CALL`

装饰器（`crewai.hooks`）：

```python
from crewai.hooks import before_llm_call, after_tool_call, on, InterceptionPoint, HookAborted

@before_llm_call
def audit_messages(context) -> None:
    ...

@after_tool_call
def redact_secrets(context, result):
    return result  # 可修改返回值

@on(InterceptionPoint.PRE_TOOL_CALL)
def block_dangerous_tools(context):
    if context.tool_name == "rm_rf":
        raise HookAborted(reason="blocked by policy")
```

执行路径：`get_llm_response()` → `_setup_before_llm_call_hooks`；`execute_tool_and_check_finality()` → `run_before_tool_call_hooks` / `run_after_tool_call_hooks`。支持 **crew-scoped** hooks（仅某次 kickoff 生效）。

---

#### 6.3 Checkpointing（状态持久化与恢复）

基于 **事件总线** 自动写 checkpoint，而非 executor 内手动 `save every N steps`。

```python
from crewai import Agent, Crew, Task
from crewai.state.checkpoint_config import CheckpointConfig

crew = Crew(
    agents=[...],
    tasks=[...],
    checkpoint=CheckpointConfig(
        location="./.checkpoints",
        on_events=["task_completed", "agent_execution_completed"],  # 或 ["*"]
        # provider 默认 JsonProvider；可换 SqliteProvider
    ),
)

crew.kickoff()

# 从 checkpoint 恢复
restored = Crew.from_checkpoint(CheckpointConfig(restore_from="./.checkpoints/<id>.json"))
restored.kickoff()

# 分支实验
forked = restored.fork(branch="experiment-a")
forked.kickoff()
```

`Agent.from_checkpoint()` / `Agent.fork()` 同样支持 standalone `agent.kickoff()`。恢复时 `agent_executor._resuming = True`，保留 `messages` 与 execution context。`CheckpointEventType` 覆盖 crew/task/agent/flow/MCP/skill/a2a 等 80+ 事件类型。

---

#### 6.4 Streaming（流式输出）

```python
crew = Crew(agents=[...], tasks=[...], stream=True)  # 或 agent.llm.stream = True
output = crew.kickoff()

if hasattr(output, "__iter__"):  # CrewStreamingOutput
    for chunk in output:
        print(chunk, end="", flush=True)
    result = output.result  # 最终 CrewOutput
```

实现要点：

- `enable_agent_streaming(agents)` 在 kickoff 前打开各 agent LLM 的 `stream=True`
- `CrewStreamingOutput` / `FlowStreamingOutput` 包装 chunk 流
- 事件：`llm_stream_chunk`、`llm_thinking_chunk`；console formatter 有 Live 面板
- Conversational agent（`conversational_mixin`）支持对话轮次流式

---

#### 6.5 Planning（三路径，无 `write_todos`）

> **完整流程 + 协作图**：[`CREWAI_CORE_ENTITIES.md` §3.9](./CREWAI_CORE_ENTITIES.md#39-planning-双轨详解crewplan-vs-agentplan)
> **横向对比（源码级）**：[框架对比 05-plan-mode.md §13（已归档）](../框架对比/framework-comparison/_archive/05-plan-mode.md#13-crewai--三路径规划无-writetodos) —— 其中「三路径」的第 ③ 条与 §0.6 现行两路径口径不符，以 §0.6 为准。

CrewAI 的 Plan **不是** deepagents 式 Middleware todo，而是三条可叠加路径：

| 路径 | 开关 | 要点 |
|------|------|------|
| **A. Crew 预规划** | `Crew(planning=True)` | kickoff 前 `CrewPlanner` → **append** 到 `task.description`；一次性、无 replan |
| **B. Agent Plan-and-Execute** | `planning_config` | `AgentReasoning` → `TodoList` → `StepExecutor` → `PlannerObserver` → replan |
| **C. Process** | `process=sequential` / `hierarchical` | Task 图 / Manager 委托；计划即 Task 定义 |

##### 路径 A：`Crew.planning`（Crew 级）

`crews/utils.py`：`setup_agents()` 之后若 `crew.planning` 则 `crew._handle_crew_planning()`。

```mermaid
flowchart LR
    SUM[_create_tasks_summary] --> PA[临时 Planner Agent]
    PA --> PT[planner Task.execute_sync]
    PT --> OUT[PlannerTaskPydanticOutput]
    OUT --> APP[task.description += plan]
```

- 规划者：`Agent(role="Task Execution Planner")`（`planning_handler.py:89`），`llm = planning_agent_llm or "gpt-6-luna"`（`:56`；1.15.5 及以前此处是 `gpt-5.4-mini`）
- **不在** `crew.agents[]`；规划完即弃
- 输出按 `task_number` 写入对应 `task.description`
- **执行中不 replan**

##### 路径 B：`planning_config`（Agent 级）

旧字段 `planning=True` / `reasoning=True`（deprecated）→ **`planning_config`**：

```python
from crewai import Agent
from crewai.agent.planning_config import PlanningConfig

agent = Agent(
    role="Planner",
    goal="...",
    backstory="...",
    planning_config=PlanningConfig(
        reasoning_effort="medium",  # low | medium | high
        max_attempts=3,
        max_replans=3,
    ),
)
```

`Agent.planning_enabled` = `planning_config is not None or planning`。

`AgentExecutor.generate_plan()`（Flow `@start`）→ `AgentReasoning.handle_agent_reasoning()`：

1. `_create_initial_plan()` — function call `create_reasoning_plan`
2. `_refine_plan_if_needed()` — `ready=false` 时 refine（受 `max_attempts` 限制）
3. `_create_todos_from_plan()` — `state.todos`

执行环：`get_ready_todos` → `StepExecutor`（每步隔离上下文）→ `observe_step_result` → 按 `reasoning_effort` 决定是否 `handle_replan_now`。

| `reasoning_effort` | 观察 | replan |
|--------------------|------|--------|
| `low` | 启发式 | ❌ |
| `medium` | LLM `PlannerObserver` | 仅步骤失败 |
| `high` | 完整 decide 管道 | 失败 / refine / 提前 goal |

**与路径 A 区别**：Agent 规划**不写** `task.description`，只维护 `state.plan` + `TodoList`；可动态 replan。

##### 路径 C：Process

多 Agent 默认计划 = Task 顺序或 Hierarchical Manager **运行时**委托（非 kickoff 前 `plan_tasks()`）。

##### A + B 叠加

```mermaid
sequenceDiagram
    participant Crew
    participant CP as CrewPlanner
    participant Task
    participant EX as AgentExecutor

    Crew->>CP: planning=True
    CP->>Task: description += crew_plan
    Crew->>Task: execute_sync
    Task->>EX: invoke (planning_config Agent)
    Note over EX: 读已含 Crew 计划的 description
    EX->>EX: AgentReasoning → todos → StepExecutor
```

---

#### 6.6 Guardrails（输出校验）

| 挂载点 | 字段 | 行为 |
|--------|------|------|
| Agent | `guardrail`, `guardrail_max_retries` | `kickoff()` 后对 `LiteAgentOutput` 校验，失败带错误信息 **重跑 executor** |
| Task | `guardrail`, `guardrail_max_retries` | 任务输出校验（crew 流程） |

支持 **callable** 或 **自然语言描述**（内部转 `LLMGuardrail`）。事件：`llm_guardrail_started/completed/failed`。

```python
def valid_json(output) -> tuple[bool, str]:
    import json
    try:
        json.loads(output.raw)
        return True, output.raw
    except json.JSONDecodeError as e:
        return False, str(e)

agent = Agent(..., guardrail=valid_json, guardrail_max_retries=2)
```

---

#### 6.7 其他新功能速查

| 功能 | 关键 API / 模块 | 说明 |
|------|----------------|------|
| **Skills** | `Agent.skills`, `Crew.skills`, `skills/loader.py` | 见 §8 |
| **Platform Apps** | `Agent.apps` | CrewAI Platform 集成工具（Gmail 等） |
| **A2A 委托** | events: `a2a_*` | Agent-to-Agent 远程委托、流式、push notification |
| **Flow 声明式** | `flow/flow_definition.py`, `project/json_loader.py` | YAML/JSON 定义 crew/flow；`FlowDefinition.skill()` 生成编写指南 |
| **Lite Agent** | `agent.kickoff()` standalone | 不建 Crew 的单 agent 执行，带 guardrail/memory |
| **Human-in-the-loop** | `ask_for_human_input`, flow pause events | 执行中请求人工输入；Flow `human_feedback_*` checkpoint |
| **Tool cache** | `Agent(cache=True)` | 同参数工具结果缓存（opt-in） |
| **Multimodal** | `files` on inputs, `AddImageTool` | 消息 `files` 字段注入多模态 |
| **Observability** | OpenTelemetry tracing, `crewai_event_bus` | tracing context + 丰富 console formatter |

## 7. Memory 系统设计

> **本节已按现行源码整体重写**：crewAI `1.15.39-1-g83d7407aa`（源码仓 clean，核查日期 2026-12-03）。所有 `file:line` 相对 `crewAI/lib/crewai/src/crewai/`。
> 旧版本节描述的四类记忆（短期 / 长期 / 实体 / 外部）+ Chroma/SQLite 已在 **v1.10 删除**，其引用的 `memory/long_term_memory/long_term_memory.py` 在**任何版本都不存在**。逐条对照见 [CHANGES_2026-12.md](./CHANGES_2026-12.md)。
> **流程总览**：§0.10（何时存/取、挂载形态、与 Flow.state 区别）。本节为 API、算法与存储细节。

现行记忆体系只有 **一个门面 + 两条 Flow + 一个向量库**：

```text
Memory (unified_memory.py, 1117 行)          ← 唯一门面，用户只跟它打交道
  ├── EncodingFlow (encoding_flow.py, 517)   ← 写入管线（去重 → 相似度 → LLM 分析 → 合并落地）
  ├── RecallFlow   (recall_flow.py, 388)     ← 深召回管线（查询分析 → 多路检索 → 置信度路由 → 合成）
  ├── analyze.py (391)                       ← 4 个 LLM 分析函数（save/query/consolidation/extract）
  ├── memory_scope.py (382)                  ← MemoryScope / MemorySlice 视图（取代「记忆类型」）
  ├── types.py (380)                         ← MemoryRecord / MemoryMatch / ScopeInfo / MemoryConfig / 打分
  └── storage/                               ← backend.py(Protocol) + factory.py + LanceDB + Qdrant-edge
```

---

### 7.1 记忆类型 → 记忆作用域

旧版的「短期/长期/实体/外部」四类型**已不存在**（`grep -rn "class LongTermMemory\|ShortTermMemory\|EntityMemory\|ExternalMemory"` → 0 命中；`memory/` 目录下只有 `__init__/analyze/encoding_flow/memory_scope/recall_flow/types/unified_memory/utils` + `storage/`）。

现行用**三个正交维度**取代类型划分：

```mermaid
graph TB
    subgraph SCOPE["维度一：scope 路径树（取代记忆类型）"]
        R["/ （根）"]
        RC["/crew/&lt;crew名&gt;<br/>create_crew_memory() crew.py:676"]
        RA["/crew/&lt;crew名&gt;/agent/&lt;role&gt;<br/>base_agent_executor.py:57-58"]
        RF["/flow/&lt;flow名&gt;<br/>flow/runtime/__init__.py:894-897"]
        R --> RC --> RA
        R --> RF
    end
    subgraph VIEW["维度二：视图（读写边界）"]
        MS["MemoryScope(root_path)<br/>单 scope，read_only 委托底层"]
        ML["MemorySlice(scopes[], categories)<br/>多 scope 联合，read_only 默认 <b>True</b>"]
    end
    subgraph VIS["维度三：记录级可见性"]
        PV["private: bool + source: str<br/>types.py:60-73"]
    end
    VIEW --> SCOPE
```

**一条记录长什么样**（`memory/types.py:20-73`，这就是全部字段——没有「类型」字段）：

| 字段 | 类型 / 默认 | 校验 | 行 |
|------|-------------|------|----|
| `id` | `str(uuid4())` | — | `:23-26` |
| `content` | `str`，**必填** | — | `:27` |
| `scope` | `"/"` | 不做规范化（不自动 `normalize_scope_path`） | `:28-31` |
| `categories` | `[]` | — | `:32-35` |
| `metadata` | `{}` | — | `:36-39` |
| `importance` | `0.5` | `ge=0.0, le=1.0` → 越界 `ValidationError` | `:40-45` |
| `created_at` | `datetime.utcnow()`（**naive**） | — | `:46-49` |
| `last_accessed` | `datetime.utcnow()` | — | `:50-53` |
| `embedding` | `None` | **`exclude=True, repr=False`** → 不进 `model_dump`/JSON（省 token） | `:54-59` |
| `source` | `None` | 溯源 + 隐私过滤键 | `:60-66` |
| `private` | `False` | 仅同 `source` 的 recall，或 `include_private=True` 时可见 | `:67-73` |

**「短期记忆」现在由谁承担**：不是向量库里的某个类型，而是 (a) `AgentExecutorState.messages`（run 内对话）、(b) `_save_pool` 未 drain 的待写队列、(c) `recall(depth="shallow")` 的当次检索缓存。旧的「STM 每轮写 Chroma、kickoff 结束作废」机制**整体不存在**，相应生命周期讨论已作废。

**`MemoryScope` / `MemorySlice`**（`memory/memory_scope.py`）：

| | `MemoryScope`（`:39-226`） | `MemorySlice`（`:229-382`） |
|---|---|---|
| 判别式 | `memory_kind: Literal["scope"]`（`:44`） | `Literal["slice"]`（`:234`） |
| 字段 | `root_path = "/"`（`:46`） | `scopes: list[str] = []`（`:236`）、`categories: list[str] \| None`（`:237`）、**`read_only: bool = True`**（`:238`） |
| `read_only` 语义 | **property，委托底层 `Memory.read_only`**（默认 `False`）→ Scope 自身没有独立只读开关（`:88-91`） | 自己的字段，**默认只读** |
| 有 | `remember` / `remember_many` / `recall` / `extract_memories` / `forget` / `list_scopes` / `info` / `tree` / `list_categories` / `reset` / `subscope` / `bind` | `remember`（`scope` **必填位置参数**，不做边界校验）/ `recall` / `extract_memories` / `list_scopes` / `info` / `list_categories` / `bind` |
| **缺** | `update`、`list_records`、`reset_all`、`close`、`drain_writes`、全部 async 变体、`slice()` | `forget`、`tree`、`reset`、`update`、`list_records`、async |
| `remember` 的 `scope` 默认 | `"/"`（`:107`）——≠ `Memory.remember` 的 `None` | 必填 |

`MemorySlice.recall()` 的多 scope 语义（`:295-327`）：**串行**跑 N 次完整 `Memory.recall`（每次 `limit × 2` 过采样），按 `record.id` 去重、按已有 composite score 二次降序、凑满 `limit` 即 break。**不重新打分**（composite 跨 scope 可比）。副作用：deep 模式下 N 个 scope = N 次独立查询分析 LLM 调用 + N 次 `drain_writes()`。

**legacy 兼容 shim**：`_ensure_memory_kind`（`:20-36`）给 pre-1.14.6 的 dict 回填判别式（有 `scopes` → slice，有 `root_path` → scope，否则 memory），挂在 `Crew`/`Agent`/`Flow` 的 `BeforeValidator` 上（`crew.py:264`、`base_agent.py:391`、`flow/runtime/__init__.py:618`）。反序列化出来的 view 靠 `bind(memory)` 重绑活实例（`crew.py:555-583`、`base_agent.py:466-476`），未绑定调用会 `RuntimeError: MemoryScope is not bound to a Memory; call .bind(memory) after restore.`

**scope 字符串工具**（`memory/utils.py`）：

| 函数 | 规则 | 调用方 |
|------|------|--------|
| `sanitize_scope_name(name)` `:8-36` | 小写 + `[^a-z0-9_-] → -` + 折叠连字符 + strip；空 → `"unknown"` | crew 根（`crew.py:674-676`）、agent 叶子（`base_agent_executor.py:8,57`）、flow 根（`flow/runtime/__init__.py:894-897`） |
| `normalize_scope_path(path)` `:39-64` | 折叠 `//`、补前导 `/`、去尾 `/` | 仅被 `join_scope_paths` 调用 |
| `join_scope_paths(root, inner)` `:67-103` | 两者都有 → `root/inner`；只有一个用它；都无 → `/` | `unified_memory.py` 8 处、`encoding_flow.py:333,373` |

---

### 7.2 记忆检索与存储

#### 7.2.1 门面 API（`memory/unified_memory.py`）

**没有的 API**（旧文档或常见猜测里会出现，实际 `grep` 零命中）：`share()`、`optimize()`、`count()`、`add()`、`search()`、`save()`；`MemoryScope.update()`；`MemorySlice.forget()`。`count()` 只存在于存储协议（`storage/backend.py:168`），门面未暴露。

| 方法 | 同步性 | 语义要点 | 行 |
|------|--------|---------|----|
| `remember(content, scope=None, categories=None, metadata=None, importance=None, source=None, private=False, agent_role=None, root_scope=None) -> MemoryRecord \| None` | **阻塞**（提交到 save 池后 `future.result()`） | `read_only` 早退 `None`；per-call `root_scope` 覆盖实例值 | `:435-526` |
| `remember_many(contents, …) -> list[MemoryRecord]` | **非阻塞，且永远返回 `[]`**（`:584`） | 不能把返回值当写入结果；要记录只能 `remember()` 或事后 `list_records()` | `:528-584` |
| `recall(query, scope=None, categories=None, limit=10, depth="deep", source=None, include_private=False) -> list[MemoryMatch]` | sync | 首行 `drain_writes()` 读屏障；`depth: Literal["shallow","deep"]` | `:686-826` |
| `forget(scope, categories, older_than, metadata_filter, record_ids) -> int` | sync | 条件删除；**`read_only=True` 时仍会删除** | `:828-860` |
| `update(record_id, content=None, scope=None, categories=None, metadata=None, importance=None) -> MemoryRecord` | sync | 记录不存在 → `ValueError("Record not found: …")`；给了 `content` 就重新 embed；**不做 root_scope join**（不一致点） | `:862-909` |
| `scope(path)` / `slice(scopes, categories=None, read_only=True)` | sync | 造视图；`slice` 默认只读 | `:911-931` |
| `list_scopes(path=None)` / `list_records(scope=None, limit=200, offset=0)` / `info(path=None)` / `tree(path=None, max_depth=3)` / `list_categories(path=None)` | sync | 观测类；`tree` 每层子节点截断 `[:20]` | `:933-1026` |
| `reset(scope=None)` / `reset_all()` | sync | `reset` 持 `_reset_lock` 且先 `drain_writes()`；有 `root_scope` 时只清 root 内 | `:1028-1048` |
| `extract_memories(content) -> list[str]` | sync | **纯 helper，不写库**（LLM 抽取离散记忆） | `:672-684` |
| `drain_writes()` / `close()` | sync | 见 7.2.2 | `:355-375` |
| `aextract_memories` / `aremember` / `aremember_many` / `arecall` | async **壳** | 全部 `return self.<sync>()`，**不 offload 到线程**；且缺 `root_scope` 参数（`aremember` 还缺 `agent_role`） | `:1050-1117` |

**构造旋钮**（`Memory(...)` 字段，`:86-164`）：`llm`（默认 `"gpt-6-luna"`，`str` 时惰性建 `LLM`，失败抛 `RuntimeError` 附修复清单）、`storage`（默认 `"lancedb"`）、`embedder`（`None` → 默认 OpenAI `text-embedding-3-large`）、`recency_weight/semantic_weight/importance_weight`（`0.3/0.5/0.2`）、`recency_half_life_days`（30）、`consolidation_threshold`（0.85）、`consolidation_limit`（5）、`default_importance`（0.5）、`confidence_threshold_high/low`（0.8/0.5）、`complex_query_threshold`（0.7）、`exploration_budget`（1）、`query_analysis_threshold`（**200**）、`read_only`（False）、`root_scope`（None）。

`MemoryConfig`（`types.py:135-286`，自陈「not part of the public API」）与上面基本同名，两处例外：

| 旋钮 | 状态 | 证据 |
|------|------|------|
| `recall_oversample_factor`（默认 2） | **死旋钮**：全仓只有定义处，**无任何读取者**；真实过采样用模块常量 `_RECALL_OVERSAMPLE_FACTOR = 2` | `types.py:17,266-267` vs `recall_flow.py:104`、`memory_scope.py:313` |
| `batch_dedup_threshold`（默认 0.98） | **有读取者但调不动**：`Memory` 无同名字段，`model_post_init` 也不传 → 永远 0.98 | `types.py:203` → `encoding_flow.py:128`；`unified_memory.py:213-226` 未包含 |
| `query_analysis_threshold` | **默认值两处不一致**：`Memory` 200 / `MemoryConfig` 250。走 `Memory()` 的是 200；250 只在裸 `MemoryConfig()`（内部 Flow 的 `config or MemoryConfig()`）生效 | `unified_memory.py:144` vs `types.py:276` |

#### 7.2.2 并发与后台写

```text
remember()  ─┐
remember_many() ─┤→ _submit_save(fn, ...)  （整体在 with _reset_lock: 内，:309）
                 │   ctx = contextvars.copy_context()          :310
                 │   _save_pool.submit(ctx.run, fn, *args)     :312-314
                 │   except RuntimeError → 在调用线程同步执行（包成已完成 Future，不登记 pending）:315-323
                 └→ _on_save_done 回调：出队 + 有异常则 emit MemorySaveFailedEvent（外层 except Exception: pass）:329-353

_save_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="memory-save")   :170-174
```

| 事实 | 含义 |
|------|------|
| 单 worker | 同一 `Memory` 实例上所有写入（含 LLM 调用与存储写）**全局串行**；`EncodingFlow` 内部那个 10-worker 池只是这一个线程里的再并行 |
| `remember()` 阻塞 / `remember_many()` 非阻塞 | 前者 `future.result()`（`:490-501`），后者提交即返回 |
| 读屏障 | `recall()` 第一行 `drain_writes()`（`:718`）；内部用 `future.exception()` 阻塞而**不重抛**（`:368`） |
| 外部 drain 点 | `Crew._drain_memory_writes()`（`crew.py:1917-1946`；在 `CrewKickoffCompletedEvent` 之前 + `kickoff/akickoff` 的 finally）、`Flow._drain_memory_writes()`（`flow/runtime/__init__.py:1051-1066`，注释说明必须在 `FlowFinishedEvent` 前，否则 save span orphan） |
| 退出期 | `_background_encode_batch` 仅当 `RuntimeError` 文案含 `"cannot schedule new futures"` 时静默返回 `[]`，其他仍抛（`:646-655`） |

存储侧并发：**读不加锁、写加跨进程锁**（`b8d794267`）。`crewai_core.lock_store.lock` 在 `REDIS_URL` 存在且 redis 可导入时用 `portalocker.RedisLock`，否则 tempfile 文件锁，默认超时 **120s**（`lib/crewai-core/src/crewai_core/lock_store.py:36,80-120`）。LanceDB 锁名 `lancedb:<abs path>`（`lancedb_storage.py:117`）。

#### 7.2.3 写入管线 `EncodingFlow`（5 步）

```text
@start batch_embed                 :112-119   一次 embed_texts(全部 content)
  ↓
intra_batch_dedup                  :121-140   批内近重：阈值 config.batch_dedup_threshold(0.98)
                                               后来者 dropped=True（只丢，不合并内容）
  ↓
parallel_find_similar              :154-221   storage.search(scope_prefix=root[/item.scope],
                                               limit=consolidation_limit=5)
                                               搜索失败 → warning + 视为新记忆（不抛）
  ↓
parallel_analyze                   :223-363   按 (字段齐否 × 有相似否) 分 4 组，0/1/2 次 LLM
  ↓
execute_plans                      :387-517   delete → update → insert（顺序固定）
```

**4 组 LLM 调用**（`:283-326`；`fields_provided = scope is not None and categories is not None and importance is not None`，`has_similar = top_similarity >= 0.85`）：

| 组 | 条件 | LLM 次数 | 备注 |
|----|------|---------|------|
| A | 字段齐 + 无相似 | **0** | 走 `_apply_defaults`，直接 insert |
| B | 字段齐 + 有相似 | 1 | `analyze_for_consolidation` |
| C | 缺字段 + 无相似 | 1 | `analyze_for_save` |
| D | 缺字段 + 有相似 | **2（并发）** | save + consolidation |

字段解析优先级（`:328-355`）：`item.scope` **优先于** LLM 的 `suggested_scope`；`categories`/`importance` 调用方给了就不被 LLM 覆盖；`metadata` 则是 **LLM 抽取的键覆盖调用方同名键**（`dict(item.metadata or {}, **analysis.extracted_metadata)`）。

> 副作用：`MemoryScope.remember()` 把 `scope` 默认成 `"/"` 并显式下传 → `scope is not None` 成立但 categories/importance 仍缺 → 走 C/D 组仍调 LLM，而 LLM 的 `suggested_scope` 又被 `:331` 丢弃。

**落地顺序与已知缺陷**（`:387-517`）：

1. `storage.delete(record_ids=[…])`（`:469-471`）
2. 逐条 `storage.update(MemoryRecord(id=…, content=new_content, scope/categories/metadata/importance/created_at=existing…, last_accessed=now, embedding=…))`（`:473-490`）
   - ⚠ **未传 `source` / `private`** → 回落默认 `None` / `False`：被合并的私有记录会变成公开共享记录。
3. `storage.save(records)` 一次批量 insert（`:492-497`）

⚠ **注释与代码矛盾**（写文档必须注意）：`:442-445` 写着「Hold the write lock for the entire delete + update + insert sequence… The lock is reentrant (RLock)」，但该文件里 `store_lock` **零命中**——`c5a8fef11` 已删掉 `with self._storage.write_lock:`。实际原子性只靠 (a) save 池单 worker 串行、(b) 后端每个操作各自持跨进程锁。**无事务**：delete 成功后 update/insert 抛异常不回滚，只 emit `MemorySaveFailedEvent`。

**去重发生在 LLM 层，不在存储层**：批内 0.98（近重丢弃）+ 跨记录 0.85（触发 consolidation，由 LLM 出 `keep/update/delete` 计划，prompt 要求「Be conservative: prefer 'keep' when unsure」，`translations/en.json:75`）。

#### 7.2.4 召回管线 `RecallFlow` 与打分

```text
Memory.recall()
  ├─ drain_writes()                                        :718  读屏障
  ├─ scope join（root_scope + scope）                       :720-724
  ├─ depth=="shallow" → 单次向量检索（无过采样、无 LLM、无时间过滤）+ composite 重排   :739-772
  └─ depth=="deep"    → RecallFlow.kickoff()                :773-792
        @start analyze_query_step   :184-247   len(query) < 200 → 不调 LLM，recall_queries=[query]
                                               否则 analyze_query → recall_queries[:3] + 一次批量 embed
        filter_and_chunk            :249-270   suggested_scopes 或 storage.list_scopes → [:20]
        search_chunks → _do_search  :272-275   (embeddings × scopes) 笛卡尔积，
                                               limit × _RECALL_OVERSAMPLE_FACTOR(=2)，
                                               时间过滤 + 私有过滤，最多 4 线程
        @router decide_depth        :277-295   置信度路由（见下）
        recursive_exploration       :297-341   内联 prompt（memory 层唯一内联 prompt），
                                               budget -= 1，"missing" → evidence_gaps
        re_search / re_decide_depth :343-351   同一批 query_embeddings/scopes → 不改 confidence
        synthesize_results          :353-388   按 record.id 去重 + composite 排序 + [:limit]
                                               evidence_gaps 只挂 final_results[0]
```

**置信度路由**（`:277-295`，逐条）：

```python
if analysis and analysis.complexity == "complex" and confidence < 0.7:
    if exploration_budget > 0: return "explore_deeper"
if confidence >= 0.8: return "synthesize"
if exploration_budget > 0 and confidence < 0.5: return "explore_deeper"
return "synthesize"
```

`confidence` = 各 (query, scope) 命中**第一条**的 composite score 取 max（`:140-142,181`）。`exploration_budget = 0` 时永远只有一轮向量搜索。

> 「未验证」：`explore_deeper → re_search → re_decide_depth` 的再入依赖 Flow 运行时的 listener 重触发，**全仓测试对 `explore_deeper` 零命中**——宜写成「设计上支持 1 轮加深，但该分支未被测试覆盖」。

**复合分数公式**（`memory/types.py:345-380`，这是排序的真正依据）：

```python
decay     = 0.5 ** (age_days / recency_half_life_days)              # 半衰期默认 30 天
composite = semantic_weight * semantic_score                        # 0.5
          + recency_weight    * decay                               # 0.3
          + importance_weight * record.importance                   # 0.2
# match_reasons: 永远含 "semantic"；decay > 0.5 → "recency"；importance > 0.5 → "importance"
```

算例（默认权重）：semantic 0.8、importance 0.5、刚写入 → `0.4 + 0.3 + 0.1 = 0.80`；60 天（2 个半衰期，decay 0.25）→ `0.4 + 0.075 + 0.1 = 0.575`，与测试 `tests/memory/test_unified_memory.py:728-742` 一致（断言 `0.55 <= score <= 0.60` 且 `"recency" not in reasons`）。权重不要求和为 1，分数无上界裁剪。

**注意两级分数不是一回事**：存储层只按 `min_score` 过滤原始相似度（LanceDB 是 `1/(1+distance)`，Qdrant 是 cosine 原值，跨后端阈值不可比）；composite 在**已按存储分数截断的候选集内**重排，不是全局重排。

#### 7.2.5 存储后端

| | LanceDB（默认） | Qdrant Edge（可选，需 extras） |
|---|---|---|
| 选择 | `storage="lancedb"`；**任意其它字符串被当作路径** `LanceDBStorage(path=…)`（`unified_memory.py:251-254`） | `storage="qdrant-edge"`（`:243-246`），extras `qdrant-edge = ["qdrant-edge-py>=0.6.0"]`（`lib/crewai/pyproject.toml:130-131`） |
| 默认路径 | `$CREWAI_STORAGE_DIR/memory` 或 `db_storage_path()/memory`（`lancedb_storage.py:91-98`） | `…/memory/qdrant-edge/{central, worker-<pid>}`（`qdrant_edge_storage.py:104-115`） |
| 列/载荷 | 11 列：`id/content/scope/categories_str(JSON)/metadata_str(JSON)/importance/created_at(str)/last_accessed(str)/source/private/vector`（`:272-287`） | `record_id/content/scope/**scope_ancestors(list)**/categories(原生数组)/metadata(原生对象)/importance/created_at/last_accessed/source/private`（`:192-214`） |
| 索引 | **仅 1 个**：`create_scalar_index("scope", BTREE)`（`:220`）。**无向量索引、无 FTS、无 ANN 调参**（`nprobe`/`refine_factor`/IVF_PQ 源码零命中） | 3 个 payload keyword 索引：`scope_ancestors`/`categories`/`record_id`（`:169-183`） |
| 检索 | `table.search(vec).where(scope LIKE).limit(limit*3 if categories/metadata else limit)`；**categories/metadata 在 Python 侧后过滤**（因为是 JSON 字符串列）（`:410-431`） | `scope_ancestors` keyword 精确命中做前缀；**categories 服务端 `MatchAny` 过滤**（`d29a4a0ac`，注释解释客户端后过滤会漏掉排名靠后的匹配项）（`:333-355`） |
| score | `1/(1+distance)`（`:426`） | Qdrant cosine 原值（`:363,380`） |
| update | **delete + add**（非原子，两次写）（`:362-363`）；`save()` 纯 append，无 upsert | **upsert 同 point id**（`:523`） |
| 多进程 | 跨进程锁 + Lance commit 冲突重试（5 次，0.2s 起指数退避，`:40-41,153-178`） | **write-local/sync-central**：写只落 `worker-<pid>`，读扇出两 shard（local 无条件覆盖），`atexit` → `close()` → `flush_to_central()`；启动时 `_cleanup_orphaned_shards()` 用 `os.kill(pid,0)` 回收死进程数据（`:818-872`） |
| async | `asave/asearch/adelete` **直接调同步方法**（签名兼容，不卸阻塞，`:668-703`） | 用 `asyncio.to_thread`（真线程化，`:874-914`） |
| 可插拔 | `set_memory_storage_factory(factory)`（进程级，`storage/factory.py:33-45`）；factory 只对**字符串 spec** 生效，不认识的 spec 必须返回 `None` 让内置接管；**显式传实例永远优先**（`unified_memory.py:237-256`）。同型兄弟 seam：knowledge / rag / flow persistence（`891902632`） |

**存储层没有的能力**（常被误认为有）：TTL / 自动过期（grep `ttl|expire` 零命中，只有显式 `forget(older_than=…)` 与 `reset()`）、FTS/混合检索、向量 ANN 索引、记录级 `updated_at`、访问**次数**（只有 `last_accessed` 时间戳）。

**已知截断与陷阱**：

| 陷阱 | 事实 | 证据 |
|------|------|------|
| 50k 扫描上限 | `_SCAN_ROWS_LIMIT = 50_000` → `get_scope_info`/`list_scopes`/`list_categories`/`count(scope)` 的统计在超 50k 行时被截断；`list_records` 已改走原生 `order_by` 不受限 | `lancedb_storage.py:34,489,514-543` |
| `older_than` 被忽略 | LanceDB 走 `record_ids` 快路径时 `older_than` 静默忽略；Qdrant 对应条件包含它 | `lancedb_storage.py:444` vs `qdrant_edge_storage.py:460` |
| filter 注入已修 | `40bb2d3b5` 引入 `_sql_str` / `_scope_prefix_filter`（转义 `'` `\` `%` `_`，Lance 只支持 `\` 作 LIKE escape）；此前 `o'brien`、`/metrics/100%`、`/a_b` 会误匹配或语法破坏 | `lancedb_storage.py:44-63`；回归 `tests/memory/test_lancedb_filter_escaping.py` |
| `update` 序列化失败会删旧记录（已修） | `78cc9d9e9` 把构造 row 提到 delete **之前**，不可 JSON 序列化的 metadata 不再先删旧记录 | `:344-363`；`tests/memory/test_lancedb_update.py:12-34` |
| `list_records` 排序（已修） | `6ae4fb51e` 改为 LanceDB 原生 `ColumnOrdering(created_at, desc)`（此前是 `_scan_rows` + Python sort + 切片） | `:537-541`；`tests/memory/test_unified_memory.py:201-295` |
| 维度迁移硬失败 | `EmbeddingDimensionMismatchError(ValueError)`——**故意不用 `RuntimeError`**，因为 save 管线把 `RuntimeError` 当解释器关闭信号静默丢弃（`backend.py:11-41`）；缺 embedding 会被**零向量填充**（静默降级） | `backend.py:17-21`、`lancedb_storage.py:333-335` |
| 私有过滤只在客户端 | 两个后端都不在 where 里过滤 `private`/`source`；由 `unified_memory.py:751-761` / `recall_flow.py:109-118` 处理，注释明确规避 `None == None` 泄露；`include_private=True` 会**绕过 source 隔离**看到全部私有记录 | 同上 |
| compaction ≠ VACUUM | 每次 `save()` 产生一个新 fragment，`compact_every=100` 默认，后台 daemon 线程 `lancedb-compact`；`optimize()` 是同步逃生舱但**无生产调用点** | `:73,226-256,652-661` |
| Qdrant point id 有损 | UUID → `int % (2**63-1)`；非 UUID 只取前 8 字节哈希；`record_id` 才是真身 | `qdrant_edge_storage.py:53-63` |

#### 7.2.6 `kickoff_task_outputs_storage.py`（不是语义记忆）

同名目录下的 `KickoffTaskOutputsSQLiteStorage`（`:20`）与记忆检索无关，是 kickoff 输出重放用的 SQLite：

- 路径 `db_storage_path()/latest_kickoff_task_outputs.db`（与 `memory/` **同级**，不在其内，`:26-27`）；锁名 `sqlite:<realpath>`（`:29`）；`journal_mode=WAL`（`:45`）
- 表 `latest_kickoff_task_outputs(task_id PK, task_key, expected_output, output JSON, task_index, inputs JSON, was_replayed, timestamp)`（`:48-58`），唯一一处在线加列迁移（缺 `task_key` → `ALTER TABLE`，`:61-70`）
- `2c24b95ea` 修的是连接泄漏：`with sqlite3.connect(…)` 只 commit 不 close，Windows 上库文件被锁（WinError 32）→ 现外包 `contextlib.closing`（5 处，`:44,101,146,187,228`）
- `update()` 的 `SET` 是**动态拼列名**（非参数化，源码带 `# nosec # noqa: S608`，`:160`）
- 生命周期：`TaskOutputStorageHandler` 持有；`crewai reset-memories --kickoff-outputs` 清它

---

### 7.3 记忆在 Prompt 中的注入

**注入位置**：不是独立占位符，而是**追加到已格式化的 `task_prompt` 尾部**，整串再填进 `slices.task` 的 `{input}`（`translations/en.json:9`）。因此 **memory 文本在 `{input}` 里面**，任务模板里没有 `memory` 占位符。`formatted_task_instructions`（`en.json:29`）与 memory 无关（结构化输出 converter 用）。

**现行模板原文**（`translations/en.json:10`，键 `slices.memory`；旧文档那份中文译文的**后半句被漏掉了**）：

```text
# Memories from past conversations:
{memory}

IMPORTANT: The memories above are an automatic selection and may be INCOMPLETE. If the task involves counting, listing, or summing items (e.g. 'how many', 'total', 'list all'), you MUST use the Search memory tool with several different queries before answering — do NOT rely solely on the memories shown above. Enumerate each distinct item you find before giving a final count.
```

**每条记忆怎么渲染**（`MemoryMatch.format()`，`memory/types.py:92-106`，逐字）：

```python
lines = [f"- (score={self.score:.2f}) {self.record.content}"]
if self.record.categories:  lines.append(f"  categories: {', '.join(self.record.categories)}")
if self.record.metadata:
    for key, value in self.record.metadata.items():
        if value is not None:  lines.append(f"  {key}: {value}")
```

即模型看到的是 `- (score=0.80) <内容>` + 缩进的 categories / metadata 行，**不是**旧文档示例里的裸 bullet 列表。

**三条注入路径与 `limit`（各不相同）**：

| 路径 | 代码 | `limit` | 备注 |
|------|------|---------|------|
| Task 执行（最常见） | `agent/core.py:803-869`（`_retrieve_memory_context`），由 `_prepare_task_execution` 最后一行调用（`:734`） | **5**（`:835`） | memory 在 **knowledge 之前**（`:1038` → `:1041`）；发 `MemoryRetrievalStarted/Completed/FailedEvent`（`:818-870`）；`HookAborted` 上抛，其他失败降级为无 memory |
| `Agent.kickoff(messages)` 独立路径 | `agent/core.py:1850` | **20** | recall 文本是**整段历史消息**（`:1824`）；**没有 crew memory 回退**（`_prepare_kickoff` 只取 `self.memory`，`:1730`） |
| `LiteAgent`（已 deprecated） | `lite_agent.py:616-622` | **10** | 渲染**不带 score**（逐条 `f"- {m.record.content}"`，`:619`）；注入目标是 **system message**（`:623-627`），不是 task prompt。整类 `@deprecated(… removed in v2.0.0)`（`:189`） |

**自动挂的工具**（`tools/memory_tools.py`）：`memory` 解析到就**自动加**，没有 opt-in/opt-out 开关（`crew.py:1709-1711`、`_add_memory_tools` `:1818-1830`）。

| 类 | 模型看到的 name | 入参 schema | 行为 |
|----|-----------------|-------------|------|
| `RecallMemoryTool`（`:25-60`） | **`"Search memory"`** | `queries: list[str]`（`:13-23`） | 每个 query `limit=20`、按 `record.id` 去重；无命中返回 `"No relevant memories found."` |
| `RememberTool`（`:75-101`） | **`"Save to memory"`** | `contents: list[str] \| str`（`:63-72`） | 单条走 `remember()` 同步，返回 `"Saved to memory (scope=…, importance=…)"`；多条走 `remember_many` 后台，返回 `"Saving N items to memory in background."` |

`create_memory_tools()`（`:104-130`）**永远加 Recall**；`memory.read_only` 为真时**不加 Remember**。由于 `MemorySlice.read_only` 默认 `True`（`memory_scope.py:238`），把 crew 挂成 Slice 时模型默认只能检索不能写。

**写入侧不是 prompt 注入，而是任务收尾**：`AgentFinish` 之后同步调用 `_save_to_memory`（`base_agent_executor.py:31-70`；调用点 `agents/agent_executor.py:3209` / `:3302`），跳过条件为 memory 为 None / 无 task / `read_only` / 输出含 `Delegate work to coworker`（避免把委派文本存成记忆）。

---

### 7.4 写这套记忆时的注意事项（源码级）

1. **默认值不对称**：`Crew.memory` 默认 `False`，`Flow` 默认**自动创建** `Memory(root_scope="/flow/…")`（`flow/runtime/__init__.py:893-897`）。内部 Flow（`EncodingFlow`/`RecallFlow`/`AgentExecutor`/`conversation`）都靠 `_skip_auto_memory = True` 阻断（`encoding_flow.py:87`、`recall_flow.py:68`、`agents/agent_executor.py:218`、`agent/conversation.py:50`）。
2. **`agent.memory` 从不被 crew 赋值**：全仓无 `agent.memory = …`。共享靠**用时回退** `agent.memory or crew._memory`（`crew.py:1709`、`agent/core.py:830-832`、`base_agent_executor.py:36-38`）。层级模式下 manager agent 不带 memory → 回退到 crew。
3. **`Crew._memory` 是 PrivateAttr**（不进 `model_dump`），但 `Crew.copy()` 显式排除 `"_memory"` 后把实例塞回 `memory`（`crew.py:2248,2289-2290`）→ 副本**共享同一个 Memory 实例**。
4. **checkpoint 只持久化 memory 配置**，活的 `Memory` 靠 `bind()` 重建（`state/runtime.py:128-138 _backfill_memory_kind`、`crew.py:554-588`）。
5. **`read_only` 是「部分只读」**：`forget()` / `reset()` 在只读下**仍会删除**（`unified_memory.py:849-860` 无 read_only 检查）。
6. **naive 时间戳**：`datetime.utcnow()` 遍布 `types.py:47,51,364` 等，`memory/` 内**无 tz-aware 用法**；两后端 `_parse_dt` 把 `"Z"` 换成 `"+00:00"`。若库里出现带偏移的 `created_at`，`compute_composite_score` 的减法会 `TypeError`，且该句不在 try 内（`recall_flow.py:371`）。默认写入路径不触发（存的是 naive isoformat）。
7. **事件**：`memory/` 里只有 `unified_memory.py` 发事件（9 处）；`MemoryQuery*` / `MemorySave*` 在 `events/types/memory_events.py:23-79`；`MemoryRetrieval*` 由 facade 之外发（`agent/core.py:818,845,1843,1862`）。`MemoryQueryStartedEvent.score_threshold` **恒为 `None`**——门面已无阈值概念。`EncodingFlow`/`RecallFlow` 都 `suppress_flow_events=True`。
8. **`reset_memories` 的 legacy 兼容**：`long/short/entity/external` 会被归一成 `memory`（`crew.py:2423-2425`）——旧命令仍跑，但语义已是「清整个 LanceDB」。
9. **`AgentExecutor` 的过时 docstring**：`agents/agent_executor.py:211` 仍写「Provides memory methods (short/long/external term)」，**已不实**（读源码时别被它误导）。
10. **`recall_oversample_factor` 不可调**（死旋钮）；shallow 与 deep 的过采样也不对称（shallow 不过采样 `:748`，deep ×2 `recall_flow.py:104`）→ 同一 `limit` 下两条路径召回池不同。

## 8. Skills 系统

> **流程总览**：§0.11（discover → prompt 注入，非独立 tool）。本节为 API 与 SKILL.md 格式。

> Skills 注入点是 **system prompt 的 `<skills>` 块**，不是 Cursor/Hermes 式的独立 Skill tool。

### 8.1 Skills 架构（源码 API）

```python
# lib/crewai/src/crewai/skills/loader.py

def discover_skills(search_path: Path, source: BaseAgent | None = None) -> list[Skill]:
    """扫描目录下含 SKILL.md 的子目录，默认 METADATA 披露级别。"""


def activate_skill(skill: Skill, source: BaseAgent | None = None) -> Skill:
    """将 skill 提升到 INSTRUCTIONS 级（加载 SKILL.md 正文）。幂等。"""


def load_skills(items: list[Path | Skill | str], source: BaseAgent | None = None) -> list[Skill]:
    """统一入口：路径 / Skill 对象 / 内联 SKILL.md / @org/registry 引用。"""


def format_skill_context(skill: Skill) -> str:
    """格式化为 <skill name="...">...</skill>，供 Prompts._build_skill_block() 使用。"""
```

Agent / Crew 集成：

```python
# lib/crewai/src/crewai/agent/core.py — Agent.set_skills()
# lib/crewai/src/crewai/crews/utils.py — setup_agents() → _resolve_crew_skills()
# lib/crewai/src/crewai/utilities/prompts.py — Prompts._build_skill_block()
```

目录结构（与旧文档一致）：

```text
skills/
├── code-review/
│   ├── SKILL.md          # 必需
│   ├── references/       # 可选
│   ├── templates/
│   └── assets/
```

---
### 8.2 Skill 文件格式

```markdown
---
name: code-review
description: Conduct thorough code reviews following best practices
version: 1.0.0
tags: [code-quality, review, best-practices]
---

# Code Review Skill

## When to Use

Use this skill when:
- You need to review pull requests
- Evaluating code quality
- Checking for security vulnerabilities

## Review Checklist

1. **Functionality**: Does the code work as intended?
2. **Readability**: Is the code easy to understand?
3. **Performance**: Are there any performance issues?
4. **Security**: Any security vulnerabilities?
5. **Testing**: Are there adequate tests?

## Example Review

```markdown
## Code Review Feedback

### Strengths
- Clear variable names
- Good error handling

### Issues
1. Line 42: Potential null pointer exception
2. Line 58: Missing input validation

### Suggestions
- Add unit tests for edge cases
- Consider using type hints
```


---

### 8.3 配置与加载流程

```python
from pathlib import Path
from crewai import Agent, Crew

agent = Agent(
    role="Reviewer",
    goal="Review code quality",
    backstory="Senior engineer.",
    skills=[Path("./skills/code-review")],  # 目录内含 SKILL.md
    # 或 skills=["@org/shared-skill"],     # registry 引用
    # 或 skills=[inline_skill_md_string],
)

crew = Crew(
    agents=[agent],
    tasks=[...],
    skills=[Path("./skills/shared")],  # crew 级 skills 会合并到每个 agent
)
```

```text
Agent.set_skills() / setup_agents()
  → load_skills() → discover_skills() 扫描 SKILL.md
  → crew 级 skill 经 activate_skill() 提升到 INSTRUCTIONS 级
  → Prompts._build_skill_block() → 追加到 system prompt 的 <skills> XML
```

披露级别（`METADATA` / `INSTRUCTIONS` / `RESOURCES`）控制注入内容多少：`METADATA` 仅 name+description；`INSTRUCTIONS` 含完整 SKILL.md 正文。

Flow 定义另有 `FlowDefinition.skill()` 用于生成 **Flow YAML 编写指南**（`flow/skill.py`），与 Agent SKILL.md 是不同用途。

---

## 9. Tools 系统设计

### 9.1 工具注册与发现

```python
# crewai/tools/base_tool.py

class BaseTool(BaseModel):
    """
    工具基类

    每个工具需要实现：
    1. name: 工具名称
    2. description: 工具描述
    3. _run: 执行逻辑
    """

    name: str = Field(..., description="Tool name")
    description: str = Field(..., description="Tool description")
    args_schema: type[BaseModel] | None = Field(
        default=None,
        description="Pydantic schema for tool arguments"
    )

    def run(self, input_data: dict) -> Any:
        """
        执行工具

        Args:
            input_data: 工具输入

        Returns:
            工具输出
        """

        # 1. 验证输入
        if self.args_schema:
            validated = self.args_schema(**input_data)
            input_data = validated.dict()

        # 2. 执行
        try:
            result = self._run(**input_data)
        except Exception as e:
            result = f"Error: {str(e)}"

        # 3. 格式化输出
        return self._format_result(result)

    def _run(self, **kwargs) -> Any:
        """子类实现具体逻辑"""
        raise NotImplementedError

    def _format_result(self, result: Any) -> str:
        """格式化结果为字符串"""
        if isinstance(result, str):
            return result
        return json.dumps(result, ensure_ascii=False)
```

---

### 9.2 内置工具示例

#### Search Web Tool

```python
from crewai.tools import BaseTool

class SearchWebTool(BaseTool):
    name: str = "search_web"
    description: str = "Search the web for information"

    class ArgsSchema(BaseModel):
        query: str = Field(..., description="Search query")
        num_results: int = Field(default=5, description="Number of results")

    args_schema: type[BaseModel] = ArgsSchema

    def _run(self, query: str, num_results: int = 5) -> str:
        """执行网络搜索"""

        # 调用搜索引擎 API
        results = search_engine.search(query, num_results=num_results)

        # 格式化结果
        formatted = []
        for i, result in enumerate(results, 1):
            formatted.append(f"{i}. {result.title}\n   URL: {result.url}\n   Summary: {result.snippet}")

        return "\n\n".join(formatted)
```

---

## 10. Crew 核心架构深度解析

> **编排总览**：§0.5（Sequential/Hierarchical）、§0.12（委托）、§0.14（端到端时序）。可运行示例：[`examples/crewai-hermes-demo`](../../examples/crewai-hermes-demo/demo.py)。

### 10.1 Crew 类结构分析

Crew 是整个框架的**核心编排器**,负责管理 Agent 团队和任务流程。

```python
# crewai/crew.py:158-300

class Crew(FlowTrackable, BaseModel):
    """
    Represents a group of agents, defining how they should collaborate and the
    tasks they should perform.

    Attributes:
        tasks: list of tasks assigned to the crew.
        agents: list of agents part of this crew.
        manager_llm: The language model that will run manager agent.
        manager_agent: Custom agent that will be used as manager.
        memory: Whether the crew should use memory to store memories of it's execution.
        cache: Whether the crew should use a cache to store the results of the tools execution.
        function_calling_llm: The language model that will run the tool calling for all the agents.
        process: The process flow that the crew will follow (e.g., sequential, hierarchical).
        verbose: Indicates the verbosity level for logging during execution.
        config: Configuration settings for the crew.
        max_rpm: Maximum number of requests per minute for the crew execution to be respected.
        prompt_file: Path to the prompt json file to be used for the crew.
        id: A unique identifier for the crew instance.
        task_callback: Callback to be executed after each task for every agents execution.
        step_callback: Callback to be executed after each step for every agents execution.
        share_crew: Whether you want to share the complete crew information and execution with crewAI.
        planning: Plan the crew execution and add the plan to the crew.
        chat_llm: The language model used for orchestrating chat interactions with the crew.
        security_config: Security configuration for the crew, including fingerprinting.
    """

    # 核心属性
    agents: Annotated[
        list[BaseAgent],
        BeforeValidator(_resolve_agents),
    ] = Field(
        default_factory=list,
        description="List of agents in this crew",
    )
    tasks: list[Task] = Field(
        default_factory=list,
        description="List of tasks in this crew",
    )

    # 流程控制
    process: Process = Field(
        default=Process.sequential,
        description="Process flow (sequential, hierarchical)",
    )

    # 记忆系统
    memory: bool = Field(
        default=False,
        description="Whether the crew should use memory",
    )
    memory_config: MemoryConfig | None = Field(
        default=None,
        description="Configuration for the crew's memory system",
    )

    # LLM 配置
    manager_llm: str | BaseLLM | None = Field(
        default=None,
        description="Language model for manager agent (hierarchical process)",
    )
    function_calling_llm: str | BaseLLM | None = Field(
        default=None,
        description="Language model for tool calling across all agents",
    )

    # 性能控制
    max_rpm: int | None = Field(
        default=None,
        description="Maximum requests per minute",
    )
    cache: bool = Field(
        default=True,
        description="Whether to cache tool execution results",
    )

    # 高级功能
    planning: bool = Field(
        default=False,
        description="Enable planning phase before execution",
    )
    guardrails: GuardrailsType | None = Field(
        default=None,
        description="Guardrails for output validation",
    )
```

**关键设计点**:
- ✅ **Pydantic 模型**:所有配置通过 Pydantic 验证和序列化
- ✅ **FlowTrackable 继承**:支持工作流跟踪和可视化
- ✅ **灵活流程**:支持三种不同的协作模式
- ✅ **事件驱动**:通过 `crewai_event_bus` 发送执行事件

---

### 10.2 Kickoff 执行流程

> **权威时序见 §0.5**；下图与 `crew.py` `kickoff()` → `prepare_kickoff()` → `_run_*_process()` → `_execute_tasks()` 一致。

```mermaid
sequenceDiagram
    participant User as 用户
    participant Crew as Crew
    participant Prep as prepare_kickoff
    participant Exec as _execute_tasks
    participant Task as Task
    participant Agent as Agent
    participant EX as AgentExecutor

    User->>Crew: kickoff(inputs)
    Crew->>Prep: hooks / interpolate / setup_agents
    alt crew.planning
        Prep->>Prep: CrewPlanner → task.description +=
    end
    Prep-->>Crew: ready

    alt Process.sequential
        Crew->>Exec: _run_sequential_process
    else Process.hierarchical
        Crew->>Crew: _create_manager_agent
        Crew->>Exec: _run_hierarchical_process
    end

    loop 每个 Task（线性）
        Exec->>Exec: prepare_task_execution / merge tools MCP
        Exec->>Task: execute_sync(agent, context, tools)
        Task->>Agent: execute_task
        Agent->>EX: invoke → Flow.kickoff
        EX-->>Agent: output
        Agent-->>Exec: TaskOutput
    end

    Exec-->>Crew: _create_crew_output
    Crew-->>User: CrewOutput
```

**详细代码实现**（Agent 内层 loop 见 **§5.0**）：

```python
# crewai/crew.py:700-900

def kickoff(
    self,
    inputs: dict[str, Any] | None = None,
) -> CrewOutput:
    """
    Execute the crew with given inputs.

    Args:
        inputs: Dictionary of input variables for task interpolation.

    Returns:
        CrewOutput containing final result and execution metrics.
    """

    # 1. 准备阶段
    prepare_kickoff(self, inputs)

    # 2. 检查是否跳过执行
    if check_conditional_skip(self):
        return CrewOutput(
            raw="",
            pydantic=None,
            json_dict=None,
            tasks_output=[],
            token_usage=UsageMetrics(),
        )

    # 3. 发射开始事件
    crewai_event_bus.emit(
        self,
        CrewKickoffStartedEvent(inputs=inputs),
    )

    try:
        # 4. 根据流程类型执行（源码：仅 sequential / hierarchical）
        if self.process == Process.sequential:
            result = self._run_sequential_process()
        elif self.process == Process.hierarchical:
            result = self._run_hierarchical_process()
        else:
            raise NotImplementedError(f"The process '{self.process}' is not implemented yet.")

        # 5. 发射完成事件
        crewai_event_bus.emit(
            self,
            CrewKickoffCompletedEvent(output=result),
        )

        return result

    except Exception as e:
        # 6. 错误处理
        crewai_event_bus.emit(
            self,
            CrewKickoffFailedEvent(error=str(e)),
        )
        raise
```

---

### 10.3 顺序流程 (Sequential Process)

```python
# crew.py — 实际入口

def _run_sequential_process(self) -> CrewOutput:
    return self._execute_tasks(self.tasks)
```

`_execute_tasks` 线性遍历 `crew.tasks`：`prepare_task_execution` → `task.execute_sync(agent=_get_agent_to_use(task), ...)` → 累积 `TaskOutput` 作为后续 `context`。

**特点**:
- ✅ **简单直观**:任务按顺序执行,易于理解和调试
- ✅ **上下文传递**:每个任务可以访问前序任务的输出
- ✅ **适合线性工作流**:如 Research → Write → Review

---

### 10.4 层级流程 (Hierarchical Process)

> **与源码对齐**：`kickoff()` → `_run_hierarchical_process()` → `_create_manager_agent()` → **同一** `_execute_tasks()`。Manager **不是** kickoff 前单独 `plan_tasks()`；而是在 **每个 Task** 的 `execute_task` 中通过 **委托工具** 调用 Worker。

**谁是 Manager？**

| 场景 | 结果 |
|------|------|
| `manager_llm=...`，未传 `manager_agent` | 自动创建 Agent：`role="Crew Manager"`（i18n），`llm=manager_llm`，`tools=AgentTools(agents=self.agents)` |
| `manager_agent=custom` | 使用 `custom`；须 **不在** `agents[]` 内；不应自带 tools |
| `agents=[researcher, writer, reviewer]` | 仅为 **Worker 池**；hierarchical 下 **不** 作为 `_get_agent_to_use()` 的返回值 |

**源码要点**（`crew.py`）：

```python
def _run_hierarchical_process(self) -> CrewOutput:
    self._create_manager_agent()
    return self._execute_tasks(self.tasks)  # 与 sequential 相同循环

def _create_manager_agent(self) -> None:
    if self.manager_agent is not None:
        self.manager_agent.allow_delegation = True
        manager = self.manager_agent
    else:
        manager = Agent(
            role=i18n.retrieve("hierarchical_manager_agent", "role"),  # "Crew Manager"
            goal=...,
            backstory=...,
            tools=AgentTools(agents=self.agents).tools(),
            allow_delegation=True,
            llm=self.manager_llm,
        )
        self.manager_agent = manager

def _get_agent_to_use(self, task: Task) -> BaseAgent | None:
    if self.process == Process.hierarchical:
        return self.manager_agent
    return task.agent
```

`task.agent` 仍可在 Task 定义里标注语义或委托范围，但 **Crew 级 Task 循环不会直接调用它**（除非 Manager 通过委托工具触发 Worker 的 `execute_task`）。

**协作时序**：见 **§0.5.2**。

**特点**:
- ✅ Manager 在 **运行时** 决定派哪个 Worker
- ✅ 与 Sequential **共用** Task 循环与 context 传递
- ❌ **不是** 独立的子任务 DAG 调度器
- ❌ Manager 额外 Token；委托链路过长时延迟高

---

### 10.5 Task 级异步（非 Process.parallel）

> `Process` 枚举 **只有** `sequential` 与 `hierarchical`。并行通过 **`Task(async_execution=True)`** 在 `_execute_tasks` 内 `execute_async` + `asyncio.gather` 实现。

```python
# crew.py _execute_tasks 片段（概念）

for task in tasks:
    if task.async_execution:
        futures.append(task.execute_async(agent, context, tools))
    else:
        if futures:
            task_outputs.extend(await gather(futures))
        task_output = task.execute_sync(...)
```

**特点**:
- ✅ 无依赖 Task 可并发，缩短 wall time
- ❌ 并发 Task **不能**依赖同轮尚未完成的 async 兄弟输出
- ❌ 与 hierarchical Manager 委托正交——需自行设计 Task 图

---

## 11. 事件总线与 Flow

> **Flow 与 Crew/Agent 关系**：§0.4、§0.13、§0.14。用户 Flow 在 **L0**；`AgentExecutor` 内层 Flow 在 **L3**。

### 11.1 事件总线（`crewai_event_bus`）

CrewAI 通过全局事件总线解耦执行与观测。核心类型包括：

- **Crew / Task**：`crew_kickoff_*`、`task_started`、`task_completed`
- **Agent**：`agent_logs_*`、`agent_execution_*`
- **LLM**：`llm_call_*`、`llm_stream_chunk`、`llm_guardrail_*`
- **Tool**：`tool_usage_*`
- **MCP**：`mcp_connection_*`、`mcp_tool_execution_*`
- **Skill**：`skill_discovery_*`、`skill_activated`
- **Checkpoint**：与 `CheckpointConfig.on_events` 对齐的 80+ 事件类型

```python
from crewai.events.event_bus import crewai_event_bus

@crewai_event_bus.on("task_completed")
def on_task_done(source, event):
    print(event.output)
```

Console 输出由 `events/utils/console_formatter.py` 格式化（含 MCP、Guardrail、Streaming Live 面板）。

### 11.2 Flow 工作流

除 `AgentExecutor` 内嵌的 Flow 外，CrewAI 提供用户级 **`crewai.flow.Flow`**：

```python
from crewai.flow import Flow, start, router, listen, or_
from crewai import Agent, Crew, Task

class ResearchFlow(Flow):
    @start()
    def init(self):
        return {"topic": "AI agents"}

    @router(init)
    def route(self):
        return "deep" if len(self.state["topic"]) > 3 else "quick"

    @listen("deep")
    def run_crew(self):
        agent = Agent(role="Researcher", goal="Research", backstory="...")
        task = Task(description=f"Research {self.state['topic']}", agent=agent)
        return Crew(agents=[agent], tasks=[task]).kickoff().raw

flow = ResearchFlow()
result = flow.kickoff()
```

**声明式 Flow**：`flow/flow_definition.py` + `project/json_loader.py` 支持 YAML/JSON；`FlowDefinition.skill()` 生成 Flow 编写指南（`flow/skill.py`）。

Flow 支持 `checkpoint=`、`stream=True`、`from_checkpoint()`，与 Crew/Agent 共用 `CheckpointConfig`。

**完整概念 demo**（Flow 嵌两套 Crew：memory + skill + planning + hierarchical 委托）：见仓库根 [`examples/crewai-hermes-demo`](../../examples/crewai-hermes-demo/) 与 **§0.13**。

### 11.3 `@router` 分支 Flow 专节

> **定位**：`@router` 是用户 Flow（L0）的 **条件分支与循环** 机制；与 `AgentExecutor` 内 ~30 个 `@router` **语法相同、引擎相同**，但后者是框架固定图（L3），用户一般不改。

#### 11.3.1 三种 DSL 装饰器对比

| 装饰器 | 角色 | 触发条件 | 返回值作用 |
|--------|------|----------|------------|
| **`@start()`** | 入口 / 可被事件重启 | `kickoff` 或 `@start("event")` 匹配 | 可选；作为下一跳 trigger payload |
| **`@listen(...)`** | 副作用步骤 | 前置方法完成或 **字符串事件名** | 作为后续 trigger payload |
| **`@router(...)`** | **分支决策** | 同 `@listen`（监听前置完成） | **必须**（通常）返回 **事件名字符串**，决定下一批 `@listen("事件")` |

```text
@start begin
  → @router(begin) 返回 "path_a" | "path_b"
      → @listen("path_a") 或 @listen("path_b")
      → 可再接 @router 形成链或环
```

**与 Crew `Process` 的区别**：`Process` 在 **L1** 用 Task 顺序 / Manager 委托分支；`@router` 在 **L0** 用 Python 返回值分支 **Flow 方法**（可内嵌不同 `Crew.kickoff()`）。

#### 11.3.2 运行时：`router` 返回值如何变成下一跳

源码：`flow/runtime/__init__.py` → `_execute_listeners()`。

```text
某方法 M 执行完成 (trigger_method=M, result=R)
  1. while True:
       a. 找出所有 @router 且 listen 条件满足 M 的 router 方法
       b. **串行**执行每个 router（非并行）
       c. router 返回值 str → 转为新事件名 FlowMethodName
       d. 把该事件名加入 router_results，current_trigger = 返回值
       e. 若无新 router 被触发 → 跳出 while
  2. 对 [M, *router_results] 中每个 trigger：
       并行执行匹配的 @listen（非 router）方法
  3. 每个 listener 完成后再递归 _execute_listeners
```

要点：

- **Router 串行、Listener 并行**（同 wave 内）。
- **链式 router**：`@router(kick)` 返回 `"SignalA"` → 可触发 `@router("SignalA")` 再返回 `"SignalB"`，同一 while 内连续执行。
- **循环**：router 返回的事件可重新触发 `@listen(or_(...))`；runtime 对 `or_` listener 有 **re-arm** 逻辑（见 `test_or_listener_re_arms_across_router_loop`）。

```mermaid
sequenceDiagram
    participant RT as Flow runtime
    participant S as @start begin
    participant R as @router decide
    participant L as @listen branch

    RT->>S: execute start
    S-->>RT: result
    RT->>R: router triggered by begin
    R-->>RT: return "go_deep"
    Note over RT: router while 结束
    RT->>L: listen("go_deep") parallel wave
    L-->>RT: done
```

#### 11.3.3 最小分支示例

```python
from crewai.flow import Flow, listen, router, start

class BranchFlow(Flow):
    @start()
    def begin(self):
        self.state["score"] = 85

    @router(begin)
    def decide(self) -> str:
        return "pass" if self.state["score"] >= 60 else "fail"

    @listen("pass")
    def on_pass(self):
        return "approved"

    @listen("fail")
    def on_fail(self):
        return "rejected"

assert BranchFlow().kickoff() == "approved"
```

**返回值类型**：可用 `-> Literal["pass", "fail"]` 或 `Enum`；DSL 从注解提取合法事件（`emit` 可视化用）。也可用 `@router(begin, emit=["pass", "fail"])` 显式声明。

#### 11.3.4 条件组合：`or_` / `and_`

来自 `crewai.flow import or_, and_`（`flow/dsl/_conditions.py`）。

| 组合 | 语义 | 典型用法 |
|------|------|----------|
| `@listen(or_(a, b))` | **任一**前置事件满足即触发 | 多 router 出口汇入同一 handler |
| `@listen(and_(a, b))` | **全部**满足才触发 | 等多步完成再汇总 |
| `@router(and_(validate, process))` | 多前置都完成后才跑 router | 门禁式路由 |

```python
from crewai.flow import Flow, and_, listen, or_, router, start

class OrListenFlow(Flow):
    @start()
    def kick(self):
        return "kick"

    @router(kick)
    def route_a(self):
        return "SignalA"

    @listen(or_("SignalA", "SignalB"))
    def handler(self):
        ...

    @router(handler)
    def loop_router(self):
        return "stop" if self.state["n"] >= 3 else "SignalB"
```

**注意**：`or_` 多事件 **竞态** 时只触发一次（`_build_racing_groups`）；chained router 同一 wave 内不会对同一 `or_` listener double-fire。

#### 11.3.5 `@router` + Crew：按分支跑不同流水线

```python
from crewai import Agent, Crew, Process, Task
from crewai.flow import Flow, listen, router, start

class TopicFlow(Flow):
    @start()
    def init(self, topic: str, mode: str = "quick"):
        self.state["topic"] = topic
        self.state["mode"] = mode

    @router(init)
    def pick_pipeline(self) -> str:
        return "deep_crew" if self.state["mode"] == "deep" else "quick_crew"

    @listen("quick_crew")
    def run_quick(self):
        agent = Agent(role="Analyst", goal="Brief", backstory="...")
        task = Task(description="One paragraph on {topic}", agent=agent)
        return Crew(agents=[agent], tasks=[task]).kickoff(
            inputs={"topic": self.state["topic"]}
        ).raw

    @listen("deep_crew")
    def run_deep(self):
        # sequential 多 Task 或 hierarchical — 另一套 Crew
        ...
        return "..."

TopicFlow().kickoff(inputs={"topic": "agents", "mode": "deep"})
```

此处 **router 选 L1 编排策略**；进入 Crew 后不再走 `@router`，而走 Task / Manager 委托（§0.5、§0.12）。

#### 11.3.6 `@start("event")` 与 router 重启

Router 返回值还可触发 **`@start("branch_event")`**（不仅是 `@listen`）：

```python
class RestartFlow(Flow):
    @start()
    def begin(self):
        return "begin"

    @router(begin)
    def route(self):
        return "branch_event"

    @start("branch_event")   # 由 router 事件重启的 start 分支
    def branch(self):
        ...

    @listen(branch)
    def done(self):
        ...
```

执行顺序：`begin → route → branch → done`（见 `test_start_runtime_uses_flow_definition_without_legacy_start_metadata`）。

#### 11.3.7 用户 Flow `@router` vs `AgentExecutor` `@router`

| | **用户 Flow（L0）** | **AgentExecutor（L3）** |
|--|---------------------|-------------------------|
| **谁写** | 你 | 框架 `agents/agent_executor.py` |
| **分支依据** | `self.state`、业务逻辑、外部输入 | `planning_enabled`、`tool_calls`、todo 状态 |
| **出口事件** | `"deep_crew"`、`"pass"` 等自定义字符串 | `"has_todos"`、`"execute_tool"`、`"replan_now"` 等固定名 |
| **典型目的** | 选 Crew、选阶段、人工环 | ReAct / Plan-and-Execute 状态机 |
| **事件可见** | `FlowStarted` 等 | `suppress_flow_events=True` |

```mermaid
flowchart TB
    subgraph L0["L0 用户 Flow"]
        UR["@router pick_pipeline"]
        UR --> LC["@listen quick_crew"]
        UR --> LD["@listen deep_crew"]
        LC --> CK1[Crew.kickoff A]
        LD --> CK2[Crew.kickoff B]
    end

    subgraph L3["L3 AgentExecutor Flow"]
        AR["@router generate_plan"]
        AR --> HT[has_todos / ReAct routers]
        HT --> LOOP[LLM ↔ tools]
    end

    CK1 --> L3
    CK2 --> L3
```

#### 11.3.8 与人工反馈、`@persist` 的衔接

- **`human_feedback`**（`flow/dsl/_human_feedback.py`）：router 可 pause；`Flow.from_pending()` + `resume_with_feedback()` 恢复后 **从 pending router outcome** 继续。
- **`@persist`**：分支间 `self.state` 可落盘；与 checkpoint（§6.3）是不同机制，勿与 `from_checkpoint` 混用（`kickoff` 会 `ValueError`）。

#### 11.3.9 设计建议与坑

| 建议 | 原因 |
|------|------|
| Router 方法 **只做分支判断**，少写长 I/O | 重活放 `@listen`，内嵌 `Crew.kickoff()` |
| 返回 **稳定字符串常量**，用 `Literal` 注解 | 与 `emit`、可视化、listener 标签一致 |
| 循环加 **计数器 / max_method_calls** | runtime 默认防无限递归（`max_method_calls`） |
| 勿让 `@listen` 标签与方法同名 | 易触发递归错误（runtime 有检测） |
| 深业务用 **Flow.state**；跨 run 用 **Memory** | §0.10 |

**源码阅读顺序**：

```text
flow/dsl/_router.py          @router 装饰器、emit、Literal 解析
flow/dsl/_listen.py / _start.py
flow/runtime/__init__.py       _execute_listeners、_find_triggered_methods
tests/test_flow.py             test_flow_with_router、test_or_listener_re_arms_across_router_loop
```

---

## 12. Lite Agent（独立 `agent.kickoff()`）

> **先分清两个东西（核查 2026-12-03）**：
>
> - **`LiteAgent` 类已弃用**：`@deprecated("LiteAgent is deprecated and will be removed in v2.0.0.", category=FutureWarning)`（`lite_agent.py:189-191`）。新代码不要再 import 它。
> - **本节讲的 `Agent.kickoff()` 恰是官方给出的替代**——弃用提示原文即 "Use `Agent().kickoff(messages)` instead, which provides the same functionality with additional features like memory and knowledge support"（`lite_agent.py:197-199`）。它返回 `LiteAgentOutput`（`agent/core.py:1952` 签名 `-> LiteAgentOutput | Coroutine[Any, Any, LiteAgentOutput]`），所以「输出类名里还带 Lite」不等于该入口已过时。

不创建 `Crew` 即可运行单 Agent：

```python
from crewai import Agent

agent = Agent(
    role="Analyst",
    goal="Answer questions accurately",
    backstory="You are concise.",
    verbose=True,
)

result = agent.kickoff("Summarize the benefits of multi-agent systems.")
print(result.raw)  # LiteAgentOutput
```

特性：`guardrail` / `guardrail_max_retries`、`memory`、`tools`、`mcps`、`skills`、`stream`、`checkpoint`、`files` 多模态输入。内部仍走 `AgentExecutor` Flow。

---

## 13. 最佳实践

### Agent 设计

- 单一职责：每个 Agent 一个清晰 role
- `max_iter` 设合理上限（默认 25）
- 需要结构化输出时用 `Task.output_pydantic` / `response_model`

### 工具与 MCP

- 本地工具用 `@tool`；外部服务用 `mcps=[MCPServerStdio(...)]`
- 危险工具用 `@on(PRE_TOOL_CALL)` + `HookAborted` 阻断
- 工具结果缓存需显式 `Agent(cache=True)`（默认不缓存）

### 成本与性能

- `respect_context_window=True` 自动摘要超长上下文
- `max_rpm` 控制 API 频率
- 独立任务用 `process` 并行 / `for_each` 批处理
- `stream=True` 改善首 token 体验，不减少总 token

### 可靠性

- Task/Agent 级 `guardrail` 校验输出
- `checkpoint=CheckpointConfig(on_events=["task_completed"])` 支持恢复
- `verbose=True` + 事件监听器便于调试

---

## 14. 与其他框架对比

### 14.1 编排与产品形态

| 特性 | CrewAI | LangGraph | AutoGen | Hermes Agent |
|------|--------|-----------|---------|--------------|
| 设计理念 | 多 Agent 角色协作 | 状态图编排 | 对话式多 Agent | 自进化单 Agent + 工具 |
| Agent 定义 | role/goal/backstory | State + nodes | Assistant | 系统 prompt + skills |
| 工具 | `@tool` + MCP + Platform | 函数工具 | 函数/代码执行 | 丰富内置 + MCP |
| 记忆 | 向量 + 实体 + scope | checkpoint memory | 对话历史 | 多层 memory 系统 |
| Skills | SKILL.md 注入 prompt | 无原生 | 无原生 | SKILL.md + 工具化 |
| 编排 | Crew process + Flow | Graph edges | GroupChat | Gateway + subagents |
| 观测 | Event bus + OTel | LangSmith | 自定义 | OpenInspector 等 |

### 14.2 Native Tool Calling 消息与工具链（2026 基线）

> 统一假设：**模型已支持 Native Tool Calling**。详见 §5.0.8。

| 维度 | CrewAI | Hermes | deepagents | OpenAI Agents SDK |
|------|--------|--------|------------|-------------------|
| 消息规范 | OpenAI `tool_calls` + `tool` | 同左 | LangChain `AIMessage` + `ToolMessage` | Responses / Chat tool items |
| Schema 来源 | 运行时合并 agent tools + MCP | Gateway 注册表 | middleware 链注入 | Agent `tools=` |
| 并行调用 | ✅ | ✅ | ✅ | ✅ |
| 配对修复 | 靠完整 history | 压缩后 sanitize | PatchToolCallsMiddleware | SDK |
| Thinking 回传 / 计费 | 流式事件；回传依适配器（§5.0.8） | `reasoning_content` 回传；生成=输出、history=输入 | kwargs + 压缩摘要 | SDK 内建 reasoning |
| 非 Native 遗留 | ReAct 文本 fallback | — | — | — |

**结论**：在 Native 基线下，CrewAI 与 Hermes/LangGraph **消息形态一致**；差异在 **编排层**（Crew/Task/Flow vs Gateway/LangGraph）和 **是否保留 ReAct fallback**，而非「CrewAI 把 tool 结果塞进一条 assistant 消息」——那仅发生在 legacy 路径。

**适合 CrewAI**：角色分工明确的多步骤任务、快速搭建 research→write→review 流水线、需要 MCP/Skills/Guardrail 的一体化 Python SDK。

**局限**：重度自定义状态机不如 LangGraph 灵活；务必确认走 Native 路径，避免 silent downgrade 到 ReAct。

---

## 15. 源码索引

> **包级地图见 §0.2**；下表为高频文件速查。

| 模块 | 路径 | 说明 |
|------|------|------|
| **Crew 编排** | `crew.py` | `kickoff`、`_execute_tasks`、Process |
| **Kickoff 准备** | `crews/utils.py` | `prepare_kickoff`、`prepare_task_execution` |
| **Agent** | `agent/core.py` | `Agent`、`execute_task`、`kickoff` |
| **AgentExecutor** | `agents/agent_executor.py` | 默认执行器 Flow 图 |
| ~~Legacy Executor~~ | ~~`agents/crew_agent_executor.py`~~ **已删除**（`c661df981` #8192，首个 tag 1.15.29） | 旧 while 循环 ReAct，无对应物 |
| **Task** | `task.py` | `execute_sync` / `execute_async` |
| **Process** | `process.py` | `sequential` / `hierarchical` |
| **用户 Flow** | `flow/flow.py`、`flow/runtime/` | DSL + 引擎 |
| **Flow `@router`** | `flow/dsl/_router.py`、`runtime/_execute_listeners` | 分支与链式路由 |
| **Crew 预规划** | `utilities/planning_handler.py` | `CrewPlanner` |
| **Agent 规划** | `utilities/reasoning_handler.py` | `AgentReasoning` |
| **Prompt** | `utilities/prompts.py` | role/tools/task 组装 |
| **MCP** | `mcp/tool_resolver.py` | MCP → BaseTool |
| **Skills** | `skills/loader.py` | SKILL.md → prompt |
| **Hooks** | `hooks/dispatch.py` | 拦截点 |
| **Checkpoint** | `state/checkpoint_config.py` | 恢复 / fork |
| **Events** | `events/event_bus.py` | `crewai_event_bus` |
| **项目模板** | `project/crew_base.py` | `@CrewBase` |

---

## 总结

**读架构先记 §0**：

1. **五元栈**：用户 Flow（L0）→ Crew + **Process** + **Task**（L1）→ Agent（L2）→ AgentExecutor 内 Flow（L3）。
2. **两种 Flow**：你写的 `@listen` 业务图 vs 框架固定的 ReAct/plan 图——共用 `flow/runtime`，用途不同。
3. **能力落点**：Memory/Skill/Planning/委托 见 **§0.9–§0.14**；**`@router` 分支** 见 **§11.3**。
4. **主子协作**：`Process.hierarchical` + `Delegate work to coworker`，不是独立子进程 graph。

可运行对照：[`examples/crewai-hermes-demo`](../../examples/crewai-hermes-demo/)（Hermes LLM 配置 + phase1 sequential + phase2 hierarchical）。

细节：Prompt（§4）→ Native tool loop（§5.0）→ MCP/Hooks/Checkpoint（§6）→ Memory/Skill 深潜（§7–§8）→ Crew kickoff（§10）→ 用户 Flow（§11）。横向对比见本仓库「框架对比」：[_archive/05-plan-mode.md](../框架对比/framework-comparison/_archive/05-plan-mode.md)、[04-multi-agent.md](../框架对比/framework-comparison/04-multi-agent.md)。

