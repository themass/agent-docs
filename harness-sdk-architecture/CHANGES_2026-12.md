# Harness SDK 架构文档变更对照（基线 → 2026-12-02 HEAD）

- **基线 commit**：`7a0f7bab2`（2026-10-21，tag `python/v1.62.0` / `typescript/v1.22.0`）——SUPPLEMENT 撰写时源码所在的 release。
  ARCHITECTURE.md 更早（docs 仓库最后一次涉及该文档的提交是 2026-10-08 `edcfba09`），其源码对应点约为 `b340edbbf`（2026-10-08，`python/v1.59.0` 之后）。
- **现行 commit**：`25e767bbe`（2026-12-02，tag `python/v1.69.0`）— `fix(context-manager): keep the current request through mid-loop summarization (Python) (#6611)`
- **检查日期**：2026-12-03
- **差异规模**：`git log 7a0f7bab2..HEAD -- strands-py/ harness-py/` = **192 个提交**；`strands-py/src/strands/` **168 个文件变动，+14419 / −3132 行**；新增 44 个源码文件。版本跨度 `python/v1.62.0 → v1.69.0`（7 个 minor），`harness-python/v0.3.1 → v0.6.0`。
- 源码仓库全程只读，未 checkout、未修改。

---

## 1. 版本与基线说明（含与 SUPPLEMENT §0 勘误表的关系）

### 1.1 两份文档的基线不同，必须分开对照

| 文档 | 撰写时点 | 源码基线 | 到 HEAD 的距离 |
|---|---|---|---|
| `ARCHITECTURE.md` | ≤ 2026-10-08 | 约 `b340edbbf`（2026-10-08） | 更远，失效点更多 |
| `SUPPLEMENT.md` | 2026-10-21（§0 已做过一轮源码核实） | `7a0f7bab2`（2026-10-21，`v1.62.0`） | 192 个提交 |

两份文档都已被 2026-11 的三次 **breaking** 改动正面命中：`228990b03`（injection 写入历史，2026-11-12）、`84d814b31`（offload 条件粒度，2026-11-18）、`f055982b1`（context manager 出 experimental + stash→archive 改名，2026-11-24）。另有 `d6c5fae7c`（harness 改用 SDK vended subagent，2026-11-20）把 §2.8 / §8 整节的代码位置搬走了。

### 1.2 与 SUPPLEMENT §0 勘误表的关系（不重复报）

SUPPLEMENT §0 的 5 条勘误，本次逐条复查结论：

| §0 勘误项 | 现行源码 | 结论 |
|---|---|---|
| Session 有两套机制（`message_<id>.json` / `snapshot_latest.json`） | `strands-py/src/strands/session/file_session_manager.py:27`（`MESSAGE_PREFIX = "message_"`）、`snapshot_session_manager.py:108-109` | **仍成立**（但 §3.3 的"多智能体只有 Snapshot 支持"另算，见 §3） |
| `Stash` 在 `strands/_context_manager/stash.py` | **该文件已不存在**，改名 `archive.py`（`f055982b1`） | 已被源码变化推翻，本文按"变更"处理，不重复 §0 |
| `"auto"/"agentic"` 定义在 `context_manager.py`；`presets.py` 是另外四个策略预设 | `context_manager.py:47`（`CONTEXT_MANAGER_PRESETS`）、`presets.py:26-31` | **仍成立** |
| `GoalLoop` 是 strands-py 的 vended plugin | `strands-py/src/strands/vended_plugins/goal/plugin.py:208` | **仍成立** |
| 不存在独立 Plan 插件；`harness-py/plugins/` 只有 `environment.py` + `todos.py` | `harness-py/src/strands_harness/plugins/`（两个文件） | **仍成立** |

本文**不再重复** §0 已修掉的 5 项。凡是"基线时就已经不准确"的论断，我在 §3 的"成因"列标为 `撰写时即不准确`，与"源码变更导致失效"区分开——这既是事实澄清，也避免把文档 bug 误记成上游 breaking。

---

## 2. 重大变更清单（按主题）

图例：**A** = 影响 `ARCHITECTURE.md`，**S** = 影响 `SUPPLEMENT.md`，`!` = breaking。

### 2.1 Context Manager / 压缩策略（变动最集中）

| # | 变更内容 | 证据 | 影响 |
|---|---|---|---|
| C1 `!` | **ContextManager 从 experimental 毕业 + `Stash` → `Archive` 改名**（`f055982b1`，2026-11-24）。新增稳定入口 `strands.context_manager`；`strands.experimental.context_manager` 降级为会发 `DeprecationWarning` 的 re-export 壳（声明 v1.68.0 移除）；`Stash`→`Archive`、`StashConfig`→`ArchiveConfig`、`stash_is_durable`→`archive_is_durable`、`ContextManager(stash=)`→`archive=` | `strands-py/src/strands/context_manager/__init__.py:1-39`；`strands-py/src/strands/experimental/context_manager/__init__.py:1-52`；`_context_manager/{stash.py => archive.py}`（rename，123 行变动）；`_context_manager/context_manager.py:50-54`（`_ARCHIVE_KEYWORDS`、`_RENAMED_ATTRIBUTES`） | A + S |
| C2 `!` | **offload 条件决定作用粒度**（`84d814b31`，2026-11-18）。条件参数改名：`threshold` → `block_threshold`，`utilization` → `context_utilization`；条件可写 share 字符串（`"85%"`/`"70%"`）。新增 `conditions.py`、`target.py`、`placeholder.py`、`message_trimming.py`、`content_rendering.py`、`types/offload.py`（`OffloadedBlock` / `OffloadMethod`） | `_context_manager/strategies/offload/conditions.py:31-42,77-88`；`_context_manager/context_manager.py:112-115`；`strands/types/offload.py:7-20` | A + S |
| C3 | **`_AUTO_SUMMARIZE_UTILIZATION` 从 `0.85`（float）改为 `"85%"`（str）**。其余三个常量数值不变：`_AUTO_TRUNCATE_THRESHOLD = 1_500`、`_AGENTIC_TRUNCATE_THRESHOLD = 8_000`、`_TRUNCATE_PREVIEW_TOKENS = 750` | 现行 `context_manager.py:42-45`；基线 `git show 7a0f7bab2:...context_manager.py` 第 31-34 行为 `0.85` | S（§5.2 常量块） |
| C4 | **`agentic` 预设的摘要门槛从 `utilization=1` 变为 `context_utilization="100%"`**（语义同、写法变）；`from_strategy()` 现在对 `None`/`False` 返回 `None`、对未知字符串抛带预设列表的 `ValueError` | `context_manager.py:207-224`（基线同位置为 `.when(utilization=1, preserve_recent=4)`） | A + S |
| C5 | **摘要模型改为 Agent 主模型**（`8bc56c4a2`，2026-11-20）。解析顺序由 `strategy.model > agent.aux_model` 改为 `strategy.model > agent.model`；`aux_model` 不再参与上下文摘要 | `_context_manager/strategies/offload/summarize.py:106-120,117,272`；`git show 8bc56c4a2`（docstring 与 `_resolve_model` 两处 `-`/`+`） | A + S |
| C6 | **HEAD 修复：循环中摘要保留"本轮请求"**（`25e767bbe`）。新增 `BeforeInvocationEvent` 回调（`HookOrder.SDK_LAST`）给 prompt 打 turn-opener 标记；`EmergencyTruncateStrategy` 不再删掉开启本轮的 user 消息；新增 `mark_turn_opener` / `is_turn_opener` / `current_turn_opener` | `context_manager.py:305-319`；`strategies/offload/base.py:395-402,457-490`；新增测试 `strands-py/tests/.../test_current_turn_opener.py`（+444 行） | A + S |
| C7 | **`EmergencyTruncateStrategy` 重写**：不再是 `TruncateStrategy` 子类，且从 `strategies/offload/truncate.py` 移到 `strategies/offload/base.py`。`_EMERGENCY_REMOVAL_RATIO = 0.2` **数值不变**（位置两处都变了：基线 `truncate.py:121` → 现行 `base.py:360`）；现在被移除的消息留下 elision 标记，且会拒绝"删到当前请求"的情形 | 基线 `truncate.py:121-175` → 现行 `base.py:360,363-402`；`placeholder.py:92-95` | S（§5.3 末段） |
| C8 | **利用率口径改为"整个请求"**（`81e6d5c3f`，2026-11-17）：token 计数由 `agent.model.count_tokens(messages)` 改为 `ModelProxy(...).count_tokens()` / `_count_request_tokens()`（含 system prompt 与 tool specs）；检索失败按 error 上报 | `context_manager.py:383-399`；`models/_model_proxy.py`（新增 438 行）；基线 `context_manager.py` 同函数用 `agent.model.count_tokens` | A + S |
| C9 | **摘要与其后调用重放同一批工具 specs**（`4a7f0651e`，2026-11-23）；**移除区间按对象身份解析**，避免 await 之后索引漂移（`3e5217136`，2026-11-20） | `strategies/offload/summarize.py:373-426`（`_bridge_opener` / `_run_request`） | S |
| C10 | **`Model.summarize()` 成为 Model 协议的一等能力**：客户端基础实现 + Anthropic 服务端按需 compaction（`75a0cdd99` / `a83884a13`）；新增 `models/_summarize.py`（`SummarizeResult`） | `strands/models/model.py:438-449`、`model.py:262`（`model_info`）、`model.py:492`（`estimate_utilization`）；`models/_summarize.py` | A + S |
| C11 | `_context_manager/methods/summarize.py` **被删除**（169 行），`SummarizeConfig` 迁到 `strategies/offload/summarize.py:63` | `git diff --stat 7a0f7bab2 HEAD`：`_context_manager/methods/summarize.py \| 169 -----` | S（§5.1 模块树） |
| C12 | ⚠️ **"dynamic tool loading" 预设只在 TypeScript 侧落地**，Python 侧没有对应模块（提交 #5699 未触碰 `strands-py/src/`） | `git show 50a6fea25 --stat \| grep -c strands-py/src` = 0；`_context_manager/strategies/` 下只有 `offload/` | 对两份 Python 文档无影响，但勿据此推断 Python 有 deferred tool loading |

