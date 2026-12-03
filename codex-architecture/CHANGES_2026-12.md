# Codex 架构文档变更对照（2026-08 快照 → 2026-12-03 HEAD）

- **文档基线 A（README「分析版本」）**：`56b82e676cc56ccd550362fc5055c76ba3445849`（2026-08-05，"Enforce Agent Plugin runtime boundaries (#37027)"，即 2026-08-05 之前最后一个 commit）
- **文档基线 B（COVERAGE_AND_CHANGES.md 的校准基线）**：`b7ba02f88095cd3c039709157618c03909d47a26`（2026-10-14）
- **现行 HEAD**：`c3bef1e9ccd418f58ffd60064f67b0c378784818`（2026-12-03，"Support `--oss` with the shared background server (#65406)"）
- **commit 增量**：A→HEAD 共 **5,661** 个 commit（其中触及 `codex-rs/` 的 **5,477** 个）；B→HEAD 共 **2,350** 个（`codex-rs/` 2,280 个）
- **检查日期**：2026-12-03；源码仓库只读核查，未 checkout、未编译
- **证据根路径**：除注明外均为 `/Users/gqli/work/deepagents/codex/codex-rs/`

> 本文只登记「可复核」的结构性变化：crate 增删用 `git ls-tree` 对比，符号/文件失效用现行源码 grep 定位，行为归类尽量挂 PR 号。**推断性的动机描述标（未验证）**。

---

## 1. 版本与基线说明

1. 本目录文档分两层：PART1/2/3、ENTITY、RUNTIME_PROMPTS 等基于 **2026-08 快照**（基线 A）；2026-10-15 的 SOURCE_DEEP_DIVE_2026 / COVERAGE_AND_CHANGES 以 **b7ba02f8**（基线 B）重新校准过一轮。距 B 也只有约 7 周，但 B→HEAD 仍有 2,350 个 commit，**校准层本身也在过时**（例如 §3.11 的 `try_admit`、§3.15 的 `mcp_attribution.rs` 已失效）。
2. `CHANGELOG.md` 在本仓库只是一个指向 GitHub releases 的占位文件（5 行），**不能用它提炼变更**；本文的变更以 git log + 源码对比为准。
3. 规模感受：基线 A→HEAD 的 `codex-rs/` diff 为 **9,033 files changed, +1,600,306 / −279,585**；顶层 crate 目录 112 → 144（净 +32），另有 `codex-rs/ext/` 子 crate 12 → 17。（**口径更正**：112/144 是 `git ls-tree` 条目数，非 crate 数；按顶层 crate 算是 **93 → 125**，见「复核更正」第 1 条）（**只对一半**：A=12、**B 已 16**，B→HEAD 仅 +1；见「复核更正」第 4 条）

---

## 2. 重大变更清单

### 2.1 crate 增删（影响所有「仓库分层目录」类章节）

| 变更 | 证据 | 影响的旧文档 |
|---|---|---|
| **删除 `mcp-server` crate**（`codex mcp-server` 命令 deprecated 后移除） | commit `531f3836a1`（2026-09-05，#42993）；HEAD 无 `codex-rs/mcp-server/` | PART1 §1.2.5 目录树、PART1:92/164、PART2:1824 |
| **删除 `cloud-tasks` / `cloud-tasks-client` / `cloud-tasks-mock-client`**；`codex cloud`、`codex apply` 命令移除 | commit `21e643d32e`（2026-12-02，#65173） | 文档几乎未覆盖 cloud-tasks（属遗漏，非失效） |
| **删除 `core-skills` crate**（技能能力并入 `skills`/`config`） | commit `45f8cafa4e`（2026-08-07，#37505） | PART2 Skills 章（如引用需改路径） |
| **删除 `shell-escalation`**（打补丁 zsh 后端）/ **`stdio-to-uds`**（socket relay 并入 CLI） | `cd85a26cae`（2026-10-08，#52160）；`bb6b4b63b9`（2026-11-18，#62163） | 未见直接引用 |
| **新增 `history` crate**：持久化历史类型（`RolloutItem` 等）从 `protocol` 抽出 | `63002bdb26`（2026-08-10，#37871）；`history/src/lib.rs:435` | JSONL_TREE_GUIDE 已写 `history/src/lib.rs`（对）；PART1 目录树把 `history/` 画在「协议层」需改注 |
| **新增 `user-input` crate**：用户输入准备/附件解析独立 | `5b3d2c7fce`（2026-11-17，#61949）；`core/src/session/submission.rs:10` `use codex_user_input::ResolvedUserInput;`（`:9` 是 `codex_protocol::turn_input::TurnInputSubmission`） | ENTITY、PART1 输入链路 |
| **新增 message-board 家族**：`message-board`（10-21 #55970）、`agent-message-board-host`（11-04 #59473）、`message-board-mcp`（10-30 #58341）、`ext/agent-message-board`（09-21 #46959） | 各 crate `Cargo.toml` 首次添加 commit | MULTI_AGENT_ARCHITECTURE、PART1 §8（全未覆盖，**空白**） |
| **新增 `agent-roles`**（agent 角色文件加载） | `fb9311db5c`（2026-08-24，#40487） | PART1 §8 / RUNTIME_PROMPTS 多 Agent 部分 |
| **Guardian 家族扩张**：新顶层 crate `guardian-context`（08-28 #41392）；`ext/guardian-reviewer`（09-09 #44227）、`ext/guardian-v2`（08-13 #38336）、`ext/guardian-v3`（10-23 #56460） | `codex-rs/Cargo.toml:257`（`codex-guardian-reviewer = { path = "ext/guardian-reviewer" }`） | SECURITY §8、PART2 Guardian 章（覆盖面严重不足，见 §2.4） |
| **Windows 沙箱双新增**：`windows-sandbox-service`（09-02 #42341）、`mxc-sandbox`（09-04 #42841，Microsoft MXC V1 ProcessContainer 适配） | 各 README/Cargo.toml | SECURITY §表「Windows \| 受限用户 + WFP」、PART2:1298/1362 |
| **新增 `cloud-client`**：原生 ThreadService gRPC（Resume/Attach）客户端 | `b707714ae4`（2026-10-01，#50113）；`cloud-client/README.md` | 全部文档（未覆盖 Cloud 后端，空白） |
| **其余新增 crate**：`attachment-store`（09-03 #42634）/ `ext/queue`（08-06 #37204 durable user-message queue）/ `ext/history-notes`（08-21 #39827）/ `worktree`（08-25 #40624）/ `plugin-host`（V8 插件进程，10-26 #57290）/ `core-plugin-common`（09-23 #47683）/ `plugin-archive-verification`（11-23 #63484）/ `workload-identity`（08-08 #37610）/ `app-server-remote-client`（11-19 #62537）/ `exec-server-cli`（独立 `codex-exec-server`，10-27 #57589）/ `voice-host`（08-31 #41897）/ `realtime-webrtc`（重新引入，08-31）/ `execpolicy-rules`（11-19 #62615）/ `network-policy-types`（11-25 #63986）/ `tcp-tunnel`（09-16 #45900）/ `diagnostics`（08-07 #37434）/ `statsig`（11-23 #63438）/ `mermaid`（09-16 #45817）/ `config-schema`（08-31 #41915）/ `build-info`（08-11 #37929）/ `websocket-auth`（09-23 #47447）/ `user-verification`（09-07 #43547）/ `http-headers-helper` / `otel-trace-websocket` / `runtime-agent-instance` / `direct-tool-timing`（10-21 #56008）/ `turn-milestones`（12-01 #64920）/ `thread-context-ids`（11-19 #62633）/ `tool-call-id`（11-21 #62888）/ `environment-id`（12-01 #65140）；`ext/multi-env-copy-file`（10-16 #54674） | `git ls-tree` A vs HEAD 对比 + 各 Cargo.toml 添加 commit | PART1 §1.2.5「仓库分层目录」整段过时 |

