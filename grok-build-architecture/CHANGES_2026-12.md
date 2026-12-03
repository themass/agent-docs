# grok-build 架构文档变更对照

- **基线 commit**：`f0e3be1100ef5252488e3be8bb0e91cf68d8c305`（"Synced from monorepo"，2026-09-23，当时 `SOURCE_REV = 036a5d8348cd744767cd0b08518ab17bf608fa7f`）
- **现行 commit（HEAD）**：`1f65be077556b21b8a417ff310834b6a4a929098`（"111111"，commit date 2026-10-08；源码内容等同 2026-09-29 的同步 `2bdd1d6a`）
- **上游 SOURCE_REV**：`559751fdcec02d413e4c57c8832ab275e4f44980`（位于 `grok-build/SOURCE_REV`）
- **检查日期**：2026-12-03
- **源码仓库**：`/Users/gqli/work/deepagents/grok-build/`（本次检查全程只读）

> **一句话结论**：文档核心论断（Session FIFO、Turn 内双循环、Interjection、Memory/Plan/多 Agent 三维度、异步边界表）在 2026-09-23 基线 → HEAD 之间**没有任何架构级变化**；源码变更集中在外围子系统（权限规则拆 crate、sandbox 命令层重构、Memory batch dream、cloud-config/egress-proxy 等）。但核查中发现了 **12 个文档失效点**，其中大部分是**成文当时就不成立**的 crate 路径/名称错误（非源码演变导致），以及本地链接失效。逐条见 §3。

---

## 1. 版本与基线说明

### 1.1 commit 时间线（`git log --format="%H %ad %cd %s" --date=short`，作者日期 vs 提交日期）

| commit | author date | commit date | 内容 |
|--------|-------------|-------------|------|
| `4247f661` | 2026-09-19 | 2026-09-19 | Synced from monorepo（101 members） |
| `07e35a3d` | 2026-09-22 | 2026-09-22 | Synced from monorepo（102 members，+`xai-grok-file-lock`） |
| **`f0e3be11`** | 2026-09-23 | 2026-09-23 | **Synced from monorepo ← 文档基线**（SOURCE_REV `036a5d83…`） |
| `97f190f6` | 2026-09-29 | 2026-09-29 | Synced from monorepo（962 files，+123,822/−23,019，members 102→106） |
| `2bdd1d6a` | 2026-09-29 | 2026-09-29 | Synced from monorepo（68 files，members 106→107，SOURCE_REV `559751fd…`） |
| **`1f65be07`（HEAD）** | 2026-09-06 ⚠️ | 2026-10-08 | "111111"：仅新增 `doc-cn/` 四个中文文档 + 根 README 一段（+2,879 行，无源码改动） |

时间线要点：

1. 该仓是 xAI monorepo 的单向镜像（`grokkybara[bot]` 周期性 "Synced from monorepo"），本地历史短。
2. HEAD 的 author date（2026-09-06）**早于它自身内容**，是 rebase/cherry-pick 残留，不可信；按 commit date 它排在最后。
3. 文档整理日期 2026-09-10（文档中心 `README.md` 落款），文档目录文件 mtime 为 2026-09-13～09-20；文档描述所依据的源码状态即 2026-09-23 之前的同步 `f0e3be11`。文档成文后，源码只有 **09-29 的两次同步**（`97f190f6` + `2bdd1d6a`）。
4. 源码变更窗口 `f0e3be11 → 2bdd1d6a`（排除 doc-cn）：**991 个文件、+129,569/−27,951 行**；按文件操作 = 357 A / 6 D / 591 M / 37 R。其中约一半是新增测试与生成的 Swift/Kotlin schema。**文档赖以立论的核心循环文件几乎未动**：`turn.rs` +21/−4、`run_loop.rs` ±5、`acp_session.rs` ±3、`prompt/skills.rs` +2（改动内容为 context-window 选择、memory 注入 `compact_index` 参数、`managed_config`→`xai_grok_cloud_config` 调用路径迁移——均不影响文档任何论断）。

