# DeepTutor 完整架构设计文档（第二部分）

> **版本**: 2.0 · **整理**: 2026-09-01  
> **体例参照**: [`docs/codex-architecture/ARCHITECTURE_PART2.md`](../codex-architecture/ARCHITECTURE_PART2.md)
> **源码基线**：DeepTutor `1284116f9`（v1.7.4-1，核查 2026-12-03）  

---

## 目录

- [第1章：Knowledge Base 与 RAG](#第1章knowledge-base-与-rag)
- [第2章：Skills 渐进披露系统](#第2章skills-渐进披露系统)
- [第3章：MCP 与 Partners 多通道](#第3章mcp-与-partners-多通道)
- [第4章：Capability 管线深潜](#第4章capability-管线深潜)
- [第5章：Sandbox 与代码执行](#第5章sandbox-与代码执行)
- [第6章：多 Agent 与 BaseAgent](#第6章多-agent-与-baseagent)
- [第7章：deeptutor 包地图与模块依赖](#第7章deeptutor-包地图与模块依赖)

---

## 第1章：Knowledge Base 与 RAG

### 1.1 设计原理

| 原理 | 含义 |
|------|------|
| **KB 为显式资源** | 用户/Session 选择 `knowledge_bases[]`；无 KB 则不挂载 `rag` |
| **引用可回放** | 检索片段进入 `ToolResult.sources` → `AgentLoopState.sources` → `StreamEvent.SOURCES` |
| **多引擎可插拔** | LightRAG / LlamaIndex 等 pipeline 在 `services/rag/pipelines/` |
| **Manifest 告知模型** | system `knowledge_base_note` 列出可用 KB 与策略 |

### 1.2 模块架构

```mermaid
flowchart LR
    subgraph Ingest["索引侧 knowledge/"]
        KB["KbManager"]
        IDX["index pipelines"]
        MAN["KbManifest"]
    end
    subgraph Runtime["运行时"]
        CTX["UnifiedContext.knowledge_bases"]
        FLAGS["ToolMountFlags.has_kb"]
        COMPOSE["compose_enabled_tools"]
    end
    subgraph Tool["工具面"]
        RAGT["tools/builtin/__init__.py<br/>RAGTool:246"]
        KBF["kb_files tool"]
    end
    subgraph Service["services/rag/"]
        PIPE["pipelines/*"]
        EMB["embedding adapters"]
    end

    KB --> IDX --> PIPE
    MAN --> PROMPT["LoopPromptAssembler knowledge_base_note"]
    CTX --> FLAGS --> COMPOSE --> RAGT
    COMPOSE --> KBF
    RAGT --> PIPE
    PIPE --> EMB
```

### 1.3 数据流

```mermaid
flowchart LR
    DOC["PDF/DOCX/..."] --> ING["knowledge/ 索引管道"]
    ING --> VEC["向量库 / 图索引"]
    USER["UnifiedContext.knowledge_bases"] --> FLAGS["ToolMountFlags.has_kb"]
    FLAGS --> RAG["rag tool"]
    RAG --> VEC
    RAG --> CTX["引用片段 → tool result"]
    CTX --> SRC["stream.sources()"]
    SRC --> UI["前端引用卡片"]
```

### 1.4 挂载与 CLI

```bash
deeptutor kb create my-kb --doc textbook.pdf
deeptutor kb list
deeptutor run chat "..." --kb physics
```

`compose_enabled_tools` 在 `has_kb=True` 时自动挂载 `rag`、`kb_files`（无需用户在 Settings 勾选）。

### 1.5 RAG Tool 执行路径

```mermaid
sequenceDiagram
    participant AL as AgentLoop
    participant DT as dispatch_tool_calls
    participant RAG as rag tool
    participant PIPE as RAG Pipeline
    participant BUS as StreamBus

    AL->>DT: tool_calls
    DT->>RAG: execute(event_sink=...)
    RAG->>PIPE: retrieve(query, kb_names)
    loop 检索进度
        RAG->>BUS: progress via event_sink
    end
    PIPE-->>RAG: chunks + metadata
    RAG-->>DT: ToolResult(content, sources)
    DT-->>AL: DispatchOutcome.sources
```

`retrieve_meta_factory` 将 RAG 调用在 UI 上渲染为 **Retrieve** 子轨迹（`trace_role=retrieve`）。

### 1.6 核心类型与文件

| 类型 / 函数 | 文件 | 作用 |
|-------------|------|------|
| `RAGTool` | `tools/builtin/__init__.py:246`（manifest `knowledge.json` → `deeptutor.tools.builtin:RAGTool`） | LLM 可见检索工具；`execute()` 经 `tools/rag_tool.py:15 rag_search` 调 `RAGService` |
| `KbManifest` | `knowledge/manifest.py` | KB 元数据 → system prompt 块 |
| `ToolMountFlags` | `agents/_shared/tool_composition.py` | `has_kb` 门控 `rag` / `kb_files` |
| `compose_enabled_tools` | 同上 | toggles ∪ 上下文门控 ∪ `--tool` 强制 |
| RAG pipelines | `services/rag/pipelines/` | LightRAG / LlamaIndex 等可插拔后端 |
| `retrieve_meta_factory` | `agents/loop/pipeline.py:1279`（chat）、`agents/research/pipeline.py:2789` | UI 子轨迹 `trace_role=retrieve` |

### 1.7 概念—代码对照

| 设计概念 | 实现 |
|----------|------|
| KB 选择 | `UnifiedContext.knowledge_bases` + `sessions.preferences_json` |
| 无 KB 不挂载 | `ToolMountFlags(has_kb=False)` → `rag` 不在 schema |
| 引用回放 | `ToolResult.sources` → `AgentLoopState.sources` → `StreamEvent.SOURCES` |
| 检索进度 | `ToolEventSink` → `StreamEvent.PROGRESS` |
| Regenerate 复现 | `request_snapshot.knowledge_bases` in turn metadata |

### 1.8 关键模块

| 路径 | 职责 |
|------|------|
| `knowledge/` | KB 创建、索引、manifest |
| `services/rag/` | 检索服务、embedding 适配 |
| `tools/builtin/__init__.py:246` + `tools/rag_tool.py` | LLM 可见工具面 / RAGService 薄封装 |
| `knowledge/manifest.py` | `KbManifest` → prompt block |

### 1.9 与 Session 联动

- Session `preferences.knowledge_bases` 持久化用户选择
- Regenerate 可通过 `overrides.knowledge_bases` 覆盖
- Turn 级 KB 列表进入 `request_snapshot` 便于 regenerate 复现

---

## 第2章：Skills 渐进披露系统

### 2.1 设计原理（对比 Codex）

| | Codex | DeepTutor |
|--|-------|-----------|
| Skill 注入 | Context fragment 一次性注入 | **manifest 一行 + on-demand read** |
| 模型获取全文 | 已在 context | `read_skill(name)` 拉取 SKILL.md |
| 扩展工具 | MCP / 内置 | `load_tools` 延迟加载工具包 |

**动机**：教育场景 skill 数量多、全文长；渐进披露控制 system prompt 体积，同时保留「模型自主发现」能力。

### 2.2 模块架构

```mermaid
flowchart TB
    subgraph Discovery["发现"]
        SS["SkillService"]
        DIR["deeptutor/skills/"]
    end
    subgraph Prompt["System 注入"]
        MAN["skills_manifest 文本块"]
        ASM["LoopPromptAssembler"]
    end
    subgraph Tools["按需工具"]
        RS["read_skill"]
        LT["load_tools"]
        TR["ToolRegistry.deferred_tools"]
    end
    DIR --> SS --> MAN --> ASM
    RS --> SS
    LT --> TR
```

### 2.3 三阶段披露

```mermaid
flowchart TD
    S1["System: skills_manifest<br/>每 skill 一行 + always 全文"] --> S2["Tool: read_skill(name)"]
    S2 --> S3["Tool: load_tools<br/>deferred 工具包"]
    S1 --> LLM["LLM 决策是否深入"]
    S3 --> REG["ToolRegistry 动态扩展"]
```

### 2.4 目录与格式

- `deeptutor/skills/` — 内置与可安装 skill 包
- 格式接近 Cursor skill：`SKILL.md` + YAML frontmatter
- `services/skill/` `SkillService` 负责发现、manifest 生成

### 2.5 核心类型与文件

| 类型 | 文件 | 作用 |
|------|------|------|
| `SkillService` | `services/skill/` | 扫描 skill 目录、生成 manifest |
| `ReadSkillTool` | `tools/builtin/__init__.py:2135`（无独立 `read_skill.py`） | 按名拉取 `SKILL.md` 全文 |
| `LoadToolsTool` | `tools/builtin/__init__.py:2229`（无独立 `load_tools.py`） | 加载 `deferred=True` 工具 schema |
| `BaseTool.deferred` | `core/tool_protocol.py` | MCP 等延迟暴露标记 |
| `UnifiedContext.skills_manifest` | `core/context.py` | TurnRuntime 预填 manifest 块 |

### 2.6 挂载条件

```python
# agents/_shared/tool_composition.py:48  _CONDITIONAL_MOUNT_FLAGS
"read_skill": "has_skills",
"load_tools": "has_deferred_tools",
```

用户 `--tool read_skill` 可强制启用；`has_skills` 由 skill 目录非空或配置决定，`has_deferred_tools` 则看 `ToolRegistry.deferred_tools()`（`runtime/registry/tool_registry.py:54`）里是否真有延迟工具（MCP 等）——**旧文档把两者都写成 `has_skills` 是错的**。

### 2.7 Capability 独占 Playbook

部分 capability 在 `capabilities/prompts/{en,zh}/` 声明 **独占** playbook（如 `deep_solve.yaml`），与全局 skills **正交**：

- 全局 skills = 跨 capability 可复用工作流
- Capability playbook = 该模式下的阶段指令与状态文案

---

## 第3章：MCP 与 Partners 多通道

### 3.1 设计原理

| 原理 | 含义 |
|------|------|
| **MCP 即 Tool 适配** | 外部 server 工具 → `ToolDefinition(raw_parameters=…)` |
| **渐进暴露** | MCP 工具默认 `deferred=True`，经 `load_tools` 加载 |
| **Provider 可追溯** | `provider_identity()` → `metadata.tool_provider` |
| **Partner 隔离 surface** | 每 IM 伴侣独立 memory surface + `partner_*` 工具 |

### 3.2 MCP Client 架构

```mermaid
graph TB
    subgraph TS["Python 服务层"]
        MCPM["services/mcp/manager.py"]
        TR["ToolRegistry"]
    end
    subgraph EXT["外部 MCP Servers"]
        S1["filesystem / search / ..."]
    end
    MCPM <-->|stdio/HTTP| S1
    TR -->|"ToolDefinition(raw_parameters)"| AL["AgentLoop"]
```

### 3.3 核心类型与文件

| 类型 | 文件 | 作用 |
|------|------|------|
| `MCPConnectionManager` | `services/mcp/manager.py:235` | 连接生命周期、reload |
| `MCPToolAdapter` | `services/mcp/manager.py:105` | 上游 schema → `BaseTool`（`raw_parameters` 原样带过去） |
| `provider_identity` | `core/tool_protocol.py:311` | `(kind, provider_id)` 供 UI trace |
| `_provider_of` | `runtime/agentic/tool_dispatch.py:716` | 派发时写入 `tool_provider` |
| `ProviderToolView` | `multi_user/` + registry | 用户级 MCP 工具叠加 |

### 3.4 Partners（IM 伴侣）

```mermaid
flowchart LR
    IM["Telegram / Discord / Slack / 飞书 / ..."] --> BOT["TutorBot"]
    BOT --> CTX["UnifiedContext<br/>独立 memory surface"]
    BOT --> ORCH["ChatOrchestrator"]
    ORCH --> ADAPT["通道适配器回发"]
```

| 设计点 | 说明 |
|--------|------|
| 每 Partner 独立 surface | L2/L3 memory 与 Web 用户隔离 |
| `partner_*` 工具变体 | 替换内置 memory 工具 |
| 同一 runtime | 复用 TurnRuntime + StreamBus 语义 |

```bash
deeptutor partner list
```

### 3.5 端到端数据流（Partner 入站）

```mermaid
sequenceDiagram
    participant IM as Telegram/Discord/...
    participant BOT as partners/channels
    participant TRM as TurnRuntimeManager
    participant ORCH as ChatOrchestrator
    participant BUS as StreamBus
    participant ADAPT as Channel Adapter

    IM->>BOT: inbound text
    BOT->>TRM: start_turn (partner surface)
    TRM->>ORCH: handle(UnifiedContext)
    loop StreamEvent
        ORCH->>BUS: content/tool_*
        TRM->>ADAPT: persisted events
        ADAPT->>IM: formatted reply
    end
```

### 3.6 多通道统一

Partner 入站消息 → `UnifiedContext` → `ChatOrchestrator` → StreamBus 事件 → 通道适配器格式化回 IM。Turn 级 `ask_user` 在 IM 上映射为「回复本条消息继续」。

---

## 第4章：Capability 管线深潜

### 4.1 设计原理

| 原理 | 含义 |
|------|------|
| **Stage 即 UX 单元** | `stream.stage(name)` 驱动前端进度条与时间线 |
| **引擎按复杂度选型** | chat/mastery/solve/reading = chat AgentLoop；research block = run_agentic_loop；math_animator = BaseAgent 链 |
| **统一出口** | 所有 capability 必须 `emit_capability_result` |
| **i18n 外置** | `capabilities/prompts/{en,zh}/` YAML |
| **注册靠声明，不靠 import** | 能力/工具/loop/路由写在 `modules/manifests/*.json`，运行时按清单装配（见 §4.2 与 §7.2） |

### 4.2 模块架构（Capability 注册与路由）

旧文档画的是「`runtime/bootstrap/builtin_capabilities.py` 里硬注册一串」。**现在 `builtin_capabilities.py` 只剩 48 行**，且它自己不列任何能力——它是清单的**读取器**：

```17:27:DeepTutor/deeptutor/runtime/bootstrap/builtin_capabilities.py
BUILTIN_CAPABILITY_SPECS = {
    name: BuiltinCapabilitySpec(spec["class_path"], CapabilityManifest(**spec["manifest"]))
    for name, spec in sorted(
        (
            (name, spec)
            for module in manifests().values()
            for name, spec in module["capabilities"].items()
        ),
        key=lambda row: row[1]["order"],
    )
}
BUILTIN_CAPABILITY_CLASSES = {
    name: spec.class_path for name, spec in BUILTIN_CAPABILITY_SPECS.items()
}
```

装配链（全实测）：

```mermaid
flowchart TB
    subgraph Decl["声明层 deeptutor/modules/manifests/*.json（25 份）"]
        M1["research.json<br/>capabilities.deep_research.class_path"]
        M2["core.json<br/>capabilities.chat + loops×5"]
        M3["reading.json / solve.json / …"]
    end
    subgraph Cat["modules/catalog.py"]
        CM["manifests():25<br/>按 state 判定 installed/enabled"]
        LC["lifecycle.py：离线增删模块<br/>environment lease + pip"]
        SV["services.py:9 module_service_callbacks<br/>按 dependency_order 起停"]
    end
    subgraph Boot["消费方"]
        BC["runtime/bootstrap/builtin_capabilities.py:17<br/>BUILTIN_CAPABILITY_SPECS"]
        LREG["capabilities/registry.py:51<br/>BUILTIN_LOOP_CAPABILITY_SPECS"]
        TSPEC["tools/builtin_specs.py:44<br/>BUILTIN_TOOL_SPECS"]
    end
    subgraph Run["runtime/registry/"]
        CR["CapabilityRegistry:58<br/>:86 逐项 import class_path"]
        TR["ToolRegistry:58 load_builtins()"]
    end
    ORCH["runtime/orchestrator.py:54<br/>ChatOrchestrator.handle"]

    M1 & M2 & M3 --> CM
    CM --> BC & LREG & TSPEC
    BC --> CR
    TSPEC --> TR
    LREG --> PIPE["chat loop extensions"]
    ORCH --> CR
    ORCH -->|默认 chat| CR
```

要点：

- **25 份 manifest** = 25 个可独立分发的 wheel（`core.json` 的 `distribution` 就是 `deeptutor`，其余是 `deeptutor-<name>`）。每份声明 `paths`（归属文件）、`capabilities`、`loops`、`tools`、`routes`、`commands`、`navigation`、`services`、`requirements`。
- **同一份清单驱动三件事**：打包边界（`paths`）、运行时装配（`capabilities`/`loops`/`tools`）、前端导航（`navigation`）。`catalog.py:159 module_for_path()` 与 `:171 contribution_owner()` 就是「谁拥有这个路径/这个贡献」的唯一答案。
- `CapabilityRegistry` 不再自己 `register(...)` 硬编码：`:86` 遍历 `BUILTIN_CAPABILITY_SPECS`，用 `_import_capability_class(class_path)`（`:31`）懒加载，`_turn_factory`（`:37`）校验它确实是 `TurnCapability`。
- **capability 类不必在 `capabilities/` 包里**（旧文档假设错了）：

| Capability | class_path（manifest 声明） |
|------------|------------------------------|
| `chat` | `deeptutor.agents.chat.capability:ChatCapability` |
| `deep_solve` | `deeptutor.capabilities.solve.capability:DeepSolveCapability` |
| `deep_research` | `deeptutor.agents.research.capability:DeepResearchCapability` |
| `deep_question` | `deeptutor.agents.question.capability:DeepQuestionCapability` |
| `visualize` | `deeptutor.agents.visualize.capability:VisualizeCapability` |
| `math_animator` | `deeptutor.agents.math_animator.capability:MathAnimatorCapability` |
| `video_lesson` | `deeptutor.agents.video_lesson.capability:VideoLessonCapability` |
| `immersive_reading` | `deeptutor.capabilities.reading.mode:ImmersiveReadingCapability`（manifest `:12`） |
| `mastery_path` | `deeptutor.capabilities.mastery.capability:MasteryPathCapability`（`:56`） |
| `audio_overview` | `deeptutor.capabilities.audio_overview.capability:AudioOverviewCapability` |
| `ask_questions` | `deeptutor.capabilities.ask_questions.capability:AskQuestionsCapability` |

> **目录名坑**：solve 的包名是 **`capabilities/solve/`**，不是 `capabilities/deep_solve/`；`deep_solve` 只是 manifest 里的 capability id。另外 `capabilities/watching/` 现在是**空目录**（`immersive_watching` 已并入 `immersive_reading`，见 MODULE §7）；`capabilities/course_study/` 同样是空目录（**未验证**：全仓只有 `web/tests/` 里还出现 `course_study` 字符串，Python 侧无任何实现）。

### 4.3 引擎选型决策表

| Capability | 引擎 | 源码锚点 |
|------------|------|----------|
| `chat` `mastery_path` `immersive_reading` | `AgenticChatPipeline` → `AgentLoop` | `agents/loop/pipeline.py:217`、`agents/loop/agent_loop.py:173` |
| `deep_solve` | 同上 + `SolveLoopCapability`（脊柱）+ 3 个 solve 工具 | `capabilities/solve/capability.py:62`、`capabilities/solve/loop.py:22` |
| `deep_research`（block/report） | `run_agentic_loop` + `LabelProtocol` | `runtime/agentic/loop.py:178`、`agents/research/pipeline.py:174` |
| `visualize`（非 manim） | `VisualizationLoopCapability` 走 chat engine | `visualizers/loop_capability.py`、`modules/manifests/visualize.json` `loops` |
| `math_animator` / `visualize` manim 分支 | 多 `BaseAgent` 长 pipeline | `agents/math_animator/agents/*`、`agents/visualize/agents/*` |
| chat（可选 TS 引擎） | `packages/chat-engine` + `runtime/ts_engine/client.py:34` | `agents/loop/native_adapter.py:164` |

### 4.4 chat

| 项 | 值 |
|----|-----|
| 实现 | `agents/chat/capability.py:12` → `AgenticChatPipeline`（`agents/chat/agentic_pipeline.py:36`） |
| Stages | manifest 声明 `exploring`、`responding`；实际对外事件 stage 是 `event_stage`，默认 **`responding`**（`agents/loop/pipeline.py:256`、`:289`） |
| 引擎 | `AgentLoop`（或 TS chat-engine） |
| 预算 | exploration + settlement + forced finish |

```mermaid
flowchart LR
    CAP["ChatCapability.run"] --> PIPE["AgenticChatPipeline"]
    PIPE --> COMPOSE["compose_enabled_tools"]
    PIPE --> PROMPT["LoopPromptAssembler"]
    PIPE --> LOOP["AgentLoop.run"]
    LOOP --> EMIT["emit_capability_result"]
```

### 4.5 deep_solve

**旧文档的三 Agent 图已失效。** 现行 `DeepSolveCapability.run()` 就是设几个 metadata 键，然后把整轮**交给 chat pipeline**：

```62:84:DeepTutor/deeptutor/capabilities/solve/capability.py
class DeepSolveCapability(TurnCapability):
    manifest = builtin_capability_manifest("deep_solve")

    async def run(self, context: UnifiedContext, stream: StreamBusProtocol) -> None:
        context.metadata["solve_mode"] = True
        context.metadata["solve_session_id"] = resolve_solve_session_id(context)
        ...
        pipeline = AgenticChatPipeline(
            language=context.language,
            max_rounds=params.get("max_rounds"),
            temperature=params.get("temperature"),
            max_tokens=params.get("max_tokens"),
        )
        await pipeline.run(context, cast(StreamBus, stream))
```

求解的「结构」不再靠 Python 编排，而靠 **一条 loop 脊柱**：`capabilities/solve/loop.py:22 SolveLoopCapability`（`name = "solve"`，`is_active` 看 `metadata["solve_mode"]`）+ 三个只在 solve 轮挂载的工具 `solve_plan` / `solve_finish_step` / `solve_replan`（`capabilities/solve/tools.py:27 SOLVE_TOOL_NAMES`）。源码 docstring 说得很直接：「**The chat agent loop IS the solver**; these tools give it a deterministic spine — a plan it commits to, a per-step "done" gate, and a bounded replan」。

| 模块 | 路径 |
|------|------|
| Capability 类 | `capabilities/solve/capability.py:62`（**不是** `capabilities/deep_solve/`） |
| Loop 脊柱 | `capabilities/solve/loop.py:22` |
| 工具 | `capabilities/solve/tools.py`（+ `tools/solve_tool.py`） |
| Session | `capabilities/solve/session.py`（`DEFAULT_MAX_REPLANS`） |
| Prompts | `capabilities/solve/prompts/` |
| 工具面（manifest） | `solve_plan`, `solve_finish_step`, `solve_replan`, `rag`, `exec`, `geogebra_analysis`, `reason` |

旧的 Planner / Solver / Writer 三个 `BaseAgent` 类已不在源码中（`grep class PlannerAgent\|SolverAgent\|WriterAgent` 全仓无命中）；`agents/solve/` 目录也不存在（只有 `agents/vision_solver/`）。**`code_execution` 同时已从工具面移除**，solve 现在用 `exec`。

### 4.6 deep_research

**阶段**：`rephrasing → decomposing → researching → reporting`

```mermaid
stateDiagram-v2
    [*] --> Rephrase: _PROTOCOL_REPHRASE
    Rephrase --> Decompose: 主题队列
    Decompose --> BlockLoop: run_agentic_loop per block
    BlockLoop --> ReportLoop: 4 个 labeled step
    ReportLoop --> [*]: emit_capability_result
```

| 组件 | 职责 |
|------|------|
| `agents/research/capability.py:37` | `DeepResearchCapability`；outline-preview 两段流（首次返回 `outline_preview`，用户确认后带 `confirmed_outline` 再来一次） |
| `agents/research/pipeline.py` | 主编排（`ResearchPipeline`） |
| `_PROTOCOL_*` 常量（`:154`–`:213`） | 各 stage 的 `LabelProtocol` |
| `_BlockLoopHost`（`:2689`） | `on_intermediate` 在 `APPEND` 时扩展 block 队列 |
| `agents/research/utils/citation_manager.py:68` | `CitationManager` 引用去重与格式化 |

长文本分块 + `UsageTracker`（`runtime/agentic/usage.py:13`）累计 `cost_summary`。

#### 4.6.1 LabelProtocol 实例

标签是 **` ``LABEL`` + 正文** 的首行协议（解析器在 `runtime/agentic/labels.py`，标签集合由调用方给定）。research 的实测取值：

| 常量（pipeline.py） | `allowed` | `terminal` | `intermediate` | `tool_label` |
|---------------------|-----------|------------|----------------|--------------|
| `_PROTOCOL_REPHRASE`（`:154`） | THINK, TOOL, FINISH | FINISH | — | TOOL |
| `_PROTOCOL_DECOMPOSE`（`:163`） | THINK, TOOL, FINISH | FINISH | — | TOOL |
| `_PROTOCOL_BLOCK`（`:174`） | **THINK, TOOL, APPEND, FINISH** | FINISH | THINK, APPEND | **TOOL** |
| `_PROTOCOL_REPORT_OUTLINE/INTRO/SECTION/CONCLUSION`（`:185`–`:206`） | 单标签（OUTLINE / INTRO / SECTION / CONCLUSION） | 同该标签 | ∅ | `None` |
| `_PROTOCOL_ANSWER_NOW`（`:213`） | FINISH | FINISH | ∅ | `None` |

```174:180:DeepTutor/deeptutor/agents/research/pipeline.py
_PROTOCOL_BLOCK = LabelProtocol(
    allowed=(LABEL_THINK, LABEL_TOOL, LABEL_APPEND, LABEL_FINISH),
    terminal=frozenset({LABEL_FINISH}),
    intermediate=frozenset({LABEL_THINK, LABEL_APPEND}),
    final=frozenset({LABEL_FINISH}),
    tool_label=LABEL_TOOL,
)
```

`LoopHost.on_intermediate("APPEND")` 动态扩展 block 队列——研究管线核心扩展点。**Chat 不走这套协议**：`labels.py` 的 docstring 明确写「Chat is **not** one of those callers, and neither is anything else running on the chat loop (mastery, reading, …)」，chat 自 `46093e5e`（2026-06-11）起改用原生 tool calling。

### 4.7 deep_question

`ideation → generation` — `agents/question/capability.py:29` + `agents/question/pipeline.py`；支持 mimic source（仿照样题风格出题）与 followup（`agents/question/agents/followup_agent.py`）。产物写进 **workspace 输出目录**：`context.runtime.workspace.output_dir / "question_generation"`（capability 内实测），无 workspace 时才回落 `get_path_service().get_task_workspace(...)`。工具面含 `exec`（不再是 `code_execution`）。

### 4.8 visualize

| 阶段 | 输出 |
|------|------|
| analyzing | 选定 render_type（校验该 visualizer 已安装/启用，否则列可用项） |
| generating | SVG / Chart.js / Mermaid / HTML |
| reviewing | 质量检查 |

关键变化：**generic 路径不再自带 agent 管线**。`VisualizeCapability`（`agents/visualize/capability.py:89`）只做校验 + 最终信封，生成/检索/修复/工具派发全在 chat engine 里，由 loop capability `deeptutor.visualizers.loop_capability:VisualizationLoopCapability`（manifest `visualize.json` 的 `loops.visualization_generation`）承担；visualizer 插件注册在 `visualizers/registry.py`。`render_type` 属于 manim 时走 `_run_manim_path`，委派 `math_animator` 子管线（重依赖，单独分发 `deeptutor-renderer-manim`）。

### 4.9 math_animator

独立 6 stage pipeline（manifest stages 逐项一致）：

`concept_analysis → concept_design → code_generation → code_retry → summary → render_output`

Agent 实现在 `agents/math_animator/agents/`（`concept_analysis_agent.py` `concept_design_agent.py` `code_generator_agent.py` `summary_agent.py` `visual_review_agent.py`，均 `BaseAgent` 子类）。Manim 渲染为 **可选重依赖**；失败时 stage 级 retry 与 `code_retry` 阶段兜底。

### 4.10 mastery_path

- 与 chat 共用 `AgentLoop` 框架；额外由 loop capability `capabilities/mastery/loop.py:43 MasteryLoopCapability` 注入 playbook 与 owned tools
- mastery 工具面（manifest）：`mastery_prepare_lesson` `mastery_status` `mastery_quiz` `mastery_note_explained` `mastery_grade` `mastery_skip_question` `mastery_repair_question` `mastery_defer_objective`；另有条件挂载的 `mastery_topics` / `mastery_sessions` / `mastery_open_session` / `mastery_new_session`（门控 `has_mastery_topics` / `has_mastery_nav`）
- 按 topic type gating（`learning/mastery.py`、`learning/assessment.py`、`learning/grading.py` 复习调度）
- Session 级 `mastery_path_id` 关联；跨 turn 的 **path lease** 由 `LearningTurnAdapter`（`services/session/turns/learning_adapter.py`）与 `runtime/coordination` 的 `TurnLease` 管理

### 4.11 结果信封与核心 API

| 函数 | 文件 | 作用 |
|------|------|------|
| `emit_capability_result` | **`agents/_shared/capability_result.py:21`** | 统一 `RESULT` + `cost_summary` |
| `validate_capability_config` | `runtime/request_contracts.py:191` | `start_turn` 前 config schema 校验 |
| `CapabilityRegistry.get` | `runtime/registry/capability_registry.py:58` | Orchestrator 路由 |
| `builtin_capability_manifest` | `runtime/bootstrap/builtin_capabilities.py:32` | capability 类用它把 manifest + request_schema 拼起来 |

```python
# agents/_shared/capability_result.py:21
async def emit_capability_result(
    stream: StreamBus,
    payload: dict[str, Any],
    *,
    source: str,
    usage: UsageTracker | None = None,
) -> None:
```

`payload` 被就地改写：`usage.summary()` 合并进 `payload["metadata"]["cost_summary"]`，原有 `metadata` 保留。前端与 WS 统一解析 `StreamEventType.RESULT` + `metadata.cost_summary`。

> 旧文档写的 `capabilities/_shared.py` **从未存在**（基线 v1.5.9 的 `capabilities/` 里也没有该文件）——这是文档自身错误，不是源码搬迁。

---

## 第5章：Sandbox 与代码执行

### 5.1 设计原理

| 原理 | 含义 |
|------|------|
| **可用才暴露** | 沙箱不可用时 **不** 向模型注册 schema（避免必败 tool call） |
| **单一执行面** | 旧文档写的「`exec` + `code_execution` 双工具面」**已收敛为一个 `exec`**：`code_execution` 与门控 flag `has_code` 整体下线 |
| **workspace 是执行的一等公民** | 代码跑在 turn 冻结的 workspace 里；产物按 `outputs/<capability>/<session>/<turn>/` 落盘并附着回消息 |
| **产物可附着** | 生成文件 URL 进入 assistant message attachments |

> 证据：`agents/_shared/tool_composition.py:48` 的 `_CONDITIONAL_MOUNT_FLAGS` 里执行类只有一条 —— `"exec": "has_exec"`，且紧跟源码注释「The single execution surface for source code and shell scripts.」基线 `v1.5.9` 同一字典里还有 `"code_execution": "has_code"`（`:56`）。

### 5.2 模块架构

```mermaid
flowchart LR
    subgraph Gate["门控"]
        HE["has_exec<br/>ToolMountFlags:180"]
        AV["exec_capability_available()<br/>services/sandbox/service.py:148"]
        IL["isolation_level()<br/>service.py:99"]
    end
    subgraph Tool["工具面"]
        EX["ExecTool<br/>tools/exec_tool.py:36<br/>tool name exec"]
    end
    subgraph SB["services/sandbox/"]
        SS["SandboxService:33<br/>health + quota"]
        BE["backends.py<br/>RunnerSidecarBackend:74<br/>BwrapBackend:139"]
        AR["artifacts.py:42/100/121<br/>产物快照与收集"]
        Q["quota.py:27 UserExecQuota"]
    end
    subgraph WS["workspace 语义"]
        WRC["WorkspaceRuntimeContext<br/>core/context.py:43"]
        SVCW["ContentWorkspaceService<br/>services/workspace/service.py:323"]
    end
    HE --> EX
    AV --> HE
    IL --> EX
    EX --> SS --> BE
    BE --> AR
    SS --> Q
    SVCW --> WRC
    WRC --> EX
```

`ExecTool`（`tools/exec_tool.py:36`）一个工具同时覆盖「跑源码」和「跑 shell 脚本」：`_LANGUAGES` 支持 `python` / `c` / `cpp`（各自写文件 + 编译命令），`_LANGUAGE_ALIASES` 还接 `py` / `python3` / `c++` / `sh` 等；`_DENY_PATTERNS`（`:19`）拦 `rm -rf`、`dd if=`、`format`、`shutdown`、fork bomb 等；超时默认 30s、上限 300s（`:30-31`）。它 **不再内部调 LLM 生成代码** —— 写代码是模型在 loop 里的事，工具只负责执行。

### 5.3 工具对

> 原节标题保留。旧的「工具对」= `exec` + `code_execution`；**现行只剩一个工具**，本节因此改写成「单工具 + workspace 语义」。

| Tool | 路径 | 挂载标志 |
|------|------|----------|
| `exec` | `tools/exec_tool.py:36`（manifest `core.json` 的 `tools.exec`） | `has_exec` |

**workspace 语义（旧文档完全没有）**：

| 概念 | 位置 | 说明 |
|------|------|------|
| `WorkspaceRuntimeContext` | `core/context.py:43`（frozen dataclass） | `workspace_id` / `root` / `output_dir` / `logical_output_dir`（默认 `outputs`）/ `security_level` / `instructions`；挂在 `context.runtime.workspace`（`:79`） |
| 谁构造 | `services/workspace/service.py:323` | 每 turn 解析 binding → `_ensure_ready` → 算出逻辑输出路径 `outputs/<capability>/<session_id_hash>/<turn_id>` 并 `mkdir` |
| `security_level` 从哪来 | `services/workspace/service.py:116 security_level()` | 现取 sandbox backend：无 backend → `"off"`；`IsolationLevel.SYSTEM` → `"hard"`；否则 `"best_effort"` |
| 隔离等级词汇 | `services/sandbox/spec.py:16 IsolationLevel` | `SYSTEM`（OS 级：container / bubblewrap namespaces）、`APPLICATION`（仅进程内 path + deny 规则）、`OFF` |
| 政策闸门 | 同上 docstring | **shell exec 只对普通用户开放当隔离达到 `SYSTEM`**；`APPLICATION` 是管理员 opt-in；`OFF` 绝不跑不可信代码 |
| 硬约束 | `core/context.py:45-48` 注释 | 物理路径 **只属于运行时**：绝不复制进模型消息、持久化 message metadata 或公开 URL |

`has_exec` 的解析在各 capability 自己手里：chat 走 `agents/loop/pipeline.py:836 has_exec=getattr(self,"_exec_enabled",False)`（由 `:431 _exec_allowed(context)` 决定），research / question 直接 `exec_capability_available()`（`agents/research/pipeline.py:2145`、`agents/question/pipeline.py:1634`）。

### 5.4 执行流

```mermaid
sequenceDiagram
    participant AL as AgentLoop
    participant EX as exec (ExecTool)
    participant SB as SandboxService
    participant BE as Backend (runner / bwrap)
    participant TRM as TurnRuntime

    AL->>EX: execute(language|script, code, stdin…)
    EX->>EX: deny-pattern 校验 + 超时裁剪
    EX->>SB: run(request, user_id)（quota 检查）
    SB->>BE: 在 workspace output_dir 内执行
    BE-->>SB: stdout/stderr + 文件变化
    SB-->>EX: ExecResult（失败也不抛，只报 error）
    EX-->>AL: ToolResult(content, sources=产物 URL)
    AL->>TRM: SOURCES/TOOL_RESULT → artifact_attachments()
    TRM->>TRM: 去重后写进 assistant message attachments
```

产物收集在 `services/sandbox/artifacts.py`：`snapshot_public_artifact_files`（`:73`）、`collect_public_artifacts`（`:100`）、`collect_public_artifact_batch`（`:121`）、`render_artifacts_for_tool`（`:196`）；TurnRuntime 侧由 `services/session/artifact_attachments.py` 把事件里的 URL 收成附件（`turns/executor.py:1149-1152` 去重）。

### 5.5 核心类型与概念对照

| 概念 | 实现 |
|------|------|
| 沙箱不可用 | `has_exec=False` → schema 不注册；`exec_capability_available()`（`services/sandbox/service.py:148`）为 False |
| 隔离强度 | `SandboxService.isolation_level()`（`:99`）→ `IsolationLevel`；无健康 backend 一律 `OFF` |
| 谁生成代码 | **模型自己**（在 loop 里），工具只执行；旧文档说的「`code_execution` 内部 LLM 生成 Python 再 runner 执行」已无对应实现 |
| 产物 URL | `ToolResult.sources` → `artifact_attachments()` → assistant attachments |
| 每用户配额 | `services/sandbox/quota.py:27 UserExecQuota`（`max_concurrent_per_user` / `max_runs_per_minute_per_user`） |
| 容器 / 内核级隔离 | `services/sandbox/backends.py`：`RunnerSidecarBackend`（`:74`）、`BwrapBackend`（`:139`）；配置在 `config.py:42 SandboxSettings` + `build_backend`（`:66`）。部署说明另见 `CONTAINERIZATION.md`（该文件在仓库根，本轮未核对内容） |

### 5.6 与 Codex 对比

| | DeepTutor | Codex |
|---|-----------|-------|
| 执行 | 单一 `exec`（语言 + shell）走可插拔 sandbox backend | unified_exec + Seatbelt |
| 审批 | 产品层 / 部署配置（`IsolationLevel` 决定谁能用 shell） | ExecApproval + Guardian |
| Patch | 无一等 `apply_patch`；workspace 输出目录承担产物面 | 核心工具 |

---

## 第6章：多 Agent 与 BaseAgent

### 6.1 BaseAgent 契约

```33:46:DeepTutor/deeptutor/agents/base_agent.py
class BaseAgent(ABC):
    """
    Unified base class for all module agents.

    This class provides:
    - LLM configuration management (api_key, base_url, model)
    - Agent parameters (temperature, max_tokens) from agents.yaml
    - Prompt loading via PromptManager
    - Unified LLM call interface
    - Token tracking (supports TokenTracker, LLMStats, or singleton tracker)
    - Logging

    Subclasses must implement the `process()` method.
    """
```

`BaseAgent` 在 `agents/base_agent.py:33`，`process()` 抽象方法在 `:770`。token 侧与 `runtime/agentic/usage.py:61` 对接（那里写着「Adapter for `BaseAgent`」），所以 `UsageTracker` 能把子 Agent 的用量并进同一份 `cost_summary`。

提供：LLM 配置、`PromptManager`、流式/非流式 `complete`/`stream_llm`、token 统计、`set_trace_callback`。

### 6.2 BaseAgent API 速查

| 方法 | 作用 |
|------|------|
| `process(*args, **kwargs)` | 子类必须实现的主入口（`base_agent.py:770`） |
| `complete()` / `stream_llm()`（`:519`） | 非流式 / 流式 LLM 调用 |
| `set_trace_callback()`（`:234`） | 将 token/进度写入 `StreamBus` |
| `get_prompt()`（`:699`） | 经 `PromptManager` 加载 YAML |

### 6.3 用于何处

按 HEAD 实测，`BaseAgent` 的活跃使用面已经**明显收窄**——旧的 deep_solve 三 Agent、research 的 stage agents 都不再是 `BaseAgent`：

| 模块 | Agent 类（实测） | 编排方式 |
|------|------------------|----------|
| ~~deep_solve~~ | **无 BaseAgent**；旧 Planner / Solver / Writer 类已从源码删除 | 改为 chat loop + `SolveLoopCapability` 脊柱（见 §4.5） |
| ~~deep_research~~ | **无 BaseAgent** | `ResearchPipeline` + `run_agentic_loop` labeled steps（见 §4.6） |
| visualize（manim 分支） | `AnalysisAgent:13` / `CodeGeneratorAgent:14` / `ReviewAgent:14`（`agents/visualize/agents/`） | stage 管线 |
| math_animator | `ConceptAnalysisAgent:14` / `ConceptDesignAgent:14` / `CodeGeneratorAgent:31` / `SummaryAgent:14` / `VisualReviewAgent:16` | 6 stage 长 pipeline |
| video_lesson | `LessonWriterAgent:57`（`agents/video_lesson/lesson_writer.py`） | 剧本 → Remotion 渲染 |
| question | `FollowupAgent:15` | 追问支路专用 |
| vision_solver | `VisionSolverAgent:19` | 图像解题 |
| notebook | `NotebookSummarizeAgent:13` / `NotebookAnalysisAgent:21` | **注意：这两个不是 `BaseAgent` 子类**，直接用 `services.llm.stream` |
| book | `BookAgent(BaseAgent)`（`book/generation_context.py:59`）→ `SpineAgent:27` / `IdeationAgent:21` / `SourceExplorer:148` / `SpineSynthesizer:83`；`PagePlanner:415` 继承 `SectionArchitect:290` | 多 Agent 编译 |
| co_writer | `EditAgent:102` | 段落协作 |
| context_builder | `_ContextSummaryAgent:262` | 内部摘要专用 |

### 6.4 chat deliberately 不用 BaseAgent 主循环

`chat` 用 `agents/loop/AgentLoop` + **`runtime/agentic/*`** 原语（旧路径 `core/agentic/*` 已删）：

- 需要 narration/finish、settlement、DSML fallback
- 需要与 `dispatch_tool_calls` 深度集成

### 6.5 Team / 书籍引擎（扩展）

`book/`、`co_writer/` 描述的多 Agent 协作：

- 同一进程 asyncio 内顺序/并行多个 `BaseAgent`
- **非** Codex `spawn_agent` 线程隔离；**非** Prime `rlm.run()` 子 Session

```mermaid
graph TB
    subgraph Book["book/ 引擎（类名实测）"]
        A0["SourceExplorer<br/>book/agents/source_explorer.py:148"] --> A1["SpineAgent:27 / SpineSynthesizer:83"]
        A1 --> A2["IdeationAgent:21"]
        A2 --> A3["PagePlanner:415<br/>(SectionArchitect:290)"]
    end
    subgraph CoW["co_writer/"]
        W1["EditAgent<br/>co_writer/edit_agent.py:102"]
    end
```

---

## 第7章：deeptutor 包地图与模块依赖

### 7.1 顶层目录职责

`deeptutor/` 现行 **27** 个包（基线 v1.5.9 为 20 个）。新增 7 个：`modules/`、`notes/`、`reading/`、`textbook_struct/`、`video_learning/`、`visualizers/`、`plugins/`。没有整体删除的顶层包，但包内部大规模搬家（见下表 ★）。

| 包/目录 | 职责 | 关键类型 |
|---------|------|----------|
| **`modules/`** ★ | 声明式模块清单与离线装配 | `catalog.py:25 manifests()`、`lifecycle.py:93 plan / :152 change`、`services.py:9` |
| `runtime/` | Orchestrator、**TurnEngine**、capability 路由、registry、launcher、bootstrap、**`agentic/`（原 `core/agentic/`）**、`stream_bus.py`（原 `core/`）、`coordination/`、`ts_engine/` | `ChatOrchestrator:54`、`TurnEngine:11` |
| `core/` | context、stream、协议、trace —— **已无 `agentic/`、已无 `stream_bus.py`、已无 `i18n.py`** | `UnifiedContext:100`、`TurnCapability:46`、`BaseTool:261` |
| `agents/` | **`loop/`（chat loop 全家）**、`chat/`（capability + pipeline）、research / question / visualize / math_animator / video_lesson / vision_solver / notebook、`base_agent.py` | `AgentLoop:173`、`BaseAgent:33` |
| `capabilities/` | L2 插件 + `prompts/{en,zh}/` + `registry.py`（loop capability 装配） | `registry.py:29 LoopCapabilitySpec`；**无 `_shared.py`** |
| `tools/` | 内置工具实现（**已扁平化**到 `tools/*.py`）；`tools/builtin/` 只剩聚合 `__init__.py` | `builtin_specs.py:44 BUILTIN_TOOL_SPECS` |
| `api/` | FastAPI routers（含 `unified_ws.py`、`modules.py`、`plugins.py`） | WS 入口 |
| `services/llm/` | Provider 抽象、流式、多模态 | `LLMConfig`, DSML |
| `services/memory/` | 三层 memory + `consolidator/` 子包 + `snapshot/` | `MemoryStore:69` |
| `services/session/` | 存储、context、**`turns/` 六个专职服务** | `ContextBuilder:292`、门面 `turn_runtime.py:26` |
| `services/sandbox/` `services/workspace/` ★ | 执行面与内容工作区 | `SandboxService:33`、`IsolationLevel`（`sandbox/spec.py:16`） |
| `services/rag/` | 检索 pipelines（llamaindex / lightrag / lightrag_server / graphrag / pageindex / ima / kiwix） | |
| `services/i18n.py` ★ | 运行时文案 `t()` / `current_language()`（原 `core/i18n.py`） | `services/i18n.py:391` |
| `i18n/` ★ | 元数据与状态文案的 i18n | `metadata_i18n.py:84`、`status_i18n.py:23 StatusI18n` |
| `knowledge/` `skills/` `learning/` | KB / skill 包 / 学习与掌握度 | `KbManifest:114`、`SkillService:220`、`learning/policy.py` |
| `book/` `co_writer/` | 长内容多 Agent | `BookAgent:59`、`EditAgent:102` |
| `reading/` `notes/` `textbook_struct/` `video_learning/` `visualizers/` ★ | 形态专属血肉（阅读材料、笔记、教材结构、视频、可视化插件） | `visualizers/registry.py` |
| `plugins/` ★ | 第三方插件（entry points + manifest + 生命周期），与 `modules/` 是**两套机制** | `plugins/registry.py`、`plugins/manifest.py` |
| `multi_user/` `events/` `partners/` | 鉴权与白名单、内部 EventBus、IM 通道 | |
| `deeptutor_cli/` `web/` `apps/desktop/` `packages/chat-engine/` | 前端与 CLI（后两者为 2026-10 后新增，在仓库顶层不在 `deeptutor/` 内） | |

### 7.2 关键注册与启动链

这是文档此前完全缺位、且**改变了注册方式**的一节。

**清单文件**：`deeptutor/modules/manifests/*.json`，**25 份**。每份 schema_version=1，`id` 必须等于文件名（`catalog.py:25` 加载时校验），并声明：

| 字段 | 含义 |
|------|------|
| `distribution` | 对应 wheel 名；`core.json` 是 `deeptutor`，其余 `deeptutor-<id>` |
| `requires` / `optional` | 模块间依赖（加载时校验目标存在、不许自依赖） |
| `paths` | 该分发拥有的源码路径（`module_for_path()` `:159` 反查归属） |
| `capabilities` / `loops` / `tools` | 贡献项：`class_path` + `order`（+ `manifest`、`validator`、`config_model`、逐项 `requires`） |
| `routes` / `commands` / `navigation` / `services` / `executables` / `requirements` | API 路由、CLI 命令、前端导航项、起停回调、外部依赖 |

加载时做三道一致性检查（`catalog.py:33-52`）：依赖必须存在；贡献项的 `requires` 必须是模块自身 `requires ∪ optional` 的子集；**同一 `(kind, key)` 不许有两个 owner**。也就是说「谁能注册 `rag` 这个工具」是清单层面静态裁决的，不靠 import 顺序。

**三个消费者**：

| 消费者 | 做什么 |
|--------|--------|
| `runtime/bootstrap/builtin_capabilities.py:17` | 把所有 manifest 的 `capabilities` 摊平成 `BUILTIN_CAPABILITY_SPECS`（按 `order` 排序），**只存 class_path，不 import** |
| `capabilities/registry.py:51` | 同样摊平 `loops` → `BUILTIN_LOOP_CAPABILITY_SPECS`（`LoopCapabilitySpec.create()` 才 import，并校验 `extension.name` 与描述符一致，`:38-45`） |
| `tools/builtin_specs.py:44` | 摊平 `tools` → `BUILTIN_TOOL_SPECS`；`ToolRegistry.load_builtins()`（`runtime/registry/tool_registry.py:58`）只把 spec 装进 `_builtin_specs`，实例化推迟到首次 `_load_builtin(name)`（`:63`） |

**运行时开关与离线变更**：`catalog.py:80 source_checkout()` / `:87 state_path()` / `:93 selection()` / `:106 installed()` / `:134 module_enabled()` / `:150 require_module()`；依赖序 `:186 dependency_order()`、反向 `:203 dependents()`、状态列表 `:213 module_statuses()`。`modules/lifecycle.py` 负责 **离线** 增删：`plan(action,name)`（`:93`）先算依赖计划，`change(...)`（`:152`）才动手，全程持 `environment_lease`（`:36`）——serving 进程与 turn 持读租约，改动要排他；docstring 明说「Removing code never removes user data or uninstalls transitive packages」。`modules/services.py:9 module_service_callbacks(action, container)` 按 `dependency_order` 生成 start/stop 回调对（注释解释 BackgroundLeaderSupervisor 会反序停已启动前缀，所以位置必须配对）。前端侧由 `api/routers/modules.py:11 list_modules()` 暴露。

> 与 `plugins/` 的区别：`modules/` 是**官方分发单元**（每份对应一个自己的 wheel，参与打包边界与依赖校验）；`plugins/` 是第三方扩展面（entry points / catalog.json / loader，见 `deeptutor/plugins/`）。`ToolRegistry.load_plugins()`（`:78`）与 `capability_registry` 的外部发现（`capabilities/registry.py:116 _discover_external_loop_capabilities()`）走后者。

注册方式已从「bootstrap 里硬编码一串」换成「**清单声明 + 目录装配**」（下文先讲清单机制，再讲时序）。

**注册与启动时序**（现行实测）：

```mermaid
sequenceDiagram
    participant APP as FastAPI / CLI / 桌面壳
    participant CAT as modules/catalog.py
    participant BOOT as runtime/bootstrap
    participant REG as capabilities/registry.py
    participant TR as ToolRegistry
    participant CR as CapabilityRegistry
    participant TE as TurnEngine
    participant ORCH as ChatOrchestrator

    APP->>CAT: manifests()（读 25 份 json + 校验）
    CAT->>BOOT: BUILTIN_CAPABILITY_SPECS（class_path 字符串）
    CAT->>REG: BUILTIN_LOOP_CAPABILITY_SPECS
    CAT->>TR: load_builtins() ← BUILTIN_TOOL_SPECS
    CR->>CR: :86 逐项 _import_capability_class(class_path)
    APP->>TE: execute(UnifiedContext)
    TE->>ORCH: handle(context)
    ORCH->>CR: get(active_capability or "chat")
```

| 启动钩子 | 文件与行号 |
|----------|------------|
| `manifests()` | `modules/catalog.py:25` |
| `BUILTIN_CAPABILITY_SPECS` | `runtime/bootstrap/builtin_capabilities.py:17`（该文件现仅 48 行） |
| `BUILTIN_TOOL_SPECS` | `tools/builtin_specs.py:44` |
| `ToolRegistry.load_builtins()` | `runtime/registry/tool_registry.py:58` |
| `get_capability_registry()` | `runtime/registry/capability_registry.py:230` |
| `get_turn_runtime_manager()` | `services/session/turn_runtime.py:43`（按 `store_scope(...).cache_key` 缓存单例） |

### 7.3 依赖方向（禁止反向）

```mermaid
graph TD
    API["api/ cli/ partners/ apps/"] --> RT["runtime/"]
    RT --> MOD["modules/（清单）"]
    RT --> CAP["capabilities/"]
    RT --> CORE["core/"]
    CAP --> AG["agents/"]
    AG --> CORE
    AG --> SVC["services/"]
    CAP --> SVC
    CORE --> SVC
    SVC --> DATA["SQLite / files"]
    AG --> TOOLS["tools/"]
```

- `core/` **不** import `agents/` 或 `capabilities/` —— 实测 `grep -rn "from deeptutor.agents|from deeptutor.capabilities" core/` 无命中，不变量成立。
- `services/session/turn_runtime.py` 只剩 55 行门面；**真正的组合根**移到了 `turns/lifecycle.py:34 TurnLifecycle.__init__`（延迟 import `get_session_store` / `get_turn_engine` / `new_worker_id`），`turns/request_preparer.py:189` 也延迟 import `services.workspace.context`。
- `modules/catalog.py` 被 `runtime/bootstrap`、`capabilities/registry`、`tools/builtin_specs` 三处依赖 —— 清单层在依赖图的最底部，这是新架构的锚点。

### 7.4 与 Codex crate 对照

| DeepTutor | Codex |
|-----------|-------|
| `ChatOrchestrator` | `ThreadManager` + routing |
| `TurnRuntimeManager`（门面）+ `TurnEngine` | `SessionIo` + `RolloutRecorder` |
| `agents/loop/AgentLoop`（或 TS chat-engine） | `run_turn` |
| `ContextBuilder` | `compact` + `ContextManager` |
| `StreamEvent` | `EventMsg` |
| `CapabilityRegistry` + `modules/manifests` | skills + collaboration mode |
| `runtime/agentic/run_agentic_loop` + `LabelProtocol` | — |

---

**上一章**: [ARCHITECTURE_PART1.md](./ARCHITECTURE_PART1.md)  
**下一章**: [ARCHITECTURE_PART3.md](./ARCHITECTURE_PART3.md)
