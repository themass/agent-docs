# Prime Agent 文档变更对照（基线 → 2026-12-02 tip）

- **基线**：`d592d5e7746408fe9097541af96d3239e263f7a1`（= `v0.10.0-41-gd592d5e77`），提交日期 **2026-10-13**，`persist child usage attribution rows to the parent transcript (#3386)`
- **现行 tip**：`21bc7c01e`（**2026-12-02**，`chore(deps): update yanked pin-project-lite in Cargo.lock (#4414)`）= `v0.10.7-1-g21bc7c01e`
- **检查日期**：2026-12-03；源码仓只读，工作树 0 脏文件，无 force-push / 垃圾提交痕迹

## 1. 版本与基线说明

文档自带三组"基线"表述，本文全部核清并选定主基线：

| 口径 | commit | 日期 | 说明 |
|---|---|---|---|
| 2026-09-09 重构 | `d4bc773d8` | 2026-09-09 | README 声明的"原 11 篇合并为 2 篇"时点；距 tip **818** commits |
| 文档写作时上游 HEAD | `a01c7923c` | 2026-10-15 | docs 最后一次提交（本仓库）当日的上游 tip；距 tip **361** commits |
| **文档实际校准基线** | **`d592d5e77`** | **2026-10-13** | `COVERAGE_AND_CHANGES.md` §1 与六篇文档"2026 源码校准补充"章节头都明确写这个哈希，**本文采用它**；距 tip **404** commits |

两点校正：

1. 六篇文档的补充章节都写"核对基线 `d592d5e77…`（**2026-10-15**）"。日期标签是错的：该 commit 落在 **2026-10-13**，位于 `v0.10.0`（10-09）与 `v0.10.1`（10-21）之间。哈希本身有效。
2. `d592d5e77` 不是 `main` 上最新可发布点，只是文档核对点。基线到 tip 之间发布 7 个版本：`v0.10.1`(10-21)、`v0.10.2`(10-28)、`v0.10.3`(11-12)、`v0.10.4`(11-17)、`v0.10.5`(11-18)、`v0.10.6`(11-30)、`v0.10.7`(12-01)。仓库根新增 `CHANGELOG.md`（首见于 `8aac86924`，2026-10-21）与 `SECURITY.md`（`9f2a0520f`）——这是本轮最省事的官方变更源。

`_archive/`（原 PART1–3 / ENTITY / WALKTHROUGH）按约定不核查：它已由 README 标注为历史归档，其中的 TypeScript/Pi 路径在基线时也已不存在，无需逐条打补丁。

## 2. 重大变更清单（按主题）

### 2.1 Workspace 与 crate 结构

| # | 变更 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| C1 | **新增 crate `pa-factory`**（factory 机器目录格式：loader / type checker / validator / compiler），仅依赖 serde/toml，被 `pa-core` 与 `pa-cli` 使用 | 首见 `aa94b4eb4`(11-25) `feat(factory): a machine can be a directory, compiled once`；`Cargo.toml:10`；`crates/pa-factory/src/spec.rs:26` | SOURCE_DEEP_DIVE §1、§2 依赖图；ARCHITECTURE.md:57「共 9 个 Rust crate」 |
| C2 | **新增 crate `pa-perf`**（性能语料生成 + bench harness，dev/CI 工具，不进发布 lane），依赖 pa-types/pa-core/pa-daemon | 首见 `41946110b`(10-16) `perf CI: pa-perf corpora + pty bench + the perf workflow`；`crates/pa-perf/Cargo.toml:1` 注释 | 同上（§1 的 crate 族列表、§2 图） |
| C3 | crate 族 9 → **11**；`Cargo.toml` members 现顺序为 telemetry/types/ai/models/agent/core/factory/daemon/tui/cli/perf | `Cargo.toml:3-15`；`ls crates/` | SOURCE_DEEP_DIVE §1、§2；ARCHITECTURE.md:57 |
| C4 | **TS-parity 战略正式废止**：删除对照 TS 二进制的测试与 CI 下载步骤，删除贡献文档里的 parity 门禁。措辞是 "the Rust port is complete and TS v0.9.8 is no longer the spec" | `e736697db`(11-09)；`d8e4af19b`、`58f9e8bb0` 删 parity 脚本 | SOURCE_DEEP_DIVE §11.2 缺口矩阵（parity 类验收项降级）、§11.3 验证限制；COVERAGE_AND_CHANGES §5/§7 |
| C5 | 死代码清理（基线之后）：删 `crates/pa-core/src/tools/{bash,edit,bash_guard,bash_local,edit_diff,…}.rs`（约 4965 行）、删 `workspace_snapshot` 模块、删 `pa-agent/src/proxy.rs`、删 dead kernel-bridge | `c13415b44`(10-27)、`20b4ad74b`(11-12)、`791ce3d8f`(10-14)、`d0344ead7`(10-14) | SOURCE_DEEP_DIVE §4.1 工具分层的隐含前提；见失效点 F1 |

### 2.2 模型可见工具面（README 核心论断所在）