### 1.2 本地文档与源码仓 `doc-cn/` 副本的关系（检查中发现）

- `docs/grok-build-architecture/grok-build/` 下 **GROK_RUNTIME_PROMPTS.md、PACKAGE_MODULES.md、README.md 三个文件与 HEAD 的 `doc-cn/` 对应 blob 逐字节相同**（`git hash-object` 一致）。
- **ARCHITECTURE.md 不一致**：文档目录版 2,687 行，比源码仓 `doc-cn/` 版（2,076 行）多约 795 行——文档目录版多出 §1.2.1「完整性审查」、§1.2.2「参与者实体对照表」、「映射标准 Agent-Harness 对照表」等节，即本地版更新。
- **DESIGN_THINKING_SERIES.md 不存在于源码仓**（任何 commit 的 `doc-cn/` 都没有），它是本地文档目录独有的导读。
- ⚠️ 源码仓**工作区存在未提交删除**：`doc-cn/` 下 4 个文件均为 ` D`（已删除未 commit）。本地文档中心 README 里指向 `../../grok-build/doc-cn/…` 的链接因此在文件系统上已断（见 §3）。本次检查未做任何改动。

---

## 2. 变更清单（f0e3be11 → HEAD，按主题）

**先说结论：架构核心零变化。** Session 队列 FSM、Turn 双循环、Interjection、Sampler 流式、ChatState 单写者、异步边界 C1–C7/O1–O3 的全部关键符号在 HEAD 原样存在（证据见 §4）。以下变更均在外围子系统：

1. **workspace 规模：102 → 107 members**。新增 5 个 crate（`Cargo.toml` members 段，行 29/34/36/45/61）：
   - `xai-grok-cloud-config`、`xai-grok-egress-proxy`、`xai-grok-lifecycle`、`xai-grok-permission-rules`（均在 `97f190f6`）
   - `xai-grok-external-agent-migration`（在 `2bdd1d6a`）
   - 无任何 member 移除。
2. **权限规则从 workspace 拆出独立 crate `xai-grok-permission-rules`**（约 30 个文件 rename：`xai-grok-workspace/src/permission/{bash_command_splitting, exec_risk, managed_policy/*, policy, rules, resolution, shell_access, claude_settings…}` → `xai-grok-permission-rules/src/…`）。HEAD 上 `xai-grok-workspace/src/permission/` 只剩 gate/grants/sandbox_* 等运行时门。
3. **managed/cloud 配置从 shell 拆出**：`xai-grok-shell/src/managed_config/` 与 `agent/remote_config/` 迁到 `xai-grok-cloud-config`（managed_config、remote_settings、settings_refresh），`cache_file.rs` 迁到 `xai-grok-config`；`xai-grok-config` 另新增 `remote_settings.rs`（1,077 行）、`config_requirements.rs`、`compat.rs`。
4. **sandbox 命令/策略层大改（本窗口最大功能变更）**：`xai-grok-sandbox/src/command/` 整个目录基线不存在，HEAD 新增 `policy.rs`、`grant_store.rs`、`protected.rs`、`git_config.rs`、`violation/coarse.rs`、`backend/seatbelt_profile.rs` 及大量测试；`xai-grok-workspace` 新增 `sandbox/{mod,network,calls}.rs` 与 `permission/{sandbox_gate, sandbox_wire, sandbox_network}.rs`；另有新 crate `xai-grok-egress-proxy`（出站代理决策）。
5. **Memory：新增 batch dream 巩固子系统**：`xai-grok-memory` 新增 `batch_dream{,_plan,_commit,_catalog,_session,_recovery,_outline,_control,_io}.rs`（约 3,000+ 行）；shell 侧新增 `session/batch_dream.rs`、`acp_session_impl/batch_memory_dream.rs`；memory v2（`v2.rs`/`v2_consolidation.rs`）大幅扩展；注入侧 `helpers/memory_context.rs` 增加 `compact_index` 选项（注入标题未变，见 §4）。
6. **工具协议/运行时**：`xai-tool-protocol` 的生成 schema（Swift/Kotlin BotRelay）大幅扩张（+2,283/+1,324 行），`frames.rs`/`hook.rs`/`bot_relay.rs` 小改；`xai-tool-runtime` 收编 `mcp_structured_content.rs`（从 `xai-grok-tools/src/util/` 移入），`context.rs` +48、`render.rs` +73；`xai-tool-types/src/task.rs` +116。
7. **bash 工具实现重写**（`xai-grok-tools/src/implementations/grok_build/bash/mod.rs` +1,246/−92）。
8. **hooks dispatcher 重构**（`xai-grok-hooks/src/dispatcher.rs` +752/−459）。
9. **MCP elicitation 大扩展**（`xai-grok-mcp/src/elicitation.rs` +669）。
10. **voice clip**（`xai-grok-voice` + pager 派发测试新增）、`xai-acp-lib` 新增 `stdin_reader.rs`/`line_reader.rs`。
11. **杂项**：删除 `xai-grok-pager/src/slash/commands/scroll_debug.rs`、`xai-grok-test-support/src/uds_proxy.rs`、`e2e_grove_worktree.rs` 等；`rust-toolchain.toml` 仅注释精简，channel 仍 `1.94.0`。

