# 术语表（先读这个）

> 白话解释 doc-sn 里会出现的名词。遇生词就回这里查。  
> **顶层封装边界（谁拥有什么）**先读 [00-顶层设计与实体边界.md](./00-顶层设计与实体边界.md)，不要只靠本表背词。  
> **词条锚点写法**：`文件::符号名`（行号只作辅助，会漂）。全部对上游 `475cd3e87`（`v0.2.20-49`）实测。

---

## 产品与入口

| 名词 | 白话意思 |
|------|----------|
| **PenguinHarness** | Prism-Shadow 的开源「Agent 构建平台」：精简内置工具（**7 个** factory，`packages/core/src/environment/tools/registry.ts::BUILTIN_TOOL_FACTORIES`）+ 文件型 Skill + **插件包**。CLI `penguin`，Web 默认 `http://127.0.0.1:7364`（`packages/core/src/internal/ports.ts::DEFAULT_SERVER_PORT`）。 |
| **`penguin`** | 命令行入口。命令是**贡献**出来的，不是一张硬编码清单：CLI 自有命令走 `packages/cli/src/commands/*.ts::CliCommandsModule.commands`（`auth` `chat` `exec` `plugin` `run` `server` `session` `update` `version` `web`），资源类命令由 **server 包**贡献（`config` `agent` `project` `schedule` `cost`，见 `packages/server/src/cli/commands/config.ts`；`org` 见 `packages/server/src/cli/company.ts`）。`server status` / `server stop` / `server.reset-admin-password` 是 `server` 的子命令。**`config` 不在 `packages/cli` 下**——它在 server 包。插件也能贡献命令，但**由构建固定、CLI 运行时不加载插件代码**（`packages/cli/src/cli-modules.ts`「The CLI never loads plugin code at runtime」；RFC `rfcs/PRFC-0024-cli-modules.zh.md`）。 |
| **PENGUIN_HOME** | 数据根。`packages/core/src/state/paths.ts::resolveRoot`：优先 `PENGUIN_HOME`，否则 `~/.penguin/data`（Windows 走 `installedWindowsDataLocation()`）。Project 一律是 `<root>/projects/<projectId>/`（`paths.ts::PROJECTS_DIR_NAME`）。 |
| **Human 边界** | 不是一个接口类，就是 `session.run(...)` 这一进一出：`run(newMessages, opts?) → AsyncGenerator<AmspRecord, RunCutoff \| null>`（`packages/core/src/session.ts::run`）。CLI / Server / SDK 都是不同的 Human。`interfaces/index.ts` 的文件头把这句写死了：「Hence no Human interface is defined here」。 |

---

## 协议与循环

| 名词 | 白话意思 |
|------|----------|
| **AMSP** | Agent Message Stream Protocol。协议名，包名 `@prismshadow/amsp`（`packages/amsp/`）。RFC：`rfcs/PRFC-0018-amsp.zh.md`。改名前的旧词 `OmniMessage` 已不存在（`c45a56cd3` #1304）。 |
| **AmspRecord** | 统一消息信封：`timestamp` + `type` + `payload`（+ 可选 `origin` 子会话链）。流出去的、Trace 里存的、引擎内部传的，**同一种东西**。`packages/amsp/src/records/types.ts::AmspRecord`。 |
| **AmspRecordType** | 外层三类：`"session_meta" \| "model_msg" \| "event_msg"`。`records/types.ts::AmspRecordType`。 |
| **AmspPayload** | payload 的联合类型：`SessionMetaPayload \| ModelPayload \| EventPayload`。`records/types.ts::AmspPayload`。 |
| **ContextEngine / context_engine** | ReAct 编排内核：调 LLM → 审批 → 跑工具 → 再调 LLM，直到没有 tool_call。`packages/core/src/engine/context-engine.ts::ContextEngine`。 |
| **Task** | 一次 `Session.run` 调用：里面可有多轮 Request；`goal` 插件的 stop hook 说 `continue` 时，**同一次调用**里再开一个 Task（`session.ts::run` 文件头）。 |
| **Request / Turn** | 一次对模型的调用（`context-engine.ts::runTurn`）。一轮可产生多个 tool_call。 |
| **MergeQueue** | 一轮里把「LLM 流 + 多个工具输出流」合成一条 yield 序列。已搬出引擎：`packages/core/src/internal/merge-queue.ts::MergeQueue`（同一个 pump 也服务首次 bootstrap 与压缩后的开上下文）。 |
| **steer** | 运行中插话：塞进 `[user_steering]`，随下一 Request 输入送达；没有 Inbox。`session.ts::steer` → `context-engine.ts::steer`。 |
| **carry-over** | 中断/失败后，把该补的输入带进下次 run。`context-engine.ts::buildCarryOver` / `flattenCarryOver`。 |
| **StopReason** | **四值**，不是六值：`"completed" \| "aborted" \| "retryable" \| "fatal"`（`records/types.ts::StopReason`）。旧文档的 `failed\|timeout\|malformed\|auth` 已不存在——它们被折进 `retryable`/`fatal`，具体原因走 `error_code` / `error_message`。 |
| **RunCutoff** | Task **为什么提前结束**：`"abort" \| "llm_failure" \| "compaction_failure" \| "max_turns"`（`packages/core/src/interfaces/shared.ts::RunCutoff`）。是 `Session.run` 的 return value，不是流上的事件。 |
| **hooks** | core 的三个固定挂点：`stop`（每次 Task 后）、`pre_tool_use`（每个 tool_call 审批前）、`user_prompt`（Prompt 展开）。`packages/core/src/hooks/index.ts` 文件头；「hooks run in core and nowhere else」。插件的 hook 包装在 `agent_state/hooks/<plugin>/hooks.json`，以子进程跑。 |