| # | 变更 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| C6 | **模型可见工具只剩 `python_repl`**。daemon 会话构造时 `tools: vec![]`，由 engine 自行补一个 kernel-backed `python_repl`；源码注释直写 "Model tools: `python_repl` only" | `crates/pa-daemon/src/agent_engine/lifecycle.rs:1175-1176`；`crates/pa-core/src/session_engine/engine.rs:601-614`；`crates/pa-core/src/tools/ipython.rs:548,604`；`crates/pa-types/src/ai/mod.rs:269`（`PYTHON_TOOL_NAME = "python_repl"`） | **README.md:114**（「核心工具是 `bash`、`edit`、`python_repl`」）——见失效点 F1 |
| C7 | `bash` / `edit` 变成 **kernel 内 Python skill / 函数**，不是 agent tool：`await edit(...)`、`await bash(...)`、`!edit --path …` shell 形式 | `skills/edit/SKILL.md`；`prime-agent-runtime/src/rlm/bash.py:1374`（`def bash(`） | README.md:114；ARCHITECTURE_GUIDE §6.3 对比表 |
| C8 | `python_repl` 新增 `stop_cell` 参数（按 cell id 停一个后台 cell，内核被退休时如实报告状态丢失） | `crates/pa-core/src/tools/ipython.rs:570-583`；`bbcaa2d79` | ARCHITECTURE_GUIDE §6.3；SOURCE_DEEP_DIVE §6 |
| C9 | `await bash()` 语义改写：**移除 `yield_after`**，await 恒定 1 s 后让出并返回带处置指令的降级快照；persistent bash shell 跨 kernel/daemon 重启存活 | `98bf740b0`(10-30) `bash: await always yields after 1 s; remove yield_after`；`e8dc89969`(10-20)；`14c9b6930` `async L5` | SOURCE_DEEP_DIVE §6；RUNTIME_BRIDGES §2.5（阻塞语义表） |

### 2.3 Kernel / host.request（RUNTIME_BRIDGES 专题）

| # | 变更 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| C10 | **新增一组 turn-boundary host request**：`model.info`、`compact.status`、`compact.run`、`refine.status`、`refine.run`——`compact.run`/`refine.run` 只 **SCHEDULE**，在 settled boundary 消费，绝不在活动 turn 内执行 | `crates/pa-core/src/session_engine/turn_boundary.rs:196,233,269,315,337`；模块 doc `turn_boundary.rs:3` | RUNTIME_BRIDGES §2.5 类型表；GOALS_AND_REFINE §1.2 |
| C11 | kernel 侧新增 `rlm.end_turn()`（受认可的终止调用），Rust 在 host-request dispatch 处标记 cell 结束 turn | `crates/pa-core/src/kernel/manager/mod.rs:106`；`74591cdde`(11-04) | SOURCE_DEEP_DIVE §6；RUNTIME_BRIDGES §2.5 |
| C12 | **后台 cell（backgrounded/detached cell）一等公民**：await 超预算自动后台化、后台 cell 旁边可跑新 user cell、steer 会把运行中的 cell 后台化、后台 cell 持有 child-park 与 idle-eviction 驻留门并推迟 goal continuation | `crates/pa-core/src/kernel/manager/mod.rs:82,435,470,537`；`e44e9ae9d`(11-24)、`b0c4359df`(11-24 `async R3`)、`32f83edb1`、`4fb2e91f7` | SOURCE_DEEP_DIVE §6（把 cell 描述为同步阻塞）；RUNTIME_BRIDGES §2.4 时序 |
| C13 | kernel 生命周期重构：单一 owner task 负责 provisioner boot/stop/kill/dispose，显式 kernel 状态 + 单一 writer；venv 重建改为"在旁边建再换入"，不再删活环境 | `4de2c1aaf`(11-08)、`9923e3eb6`(11-08)、`627ca6c4f`(11-27)；`crates/pa-core/src/kernel/provisioner.rs:168`、`provisioner/owner.rs` | SOURCE_DEEP_DIVE §6、§11.2 kernel shutdown 验收项 |
| C14 | host-request 幂等/去重：manager 侧维护 `handled_host_request_ids`（HashSet + VecDeque） | `crates/pa-core/src/kernel/manager/mod.rs:53,419` | SOURCE_DEEP_DIVE §6 pending future 生命周期 |
| C15 | `agent_message.list_agents` 这个 host request **已移除**，调用直接返回错误并指向 `agent_observe.list_agents()` | `crates/pa-core/src/session_engine/agent_messaging.rs:398-402` | RUNTIME_BRIDGES §2.5 |

### 2.4 RLM 子 session / 用量归因

| # | 变更 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| C16 | **`rlm.spawn` 增加 `kind`**：`refine`（见 C22）与 `decision`（Decision API 子 agent，由 `decisionModel` 服务，回答以 `decision_api.decision` agent message 落回父 inbox） | `crates/pa-daemon/src/decision_engine.rs:1`；`crates/pa-core/src/session_engine/decision_api.rs`（`session_engine/mod.rs:16`）；`0557b152b`(11-23) | SOURCE_DEEP_DIVE §9；ARCHITECTURE_GUIDE §6.5 |
| C17 | **用量归因迁移**：删 `session_engine/rlm_usage.rs`，session 成本改为 **supervisor 所有且单调**，落到 pa-daemon 的 `session_usage.rs`/`usage_ledger.rs`/`usage_report.rs`；同时 schema revision bump（见 C26） | `88b0ba413`(11-25)；`crates/pa-daemon/src/{session_usage,usage_ledger,usage_report}.rs` | SOURCE_DEEP_DIVE §9 与 §12 源码索引；REFERENCE §5 ER（`child_usage_attributed` 语义） |
| C18 | `rlm.spawn` 可在指定 cwd 起 child；`rlm.session.messages` 让模型在 REPL 里读自己的 transcript（含被 compaction 摘要掉的部分） | `c6d4da942`(10-30)、`c8cbb5ba7`(11-03) | SOURCE_DEEP_DIVE §9；§8（compaction 后视图） |
| C19 | child 结算门变严：后台 cell 未交付完成前 child 不得 settle 为 done；child worker 崩溃时保住最终答案；refinement child spawn 不消耗 subagent 递归预算 | `ea103f36f`、`94435a3d4`(11-20)、`a0184b5e5`、CHANGELOG 0.10.7 | SOURCE_DEEP_DIVE §9、§11.2 RLM ledger 验收项 |