### 2.2 上下文注入语义（两份文档的核心论断都被推翻）

| # | 变更内容 | 证据 | 影响 |
|---|---|---|---|
| I1 `!` | **`ContextInjector` 不再"临时注入"**：改为把渲染出的文本作为 `injected` 块**写进 `agent.messages` 里最新一条 user 消息**，同时写入本次调用的副本；该块会进入 snapshot session（`File`/`S3` session 因为逐条落盘所以留不住）。同一 injector 对同一条消息最多写一块 | `strands-py/src/strands/vended_plugins/context_injector/plugin.py:43-52`（docstring）、`plugin.py:120-143`（`history[-1] = _with_block(latest, block, position)`）；`strands/types/content.py:116-124,145,162`（`InjectedBlock`）；提交 `228990b03`（2026-11-12，python）/ `a5de0eed3`（ts） | A（IV.8/IV.9）+ S（§4.1/§7.3） |
| I2 | **`MemoryManager` 的注入仍然是 ephemeral middleware**（`InvokeModelStage.Input`），"without touching durable history"——基线与 HEAD 都如此。也就是说文档把两者的持久化属性说反了 | `memory/memory_manager.py:628-645`（HEAD）；`git show 7a0f7bab2:...memory_manager.py` 同一实现已存在 | A + S（属"撰写时即不准确"） |
| I3 | harness 的 memory 注入策略 = SDK 默认 `userTurn`（不覆写）；`InjectionTrigger = Literal["userTurn", "everyTurn"]` | `harness-py/src/strands_harness/memory.py:86`（"the SDK's `userTurn` default is the harness policy"）；`strands/injection/types.py:19`（基线同值） | A（§2.4 / §IV，`onNewUserMessage` 从未存在）+ S |

### 2.3 Session

| # | 变更内容 | 证据 | 影响 |
|---|---|---|---|
| S1 `!` | **`context_manager` 与 `RepositorySessionManager`（含 `FileSessionManager`）互斥：Agent 构造时直接 raise**（`c3e76bccf`，2026-10-23）。理由：逐消息落盘存不下 context manager 对历史的就地改写与 archive 内容 | `strands-py/src/strands/agent/agent.py:451-456`；`session/repository_session_manager.py:35-40`（类 docstring 新增说明） | A + S（§3.3 选型表必须重写） |
| S2 | `FileSessionManager` 安全加固：读文件用 `O_NOFOLLOW` opener；POSIX 下 storage dir 若 group/other 可读则 `UserWarning`；新目录 `0o700` | `session/file_session_manager.py:31-34,66-83,138-155`；提交 `2bedc1921`（2026-11-17） | S（§3.1 写盘机制段落可补强，不算失效） |
| S3 | `redact_latest_message` 语义改为"redact 持有该消息的 record"（按对象身份或 `tracking_id`；都不匹配时按 role 匹配 latest） | `session/repository_session_manager.py:103-140` | S |
| S4 | snapshot 内联的 context manager 数据键 `stash` → `archive`（读时向后兼容 `stash`，写只写 `archive`）；Snapshot 信封是 `{scope, schema_version, data, app_data, created_at}` | `session/snapshot_session_manager.py:696-740`；`types/_snapshot.py:48-55` | S（§3.2 JSON 举例） |

### 2.4 子 Agent / 多智能体（代码位置整体搬迁）

