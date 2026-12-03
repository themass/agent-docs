# DeepTutor 架构文档变更对照（2026-08 快照 → 现行 v1.7.4）

- **文档基线（形式）**：tag `v1.5.9` = `37c3db6df7e886aee4f61c97ec5e618b8ab379e8`（2026-08-04，"release: v1.5.9"）——即 README 所称「2026-08 快照」。
- **文档实际描述的代码状态**：介于 `v1.6.0`～`v1.6.3` 之间的**工作树**。文档引用的 `core/agentic/`、`agents/chat/agent_loop.py`、`BaseCapability` 在 `v1.6.4` 的重构中被移动/改名，而文档又引用了 `ima`/`marginnote4`/`course_study`/`plugins` 等 `v1.6.0`+ 才出现的模块——故文档是在 v1.6.3→v1.6.4 边界的同一轮重构**之前**写成、之后从未回填。
- **现行版本**：HEAD = `1284116f92368480aef3a47f91b8df9e9b105062`（2026-11-23；tag `v1.7.4` = 4c1e000d8，2026-11-20，之后 1 个提交 "Add repository code owner"）。任务所称 `v1.7.4-1` 即此「v1.7.4 + 1」。
- **区间规模**：`git log v1.5.9..HEAD` = **2936** 个提交；`deeptutor/` 下 1201 个文件变动，约 +221,194 / −22,306 行。
- **检查日期**：2026-12-03。
- **源码仓库**：`/Users/gqli/work/xuexi/DeepTutor`（只读；基线状态经 `git show <tag>:path` 核对）。

> 阅读顺序：先 §1（基线澄清），再 §2（按主题的变更清单），§3 是**逐条失效点对照表**（可直接据此回填文档），§4 说明仍成立的核心论断，§5 给出重写建议。

---

## 1. 版本与基线说明

| 里程碑 | tag / commit | 日期 | 与文档的关系 |
|--------|--------------|------|--------------|
| 形式基线 | `v1.5.9` / `37c3db6d` | 2026-08-04 | README「2026-08 快照」所指 |
| `core/agentic`→`runtime/agentic`、`core/stream_bus`→`runtime/stream_bus`、`BaseCapability`→`TurnCapability` | `02ba56793`（chore: checkpoint backend stabilization workspace） | 2026-09-01（落在 v1.6.3↔v1.6.4 之间） | **文档失效的起点**：文档引用的这三个路径/类名正是被这次重构移动/改名的 |
| `agents/chat/agent_loop.py` → `agents/loop/` 拆分、`code_execution` 下线、`immersive_watching` 迁移开始 | 主要在 `04040a2c0`（release: v1.6.5） | 2026-09 | chat loop 与工具面再次搬家 |
| 安装/依赖模块化 + `modules/manifests/*.json` 声明式注册 | `fbab59acb`（feat: modularize installation and enforce feature dependency boundaries）→ `v1.7.0` | 2026-10-28 | capability/tool 注册方式换轨 |
| 桌面端 | `a4fa63b6e`（feat(desktop): add Open DeepTutor for macOS）→ `ce4380f3e`（Intel Mac/Windows） | v1.7.1+ | 表现层新增，文档未覆盖 |
| 现行 | HEAD `1284116f`（= v1.7.4 + 1） | 2026-11-23 | 本次核对目标 |

`deeptutor/` 顶层模块树对比（`git ls-tree v1.5.9 deeptutor/` vs `ls deeptutor/`）：

- **基线有、现行仍在**（13 个）：`agents api app book capabilities config core events i18n knowledge learning logging multi_user partners runtime services skills tools utils`。
- **新增（2026-08 后）7 个**：`modules/`、`notes/`、`reading/`、`textbook_struct/`、`video_learning/`、`visualizers/`、`plugins/`。
- **无整体删除的顶层包**，但包**内部**大规模搬迁（见 §3）。

> ⚠️ README 顶部「分析版本：本地 checkout（2026-08 快照）」本身偏旧：文档正文（PART/ENTITY/MODULE）已混入 v1.6.0+ 的模块，却未吸收同版本区间的 v1.6.4/v1.6.5 重构。因此**不能**假设「2026-08 = v1.5.9 一切照旧」——多数结构性失效发生在 9 月初。

---

## 2. 重大变更清单（按主题分组）

格式：**变更内容 ｜ 证据（文件路径 / commit / tag）｜ 影响的旧文档章节**。

### A. 运行时内核搬家（文档最集中的失效源）

