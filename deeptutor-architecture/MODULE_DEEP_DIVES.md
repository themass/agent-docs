# DeepTutor 模块深潜图解（血肉版）

> **已并入** [all.md 第十篇](./all.md#第十篇模块深潜图解血肉) 为权威正文；本文件保留便于单独阅读/ diff。  
> **真源**：`DeepTutor/deeptutor/` · [ENTITY_AND_SEQUENCES.md](./ENTITY_AND_SEQUENCES.md)
> **源码基线**：DeepTutor `1284116f9`（v1.7.4-1，核查 2026-12-03）  

---

## 1. Mastery Path — 掌握度路径

### 1.1 框架：产品闭环在运行时中的位置

```mermaid
graph TB
    subgraph UI["表现层"]
        MP_UI["Mastery 路径 UI"]
        QUIZ_UI["测验卡片"]
    end
    subgraph Cap["能力层（manifest mastery.json）"]
        MPC["MasteryPathCapability<br/>capabilities/mastery/capability.py:56"]
        MLC["MasteryLoopCapability<br/>loop.py:43（owned_tools = 20 个 mastery_* + read_source）"]
        AL["AgentLoop（复用 chat loop）"]
    end
    subgraph Tools["工具层"]
        MQ["mastery_quiz"]
        MG["mastery_grade"]
        MS["mastery_status / mastery_switch"]
    end
    subgraph Domain["领域层"]
        POL["learning/policy.py<br/>纯决策：is_mastered / next_objective"]
        SCH["learning/scheduler.py<br/>按知识类型的间隔天序（不是 SM-2）"]
        LV["models.py: mastery_levels dict[str,float]"]
        QB["题库（服务端）"]
    end
    MLC --> AL
    subgraph Store["存储"]
        PREF["sessions.preferences.mastery_path_id"]
        LEARN["learning 状态文件"]
        MEM["Memory L1 证据"]
    end

    MP_UI --> MPC
    MPC -->|"MasteryLoopPipeline<br/>pipeline.py:64"| AL
    AL --> MQ & MG & MS
    MG --> QB
    MG --> POL
    POL --> LEARN
    MS --> PREF
    MG --> MEM
    QUIZ_UI --> MG
```

**解读**：Mastery 不是「聊天里顺便出题」。`mastery_path` 是一条 **带硬 gate 的长期练习闭环**：Agent 在对话中调用 `mastery_*` 工具，但 **判分与标准答案永远在服务端**（`mastery_grade` → 题库/rubric），LLM 看不到答案，从架构上防泄题、防 prompt 改分。

### 1.2 时序：一次测验节点

```mermaid
sequenceDiagram
    participant U as 学习者
    participant AL as AgentLoop
    participant MQ as mastery_quiz
    participant SRV as 题库服务
    participant MG as mastery_grade
    participant POL as learning/policy

    U->>AL: 继续路径对话
    AL->>MQ: 请求当前节点题目
    MQ->>SRV: 按 topic/type 取题（无答案字段）
    SRV-->>MQ: 题干 + question_id
    MQ-->>AL: ToolResult（仅题干）
    AL-->>U: 展示题目（StreamEvent CONTENT）

    U->>AL: 提交作答
    AL->>MG: grade(question_id, user_answer)
    MG->>SRV: 服务端比对 / rubric
    SRV-->>MG: score + feedback（摘要）
    MG->>POL: 更新掌握度 + due 日期
    MG-->>AL: 通过/未通过 + 下一节点 hint
    AL-->>U: 辅导反馈（不含标准答案全文）
```

### 1.3 状态机：Topic Gate

```mermaid
stateDiagram-v2
    [*] --> Intro: 进入路径节点
    Intro --> Quiz: mastery_quiz
    Quiz --> Grading: 用户作答
    Grading --> Passed: mastery_grade 通过
    Grading --> Retry: 未通过且允许重试
    Retry --> Quiz: 间隔后复习（SM-2 due）
    Passed --> NextNode: gate 满足
    NextNode --> Intro: 下一 topic
    NextNode --> [*]: 路径完成
```

**解读**：`learning/policy.py` 负责 **间隔复习**（SM-2 风格 due）；`mastery_levels` 量化掌握度。Session `preferences.mastery_path_id` 在 TurnRuntime 显式 payload 时持久化，保证刷新页面后路径不断档。

---

## 2. deep_question（Quiz）与 quiz_judge

### 2.1 框架：出题 vs 掌握度

| 维度 | `deep_question` | `mastery_path` |
|------|-----------------|----------------|
| 目标 | 快速生成测验卷 | 长期路径 + gate |
| capability 类 | `agents/question/capability.py`（manifest `questions.json`；**不在 `capabilities/`**） | `capabilities/mastery/capability.py:56` |
| 引擎 | `QuestionPipeline`（`agents/question/pipeline.py:370`）里的 **`run_agentic_loop` + `LabelProtocol`**，四个协议：`_PROTOCOL_EXPLORE/PLAN/QUIZ/REPAIR`（`:111-138`） | AgentLoop（chat loop）+ mastery 工具 |
| 实际 stream stage | `exploring` → `planning` → `quizzing`（`:96-98`）；manifest 声明的 `stages: ["ideation","generation"]` 是**给前端/CLI 的标签**，与 stream 里的名字不同 | `responding` |
| 答案 | 写入题库，**不进 prompt** | 同上 |
| API | `quiz_judge` 服务端判分 | `mastery_grade` |

> 旧版写「引擎 = BaseAgent：ideation → generation」：**没有两个 BaseAgent**。管线是 one-shot orchestrator（docstring：「instantiate per turn, call `run()` once」），内部三段各自跑一个 label loop；只有 `FollowupAgent`（`agents/question/agents/followup_agent.py:15`）是 `BaseAgent` 子类。

### 2.2 流程：出题管线

```mermaid
flowchart LR
    IN["用户：出 5 道选择题"] --> EX["stage exploring<br/>_PROTOCOL_EXPLORE（rag/web_search/exec）"]
    EX --> PL["stage planning<br/>_PROTOCOL_PLAN（无 tool，产 QuizPlan）"]
    PL --> QZ["stage quizzing<br/>每题 _PROTOCOL_QUIZ + 失败时 _PROTOCOL_REPAIR"]
    QZ --> BANK["question_bank 工具<br/>写入服务端题库"]
    BANK --> OUT["emit_capability_result<br/>试卷摘要（无答案）"]
    OUT --> UI["Quiz UI / 导出"]
```

迭代预算：`DEFAULT_MAX_EXPLORE_ITERATIONS = 8`、`max_quiz_iterations_per_question`（`pipeline.py:370-382`）。

### 2.3 时序：判分（与 Mastery 共用防泄题原则）

```mermaid
sequenceDiagram
    participant UI as Web Quiz
    participant API as quiz_judge router
    participant BANK as 题库
    participant LLM as LLM（可选解析）

    UI->>API: POST 作答 + question_id
    API->>BANK: 取标准答案/rubric（LLM 不可见）
    API->>API: 规则判分 / LLM 仅评开放性题
    API-->>UI: score + 解释（脱敏）
    Note over API,BANK: 答案永不进入 Chat prompt
```

**解读**：`deep_question` 的 mimic source 可在 ideation 阶段读取样题 **风格**，但生成题后答案立即落库隔离。教师场景可单独用 Quiz API 做班级测验，与 Chat Turn 解耦。

---

## 3. deep_research — 四阶段调研

### 3.1 框架图

```mermaid
flowchart TB
    IN["用户主题"] --> R1["rephrasing<br/>BaseAgent 澄清表述"]
    R1 --> R2["decomposing<br/>主题 → block 队列"]
    R2 --> R3["researching<br/>每 block: run_agentic_loop"]
    R3 --> R4["reporting<br/>每 section: run_agentic_loop"]
    R4 --> OUT["长报告 Markdown + citations"]
    R3 --> CIT["CitationManager"]
    R4 --> CIT
    OUT --> MEM["可选写 Memory L2"]
```

### 3.2 时序：单个 research block（标签协议）

```mermaid
sequenceDiagram
    participant LP as run_agentic_loop
    participant LLM as LLM
    participant HOST as LoopHost
    participant WS as web_search/rag
    participant BUS as StreamBus

    LP->>LLM: messages + LabelProtocol 说明
    LLM-->>LP: SEARCH: 查询词
    LP->>WS: tool（若 tool_label）
    WS-->>LP: 检索结果
    LP->>BUS: PROGRESS / CONTENT
    LLM-->>LP: APPEND: 新 subtopic
    LP->>HOST: on_intermediate(APPEND)
    HOST->>HOST: 扩展 block 队列
    LLM-->>LP: DONE
    LP->>LP: 合并 block 笔记
```

**解读**：research **不用 AgentLoop**，而用 `LabelProtocol`（首行标签 `SEARCH`/`APPEND`/`DONE`/`WRITE`…）。`APPEND` 是核心扩展点：模型可动态增加子课题，无需预先固定 DAG。`UsageTracker` 在 capability 末写入 `cost_summary`。

---

## 4. deep_solve — 三 Agent 管线

> **标题里的「三 Agent」是旧结构**（PlannerAgent / SolverAgent / WriterAgent）。现行源码里**这三个类不存在**：`capabilities/solve/` 只有 `capability.py`、`loop.py`、`session.py`、`tools.py`、`prompts/`。deep_solve 跑的就是 **chat 的同一条 AgentLoop**，solve 是一条挂在 loop 上的 **spine（loop capability）**。

### 4.1 时序（Capability 级，非 chat 内 solve_* 工具）

```mermaid
sequenceDiagram
    participant CAP as DeepSolveCapability<br/>capabilities/solve/capability.py:62
    participant P as AgenticChatPipeline<br/>（chat 的 loop，非独立管线）
    participant SL as SolveLoopCapability<br/>capabilities/solve/loop.py:22
    participant SS as SolveSession<br/>capabilities/solve/session.py
    participant TD as dispatch_tool_calls
    participant BUS as StreamBus

    CAP->>CAP: metadata["solve_mode"]=True<br/>metadata["solve_session_id"] / ["solve_max_replans"]（:66-78）
    CAP->>P: AgenticChatPipeline(language, max_rounds, temperature, max_tokens)<br/>（get_solve_params() 直接驱动 loop 预算 :79-86）
    P->>BUS: system 里的 solve playbook block（capabilities/solve/prompts/{en,zh}/system.md）
    loop AgentLoop rounds（预算 = solve 设置）
        P->>TD: solve_* 工具（SOLVE_TOOL_NAMES tools.py:27）
        TD->>SS: 读/写 solve session 状态（gate: max_replans）
        SL->>SL: owned_tools 加在 chat 全集之上
    end
    P->>BUS: emit_capability_result
```

**解读**：三条 stage（planning / reasoning / writing）不再是三段各自调 LLM 的 BaseAgent，而是**同一个 loop 里的工具与会话状态**：模型自己决定何时 `solve_plan`、何时验算、何时收尾；`max_replans` 由 `SolveSession` 把关而不是由 stage 计数。`deeptutor run deep_solve` 与 chat 里选 deep_solve 走的是同一条路（CLI 只是不经过 TurnRuntimeManager）。

> 这条变化对文档的影响面很大：旧版在 PART1 §5.3、PART2 §4.5、本节都写「三 Agent / 双路径」。实际只有一条路径。deep_solve 的 capability 类在 `capabilities/solve/`（**目录名是 `solve`，不是 `deep_solve`**），manifest 是 `modules/manifests/solve.json`。

---

## 5. math_animator 与 visualize

### 5.1 math_animator 流程

```mermaid
flowchart TD
    A["concept_analysis"] --> B["concept_design"]
    B --> C["code_generation<br/>Manim Python"]
    C --> D{"渲染成功?"}
    D -->|否| E["code_retry"]
    E --> C
    D -->|是| F["summary"]
    F --> G["render_output<br/>视频/预览"]
```

**解读**：依赖 `.[math-animator]` extra；失败在 stage 级重试，避免整 turn 报废。产物进 Workspace `outputs/...`。

### 5.2 visualize 与 manim 路由

```mermaid
flowchart LR
    V["visualize Capability"] --> AN["analyzing: 选 render_type"]
    AN --> GEN["generating"]
    GEN -->|svg/chartjs/mermaid| SUB["submit_visualization"]
    GEN -->|manim| MA["math_animator 子管线"]
    GEN --> REV["reviewing"]
    REV --> UI["内嵌展示"]
```

---

## 6. ask_questions — 澄清式辅导

```mermaid
sequenceDiagram
    participant U as 用户
    participant AL as AgentLoop
    participant AU as ask_user（可选）

    U->>AL: 模糊问题
    AL-->>U: narration: 我先确认…
    AL->>AU: 澄清选择题
    AU-->>U: WAIT_FOR_INPUT
    U->>AL: submit_user_reply
    AL-->>U: finish: 基于澄清的完整回答
```

**解读**：与 `chat` 共享 AgentLoop，但 playbook 强制 **先澄清再答**，降低幻觉；`ask_user` 与 chat 相同暂停语义（同 turn_id 续跑）。

---

## 7. immersive_reading / immersive_watching

> **`immersive_watching` 已并入 `immersive_reading`**（commit `8986c3158`，feat(reading): complete Watching convergence with safe legacy migration #1378）。`capabilities/watching/` 现为**空目录**，manifest 里也没有 watching 分发；标题保留只为让老读者对上号。视频形态现在是两条：Reading 内的 timed-media（`reading_viewport` / `timed_media_id`）与独立 capability `video_lesson`（`agents/video_lesson/`，manifest `video-lesson.json`）。

### 7.1 Reading 框架

```mermaid
graph LR
    subgraph Mat["reading/ 材料层"]
        ING["摄取 PDF/EPUB"]
        TABS["多 tab 材料"]
    end
    subgraph Cap["immersive_reading（manifest reading.json）"]
        CC["ImmersiveReadingCapability<br/>capabilities/reading/mode.py:41"]
        RL["ReadingCapability（loop capability）<br/>capabilities/reading/capability.py:112"]
        AL["AgentLoop（chat 的 loop）"]
        RT["reading_list_tabs / reading_switch_tab<br/>material_outline / search_material<br/>read_material / view_figure<br/>reader_goto / reader_annotate"]
    end
    subgraph Ground["Grounding"]
        PAGE["页码/段落锚点"]
        RS["search_material / read_material"]
    end
    CC --> RL --> AL
    ING --> TABS
    TABS --> RT
    AL --> RT
    RT --> PAGE
    RT --> RS
    PAGE --> AL
```

### 7.2 Video 时序

现行两条路，都不再叫 `immersive_watching`：

```mermaid
sequenceDiagram
    participant U as 用户
    participant RD as reading（timed media）<br/>reading/ + video_learning/
    participant CAP as immersive_reading<br/>workspace_mode=reading
    participant AL as AgentLoop

    U->>RD: 粘贴视频 URL → reading material
    RD->>RD: 字幕/时间轴解析，material 带 timed track
    U->>CAP: 「解释 03:42 处公式」（payload 带 reading_viewport.time_seconds）
    CAP->>AL: viewport 作为 grounding 进上下文
    AL-->>U: 回答含可跳转时间点（reader_goto）
```

```mermaid
sequenceDiagram
    participant U as 用户/教师
    participant VC as video_lesson Capability<br/>agents/video_lesson/capability.py
    participant VP as video_lesson pipeline + prompts
    participant BUS as StreamBus

    U->>VC: 生成一节视频课（capability=video_lesson）
    VC->>VP: 脚本 + 代码生成（call_kind video_lesson_code）
    VP->>BUS: 分阶段事件 → emit_capability_result（capability.py:218）
```

> legacy 兼容：payload/preferences 里残留的 `immersive_watching` 会在 `start_turn` 被 `WatchingToReadingMigration`（`video_learning/reading_migration.py`）迁移成 reading（`services/session/turns/request_preparer.py:303-348`）；没有可迁移的 `timed_media_id` 时直接报「The legacy Watching video is unavailable.」。

---

## 8. Book 活书编译

### 8.1 框架

```mermaid
graph TB
    subgraph Input["输入"]
        KB["知识库"]
        DOC["原始材料"]
    end
    subgraph BookEng["book/ 引擎"]
        SPINE["Spine 目录树"]
        BLK["Block 内容块"]
        W["后台 Worker"]
        AG["book/agents 章节 Agent"]
    end
    subgraph Out["输出"]
        LIVE["活书 HTML/导出"]
        DRIFT["drift 标记"]
    end
    DOC --> W
    KB --> W
    W --> AG
    AG --> BLK
    BLK --> SPINE
    SPINE --> LIVE
    KB -->|源更新| DRIFT
    DRIFT --> W
```

### 8.2 时序：块级重编译

```mermaid
sequenceDiagram
    participant API as book router
    participant W as Book Worker
    participant AG as Chapter Agents
    participant KB as Knowledge

    API->>W: enqueue compile(job)
    W->>KB: 拉取材料 delta
    W->>AG: 并行生成受影响 Block
    AG-->>W: Block markdown
    W->>W: 汇编 Spine
    W-->>API: job completed
    Note over API: 独立于 TurnRuntime；长跑 batch
```

**解读**：Book **不走** `start_turn` 主路径；避免长编译阻塞 WS。与 `co_writer` 产出可互相引用。

---

## 9. co_writer — 段落协作链

```mermaid
sequenceDiagram
    participant U as 作者
    participant API as co_writer API
    participant D as Draft Agent
    participant R as Review Agent
    participant V as Revise Agent

    U->>API: 段落 + 修改意图
    API->>D: Draft
    D-->>API: v1 快照
    API->>R: Review(v1)
    R-->>API: 评审意见
    alt human-in-the-loop
        U->>API: approve / 修改意见
    end
    API->>V: Revise
    V-->>API: v2 快照 → Workspace
```

---

## 10. course_study — 机构课程单元

> **未验证 / 已空**：`deeptutor/capabilities/course_study/` 在 HEAD 是**空目录**（无任何 `.py`），`modules/manifests/*.json` 里也**没有** course_study 分发，`grep course_study` 在源码中除该空目录外无命中。因此下面这张图描述的是**旧草案结构，不是现行实现**。

```mermaid
flowchart TB
    SYL["syllabus（旧草案）"] -.-> CS["course_study Capability（不存在）"]
    CS -.-> T1["course_overview"]
    CS -.-> T2["course_material"]
    CS -.-> T3["course_edit（教师）"]
    CS -.-> T4["course_handoff → mastery_path"]
    T4 -.-> MP["mastery_path_id 写入 preferences"]
```

**现行的等价能力**由三块拼出：① 会话绑定内容 workspace（`preferences.workspace_id`，`request_preparer.py:246-301`）——「这门课的 materials」就是 workspace；② `mastery_path_id` + `mastery_session_mode`（`outline`/`study`/`review`）做课程结构与练习闭环，显式 payload 时写入 preferences（`request_preparer.py:779-786`）；③ `capabilities/handoff/`（`HandoffCapability`，orchestrator 在 `context.runtime.answer_by` 非空时直接接管，`runtime/orchestrator.py:92-99`）做「换一个回答者」的交接。

---

## 11. LLM 与模型层

### 11.1 Provider 框架

```mermaid
graph TB
    subgraph Callers["调用方"]
        AL["AgentLoop"]
        BA["BaseAgent"]
        CB["ContextSummaryAgent"]
    end
    subgraph LLM["services/llm/"]
        FAC["factory / provider_factory"]
        CLOUD["cloud_provider"]
        LOCAL["local_provider"]
        MM["multimodal"]
        TC["traffic_control"]
        EM["error_mapping"]
    end
    subgraph Config["配置"]
        CAT["model_catalog.json"]
        KEY["keypool"]
        SEL["model_selection"]
    end
    subgraph Gate["multi_user"]
        ALLOW["apply_allowed_llm_selection"]
        MERGE["merge_personal_llm_profiles"]
    end

    AL & BA & CB --> FAC
    FAC --> CLOUD & LOCAL
    CLOUD --> MM
    CAT --> SEL
    KEY --> CLOUD
    Gate --> ALLOW --> MERGE
    MERGE --> FAC
```

### 11.2 时序：流式一轮

```mermaid
sequenceDiagram
    participant AL as AgentLoop
    participant CLI as llm client
    participant PR as Provider
    participant UT as UsageTracker
    participant BUS as StreamBus

    AL->>CLI: stream(messages, tools)
    CLI->>PR: HTTP/SSE
    loop chunks
        PR-->>CLI: delta
        CLI-->>AL: content / tool_call delta
        AL->>BUS: StreamEvent CONTENT
        AL->>UT: record_streamed_usage
    end
    AL->>AL: call_role = narration | finish
```

**解读**：`request_compat` 处理 DSML 等变体；`context_window` 供 ContextBuilder 算 budget；**截断不在 Provider 层**，在 ContextBuilder + AgentLoop `_guard_context_window`。

---

## 12. RAG — 摄取与检索

### 12.1 摄取流程

```mermaid
flowchart TD
    UP["上传/同步"] --> Q["摄取队列"]
    Q --> PAR["services/parsing<br/>PDF/Office/…"]
    PAR --> CHK["分块 + 元数据"]
    CHK --> EMB["services/embedding"]
    EMB --> PIPE{"pipeline 路由"}
    PIPE --> LI["llamaindex"]
    PIPE --> LR["lightrag"]
    PIPE --> GR["graphrag"]
    PIPE --> PI["pageindex"]
    PIPE --> WK["weknora"]
    LI & LR & GR & PI & WK --> MAN["manifest 版本"]
```

### 12.2 检索时序（Turn 内）

```mermaid
sequenceDiagram
    participant AL as AgentLoop
    participant DT as dispatch_tool_calls
    participant RAG as rag tool
    participant PIPE as pipelines/*
    participant BUS as StreamBus

    AL->>DT: tool_call rag(query)
    DT->>RAG: execute(event_sink)
    RAG->>PIPE: retrieve(kb_names, query)
    loop progress
        RAG->>BUS: PROGRESS（Retrieve 子轨迹）
    end
    PIPE-->>RAG: chunks
    RAG-->>DT: ToolResult + sources
    DT-->>AL: messages += tool result
    AL->>BUS: SOURCES（引用卡片）
```

**解读**：`ToolMountFlags.has_kb=False` 时 **rag 不出现在 schema**，避免无 KB 时的必败调用。`read_source` 用于精读单文件页码，与批量 `rag` 互补。

---

## 13. 附件与多模态

```mermaid
sequenceDiagram
    participant UI as Web/CLI
    participant TRM as TurnRuntimeManager
    participant ATT as AttachmentStore
    participant CB as ContextBuilder
    participant ASM as LoopPromptAssembler
    participant LLM as multimodal client

    UI->>TRM: start_turn + files[]
    TRM->>ATT: 存字节 + OCR/抽取
    TRM->>CB: build()
    CB->>ASM: sources block + attachments
    ASM->>LLM: messages 含 image_url / text
    LLM-->>TRM: 回答
    Note over TRM: generated_attachments 回写 message
```

**解读**：`imagegen`/`videogen` 走 `services/imagegen`、`videogen` + `generation_http`；与 **用户上传附件** 路径不同，但产物都可通过 `sources` 附着到 assistant 消息。

---

## 14. Persona 与 Prompt 组装

```mermaid
flowchart TD
    PERS["services/persona"] --> CTX["persona_context"]
    MEM["Memory L2/L3"] --> CTX
    SK["skills_manifest"] --> ASM["LoopPromptAssembler<br/>agents/loop/prompt_blocks.py:43<br/>（ChatPromptAssembler 只是别名 :331）"]
    KB["kb_note / workspace instructions"] --> ASM
    CAP["capability playbook PromptBlock"] --> ASM
    LJ["learning_journal_context"] --> ASM
    CTX --> ASM
    ASM --> BLOCKS["foundation: general → runtime_context → runtime_policy → loop<br/>→ tool_call_policy → capability blocks<br/>→ workspace_instructions / sidebar / learner_profile / persona_style / partner_turn_policy<br/>→ memory → learning_journal → tools<br/>→ skills / sources / extended_tools / notebooks / workspace"]
    BLOCKS --> SPLIT["split_for_replay() :99<br/>stable 块留 system，RUNTIME_BLOCK_NAMES 变快照原位重放"]
    SPLIT --> SYS["单一 system string + 输出语言 directive"]
    SYS --> AL["AgentLoop messages[0]"]
```

**解读**：Persona 是 **角色层**（怎么说话）；Memory 是 **事实层**（用户是谁、学过什么）。Partner 使用独立 persona + `partner_*` memory 工具，不与 Web default 混 surface；partner 身份还会把 `general` 块整个换成 `general_partner`（`_general_block()`，`prompt_blocks.py:207`）。

`ChatPromptAssembler` 这个名字在源码里仍然存在，但只是 `LoopPromptAssembler` 的别名（`agents/loop/prompt_blocks.py:331`）；块顺序的权威来源是 `blocks()`（`:119`），不是任何文档。

---

## 15. 多用户与权限

```mermaid
sequenceDiagram
    participant REQ as HTTP/WS 请求
    participant MW as middleware
    participant TRM as TurnRuntimeManager
    participant MA as model_access
    participant TA as tool_access

    REQ->>MW: JWT / session
    MW->>MW: set_current_user()
    REQ->>TRM: start_turn(payload)
    TRM->>MA: apply_allowed_llm_selection
    alt 未授权模型
        MA-->>REQ: RuntimeError
    end
    TRM->>TA: allowed_optional_tools ∩ payload.tools
    TRM->>TRM: PathService → per-user data/user/
    TRM->>TRM: _run_turn
```

**解读**：**唯一 enforcement 点** 在 `start_turn`；Capability 内部不再二次鉴权模型。Memory 根、`sessions.db` 路径经 `PathService` 隔离。

---

## 16. Skills 与 MCP

### 16.1 Skills 三阶段时序

```mermaid
sequenceDiagram
    participant TRM as TurnRuntime
    participant ASM as PromptAssembler
    participant LLM as LLM
    participant RS as read_skill
    participant LT as load_tools

    TRM->>ASM: skills_manifest（每 skill 一行）
    ASM->>LLM: system 含 manifest
    LLM->>RS: read_skill("exam-coach")
    RS-->>LLM: SKILL.md 全文
    LLM->>LT: load_tools(["mcp:filesystem"])
    LT-->>LLM: deferred 工具 schema 展开
    LLM->>LLM: 后续轮可使用 MCP 工具
```

### 16.2 MCP 框架

```mermaid
graph LR
    MCPM["MCPManager"] <-->|stdio/HTTP| EXT["外部 MCP Server"]
    MCPM --> ADP["McpToolAdapter"]
    ADP --> TR["ToolRegistry<br/>deferred=True"]
    TR --> LT["load_tools"]
    LT --> AL["AgentLoop"]
```

---

## 17. Partners IM 全栈

```mermaid
sequenceDiagram
    participant TG as Telegram/飞书/…
    participant CH as partners/channels
    participant BOT as PartnerRunner
    participant TRM as TurnRuntimeManager
    participant ORCH as ChatOrchestrator
    participant AD as Channel Adapter
    participant MEM as Memory surface partner:id

    TG->>CH: inbound text
    CH->>BOT: normalize
    BOT->>TRM: start_turn(surface=partner)
    TRM->>MEM: 读 L2/L3
    TRM->>ORCH: handle
    loop StreamEvent
        ORCH->>AD: format chunk
        AD->>TG: 回复消息
    end
    TRM->>MEM: 异步 consolidator
```

**解读**：`partner_read` / `partner_memorize` 替换默认 `read_memory`/`write_memory`；`ask_user` = 「回复本条消息继续」。

---

## 18. Web 前端数据流

```mermaid
graph TB
    subgraph Pages["Next.js pages"]
        CHAT["Chat / Solve / …"]
        MAST["Mastery"]
        READ["Reader / Player"]
        SET["Settings"]
    end
    subgraph Client["浏览器"]
        WS_C["WebSocket client"]
        REST_C["fetch REST"]
    end
    subgraph Server["FastAPI"]
        UWS["unified_ws"]
        RT["routers/*"]
        TRM["TurnRuntimeManager"]
    end

    CHAT --> WS_C
    MAST --> REST_C
    READ --> REST_C
    SET --> REST_C
    WS_C <--> UWS --> TRM
    REST_C --> RT
```

### WS 状态机（客户端）

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Starting: start_turn
    Starting --> Streaming: SESSION + subscribe
    Streaming --> Streaming: CONTENT/STAGE/TOOL
    Streaming --> Waiting: WAIT_FOR_INPUT
    Waiting --> Streaming: submit_user_reply
    Streaming --> Done: DONE
    Done --> Idle
    Streaming --> Idle: cancel_turn
```

**解读**：`CallTracePanel` 消费 `metadata.call_id`；`regenerate` 走 REST/WS 专用消息，TRM 用 `turn_events` + `request_snapshot` 重跑。

---

## 19. CLI 三路对比

```mermaid
flowchart LR
    subgraph A["deeptutor chat"]
        A1["REPL（deeptutor_cli/chat.py）"] --> A0["DeepTutorApp.start_turn<br/>app/service.py:113"]
        A0 --> A2["TurnRuntimeManager（进程内）"]
        A2 --> A3["TurnEngine → Orchestrator"]
    end
    subgraph B["deeptutor run <capability>"]
        B1["单次请求"] --> B0["同一个 DeepTutorApp.start_turn"] --> B3["TurnEngine → Orchestrator"]
    end
    subgraph C["deeptutor serve"]
        C1["FastAPI + unified_ws"] --> C2["TurnRuntimeManager 完整路径<br/>（leases + coordinator + 多用户）"]
    end
```

| 路径 | 入口 | 持久化 turn_events | 多用户 | 适用 |
|------|------|-------------------|--------|------|
| `chat` | `deeptutor_cli/chat.py` → `run_turn_and_render`（`deeptutor_cli/common.py:129`） | 是（同一 SessionStore） | 否（单当前用户 scope） | 本地调试 |
| `run <cap>` | `deeptutor_cli/main.py:105/120` 同一函数 | 是 | 否 | 脚本 / CI；`--format json` 走 NDJSON，`ask_user` 自动空答以免 headless 卡死（`common.py:186-192`） |
| `serve` / `start` | `api/main.py` + `unified_ws` | 完整（leases + coordinator + journal） | 是 | 产品 |

> 三条路都经过 `TurnRuntimeManager`（`app/service.py:113` 起），差别在**外层适配器**：CLI/SDK 不建 WS 订阅、不接 coordinator；CLI 直接跑 capability 时（不经 TurnRuntime 的分支）由 capability 自己持有 mastery path lease（`capabilities/mastery/capability.py` 的 `mastery_path_lease_managed` 分支）。

---

## 20. 后台 Worker

```mermaid
graph TB
    subgraph Triggers["触发"]
        API["REST enqueue"]
        CRON["services/cron"]
        DRIFT["KB/Book drift"]
    end
    subgraph Workers["runtime/ + services/"]
        UP["update_worker"]
        ISO["isolated_worker"]
        BK["book worker"]
        ING["KB ingest worker"]
    end
    subgraph Store["状态"]
        JOB["job 表/文件"]
        OUT["Workspace 产物"]
    end
    Triggers --> Workers
    Workers --> JOB
    Workers --> OUT
```

---

## 21. setup / explore_context / 外部 KB 连接器

### setup 向导

```mermaid
flowchart TD
    U["新用户"] --> INS["inspect_setup"]
    INS --> REQ["request_credential"]
    REQ --> APP["apply_setting"]
    APP --> JOB["run_setup_job<br/>测连通/KB ingest"]
    JOB --> OK["可开始 chat"]
```

### Obsidian / IMA / MarginNote4

```mermaid
graph LR
    MAN["manifest knowledge.json<br/>loops: obsidian / marginnote4 / ima"] --> CAP["capabilities/obsidian | ima | marginnote4<br/>（loop capability，不是 TurnCapability）"]
    CAP --> TOOLS["obsidian_search/read/list/backlinks/links/tags<br/>obsidian_create_note/append/set_property<br/>marginnote_search/read/list/documents/links/tags/cards<br/>ima_list/ima_read …"]
    TOOLS --> EXT["外部库 API / 本地 vault"]
    EXT --> AL["AgentLoop 同一编排"]
```

**解读**：连接器 **不替换** `rag`：它们是挂在 **同一条 chat loop** 上的 loop capability + 专用工具面，按连接类型挂载。三者注册在 `knowledge.json` 的 **`loops`** 段（不是 `capabilities` 段），所以它们不会成为一种可选 mode，只改变本轮的工具面与 prompt 块。

独占性：它们实现 `KnowledgeCapability`，激活时 `compose_enabled_tools(exclusive=True)` —— 本轮只留 `WORKSPACE_BASELINE_TOOLS` + owned + `ask_user`；**例外**是 `has_kb` 为真时 `rag`/`kb_files`/`knowledge_frontier` 共存（服务同时被选中的 LlamaIndex KB，issue #650），以及 capability 自己声明的 `coexisting` 名单（#2612）。

---

## 22. consult_subagent

```mermaid
sequenceDiagram
    participant AL as AgentLoop（DeepTutor）
    participant CS as consult_subagent
    participant H as 外部 Harness
    participant WS as 用户 Workspace

    AL->>CS: 委托任务描述
    CS->>H: CLI 子进程 / API
    H->>WS: 可选写代码产物
    H-->>CS: stdout 摘要
    CS-->>AL: tool_result（不进新 Turn）
    AL-->>AL: 继续 narration/finish
```

---

## 23. Hints / plugins / logging（横切）

```mermaid
flowchart LR
    subgraph Hints["只读 UI 建议"]
        CH["chat_hints"]
        MH["mastery_hints"]
        RH["reading_hints"]
    end
    subgraph Plug["plugins/loader"]
        PL["第三方扩展"]
    end
    subgraph Log["logging/"]
        AD["adapters"]
        ST["stats"]
    end
    REST["suggestions API"] --> Hints
    BOOT["load_builtins"] --> Plug
    TRM --> Log
```

**解读**：Hints **不注入** LLM prompt，减少 token；plugins 在 boot 时扩展 registry；logging stats 可对接运维大盘（非 turn_events）。

---

## 24. ContextBuilder + AgentLoop 双防线（复习）

```mermaid
flowchart TB
    subgraph T0["Turn 开始前"]
        CB["ContextBuilder.build<br/>摘要旧 messages"]
    end
    subgraph T1["Turn 内每轮"]
        AL["AgentLoop"]
        GW["_guard_context_window"]
        CP["_fold_context_checkpoint"]
    end
    MSG["SQLite messages 全量保留"] --> CB
    CB --> AL
    AL --> GW
    GW --> CP
```

---

**返回**：[all.md](./all.md) · [diagrams/](./diagrams/README.md)