| # | 变更内容 | 证据 | 影响 |
|---|---|---|---|
| M1 `!` | **harness 改用 SDK vended subagent 工具**（`d6c5fae7c`，2026-11-20）。`harness-py/.../tools/subagent.py` 从 745 行缩到 94 行，只留 `build_default_subagent()`；Axis / Option / Preset / AgentSpec / `_fork_messages` / `_SubagentTool` 全部搬到 SDK | `git diff --stat 7a0f7bab2 HEAD -- harness-py/src/strands_harness/tools/subagent.py`（−745）；`harness-py/src/strands_harness/tools/subagent.py:1-94`（现行全文）；`strands/multiagent/spec.py:45-121`；`strands/vended_tools/subagent/subagent.py:113,149,344` | A（§2.8）+ S（§8） |
| M2 | **`_resolve_spec` → `_resolve_specs`（复数）**，签名与所在文件都变；被 `subagent` / `graph` / `swarm` 三个 vended 工具共用 | `strands/multiagent/spec.py:246`；调用点 `vended_tools/subagent/subagent.py:397`、`vended_tools/graph/graph.py:185`、`vended_tools/swarm/swarm.py:176`；基线为 `harness-py/.../subagent.py:253` | A + S（§8.2） |
| M3 | **`Preset` 去掉 `context` 与 `last_messages` 两个字段**（现行只有 `instructions`/`tools`/`model`/`description`）；`Choice.options` 类型收紧为 `Sequence[str \| Option]` | `strands/multiagent/spec.py:71-77,106-112`；基线 `git show 7a0f7bab2:harness-py/.../subagent.py` 第 111-119 行含 `context`、`last_messages` | A（§2.8 Preset 代码块） |
| M4 | `_fork_messages` 除原有两条过滤规则外，**新增丢弃 `injected` 块**、**合并相邻同角色消息**；trim 改用 SDK 的 `find_valid_trim_point` | `strands/vended_tools/subagent/subagent.py:149-186` | S（§8.3） |
| M5 | 多智能体 builder 支持 async；被内容过滤/拒绝的子 Agent 以 tool error 上报（`3d741b47d`，2026-11-13）；工具流式逻辑统一到 `multiagent/_agent_tool_streamer.py`（`519fb6638`，2026-10-22） | `strands/multiagent/_agent_tool_streamer.py`（新增 310 行） | A |

### 2.5 Harness 工厂与默认值

| # | 变更内容 | 证据 | 影响 |
|---|---|---|---|
| H1 `!` | **默认模型 `bedrock/global.anthropic.claude-opus-5` → `claude-opus-5-5`**（`5a3d25dd3`，2026-11-17） | `harness-py/src/strands_harness/defaults.py:5`；基线同文件第 5 行 | A（§2.7 配置表、§IV.10、附录表） |
| H2 `!` | **默认 built-in plugins 从 `("todos","environment")` 缩为 `("environment",)`，`todos` 改需显式开启**（`23de8a852`，2026-11-12） | `defaults.py:28-33`；基线 `DEFAULT_BUILTIN_PLUGINS = BUILTIN_PLUGIN_NAMES` | A（§2.7 组装流程 + 配置表） |
| H3 | **todos 插件在 SDK 里 vended，harness 内建版被 deprecate**（`76f2f449d`，2026-11-13）；vended 版新增 `reminder_interval`（按模型调用数节流，非每轮）（`2e33620c0`，2026-11-18） | 新增 `strands/vended_plugins/todos/{__init__.py,plugin.py}`（195 行）、`plugin.py:108`；`harness-py/.../plugins/todos.py:53-60`（`_DEPRECATION_MESSAGE`） | A + S（§7） |
| H4 `!` | **`manage_background_task` 成为 harness 默认后台任务管理工具名**（`d77ebb8c1`，2026-11-25）；名字可配（`143b3b6af`）。SDK 自身默认仍是 `strands_manage_background_task` | `harness-py/src/strands_harness/agent.py:233`；`strands/background_tasks/_types.py:17-29` | A（§2.7 `_resolve_background_tasks`） |
| H5 | **`web_search` 新增第三种模式 `agentcore`**：`_web_search_mode` 返回 `"native"\|"agentcore"\|"exa"\|None`（Bedrock 上用 AgentCore InvokeWebSearch），`supports_web_search` 被 `_web_search_kind` 取代（`dd92a1653`，2026-11-18） | `harness-py/src/strands_harness/agent.py:108-130`、`tools/web_search.py:196` | A（§2.7 步骤 3、§2.7 配置表） |
| H6 | 传给 `create_harness(tools=...)` 的已连接 `MCPClient` 现在**总是共享给 subagent 委托**（不重连），不再是"按 `application_name` 挂到 axis" | `harness-py/src/strands_harness/agent.py`（docstring，`tools` 参数说明） | A |
| H7 | 新增 `harness-py/src/strands_harness/sandbox.py`：`_shell_of` 探测 sandbox 的 shell 方言（PowerShell / sh），每 sandbox 探测一次 | `harness-py/src/strands_harness/sandbox.py:1-30`（基线无此文件） | A + S（文档未覆盖，属空白） |
| H8 | `effort="auto"` 语义改为"模型厂商默认档位（Claude Code/Codex/Gemini CLI 的跑法），否则 provider `high`" | `harness-py/src/strands_harness/agent.py`（`create_harness` 的 `effort` docstring diff） | A |

### 2.6 Event loop / 执行预算

| # | 变更内容 | 证据 | 影响 |
|---|---|---|---|
| E1 | **`event_loop_cycle` / `recurse_event_loop` 新增 `invocation_context=` 关键字参数，`limits=` 降级为 deprecated**；新增 `agent/invocation_context.py`（305 行）承载全 agent tree 的限额与用量核算（`28678be62`，2026-10-23） | `strands/event_loop/event_loop.py:155-162,184-186,207-212`（基线 `:190-195` 无 `invocation_context`）；`strands/agent/invocation_context.py`（新增） | A（§2.1 完整签名） |
| E2 | `StopReason` 新增 `"limit_structured_output_attempts"` | `strands/types/event_loop.py:50-63`（基线 `:39-51` 无此项） | A（§1.4 stop_reason 枚举） |
| E3 | `AfterToolCallEvent.cancel_message` / `duration` 语义文案变化（取消时机扩展到 BeforeToolCall hooks 期间落地的 agent 取消） | `strands/hooks/events.py:286-296`（diff） | A |

### 2.7 新增子系统 / 工具（文档空白项）

| # | 新增内容 | 证据 | 影响 |
|---|---|---|---|
| N1 | `strands/decisions/`：`DecisionModel` / `LLMDecisionModel` / `TypeSafeDecisionModel` / SystemOne（decisionapi.net）/ `SageMakerDecisionModel`（`85fe98ae7` 2026-10-27 起）；可作 HITL 风险分类器（`40b4eab2a`） | `strands/decisions/{decision_model.py:16,llm_decision_model.py:33,types.py}` | A（全新主题） |
| N2 | `Model.model_info`（能力与限制，`bcd704b4b` 2026-10-30）+ `models/{_model_info.py:89,_cache_points.py,_model_proxy.py,_provider_name.py}` | 同左 | A + S |
| N3 | vended 工具补齐：`read`（2026-10-28）、`write`（10-27）、`edit`（10-27，同时 deprecate `file_editor`）、`graph`（10-26） | `strands/vended_tools/{read,write,edit,graph}/`；`vended_tools/file_editor/file_editor.py`（−35） | A |
| N4 | `ToolRegistry.remove()`（2026-10-26）、`Agent(sort_tools=...)`（2026-11-19） | `strands/tools/registry.py:321`；`strands/agent/agent.py:253,504` | A |
| N5 | vended plugins 新增 `cost_estimator`（`GenAIPricesEstimator`，2026-11-23） | `strands/vended_plugins/cost_estimator/plugin.py:149-166` | A |
| N6 | vended interventions 新增 `dogwood`（授权 handler，2026-11-27）；`HumanInTheLoop("auto")` 模式（2026-11-11）；HITL 可吃 `DecisionModel` | `strands/vended_interventions/dogwood/dogwood.py`；`hitl/hitl.py:138-159` | A |
| N7 | `MCPClient.auto_reconnect`（2026-11-13）；S3Vectors 检索策略与 embeddings provider | `strands/tools/mcp/mcp_client.py`（+521）；`storage/search/s3_vector.py`、`storage/embeddings/` | A |

