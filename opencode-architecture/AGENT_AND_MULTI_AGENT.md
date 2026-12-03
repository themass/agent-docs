# Agent 抽象与多 Agent（build / plan / task）

> **源码基线**：opencode `b6eedbdcc2`（`vscode-v1.0.1-19`，核查 2026-12-03）  
> **源码锚点（符号式；少量行号均为基线实测）**：`packages/schema/src/agent.ts::Info` · `packages/core/src/agent.ts` · `packages/core/src/plugin/agent.ts` · `packages/core/src/plugin/plan.ts` · `packages/core/src/config/plugin/agent.ts` · `packages/core/src/tool/plugin/subagent.ts`  
> **标题里的 `task` 是旧稿名**：`task` 工具、`packages/opencode/src/tool/task.ts` 在 tip 与基线均 0 命中；现行同位符号是 **`subagent`**。旧版「分卷原文：multi-agent.md」已废弃；下文按基线 V2 实现整理。

---

## 1. 一句话：Agent 不是「另一个进程里的 LLM」

OpenCode 只有 **一套 Session 执行引擎**（Drain → `runStep`/`SessionStep.attempt` → `Tool.snapshot`）。所谓 Agent 是 **同一引擎上的配置切片**：

```text
Agent Profile = id + name + mode + system/instructions + permissions + model/steps
                    ↓
   SessionContext.select → agents.select(session.agent)
                    ↓
   Permission.Policy.fromRules(agent.permissions) → Tool.snapshot(policy, options)  → 可见工具集
                    ↓
   runStep → SessionStep.attempt → llm.stream(...)                                  → 同一 Step 管线
```

**不是** MetaGPT 里独立 Role 对象，也 **没有** 单独的 `ManagerAgent` 类。切换 Agent 不换引擎，只换「下一次 Step 用哪套 system/instructions、哪些工具、哪些权限」。

---

## 2. Agent 包含哪些「实体」？

### 2.1 契约层：`AgentV2.Info`（Schema）

> 标题里的 `AgentV2` 是旧稿名：`AgentV2` 符号 0 命中。现行是 `Agent`（`packages/schema/src/agent.ts` 导出命名空间，`core/src/agent.ts` re-export）。

现行字段（摘自 `packages/schema/src/agent.ts::Info`，与 tip 逐字对照）：

```ts
export const Info = Schema.Struct({
  id: ID,
  name: Name,
  model: Model.Ref.pipe(optional),
  request: Provider.Request,
  system: Schema.String.pipe(optional),
  /**
   * Added to the default prompt while the agent is selected, without replacing it like `system`. A string is
   * introduced as this agent's instructions, and core tells the model when they stop applying. `{ selected, unselected }`
   * sends both texts exactly as written: `selected` while the agent is selected, `unselected` once when the session
   * switches away.
   */
  instructions: Schema.Union([Schema.String, Schema.Struct({ selected: Schema.String, unselected: Schema.String })]).pipe(optional),
  description: Schema.String.pipe(optional),
  mode: Schema.Literals(["subagent", "primary", "all"]),
  hidden: Schema.Boolean,
  color: Color.pipe(optional),
  steps: PositiveInt.pipe(optional),
  permissions: Permission.Ruleset,
}).annotate({ identifier: "Agent.Info" })
```

| 字段 | 含义 |
|------|------|
| `id` | 稳定标识，如 `build`、`plan`、`explore` |
| `name` | 显示名（**新增字段**，旧稿没有）；`Agent.Info.default(id)` 兜底为 id 本身 |
| `mode` | `primary`：可作会话主 Agent；`subagent`：只能被 `subagent` 工具选用；`all`：配置默认 |
| `system` | 替换默认系统提示（`explore`/`title`/`summary` 有专用 PROMPT） |
| `instructions` | **追加**而非替换：字符串 = 该 Agent 的指令引入；`{selected, unselected}` = 选中时发 `selected`、切走时发一次 `unselected`（Plan 模式机制核心） |
| `permissions` | **Ruleset**：决定工具是否进入 `Tool.snapshot`、执行前是否 `ask` |
| `steps` | 可选，限制该 Agent 连续 Step 上限（到达后注入 `MAX_STEPS_PROMPT` + `toolChoice:"none"`） |
| `hidden` | UI 不展示（`compaction`、`title`、`summary`） |

未选中时的兜底 Profile 见 `Agent.Info.default(id)`：`mode:"primary"`、`action:"*"` allow、`read *.env` ask。

### 2.2 运行时注册表：`AgentV2.Service`

> 现行导出是 `Agent.Service`（`packages/core/src/agent.ts`，tag **`@opencode/Agent`**，Location 级节点 `makeLocationNode`）。

