# OpenCode Archify 图解

> 质量档 `showcase` · 语言 `zh-CN` · **原稿引用的流水线文档 `../../ARCHIFY_DIAGRAM_PROGRAM.md` 在本仓不存在**（已核查），所以 `.html` 目前**无法再生产**：只能手改 `.json` 规格，HTML 需重生成。  
> **源码基线**：opencode `b6eedbdcc2`（`vscode-v1.0.1-19`，核查 2026-12-03）

| 规格 | HTML | 类型 | 说明 | JSON 规格状态 |
|------|------|------|------|----------------|
| `opencode-runtime-stack.architecture.json` | [stack](./opencode-runtime-stack.architecture.html) | architecture | 分层总览 | **已改**（`Session.prompt` / `session_inbox` / `Tool.snapshot` / instruction baseline） |
| `opencode-e2e-prompt.sequence.json` | [e2e](./opencode-e2e-prompt.sequence.html) | sequence | 标准 Prompt 端到端 | **已改**（participant `Tool.snapshot`；card 用 `drain`/`runStep`） |
| `opencode-cold-start.workflow.json` | [cold-start](./opencode-cold-start.workflow.html) | workflow | Session 冷启动 | **已改**（`ContextEpoch` → `instruction baseline`） |
| `opencode-dual-loop.workflow.json` | [dual-loop](./opencode-dual-loop.workflow.html) | workflow | 外环 / 内环 Drain | **已改**（`Epoch.prepare` → `prepareContext`；`promote`） |
| `opencode-queue-steer.workflow.json` | [queue-steer](./opencode-queue-steer.workflow.html) | workflow | session_inbox 队列与 steer | **已改**（lane 与 card 的 `session_input` → `session_inbox`） |
| `opencode-compaction.workflow.json` | [compaction](./opencode-compaction.workflow.html) | workflow | Compaction 压缩 | **已改**（`新 Epoch` → `compaction 边界`；card 用 `keepID`）**注**：节点链仍是「token 检查 → 超 buffer → LLM 摘要 → History cutoff → 续跑」，未画 `precompute` / `compactNatively` / `TRANSCRIPT_LEVELS`，需重排 |
| `opencode-session-lifecycle.lifecycle.json` | [lifecycle](./opencode-session-lifecycle.lifecycle.html) | lifecycle | Created → Idle ↔ Draining | 无失效术语 |
| `opencode-tool-pipeline.dataflow.json` | [tool-pipeline](./opencode-tool-pipeline.dataflow.html) | dataflow | `Tool.snapshot` 管线 | **已改**（title 与 `materialize` → `Tool.snapshot`） |
| `opencode-multi-agent.architecture.json` | [multi-agent](./opencode-multi-agent.architecture.html) | architecture | 多 Agent 与子 Session | 无失效术语；**注**：未画「子 Agent 一律后台 + `<background-result>` 回投」，需重排 |

**共 9 张** showcase HTML（每张含 visual-check sidecar）。

**待重生成清单（HTML 里仍嵌着旧术语）**

`.html` 把标签写进了 SVG（`data-node-label`、`aria-label`、`<title>`、`<text>`、card `<li>`），标签长度变化会影响布局，因此**没有**手改 HTML。改完 JSON 后，下面这些 HTML 与其 sidecar（记录了 HTML 的 `sha256`）都需要用生成程序重跑：

| HTML | 残留旧标签处数（grep 计数） |
|------|------------------------------|
| `opencode-queue-steer.workflow.html` | 20 |
| `opencode-runtime-stack.architecture.html` | 13 |
| `opencode-dual-loop.workflow.html` | 9 |
| `opencode-tool-pipeline.dataflow.html` | 8 |
| `opencode-compaction.workflow.html` | 5 |
| `opencode-e2e-prompt.sequence.html` | 5 |
| `opencode-cold-start.workflow.html` | 4 |
| `opencode-multi-agent.architecture.html` | 0（内容待重排，见上表注） |
| `opencode-session-lifecycle.lifecycle.html` | 0 |

另有 `opencode-runtime-stack.html`（706956 B，与 `opencode-runtime-stack.architecture.html` 同名同尺寸的**重复产物**，README 原本未列出）也含同样的旧标签，同样待重生成或删除。