**对文档的影响评级**：以上均为「补充/局部细化」级，没有一条推翻文档 Part I/II 的模型描述；但 §3 所列的 crate 索引类失效点需要修订。

---

## 3. 文档失效点清单

「性质」列区分 **A=源码演变导致失效**（成文时正确）与 **B=成文当时即不成立**（凭印象/虚构，基线 `f0e3be11` 同样验证）。

| # | 旧文档位置 | 旧说法 | 现行事实 | 源码证据 | 性质 |
|---|-----------|--------|----------|----------|------|
| 1 | `grok-build/DESIGN_THINKING_SERIES.md` 第 1 幕目录树 | `grok-build/` 下有 `crates/core/`、`crates/cli/`、`crates/provider/` | 目录树为概念示意，实际 `crates/` 只有 `build/ codegen/ common/` 三个分组；core/cli/provider 在本仓全部历史中从未存在 | `ls /Users/gqli/work/deepagents/grok-build/crates/`；`git log --all --diff-filter=A -- 'crates/core/*' …` 为空 | B |
| 2 | `grok-build/PACKAGE_MODULES.md:5` | 「Workspace 约 **80** 个 members」 | 实际 **107** 个 members（基线 `f0e3be11` 已是 102） | `grok-build/Cargo.toml` members 段（行 8–108） | B |
| 3 | `PACKAGE_MODULES.md:27` §2 | `xai-acp-lib` 在 `crates/common/xai-acp-lib` | 在 `crates/codegen/xai-acp-lib`（基线亦如此；common/ 下无此 crate） | `grok-build/Cargo.toml:12` | B |
| 4 | `PACKAGE_MODULES.md:50` §4 | `xai-grok-compaction-common`（`crates/common/xai-grok-compaction-common`） | **不存在**，任何历史 commit 均无此 member；只有 `xai-grok-compaction` | `git log --all --diff-filter=A -- '*compaction-common*'` 为空 | B |
| 5 | `PACKAGE_MODULES.md:60` §5 | `xai-workflow-types` | **不存在**；只有 `crates/codegen/xai-workflow` | `grok-build/Cargo.toml` 无匹配；`git log --all --diff-filter=A -- '*workflow-types*'` 为空 | B |
| 6 | `PACKAGE_MODULES.md:69` §6 | `xai-grok-chat-proxy`（`crates/codegen/`（若存在）） | 不存在；模型路由相关只有 member `prod/mc/cli-chat-proxy-types` | `grok-build/Cargo.toml:111` | B（文档已留"若存在"缓冲） |
| 7 | `PACKAGE_MODULES.md:88` §8 | `xai-build`（`crates/build/`） | 该目录下唯一 member 是 `xai-proto-build`（无 `xai-build`） | `grok-build/Cargo.toml:7`、`ls crates/build/` | B |
| 8 | `grok-build/ARCHITECTURE.md` §1.2.2 参与者实体对照表 | 源码落点 `session/chat_state/`、`session/persistence/`、`session/sampler/`、`session/replay_buffer.rs`、`agent/gateway.rs` | 五个路径基线与 HEAD **均不存在**。实际：ChatStateActor 在 `crates/codegen/xai-chat-state/src/actor/mod.rs:30`；PersistenceMsg 在 `crates/codegen/xai-grok-shell/src/session/persistence.rs:242`（文件非目录）；SamplerActor 在 `crates/codegen/xai-grok-sampler/src/actor/mod.rs:21`；ReplayBuffer 在 `crates/codegen/xai-grok-shell/src/agent/update_chunk_merge.rs:37`；`forward_fire_and_forget`（GatewaySender 语义）在 `crates/codegen/xai-acp-lib/src/gateway.rs:350` | 同左 | B（该节仅存在于本地版 ARCHITECTURE，未进源码仓 doc-cn，疑似未对照源码写成） |
| 9 | 文档中心 `README.md:4,14-17` | 上游文档链接 `../../grok-build/doc-cn/…` 四连 | 文件系统上已断：源码仓工作区 `doc-cn/` 4 文件被未提交删除（`git status` 显示 ` D`）；且其中 `doc-cn/DESIGN_THINKING_SERIES.md` **从未存在过**（该文件只在本地文档目录） | `grok-build` 仓 `git status --porcelain`；`git ls-tree HEAD doc-cn/` | A+（工作区状态）/ B（DESIGN 那条） |
| 10 | `grok-build/DESIGN_THINKING_SERIES.md:4-5`、文档中心 `README.md:50` | 对照链接 `../../pi/docs/DESIGN_THINKING_SERIES.md`、`../../openhuman/doc-cn/DESIGN_THINKING_SERIES.md` | 两个目标文件均不存在（`pi/docs/` 只有 `PI_DESIGN_GUIDE_ZH.md` 等；`openhuman/` 下无 `doc-cn/`） | `ls /Users/gqli/work/deepagents/pi/docs/`、`ls /Users/gqli/work/deepagents/openhuman/` | B（链接目标后来可能改名/删除；未查两仓历史，标**未验证**） |
| 11 | `PACKAGE_MODULES.md:102` §9 | 「文件权限/YOLO → 先看 `xai-grok-workspace`」 | 部分失效：权限规则**判定逻辑**（policy/rules/exec_risk/managed_policy/bash splitting）已拆到 `xai-grok-permission-rules`；workspace 只剩门/授权/沙箱接线 | `crates/codegen/xai-grok-permission-rules/src/{policy.rs,rules.rs,exec_risk.rs,…}`；`ls crates/codegen/xai-grok-workspace/src/permission/` | A |
| 12 | `PACKAGE_MODULES.md` 全篇（crate 索引） | 未覆盖 09-29 新增的 5 个 crate 与三个新子系统主题（sandbox command 层、Memory batch dream、egress-proxy） | 需要补充：`xai-grok-cloud-config` / `xai-grok-egress-proxy` / `xai-grok-lifecycle` / `xai-grok-permission-rules` / `xai-grok-external-agent-migration`；`xai-grok-memory/src/batch_dream*.rs`（13 个文件）；`xai-grok-sandbox/src/command/` | `grok-build/Cargo.toml:29,34,36,45,61`；`crates/codegen/xai-grok-memory/src/batch_dream*.rs` | A |