```ts
export const defaultID = ID.make("build")

type Data = {
  agents: Map<ID, Types.DeepMutable<Info>>
  default?: ID
}

export type Editor = {
  list: () => readonly Types.DeepMutable<Info>[]
  get: (id: ID) => Types.DeepMutable<Info> | undefined
  default: (id: ID | undefined) => void
  update: (id: ID, fn: (agent: Types.DeepMutable<Info>) => void) => void
  remove: (id: ID) => void
}

export interface Interface extends State.Transformable<Editor> {
  readonly get: (id: ID) => Effect.Effect<Info | undefined>
  readonly resolve: (id?: ID | string) => Effect.Effect<Info | undefined>
  readonly select: (id?: ID) => Effect.Effect<Selection>
  readonly list: () => Effect.Effect<Info[]>
}
```

- 旧稿写的 `default()` 与 `all()` **已不存在**（0 命中）：默认值改由模块常量 `defaultID` + 内部 `selectedDefault(data)` 提供；全量清单是 `list()`。
- **Location 级** 内存表（随 Config / Plugin `transform` 刷新，变更广播 `Agent.Event.Updated`）。
- `select(id?)`：有 id 用该 id（`Selection = {id, info}`，info 可能 `undefined`）；无 id 走 `selectedDefault`。
- `selectable()`（文件内私有函数，**不是** API）：`mode !== "subagent" && !hidden` 才能当默认主 Agent；`selectedDefault` 依次尝试 `data.default` → `defaultID`(`build`) → 第一个 selectable。
- `editor.update(id, fn)` 若 id 不存在会先 `Info.default(id)` 建骨架，所以插件只 push 差异。

### 2.3 会话上挂的是「当前 Agent id」，不是 Execution 里的 Map

`session_v2` 表列（`packages/core/src/session/sql.ts::SessionTable`，表名 **`"session_v2"`**）：

```ts
    revert: text({ mode: "json" }).$type<Session.Revert | RevertV1>(),
    permission: text({ mode: "json" }).$type<Permission.Ruleset>(),
    agent: text().$type<Agent.ID>(),
    model: text({ mode: "json" }).$type<{
      id: string
      providerID: string
      variant?: string
    }>(),
```

切换 Agent → 发 `SessionEvent.AgentSelected`（wire type **`session.agent.selected`**）→ Projector 写回 `session_v2.agent`（`session/projector.ts` 的 `case SessionEvent.AgentSelected.type`）。旧稿的 `session.next.agent.switched` / `SessionEvent.AgentSwitched` 在 tip 与基线均 0 命中。

`Session.switchAgent` 只做两件事：若已有值相同则 no-op；否则 publish 事件（不直接写库）：

```ts
  const switchAgent = Effect.fn("Session.switchAgent")(function* (
    sessionID: SessionSchema.ID,
    input: { agent: Agent.ID },
  ) => {
    const session = yield* get(sessionID)
    // Without a stored agent the Session runs as its Location's default, which its last step records.
    const current =
      session.agent ?? (yield* store.lastAssistantAfter({ sessionID }).pipe(Effect.orElseSucceed(() => undefined)))?.agent
    if (current === input.agent) return
    yield* bus.publish(SessionEvent.AgentSelected, { sessionID, agent: input.agent, previous: session.agent })
  })
```

下一次 Step 才读库装配（`session/runner/llm.ts::prepareContext` → `session/context.ts::select`）：

```ts
    const select = Effect.fn("SessionContext.select")(function* (session: SessionSchema.Info) {
      const agents = yield* Agent.Service
      const registry = yield* Tool.Service
      ...
      const selection = yield* agents.select(session.agent)
      const policy = Permission.Policy.fromRules(selection.info?.permissions ?? [])
      ...
      const tools = yield* registry.snapshot(policy, { ... })
```

（旧稿片段里的 `SessionContextEpoch.initialize(...)` 与 `tools.materialize(...)` 都不存在。）

### 2.4 Agent 包含哪些「动作」？

| 动作 | 谁触发 | 效果 |
|------|--------|------|
| **注册 / 合并 Profile** | 内置 `opencode.agent`、`opencode.plan`、`opencode.config.agent` | `ctx.agent.transform(editor => editor.update(id, …))` |
| **选择 Agent** | API / TUI / `subagent` 续跑切换 | `SessionEvent.AgentSelected` → 写 `session_v2.agent` |
| **装配工具集** | 每次 `prepareContext` | `Tool.snapshot(policy, options)`（旧名 `materialize` 已无） |
| **权限门** | 工具执行前 | `Permission` action（含 `subagent`、`shell`、`edit`、`question`…） |
| **子 Session 委派** | `subagent` 工具 | `sessions.create({ parentID, title: description, agent: agent.id, model })` |