### 2.2 协议与上下文模型（SQ/EQ、Op、turn input、RolloutItem）

| 变更 | 证据 | 影响的旧文档 |
|---|---|---|
| **`Op::UserInput` 被移除**（A→HEAD 期间删除；#38275 先把用户输入统一成 `Op::TurnInput`，随后 #61962 把 TurnInput 也移出协议 Op） | A 基线 `protocol/src/protocol.rs` 含 `UserInput{...}`；HEAD Op 无 `UserInput`/`TurnInput`；统一 commit `cbb7e82a8b`（2026-08-12，#38275）、移出 commit `d8d840d32a`（2026-11-17，#61962） | README 10 秒心智模型、ENTITY §3/§6/§9.1、CORE_RUNTIME_WALKTHROUGH |
| **turn 输入改走 core 内部 `SubmissionOp::TurnInput`**（协议 Op 之外的一等队列消息，携带 `TurnInputRequest<ResolvedUserInput>` + oneshot reply，附件在入队前解析） | `core/src/session/submission.rs:13-30`（`SubmissionOp{Protocol\|StopWorker\|TurnInput}`）；分发在 `core/src/session/handlers.rs:832`；类型在 `protocol/src/turn_input.rs:30/115/258`（`TurnInput`/`TurnInputRequest`/`TurnInputMode`） | ENTITY §6 时序图「Submission Op::TurnInput」 |
| **`Submission` 结构体从 protocol 移到 core**，并新增字段 `turn_extension_init` / `residency_guard` / `message_delivery`，`op` 类型从 `Op` 变为 `SubmissionOp` | 现 `core/src/session/submission.rs:62-75`（含 `:72 residency_guard`、`:74 message_delivery`）；移动 commit `acc20df49f`（2026-09-22，#47240）；HEAD `protocol/src/protocol.rs` 已无 `pub struct Submission` | ENTITY §3.1 代码块（整段引用失效） |
| **`SessionIo.tx_sub` 变为 `Sender<Box<Submission>>`**（boxed 降低有界通道常驻内存） | `core/src/session/mod.rs:483` | COVERAGE §3「通道/事件/持久化」行、PART1 |
| **Op 集合 26 → 36 个变体**：新增 `InterruptAgent`、`InterruptIfNoPendingInput`、`RecoverTurn`、`SuspendTurnAndShutdown`、`ReplaceDynamicTools`、`TurnSettings`、`CancelPatchApproval`、`DynamicToolResult`、`RealtimeConversationAttach/AttachStream/Detach/End`；删除 `UserInput`、`ThreadRollback` | `protocol/src/protocol.rs:702`（HEAD）与 A 基线对比；`ThreadRollback` 删除 commit `3052bbcf8c`（2026-09-11，#44915） | ENTITY §9.1 分发表、PART3 第 2 章 |
| **`Op::ThreadRollback` / `thread/rollback` RPC 删除**；硬撤销改为 **`thread/revert`**（A 基线上 `thread/revert` 尚不存在）；`EventMsg::ThreadRolledBack` 仅作为历史 marker 保留 | `thread-store/src/local/revert_thread.rs:19`；`app-server-protocol/src/protocol/common.rs:818`；marker 仍被重建逻辑消费：`core/src/session/rollout_reconstruction.rs:373` | PART3 第 2 章「Fork、Truncate 与 ThreadRollback」（结论仍部分成立，入口变了） |
| **`RolloutItem` 从 `protocol` 移到 `history` crate 并扩变体**：新增 `DynamicToolsUpdated`（10-27 `f088e0c4ff` #57553）、`TokenUsageRecord`、`SecurityRiskScore`、`RetainedContext`、`RealtimeItem`、`InterAgentCommunicationMetadata`；`ResponseItem` 载荷改为 `ResponseItemEnvelope`；`SessionMeta`/`Compacted` 改 boxed | `history/src/lib.rs:435-460`（现变体清单）、`:438`（DynamicToolsUpdated） | PART1 §1.2.4、JSONL_TREE_GUIDE §4（缺变体）、PART3 §0.3 |
| **app-server v2 新增大批 RPC**（A 基线均无）：`thread/queue/{add,list,update,delete,reorder,start}`、`thread/sample(+cancel)`、`thread/attachment/{add,list,ownerList,remove}`、`thread/revert`、`thread/prediction/request` | A 基线 `app-server-protocol/src/protocol/common.rs` grep 计 0；HEAD 同文件含全部条目 | PART1 Op/RPC 映射、PART3 |
| **动态工具可中途替换**（`Op::ReplaceDynamicTools` + `RolloutItem::DynamicToolsUpdated`） | `f088e0c4ff`（2026-10-27，#57553）；handlers.rs:1036 | PART1/PART2 工具注册不可变假设 |
| **turn 挂起/树状停止**：`Op::SuspendTurnAndShutdown`、`turn_suspension.rs`、`local_agent_runtime` 等待子 Agent 收尾（session shutdown 语义变化） | `core/src/session/turn_suspension.rs`；`handlers.rs:741-763` | ENTITY §9.1「Shutdown → exit loop」的简化描述 |