### 2.5 新增子系统（旧文档零覆盖）

| # | 变更 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| C20 | **Agent inbox**：machine notices（bash 完成、factory milestone、child 生命周期、heartbeat 触发）与投递的 agent message 汇入**每 session 的持久 journal `inbox.jsonl`**；合并计数提示 + 周期 count-only 提醒；模型用 `rlm.inbox.read()/count()`。基线之后相关提交 **33** 条 | `e7fd2039a`(11-19) 起；`crates/pa-core/src/session_engine/inbox.rs:30`（`INBOX_JOURNAL_FILE`）、`session_engine/mod.rs:28`；`prime-agent-runtime/src/rlm/__init__.py:634,686,1051`；`crates/pa-daemon/src/worker/inbox_queue_tests.rs`(+3150 行) | README 心智模型与 steer/follow-up 叙事；SOURCE_DEEP_DIVE §9；ARCHITECTURE_GUIDE §6.4 |
| C21 | **Factory（声明式状态机工作流）**：新 crate + `rlm.factory.run/status/stop/resume`、daemon run registry、TUI machines 页/节点视图、Rust 单一带 validator（从 harness 写入触达）、harness 新增 `factory` kind。相关提交 **55** 条 | `388dcb5ab`、`23dab0e5e`、`7d4058ba2`、`aa94b4eb4`、`48246141c`、`10b857711`；`prime-agent-runtime/src/rlm/factory.py:6102,6152,6158,6164`；`crates/pa-daemon/src/supervisor/factory_overview.rs`(+2366 行)；`crates/pa-core/src/refinement/mod.rs:10` | 全部主文档（无一处提及 factory）；ARCHITECTURE_GUIDE §6.5/§6.6 |
| C22 | **`/refine` 改为 spawn 一个 refine child session**（`rlm.spawn kind="refine"`），不再是 in-process 模型调用：fire-and-wake、不持 session lock 与 compaction flight；proposal 走标准 child-reply，父 wake 后 **重读 harness 状态**（stale-baseline 合同）再 apply；child 进一步跑"完整 agent turn + 普通工具"，child 死掉不回复即判 refine 失败 | `c83ae783a`(11-25)、`503f0bf14`(11-27)、`98dfc81a4`(11-26)、`01eb3ce11`；`crates/pa-daemon/src/refine_children.rs:3`；`crates/pa-daemon/tests/refine_child_e2e.rs`(+1793 行) | **GOALS_AND_REFINE §1.2 全链路**（`_planRefine → 等 turn 结束 → _applyRefine`）与 §1.3 步骤 2 |
| C23 | **A2A 模式**：`--mode a2a` 直接对外服务 A2A 1.0 协议（per-client token、owned tasks/contexts、`acceptedOutputModes`） | `47e351443`(11-27)、`1ad75661b`(11-26)；`crates/pa-daemon/src/a2a/server.rs:32,897`；`crates/pa-cli/src/args.rs:47-52,281`（mode 枚举 text/json/rpc/acp/**a2a**/daemon）；`crates/pa-cli/tests/a2a_mode_e2e.rs` | 全部主文档（客户端面只写了 TUI/ACP/RPC） |
| C24 | **ACP 扩展**：serve `_session/steering` 扩展（无运行 turn 时回 `promptRequired`）；serve `session/list`、`session/load` | `bede0c0ed`(11-21)、`852e776b9`(11-12) | SOURCE_DEEP_DIVE §7（客户端接入面） |
| C25 | 多模态与提示词：`attach_video` skill（OpenAI `video_url`）、413 image limit、`blockImages` 单一规则并在 admission 处拦截图片 prompt；system prompt 由 session 的 settings/resources 组装，`prime-agent prompt` 输出与真实会话一致；换 model 重建 system prompt | `262660387`(11-20)、`15ff0d27b`(11-13)、`ad320fef6`+`d485fb56f`(11-30)、`9c9ff3758`(11-22)、`c3ec7e480`(11-28) | SOURCE_DEEP_DIVE §5（SessionEngineConfig 组合边界） |

### 2.6 Daemon / 协议 / 可靠性

