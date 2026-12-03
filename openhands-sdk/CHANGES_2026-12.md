# Software Agent SDK 文档变更对照（2026-08-05 基线 → 现行 tip）

| 项 | 值 |
|---|---|
| **文档声明基线** | `README.md` 第 4 行「最后整理: 2026-08-05」→ 上游 commit **`b35c2fee8`**（`fix(browser): a browser tool that cannot start should not fail the conversation (#4342)`；author 2026-08-06 / committer 2026-08-05），包版本 **1.40.1** |
| **第二轮校准基线** | `SOURCE_DEEP_DIVE_2026.md` 第 3 行「源码基线：HEAD `152573531c59a…`」→ 该本地链对应的上游 tip 为 **`95cb37b7f`**（`fix(git): keep Azure DevOps clone URLs without a .git suffix (#5986)`，2026-10-14），包版本 **1.54.0** |
| **现行上游 tip** | **`b9b1aa1ed`** — `feat(profiles): add sandbox_grouping_strategy to AgentProfile (OHE-4262) (#7249)`，**2026-12-03**，包版本 **1.66.0** |
| **区间 commit 数** | `b35c2fee8..b9b1aa1ed` = **1057**（含 **41** 个 `Release v*`：v1.41.0 → v1.66.0）<br>`95cb37b7f..b9b1aa1ed` = **628** |
| **区间 diff** | `b35c2fee8 → b9b1aa1ed`：**1652 files changed, 339 827 insertions(+), 28 436 deletions(-)**<br>`95cb37b7f → b9b1aa1ed`：1159 files changed, 151 900 insertions(+), 22 911 deletions(-) |
| **检查日期** | 2026-12-03 |
| **源码仓** | `/Users/gqli/work/deepagents/software-agent-sdk`（只读核对，未 checkout / 未改动 / 未 commit） |

> **结论先说**：本次**不是**「源码基本无变化」。README 的 2026-08-05 基线与现行 tip 之间横跨 **1057 个上游 commit / 26 个 minor release**，四个包的模块树与所有 `L####` 行号锚点全部漂移；`SOURCE_DEEP_DIVE_2026.md` / `COVERAGE_AND_CHANGES.md`（2026-10-15 校准）也落后 tip **628 个 commit**，其中一条被文档记为「静态可定位的缺口」的问题**已在上游修复**。详见 §2、§3。

---

## 1. 版本与基线说明（含两条 `111111` 垃圾提交）

### 1.1 本地 HEAD 链的真实结构

```
c14bfbe9a  author 2026-09-06  "111111"   ← 本地 HEAD（垃圾提交）
e60b01e5a  author 2026-08-05  "111111"   ← 垃圾提交
b9b1aa1ed  author 2026-12-03  feat(profiles): add sandbox_grouping_strategy … (#7249)   ← 真实上游 tip
8d806dc20  author 2026-12-02  Release v1.66.0 (#7245)
```

`git describe --tags HEAD` = `v1.66.0-3-gc14bfbe9a`。

两条 `111111` 与上游 tip 的差异**仅限文档与 `.gitignore`**（已核对）：

| 提交 | 改动内容 |
|---|---|
| `e60b01e5a` | 新增 `docs/ARCHITECTURE{,_PART1,_PART2,_PART3}.md`、`docs/{COMPRESSION_SCHEMES_COMPARISON,CORE_RUNTIME_WALKTHROUGH,PACKAGE_MODULES,README,SDK_RUNTIME_PROMPTS}.md` — 8 个文件，全为新增 |
| `c14bfbe9a` | 改 `.gitignore`、增删改 `docs/*`（含 `PACKAGE_MODULES.md` 删除、`ARCHITECTURE.md` 新增）；另动 `examples/01_standalone_sdk/55_debug_quick.py`、`examples/…/mcp_config.demo.json`、`tests/examples/test_examples.py` |

**关键校验**：`git diff b9b1aa1ed -- openhands-sdk openhands-tools openhands-workspace openhands-agent-server` **输出为空** → 当前工作树的源码 = `b9b1aa1ed` 的源码。因此本文所有 `file:line` 证据可直接在本地工作树打开。

**副作用（重要）**：`c14bfbe9a` 顺带把 `demos/` 加进 `.gitignore`（`.gitignore:121-122`：`# Local demos (may hardcode API keys)` / `demos/`），基线 `.gitignore` 里没有 `demos`。这解释了 §3 表里 #16 那条「demo 路径不在版本库」的成因。

### 1.2 为什么有两套基线

| 文档 | 成文校准点 | 上游 commit | 版本 |
|---|---|---|---|
| `README.md`、`ARCHITECTURE.md`、`ARCHITECTURE_PART1/2/3.md`、`CORE_RUNTIME_WALKTHROUGH.md`、`SDK_RUNTIME_PROMPTS.md`、`COMPRESSION_SCHEMES_COMPARISON.md` | 2026-07-29 ~ 2026-08-05 | `b35c2fee8` | 1.40.1 |
| `SOURCE_DEEP_DIVE_2026.md`、`COVERAGE_AND_CHANGES.md` | 2026-10-15 | `95cb37b7f` | 1.54.0 |

`COVERAGE_AND_CHANGES.md` 只给了证据 ID（S1–S8）和覆盖矩阵，**没写 commit**；精确基线只能从 `SOURCE_DEEP_DIVE_2026.md:3` 的 HEAD SHA 反查。这一点本身就是文档缺陷，见 §5 建议 A1。

### 1.3 参考：各包 py 文件数增长（基线 → tip）

| 包 | 2026-08-05 | 2026-12-03 | 区间 diff（files / + / −） |
|---|---|---|---|
| `openhands-sdk` | 277 | **326** | 234 / +28 952 / −5 541 |
| `openhands-tools` | 89 | **113** | 73 / +6 825 / −1 388 |
| `openhands-workspace` | 10 | **14** | 16 / +1 135 / −98 |
| `openhands-agent-server` | 69 | **117** | 117 / +24 737 / −3 950 |

