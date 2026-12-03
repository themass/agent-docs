# crewAI 架构文档变更对照（基线 v0.100+ → 现行 1.15.x）

| 项 | 值 |
|----|-----|
| 名义基线（文档自称） | tag `0.100.0` = `c310044bec6df4978e28ee26de8a81eafecb5ab3`（2025-01-28） |
| 实际基线 A（ANALYSIS_SUMMARY 日期 2026-04-28） | `d9046b98d`（bump to 1.14.3，2026-04-25）/ 次日 `2c0323c3f`（1.14.4） |
| 实际基线 B（正文修订日期 2026-07-19/20） | tag `1.15.5` = `ce739e28c`（2026-07-20） |
| 现行 HEAD（2026-12-03 复核） | `83d7407aa` = `git describe` **`1.15.39-1-g83d7407aa`**，分支 `main`，工作树 **clean**；父提交 `adb4aba6b` 为 v1.15.39 快照（2026-11-08）。本文所有 `file:line` 均取自该树 |
| 检查日期 | 2026-12-03 |
| 源码仓库 | `/Users/gqli/work/deepagents/crewAI/`（只读核查，未做任何 checkout/修改） |

> ⚠️ 关于此前那条脏数据（**2026-12-03 复核后状态已变**）：曾有一个本地提交 `f917acbad`（message `111111`）把这套分析文档复制进 `crewAI/docs/`，并顺手把 `lib/crewai/src/crewai/crew.py:1006` 从 `def kickoff(` 改成 `def   kickoff(`（多余空格）。**当前 checkout 已不在该提交上**：`git rev-parse HEAD` = `83d7407aa`、工作树 clean，`awk 'NR==1006'` 读回的是干净的 `def kickoff(`，`grep -n 'def  \+kickoff('` 零命中。
>
> 污染对象的现状（`git merge-base --is-ancestor` 逐个探 branch 与 stash 的三个父位，未做任何改动）：
>
> | 对象 | 谁还保着它 |
> |---|---|
> | `f917acbad`（`111111`，含 `crew.py:1006` 空格污染 + 文档副本） | **无人保** —— 不在任何分支、也不在任何 stash 的 `self/^1/^2` 链上，已不可达（下次 `gc` 会被回收） |
> | `a82ac951d`（`111111`；**不是** `f917acbad` 的祖先——两者平行：前者父提交 `97bbfb648`，后者父提交 `83d7407aa`，`git merge-base --is-ancestor` 判否。同一污染模式在两个不同基线上各做过一次） | 仅 `stash@{0}^1` |
> | `3d5890896`（`index on main: a82ac951d 111111`，即 stash 的 index 提交） | 仅 `stash@{0}^2` |
>
> 也就是后两个都靠 `stash@{0}` 一条吊着。`git stash list` 共 **8 条 autostash**，`stash@{0}` 是**最新**的一条（2026-11-09），最早一条 `stash@{7}` 为 2026-09-29；`stash@{0}` 的内容是把 `docs/zh-CN/**` 等 **28898 个文件整体删除**（`git stash show --stat` 只报删除）。那份 zh-CN 上游文档已另存到本目录 [`zh-CN-upstream/`](./zh-CN-upstream/)，所以清空 stash 不会丢分析资产（清 stash 需你本人执行，本次未动）。
>
> 
> ⚠️ 顺带一条会影响基线定位的坑：`f917acbad` 的 **author date = 2026-09-06，而它的父提交 `83d7407aa` author date = 2026-11-08**（两者 commit date 都是 2026-11-09）。也就是说作者日期比自己的父提交还早两个月——用 `git log --before=…` 挑基线会在该仓库上挑错位置，必须用 `--ancestry-path` / 显式 rev 而不是日期。
> **对本文结论的影响：无。** `git show --stat f917acbad -- 'lib/crewai/src/crewai/memory*'` 为空——污染提交从未触碰记忆子系统源码，只改了 `crew.py:1006` 的空格与 `docs/` 副本；而 `crew.py` 里被引用的记忆锚点（`:258-270`、`:666-701`、`:1709`、`:1818-1830`、`:1917-1946`、`:2423-2425`）都不在第 1006 行附近。故 §0.10 / §7 / CORE_ENTITIES §3.8 的行号在「当前干净树」与「旧的污染树」上完全一致。

---

## 1. 版本与基线说明

### 1.1 「v0.100+」这个基线标签本身就不成立

`ANALYSIS_SUMMARY.md:8` 写「源码版本: CrewAI v0.100+」，但 `0.100.0` 的真实日期是 **2025-01-28**，与文档标注的分析时间 **2026-04-28** 相差约 15 个月。两者对不上，且文档正文引用了大量 0.100.x 里根本不存在的文件：

| 文档引用的文件 | 在 `0.100.0` 是否存在 |
|---|---|
| `lib/crewai/src/crewai/` 整个 monorepo 布局 | ❌ 当时包在仓库根 `src/crewai/`（`git ls-tree --name-only c310044be src/crewai/`） |
| `agent/core.py` | ❌ 当时只有单文件 `agent.py` |
| `memory/unified_memory.py`、`memory/recall_flow.py` | ❌ 当时是 `memory/memory.py` + `memory/{contextual,entity,long_term,short_term,user}/` |
| `skills/loader.py` | ❌ Skills 子系统 2026-03-24 才出现（`555ee462a`） |
| `mcp/` | ❌ 2025-11-06 才成为一等公民（`6f36d7003`，v1.4.0） |
| `hooks/`、`state/`（checkpoint）、`events/`、`rag/`、`a2a/`、`llms/`、`auth/`、`experimental/` | ❌ 全部晚于 0.100.x |
| `translations/en.json` 的 `memory` / `reasoning` / `planning` 分组 | ❌ 当时只有 `errors`/`hierarchical_manager_agent`/`slices`/`tools` 四个顶层键 |

**结论**：文档正文（`CREWAI_ARCHITECTURE_ANALYSIS.md` 版本 2.7 / 2026-07-20、`CREWAI_CORE_ENTITIES.md` 版本 1.6 / 2026-07-19）实际对齐的是 **1.15.5 时代**；只有 `ANALYSIS_SUMMARY.md` 与 `CREWAI_RUNTIME_PROMPTS_ZH.md`（尾注「最后更新 2026-04-28 / 参考源码 CrewAI v0.100+」）还挂着 0.100 标签。因此本对照表**同时**给出两条基线：

- **结构级基线**：`0.100.0`（`c310044be`，175 个 `.py` 文件）→ 用于说明「包布局/模块增删」；
- **论断级基线**：`1.15.5`（`ce739e28c`，259 commits / 178 文件变更 → HEAD）→ 用于核查「文档正文里具体哪句话已经过期」。

### 1.2 规模变化

| 指标 | 0.100.0 | HEAD (1.15.39+) |
|---|---|---|
| `crewai` 包 `.py` 文件数 | 175 | 543 |
| monorepo 包 | 单一包（根 `src/crewai`） | `lib/{crewai, cli, crewai-core, crewai-files, crewai-tools, devtools}` |
| `translations/en.json` prompt slices | 20 | 36 |

---

## 2. 重大变更清单（基线 → 现行）

标注格式：**变更内容 | 证据 | 影响的旧文档章节**。「首个包含 tag」由 `git describe --tags --contains <commit>` 得到。

### 2.1 仓库布局与打包

1. **包根从 `src/crewai/` 迁到 `lib/crewai/src/crewai/`，拆成 6 个包** | `d1343b96e Release/v1.0.0 (#3618)`（2025-10-20）；现 `ls /Users/gqli/work/deepagents/crewAI/lib/` 见 `cli crewai crewai-core crewai-files crewai-tools devtools` | ANALYSIS §0.2（该节已正确，无需改）

2. **CLI 从核心包抽出为独立 `crewai_cli`**：`cli/*` 约 40 个文件全部离开 `crewai` 包 | `93e786d26 refactor: extract CLI into standalone crewai-cli package`（2026-05-06）；现 `lib/cli/src/crewai_cli/`；`lib/crewai/src/crewai/cli/` 只剩 `__init__.py` | ANALYSIS §0.2（正确）、§6.5/§13 CLI 相关表述需注明包名已变

3. **`crewai.utilities.evaluators`（训练/评估）被删** | `git log --diff-filter=D -- src/crewai/utilities/evaluators/crew_evaluator_handler.py` → `d1343b96e`；评估改到 `experimental/evaluation/`（v1.0.0 起）+ 现行 `crewai eval` CLI（`3da49f872`） | ANALYSIS_SUMMARY「5. 最佳实践」相关示例若引用 `train_crew`/`evaluate_crew` 需更新到 CLI 层