| # | 变更 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| C26 | **`DAEMON_SCHEMA_REVISION` 30 → 31**，`DAEMON_SCHEMA_ID` → `protocol-7-schema-31-8a8a7105aeeb`；`DAEMON_PROTOCOL_VERSION` 仍是 **7**（所以"Daemon v7"这个大标签成立） | `crates/pa-types/src/daemon/mod.rs:13,16,17`；bump 来自 `88b0ba413`(11-25) | SOURCE_DEEP_DIVE §7；REFERENCE 后端契约常量表(290 行) |
| C27 | server capability 集合新增 `persistent_shells`、`session_content_search`、`background_cell_abort`；client capability 集合不变（7 项） | `crates/pa-daemon/src/protocol.rs:320-328`（client，与基线一致）、`:345,346,358`（server 新增） | RUNTIME_BRIDGES §1.6 capability 列表 |
| C28 | 移除 **parked-seat turn admission**：丢失的 run 释放其 slot | `be86884dd`(11-21) | SOURCE_DEEP_DIVE §7（admission/backpressure 叙述） |
| C29 | 持久化次序收紧：**user row 只在 session admit 该 prompt 之后才落盘**（abort/未准入的 prompt 不再留下孤儿 user 行） | `3ad050593`(11-25) `persist user rows only after the session admits the prompt` | SOURCE_DEEP_DIVE §5.1、§10.1；REFERENCE 持久化契约核对清单 |
| C30 | compaction：阈值改为 **percentage + retention floor + combined(input+output) headroom 上限**的可配公式（`requested.max(retention_floor).min(combined)`），并可在一次 run 内的 tool-turn 阈值触发；`abort_compaction` 真正取消 `/compact`；拒绝空摘要、长度超限重试一次；摘要必须保留 **Outstanding Work**（在飞 subagent / bash handle / heartbeat / goal 及恢复指针） | `compaction.rs:161-192`；`a498cbd49`(10-14)、`6465da8ed`(10-13)、`1c126216e`(11-24)、`f87fa01c5`(10-19)、`00ec2549e`(10-21) | REFERENCE 常量表(296-297 行) 与 §6.4；SOURCE_DEEP_DIVE §8；GOALS_AND_REFINE「为什么 compaction 不是删除历史」 |
| C31 | Goals：pa-core 单一 continuation consult（print 模式共用）；turn 结束 **总是**发布 goal 变更（`/goal pause` 不再迟到）；provider stream 之前的 abort 不把 goal 打成失败；goal continuation 被后台工作挡住时 5 min 兜底唤醒一次 | `230fd9b02`(11-12)、`f02758e3c`(11-19)、`6679f881d`(11-20)、CHANGELOG 0.10.7 | GOALS_AND_REFINE §2.2 与「2026 补充」状态图 |
| C32 | 进程身份与配额：`shutdown` 会 **剪掉 pid 已被复用的 tracked worker**（start-id 不匹配即判已死、不发信号、清 socket/descriptor/journal）；`wait_for_idle` 显式切片有界，放弃的 wait 释放 worker permit | `50dd6995b`(11-30)；`f4d6df49c`；`crates/pa-types/src/platform/process` | SOURCE_DEEP_DIVE §11.2 "direct ticket process identity" 行 |
| C33 | 安全加固成批：拒绝 foreign-owned daemon socket dir 与跨 user socket peer（`786477cdd`)、私有数据文件 owner-only（`b906f9bfd`)、session 启动阻断 project-controlled code（`6abb29e69`)、update/installer 拒 https→http 重定向与不安全 update URL（`a4689cfa3`/`9d8d01025`)、project settings 4 MiB 上限且拒项目外链接（`91b90f1dc`) | 见左列 commit | SOURCE_DEEP_DIVE §10.4 权限边界（只写了 kernel/workspace/MCP/socket ticket） |
| C34 | 移除 session archive（`7889188e4`, 10-20）；移除 scoped models（`--models`、`enabledModels`、`set_scoped_models`、picker scope 行与 Alt+S，`064b1f6d7`, 11-30） | 见左列 commit | SOURCE_DEEP_DIVE §8（恢复/归档面）；REFERENCE §7 速查 |
| C35 | 其它：`print` 模式接 daemon client 与 background bash/heartbeat/skills（`76216b274`、`c20f93f67`）；graceful shutdown 中断的 turn 可续跑（`d8c603437`）；vendored crossterm 修 resize 同 poll 丢键（`8d8d01025`/`824da2892`，`vendor/crossterm/PRIME_AGENT_PATCH.md` 新增） | 见左列 commit | SOURCE_DEEP_DIVE §3（端到端）与 §10.7 跨平台 |

## 3. 文档失效点清单

标注规则：`【变更】`= 基线之后发生变化导致旧说法失效；`【基线时即错】`= 在 `d592d5e77` 就已不成立，属旧文档欠账，本轮一并纠正。