---

## 3. 文档失效点清单

"成因"列：`源码变更` = 基线之后源码变了；`撰写时即不准确` = 基线代码就已经不是这样（用 `git show 7a0f7bab2:<path>` 复核）。

### 3.1 `ARCHITECTURE.md`（22 条）

| # | 位置 + 章节 | 旧说法 | 现行事实 | 源码证据 file:line | 成因 |
|---|---|---|---|---|---|
| A1 | L52（§0.2 术语表）、L1432（§2.5 文件位置） | `ContextManager` 在 `strands/experimental/context_manager/` | 稳定入口是 `strands/context_manager/`；experimental 是发 DeprecationWarning 的别名壳（声明 v1.68.0 移除） | `strands-py/src/strands/context_manager/__init__.py:18-24`；`experimental/context_manager/__init__.py:1-8,47-52` | 源码变更 |
| A2 | L73（§0.2）、L217（§1.2 类图）、L1517-1534（§2.5） | `Stash` / `self._stash: Stash?` / `Stash(storage=, agent_id=, session_id=)` | 类名 `Archive`；属性是 `ContextManager.archive` / `archive_is_durable`；构造参数 `archive=` | `_context_manager/archive.py:57-77`；`context_manager.py:85-141` | 源码变更 |
| A3 | L66（§0.2） | `Limits` 在 `strands/types/limits.py` | 该文件不存在；`Limits` 定义在 `strands/types/agent.py`，且作为参数已 deprecated | `strands/types/agent.py:154`；`event_loop/event_loop.py:184-186` | 撰写时即不准确（基线已在 `types/agent.py:150`）+ 源码变更（参数 deprecated） |
| A4 | L458-462、L463-480（§2.1 完整签名与参数） | `event_loop_cycle(agent, invocation_state, structured_output_context=None, limits=None)` | 新增 keyword-only `invocation_context=`；`limits` 标记 Deprecated，限额核算挪到 `InvocationContext` | `event_loop/event_loop.py:155-162,184-186,207-212`（基线 `:190-195`） | 源码变更 |
| A5 | §1.4 stop_reason 枚举（L416-429） | 列举的 stop_reason 无 structured-output 限额项 | 多一个 `"limit_structured_output_attempts"` | `strands/types/event_loop.py:50-63`（基线 `:39-51`） | 源码变更 |
| A6 | L1455-1475（§2.5 策略管道代码） | `Offload.truncate(...).when(threshold=1500)`；`Offload.summarize("*", {"preserve_recent":4}).when(utilization=0.85)` | `.when(block_threshold=1_500)`；`.when(context_utilization="85%", preserve_recent=4)`；`preserve_recent` 也支持 `"70%"` share | `context_manager.py:112-115`；`strategies/offload/conditions.py:31-42` | 源码变更 |
| A7 | L1484-1500（§2.5 主动触发伪码） | `_on_before_model_call` 里 `self._get_model_context_window(agent)`、`strategy.should_run(utilization=, projected=)`、"第一个生效的策略即停止（break）" | 该方法与 `should_run()` 源码中均不存在（`git grep should_run HEAD -- strands-py/src` = 0）。实际是构造一个 `ContextState` + 逐个 `strategy.apply(context)`，**每个生效策略后重算 utilization 并继续跑完整条管道**（不是 break）；`EmergencyTruncateStrategy` 在已有策略生效时被临时解除 overflow | `context_manager.py:321-326,366-412` | 源码变更（伪码为示意；`should_run` 在基线也不存在） |
| A8 | L1505-1515（§2.5 被动触发） | 溢出即 `event.retry = True` | 还多两条前置：溢出重试上限 3 次；策略没进展则不重试 | `context_manager.py:330-349`（基线同逻辑） | 撰写时即不准确（不完整） |
| A9 | L1529-1533（§2.5 Stash 挂钩） | `await self._stash.store_message(msg, frozenset(self._skip_message_ids))` | `await self._archive.store_message(event.message, _retrieval_calls_before(messages, index))`；另有 `_backfill_archive()` 处理 `Agent(messages=)` 与 session restore 绕过 hook 的情况 | `context_manager.py:290-303,361-380` | 源码变更 |
| A10 | L1541（§2.5 Stash 检索示意） | `Stash.search("API 认证")` | `Archive` 没有 `search()`；检索在 `retrieve_context` 工具内部用 `_search_content` 完成；`Archive.list(prefix="")`、新增 `keys_of()` / `ensure_archived()` / `store_removed()` | `_context_manager/archive.py:77-209`；`retrieval_tool.py:16,40,61,153` | 撰写时即不准确（基线亦无 `search`）+ 源码变更（改名） |
| A11 | L53、L241、L1545-1580、L1618-1619、L4137（§2.5 ContextOffloader 小节 + 组装流程 + 参数表） | `harness-py` 在 ContextManager 之外还挂 `ContextOffloader`（`_durable_offloader`，`max_result_tokens=1_500` / `preview_tokens=750`） | `harness-py` 里已无任何 `ContextOffloader` 引用（`git grep ContextOffloader harness-py/src` = 0）；该插件 2026-09-30 就从 harness 移除（`c73253db3`）。SDK 端该插件仍在，默认值是 `2_500` / `1_000` | `strands/vended_plugins/context_offloader/plugin.py:144,147,232-233`；`harness-py/src/strands_harness/agent.py`（无匹配） | 撰写时即不准确 |
| A12 | L610、L1638、L1652-1672、L1659-1666、L1728（§2.6 SDK 层结构） | `InterventionHandler.on_before_tool(event: BeforeToolsEvent) -> InterventionResult`；`InterventionResult = "allow"\|"deny"\|"guide"\|"interrupt"`；`InterventionRegistry.evaluate(tool_use)` | 基类生命周期方法是 `before_invocation` / `before_tool_call` / `after_tool_call`（+ before/after_model_call），可 sync 或 async；返回值是 dataclass `Proceed` / `Deny` / `Guide` / `Confirm` / `Transform`（`type` 为 `proceed/deny/guide/confirm/transform`）；`InterventionRegistry` 没有 `evaluate()`，而是 `_register_hooks` 挂 5 类事件再 `_dispatch` | `strands/interventions/handler.py:43-93`；`actions.py:45-112`；`registry.py:35-112,194` | 撰写时即不准确（基线 `actions.py`/`registry.py` 已如此） |
| A13 | L317、L911、L1238、L3426 | `memory_manager.maybe_extract()` / `maybe_extract(self)` | 该方法不存在（`git grep maybe_extract strands-py/src` = 0）。提取由 `MessageAddedEvent` 缓冲 + `ExtractionTrigger.attach()` 驱动；同步入口在 finally 里 `await memory_manager.flush()` | `memory/memory_manager.py:613-626,767-775`；`agent/agent.py:917,1046` | 撰写时即不准确 |
| A14 | L1250-1257（§2.4 读路径） | "每次模型调用前（`BeforeModelCallEvent`）`MemoryManager.inject(agent)` … 将记忆注入 messages" | 记忆注入是 `InvokeModelStage.Input` middleware，ephemeral：**只改本次调用的消息副本，不写 `agent.messages`，也不进 session**；`MemoryManager` 没有 `inject()` 公开方法 | `memory/memory_manager.py:599-601,628-645`；`injection/_message_injection.py:1-8,44-60` | 撰写时即不准确（基线已如此） |
| A15 | L1270-1272、L1411、L3043 | `MemoryInjectionConfig.trigger: Literal["everyTurn","onNewUserMessage"]`；"Harness 坚持 `everyTurn`" | 触发名是 `"userTurn"` / `"everyTurn"`（`onNewUserMessage` 从未存在）；harness 不覆写，吃 SDK 默认 `userTurn` | `strands/injection/types.py:19-25`（基线同值）；`harness-py/src/strands_harness/memory.py:86` | 撰写时即不准确 |
| A16 | L1304-1309 | 注入位置取决于 `injection.position` 配置（user 前缀 / system_prompt 末尾两选一） | `MemoryInjectionConfig` 只有 `max_entries` / `query` / `format`（继承 `InjectionConfig.trigger`），**没有 `position`**；改写文本靠 `format` 回调，位置由中间件固定为"折叠进最新 user 消息" | `memory/types.py:173-203` | 撰写时即不准确 |
| A17 | L1293-1301（§2.4 注入格式 JSON 例） | `<memory>\n[memory] 用户偏好…(source: memory, relevance: 0.92)\n</memory>` | 默认格式是 `<memory>` + 每条 `<entry source="…">…</entry>`（内容做 XML 转义），没有 `[memory]` 前缀也没有 `relevance:` | `memory/memory_manager.py:736-756` | 撰写时即不准确 |
| A18 | L2006-2073（§2.7 组装流程）、L242 | 步骤含 `_durable_offloader`、`web_search: exa_web_search`、`_select_builtin_plugins() → [Todos, EnvironmentContext]`；`supports_web_search(model)` | 无 offloader 步骤；`web_search` 在 agentcore 模式下是 `make_agentcore_web_search()`；默认插件只有 `EnvironmentContext`；判定函数为 `_web_search_kind()` | `harness-py/src/strands_harness/agent.py:77-96,108-130,489-499`；`defaults.py:31-33` | 源码变更 |
| A19 | L2078、L3140、L4647-4651、L5028（配置表 / IV.10 / 附录） | 默认模型 `"bedrock/global.anthropic.claude-opus-5"`；`builtin_plugins` 默认 `["todos","environment"]`；`max_result_tokens` 默认 1500 | `DEFAULT_MODEL = "bedrock/global.anthropic.claude-opus-5-5"`；`DEFAULT_BUILTIN_PLUGINS = ("environment",)`；`ContextOffloader` 默认 2_500 | `harness-py/src/strands_harness/defaults.py:5,31-33` | 源码变更 |
| A20 | L2107-2140、L2194-2213、L2221-2240、L2350（§2.8 轴系统 / Preset / `_resolve_spec`） | 四个 Axis 类与 `Preset`（含 `context`、`last_messages`）写在 `harness-py/tools/subagent.py`；解析函数叫 `_resolve_spec` | 全部在 `strands/multiagent/spec.py`（`Fixed`/`Inherit`/`Open`/`Option`/`Choice`/`Preset`/`AgentSpec`）；`Preset` 只剩 4 个字段；函数改名 `_resolve_specs`（复数）；harness 侧只剩 `build_default_subagent()` | `strands/multiagent/spec.py:45-121,246`；`harness-py/src/strands_harness/tools/subagent.py:1-94`；基线 `harness-py/.../subagent.py:45-137,253` | 源码变更 |
| A21 | L4429-4432（§2.2 并发安全） | `Agent._concurrency` 类型为 `_ConcurrencyManager` | 类名是 `_ConcurrencyController` | `strands/agent/_concurrency.py:86`；`agent/agent.py:118,582`（基线同名） | 撰写时即不准确 |
| A22 | L3097-3111、L3113-3125（IV.8 / IV.9） | `ContextInjector` 是"临时的——只影响当前模型调用，不写入历史"，因此历史中不会出现重复 reminder | 现在 injector 把文本作为 `injected` 块**写进 `agent.messages` 的最后一条 user 消息**，并留在 snapshot session 里；"不重复"改为靠"每条消息最多一块 + injector name 打标"保证，而不是不落盘 | `strands/vended_plugins/context_injector/plugin.py:43-52,120-143,152-154`；`strands/types/content.py:116-124` | 源码变更 |