### 2.3 工具 / MCP / Skills / Plugins / Code Mode

| 变更 | 证据 | 影响的旧文档 |
|---|---|---|
| **Code Mode 独立宿主化**：`core/src/tools/code_mode/` + 顶层 `code_mode_host.rs`（A 基线无此顶层文件）；`ALL_TOOLS` 暴露 TypeScript 签名；mixed Code Mode 描述 exec-only 工具 | `ls core/src/tools/code_mode/`；`a54018ff36`（#64939）、`6b36f44a93`（#65223） | PART2 Code Mode 章 |
| **新工具面**：`tool_search`、`get_context_remaining`、`new_context_window`、`request_plugin_install`、`send_message_to_user_async`、`wait_for_environment`、`sleep`、`current_time`、`view_image`、`unified_exec` 等 handler | `core/src/tools/handlers/` 清单 | PART2 工具清单 |
| **MCP 会话级审批**（conversation-scoped approvals）、MCP refresh 与 capability discovery 重叠、共享 MCP REPL server | `40c425a380`（#63348）、`04ea445ecd`（#65343）、`3f65e9f131`（#63821） | PART2 MCP 章 |
| **Plugins 进程隔离**：`plugin-host` 专用 V8 插件进程（bounded IPC、MAX_INSTANCES=32）、`plugin-archive-verification`、Agent Plugin 显式 hooks | `plugin-host/src/lib.rs`；`16effdfc8c`（10-26 #57290）；`f85a6e05eb`（#65316） | PART2 Plugins/Hooks 章 |
| **`core-skills` 移除，skill 装载/规则解析移入 `skills` / `codex-config`**；云端 skill/plugin 目录缓存与预热成为 turn 前步骤 | `45f8cafa4e`（08-07 #37505）、`beac16cccd`（#37503）、`b3278e96cb`（#37466）；`core/src/session/cloud_plugins.rs`、`session/mcp_prewarm.rs` | PART2 Skills 章 |
| **exec 策略拆 crate**：`execpolicy-rules`（内存规则独立） | `5bdb5e8b3c`（11-19 #62615） | PART2/PART1 权限 fragments |

### 2.4 Sandbox / 安全 / Guardian（变化最大的带状区）

| 变更 | 证据 | 影响的旧文档 |
|---|---|---|
| **Guardian 从 ~10 个文件膨胀为三层子系统**：`core/src/guardian/`（A 基线 10 项 → B 21 项 → HEAD 31 项），外加上面 4 个 Guardian crate；区间内 **548 个 commit 提到 Guardian** | `git ls-tree` 对比；`git log 56b82e67..HEAD --oneline -- codex-rs/` 中 grep -ci guardian = 548 | SECURITY §8、PART2 Guardian、SECURITY §4「控制面四层」 |
| **Guardian V2 异步评分 / 证据通道 / checkpoint**：guardian-v2/v3 ext crate、`guardian_checkpoint.rs`、`score_authorization.rs`、`attached_review.rs`、累计摘要通道、token 记账到请求 turn | `core/src/session/guardian_checkpoint.rs`；`core/src/guardian/score_authorization.rs`；commits `d57d72b3b7`/`587c151188`/`76d282ae2e`/`a5d572b651` | SECURITY §8「另起 basic 会话读 transcript」的单轮描述 |
| **新策略 prompt：`node_repl_policy.md`（Computer/Browser Use）**、classifier instructions、policy_template 从 `core/src/guardian/` 迁到 `prompts/templates/guardian/` | `prompts/templates/guardian/{classifier_instructions,policy,policy_template,node_repl_policy}.md`；A 基线 `core/src/guardian/policy*.md` 存在而 prompts 模板目录无 guardian/ | SECURITY §10 供应链、RUNTIME_PROMPTS §5 |
| **`RolloutItem::SecurityRiskScore`**：风险分数进入持久化 | `history/src/lib.rs`（变体清单） | PART3 RolloutItem 映射 |
| **默认自动审批评审扩大**：符合条件的 OpenAI 会话默认 automatic approval review | `258cae0778`（#65236） | SECURITY §7 审批策略默认值 |
| **Seatbelt legacy 网络策略 wrapper 移除**；网络策略类型抽 crate（`network-policy-types`）、`tcp-tunnel` | `c0100ad4ec`（11-05 #59632）；`c6bbf8a413`（#63986） | PART2 Sandbox、SECURITY 网络面 |
| **Windows：新增 MXC ProcessContainer 后端 + Windows sandbox service（注册/生命周期/机器策略）**；`windows-sandbox-rs` 成为「多后端之一」 | `mxc-sandbox/README.md`、`windows-sandbox-service/src/{service,machine_policy,provisioning}.rs` | SECURITY:353「Windows \| 受限用户 + WFP」、PART2:1298/1362 |
| **workload identity 认证**（SPIFFE/断言换 token）、managed gateway OAuth、`websocket-auth` | `workload-identity/README.md`、`283fca1c98`（#65188）、`c44deff7b1`（#47447） | SECURITY 认证链（未覆盖） |