1. **`deeptutor/core/agentic/` 整包删除 → `deeptutor/runtime/agentic/`**。`run_agentic_loop` / `LabelProtocol` / `LoopHost` 现于 `runtime/agentic/loop.py:178 / :45 / :84`；`dispatch_tool_calls` / `DispatchOutcome` 现于 `runtime/agentic/tool_dispatch.py:127 / :104`；`UsageTracker` 现于 `runtime/agentic/usage.py`。｜证据：commit `02ba56793`（v1.6.0 仍有 `core/agentic`，v1.6.4 起已无）｜影响：PART1 §8/§11、ENTITY §12.7/§12.11、DESIGN §4、CONTEXT §8、all.md 对应章节。
2. **`deeptutor/core/stream_bus.py` → `deeptutor/runtime/stream_bus.py`**。`class StreamBus` 现于 `runtime/stream_bus.py:32`，`register_bus` 在 `:408`；`core/` 已无该文件。｜证据：commit `02ba56793`｜影响：PART1 §1.2.2/§1.2.4、ENTITY §4/§12.9、DESIGN §1（L5 层）、WALKTHROUGH。
3. **`agents/chat/agent_loop.py` → `agents/loop/agent_loop.py`**：chat loop 拆成独立包 `agents/loop/`（`agent_loop.py`、`pipeline.py`、`loop_host.py`、`loop_state.py`、`prompt_blocks.py`、`context_budget.py`、`reasoning_recovery.py`、`dsml_tool_calls.py`、`native_*.py`、`python_scheduler.py`）。`class AgentLoop` 现于 `agents/loop/agent_loop.py:173`；`agents/chat/` 仅剩 `capability.py`、`agentic_pipeline.py`、`prompts/`。｜证据：`agents/loop` 首现于 `04040a2c0`（v1.6.5）｜影响：PART1 §7、ENTITY §12.5/§12.6、DESIGN §3/§4、MODULE §24、README 心智模型。
4. **`agents/chat/prompt_blocks.py` → `agents/loop/prompt_blocks.py`**：`ChatPromptAssembler` 现为 `LoopPromptAssembler` 的别名（`agents/loop/prompt_blocks.py:331`；类定义 `:43`）。｜影响：PART3 §1.2/§1.4/§1.5、MODULE §14。
5. **`agents/chat/context_budget.py` → `agents/loop/context_budget.py`**：`build_context_budget` 在 `:145`，`_BLOCK_SEGMENTS` 在 `:37`。｜影响：PART1 §6.3、PART3 §3.5。
6. **新增 `runtime/turn_engine.py`（`TurnEngine` / `get_turn_engine`）与 `runtime/capability_routing.py`（`CapabilityRoute`、自动路由）**；`ChatOrchestrator` 仍在 `runtime/orchestrator.py:54`（默认 `cap_name = context.active_capability or "chat"`，见 `:50`）。｜影响：PART1 §3（未提 TurnEngine 这层封装）、新增「自动 capability 路由」文档空白。

### B. 插件与注册机制换轨（双层插件仍在，注册方式变了）

7. **`BaseCapability` → `TurnCapability`**：`core/capability_protocol.py:46` 为 `TurnCapability`；`BaseCapability` 降级为 `__getattr__` 兼容别名（`:85`–`:93`，注释「BaseCapability is deprecated; use TurnCapability. It will be removed in v3.」）。README 已用 TurnCapability，但 PART1/2/3/ENTITY 正文仍写 BaseCapability。｜证据：commit `02ba56793`｜影响：PART1 §5/§1.2.2/§1.2.4、PART2 §4.1、ENTITY §2.5、DESIGN §3。
8. **能力/工具/loop/路由改为声明式模块清单**：新增 `deeptutor/modules/`（`catalog.py`、`lifecycle.py`、`services.py`、`manifests/*.json`；24 份 manifest，每份对应一个独立分发 `deeptutor-<x>`）。`tools/builtin_specs.py` 由 `modules.catalog.manifests()` 生成 `BUILTIN_TOOL_SPECS`。｜证据：commit `fbab59acb` + `v1.7.0`；`modules/manifests/research.json` 中 `deep_research` 的 `class_path = deeptutor.agents.research.capability:DeepResearchCapability`｜影响：PART1 §1.2.5、PART2 §4.2/§7.2（bootstrap 硬注册链描述）。（**更正**：实测 **25 份**，`ls deeptutor/modules/manifests/*.json | wc -l`）
9. **`tools/builtin/` 扁平化**：多数工具模块移到 `deeptutor/tools/*.py`（`rag_tool.py`、`web_search.py`、`web_fetch.py`、`exec_tool.py`、`ask_user.py`、`mastery_tool.py`、`mastery_nav.py`、`list_notebook.py`、`write_note.py`、`question_bank.py`、`research_tools.py`…）。`ReadSkillTool` / `LoadToolsTool` 现于 `tools/builtin/__init__.py:2135 / :2229`（不再是 `tools/builtin/read_skill.py` / `load_tools.py` 单独文件）。｜影响：PART1 §1.2.5、PART2 §1.6/§2.5/§5.3。
10. **`code_execution` 工具整体下线，仅保留 `exec`**：现行 `_CONDITIONAL_MOUNT_FLAGS` 只有 `"exec": "has_exec"`（`agents/_shared/tool_composition.py:48`），无 `code_execution` / `has_code`。｜证据：baseline `v1.5.9` 的 `_CONDITIONAL_MOUNT_FLAGS` 含 `code_execution: has_code`（`:55`/`:56`），v1.6.5 起移除｜影响：PART2 §5.2/§5.3/§5.5「双工具面 exec 与 code_execution」、PART1 §5。
11. **`MAX_PARALLEL_TOOL_CALLS` 8 → 15**：现 `runtime/agentic/tool_dispatch.py:53 = 15`。｜证据：baseline `core/agentic/tool_dispatch.py:43 = 8`｜影响：PART1 §8.1、ENTITY §12.7（均写「上限 8」）。

