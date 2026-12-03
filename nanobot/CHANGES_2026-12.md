# nanobot 文档变更对照（2026-08-05 合并版 / 2026-10-15 校准 → 2026-12-03）

- **检查日期**：2026-12-03
- **对照对象**：`NANOBOT_ARCHITECTURE.md`（合并版，~5325 行；含第1–19章历史正文 + 第20章「源码校准」）
- **源码仓**：`/Users/gqli/work/deepagents/nanobot/`（只读；工作树 `nanobot/` 包内容 == 上游 tip，已用 `git diff 992b46d3c HEAD -- nanobot/` 验证为空）

## 三条基线说明

| 基线 | 提交 | 日期 | 来源与用途 |
|---|---|---|---|
| **合并版基线** | `9098ffd38`（同日 `a95fd0ee8`） | 2026-08-05 / 08-06 | 文档开头「合并版 · 2026-08-05」对应的上游点。第1–19章历史正文按此期源码写成（Part 1 头部另标 `v0.2.1`，分析时间 2026-06-04，为更早的残留）。 |
| **校准基线** | `3a28b9e6c`（"perf(agent): reuse skill discovery within each prompt"） | 2026-10-15 | 第20章声称的源码基线是 `1360d0d83a…`，但**该提交本身是本地垃圾提交（msg "111111"，作者日期 2026-09-06 / commit 日期 2026-10-15），不在上游 tip 的祖先链上**。其真实上游父提交 `3a28b9e6c` 才是 2026-10-15 的有效校准点。本文以此为准。 |
| **现行 tip** | `992b46d3c`（"test(webui): wait for the chat fixture before checking compaction"） | 2026-12-03 | 真实上游 tip。tag `v0.4.2` 之后的工作区；`pyproject.toml:3 version = "0.4.2"`（校准基线处为 `0.3.5`）。 |

> **注意 HEAD**：`HEAD` 指向 `e11212a52`（msg "111111"），是本地垃圾提交（拷贝了 docs + `examples/mytest/`），**不是**上游内容。所有「现行源码」论断一律以 `992b46d3c` / 工作树为准。

**校准区间内包变更规模**：`3a28b9e6c..992b46d3c -- nanobot/` = **306 个提交**；`nanobot/` 包内 `.py` 文件 **479 → 597**（新增 ~132、删除 12，见 §3 模块树差异）。

---

## 1. 版本与基线说明（含第20章自我校准的作用范围）

第20章「源码校准与后端深读（2026-10-15 增补）」是文档内部一次**显式自我校准**，并给出三条「历史描述与当前实现的差异」（20.1.3）：FSM 实现形态从 `TurnState/StateTraceEntry` 变为 `_run_turn_stage`+`TurnContext`；入口从单一 `cli/commands.py` 拆为 `cli/entry.py`/`cli/gateway.py`/`cli/gateway_runtime.py`；Prompt 的 Recent History 不再由 `build_system_prompt` 直接注入。文档开头也声明「前文为保留的历史正文……以新增章节校准为准」。

**作用范围与边界（关键）**：
- 校准**只覆盖第20章实际核对过的符号**（入口、AgentLoop stage pipeline、AgentRunner 契约、ContextBuilder/ContextGovernor、ProviderConversationState、Session 原子写、MessageBus audience、Channel retry）。
- 校准基线 = 2026-10-15。**第20章写完后（10-16 → 12-03）又有 306 个提交**，其中持久化（SQLite）、API server 删除、global shared session 退役、automation turn 改名等**已再次推翻第20章本身的部分结论**（见 §3 栏 B）。
- **第1–19章历史正文（合并版基线 2026-08-05）自始未跟随任何一次校准**，是漂移最大、最需要处理的部分（见 §3 栏 A）。

---

## 2. 重大变更清单（按主题；证据；影响章节）

代表提交取自 `git log 3a28b9e6c..992b46d3c -- nanobot/`。

