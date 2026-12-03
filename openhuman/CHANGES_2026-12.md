# OpenHuman 文档变更对照（2026-09-04 v7.0 → 2026-12-01 tip）

- **基线 commit**: `5de21b7e00`（2026-09-05 09:42 +0530，`style(flows): fix trailing newline …`）。README 自称 v7.0/2026-09-04，源码仓对应点 `Cargo.toml` 单包 `openhuman` **version 0.63.22**，且**没有 `[workspace]`**。
- **现行 tip**: `b566c8270b`（2026-12-01 15:53 +0530，`Merge pull request #8780 … chore/tinycomputer-0.20.0`），workspace `version 0.64.20`。
- **检查日期**: 2026-12-03。
- 区间体量：`5de21b7e00..b566c8270b` = **49436 commit / 1702 first-parent merge**。本文只覆盖结构性/语义性重大项，不覆盖纯 test/style。

---

## 1. 版本与基线说明

### 1.1 垃圾提交 `dd1077e9f5`（"111111"）必须排除

本地 HEAD `dd1077e9f5`（2026-09-06）是 `b566c8270b` 的子提交，只干了两件事，**都不属于上游功能**：

1. 往源码仓塞了一份本套中文文档（`doc-cn/ARCHITECTURE.md …`），外加 `docs/{ARCHITECTURE,MEMORY_TREE_AND_STORE,TOKENJUICE_COMPACTION,AGENT_LOOP_AND_LIFECYCLE,ARCHITECTURAL_BLUEPRINT,COMPOSIO_INTEGRATIONS_AND_OAUTH,DESKTOP_MASCOT_AND_MEET,DEVELOPER_DOCUMENTATION_INDEX,SECURITY_AUDIT}.md`；
2. **把每个 `vendor/*` submodule 重新指向错误的 sha**。

实测 `git diff --name-only b566c8270b dd1077e9f5`：命中 12 个 `doc-cn/*` + 9 个 `docs/*` + 20 个 `vendor/*` gitlink，**对 `crates/` 与 `app/` 命中数为 0**。因此：

> 读 `crates/**`、`app/**` 时工作树等于 tip；但 **读 `vendor/**` 时工作树 ≠ tip**，必须用 `git show <tip-pin>:<path>`。

tip 的 vendor gitlink（`git ls-tree b566c8270b vendor/`）关键几个：`tinyagents 28cf21e3d9`、`tinychannels a1d0cfffc8`、`tinymemory 54c08b4742`、`tinycomputer 6fcd5f5302`、`tinysecurity 0254d54d64`。本机 checkout 却停在 `tinyagents c8b5c1f255 / tinychannels 20cc992a / tinymemory 05a620a2 / tinycomputer 2b0ee5c6`，`vendor/tinysecurity` 的 checkout 干脆停在垃圾提交本身；工作树里还残留 `tinycortex/ tinyinference/ tinyruntime/` 三个目录，但 tip 的 `git ls-tree vendor/` **根本没有它们**（全是垃圾 gitlink 的残留 checkout）。**结论：源码仓真实 tip = `b566c8270b`；本文所有 vendor 论断都按 tip pin 校验，不是按本机 checkout。**

### 1.2 `ARCHITECTURE.v6.bak.md` 应归档

`docs/openhuman/ARCHITECTURE.v6.bak.md`（73 KB）是 v6 备份，README 文档地图不引用它，体积占本目录约 1/4。建议移入 `docs/openhuman/_archive/` 或删除；它不参与当前五文档体系。

### 1.3 文档体系自称与实际不符

README 顶格写「**版本 7.0 · 五文档体系**」，目录里实际有 **14 个 `.md`** = 7 份实质文档（ARCHITECTURE / IMPLEMENTATION / MODULES / JSONL_TRANSCRIPT_GUIDE / DESIGN_THINKING_SERIES / PRODUCT / OPENHUMAN_RUNTIME_PROMPTS，即 README 文档地图所列）+ 5 个跳转 stub + README 本身 + `ARCHITECTURE.v6.bak.md`。「五文档」与地图自己列的 7 项就不一致。详见 §5.2。

---

## 2. 重大变更清单（按主题；证据；影响的文档）

> 证据格式：`commit`（日期）+ tip 路径；vendor 证据后附 tip pin（如 `@28cf21e3d9`）。

### A. 仓库结构：`src/` → `crates/` 工作区（最致命）

- `e52fe951bc`（2026-09-12，PR **#6226 refactor/openhuman-crate-wrappers**）首次引入 `[workspace]`；**`11a2b7969d`（2026-09-13，PR #6237 move-openhuman-core，3474 文件 +12946/−14426）** 落地搬迁（`b742a9184b` relocate + `bb0eca11ce` flatten）。此后 `git ls-tree` 里**没有 `src/`**。
- 路径形状：`src/openhuman/<x>` → `crates/openhuman-core/src/<x>`（`openhuman/` 这一层被压平）；`src/core` → `crates/openhuman-core/src/core`；`src/{embed,rpc,tui,bin}` → 各自 crate。
- tip 成员：`openhuman-{cli,core,embed,modules-linked,rpc,tinyhumans,tui}`；`crates/openhuman-app` 排除在外（自带 lockfile）。链注释见 tip `Cargo.toml`「core → embed → tinyhumans → rpc → app/cli/tui」，由 `scripts/ci/check-crate-chain.mjs` 强制；7 crate 说明在 `openhuman/crates/README.md`。
- 版本线：0.63.22 → 0.63.25（#6226）→ **0.64.0**（`573d1d434b` 2026-09-25）→ **0.64.20**（`3e0c980be8` 2026-10-28）。
- **影响文档**：ARCHITECTURE（I.0.1 / I.2 / I.13）、MODULES（第一篇分层图；第二篇整篇标题「按 `src/openhuman/`」）、DESIGN_THINKING_SERIES（第 1 步目录地图）、IMPLEMENTATION（D.2 `src/core/runtime/builder.rs`）。

### B. QueueMode / run queue：语义拆成三处（"五态"含义变了）