统计：**失效点 12**（A 类 2、B 类 8、A+/未验证 2）。**架构核心论断失效点：0**。

补充两条**未验证项**（不计失效，但读者需知道）：

- `GROK_RUNTIME_PROMPTS.md` 提到的「Goal Verifier **2.2**」版本号：源码中只有 `GOAL_VERIFIER_*` 常量与 `goal_evaluator.rs`/`goal_classifier.rs`（如 `crates/codegen/xai-grok-shell/src/session/goal_classifier.rs:48`），未检索到「2.2」版本字符串；prompt 可能编译期内嵌（`xai-grok-agent/src/prompt/prompt_encrypted.rs` 存在），未逐字对照 prompt 全文。
- 文档中心 README 与 DESIGN 系列的 Pi / OpenHuman 对照表语义：本次未对 `pi/`、`openhuman/` 两仓核查，未验证。

---

## 4. 文档仍然成立的部分（逐项核查证据，均为 HEAD 现行源码）

**外层 Session FIFO + 队列 FSM（§I.5.2、§1.4、§1.5）——成立：**

- `State { running_task: Option<AgentTask>, pending_inputs: VecDeque<InputItem>, pending_notifications: Vec<PendingNotification> }`：`crates/codegen/xai-grok-shell/src/session/acp_session.rs:380,383,384`；「同一 session 只有一个 running_task」不变式仍由锁语义维持（同文件 50–61 行注释与 `sweep_pending_inputs`）。
- `run_session` 的 `select! { biased; … }`：`crates/codegen/xai-grok-shell/src/session/acp_session_impl/run_loop.rs:523-524`，arm 顺序与文档图一致——idle_flush（:526）、dream timer（:557）、model_switch（:574）、chat_state_event_rx（:581）、event_rx/ReplayBuffer（:625）、cmd_rx/SessionCommand（:653）、completion_rx（:2294，注释仍说明 cmd_rx 优先的 biased 因果）。
- `handle_completion → respond_to → maybe_start_running_task → maybe_drain_notifications`、`cancel_turn_for_send_now`：`run_loop.rs:2294+`、`acp_session_impl/cancel.rs`。