| # | 旧文档位置 | 旧说法 | 现行事实 | 源码证据 file:line |
|---|---|---|---|---|
| F1 | README.md:114 | 「当前模型可见核心工具是 `bash`、`edit`、`python_repl`」 | **【变更】** 模型可见工具只有 `python_repl`；daemon 传 `tools: vec![]`，engine 自己补一个。`bash`/`edit` 是 kernel 内 Python 函数/skill，不是 agent tool。`crates/pa-core/src/tools/{bash,edit}.rs` 已在基线后删除 | `crates/pa-daemon/src/agent_engine/lifecycle.rs:1175-1176`；`crates/pa-core/src/session_engine/engine.rs:601-614`；`crates/pa-core/src/tools/ipython.rs:604`；删除 `c13415b44` |
| F2 | SOURCE_DEEP_DIVE §7（289 行）、REFERENCE:290 | 「`DAEMON_PROTOCOL_VERSION=7`、`DAEMON_SCHEMA_REVISION=30`」 | **【变更】** revision = **31**，schema id = `protocol-7-schema-31-8a8a7105aeeb`；protocol version 仍 7 | `crates/pa-types/src/daemon/mod.rs:13,16,17` |
| F3 | ARCHITECTURE.md:57、SOURCE_DEEP_DIVE §1 | 「共 9 个 Rust crate」/ 9 个 crate 族列表 | **【变更】** **11** 个：新增 `pa-factory`、`pa-perf` | `Cargo.toml:3-15` |
| F4 | SOURCE_DEEP_DIVE §2 依赖图 | 9 节点依赖图 | **【变更】** 缺 `pa-factory`（← pa-core、pa-cli）与 `pa-perf`（→ pa-types/pa-core/pa-daemon） | `crates/pa-factory/Cargo.toml`；`crates/pa-perf/Cargo.toml:31-37` |
| F5 | RUNTIME_BRIDGES 头部源码锚点 + §四 源码速查（273-282 行）、REFERENCE §7（264-273 行）、ARCHITECTURE_GUIDE §5.2 包职责表、§1.2「三个名字别混」表 | `packages/coding-agent/src/modes/daemon/daemon-protocol.ts`、`core/kernel/index.ts`、`core/rlm-runtime.ts`、`packages/agent/src/`、`packages/coding-agent/src/{session,daemon,kernel,rlm,goals}/`、npm 包 `pi-ai`/`pi-agent-core`/`pi-coding-agent`/`pi-tui` | **【基线时即错】** 仓库内 **没有 `packages/`**（基线与 tip 的 `git ls-tree` 都是 0 条）。真路径：`crates/pa-types/src/daemon/{mod,command,plane,framing}.rs`、`crates/pa-daemon/src/{supervisor.rs,worker.rs,protocol.rs,peer_tickets.rs}`、`crates/pa-core/src/session{,_engine}`、`crates/pa-agent/src/agent_loop`。Pi 不在本仓，是同级仓 `/Users/gqli/work/deepagents/pi`（`packages/{agent,ai,coding-agent,tui,…}`） | `git ls-tree --name-only d592d5e77`（无 `packages`）；`crates/pa-types/src/daemon/plane.rs:18`；`crates/pa-daemon/src/main.rs:1,19,41` |
| F6 | RUNTIME_BRIDGES §2.1/2.2（130-156 行）、REFERENCE §3.1（123-128 行）、§5 ER | 「host.request = Jupyter Comm（ZMQ kernel），Comm target `"host.request"`，`HOST_COMM_TARGET`」；`KernelManager \|\|-- JupyterKernel : zmq`、`zmq_endpoint`、`kernel_pid` | **【基线时即错】** kernel 是 **最小 CPython REPL，newline-delimited JSON over stdio，protocol v3**；`host_request` 是 `{"event":"host_request","id":…}` 帧，不是 comm。`crates/pa-core/src/kernel/` 无 jupyter/zmq 字样；venv 就绪探针反向断言 `not hasattr(rlm, 'HOST_COMM_TARGET')` | `prime-agent-runtime/src/rlm/repl.py:1,38,300`；`crates/pa-core/src/kernel/protocol.rs:1-14`；`crates/pa-core/src/kernel/bootstrap/venv/probe.rs:77` |
| F7 | RUNTIME_BRIDGES §2.3/§2.5/§三 对照表、GUIDE §6.3 | 「cell 里读盘/写盘走 `host.request` 的 `read_file` / `write_file`，TS 侧做路径策略与大小限制」 | **【基线时即错】** `read_file`/`write_file` 作为 host request **在整个 crates/ 里 0 命中**（基线也 0）。kernel 里的 Python 直接读写文件（含自建 atomic write + fsync + rename）；host request 面是 `rlm.*`/`goal.*`/`rlm_heartbeat.*`/`compact.*`/`refine.*`/`model.info`/`agent_message.*` | 反证：`grep -r '"write_file"' crates/` → 0；`prime-agent-runtime/src/rlm/harness.py:671-686`；正表：`crates/pa-core/src/session_engine/host_requests.rs:76,80,96,211,226,248,305`；`turn_boundary.rs:196,233,269,315,337`；`rlm_host.rs:656,768` |
| F8 | RUNTIME_BRIDGES §2.6、REFERENCE §6.3、GUIDE §6.5 时序图 | 「`out = rlm.run("任务", timeout=…)` → 返回字符串给 `out`」（把 `rlm.run` 当用户 API，且同步拿答案） | **【基线时即错 + 已变】** Python **没有 `rlm.run`**（探针断言 `not hasattr(rlm,'run')`）。公开 API 是 `rlm.spawn()`（返回准入 handle，不返回答案）+ `rlm.collect()`；`rlm.run` 只是保留的 **host wire 名** | `prime-agent-runtime/src/rlm/__init__.py:264,530`；`venv/probe.rs:77`；`crates/pa-core/src/session_engine/rlm_host.rs:2,656` |
| F9 | ARCHITECTURE_GUIDE §三 全栈图（L1/L2/L3 分层）、§3.2「构建顺序：tui → ai → agent → coding-agent」、§3.4 `Agent` vs `AgentSession` 表 | 用 npm 包名 Pi 栈的层级描述当前实现 | **【基线时即错】** 现行是 Rust workspace；层级为 pa-types/pa-telemetry → pa-agent/pa-ai/pa-models → pa-core → pa-daemon → pa-tui/pa-cli（+ pa-factory、pa-perf）。`pa-agent` 确实有意独立（只依赖 anyhow/serde/tokio），这一层论断本身成立 | `Cargo.toml:3-15`；`crates/pa-agent/Cargo.toml:11-16` |
| F10 | REFERENCE §4（139-162 行） | runAgentLoop 流程图含 `cur_iter < max?` 判定；「`tools` = `[ipython]` + extensions」 | **【基线时即错】** Rust loop 没有 `cur_iter/max_iters` 计数器；停止由 `should_stop_after_turn` 与 `should_stop_before_turn`（macro，4 处 gate）+ steering/follow-up/continuation 三层 poll 决定。工具名是 `python_repl` | `crates/pa-agent/src/agent_loop/run.rs:34-42,158,185,197,221`；`crates/pa-types/src/ai/mod.rs:269` |
| F11 | SOURCE_DEEP_DIVE §1 映射表、§4 | 「`pi-agent-core`/`runAgentLoop` → `pa-agent::run_loop`」当作可外部调用的入口 | **【部分失效】** `run_loop` 是 `pub(crate)`；对外入口是 `run_agent_loop` / `run_agent_loop_continue` | `crates/pa-agent/src/agent_loop/run.rs:21`；`crates/pa-agent/src/agent_loop/entry.rs:15,67` |
| F12 | REFERENCE §5 ER（169-209 行） | `AgentSessionRuntime` 作为实体；`KernelManager \|\|-- JupyterKernel` | **【基线时即错】** `AgentSessionRuntime` 在 crates/ 里只出现在注释中（TS 名对照），不是 struct；kernel 侧真实类型是 `ReplKernelManager` + `IpythonKernelProvisioner` | `crates/pa-daemon/src/branch_navigation.rs:570`（仅注释）；`crates/pa-core/src/kernel/manager/mod.rs`；`crates/pa-core/src/kernel/provisioner.rs:168` |
| F13 | GOALS_AND_REFINE 头部源码行（`packages/coding-agent/src/core/goals.ts` · `core/refinement/refinement.ts`） | TS 文件路径 | **【基线时即错】** Rust：`crates/pa-core/src/goals.rs`、`crates/pa-core/src/refinement/`、`crates/pa-core/src/session_engine/{refine,auto_refine_trigger,refinement_gate}.rs`、`crates/pa-daemon/src/{refine_children,compact_autorefine}.rs` | 上述文件均存在；`crates/pa-core/src/goals.rs:6,7` |
| F14 | GOALS_AND_REFINE §1.2 存储行（`~/.prime/agent/harness/`（`refinements.jsonl`））、§四 分工表 | 文件名 `refinements.jsonl`；本地 harness 也放在 `~/.prime/agent/harness/` | **【基线时即错】** 状态文件是 `harness_state.json`，历史文件是 **`refinement_history.jsonl`**；**local 作用域落在 session artifact dir 下的 `harness/`**，只有 global 落在 agent dir（`~/.prime/agent`） | `crates/pa-core/src/refinement/mod.rs:13,14,122-133`；`crates/pa-types/src/platform/dirs.rs:38` |
| F15 | GOALS_AND_REFINE §1.2 流程图 + §1.3 步骤 2 | `_planRefine` → 等 turn 结束 → `_applyRefine`（同进程模型调用） | **【变更】** refinement 是 **spawn 出来的 refine child**（`rlm.spawn kind="refine"`），child 读盘自取 harness/history，父在 idle boundary 重读 harness 后 apply；child 无回复即失败 | `c83ae783a`、`503f0bf14`、`98dfc81a4`；`crates/pa-daemon/src/refine_children.rs:3` |
| F16 | GOALS_AND_REFINE「2026 补充」auto-refine 流程图与状态清单 | 流程含独立 `Review model → approves?` 步；状态含 `pending、last_review_at、settled_turns_since_review、in_flight、branch_version、pending_review` | **【变更】** daemon 侧该轮 **spawn 而不做 review**（"the child's own empty-edits judgment is the gate"）；状态只剩 `pending / last_review_at / in_flight / branch_version`，`settled_turns_since_review` 与 `pending_review` 已删。print 模式仍先 review（`start_auto_refine_after_compaction`） | `crates/pa-core/src/session_engine/auto_refine_trigger.rs:1-8,26-38`；基线同文件 `:32,40` 曾有这两个字段 |
| F17 | GOALS_AND_REFINE §1.1 `kind` 表（prompt/memory/skill/subagent） | 4 种 harness kind | **【变更】** **5** 种：新增 `factory`（声明式机器 spec，`arguments.machine` / `arguments.dag`） | `crates/pa-core/src/refinement/mod.rs:10`；`crates/pa-core/src/refinement/planner.rs:12` |
| F18 | SOURCE_DEEP_DIVE §11.2/§11.3、COVERAGE_AND_CHANGES §5（35 行）与 §7 | 「`test_agent_message_skill` 2 项 error，原因是旧 `packages/coding-agent/skills/agent-message/...` 路径不存在」——列为 P1 待修 | **【变更】** 已修：测试现指向 `skills/agent-message/src/agent_message/__init__.py`，旧路径依赖在基线后（10-19）就已消除。该 P1 验收项作废 | `prime-agent-runtime/test/test_agent_message_skill.py:10`（现值）vs `git show d592d5e77:prime-agent-runtime/test/test_agent_message_skill.py:10`（旧值）；`29f2b3ca4` |
| F19 | SOURCE_DEEP_DIVE §11.2「direct transport ownerClientId parity」、§7.1、RUNTIME_BRIDGES 2026 补充末段 | 「Rust supervisor 尚未移植 TS 对 `ownerClientId` 的 client-owned worker refusal」 | **仍然成立**（逐字仍在模块 doc 与代码里）；`owner_client_id: None` 亦仍在 | `crates/pa-daemon/src/peer_tickets.rs:12-13,324`；`crates/pa-daemon/src/registry.rs:725` |
| F20 | 同上 | 「direct transport 尚未 pin TS process-start identity，存在 pid reuse 风险」 | **缺口本身仍然成立**：注释明写 "this supervisor never populated it, so the live-pid check is the process-identity guarantee here"。**但**相邻面已加固：CLI `shutdown` 现按 start-id 剪掉 pid 已复用的 tracked worker | `crates/pa-daemon/src/peer_tickets.rs:159-162,315`；`crates/pa-daemon/src/lease.rs:100,156`；`50dd6995b` |
| F21 | SOURCE_DEEP_DIVE §6、RUNTIME_BRIDGES §2.4 | cell 执行是同步阻塞的一段（"阻塞 cell？是"） | **【变更】** cell 可自动后台化、后台 cell 旁可跑新 cell、await 降级快照、`stop_cell`、SIGINT 归 kernel 自己管；child settle 要等 cell 完成 | `crates/pa-core/src/kernel/manager/mod.rs:82,435,470,537`；`tools/ipython.rs:570-583`；`b0c4359df`、`e44e9ae9d`、`31bd73967` |
| F22 | SOURCE_DEEP_DIVE §12 源码索引 | 未含 inbox / factory / a2a / decision / turn-boundary 相关文件 | **【变更】** 索引缺整个新面：`session_engine/{inbox,decision_api,turn_boundary}.rs`、`pa-daemon/{decision_engine,refine_children,persistent_shells,a2a/server}.rs`、`pa-factory/src/{spec,load}.rs` | `crates/pa-core/src/session_engine/mod.rs:16,28`；`crates/pa-daemon/src/a2a/server.rs`；`crates/pa-factory/src/spec.rs` |
| F23 | README:77、79 | 链接 `../pi-architecture/PI_STACK_ARCHITECTURE.md`、`../pi-architecture/README.md` | **断链**：`docs/pi-architecture/` 不存在。同级实际是 `../pi-agent/…`（有 `DESIGN_THINKING_SERIES.md`，该链接有效）与 `../sol-pi-architecture/README.md` | `ls docs/` → 只有 `pi-agent/`、`sol-pi-architecture/` |
| F24 | README.md:6 与 GUIDE §一 1.1、§7.3 对照表 | 「**IPython 主工具**」 | **半失效（命名）**：Rust 侧 provisioner/tool 内部仍叫 `IpythonKernelProvisioner` / `create_ipython_tool_definition`，但运行时是**非 IPython 的最小 CPython REPL**（repl.py 自述），模型可见工具名是 `python_repl`。表述建议把"IPython 心智 / `python_repl` 实名 / CPython runtime 实装"三件分开 | `prime-agent-runtime/src/rlm/repl.py:1`；`crates/pa-core/src/kernel/provisioner.rs:110,168`；`crates/pa-core/src/tools/ipython.rs:548` |
| F25 | SOURCE_DEEP_DIVE §10.4 | 权限边界只列 kernel / workspace / MCP / session directory / socket ticket | **【变更】** 需补：daemon socket dir 属主与跨 user peer 拒绝、私有数据文件 owner-only、session 启动阻断 project-controlled code、update URL 安全、`blockImages` 图片 admission 门 | `786477cdd`、`b906f9bfd`、`6abb29e69`、`a4689cfa3`、`ad320fef6`/`d485fb56f` |