- `9f051b4ea4`（2026-09-19）**删除**仓内 `agent/harness/run_queue/{mod,types}.rs`；经 **`23c221248e`（2026-09-20，PR #6361 migrate-agents-to-tinyagents-harness）** 上主干。`agent/harness/` 从基线 52 项缩到 tip **5 项**（README/mod/test_support/artifact_offload/tool_result_artifacts）。
- tip 三处并存，**没有一个叫"五态 QueueMode"的权威枚举**：
  1. **RPC/wire 五态** `QueueMode{Interrupt,Steer,Followup,Collect,Parallel}` 迁到 **tinychannels**：`vendor/tinychannels/crates/tinychannels-bus/src/web/types.rs:189`（@a1d0cfffc8）。host 解析在 `crates/openhuman-core/src/web_chat/ops/start_chat.rs:183 parse_mode()`。
  2. **harness 处置** `QueueDisposition{Interrupt,Steer,Followup,Collect,Parallel}`：`vendor/tinyagents/crates/tinyagents-harness/src/turn_runner/types.rs:194`（@28cf21e3d9）；映射在 `start_chat.rs:209–215 disposition()`。
  3. **同名但不同义**的 `QueueMode{OneAtATime,All}`：`vendor/tinyagents/.../run_queue/types.rs:98`（@28cf21e3d9）——说的是"每个安全边界取几条队列消息"（mirrors pi），**与产品五态无关**。
- 旁注：`crates/openhuman-core/src/threads/run_mode.rs`（`a8915b7adc` 2026-10-16）**不定义五态**，它适配的是另一枚举 `RunMode{Build,Plan}`（见 F）。
- **影响文档**：JSONL_TRANSCRIPT_GUIDE §5、DESIGN_THINKING_SERIES 第 7 步（贴的 5 态源码块标注在 `src/openhuman/agent/harness/run_queue/types.rs`——基线该枚举其实在 `types.rs:9`，tip 该文件已删）、IMPLEMENTATION §1。

### C. 五本账 / transcript / 持久化：JSONL 不再是活写路径

- `threads/` 被拆解：`ea5281f657`（#6343 remove-threads）删 `threads/{goals,todos}`；`d4c9fd044b`（#6793 vendor-extract-w2-session）删 **`threads/transcript_view/`**；`00fd2b17e3` 删 `turn_state/store.rs`。
- tip `threads/` = `store/`（backend/blocking/bus/legacy_import/storage_schema/transcript_key）+ `turn_state/{mirror,rpc_types}` + `ops/{crud,edit,transcript,usage,…}` + `wire_schema.rs` + `run_mode.rs`。**真正的 transcript/会话存储搬进 vendor**：`vendor/tinyagents/crates/tinyagents-session/src/{threads,transcript,turn_state,run_ledger}`（@28cf21e3d9）。`threads/store/README.md` 明确"TinyAgents removed its path-bound JSONL store"。
- **Storage v2（杀掉文件布局）**：`e02c46b3e0` → `bb096947a2`（2026-10-18，PR #8064 epic/7973-storage-schema-v2）。`storage/mod.rs`：**一个 URL**（`OPENHUMAN_STORAGE_URL`）承载全部持久态，走 vendored `tinystoragedrivers` 2.1.3；老安装的 per-domain `.db`/JSONL/JSON **一次性只读导入**（`storage::import`）。`session_raw/*.jsonl` 因此降级为 legacy 导入输入（`storage/import/sessions.rs:67`、`storage/layout/plan.rs:127` "imported into the session store"）。
- **影响文档**：ARCHITECTURE I.6（A 账「`session_raw/*.jsonl` 落盘」）、I.7（`TRANSCRIPT_JSONL`/`session_raw` 行）、JSONL_TRANSCRIPT_GUIDE §2/§4/§8（`threads/transcript_view/`）、IMPLEMENTATION A.7/附录（`persist_session_transcript → session_raw/*.jsonl`、`TurnStateStore`）。

### D. Memory：memory-v2 大重写 + 引擎换掉 + MEMORY.md 退役

- **`7a671ae344`（2026-10-04，PR #6949 memory-v2：1389 文件 +38363/−154555）** 删 `memory/{tree,sync,query,conversations,goals,people,read_rpc,tool_memory,driver,agent,binding}`；`f21006816d`（#8145 epic/8000-memory-to-tinymemory）完成引擎外移。
- tip `crates/openhuman-core/src/memory/` 只剩 `engine.rs`/`engine_registry.rs`（引擎枚举 = **`cortexdb` / `tinyhumans` / `none`**，见 `engine_registry.rs:4`）、`lifecycle/{session_hooks,hooks,prefetch,…}`、`sources/`、`state_store.rs`、`tool_writes.rs`、`import.rs`。**无 `memory/tree/`、无 `memory_store`。**
- **引擎 tinycortex 被移除**：`5e9406613b`/`64dd75714c`（2026-09-07，PR #6061）删 `vendor/tinycortex` submodule；tip `Cargo.lock` 无 `tinycortex*`。tinymemory `api` 0.1.1 → **2.0.2**。
- **MEMORY.md / PROFILE.md 写路径退役**（非重写）：`channels/tests/prompt.rs:81`「PROFILE.md and MEMORY.md are retired (memory v2)」、`channels/prompt_tests.rs:160`「v1 MEMORY.md / PROFILE.md files are never injected」、`config/migrations/phase_out_profile_md.rs`。**这直接推翻「账 D = MEMORY.md 注入」与 II.4.1「System 里冻结的 MEMORY.md」。**
- 辅助 agent 记忆开关：`5d85b3461e`/`a26056466f`（2026-11-23，#8775）新增 `omit_memory_log`（`agent_registry/host_definition.rs:58`；执行点 `memory/lifecycle/session_hooks.rs:191`）。
- **影响文档**：ARCHITECTURE I.9 / II.4.1、MODULES §7.1–7.2、JSONL_TRANSCRIPT_GUIDE §6、OPENHUMAN_RUNTIME_PROMPTS（若含 MEMORY 块需核）。

### E. 多 Agent 三轨：session_host / subagent_host 取代 harness 子循环