补充（图集同样失效）：`diagrams/AGENT_MODULE_DIAGRAMS.md:19,197,199,204`（HS-10 "ContextManager + Stash"、源码路径 `experimental/context_manager/`）、`diagrams/DIAGRAM_ATLAS.md:236`（`CM --> STASH[Stash 检索]`）——`Stash` / 路径需改成 `Archive` / `strands/context_manager/`。

### 3.2 `SUPPLEMENT.md`（25 条）

| # | 位置 + 章节 | 旧说法 | 现行事实 | 源码证据 file:line | 成因 |
|---|---|---|---|---|---|
| S1 | §5.1（L626-641 模块树） | `_context_manager/stash.py`；`methods/{truncate,summarize}.py` | `stash.py` → `archive.py`；`methods/summarize.py` 已删除（`SummarizeConfig` 移到 `strategies/offload/summarize.py:63`）；新增 `conditions.py` / `target.py` / `placeholder.py` / `message_trimming.py` / `content_rendering.py` | `git diff --stat 7a0f7bab2 HEAD -- strands-py/src/strands/_context_manager/`；现行 `ls strands-py/src/strands/_context_manager/` | 源码变更 |
| S2 | §5.2（L646-652 常量块） | `_AUTO_SUMMARIZE_UTILIZATION = 0.85` | `_AUTO_SUMMARIZE_UTILIZATION = "85%"`。另三个常量 **数值仍成立**：`1_500` / `8_000` / `750` | `context_manager.py:42-45`（基线 `:31-34` 为 `0.85`） | 源码变更 |
| S3 | §5.2（L654-671 代码） | `from_strategy(strategy)` 里 `.when(threshold=_AGENTIC_TRUNCATE_THRESHOLD)`、`.when(utilization=1, preserve_recent=4)`；默认组 `.when(threshold=_AUTO_TRUNCATE_THRESHOLD)`、`.when(utilization=_AUTO_SUMMARIZE_UTILIZATION,…)` | 全部改名：`block_threshold=` / `context_utilization=`；agentic 摘要门槛写成 `"100%"`；`from_strategy` 对 `None`/`False` 返回 `None` | `context_manager.py:108-118,207-224` | 源码变更 |
| S4 | §5.2（L674） | agentic 注入 `summarize_context` / `truncate_context` / `pin_context` + `create_token_usage_middleware()`（`<context-status>` 块） | **仍然成立** | `_context_manager/modes/agentic/agentic_context.py:7,82,158,213,295,317-320` | — |
| S5 | §5.3（L702、L717） | 原文写入 `Stash`（`stash.store_message(...)`），示例引用 `retrieve_context('stash://tu-010_0')` | 对象是 `Archive`；引用没有 `stash://` scheme——占位符文本形如 `… [ref: <toolUseId>]`，检索引用是 `<toolUseId>_<i>` 或 `<tracking_id>_<block_index>`；占位块额外带 `offloaded={method, ref, tokens}` | `archive.py:77-104,118-155`；`placeholder.py:22-33`；`git grep -e "stash://" -e "archive://" strands-py/src` = 0 命中 | 源码变更 |
| S6 | §5.3（L753） | `EmergencyTruncateStrategy` 兜底"直接丢弃最旧的 20%，不保留预览也不摘要" | `_EMERGENCY_REMOVAL_RATIO = 0.2` **数值成立但位置变了**（`base.py:360`，基线在 `truncate.py:121`）；类不再继承 `TruncateStrategy`；被移除的消息留下 elision 标记；HEAD 起 **不会移除开启本轮的 user 消息**（无法在不删当前请求的前提下缩减时，记 warning 并保留） | `strategies/offload/base.py:360,363-410,432-490`；`placeholder.py:92-95`；提交 `25e767bbe` | 源码变更（数值仍对） |
| S7 | §5.3（L724-749 摘要前后示例） | 摘要用"小模型"，旧历史被一条摘要消息替代 | 摘要模型是 **Agent 自己的模型**（`config.model > agent.model`，`aux_model` 已退出该链路）；摘要结果也可能是 provider 服务端 compaction（Anthropic on-demand），并有 `_bridge_opener` / `_run_request` 把摘要与其后调用对齐 | `strategies/offload/summarize.py:106-120,117,272,354-426`；`models/_summarize.py` | 源码变更 |
| S8 | §1.1 类图（L181-185） | `ContextStrategy { +should_run(utilization, projected) bool; +apply(agent) bool }` | Protocol 只有 `name` 属性和 `apply(context: ContextState) -> bool`；`should_run` 不存在 | `_context_manager/types.py:70-84`（基线 `:54-68` 同） | 撰写时即不准确 |
| S9 | §1.1 类图（L186-201） | `TruncateStrategy` / `SummarizeStrategy` / `EmergencyTruncateStrategy` / `DropStrategy` 分别在 `strategies/offload/{truncate,summarize,drop}.py` | 前两个位置不变（`truncate.py:33`、`summarize.py:75`），`DropStrategy` 在 `drop.py:24`；**`EmergencyTruncateStrategy` 移到 `base.py:363`**；三者的共同基类是 `BaseOffloadStrategy`（`base.py:57`），`OffloadStrategy` 是 runtime-checkable Protocol（`base.py:38`） | 同左 | 源码变更 |
| S10 | §1.1 类图（L205-215 `class Stash`） | `Stash` 方法：`store` / `store_message` / `retrieve` / `list()` / `take_snapshot` / `load_snapshot` | 类名 `Archive`；`list(prefix: str = "")`；新增 `ensure_archived`、`store_removed`、`keys_of`；`store` 多 `keep_existing=` | `archive.py:57-209` | 源码变更 |
| S11 | §1.1 类图（L61） | `+_concurrency: _ConcurrencyManager` | `_ConcurrencyController` | `strands/agent/_concurrency.py:86` | 撰写时即不准确 |
| S12 | §1.1 类图（L87-93） | `class _SubagentTool { +_pending: dict~str, Agent~; +_max_depth; +_builder }`（在 harness 内） | 类在 `strands.vended_tools.subagent`；有 `_builder` / `_max_depth`，**没有 `_pending` 字段**；子 Agent 流式逻辑走 `_agent_tool_streamer` | `strands/vended_tools/subagent/subagent.py:113,134-135`；`git grep "_pending" strands-py/src/strands/vended_tools/subagent` = 0；`strands/multiagent/_agent_tool_streamer.py` | 源码变更（搬迁）+ 撰写时即不准确（`_pending`） |
| S13 | §1.1 类图（L145-151 `MemoryManager`） | `+inject(agent)` / `+maybe_extract(agent)` / `+flush()` | 三者中只有 `flush()` 存在；注入靠 `_init_injection` 注册 middleware，提取靠 `_init_extraction` + triggers | `memory/memory_manager.py:603-645,767` | 撰写时即不准确 |
| S14 | §1.1 类图（L221-234） | `InterventionRegistry { +evaluate(tool_use) InterventionResult }`、`InterventionHandler { +on_before_tool(event) InterventionResult }` | Registry 没有 `evaluate`；Handler 的生命周期方法是 `before_invocation` / `before_tool_call` / `after_tool_call`（+ model call 两类），返回 `Proceed` / `Deny` / `Guide` / `Confirm` / `Transform` 对象；`HumanInTheLoop` 新增 `"auto"` 模式；新增 `Dogwood` handler | `strands/interventions/registry.py:35-112,194`；`handler.py:43-93`；`actions.py:45-112`；`vended_interventions/hitl/hitl.py:138-159`；`vended_interventions/dogwood/` | 撰写时即不准确（基线已如此）+ 源码变更（新 handler/模式） |
| S15 | §1.1 类图（L190-192 `SummarizeStrategy +model: Model?`） | 由 strategy 自带 model（隐含走 aux） | 解析顺序 `config["model"] > agent.model`；`aux_model` 退出摘要链路 | `strategies/offload/summarize.py:106,117,272`；`git show 8bc56c4a2` | 源码变更 |
| S16 | §3.2（L489-534 snapshot 目录与 `snapshot_latest.json` 内容举例） | 落盘 JSON 是扁平 blob（`agent_id`/`messages`/`state`/`stash` 同级），`"stash": {"mode": "external_ref", "references": []}` | 落盘对象是 `Snapshot` 信封 `{scope, schema_version, data, app_data, created_at}`，Agent 内容在 `data` 里（`take_snapshot(preset="session", include=["system_prompt"])`）；archive 字段名是 `archive`，取值为 `{"location":"external","storage_type":…}` 或 `{"location":"inline","entries":…}`；读时才回退旧键 `stash` | `strands/types/_snapshot.py:48-73`；`session/snapshot_session_manager.py:685-722,733-740`；目录形态 `<session_id>/scopes/agent/<agent_id>/snapshots/`（`:118-120,162`）**仍然成立** | 源码变更（键名）+ 撰写时即不准确（信封层级） |
| S17 | §3.3 选型表（L554）与 §8.4（L1018） | "多智能体（Graph/Swarm）：`FileSessionManager` 不支持 / 只有 `SnapshotSessionManager` 支持" | `RepositorySessionManager` 已实现 `sync_multi_agent` / `initialize_multi_agent`（基线也有），`FileSessionManager` 提供 `create_multi_agent` / `read_multi_agent` / `update_multi_agent` 与 `multi_agents/` 目录；只有未实现的 `SessionManager` 子类才抛 `NotImplementedError` | `session/repository_session_manager.py:406-437`；`session/file_session_manager.py:195,317-345`；基线 `file_session_manager.py:296-313` | 撰写时即不准确 |
| S18 | §3 通篇 + §3.3 | 两套 Session 机制可自由选择 | 带 `context_manager`（默认 `"auto"`）时 `RepositorySessionManager` / `FileSessionManager` 会 raise；harness 自己构造 `SnapshotSessionManager(..., save_latest_on="message")` | `strands/agent/agent.py:451-456`；`harness-py/src/strands_harness/agent.py:481-482`（基线同） | 源码变更 |
| S19 | §4.1（L564-571） | "MemoryManager.inject() 发生在 `BeforeInvocationEvent`，直接修改 `current_messages`，**会被写入持久化历史**；Todos/Environment 用 ContextInjector，**从不写入 `agent.messages`**" | 恰好相反：记忆注入是 `InvokeModelStage.Input` middleware，**不写历史**；`ContextInjector` **写进 `agent.messages` 的最后一条 user 消息**，并留在 snapshot session（`File`/`S3` session 逐条落盘所以留不住） | `memory/memory_manager.py:599-601,628-645`；`vended_plugins/context_injector/plugin.py:43-52,120-143` | 源码变更（injector 侧，`228990b03`）+ 撰写时即不准确（memory 侧） |
| S20 | §4.2（L573-594 注入 JSON 示例）+ "这条消息会原样出现在 Session 落盘文件里" | `[memory] …(source: memory, relevance: 0.92)` 且落盘可见 | 默认格式是 `<memory>\n<entry source="…">…</entry>\n</memory>`；且注入文本**不进入**落盘历史（ephemeral） | `memory/memory_manager.py:736-756`；`injection/_message_injection.py:1-8` | 撰写时即不准确（格式）+ 不准确（落盘可见性） |
| S21 | §7.2 / §7.3（L839-868） | `Todos` 只在 `harness-py/plugins/todos.py`；`ContextInjector(trigger="everyTurn")` 注入内容"不写入 `agent.messages`"；reminder 每次模型调用都插 | 插件已 vended 到 `strands.vended_plugins.todos.Todos`，harness 内建版 deprecate（下一 minor 移除）；vended 版按 `reminder_interval`（默认节流，按模型调用计数）注入；注入内容现在**会**进入 `agent.messages`（见 S19）；`Todos.__init__` 多了 `reminder_interval` | `strands/vended_plugins/todos/plugin.py:66,108,4-17`；`harness-py/src/strands_harness/plugins/todos.py:53-60,87,96-101` | 源码变更 |
| S22 | §8.1（L910-933）+ §8.2（L935-951） | "Axis 四个类的真实定义（已核实与文档一致）" 位于 harness；`_resolve_spec` 签名如所列 | 定义在 `strands/multiagent/spec.py:45-101`，另多一个 `Option` 类与 `Axis` 类型别名；`Choice.options: Sequence[str \| Option]` + `normalized()` / `value_for()`；`_resolve_spec` 不存在，现为 `_resolve_specs`（`spec.py:246`） | 同左 | 源码变更 |
| S23 | §8.3（L955-965） | `_fork_messages` 两条过滤规则 + deepcopy 隔离 | 两条规则仍成立；新增第三条：**丢弃 `injected` 块**；并对相邻同角色消息做合并（保证 user/assistant 交替）；trim 用 `find_valid_trim_point` | `strands/vended_tools/subagent/subagent.py:149-186` | 源码变更 |
| S24 | §1.1（L113 `+save_latest_on: "message"\|"invocation"`） | 只有两个取值 | 字面量含 `"trigger"`；且现在有三套独立策略：`save_latest_on` / `bidi_agent_save_latest_on`（`"message"\|"stop"\|"trigger"`）/ `multi_agent_save_latest_on`（`"node"\|"invocation"`） | `session/snapshot_session_manager.py:59,75,91,251-253`（基线同值） | 撰写时即不准确（不完整） |
| S25 | §6.2-§6.3 GoalLoop | 构造签名与"注册为 `AfterInvocationEvent` 回调、`event.resume` 驱动 `_run_loop`" | 签名逐字仍然一致（`goal`/`judge`/`max_attempts`/`timeout`/`name`/`preserve_context`/`resume_prompt_template`）；`WeakSet` 防重复挂载仍成立（`plugin.py:158,310`）；`_runs` 实际是 `weakref.WeakKeyDictionary[Agent, _RunState]`；**新增**：`GoalStopReason` 多 `"limit"`，validator 现在收 `(response, invocation_context)`，撞限额时不再重复打分 | `strands/vended_plugins/goal/plugin.py:233-243,158,280,301-318`；`git diff 7a0f7bab2 HEAD -- strands-py/src/strands/vended_plugins/goal/plugin.py` | 源码变更（局部） |