**核查通过、未变的具体论断**（避免过度报忧）：`SessionManager` append 语义（`session/manager/append.rs:10,73`）、`persist_entry`/`flush_now`（`persist.rs:111,122`）、`build_session_context` 的 visited set（`session/manager/queries.rs:159,185`）、`thread_goal_state` 与 `goal_context` custom type（`goals.rs:6,7`）、`prime-agent.refinement` 审计 custom type（`session_engine/refine.rs:23`）、`GoalStatus` 六态（`pa-types/src/goal.rs:10-17`）、backpressure 五个常量 128/4096/4096/32K/64（`backpressure.rs:15,19,23,27,33`）、compaction 四常量 16384/20000/0.95/4096（`compaction.rs:12,13,17,22`，仅公式语义扩展）、replay `complete/partial/unavailable`（`pa-types/src/daemon/mod.rs:59`）、grant TTL 10s / registration 3s（`peer_tickets.rs:31,33`）、每 session 一个 worker（`pa-daemon/src/main.rs:19,41`）、sessions 目录 `<agent_dir>/sessions`（`pa-daemon/src/paths.rs:64`）、`pa-tui` 只依赖 `pa-types`（`crates/pa-tui/Cargo.toml:12`）。

## 4. 仍然成立的部分

1. **"Pi 双环栈"心智模型成立**，但落点换了：外环（turn 结束后还跑吗）= `run_agent_loop` + `get_follow_up_messages` + `get_continuation_messages`；内环（本轮 sample→tool→steer）= `run_loop` 的 stream / tool batch / steering drain。旧文档只要把 `runAgentLoop` 读作"概念名"、去掉 npm 包名就大体可用。证据：`crates/pa-agent/src/agent_loop/run.rs:32,168,200,227`。
2. **"Daemon 不跑 loop、不采样"成立**。supervisor 只做 registry / 路由 / admission / replay / update / roster；loop 在 worker 进程里。证据：`crates/pa-daemon/src/main.rs:19,41`、`supervisor.rs`、`worker.rs`、`crates/pa-types/src/daemon/plane.rs:18`（session-plane vs control-plane 划分仍清晰）。
3. **Daemon v7 + generation/sequence cursor + complete/partial/unavailable replay 成立**；direct transport（single-use grant、先推 grant 再回 ticket、10s TTL）成立，含已披露的两处 parity 缺口。
4. **JSONL entry 树 + `parent_id` 分支 + compaction 不删行 + windowed store 成立**；`SessionTree`/`path_to`/labels 仍在 `crates/pa-core/src/session/tree.rs`（文档索引有效）。
5. **host.request 作为 kernel→Rust host 的特权回调面成立**（名字对、方向对、"客户端看不见"对），只是传输载体不是 Jupyter Comm 而是 stdio JSONL 帧，且具体 type 清单要大改。
6. **Goal / Refine / Compaction 三分工成立**，`thread_goal_state` / `goal_context` / `CompactionEntry` 三层落点也成立；变的是 refine 的执行载体（child session）与 auto-refine 的 gate 顺序。
7. **"每 session 一个 worker、detach 后继续跑、attach 重放"** 成立；backpressure 与有界队列数字一字未改。
8. **`_archive/` 与 `diagrams/`（43 个文件、`diagrams/README.md` 索引完整）不需要动**：前者已被标注为历史归档，后者是概念图、不含源码锚点。