### 2.2 执行引擎（最大的一处改名）

4. **`CrewAgentExecutor` 被彻底移除；`AgentExecutor` 从 `experimental` 毕业到 `crewai.agents.agent_executor`** | 删除提交 `c661df981 feat(agents): promote AgentExecutor out of experimental (#8192)`（2026-10-16 → tag **1.15.29**）；`lib/crewai/src/crewai/agents/__init__.py:37-39` 现在对 `CrewAgentExecutor` 直接抛 `"CrewAgentExecutor has been removed. Use ..."`；`lib/crewai/src/crewai/experimental/agent_executor.py:1-19` 退化为发 `DeprecationWarning` 的转发 shim | ANALYSIS §0.2「执行引擎」行、§0.7、§5；CORE_ENTITIES §2 速查表（`:210`）、§3.6（`:586`、`:613`）、§3.9 锚点（`:1231`、`:1326`）、索引表（`:1390`）——**这些 `experimental/agent_executor.py` 锚点全部过期**
   - 补充事实：在文档基线 1.15.5，两个执行器**同时存在**（`git show 1.15.5:lib/crewai/src/crewai/agent/core.py` 第 56 行 import `CrewAgentExecutor`、第 76 行 import `experimental.AgentExecutor`；`agents/crew_agent_executor.py` 1648 行、`experimental/agent_executor.py` 3232 行）。文档当时写「`experimental/agent_executor.py` + `agents/crew_agent_executor.py`（deprecated）」在 1.15.5 就已不准确。

5. **`AgentExecutor` 是一个 `Flow` 子类，固定状态 `AgentExecutorState`；`suppress_flow_events=True`** | `agents/agent_executor.py:203`（`class AgentExecutor(Flow[AgentExecutorState], BaseAgentExecutor)`）、`:221`（`suppress_flow_events: bool = True  # always suppress for executor`） | ANALYSIS §0.3 设计原则 2、§0.7 —— **仍然成立**

### 2.3 Memory（改动最彻底）

6. **四类记忆（Contextual/ShortTerm/LongTerm/Entity/User）整体删除，换成单一 `Memory`（unified memory）** | 提交 `18d266c8e New Unified Memory System (#4420)`（2026-02-13 → tag **v1.10.x**），同一提交删掉 `memory/{contextual,entity,long_term,short_term,user}/*`、`memory/memory.py`、`memory/storage/{interface,rag_storage,ltm_sqlite_storage,mem0_storage}.py`；现行 `ls lib/crewai/src/crewai/memory/` = `analyze.py encoding_flow.py memory_scope.py recall_flow.py storage/ types.py unified_memory.py utils.py` | ANALYSIS §7.1/§7.2、§1.2 技术栈；CORE_ENTITIES §3.8 全部（`:652-701` mermaid + 三行对比表 + 「局限 1/2」）、§4 闭环时序、`:209`

7. **默认向量库从 Chroma+SQLite 变为 LanceDB（另有 Qdrant Edge 可选）** | `lib/crewai/src/crewai/memory/unified_memory.py:93-96`（`storage` 字段 `default="lancedb"`）；`lib/crewai/src/crewai/memory/storage/` 现有 `backend.py factory.py lancedb_storage.py qdrant_edge_storage.py kickoff_task_outputs_storage.py`；`git log --diff-filter=D` 显示 mem0/Chroma 后端随 #4420 删除 | ANALYSIS §7.1 mermaid、§1.2「ChromaDB/Faiss：向量数据库（记忆系统）」；CORE_ENTITIES `:699-701`（STM=ChromaDB / LTM=SQLite / Entity=ChromaDB）
   - 注意：**Faiss 从未出现在该包内**（`grep -rin faiss lib/crewai/src/crewai/` 无命中）——ANALYSIS §1.2 这一项在基线就不成立。

8. **记忆写入改为「后台批量编码 + drain」，并新增 scope / category / importance / consolidation** | `unified_memory.py:435 remember()`、`:528 remember_many()`、`:302 _submit_save()`、`:355 drain_writes()`、`:672 extract_memories()`、`:1028 reset()`；权重字段 `recency_weight/semantic_weight/importance_weight`（`:100-116`）、`consolidation_threshold`（`:117`）；LLM 分析集中在 `memory/analyze.py:155 extract_memories_from_content`、`:204 analyze_query`、`:275 analyze_for_save`、`:333 analyze_for_consolidation` | ANALYSIS §0.10（方向对，细节需重写）、§7.2

9. **`recall()` 签名与自适应深度召回** | `unified_memory.py:686-695`：`recall(query, scope=None, categories=None, limit=10, depth: Literal["shallow","deep"]="deep", source=None, include_private=False)`；`memory/recall_flow.py:58 class RecallFlow(Flow[RecallState])`，步骤 `:185 analyze_query_step` / `:250 filter_and_chunk` / `:273 search_chunks` / `:278 decide_depth` / `:298 recursive_exploration` / `:344 re_search` / `:354 synthesize_results` | ANALYSIS §0.10、§7.2；CORE_ENTITIES `:637`（`recall_flow.py` 路径本身仍有效）

10. **新增 `MemoryScope` / `MemorySlice` 视图，记忆获得按路径（scope）隔离能力** | `memory/memory_scope.py:39 class MemoryScope`（`root_path` 字段 + `bind()`）、`:229 class MemorySlice`；`crew.py:258-264`（`Crew.memory` 接受 `Memory | MemoryScope | MemorySlice`，discriminator=`memory_kind`）；`crew.py:667 create_crew_memory()`；`flow/runtime/__init__.py:613`（Flow 同样接受三者）、`:1005 def recall()` | CORE_ENTITIES「局限 2：没有 session 隔离！LTM 是全局记忆池」（`:716-726`）——**该「局限」已被 scope 机制部分推翻**，需改写为「默认无隔离，但可用 `MemoryScope(root_path=...)` / `recall(scope=...)` 显式隔离；`include_private` 控制私有记录」

11. **记忆工具与自动召回并存**：`RecallMemoryTool` / `RememberTool` 由 `Crew._add_memory_tools` 注入，同时 `Agent._retrieve_memory_context` 会**自动**recall 并拼进 prompt | `tools/memory_tools.py:25`、`:75`；`crew.py:1818 _add_memory_tools` → `:1828 from crewai.tools.memory_tools import create_memory_tools`；`agent/core.py:803 _retrieve_memory_context` → `:835 unified_memory.recall(query, limit=5)` → 注入 I18N slice `memory`；另有 `agent/core.py:1850 recall(recall_text, limit=20)` | README「30 秒心智模型」与「记忆召回」图（RecallMemoryTool 单通道描述不完整）

### 2.4 Planning / Reasoning

12. **`Agent.planning` / `reasoning` 均废弃，统一为 `PlanningConfig`** | `agent/planning_config.py`（新）；`agent/core.py:347 planning_config`、`:351-357 planning`（描述里明确 `[DEPRECATED: Use planning_config instead]`）、`:476`（`The 'reasoning' parameter is deprecated. Use 'planning_config=PlanningConfig()' instead.`）；引入提交 `32d7b4a8d Lorenze/feat/plan execute pattern (#4817)`（2026-03-15 → tag **1.11.0**） | ANALYSIS §0.6、§0.6.1-0.6.2、§0.7.5；CORE_ENTITIES §3.9 全节
   - 注意：0.100.0 里 **只有 `Crew.planning`，没有 `Agent.planning`**（`git show c310044be:src/crewai/agents/agent_builder/base_agent.py | grep plan` 无命中）。

13. **Plan-and-Execute 是真正的分步执行（StepExecutor + PlannerObserver + replan），不是「把计划当文本塞进 prompt」** | `agents/step_executor.py`、`agents/planner_observer.py`、`agents/agent_executor.py:573 generate_plan`、`:1448 execute_todos_parallel`、`:2198 _should_parallelize_native_tool_calls`；prompt 集中在 `translations/en.json` 的 `planning.*`（17 个 key：`system_prompt`、`create_plan_prompt`、`todo_system_prompt`、`step_executor_*`、`synthesis_*`、`replan_enhancement_prompt`、`observation_*`）与 `reasoning.*`（`initial_plan`、`refine_plan`）；`utilities/planning_types.py`（`PlanStep`、`needs_full_replan`） | ANALYSIS §0.6「关键论点：Plan = 前置提示增强，不是确定性工作流」（`:583-607`）与步骤 4 —— **结论方向需修正**：1.11+ 的计划会被解析成 todo 并逐步执行/验收/重规划，只有旧的 `Crew.planning` 才是「纯文本 enrich」（`crew.py:1475 _handle_crew_planning` → `utilities/planning_handler.py:38 CrewPlanner`）

