# Pi Extensions：设计、使用与编排深潜

> **版本核验：2026-10-17 / Pi v1.3.0**。本目录当前源码结论固定到官方 tag `71023aec1546d6d677a65669c5665c0927ce0dd0`。旧文中的 `agent/src/harness/`、Lane/registers、`LeafEntry` 和 Prime/第三方生态不能视为 v1.3.0 的 core 实现；具体差异见 [版本核验与纠错](./VERSION_ALIGNMENT.md)。历史示例保留并就地标记，旧行号不作为当前定位依据。

> **2026-10-15 源码校正**：原正文保留；请同时阅读本文末尾新增的当前源码补充和 [全景入口](./PI_SOURCE_DEEP_DIVE_2026.md)。涉及旧 Harness 路径、消息类型、第三方插件版本的描述不能直接视为当前实现。
>
> **版本边界（2026-12-03）**：官方已发布到 **v1.7.0**（tag commit `fb0fe823539f6d04850f6e34748c01f01f212e1f`，2026-11-27）。本页 Part I/II 的 extension 概念、事件表与生命周期仍然成立，但三处已变：**工具参数校验自 v1.5.0 起改由 `@earendil-works/pi-schema` 执行**（I.3.2 的例子照样编译运行，语义不同，见该节注意框）、**codemode 命名空间改由 extension 自己声明 `ToolNamespace`**（III.3，v1.6.0 Breaking）、**Durable `beforeTool` 新增 `{ sleep }` 门禁**（III.5，v1.6.0）。逐版本改动与失效点清单见 [CHANGES_v1.3_to_v1.7.md](./CHANGES_v1.3_to_v1.7.md)。

> 源码：`packages/coding-agent/src/core/extensions/`  
> 官方教程：`packages/coding-agent/docs/extensions.md`  
> 示例：`packages/coding-agent/examples/extensions/`  
> **阅读方式**：先读 **Part I（Extension 基础）**，再读 **Part II（多 Agent / Plan 编排）**  
> 最后更新：2026-08-04

---

## 文档结构

| 部分 | 受众 | 内容 |
|------|------|------|
| **Part I** | 扩展作者、新贡献者 | 是什么、架构、事件、安装、示例、安全 |
| **Part II** | 做编排 / 多 Agent 的开发者 | Subagent、Plan-mode、Template 工作流、设计提炼 |

---

## Part I 目录