**Turn 内双循环（§1.6、§1.8）——成立：**

- `handle_prompt`：`acp_session_impl/turn.rs:451`；短路链仍在：bash 捷径 `extract_bash_command`（`acp_session_impl/tool_dispatch.rs:169`）、slash 解析 `slash_commands::resolve_human_intent`（`session/slash_commands.rs:1556`）、`TurnActiveGuard`（`acp_session_impl/turn_task.rs:36`）、`push_user_message_and_ack`（`turn.rs:1240`）。
- 内层 ReAct：`process_conversation_turn_with_recovery`（`turn.rs:1977`）→ `process_conversation_turn{,_inner}`（`turn.rs:2564,2615`），`loop_index`（:2706）递增、`identical_tool_calls` 硬停（:2707,2750）、`check_preflight_overflow`（`session/compaction.rs`）——与 §1.6 流程图一致。
- Sampler 流式：`run_turn_via_sampler`（`acp_session_impl/sampler_turn.rs:1716`）、`SamplerActor`（`crates/codegen/xai-grok-sampler/src/actor/mod.rs:21`）、`submit_and_collect`（`xai-grok-sampler/src/handle.rs:127`）、`turn_stream_drained`（`acp_session.rs`、`sampler_turn.rs`）。

**Interjection（§1.9、DESIGN 第 7 幕）——成立：**

- 两个缓冲区的区分仍是 `pending_inputs`（`acp_session.rs:383`）与 `pending_interjections: InterjectionBuffer<…>`（`acp_session.rs:863`）；类型来自独立 crate `xai-interjection-core`（`Cargo.toml:104`）。
- 「不 abort、注入 synthetic user、continue 内层」语义原样：`inject_synthetic_user_message`（`acp_session_impl/interjection.rs:243`）、`drain_interjections_at_safe_point` 返回 bool，注释原文 "caller may `continue` so the model sees them next"（`interjection.rs:303`）、`frame_user_turn`/`INTERJECTION_NOTE`（`turn.rs:1022-1023`）；`ToolLoop::FollowupMessage`（`acp_session_impl/types.rs:117,131`）。
- `follow_up_steer_enabled` 开关基线与 HEAD 均存在（`xai-grok-shared/src/ui_config.rs`）。