## 5. 建议

### 必须重写（论断已不成立，改锚点不够）

1. **README.md:114 版本阅读原则第 2 条**：改成「模型可见工具只有 `python_repl`（`PYTHON_TOOL_NAME`）；`bash`/`edit`/`goal`/`factory` 等是 kernel 内 Python skill 或函数，不是 agent tool」。这是唯一一处**基线后被上游变更打掉**的 README 核心论断。
2. **RUNTIME_BRIDGES §二 全节**：删 Jupyter Comm / `HOST_COMM_TARGET` / `read_file`–`write_file` 三件套，改写为 stdio JSONL(v3) + 真实 request.type 清单（`rlm.*`、`goal.*`、`rlm_heartbeat.*`、`compact.{status,run}`、`refine.{status,run}`、`model.info`、`agent_message.send`），并把 §四 源码速查整表换成 Rust 路径。
3. **GOALS_AND_REFINE §1.2 + 「2026 补充」的 auto-refine 图**：按 refine-child（fire-and-wake、stale-baseline 重读、child 死亡即失败、daemon 侧无 review 模型 gate）重画；存储行改 `harness_state.json` + `refinement_history.jsonl`，local → session artifact dir。
4. **ARCHITECTURE_REFERENCE §5 ER 图、§7 源码速查、§4 loop 流程图**：三处全是 TS/包名，按 §3 F10/F12 重写。
5. **SOURCE_DEEP_DIVE §1 映射表、§2 依赖图、§11 缺口矩阵与验证限制**：crate 族 9→11、删 parity 类验收项（TS-parity 已废止）、`test_agent_message_skill` 那条 P1 撤掉、§12 源码索引补 8 个新文件。