### C. 学习形态（capability）扩张与重排

12. **新增学习形态**：`immersive_reading`（`capabilities/reading/capability.py`，`name = "immersive_reading"` 见 `:115`）、`video_lesson`（`agents/video_lesson`，manifest `video-lesson.json:15`）、`course_study`、`creator`、`handoff`、`notes`、`partner_authoring`、`partner_group`、`audio_overview`、`setup`、`ima`、`marginnote4`。｜证据：v1.6.0 起陆续出现（`capabilities/ima`、`marginnote4` 首现 v1.6.0；`course_study`、`watching` 首现 v1.6.4）｜影响：MODULE §7/§10/§21、all.md「学习形态」表、DESIGN §3。
13. **`deep_research` / `deep_question` / `visualize` / `math_animator` 不在 `capabilities/` 目录**：其 capability 类经 manifest 指向 `agents/research`、`agents/question`、`agents/visualize`、`agents/math_animator`（`modules/manifests/{research,questions,visualize,renderer-manim}.json`）。`capabilities/solve/`（DeepSolve，`capability.py:62 class DeepSolveCapability(TurnCapability)`）仍在，但**目录名是 `solve` 不是 `deep_solve`**。｜影响：PART2 §4.3/§4.5（写「`capabilities/deep_solve/`」）、ENTITY §12.5。
14. **`immersive_watching` 能力并入 `immersive_reading`**：`capabilities/watching/` 现为**空目录**；`video_lesson` 成为新形态。｜证据：commit `8986c3158`（feat(reading): complete Watching convergence with safe legacy migration #1378）｜影响：MODULE §7「immersive_reading / immersive_watching」、all.md、DEEPTUTOR_DEEP_DIVE。

### D. Memory（L1–L3）——基本成立，细节微调

15. **三层模型仍在**：`services/memory/__init__.py` docstring 仍是「Three-layer memory subsystem（trace L1 / document L2-L3 / consolidator）」；`L3Slot = Literal["recent", "profile", "scope", "preferences"]`（`services/memory/paths.py:57`，与基线 `v1.5.9:…/paths.py:56` 一致）；`MemoryStore` 门面方法 `emit / read_doc / read_raw / read_l3_concat / update_l2 / update_l3 / apply_ops_payload / write_preference` 全在（`services/memory/store.py:77 / 82 / 88 / 94 / 126 / 145 / 166 / 195`）。consolidator 现为子包 `services/memory/consolidator/`。｜影响：基本无需改（见 §4）。
16. **Partner 记忆工具名是 `partner_read` / `partner_memorize`**（`tools/partner_memory.py:27-28`、`:93`、`:133`），并非 PART1 §10.5 所写 `partner_read_memory / partner_write_memory`（后者在基线与现行源码中都不存在）。｜影响：PART1 §10.5。
17. **`DEEPTUTOR_DEEP_DIVE.md` §11–12「双层记忆系统 / MemoryService」对基线即已过期**：`MemoryService` 在 `v1.5.9` 之前就被三层面孔取代（`services/memory/__init__.py` 明说「The v1 two-file `MemoryService` is gone」），现行源码无 `class MemoryService`。｜影响：DEEPTUTOR_DEEP_DIVE §11/§12（该深层旧文档需整体重写）。

### E. 会话/持久化——代际收敛，legacy JSON 退场

18. **legacy JSON `SessionManager` 删除**：baseline 的 `agents/chat/session_manager.py`（`class SessionManager`，legacy `…/chat/chat/sessions.json`）已不存在；现行也无 `UnifiedSessionManager` 类（仅 `services/partners/sessions.py` 有同名异构类）。存储为 `SQLiteSessionStore`（`sqlite_store.py:246`）+ `PocketBaseSessionStore`（`pocketbase_store.py:171`）+ `SessionStoreProtocol`（`protocol.py:159`）。｜影响：PART1 §12.1（双存储代际）、PART3 §5.3（「legacy JSON 与 SQLite 并存」代价）、WALKTHROUGH 调试清单、MODULE §19。
19. **`turn_runtime.py` 变 55 行兼容门面**：`services/session/turn_runtime.py` 现只组合 `TurnRequestPreparer / TurnContextAssembler / LearningTurnAdapter / TurnExecutor / TurnLifecycle / SessionTitleService`（来自 `services/session/turns/`）。原 1200 行类的 `_run_turn`、`_TurnExecution`、`_narration_marker_call_id`、`_assemble_persisted_answer` 分散到 `services/session/_turn_runtime_shared.py`（`_assemble_persisted_answer:103`）与 `services/session/turns/executor.py`（`:164`）。｜影响：PART1 §4.2（引 `turn_runtime.py:603-619`、`:77-108` 具体行号）、ENTITY §12.2（「`_run_turn` 阶段表（L1199+）」）。
20. **Store 方法名对不上**：ENTITY §12.10 的 `insert_message`、`list_messages_for_context` 均不存在；实际是 `add_message`（`sqlite_store.py:2178`、`protocol.py:143`）与 `get_messages_for_context`（`sqlite_store.py:2965`、`protocol.py:237`）。turn 生命周期主用 `begin_turn` / `transition_turn`（`protocol.py:96 / :116`），`create_turn` 为薄封装（`sqlite_store.py:1593`）。｜影响：ENTITY §12.10、PART1 §1.2.4。