### 2.5 持久化 / Rollout / ThreadStore / state DB

| 变更 | 证据 | 影响的旧文档 |
|---|---|---|
| **`rollout/` 新增**：`writer_lock.rs`、`seekable_reader.rs`、`maintenance.rs`、`rollout_file_name.rs`、`search/`；`RolloutCmd` 现有 `AddItems/Persist/Flush/Shutdown/Discard/ReadUnpersistedSessionMeta` | `ls rollout/src/`；`rollout/src/recorder.rs:127-145` | PART3 Rollout 章、README mermaid（细节） |
| **writer 队列容量 256、SQ=512、transport=128 不变**（校准层数字仍成立） | `recorder.rs:1024`、`core/src/session/mod.rs:620`、`app-server-transport/src/transport/mod.rs:24` | —（仍然成立） |
| **thread-store 新增**：`revert_thread.rs`、`original_history.rs`、`rollout_migration.rs`、`thread_attachments.rs`、`pending_thread_metadata.rs`、`history_revision.rs`、`search_progress.rs`、`thread_history_materialization_pipeline.rs`（A 基线均无） | `git ls-tree A:codex-rs/thread-store/src/local` vs HEAD | PART3 ThreadStore/回滚章 |
| **SQLite 迁移 46 → 64 个**，并新增 `state/queue_migrations/`（durable user-message queue）；`apply_rollout_item` 现位于 `state` crate | `state/migrations/*.sql` 计数；`state/src/extract.rs:28` | PART3「state.sqlite 投影」 |
| **附件体系**：`attachment-store` crate + `thread/attachment/*` RPC + `thread-store/src/thread_attachments.rs` | 见 §2.1/§2.2 | 全部文档（空白） |

### 2.6 多 Agent / message-board

| 变更 | 证据 | 影响的旧文档 |
|---|---|---|
| **邮箱化通信升级**：`InterAgentCommunication` Op 仍在，但投递由 `MessageDelivery` 拥有、失败即丢弃；V1 工具强制 session ownership；本地子 Agent 支持 parent-aware thread id | `core/src/session/submission.rs:74`（`message_delivery`；`:70` 是 `root_turn_id`）、`handlers.rs:748-756`（`join!` 内的 mail drain；`:763` 已是 model-catalog 臂）；`01192c6e19`（#65287）、`39b9b74ef2`（#65359） | MULTI_AGENT_ARCHITECTURE、PART1 §8.3 |
| **message-board（看板）作为独立扩展面**（local/in-memory/remote 后端 + MCP 适配 + guardian-v3 board helpers） | `message-board/src/lib.rs`、`message-board-mcp/src/lib.rs` | 多 Agent 全部文档（空白） |
| **agent 身份元数据进 SessionMeta**（`agent_nickname` / `agent_role` / `agent_path` 字段现于 meta 顶层） | `protocol/src/protocol.rs:3633-3639` | PART1 §1.2、FULL_LIFECYCLE_SEQUENCE |

### 2.7 Cloud / 远程 / TUI（用户可感知）

| 变更 | 证据 | 影响的旧文档 |
|---|---|---|
| **`codex cloud`、`codex apply` 命令删除**；Cloud 改走 `--cloud` 交互式会话 + cloud-client gRPC | `21e643d32e`（12-02 #65173）、`854e723882`（#65063）、`cloud-client/` | PART1 目录树（若提及 cloud CLI） |
| **TUI Agents overview（本地+云任务统一发现）、Cloud 环境选择器、云线程图标/恢复** | `0ee8daa550`（#64930）、`9a5a78925d`（#61974）、`630c0d75ab`（#61742）、`44848822b1`（#63211） | 全部文档（空白） |
| **共享后台 server 成为主线**：`--oss`/`--search` 走 shared background server；daemon 自动启动 flag 退役；`/rc` 管理 remote control | `c3bef1e9cc`（HEAD）、`75c48af16f`（#65103）、`a5c4092437`（#58940）、`5f775c7f4f`（#62121） | PART1/PART3 daemon 相关描述 |
| **远程 app-server**：`app-server-remote-client`（WebSocket、压缩、auth token）、连接绑定 reply handle | `app-server-remote-client/src/lib.rs`；`8c0f701167`（#53049） | PART1 app-server 章 |
| **`--config` 弃用**（限 legacy keys）、`/diff` 显示 staged、TUI 大量交互变化 | `7aa5d4ea3a`（#65357）、`aa433cb350`（#65211） | RUNTIME_PROMPTS / 配置类描述 |

### 2.8 其他

- `prompts/templates/` 新增 `persistent_mode.md`、`permissions/approval_policy/*`、`permissions/sandbox_mode/*`、`guardian/*`（A 基线只有 compact/goals/permissions/realtime/review）→ RUNTIME_PROMPTS 的文件锚点需补。
- `core/src/realtime_prompt.rs`、`config_lock.rs`、`user_message_admission.rs`、`session_startup_prewarm.rs`、`installation_id.rs` 等 A 基线文件已删除/拆分（HEAD 无；realtime 历史移入 `core/src/realtime_history*`）。
- `turn.rs` 预压缩 TODO 仍在，但措辞已被重写：`core/src/session/turn.rs:271`（TODO(ccunningham)）。