### 锚点更新（结论仍对，路径/数字要换）

| 旧锚点 | 新锚点 |
|---|---|
| `DAEMON_SCHEMA_REVISION 30` | `31` + `protocol-7-schema-31-8a8a7105aeeb`（`crates/pa-types/src/daemon/mod.rs:16-17`） |
| `refinements.jsonl` | `harness_state.json` / `refinement_history.jsonl`（`crates/pa-core/src/refinement/mod.rs:13-14,133`） |
| `rlm.run(...)` 用户 API | `rlm.spawn()` + `rlm.collect()`；wire 名 `rlm.run`（`crates/pa-core/src/session_engine/rlm_host.rs:656`） |
| 「私有帧 4-byte length」 | 8-byte 前缀（u32 header + u32 payload）（`crates/pa-types/src/daemon/framing.rs:2,8`）——RUNTIME_BRIDGES §1.2 在基线时就已经是错的 |
| `AgentSessionRuntime` / `JupyterKernel` | `ReplKernelManager` + `IpythonKernelProvisioner` |
| §1.6 capability 列表 | 补 `persistent_shells`、`session_content_search`、`background_cell_abort`（`crates/pa-daemon/src/protocol.rs:345,346,358`） |
| README Pi 文档链接 | `../pi-agent/…`、`../sol-pi-architecture/README.md`（`../pi-architecture/` 不存在） |
| 各文档补充章节头「（2026-10-15）」 | 改为 `d592d5e77`（2026-10-13） |

### 建议新增（基线后出现、旧文档零覆盖的四个子系统）

1. **Agent Inbox**（33 commits）：`inbox.jsonl` 持久 journal、notice 合并与 count-only 提醒、`rlm.inbox.read/count`。它改变了"机器通知怎么进 agent"这条主线——旧文档只有 steer/follow-up 两条 lane。
2. **Factory / machines**（55 commits + 新 crate）：`rlm.factory.run/status/stop/resume`、daemon run registry、Rust validator、harness `factory` kind、TUI machines 页。这是 RLM 之上的一层"可编程工作流"，属于五要素之外的新维度。
3. **异步 cell / persistent shells**：后台化 cell 与 persistent bash shell 推翻了"cell 同步阻塞、kernel 重启丢状态"两条旧前提，且直接影响 goal continuation 与 child settle 的门。
4. **A2A / ACP 客户端面**：`--mode` 现含 `a2a`；ACP 有 `_session/steering` 与 `session/list`/`session/load`。旧文档客户端只写 TUI/RPC/ACP。
5. 顺带在 SOURCE_DEEP_DIVE §10 权限边界补 C33 那一批加固（socket dir 属主、跨 user peer、project-controlled code 阻断、update URL、`blockImages`）。

### 可直接引用的官方源

`prime-agent/CHANGELOG.md`（v0.10.1 → v0.10.7，自 `8aac86924` 起）已按用户可读口径写全，做增量对照比翻 404 条 log 快；`vendor/crossterm/PRIME_AGENT_PATCH.md` 记录 vendored 补丁范围。

### 一致性提醒

README 说"仅 2 篇 + 归档"，而目录里现在活跃的是 8 篇（另含 `COVERAGE_AND_CHANGES.md`、`RUNTIME_BRIDGES.md`、`GOALS_AND_REFINE.md`、`EXTERNAL_ARTICLES_SYNTHESIS.md`、`SOURCE_DEEP_DIVE_2026.md`）+ 本文件。建议 README 的"文档结构"表一次说清「2 篇主文档 + 5 专题 + 1 变更对照 + 归档」。