### F. 表现层 / 前端 / SDK 新增面

21. **桌面端 + TypeScript 引擎**：新增 `apps/desktop/`（Open DeepTutor，macOS/Intel/Windows）、`packages/chat-engine/`（TS 引擎）、`deeptutor/runtime/ts_engine/`。文档「七层架构」L7 表现层只列 Web / CLI / SDK / Partners。｜证据：commit `a4fa63b6e`、`ce4380f3e`（v1.7.1+）；`apps/` 在 baseline 不存在｜影响：DESIGN §1、PART1 §1.2.1/§1.2.2。
22. **`core/i18n.py` 移除**（基线有），i18n 迁到 `deeptutor/i18n/`（`metadata_i18n.py`、`status_i18n.py`）+ `services/i18n.py`。｜影响：PART3 §1.7。
23. **`deeptutor/app.py` → `deeptutor/app/` 包**；`DeepTutorApp` 在 `app/facade.py:57`（基线即已是包 `app/facade.py:56`——文档写 `deeptutor/app.py` 一直不准）。｜影响：PART1 §1.2.2/§2.1、PART2 §7.1。

---

## 3. 文档失效点清单

> 「旧说法」取自文档原文；「现行事实」与证据均基于 HEAD `1284116f`。证据行号为现行源码 `file:line`。