14. **文档里那段 plan 流程伪码在 crewAI 全部 history 中从未存在** | 见 §3 失效点 #12（`_create_task_plan` / `_append_plan_to_context` / `PlannedTask` / `self.agent_plans` / `crewai/agent/agent.py` / `crewai/agent/agent_executor.py`）

### 2.5 Flow

15. **`flow/` 拆成 `dsl/` + `runtime/` + `persistence/` + `flow_definition.py`；用户 Flow = `class Flow(_ConversationalMixin, RuntimeFlow[T])`** | 拆分提交 `1aba9fe41 Split flow.py into DSL, definition, and runtime (#5997)`（2026-06-01 → tag **1.14.7a1**）；现 `flow/flow.py:37`；`flow/dsl/`（`_start.py _listen.py _router.py _conditions.py _human_feedback.py _types.py`）、`flow/runtime/`（`__init__.py _actions.py _outputs.py`） | ANALYSIS §0.3 设计原则 2、§0.13、§11 —— 结论成立，锚点需补 `flow/runtime/`
   - 旧文件 `flow/{config,flow_events,flow_visualizer,html_template_handler,legend_generator,path_utils,utils,visualization_utils}.py` 已删（`e229ef4e1`，2025-11-01）→ ANALYSIS §11「Flow 可视化」若引用 `flow_visualizer` / `plot_flow` 需改指向 `lib/cli/src/crewai_cli/plot_flow.py`

16. **对话式 Flow 转稳定 + 一系列会话能力（compaction / turns / replies / jobs）** | `f90d37b4a feat(flow): promote conversational flows to stable`（→ **1.15.18**）；`2a404d552 conversational flow context compaction`（→ **1.15.31**）；新文件 `flow/conversational.py`、`flow/conversational_mixin.py`、`experimental/flow_turns.py`（`19d4154b0`）、`experimental/flow_replies.py`（`c6bf5ef5d`）、`experimental/flow_jobs.py`（`738c8e19e`） | ANALYSIS §0.4「两种 Flow」、§11 —— 需补一节

17. **声明式 Flow / JSON Crew 定义** | `flow/flow_definition.py`、`project/crew_definition.py`、`project/json_loader.py`；`1bc2e0722 feat(flows): add now() to the CEL expression environment`（CEL 表达式） | ANALYSIS §6.7 已提及（正确）

### 2.6 Agent / Crew / Task

18. **新增 `Agent.apps`（CrewAI Platform 集成）与 `Agent.mcps`；`executor_class` 字段带校验/序列化** | `agent/core.py:416 executor_class`、`:180 _validate_executor_class`；类 docstring 列出 `apps` / `mcps`；`83d7407aa fix(agent): stop an agent whose apps CrewAI AMP cannot resolve` | ANALYSIS §6.7（正确）

19. **新增独立 Agent 项目脚手架与「会话式 Agent」（experimental）** | `project/agent_project.py`（`069bbb255` → **1.15.37**）、`agent/conversation.py`（`305d6a0e8` → **1.15.36**） | ANALYSIS §12、§0.9 能力地图 —— 未覆盖

20. **LiteAgent 进入 deprecation（v2.0.0 移除）** | `lite_agent.py:189-190 @deprecated("LiteAgent is deprecated and will be removed in v2.0.0.")`，起于 `741bf12bf`（2026-01-20） | ANALYSIS §12「Lite Agent」全节（把它当推荐特性写，未提废弃）、§6.7 速查表、ANALYSIS_SUMMARY「Lite Agent vs Full Agent」对比表 —— 需加「已 deprecated」标注

21. **默认模型全线换成 `gpt-6-luna`；planning LLM 默认同步变** | `lib/crewai/src/crewai/constants.py:355 DEFAULT_LLM_MODEL = "gpt-6-luna"`（提交 `ee707938a`，→ **1.15.38**）；对比 `git show 1.15.5:.../constants.py:348` = `gpt-4.1-mini`；`utilities/planning_handler.py:56 self.planning_agent_llm = planning_agent_llm or "gpt-6-luna"`（1.15.5 时为 `gpt-5.4-mini`） | CORE_ENTITIES `:780`、`:882`；ANALYSIS `:2799` —— 三处「默认 `gpt-5.4-mini`」已过期

22. **Task 支持多个 guardrails；`max_retries` 改名 `guardrail_max_retries`；`GuardrailResult` 换位置** | `task.py:311 _guardrails: list[GuardrailCallable]`、`:262 guardrail`、`:287-289`（`max_retries` 标 `[DEPRECATED] ... Will be removed in v1.0.0`）；旧 `tasks/guardrail_result.py` 已删 → 现 `utilities/guardrail.py:60 class GuardrailResult` | ANALYSIS §6.6 / §10（`:3341` guardrails 字段示例）

### 2.7 其他新模块（0.100.0 → 现在）

23. **`crewai/events/` 事件总线独立成包并按类型拆分** | `878c1a649 refactor: Move events module to crewai.events (#3425)`（2025-09-02）；现 `events/types/` 含 `a2a_events / agent_events / checkpoint_events / crew_events / flow_events / hook_events / knowledge_events / llm_events / llm_guardrail_events / mcp_events / memory_events / observation_events / reasoning_events / skill_events / task_events / tool_usage_events`；旧 `utilities/events.py`、`tools/tool_usage_events.py` 删除 | ANALYSIS §9（事件总线）、§5.3 —— 结论成立，路径锚点需从 `utilities/events.py` 改到 `events/`

24. **MCP 一等公民**：`crewai/mcp/`（`client.py config.py content.py filters.py tool_resolver.py transports/`） | `6f36d7003 Lorenze/feat mcp first class support (#3850)`（→ **1.4.0**）；`mcp/tool_resolver.py:58 class MCPToolResolver`、`:81 def resolve(self, mcps: list[str | MCPServerConfig])` | ANALYSIS §6.1、文档「核心源码入口」—— 引用路径有效（完整路径是 `lib/crewai/src/crewai/mcp/tool_resolver.py`）

25. **Hooks 拦截层（与 legacy `register_*_hook` 并存）** | `hooks/`（`dispatch.py decorators.py llm_hooks.py tool_hooks.py contexts.py`），`hooks/__init__.py` 导出 `before_llm_call / after_tool_call / on / InterceptionPoint / HookAborted`；起于 `528d81226 Lorenze/feat hooks (#3902)`（→ **1.5.0**）；调用点 `utilities/agent_utils.py:505 _setup_before_llm_call_hooks`（在 `get_llm_response`，`agent_utils.py:713`）、`agents/agent_executor.py:2331 run_before_tool_call_hooks` / `:2421 run_after_tool_call_hooks`、`utilities/tool_utils.py:201 execute_tool_and_check_finality` | ANALYSIS §6.2（`:2682-2716`）—— **仍然成立**

26. **运行时 checkpoint**：`crewai/state/`（`checkpoint_config.py checkpoint_listener.py event_record.py provider/ runtime.py`） | `86ce54fc8 feat: runtime state checkpointing, event system, and executor refactor`（→ **1.14.0a4**） | ANALYSIS §6.4 —— 需补 `state/provider/` 与 `checkpoint_cli.py`/`checkpoint_tui.py`（在 `lib/cli/`）

27. **Skills 子系统 + progressive disclosure（按需加载 SKILL.md）** | `skills/{loader.py,models.py,parser.py,registry.py,tool.py,cache.py,events.py,validation.py}`，`555ee462a feat: agent skills`（2026-03-24）→ 强化 `f15844b21 Lorenze/imp/skills progressive disclosure (#6675)`（→ **1.15.9**）；`skills/models.py:34 INSTRUCTIONS`（DisclosureLevel）；prompt 注入见 `utilities/prompts.py:165 _build_skill_block`（生成 `<skills>` 与 `<available_skills>` 块，未加载技能通过 `LOAD_SKILL_TOOL_NAME` 工具按需读取） | ANALYSIS §0.11、§8；RUNTIME_PROMPTS_ZH §7「Skill 激活 Prompt」—— 激活机制已变成「目录 + 按需 loader 工具」，不再是整篇塞进 prompt
   - `Crew.skills` 亦存在（`crew.py:393`）。