**不存在**（tip 与基线均 0 命中）：`agent_create` / `agent_list` / `agent_switch` 这类 **Core 工具**。TUI 里的 agent 切换是客户端快捷键 + `session.switchAgent`，不是工具。

---

## 3. 内置 Agent 从哪来？

两层叠加（都通过同一个 registry 的 `transform`）：

1. **`packages/core/src/plugin/agent.ts`**（插件 id **`opencode.agent`**，共 119 行）— 种子化 `build`(=`Agent.defaultID`) / `general` / `explore` / `compaction` / `title` / `summary` 的 `name`、`description`、`system`、`permissions`。**该文件里没有 `plan` 块**（旧稿说它在 `plugin/agent.ts:133-149` —— 该文件只有 119 行）。
2. **`packages/core/src/plugin/plan.ts`**（插件 id **`opencode.plan`**）— 单独补 `plan` Profile 与越界 edit 的错误改写。
3. **`packages/core/src/config/plugin/agent.ts`**（插件 id **`opencode.config.agent`**，共 195 行；旧 id `config-agent` 0 命中）— 扫描配置目录 markdown，解析 frontmatter 合并进同一注册表。

```ts
const legacySources = [
  { pattern: "{agent,agents}/**/*.md", primary: false },
  { pattern: "{mode,modes}/*.md", primary: true },
] as const
// Keep in sync with the legacySources patterns and the name-strip regex in decode.
const sourceDirectories = ["agent", "agents", "mode", "modes"] as const
```

该插件还负责 V1 兼容：`ConfigAgentV1.Info` + `ConfigMigrateV1`（`nativeKeys = ["permissions","request","system","disabled"]` 用来判定文件是 V2 还是 V1 写法）。

`packages/opencode/src/agent/agent.ts` 的 V1 风格定义 **已随包删除**（`44b6938b2a`「removed packages/opencode」）；V1 兼容层现在只在 **`packages/core/src/v1/`**（如 `v1/config/migrate.ts:31` 把旧权限 action `task` 映射成 `subagent`）。

### 3.1 内置 Profile 对照表

| id | mode | 用户可见 | 职责摘要 | 锚点 |
|----|------|----------|----------|------|
| `build` | primary | 是 | 默认实现 Agent（`Agent.defaultID`）；额外 allow `question` | `plugin/agent.ts::Plugin`（`editor.update(Agent.defaultID, …)`） |
| `plan` | primary | 是 | 规划：`edit *` deny，仅允许 `<global.home>/.opencode/plan/*`；`instructions.selected/unselected` | `plugin/plan.ts::Plugin` |
| `general` | subagent | 否（作 worker） | 通用子任务；deny `question`、deny `subagent`（不能再往下生） | `plugin/agent.ts` |
| `explore` | subagent | 否 | 只读搜索：先 `action:"*"` deny，再白名单 `shell/grep/glob/webfetch/websearch/read`（shell 须只读，见 `PROMPT_EXPLORE`） | `plugin/agent.ts` |
| `compaction` | primary | hidden | 压缩摘要专用 | `plugin/agent.ts` |
| `title` / `summary` | primary | hidden | 会话标题 / PR 式摘要；权限 `action:"*"` deny | `plugin/agent.ts` |

`plan` Profile 全文（`packages/core/src/plugin/plan.ts`，带注释）：

```ts
const selected = (directory: string) => `You are in Plan mode. Discuss the plan with the user directly in the conversation. Do not create or update plan files unless the user explicitly asks you to; when they do, write them only in:
${directory}

Do not modify any other files or ask a subagent to do so.

You remain in Plan mode until the user switches agents. If the user asks you to implement changes, do not do so. Tell them they need to switch agents.`

const unselected = `You are no longer the Plan agent, so you are NO LONGER in Plan mode. ...`

export const Plugin = define({
  id: "opencode.plan",
  effect: Effect.fn(function* (ctx) {
    const global = yield* Global.Service
    const directory = path.join(global.home, ".opencode", "plan")   // 注意：单数 plan，全局 home
    yield* ctx.agent.transform((editor) => {
      editor.update(plan, (item) => {
        item.name = Agent.Name.make("Plan")
        item.description = "Read-only agent for exploring the codebase and planning work before implementation."
        item.mode = "primary"
        item.instructions = { selected: selected(directory), unselected }
        item.permissions.push({ action: "question", resource: "*", effect: "allow" })
        item.permissions.push({ action: "edit", resource: "*", effect: "deny" })
        item.permissions.push({ action: "edit", resource: path.join(directory, "*"), effect: "allow" })
      })
    })

    yield* ctx.tool.hook("execute.after", (event) => {
      if (event.agent !== plan) return Effect.void
      if (event.status !== "error") return Effect.void
      if (event.tool !== "edit" && event.tool !== "write" && event.tool !== "patch") return Effect.void
      if (!(event.error.error instanceof Permission.BlockedError)) return Effect.void
      event.error = new ToolFailure({
        message: `Cannot use ${event.tool} to modify files outside the Plan directory: ${directory}`,
      })
      return Effect.void
    })
  }),
})
```