其它顶层：`clients/` **+80 929 行（全新目录）**、`.agents/` +80 448、`tests/` +108 247。

---

## 2. 重大变更清单（按主题归纳，共 20 项）

区间大，故按主题给条目 + 代表 commit + 现行文件，不逐 commit 罗列。

### 2.1 Conversation 本地 / 远程

1. **`run()` 拆成 `run()` + `_run()`**，外层套 `llm_call_context_scope`。`local_conversation.py:2698`（`run`）/ `:2721`（`_run`）/ `llm/call_context.py:82`。基线只有 `run()` 内联全部逻辑（基线 `:1845`）。
2. **`execution_status` 只能通过 `ConversationState.transition(to, reason)` 改写**，不再直接赋值。`conversation/state.py:831`。代表 commit `ccee494c9 refactor(sdk): change execution_status only through ConversationState.transition (#6620)`（2026-11-12）。这给状态机加了可追溯 reason，也意味着文档里所有「`self._state.execution_status = …`」式描述需换成 `transition`。
3. **新增 `_start_running()`（`:945`）与 `_wait_for_late_mcp_tools()`（`:1848`）**：MCP 慢服务器不再阻塞会话启动（`8273a736f perf: start conversations without waiting for slow MCP servers (#6877)`）。基线无 `_start_running`（grep 计数 0）、无 `_wait_for_late_mcp_tools`（计数 0）。
4. **run 终止语义写进 docstring**：`local_conversation.py:2710-2712` 明确「超迭代上限 / stuck **不抛异常**，`run()` 返回并把 `execution_status` 置 `ERROR`/`STUCK`；`RemoteConversation.run()` 则改抛 `ConversationRunError`」。基线 docstring 无此段。文档的本地/远程对称性描述需补这条。
5. **新增 `run` 预算（budget）上限**：`_budget_exceeded_detail()` + `ConversationErrorEvent(code="MaxBudgetReached")`（`:2818-2826`）。基线已有 7 处 budget 相关代码，但 tip 的 `MaxIterationsReached` 分支细化为「末轮 FINISHED 保留状态而非覆写成 ERROR」（`:2828-2843`）。
6. **新文件**：`conversation/message_request.py`、`conversation/resolution.py`（后者配合 agent-server 的 `resolution_judge.py`）；`conversation/resource_lock_manager.py`、`secret_registry.py`、`stuck_detector.py` 均在区间内改写。

### 2.2 事件溯源 / EventLog

7. **`EventLog.append()` 返回值由 `None` 变为 `int`**（返回落盘 index）：`event_store.py:315`（基线 `:184`）。文档若示例依赖返回值或写「append 无返回」需改。
8. **EventLog 新增游标 / 长度标记 / 坏事件兜底 API**：`get_seq:103`、`index_after_seq:117`、`walk_back:180`、`_unreadable_stand_in:270`（不可读事件的占位替身）、`_marker_path:381` / `_marker_matches_length:384` / `_write_length_marker:396`、`_file_path:451`、`_reset_index:455`。`event_store.py` 333 → **519 行**。这直接强化 `SOURCE_DEEP_DIVE` §4 的「event cursor」方向 —— 上游已把它做实，文档该从「建议补」升级为「已实现，契约如下」。
9. **新事件类型 4 个**：`event/ask_user.py`、`event/message_edit.py`、`event/reaction.py`、`event/security.py`（基线全不存在）。`ReactionEvent` 已进入 `View.append_event` 的 match 分支（`context/view/view.py:130-131`），文档的 View 事件分类表需加一行。
10. **`View` 新增 `observation_disposition.py`**（`2cca5ba05 feat(sdk): expose restart recovery provenance and outcome dispositions (#6778)`）；`view.py` 160 → 165 行，`append_event` 的 match 结构不变（`Condensation` → `apply`、`CondensationRequest` → `unhandled`），**这部分文档仍准确**。

### 2.3 压缩 / Condenser（`COMPRESSION_SCHEMES_COMPARISON.md` 直接受影响）

11. **压缩 prompt 模板一分为二**：`context/condenser/prompts/summarizing_prompt.j2` → **`summarizing_system.j2`（47 行）+ `summarizing_events.j2`**。`git diff` 判为 R094（重命名 + 拆出 events）。
12. **消息角色结构改变**：新增 `_build_summary_messages()`（`llm_summarizing_condenser.py:209`），**instructions 走 `system`、事件正文走 `user`** 两条消息（`:223-226`），不再是「单条 prompt 里拼事件」。`llm_summarizing_condenser.py` 492 → **566 行**；新增 `_leading_system_prompt_index:31`、`get_llm:115`、`_effective_max_tokens:119`。
13. **`_generate_condensation` 增参 `max_event_str_length`**（`:230`），`get_condensation` 重写（`:412`）。
    → 系统提示**文字本身未改**（`summarizing_system.j2` 前 47 行与基线 `summarizing_prompt.j2` 前 47 行一致），所以 `COMPRESSION_SCHEMES_COMPARISON.md` §4.1 的中文译文**内容仍准确，只有文件名与「单模板」表述需改**。

### 2.4 运行时 System Prompt（`SDK_RUNTIME_PROMPTS.md` 直接受影响）

