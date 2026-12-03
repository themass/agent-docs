# OpenCode 文档变更对照（2026-10-08 基线 → 2026-12-02 tip）

- **基线 commit**：`ee0e614221`（2026-10-08，`fix(core): preserve subagent notifications across location eviction (#54072)`；`packages/core` 版本 **2.0.26**）
- **现行 tip**：`b6eedbdcc2cd30f4b528c0ba2e44aab7c246cb12`（2026-12-02，`fix(core): revive dropped MCP servers when opening event subscriptions (#67902)`；`packages/core` / `packages/ai` 版本 **2.4.4**；`git describe` = `vscode-v1.0.1-19-gb6eedbdcc2`）
- **区间 commit 数**：**4966**（`git rev-list --count ee0e614221..b6eedbdcc2`）
- **区间 diff**：15520 files changed, +2 184 532 / −736 428（其中 `packages/core/src` = 612 files、+55 734 / −18 684；`packages/core/src/session` = 60 files、+7 846 / −2 418）
- **检查日期**：2026-12-03（源码仓全程只读：未 checkout、未修改、未 commit；历史状态一律用 `git show <rev>:<path>` / `git ls-tree <rev>:<dir>` 读取）

> **结论先行**：**V2 Session 内核没有被替换**（无 V3、无新内核），README 的「V2 Session 内核」定性仍然成立。
> 但 `ARCHITECTURE.md` / `AGENT_AND_MULTI_AGENT.md` 使用的**符号层词汇已整体失效**，且其中**很大一部分在基线当天就已失效**（详见 §1.2）——不能都算在这 4966 个 commit 头上。

---

## 1. 版本与基线说明

### 1.1 V2 内核现状：**仍是现行内核，无 V3**

| 判据 | 现行事实（tip） | 证据 |
|---|---|---|
| 表名仍以 `_v2` 命名 | `session_v2` 仍是 Session 主表 | `/Users/gqli/work/deepagents/opencode/packages/core/src/session/sql.ts:29` |
| 无 V3 符号 | `packages/core/src`、`packages/schema/src`、`packages/ai/src`、`packages/codemode/src` 中 `\bV3\b` 命中 **0**（唯一命中是模型数据文件 `packages/core/src/models-dev/snapshot.txt`） | 全仓 grep |
| V1 只剩兼容/迁移路径 | `packages/core/src/v1/config/`、`packages/schema/src/v1/`（`session.ts`/`permission.ts`/`legacy-event.ts`）、`packages/core/src/database/v1-migration.bun.ts` | `/Users/gqli/work/deepagents/opencode/packages/protocol/src/groups/migration.ts:24`（API 描述：「V1 to V2 session history migration」） |
| 主线仍是 admit → Drain → Provider Turn → Event/Projector → SQLite | 同名机制健在（`SessionInbox.admit`、`SessionRunner.drain`、`DrainResult`、`bus.project`） | 见 §2、§4 |

**README §「描述 V2 Session 内核」不需要改**；要改的是文档内部的符号名与落点。

### 1.2 文档基线的真实来源（重要：决定每条失效点的定性）

README 第 24 行称「专题 MD 已按 **2026-03** 源码校对」。逐 rev 验证后这个说法**不成立**，文档实际是**两个不同时代的混合**：

| 检验 rev | `packages/opencode/src/tool/task.ts` | `runTurnAttempt` | `ContextEpoch` | `AgentV2` | `EventV2` | `session_input` | `session.next.agent*` | `core/src/tool/bash.ts` |
|---|---|---|---|---|---|---|---|---|
| `d500a8432a` 2026-03-25 | **存在**（含 `task_id`） | 0 | 0 | 0 | 0 | 0 | 0 | 不存在（工具在 `packages/opencode/src/tool/bash.ts`） |
| `5d0f86606a` 2026-06-15 | 存在 | **1** | **7** | **35** | **140** | **8** | **6** | 不存在 |
| `fd97d789ef` 2026-07-21 | 存在 | 0 | 0 | 57 | 99 | 14 | 1 | 不存在 |
| `ee0e614221` **基线** 2026-10-08 | **已删除** | **0** | **0** | **0** | **0** | 仅历史 migration | **0** | 不存在 |
| `b6eedbdcc2` **tip** 2026-12-02 | 不存在 | 0 | 0 | 0 | 0 | 0 | 0 | 不存在 |

- **V1 时代的锚点**（`packages/opencode/src/tool/{task,plan,bash,apply_patch,registry}.ts`、`packages/opencode/src/agent/agent.ts`、`Tool.define("plan_exit")`、`task_id`）只在 **2026-03 前后**成立；`packages/opencode` 整包在 `44b6938b2a`（**2026-07-20** "removed packages/opencode"）删除 → **基线当天已失效**。
- **V2 符号层词汇**（`runTurnAttempt` / `ContextEpoch` / `AgentV2` / `EventV2` / `ToolRegistry` / `session_input` / `session.next.*`）只在 **2026-06 ~ 07 上旬**成立，各自改名时间：
  - `session.next.*` 事件 → `394e0b9045`（2026-07-03 #35217 "rename V2 session events"）
  - `runTurnAttempt` → `5d14c7a185`（2026-07-03 #35227 "align runner naming with step vocabulary"）
  - `ContextEpoch` / `session/context-epoch.ts` → `4045041554`（2026-07-02 #34917 "simplify system context into a belief model"）
  - `session_input` 表 → `session_inbox`，migration `20260812181746_session_inbox.ts`
  - `AgentV2` / `EventV2` / `core/src/tool/registry.ts` → `8db7487c89`（2026-07-26 "consolidate tool architecture"）
- 因此 §3 每条失效点都标注 **「窗口内」**（基线之后才坏）或 **「基线已坏」**，便于判断「重写」与「更新锚点」的成本归属。

### 1.3 包 / 目录树对比

**tip 新增（窗口内进入 monorepo）**

| 包 | 首次出现 | 内容 |
|---|---|---|
| `packages/cli-rs` | 2026-11-22 `6b1df0cceb` | Rust 原生 CLI/TUI（bin `opencode-native`），是 TS server 的 HTTP 客户端；插件 ABI 2.0；窗口内 56 commits |
| `packages/plugins` | 2026-10-13 `836c0e5e65` | 一方生态插件仓，**目前只有 `figma`**（id `opencode.figma`，`/Users/gqli/work/deepagents/opencode/packages/plugins/figma/index.ts:8`）；README 明说「走 Git URL 安装、不随 OpenCode 打包、不得注册进 Core 内置」 |
| `packages/gui-plugins` | 2026-10-27 `dae4077a96` | 内建 GUI 插件（browser/btw/context/debug/details/file/goal/microsoft-office/pairing/review/ssh/terminal/updater/wsl），取代被删的 `gui-extensions`；173 commits |
| `packages/process-daemon` | 2026-10-27 `76e1f5b0cc` | 原 `opencode-pty` 并入（portable-pty + libghostty-vt），tag `process-daemon-v0.3.2…v0.6.0` |
| `packages/data` | 2026-11-11 `070b980c0b` | 数据/share/图表服务；51 commits |
| `packages/lab` / `locale` / `nav-menus` / `patchmark` | 11 月下旬–12 月初 | 组件实验台、i18n、导航、patch 渲染 |

**tip 消失（窗口内）**：`web`、`function`、`console`、`containers`、`enterprise`、`stats`、`storybook`、`gui-extensions`、`posts`
**基线就已不存在**（文档 §2.2 包表里这些行属于「基线已坏」）：`slack`、`sdk-next`、`effect-sqlite-node`、`llm`

**npm scope**：`@opencode-ai/*` → **`@opencode/*`**（`a5312e169b` 2026-09-07 #47852）。文档 §2.2 的 62 处 `@opencode-ai/…` **基线当天已全部失效**。`llm` 包 → `ai` 包（`bb15b16499` 2026-07-15 "rename llm package"），也是基线之前的事；**`packages/ai` 并非窗口新增**（基线已有，686 files，`@opencode/ai` v2.0.26；tip v2.4.4，消费入口 `@opencode/ai` → `@opencode/ai/effect`）。

**`packages/core/src` 目录变化**（文档 §3 目录地图据此校正）

- 文档列出但 **tip 与基线都没有**：`control-plane/`、`id/`、`installation/`、`observability/`、`share/`、`system-context/`（2026-07-21 时存在 → 基线已坏）
- 窗口内**新增**：`automation/`、`blob-store/`、`machine/`、`space/`、`push/`、`modal/`、`experimental/`、`flag/`（`flag/` 基线没有）
- 窗口内新增顶层文件：`artifact.ts`、`automation.ts`、`blob-store.ts`、`console-access.ts`、`file-write.ts`、`flag.ts`、`model-retry.ts`、`shared-cache.ts`、`space.ts`、`usage-limits.ts`、`video-generation.ts`、`voice.ts`

---

## 2. 重大变更清单（按主题）