旧稿表里说的 `.opencode/plans/*.md`（仓库内、复数）与 `Global.Path.data/plans` 已不存在：现行只有 **`~/.opencode/plan/*`**（单数，全局 home）。

---

## 4. 三种「多 Agent」语义（不要混）

```mermaid
flowchart TB
  subgraph same_session["同 Session（一条 SQLite 历史）"]
    SW["session.switchAgent\nbuild ↔ plan ↔ …"]
    SW --> EVT["SessionEvent.AgentSelected\n→ session_v2.agent"]
    EVT --> TURN["下一次 runStep\n新 system/instructions + 工具快照"]
  end
  subgraph child_session["子 Session（parent_id 指向父）"]
    SUB["primary 调 subagent 工具"]
    SUB --> CHILD["create({parentID, agent, model})"]
    CHILD --> JOB["SubagentJob → Job(background: true)"]
    JOB --> DRAIN2["独立 Drain / 历史"]
    DRAIN2 --> REPORT["SubagentReport → inbox.admit\n<background-result kind=\"subagent\">"]
  end
```

| 机制 | 隔离级别 | 典型入口 |
|------|----------|----------|
| **A. Agent 切换** | 同 Session、同 Drain、历史连续 | TUI 选 Agent、API `session.switchAgent` |
| **B. `subagent` 委派** | **新 Session**（`session_v2.parent_id`），消息隔离 | `subagent` 工具，参数 `agent=explore|general`（不是 `subagent_type`） |
| **C. Plan 模式** | 仍是 **A**，只是 active Profile = `plan` | 用户选 Plan Agent；**无** `plan_enter` 权限流（0 命中） |

**没有「父阻塞等子」这条路径**：B 一律后台（见 §6）。

---

## 5. Plan Agent：不是什么

| 误解（旧文档） | 事实（基线源码） |
|----------------|------------------|
| `plan_enter` / `plan_exit` 是内置 tool 名 | **两者 0 命中**（tip 与基线）。Plan 的进入/退出就是 §2.3 的 Agent 切换；`plugin/plan.ts` 的 `instructions.unselected` 明确写「You remain in Plan mode until the user switches agents」 |
| `Tool.define("plan_exit")` 在 `packages/opencode/src/tool/plan.ts` | 该包与文件都已删除；现行插件 API 是 `editor.add({name, input, output, execute})`（`tool.ts::Editor.add`），不是 `Tool.define` |
| `plan.create` / `plan.update` 一等工具 | **无** 这套 Core 工具。计划落在 **`~/.opencode/plan/` 的 markdown** + 对话内容，靠 `plan` 的 `edit` 白名单写 |
| 切到 plan 立刻换 prompt | 切换在 **安全边界** 后生效：`plan(pending, reach)` 只在 `Boundary.Control/Promote` 处换 `Position`，当前 Step settle 后下一次 `prepareContext` 才 `agents.select(plan)` |
| Plan 是第三个引擎 | Plan = **`plan` Profile**（`instructions.selected/unselected`）+ 路径白名单 + 越界错误的 `execute.after` 改写 |
| 「deny 所有 edit 所以不能写任何文件」 | 允许写 `~/.opencode/plan/*`；被 `Permission.BlockedError` 拦下的 edit/write/patch 会被改写成给模型可读的 `ToolFailure` 文案（引导用户切 Agent） |

---

## 6. `task` 工具：主子 Agent（子 Session）

> 标题里的 `task` 是旧稿名。现行实现：`packages/core/src/tool/plugin/subagent.ts`（`export const name = "subagent"`，插件 id **`opencode.tool.subagent`**）。旧稿引用的 `packages/opencode/src/tool/task.ts`、`subagent_type`、`task_id`、`OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS` 全部 0 命中。

要点（对照源码）：