28. **Knowledge/RAG 迁到独立 `crewai/rag/`（provider 注册表）** | `fab86d197 Refactor: Move RAG components to dedicated top-level module (#3222)`（2025-07-25）；现 `rag/{core,config,storage,factory.py,types.py,chromadb,qdrant,embeddings}`，`rag/factory.py:58 if config.provider == "chromadb"`；`knowledge/storage/knowledge_storage.py:12-18` 改从 `crewai.rag.*` 取 client（`:52 create_client(config)`、`:57 get_rag_client()`）；旧 `knowledge/embedder/{base_embedder,fastembed}.py` 删除（`66b762897 Support Python 3.13`） | ANALYSIS §0.10.1（「默认存储：ChromaDB（`KnowledgeStorage`）」需补「经由 `crewai.rag` provider 注册表」）、§1.2 技术栈

29. **A2A（Agent-to-Agent）整包** | `a2a/`（`config.py types.py wrapper.py task_helpers.py auth/ extensions/ updates/{polling,push_notifications,streaming}/ utils/`），`e134e5305 Gl/feat/a2a refactor (#3793)`（2025-11-01）；`a2a/extensions/a2ui/` 后加（`f10d320dd`，2026-04-02） | ANALYSIS §6.7「A2A 委托」（只有事件名，未展开）—— 需补

30. **LLM 层重构：`llm.py`（2880 行）+ `llms/` 包（BaseLLM、providers、context window、retry）** | `llms/{base_llm.py, cache.py, context_window.py, retry.py, litellm_catalog/, providers/{anthropic,azure,bedrock,gemini,openai,openai_compatible,snowflake}}`；关键提交 `a6e6d0f9d refactor(llms): centralize and refresh context windows`、`4ed2abc7b fix(llm): retry throttled provider calls`、`02259c32e refactor(llm): make context compaction a BaseLLM capability`（→ 1.15.29+）、`a0d16dde6 refactor: move message summarization into SummarizeMessages`、`e9f682222 feat: defer oversized native tool results`（`utilities/tool_result_artifacts.py`）、`912f491b6 feat: proactively summarize oversized LLM context` | ANALYSIS §3.7（LLM 网关）、§4 prompt 组装 —— 需补「上下文压缩 / 超大工具结果延迟化」

31. **可观测性：execution uuid + trace events sessions + `llm_overlay`** | `lib/crewai/src/crewai/execution.py`（新，`1818792fb` → **1.15.16**，docstring 说明 `crewai.execution_uuid`）；`telemetry/tracing/{context.py, session.py, handlers.py, gen_ai_shapes.py, semantic_conventions.py, last_run.py, grants.py, providers.py, ephemeral.py}`（`993a96c4e` → **1.15.22**）；`llm_overlay.py`（`c1beddf1a` → **1.15.22**，用 contextvar 把 agent role 路由到不同模型） | ANALYSIS §10/§21（Observability）—— 需补

32. **新增 auth（OAuth2 多 provider）与 security 模块** | `auth/{oauth2.py, token.py, token_manager.py, providers/{auth0,entra_id,keycloak,okta,workos}}`（CLI 抽出时进入核心包，`93e786d26`）；`security/` | ANALYSIS 未覆盖

33. **工具失败语义化 + 电子表格输入工具** | `tools/tool_failure.py`（`453676c61` → **1.15.9**，「surface tool failures instead of reporting them as success」）；`tools/agent_tools/spreadsheet_tools.py` + `agent/spreadsheet_inputs.py`（`c81633aca` → 1.15.38）；`tools/agent_tools/deferred_tool_result_reader.py` | ANALYSIS §5（工具执行）需补

34. **删除的 0.100.x 文件（对基线读者最重要）** | `git diff --name-status --diff-filter=D`（0.100.0 布局 → HEAD）：`agent.py`（拆成 `agent/` 包）、`agents/crew_agent_executor.py`、`agents/agent_builder/base_agent_executor_mixin.py`、`cli/*`（→ `crewai_cli`）、`knowledge/embedder/*`、`memory/{contextual,entity,long_term,short_term,user}/*`、`memory/memory.py`、`memory/storage/{base_rag_storage,interface,ltm_sqlite_storage,mem0_storage,rag_storage}.py`、`tasks/guardrail_result.py`、`tools/tool_usage_events.py`、`utilities/{crew_pydantic_output_parser,embedding_configurator,events,parser,pydantic_schema_parser}.py` | 所有引用这些路径的段落

---

## 3. 文档失效点清单

「旧文档位置」= 文件 + 章节（含大致行号，按当前文档内容）。