### 2.1 持久化 / Session 存储（最大改动）
- **JSONL → SQLite 单一存储**：`refactor(session): centralize state ownership in SQLite (#5943)` `8f6a5594f`（2026-10-16，**校准基线次日**）。落点 `session/sqlite_store.py`（`SqliteSessionStore`，`session/sqlite_store.py:176 path = sessions_dir / "sessions.sqlite3"`）、`session/state.py:53 SessionState`。
- **模型/展示历史统一** `b32b1327c`（2026-10-21）；**归档状态入 SQLite** `80ac41b1f`（2026-11-03）。旧 `session/manager.py::_save_unlocked` / `atomic_write_lines` / JSONL 逐行重写路径已删除（现仅存迁移器 `session/jsonl_migration.py`）。
- **存储位置**：`session/location.py` —— sessions 存储目录被强制**位于 workspace 之外**（`RuntimeError: session storage must be outside the agent workspace`）。
- 影响：Runtime §3.2（JSONL 文件格式）、第7章、§2.4，以及**第20章 20.10.2 / 20.10.3**。

### 2.2 API server 退役
- `refactor(api)!: remove the standalone API server (#6614)` `220d5e697`（2026-11-10）：删除 `nanobot/api/{__init__,runtime,server}.py`；`nanobot serve` 现为占位报错（`cli/commands.py:151 _retired_serve`）。
- 影响：第2章目录、第3.4、**第15章整章**、第18.1/18.3、**第20章 20.2.1 / 20.2.3**（`process_runtime.py::ManagedProcessRuntime` 现仅由 `gateway/runtime.py:235 GatewayRuntime` 使用，不再是「API 子进程」）。

### 2.3 Session 语义：global shared session 退役
- `refactor(sessions)!: retire the global shared session (#6621)` `e6b0aec2a`（2026-11-12）：`UNIFIED_SESSION_KEY = "unified:default"` 已从 `session/keys.py` 移除（现仅存 `HEARTBEAT_SESSION_KEY` 与 `is_dream_session`/`is_internal_session`）。`_effective_session_key()` 亦已不在 `agent/loop.py`。
- 影响：Runtime §3.1（`unified:default`）、**第20章 20.5.1**（「启用 unified-session 时…」的告诫失效）。

### 2.4 会话入队 / 恢复准入重构
- 新增 `agent/session_inbox.py`（`SessionInbox(asyncio.Queue)` :16、`SessionInboxes` :45）、`agent/pending_inputs.py`、`runtime_admission.py::RuntimeAdmission`。`agent/loop.py:365 self._pending_queues = SessionInboxes(...)`。
- follow-up 记账：`_journal_pending_message()` 已删除（`a46217fba` 2026-11-28）；改由 `session/state.py:801 queue_followup` / `:839 acknowledge_followups`，调用点在 `agent/loop.py:1400 _prepare_followup`。`session/recovery.py` 仍保留 `record_pending_followup`/`acknowledge_pending_followups`，但不再是 loop 直调。
- 影响：第20章 20.5.1 / 20.5.4、Runtime §1.8。

### 2.5 Automation / Cron 入口改名
- `refactor(agent): share session-bound automation turn coordination (#6859)` `28cbbb5bf`（2026-12-01）：`submit_cron_turn` → **`submit_automation_turn`**（`agent/loop.py:614`、`cron/bound_runner.py:20`）。新增 `agent/automation_turns.py`。
- Cron 工具增强：run 历史 `9a9117967`、启停 `f971712f4`、原地更新 `60fd7c1a6`。`jobs.json` 落点不变（`cli/gateway_runtime.py:549 {workspace}/cron/jobs.json`）。
- 影响：**第20章 20.11.4**（符号名）、第16章。

### 2.6 持久投递 outbox（补上第20章指出的缺口）
- `fix(channels): retain scheduled results across pre-send outages` `9c1b16b3c`（2026-10-17）：新增 `channels/outbox.py::DeliveryOutbox`（SQLite；`pending/sending/sent/failed/unknown` 状态机 + `secure_delete`）、`bus/delivery.py`。
- 影响：**第20章 20.11.3 / 20.12.3**（「当前内存 bus 不能提供持久 outbox」对 scheduled results 已被部分补上）。

### 2.7 Compaction / ContextGovernor
- `fix(consolidation): trigger compaction from reported usage, not just tiktoken estimates (#6260)` `faf1efaf0`（2026-10-17）；`fix(compaction): retain native state across retry and recovery (#6558)` `34bab234b`；新增 `providers/compaction.py`（`NativeCompaction` :18、`ProviderCompactionEvents`）。
- 影响：第8章压缩、§2.1–2.4、第20章 20.7/20.8（语义仍成立，触发口径改为「reported usage」）。