**SUPPLEMENT 关键数值逐个复核结果**：`_AUTO_TRUNCATE_THRESHOLD = 1_500` ✅、`_AGENTIC_TRUNCATE_THRESHOLD = 8_000` ✅、`_TRUNCATE_PREVIEW_TOKENS = 750` ✅、`_EMERGENCY_REMOVAL_RATIO = 0.2` ✅（数值对，位置从 `truncate.py` 移到 `base.py`）、`_AUTO_SUMMARIZE_UTILIZATION` ❌（`0.85` → `"85%"`）、`DEFAULT_SUBAGENT_MAX_DEPTH = 2` ✅（现在两处都有：`strands/vended_tools/subagent/types.py:14` 与 `harness-py/src/strands_harness/defaults.py`）。

---

## 4. 仍然成立的部分

### 4.1 `ARCHITECTURE.md`

- **§1.1 两层架构（SDK 核心 + `create_harness` 工厂）、§1.2/§1.3 的高层拓扑**：Agent 持有 model / messages / tool_registry / tool_executor / hooks / session / memory / context_manager 的总体形状未变（`strands-py/src/strands/agent/agent.py:239-275,412-660`）。
- **§2.1 `event_loop_cycle` 以 async generator 作为协议边界、契约 5 条**（至少 StartEvent、以 `EventLoopStopEvent` 收尾、`MessageAddedEvent` 完整性、ToolResult 在 AfterTools 之前、递归事件透传）：仍成立（`event_loop/event_loop.py:155-212,523-543`）。
- **§1.4 / §2.6 "审批在 `BeforeToolsEvent` 触发"**：`BeforeToolsEvent` 仍存在（`hooks/events.py:150`），`BeforeToolCallEvent` 也在（`:221`）；只有 handler 方法名与返回类型（A12）不对。
- **§2.2 `_run_loop` 的 `AfterInvocationEvent.resume` 驱动自主循环**：机制仍成立（`agent/agent.py:1702`）。
- **§2.3 Snapshot 系列的目录形态与"整体快照 + time-travel"心智**：`<session_id>/scopes/agent/<agent_id>/snapshots/{snapshot_latest.json, immutable_history/snapshot_<id>.json}` 未变（`session/snapshot_session_manager.py:108-120,162-170`）。
- **§2.4 `FileMemoryStore` 的 Markdown 落盘 + 只读共享（`_to_read_only` / `writable=False`）**：未被这轮改动触碰（`memory/` diff 只涉及 extraction 的 `invocation_context` 透传）。
- **§IV.3 四条设计原则与系统提示拼装顺序 `[契约] → [instructions] → [context_parts]`**：未变（见 4.2）。
- **stop_reason 主体取值**（`end_turn` / `tool_use` / `max_tokens` / `cancelled` / `interrupt` / `checkpoint` / `content_filtered` / `guardrail_intervened` / `stop_sequence` / `limit_*`）：全部仍在（`strands/types/event_loop.py:50-63`），只新增一项。
- **`ConcurrentInvocationMode` / `ToolRegistry` / `ConcurrentToolExecutor` / `HookRegistry` 的职责定位**：未变。