| # | 旧文档位置 | 旧说法 | 现行事实 | 源码证据 |
|---|---|---|---|---|
| 1 | README.md `核心源码入口` 表（`:15-16`）+ `阅读路径`（`:49`） | `crewAI/lib/crewai/memory/recall_flow.py`、`crewAI/lib/crewai/tools/memory_tools.py`、`crewAI/lib/crewai/crew.py` | 少了 `src/` 一层；正确为 `crewAI/lib/crewai/src/crewai/...` | `/Users/gqli/work/deepagents/crewAI/lib/crewai/src/crewai/memory/recall_flow.py:58`、`.../tools/memory_tools.py:25`、`.../crew.py:166` |
| 2 | ANALYSIS_SUMMARY.md 头（`:8`）「源码版本: CrewAI v0.100+」+ 文末「参考源码: CrewAI v0.100+」 | 文档基于 v0.100+ | 0.100.0（2025-01-28）没有 `lib/` 布局、没有 `agent/core.py`、没有 unified memory、没有 skills/mcp/hooks/state/events/rag/a2a。正文实际对齐 1.15.5 | `git ls-tree c310044be src/crewai/`（无 `lib/`）；`git log --diff-filter=A` 见 `18d266c8e`（2026-02-13）、`555ee462a`（2026-03-24） |
| 3 | ANALYSIS_SUMMARY.md `:101-108` 源码清单 | `crewai/agents/crew_agent_executor.py` | 该文件已删除；现为 `agents/agent_executor.py::AgentExecutor` | `lib/crewai/src/crewai/agents/agent_executor.py:203`；`agents/__init__.py:37-39` 抛「CrewAgentExecutor has been removed」 |
| 4 | ANALYSIS §0.2「执行引擎」行（`:75`） | `experimental/agent_executor.py`、`agents/crew_agent_executor.py`（deprecated） | 规范路径 = `agents/agent_executor.py`（1.15.29 起）；`experimental/agent_executor.py` 只是发 `DeprecationWarning` 的转发 shim；`CrewAgentExecutor` 已移除 | `experimental/agent_executor.py:1-19`；删除提交 `c661df981`（tag 1.15.29） |
| 5 | ANALYSIS §0.1 表（`:24`）、§索引；CORE_ENTITIES `:210`、`:586`、`:1231`、`:1326`、`:1390` | 锚点写 `experimental/agent_executor.py`（含「invoke（~2719）」行号） | 文件已移到 `agents/agent_executor.py`，`invoke` 在 `:3132`、`invoke_async` 在 `:3229` | `agents/agent_executor.py:3132`、`:3229` |
| 6 | ANALYSIS §7.2 代码块（`:2932` 起） | 注释路径 `crewai/memory/long_term_memory/long_term_memory.py`，`class LongTermMemory` 带 `save(content, metadata)` / `search(query, limit=5)` / 内联 `analyze_query` / `extract_memories` | 该路径从未存在。旧 `LongTermMemory` 在 `memory/long_term/long_term_memory.py`，签名是 `save(item: LongTermMemoryItem)` / `search(task, latest_n=3)`，且**已随 v1.10 统一记忆整体删除**；现在包内 grep 不到 `class LongTermMemory` | `git show c310044be:src/crewai/memory/long_term/long_term_memory.py`（签名）；删除提交 `18d266c8e`；`grep -rn 'class LongTermMemory' lib/crewai/src/crewai/` 无命中 |
| 7 | ANALYSIS §7.1 mermaid（`:2915-2924`）、§1.2（`:1623`） | Short-term/Long-term/Entity 三层记忆；「ChromaDB/Faiss：向量数据库（记忆系统）」 | 单一 `Memory`，默认 **LanceDB**（另有 Qdrant Edge）；Faiss 从未在该包内 | `memory/unified_memory.py:76`、`:93-96`；`memory/storage/lancedb_storage.py`、`qdrant_edge_storage.py`；`grep -rin faiss lib/crewai/src/crewai/` 无命中 |
| 8 | CORE_ENTITIES §3.8 mermaid（`:650-690`）+ 三行对比表（`:697-701`） | `ContextualMemory(调度层)`、`Short-Term-Memory(Chroma)`、`Long-Term-Memory(SQLite)`、`Entity-Memory(Chroma)`；STM 每步写入、LTM 后台写 SQLite | 这四个类全部不存在。现为 `Memory.remember()` → `EncodingFlow`（后台批量 encode）→ LanceDB；召回走 `RecallFlow` | `memory/encoding_flow.py:106`；`memory/analyze.py:275 analyze_for_save`；`unified_memory.py:302 _submit_save` / `:355 drain_writes` |
| 9 | CORE_ENTITIES「长期记忆复用的两大局限 · 局限 2：没有 session 隔离！LTM 是全局记忆池」（`:716-726`）并建议「手动往 metadata 加 session_id」 | 无隔离机制 | 已有 scope（路径）隔离：`MemoryScope(root_path=...)`、`MemorySlice`、`recall(scope=..., include_private=...)`、`list_scopes()`、`reset(scope=...)` | `memory/memory_scope.py:39`、`:229`；`unified_memory.py:686-695`、`:911 scope()`、`:933 list_scopes()`、`:1028 reset()` |
| 10 | ANALYSIS §0.9 能力地图（`:1328`） | 「kickoff 后 `extract_memories` → 向量存储；下轮 `recall` 注入 prompt 或 `recall`/`remember` 工具」 | 机制对，但 `extract_memories` 现委托 `memory/analyze.py:155 extract_memories_from_content`，并额外做 scope/category/importance 推断与**合并（consolidation）** | `unified_memory.py:672`；`memory/analyze.py:155`、`:333 analyze_for_consolidation`；`translations/en.json` 的 `memory.{save_system,save_user,extract_memories_system,extract_memories_user,consolidation_system,consolidation_user,query_system,query_user}` |
| 11 | RUNTIME_PROMPTS_ZH §4.1（`:200-208`）「来自过去对话的记忆：」注入模板 | 记忆块标题为「来自过去对话的记忆」 | 现行 `slices.memory` = `# Memories from past conversations:` 且**追加了强制指令**：涉及计数/列举时必须调用 `Search memory` 工具多轮检索，不得只依赖注入的记忆 | `lib/crewai/src/crewai/translations/en.json`（`slices.memory`）；注入点 `agent/core.py:837-841` |
| 12 | ANALYSIS §0.6「`agent.plan` 开启后完整源码流程」（`:460-607`）与 §0.6.2、CORE_ENTITIES §3.9.4/§3.9.7 | `Agent(..., plan=True)`；`Agent.execute_task` 内 `if self.plan:` → `self._create_task_plan(task, context)` → `self._append_plan_to_context(...)` → `PlannedTask(raw=...)` → `self.agent_plans`；文件路径 `crewai/agent/agent.py`、`crewai/agent/agent_executor.py` | **这些标识符与路径在 crewAI 全部 history 里都不存在**（`git log --all -S '_create_task_plan'` / `-S 'PlannedTask'` / `-S 'agent_plans'` 只命中把本文档复制进仓库的本地提交 `f917acbad`/`a82ac951d`；`crewai/agent/agent.py` 从未有该文件）。现行 API：`Agent(planning_config=PlanningConfig(...))`，`planning=True`/`reasoning=True` 均已标 DEPRECATED | `agent/core.py:347 planning_config`、`:351-357 planning`（DEPRECATED 描述）、`:474-496`；`agent/planning_config.py`；`git log --all -S 'PlannedTask'` |
| 13 | ANALYSIS §0.6「关键点 / 步骤 4」（`:505-508`、`:583-607`） | 「计划不会被解析成代码；框架没有按计划一步步调度、没有校验、失败不会自动重试」 | 对 **1.11 之前的 `Crew.planning`（文本 enrich）** 成立；对现行 `PlanningConfig` 不成立——计划被解析为 `PlanStep` todo，由 `StepExecutor` 逐步执行、`PlannerObserver` 验收、失败可 replan，并可并行执行 todo | `agents/step_executor.py`；`agents/planner_observer.py`；`agents/agent_executor.py:573 generate_plan`、`:1448 execute_todos_parallel`、`:2198 _should_parallelize_native_tool_calls`；`utilities/planning_types.py`（`needs_full_replan`）；`translations/en.json` `planning.replan_enhancement_prompt` |
| 14 | CORE_ENTITIES `:780`、`:882`；ANALYSIS `:2799` | Crew 预规划 LLM「默认 `gpt-5.4-mini`」 | 默认已变 `gpt-6-luna`（`constants.py` 默认模型同步变更） | `utilities/planning_handler.py:56`；`constants.py:355`；提交 `ee707938a`（tag 1.15.38）；对比 `git show 1.15.5:lib/crewai/src/crewai/utilities/planning_handler.py:55` = `gpt-5.4-mini` |
| 15 | ANALYSIS §12「Lite Agent」全节（`:3850-3868`）、§6.7 速查（`:2896`）、ANALYSIS_SUMMARY 对比表 | 把 LiteAgent 当作可用推荐特性描述 | `LiteAgent` 已 `@deprecated`，「will be removed in v2.0.0」 | `lib/crewai/src/crewai/lite_agent.py:189-190`；起于 `741bf12bf`（2026-01-20） |
| 16 | ANALYSIS §0.10.1（`:1403`） | 「默认存储：**ChromaDB**（`KnowledgeStorage`）」 | 存储改由 `crewai/rag/` provider 注册表决定（内置 `chromadb` / `qdrant`）；`KnowledgeStorage` 内部走 `create_client` / `get_rag_client`；旧 `knowledge/embedder/{base_embedder,fastembed}.py` 已删除。`KnowledgeConfig` 默认 `results_limit=5`、`score_threshold=0.6` 未变 | `knowledge/storage/knowledge_storage.py:12-18`、`:52`、`:57`；`rag/factory.py:58`；`knowledge/knowledge_config.py:12-14`；embedder 删除提交 `66b762897` |
| 17 | ANALYSIS §1.2 技术栈（`:1617-1623`） | 「ChromaDB/Faiss：向量数据库（记忆系统）」 | Memory 用 LanceDB / Qdrant Edge；Chroma 只作 Knowledge/RAG 的默认 provider | 同 #7、#16 |
| 18 | RUNTIME_PROMPTS_ZH 附录 A.1（`:670-695`） | 列出 12 个 prompt slices | `en.json` 现有 **36** 个 slices；表里缺 `post_tool_reasoning`、`observation`、`task_with_context`、`format_without_tools`、`lite_agent_*`、`summarize_instruction`/`summarizer_system_message`/`summary`、`conversation_history_instruction`、`conversational_system_prompt`、`conversational_answer_from_history_prompt`、`hitl_pre_review_*`、`hitl_distill_*`、`human_feedback_collapse`、`knowledge_search_query*`、`feedback_instructions`、`getting_input` | `python3 -c "...len(d['slices'])"` = 36（`lib/crewai/src/crewai/translations/en.json`） |
| 19 | RUNTIME_PROMPTS_ZH 附录 A.2（`:697-731`）`task_execution()` 还原代码 | 只拼 `role_playing` + `tools/no_tools` + `task_slice`；`use_system_prompt` 为真即返回 `SystemPromptResult` | 现函数额外拼 `_build_skill_block()` + `_build_date_block()`（system 与合并 prompt 都拼），且只有「无 `system_template`/`prompt_template` 且 `use_system_prompt`」才走 `SystemPromptResult` | `utilities/prompts.py:93-141`（`:106-109`、`:121-131`）、`:143 _build_date_block`、`:165 _build_skill_block` |
| 20 | RUNTIME_PROMPTS_ZH §6.1/§6.2 规划 Prompt（`:303-340`） | 逐字引用长版规划模板（含「ONLY the essential steps / 2-5 steps / Do NOT pad / Conclude with READY…」） | 现行只有两条短模板：`reasoning.initial_plan` = `You are {role}. Create a focused execution plan using only the essential steps needed.`；`reasoning.refine_plan` = `You are {role}. Refine your plan to address the specific gap while keeping it minimal.`（1.15.5 时亦如此）。文档的长文本实际混入了 `planning.create_plan_prompt` 的内容（含 `Hard limit: {max_steps} steps`、DONE criterion 规则） | `translations/en.json` → `reasoning.initial_plan` / `reasoning.refine_plan` / `planning.{system_prompt,create_plan_prompt,todo_system_prompt,step_executor_*}`；`git show 1.15.5:lib/crewai/src/crewai/translations/en.json` 同值 |
| 21 | RUNTIME_PROMPTS_ZH §1.1（`:24-49`）标准 ReAct 格式说明 | 格式段为 `Thought/Action/Action Input/Observation` + `Final Answer` | `slices.tools` 的引入句仍在，但 `slices.format` 已重写为「Decide if you need a tool or can provide the final answer…」，并新增 `post_tool_reasoning` 段指导「分析工具结果后要么 Final Answer 要么继续调工具」 | `translations/en.json` → `slices.{tools,format,post_tool_reasoning}` |
| 22 | ANALYSIS `:463` 注 | 「版本范围：crewai >= 0.100.x 新版架构」 | 该「新版架构」（`agent/` 包 + Flow 化 executor）最早出现在 v1.0.0 之后；0.100.x 是单文件 `agent.py` + `CrewAgentExecutor` | `git ls-tree c310044be src/crewai/`（有 `agent.py`，无 `agent/`）；`d1343b96e`（v1.0.0） |
| 23 | README「与同类框架对照」表（`:55-60`）「记忆：context + Recall」 | 记忆 = context + Recall | 仍可接受，但应改成「unified `Memory`（LanceDB）+ scope/slice + `RecallFlow` 自适应深度 + recall/remember 工具」 | 同 #6-#10 |
| 24 | diagrams/crewai-memory-recall.dataflow.*（RecallMemoryTool → recall_flow → 存储） | 存储层未指明/隐含 Chroma+SQLite | 存储现为 LanceDB；`recall_flow` 名称与位置仍正确（`memory/recall_flow.py`） | `memory/storage/lancedb_storage.py`；`memory/recall_flow.py:58` |