- **`23c221248e`（PR #6361）** 建 `agent/session_host/`、`agent/subagent_host/`，删 `agent/harness/{session,subagent_runner}`。tip 三轨 = `agent/session_host/`（durable session + turn driver）、`agent/subagent_host/`（lifecycle*/fork_context/ops/tool_prep）、`agent/orchestration/`（running_subagents*/background_*）。
- 委派工具收敛：`c1ef2a11d0`（#8090）删 `orchestration/tools/{archetype_delegation,spawn_async_subagent,steer_subagent}.rs`；`596180570c`（#8319）删 `orchestration/{delegation.rs,agent_teams/,tools/delegate_graph.rs,tools/spawn_parallel_agents.rs}`。`delegate_*` **名字保留但只是合成工具**（`tools/toolpacks/ops.rs:48`、`subagent_host/fork_context.rs:57,67`）。`spawn_parallel_agents` 作工具已不存在。
- **Meetings/Teams（轨 C）搬出 core**：`b927d026d1`（#6362）把 `hosted/` 移到 `crates/openhuman-tinyhumans/src/hosted/{team,billing,…}`（`hosted/team/README.md`：后端 `/teams/*` 瘦代理、无本地状态）；meetingbots 由 `bd5632c72f`（#7344）删除，tip 无 `meet` 工具。
- **影响文档**：ARCHITECTURE I.5.4 / I.10 / II.4.3、IMPLEMENTATION §6、MODULES §5。

### F. Plan：`PlanReviewGate` 类没了，但**出现了真的 Plan 模式**

- `plan_review` 从 `agent/plan_review/` 移到顶层 `crates/openhuman-core/src/plan_review/{mod,host,schemas}.rs`（`7b53ebaf79` #8090）。`PlanReviewGate` 在 tip **0 命中**——闸门逻辑下沉进 harness（`f4a33c8752`），host 侧只剩 `PlanReviewHost/Store` 适配（`plan_review/host.rs:8–9`）。
- **但**：`threads/run_mode.rs:69–83` 现接 `agent.set_run_mode`/`agent.get_run_mode` RPC，事件 `DomainEvent::ThreadRunModeChanged`（`core/events.rs:1369`「changed, via `agent.set_run_mode` or the `plan_exit` tool」），底层 `RunMode{Build,Plan}`（`vendor/tinyagents/crates/tinyagents-harness/src/middleware/library/types.rs:652` @28cf21e3d9）做 plan 期工具门控。
  → **推翻 ARCHITECTURE II.4.2「没有 Grok 式 Plan Mode … harness 模式切换尚未接线」（:926–933）——现已接线。**
- **影响文档**：ARCHITECTURE II.4.2（诚实结论需改写）、IMPLEMENTATION §6.2（类名）、MODULES §4.1。

### G. tiny-\* vendor 组件：3 进 3 出 + 大版本跳

- tip 21 个 submodule vs 基线 17。**新增**：`tinycomputer`（`14727e4da2` #6759）、`tinyskills`（#6342）、`tinysearch`（#6678）、`tinystoragedrivers`（#7927）、`tiny-artifacts`（#7888）、`tinyeventqueues`（#8136）、`tinysecurity`（#8487）。**移除**：`tinycortex`（#6061）、`tinyruntime`（#7357）、`motosan-ai-oauth`（#7329）、`tinymemes`（加 #7189 删 #8371）。
- 大版本（Cargo.lock 基线 → tip）：`tinyagents-harness` **2.1.2 → 3.1.4**（且 crate 集合改名：新增 `definition/harness-tools/hooks/live/orchestration/runtime/storage-kit/tasks`）；`tinymcp` 0.3.2→**0.20.6**；`tinywallet` 0.5.1→**0.30.1**；`tinycomputer` →**0.20.0**（tip 那次 merge #8780）；`tinystoragedrivers` →2.1.3；`tinymemory-api` 0.1.1→**2.0.2**；`tinyjuice` 0.2.5→0.11.0。
- 整波 vendor-extract（`vendor-extract-wave{1,1b,1c,w2,w3,w4,w5}`，2026-09-29→10-01）把 core 中间件/会话/消息/策略/记忆 guard 抽进 vendor。
- **影响文档**：ARCHITECTURE I.12、MODULES 第三篇（tiny-* 对照需重做：tinycortex→cortexdb、tinymemory 大版本）。

### H. provider / tools / MCP 与「消失的模块」

- CodeGhost21 编号清理战役（26 个 first-parent merge，2026-11-12→11-16）：`chore/329-dead-config`、`331-storage-v1-conversions`、`334-dead-mcp-glue`、`335-dead-tool-plumbing`、`343-serving-to-rpc`、`344-core-business-leftovers`、`346-mcp-tool-adapters`、`347-tool-gates`、`350-hosted-leftovers`、`352-schema-helpers` 等——净删死工具管线、死 MCP 胶、v1 存储转换器。
- 五个基线模块从 core 消失：**`hosted`**（#6362 →tinyhumans crate）、**`medulla`**（#6340 `31abdea95a` + #6682 `240d329350` 删）、**`http_host`**（#6779 →`crates/openhuman-rpc/src/http_host/`）、**`json_schema`**（#6828 `39f5e61791` 删为死码，**去向未验证**）、**`runtime`**（node/python/javascript/pool；#7357 `3a12cb8b87` 删受管运行时）。
- `sandbox`：基线 `cwd_jail/` 目录在 tip **0 命中**，改为 `security/policy/jailed_commands*` + `config/schema/runtime_local_jail.rs` + `sandbox/{boxes,ops,spawn_plan}`。Landlock(34 命中)/Seatbelt(15) 仍在（**后端语义成立，落点名变了**）。
- 新增顶层域（core）：`agent_registry agent_runs artifacts attachments commands credentials doctor inbound inbound_debounce plan_review profiles progress prompts sessions storage triage`。
- 上游文档同步换血：tip `docs/specs/` = `agent-runtime-upstream-boundary/doctor/memory-v2/shell-keep-running`；新增 `docs/storage-schema.md`、`docs/module-boundary-inventory.md`；基线的 `core-kernel-domain-reorg`、`agent-session-transcript-to-tinyagents-design` 等已替换。
- **影响文档**：MODULES §3（runtime_* / cwd_jail / javascript）、§8、§11；DESIGN_THINKING_SERIES 第 1 步。