---

## 三接口

| 名词 | 白话意思 |
|------|----------|
| **LLMInterface** | 模型侧端口，只有一个方法：`streamGenerate(parameters): AsyncGenerator<AmspRecord, LLMOutcome>`。`packages/core/src/interfaces/llm.ts::LLMInterface`。 |
| **EnvironmentInterface** | 工具侧端口：`listTools` / `executeTool`（+ `toolPermission`）。`packages/core/src/interfaces/environment.ts::EnvironmentInterface`。 |
| **ApproveFn** | 每个完整 tool_call 一次的答案，**三值**：`allow \| deny \| forbidden`（`@prismshadow/amsp/records::ApprovalDecision`）。但 `forbidden` **永远不是宿主的回答**：`Session.run` 把注入的回调先用 Project 命令策略包一层（`session.ts::run` + `internal/command-policy.ts::withCommandPolicy`），`deny` 规则命中直接 `forbidden`，`ask` 规则命中带 `context.reason` 强制问人（`interfaces/shared.ts::ApproveFn` / `ApprovalContext` / `ApprovalReason`）。 |
| **MMSP** | `@prismshadow/mmsp`：厂商协议网关（core 依赖 `^0.5.12`，`packages/core/package.json`）。旧名 `@prismshadow/agenthub` 已不再是任何包的依赖（`290aa75f5` #917）。 |
| **UniMessage / UniEvent** | MMSP 那一侧的词汇：`GenerativeModel` 把同 role 的一批 AmspRecord 合成**一条** `UniMessage`（`llm/generative-model.ts::mergeRecordsToUniMessage`），把流式 `UniEvent` 译回 AmspRecord（`generative-model.ts::EventTranslator`）。类型定义在外部包 `@prismshadow/mmsp` 里——本仓只做类型引用（`generative-model.ts` 的 import），**其内部形状未验证**。 |
| **(provider, model_id)** | 模型身份恒为二元组，禁止拼接猜测。半个引用直接抛错：`agent.ts::createSession`。 |

---

## 状态与扩展