---

## 3. 文档失效点清单

> 判定口径：以 **现行源码（HEAD）** 为准；「A/B」标注该说法在哪个文档基线下曾成立。

| # | 旧文档位置 | 旧说法 | 现行事实 | 源码证据（HEAD） |
|---|---|---|---|---|
| 1 | ENTITY_AND_SEQUENCES §3.1（代码块引用 `protocol/src/protocol.rs` 的 `pub struct Submission`） | Submission 定义在 protocol，字段 `id/op: Op/trace/parent_turn_id/root_turn_id` | 已移到 core，且 `op: SubmissionOp`，新增 `turn_extension_init`/`residency_guard`/`message_delivery` | `core/src/session/submission.rs:62-75`；HEAD protocol 中已无该结构 |
| 2 | ENTITY §9.1 分发表（`Op::TurnInput → turn_input::handle`）；§6 时序 | 用户输入作为协议 `Op::TurnInput`/`Op::UserInput` 进入 SQ | turn 输入走 core 内部 `SubmissionOp::TurnInput`（非协议 Op）；`Op::UserInput` 于 11-17 删除 | `session/submission.rs:13-30`；`handlers.rs:831`；删除 commit `d8d840d32a`（#61962） |（锚点更正：两级分发在 `:831`、`turn_input::admit` 在 `:842`、`match op` 在 `:860`、兜底 `_ => false` 在 `:1142`）
| 3 | README 10 秒心智模型「客户端提交 `Submission { id, op: Op }`」 | 同上 | SQ 载荷是 `Box<Submission>`+`SubmissionOp`；纯协议 Op 只是其中一支 | `core/src/session/mod.rs:483`；`submission.rs:64` |
| 4 | COVERAGE §3 证据索引（`turn_admission.rs` 行：`try_admit`） | `TurnAdmission::try_admit` | 已改名/收敛为 `admit()`（B 基线下尚存 `try_admit`） | `app-server/src/turn_admission.rs:77`（`pub(crate) fn admit`；HEAD 全文无 `try_admit`） |
| 5 | COVERAGE §3（`core/src/tools/executed_tool_calls/mcp_attribution.rs`「source identity/revision/checkpoint」）与 SOURCE_DEEP_DIVE:488 | MCP attribution 文件存在 | 该文件已删除（#62589），仅存 `request_metadata.rs`/`seen_ids.rs` | 删除 commit `30c69e60a3`（2026-11-19）；HEAD 目录仅两对文件 |
| 6 | ARCHITECTURE_PART1:3945（「远程 v1 `compact_remote.rs`」）、RUNTIME_PROMPTS:147（模式 C Remote V1）、:565/:599 | 存在远程 V1 压缩实现 | `compact_remote.rs`（V1 legacy）已删除；现只有 V2 家族 | 删除 commit `1ac689cc7d`（2026-09-09，#44273）；HEAD `core/src/compact_remote*.rs` 仅 v2/history |
| 7 | ARCHITECTURE_PART1 §1.2.5 目录树（`mcp-server/` 子 crate）、PART1:92/164、PART2:1824 | `mcp-server` crate 存在，「对外暴露 Codex 为 MCP Server」 | crate 与命令已删除（#42993） | `git ls-tree HEAD codex-rs/` 无 mcp-server；删除 commit `531f3836a1` |
| 8 | PART1:905 cli 子命令列举（tui/exec/app-server/mcp-server） | — | HEAD cli 子命令为 Agents/TcpTunnel/Exec/Review/Login/GitCredential/Logout/Mcp/Plugin…；`cloud`/`apply` 已删（#65173） | `cli/src/main.rs` Cmd 枚举 |
| 9 | PART3:1255、:1565（`app-server/src/realtime_history.rs`） | 该路径 | 现路径为 `app-server/src/request_processors/realtime_history.rs`（B 基线下该扁平路径也不存在） | HEAD 文件存在性检查 |
| 10 | JSONL_TREE_GUIDE §4 RolloutItem 速查（9 行） | 变体清单完整 | 缺 `DynamicToolsUpdated`、`SecurityRiskScore`、`RetainedContext`、`InterAgentCommunicationMetadata`；`Compacted`/`SessionMeta` 已 boxed | `history/src/lib.rs:435-460` |
| 11 | PART3 第 2 章「Fork、Truncate 与 ThreadRollback」 | `Op::ThreadRollback` 是逻辑撤销入口 | `thread/rollback` RPC/Op 已删；现入口 `thread/revert`（新 rollout 文件）；`ThreadRolledBack` 只剩历史 marker | `3052bbcf8c`（#44915）；`thread-store/src/local/revert_thread.rs:19`；`app-server-protocol/.../common.rs:818` |
| 12 | SECURITY:353「Windows \| 受限用户 + WFP」、PART2:1298/1362 | Windows 只有一套沙箱 | 新增 MXC V1 ProcessContainer 后端与 windows sandbox service；`windows-sandbox-rs` 只是其一 | `mxc-sandbox/README.md`；`windows-sandbox-service/src/` |
| 13 | SECURITY §8.1「Guardian 审查会话故意不加载 MCP/Skills/Plugins」（表格：MCP 工具 ❌） | 审查会话无 MCP | **已验证成立**（原判「存疑」是本文误报）：清空在 **ext 层** `ext/guardian-v2/src/sync_reviewer/reviewer_config.rs:36-38`，core 只按 `#[path]` 编入它（`core/src/guardian/test_host.rs:20`），所以只 grep `core/` 必然搜不到；本文当时引的 `review_session.rs:215` clone 的是**复用键**而非 spawn 配置。另有 allowlist plain-name（`ext/extension-api/src/tool_policy.rs:35-41`）等 4 层独立封锁。详见「复核更正」第 2 条 | `core/src/guardian/review_session.rs:171,215` |
| 14 | SECURITY §8「Guardian = 另起 basic 会话读 transcript，单轮 JSON 决策」 | 单轮评审模型 | V2 异步评分、证据通道、checkpoint/恢复、评分授权、circuit breaker、token 记账已成型 | `core/src/guardian/{review_session,score_authorization}.rs`、`core/src/session/guardian_checkpoint.rs`、`ext/guardian-v2,v3` |
| 15 | ENTITY:677「文件: `core/src/input_queue.rs`」 | 路径 | 实际一直是 `core/src/session/input_queue.rs`（A/B 快照下该扁平路径也不存在）；历史笔误，现在依旧无效 | `core/src/session/input_queue.rs` |
| 16 | README 底部 mermaid（`send_add_items`、`RolloutCmd::AddItems`、writer→StateDB `apply_rollout_item`） | 符号名 | `send_add_items` 在 A/B/HEAD 三快照都不存在（应为 `record_canonical_items`/内部 `add_items`）；`apply_rollout_item` 在 `state` crate | `rollout/src/recorder.rs:1071,1762`；`state/src/extract.rs:28` |
| 17 | PART1:1142 / ENTITY:118（core 顶层 `installation_id`） | `core/src/installation_id.rs` | 该顶层文件已删，`resolve_installation_id` 改由 `runtime-agent-instance` crate 提供并从 core 根 re-export；Session 内字段仍在 | `core/src/lib.rs:304`（`pub use codex_runtime_agent_instance::resolve_installation_id;`）；`core/src/session/session.rs:84`；HEAD 无 `core/src/installation_id.rs` |
| 18 | COVERAGE §2.2「`run_turn` 预压缩 TODO」 | TODO 存在 | 仍在但已重写措辞（估算 pending items 提前触发）；`run_turn` 签名也已扩（`mcp_startup_requirements`、`prewarmed_client_session`） | `turn.rs:229-245`（签名）、`:271`（TODO） |
| 19 | COVERAGE §3「submission loop：shutdown/select/mailbox/Op 分发」 | 描述 | 大框架仍在，但新增 model-catalog update、pending-work wake、local-agent-runtime 等子 Agent 收尾分支；「mail」实为 `input_queue.mailbox_updates()` | `handlers.rs:715-800` |