```ts
export const description = [
  "Spawns an agent in a child session to work on the specified task.",
  'Subagents always run in the background: the call returns immediately with a sessionID, and you receive a `<background-result kind="subagent">` message each time the child goes idle, including after later work.',
  "Keep working on non-overlapping tasks, or briefly tell the user what you launched and end your response. Do not sleep, poll, or proactively check on the child's progress.",
  "New child sessions start with fresh context, so include all relevant context and instructions when you don't pass a sessionID.",
  "Pass the returned sessionID to continue that specific child conversation. A follow-up to a running child joins its current run.",
].join("\n")
```

深度门（`session/subagent-depth.ts::reached`）与建子会话：

```ts
  const limit = Config.latest(yield* config.entries(), "experimental")?.subagent_depth ?? 1
  let current = parent
  for (let depth = 0; depth < limit; depth++) {
    if (!current.parentID) return undefined
    current = yield* sessions.get(current.parentID)
  }
  return limit
```

```ts
              const child =
                existing ??
                (yield* sessions.create({
                  parentID: context.sessionID,
                  title: input.description,
                  agent: agent.id,
                  model,
                }) /* … */)
```

| 项 | 规则 |
|----|------|
| 可委派类型 | `agents.resolve(input.agent)` 必须存在，且 `agent.mode !== "primary"`（primary 直接 `ToolFailure`） |
| 深度 | `experimental.subagent_depth`（`packages/schema/src/config/experimental.ts`，默认 **1**）；**顶层** `subagent_depth` 被 `config/normalize.ts` 判为不支持 |
| 权限 | `permission.assert({ action: "subagent", resources: [agent.id], … })`；`general`/`explore` 自身 `action:"subagent"` deny，防止再往下生 |
| 后台模式 | **无条件后台**：不需要任何实验开关；立刻返回 `{sessionID, status:"running", output}` |
| 续跑 | 复用 **`sessionID`**（不是 `task_id`）；对运行中的子 Session 再次调用会 join 其当前 run；换 `agent` 会 `sessions.switchAgent`，换 `model` 会 `sessions.switchModel` |
| 结果回投 | `session/subagent-job.ts::start` → `Job`（`type:"subagent"`, `background:true`, `recovery`）→ `session/execution/subagent-report.ts::deliverReport` → `inbox.admit`；文本由 `session/background-result.ts::render` 包成 `<background-result kind="subagent">…</background-result>` |
| 工具描述动态化 | `ctx.session.hook("context"/"compaction"/"generate")` 把可用 subagent 列表拼进工具 description（按当前 Agent 权限过滤） |
| 崩溃恢复 | `Job.recovery = {kind:"subagent", parentSessionID, childSessionID, agent, description}`；server shutdown 只 interrupt job，**不**取消子 Session，下次启动可 resume |

因此旧稿的「父 Session **阻塞等待** 子 Session 完成（前台模式），结果以 `<task>...</task>` 文本回到父对话」在基线 **不成立**：没有前台模式，也没有 `<task>` 包装。

---

## 7. 与社区插件的边界

| | Core | 插件（如 oh-my-opencode、handoff） |
|--|------|-------------------------------------|
| 子会话 | `subagent` 工具 + `session_v2.parent_id` + `Job`（**已一律后台**） | 可包装/并行/增强通知，但要自己处理与 `SubagentJob` 的重复 |
| 编排 | 无总线；Code Mode `agent()`/`llm()` 可在脚本内 fan-out | 自定义命令、额外 Agent 定义 |
| Plan | `opencode.plan` Profile + `~/.opencode/plan/` | Plannotator、micode、conductor 等 **工作流** |

列表见 [PLUGINS.md](./PLUGINS.md)（内置表可再生成；生态表非仓内、非官方维护）。

---

## 8. 阅读顺序（源码）

1. `packages/schema/src/agent.ts` — `Agent.Info` 数据结构与 `Info.default`  
2. `packages/core/src/agent.ts` — registry（`get/resolve/select/list` + `Editor` + `defaultID`）  
3. `packages/core/src/plugin/agent.ts` — 内置 Profile 种子  
4. `packages/core/src/plugin/plan.ts` — Plan Profile + 越界改写  
5. `packages/core/src/config/plugin/agent.ts` — md 扩展与 V1 兼容  
6. `packages/core/src/session/context.ts::select` — `agents.select` + `Permission.Policy.fromRules` + `Tool.snapshot`  
7. `packages/core/src/tool/plugin/subagent.ts` — 子 Session 委派  
8. `packages/core/src/session/{subagent-job.ts, subagent-depth.ts, execution/subagent-report.ts, background-result.ts}` — 后台与回投  

返回总览：[ARCHITECTURE.md §11](./ARCHITECTURE.md) · [README](./README.md)