统计：**24 条失效/过期点**，其中 6 条（#6、#8、#9、#12、#13、#14）属于「结论级错误」，其余为路径/名称/版本级过期。

---

## 4. 文档仍然成立的部分

以下论断在 HEAD（1.15.39+）逐条验证通过，无需重写（只需注意 `lib/crewai/src/crewai/` 完整路径前缀）：

| 文档位置 | 论断 | 现行证据 |
|---|---|---|
| ANALYSIS §0.2 | monorepo 布局 `lib/<package>/src/<import_name>/`；`crewai` / `crewai_cli` / `crewai_tools` / `crewai_files` / `crewai_core` 分工 | `ls crewAI/lib/`；`lib/cli/src/crewai_cli/`、`lib/crewai-core/src/crewai_core/` |
| ANALYSIS §0.3、§0.5；CORE_ENTITIES §1.5.4、§3.3 | `Process` 是挂在 Crew 上的**策略枚举**（只有 `sequential` / `hierarchical`），不是独立调度器；sequential 与 hierarchical 共用同一条 Task 循环，差别在「每 Task 用哪个 Agent」与委托工具注入 | `process.py:3-10`；`crew.py:1586 _execute_tasks`、`:1742 _get_agent_to_use`、`:499`（hierarchical 用 `manager_agent`） |
| ANALYSIS §0.3 设计原则 1 | Crew 不负责 ReAct，只编排 Task/选 Agent/合并 tools+MCP | `crew.py:1586`（循环）与 `agents/agent_executor.py`（循环体）职责划分不变 |
| ANALYSIS §0.3 设计原则 2、§0.4、§0.13 | 用户 `Flow` 与 `AgentExecutor` 共用同一 Flow 运行时；后者 `suppress_flow_events=True` | `flow/flow.py:37 class Flow(_ConversationalMixin, RuntimeFlow[T])`；`agents/agent_executor.py:203`（继承 `Flow[AgentExecutorState]`）、`:221` |
| ANALYSIS §0.4 / 三大入口 | `Crew.kickoff()` / `crewai.flow.Flow` / `Agent.kickoff()` 三入口 | `crew.py:1006`（当前树已无此前的本地污染空格）、`:1146 kickoff_async`、`:1110 kickoff_for_each`；`agent/core.py:1952 kickoff` |
| ANALYSIS §0.5.2、§0.12；CORE_ENTITIES §3.3.1 | Hierarchical 需要 `manager_llm` 或 `manager_agent`；Manager 通过 `DelegateWorkTool` 委托，逻辑上像调工具但不是普通 Tool；`allow_delegation` 控制委托 | `crew.py:739-749`（缺 manager 时报 `missing_manager_llm_or_manager_agent`）；`tools/agent_tools/delegate_work_tool.py`；`translations/en.json` → `hierarchical_manager_agent`（role "Crew Manager"）、`tools.delegate_work` |
| ANALYSIS §0.6 双轨框架、CORE_ENTITIES §3.9.1-§3.9.3 | Planning 两条轨：`Crew.planning`（kickoff 前 enrich，走 `CrewPlanner`，role "Task Execution Planner"）与 Agent 侧 `planning_config`（executor 内 Plan-and-Execute），可叠加 | `crew.py:349 planning`、`:1475 _handle_crew_planning`；`utilities/planning_handler.py:38`、`:90`；`agent/core.py:347`；`agents/agent_executor.py:589-599`（`AgentReasoning`） |
| ANALYSIS §0.10.1 骨架 | `execute_task` 内顺序：准备 → 记忆检索 → Knowledge 检索 → 定稿 prompt → AgentExecutor；`Crew(knowledge_sources)`/`Agent(knowledge_sources)` 两套挂载；`KnowledgeConfig` 默认 5 / 0.6 | `agent/core.py:708 _prepare_task_execution`、`:734`、`:803 _retrieve_memory_context`、`:1041 handle_knowledge_retrieval`、`:1053 _finalize_task_prompt`；`crew.py:715 create_crew_knowledge`、`:2190 query_knowledge`；`agent/core.py:604 set_knowledge`；`knowledge/knowledge_config.py:12-14` |
| ANALYSIS §6.2 | Hooks 两套 API 并存，底层统一到 `hooks/dispatch.py`；`get_llm_response()` → before-llm hooks，工具执行 → before/after tool hooks | `hooks/__init__.py`；`utilities/agent_utils.py:505`、`:713`；`agents/agent_executor.py:2331`、`:2421`；`utilities/tool_utils.py:201` |
| ANALYSIS §6.6 / §10 | Guardrail 支持 callable 与自然语言描述（转 LLMGuardrail）；事件 `llm_guardrail_*` | `task.py:262`、`:311`；`events/types/llm_guardrail_events.py`；`translations/en.json` `slices`（`validation_error` 重试提示） |
| ANALYSIS §6.4 | Checkpoint 系统存在（状态持久化） | `state/{checkpoint_config.py,checkpoint_listener.py,provider/,runtime.py}`；CLI 侧 `lib/cli/src/crewai_cli/checkpoint_{cli,tui}.py` |
| ANALYSIS §0.13 / §9 | 事件总线 Pub/Sub，`crewai_event_bus` | `events/event_bus.py`；`events/types/*`（16 个类型模块） |
| ANALYSIS §5、§0.1 | `Agent.execute_task(task, context, tools)` 入口签名与「单 Agent 仍走 AgentExecutor Flow」 | `agent/core.py:1003-1007`；`agents/agent_executor.py:3132 invoke` |
| ANALYSIS §0.7 / §5 方法名 | `generate_plan` / `execute_todos_parallel` / `_should_parallelize_native_tool_calls` / `invoke` | `agents/agent_executor.py:573`、`:1448`、`:2198`、`:3132` |
| ANALYSIS §0.14、CORE_ENTITIES §1.5 | `Task.execute_sync` → `_execute_core` | `task.py:625`、`:849` |
| ANALYSIS §6.1 / README | MCP 一等公民，`mcp/tool_resolver.py` | `mcp/tool_resolver.py:58`、`:81` |
| ANALYSIS §0.2「横切」行 | `events/`、`hooks/`、`state/`、`memory/` 四个横切目录 | 四个目录均存在 |
| README「30 秒心智模型」主干 | 「Task 为核心单元；无运行时 spawn；流程在 kickoff 前固定」 | 对 Crew/Task 主干仍成立（Flow 层有 `@router` 动态分支，属既有内容） |

**未验证 / 保留项**（本轮未逐行核对，勿当结论引用）：

- ANALYSIS §0.6.4「Hierarchical + Crew.planning 有/无对比」的行为细节（只验证了代码路径存在，未做运行时对照）。
- ANALYSIS §2.2、§13-§24（框架对比、最佳实践、性能）中关于成本/延迟的定性判断（无法从源码静态验证）。
- RUNTIME_PROMPTS_ZH §2/§3/§5/§8/§9/§10 各模式的「实际运行示例」原文（只比对了模板 key 与文本，未逐字对齐示例输出）。
- `crewai_tools` / `crewai_files` / `crewai-core` 三包内部 API 的变更（本轮只核查 `lib/crewai/`）。
- 企业版/AMP 侧行为（`plus_api.py`、`auth/`）仅作存在性确认。