| # | 旧文档位置（文件+章节） | 旧说法 | 现行事实 | 源码证据 |
|---|--------------------------|--------|----------|----------|
| 1 | PART1 §11 / ENTITY §12.11 / DESIGN §4 | `run_agentic_loop`、`LabelProtocol`、`LoopHost` 在 `core/agentic/loop.py` | 移到 `runtime/agentic/loop.py`（`core/agentic/` 已删） | `runtime/agentic/loop.py:178`（run_agentic_loop）、`:45`（LabelProtocol）、`:84`（LoopHost） |
| 2 | PART1 §8 / ENTITY §12.7 | `dispatch_tool_calls`、`DispatchOutcome` 在 `core/agentic/tool_dispatch.py` | 移到 `runtime/agentic/tool_dispatch.py` | `runtime/agentic/tool_dispatch.py:127`、`:104` |
| 3 | PART3 §3.3 | `UsageTracker` 在 `core/agentic/usage.py` | 移到 `runtime/agentic/usage.py` | `runtime/agentic/usage.py` 存在；`git ls-tree v1.5.9 deeptutor/core/` 有 `agentic`，现行无 |
| 4 | PART1 §1.2.2/§1.2.4 / ENTITY §4、§12.9 | `StreamBus`、`register_bus` 在 `core/stream_bus.py` | 移到 `runtime/stream_bus.py`；`core/` 无此文件 | `runtime/stream_bus.py:32`（class StreamBus）、`:408`（register_bus） |
| 5 | PART1 §7 / ENTITY §12.6 / README 心智模型 | `class AgentLoop` 在 `agents/chat/agent_loop.py` | 移到 `agents/loop/agent_loop.py`（独立 loop 包） | `agents/loop/agent_loop.py:173`；`ls deeptutor/agents/chat/` 无 `agent_loop.py` |
| 6 | PART3 §1.4 / MODULE §14 | `ChatPromptAssembler` 在 `agents/chat/prompt_blocks.py` | 移到 `agents/loop/prompt_blocks.py`；`ChatPromptAssembler = LoopPromptAssembler` 别名 | `agents/loop/prompt_blocks.py:331`（别名）、`:43`（class LoopPromptAssembler） |
| 7 | PART3 §3.5 / PART1 §6.3 | `build_context_budget` 在 `agents/chat/context_budget.py` | 移到 `agents/loop/context_budget.py` | `agents/loop/context_budget.py:145`（build_context_budget）、`:37`（_BLOCK_SEGMENTS） |
| 8 | PART1 §1.2.2/§5 / PART2 §4.1 / ENTITY §2.5 / DESIGN §3 | 抽象 L2 基类 `BaseCapability`（`core/capability_protocol.py`） | 改名 `TurnCapability`；`BaseCapability` 为弃用别名（v3 将删） | `core/capability_protocol.py:46`（TurnCapability）、`:85`–`:93`（兼容别名） |
| 9 | PART1 §8.1 / ENTITY §12.7 | 并行工具上限 `MAX_PARALLEL_TOOL_CALLS = 8` | 现为 **15** | `runtime/agentic/tool_dispatch.py:53`（baseline `v1.5.9:core/agentic/tool_dispatch.py:43` = 8） |
| 10 | PART1 §1.2.5 / PART2 §4.2、§7.2 | capability/tool 由 `runtime/bootstrap/builtin_capabilities.py` 硬注册 | 改为 `modules/manifests/*.json` 声明 + `modules/catalog.py` 装配；`tools/builtin_specs.py` 读清单 | `modules/catalog.py`（manifests()）、`modules/manifests/research.json`、`tools/builtin_specs.py` |
| 11 | PART1 §1.2.5 / PART2 §1.6/§1.8 | `RagTool` 在 `tools/builtin/rag.py` | 无该文件；RAG 工具面在 `tools/rag_tool.py`（+ `tools/builtin/__init__.py` 包装） | `deeptutor/tools/rag_tool.py` 存在；`ls deeptutor/tools/builtin/` 只有 `__init__.py` |
| 12 | PART2 §5.2/§5.3/§5.5 / PART1 §5 | 双工具面 `exec`（`tools/builtin/exec.py`）与 `code_execution`（`tools/builtin/code_execution.py`），flag `has_exec`/`has_code` | 仅 `exec`（`tools/exec_tool.py`）；`code_execution` 与 `has_code` 已下线 | `agents/_shared/tool_composition.py:48`（只有 `exec: has_exec`）；baseline 同文件 `:56` 有 `code_execution: has_code` |
| 13 | PART2 §2.5/§2.6 | `ReadSkillTool`=`tools/builtin/read_skill.py`；`LoadToolsTool`=`tools/builtin/load_tools.py`；挂载 `"load_tools": "has_skills"` | 两类现于 `tools/builtin/__init__.py`；flag 改 `"load_tools": "has_deferred_tools"` | `tools/builtin/__init__.py:2135`、`:2229`；`tool_composition.py:65` |
| 14 | PART2 §4.3/§4.5 | 「`deep_solve` Capability 类在 `capabilities/deep_solve/`」；research/visualize/question 类均在 `capabilities/` | 目录名是 `capabilities/solve/`；research/question/visualize/math_animator 类在 `agents/*`，经 manifest 注册 | `capabilities/solve/capability.py:62`；`modules/manifests/{research,questions,visualize,renderer-manim}.json` |
| 15 | MODULE §7 / all.md | 学习形态含 `immersive_watching`（`capabilities/watching` + `video_learning`） | `immersive_watching` 并入 `immersive_reading`；新形态为 `video_lesson` | `capabilities/reading/capability.py:115`；`ls deeptutor/capabilities/watching/` 为空；commit `8986c3158` |
| 16 | PART1 §10.5 | Partner 记忆工具 `partner_read_memory` / `partner_write_memory` | 实为 `partner_read` / `partner_memorize` | `tools/partner_memory.py:27-28`、`:93`、`:133` |
| 17 | PART1 §12.1 / PART3 §5.3 / MODULE §19 | 双存储代际：legacy `SessionManager`(JSON) 与 `UnifiedSessionManager`(SQLite) 并存 | legacy JSON `SessionManager` 已删；无 `UnifiedSessionManager`；仅 SQLite + PocketBase + Protocol | `sqlite_store.py:246`、`pocketbase_store.py:171`、`protocol.py:159`；`deeptutor/agents/chat/session_manager.py` 不存在（baseline 有） |
| 18 | PART1 §4.2 / ENTITY §12.2 | `TurnRuntimeManager` + `_TurnExecution` + `_run_turn`(L1199+) + `_narration_marker_call_id` 均在 `turn_runtime.py`（含具体行号） | `turn_runtime.py` 变 55 行门面；逻辑拆到 `turns/` 与 `_turn_runtime_shared.py` | `services/session/turn_runtime.py`（全文 55 行）；`_turn_runtime_shared.py:103`；`turns/executor.py:164` |
| 19 | ENTITY §12.10 / PART1 §1.2.4 | `SQLiteSessionStore.insert_message` / `list_messages_for_context` | 实为 `add_message` / `get_messages_for_context`；turn 主用 `begin_turn`/`transition_turn` | `sqlite_store.py:2178`（add_message）、`:2965`（get_messages_for_context）、`:1573`（begin_turn）；`protocol.py:143/237/96/116` |
| 20 | PART3 §1.7 | UI/API i18n 在 `core/i18n.py` | `core/i18n.py` 已删；迁 `deeptutor/i18n/` + `services/i18n.py` | 现行无 `deeptutor/core/i18n.py`（`git ls-tree v1.5.9 deeptutor/core/` 有）；`deeptutor/i18n/{metadata_i18n,status_i18n}.py` |
| 21 | PART1 §1.2.2/§2.1 / PART2 §7.1 | SDK 入口 `deeptutor/app.py` 的 `DeepTutorApp` | `deeptutor/app/` 包；`DeepTutorApp` 在 `app/facade.py` | `deeptutor/app/facade.py:57`（baseline 同为 `app/facade.py:56`） |
| 22 | PART2 §4.11 / WALKTHROUGH F.3 | `emit_capability_result` 在 `capabilities/_shared.py` | 在 `agents/_shared/capability_result.py`（`capabilities/_shared.py` 从未存在） | `agents/_shared/capability_result.py`（`def emit_capability_result`）；`git ls-tree v1.5.9 deeptutor/capabilities/` 无 `_shared.py` |
| 23 | PART2 §3.3 | `McpToolAdapter` 在 `services/mcp/` | 该名字未出现在 `services/mcp/`（需复核适配层实际命名） | 未验证：`grep -r "McpToolAdapter" deeptutor/services/mcp/` 无命中 | —— **已可关闭**：现行名是 **`MCPToolAdapter`**（`services/mcp/manager.py:105` `class MCPToolAdapter(BaseTool)`），只是大小写；`grep McpToolAdapter` 0 命中不代表适配层不存在。