| 名词 | 白话意思 |
|------|----------|
| **Session** | 同一 Agent + Workspace 下的连续对话上下文；可多次 `run`。`packages/core/src/session.ts::Session`。 |
| **Trace** | 追加式 JSONL；**恢复 Session 的唯一事实来源**。路径约定 `<tracesDir>/<yyyy-mm-dd>/<sessionId>_<index3>.jsonl`（`trace/writer.ts` 文件头）。 |
| **Agent State** | `agent_state/`：`system_config.yaml`、`AGENTS.md`、`skills/`、`hooks/`、`workbenches/`、vault。路径见 `state/paths.ts::agentStateDir`。 |
| **Project** | 项目层：`.project_config.toml`（模型表 + 凭据，0600）。`state/paths.ts::projectConfigPath`。 |
| **Workspace** | Session 创建时定的工作目录（`agent.ts::CreateSessionOptions.workspaceDir`；未指定则建临时目录）。文件工具相对它操作。 |
| **Skill / SKILL.md** | 文件型能力扩展：目录 + frontmatter + 正文。系统提示只注入**元数据**（`state/agent-state.ts::skillMetadataSection`），正文由模型自己 `read_file`。**没有专用 skill 工具**（`agent-state.ts` 初始化注释）。29 个 SKILL.md 在 **`plugins/`** 下；`packages/skills`（`@prismshadow/skills`）**不是**内容库，是 SKILL.md 的**解析/校验器**（package.json description 自述，parser vendored from vercel-labs/skills），包内 0 个 SKILL.md。 |
| **Plugin（插件）** | **确有插件机制**——旧说法已作废。插件 = npm 包（`package.json` 只带 npm 自己的字段）+ 生成的 `ifaces.json`，经**数据槽**贡献 `cards / skills / hooks / mcpServers / workbenches / features / deps`（`packages/core/src/plugin/contributions.ts::LIBRARY_SLOTS`）。仓库根 `plugins/` 下 21 个插件包。官方中英文档 `packages/docs/content/plugins.{en,zh}.md`；RFC `rfcs/PRFC-0003-plugin.zh.md`。**插件不能换 loop**（见 00 §5）。 |
| **Workbench（工作台）** | 插件可贡献的界面应用，装在 `agent_state/workbenches/<id>/`（`state/paths.ts::workbenchesDir`）；一律 iframe 渲染。领域词汇在 `library/workbench/src/workbench.ts::WorkbenchInfo`；RFC `rfcs/PRFC-0020-agent-workbench.zh.md`。旧文档完全没有这一层。 |
| **Machine（机器）** | 「装在哪台机器」这一轴：ssh 机群的安装/连接/隧道。领域包 `library/machine`（`@prismshadow/penguin-library-machine`），路由 `library/machine/src/routes.ts`，表 `machine` / `machines` / `machine_project`（`library/db/src/schema.ts`），server 侧 `packages/server/src/machines/`。 |
| **Vault** | 密钥文件（`.vault.toml`），权限宜 0600。`state/paths.ts::agentVaultPath`。 |
| **Goal / GOAL.json** | **不是 core 的外环**：是 `goal` 插件的 **stop hook**。目标文件是 `GOAL.json`（不是 `GOAL.yaml`），在 Session scratchpad 里（`plugins/goal/hooks/lib.mjs::GOAL_FILE`）。每轮 Task 结束后 hook 读 Trace 决定 `continue`/`stop`；服务端把 hook 事件映射成 `goal_round` / `goal_finished`（`packages/server/src/runtime/goal-events.ts`、`session-manager.ts::startGoal`）。没装插件 → **409 `goal_plugin_not_installed`**（`packages/server/src/runtime/goal-plugin.ts::goalPluginNotInstalled`）。 |
| **Subagent** | `run_subagent` 派生的子会话；深度上限 1（`agent.ts::MAX_SUBAGENT_DEPTH`）。 |
| **Compaction** | 上下文压缩：`summarize` 或 `discard`；成功后可换新 LLM 对象并切 Trace 文件（`context-engine.ts::summarizeContext` / `discardContext` / `rotate`）。carry-over 与拒图各有独立模块：`engine/compaction-carry.ts`、`engine/rejected-images.ts`。 |
| **MCP** | 外挂工具服务器；首次 `listTools` 时连接（`environment/mcp/`）。插件也能贡献 MCP server。 |

---

## 六层运行模型

```text
Project → Agent → Workspace → Session → Task → Request
```

记不清时：上面管「装在哪、谁定义行为」，下面管「这一次怎么跑」。

> **注意**：这六层是「一次运行」的轴，**不含机器**。现行源码另有一层 Machine（`library/machine`、schema 的 `machines` / `machine_project` 表、`packages/server/src/machines/`），管「Agent/Session/terminal/browser 跑在哪台机器上」。把六层当全集会漏掉这一层——本节保留原图（它仍是运行层的正确分解），Machine 单独见上面的词条。

---

## 一张对照：「用户发一句话」经过哪些词

```text
Human: session.run(records, { approve, signal })
  → Session.ensureReady（首次：装工具 / MCP / LLM）
  → ContextEngine.run → runToCompletion
       → runTurn: LLM.streamGenerate（内部合成一条 UniMessage）
       → pre_tool_use hook → approve（allow/deny；命令策略可给 forbidden）
       → Environment.executeTool（并行），MergeQueue 合流 yield AmspRecord
       → 无 tool_call 且无插话 → Task 结束；return RunCutoff | null
       → stop hook（goal 插件在这里决定要不要再来一轮）
  → 同时 Writer 追加 Trace
  → CLI/Web 渲染流
```

读正文时若再遇生词，先回本表。