**实体/模块（§II.2、II.6）——成立：** `SessionHandle`（`session/handle.rs:53`）、`SessionActor`（`session/acp_session.rs:741`）、`ChatStateActor`（`xai-chat-state/src/actor/mod.rs:30`）、`ToolBridge`（`xai-grok-tools/src/bridge.rs`）、`MvpAgent`（`agent/mvp_agent/mod.rs` + `acp_agent.rs`）、`AgentDefinition`（`xai-grok-agent/src/config.rs`）、`AgentBuilder`（`xai-grok-agent/src/builder.rs:279`）。

**Memory / Plan / 多 Agent 三维度（§II.4）与 Goal harness（§II.5）——成立：** `memory_dream.rs`、`plan_mode.rs`、`goal_evaluator.rs`、`goal_classifier.rs` 均在原位；`xai-grok-memory` 的 `Relevant Memory from Past Sessions` 注入标题未变（`session/helpers/memory_context.rs:32`）；`task` 工具仍在（`crates/common/xai-tool-types/src/task.rs:1576`）。且 `plan_mode.rs`/`goal*` 在窗口内**零 diff**。

**§5.3 `prompt/skills.rs`、§4.5 `check_auto_compact_needed`/`run_compact_only`（`session/compaction.rs`）、§1.2.2 中 `prompt_queue.rs`/`turn_task.rs`/`handle.rs`/`acp_agent.rs` 等路径**——全部核实存在。

**GROK_RUNTIME_PROMPTS.md 载体文件**：其内容依托的 `plan_mode.rs`、`goal_evaluator.rs`、`goal_classifier.rs`、interjection、skills 相关源码在 09-23→HEAD 间未动（仅 `memory_context.rs` 58 行参数级变化）——文档与现行 prompt 源码无冲突迹象（全文逐字对照未做，见 §3 未验证项）。

---

## 5. 建议

1. **修订 `PACKAGE_MODULES.md`（最值得做一次）**：member 数改为 107；修正 `xai-acp-lib` 路径为 `crates/codegen/`；删除 `xai-grok-compaction-common`、`xai-workflow-types`、`xai-grok-chat-proxy` 三行（或标注不存在）；`xai-build` 改 `xai-proto-build`；§9「文件权限」行补 `xai-grok-permission-rules`；新增一节覆盖 5 个新 crate + sandbox command 层 + batch dream。
2. **修正 ARCHITECTURE §1.2.2 的五个「源码落点」路径**（按 §3 第 8 行的实际位置）。文档自身在 `ARCHITECTURE.md:2073` 已有「符号名 grep 定位；行号易漂移；上游 sync 后核对 `SOURCE_REV`」的约定，本次即为该约定的一次执行。
3. **DESIGN_THINKING_SERIES 第 1 幕目录树**：改为真实 `crates/{build,codegen,common}` + 「core/cli/provider 为概念角色」注记，避免读者按图找路。
4. **修复文档中心 README 链接**：四行「上游文档」链接目前全部落空（源码仓 `doc-cn/` 在工作区被未提交删除）。最小修法是指向本地副本 `./grok-build/…`；**源码仓工作区那 4 个 ` D` 是用户待处理事项**（恢复或提交删除），本检查未动。
5. **补一节「2026-09-29 同步要点」**：sandbox command 层（policy/grant/protected/seatbelt）、权限拆 crate、cloud-config、egress-proxy、batch dream——这批是下一版 ARCHITECTURE Part II 深潜的自然候选（`xai-grok-sandbox/src/command/` 基线不存在、现在 1,400+ 行核心 + 大量测试，现有文档完全未覆盖）。
6. 文档头加「基线 commit / SOURCE_REV」字段（现在只有整理日期），与源码仓 `SOURCE_REV` 机制对齐。

---

*检查方法：`git log --format="%H %ad %cd %s"` 定时间线；`git diff f0e3be11..2bdd1d6a --stat/--name-status` 圈定变更面；对文档逐条论断在 HEAD 工作区以 grep 符号 + 读实现核实（关键证据均给 file:line）；对 PACKAGE_MODULES 逐行与 `Cargo.toml`/目录实况对账；基线侧用 `git ls-tree f0e3be11` 区分「源码演变」与「成文即错」。*