### 2.8 Provider 体系扩张 + 新能力
- 新 gateway provider：AI/ML API `aa9f17b05`、ShengSuanYun `cc57c3501`、MiniMax-M3.1-Flash/H3、DeepSeek Search 作为 `web_search` provider `e5b469ebd`。`ProviderSpec` 数量 **49**（合并版 46 / 校准基线 47）。
- Langfuse tracing（`providers/langfuse.py`，`9d2762a4f`）、Bedrock prompt cache `c2000d0a5`。
- 影响：第9.1（「×70+」严重高估）、第9.3 列表缺项。

### 2.9 工具系统
- **`edit_file` 退役**（`refactor(tools): retire edit_file in favor of apply_patch (#6915)` `b21d70ef8` 2026-12-02）：`filesystem.py` 现存 `read_file`/`write_file`/`list_dir`，无 `edit_file`。
- **`long_task.py` 删除 → `goal/` 包**（`refactor(goal): sustain one ReAct run until the goal closes (#6538)` `62c2ed4e7` 2026-11-03）：goal 工具现为 `goal/tools.py`（`create_goal`/`update_goal`）。
- **工具发现桥接**：新增 `agent/tools/tool_search.py`（`tool_search` + `call_tool`，:18 `DISCOVERY_TOOLS`），把 MCP 工具的发现从「每轮全量 schema」改为按需检索。新增 `json_schema.py`、`mcp_metadata.py`、`sandbox_check.py`、`shell_output.py`。
- 参数校验改用 jsonschema 不做强制转换 `8cce73465`。
- 影响：第5.5 工具地图、第6/12章、第10章 MCP。
- 注：工具名 `spawn`→`subagent`（`agent/tools/subagent.py:71 return "subagent"`）、模块 `spawn.py`→`subagent.py` 发生在**合并版之后、校准基线之前**（校准基线处已是 `subagent.py`/`subagent`），因此归入栏 A（合并版历史正文未校准），非「校准后又被推翻」。