- [I.1 是什么？](#i1-是什么)
- [I.2 如何设计（架构）](#i2-如何设计架构)
- [I.3 如何使用](#i3-如何使用)
- [I.4 设计心智模型](#i4-设计心智模型)

## Part II 目录

- [II.1 内核缺什么，扩展补什么](#ii1-内核缺什么扩展补什么)
- [II.2 编排所需的钩子（对照表）](#ii2-编排所需的钩子对照表)
- [II.3 方案 A：Subagent —— 进程隔离多 Agent](#ii3-方案-asubagent--进程隔离多-agent)
- [II.4 方案 B：Plan Mode —— 同进程策略编排](#ii4-方案-bplan-mode--同进程策略编排)
- [II.5 方案 C：Prompt Template 编排工作流](#ii5-方案-cprompt-template-编排工作流)
- [II.6 三种编排模型对比](#ii6-三种编排模型对比)
- [II.7 扩展体系如何支撑编排（设计提炼）](#ii7-扩展体系如何支撑编排设计提炼)
- [II.8 若你要自己做编排：最小配方](#ii8-若你要自己做编排最小配方)
- [II.9 源码与相关文档](#ii9-源码与相关文档)

---

# Part I · Extension 基础

## I.1 是什么？

**Extension（扩展）** 是一个 TypeScript 模块，在 Pi 启动时被加载，通过 **`ExtensionAPI`（约定上叫 `pi`）** 挂到 AgentSession 生命周期上。

它不是子进程，也不是 MCP 服务器，而是 **跑在 Pi 同进程里的插件**：能拦工具、改上下文、注册新工具/命令、画 TUI、写会话状态。

```text
┌─────────────────────────────────────────────────────────┐
│  AgentSession（编排）                                     │
│     ↕ ExtensionRunner.emit(event)                        │
│  ┌─────────────────────────────────────────────────────┐│
│  │ Extension A  Extension B  Extension C  …            ││
│  │  on(tool_call)  registerTool()  registerCommand()   ││
│  └─────────────────────────────────────────────────────┘│
│     ↕                                                    │
│  Agent → runLoop → LLM / Tools                          │
└─────────────────────────────────────────────────────────┘
```

**和 Skills 的区别：**

| | Extension | Skill |
|--|-----------|-------|
| 形态 | `.ts` 代码 | `SKILL.md` 文档（+ 脚本） |
| 执行方 | **Pi 进程**直接跑你的代码 | **模型**读说明后再调工具 |
| 能力 | 拦工具、注册工具、UI、命令 | 工作流提示、按需加载 |
| 权限 | 与 `pi` 同权限（危险） | 间接，靠模型是否听话 |

---

## I.2 如何设计（架构）

### I.2.1 三层组件

| 组件 | 文件 | 职责 |
|------|------|------|
| **Loader** | `extensions/loader.ts` | 发现路径、用 jiti 加载 TS、收集注册表 |
| **Runner** | `extensions/runner.ts` | `emit(event)` 顺序调用 handler、合并返回值 |
| **Types / API** | `extensions/types.ts` | `ExtensionAPI`、事件类型、`ToolDefinition`、`ExtensionContext` |

### I.2.2 设计原则

1. **事件驱动，不直接改 `Agent` 内部**  
   扩展只能通过 `pi.on(...)` 的返回值 / `register*` 影响行为。

2. **顺序链式**  
   同一事件上多个扩展按加载顺序执行；结果按事件契约处理（`tool_call` 的后续 handler 能看到前者对 `event.input` 的原地修改）。

3. **错误隔离**  
   单个扩展抛错 → 上报 → 默认继续（不拖死整个 session）。

4. **模式感知 UI**  
   `ctx.ui` 在 TUI / Print / RPC 下实现不同；Print 模式可能是 no-op。

5. **会话可持久化扩展状态**  
   `pi.appendEntry({ type: "custom", ... })` 写入 JSONL，分支时自动跟着树走。

### I.2.3 扩展能注册什么（能力矩阵）

| API | 作用 |
|-----|------|
| `pi.on(event, handler)` | 订阅生命周期事件 |
| `pi.registerTool(def)` | 给 LLM 新工具（进 tools schema） |
| `pi.registerCommand(name, …)` | 用户 `/command` |
| `pi.registerShortcut(…)` | 快捷键 |
| `pi.registerProvider(…)` | 自定义 LLM Provider |
| `pi.registerFlag(…)` | CLI 标志 |
| `ctx.ui.*` | notify / confirm / select / custom TUI |
| `pi.appendEntry(…)` | 持久化自定义 entry |
| `setActiveTools` / `getActiveTools` | 动态切换活跃工具集（重建 system + tools） |

### I.2.4 事件生命周期

```mermaid
flowchart LR
    SS[session_start] --> IN[input]
    IN --> BAS[before_agent_start]
    BAS --> AS[agent_start]
    AS --> TS[turn_start]
    TS --> CTX[context]
    CTX --> MS[message_*]
    MS --> TC[tool_call]
    TC --> TR[tool_result]
    TR --> TE[turn_end]
    TE --> AE[agent_end]
    AE --> SETTLED[agent_settled]
```

| 事件 | 典型用途 | 可返回 |
|------|----------|--------|
| `input` | 改写用户输入 / 自行处理 | `continue` / `transform` / `handled` |
| `before_agent_start` | 注入消息、改 systemPrompt | `{ messages?, systemPrompt? }` |
| `context` | 每次调 LLM 前改消息列表 | `{ messages? }` |
| `tool_call` | 原地改 `event.input`、拦截；修改后不会重新 schema 校验 | 返回 `{ block?, reason?, terminate? }`，不是 `args` |
| `tool_result` | 改写工具结果 | `{ content?, isError? }` |
| `session_before_compact` | 自定义压缩 | `{ cancel?, compaction? }` |
| `agent_settled` | 收尾、通知 | — |

完整事件表见官方 `packages/coding-agent/docs/extensions.md`。架构总册见 [ARCHITECTURE.md](./ARCHITECTURE.md) Part II §14。

### I.2.5 与核心循环的挂钩点

```text
用户输入
  → ExtensionRunner.emitInput          ← 可短路
  → emitBeforeAgentStart               ← 可改 system / 注入消息
  → Agent.prompt → runLoop
       → transformContext ← emit(context)
       → convertToLlm → StreamFn
       → beforeToolCall ← emit(tool_call)
       → tool.execute
       → afterToolCall ← emit(tool_result)
  → message_end 持久化
  → emit(agent_settled)
```

**设计要点**：扩展 **不能** 改 `runLoop`；编排通过 **工具表面**（LLM 可调）和 **策略表面**（拦工具 / 改消息 / 改活跃工具集）实现。详见 [II.7](#ii7-扩展体系如何支撑编排设计提炼)。

---

## I.3 如何使用

### I.3.1 放哪里

| 路径 | 范围 |
|------|------|
| `~/.pi/agent/extensions/*.ts` | 全局 |
| `~/.pi/agent/extensions/*/index.ts` | 全局（目录） |
| `.pi/extensions/*.ts` | 项目（需信任项目） |
| `pi -e ./my-ext.ts` | 临时测试 |
| Pi Package 的 `extensions/` | `pi install` 安装 |

改完后在交互模式可用 **`/reload`** 热重载（自动发现目录内的扩展）。

### I.3.2 最小例子

`~/.pi/agent/extensions/hello.ts`：

> **下面例子里的 `import { Type } from "typebox"` 与 `parameters: Type.Object({...})` 在 v1.7.0 照样编译、照样运行** —— coding-agent 的 `ToolDefinition` 仍是 `<TParams extends TSchema = TSchema, ...>`，那个字段的注释也还写着 `Parameter schema (TypeBox)`（v1.7.0 `core/extensions/types.ts:605`、`:616`），包也仍直接依赖 `typebox`。但**校验引擎与语义自 v1.5.0 已换**，别按 TypeBox 的行为预期它：
>
> - **谁在校验**：工具参数由 `@earendil-works/pi-schema` 校验 —— `compile(schema, { formats, coerce: true, unresolvedRefs: "reject" })`（v1.7.0 `ai/src/utils/validation.ts:15`），调用点在 agent-core loop（`agent/src/agent-loop.ts:736`）和 Durable 工具任务（`durable/src/harness/tool.ts:532`）。v1.3.0 用的是 `typebox/compile` + `Value`（同文件 v1.3.0 的 1-3 行）。
> - **对工具参数失效的 TypeBox 语义**（官方口径见 v1.7.0 `coding-agent/docs/extensions.md` §「Tool parameter schemas and TypeBox」）：`Type.Refine()` 的 refinement **不会运行**（该拒的参数会被放行，要校验得写进 `execute()`）；codecs（`Type.Codec()`）**不解码**，`execute()` 收到的是 JSON 原值；`Format.Set()` 注册的自定义 format **不检查**（标准 2020-12 格式加 `url`、`json-pointer-uri-fragment` 会检查）；属性名按字面匹配，**不当正则**，且 `additionalProperties` 只作用于未声明的属性；`$ref` 指不到东西时只拒绝该位置的参数。
> - **两个层次要分清**：pi-schema 这个库本身**支持** `{type:"bigint"}` / `{type:"undefined"}`（即 TypeBox 的 `Type.BigInt()` / `Type.Undefined()`，v1.5.1 起按其 `Value.Convert` 规则强转，见 `schema/README.md` §TypeBox schemas 与其 CHANGELOG）；但**工具参数走的是 JSON**，JSON 里没有 bigint/undefined，所以官方明确写着：`Type.BigInt()`、`Type.Undefined()`、`Type.Void()` 用在工具参数上会**拒绝所有实参**。别把「pi-schema 支持 BigInt」读成「工具参数可以用 BigInt」。
> - **类型层面不受影响的**：`String`/`Number`/`Integer`/`Boolean`/`Null`/`Literal`/`Array`/`Object`（含 `Type.Optional`/`Type.Readonly`）/`Union`/`Record`/`Enum`/`Tuple`/`BigInt`/`Undefined`/`Unsafe`/`Unknown`/`Any` 在 pi-schema 的 `Static` 下给出与 TypeBox 相同的静态类型；`Intersect`/`Cyclic`/`Ref` 等 kind 退化为 `unknown`（`schema/README.md:92-96`）。
> - **强转范围扩大**：`coerce: true` 的规则是 TypeBox `Value.Convert` 的超集，且现在**对所有** JSON Schema 生效（过去只对 TypeBox 建的 schema 生效），MCP 工具也吃到：必需 string 上的 `null` → `"null"`、`"3.5"` → 3（integer）、单值包成数组。校验失败的报错文案也换成 pi-schema 的 `- path: message`（pi-ai CHANGELOG [1.5.0]）。
> - **另一处类型边界**：pi-ai 自己的 `Tool` 已从 `Tool<TParameters extends TSchema>` 放宽为 `Tool<TParameters extends object>`（v1.3.0 `ai/src/types.ts:754` → v1.7.0 `:800`），主入口不再 re-export `Type`/`Static`/`TSchema`。coding-agent 的扩展 API 没变，所以本页示例的 `params` 静态类型仍来自 TypeBox 的 `Static`。
> - 换成 pi-schema builder 会改变 schema 序列化出的 JSON，从而改变 Chord contract 的 fingerprint；跨版本对等时要留意。

```typescript
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";

export default function (pi: ExtensionAPI) {
  pi.on("session_start", async (_e, ctx) => {
    ctx.ui.notify("hello extension loaded", "info");
  });

  pi.on("tool_call", async (event, ctx) => {
    if (event.toolName === "bash" && String(event.input.command ?? "").includes("rm -rf")) {
      const ok = await ctx.ui.confirm("危险操作", "允许执行 rm -rf？");
      if (!ok) return { block: true, reason: "用户拒绝" };
    }
  });

  pi.registerTool({
    name: "greet",
    label: "Greet",
    description: "Greet someone by name",
    parameters: Type.Object({
      name: Type.String({ description: "Name to greet" }),
    }),
    async execute(_id, params) {
      return {
        content: [{ type: "text", text: `Hello, ${params.name}!` }],
        details: {},
      };
    },
  });

  pi.registerCommand("hello", {
    description: "Say hello",
    handler: async (args, ctx) => {
      ctx.ui.notify(`Hello ${args || "world"}!`, "info");
    },
  });
}
```

运行：

```bash
pi -e ~/.pi/agent/extensions/hello.ts
# 或放入自动发现目录后直接 pi，再 /hello
```

### I.3.3 常见模式 → 官方示例

| 你想做 | 看示例 |
|--------|--------|
| Todo 列表 | `examples/extensions/todo.ts` |
| Plan 模式 | `examples/extensions/plan-mode/`（深潜 [II.4](#ii4-方案-bplan-mode--同进程策略编排)） |
| 多 Agent 编排 | `examples/extensions/subagent/`（深潜 [II.3](#ii3-方案-asubagent--进程隔离多-agent)） |
| 权限门 | `permission-gate.ts`, `confirm-destructive.ts` |
| 保护路径 | `protected-paths.ts` |
| 自定义压缩 | `custom-compaction.ts` |
| 沙箱 / SSH | `sandbox/`, `ssh.ts`, `gondolin/` |

### I.3.4 安全注意

- 扩展 = **任意代码 + 你的用户权限**  
- 只装信任来源；`pi install` 的 package 同理  
- 项目 `.pi/extensions` 仅在 **信任该项目** 后加载  

---

## I.4 设计心智模型

> Extension = **对 AgentSession 生命周期的 TypeScript 钩子 + 注册表**；  
> 内核保持最小，Plan / MCP / Todo / Subagent 都用同一套钩子「装上去」，而不是写进 `runLoop`。

---

# Part II · 多 Agent / Plan / 编排

> **结论先行**：Pi **内核没有** Subagent、Plan、编排器。  
> 示例用 **同一套 Extension 设计** 把它们装上去——本节解剖 `examples/extensions/subagent` 与 `plan-mode`，反推扩展体系如何支撑「产品级」能力。

## II.1 内核缺什么，扩展补什么

| 能力 | 内核 | 示例扩展如何补 |
|------|------|----------------|
| 多 Agent 并行/串行 | ❌ | `subagent` **工具** + 子进程 `pi --mode json` |
| 独立上下文窗口 | ❌ | 每个子 agent **新进程、新会话**（`--no-session`） |
| Plan / 只读模式 | ❌ | `setActiveTools` + `tool_call` 拦截 bash |
| 工作流预设 | ❌ | Prompt Template 文案驱动「请调 subagent chain」 |
| Todo / 进度 | ❌ | `appendEntry` + UI widget + 消息标记 |

内核只保证：**单 AgentSession + 工具循环 + 扩展钩子**。  
编排 = **在钩子上写策略**，不是第二套 runtime。

---

## II.2 编排所需的钩子（对照表）

> API 与事件总览见 [I.2](#i2-如何设计架构)。下表为 **Subagent** 与 **Plan-mode** 示例中的实际用法对照。

| 原语 | Subagent 用法 | Plan-mode 用法 |
|------|---------------|----------------|
| `registerTool` | 注册 `subagent` 工具 | — |
| `setActiveTools` | — | 关掉 edit/write |
| `on("tool_call")` | — | 拦危险 bash |
| `on("before_agent_start")` | — | 注入 `[PLAN MODE ACTIVE]` |
| `on("context")` | — | 退出 plan 时滤掉旧 plan 上下文 |
| `on("message_end")` | — | 解析 `Plan:` / `[DONE:n]` |
| `appendEntry` | — | 持久化 plan 状态 |
| `ctx.ui` | 确认项目级 agents；渲染子进程进度 | 通知、进度 widget |
| Prompt Template | `/implement` 等驱动调用链 | — |

---

## II.3 方案 A：Subagent —— 进程隔离多 Agent

路径：`packages/coding-agent/examples/extensions/subagent/`

### II.3.1 架构总览

```mermaid
flowchart TB
    subgraph Parent["父进程：当前 pi / AgentSession"]
        LLM1[父模型]
        ST[subagent 工具]
        LLM1 -->|tool_call subagent| ST
        ST -->|toolResult 文本| LLM1
    end

    subgraph Children["子进程：独立 pi"]
        C1["pi --mode json -p --no-session"]
        C2["pi --mode json -p …"]
        C3["…"]
    end

    ST -->|spawn| C1 & C2 & C3
    C1 -->|stdout JSONL 事件| ST
    C2 -->|stdout JSONL 事件| ST
```

**不是**内核里的 `runAgent` 递归（对比 Claude Code）。  
**是**：父 agent 调一个普通工具 → 工具里 `child_process.spawn` 再跑一个完整 `pi`。

### II.3.2 Agent 定义（Markdown，不是 Skill）

`agents/scout.md`：

```yaml
---
name: scout
description: Fast codebase recon …
tools: read, grep, find, ls, bash
model: claude-haiku-4-5
---
You are a scout. Quickly investigate…
（system prompt 正文）
```

`agents.ts` → `discoverAgents(cwd, scope)`：

| 字段 | 用途 |
|------|------|
| `name` / `description` | 出现在 `subagent` 工具描述里，供父模型选型 |
| `tools` | 传给子进程 `--tools read,grep,…` |
| `model` | `--model …` |
| `systemPrompt` | 正文写入临时文件，`--append-system-prompt <file>` |
| `source` | `user`（`~/.pi/agent/agents`）或 `project`（`.pi/agents`） |

默认 **只加载 user 级** agents（安全：项目 md 可诱导任意 bash）。`agentScope: "both"` 时交互确认。

### II.3.3 子进程启动参数（核心）

```typescript
const args = ["--mode", "json", "-p", "--no-session"];
if (agent.model) args.push("--model", agent.model);
if (agent.tools?.length) args.push("--tools", agent.tools.join(","));
if (agent.systemPrompt.trim()) {
  // 写临时文件
  args.push("--append-system-prompt", tmpPromptPath);
}
args.push(`Task: ${task}`);

spawn(piCommand, args, { cwd, stdio: ["ignore", "pipe", "pipe"] });
```

| 参数 | 含义 |
|------|------|
| `--mode json` | 子进程 stdout 打 JSON 事件流（给父工具解析） |
| `-p` / print | 非 TUI，跑完退出 |
| `--no-session` | **不写父会话 JSONL** → 上下文隔离 |
| `--tools` | 限制子 agent 工具面（scout 无 write） |
| `--append-system-prompt` | 注入角色提示（不替换整个默认 system，而是追加） |
| 末尾字符串 | 当作用户任务（print 模式消息） |

`getPiInvocation()`：优先复用当前 `node/bun` + 脚本路径，否则回退 `pi` 二进制。

### II.3.4 三种编排模式（工具参数）

父模型调用同一个 `subagent` 工具，三种互斥参数：

| 模式 | 参数 | 行为 |
|------|------|------|
| **Single** | `{ agent, task }` | 一个子进程 |
| **Parallel** | `{ tasks: [{agent,task},…] }` | 最多 8 任务，并发上限 4 |
| **Chain** | `{ chain: [{agent, task},…] }` | 顺序执行；`task` 里 `{previous}` 替换为上一步最终输出 |

Chain 示例语义：

```text
scout → planner（task 含 {previous}）→ worker（再含 {previous}）
```

这就是 **无图引擎的线性编排**：状态 = 上一步 stdout 解析出的最终文本。

### II.3.5 父进程如何消费子进程

1. 读 stdout 行 → `JSON.parse`  
2. 关注 `message_end` 事件，累积 messages / usage  
3. `onUpdate` 把部分结果推给 TUI（折叠视图：工具调用预览 + turns/tokens）  
4. `AbortSignal` → `proc.kill`（Ctrl+C 可传到子进程）  
5. 返回给父模型的 `toolResult`：最终输出文本（并行时每任务 cap 50KB）

```mermaid
sequenceDiagram
    participant P as 父 LLM
    participant T as subagent tool
    participant C as 子 pi 进程

    P->>T: tool_call { chain: [...] }
    loop 每步
        T->>C: spawn pi --mode json …
        C-->>T: JSONL message_end…
        T-->>P: onUpdate 流式细节
        T->>T: previous = finalOutput
    end
    T-->>P: toolResult 汇总文本
    P->>P: 继续主会话
```

### II.3.6 隔离边界（设计意图）

| 维度 | 行为 |
|------|------|
| 上下文 | 全新进程，无父 messages |
| 会话文件 | `--no-session`，不污染父 JSONL |
| 工具 | 子 agent frontmatter 限制 |
| 模型 | 可更便宜（scout → haiku） |
| cwd | 可覆盖（单任务 `cwd`） |
| 失败 | exitCode / stderr 回传父模型 |

**代价**：冷启动、无共享 KV cache、IPC 是文本而非共享内存。

### II.3.7 与「内核嵌套 Agent」对比

| | Pi 示例 Subagent | Claude Code 式 runAgent |
|--|------------------|-------------------------|
| 实现位置 | Extension 工具 | 运行时一等公民 |
| 隔离 | OS 进程 | 同进程隔离上下文 |
| 通信 | JSONL stdout | 内存消息 / task-notification |
| 扩展性 | 换 spawn 策略即可 | 改内核 |

Pi 哲学：**编排策略属于应用层扩展，不属于 harness 内核。**

---

## II.4 方案 B：Plan Mode —— 同进程策略编排

路径：`packages/coding-agent/examples/extensions/plan-mode/`

### II.4.1 两种阶段 = 两种策略配置

```mermaid
stateDiagram-v2
    [*] --> Normal
    Normal --> Plan: slash-plan or Ctrl-Alt-P
    Plan --> Execute: confirm and parse Plan block
    Execute --> Normal: done or toggle again
    Plan --> Normal: close plan mode
```

| 阶段 | 工具集 | bash | 注入上下文 |
|------|--------|------|------------|
| **Plan** | 去掉 edit/write；保留 read/bash/grep/find/ls… | allowlist 只读 | `[PLAN MODE ACTIVE]…` |
| **Execute** | 恢复全工具 | 正常 | 执行说明 + `[DONE:n]` 约定 |
| **Normal** | 默认 | 正常 | `context` 事件滤掉残留 plan 消息 |

### II.4.2 用到的扩展钩子（逐步）

**① 切换工具面（策略编排核心）**

```typescript
pi.setActiveTools(getPlanModeTools(...));  // 禁用 edit/write
// …
pi.setActiveTools(toolsBeforePlanMode);    // 恢复
```

`setActiveTools` → AgentSession 重建 system + `agent.state.tools`。  
**同一 Agent、同一会话**，只改「能调什么」。

**② 拦工具（二次闸门）**

```typescript
pi.on("tool_call", async (event) => {
  if (!planModeEnabled || event.toolName !== "bash") return;
  if (!isSafeCommand(command))
    return { block: true, reason: "Plan mode: …" };
});
```

即使模型幻觉出 `rm`，也被扩展挡掉。

**③ 注入行为规范（before_agent_start）**

返回 `message: { customType: "plan-mode-context", content: "[PLAN MODE ACTIVE]\n…" }`  
→ 变成进上下文的 custom → convertToLlm 成 user 消息。  
告诉模型：只读、用 questionnaire、输出 `Plan:` 编号列表。

**④ 清洗历史（context）**

退出 plan 后，从本轮 LLM 上下文 **过滤** 含 `[PLAN MODE ACTIVE]` / `plan-mode-context` 的消息，避免模式泄漏。

**⑤ 解析模型输出（message_end）**

- 从 assistant 文本抽 `Plan:\n1. …` → todos  
- 执行阶段认 `[DONE:n]` → 勾选 → 更新 widget  
- UI：`ctx.ui.setWidget("plan-todos", …)` / `setStatus`

**⑥ 持久化（appendEntry）**

```typescript
pi.appendEntry("plan-mode", { enabled, todos, executing, toolsBeforePlanMode });
```

写入 JSONL `custom` entry → resume 会话可恢复 plan 状态（扩展在 session_start 重建内存）。

### II.4.3 Plan 编排的本质

```text
不是多 Agent，而是：
  同一 Agent
  + 动态工具策略（setActiveTools）
  + 工具拦截（tool_call）
  + 提示注入（before_agent_start）
  + 输出协议（Plan: / [DONE:n]）
  + UI 与会话状态
```

这是 **策略机叠在 Extension 上**，不是进程编排。

---

## II.5 方案 C：Prompt Template 编排工作流

`subagent/prompts/implement.md`：

```markdown
---
description: scout → planner → worker
---
Use the subagent tool with the chain parameter…
1. scout …
2. planner … {previous}
3. worker … {previous}
```

用户输入 `/implement add Redis caching`：

1. `expandPromptTemplate` 把模板展开成 **user 消息**  
2. 父模型读到「请用 subagent chain…」  
3. 模型调用 `subagent` 工具  

**编排逻辑在自然语言里**，执行引擎仍是 Extension 工具。  
Template = 工作流 UI/快捷方式；Tool = 执行器。

```mermaid
flowchart LR
    U["/implement …"] --> TPL[Prompt Template 展开]
    TPL --> PARENT[父 LLM]
    PARENT --> TOOL[subagent tool]
    TOOL --> CHAIN[spawn 链]
```

---

## II.6 三种编排模型对比

| | Subagent 进程链 | Plan 策略机 | Template 驱动 |
|--|-----------------|-------------|---------------|
| 隔离 | 强（新进程） | 无（同会话） | 取决于被调工具 |
| 实现 | registerTool + spawn | setActiveTools + hooks | prompts/*.md |
| 状态传递 | `{previous}` 文本 | 同 messages + todos | 文案引导 |
| 适用 | 侦察/规划/实现分角色 | 安全只读→再改代码 | 一键工作流 |
| 成本 | 多次冷启动 | 低 | 低 |

可组合：`/implement`（Template）→ `subagent` chain（进程）← Plan 管主会话是否只读。

---

## II.7 扩展体系如何支撑编排（设计提炼）

### II.7.1 扩展提供的「编排积木」

| 积木 | API | 编排含义 |
|------|-----|----------|
| **工具表面** | `registerTool` | 把「启动子世界」暴露给 LLM |
| **工具闸门** | `on("tool_call")` | 策略拒绝/改参 |
| **工具目录** | `setActiveTools` | 动态能力剖面 |
| **提示注入** | `before_agent_start` / `context` | 模式说明、清洗历史 |
| **输出协议** | `message_end` 解析 | 从自然语言抽结构化状态 |
| **持久状态** | `appendEntry` | 跨 resume |
| **人机确认** | `ctx.ui.confirm` | 信任边界 |
| **可观测** | `onUpdate` + 自定义 render | 子进程流式 UI |
| **入口糖** | Command / Shortcut / Flag / Template | 用户如何切入编排 |

### II.7.2 为什么不进内核？

官方 Philosophy：子 agent / plan「有很多做法」。  
示例证明：**扩展表面足够表达** 进程编排与策略编排，内核保持：

- 单循环 `runLoop`  
- 单会话树  
- 通用钩子  

换隔离模型（线程内嵌套 Agent、远程 worker）只需换 Extension，不必 fork Pi。

### II.7.3 与 Skills 的协作关系

```text
Skill          → 教模型「怎么做一件专业事」（读说明书）
Prompt Template→ 教模型「调哪个编排工具、什么顺序」
Extension Tool → 真正执行编排（spawn / 改工具集）
Extension Hook → 强制策略（拦 bash、注入模式）
```

四层叠在一起才是完整「产品工作流」；**内核只提供后两者的挂钩点 + Skill/Template 加载器**。

---

## II.8 若你要自己做编排：最小配方

### 进程型多 Agent（抄 subagent）

1. `registerTool("my_crew", …)`  
2. `spawn("pi", ["--mode","json","-p","--no-session", …])`  
3. 解析 JSONL → `toolResult`  
4. 用 frontmatter md 定义角色  

### 同会话 Plan（抄 plan-mode）

1. `setActiveTools` 切换剖面  
2. `on("tool_call")` 二次过滤  
3. `before_agent_start` 注入模式文案  
4. `message_end` 解析协议标记  
5. `appendEntry` 持久化  

### 工作流入口

1. 写 `prompts/foo.md` 描述调用顺序  
2. 用户 `/foo` → 模型调你的工具  

---

## II.9 源码与相关文档

| 主题 | 路径 |
|------|------|
| Subagent 扩展 | `examples/extensions/subagent/index.ts` |
| Agent 发现 | `examples/extensions/subagent/agents.ts` |
| 角色定义 | `examples/extensions/subagent/agents/*.md` |
| 工作流模板 | `examples/extensions/subagent/prompts/*.md` |
| Plan 扩展 | `examples/extensions/plan-mode/index.ts` |
| Extension 源码 | `packages/coding-agent/src/core/extensions/` |
| Skill 流程 | [SKILLS_LIFECYCLE.md](./SKILLS_LIFECYCLE.md) |
| 运行时 prompt | [RUNTIME_PROMPT.md](./RUNTIME_PROMPT.md) |
| 架构总册 | [ARCHITECTURE.md](./ARCHITECTURE.md) Part I §I.9、Part II §14 |
| 官方长文 | `packages/coding-agent/docs/extensions.md` |

---

## 一句话

> Pi 的「多 Agent / 编排 / Plan」= **Extension 工具与钩子的应用模式**：  
> **Subagent** 用子进程换隔离上下文；**Plan** 用工具集+拦截换安全策略；**Template** 用自然语言把两者串成工作流——三者都建立在同一套 Extension 设计上，而不是第二套内核。


---

## Part III · 当前源码补充：扩展宿主、嵌套调用与实际安全边界

### III.1 coding-agent 和 Durable 的扩展契约不同

| 维度 | coding-agent ExtensionAPI | Durable Extension |
|---|---|---|
| 宿主 | ResourceLoader + ExtensionRunner + AgentSession | Registry + phase snapshot + Harness |
| 注入 | commands、tools、events、UI、providers、MCP servers 等 | tools、sections、tasks、hooks、wrappers |
| 控制边界 | Agent loop request/turn/settle 和产品事件 | Task phase 与 durable commit |
| 生命周期 | 加载、reload、会话切换、shutdown | Registry 更新、定义版本、phase 重解析 |

不能拿 coding-agent `pi.on()` 的调用例子解释 Durable `hook(task, handlers)`：两边可以共享设计理念，但 API、状态保存和恢复约束不同。

### III.2 内置扩展的完整位置

[`src/extensions/index.ts`](https://github.com/earendil-works/pi/blob/v1.3.0/packages/coding-agent/src/extensions/index.ts) 注册四个 built-in extensions：

- `llama.cpp`：本地 Provider 与模型/交互 UI 集成；
- `codemode`：沙箱脚本执行和嵌套工具调用；
- `tool-search`：工具检索与按需激活；
- `mcp`：Server 连接、OAuth、tools/resources 与 UI。

后三者 `replaceable: true`，第三方接管同名能力时不是两份实现必然同时工作。这也是旧“第三方 MCP adapter 是唯一接入方式”需要校正的地方：**当前源码已经有内置 MCP 客户端与 extension**。

### III.3 “能调用”与“模型可见”分开

工具 exposure 类型是 `direct | model-only | codemode | deferred | hidden`。不要只看注册了多少工具就估算每次模型请求 schema 有多大。

```mermaid
flowchart LR
  REG[注册工具] --> CALLABLE[可执行集合]
  REG --> EXP[exposure policy]
  EXP --> MODEL[模型本轮声明集合]
  EXP --> SEARCH[deferred/codemode 检索]
  SEARCH --> ACTIVE[setActiveTools]
  ACTIVE --> SYS[下一轮 SystemMessage tool delta]
```

内置 tool-search 使用 BM25 检索工具名称、description、schema 字段和 namespace；激活经 active tool set 更新，历史中的 tool changes 使 tree/resume/fork 能重放该分支的选择。具体 exposure 的筛选以 `_getCallableTools()`、tool-search 与 Code Mode 集成代码为准。

**namespace 的来源在 v1.6.0 变了：不再是「工具名字的前缀」，而是 extension 自己声明。** 工具定义上挂 `namespace?: ToolNamespace`（v1.7.0 `core/extensions/types.ts:638`；接口定义 `:560`，该接口自 v1.5.0 就在 `:554`）：

```typescript
/** A group of related tools, such as the tools of one MCP server. Codemode tools list them together. */
export interface ToolNamespace {
  name: string;                 // 例如 mcp__docs
  aliases?: readonly string[];  // codemode 的 describeNamespace() 与 searchTools() 的 namespace 选项可按别名查
  description?: string;         // 在模型可见的工具清单里随该组出现一次
  instructions?: string;        // 更长的用法说明；不进清单，由 describeNamespace() 这类工具按需返回
}
```

读取方是 `ToolLoadout.getNamespace(name)`（`:586`；`extensions/codemode/tool.ts:384` 用它给工具分组）。对应地，durable 侧的 **`CodemodeNamespace`、它的 `prefix`、`namespaceOf()` 与 `CodemodeToolOptions.namespaces` 在 v1.6.0 已移除且无回退**（durable CHANGELOG [1.6.0]；v1.5.1 的 `durable/src/codemode/describe.ts` 里还有，v1.6.0 起 `packages/durable/src/codemode` 里 0 命中）——凡是按「工具名前缀推断命名空间」写的旧说法都不成立。官方迁移：把 `namespaces: [{name, description, prefix}]` 挪进带来这些工具的 extension，写成 `namespace: {name, description, instructions?}`；`namespacesOf(extensions)`（`@earendil-works/pi-durable/codemode`）反向把工具名映射到命名空间。`ToolExposure` 的取值本身没变（v1.3.0 与 v1.7.0 都是同一组）。

### III.4 Nested tool 不能绕开 hook

CLI `ctx.executeTool()` 经 `NestedToolCallTracker` 和 agent-core `runToolCall()`，仍有参数校验、before/after hooks。`runToolCall()` 自己不发事件、不追加消息，宿主 tracker 才组织 nested events、usage 和父结果记录。

Durable 的对应能力则以 nested ToolTask + `NestedCallDoc` 保存 receipt；可恢复语义见 [BACKEND_RUNTIME.md §6](./BACKEND_RUNTIME.md#6-工具副作用不能许诺恰好一次)。

### III.5 Hook 返回值必须按层区分

- agent-core `beforeToolCall`：`block`、`reason`、`terminate`；不提供任意工具结果替换/参数重写的返回契约。
- coding-agent `tool_call`：返回值同样没有 `args`；但 `event.input` 可原地修改，后续 handler 可见，且**不会再次校验**。这与工具的 `prepareArguments` 及 Durable 的“改参后再校验”不同。
- Durable `beforeTool`：v1.3.0 只能返回 `arguments`（替换调用参数，之后再次校验）或 `block`（v1.3.0 `harness/types.ts:780-784`）；**v1.6.0 起还接受 `{ sleep: GateSleep }`**，`GateSleep = { until?, signals? }`（v1.7.0 `harness/types.ts:1183`、`:1200`）。链上第一个 `block` 或 `sleep` 生效，hook 抛异常等同 block。`sleep` 在**写入执行意图之前**把这次调用 park 住：每次唤醒、每次 registry 变更都会**重跑整个 `call` phase**，所以门禁要在唤醒后用 `api.readSignal()` 读它等的那个 key，再决定放行 / block / 换新 key 继续睡；违反 park 规则的 sleep 让这次调用以 `invalid_park` 结束。另外别混：工具自身 `execute()` 返回的 park 是另一种形态——v1.6.0 是 `{sleep:{...}} | {wait:{...}}`，**v1.6.1 起改成 tagged union `{kind:"sleep"|"wait"}`**（`harness/types.ts:265-279`）。
- `afterToolCall`（agent-core / coding-agent 路径）：字段级替换，不是 deep merge；content 改了却未同步 structuredContent 时，旧 structuredContent 会移除，防止两种输出不一致。
- Durable 的 `afterTool` **不是同一件事**：v1.5.0 起它在**该工具任务写出的每一条结果**上运行，包括 Harness 自己写的错误结果，用 diagnostic code 区分：工具没解析（`tool_unavailable`）、参数非法（`invalid_arguments`，此时 `call.arguments` 是模型原始发送内容）、被 block（`blocked`），以及从部分输出重建的 `interrupted`、`restart_limit`、`aborted`/`abandoned`（注释见 v1.7.0 `harness/types.ts:1202-1213`）。被切断超过 `settings.restartLimit` 次之后 hooks 不再运行（它们可能就是反复被切断的原因），调度器留给 abort handler 的最后一次尝试（上限减一）里也不跑。见 CHANGES §4 F28。
- `turn_end` 和 `agent_settled` 不等同：一个低层 run 结束后还可能 retry/compaction/新增排队消息，产品 settled 是更后面的边界。

源码：[`extensions/types.ts`](https://github.com/earendil-works/pi/blob/v1.3.0/packages/coding-agent/src/core/extensions/types.ts)、[`nested-tool-calls.ts`](https://github.com/earendil-works/pi/blob/v1.3.0/packages/coding-agent/src/core/nested-tool-calls.ts)、[`agent-loop.ts`](https://github.com/earendil-works/pi/blob/v1.3.0/packages/agent/src/agent-loop.ts)、[`durable/define.ts`](https://github.com/earendil-works/pi/blob/v1.3.0/packages/durable/src/harness/define.ts)。

### III.6 项目信任不等于 OS 权限审批

当前 Pi 会判断是否加载 `.pi` 项目 settings/MCP/extensions/skills/prompts/themes/System 文件；trust 是配置来源信任，不是默认限制 bash/read/network 的沙箱。第三方扩展、容器和宿主才可能进一步实现权限边界。不要把 hook 存在解释为默认已经配置了权限拦截。