---

## 5. 建议

**A. 必须重写（结论错误，会误导读者）**

1. **CORE_ENTITIES §3.8 + §4（Memory 全节，约 `:633-760`）**：按「单一 `Memory`（默认 LanceDB）+ `EncodingFlow` 后台写 + `RecallFlow` 自适应深度 + `MemoryScope`/`MemorySlice`」重画 mermaid；删掉 Chroma/SQLite/Entity/Contextual 四行对比表；把「局限 2 没有 session 隔离」改写为「默认全局，按 scope 显式隔离（`root_path` / `recall(scope=)` / `include_private`）」。
2. **ANALYSIS §7.1–§7.2（`:2913-3000`）**：删除 `LongTermMemory` 伪码，改引 `memory/unified_memory.py`（`remember/recall/extract_memories/drain_writes`）+ `memory/analyze.py` 四类分析 prompt（save / extract / query / consolidation）。
3. **ANALYSIS §0.6 的 plan 伪码（`:460-607`）与 CORE_ENTITIES §3.9.4/§3.9.7**：删掉 `plan=True` / `_create_task_plan` / `_append_plan_to_context` / `PlannedTask` / `agent_plans`（均为不存在的标识符），改为 `PlanningConfig` + `generate_plan` → `StepExecutor` → `PlannerObserver` → replan 的真实链路；把「计划只是文本增强」的结论限定到 `Crew.planning`。
4. **ANALYSIS §12 Lite Agent**：加醒目废弃标注（`@deprecated`，v2.0.0 移除），并指向 `Agent.kickoff()` + `project/agent_project.py` 作为替代路径。

**B. 需要更新锚点/名称（结构性过期，改动机械）**

5. 全文把 `experimental/agent_executor.py` → `agents/agent_executor.py`；把 `agents/crew_agent_executor.py` 的历史描述改写成「v1.15.29 移除」的时间线注记（ANALYSIS §0.2、§0.7、§5；CORE_ENTITIES `:210`、`:586`、`:613`、`:1231`、`:1326`、`:1390`）。
6. 三处默认模型 `gpt-5.4-mini` → `gpt-6-luna`（CORE_ENTITIES `:780`、`:882`；ANALYSIS `:2799`），并在 §1.2 技术栈注明「crewAI 默认模型随版本漂移，勿硬编码」。
7. README `核心源码入口` 补 `src/`；ANALYSIS §1.2 技术栈把向量库改成「Memory: LanceDB（可选 Qdrant Edge）/ Knowledge: ChromaDB 或 Qdrant（经 `crewai/rag` provider）」。
8. ANALYSIS §0.10.1 补 `crewai/rag/` provider 注册表；§9 事件表把 `utilities/events.py` 全改成 `events/`、`events/types/*`。
9. ANALYSIS_SUMMARY.md：把「源码版本 CrewAI v0.100+」改为「crewAI 1.15.x（检查于 2026-12）」，或直接标注「本文基于 1.15.5，见 CHANGES_2026-12.md」。

**C. 建议新增章节（现行有、文档无）**

10. **Skills progressive disclosure**（`skills/tool.py`、`prompts._build_skill_block` 的 `<skills>` / `<available_skills>` 块 + loader 工具）——现有 §0.11/§8 与 RUNTIME_PROMPTS §7 描述的是旧机制。
11. **对话式 Flow 与 Agent 会话**（`flow/conversational*.py`、`experimental/flow_{turns,replies,jobs}.py`、`agent/conversation.py`、对话上下文压缩）。
12. **LLM 层的上下文治理**：`llms/context_window.py`、`llms/retry.py`、BaseLLM 级 context compaction、超大工具结果延迟化（`utilities/tool_result_artifacts.py`、`tools/agent_tools/deferred_tool_result_reader.py`）、`llm_overlay.py`。
13. **可观测性**：`execution.py` 的 `crewai.execution_uuid`、`telemetry/tracing/`（trace events sessions）、`crewai eval`。
14. **A2A**（`a2a/` 整包：auth / extensions(a2ui) / updates{streaming, polling, push_notifications}）。
15. **声明式定义**：`flow/flow_definition.py`、`project/{crew_definition,json_loader,agent_project}.py`。

**D. 文档元数据**

16. 给三份正文补一行「**基线版本 + 核查 commit**」，格式照本文件表头；ANALYSIS（2.7/2026-07-20）与 CORE_ENTITIES（1.6/2026-07-19）当前只写了自己的修订日期，读者无法判断对应哪个 crewAI 版本。
17. `diagrams/*.json` 里 `crewai-memory-recall.dataflow` 的存储节点应改为 LanceDB，并在图注标「基线 1.15.5 / 1.15.39 未变」。

**E. 源码仓库卫生（与文档无关但影响可核查性）**

18. **（已复核，2026-12-03）无需再处理**：`crewAI` 现 checkout 在干净的 `83d7407aa`（v1.15.39+1，工作树 clean），`crew.py:1006` 已是 `def kickoff(`，分析文档副本也不在该树上；污染提交 `f917acbad` / `3d5890896` 不可达，`a82ac951d` 仅由 `stash@{0}` 保活。若要彻底清掉，需要由你本人执行 `git -C /Users/gqli/work/deepagents/crewAI stash clear`（zh-CN 文档已备份到本目录 `zh-CN-upstream/`）。本次核查同样未改动 crewAI 仓库任何内容。

---

## 复核更正（2026-12-03 · 重写 §0.6 Planning 时的实测）

> 本轮把 `CREWAI_ARCHITECTURE_ANALYSIS.md` §0.6 整节重写（13 个小节重排为 0.6.1–0.6.13），
> 过程中撞出下面 8 条。**其中两条纠正的是本文档自身的写法，一条纠正的是我前一轮的判断**。

### 1. 「`Agent(plan=True)`」这套 API 在 crewAI 任何版本都不存在

- **文档前稿**：一整节「分步源码还原」——`execute_task()` 里 `if self.plan:` → `self._create_task_plan(task, context)` → `PlannedTask(raw=plan_text)` → `self._append_plan_to_context(...)` → `self.agent_plans.append(...)`，并自称基线「crewai >= 0.100.x 新版架构」。
- **实测**：`plan: bool = Field(` 全仓 **0 命中**；现行三个字段是 `planning_config`（`agent/core.py:347`）、`planning: bool = False`（`:351`）、`reasoning: bool = False`（`:355`，已 `deprecated=True`）。`_create_task_plan` / `PlannedTask` / `agent_plans` / `_append_plan_to_context` 对 **整个 git 历史**（`git log --all -S`）检索只有两个提交命中：`a82ac951d`（`111111`）与 `3d5890896`（`index on main: a82ac951d 111111`），改动文件是 **`docs/CREWAI_ARCHITECTURE_ANALYSIS.md` 自身**——即把本仓库文档拷进源码仓的污染提交。
- **正确写法**：该节描述的是一个不存在的中间态，已整段移除（现 §0.6.1 只保留核查记录）。

> ⚠️ **方法论警告（给后来做同类核查的人）**：这是**自证循环**。在 `crewAI/` 里 grep 本仓库文档的标识符会命中那两个 `111111` 提交——它们「证明」的正是我们自己的文档。任何「源码里有」的结论都要先确认命中文件不是 `docs/*.md`，且提交在 `HEAD` 的历史里（`git merge-base --is-ancestor`）。这两个提交都**不是** `HEAD` 的祖先，只靠 `stash@{0}` 存活。

### 2. 自称基线 0.100.0 里根本没有 planning 能力

- **实测**：`git show 0.100.0:src/crewai/agent.py`（463 行）中 `plan` / `planning` / `reasoning` **零出现**；该 tag 也没有 `planning_types.py` / `reasoning_handler.py` / `planner_observer.py`，只有 `planning_handler.py`（`CrewPlanner`，即路径 A）。
- **能力实际引入点**：`32d7b4a8d Lorenze/feat/plan execute pattern (#4817)`（2026-03-15）一次性引入 `planning`/`reasoning` 字段 + `PlanningConfig` + `planning_types.py` + `planner_observer.py`，**首个正式 tag `1.11.0`**；`1.0.0` 的 `agent.py` 只有 `reasoning: bool`（`:165`）。
- **影响**：本文档凡以「0.100.x」为对照描述 Agent 侧 planning 的条目，其对照点应为 **1.11.0**（路径 B 起点），0.100.x 只有路径 A。

### 3. `agents/crew_agent_executor.py` 是**已删除**，不是 deprecated