> 备注（核对后**仍成立**、未列为失效点）：`StreamEventType` 的 15 个枚举值与 ENTITY §2.3 清单逐项一致（`core/stream.py:17-33`）；`seq` 由 TRM 赋值的语义成立，只是赋值点随 turn 拆分移位。

---

## 4. 文档仍然成立的部分（简要）

以下核心论断在 HEAD 经源码核对**依旧成立**，回填时保留：

- **单条运行路径与双层插件**：`start_turn → TurnRuntime(门面) → ChatOrchestrator.handle → Capability → AgentLoop / run_agentic_loop → StreamEvent → turn_events + messages`。`ChatOrchestrator`（`runtime/orchestrator.py:54`）仍是薄路由，默认 `chat`（`:50`）。Tool / Capability 正交仍成立（`core/tool_protocol.py` 的 `BaseTool`/`ToolDefinition:78`/`ToolResult:167`，`core/capability_protocol.py`）。
- **AgentLoop narration / finish + settlement 语义**：`MAX_SETTLEMENT_ROUNDS = 3`（`agents/loop/agent_loop.py:104`）；narration≠answer、`call_role`、DSML `answer_visible` 例外逻辑保留（实现随 loop 迁移）。 —— **此行作废（本轮推翻）**：commit `541b7f4f1`（2026-09-11）已把该语义**反转**，现行判据是 `ANSWER_BEARING_CALL_KINDS = {llm_final_response, agent_loop_round}`（`core/trace.py:17`），`answer_visible` 恒 `True`（`agent_loop.py:1254`）。详见文末「复核更正」第 1 条。
- **`StreamEvent` / `StreamEventType`**：`core/stream.py:17-33` 的 15 种事件枚举与 ENTITY §2.3 一字不差；`StreamEvent` 字段（`type/source/stage/content/metadata/session_id/turn_id/seq/timestamp`）不变（`:38`）。
- **`UnifiedContext` 核心字段**：`session_id / user_message / conversation_history / enabled_tools / allowed_builtin_tools / active_capability / knowledge_bases / attachments / config_overrides / language / memory_context / persona_context / skills_manifest / source_manifest / metadata` 全在（`core/context.py:45-65`）。新增字段见 §5-10。
- **Memory L1–L3 三层模型**：trace / document / consolidator + `MemoryStore` 门面方法齐全（见 §2-D）；L3 四槽 `recent/profile/scope/preferences` 与基线一致；「可编辑 Markdown + 脚注」契约不变。
- **第二引擎 `run_agentic_loop` + `LabelProtocol` + `LoopHost`**：机制不变，只是从 `core/agentic/` 搬到 `runtime/agentic/`。
- **工具条件挂载**：`agents/_shared/tool_composition.py` 的 `compose_enabled_tools`（`:192`）、`ToolMountFlags`（`:163`）、`_CONDITIONAL_MOUNT_FLAGS`（`:48`）仍在；`rag→has_kb`、`read_memory→has_memory`、`read_skill→has_skills`、`read_source→has_sources`、`exec→has_exec` 语义不变。
- **ContextBuilder 预算比例制**：`history_budget_ratio = 0.35`（`services/session/context_builder.py:302`）不变；`build()` 在 `:629`；水位线 / 分支安全 / 抗漂移算法保留。
- **多用户权限单点在 `start_turn`**：`multi_user/{context,model_access,tool_access,personal_models}.py` 均在；`get_current_user` context-var 模型不变。
- **持久化四概念（sessions / messages / turns / turn_events）+ 消息分支 `parent_message_id`**：schema 与 ER 概念成立（仅方法名见失效点 #19）。
- **RAG 多后端可插拔**：`services/rag/pipelines/` 仍在，含 `llamaindex`、`lightrag`、`lightrag_server`、`graphrag`、`pageindex`、`ima`、`kiwix`（MODULE §12 的 pipeline 列表方向正确）。
- **i18n prompts `en/zh` 目录**：`capabilities/prompts/{en,zh}`、`agents/chat/prompts/{en,zh}` 仍在。

---

## 5. 建议（哪些章节需要重写 / 补充）

**必须重写（结构性失效）**

1. **PART1 §1.2（分层图 + 目录树 + classDiagram）**：所有 `core/agentic/*`、`core/stream_bus.py`、`agents/chat/agent_loop.py` 的 `source:` 标注须改到 `runtime/agentic/*`、`runtime/stream_bus.py`、`agents/loop/*`；`BaseCapability`→`TurnCapability`；目录树补 `modules/ notes/ reading/ textbook_struct/ video_learning/ visualizers/ plugins/`。
2. **PART1 §4 / ENTITY §12.2（TurnRuntimeManager）**：改述为「55 行门面 + `services/session/turns/` 六个专职服务（RequestPreparer / ContextAssembler / LearningAdapter / Executor / Lifecycle / TitleService）」；删除失效的具体行号引用；narration 过滤改引 `_turn_runtime_shared.py` 与 `turns/executor.py`。
3. **PART2 §4（Capability 管线）+ §7（包地图）**：改用「`modules/manifests/*.json` 声明 + `modules/catalog.py` 装配」叙事；明确 research / question / visualize / math_animator 的 capability 类在 `agents/*`；`capabilities/deep_solve/`→`capabilities/solve/`；并行上限 8→15。
4. **PART2 §5（Sandbox）**：删 `code_execution`，改述为「单一 `exec` 执行面」；补 workspace 语义（`core/context.py` 的 `WorkspaceRuntimeContext`、`security_level`）。
5. **ENTITY §12.10 / PART1 §12.1（持久化）**：删 legacy `SessionManager` / `UnifiedSessionManager`；方法名 `insert_message`→`add_message`、`list_messages_for_context`→`get_messages_for_context`，补 `begin_turn` / `transition_turn` / `get_events`。

