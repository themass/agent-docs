# DeepTutor 完整架构设计文档（第三部分）

> **版本**: 2.0 · **整理**: 2026-09-01  
> **体例参照**: [`docs/codex-architecture/ARCHITECTURE_PART3.md`](../codex-architecture/ARCHITECTURE_PART3.md)
> **源码基线**：DeepTutor `1284116f9`（v1.7.4-1，核查 2026-12-03）  

---

## 目录

- [第1章：Prompt 体系与 i18n](#第1章prompt-体系与-i18n)
- [第2章：Learning / Mastery / Notebook](#第2章learning--mastery--notebook)
- [第3章：Observability、成本与 Trace](#第3章observability成本与-trace)
- [第4章：多用户与权限](#第4章多用户与权限)
- [第5章：设计目标、优缺点与演进](#第5章设计目标优缺点与演进)
- [第6章：三项目选型矩阵](#第6章三项目选型矩阵)

---

## 第1章：Prompt 体系与 i18n

### 1.1 设计原理

| 原理 | 含义 |
|------|------|
| **Prompt 外置** | 能力逻辑在 Python；措辞在 YAML/MD，便于非工程师迭代 |
| **单 system 拼接** | `LoopPromptAssembler.render()` 产出 **一条** system string（`## <block>` + `\n\n---\n\n` 连接，非多条 system 消息） |
| **资产语言 ≠ 输出语言** | `language` 只选 `{en,zh}` prompt 资产；`output_language` 才是要求模型用哪种语言回答，可以是任意语言（`agents/loop/prompt_blocks.py:46-53`） |
| **stable / runtime 分层** | `RUNTIME_BLOCK_NAMES`（`prompt_blocks.py:27`）列出「会变的事实」块；`split_for_replay()`（`:99`）把它们从常驻 system 里拆出来，按历史位置重放，只有渲染值变化时才追加新快照 |
| **块级预算可见** | `context_budget._BLOCK_SEGMENTS`（`agents/loop/context_budget.py:37`）标注各段 token 归属 |

### 1.2 模块架构

```mermaid
flowchart TB
    subgraph YAML["Prompt 资产（每个模块自带）"]
        CAP_P["capabilities/<cap>/prompts/{en,zh}/"]
        AG_P["agents/<agent>/prompts/{en,zh}/"]
        SOLVE_MD["capabilities/solve/prompts/{en,zh}/system.md"]
    end
    subgraph Loader["加载"]
        PM["PromptManager<br/>services/prompt/manager.py:16"]
        LANG["append_language_directive<br/>services/prompt/language.py:110"]
    end
    subgraph Assembler["组装（loop 共用一个装配器）"]
        LPA["LoopPromptAssembler<br/>agents/loop/prompt_blocks.py:43"]
        FOUND["foundation_blocks()<br/>:190（loop 差异化切点）"]
    end
    subgraph Runtime["运行时注入"]
        CTX["UnifiedContext.language"]
        HOST["LoopHost / AgentLoop<br/>user 角色指令"]
    end
    CAP_P --> PM
    AG_P --> PM
    SOLVE_MD --> PM
    PM --> LPA
    CTX --> PM
    FOUND --> LPA
    LPA --> SYS["messages[0] 单一 system string"]
    LANG --> SYS
    HOST --> MSG["messages[] user 指令块"]
```

`ChatPromptAssembler` 这个名字仍在，但只是别名：`ChatPromptAssembler = LoopPromptAssembler`（`agents/loop/prompt_blocks.py:331`）。改 prompt 组装逻辑只需要改 `LoopPromptAssembler` 一处。

### 1.3 目录布局

每个模块把 prompt 放在自己目录里，由 manifest 的 `paths` 决定随哪个分发走：

```
agents/chat/prompts/{en,zh}/agentic_chat.yaml   # chat loop：general / loop / notices / labels
agents/research/prompts/{en,zh}/…              # research 标签协议说明
agents/{question,visualize,math_animator,notebook,video_lesson}/prompts/{en,zh}/
capabilities/{mastery,reading,solve,obsidian,ima,marginnote4,creator,setup,…}/prompts/{en,zh}/
capabilities/prompts/{en,zh}/turn_status.yaml   # 跨能力状态文案
capabilities/prompts/{en,zh}/audio_overview.yaml
capabilities/solve/prompts/{en,zh}/system.md    # solve spine 的 system（md 而非 yaml）
agents/vision_solver/prompts/geogebra.md
```

> `capabilities/{watching,course_study}/` 下没有 prompt 目录 —— 这两个包目录本身是空的，见 PART2 §4.4（**未验证**其是否存在非 prompt 的残留文件用途）。

`PromptManager.load_prompts(module_name, agent_name, language, subdirectory)`（`services/prompt/manager.py:59`）按 module + agent_name 定位 YAML，带进程内缓存（`:54` 单例）；语言回退链 `_fallback_chain()`（`:128`）为「原码 → 基础 locale → **en**」，即没有中文资产的新语言落到英文脚手架，而不是落到中文。候选目录由 `_candidate_prompt_dirs()`（`:141`）给出，因此同一个 agent_name 可以在包内与包外两处查找。

### 1.4 核心类型与文件

| 类型 | 文件 | 作用 |
|------|------|------|
| `PromptManager` | `services/prompt/manager.py:16` | module + agent_name → YAML 树（带缓存与语言回退） |
| `LoopPromptAssembler` | `agents/loop/prompt_blocks.py:43` | `PromptBlock` 排序拼接；`blocks()` `:119`、`render()` `:81` |
| `ChatPromptAssembler` | `agents/loop/prompt_blocks.py:331` | **别名**，不是独立类 |
| `PromptBlock` | `capabilities/protocol.py:31` | `(name, content)`；capability playbook 就是若干块 |
| `RUNTIME_BLOCK_NAMES` | `agents/loop/prompt_blocks.py:27` | 哪些块属于「可重放的事实」 |
| `prompt_text()` | `services/prompt/lookup.py:15` | 按 tuple path 取嵌套 key，带 default |
| `append_language_directive()` | `services/prompt/language.py:110` | 在 system 末尾追加输出语言指令 |
| `build_context_budget` | `agents/loop/context_budget.py:145` | 信息性 token 分段（见 §3.5） |
| `get_response_language` | `services/settings/interface_settings.py:370` | 默认 `language` |

### 1.5 Chat PromptBlocks 组装顺序

`blocks()`（`agents/loop/prompt_blocks.py:119`）的实际顺序 —— 空块在 `render()` 拼接时被丢弃，所以「有没有」本身就是条件：

```mermaid
flowchart LR
    F1["general<br/>（partner 有名字时换 general_partner）"] --> F2["runtime_context<br/>只注入日期"]
    F2 --> F3["runtime_policy"]
    F3 --> F4["loop（loop.system）"]
    F4 --> P["tool_call_policy<br/>格式化自 MAX_PARALLEL_TOOL_CALLS"]
    P --> C["capability blocks<br/>（playbook 靠前，为整轮定调）"]
    C --> W["workspace_instructions<br/>sidebar_tutor_context<br/>learner_profile / persona_style<br/>partner_turn_policy"]
    W --> M["memory → learning_journal"]
    M --> T["tools（+ kb_note）"]
    T --> S["skills → sources<br/>extended_tools → notebooks → workspace"]
    S --> SYS["单一 system string"]
```

三点与旧版描述不同，值得记住：

1. **`foundation_blocks()` 是 loop 的差异化切点**（`:190`）。mastery/solve 这类自带协议的 loop **整体替换**这四个基础块，而不是在 chat 的「你是 DeepTutor」后面追加一段纠正 —— 源码注释把这话说得很直： specialised mode 读起来像「chat 戴帽子」正是因为过去那样做。
2. **易变内容刻意不进 system**。KB seed 走尾部 user message，于是整轮（每一 round）共享同一个 system 前缀，对 provider 的 prompt cache 友好（`blocks()` 末尾注释）。
3. **`split_for_replay()`**（`:99`）把非 `RUNTIME_BLOCK_NAMES` 的块留在 system，并把 `runtime_snapshot_policy` 追加进去；runtime 块渲染成 `[Runtime context: <name>]` 快照，由 ContextBuilder 在历史里原位重放。

**优先级**：capability blocks 位置很高（紧跟 `tool_call_policy`），因此激活时能覆盖整轮基调；独占 capability 还会同时收窄工具面（见 PART2 §4.4 的 `exclusive` 分支）。

### 1.6 AgentLoop 动态指令

Loop 在 runtime 向 `messages` 追加 **user 角色** 指令（`AgentLoop._append_loop_instruction`，`agents/loop/agent_loop.py:355`），避免连续 user 消息：

| 场景 | 指令来源 |
|------|----------|
| Settlement 开始 | `_settle_exhausted_instruction()`（`agent_loop.py:351` 调用）→ YAML `loop.settle_exhausted` |
| Forced finish | `_finish_exhausted_instruction()`（`agent_loop.py:448`）→ YAML `loop.finish_exhausted` |
| Token 截断续写 | `LoopHost.continue_truncated()`（`agents/loop/loop_host.py:220`）→ `loop.continue_truncated` / `loop.continue_truncated_reasoning`（`:267`/`:275`） |
| 空 finish nudge | `loop.finish_empty_nudge`（`loop_host.py:304`） |
| 只输出 reasoning 的 round | `loop.repeat_reasoning_only_nudge` |

同一条 YAML 命名空间（`agents/chat/prompts/en/agentic_chat.yaml` 的 `loop.*`）也喂给 TypeScript 引擎的种子表（`agents/loop/native_seed.py:104`），所以两套引擎不会各说一套话。

### 1.7 i18n 覆盖面

`core/i18n.py` 已删除（基线 `v1.5.9` 有，删于 `02ba56793`，落在 v1.6.3↔v1.6.4 之间）。现行是**三条互不相干的 i18n 通道**：

| 层 | 机制 |
|----|------|
| UI/API 文案 | `services/i18n.py` — `t(key, default, language=…, **kwargs)`（`:391`）、`current_language()`（`:382`）、`_parse_language()`（`:8`） |
| 目录元数据（capability/tool 描述） | `deeptutor/i18n/metadata_i18n.py` — `capability_description_i18n()` `:84`、`tool_description_i18n()` `:91`、`localized_description(values, language)` `:98` |
| 运行时状态文案 | `deeptutor/i18n/status_i18n.py` — `StatusI18n(name, language, module=…)`（`:23`），读 `capabilities/prompts/{en,zh}/turn_status.yaml`；一致性由 `tests/capabilities/test_status_i18n_consistency.py` 守着 |
| Capability 阶段/提示文案 | 各模块 YAML 的 `labels.*`、`notices.*`（如 `agentic_chat.yaml:3`、`:161`） |
| Web 前端 | `web/i18n/{I18nProvider,I18nClientBridge,init,languages}.tsx|ts` + `web/scripts/i18n_parity.mjs` / `i18n_audit.mjs` / `web/eslint/i18n-plugin.mjs` |
| Agent 输出语言 | `UnifiedContext.language` → `output_language` → `append_language_directive()`；prompt 资产只有 `en`/`zh`，其他语言靠 directive 而非换资产 |
| ContextBuilder 摘要 | `language.startswith("zh")` 切换摘要 system prompt |

> 关键区别：**prompt 资产语言**与**回答语言**是两个变量。前者只有 `en`/`zh`，后者可以是任意语言（`prompt_blocks.py:46-53` 明确拆开了这两个字段，旧文档把它们混为一谈）。

---

## 第2章：Learning / Mastery / Notebook

### 2.1 模块架构

```mermaid
flowchart LR
    subgraph Learning["learning/"]
        POL["policy.py<br/>纯决策 gate：is_mastered/next_objective"]
        SCH["scheduler.py<br/>按知识类型的间隔天序"]
        MD["models.py<br/>mastery_levels: dict[str,float]"]
    end
    subgraph Cap["capabilities/mastery/"]
        MP["MasteryPathCapability<br/>capability.py:56（TurnCapability）"]
        ML["MasteryLoopCapability<br/>loop.py:43（loop capability）"]
        MPA["MasteryPromptAssembler<br/>pipeline.py:37 ← LoopPromptAssembler"]
    end
    subgraph Tools["manifest mastery.json 声明的工具"]
        NAV["mastery_topics / mastery_sessions<br/>mastery_open_session / mastery_new_session<br/>（gate: has_mastery_nav）"]
        OWN["mastery_quiz / mastery_grade<br/>mastery_prepare_lesson …（owned）"]
    end
    subgraph Note["笔记：两条独立通道"]
        NB1["list_notebook / list_favorites<br/>manifest notebook.json"]
        NB2["write_note / search_notes / note_read<br/>note_suggest — manifest co-writer.json"]
    end
    subgraph Session["TurnRuntime（turns/）"]
        PREF["preferences.mastery_path_id<br/>turns/request_preparer.py:782"]
    end
    POL --> MP
    SCH --> MP
    MD --> POL
    MP --> PL["MasteryLoopPipeline<br/>pipeline.py:64 ← AgenticLoopPipeline"]
    ML --> AL["AgentLoop + mastery 工具"]
    PL --> AL
    MPA --> AL
    PL -->|"path lease<br/>learning/storage.py"| LS["LearningStore"]
    NAV --> AL
    OWN --> AL
    NB1 --> MEM["Memory L1 emit"]
    NB2 --> MEM
    PREF --> MP
```

### 2.2 Notebook

**设计**：用户学习笔记与对话 **解耦存储**，但可被 read 进上下文。

| 组件 | 路径 | 挂载方式 |
|------|------|----------|
| 服务 | `services/notebook/{__init__.py,service.py}`（`get_notebook_manager()`） | — |
| 读工具 | `list_notebook`（类 `ListNotebookTool`，`tools/builtin/__init__.py:1526`）、`list_favorites`（`:1576` 继承前者）、`save_favorite` | manifest `notebook.json`，`order` 18/19/20；后两个走 `has_notebooks` 条件挂载（`agents/_shared/tool_composition.py:58-59`） |
| 写/检索工具 | `write_note` / `search_notes` / `note_read` / `note_suggest` | manifest **`co-writer.json`**（`capabilities/notes/tools.py`），不是 `notebook.json`；`write_note` + `search_notes` 属 `WORKSPACE_BASELINE_TOOLS`（`tool_composition.py:91-98`），独占 capability 下仍然挂载 |
| 门控探针 | `user_has_notebooks()`（`tool_composition.py:399`，先查 `module_enabled("notebook")`，失败即 fail-closed） | 由 `AgenticLoopPipeline._compose_enabled_tools`（`agents/loop/pipeline.py:825`）填 `has_notebooks` |
| notebook 摘要 agent | `agents/notebook/{analysis_agent,summarize_agent}.py` | 不是 `BaseAgent` 子类（见 PART2 §6） |

> 注意工具名：旧文档写的 `list_notebook`/`write_note` 是对的，但**它们不在同一个分发里** —— 读走 `deeptutor-notebook`，写走 `deeptutor-co-writer`。

Prompt 侧 notebook 清单作为 `notebooks` block 进 system（`prompt_blocks.py` 的 `blocks()`，由 `notebook_manifest` 参数喂入）；`chat` 侧的 notebook 列表读取在 `agents/loop/pipeline.py:1195`。Memory consolidator 可将 notebook 事件作为 L1 来源。

### 2.3 Mastery Path

```mermaid
stateDiagram-v2
    [*] --> ChatLoop: mastery_path capability
    ChatLoop --> Tool: mastery 工具更新进度
    Tool --> Gating: topic type 检查
    Gating --> ChatLoop: 下一节点
    ChatLoop --> [*]: 路径完成
```

| 模块 | 职责 |
|------|------|
| `learning/policy.py` | **纯决策**（无 LLM、无 I/O）：`is_mastered()` `:150`（按知识类型的硬门槛）、`next_objective()` `:281`、`map_summary()` `:391` —— 推进是「从已掌握项算出来」，不是阶段计数器 |
| `learning/scheduler.py` | 间隔复习：`INTERVAL_SEQUENCES`（`:17`）按 `KnowledgeType` 给出天序（MEMORY `0,1,3,7,14,30,60` 等），并有 `stability/retrievability/difficulty` 自适应字段（`learning/models.py:203-215`）。**不是 SM-2**：源码里自称 SM-2-style 的是 `services/practice/scheduler.py:3`，mastery 这条是「固定天序 + 自适应 hydrate」 |
| `learning/models.py` | `LearningProgress` / `KnowledgePoint` / `RepetitionState`；`mastery_levels: dict[str,float]`（`:755`）是量化字段，不是文件也不是模块 |
| `capabilities/mastery/` | `MasteryPathCapability`（`capability.py:56`）+ `MasteryLoopCapability`（`loop.py:43`）+ `MasteryPromptAssembler(LoopPromptAssembler)`（`pipeline.py:37`）+ `MasteryLoopPipeline(AgenticLoopPipeline)`（`pipeline.py:64`）+ 20 个工具（manifest `mastery.json`） |

Session `preferences.mastery_path_id` 只在 payload **显式带键**（`"mastery_path_id" in payload`，`turns/request_preparer.py:453`）或存在 mastery binding 时写入（`:779-782`），另有 `mastery_session_mode`（`:786`）。跨 topic 的「打开另一个学习界面」由 `mastery_open_session` 等导航工具产卡完成，而不是改写当前会话。

### 2.4 Book Engine

`book/` — 多 Agent 将材料编译为结构化书籍（manifest `books.json`；深潜见 PART2 §6 的 BaseAgent 表）：

- 材料解析 → spine/大纲 → 页面规划 → 章节生成 → 汇编：`book/agents/{ideation_agent,spine_agent,spine_synthesizer,source_explorer,page_planner}.py`，编排在 `book/{engine,compiler,authoring}.py`
- 与 chat Turn 独立，可长跑 batch；chat 侧只通过 `propose_book_edit` 工具挂进来（gate `has_book_authoring`，`agents/loop/pipeline.py:802-808`）
- `DEEPTUTOR_DEEP_DIVE.md` §20 是历史长文，类名/字段以本节与 PART2 为准

### 2.5 Co-Writer

`co_writer/`（manifest `co-writer.json`）— 协作写作：`EditAgent(BaseAgent)`（`co_writer/edit_agent.py:102`）+ `docx_converter.py` + `storage.py` + `prompts/`。这个分发同时持有笔记工具面（`capabilities/notes/`：`write_note` / `search_notes` / `note_read` / `note_suggest`），所以「写作」与「笔记」在打包与依赖图上是一体的，在运行时工具面上则由 `WORKSPACE_BASELINE_TOOLS` 与 capability `owned_tools` 分开挂载。支持 human-in-the-loop 修订轮次。

---

## 第3章：Observability、成本与 Trace

### 3.1 设计原理

| 原理 | 含义 |
|------|------|
| **双写可观测** | `turn_events` 全量 seq（含工具与状态）+ `messages` 存**完整答案**（含工具调用前的讲解文本，见 §3.7） |
| **Trace 在 metadata** | `call_id` 树挂在 `StreamEvent.metadata`，非独立表 |
| **成本随 RESULT** | `UsageTracker.summary()` → `emit_capability_result` 写入 `metadata.cost_summary`；Web 页脚另读 `metadata.usage_summary` |
| **预算仅信息** | `context_budget` 不触发截断；答案文本也不靠它裁剪 |
| **answer 由 call_kind 决定** | 哪些事件的内容构成读者看到的答案，只由 `core/trace.py:17` 的 `ANSWER_BEARING_CALL_KINDS` 决定，前后端各存一份并由测试钉住 |

### 3.2 模块架构

```mermaid
flowchart LR
    subgraph Loop["Agent 层"]
        AL["AgentLoop<br/>agents/loop/agent_loop.py:173"]
        UT["UsageTracker<br/>runtime/agentic/usage.py:13"]
    end
    subgraph Trace["core/trace.py"]
        CM["build_trace_metadata()<br/>:25 / call_id :20"]
    end
    subgraph Persist["持久化（turns/ 六个服务）"]
        LC["TurnLifecycle._publish_live_event<br/>turns/lifecycle.py:683"]
        TE["turn_events"]
        MSG["messages"]
    end
    subgraph UI["前端"]
        ST["web/lib/stream.ts<br/>shouldAppendEventContent :23"]
        TP["web/features/chat/trace"]
    end
    AL --> UT
    AL --> CM --> SE["StreamEvent"]
    SE --> LC
    LC --> TE
    LC --> MSG
    SE --> ST --> TP
```

### 3.3 UsageTracker

`runtime/agentic/usage.py`（旧路径 `core/agentic/usage.py` 已随 `core/agentic/` 整包删除）：

| 成员 | 行 | 作用 |
|------|----|------|
| `UsageTracker` | `:13` | 单能力/单任务范围的用量累加器 |
| `add_from_response()` | `:34` | 从 provider response 提取 usage |
| `add_estimated()` | `:43` | 无 usage 字段时按字符估算 |
| `add_usage()` | `:51` | 显式记账 |
| `summary()` | `:80` | 产出 `cost_summary` 字典（无调用则 `None`） |
| `record_streamed_usage()` | `:119` | 流式响应旁路记账 |

出口在 `agents/_shared/capability_result.py:21 emit_capability_result()`（注意：`capabilities/_shared.py` **从未存在**）：它把 `usage.summary()` 合进 `payload["metadata"]["cost_summary"]`，再从 `services/llm/metrics.current_usage` 取进程级 `usage_summary`（`:44-47`）——两条口径并存，CLI/SDK 读前者，Web 页脚读后者。AgentLoop 在 `LLMRequestSnapshot` 上附加 `context_budget` 元数据（见 §3.5）。

### 3.4 Trace 元数据

`core/trace.py` — 统一 `call_id`、`build_trace_metadata()`（`:25`）/ `derive_trace_metadata()`（`:55`）/ `merge_trace_metadata()`（`:84`）：

| 字段 | 用途 |
|------|------|
| `call_kind` | 实际取值（grep 全仓）：`llm_final_response`、`agent_loop_round`、`llm_reasoning`、`llm_planning`、`tool_planning`、`tool_call`、`tool_result_reflection`、`rag_retrieval`、`context_exploration`、`llm_summarization`（`services/session/context_builder.py:470`）、`math_render_output`、`viz_analysis` / `viz_code_generation` / `viz_code_repair`、`video_lesson_code` |
| `ANSWER_BEARING_CALL_KINDS` | `:16` = `{llm_final_response, agent_loop_round}` —— **只有这两类**的 `content` 事件拼成读者看到的答案，其余进折叠轨迹 |
| `call_role` | `narration` / `finish`；只表示**阶段**，不表示「这段文本要不要」（`agents/loop/agent_loop.py:1245-1249`） |
| `trace_group` | `stage` / `tool_call`（如 `runtime/agentic/tool_dispatch.py:693`） |
| `tool_provider` | 来源识别：MCP server 名（`services/mcp/manager.py:206`）、CLI app id（`services/cli_apps/provider.py:378`）、工具 provider（`runtime/agentic/tool_dispatch.py:709`） |

附在 `StreamEvent.metadata`。前端镜像在同名判断里：`web/lib/stream.ts:23` 的 `shouldAppendEventContent` 硬编码同两个 `call_kind`，`tests/core/test_answer_call_kinds.py` 把两份拷贝钉在一起 —— 新增一类会写答案的 `call_kind` 却忘了改这里，症状是「文字流式出现、刷新后从正文里消失」，而 trace 里看得见（`core/trace.py:9-15` 注释明说这是最阴的失效模式）。

### 3.5 Context Budget（信息性）

`agents/loop/context_budget.py`（旧路径 `agents/chat/context_budget.py` 已移走）：

- `LLMRequestSnapshot`（`:59`）—— 一次 LLM 请求的输入快照；`build_context_budget()`（`:145`）返回各 segment 的 token 估算与窗口占比
- `_BLOCK_SEGMENTS`（`:37`）把 prompt block 名映射到 segment 归属；`ChatPromptAssembler.render` 与预算测量**共用同一次 `blocks()` 结果**，避免「量的是另一套块」（`:267` 注释）
- **不**自动截断 —— 裁剪由 `ContextBuilder` 在 **turn 开始前**完成（PART1 §6）

### 3.6 Event Bus（模块间）

`events/event_bus.py` — 内部 pub/sub（非 WS 协议）：`CAPABILITY_COMPLETE`（`:27`）等。

Orchestrator `_publish_completion(context, cap_name)` 在 `runtime/orchestrator.py:250`，由 `handle()` 收尾处调用（`:248`）。

### 3.7 Turn 级可观测性端到端

```mermaid
sequenceDiagram
    participant AL as AgentLoop
    participant BUS as StreamBus
    participant EX as TurnExecutor<br/>turns/executor.py
    participant LC as TurnLifecycle<br/>turns/lifecycle.py
    participant DB as SQLiteSessionStore
    participant WS as WebSocket

    AL->>BUS: StreamEvent + call_id metadata
    BUS->>EX: TurnEngine 事件流
    EX->>LC: _publish_live_event(execution, event)
    LC->>LC: seq = execution.next_seq++（:700-715）
    LC->>EX: _stamp_content_offset(event, persisted_answer)（executor.py:1143）
    LC->>DB: _flush_buffered_events → append_turn_event（批量；DONE 或积压≥25 强制落盘）
    LC->>WS: subscriber.queue.put_nowait(payload)
    EX->>DB: add_message(_assemble_persisted_answer(...))（executor.py:164 → shared:103）
```

关键语义（旧文档写错的地方）：**落库的答案不是「只有 finish」**。`_assemble_persisted_answer()` 的 docstring 就是实现：「Replay all published answer text, including commentary before tool calls.」（`services/session/_turn_runtime_shared.py:103-107`）。过滤只发生在 `call_kind` 层（§3.4），因此工具调用前的讲解文本既进 `turn_events`、也进 `messages`；`answer_visible` 恒为 `True`（`agents/loop/agent_loop.py:1254`）只为兼容保留。`_stamp_content_offset()`（`_turn_runtime_shared.py:266`）在事件上记 `assistant_content_offset`，即「这段文本在最终答案里的位置」，让刷新后的正文能与直播时的位置对齐。

### 3.8 Turn 级数据流总览

```mermaid
flowchart LR
    SE["StreamEvent seq"] --> DB["turn_events 表（append-only，可按 seq 重放）"]
    SE --> LIVE["WS subscribe_turn（进程内队列 + coordinator journal）"]
    DB --> REPLAY["重放 → _assemble_persisted_answer → messages 表"]
    MSG["messages 表"] --> CB["ContextBuilder 下轮"]
    TRACE["call_id 树（metadata 内）"] --> UI["前端时间线 web/features/chat/trace"]
```

---

## 第4章：多用户与权限

### 4.1 设计原理

| 原理 | 含义 |
|------|------|
| **请求级用户** | `get_current_user()`（`multi_user/context.py:22`）读 ContextVar（`:11`），middleware `set_current_user()`（`:15`）注入 |
| **单点 enforcement** | `start_turn` 过滤 LLM 与 tools |
| **路径隔离** | `PathService` + per-user `data/user/` |
| **个人模型合并** | owner-bound Codex profile 与共享 catalog 合并 |

### 4.2 权限检查链（start_turn）

```mermaid
flowchart TD
    ST["start_turn(payload)"] --> LLM{"llm_selection 授权?"}
    LLM -->|否| ERR["RuntimeError"]
    LLM -->|是| TOOLS["allowed_optional_tools 过滤"]
    TOOLS --> MERGE["merge_personal_llm_profiles"]
    MERGE --> RUN["_run_turn"]
```

### 4.3 上下文隔离

`multi_user/context.py` — `_current_user: ContextVar`（`:11`）、`get_current_user()`（`:22`）、`get_current_user_or_none()`（`:26`）、`set_current_user()`/`reset_current_user()`（`:15`/`:18`）。API middleware 注入；partner 运行时用合成 scope 覆盖，因此工具读取的 per-user 路径与真实登录用户不同（见 PART2 §3）。

### 4.4 模型访问

`TurnRequestPreparer.start_turn`（`services/session/turns/request_preparer.py:182`）内：

1. `apply_allowed_llm_selection`（`multi_user/model_access.py:203`）— 非管理员不得使用未授权模型（调用点 `request_preparer.py:542`/`:549`）
2. 无 `llm_selection` 时非 admin 自动 pin 第一个可用 granted 模型
3. `merge_personal_llm_profiles`（`multi_user/personal_models.py:128`；调用点 `:577`/`:590`）— 个人 Codex 等 profile 与共享 catalog 合并（#781）

### 4.5 工具白名单

`multi_user/tool_access.py` `allowed_optional_tools()`（`:44`）— admin 授予的 per-user 工具子集；在 `start_turn` **唯一 enforcement 点**过滤（`request_preparer.py:614-616`）。它只减不增：`compose_enabled_tools` 之后仍然要过 context gate。

### 4.6 核心类型与文件

| 类型 | 文件 | 作用 |
|------|------|------|
| `get_current_user` | `multi_user/context.py` | 当前请求用户 |
| `apply_allowed_llm_selection` | `multi_user/model_access.py` | LLM 授权门控 |
| `allowed_optional_tools` | `multi_user/tool_access.py` | per-user 工具子集 |
| `merge_personal_llm_profiles` | `multi_user/personal_models.py` | 个人 provider 合并 |
| `ws_require_auth` | `api/routers/auth.py` | WS 鉴权 |

### 4.7 Memory / 存储隔离

`services/memory/paths.py:63 memory_root()` → 优先取 context-var 覆盖的 PathService（`_memory_path_service.get()`），否则 `get_path_service()`，最终 `service.get_memory_dir()`（`PathService` 在 `services/path_service.py:66`）。因此同一进程内不同请求/partner scope 解析到各自的 per-user 目录；`trace_dir(surface)`（`:69`）与 `trace_file(surface, day)`（`:73`）在其下按 surface + 日期分文件。L3 四槽定义在 `paths.py:57`。

---

## 第5章：设计目标、优缺点与演进

### 5.1 设计目标

| 目标 | 手段 |
|------|------|
| 教育垂直深度 | 多 Capability 管线（解题/研究/可视化/阅读/视频课/掌握度） |
| 统一入口 | TurnRuntime 门面 + `TurnEngine` + ChatOrchestrator + UnifiedContext |
| 可扩展 | `modules/manifests/*.json` 声明 → Tool/Capability/Loop registry + skills + MCP |
| 跨会话记忆 | L1/L2/L3 Memory + consolidator 子包 |
| 多通道 | Partners + 同一 runtime |
| 可观测流 | StreamEvent seq + turn_events + trace metadata |
| 可恢复对话 | subscribe_turn、regenerate、edit branch、turn lease + fencing token |

### 5.2 优点

1. **双层插件清晰** — `BaseTool`(L1) 与 `TurnCapability`(L2)/Loop capability 职责分离，`deeptutor run <cap>` 语义自然
2. **AgentLoop 简洁** — narration/finish 单循环；答案语义只由 `call_kind` 一处决定，前后端同规则
3. **Memory 可解释** — Markdown + 脚注，用户可编辑 L2/L3
4. **WS 协议完善** — regenerate、subscribe、ask_user resume、合成 DONE 兜底
5. **Python 生态** — 快速集成 LLM provider、RAG、Manim
6. **TurnRuntime 边界清晰** — 持久化、权限、附件、memory 注入集中在 `turns/` 六个专职服务，门面只剩组合（PART1 §4）
7. **模块边界可被机器校验** — manifest 的 `requires`/`optional`/`paths` 让「哪个能力能 import 谁」变成 catalog 检查，而不是靠自觉（PART2 §7）

### 5.3 缺点 / 代价

| 代价 | 说明 |
|------|------|
| 双 Agent 引擎 | chat 走 `AgentLoop`（native tool_calls），research 走 `run_agentic_loop` + `LabelProtocol`；再加可选 TS 引擎，学习曲线偏高 |
| Capability 数量与差异 | 25 个分发、25 个 capability 声明，其中 research/question/visualize/math_animator 的类在 `agents/*`、solve/reading/mastery 在 `capabilities/*`，找入口要先查 manifest |
| Prompt 资产只有 `en`/`zh` | 其他语言靠输出指令实现；块级文案要新增语言时没有资产可继承（回退到英文） |
| 事件溯源仍是「两套读法」 | `turn_events` 已可按 seq 全量重放（重放即得答案，含 `content_offset`），但 `messages` 仍单独落一份终稿；跨 store 后端（SQLite / PocketBase）语义是否完全一致 **未验证** |
| 无 Plan 协作模式 | 规划散落在各 capability（及 `capabilities/handoff`、`explore_context`），无 Codex 式 Plan/Default 切换 |
| 沙箱弱于 Codex | 单 `exec` + workspace `security_level`（off/hard/best_effort）；生产 shell 需自备边界 |
| 配置分散 | JSON settings + pyproject extras + 25 份 manifest + Docker；模块化换来了边界，也换来了「改一处要看几个文件」 |
| 门面拆分的间接层 | `turn_runtime.py` 只剩 55 行组合，六个服务通过 TYPE_CHECKING 声明互相调用的私有方法，读调用链要跨文件 |

> 与旧版对照：**已删掉「双 Session 存储（legacy JSON 与 SQLite 并存）」一条** —— legacy `SessionManager`（`agents/chat/session_manager.py`）在现行源码中不存在，也没有 `UnifiedSessionManager` 类；存储只剩 `SQLiteSessionStore` / `PocketBaseSessionStore` / `SessionStoreProtocol`。同理，§5.5 里「统一 Session 存储代际」那条演进项已经落地，不再是待办。

### 5.4 适用场景

| 场景 | 推荐度 |
|------|--------|
| AI 辅导 / 研学 / 出题 | ⭐⭐⭐⭐⭐ |
| 知识库问答 + 工具 | ⭐⭐⭐⭐ |
| IM 学习伴侣 | ⭐⭐⭐⭐ |
| 企业代码 Agent | ⭐⭐ — 用 Codex / Prime |
| 强审批编码 | ⭐⭐ — 用 Codex |
| 长时 unattended 编码 | ⭐⭐ — 用 Prime Daemon |

### 5.5 演进方向（文档外推，非承诺）

- **已完成**：Session 存储代际收敛（legacy JSON 退场）；capability/tool 注册从 `runtime/bootstrap/builtin_capabilities.py` 硬注册换轨到 `modules/manifests/*.json`；`immersive_watching` 并入 `immersive_reading`（新形态 `video_lesson`）；`code_execution` 下线、只留 `exec`；TurnRuntimeManager 拆成六服务门面。
- **可见的下一步**：把更多 capability stage 收敛到 `run_agentic_loop` + 声明式 `LabelProtocol`（或统一走 chat loop + spine，如 deep_solve 已经这样）；TS 引擎（`packages/chat-engine` + `runtime/ts_engine`）从可选走到与 Python 引擎同权 —— 目前它靠 `DEEPTUTOR_CHAT_ENGINE=typescript[-native]` 环境变量与 `native_seed.py` 的种子表对齐语义。
- 可选 Plan 模式（chat 内显式 planning capability）。
- `capabilities/{watching,course_study}/` 空目录仍未清理（**未验证**是否留给后续实现）。

---

## 第6章：三项目选型矩阵

| 维度 | DeepTutor | Codex | Prime Agent |
|------|-----------|-------|-------------|
| **运行时语言** | Python | Rust | TypeScript + Python kernel |
| **主循环** | AgentLoop / run_agentic_loop | run_turn | runAgentLoop |
| **消息模型** | OpenAI messages + StreamEvent | ResponseItem + EventMsg | AgentMessage + SessionEntry |
| **Session 键** | session_id + turn_id + seq | ThreadId + Rollout jsonl | Session JSONL 树 |
| **压缩** | ContextBuilder LLM 摘要 | auto_compact + fragments | CompactionEntry + buildSessionContext |
| **Plan** | capability stages | ModeKind::Plan | goals / autonomous |
| **多 Agent** | BaseAgent 编排 / asyncio | spawn_agent 新 Thread | rlm.run() 子 Session |
| **主工具面** | 多 L1 Tool | shell / patch / MCP | 单 IPython |
| **默认交互** | WS TurnRuntime | 进程内 Session loop | Daemon Worker |
| **MCP** | 可选 partners | 一等公民 | kernel 内调用 |
| **Skills** | read_skill 渐进披露 | context fragments | Python import |
| **目标用户** | 学习者 | 开发者 | 长时编码/研究 |

### 6.1 组合使用建议

```mermaid
graph LR
    DT["DeepTutor<br/>教学产品"] 
    CX["Codex<br/>仓库内编码"]
    PA["Prime Agent<br/>长任务 harness"]
    DT -.->|"同一 monorepo 文档对照"| CX
    DT -.-> PA
    CX -.-> PA
```

---

**深潜**: [CORE_RUNTIME_WALKTHROUGH.md](./CORE_RUNTIME_WALKTHROUGH.md)  
**实体时序**: [ENTITY_AND_SEQUENCES.md](./ENTITY_AND_SEQUENCES.md)  
**对照**: [Codex 架构](../codex-architecture/README.md) · [Prime Agent 架构](../prime-agent-architecture/README.md)
