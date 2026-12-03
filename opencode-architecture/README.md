# OpenCode 架构文档索引

> **源码基线**：opencode `b6eedbdcc2`（`vscode-v1.0.1-19`，核查 2026-12-03）

本目录描述 **anomalyco/opencode**（`deepagents/opencode/`）的 V2 Session 内核。避免在一份 9000+ 行合并稿里来回翻页：按任务选入口。

## 推荐阅读顺序

| 顺序 | 文档 | 适合 |
|------|------|------|
| 1 | [ARCHITECTURE.md](./ARCHITECTURE.md) **§0–§16** | 运行时主线：admit → Drain → Step、instruction baseline、Tool、持久化 |
| 2 | [AGENT_AND_MULTI_AGENT.md](./AGENT_AND_MULTI_AGENT.md) | **Agent 抽象**、build/plan、主子 session、`subagent`、与社区插件边界 |
| 3 | [PLUGINS.md](./PLUGINS.md) | **Core 内置插件表（可再生成）** + 生态插件说明 |
| 4 | [diagrams/README.md](./diagrams/README.md) | Archify 交互图（**多数需重生成**，见该文件状态列） |
| 5 | [CHANGES_2026-12.md](./CHANGES_2026-12.md) | **文档失效点对照**（基线 `ee0e614221` 2026-10-08 → tip `b6eedbdcc2` 2026-12-02）；改上面三篇前先读 |

## `ARCHITECTURE.md` 体例说明（重要）

`ARCHITECTURE.md` 由多份历史文档 **拼接** 而成：

| 区块 | 行号区间（约） | 状态 |
|------|----------------|------|
| 导读 + **总控篇** | 文首 → 第一个 `# 分卷原文：…` 之前（当前约 1–1858） | **主 spine**：已按基线 `b6eedbdcc2` **就地重写**，优先读 §0–§16、§17–§30 |
| `分卷原文：ARCHITECTURE_PART1/2` … | 各 `# 分卷原文：…` 标题起 | **存档**：与 spine 重复，**且符号层已失效**（见下），只作检索 |
| `分卷原文：multi-agent.md` | 已替换为短链接 | 完整内容见 [AGENT_AND_MULTI_AGENT.md](./AGENT_AND_MULTI_AGENT.md) |

**时间锚点只有一个：基线 commit `b6eedbdcc2`。** 早先版本这里写的是「专题 MD 已按 2026-03 源码校对」——那句话当时就不成立：

- spine 的**符号层**（`runTurnAttempt` / `ContextEpoch` / `ToolRegistry` / `session_input` / `promoteSteers` / `promoteNextQueued` / `EventV2`）来自 2026-06～07 的读取，**在基线之前**（`20260804233008_loose_psylocke.ts` 已 DROP `session_input` 与 `session_context_epoch`）就已经不存在；
- spine 与专题 MD 的**包层与工具层锚点**（`packages/opencode/src/…`、`@opencode-ai/*` scope、`tool/task.ts`、`plan_exit`、`bash.ts`）来自 2026-03 的 `packages/opencode`，而该包已在 `44b6938b2a`（2026-07-20「removed packages/opencode」）删除，`llm` 包也在 `bb15b16499`（2026-07-15）改名 `ai`。

所以旧稿的失效**不是「分卷原文过时、专题 MD 可信」**这一种形状，而是**两层同时过期**。现在 spine 与三篇专题 MD 已按基线重写，锚点体例改为 **`文件路径::符号`（相对 `opencode/`），不写行号**——行号随上游漂移，符号名才是可校验的锚。**尚未**按基线清理的是 `# 分卷原文：…` 之后的存档正文：读它们之前先对照下表与 [CHANGES_2026-12.md](./CHANGES_2026-12.md) §3。

## 术语对照（旧词 → 现行）