14. **`BrowserSection` 被删除**：基线 `sections/static.py:354 class BrowserSection`（含 `<BROWSER_TOOLS>` 硬编码文本）在 tip 的 `__all__` 中已移除（tip `static.py:28-45` 无 `BrowserSection`）。`<BROWSER_TOOLS>` 改由**已加载工具自己提供使用指引**，落在新 `ToolGuidanceSection`（`static.py:394-395` docstring：「Usage guidance supplied by the loaded tools (e.g. `<BROWSER_TOOLS>`」）。
15. **`enable_browser` 在 Agent 持久化配置里被主动丢弃**：`agent/base.py:282 _drop_retired_enable_browser(...)`。工具侧仍接受 `enable_browser`（`tool/defaults.py:46/115/125`），但「Agent 字段」层面已退役。
16. **prompt snapshot 命名规则变了**：`tests/sdk/context/prompts/snapshots/` 里 **`browser-on/off` 段全部去掉**。基线 29 个 snapshot（`openai__browser-on__secana-on__cli-on.txt` 等）→ tip 19 个（`openai__secana-on__cli-on.txt`），且新增 `project_coordinator__anthropic.txt`、`project_worker__anthropic.txt`、`anthropic__secana-on__cli-on__win32.txt`。
17. **新增 section**：`PersonaSection`（`static.py:103`）、`ToolGuidanceSection`（`:394`）、全新 `sections/project.py`（292 行）；`SoulSection._DEFAULT_SOUL` 改引用 `OPENHANDS_SYSTEM_IDENTITY`（`llm/utils/openhands_provider.py:16-19`，**文本与基线逐字相同** → 文档 `<SOUL>` 译文仍准确）。`presets.py` +140 行。

### 2.5 工具系统与 `tools_map`

18. **`tools_map` 结论仍成立**：`agent/base.py:1027 def tools_map`、`:844 add_runtime_tools`、`_tools:327`；`registry.py` 的 `_REG`/`_USABILITY_REG`（`:34-35`）不变。但**写入方式改了**：tip 用 `updated = {**self._tools, …}; object.__setattr__(self, "_tools", updated)`（`:913-914`、`:968`）取代基线的原地 `self._tools[tool.name] = tool`（基线 `:881`）→ 工具表在语义上被当作不可变快照对待。`registry.py` 199 → **331 行**，新增 `registered_tool_class:221`。
19. **`ThinkTool` 不再是默认工具**：`tool/builtins/__init__.py:55 BUILT_IN_TOOLS = [FinishTool]`（基线 `:43 [FinishTool, ThinkTool]`）；`agent/base.py:172-173` 改为「Add 'ThinkTool' explicitly to enable the think tool」。commit `2f48ccb93 feat(sdk): make ThinkTool opt-in instead of a default tool (#6159)`（2026-10-29）。同时 `BUILT_IN_TOOL_CLASSES` 新增 `ClassifyAndSwitchLLMTool`（新 `tool/builtins/classify_and_switch_llm.py`）。
20. **`delegate` 工具执行器被删除、`delegate` 降级为「只读旧事件」**：`openhands-tools/openhands/tools/delegate/impl.py` **已删除**（commit `135b3511b Remove DelegateExecutor before v1.65.0 (#7195)`，2026-11-29）；`delegate/definition.py:23-27` 把 `DelegateAction` 标注为 *"Legacy delegation action, deprecated since v1.60.0. Use TaskAction for new tasks."*。`DelegateExecutor` 在 tip 的 `openhands-sdk/`+`openhands-tools/` 中 **grep 计数 0**。取而代之的是 `tools/task/`（`definition.py`/`impl.py`/`manager.py`/新 `visualizer.py`）与 `preset/task_outcome.py`。

**新增工具族**（`openhands-tools`，基线全不存在）：`ask_oracle`、`ask_user`、`child_conversation`、`conversation_mentions`、`message_edit`、`reaction`、`project`；另有 `terminal/terminal/process_priority.py`、`terminal/terminal/windows_console.py`、`tom_consult/llm_client.py`。

**新增 SDK 子系统**（文档零覆盖）：`launch/`（`preview/resolve/finalize/errors`）、`automation/`、`errors.py`、`llm/{llm_session,decision,_tokenizer,_response_stream,_message_normalization,call_context,cleanup_profile,meta_profile_store,provider_connection_store}.py`、`llm/utils/providers/openrouter.py`、`mcp/oauth.py`、`plugin/format/`（`claude_code.py`、`agent_plugins.py`、`agent_plugins_mcp.py` + 2 个 JSON Schema）、`plugin/{paths,strict_fetch}.py`、`subagent/scope.py`、`security/defense_in_depth/shell_semantics.py`、`settings/acp_install_catalog.py`、`utils/masking.py`、`logger/_rich_handler.py`、ACP 侧 `agent/{acp_contracts,acp_model_discovery,acp_skills,acp_tracing}.py`。

### 2.6 Agent Server（变化最集中）

- **py 文件 69 → 117**；router 文件 **23 → 31**。新增 router：`acp_router`、`canvas_extensions_router` + `canvas_extensions_bridge_router`、`projects_router`、`provider_connections_router`、`meta_profiles_router`、`experimental_features_router`、`runtime_router`、`docker_runtime/routers.py`。`api.py:28-100` 的 import 清单已完全变样。
- **删除**：`desktop_router.py`、`desktop_service.py`、`docker/wallpaper.svg`。
- **新增子系统**：`docker_runtime/`（`hybrid/mediation/provisioning/proxy/registry/routers/storage` 共 8 文件）、`storage/`（`model/reclaimer/selectors/trash`）、`canvas_extensions/`（`backend/bridge/installed`）、`project_*.py` 8 个 + `projects_router.py`（`fde86c378 feat(agent-server): projects API, coordinator tools, board groups and artifacts (#6602)`）、`conversation_registry.py`、`server_context.py`（`00bce7fdb refactor(agent-server): one ServerContext per (re)initialisation (#6702)`）、`session_protocol.py`、`session_socket.py`、`message_sender.py`、`errors.py` + `exceptions.py`（`a6b92c222`）、`local_secret_resolver.py`、`managed_llm_key.py`、`git_provider_service.py`、`launch.py`、`catalog.py`、`resolution_judge.py`、`openai/usage.py`、`persistence/async_store.py`。
- **`event_service.py` 1873 → 2822 行**。新增 run-slot / 类型化错误：`ServiceInactive`（`98c8cd30d`）、"already running" 类型化（`4b9a72375`）、`run_state_op:362`、`_create_initial_state_sync:933`（现在返回 `(state_update_event, log_length)`）、`subscribe_to_stream_progress` / `unsubscribe_from_stream_progress`（流式增量，配 `event/streaming_delta.py`）。
- **`conversation_lease.py` 281 → 336 行**，`ConversationLease:140`、`claim:167`、`renew:236`、`guarded_write:246`、`release:252` 全在；`d0e4f941c perf(agent-server): poll the conversation lease lock every 2 ms (#6879)`。**文档 S6 结论仍成立。**

### 2.7 插件 / Skills / 实验开关

- `plugin/format/` 新增：可解析 **Claude Code 插件格式**与 OpenHands agent-plugins 格式，附 `plugin-1.0.0.schema.json` / `mcp-1.0.0.schema.json`；`plugin/paths.py`、`plugin/strict_fetch.py`。
- `5c03bde30 feat(hooks): expose per-plugin PLUGIN_ROOT to plugin hook commands (#6542)`；`98de8bf3a feat(agent-server): load user hooks in POST /api/hooks (#5734)`。
- `dc2de227c feat(skills): allow disabling default public skills and catalogs (#6739)`。
- **实验特性闸门（全新治理层）**：`experimental_features.py` + `experimental_features_router.py`（`56d559f66`，2026-11-06），`89469eb67 feat(agent-server): Conversation reactions, the first experimental feature (#6609)`、`14b7007ea` conversation mentions、`329fe5e2f` ask_user、`16decb492` message edit、`fb565cfea` factories flag 全挂在这个闸门后面。文档 §7 安全 / §0 注册路径都没这一层。
- **MCP OAuth**：`mcp/oauth.py`（新）+ `dcbfdd83c feat: enable MCP protocol auto negotiation (#6794)` + `mcp_router` 的 `mcp_oauth_redirect_router`（`api.py:74`）。PART2 §6 无 OAuth 路径。

### 2.8 profiles / sandbox

- **tip 自身这条 commit**：`profiles/agent_profile.py:210 sandbox_grouping_strategy: str | None`，语义为「新会话是起新 sandbox 还是复用已运行 sandbox，取值由宿主定义；null = 宿主默认」，注释明确它**与 `sandbox` 并列、不解析进 `AgentSettings`**（`:205-209`）。
- 同族新增：`9105eac86 feat(profiles): add optional sandbox launch metadata (#6948)`；`profiles/` 六个文件（`agent_profile/store/profile_refs/resolver/seed`）基线已存在，故文档 PART2 的「`profiles/` Agent profile / preset 解析」一行方向正确但深度不足。
- `openhands-workspace` 新增 **`agent_sandbox/`**（`workspace.py` + K8s `deploy/sandboxtemplate.yaml`/`sandboxwarmpool.yaml` + `TESTING.md`）—— 工作区包从「Docker/Cloud/apptainer/remote_api」扩到沙箱池化。

### 2.9 仓库结构

| 顶层变化 | 证据 |
|---|---|
| **新增 `clients/`（TypeScript 客户端）** | `704cbe601 feat: move TypeScript client into monorepo (#4702)`（2026-08-30）；+80 929 行 |
| **删除 `MAINTAINERS`** | `dd1af943c chore: remove stale triage workflow and maintainer roster (#5683)`（2026-10-09） |
| **新增 `.impeccable/`、`setup.py`** | `git ls-tree` 对比 |
| **`.gitignore` 新增 `demos/`** | `.gitignore:121-122`（由本地垃圾提交 `c14bfbe9a` 引入，见 §1.1） |
| **uv workspace 成员未变** | 基线与 tip 的 `[tool.uv.workspace] members` 均为 `openhands-sdk / openhands-tools / openhands-workspace / openhands-agent-server` → PART2「四包」框架**在 uv 意义上仍成立**，但漏了 `clients/` |
| 依赖基线大幅前移 | `litellm 1.93.0 → 1.108.3`；`pytest 9.0.3 → 9.2.0`；`ruff 0.12.10 → 0.17.6`；新增 `constraint-dependencies`：`nodejs-wheel-binaries`、`anyio>=4.14.2`、`pyjwt>=2.14.0`、`cryptography<49 (darwin x86_64)` |

### 2.10 LLM 层

- `514d73491 chore(llm): replace retired claude-sonnet-4-5 with claude-sonnet-5-5 (#7207)` —— 文档里任何示例模型名需核对。
- `ba7c9fbd7 fix(sdk): derive Fernet keys with URL-safe base64 (#7244)` —— **加密 key 派生方式变更**，涉及已持久化凭证的兼容性。
- `c048a1eb8 feat(llm): add DecisionModel with OTEL tracing (#6068)` → `llm/decision.py`。
- `4ca78530c refactor(sdk): keep LLM usage and telemetry in sessions keyed by role (#6690)` → `llm/llm_session.py`。
- `e88e6c768 feat(sdk): consume proxy-advertised request-parameter capabilities (#5502)`。
- `450a8af42` / `f19fb2cf6`：ACP `acp_effort` / Claude reasoning effort 成为一等设置。

---

## 3. 文档失效点清单（22 条）

`file:line` 均指**现行 tip（`b9b1aa1ed`）工作树**，可直接打开。基线行号写作 `b35c2fee8:…:行`。

| # | 旧文档位置 | 旧说法 | 现行事实 | 源码证据 | 严重度 |
|---|---|---|---|---|---|
| 1 | `COMPRESSION_SCHEMES_COMPARISON.md:13`、`:63` | 压缩 prompt 锚点 = `summarizing_prompt.j2` | 该文件**已不存在**，拆成 `summarizing_system.j2` + `summarizing_events.j2` | `openhands-sdk/openhands/sdk/context/condenser/prompts/summarizing_system.j2`（47 行）、`…/summarizing_events.j2`；加载处 `…/context/condenser/llm_summarizing_condenser.py:219-221` | 高 |
| 2 | `ARCHITECTURE_PART1.md:2681`、`:2743`；`CORE_RUNTIME_WALKTHROUGH.md:841`、`:965` | 「5 条事件的 `str(event)` 拼接进 `summarizing_prompt.j2`」（单模板单消息） | 现在是 **两条消息**：instructions→`system`，事件→`user`（`_build_summary_messages`） | `…/context/condenser/llm_summarizing_condenser.py:209-226`（docstring 明确 "instructions are sent as a `system` message and the events … as a `user` message"） | 高 |
| 3 | `SDK_RUNTIME_PROMPTS.md:173-176` | `<BROWSER_TOOLS>` 是 `enable_browser=True` 时的**静态 prompt 段** | `BrowserSection` 已删除；`<BROWSER_TOOLS>` 文本由**加载的工具**提供，落在 `ToolGuidanceSection` | `…/context/prompts/sections/static.py:394-395`（`ToolGuidanceSection` docstring）；`static.py:28-45` 的 `__all__` 无 `BrowserSection`；基线 `b35c2fee8:…static.py:354` 有 `class BrowserSection` | 高 |
| 4 | `SDK_RUNTIME_PROMPTS.md:59`、`:574` | 静态英文 oracle snapshot = `tests/sdk/context/prompts/snapshots/openai__browser-on__secana-on__cli-on.txt` | 该文件**不存在**；命名去掉 `browser-on/off` 段，现为 `openai__secana-on__cli-on.txt`（19 个 snapshot，基线 29 个）；另有 `project_coordinator__anthropic.txt` 等新项 | `tests/sdk/context/prompts/snapshots/openai__secana-on__cli-on.txt`；基线 `b35c2fee8:…/openai__browser-on__secana-on__cli-on.txt` 存在 | 高 |
| 5 | `ARCHITECTURE_PART1.md:1962-1970`（「包装顺序 `local_conversation.py` L388–396」） | 回调顺序 `visualizer → user callbacks → _default(持久化)`，且 `_default` 内**同时**跟踪 `last_user_message_id` | **顺序反过来**：`_default_callback`（持久化）**先于**调用方回调，理由是「不能让订阅者看到一个还没落盘的事件」；`last_user_message_id` 拆到独立的 `_track_last_user_message` 排在**尾部**；另新增 `_flush_pending_reactions` | `…/conversation/impl/local_conversation.py:575-587`（注释 + `composed_list = [_default_callback] + callback_list + [_track_last_user_message, _flush_pending_reactions]`）、`:543-556`、`:559-573`；基线 `b35c2fee8:…local_conversation.py:375` = `callback_list + [_default_callback]` | **高**（语义反转，不只是行号） |
| 6 | `ARCHITECTURE_PART1.md:112`、`:156-164`、`:190`、`:1944`、`:2843`、`:2861` | `DelegateExecutor` 在工具执行器内对子 `LocalConversation` 调同步 `run()` | `DelegateExecutor` **已删除**，`delegate/impl.py` 不存在；`DelegateAction` 标注 deprecated since v1.60.0，「Use TaskAction for new tasks」。全仓 grep `DelegateExecutor` = **0 命中** | `openhands-tools/openhands/tools/delegate/definition.py:23-27`；`impl.py` 由 `135b3511b Remove DelegateExecutor before v1.65.0 (#7195)`（2026-11-29）删除；基线 `b35c2fee8:…delegate/impl.py` 存在 | **高** |
| 7 | `ARCHITECTURE_PART2.md:1711` | `openhands-tools` 内置工具列举为「`terminal`、`file_editor`、`task`、`delegate`…」 | `delegate` 已降级为只读旧事件的遗留模型；默认 preset 实际注册 `Terminal/FileEditor/TaskTracker`（+ 可选 `BrowserToolSet`），`TaskToolSet` 走条件分支 | `openhands-tools/openhands/tools/preset/default.py:56-67` | 中 |
| 8 | `COVERAGE_AND_CHANGES.md:66`（「静态定位到的异常清理缺口」） | 「`subscribe_to_events` 注册后若初始 snapshot/推送抛出非 `TimeoutError`，**id 未返回且未回滚**」；详见深读 §13 | **已在上游修复**：整段被 `except BaseException: self._pub_sub.unsubscribe(subscriber_id); raise` 包住 | `openhands-agent-server/openhands/agent_server/event_service.py:1148-1184`（回滚在 `:1181-1183`）；修复 commit `b0eeceb81 fix(agent-server): stop lost to a queued re-arm; event-socket replay races (#6577)`（2026-11-07）；对照校准点 `95cb37b7f:…event_service.py:960-988`（无回滚，文档当时正确） | **高**（文档把已修问题写成现存缺口） |
| 9 | `ARCHITECTURE_PART1.md:1443` | 「见 `event_service.py` L702+、L1223+」 | 锚点全部漂移：`send_message` 现 `:994`；`_rerun_requested` 消费点现 `:1679`、`:1904-1917`。基线 `b35c2fee8:…event_service.py:702` **恰好等于文档写的 L702** → 证实这批行号是按 2026-08-05 树写的 | `…/agent_server/event_service.py:994`、`:1679`、`:1904-1917` | 高（行号） |
| 10 | `ARCHITECTURE_PART1.md:721`、`:1319`、`:1814` | `run()` L1800+ / `send_message` L1705+ / `arun` L1973+ | tip：`run()` `:2698`、新增 `_run()` `:2721`、`send_message` `:2488`、`arun` `:2905`（基线 `:1845` / `:1749` / `:2011`） | `…/conversation/impl/local_conversation.py:2488,2698,2721,2905` | 高（行号） |
| 11 | `ARCHITECTURE_PART1.md:1319` | 「`agent/agent.py` `astep` L880+（`_released_state_lock_during_io`）」 | tip：`step()` `agent.py:846`、`astep()` `agent.py:1060`（基线 `:614`/`:799`）；`_released_state_lock_during_io` 调用点 `:823,1171,1267,1325`，定义 `conversation/base.py:281`、`impl/local_conversation.py:2664` | `…/agent/agent.py:846,1060` | 高（行号） |
| 12 | `ARCHITECTURE_PART1.md:1401`、`:3047` | 「`run()` 在 step 设 FINISHED 后故意不在本圈 break（L1903–1910）」 | 结论**仍成立**，但注释位置在 `:2807`（`# Note: We intentionally do NOT check for FINISHED status here.`；基线 `:1941`）；且 FINISHED 分支现在还先查 `find_pending_ask_back(self._state.walk_back())` 才决定 break（`:2749-2751`） | `…/conversation/impl/local_conversation.py:2749-2751,2807` | 中（结论对，行号与前置条件变） |
| 13 | `ARCHITECTURE_PART1.md:1417` | 「`send_message` 仅将 FINISHED/STUCK 重置为 IDLE（L1730–1736）」 | 结论对（`WAITING_FOR_CONFIRMATION` 仍不重置），但改写为 `self._state.transition(IDLE, "new user message after the run ended")`，位置 `:2513-2520`（基线 `:1774-1780` 是直接赋值） | `…/conversation/impl/local_conversation.py:2513-2520`；`…/conversation/state.py:831 def transition` | 中 |
| 14 | `ARCHITECTURE_PART1.md:2273` | 「`state.view` 增量算法（`state.py` L336+）」 | 算法**完全一致**（leaf 命中缓存 → 线性 tail replay → 否则 `from_events` 全量），但位置 `state.py:510-560`（基线 `:337-380`）；tip 还新增 `rebuild_view` 的失败缓存处理 | `…/conversation/state.py:510,532-540,552-553,562-574` | 低（仅行号） |
| 15 | `ARCHITECTURE_PART3.md §8`、`CORE_RUNTIME_WALKTHROUGH.md:634` | `EventLog.append()` 落盘 + leaf 推进；「append 写盘 + leaf」表 | `append()` **现在返回 `int`**（`:315`，基线返回 `None`）；新增 `get_seq/index_after_seq/walk_back/_unreadable_stand_in/_write_length_marker` 一整套游标与坏事件机制 | `…/conversation/event_store.py:103,117,180,270,315,381,396` | 中 |
| 16 | `CORE_RUNTIME_WALKTHROUGH.md:27`、`SDK_RUNTIME_PROMPTS.md:564` | 「本地 demo：`demos/plan_then_subagent_demo.py`」 | 该路径**从未进过版本库**（`git log --all -- 'demos/*'` 无记录）。它是本地未跟踪文件；现行 `.gitignore:121-122` 已把 `demos/` 忽略（该忽略规则由本地垃圾提交 `c14bfbe9a` 引入） | `.gitignore:121-122`；官方示例应引 `examples/01_standalone_sdk/24_planning_agent_workflow.py` 与 `42_file_based_subagents.py`（两者基线/tip 均在） | 中 |
| 17 | `ARCHITECTURE_PART1.md:92` | `FileStore` 位于 `openhands/sdk/context/file_store/` | **基线与 tip 都不存在该目录**；真实位置 `openhands/sdk/io/{base,local,memory}.py`。PART3:22 已写勘误，PART1 正文表格未同步 | `openhands-sdk/openhands/sdk/io/{base,local,memory}.py`；`git cat-file -e <ref>:…/context/file_store/` 两个 ref 均失败 | 中（历史遗留，非本次变更） |
| 18 | `ARCHITECTURE_PART1.md:1478`、`:1517` | 工具位置 `openhands/tools/terminal/bash.py`、`openhands/tools/file_editor/file_editor.py` | **基线与 tip 都不存在**：实际 `tools/terminal/impl.py` + `tools/terminal/terminal/`；`tools/file_editor/{editor,impl}.py` | `git ls-tree -r b9b1aa1ed openhands-tools/openhands/tools/{terminal,file_editor}` | 中（历史遗留） |
| 19 | `ARCHITECTURE_PART2.md §5.1`（`Toolkit` / `SandboxedToolExecutor` / `self._tools_map`） | 示例代码里的 `self._tools_map: dict[str, Tool]` | 类与字段名**不存在**（`tool/_toolkit.py` 两个 ref 都缺）。真实字段是 `Agent._tools`（`agent/base.py:327`）+ 属性 `tools_map`（`:1027`）。文档 PART2:122 已标注 §5.1 为设计示意 → 需保留标注但把字段名换成真名 | `…/agent/base.py:327,1027` | 低（已自标注） |
| 20 | `ARCHITECTURE_PART2.md §8.1`（四包表） | 顶层只有四包 | uv workspace 成员**确实仍是四包**（结论成立），但仓库根已新增 `clients/`（TypeScript，+80 929 行）、`setup.py`、`.impeccable/`，删除 `MAINTAINERS`；agent-server 内部新增 `docker_runtime/`、`storage/`、`canvas_extensions/`、`project_*` 等成组子系统 | `git diff --name-status b35c2fee8 b9b1aa1ed -- clients MAINTAINERS setup.py`；`704cbe601`（2026-08-30）、`dd1af943c`（2026-10-09） | 中 |
| 21 | `COVERAGE_AND_CHANGES.md §3` 覆盖矩阵 | 「Event sourcing / 补 event cursor、View 游标与重连」「Workspace / 零散」「多租户/恢复 / 不足」列为待补 | 上游已把 cursor 与恢复做实（EventLog `get_seq`/`index_after_seq`/`walk_back`、`_unreadable_stand_in`、`2cca5ba05` restart recovery provenance）；`openhands-workspace` 新增 `agent_sandbox/` 池化。矩阵的「缺口」列需重新判定 | 同 #15；`2cca5ba05`（在 `95cb37b7f..b9b1aa1ed` 内）；`openhands-workspace/openhands/workspace/agent_sandbox/workspace.py` | 中 |
| 22 | 全套文档 | 无「实验特性闸门」概念 | 新增 `experimental_features.py` + `experimental_features_router.py`，`reaction` / `conversation_mentions` / `ask_user` / `message_edit` / `factories` 全部**默认关闭、可用户开关** | `openhands-agent-server/openhands/agent_server/experimental_features.py`、`experimental_features_router.py`；`89469eb67`、`56d559f66` | 高（缺失） |

**行号锚点整体结论**：文档里的 29 处 `L####` 锚点几乎全部是按 2026-08-05 树写的（抽样 6 处与基线实际行号误差 < 60 行），到 tip 平均偏移 **+700 ～ +1000 行**。因此 PART1/PART2 的行号必须整体重锚，或改成「符号锚点」（`类名#方法名`）以免每次 release 都失效。

---

## 4. 仍然成立的部分

逐条核查后，以下论断在 tip（1.66.0）上**依然准确**，可放心引用：

1. **单一运行时工具表**：`Agent._tools` + `tools_map` 属性；MCP 工具经 `MCPToolDefinition`（`mcp/tool.py:291`）合并进同一张表，Skills 多数走 prompt 而非 per-skill tool。`agent/base.py:327,844,1027`；`tool/registry.py:34-35`（`_REG`/`_USABILITY_REG`）。PART2 §0 的「两层注册」框架仍对。
2. **双层安全结构未动**：`security/` 17 个文件基线/tip **完全一致**，仅新增 `defense_in_depth/shell_semantics.py`。`analyzer.py`、`llm_analyzer.py`、`ensemble.py`、`confirmation_policy.py`、`grayswan/`、`toolshield_*`、`risk.py`、`shell_parser.py` 全在。PART2 §7 成立。
3. **Event → View → messages 的核心机制不变**：`View.append_event`（`context/view/view.py:112-142`）仍是 `Condensation → apply()`、`CondensationRequest → unhandled_condensation_request=True`、非 LLMConvertible 不进 View；`Condensation.apply`（`event/condenser.py:83-93`）**逐字节未改**（`git diff` 对该文件为空，132 行 → 132 行）；`CondensationSummaryEvent` 仍是动态生成、不落盘（`event/condenser.py:52-77` `summary_event`，id = `{condensation.id}-summary`；类定义 `:120`）。WALKTHROUGH 三大部分（折叠 / T0–T5 / 磁盘 JSON）主干可信。
4. **`ConversationLease` 全套仍在并增强**：`conversation_lease.py:140/167/236/246/252`，含 owner/generation/续租/`guarded_write`，还有 `tests/agent_server/stress/test_lease_contention.py`。`COVERAGE_AND_CHANGES.md` S6 有效。
5. **FIFOLock / 状态锁语义不变**：`conversation/fifo_lock.py` 仍在；`_step_holds_state_lock`（#3485）基线就有 10 处，tip 在 `:2797`、`:3093` 仍在用。PART1 §3.6 各场景（A–F）的锁语义描述成立，只是行号要换。
6. **GoalController / `run_goal` 仍在**：`conversation/goal/controller.py:92`、`goal/runner.py:33`，另有新 `goal/judge.py`、`goal/prompts.py`。PART1 §7 结论「不 fork 会话、共用 ConversationState」方向未变。
7. **`LocalWorkspace` 归属正确**：`openhands-sdk/openhands/sdk/workspace/local.py` 基线/tip 都在；`openhands-workspace` 仍只提供远程/容器后端（`docker/`、`cloud/`、`apptainer/`、`remote_api/`、新 `agent_sandbox/`）。PART2:1993 的勘误**准确**。
8. **`<SOUL>` 系统身份文本逐字未变**：`OPENHANDS_SYSTEM_IDENTITY`（`llm/utils/openhands_provider.py:16-19`）= 基线 `_DEFAULT_SOUL` 原文 → SDK_RUNTIME_PROMPTS 的 `<SOUL>` 中文译文无需改。
9. **压缩摘要 prompt 的正文内容未改**：`summarizing_system.j2` 的 47 行与基线 `summarizing_prompt.j2` 前 47 行**一致**（USER_CONTEXT / TASK_TRACKING / COMPLETED / PENDING / CURRENT_STATE / CODE_STATE / TESTS / CHANGES / DEPS / VERSION_CONTROL_STATUS、PRIORITIZE、SKIP、示例格式）。`COMPRESSION_SCHEMES_COMPARISON.md` §4.1 的**语义与「分区状态摘要」定性仍准确**，跨项目对比结论（§2、§5）不受影响。
10. **`FileStore` 实现位置**：`io/{base,cache,local,memory}.py` 基线/tip 完全相同 —— PART3:22 的勘误准确。
11. **`observability/` 三文件未变**（`__init__.py`/`laminar.py`/`utils.py`）、**`skills/` 九文件未变**、**`tool/builtins/` 主干未变**（仅增 `classify_and_switch_llm.py`）。PART3 §9 可信。
12. **`session_socket.py`（深读 §13 引用）确实存在**（608 行，`2ab274897` 2026-09-03 引入）—— 对 2026-10-15 校准点而言引用正确；只是若拿它去对照 2026-08-05 基线树会找不到（基线无此文件）。

---

## 5. 建议

**A. 文档自身的三处硬缺陷（与上游无关，优先修）**

- **A1 缺 commit 基线**：`COVERAGE_AND_CHANGES.md` §1 只有证据 ID，没有 commit SHA/版本。建议每个文档头部加一行 `基线: b9b1aa1ed / v1.66.0 / 2026-12-03`，并说明「行号锚点仅在基线有效」。
- **A2 行号锚点不可持续**：29 处 `L####` 已整体作废。建议改用**符号锚点**（`LocalConversation._run` / `ConversationState.view` / `EventService.subscribe_to_events`），或在每章末附「基线行号 ↔ 现行行号」对照表（本文 §3 可直接搬运）。
- **A3 引用未跟踪文件**：`demos/plan_then_subagent_demo.py` 不在版本库（且现已被 `.gitignore` 覆盖）。改引 `examples/01_standalone_sdk/24_planning_agent_workflow.py` 与 `42_file_based_subagents.py`。

**B. 必须改的失效点（按优先级）**

1. `COVERAGE_AND_CHANGES.md:66` 与 `SOURCE_DEEP_DIVE_2026.md` §13：把「订阅异常清理缺口」标注为 **已于 `b0eeceb81`（2026-11-07）修复**，保留原分析作为「曾存在的模式」，并补现行 `except BaseException` 回滚契约（`event_service.py:1181-1183`）。
2. `COMPRESSION_SCHEMES_COMPARISON.md:13/63`：锚点改 `summarizing_system.j2` + `summarizing_events.j2`，并加一句「system/user 双消息，见 `llm_summarizing_condenser.py:209-226`」；§4.1 正文保留。
3. `SDK_RUNTIME_PROMPTS.md:59/173-176/574`：删掉 `BrowserSection` 叙述，改述为「`<BROWSER_TOOLS>` 由加载的工具提供（`ToolGuidanceSection`，`static.py:394`）」；snapshot 名去掉 `browser-*` 段；补 `PersonaSection`、`sections/project.py`、`project_*` 两个新 snapshot。
4. `ARCHITECTURE_PART1.md` 第 5/7 章 + `ARCHITECTURE_PART2.md:1711`：`DelegateExecutor` 段落改写为「已删除（`135b3511b`）；`delegate` 为 deprecated 只读遗留模型，现行路径是 `TaskToolSet` + `tools/task/manager.py`」。§7「`task` vs `delegate`」对比要重做 —— 这是 PART1 里唯一**机制级**失效的多 Agent 叙述。
5. `ARCHITECTURE_PART1.md:1962-1970`：修正回调顺序（持久化在前），并补 `_track_last_user_message` 尾置 + `_flush_pending_reactions`（`local_conversation.py:575-587`）。这条是本次核查中**唯一语义反转**，最值得单独写一小节。

**C. 需要新增的章节（当前完全空白）**

- **实验特性闸门**（`experimental_features{,_router}.py`）：`reaction`/`ask_user`/`message_edit`/`conversation_mentions`/`factories` 的默认关闭与用户开关 → 直接影响 PART2 §0 注册路径与 §7 安全。
- **Agent Server 模块地图重画**：`docker_runtime/`（hybrid/mediation/provisioning/proxy/registry/storage）、`storage/`（trash/reclaimer/selectors）、`canvas_extensions/`、`project_*` + `projects_router`、`conversation_registry`、`server_context`、`session_protocol`/`session_socket`、`message_sender`、`launch.py`、`errors`+`exceptions`、`resolution_judge`、`openai/usage`、`persistence/async_store`。router 从 23 增到 31。
- **`launch/` 与 `automation/`**：SDK 侧新增的会话启动/预览/收尾与自动化层，与 PART1 §3 的「如何起一个 Conversation」直接相关。
- **LLM 会话化与 profile 栈**：`llm_session.py`（按 role 键控用量/telemetry）、`decision.py`（`DecisionModel` + OTEL）、`llm_profile_store` / `meta_profile_store` / `provider_connection_store` / `profiles/`（含 tip 的 `sandbox_grouping_strategy`）。
- **MCP OAuth 与协议自动协商**（`mcp/oauth.py`、`mcp_oauth_redirect_router`）。
- **`plugin/format/`**：Claude Code 插件格式兼容 + JSON Schema 契约，PART2 §0 的插件路径需扩写。
- **仓库层**：`clients/typescript`（+80 929 行，typed client，`0275e714d`）、`.agents/skills/verify-{sdk,agent-server}`（228 个文件、S01–S21 + F20–F22 feature map）—— 后者其实是很好的「官方验收清单」，可直接拿来做 §4/§5 的演练脚本。

**D. 维护流程**

- 上游 26 个 release / 1057 commit 的跨度说明：**每季度做一次 `CHANGES_*.md` 增量对照**，并把「上游 tip SHA」写进 `README.md` 而不是「最后整理日期」。
- 建议在下轮校准前 `git fetch` 更新本地 checkout —— 现工作树源码停在 `b9b1aa1ed`（2026-12-03），tag 到 `v1.66.0`，此后是否有新版本**未验证**（本次未联网核对上游远端）。
- 复用现成上游验收资产：`.agents/skills/verify-sdk/programs/S01..S21`、`.agents/skills/verify-agent-server/references/feature-map/`。它们由上游维护，比自写 checklist 更贴近真实契约；`COVERAGE_AND_CHANGES.md` §4 的「审计/演练清单」可直接映射到这些 program。

**E. 未验证项（明确标注）**

- 上游 `b9b1aa1ed` 之后是否已有新 commit / v1.67.x —— 未联网核对。
- §3 各行号只做了**静态源码核对**，未运行测试或端到端（本地 checkout 的 `.venv` 未装 pytest；沿用 `COVERAGE_AND_CHANGES.md` §5 的限制口径）。
- `Fernet` key 派生变更（`ba7c9fbd7`）对**已落盘凭证**的实际兼容性影响 —— 需迁移测试，本文未验证。
- `clients/typescript` 与 Python SDK 的契约一致性 —— 未核对。