---

## 3. 文档失效点清单

> 「旧说法」= 文档断言 + 文档行号；「源码证据」= tip 现状（crates/app 按工作树，vendor 按 tip pin）。

| # | 文档 | 位置 | 旧说法 | 现行事实（tip） | 源码证据 file:line |
|---|------|------|--------|-----------------|--------------------|
| 1 | 多篇 | DESIGN_THINKING_SERIES.md:41–42,52; MODULES.md:27–28; ARCHITECTURE.md:58,734 | 源码根为 `src/core/` + `src/openhuman/` | 无 `src/`；已迁 `crates/openhuman-core/src/{core,<domain>}` | tip `crates/openhuman-core/src/`；搬迁 `11a2b7969d` #6237 |
| 2 | MODULES.md | 642（第二篇标题） | 「域目录索引（按 `src/openhuman/`）」+「权威列表以 `src/openhuman/mod.rs` 为准」 | 无该 mod.rs；权威在 `crates/openhuman-core/src/lib.rs`（43 个 `mod`） | tip `crates/openhuman-core/src/lib.rs` |
| 3 | MODULES.md | §12:822–833；:615,846 | `src/core/{all.rs,jsonrpc.rs,socketio.rs,auth.rs,runtime/,event_bus/}` | `jsonrpc.rs`→rpc crate（tip 无该文件）；`socketio.rs`→`openhuman-rpc/src/server/socketio.rs`；`event_bus/`→`core/bus.rs`+`core/events.rs`；`all.rs/auth.rs/cli.rs/dispatch.rs/runtime/` 仍在 | tip `crates/openhuman-rpc/src/server/socketio.rs`；`core/all.rs` ✓ |
| 4 | ARCHITECTURE.md I.2.2:157–172；MODULES.md:206 | 多处 | `run_chat_task`（函数）；`web_chat/run_task.rs` | 无 `fn run_chat_task`（声明 0 命中）；改 `web_chat/runner.rs`（`TurnRunner` 宿主端口）+ `turn_host.rs` | tip `crates/openhuman-core/src/web_chat/runner.rs:1–40` |
| 5 | JSONL_TRANSCRIPT_GUIDE.md | :202 | `web_chat/ops_part_02.rs` | 无该文件；拆为 `web_chat/ops/{start_chat,state,channel_ops,system_turn}.rs` | tip `web_chat/ops/start_chat.rs:183` |
| 6 | JSONL_TRANSCRIPT_GUIDE.md:204；DESIGN_THINKING_SERIES.md:247 | | `agent/harness/run_queue/types.rs` 里五态 `QueueMode` | 该文件被删（#6361）；wire 五态在 tinychannels，处置在 `QueueDisposition` | tip pin `vendor/tinychannels/…/web/types.rs:189`（@a1d0cfffc8）；`web_chat/ops/start_chat.rs:209` |
| 7 | 多篇（"QueueMode 五态"） | IMPLEMENTATION.md §1；ARCHITECTURE.md:327 | QueueMode = {interrupt,steer,followup,collect,parallel} 单一权威枚举 | 语义分三处；harness 里同名 `QueueMode{OneAtATime,All}` 另有所指，按 tip grep 会命中错的那个 | tip pin `vendor/tinyagents/…/run_queue/types.rs:98`（@28cf21e3d9） |
| 8 | ARCHITECTURE.md I.7 classDiagram；IMPLEMENTATION.md:335；MODULES.md:417 | | `Agent.history: ConversationMessage[]` | tip 字段类型是 `TranscriptMessage`，无裸 `ConversationMessage` 类型（基线字段实为 `Vec<ChatMessage>`，见 `agent/harness/agent_graph.rs:48`——该断言从基线起就不精确） | tip `agent/bus.rs:58`、`tinyagents/turn_exec.rs:87` |
| 9 | ARCHITECTURE.md I.6 A 账:319；IMPLEMENTATION.md:794 | | 会话本 = `Agent.history + session_raw/*.jsonl` **落盘** | JSONL 降级为只读导入；活路径是 storage v2 后端 | tip `storage/import/sessions.rs:67`；`threads/store/README.md` |
| 10 | IMPLEMENTATION.md | D.3:668 | `static THREAD_SESSIONS: Lazy<Mutex<HashMap<…,SessionEntry>>>` | 改为按 DispatchCtx 的 `thread_sessions(ctx)`（`ThreadSessions` 类型别名）；基线该 static 在 `ops_part_01.rs:22` | tip `web_chat/ops/state.rs:16,19`；`web_chat/session.rs:420` |
| 11 | IMPLEMENTATION.md | §1/§5:536–537 | `IN_FLIGHT` / `PARALLEL_IN_FLIGHT` 进程内 static map | 由 tinyagents `TurnRunner` 持有 in-flight（`is_in_flight`/`in_flight_request_id`）；`PARALLEL_IN_FLIGHT` static 0 命中（基线在 `ops_part_01.rs:328`） | tip pin `vendor/tinyagents/…/turn_runner/types.rs:570,577`；host 只剩 test accessor `web_chat/ops/state.rs:171,185` |
| 12 | JSONL_TRANSCRIPT_GUIDE.md | :5,206 | `threads/transcript_view/`（投影） | 已删（#6793）；投影并入 vendor `tinyagents-session`，host 剩 `threads/store/` | tip `crates/openhuman-core/src/threads/store/` |
| 13 | IMPLEMENTATION.md | A.7:828 | `TurnStateStore` | tip 0 命中（基线在 `threads/turn_state/store.rs:48`）；host 剩 `threads/turn_state/{mirror,rpc_types}`，store 下沉 vendor | tip pin `vendor/tinyagents/…/tinyagents-session/src/turn_state/` |
| 14 | ARCHITECTURE.md I.7 概念表；MODULES.md:257,617 | | `agent/harness/session`、`session/turn/core.rs`、`Agent::turn` | tip `agent/harness/` 仅 5 项；Agent/生命周期在 `agent/session_host/`（README 明说"not here"） | tip `agent/harness/README.md:11–14` |
| 15 | MODULES.md | 63,258,619；ARCHITECTURE.md:731 | `harness/subagent_runner` | 已删（#6361）；子代理在 `agent/subagent_host/`（`run_subagent_with_parent`） | tip `agent/subagent_host/` |
| 16 | IMPLEMENTATION.md §2 标题:154；MODULES.md:262,618 | | 中间件链在 `assemble_turn_harness` / `agent/tinyagents/harness_assembly.rs` | tip 无 `harness_assembly.rs`；该符号只在 `agent_runs/schemas.rs:447` doc 注释与 README 出现，实现在 `turn_middleware.rs` 等（84 文件目录） | tip `agent/tinyagents/`；`agent_runs/schemas.rs:447` |
| 17 | ARCHITECTURE.md | I.9:502–568；II.4.1:787–900 | 「账 D = vault/tree/**MEMORY.md** 注入」「System 含冻结 MEMORY.md」 | MEMORY.md/PROFILE.md **退役且从不注入** | tip `channels/prompt_tests.rs:160`；`config/migrations/phase_out_profile_md.rs` |
| 18 | MODULES.md | §7.1:409–410 | 引擎 `tinymemory-core`（vendor）、契约 `tinymemory_api` | 引擎枚举 `cortexdb/tinyhumans/none`；`memory/tree` 已删；tinymemory-api 2.0.2 | tip `memory/engine_registry.rs:4` |
| 19 | ARCHITECTURE.md | I.12 表/mermaid | `tinycortex ChatModel`、`tinymemory-core via api` | `vendor/tinycortex` 已删；tip `Cargo.lock` 无 tinycortex | `64dd75714c` #6061；tip `Cargo.lock` |
| 20 | ARCHITECTURE.md | II.4.2:926–933 | 「**没有** Grok 式 Plan Mode … harness 模式切换**尚未接线**」 | 已接线：`RunMode{Build,Plan}` 工具门控 + `agent.set_run_mode` RPC + `ThreadRunModeChanged` | tip `threads/run_mode.rs:69–83`；`core/events.rs:1369`；tip pin `…middleware/library/types.rs:652` |
| 21 | MODULES.md §4.1:267；IMPLEMENTATION.md:450,556 | | `PlanReviewGate`（类） | tip 0 命中；gate 进 harness（`f4a33c8752` 2026-10-22 "move plan-review gate into tinyagents harness"），host 剩 `PlanReviewHost` | tip `plan_review/host.rs:8–9`（顶层 `plan_review/`） |
| 22 | MODULES.md §3:716–719；:32,69,461,464 | | 模块 `runtime_node/runtime_python/runtime_pool/javascript` + `sandbox/cwd_jail/` | 受管运行时删除（#7357）；`cwd_jail` 0 命中，改 `security/policy/jailed_commands`；Landlock/Seatbelt 语义仍在 | `3a12cb8b87`→#7357；tip `security/policy/jailed_commands.rs` |
| 23 | ARCHITECTURE.md I.12；MODULES.md:667–668 | | `subconscious/`、`subconscious_triggers/` 目录、潜意识宿主 | 无该目录（**基线也不存在**——文档当时即虚构）；概念经 #6773/#6340 移除 | `adcda99e9f` #6773；`31abdea95a` #6340；基线 `git ls-tree` 无此目录 |
| 24 | JSONL_TRANSCRIPT_GUIDE.md | §3 表:79「L4 → `threads/` persist」 | transcript 持久化在 host `threads/` | 真源在 vendor `tinyagents-session`（threads/transcript/turn_state/run_ledger），host 只做 facade | tip `threads/store/README.md`；tip pin `tinyagents-session/src/` |

---

## 4. 仍然成立的部分

以下论断在 tip 复核通过（**没变化，如实保留**）：

- **产品层心智模型**：「呈现层 + 只回凭证的 RPC + Socket 事件流 + web_chat 编排 + harness 循环」成立。`start_chat` 仍在（`web_chat/ops/start_chat.rs`），RPC 名 `channel_web_chat` 仍导出（`web_chat/ops.rs:21`），namespace `channel / web_chat, web_cancel, web_queue_status, web_queue_clear` 仍在（`web_chat/schemas.rs:2–3,69`）。
- **Socket 事件目录（IMPLEMENTATION §4.2）基本准确**：`app/src/services/chatService.ts:176–212` 现订阅 `inference_start / inference_heartbeat / iteration_start / tool_call / tool_result / subagent_* / chat_segment / chat_interim / text_delta / thinking_delta / tool_args_delta / approval_request / approval_decided / plan_review_request / plan_review_decided / artifact_* / chat_cancelled / chat_done / chat_error`。⚠️ 唯一名字偏差：ARCHITECTURE/MODULES/JSONL 把正文流写成 **`chat_delta`**，tip 实际是 **`text_delta`**（`chat_delta` 0 命中）。
- **完成信号语义**：「RPC 只回 request_id，没收到 `chat_done` 不算结束」「`client_id` = `socket.id`」成立（`chat_done` 别名 `chat:done`，`openhuman-rpc/src/server/socketio_tests.rs:130`）。
- **`SessionCacheFingerprint`（何时重建 Agent）**仍在 `web_chat/types.rs:20`（17 非测试命中）；`SessionEntry` 在 `types.rs:43`。§1.8 概念保留。
- **中间件链存在性**：`SharedToolAdapter`（9 命中）、`WebChannelEvent`（94）、`SystemPromptBuilder`（39）、`DomainGroup`（293）、`CoreBuilder`（`core/runtime/builder.rs:1`）、`DomainSet`（`core/runtime/domain_set.rs:22`）——语义在，仅路径前缀 `src/core` → `crates/openhuman-core/src/core`。`SteeringForwarderGuard` 概念也还在：host 适配层 `agent/tinyagents/steering_forwarder.rs` 包装 vendor 的同名 guard（#4456 语义保留）。
- **记忆双通路的"概念"仍对**：短时对话树 vs 长效知识树的分野仍在（`memory/lifecycle/session_hooks.rs` 的 pre_turn prefetch/recall + post_turn 落库 + compaction）。只是"长效知识"的载体从 MEMORY.md 改成 memory-v2 的 cortexdb/belief 存储。DESIGN_THINKING_SERIES「compact 动对话、ingest 动知识」的框架仍成立，落点需换。
- **去掉 `src/openhuman/` 前缀后仍成立**：`inference/tokenjuice`、`desktop/provider_surfaces`、`skills/{runtime,catalog}`、`mcp/{audit,registry,server}`、`tools/{registry,timeout}`（基线确有 `tools/{status,timeout}`——tip 有 `tools/timeout/`，无 `tools/status/`）、`app/src/services/{chatService,coreRpcClient,gatewayService}.ts`。
- **沙箱后端语义**：Docker/Landlock/Seatbelt 仍在，只是从 `cwd_jail/` 目录改到 `security/policy/jailed_commands` + `config/schema/runtime_local_jail.rs`。
- **`heartbeat`** 作为概念仍在（57 命中，定时 prompt）；`hosting/` 仍在（≠ 已迁走的 `hosted/`）。

---

## 5. 建议

### 5.1 优先级排序

1. **P0 — 全量替换路径前缀**（机械、低风险、收益最大）：所有 `src/openhuman/` → `crates/openhuman-core/src/`、`src/core/` → `crates/openhuman-core/src/core/`。仅这一项就能让四份主文档的可跳转率大幅提升。**建议先做，因为它掩盖了其它真问题。**
2. **P0 — QueueMode 改名/澄清**：ARCHITECTURE I.6/I.14、DESIGN 第 7 步、IMPLEMENTATION §1 需区分 **wire QueueMode（五态，tinychannels）** vs **harness QueueDisposition（五态）** vs **harness QueueMode{OneAtATime,All}（另一义）**。现在把三者混叫"QueueMode 五态"，读者按 tip grep 会命中错误的 `OneAtATime`。
3. **P0 — 记忆章节重写**：MEMORY.md 注入已退役（memory-v2）。II.4.1 / I.9 / MODULES §7 需以 cortexdb/tinyhumans 引擎 + `lifecycle/session_hooks` 重写；删对 `docs/MEMORY_TREE_AND_STORE.md` 的引用（**该文件在基线和 tip 都不存在，只存在于垃圾提交——坏死链**）。
4. **P1 — Plan 结论翻转**：II.4.2「没有 Plan Mode、尚未接线」已被 `RunMode{Build,Plan}` + `agent.set_run_mode` 证伪，必须改写（注意措辞：现在的是 per-thread 工具门控模式，不是 Grok 的整仓编辑闸，"诚实结论"要重写而不是简单删除）。
5. **P1 — 五本账落点更新**：A 账（session_raw 落盘 → storage v2）、transcript_view → vendor tinyagents-session、TurnStateStore → vendor。"五本账"作为**概念**值得保留，但每本的"实现/存储"列要按 tip 重填。
6. **P2 — vendor 对照重做**：MODULES 第三篇 / ARCHITECTURE I.12 删 tinycortex、加 tinyskills/tinysearch/tinystoragedrivers/tinysecurity/tinycomputer、tinymemory 2.0.2、tinyagents-harness 3.1.4 + crate 改名。

### 5.2 文档体系是否收敛（14 个 md 有重叠）

**建议收敛**。现状：14 个 `.md` = 7 实质文档 + 5 stub + README + `.bak`。重叠与问题：

- **五本账三处重复且互相矛盾**：ARCHITECTURE I.6、JSONL_TRANSCRIPT_GUIDE §2、DESIGN 第 8 步各写一遍，且**账本字母对不齐**——ARCHITECTURE 用 A会话/B送模/C屏幕/D长期/E控制面；JSONL guide 用 A=Socket投影/B=harness工作集/E=history/V=vault/T=turn_state。同一概念两套命名，维护必然漏改（本次核查即撞上）。→ 定**唯一权威**（建议 ARCHITECTURE I.6），其余只链接。
- **目录地图三处重复**：DESIGN 第 1 步、MODULES 第一篇、ARCHITECTURE I.0.1。→ 只留 MODULES 一篇，其余引用。
- **5 个跳转 stub + 1 个 `.bak`**：若确认无外部深链，删 stub 与 `.bak`（`.bak` 至少移入 `_archive/`），README「旧文件名」表改纯文字。收敛后目录回到「README + 5 正文 + diagrams + CHANGES」。
- **第二篇（PACKAGE_MODULES 归宿）是整套文档里错得最多的一张表，需单独修**：核查显示它列的模块中相当一部分**基线就不存在**（`subconscious / subconscious_triggers / agentbox / agent_meetings / agent_memory / agent_experience / agent_tool_policy / tinyplace / meet / meet_agent / memory_store / memory_queue / memory_diff / memory_search / thread_goals / tool_status / webview_* / whatsapp_data / runtime_node / runtime_pool` 等），属"愿景清单"而非"目录索引"；另一批**基线存在、tip 已删**（`session_db / session_import / harness_init / audio_toolkit / learning / javascript / runtime/{node,python,python_server,pool} / cwd_jail / memory/{tree,sync,query,conversations,goals,people,read_rpc,tool_memory,driver,agent} / embeddings / todos(thread) / threads/goals`）；还有几个只是换了落点（`tokenjuice / provider_surfaces / memory/{sources,…} / mcp/{server,registry,audit} / agent_registry(基线在 agent/registry)`）。README 说「权威列表以 mod.rs 为准」——这一篇应改成**按 tip `lib.rs` 的 43 个 `mod` 重写**，或明确标注"含规划项"。

### 5.3 核查方法提醒（写进文档页脚）

源码仓 `vendor/*` 本机 checkout **不等于** tip（垃圾提交把 submodule 指歪了）。后续任何对 vendor 论断的核查必须用 `git show <tip-pin>:<path>`，不能直接 `grep vendor/`。tip pins：tinyagents `28cf21e3d9`、tinychannels `a1d0cfffc8`、tinymemory `54c08b4742`、tinycomputer `6fcd5f5302`、tinysecurity `0254d54d64`。

---

## 附：基线→tip 模块树对照（core）

- **基线** `src/openhuman/` 31 个：`agent channels config cron desktop flows hooks hosted hosting http_host inference integrations json_schema mcp media medulla memory modules platform runtime sandbox search security skills test_support threads tools util voice web3 web_chat`
- **tip** `crates/openhuman-core/src/` 43 个，**新增**：`agent_registry agent_runs artifacts attachments core credentials doctor inbound inbound_debounce plan_review profiles progress prompts sessions storage triage`；**移除**：`hosted`（→tinyhumans crate）、`http_host`（→rpc crate）、`json_schema`（删）、`medulla`（删）、`runtime`（删）。

---

## 复核更正（2026-12-03 · 正文重写时的实测）

> 下面 8 条是重写 7 篇正文时逐条回源码核对撞出来的。格式：**CHANGES 原述 → 实测 → 正确写法**。
> 复现一律在当前 checkout（`HEAD = dd1077e9f5`）里跑；涉及 vendor 的按 tip pin（§5.3），命令用 `git -C vendor/<name> show <pin>:<path>`（superproject 里直接 `git show <pin>:<path>` 会 `unknown revision`——submodule 对象不在 superproject 里）。
> **归属已逐条标注**：哪些是 CHANGES 的错、哪些是本轮文档前稿的错、哪些是「CHANGES 对但易被误判」。未复核到的仍标 **未验证**。

### 1. §G「tip 21 个 submodule vs 基线 17」——**基线口径要分清两种数，且差额不是 submodule**

- **CHANGES 原述**：`tip 21 个 submodule vs 基线 17`；移除项含 `motosan-ai-oauth`（#7329）。
- **实测**（`git show 5de21b7e00:.gitmodules`）：基线 `.gitmodules` 只有 **16** 条 `path =`；`git ls-tree 5de21b7e00 vendor/` 有 **17 个条目**，但其中 **只有 16 个是 gitlink（mode 160000）**，多出来的 `vendor/motosan-ai-oauth` 是 **mode 040000 的普通 tree**（源码直接跟踪在 superproject 里，`git ls-tree -r 5de21b7e00 vendor/motosan-ai-oauth` 有文件），**从来不是 submodule**（基线与 tip 的 `.gitmodules` 里 motosan 均 0 命中）。tip 侧两个口径一致：`git ls-tree b566c8270b vendor/ | grep -c '^160000'` = 21，`git show b566c8270b:.gitmodules | grep -c 'path ='` = 21。
- **正确写法**：**基线 submodule 数 = 16**（不是 17）；「17」只在按 `git ls-tree vendor/` 条目数时才成立，而那多出来的一项不是 submodule。区间净变化是 **删 2 加 7**：删 `tinycortex`、`tinyruntime`；加 `tinycomputer`、`tinyskills`、`tinysearch`、`tinystoragedrivers`、`tiny-artifacts`、`tinyeventqueues`、`tinysecurity` → `16 − 2 + 7 = 21`。`motosan-ai-oauth` 列在「移除」里方向没错（`73a248850d` #7329 → `648baa4152 chore(vendor): remove unused motosan OAuth crate` 确在区间内），但它是**仓内 vendored 目录**的移除，不该计入 submodule 增删。
- 另注：**当前 checkout（垃圾提交 `dd1077e9f5`）的 `.gitmodules` 已被改成 tip 的 21 条**，所以「基线只有 16 条」必须 `git show 5de21b7e00:.gitmodules` 复现，拿工作树比会得到假一致。
- 补充（正文已写）：`tinytools` / `tinyinference` 是 **tinyagents 的嵌套 submodule**（`vendor/tinyagents/vendor/{tinytools,tinyinference}`），不计入那 21。

### 2. `tinymemes`（加 #7189 / 删 #8371）——**CHANGES 正确：判例：别用端点树否证区间内增删**

- **CHANGES 原述**：§G 把 `tinymemes` 列为区间内「加 #7189 删 #8371」。
- **实测**：`git log --oneline --all --grep=tinymemes` → `7599b0ae58`（Merge #7189 `feat(tinymemes): add TinyMemes reply remixing module`）、`fccd1b0263`（Merge #8371 `remove-tinymemes`）；`git merge-base --is-ancestor` 对 tip 为真、对基线为假，即**两次都在区间内**。在中间点 `3908c49a5c` / `f9759b6196` / `7599b0ae58` 上：`git ls-tree <c> vendor/ | grep -c tinymemes` = 1（gitlink 在）、`git show <c>:.gitmodules | grep -c tinymemes` = 3（声明在）。在两个**端点**上两者都是 0。
- **正确写法（提醒后来者）**：本轮核查时我一度用「基线与 tip 的 `.gitmodules` 都查不到 tinymemes」判 CHANGES 有误——**那是错的**。一个在区间内被加入又被删除的 submodule，在区间两端必然都不可见；要证伪此类条目，得查**区间内的中间 commit**（`git ls-tree <mid> vendor/` + `git show <mid>:.gitmodules`），或查 `git log --all -- <path>`。**端点树不可见 ≠ 区间内不存在。** CHANGES 这条保留原述。

### 3. §「中间件链存在性」的 `SharedToolAdapter`——**名字要加 Canonical 前缀**

- **CHANGES 原述**：`SharedToolAdapter`（9 命中）作为「语义在、仅路径前缀变」的证据之一。
- **实测**：当前 checkout 里 `grep -rn 'SharedToolAdapter' crates --include='*.rs'` 共 **5 命中，且 5 条全是 `CanonicalSharedToolAdapter`**，裸名 `SharedToolAdapter` **0 命中**。装配点在 `crates/openhuman-core/src/agent/tinyagents/tool_registration.rs:11,102,184`（另见该文件 :102 注释「`adapter` is expected to be the same `CanonicalSharedToolAdapter` seam」）；类型来自 `tinyagents_harness::tool`。
- **正确写法**：tip 的适配器名是 **`CanonicalSharedToolAdapter`**（配 `SpawnSubagentDispatch` / `UseSkillDispatch` 等 typed dispatch）。裸名 grep（词边界）命中 0，只有子串匹配才看得到。命中数也应写 5（含前缀），不是 9。

### 4. §同段「`SteeringForwarderGuard` 概念也还在：host 适配层包装 vendor 的同名 guard」——**措辞过松：host 不包装它，轮询在 runtime turn_driver**

- **CHANGES 原述**：host 适配层 `agent/tinyagents/steering_forwarder.rs` 包装 vendor 的同名 guard（#4456 语义保留）。
- **实测**：`grep -rn 'SteeringForwarderGuard' crates --include='*.rs'` = **0 命中**（host 里连这个类型名都不出现）。该类型在 **vendor pin**：`git -C vendor/tinyagents show 28cf21e3d9:crates/tinyagents-harness/src/run_queue/forwarder.rs` 的 **:581 `pub struct SteeringForwarderGuard<T: QueuedMessage>`**（另有 :609 `MessageSteeringForwarderGuard`），轮询常量在 **:80 `POLL_INTERVAL = 50ms`**。host 那个文件的顶部注释自己写清了角色：**"The loop is upstream; this module supplies the host seams"**，只给 `queue_feed`（:62，发 `RunQueueMessageDelivered` / `RunQueueSteerRequeued`）与 `SharedSteeringRegistrar`（:73，供 `steer_subagent` 发布子 handle），驱动方是 `tinyagents_runtime::turn_driver`（同文件 :21–23 的 `use` 里可见 `RunQueueFeed` / `SteeringFeed` / `SteeringRegistrar`）。
- **正确写法**：#4456 的 **RAII/Drop 语义仍在，但本体与轮询循环都在 vendor**；host 只提供事件 sink 与 steering 注册表两个 seam，不说「包装同名 guard」。

### 5. §「Storage v2」与 §3 表 #9 的 `import/sessions.rs:67`、`plan.rs:127`——**CHANGES 两处都对；错的是本轮正文前稿**

- **CHANGES 原述**：`storage/import/sessions.rs:67`、`storage/layout/plan.rs:127 "imported into the session store"`。
- **实测**：`sessions.rs:67 = let raw = workspace.join("session_raw");` ✅；`plan.rs:127 = ("session_raw", "imported into the session store"),` ✅（`const DELETE` 在 :125）。
- **正确写法**：**CHANGES 无需更正**。反而本轮重写时我自己写偏了两处：`ARCHITECTURE.md` I.6 A 账写成 `import/sessions.rs:66`（:66 是 `SESSIONS_DB` 那行），`JSONL_TRANSCRIPT_GUIDE.md` §8 写成 `plan.rs:126`。**两处已回改完成**（`ARCHITECTURE.md:348` → `:67`；`JSONL_TRANSCRIPT_GUIDE.md:222` → `plan.rs:127`）；`MODULES.md:920` 的 motosan 口径同步按实测重写。

### 6. §「文档地图」/§5.2 的「14 个 `.md`」——**实际 15 个**

- **CHANGES 原述**：目录里 14 个 `.md` = 7 实质文档 + 5 stub + README + `.bak`。
- **实测**：`ls docs/openhuman/*.md | wc -l` = **15**。CHANGES 自己的分解也少了 `CHANGES_2026-12.md` 本身（7+5+1+1 = 14）。
- **正确写法**：**15 个 `.md`** = 7 实质文档 + 5 跳转 stub + README + `ARCHITECTURE.v6.bak.md` + `CHANGES_2026-12.md`。原结论（「五文档」与地图列的 7 项自相矛盾）不受影响。

### 7. §「仍成立」里 `web_chat/schemas.rs:2–3,69` 与 RPC 清单——**引用成立；清单不完整**

- **CHANGES 原述**：namespace `channel / web_chat, web_cancel, web_queue_status, web_queue_clear` 仍在（`web_chat/schemas.rs:2–3,69`）。
- **实测**：`schemas.rs:1–3` 的模块注释确实逐名列出这四项；**:69 = `namespace: "channel",`**（该文件里有 9 处 `"channel"` namespace 字面量，:69 是其中之一）。CHANGES 的引用没问题（本轮我一度怀疑 :69，实测证伪）。
- **不完整之处**：tip 实际注册的 schema 列表在 `schemas.rs:25–29`，除上述四项外还有 **`queue_remove`、`voice_note_store`、`voice_note_read`**；`ops.rs:20–23` 的 re-export 另含 `channel_web_chat_with_attachments` / `channel_web_chat_with_stored_attachments`。补全清单时应写这七个（CHANGES §5.1 第 6 条「tip 新增 `queue_remove`」已在正文落地）。

### 8. `MemoryProtocolMiddleware`——**本轮文档前稿的错误（非 CHANGES 之误），已在 IMPLEMENTATION/MODULES 改正**

- **前稿错述**：把 `MemoryProtocolMiddleware` 写成「host 安装的中间件，host 提供 `memory_protocol_spec()` 工具词表」。
- **实测**：`grep -rn 'MemoryProtocol' crates --include='*.rs'` = **0 命中**；host 的 `crates/openhuman-core/src/agent/tinyagents/` 下没有任何 spec 装配。该中间件**存在于 vendor pin**：`…/middleware/library/memory_protocol.rs`（:33 `MEMORY_PROTOCOL_MARKER = "[memory-protocol]"`、:50 `MemoryProtocolSpec`、:193 `MemoryProtocolTracker`）与 `…/memory_protocol_middleware.rs`。它之所以围绕 `update_memory_md` 说话，是因为 vendor 里那条工具路径还在（pin 处 `crates/tinyagents-harness-tools/src/fs/filesystem/update_memory_md/mod.rs`）——但 host 侧 `update_memory_md` **0 命中**（memory-v2 已退役），所以 vendor 的这套词表在 OpenHuman 里**无人装配**。
- **正确写法**：写「vendor 里有、**tip 的 host 未安装**」，不要写成 host 中间件链的一环，也不要据此给 host 加 spec。IMPLEMENTATION §2.1/§2.2 与 MODULES §7 已按此改写。