### 4.2 `SUPPLEMENT.md`

- **§9 `HARNESS_CONTRACT` 全文与 `build_system_prompt`**：`git diff 7a0f7bab2 HEAD -- harness-py/src/strands_harness/prompt.py` **零差异**——逐字仍然准确，是全篇最稳的一节。
- **§5.2 三个阈值常量数值、agentic 的三个注入工具与 `<context-status>` middleware**：见上文复核（S2 / S4）。
- **§3.1 旧机制的文件名规则（`message_<n>.json`，非零填充）、`sync_agent` 的"变更检测 + `skipping sync, no changes detected`"、`tempfile.mkstemp` → `os.replace` 原子写、`0o700`、symlink 防护**：全部仍成立（`session/file_session_manager.py:27,138-175`；`session/repository_session_manager.py:186`），并在此之上又增强了 `O_NOFOLLOW`。
- **§1.1 的两条 SessionManager 继承链、§3.2 `append_message` 是 no-op 的引文与语义**：仍然成立（`session/snapshot_session_manager.py:108-124`；`session/session_manager.py:31-119`）。
- **§4.3 后台提取时序（`MessageAddedEvent` 缓冲 → triggers → 异步写 → 同步入口 `flush()`）**：结构成立（`memory/memory_manager.py:613-626,767-775`；`agent/agent.py:917,1046`）；只需把 `maybe_extract()` 这个名字换成 coordinator / triggers。
- **§6 GoalLoop 构造签名、`preserve_context=False` 走 `load_snapshot` 回滚、`WeakSet` 单实例约束、"循环粒度是整次 invoke"**：成立（`vended_plugins/goal/plugin.py:233-243,158,310`），需补 `"limit"` 停止原因。
- **§7.1 "不存在独立 Plan 插件；`plugins/` 只有 `environment.py` + `todos.py`"**：成立（`harness-py/src/strands_harness/plugins/`）。
- **§8.3 `_fork_messages` 原有两条过滤规则（丢 `reasoningContent`、丢无对应 `toolResult` 的 `toolUse`）与 deepcopy 隔离**：成立（`strands/vended_tools/subagent/subagent.py:157-176`），需补 `injected` 过滤与同角色合并。
- **§8.4 Graph/Swarm 类图**：模块清单与继承关系成立（`strands/multiagent/{base,graph,swarm,_snapshot,spec,a2a}`），新增一个 `_agent_tool_streamer.py`。
- **§8.5 三种委派模式的取舍、`DEFAULT_SUBAGENT_MAX_DEPTH = 2`**：成立（`strands/vended_tools/subagent/types.py:14`）。