**需更新（新增面）**

6. **MODULE §7（reading / watching）+ §10（course_study）+ §21（外部连接器）**：`immersive_watching`→已并入 `immersive_reading`；补 `video_lesson`、`audio_overview`、`creator`、`handoff`、`notes`、`partner_group`、`ima` / `marginnote4`。
7. **DESIGN §1（七层 L7 表现层）+ PART1 §1.2.1**：补桌面端（`apps/desktop/`）与 TypeScript 引擎（`packages/chat-engine/`、`runtime/ts_engine/`）——七层的「表现层」已不止 Web/CLI/SDK/Partners。
8. **PART3 §1.7（i18n）**：`core/i18n.py`→`deeptutor/i18n/` + `services/i18n.py`。
9. **PART3 §5.3（代价表）**：删除「双 Session 存储 legacy JSON」一条（已收敛）；「无统一事件溯源」仍需复核。

**需补充（不失效但文档缺）**

10. **`UnifiedContext` 新字段**：`learning_journal_context`、`sidebar_context`、`runtime`（`TurnRuntimeContext` / `WorkspaceRuntimeContext`）、`interaction`、`capability_output`、`extension_state`（`core/context.py:56-64`）——补进 ENTITY §2.1 / PART1 §1.2.3。（**行号更正**：字段声明在 **`:155-163`**；`:43/:59/:83/:91` 是 `WorkspaceRuntimeContext / TurnRuntimeContext / InteractionState / CapabilityOutput` 四个类的定义处）
11. **`modules/` 机制专节**：建议在 PART2 §7 新增「模块化清单与分发（`deeptutor-<x>`）」小节，说明 `catalog.py` / `lifecycle.py` / `services.py` 与 24 份 manifest 如何同时驱动打包、运行时装配与前端导航。
12. **自动 capability 路由**：`runtime/capability_routing.py`（`CapabilityRoute`、`route_explicit_quiz_request`、`auto_routed`）与 `runtime/turn_engine.py`（`TurnEngine`）在文档中完全缺位，建议在 PART1 §3 补一节。

**整体作废**

13. **`DEEPTUTOR_DEEP_DIVE.md` §11–12（双层记忆 / `MemoryService` / SOUL.md / TutorBot Agent Loop 手写实现）与 §8（BaseAgent 完整实现）**：早于基线即过期（`MemoryService` 在 v1.5.9 前已被三层面孔取代；源码无 `class MemoryService`）。建议整节标注「历史草案，非现行实现」，或重写为 `services/memory/`（L1–L3 + consolidator 子包）的真实结构。

**一致性小修**