证据路径均为绝对路径；下文 `core/…` 指 `/Users/gqli/work/deepagents/opencode/packages/core/src/…`。

### A. Session / Drain / Epoch

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| A1 | **Drain 续跑坐标重构**：基线 `Continuation{step}` + 独立 `force` 布尔 → tip 单一 `Position` 联合 `Fresh{forced} \| Continue{step} \| BetweenTurns`；`BetweenTurns` 是新语义（步骤已完但未起新 turn，going idle 仍要跑 idle 钩子） | `core/session/runner/index.ts:25-35`（基线同文件 `:21-28` 是 `Moved:{continuation?}` / `Reloaded:{force,continuation?}`）；commit `a1e942988d` 2026-11-27 #66879 | §0.3、§6.1、§0.5 |
| A2 | **inbox 边界改为纯函数规划器**：新增 `plan(pending, reach)` + `Boundary = Control \| Promote \| Parked \| Empty` + `Reach = steer \| control \| input`；基线的 `nextPromotable` 已删除 | `core/session/inbox.ts:510-514,522-535,555`；`core/session/runner/index.ts:42-45`；基线 `nextPromotable` 在 `ee0e614221:…/session/inbox.ts:407` | §10.1、§10.2、§10.3、§0.5.1「promote 时机」 |
| A3 | **新增 idle 钩子**：Session 即将 idle 时触发 plugin hook `("session","experimental.idle")`，插件可在该边界补投输入；`SessionBackground.outstanding` 一并传入 | `core/session/runner/llm.ts:181-193`（基线该分支无 hook） | §6.1、§10.1 |
| A4 | **重启唤醒语义**：`session_inbox.wake_on_restart` 列 + `retireWakes()`；用户 interrupt 时收回未消费的 wake | `core/session/sql.ts:143`、`core/session/inbox.ts:35-47`、`core/session/execution.ts:189`；migration `20261201211559_inbox_wake_on_restart.ts` | §5.4、§12.2 崩溃语义 |
| A5 | **`session_pending` 表删除**（基线里已是无人引用的死代码） | migration `20261025154125_drop_session_pending.ts`；基线 `ee0e614221:…/session/sql.ts:100` | §5.4 |
| A6 | **`session_part` 表新增，历史从 part 行读取**；`experimental.part_rows` 默认 true（可回退整消息写） | commit `c1b5f1b416` 2026-10-28 #58915；`core/session/sql.ts:107`；migration `20261029002625_session_part.ts`；`/Users/gqli/work/deepagents/opencode/packages/schema/src/config/experimental.ts:42`；`core/session/projector.ts:325-331` | §5.1、§5.3、§5.4 |
| A7 | `session_v2.time_busy` 列新增（区间内 `session_v2` **唯一**新增列）；`agent` 列收紧为 `$type<Agent.ID>` | `core/session/sql.ts:59,66`；migration `20261029073502_session_time_busy.ts` | §5.4 |
| A8 | **`session/provider-context.ts` 删除**（v2.1 minor breaking）：provider 侧上下文信封废弃，原生压缩改存不透明 `native` 记录；历史边界类型 `SessionProviderContext.Provenance` → `Model.Ref` | commit `acdcdb8dd9` 2026-10-20 #57260；`/Users/gqli/work/deepagents/opencode/packages/schema/src/session-message.ts:41-44`；`core/session/history.ts:32,35,47-48` | §7、§12.1 |
| A9 | 新数据面（各带表）：`automation`（由 `schedule` 改写，`DROP TABLE schedule`）、`job`、`blob`/`blob_v2`/`blob_ref`（内容哈希去重）、`space`（带 revision 的 KV）、`machine`（配对机器 + iroh） | `core/{automation/sql.ts:11,job/sql.ts:7,blob-store/sql.ts:12,space/sql.ts:10,machine/sql.ts:4}`、`core/session/sql.ts:186,198`；commits `62d06fab22`(#64160)、`d580636cd4`(#63998)、`bf00f52937`(#64997)、`6b05ffaad2`(#67016)、`ae89557f87`(#67662) | §2.2、§3、§5.4 |
| A10 | Session 全文检索（FTS5）：索引由**运行时**建立（不在 migration 里），暴露 `opencode.session.search` / `.read` 工具；flag `sqlite_fts` | `core/session/{search-index.ts:22,319-322,search-build.ts,search.ts}`（基线 session 目录无这两个文件）；`core/tool/plugin/session-search.ts:64,77` | §5.4、§3.1 |

### B. admit / Queue / Steer / Abort

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| B1 | `admit` **名称与签名不变**（属「仍然成立」），周边全变：per-service `KeyedMutex`（基线是模块级全局锁）、`admitCompaction` 改直接 SQL 去重、新增 blob 媒体外挂（`hydrateInbox` / `externalizePayload`） | `core/session/inbox.ts:193`（基线 `:169`）、`:166-168`、`:243-255`、`:113,453-473` | §0.3、§5.2、§14.2 |
| B2 | inbox 条目类型是 `user \| synthetic \| compaction \| move`（**tip 与基线都没有** `input` / `notification` 条目类型；`notification_id` 只是 `job` 表主键，属另一子系统） | `/Users/gqli/work/deepagents/opencode/packages/schema/src/session-inbox.ts:54-58`（基线 37-46 同样四种）；`core/job/sql.ts:7` | §5.1「三种消息形态」、§5.2 |
| B3 | 事件名：入队/投递/取消/改投递方式 = `session.inbox.enqueued` / `.delivered` / `.cancelled` / `.delivery.changed`；文档写的 `PromptAdmitted` / `Prompted` 在 tip 与基线均 0 命中 | `/Users/gqli/work/deepagents/opencode/packages/schema/src/session-event.ts:213,220,227,237` | §5.2、§12.1、§14.2 |
| B4 | 运行控制术语是 **interrupt**（不是 abort）：`session.interrupt` API（带 `?resume`）、`Session.interrupt`（`Effect.uninterruptible` 包裹）、`SessionExecution.interrupt`、`InterruptReason`；另有面向模型的 `interrupt` 工具 | `/Users/gqli/work/deepagents/opencode/packages/server/src/handlers/session.ts:624-627`；`core/session/session.ts:313`；`core/session/execution.ts:30-34`；`core/tool/plugin/session-interrupt.ts:37` | §10.4 |
| B5 | steer / queue 语义不变（同一 inbox、steer 优先），但改为边界规划驱动：`steer()` / `queue()` 发 `InboxDeliveryChanged`，tip 另在 projector 加 `queue→steer` 守卫 | `core/session/inbox.ts:275,286,423-441`；`/Users/gqli/work/deepagents/opencode/packages/schema/src/session-inbox.ts:11-15` | §10.2、§10.5 |

### C. Provider Turn / LLM 层

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| C1 | 内层函数名：`SessionRunner.drain`（tip 新增 `{root:true}` span）/ `advanceToStep` / `runStep` / `settleStaleCompactions` / `settleStaleToolCalls` / **新增 `continueOutputLimit`** | `core/session/runner/llm.ts:71,87,229,239,357,400,430`（基线 `54,71,198,206,299,329`） | §0.5.2、§6.2、§11.1 |
| C2 | Step 结果新增 **`OutputLimit`**（输出截断续跑）与 `endsTurnTool` 门控；`needsContinuation` 仍在 | `core/session/runner/step.ts:32,40,64,104,158,343-346` | §6.2 |
| C3 | `LLMEvent` → **`StreamEvent`** 改名；`runner/publish-llm-event.ts` → `runner/publish-stream-event.ts`；新增 `runner/live-tool-metadata.ts` | commits `77895b913b` + `f552fabfb7`（2026-12-01）、`99952796f1`（2026-11-19） | §12.1、§20 |
| C4 | `runner/max-steps.ts` **不是新增文件**（基线与 tip 字节相同），只导出 `MAX_STEPS_PROMPT`，由 `agent.info.steps` 触发并把 `toolChoice` 置 `"none"` | `core/session/runner/max-steps.ts`；`core/session/runner/llm.ts:41,263,279,282` | §11.1（`steps` 字段） |

### D. Compaction / 上下文

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| D1 | **后台预压缩**（区间内最大改动）：`Interface.precompute`、`Settings.background`（默认 true）、`PRECOMPUTE_LEAD=60_000`、`PRECOMPUTED_TAIL_SHARE=0.4`、`PRECOMPUTE_MAX_FAILURES=2`；runner 每步与 idle 路径都会调用 | `core/session/compaction.ts:52,80-83,114-124,159-172,356,433`；`core/session/runner/llm.ts:262,343-345`（基线完全无 `precompute`） | §7.3 |
| D2 | 压缩预算与估算升级：`Estimate{measured,estimated}`、`calculateCeiling`、`SHRINK_STEPS=[0.85,0.7,0.5,0.35]`、`RESERVE_SHARE=0.15 / RESERVE_MIN=16_000`、未知窗口 `UNKNOWN_WINDOW=200_000` 且此时自动压缩不触发 | `compaction.ts:60,128,130,136,138,1172,1175,1206`；触发点 `runner/llm.ts:256`(auto)、`329-335`(overflow)、`144`(manual) | §7.3 |
| D3 | 「prune 阶段」在代码里**从未存在**（基线也一样）：`compaction.prune` 配置被显式判为不支持；替代实现是**转录降级梯度** `TRANSCRIPT_LEVELS=[0, OUTPUTS_CLIPPED, OUTPUTS_REMOVED, USER_ONLY, OMITTED]` | `/Users/gqli/work/deepagents/opencode/packages/core/src/config/normalize.ts:396`（基线 `:333` 同样 reject）；`compaction.ts:149,151,1114`（基线只有单一 `TOOL_OUTPUT_MAX_CHARS=1250`） | §7.3、分卷原文「Phase1 Prune + Phase2 Summary」 |
| D4 | 保留尾部不再序列化成字符串，改存 `metadata.keepID`，读取时由新文件 `recent-text.ts` 重建（基线此处还留着 `// todo: this should become a msg reference`） | `compaction.ts:89-90,117,462,507,579`；新文件 `core/session/recent-text.ts:13,16` | §7.3、§5.3 |
| D5 | 压缩检查点会快照**后台任务**与**子 Agent**（flag `compaction_jobs` 门控） | 新文件 `core/session/compaction-background.ts:21`、`core/session/compaction-subagents.ts:32`；接入点 `compaction.ts:513,957-961` | §7.3 |
| D6 | `compaction` 专用 Agent Profile **仍在**（`mode=primary, hidden=true`），模型 `compaction.type==="native"` 时跳过 | `compaction.ts:288-297,319`；`core/plugin/agent.ts:96-100` | §11.3 |
| D7 | 系统上下文不再是「epoch 快照」而是 instruction 折叠：`instruction_state.epoch_start` + `InstructionState.prepare/epochStart`；新增按 cwd 加载的 `cwd-instructions` | `core/session/sql.ts:175-180`、`core/session/instruction-state.ts:80,180`、`core/session/history.ts:231,236`；新文件 `core/session/cwd-instructions.ts:19` | §7.1、§7.2 |

### E. Tool / Code Mode

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| E1 | 内置工具全在 `core/tool/plugin/*.ts`，**tip 25 个**（基线 15 个）；名称以 `export const name` 为准：**`shell`（不是 `bash`）**、**`patch`（不是 `apply_patch`）**、`read/write/edit/glob/grep/webfetch/websearch/question/skill/todowrite/subagent`，新增 `cd`、`machine`、`automation`、`artifact`、`session-search`、`session-interrupt`、`generate_image`、`generate_video`、`mcp-events` | `core/tool/plugin/shell.ts:28`、`patch.ts:20`、`todo.ts:10`、`subagent.ts:17`、`cd.ts:36`、`automation.ts:167`、`image-generate.ts:27`（bash→shell 改名在 `5ae93092aa` 2026-06-29） | §8.2、§16.1、§3.1 |
| E2 | 工具注册 API 不是 `Tool.define`，也**没有 `ToolRegistry` 符号**：`ctx.tool.transform(editor => editor.add({name,input,output,description,options,execute}))`；生效快照 `Tool.snapshot(policy, options)` 同时切 direct / Code Mode 两种表示 | `core/tool.ts:40-54,84,344,357-368,412-417`；调用点 `core/session/context.ts:184`；provider 侧交接 `core/session/model-request.ts:353`；自述见 `core/tool/AGENTS.md:1-10` | §8.1、§0.1、§11.4、§12.1、diagrams |
| E3 | **Code Mode 成为一等公民**：模型可见工具实际叫 `execute`（自由文本 `code` 块）；`agent()` / `llm()` 成为 **durable** 原语（start/wait/cancel）+ 只读工具标幂等 + 移除硬跑量上限 | `core/codemode/tool.ts:211,214`、`input-blocks.ts:1`、`agents.ts:242-245`；`/Users/gqli/work/deepagents/opencode/packages/codemode/src/codemode/tool.ts:153`、`tool-runtime.ts:717-792`；commits `da4ff1ec39`(#67628)、`569a8ae319`(#67641)、`a73b785090`(#67267) | §2.2（codemode 行）、§8、§9 |
| E4 | Code Mode 解释器外置：基线 `packages/codemode/src/{interpreter,stdlib}/*` 在 tip 已删/重挂到 `src/codemode/*`，依赖外部 `psychoscript` | `packages/codemode/package.json`（dep `psychoscript`）；Rust 侧 `d04e56b1a3`（2026-11-30 "run script plugins on psychoscript and remove Luau"） | §2.2 |

### F. 子 Agent / 多 Agent

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| F1 | **子 Agent 一律后台**：前台阻塞模式取消、`background` 参数删除，调用立刻返回 `sessionID`，子会话 idle 时以 `<background-result kind="subagent">` 回投父会话 | commit `66e2fb94b1` 2026-11-11 #63382；`core/tool/plugin/subagent.ts:19-28,52-56`（基线 `:51` 仍是「Foreground (default) runs the subagent to completion」） | AGENT §6 表 + 「父 Session 阻塞等待」结论、PLUGINS §4 |
| F2 | 续跑参数 `task_id` → **`sessionID`**；跟进已存在子会话会 join 其当前 run，且可换 agent / model（`switchAgent` / `switchModel`） | `subagent.ts:41-43,112-140`；`task_id` 只在 2026-03 的 `packages/opencode/src/tool/task.ts:19` 成立 | AGENT §6 |
| F3 | 深度限制仍在（默认 1），落点是 `experimental.subagent_depth`；顶层 `subagent_depth` 会被当不支持项报错；校验独立成模块 | `core/session/subagent-depth.ts:14`、`core/config/normalize.ts:45`、`/Users/gqli/work/deepagents/opencode/packages/schema/src/config/experimental.ts:60`；Code Mode 侧 `core/tool/plugin/codemode-agents.ts:206` | AGENT §6 |
| F4 | 子 Agent 回报通路新增文件 + 父 wake 修复；`subagent-completion` 仍在 | 新文件 `core/session/execution/subagent-report.ts:34,103,171`（基线 `session/execution/` 只有 `restart.ts`）；commit `60085922be` 2026-12-01 #63416 | AGENT §4、§6 |
| F5 | Agent 契约新增 **`instructions`（string 或 `{selected,unselected}`）**，Plan 模式改用它注入/撤销；markdown agent 支持 `name` frontmatter 覆盖 id | `/Users/gqli/work/deepagents/opencode/packages/schema/src/agent.ts:29-37`；commits `30ef864fe7`（2026-11-23 #63669）、`c1d2d2eb62`（2026-11-29 #67051）、docs `48656f17eb` | AGENT §2.1、§3 |
| F6 | Agent 注册表 API：`get/resolve/select/list`（**无 `default()`、无 `all()`**），`State.Transformable<Editor>`，`Editor = list/get/default/update/remove`，默认 id 走内部 `selectable` + `defaultID="build"` | `core/agent.ts:13,27-46,53-61,106`（`all()` 早在 `194b0615e0` 2026-06-30 移除） | AGENT §2.2（代码块已对不上） |
| F7 | Plan 模式落点：`opencode.plan` 插件 + **`~/.opencode/plan/`**（不是 `.opencode/plans/*.md`），并用 `execute.after` 钩子把越界 edit 的权限错误改写成可读失败 | `core/plugin/plan.ts:23,26,31,33-35,38-45` | AGENT §5、§3.1 权限片段、PLUGINS §4 |

### G. 插件 / MCP / 客户端

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| G1 | **MCP 韧性子系统**（窗口内成体系）：掉线保留工具 + 按需重连（退避 1s→10s）、按 `savedKey` 缓存工具清单、凭据切换丢弃陈旧工具、事件订阅时复活、连接池共享 | `5ad8bac230` 2026-11-30 #62756 → 新文件 `core/mcp/{resilience.ts:26,34-44,110,pool.ts,connection.ts,target.ts,errors.ts,event-stream.ts}`（基线该目录仅 5 文件，tip 12）；`core/mcp/index.ts:152-158,244,581-582,747,804,834,1064`；tip commit 本身 `b6eedbdcc2` #67902；flag `mcp_resilience` `/Users/gqli/work/deepagents/opencode/packages/schema/src/config/flag.ts:28` | §9.3、§9.4、§24 |
| G2 | **MCP skills** 新子系统：从支持 `io.modelcontextprotocol/skills` 的 server 载入 skill，命名 `<server>:<skill>`，带摘要校验 + 缓存 | `core/plugin/mcp-skill.ts:20,55-73,191`；flag `mcp_skills`；权限在窗口内**加了又撤**（`32e5583491` 2026-11-27 加 `{action:"skill",resource:"*@sha256:*",effect:"ask"}` → `d39473afce` 2026-11-30 删除），**对基线净变化为零**（两端均无该规则） | §9.1、§9.4 |
| G3 | 内置插件规模远超文档：tip **97** 个唯一注册 id（基线 **82**；窗口内 **+18 / −3**），文档只列 11 行 | `grep -rhoE 'id: "opencode\.[a-z0-9._-]+"' --include='*.ts' packages/core/src \| sort -u`（97）；同式跑 `ee0e614221` 得 82 | PLUGINS §2 |
| G4 | 窗口内**新增**内置插件：`opencode.goal`（`/goal`）、`opencode.home-memory`（全局记忆工作区，后改名 files）、`opencode.fork-notice`、`opencode.mcp.skill`、`opencode.config.session-search` | `core/plugin/{goal.ts:42,home-memory.ts:64,fork-notice.ts:16,mcp-skill.ts:20}`、`core/config/plugin/session-search.ts:10`；commits `8de0323975`(#59437)、`16bbbe635c`、`cf9fcc8b75` | PLUGINS §2、§4（`opencode-goal-plugin` 行已被 Core 内建覆盖） |
| G5 | config 插件目录**整合**：9 个单键 observer 文件删除，id 原样搬到 `observers.ts`；`compatibility` 并入 `skill.ts:234`；`config/plugin/` 由 21 文件变 15 | `core/config/plugin/observers.ts:44,63,80,94,105,115,126,138`；commit `e345e2b86d` 2026-11-29 #67214 | PLUGINS §2 |
| G6 | Provider 插件增删：删 `opencode.provider.{cohere,perplexity,vercel}`；`cerebras/kilo/llmgateway/nvidia/zenmux` 文件删除但 id 保留在 `attribution.ts`；新增 `google-ai-plan`、`openai-context-caps`、`claude-agent`；权威清单是 `ProviderPlugins` 数组（31 项）+ 单独注册的 `DynamicProviderPlugin` | `core/plugin/provider.ts:36-67`、`provider/attribution.ts:27,32,38,44,49`、`provider/{google-ai-plan.ts:84,openai-context-caps.ts:19,claude-agent/index.ts:16}` | PLUGINS §2（各 `*-provider` 行） |
| G7 | 插件 API 分裂为 **4+ 种形状**：Core Effect `define({id, effect})`（不变）、promise `define({id, setup})`、TUI、GUI、Rust ABI 2.0；Context 新增 `automation / push / artifact / mcp / tool` 域 | `/Users/gqli/work/deepagents/opencode/packages/plugin/src/effect/plugin.ts:39-58,68-72`、`promise/plugin.ts:69-74`、`tui/plugin.ts:12`、`gui/plugin.ts:78,89,98`、`/Users/gqli/work/deepagents/opencode/packages/cli-rs/docs/plugins.md` | PLUGINS §1、§2 |
| G8 | **Rust 客户端出现**：`packages/cli-rs`（`opencode-native`）镜像 `plugin list --builtin` 并新增 `plugin types`，但 `upgrade / uninstall / plugin / serve` 仍 shell out 到 TS CLI；发布 bin 仍是 `@opencode/cli` | `/Users/gqli/work/deepagents/opencode/packages/cli/src/commands/commands.ts:301-330`；`packages/cli-rs/crates/cli/src/args.rs:395-413,679,1076` | PLUGINS §1（`--builtin` 仍对，但缺 `check`，且 CLI 主体叙事要加 Rust 分支） |
| G9 | **Feature flag 体系新增**：基线没有 `packages/schema/src/config/flag.ts` 也没有 `core/src/flag/`；tip 有集中注册表 + `experimental.*` 逐项开关（`all_flags`、`part_rows`、`full_codemode`、`sqlite_fts`、`machines`、`opencode_api`、`compaction_jobs`…） | `/Users/gqli/work/deepagents/opencode/packages/schema/src/config/flag.ts`、`…/config/experimental.ts:1-80`；`ls /Users/gqli/work/deepagents/opencode/packages/core/src/flag` | §2.2、§3、§8.1（工具可见性 = flag + policy 共同决定） |
| G10 | 一方生态插件进仓但**不打包**：`packages/plugins` 只有 `figma`；`packages/gui-plugins` 是内建 GUI 插件（取代 `gui-extensions`） | `/Users/gqli/work/deepagents/opencode/packages/plugins/README.md`；`figma/index.ts:8`；commit `836c0e5e65`(#55049) | PLUGINS §3 |

---

## 3. 文档失效点清单

标注列：**窗口内** = 2026-10-08 基线之后才失效；**基线已坏** = 基线当天就不成立（更早的上游改名），与本次区间无关。

| # | 旧文档位置 | 旧说法 | 现行事实 | 源码证据 | 失效时点 |
|---|---|---|---|---|---|
| 1 | `ARCHITECTURE.md:161,184,194,196-210`（§0.5.2）、`:1108`（§11.1） | 内层一圈叫 **`runTurnAttempt`**，一个 Provider Turn 含多个 `runTurnAttempt` | 该符号不存在；内层是 `drain → advanceToStep → runStep`，一次模型尝试 = `runStep`（Step 结果 `Completed / OutputLimit / Compacted`） | `core/session/runner/llm.ts:71,87,219-226,239`；`core/session/runner/step.ts:32,40` | **基线已坏**（`5d14c7a185` 2026-07-03） |
| 2 | `ARCHITECTURE.md:157,202,228,736`（伪码 `prepare ContextEpoch`）、`:806-833`（§7.1）、`:538`（§3.1）、`:1433`、`:3148`、`:6564` | **Context Epoch** 是上下文版本边界；`ContextEpoch.prepare()` 从 DB 备课、Drain 每圈开头调用、Drain 退出销毁 | 无该符号、无该表（表早在 `20260804233008_loose_psylocke.ts:36,167` DROP）。系统上下文改为「信念 + instruction 折叠」：装载 = `session/context.ts` 的 `select/load`，工具集 = `registry.snapshot` | `core/session/context.ts:66-88,167,184`；`core/session/history.ts:231,236`；`core/session/instruction-state.ts:80,180` | **基线已坏**（代码删除 `4045041554` 2026-07-02） |
| 3 | `ARCHITECTURE.md:3148,6564`、`:524`、`:555`、`:829`、`:1333` | 源码目录 `packages/core/src/system-context/`（baseline / 内置 context source / registry） | 该目录不存在（基线也不存在）。系统上下文散在 `instructions/`、`session/system-prompt.ts`、`session/cwd-instructions.ts`（新）、`reference/`、`skill/` | `ls /Users/gqli/work/deepagents/opencode/packages/core/src/{instructions,reference,skill}`；`core/session/cwd-instructions.ts:19` | **基线已坏** |
| 4 | `ARCHITECTURE.md:832`、`:6043` | `instruction-context.ts` | 无此文件；现物 `core/instructions/index.ts`（`Admission:64`、`diff:144`）与 `core/config/plugin/instruction.ts:25` | 同上 | **基线已坏** |
| 5 | `ARCHITECTURE.md:121,151,185,239,265,632,642,651`（§5.2/§10.1）、`:530`（§3.1 `session/input.ts`）、`:1320,5058,6539`（§16.1） | 持久 inbox 是 **`session_input`** 表、文件 `session/input.ts`；消费靠 `UPDATE promoted_seq = N`，删除只在回滚 | 表名 `session_inbox`（自 `20260812181746_session_inbox.ts`），文件 `session/inbox.ts`；`promoted_seq` 已无活引用，投影靠 `session.inbox.delivered` + `delivery` / `enqueued_seq` 列 | `core/session/sql.ts:130-152`；`core/session/inbox.ts:193,303,631`；`grep promoted_seq` → 仅历史 migration | **基线已坏** |
| 6 | `ARCHITECTURE.md:713-723`（§5.4 数据表核心职责） | 五张表：`session / session_input / message / part / event` | 实际：`session_v2`、`session_message`、**`session_part`（新）**、`session_inbox`、`instruction_entry/blob/state`、`blob`/`blob_ref`/`blob_v2`、`event` + `event_sequence`、`automation`、`job`、`machine`、`space`；`session_pending` 已删 | `core/session/sql.ts:29,86,107,130,155,170,175,186,198`；`core/event/sql.ts:4,10` | **窗口内**（8 张新表 + 1 张删表） |
| 7 | `ARCHITECTURE.md:244,643,1049-1075`（§10.2/§10.3）、`:1384`（§18） | 两个动作 `promoteSteers()` / `promoteNextQueued()` | 两个函数名不存在（基线也没有）。现行为纯函数 `plan(pending, reach)` → `Boundary = Control \| Promote \| Parked \| Empty`，再由 `SessionInbox.promote` 执行；`reach` 由 `Position` 决定 | `core/session/inbox.ts:510-535,555,631`；`core/session/runner/index.ts:42-45` | **基线已坏**（基线用 `nextPromotable`，tip 又换 → 命名两段都不对） |
| 8 | `ARCHITECTURE.md:1076-1088`（§10.4 Abort）、`:1181-1205`（§13.1） | 「Abort」是运行控制信号 | 术语与 API 都是 **interrupt**：`session.interrupt`、`Session.interrupt`、`SessionExecution.interrupt`、`InterruptReason`；另有 `interrupt` 工具 | `server/src/handlers/session.ts:624-627`；`core/session/session.ts:313`；`core/session/execution.ts:30-34`；`core/tool/plugin/session-interrupt.ts:37` | **基线已坏** |
| 9 | `ARCHITECTURE.md:60,61,185,505,624,631,1143,1150,1455`（§0.1/§3/§5.1/§12.1/§23） | 事实流叫 **`EventV2`**；`event/` 目录负责「EventV2 定义」 | 命名空间是 `SessionEvent`（`core/session/event.ts:2` 只是 re-export），定义在 `packages/schema/src/session-event.ts`（`Event.durable({type:"session.*"})`）；`event/` 目录只剩 `sql.ts`（`event` + `event_sequence`）。全仓 `EventV2` 命中 0（仅一个 ACP 测试 fixture 局部变量） | `core/session/event.ts:2`；`/Users/gqli/work/deepagents/opencode/packages/schema/src/session-event.ts:60-69,667`；`core/event/sql.ts:4,10` | **基线已坏**（`8db7487c89` 2026-07-26） |
| 10 | `ARCHITECTURE.md:1108`（§11.1）、`AGENT_AND_MULTI_AGENT.md:85`、`PLUGINS.md:95` | 切 Agent 发 **`session.next.agent.switched`** | 事件是 `SessionEvent.AgentSelected`，wire type 字符串 **`session.agent.selected`**；`session.next` 只剩 TUI 命令 id，与事件无关 | `/Users/gqli/work/deepagents/opencode/packages/schema/src/session-event.ts:60-61`；`core/session/projector.ts:999-1003`；`core/session/session.ts:115`；无关命中 `packages/app/src/shell/commands/palette.ts:57` | **基线已坏**（`394e0b9045` 2026-07-03） |
| 11 | `AGENT_AND_MULTI_AGENT.md:26-41`（§2.1 代码块 `packages/schema/src/agent.ts:20-31`）、`:140`；`ARCHITECTURE.md:1104` | 契约类型叫 **`AgentV2.Info`**，字段 `id/model/request/system/description/mode/hidden/color/steps/permissions` | 类型是 `Agent.Info`；除上述字段外还含 **`name`**（基线已有）与 **`instructions`（string 或 `{selected,unselected}`）**；`steps` 仍在 | `/Users/gqli/work/deepagents/opencode/packages/schema/src/agent.ts:23-45`；`instructions` 加入 `30ef864fe7`（2026-11-23） | 名称**基线已坏**；字段**窗口内**新增 |
| 12 | `AGENT_AND_MULTI_AGENT.md:52-67`（§2.2 代码块 `packages/core/src/agent.ts:22-41`） | `AgentV2.Service`：`get / default / resolve / select / all`，`State.Transformable<Draft>`；「`selectable()` 决定谁能当默认主 Agent」 | 接口是 `get / resolve / select / list`（**无 `default()`、无 `all()`**），`State.Transformable<Editor>`，`Editor = list/get/default/update/remove`；默认解析是内部 `selectable` + `defaultID="build"`，`selectable` 非公开方法 | `core/agent.ts:13,27-46,53-61,106`（`all()` 在 `194b0615e0` 2026-06-30 移除） | **基线已坏** |
| 13 | `AGENT_AND_MULTI_AGENT.md:75-83`（§2.3 代码块 `session/sql.ts:51-56`，写 `permission: PermissionV1.Ruleset`） | session 行 permission 列是 `PermissionV1.Ruleset`；`agent: text()` | tip 是 `.$type<Permission.Ruleset>()`、`agent: text().$type<Agent.ID>()`；`PermissionV2` 不存在，`PermissionV1` 只在 v1 兼容层出现（10 个文件全在 v1/迁移路径） | `core/session/sql.ts:57-62` | 类型标注**基线已坏**；`$type<Agent.ID>` 基线后收紧 |
| 14 | `AGENT_AND_MULTI_AGENT.md:155-176`（§3.1 声称出自 `plugin/agent.ts:133-149`） | `plugin/agent.ts` 里定义 `plan` profile：`.opencode/plans/*.md` + `Global.Path.data/plans` 白名单 | `plugin/agent.ts` 现 119 行（基线 143），**没有 `plan` 块**（只有 build/general/explore/compaction/title/summary）；`plan` 在 `plugin/plan.ts`，目录 **`~/.opencode/plan`**，权限 3 条 + `instructions.selected/unselected` + `execute.after` 改写越界 edit 错误 | `core/plugin/agent.ts:53-119`；`core/plugin/plan.ts:23-45` | **窗口内**（`30ef864fe7` 重写 prompt/权限）+ 行数漂移 |
| 15 | `AGENT_AND_MULTI_AGENT.md:208,215-232`（§5：`packages/opencode/src/tool/plan.ts:15-44`、`Tool.define("plan_exit")`）；`ARCHITECTURE.md:1117,1119`；**`PLUGINS.md:96`**（把 `plan_exit` 当作 Core 原生「工具」列进边界表） | `plan_exit` 是 `packages/opencode` 里的 `Tool.define` 工具，`plan_enter` 由权限/UI 控制 | `plan_exit` / `plan_enter` 在 tip **与基线**都 0 命中；`Tool.define` 也 0 命中；`packages/opencode` 整包已删。Plan = `opencode.plan` profile + `~/.opencode/plan` 白名单 + `question` 权限 | 全仓 grep；`core/plugin/plan.ts`；包删除 `44b6938b2a`（2026-07-20） | **基线已坏** |
| 16 | `AGENT_AND_MULTI_AGENT.md:3,112,199,238,296`；`PLUGINS.md:94`；`ARCHITECTURE.md:1118` | `task` 工具在 **`packages/opencode/src/tool/task.ts`**，`subagent_type=explore\|general` | 包不存在。委派工具是 **`subagent`**，在 Core：`core/tool/plugin/subagent.ts:17`；参数名是 **`agent`**（不是 `subagent_type`）；`mode==="primary"` 被拒；权限 action 也叫 `subagent` | `core/tool/plugin/subagent.ts:17,32-36,96-108`；V1→V2 映射 `core/v1/config/migrate.ts:31`（`if (action === "task") return "subagent"`） | **基线已坏** |
| 17 | `AGENT_AND_MULTI_AGENT.md:271`（「后台模式」行） | `background: true` 需环境变量 `OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS` | 该环境变量全仓 0 命中（tip 与基线都没有）；`background` 参数已删；`66e2fb94b1` 起**子 Agent 一律后台** | `subagent.ts:19-28,52-56`（"Subagents always run in the background"） | 变量名**基线已坏**；语义**窗口内**变更 |
| 18 | `AGENT_AND_MULTI_AGENT.md:272,274` | 续跑靠 `task_id`；「父 Session **阻塞等待** 子 Session 完成（前台模式），结果以 `<task>…</task>` 回父对话」 | 续跑靠 **`sessionID`**；无前台模式；回投包是 **`<background-result kind="subagent">`**，由 `session/execution/subagent-report.ts` 经 inbox `admit` 送达；深度校验独立成 `session/subagent-depth.ts` | `subagent.ts:41-43,19-27`；`core/session/execution/subagent-report.ts:34,103`；`core/session/background-result.ts` | **窗口内** |
| 19 | `ARCHITECTURE.md:60,369,482,898-910,1021,1132`（§8.1/§9.3/§11.4） | 三类工具汇入 **`ToolRegistry`**；`ToolRegistry.materialize(permissions)` | 无 `ToolRegistry`、无 `materialize`。真相在 `Tool.Service`（`core/tool.ts`）：注册用 `editor.add`，生效集用 `snapshot(policy, options)`，快照同时切 direct / Code Mode | `core/tool.ts:40-54,84,344-368,412-417`；`core/session/context.ts:184`；自述 `core/tool/AGENTS.md:1-10` | **基线已坏**（`8db7487c89`） |
| 20 | `ARCHITECTURE.md:918-947`（§8.2 工具清单 + 源码列表 `core/src/tool/{read,write,edit,apply_patch,glob,grep,bash,question,todowrite}.ts`）、`:592,790,1244` | 工具名 `apply_patch`、`bash`；文件在 `core/src/tool/*.ts` | 文件在 `core/src/tool/plugin/*.ts`；命令工具叫 **`shell`**、补丁工具叫 **`patch`**；`todowrite` 的实现文件是 `todo.ts`；另有 Code Mode 的 `execute` | `core/tool/plugin/shell.ts:28`、`patch.ts:20`、`todo.ts:10`；`core/codemode/tool.ts:211` | **基线已坏**（bash→shell `5ae93092aa` 2026-06-29） |
| 21 | `ARCHITECTURE.md:874-890`（§7.4）、`:6009-6010` | 源码 `core/src/tool-output-store.ts` 与 `core/src/config/tool-output.ts` | 实际 `packages/core/src/tool-output.ts`（241 行）与 **`packages/schema/src/config/tool-output.ts`**（配置 schema 已迁到 schema 包） | `ls` 两处路径 | **基线已坏** |
| 22 | `ARCHITECTURE.md:358-465`（§2.1/§2.2 包图与职责表）、`:368,440,441,455,456,634` | 包名 `@opencode-ai/{core,llm,plugin,codemode,web,slack,…}`、`sdk-next`、`effect-sqlite-node`、`function`、`enterprise/console/containers/stats` | scope 已改 **`@opencode/*`**；`llm` → **`ai`**；`web/function/console/containers/enterprise/stats/storybook/gui-extensions` tip 已删（`slack/sdk-next/effect-sqlite-node` 基线就没有）；tip 新增 `cli-rs/data/lab/locale/nav-menus/patchmark/plugins/gui-plugins/process-daemon` | `/Users/gqli/work/deepagents/opencode/packages/core/package.json:2`（`@opencode/core`）；scope 迁移 `a5312e169b`（2026-09-07）；`llm→ai` `bb15b16499`（2026-07-15） | scope/包名**基线已坏**；增删**窗口内** |
| 23 | `ARCHITECTURE.md:489-527`（§3 Core 目录地图） | 目录含 `control-plane/ id/ installation/ observability/ share/ system-context/` | 这 6 个 tip 与基线都没有（2026-07-21 存在）；tip 新增 `automation/ blob-store/ machine/ space/ push/ modal/ experimental/ flag/`（`flag/` 基线也没有） | `ls /Users/gqli/work/deepagents/opencode/packages/core/src`；`git ls-tree --name-only ee0e614221:packages/core/src` | 6 个目录**基线已坏**；`flag/` 等**窗口内** |
| 24 | `ARCHITECTURE.md:530-544`（§3.1 Session 子系统文件职责） | 含 `session/input.ts`、`session/context-epoch.ts`、`session/todo.ts` | 三个都不存在（基线也没有）；对应现物 `session/inbox.ts`、`session/{context.ts,instruction-state.ts}`、`tool/plugin/todo.ts`；tip 另新增 `background.ts`、`background-result.ts`、`compaction-background.ts`、`compaction-subagents.ts`、`cwd.ts`/`cwd-store.ts`/`cwd-instructions.ts`、`search*.ts`、`stored.ts`、`subagent-depth.ts`、`synthetic.ts`、`usage.ts` | `git ls-tree --name-only b6eedbdcc2:packages/core/src/session` | **基线已坏**（三处）+ **窗口内**（新增） |
| 25 | `ARCHITECTURE.md:1316-1339`（§16.1 阅读顺序）、`:6539-6564` | 路线 `server/api.ts → session/input.ts → run-coordinator → runner/llm → history → tool/registry.ts → permission.ts → projector`；补读 `system-context/ → reference/ → skill/ → context-epoch.ts`；「多 Agent：agent.ts → config/agent.ts → task/agent_switch/plan 工具」 | 现行路线：`server/src/handlers/session.ts → core/session/session.ts → session/inbox.ts → session/execution.ts → session/run-coordinator.ts → session/runner/llm.ts → session/context.ts → core/tool.ts → core/permission.ts → session/projector.ts`；上下文补读 `instructions/ → reference/ → skill/ → session/{system-prompt,cwd-instructions,instruction-state}.ts`；多 Agent 补读 `core/agent.ts → plugin/{agent,plan}.ts → tool/plugin/subagent.ts → session/subagent-depth.ts` | 上述路径已逐条存在性验证 | **基线已坏** |
| 26 | `PLUGINS.md:29` | 内置插件 `config-plugin` = `config/plugin/external.ts`，负责加载外部 npm/Git 插件 | 该 id 与该文件 **tip 与基线都不存在**。外部插件由 `core/plugin/module.ts`（`:64 {type:"package", target}`，npm `:108`）解析、`core/plugin/supervisor.ts` 按配置 `plugins` 驱动（配置解析 `core/config/plugin/source.ts:141`） | `git cat-file -e ee0e614221:packages/core/src/config/plugin/external.ts` → 不在树中 | **基线已坏** |
| 27 | `PLUGINS.md:19-37`（§2 内置插件表 11 行） | id 写作 `config-agent / config-provider / command / skill / models-dev / agent …` | id 是点号命名：`opencode.config.agent`（`config/plugin/agent.ts:37`）、`opencode.agent`（`plugin/agent.ts:53`）、`opencode.models.dev`（`plugin/models-dev.ts:35`）等；tip **97** 个内置 id（基线 82），含 25 个 `opencode.tool.*`、8 个 config observer（`observers.ts`）、`vcs.git/hg`、`websearch.*`、`prompt.identity/verbosity`、`warming`、`tool.input.repair`、`mcp.codemode.defaults` | `grep -rho 'id: "opencode\.[a-z.]+"' … \| sort -u`；`core/config/plugin/observers.ts` | 命名风格**基线已坏**；覆盖度**窗口内**继续落后（goal/home-memory/fork-notice/mcp-skill/config.session-search） |
| 28 | `PLUGINS.md:35` | 「各 `*-provider`：OpenAI、Azure、Bedrock、Vertex…」 | 权威清单是 `ProviderPlugins`（31 项）+ 单独注册的 `DynamicProviderPlugin`；`cohere/perplexity/vercel` 已删；`cerebras/kilo/llmgateway/nvidia/zenmux` 折叠进 `attribution.ts`（id 保留）；新增 `google-ai-plan`、`openai-context-caps`、`claude-agent` | `core/plugin/provider.ts:36-67`；`provider/attribution.ts:27-49` | **窗口内** |
| 29 | `PLUGINS.md:41-83`（§3 生态表 35 行，来源 dev.opencode.ai） | 该表 ≈「官方生态插件」 | 表中条目**都不是仓内包**：仓内唯一一方生态插件是 `packages/plugins/figma`（id `opencode.figma`），其 README 明确「走 Git URL、不随 OpenCode 打包、不得注册进 Core 内置」；`opencode-goal-plugin` 行已与 Core 内建 `/goal`（`opencode.goal`）重叠 | `/Users/gqli/work/deepagents/opencode/packages/plugins/README.md`；`figma/index.ts:8`；`8de0323975`（2026-10-29 #59437） | **窗口内** |
| 30 | `PLUGINS.md:3,15`（CLI 说法） | `opencode plugin list / add / update / remove`，`--builtin` 看内置 | `--builtin` **仍成立**（`packages/cli/src/commands/commands.ts:304-311`；`handlers/plugin/list.ts:61` 的 `p.source.type !== "builtin"`；内置标记 `core/plugin.ts:309`）；另有 **`check`** 子命令（`commands.ts:323`）；Rust 客户端另有 `plugin types`（`packages/cli-rs/crates/cli/src/args.rs:409`），但 `plugin` 等仍转发 TS CLI（`args.rs:679`） | 见左 | 部分**窗口内** |
| 31 | 分卷原文 `:1993-1995`（「Phase1 Prune + Phase2 Summary」）、§7.3 | Compaction 两步：内存 prune + 摘要边界 | 代码里从未有 prune 阶段（基线也没有）；`compaction.prune` 被显式判不支持。现行管线：`due` → `calculateCeiling` 预算 → `splitConversation`（`keepID`）→ `summarize` 或 `compactNatively` → `publish`；「丢旧文本」变成 `TRANSCRIPT_LEVELS` 梯度，并新增**后台预压缩** | `core/config/normalize.ts:396`；`core/session/compaction.ts:149,465,496,594,936,1061,1206` + `80-83,356,433` | Phase1 说法**基线已坏**；预压缩/梯度**窗口内** |
| 32 | `ARCHITECTURE.md:1255-1272`（§14.2 完整主链路 13 步） | 第 2 步 `SessionInput.admit`、第 3 步 `PromptAdmitted`、第 6 步 `Context Epoch`、第 8 步 `ToolRegistry` | 对应现物：`Session.prompt`（`core/session/session.ts:291`）→ `SessionInbox.admit`（`inbox.ts:193`）→ 事件 `session.inbox.enqueued`（`schema/src/session-event.ts:220`）→ `SessionContext.select/load` + `registry.snapshot`（`context.ts:66-88,184`）→ `Tool.snapshot`（`tool.ts:344`）；`SessionInput` / `PromptAdmitted` 均 0 命中 | 见左 | 混合（多数基线已坏） |

### 附：区间内 20 个新 migration（校验 §5.4 表清单用）

```
20261010180456_project_time_archived        20261024002554_session_allowance（随后被删）
20261024175301_drop_session_allowance       20261025123711_blob
20261025154125_drop_session_pending         20261026223005_schedule（后被 automation 取代）
20261029002625_session_part                 20261029073502_session_time_busy
20261029165540_schedule_checks              20261030054400_job
20261116043204_automation（DROP TABLE schedule）  20261116181958_automation_event_position
20261116213417_automation_active_index      20261119211416_machine
20261120004954_machine-key                  20261123115523_space
20261130201611_blob_catalog                 20261201211559_inbox_wake_on_restart
20261202041631_blob_hash                    20261202051500_blob_hash_cleanup
```

### 附：窗口内内置插件 id 增删（+19 / −3，PLUGINS §2 的增量依据）

**新增 19**：`opencode.config.session-search`、`opencode.fork-notice`、`opencode.goal`、`opencode.home-memory`、`opencode.mcp.skill`、`opencode.provider.google-ai-plan`、`opencode.provider.openai-context-caps`；tool 侧 `opencode.tool.{artifact,automation,cd,codemode-agents,image-generate,machine,session-interrupt,session-search,todo,video-generate}`、`opencode.tools.mcp-events`
**删除 3**：`opencode.provider.cohere`、`opencode.provider.perplexity`、`opencode.provider.vercel`
计数口径：`grep -rhoE 'id: "opencode\.[a-z0-9._-]+"' --include='*.ts' packages/core/src | sort -u` 得 tip **97** / 基线 **82**（+15 净增）。其中 `opencode.provider.claude-agent` 写作 `export const ID = "opencode.provider.claude-agent"`（`plugin/provider/claude-agent/index.ts:16`，**非** `id:` 形式），grep 数不到它，故按 id 语义计为 **+19 / −3**；prompt optimizer（`plugin/optimize.ts:26,44` 等）也没有静态 id 字符串，同样不计。
不计入增删的搬迁：`cerebras/kilo/llmgateway/nvidia/zenmux` 的**文件**删除但 **id 保留** 在 `provider/attribution.ts:27,32,38,44,49`；9 个 `config/plugin/*.ts` 文件的 id 原样搬进 `observers.ts`（`compatibility` 搬进 `skill.ts:234`）。`usage-limits.ts` 是 Service 不是插件；`notification` / `push` 在 Rust TUI 与插件 API 域，非 Core server 插件。

未验证：`packages/schema/src/artifact.ts` 存在，但 tip **没有 artifact 表**（`ArtifactTable` / `CREATE TABLE artifact` 0 命中）——`artifact` 目前是 blob 门面（`core/artifact.ts` + `blob-store`），不是独立持久实体。
未验证：FTS5 索引的具体 layout（`contentless_delete`）按 `core/session/search-index.ts:319-322` 阅读所得，未逐行核对；且它确实**不在 migration** 里（migration 目录 grep `fts5` → 0 命中）。

---

## 4. 仍然成立的部分

| 论断 | 现行证据 |
|---|---|
| **V2 Session 内核是主线**，V1 只作迁移/兼容；无 V3 | `session_v2`（`core/session/sql.ts:29`）、`core/database/v1-migration.bun.ts`、`packages/protocol/src/groups/migration.ts:24` |
| **admit 是 durable 签收**，「first admission wins」，崩溃后任务不丢 | `core/session/inbox.ts:193`（与基线 `:169` 签名一致）；`§12.2` 崩溃语义表整体成立（工具执行中未 settle → 重复执行风险，见 `core/session/execution/restart.ts:75`「at-least-once」） |
| **steer / queue 是 inbox 的 `delivery` 列，不是内存队列**；steer 优先 | `/Users/gqli/work/deepagents/opencode/packages/schema/src/session-inbox.ts:11-15`（"steer delivers before the agent's next model call, even mid-work"）、`core/session/inbox.ts:275,286,522-535` |
| **Drain 是外层**，`DrainResult = Complete / Moved / Reloaded`（变体名不变）；`RunCoordinator` 合并 wake；`Moved/Reloaded` 递归换实例继续 | `core/session/runner/index.ts:30-35`；`core/session/execution.ts:105-131`；`core/session/run-coordinator.ts:61,74,136,180` |
| **Session ≠ SessionExecution ≠ Provider Turn** 的三层区分 | `core/session/execution.ts:46,56`（process-local execution）、`run-coordinator.ts`（busy period）、`runner/llm.ts:71` |
| **Agent = 同一引擎上的配置切片**，靠 Location 级注册表 + Permission Ruleset 隔离，没有第二套 Runtime | `core/agent.ts:27-46,53-61`；`core/session/context.ts:167-190`；`agents.select` 已从 runner 上移到 `context.ts:167` |
| **切换 Agent 只在安全边界生效**（当前 turn settle 后，下一次 drain 才换 system / 工具集） | `core/session/session.ts:115` → `projector.ts:999-1003` 写 `session.agent` → `context.ts:167` 下一轮读取 |
| **Event → Projector → SQLite → History → `toLLMMessages`** 投影管线与幂等投影 | `core/session/projector.ts:937`（`bus.project(definition, projectSession)`）、`core/session/runner/to-llm-message.ts:247,337` |
| **工具输出超阈值外挂 + 预览引用**（Tool Output Store 思想） | `core/tool-output.ts`（241 行）、`packages/schema/src/config/tool-output.ts` |
| **MCP 是独立进程/远程服务，工具被转换成 Core 工具、不会自动注入上下文**；权限钩子包住 MCP 调用 | `core/tool/mcp.ts:53-55,131-141`、`core/mcp/index.ts:1064` |
| **Skill = 文本 guidance、Plugin = 同进程 Runtime 扩展、MCP = 进程隔离** 的三者对照（§9.4） | `core/skill/`、`core/plugin/{module,supervisor}.ts`、`core/mcp/connection.ts` |
| **插件 API 主形状仍是 `define({ id, effect })`**；`opencode plugin list --builtin` 可用 | `packages/plugin/src/effect/plugin.ts:68-72`；`packages/cli/src/commands/handlers/plugin/list.ts:61` |
| **内置 Profile 集合仍是 build / plan / general / explore / compaction / title / summary**（`mode`、`hidden` 语义不变；`general/explore` = subagent，`compaction/title/summary` = hidden primary） | `core/plugin/agent.ts:56-115` + `core/plugin/plan.ts:31` |
| **子 Session 靠 `parent_id` 隔离，深度默认 1 可调** | `core/tool/plugin/subagent.ts:147`、`core/session/subagent-depth.ts:14`、`packages/schema/src/config/experimental.ts:60` |
| **不存在 `agent_create` / `agent_list` 工具**；`plan.create` / `plan.update` 也不存在 | 全仓 grep 0 命中 |
| **客户端不持有业务真相**（UI = 投影/缓存，Core = 真相） | `server/src/handlers/session.ts` + `core/session/store.ts:103`；新增 Rust 客户端同样遵守（`packages/cli-rs/README.md`：它是 TS server 的客户端） |
| **`packages/ai` 不是窗口新增**（基线已有 v2.0.26，tip v2.4.4） | `git ls-tree ee0e614221:packages/ai` 存在（686 files）；窗口内只有增量文件与入口迁移 |

---

## 5. 建议

1. **先做定性修正**（比改锚点更要紧）：README 第 24 行把「过时」全归给「分卷原文」，并保证「专题 MD 已按 2026-03 源码校对」。事实是——**spine 的符号层来自 2026-06/07**，**包层与工具层锚点来自 2026-03 的 `packages/opencode`**，两者在基线之前就已失效，「2026-03 校对」既不可验证也不成立。建议删掉「按 X 月校对」这类说法，改用**基线 commit 号**作为唯一时间锚，并在 README 顶部说明「本文描述的是 2026-06~07 的 V2 内核符号；自 `ee0e614221` 起符号层已整体改名，见 CHANGES_2026-12.md §1.2」。

2. **必须重写**（机制/符号已不存在，局部修补不划算）：
   - §0.3、§0.5、§6、§7.1：`runTurnAttempt` / `ContextEpoch` / `ToolRegistry` / `session_input` 是全文心智模型骨架词（40+ 处）。改用 `Position(Fresh/Continue/BetweenTurns)` + `Boundary(Control/Promote/Parked/Empty)` + `reach(steer|control|input)` + `Tool.snapshot`；§7.1 重写为「instruction baseline 折叠（`instruction_state.epoch_start`）+ `session/context.ts` 装载 + 工具快照」。
   - §7.3 Compaction：改写成 `due → calculateCeiling → split(keepID) → summarize|native → publish` + `TRANSCRIPT_LEVELS` 梯度 + **后台预压缩**；删掉「Phase1 Prune」叙事。
   - §10.2/§10.3/§10.4：`promoteSteers/promoteNextQueued` → `plan()/promote()`；Abort → **interrupt**。
   - `AGENT_AND_MULTI_AGENT.md` §5、§6 整节（`plan_exit`、`Tool.define`、`packages/opencode/src/tool/task.ts`、`task_id`、`OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS`、「父会话阻塞」）：按 `core/tool/plugin/subagent.ts` 重写，把「**子 Agent 一律后台 + `<background-result>` 回投**」立为新的多 Agent 主线——这是窗口内最影响读者心智的行为变化。
   - §2.1/§2.2/§3 包与目录表：scope `@opencode/*`、`llm→ai`、包增删、`core/src` 目录增删。

3. **锚点策略**（文档最大的结构性弱点）：`AGENT_AND_MULTI_AGENT.md` 用 ```` ```20:31:opencode/packages/… ```` 形式的**行锚点共 9 处，tip 无一命中**（行号与文件都在漂移）；`ARCHITECTURE.md` 有 **0 个行锚点**，失效集中在散文里的路径表。建议统一改成 **`路径::符号`**（如 `packages/core/src/session/inbox.ts::admit`），并配一个 20 行 checker：把文档里的 `文件::符号` 逐个 `grep`，失败即报行号——这类校验完全机器可做，比人工守行号便宜得多，也是唯一能跟上上游节奏的办法。

4. **PLUGINS.md 应改为自动生成**（否则每轮重构继续落后：tip 内置 id **97**（基线 82），文档只有 11 行）：
   - 内置表：`grep -rhoE 'id: "opencode\.[a-z0-9._-]+"' --include='*.ts' packages/core/src | sort -u`（tip 97 / 基线 82，可 diff 出增删）；provider 组直接读 `packages/core/src/plugin/provider.ts:36-67` 的 `ProviderPlugins` 数组；
   - 生态表（§3）：仓内只有 `packages/plugins/figma`，其余全是站外第三方 —— 要么显式标注「非仓内、非官方维护、不自动加载」，要么删表只留文档站链接；
   - CLI 行：补 `check` 子命令，并注明 Rust `opencode-native` 的 `plugin` 系列仍转发给 TS CLI（`packages/cli-rs/crates/cli/src/args.rs:679`）。

5. **diagrams/ 需要重生成**：8 个图源里 5 个含失效术语 —— `opencode-runtime-stack.architecture.json`（`ContextEpoch` + `session_input` + `ToolRegistry`）、`opencode-cold-start.workflow.json`（`ContextEpoch`）、`opencode-queue-steer.workflow.json`（`session_input`）、`opencode-e2e-prompt.sequence.json` 与 `opencode-tool-pipeline.dataflow.json`（`ToolRegistry`）。

6. **值得新开章节的主题**（旧文档完全没有，且都在窗口内落地）：Code Mode（`execute` 工具 + durable `agent()`/`llm()`）、MCP 韧性（flag `mcp_resilience`）、Feature flag 注册表、blob 媒体存储与 `session_part` 行模型、automation / job / machine / space 四个新数据面、`packages/cli-rs` Rust 客户端与插件 ABI。

---

### 核查口径备注

- 所有「不存在」结论均**双端验证**：`git grep -c <sym> b6eedbdcc2 -- packages` 与 `git grep -c <sym> ee0e614221 -- packages` 同时为 0，并用 `git log -S <sym>` 定位改名 commit；只在 tip 缺少的情况会明说。
- 不确定项已标 **未验证**：artifact 表（无 DDL）、FTS5 layout 细节、inbox 是否曾有 `input`/`notification` 条目类型（四种类型两端一致，文档说法无出处）、`opencode plugin list --builtin` 在 Rust 客户端的实际输出（未运行二进制）。
- 源码仓未做任何写操作；tip 工作区干净（0 脏文件）；历史状态一律 `git show <rev>:<path>` / `git ls-tree <rev>:<dir>`，未 checkout。

---

## 复核更正（2026-12-03 · spine 与三篇专题 MD 重写时的实测）

> 本节由主会话落盘（重写 agent 只报告未写入）。每条都在 `opencode/` 源码仓实测，
> 基线 `ee0e614221`、tip `b6eedbdcc2`。**有一条同时纠正重写 agent 的报告**。

### 1. README 假保证在**第 25 行**，本文 §5.2 写「第 24 行」

`git show <基线>:docs/...` 无关；改前的 `README.md` 第 25 行即
「专题 MD 已按 2026-03 源码校对」。该行已重写（现 README:27 起说明「时间锚点只有基线 commit」）。

### 2. `AGENT_AND_MULTI_AGENT.md` 失效行锚点是 **11** 处，本文写 9 处

改前文件的锚点格式是 ` ```NN:NN:path ` （**不是** `path:NN`），位于
行 28, 54, 75, 87, 97, 125, 133, 155, 215, 242, 255。

> 方法记录：用 `path:\d+` 正则扫改前文件得 **0**，是模式写反导致的假阴性。
> 数锚点前先确认锚点**体例**，否则会把「11 处」误报成「0 处」或「9 处」。

### 3. `packages/core/src` 窗口内新增目录：本文与重写 agent **都错**

- **本文 §1.3 原列 8 个**：`automation/ blob-store/ machine/ space/ push/ modal/ experimental/ flag/`
  → `modal/` **基线已存在**（`git cat-file -e ee0e614221:packages/core/src/modal` 成功），且漏了 `job/`。
- **重写 agent 报告称 7 个**（`automation blob-store experimental flag job machine space`）
  → 漏了 `push/`（`push` 基线无、tip 有）。
- **实测**：`git ls-tree --name-only -d <ref> packages/core/src/` → 基线 **37**、tip **45**，
  窗口内新增 **8**：`automation blob-store experimental flag job machine push space`；移除 **0**。

> 坑：本地 `HEAD` 就是 tip `b6eedbdcc2`，主会话一度用 `HEAD` 与「基线别名」相比得到空差集。
> 比较必须显式用两个 rev，不能拿 `HEAD` 当其中一端。

### 4. diagrams 规格数：本文 §5.5 的「8 个图源 / 5 个含失效术语」不准

`diagrams/*.json` 改前共 **18** 个文件，其中**规格 9 个**（其余为 `.visual-check.json` / `.sidecar.json`）；
含死词的规格 **6** 个：`cold-start.workflow`、`dual-loop.workflow`、`e2e-prompt.sequence`、
`queue-steer.workflow`、`runtime-stack.architecture`、`tool-pipeline.dataflow`
（本文漏了 `dual-loop` 的 `Epoch.prepare`）。此外 `diagrams/README.md` 自身含 3 处死词
（`session_input` / `ContextEpoch` / `ToolRegistry`）。

另有一个**未登记的重复产物** `diagrams/opencode-runtime-stack.html`（706,956 B，与
`opencode-runtime-stack.architecture.html` **逐字节相同**），同样带旧标签。

### 5. 内置插件 id 的 grep 命令是**下限**，不是精确值

`grep -rhoE 'id: "opencode\.[a-z0-9._-]+"' --include='*.ts' packages/core/src | sort -u`
计数 tip 97 / 基线 82 复核一致，但会漏掉用常量声明的 id：
`packages/core/src/plugin/provider/claude-agent/index.ts:16` 写的是
`export const ID = "opencode.provider.claude-agent"`。PLUGINS.md 已注明此下限性质。

### 6. `packages/identity` 不是 workspace 包

`packages/identity/` 下只有 `mark-*.png` / `mark-*.svg` 品牌资产，**无 `package.json`**。
任何把它当 `@opencode/identity` 列进包表的写法都错（spine §2.2 已注明）。

### 7. `opencode/CONTEXT.md` 三处引用：不是窗口漂移，是**从未解析过的死链**

- **实测**：上游 `CONTEXT.md` 由 `76ee87ead8` 引入、由 **`4e74f77e44 delete context.md`（2026-07-13）** 删除。`git merge-base --is-ancestor 4e74f77e44 ee0e614221` = **真**，即**本文基线（2026-10-08）里它已经不存在**；tip `b6eedbdcc2` 同样没有。→ 这条不属于「基线→tip 变更」，本文任何版本都没法解析它，之前没进失效点表是因为它从来就没对过。
- **三处位置**：`ARCHITECTURE.md:1775`（spine，§29 阅读路径表）、`:4215`、`:4392`（后两处都在 `# 分卷原文：SESSION_AND_CONTEXT.md` 存档区 **4207..4398** 内）。
- **本轮只改 1775**：改指上游 tip 现存的 [`specs/v2/README.md`](../../opencode/specs/v2/README.md)（其 `## Authority` 表按关注点指定 `packages/protocol/src` / `packages/schema/src` / `packages/core/src` 归属，是现行「术语/契约权威」的实际承载者）。**4215 与 4392 不动**——存档区按本轮约定逐字节冻结，改它等于篡改原文；这两处缺陷以本条记录为准。
- 顺带确认 tip `specs/v2/` 有 8 篇：`README / catalog-config-plugin-lifecycle / claude-agent-provider / event-stream-architecture / provider-policy / push / session / tools`。

### 8. 我前一轮写的「存档区 123,795 B」是**字符数**，不是字节数

`len()` 作用在 `str` 上得到的是码点数。中文文档下字节数更大：重测 `PART1..EOF` 为 **173,574 B / 123,795 字符**（改前改后皆同）。
**一致性结论不变**（改前后完全相等），但单位标错了。以后测体量必须写 `len(s.encode())`，别写 `len(s)`。