**失效/需改：19 条**（#1–19）。另有 5 条「仍成立防误伤」核验通过（不列入失效）：

| 核验项 | HEAD 证据 |
|---|---|
| SQ=512 / transport=128 / rollout writer=256 / EQ unbounded | `session/mod.rs:620,793`；`app-server-transport/src/transport/mod.rs:24`；`recorder.rs:1024` |
| `submission_loop`、`run_turn`、`ToolOrchestrator::run`、`RegularTask`、`spawn_task` | `handlers.rs:715`；`turn.rs:229`；`orchestrator.rs:44,114`；`tasks/regular.rs:36`；`tasks/mod.rs:301` |
| `CollaborationModeInstructions`（`context/world_state/collaboration_mode.rs`） | 文件与符号均在（`:71`） |
| `update_plan` 工具 | `tools/handlers/plan_spec.rs:43` |
| COVERAGE §4 回归测试入口 7 个文件 | 全部存在（turn_admission_tests 等） |

---

## 4. 文档仍然成立的部分（简要）

- **SQ/EQ 骨架**：`submission_loop`（`handlers.rs:715`）、bounded SQ=512、unbounded EQ、`Event { id, msg }` 关联（`protocol.rs:1537`）、`Op::Shutdown` 终止（`handlers.rs:1133`）。
- **四层循环**：`run_turn`、`RegularTask`、`spawn_task`、`ActiveTurn/RunningTask`（`state/turn.rs:39/106`）、`needs_follow_up` 语义、mailbox delivery phase。
- **工具主链**：`router.rs / registry.rs / parallel.rs / orchestrator.rs`、`ToolCallRuntime`、executed_tool_calls（seen-ids 仍在）。
- **Rollout/持久化骨架**：append-only jsonl、`RolloutRecorder` writer task（256 队列、Flush oneshot ack）、`LiveThread::append_items`（`live_thread.rs:275`）、`LocalThreadStore`（`local/mod.rs:157`）、flush-before-projection（`live_writer.rs` `write_and_project`/`durable_write` 仍在）。
- **压缩主链**：本地 `compact.rs` + 远程 V2（`compact_remote_v2*.rs`）+ token budget + 后台压缩 `async_compaction.rs`（`take_ready:156`/`wait_for_pending:177`/`CompactionAttempt:26`）。
- **多 Agent 概念层**：`CollaborationMode`、`update_plan`、`InterAgentCommunication`、`SubAgent(ThreadSpawn)` 事件族（`CollabAgentSpawn*` 仍在 `protocol.rs:1767`）、`AgentControl`。
- **安全大框架**：沙箱/approval 分层、Hook 生命周期点位（`core/src/hook_runtime*` 仍在）。
- **COVERAGE §4 回归测试入口全部仍在。**

---

## 5. 建议

**必须重写（结构性失效）**
1. ENTITY_AND_SEQUENCES §3.1（Submission/Op）、§9.1（分发表）、§6 时序 —— 按 `SubmissionOp` + turn-input 统一链路重画（失效点 #1/#2/#3）。
2. PART1 §1.2.5 目录树 —— 按 144 crate 重画：删 mcp-server/cloud-tasks 家族，补 message-board、Guardian 家族、cloud-client、plugin-host、worktree、attachment-store、user-input、history。
3. JSONL_TREE_GUIDE §4 + PART3 §0.3 —— 补 `DynamicToolsUpdated`/`SecurityRiskScore`/`RetainedContext`/`InterAgentCommunicationMetadata`；PART3 第 2 章 ThreadRollback 改为 thread/revert 章（#10/#11）。
4. SECURITY §8 Guardian —— 重写为「同步评审 + V2 异步评分 + checkpoint」双形态；§8.1 最小工具面表格先做源码专项核查（#13 未验证）再定稿。
5. PART2 Sandbox Windows 小节 —— 三后端并存（windows-sandbox-rs / mxc-sandbox / windows-sandbox-service）（#12）。