| 旧词（旧稿） | 现行（基线 `b6eedbdcc2`） | 锚点 |
|---|---|---|
| `runTurnAttempt` | `runStep` / `SessionStep.attempt` | `packages/core/src/session/runner/llm.ts::runStep`、`runner/step.ts::attempt` |
| `ContextEpoch` / Epoch prepare | instruction baseline + `Position`（`Fresh` / `Continue{step}` / `BetweenTurns`） | `session/instruction-state.ts::{prepare,epochStart,advanceEpoch}`、`session/runner/index.ts::Position` |
| `ToolRegistry.materialize` | `Tool.snapshot(policy, options)` + `editor.add/namespace` | `packages/core/src/tool.ts::{Interface.snapshot,Editor}`、`session/context.ts::select` |
| `session_input` 表 / `promoted_seq` | `session_inbox` 表（`delivery` / `wake_on_restart` / `enqueued_seq`）；消费即 **删行** | `session/sql.ts::SessionInboxTable`、`session/inbox.ts::projectDelivered` |
| `promoteSteers` / `promoteNextQueued` | 纯函数 `plan(pending, reach)` + `SessionInbox.promote` | `session/inbox.ts::{plan,boundary,promote}` |
| `abort` | `interrupt` | `session/session.ts::interrupt`、`server/src/handlers/session.ts`（`session.interrupt`） |
| `EventV2` | `SessionEvent`（schema 定义）+ `Bus.project` | `packages/schema/src/session-event.ts::{DurableDefinitions}`、`core/src/bus.ts` |
| `AgentV2` / `AgentV2.Service` | `Agent.Info` + `Agent` registry（`get/resolve/select/list`） | `packages/schema/src/agent.ts::Info`、`core/src/agent.ts` |
| `session.next.agent.switched` | `session.agent.selected` | `packages/schema/src/session-event.ts::AgentSelected` |
| `task` 工具 / `subagent_type` / `task_id` | `subagent` 工具（参数 `agent`、`sessionID`；**一律后台**） | `core/src/tool/plugin/subagent.ts`、`session/execution/subagent-report.ts` |
| `plan_enter` / `plan_exit` / `plan.create` | `opencode.plan` Profile + 路径白名单 + `instructions.selected/unselected` | `core/src/plugin/plan.ts` |
| `@opencode-ai/*` scope | `@opencode/*` | `package.json::workspaces` |
| `packages/opencode/src/**`（V1 宿主） | 已删除（`44b6938b2a`）；V1 兼容层在 `core/src/v1/` | `core/src/v1/` |
| `packages/llm` | `packages/ai`（`bb15b16499`） | `packages/ai/` |
| `bash.ts` / `process.ts` | `tool/plugin/shell.ts`（改名 `5ae93092aa`）+ `process-daemon`/`pty` | `core/src/tool/plugin/shell.ts` |

## 源码根路径

| 包 | 路径 | 职责 |
|----|------|------|
| Core | `opencode/packages/core/src/` | Session、Event、Tool、Agent、SQLite、Plugin、MCP |
| Schema | `opencode/packages/schema/src/` | `Agent.Info`、`SessionEvent`、config 契约 |
| AI | `opencode/packages/ai/src/` | Provider route / 适配 / usage / 错误（原 `llm`） |
| Server / Protocol / Client / SDK | `opencode/packages/{server,protocol,client,sdk}/src/` | HTTP API、契约、生成客户端、in-process host |
| Plugin API | `opencode/packages/plugin/src/` | Effect / Promise / TUI / GUI 插件契约 |
| Rust CLI | `opencode/packages/cli-rs/` | `opencode-native`（未发布）；`plugin`/`serve` 等仍转发 TS CLI |

（旧行 `App 宿主 packages/opencode/src/ … task / plan_exit 工具` 已删除：该包不存在，两个工具也不存在。）

## 其他文件

| 文件 | 说明 |
|------|------|
| `multi-agent.md` | 若存在则为旧稿；以 `AGENT_AND_MULTI_AGENT.md` 为准 |
| `OpenCode 完整内核架构全量文档…md` | 对话复盘整编，不维护 |
| `OhMyOpenAgent.md` | 社区插件说明，非 Core |