14. **README 顶部**：把「分析版本：本地 checkout（2026-08 快照）」改为「基线 v1.5.9（2026-08）· 现行核对 v1.7.4（2026-11）」，并在索引表指向本文件。
15. **Partner 记忆工具名**（PART1 §10.5）：`partner_read_memory` / `partner_write_memory` → `partner_read` / `partner_memorize`。
16. **diagrams/**：`deeptutor-agent-loop.*`、`deeptutor-compaction.*`、`deeptutor-context-projection.*` 等 workflow/dataflow 源 JSON 内的文件锚点需与 §3 表同步（本轮未逐个核对 diagram 内容——**未验证**）。（**此项不成立**：8 个非 visual-check 的 diagram JSON 里 `.py` 锚点 **0 命中**，实测过；真正漂移在图的概念层——缺 TurnEngine / turn lease / manifest 注册面）

---

*本对照基于 `v1.5.9` → `1284116f`（v1.7.4+1）逐文件核对；标「未验证」或「置信度中」处需二次确认。源码仓库全程只读，基线经 `git show <tag>:path` 比对。*

---

## 复核更正（2026-12-03 · 就地重写落地时的实测）

> 重写 agent 按约定没改本文（本文是工作清单），把它撞出的错误单列在报告里。下面每条我都**独立重测**过；其中第 6、7 条纠正的是 **agent 自己**。

### 1. `narration ≠ answer` 的语义已被**反转**——本文 §4「仍然成立」里那条作废

- **实测**：commit `541b7f4f1`（2026-09-11 `feat(chat): let a turn read as a running account instead of an answer`）是 HEAD 的祖先（`git merge-base --is-ancestor` = 真）。现行判据是 `ANSWER_BEARING_CALL_KINDS = frozenset({"llm_final_response","agent_loop_round"})`，前端 `web/lib/stream.ts:23` 镜像同一集合，`tests/core/test_answer_call_kinds.py` 把两份钉在一起；`answer_visible` 恒 `True`（`agents/loop/agent_loop.py:1254`）。
- **影响**：本文 §4 那条「narration≠answer、`call_role`、DSML `answer_visible` 例外逻辑保留」**不成立**，已在原行就地标废。它牵动 PART3 §3、ENTITY §12.6、CONTEXT §5、DESIGN 第 5 步。

### 2. manifest 份数：**25**，不是 24

`ls deeptutor/modules/manifests/*.json | wc -l` = 25。已在 §2-B 原行标注。

### 3. `UnifiedContext` 字段行号：`:155-163`，不是 `:56-64`

`core/context.py:100` 是 `class UnifiedContext:`；字段声明在 `:155-163`（`learning_journal_context / persona_context / sidebar_context / skills_manifest / source_manifest / runtime / interaction / capability_output / extension_state`）。`:43/:59/:83/:91` 是 `WorkspaceRuntimeContext / TurnRuntimeContext / InteractionState / CapabilityOutput` 四个**类定义**。

### 4. §3 row 23（`McpToolAdapter`）可关闭

现行名是 **`MCPToolAdapter`**（`services/mcp/manager.py:105` `class MCPToolAdapter(BaseTool)`）。`grep McpToolAdapter` 0 命中只是**大小写**问题，不代表适配层不存在——原行标「未验证」是这条 grep 造成的。

### 5. §5-16（diagrams 文件锚点需同步）**不成立**

8 个非 visual-check 的 diagram JSON 里 `.py` 锚点 **0 命中**（逐个 grep 实测）。真正的漂移在图的概念层：仍是 `Orchestrator + AgentLoop` 单层，缺 `TurnEngine` / turn lease / `modules/manifests` 注册面。

### 6. agent 写进正文的锚点差一行：`trace.py:16` → 应为 `:17`

实测 `ANSWER_BEARING_CALL_KINDS` 的声明在 **`core/trace.py:17`**；`:16` 是它上面的注释行（`# message body — the failure is invisible…`）。agent 把它写进了 4 个文件，本轮已由我改回 `:17`（`ARCHITECTURE_PART3 / CONTEXT_AND_PROJECTION / CORE_RUNTIME_WALKTHROUGH / ENTITY_AND_SEQUENCES` 各 1 处，备份 `/tmp/dt_anch/`）。**方法论**：引常量必须用 `grep -n '^NAME'` 取声明行，不要用「附近上下文的首行」。

### 7. `mastery_path` 的 tools_used：**19 项，其中 16 个是 `mastery_*`**

`modules/manifests/mastery.json` → `/capabilities/mastery_path/manifest/tools_used` = **19** 项：16 个 `mastery_*` 加 `rag` / `read_source` / `ask_user`。所以「17」是错数，agent 报的「16 个 mastery_*」对，但它没说明总数 19——两个口径都要写清，否则下次又会当成矛盾。

### 8. agent 报告里「§3 表 row 23 需复核适配层实际命名」的措辞

不是「适配层可能不存在」，是命名大小写。关闭时应写「已确认 = `MCPToolAdapter`」，别写成「未找到」。

### 9. `all.md`（3070 行）里失效 token 的**精确**计数

按纪律未改 `all.md`，但 agent 报告里「6 处失效 token（5 个名字）」不准，实测如下（`re.findall` 逐词）：

| token | `all.md` 命中 |
|---|---|
| `code_execution` | **3** |
| `MAX_PARALLEL_TOOL_CALLS` | **1** |
| `BaseCapability` | **2** |
| `capabilities/_shared.py` | **0** |
| `SessionManager` | **0** |

合计 **6 次命中，但只有 3 个名字真的出现**——`capabilities/_shared.py` 与 `SessionManager` 在 `all.md` 里根本不存在。所以「5 个失效名」是错的，「6 处命中」碰巧对上了总数。`all.md` 也**没有源码基线行**。后续要么按本轮 PART* 重新拼接，要么在 README 明确它已降级为非现行。

### 10. `lifecycle.py:700-715` 是**对的**——我一度误判它越界（记录以免有人去「修」一个正确的锚点）

`CONTEXT_AND_PROJECTION.md:84`、`ENTITY_AND_SEQUENCES.md:634/:872` 引的 `services/session/turns/lifecycle.py:700-715` 我实测**成立**：该文件 `:707` 正是 `current.next_seq += 1`。
**我此前判它「越界」是自己查错了文件**——我 grep 的是 `deeptutor/modules/lifecycle.py`（**283 行**），而文档引的是 `deeptutor/services/session/turns/lifecycle.py`（**707+ 行**）。两个文件同名不同路径。**教训**：核对 `file:line` 前先确认路径唯一，`lifecycle.py` / `turn.rs` 这类裸名在本仓有多个同名文件。

### 11. `turns/executor.py:1143` 引的是**调用点**，不是 `assistant_content_offset` 的赋值处

实测 `:1143` = `_stamp_content_offset(payload_event, _persisted_answer)`（调用），该函数不在 `executor.py` 内定义。`assistant_content_offset` 的**写入**在 `services/session/_turn_runtime_shared.py:295-297`：

```
295:    if anchors_layout and "assistant_content_offset" not in metadata:
297:        metadata["assistant_content_offset"] = len(content)
```

所以 §5-9 判定「现在能重放答案正文」成立，但若读者按 `executor.py:1143` 去找赋值会扑空。正文里 mermaid 把它当调用点画是对的；要补的是**赋值锚点**。