**需要较大补充（原文空白，非失效）**
- 新增专题覆盖：Cloud / agents overview / cloud-client gRPC、message-board、attachment-store、`ext/queue`（durable user-message queue + `thread/queue/*`）、plugin-host V8 进程、workload-identity 认证、worktree、`thread/sample`、共享 background server / daemon。

**小修（改路径/改名即可）**
- COVERAGE §3 两行：`try_admit → admit`；mcp_attribution 行改指 `request_metadata.rs`/`seen_ids.rs`（#4/#5）。
- RUNTIME_PROMPTS:147 与 PART1:3945：删 Remote V1 行（#6）。
- PART3 realtime 锚点：`app-server/src/request_processors/realtime_history.rs`（#9）。
- README mermaid：`send_add_items → record_canonical_items`（#16）。
- ENTITY:677 路径改 `core/src/session/input_queue.rs`（#15）。
- PART1:905 cli 子命令注释（#8）。

**维护策略**
- 建议把「快照 commit」写死在每份文档头部（COVERAGE 已如此，PART1–3/ENTITY 没有），否则无法做本文这样的机械对比。
- Guardian、message-board、Cloud 三块更新频率最高（Guardian 548 commits / 4 个月），可考虑独立成篇并只对照 HEAD 维护。

---

## 复核更正（2026-12-03 · 整节重写落地时的实测）

> 本节纠正的是**本文档自己的**结论。重写过程中撞出 6 条，其中第 2 条推翻了我在 §3 表 #13 写的「存疑（未验证）」——**那条是我误报**。

### 1. 「144」不是 crate 数，是 `git ls-tree` 条目数

`§1` 第 3 行与 `§2.4` 都写「顶层 crate 目录 112 → 144」。实测三个 ref 用同一条命令（`git ls-tree --name-only <sha>:codex-rs | wc -l`）：

| ref | ls-tree 条目 | 其中目录 | **顶层 crate**（有 `Cargo.toml`） | `ext/` 子目录 | `[workspace] members` |
|---|---|---|---|---|---|
| A `56b82e67` | 112 | 101 | **93** | 12 | 129 |
| B `b7ba02f8` | 130 | 119 | **111** | 16 | 155 |
| HEAD `c3bef1e9cc` | 144 | 133 | **125** | 17 | 175 |

`ls-tree` 把 `Cargo.toml`、`README.md`、`.cargo/` 等非 crate 条目一起数了。**按 crate 口径是 93 → 125**；全仓 `Cargo.toml` 181（含 workspace 根清单本身，包内 180），members 175（5 个非 member：`app-server/tests/common`、`chatgpt`、`core/tests/common`、`message-history`、`windows-sandbox-rs`）。

### 2. §3 表 **#13 是我误报**——「Guardian 最小工具面」**成立**

我在 #13 写「未见清空步骤；`from_spawn_config` 直接 `mcp_servers.clone()`」。重写时专项重读，**我错了**，且错的机制值得记下来：

- 清空动作在 **ext 层**：`ext/guardian-v2/src/sync_reviewer/reviewer_config.rs:36-38` `config.mcp_servers.set(HashMap::new())`（失败即 `anyhow!` 硬错误）。**我只 grep 了 `core/`**，而 core 的测试宿主是把该 ext 文件按路径编进去的：`core/src/guardian/test_host.rs:20` `#[path = "../../../ext/guardian-v2/src/sync_reviewer/reviewer_config.rs"]`。实测分布：`mcp_servers.set` 在 `codex-rs/core` 共 **36 处**，其中 `core/tests/` 31 处、`core/src/` 5 处（`mcp_skill_dependencies.rs:99`、`config/runtime_refresh.rs:256`、`session/mcp.rs:909` + 2 个 `*_tests.rs`）——但 **`core/src/guardian/` 里 0 处**（该目录只有 4 处 `mcp_servers` 提及：`review_session.rs:171` 字段、`:215` clone、`tests.rs:3737/3775`）。所以「按 `guardian` 目录搜清空动作必然搜不到」成立，「core 里只有 1 处」不成立。最强的单点证据是现有断言本身：`core/src/guardian/tests.rs:3775` `assert!(guardian_config.mcp_servers.get().is_empty())`。
- 我引的 `review_session.rs:215` clone 的是 **`GuardianReviewSessionReuseKey`（复用键）**，不是最终 spawn 配置——拿复用键断言 spawn 语义本身就错。
- 除清空外还有独立的第二层：工具 allowlist 按 **plain name** 比对（`ext/extension-api/src/tool_policy.rs:35-41`：`allowed.name == tool.name && (namespace 相等或双方都是默认 namespace)`），带命名空间的 MCP 工具**永不命中**。测试可见工具恰为 `["exec_command","write_stdin","view_image"]`（`core/src/tools/spec_plan_tests.rs:609`）。
- 另有 `SessionIsolation::Isolated`、`intersect_with_read_only()` + `approval_policy = Never`、base instructions 覆写为 reviewer instructions。
- **唯一例外**：`Feature::GuardianConversationHistoryTools` 开启时暴露 `user_message.search_messages` / `read_messages`，走**父线程** live MCP runtime（`conversation_history.rs:33-36`）。写「完全不加载 MCP」要带上这条。
- **判定性质**：源码控制流 + 现有测试断言，**不是运行时 trace**（未编译、未运行 Codex）。