---

## 5. 建议

### 5.1 必须重写（不改就是错的）

1. **§2.5（A）与 §5（S）压缩章节整节重写** —— 变动最密集处：模块路径（`strands/context_manager/`）、`Stash`→`Archive`、条件参数改名（`block_threshold` / `context_utilization`）、`"85%"` share 写法、摘要模型从 aux 改主模型、Emergency 兜底"保留本轮 opener"的新行为。两份文档在这节都给了可直接照抄的代码，照抄会 `TypeError`。
2. **注入语义（A22 / S19 / S20）** —— 最危险的一处，因为文档结论已经写进设计论证（"因为不污染历史，所以选 ContextInjector"）。现在 `ContextInjector` 会写历史、`MemoryManager` 不会，两份文档的因果论证都反了。重写时要同时讲清 snapshot session 与 File/S3 session 对 `injected` 块的保留差异。
3. **§2.5 ContextOffloader 小节（A11）整节删除或降级** —— harness 早已不挂它（基线之前就已移除），给出的默认参数（1500 / 750）也与 SDK 现值（2500 / 1000）不符。同时删掉 §2.7 组装流程里的 `_durable_offloader` 步骤与参数表里的两行。
4. **§2.8（A）与 §8（S）子 Agent 章节按新代码位置重写** —— 所有引用代码要从 `harness-py/tools/subagent.py` 换到 `strands/multiagent/spec.py` + `strands/vended_tools/subagent/subagent.py`；`Preset` 字段、`_resolve_spec`→`_resolve_specs` 同步修。
5. **§2.4（A）与 §4（S）Memory 章节的接口名与格式** —— `inject()` / `maybe_extract()` 不存在；`injection.position`、`onNewUserMessage` 不存在；注入格式要换成 `<entry source="…">`；trigger 默认 `userTurn`。
6. **§2.6（A）与 §1.1 类图（S）的 Interventions 接口** —— `on_before_tool` / `evaluate` / 字符串 `InterventionResult` 三处都要改成生命周期方法 + dataclass action；顺带补 `HumanInTheLoop("auto")` 与 `Dogwood`。
7. **默认值表（A19）** —— `claude-opus-5-5`、`builtin_plugins=["environment"]`、`web_search` 三态（native / agentcore / exa）、`manage_background_task`。
8. **§3.3 Session 选型表（S17 / S18）** —— 删掉"`FileSessionManager` 不支持多智能体"，加上"`context_manager` 与 `RepositorySessionManager` 组合直接 raise"这一硬约束（使用者最容易踩的坑）。
9. **`diagrams/` 两个文件的 `Stash` / `experimental/context_manager/`** —— 与 §2.5 同步改名。

### 5.2 应补但属空白（非失效）

- `strands/decisions/`（DecisionModel 家族，含作为 HITL 风险分类器的用法）、`Model.model_info`、`Model.summarize()`（客户端 + Anthropic 服务端 compaction）、`cost_estimator` 插件、vended `read` / `write` / `edit` / `graph` 工具与 `file_editor` 弃用、`ToolRegistry.remove()` / `sort_tools`、`MCPClient.auto_reconnect`、`invocation_context`（限额与用量核算跨 agent tree）、`harness-py/sandbox.py`。
- 若要覆盖 Rust 侧：`harness-rs` / `strands-rs`（tag `rust/v0.1.0`，2026-11-30）是这半年新增的语言端；本套文档明确只覆盖 Python，建议在 README 里写清适用范围。

### 5.3 两份文档是否合并

**不建议合并成一份，但必须建立单一真相层**：

- `ARCHITECTURE.md` 的价值在"设计动机 + 分层叙事"（§1.1 两层架构、§2.1 async generator 边界、§IV 各节的设计取舍）。这部分基本没被这轮改动动摇，重写成本高、收益低。
- `SUPPLEMENT.md` 的价值在"逐字核实的接口 / 常量 / 落盘举例"，但这一轮它恰恰是被 breaking 命中最多的一类内容（可照抄的代码最先腐烂），且 §3.3、§4.1、§8.4 已出现"撰写时即不准确"的条目——说明一次性核实不足以长期保鲜。
- 建议做法：(a) 把两份文档共用的、可验证的符号事实（路径、类名、常量、签名）集中到本文件这类对照表里，两份正文只引用不重复；(b) 对可照抄的代码块统一加上"源码基线 tag + 已核实日期"标记（`SUPPLEMENT.md:1102` 已有此约定，应扩展到 `ARCHITECTURE.md`）；(c) `ARCHITECTURE.md` 的 §2.5 / §2.6 / §2.8 三节代码块直接删掉具体实现、改为指向 `SUPPLEMENT` 的核实版本，避免两处各错一遍。
- 顺带清理：`ARCHITECTURE.md` 里约 19 处 `Stash` / `stash`、5 处 `claude-opus-5`（非 5.5），`diagrams/` 4 处，都是一次性可批量替换的机械失效。
