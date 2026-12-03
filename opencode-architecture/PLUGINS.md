# OpenCode 插件：内置 vs 官方生态

> **源码基线**：opencode `b6eedbdcc2`（`vscode-v1.0.1-19`，核查 2026-12-03）  
> **安装与配置**： [opencode.ai — Plugins](https://opencode.ai/v2/docs/plugins) · `opencode.json(c)` 的 `plugins` 数组（`packages/schema/src/config.ts::plugins`）  
> **CLI**：`opencode plugin list [--builtin]` / `add` / `check` / `update` / `remove`（`packages/cli/src/commands/commands.ts`）  
> **社区目录**（非官方维护）： [awesome-opencode](https://github.com/awesome-opencode/awesome-opencode) · [opencode.cafe](https://opencode.cafe)

---

## 1. 两类「插件」不要混谈

| 种类 | 是什么 | 典型 id / 包名 |
|------|--------|----------------|
| **Core 内置插件** | 随 `packages/core` 启动，写在 `plugin/internal.ts` 的注册表里；用 `define({ id, effect })`（Effect 版）或 `{ id, effect }`（无 define 的对象形式，如 `opencode.tool.subagent`）注册，改 Config / Agent / Provider / Tool | `opencode.agent`、`opencode.config.agent`、`opencode.models.dev`、`opencode.tool.*`… |
| **用户安装的 package / 本地插件** | 写在 `opencode.json` 的 `plugins`（Git URL / 包名 target），或仓库与全局的 `.opencode/plugin(s)/*.{ts,js}` | 由用户自选；仓内唯一一方示例见 §3 |

要点：

- **内置插件默认不出现在 `opencode plugin list` 里**：列表 handler 过滤 `plugin.source.type !== "builtin"`，加 `--builtin` 才显示（`packages/cli/src/commands/handlers/plugin/list.ts`；内置项的 source 兜底是 `{ type: "builtin" }`，见 `packages/core/src/plugin.ts`）。
- **`opencode plugin check`**（`commands.ts` 里 `Spec.make("check", …)`）检查 package plugin 是否有更新，`update` 才落地；旧稿只写了 `list/add/update/remove`。
- **Rust 侧同名子命令是转发**：`packages/cli-rs`（binary **`opencode-native`**，`crates/cli/Cargo.toml`；README 明确「does not ship yet」）在 `crates/cli/src/args.rs` 里定义 `plugin list [--builtin] / add / check / update / remove / types`，注释写明「`upgrade`, `uninstall`, `plugin`, and `serve` run the TypeScript CLI」，实际执行转发给 TS CLI（可用 `OPENCODE_TS_BIN` 指定）。`plugin types` 会写 `opencode-plugin.d.ts` 与 `psychoscript.d.ts`（script plugin 的类型），这一项 **只存在于 Rust 侧参数表**。
- 加载链路（旧稿的 `config/plugin/external.ts` 与 id `config-plugin` **都不存在**）：`config/plugin/source.ts`（发现与增删操作）→ `plugin/module.ts`（把 target 解析成 `{ type: "package" | "local" }` 并加载）→ `plugin/host.ts` + `plugin/supervisor.ts`（宿主与隔离/重启）→ 目录约定见 `plugin/source-directory.ts::names = ["plugin","plugins"]`。

---

## 2. Core 内置插件（源码登记）

路径：`opencode/packages/core/src/plugin/`、`packages/core/src/config/plugin/`、`packages/core/src/tool/plugin/`、`packages/core/src/provider/`。

**这张表不是手抄的**，用下面命令重新生成（tip `b6eedbdcc2` 实测 **97** 个；基线 `ee0e614221` 为 **82** 个）：

```bash
cd opencode
grep -rhoE 'id: "opencode\.[a-z0-9._-]+"' --include='*.ts' packages/core/src | sort -u
```

分组计数（同一条命令接 `| awk -F. '{print $2}' | sort | uniq -c`）：`provider` 31、`tool` 23、`config` 19、`websearch` 5、`tools` 3、`vcs` 2、`prompt` 2、`mcp` 2、其余各 1（`agent`、`command`、`plan`、`skill`、`models`、`warming`、`wellknown`、`fork-notice`、`goal`、`home-memory`）。

窗口内（基线 → tip）变化：新增 18（`config.session-search`、`fork-notice`、`goal`、`home-memory`、`mcp.skill`、`provider.google-ai-plan`、`provider.openai-context-caps`、`tool.{artifact,automation,cd,codemode-agents,image-generate,machine,session-interrupt,session-search,todo,video-generate}`、`tools.mcp-events`），删除 3（`provider.cohere`、`provider.perplexity`、`provider.vercel`）。

| id | 文件 | 作用 |
|----|------|------|
| `opencode.agent` | `plugin/agent.ts` | **内置 Agent 档案种子**：`build`(=`Agent.defaultID`)、`general`、`explore`、`compaction`、`title`、`summary` 的 name/system/permissions（**没有 `plan` 块**） |
| `opencode.plan` | `plugin/plan.ts` | `plan` Profile + `~/.opencode/plan/*` 白名单 + 越界 edit/write/patch 的错误改写 |
| `opencode.command` | `plugin/command.ts` | 内置 command 宿主 |
| `opencode.skill` | `plugin/skill.ts` | Skill 运行时 |
| `opencode.models.dev` | `plugin/models-dev.ts` | 拉取 models.dev，transform Config |
| `opencode.warming` | `plugin/warming.ts` | 预热（provider/进程） |
| `opencode.wellknown` | `plugin/…`（`wellknown` 相关） | 约定文件/发现 |
| `opencode.fork-notice` | `plugin/fork-notice.ts` | fork 会话提示 |
| `opencode.goal` | `plugin/goal.ts` | `/goal` 类常驻目标 |
| `opencode.home-memory` | `plugin/home-memory.ts` | 全局 home 记忆注入 |
| `opencode.prompt.identity` / `opencode.prompt.verbosity` | `plugin/identity.ts` / `plugin/verbosity.ts` | 系统提示的身份与详略段 |
| `opencode.vcs.git` / `opencode.vcs.hg` | `plugin/vcs/` | 后端 VCS 适配 |
| `opencode.websearch.{exa,firecrawl,parallel,tavily,tinyfish}` | `plugin/websearch/` | 各家 websearch provider |
| `opencode.mcp.skill` / `opencode.mcp.codemode.defaults` | `plugin/mcp-skill.ts` / `plugin/mcp-codemode-defaults.ts` | MCP ↔ Skill、Code Mode 的 MCP 默认 |
| `opencode.tool.input.repair` | `plugin/tool-input-repair.ts` | 工具入参修复 |
| `opencode.tools` | `tool/plugin/opencode.ts` | 会话自身控制面工具（`rename`/`move`/`worktree_*`/`models` 等） |
| `opencode.tools.mcp-events` / `opencode.tools.mcp-resources` | `tool/plugin/mcp-events.ts` / `mcp-resource.ts` | MCP 事件与 resource 工具 |
| `opencode.tool.{read,write,edit,patch,glob,grep,shell,question,skill,subagent}` | `tool/plugin/*.ts` | 核心代码工具（各自 `editor.add`） |
| `opencode.tool.{todo,cd,machine,artifact,automation,session-search,session-interrupt,image-generate,video-generate,codemode-agents}` | `tool/plugin/*.ts` | 窗口内新增/扩展工具（`todowrite`、`cd`、Code Mode agents 的 `structured_output` 等） |
| `opencode.config.{agent,command,compaction,compatibility,formatter,image,instruction,location-watcher,mcp,policy,provider,reference,session-search,shell,skill,snapshot,tool-output,websearch,worktree}` | `config/plugin/*.ts` + `config/plugin/observers.ts` | 配置目录/字段到运行时的观察者：agent md、command、compaction、formatter、instruction、mcp、policy、provider、reference、skill、snapshot、tool-output、websearch、worktree 等（`observers.ts` 里 8 个是纯字段观察者） |
| `opencode.provider.*`（31 个字面 id：`openai`、`azure`、`amazon.bedrock`、`google.vertex`、`github.copilot`、`gitlab`、`cloudflare.ai.gateway`、`cloudflare.workers.ai`、`ollama`、`lmstudio`、`vllm`、`xai`、`openrouter`、`opencode`、`chatgpt`、`poe`、`kilo`、`llmgateway`、`cerebras`、`nvidia`、`zenmux`、`modal`、`neon`、`databricks`、`digitalocean`、`sap.ai.core`、`snowflake.cortex`、`google-ai-plan`、`openai-context-caps`、`prompt-cache-key`、`dynamic`） | `plugin/provider/*.ts`（数组在 `plugin/provider.ts::ProviderPlugins`，31 项） | Provider / Model 目录与鉴权、上下文上限等适配 |
| `opencode.provider.claude-agent` | `plugin/provider/claude-agent/index.ts`（`export const ID = "opencode.provider.claude-agent"`） | Claude Agent 后端；**字面 `id:` grep 抓不到**，说明上面的计数是下限，重生成时要补 `export const ID` 形式 |

> 注意：Code Mode 的模型可见工具叫 **`execute`**（`codemode/tool.ts` 里 `name: "execute"`），它不是一个 `opencode.*` 插件 id；`opencode.tool.codemode-agents` 只负责 flag `codemode_agents` 下的 `agent()` / `llm()` 相关注册。

---

## 3. 官方生态插件列表（GitHub / 官网登记）

> **状态声明（务必先读）**：下表条目 **不在本仓、非本仓可校验、不自动加载**。本仓能核对的只有一方生态目录 `packages/plugins/`：其中 **只有 `figma`** 一个（包名 `@opencode/plugin-figma`，插件 id `opencode.figma`），且 `packages/plugins/README.md` 明确「Plugins are currently installed from Git URLs, not npm… These packages are **not bundled** with OpenCode or loaded automatically. Do not add them to Core's dependencies, its built-in plugin registry, or the repository's `.opencode/plugins/` directory.」下表内容以各仓库 README 为准，本次核查 **未验证** 其是否仍然可用。

来源：[Ecosystem | OpenCode](https://dev.opencode.ai/docs/ecosystem/)（社区贡献，**非**全部官方维护）。

| 名称 | 功能摘要 |
|------|----------|
| opencode-daytona | Daytona 沙箱里跑 Session，git 同步与预览 |
| opencode-helicone-session | Helicone session 头注入 |
| opencode-type-inject | 读文件时自动附带 TS/Svelte 类型 |
| opencode-openai-codex-auth | ChatGPT Plus/Pro 订阅鉴权 |
| opencode-gemini-auth | Gemini 套餐鉴权 |
| opencode-antigravity-auth | Antigravity 免费模型 |
| opencode-devcontainers | 多分支 devcontainer 隔离 |
| opencode-google-antigravity-auth | Google Antigravity OAuth + Search |
| opencode-dynamic-context-pruning | 剪枝过时 tool 输出省 token |
| opencode-vibeguard | 出 LLM 前脱敏，本地还原 |
| opencode-websearch-cited | 带引用的联网搜索 |
| opencode-pty | 后台 PTY 进程与交互输入 |
| opencode-shell-strategy | 非交互 shell 策略，防挂起 |
| opencode-wakatime | Wakatime 统计 |
| opencode-md-table-formatter | 整理 LLM 输出的 Markdown 表格 |
| opencode-morph-fast-apply | Morph Fast Apply 编辑 |
| opencode-morph-plugin | Morph 编辑 + WarpGrep + 压缩 |
| oh-my-opencode | 后台 Agent、LSP/AST/MCP、预制 Agent |
| opencode-notificator / opencode-notifier / opencode-notify | 桌面通知（完成/权限/错误） |
| opencode-zellij-namer | Zellij 会话 AI 命名 |
| opencode-skillful | Skill 懒加载与注入 |
| opencode-supermemory | Supermemory 跨 Session 记忆 |
| @plannotator/opencode | 计划可视化批注与分享 |
| @openspoon/subtask2 | `/commands` 编排扩展 |
| opencode-scheduler | launchd/systemd 定时任务 |
| opencode-conductor | Context → Spec → Plan → Implement 协议流 |
| micode | Brainstorm → Plan → Implement |
| octto | 浏览器多问题表单脑暴 |
| opencode-background-agents | 异步后台 Agent 委派 |
| opencode-workspace | 多 Agent 编排套件（16 组件） |
| opencode-worktree | Git worktree 零摩擦 |
| opencode-sentry-monitor | Sentry AI 监控 |
| opencode-firecrawl | Firecrawl CLI 爬取/搜索 |
| opencode-jfrog-plugin | JFrog 平台集成 |
| opencode-goal-plugin | `/goal` 目标常驻并 auto-continue |
| opencode-tavily | Tavily CLI 搜索/深度研究 |

注意几条与 Core 现状重叠：基线起 **Core 的子 Agent 本身已一律后台**（`subagent` 工具 + `Job` + `<background-result>` 回投），所以 `opencode-background-agents`、`opencode-goal-plugin`、`opencode-dynamic-context-pruning` 这类卖点需要重新对照 Core 才能判断是否还有必要装。

### 生态中的「项目 / Agent 配置包」（不是 npm 插件宿主）

官网 **Projects** / **Agents** 表（如 `opencode-agents`、`Agentic`）多为 **配置、Prompt、命令集合**，通过仓库拷贝或 `opencode.json` 引用，不等同于上表的 npm 插件包。

---

## 4. 与 Core 多 Agent 的边界

| 能力 | Core 原生（基线） | 典型社区插件 |
|------|-------------------|----------------|
| 子 Session 委派 | `subagent` 工具（`packages/core/src/tool/plugin/subagent.ts`）+ `session_v2.parent_id` + `SubagentJob`（**一律后台**，`Job.recovery` 可续） | oh-my-opencode、opencode-background-agents、opencode-workspace |
| 同 Session 换 Agent | `session_v2.agent` 列 + `SessionEvent.AgentSelected`（wire **`session.agent.selected`**） | handoff / pi-subagent 类（增强编排，非 Core） |
| Plan 模式 | `opencode.plan` **Agent Profile**（`instructions.selected/unselected`）+ `~/.opencode/plan/*` 路径权限；**无** `plan_exit` 工具 | @plannotator/opencode、micode、opencode-conductor |
| 权限与工具面 | `Tool.snapshot(policy, options)` 过滤 + `permission.assert` | 插件通过 `ctx.tool.transform(editor => editor.add(…))` 追加工具 |

旧稿这一节写的 `task` 工具（`packages/opencode/src/tool/task.ts`）、`session.next.agent.switched`、`plan_exit` 工具在基线均已 0 命中。

详见 [AGENT_AND_MULTI_AGENT.md](./AGENT_AND_MULTI_AGENT.md)。