### 2.10 Memory / Dream
- **Progressive wiki + drain Dream history (#4477)** `74d070f69`（2026-11-18）：新增 `agent/dream.py`（`run_dream`，把 Dream 从 loop 抽出）、`memory/wiki/` 渐进式知识库（`utils/gitstore.py:24 MEMORY_WIKI_PATH = "memory/wiki"`）、`templates/agent/dream_history.md`。Dream cursor 仍为 `memory/.dream_cursor`（`config/paths.py:10`）。
- `fix(memory): preserve session history when compaction fails (#6926)` `20192aad2`（2026-12-03）。
- 影响：第8章 Dream、Runtime §1.4/§1.6（wiki 为全新维度）。

### 2.11 Channels
- **新 channel：WhatsApp Agent Platform**（`74942bd19`，`channels/whatsapp_agent/`）。Matrix 群策略 `groupPolicyOverrides` / `listen`。QQ QR 连接。
- 各 channel 已是 **包目录**（`channels/<name>/{manifest,runtime,validation}.py`），非扁平模块；`channels/registry.py` 仍用 `pkgutil`。
- 影响：第13.2 渠道表（路径形态 + 缺新渠道）。

### 2.12 WebUI（量大，择要）
- Mission Control / Live Pulse / Active Drawer 重设计 `2ec8e8387`；会话内编辑重发 `a46217fba`；session-scoped reasoning effort；`!` bang commands；上下文图侧栏 `519ed8113`；可逆乐观更改 `0ea4fa979`；希伯来语 i18n。
- `webui/outbound_projection.py` → `webui/outbound_delivery.py`；transcript 走 SQLite display history（`webui/transcript.py:6 import sqlite3`、`:23 session.display_history`、`:40 sqlite_store`）。
- 影响：第14章（transcript JSONL、RuntimeEventBus）。

### 2.13 安全 / sandbox
- 新增 `security/sandbox_launcher.py`（bwrap/seatbelt 解析）、`execution/sandbox.py`（`build_sandbox_argv`）、`agent/tools/sandbox_check.py`；protected-path 配置 `5b84b78ca`。
- 影响：第17章、第20章 20.12.2（结论仍成立，机制更细）。

### 2.14 SDK / CLI / 更新
- SDK 统一 direct/streamed 执行 `7379c99f7`；`nanobot update` 托管安装与可恢复应用内更新 `fbb61a373`（新增 `update_*.py` 全家桶）；live settings 热应用不重启 gateway `32a66e8d0`（`config/live_settings.py`）。
- `/history` 命令删除 `c927808af`（2026-11-14）；`command/` 新增 `spec.py`/`results.py`/`status.py`/`application.py`/`user_shell.py`（`!` shell 命令）。
- 影响：第6.1、第14、第18章。

---

## 3. 文档失效点清单

`file:line` 均为**现行 tip（工作树）** 定位。栏 A = 第1–19章历史正文（合并版基线 2026-08-05）至今与现行源码不符；栏 B = 第20章校准后又被 10-16 → 12-03 改动推翻。

### 栏 A —— 历史正文未校准（第1–19章 / Runtime / 附录）

| # | 章节 | 旧说法 | 现行事实 | 源码证据 |
|---|---|---|---|---|
| A1 | 第2.2 目录 | 顶层含 `api/`（OpenAI 兼容 HTTP API） | `api/` 包已整体删除 | `ls nanobot/api` → 不存在；`cli/commands.py:151` |
| A2 | 第2.3 职责矩阵 | `Consolidator` = 「Dream 两阶段记忆压缩」 | `Consolidator` 是跨 turn 归档压缩器，与 Dream 分离（文档 8.8 自己已承认）；类仍在 | `agent/memory.py:851 class Consolidator`；Dream 独立于 `agent/dream.py` |
| A3 | 第3.2 | 每步写入 `StateTraceEntry` | 全仓（含合并/校准基线）均无 `StateTraceEntry`；现行用 `_run_turn_stage`+`TurnContext` | `agent/loop.py:1818-1826`、`:1830 _run_turn_stage`、`:146 TurnContext`；`grep StateTraceEntry` = 0 |
| A4 | 第3.3 | `_MAX_INJECTIONS_PER_TURN` 限制 mid-turn 注入 | 该常量已不存在（合并版有，校准基线起移除）；现行用 `injection_callback`/`terminal_injection_callback` | `agent/runner.py:134-135`、`:228 _drain_injections`；`grep _MAX_INJECTIONS_PER_TURN` = 0 |
| A5 | 第3.3 / Runtime §2.1·§8.13 | 「Micro-compaction」在 Runner 内截断旧 tool result | 无此命名符号；机制为 `max_tool_result_chars` + ContextGovernor（命名漂移） | `agent/runner.py:122 max_tool_result_chars`；`agent/context_governance.py:268 ContextGovernor` |
| A6 | 第3.4 / 第18.3 表 | OpenAI API 入口 `api:default`，经 `serve` | 入口与 `serve` 已删除 | `cli/commands.py:151 _retired_serve` |
| A7 | 第5.5 表 / 附录 | `agent/tools/spawn.py` / `SpawnTool` / 工具名 `spawn` | 现为 `agent/tools/subagent.py`、`SubagentTool`、工具名 `subagent` | `agent/tools/subagent.py:57 class SubagentTool`、`:71 return "subagent"` |
| A8 | 第5.5 表 / 第12章 | `long_task.py` 的 `long_task_*` 工具做 Sustained goal | `long_task.py` 已删除，goal 迁到 `goal/` 包，工具名 `create_goal`/`update_goal` | `ls nanobot/goal/`；`goal/tools.py:153/278 def name` |
| A9 | 第5.5 表 | `filesystem.py` 提供 `edit_file` | `edit_file` 已退役（#6915）；仅 `read_file`/`write_file`/`list_dir` | `agent/tools/filesystem.py`（无 `edit_file`）；`grep edit_file agent/tools/` = 0 |
| A10 | 第6.1 | CommandRouter 处理 `/history` | `/history` 命令已删除（`c927808af`） | `grep '"/history"' command/*.py` = 0 |
| A11 | 附录·源码速查 | `agent/loop.py::_process_system_message` | 该符号已不存在 | `grep _process_system_message agent/loop.py` = 0 |
| A12 | 第7.5 | 取消恢复调 `_restore_runtime_checkpoint(session)` | 现为 `session/recovery.py::restore_runtime_checkpoint`（模块级函数，非 loop 方法） | `session/recovery.py:323`；`grep _restore_runtime_checkpoint agent/loop.py` = 0 |
| A13 | 第11.2 | `RuntimeEventBus` 作为独立事件总线 | `RuntimeEventBus` 已移除（合并版有，校准基线起 0）；改走 `MessageBus.subscribe(AgentEvent)` + `bus/runtime_events.py` typed events | `grep -r RuntimeEventBus nanobot/` = 0；`bus/queue.py:92 subscribe`、`bus/runtime_events.py` |
| A14 | 第14.4 | `AgentProgressHook → RuntimeEventBus → WebSocket` | 同上；现行经 `MessageBus` typed event + audience 投影 | `bus/notification_delivery.py:20`；`session/webui_turns.py:524 bus.subscribe` |
| A15 | 第13.2 渠道表 | 渠道为扁平 `telegram.py`/`websocket.py`… 列「15+」 | 每渠道是包目录 `channels/<name>/{manifest,runtime,validation}.py`；新增 `whatsapp_agent` | `ls nanobot/channels/`（19 渠道目录 + tests）；`channels/whatsapp_agent/` |
| A16 | 第14.3 | WebUI transcript 是 JSONL（`webui/transcript.py`） | transcript 现走 SQLite display history | `webui/transcript.py:6 import sqlite3`、`:23 session.display_history`、`:40 sqlite_store` |
| A17 | 第15章 | `nanobot/api/server.py`（optional extra `api`），`/v1/chat/completions`、`/v1/models` | 整个 API server 与 extra 已删除（#6614） | `ls nanobot/api` = 不存在 |
| A18 | 第18.1 表 | `nanobot serve` 提供「仅 API」 | `serve` 现为退役占位报错 | `cli/commands.py:145-154` |
| A19 | Runtime §3.1 | `unified:default`（`unifiedSession=true`） | global shared session 已退役（#6621）；`UNIFIED_SESSION_KEY` 移除 | `session/keys.py`（仅 `HEARTBEAT`/dream 判定） |
| A20 | Runtime §3.2 | `{workspace}/sessions/{safe_key}.jsonl`，metadata 行 + 全量重写 | 现 SQLite `sessions.sqlite3`，且存储目录强制在 workspace 外 | `session/sqlite_store.py:176`；`session/location.py`（`RuntimeError` 约束）；`session/jsonl_migration.py` |
| A21 | Runtime §2.4 | `Session.enforce_file_cap(limit=2000)` + `retain_recent_legal_suffix` | `enforce_file_cap` 已移除 | `grep enforce_file_cap nanobot/` = 0 |
| A22 | 第9.1 | `providers/registry.py (ProviderSpec × 70+)` | 实际 **49**（合并版即 46，从未到 70+） | `grep -c 'ProviderSpec(' providers/registry.py` = 49 |

### 栏 B —— 第20章校准后又被推翻（10-16 → 12-03）

| # | 章节 | 旧说法（第20章） | 现行事实 | 源码证据 | 触发提交 |
|---|---|---|---|---|---|
| B1 | 20.10.2 / 20.10.3 | `SessionManager` 用 `FileLock`+临时文件+`os.replace`+可选 `fsync`；节选 `atomic_write_lines(...)`、`_save_unlocked` | Session 落 SQLite 事务；`_save_unlocked` / session 内 `atomic_write_lines` / JSONL 重写已删 | `session/sqlite_store.py`（`transaction`/`run_write`）；`grep _save_unlocked nanobot/session` = 0；`atomic_write_lines` 仅剩 `update_service.py`/`release_feed.py` | `8f6a5594f`(10-16)、`b32b1327c`、`80ac41b1f` |
| B2 | 20.10.2 | runtime checkpoint = 0600 sidecar 文件 + 主文件/sidecar mtime 覆盖 | checkpoint 现为 SQLite `metadata` 内 `_CHECKPOINT` 键，按 `generation` 做冲突拒绝 | `session/sqlite_store.py:456 save_runtime_checkpoint`（`SessionConflictError`）；`session/state.py:717 checkpoint_view` | `8f6a5594f` |
| B3 | 20.2.1 / 20.2.3 / 20.12.5 | `serve` 是被 WebUI/CLI 托管的独立 API 子进程；`process_runtime.py` 维护 API 后台进程 | API server 已删除；`ManagedProcessRuntime` 现仅托管 `GatewayRuntime`（gateway 子进程） | `cli/commands.py:151`；`gateway/runtime.py:235 GatewayRuntime(ManagedProcessRuntime[...])` | `220d5e697`(11-10) |
| B4 | 20.11.4 | session-bound cron 走 `submit_cron_turn` | 改名为 `submit_automation_turn` | `agent/loop.py:614`、`cron/bound_runner.py:20`；`grep submit_cron_turn nanobot/` = 0 | `28cbbb5bf`(12-01) |
| B5 | 20.5.1 | 「启用 unified-session 时需区分 identity 与 session key」 | unified session 整体退役 | `session/keys.py`（无 `UNIFIED_SESSION_KEY`）；`grep UNIFIED_SESSION_KEY nanobot/` = 0 | `e6b0aec2a`(11-12) |
| B6 | 20.5.1 / 20.5.4 | `_journal_pending_message()` 写 session metadata → `_enqueue_session_message` `put_nowait`；`_pending_queues` 作 admission point | `_journal_pending_message` 已删；记账走 `SessionInbox`/`SessionInboxes` + `state.queue_followup` | `grep _journal_pending_message agent/loop.py` = 0；`agent/loop.py:1400 _prepare_followup`；`agent/session_inbox.py:16/45`；`session/state.py:801` | `a46217fba`(11-28)、`5997a714f` |
| B7 | 20.11.3 / 20.12.3 | 「当前内存 bus 本身不能提供持久 outbox」（列为缺口） | scheduled results 已有 SQLite 持久 `DeliveryOutbox`（含 unknown/重放状态机） | `channels/outbox.py:29 class DeliveryOutbox`；`bus/delivery.py` | `9c1b16b3c`(10-17) |

> 未列入 B 但值得记一笔：第20章 20.13.3「回归索引」列的测试文件（`test_loop_concurrency.py`、`test_runner_core.py`、`test_context_governance.py`、`test_session_atomic.py`、`test_turn_delivery.py`、`tests/test_tool_contextvars.py`、`tests/session/test_recovery.py`、`tests/cron/test_session_delivery.py`、`tests/cli/test_process_identity.py`）在 tip **全部仍存在**（已逐一核对），该表仍是有效读码入口。

### 模块树差异（`3a28b9e6c` → `992b46d3c`，`nanobot/` 下 `.py`）
- **删除**：`api/{__init__,runtime,server}.py`、`agent/tools/long_task.py`、`agent/tools/sandbox.py`、`agent/cron_turns.py`、`triggers/local_turns.py`、`webui/outbound_projection.py`、`webui/thread_disk.py`、`config/provider_api_migration.py`、`agent/tools/_windows_job.py`。
- **新增（择要）**：`session/{sqlite_store,state,display_history,history_graph,jsonl_migration,location,image_attachments,message_content,snapshot_capacity}.py`、`execution/{processes,sandbox,files,http}.py`、`goal/*`、`channels/{whatsapp_agent/*,outbox,reply_formats,turn_notices}.py`、`agent/{dream,session_inbox,pending_inputs,execution_policy,web_runtime}.py`、`agent/tools/{tool_search,tool_search_index,json_schema,sandbox_check,shell_output,mcp_metadata}.py`、`providers/{compaction,claude_models,image_input,langfuse,model_options}.py`、`bus/delivery.py`、`update_*`、`config/{live_settings,network}.py`、顶层 `runtime_admission.py`/`context_graph.py`/`context_sources.py`/`data_access.py`/`prompt_assembly.py`。
- **顶层包变化**：新增 `execution/`、`goal/`、`llm_usage/`；删除 `api/`。

---

## 4. 仍然成立的部分（经核对于 992b46d3c）

- **Turn 七阶段 pipeline**（第20章 20.3.3、第3.2 阶段名）：`agent/loop.py:1818-1826` 完全一致（restore/compact/command/build/run/save/respond）。这是文档最稳的部分。
- **同 session 串行 / 跨 session 并发**（20.5.1）：`_run_session_queue` + per-session inbox + session lock（`agent/loop.py:1443`、`:359 _session_locks`、`:1504`）。
- **MessageBus 语义**（20.4.3 节选）：`publish()` 按注册顺序 await 本地 handler、`publish_nowait` 不保证全局 FIFO、两个顶层队列 `asyncio.Queue()` 无 maxsize —— 逐句吻合 `bus/queue.py:32-33/128/138`。
- **ProviderConversationState 身份字段**（20.8.3）：`providers/base.py:185-199` 仍含 `kind/provider/model/version/payload/pending_messages`，第20章「已非无版本」结论成立。
- **ContextGovernor 治理分层**（20.7.2）：`agent/context_governance.py:268 ContextGovernor`、`prepare_for_model:427`、`prepare_request:725`、`request_pressure`/`input_budget` 均在。
- **AgentRunSpec 契约**（20.6.1）：`initial_messages` 或 `transcript_input`/`transcript_builder` 二选一（`agent/runner.py:123-124`、`:357`），`checkpoint_callback`/`provider_state`/`events` 字段仍在（`:131/138/140`）。
- **Provider 工厂/快照链**（20.8.1）：`providers/factory.py:25 ProviderSnapshot`、`providers/registry.py`、`conversation_state.py:30 ProviderConversationStateController`、`prepare_request:111`。
- **Session ≠ Memory**（20.10.4）、**Recent History 不再由 system prompt 直接注入**（20.1.3/20.10.4）：现行 `agent/context.py:88 build_system_prompt` 仍只注入 identity/bootstrap/tool contract/current project/MEMORY.md/always skills/L1 summary/session summary，无 recent_history（`grep recent_history` = 0）。
- **Channel retry**（20.11.3）：`channels/manager.py:1138 _send_with_retry`、`:1169 should_retry_send_error`。
- **安全边界矩阵**（20.12.1/20.12.2）：`security/{network,workspace_policy,workspace_access,sandbox_launcher}.py`、`agent/tools/shell.py:430` Windows「running unsandboxed」告警。
- **Cron 持久化路径**（第16.1）：`{workspace}/cron/jobs.json`（`cli/gateway_runtime.py:549`）；`croniter` 调度模型不变。
- **Memory 文件布局**（第8.1/附录）：`memory/MEMORY.md`、`history.jsonl` journal、`memory/.dream_cursor`、`SOUL.md`/`USER.md`（`agent/memory.py:64-72`、`config/paths.py:10`）。
- **`process_direct` 仍为核心直连入口**：`agent/loop.py:2478`。

---

## 5. 建议（第1–19章是否应整体重写或归档）

1. **第1–19章不建议「继续追加」**。栏 A 已列出 22 处硬失效，且集中在结构性事实（目录、API、持久化、工具名、事件总线、渠道形态）。第20章的自我校准**没有、也不可能在保留旧正文的前提下覆盖这些**——它只对齐了自己核对过的符号。继续在文档里「保留历史正文 + 追加校准」会让读者必须同时读两套叙述并自行仲裁，这正是当前最大问题。

2. **推荐分两步**：
   - **归档**：把第1–19章整体移入 `NANOBOT_ARCHITECTURE_2026H1.md`（或 git tag），文件头加「历史快照（合并版 2026-08-05 基线），不再维护」。
   - **重写主干**：以第20章结构为骨架，产出对齐 2026-12-03 的新版主干（至少替换：持久化 SQLite、删 API 入口、Session/入队 `SessionInbox`、`submit_automation_turn`、`goal/`、`edit_file`→`apply_patch`、`subagent`、渠道包形态、`DeliveryOutbox`）。

3. **第20章本身也需就地订正**（不必重写）：至少就地标注 B1–B7 —— 尤其 20.10.2/20.10.3（JSONL/FileLock/fsync → SQLite）、20.2.1/20.2.3（API 子进程已不存在）、20.5.1/20.5.4（unified session + `_journal_pending_message`）、20.11.4（改名）、20.11.3/20.12.3（已有持久 outbox）。

4. **保持文档与基线的显式绑定**：今后每份增补都应写明源码 commit（且用**上游可追溯**的 commit，不要用 `1360d0d83` 这类本地 "111111" 垃圾提交当锚点——这正是本次校准基线需要纠偏的地方）。

5. 第20章 20.13.4 的「测试环境缺 `loguru`、pytest 未跑通」仍未解决（属环境，非源码）；如需回归证据，应在 nanobot 项目环境内补跑并把结果贴入。

---

## 未验证项（标注）
- 第20章正文内嵌的 Mermaid 图与源码节选**未逐行渲染核对**（文档 20.13.2 亦自述未做渲染级图形验证）。
- 「渠道 19 个」按 `nanobot/channels/` 下的渠道包目录计数（不含 `tests/`）；未统计 entry-point 注册的外部渠道插件。
- 2.14 的 live-settings 行为（不重启热应用）依据提交 `32a66e8d0` 与 `config/live_settings.py`/`webui/settings_apply.py` 结构推断，未运行验证。