- `c661df981 feat(agents): promote AgentExecutor out of experimental (#8192)`（2026-10-16，首个 tag **1.15.29**）同时删除 `agents/crew_agent_executor.py` 与 `experimental/agent_executor.py`。
- `db264eca3 fix(compat): restore removed import paths with deprecation warnings (#8778)`（2026-10-29）只恢复了 `experimental/agent_executor.py`，且**只有 22 行 re-export shim**（import 时发 `DeprecationWarning`）。
- `CrewAgentExecutor` 没有兼容层：`agents/__init__.py:37-42` 对 `from crewai.agents import CrewAgentExecutor` 直接 `raise ImportError("CrewAgentExecutor has been removed. Use crewai.agents.agent_executor.AgentExecutor.")`；`Agent.executor_class` 默认即 `AgentExecutor`（`agent/core.py:416-424`，字段描述写明 "CrewAgentExecutor has been removed."）。
- **正文已改**：15 处 `experimental/agent_executor.py` → `agents/agent_executor.py`（真实实现 3654 行；`invoke` 在 `:3132`）；`CREWAI_CORE_ENTITIES.md:613` 的「deprecated」措辞改为「已删除 + ImportError」。

### 4. 规划 LLM 默认值：本文第 21 条**结论成立**，但要补一层

- **实测**：`utilities/planning_handler.py:56 self.planning_agent_llm = planning_agent_llm or "gpt-6-luna"`；`git show 1.15.5:.../planning_handler.py` 同处为 `or "gpt-5.4-mini"`；`constants.py:355 DEFAULT_LLM_MODEL = "gpt-6-luna"`。→ 第 21 条与失效点表第 14 行**都对**。
- **需补**：默认兜底发生在 `CrewPlanner` 内，不是字段层。`Crew.planning_llm` 字段默认 **`None`**（`crew.py:353-362`）；`PlanningConfig.llm` 字段默认也是 **`None`**（`planning_config.py:143-149`），语义是「回退 Agent 自己的 LLM」（`planner_observer.py:69 _resolve_llm`）。写「`Crew.planning_llm` 默认 `gpt-6-luna`」会漏掉这层。
- **正文已改**：`CREWAI_CORE_ENTITIES.md:788`、`:890`、`CREWAI_ARCHITECTURE_ANALYSIS.md:2736` 三处旧值 `gpt-5.4-mini` 已按上术口径重写。

### 5. 我前一轮误判了本文第 21 条（记录错法，避免重犯）

前一轮核查时我看到 `gpt-5.4-mini` 在现行代码里只剩 `planning_config.py:73`（**docstring 示例**）与 `flow/human_feedback.py:23,51`（装饰器示例），就断言「第 21 条不成立、planning LLM 默认其实是 `None`」。**这是错的**：只 grep 字段声明与 docstring，漏了 `CrewPlanner.__init__` 里的 `or` 兜底赋值。查默认值必须看**赋值语句**，不能只看 `Field(default=…)`。

### 6. 路径 B 组件名：三个类/字段是虚构的

- `ReasoningAgentExecutor`（文档前稿用来表示「新版规划调度主控」）：**全仓 0 命中**。开与不开 planning **都走同一个 `AgentExecutor` Flow**，差别只在 `generate_plan`（`agents/agent_executor.py:572`）是否产出计划，以及随后走 `has_todos` 还是 `planning_disabled` 分支（`check_todos_available` `:1280-1293`）。
- `TodoItem` 的 `step_id`、`risk_level`：**0 命中**。真实字段见 `utilities/planning_types.py:27-42`（`id` / `step_number` / `description` / `tool_to_use` / `status` / `depends_on` / `result`），状态是 `TodoStatus = pending|running|completed|failed`（`:10`）。
- 「PR#6618 是 `PlannerObserver` 的开发提交」：**未验证**，`git log --all --grep 6618` 0 命中；可复现的引入提交是 `32d7b4a8d (#4817)`。

### 7. Flow 图的缺陷形态：节点名真实、边标签虚构

§0.6.4 的 Mermaid 流程图里**每个方法名都存在**（这正是它比伪代码更难发现的原因），但 **6 条边标签与源码的 `Literal[...]` 返回值不符**：

- `execute_tool_action`（`:1919`）返回 `tool_completed` / `tool_result_is_final`，**不是** `todo_satisfied`——判定由独立的 `check_todo_completion`（`:2534`）做；
- `execute_todo_sequential`（`:1330`）还有一条 `todo_injected` 出口；
- native 分支缺 `native_tool_completed` / `native_finished` / `continue_reasoning` 三条出口；
- 并行分支把 `after_parallel_execution`（`:1585`）当边标签用了，它是个节点；
- `recover_from_parser_error`（`:3093`）/ `recover_from_context_length`（`:3116`）/ `increment_and_continue`（`:2645`）都路由回 `initialized`，不是回到循环顶。

> **核查要点**：LangGraph 式 Flow 的图必须核对每个 `@router/@listen` 方法的 `Literal[...]` 返回值，光 grep 方法名会全绿。

### 8. Lite Agent：类已弃用，但入口没弃用

- `LiteAgent` 类：`@deprecated("LiteAgent is deprecated and will be removed in v2.0.0.", category=FutureWarning)`（`lite_agent.py:189-191`）。
- **但**弃用提示原文推荐的就是 `Agent().kickoff(messages)`（`:197-199`），而 `Agent.kickoff` 的返回类型是 `LiteAgentOutput`（`agent/core.py:1952`、签名 `:1958`）。**别因为输出类名带 `Lite` 就判定该入口过时**——§12 已加辨析说明。

### 10. 本文有 **7 处 `../../OpenHarness/docs/framework-comparison/*` 死链**，本轮已改指本仓库「框架对比」

- **实测**：`docs/OpenHarness/docs/` **不存在**——`OpenHarness/` 是上游源码 checkout（`ohmo/ frontend/ pyproject.toml/ tests/ …`），没有过 `docs/framework-comparison/`。这些链接从写下那天起就没解析过。
- **真实文件在**：`docs/框架对比/framework-comparison/`（`git ls-files` 确认被本仓跟踪）。
- **引用锚点只存在于归档长版**：`_archive/05-plan-mode.md:1344` `## 13. crewAI — 三路径规划（无 write_todos）`、`:244` `### 1.5 正交四维：Plan · 编排者 · 执行单元 · Execute`、`_archive/06-memory.md:1127` `## 3. 检索管线（每个 Task 前）`。**现行精简版没有 CrewAI 专章**：`grep -c CrewAI 05-plan-mode.md` = **0**，X1–X6 taxonomy 命中 **0**；`04-multi-agent.md:64` 有「crewAI | MA4 | Process 定义 | —」。
- **7 处已全部改指**（`ANALYSIS.md:1005/1162/1400/1528/2714/4129` + `CORE_ENTITIES.md:1383`），备份 `/tmp/CREWAI_ARCH.links.bak`、`/tmp/CREWAI_CE.links.bak`。
- **同时标注口径冲突**：`_archive/05 §13` 讲「三路径」，其中 **13.3「路径 ③ Process 编排（隐式计划）」**与本轮重写后的 §0.6 现行两路径（A `Crew.planning` / B `Agent.planning_config`）不一致。链接保留作横向参考，正文写明**以 §0.6 为准**；`_archive` 属归档内容，本轮不改写「框架对比」目录。

### 11. 上一条（原 item 9）自身写错章节号——而且正文并不需要改

- **实测**：`grep -rn utilities/events.py crewai-architecture/*.md` 只有 **3 处命中，全在 CHANGES 本文**（第 127 / 238 / 322 行），**正文 0 命中**。原 item 9 说的「正文 §9 事件表若仍以 `utilities/events.py` 为现行路径需一并改」**没有这张表**，无需动作；正文已在用真实路径：`ANALYSIS.md:3722` `from crewai.events.event_bus import crewai_event_bus`、`:3169` `events/types/memory_events.py:23-79`、`:739` `events/types/llm_events.py:177`。
- **章节号错**：原 item 9 与我前一轮都称它「§9 事件表」。实测 `ANALYSIS.md:3304` 是 `## 9. Tools 系统设计`；事件总线在 **§11**（`:3705` `## 11. 事件总线与 Flow`、`:3709` `### 11.1 事件总线（crewai_event_bus）`）。本文第 127 行的「ANALYSIS §9（事件总线）」应读作 **§11**。
- **包体量**：`events/__init__.py` **410** 行、`events/event_bus.py` **954** 行；`crewAI/lib/crewai/src/crewai/utilities/events.py` 确认**不存在**。