### 3. §3 表 #2 的锚点 `handlers.rs:832` 不准

实测 `core/src/session/handlers.rs`：两级分发第一级 `let op = match sub.op {`（对 `SubmissionOp` 匹配）在 **`:831`**（不是 :832）；`Op::as_protocol()` 这个 helper 确实存在，但用在 `:122` 与 `:1208`，不在 `:831`，`turn_input::admit(...)` 在 **`:842`**，第二级 `match op` 在 **`:860`**，未知 Op 兜底 `_ => false`（enum `non_exhaustive`）在 **`:1142`**。

### 4. §2.4「ext 子 crate 12 → 17」只对一半

A 是 12，**B 已经是 16**。`ext/agent-message-board` 在 **A→B 窗口内**已存在，B→HEAD 只 **+1**。写成「窗口内 +5」会把已在 B 落地的东西算进 B→HEAD。

### 5. Guardian 文件数要限定 ref

「A 基线约 10 个」需写成：A `56b82e67` = 10 项（其中仅 7 个 `.rs`）、B = 21 项、HEAD = 31 项 / 30 个 `.rs`。

### 6. 重写 agent 留在工作清单外的 `Op::TurnInput` 残留——本轮已收尾

它按约定只改 10 个文件，把清单外的残留交回。我实测后处理如下（`git grep -cE "(^|[^A-Za-z_])Op::TurnInput"` 在 HEAD 源码 = **0**，真实名字是 `SubmissionOp::TurnInput`，定义在 `core/src/session/submission.rs:15`）：

- **已改 9 处**：`FULL_LIFECYCLE_SEQUENCE.md:53/70/121`、`CORE_RUNTIME_WALKTHROUGH.md:38`、`PLAN_AND_MULTI_AGENT.md:259`、`diagrams/README.md:23`、`diagrams/codex-e2e-prompt.sequence.json:27` + `.html:5068/5072`。备份 `/tmp/codex_residue_bak/`；改后 json 仍可解析。
- **未改（正确）**：`ENTITY_AND_SEQUENCES.md` 与本文里的 `Op::TurnInput` / `Op::UserInput` 是**历史叙述**（讲「曾被统一成 TurnInput、后被移除」），不是现行断言，保留。
- **假阳性，差点误改**：`diagrams/codex-sandbox.workflow.{json,html}` 的命中是 **`Op::UserInputAnswer`**——`protocol/src/protocol.rs:864` 的**现行合法变体**（`#[debug]` 行在 `:863`；HEAD 的 `:163` 是 `strip_user_message_prefix` 的函数体，与此无关），只因 `Op::UserInput` 是它的前缀才被 grep 撞上。用 `(?<![A-Za-z_])Op::(TurnInput|UserInput)\b` 重测才归零。
- `PLAN_AND_MULTI_AGENT.md:259` 的 V1 列原文写 `Op::TurnInput`，**在 HEAD 是错的**：V1 `send_input`（`core/src/tools/handlers/multi_agents/send_input.rs`，HEAD 仍在）全文只出现 `Op::Interrupt`，投递走 `local_agent_control.send_input_to_thread()`，不经协议 Op；A 基线 `56b82e67` 的 `Op` enum 起于 `protocol/src/protocol.rs:531`，其中有 `UserInput`（**`:559`**）而**无** `TurnInput`（HEAD 两者都没有）。已按实测改写。

### 7. 第二轮锚点扫描：又 3 处错、2 处区间截断

把本节与 §3 表里所有 `file:line` 逐条回源核对，结果：

| 位置 | 原写 | 实测（HEAD） |
|---|---|---|
| §2.1「新增 `user-input` crate」 | `submission.rs:9` 引用 `codex_user_input::ResolvedUserInput` | **`:10`** 才是该 import；`:9` 是 `codex_protocol::turn_input::TurnInputSubmission` |
| §2.4「邮箱化通信升级」 | `submission.rs:70`（`message_delivery`） | **`:74`**；`:70` 是 `root_turn_id` |
| §2.1 / §3 #1 | `submission.rs:62-72` | 区间**切掉了它自己引用的两个字段**：`residency_guard` 在 `:72`、`message_delivery` 在 `:74`、闭合 `}` 在 `:75` → 改为 **`62-75`** |
| §2.4 同条 | `handlers.rs:749-763` | `join!` 内的 mail drain 是 **`748-756`**；`:763` 已是 model-catalog 臂 |

**仍成立的抽查**（逐条回源看过内容，未改动）：`recorder.rs:1024` = `mpsc::channel::<RolloutCmd>(256)`；`core/src/session/mod.rs:620` = `SUBMISSION_CHANNEL_CAPACITY = 512`、`:793` = `async_channel::unbounded()`、`:483` = `tx_sub: Sender<Box<Submission>>`；`app-server-transport/src/transport/mod.rs:24` = `CHANNEL_CAPACITY: usize = 128`；`state/src/extract.rs:28` = `pub fn apply_rollout_item(`；`protocol/src/protocol.rs:1537` = `pub struct Event`、`:1767` = `CollabAgentSpawnBegin(..)`、`:3633-3639` 恰为 `agent_nickname`/`agent_role`/`agent_path`；`protocol/src/turn_input.rs:30/115/258` = `TurnInput`/`TurnInputRequest`/`TurnInputMode`；`run_turn` 在 **`core/src/session/turn.rs:229`**（不是 `core/src/turn.rs`）；`tasks/regular.rs:36`、`tasks/mod.rs:301`、`tools/orchestrator.rs:44/114`、`live_thread.rs:275`、`local/mod.rs:157`、`plan_spec.rs:43`、`revert_thread.rs:19`；`state/migrations/*.sql` = **64**、`state/queue_migrations/` 存在。
