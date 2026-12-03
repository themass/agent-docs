# PenguinHarness 文档变更对照（基线 → 2026-12-03 tip）

| | |
|--|--|
| **文档内容实际基线** | 上游 **`v0.2.2`** 一带（≈ `7d237349d` / `9c88a849e`，2026-08-14/16）← 由锚点命中率反推，见 §1.3 |
| **名义文档基线**（按成文日期取） | 上游 `9eebc91c0`（2026-09-23，`feat(web): the machines page goes live (#577)`），落在 `v0.2.13 → v0.2.20` |
| **现行上游 tip** | `475cd3e87`（2026-12-03，`feat(ci): tighten dependency-graph on-demand CI planning and add nightly workflow (#2010)`）= `v0.2.20-49-g475cd3e87` |
| **本仓 HEAD** | `9678d3238`（msg `111111`）= `v0.2.20-50-g9678d3238`，**本地垃圾提交**，父提交正是 tip |
| **检查日期** | 2026-12-03 |
| **本文覆盖** | `docs/penguin-harness/` 全部 14 篇（含 `source/` 4 篇）；源码仓 `penguin-harness/` 只读核查，未修改 |

> **一句话结论**：本目录的**骨架判断（固定 ReAct 内核、Trace 为真源、端口可换、Human 一进一出）依然成立**，但**承载这些判断的名字已经换掉**——`OmniMessage` 已不存在、插件运行时已存在、Goal 已离开 core、`library/` 这一整层文档里根本没有。含 `OmniMessage` 的行共 **165 行**（按行计，`rg -c` 求和）、77 个 `file:line` 代码锚点里 **0 个还能对上现行源码**。

---

## 1. 版本与基线说明

### 1.1 垃圾提交 `9678d3238`

```text
9678d3238  2026-09-06  "111111"          ← HEAD，本地提交，把本目录整套中文文档以 doc-sn/ 拷进源码仓
475cd3e87  2026-12-03  feat(ci): ...      ← 真实上游 tip
```

- 它是**唯一**的本地提交，父提交就是上游 tip，**不在上游历史线内**；上游任何人 checkout 都不会看到它。
- 内容只有 15 个新增文件（7132 行），全部在 `doc-sn/` 下，与本目录文件一一对应。
- 它的 **author date（2026-09-06）早于上游 tip 三个月**，这会让 `git log --before=<日期>` 之类的取法产生误导（本次核查中 `--before=2026-09-25 -1` 返回的是 `9eebc91c0`，而不是它）。**取基线必须以拓扑顺序，不能以日期。**

### 1.2 15 个脏文件的性质

`git status --short` 的 15 条**全部是 `D doc-sn/...`**——即垃圾提交带进来的那 15 个副本，已被从工作区删除（文档本体一直在 `docs/penguin-harness/`，此处是残留副本）。

- **没有任何上游源码文件被修改**。`git diff --stat 475cd3e87 -- . ':(exclude)doc-sn'` 输出为空 ⇒ 工作区的 `packages/`、`library/`、`plugins/`、`scripts/` **与 tip 逐字节一致**。
- 结论：本次核查可以直接读工作区文件当 tip 内容用，`file:line` 即 tip 行号。
- 建议（**未执行**，源码仓只读）：`git reset --hard 475cd3e87` 可一次性清掉垃圾提交与 15 个脏文件；或至少 `git commit` 掉这 15 个删除，让 `status` 干净。

### 1.3 真正的「内容基线」不是 2026-09-24（关键）

把文档里**全部 77 个 ```` ```N:M:path ```` 代码引用块**逐个拿去和候选快照比对（正文与引用行范围内容完全一致才算 exact）：

| 对照快照 | 日期 / 版本 | exact | 位置漂移 | 内容已变 | **引用文件已不存在** |
|---|---|---|---|---|---|
| `7d237349d` / `9c88a849e` | 2026-08-14/16 · **v0.2.2** | **44 / 77** | 20 | 13 | 0 |
| `725a48613` | 2026-08-25（`interfaces.ts` 拆分前一提交） | 16 / 77 | 36 | 25 | 0 |
| `9f4ac9c56` | 2026-09-02（core `goal/` 删除前一提交） | 11 / 77 | 24 | 36 | 6 |
| `9eebc91c0` | **2026-09-23（名义基线）** | 9 / 77 | 19 | 40 | 9 |
| `475cd3e87` | **2026-12-03（现行 tip）** | **0 / 77** | 10 | 48 | **19** |

证据链（文档引用了当时已被删除的文件）：

- `ARCHITECTURE_PART1/2/3` 共 6 处引 `packages/core/src/interfaces.ts` —— 该文件在 `6528f2146`（**2026-08-25** `refactor(core): split the interface contracts… (#459)`）被删。
- 共 3 处引 `packages/core/src/goal/{goal-loop,goal-file}.ts` —— 在 `d9b4c2030`（**2026-09-02** `Hooks as a core capability, goal mode and continual learning as plugins… (#542)`）被删。
- 共 3 处引 `packages/core/src/omnimessage/types.ts` —— 在 `c45a56cd3`（2026-10-24 `refactor: retire the name OmniMessage… (#1304)`）被删。

⇒ **文档实际成文于上游 0.2.2 前后（与本目录文件 mtime 2026-08-15/16 完全吻合）**，`docs/` 仓的 `ea131754 (2026-09-24 sync docs)` 只是**搬入 docs 仓的日期**，不是源码基线。

**含义**：按 2026-09-24 记账会低估漂移——文档在写成的那天就已经落后约 1 个月。今后定基线应以「锚点命中率最高的上游提交」为准，而非文档提交日期。

---

## 2. 重大变更清单（`9eebc91c0..475cd3e87`，872 提交 / 7841 文件 / +932k −196k）

### A. 上下文与消息协议

| # | 变更 | 证据（tip） | 影响旧文档 |
|---|---|---|---|
| A1 | **`OmniMessage` 整体改名 `AmspRecord`，并搬出 core 成独立包 `@prismshadow/amsp`（AMSP = Agent Message Stream Protocol）** | 删除：`c45a56cd3`(2026-10-24 #1304)；新增：`473c94704`(2026-10-10 #1000)；`packages/amsp/src/records/types.ts:743` `export interface AmspRecord`；`packages/core/src/` 下已无 `omnimessage/`；`rg OmniMessage packages/core/src` **0 命中** | 全部 14 篇，共 **165 行含 `OmniMessage`**（按行计：PART1 66、PART3 28、source/01 14、00 11、source/03 9、source/02 6、PART2 6、01 6、03 6、02 5、GLOSSARY 4、04 2、README 1、DOC_QUALITY 1） |
| A2 | **单一 `interfaces.ts` 拆成 `interfaces/{llm,environment,shared,index}.ts`**（按引擎哪一侧需要而分） | `6528f2146`(2026-08-25 #459)；tip 目录 `packages/core/src/interfaces/`；`LLMInterface` 在 `interfaces/llm.ts:192`，`EnvironmentInterface` 在 `interfaces/environment.ts:556` | 00:5、00:76、PART1、PART2、PART3:124 |
| A3 | **模型网关从 `@prismshadow/agenthub` 换成 `@prismshadow/mmsp`（streaming protocol v2）** | `290aa75f5`(2026-10-03 #917)；`packages/core/package.json:70` `"@prismshadow/mmsp": "^0.5.12"`；base 处为 `"@prismshadow/agenthub": "^0.4.15"`；tip 全仓 `rg "@prismshadow/agenthub" packages library plugins` 仅剩 1 处 SKILL.md 文案 + 1 个测试桩 | 00:44/67/76/91/248；02:47/268；03:80-82/98/232；PART3:85/423 |
| A4 | **`StopReason` 是 4 值，不是 6 值**；Task 收束另有 `RunCutoff` 4 值 | `packages/amsp/src/records/types.ts:67` `"completed" \| "aborted" \| "retryable" \| "fatal"`；`packages/core/src/interfaces/shared.ts:43-47` `RunCutoff.kind: "abort" \| "llm_failure" \| "compaction_failure" \| "max_turns"` | **GLOSSARY:30**（六值 `completed\|failed\|aborted\|timeout\|malformed\|auth` 在名义基线也已不存在） |
| A5 | carry-over / compaction 成为独立模块：`engine/{compaction-carry,rejected-images}.ts`（base 只有 `context-engine.ts`） | `packages/core/src/engine/` 三文件；`compaction-carry.ts:2` 「read off the closing Trace file」 | source/01、PART1 压缩章、00:90 |
| A6 | `interfaces/history-elision.ts` 新增（机器按 Trace 行提供历史、paced socket streams） | `7440f67b2`(2026-11-03 #1391) | 00 §4.2 恢复边界、PART1 resume |
| A7 | `gen-ifaces` 从 1675 行单文件拆进 `packages/core/src/gen-ifaces/`（8 个 TS 模块）+ 顶层 `tsconfig.ifaces.json` | `9e0b4497f`(2026-12-01 #1975)；`ls packages/core/src/gen-ifaces` | PART3 包地图 |

### B. 封装边界：「拥有 / 不拥有」（本文档最核心，漂移最重）

| # | 变更 | 证据（tip） | 影响旧文档 |
|---|---|---|---|
| B1 | **插件运行时已经存在**——「无插件运行时」这一条边界论断已被推翻。插件 = npm 包 + `plugin.json` + `ifaces.json`，22 个模块在 `core/src/plugin/` | `d9b4c2030`(#542) 引入 plugin library；`548dc464b`(2026-11-05 #1477) 读 `ifaces.json`、server 作 host；`ls plugins` **21 个包**；`packages/core/src/plugin/` 22 个模块（`library.ts`/`library-reader.ts`/`contributions.ts`/`table.ts`/`versions.ts`/`package-json.ts`/`sandbox.ts`/`feature-expr.ts`…）；**官方文档新增 `packages/docs/content/plugins.{en,zh}.md`**（0.2.2 时只有 `skills.{en,zh}.md`） | **00:30/41/98/223**；01:43/117/187/205/256；**PART3:407/418/425/429/449/465**；03:57；GLOSSARY:55 |
| B2 | 但**「没有可换的 loop / 无 `setFactory`」仍然成立**——旧文档的那条真正卖点没烂 | tip `rg "setFactory\|LoopFactory\|loopFactory" packages/core/src library` **0 命中**；插件只能贡献 7 个**数据槽**：`packages/core/src/plugin/contributions.ts:26-34`（cards/skills/hooks/mcpServers/workbenches/features/deps）；`packages/cli/src/cli-modules.ts:28` 「The CLI never loads plugin code at runtime」 | 00:217/223/253；PART3:37/408/420 —— **保留，但需与 B1 拆开表述** |
| B3 | **Goal 循环离开 core，改成 `goal` 插件的 stop hook** | 删除 `d9b4c2030`(#542)：`packages/core/src/goal/` 已不存在（`git log --diff-filter=D` 命中）；tip `rg runGoalLoop packages library` **0 命中**；实现见 `plugins/goal/hooks/stop.mjs:1-8`（读 Trace 找 GOAL.json 与本轮 token，返回 `{decision:"continue", input:<下一轮>}`）；服务端把其流映射成 `goal_round`/`goal_finished`：`packages/server/src/runtime/goal-events.ts`、`session-manager.ts:1800/1832/1849`；未装插件时 409 `goal_plugin_not_installed`（`packages/docs/content/server-api.zh.md:1055`） | **00:99/219/221**；01:139；02:271；**04:209-220（S9 整节步骤）**；source/01 |
| B4 | **`GOAL.yaml` → `GOAL.json`**；Goal 是 stop-hook 协议而非引擎外环 | `plugins/goal/hooks/stop.mjs` 注释；全仓 `rg "GOAL.yaml"` 只剩 landing 博客与 1 个测试桩 | GLOSSARY:57；04:211 |
| B5 | **hooks 成为 core 能力**（prompt / script / stop），文档几乎没提 | `packages/core/src/hooks/{prompt,script,stop}-hook.ts`；`d9b4c2030`(#542) | 00 实体表、PART2（Goal/Subagent/Compaction 组装） |
| B6 | **新增一整层：`library/` 20 个领域包**，server 单向依赖它；server 自身 shim 已清空 | `pnpm-workspace.yaml:2-6`（「a library package never imports [server]」）；`ls library` = agent / agent-api / auth / cli / db / http / machine / messaging / model / observability / organization / plugin / project / sandbox / session / setting / terminal / trace / workbench / workspace；起点 `9719eef48`(2026-11-19 #1574 `move db to library/`)，收口 `2c0911bae`(2026-12-03 #2003 `remove internal server shims…Plan A+B+C`) | **00 §2 分层图与分层表（00:51-78）**；PART3:68 包地图；03 全篇「挂点」路径 |
| B7 | **ApproveFn 多出第三种答案 `forbidden`**：Project 沙箱命令策略在 `Session.run` 处包住注入回调，`deny` 直接拒、`ask` 带 `context.reason` 强制问人 | `packages/core/src/interfaces/shared.ts:66-82`；`packages/core/src/session.ts:628-640`；`packages/core/src/internal/command-policy.ts`（新增于 `35b0abc49` 2026-08-22 #374）；`ApprovalContext`/`ApprovalReason` `shared.ts:55-64` | 00:93/185/195/247；GLOSSARY:40；PART2 ApproveFn 章 |
| B8 | **沙箱后端本身变成插件槽位**（`sandbox.providers`），内置 4 个 sandbox 插件 | `packages/core/src/plugin/sandbox.ts:16-17`；`ls plugins` → `sandbox-{bwrap,dsh,seatbelt,wsl}` | 00:218「换沙箱只换 Environment」；01:174 |
| B9 | **`workbench`（工作台）这一整个概念文档里不存在**：插件可贡献 workbench，所有贡献面一律 iframe 渲染，内置渲染器已删；仓库内 Evaluation Center 被删、换成外部 `@penguinharness/rsi-workbench` | `library/workbench/`；`contributions.ts:33` `workbenches` 槽；`4a6268946`(2026-11-29 #1914 `Draw every contributed surface in an iframe and remove the builtin renderers`)；`58d6ba10e`(2026-11-29 #1899)；`4bf1caaf9`(#1883) 每个 Workbench 页有 id + Task Manager 插件 | 00 实体表、GLOSSARY、PART2/3 表面章 —— **全部空白** |
| B10 | **`machine`（机器）域**：Session/Agent/terminal/browser 都按机器归属；文档的「六层运行模型」没有机器层 | `library/machine/`；`packages/server/src/machines`；`9eebc91c0`（名义基线本身）就是 `feat(web): the machines page goes live (#577)`；`ed6321939`(2026-11-23 #1691) 清理时保留 Session 经 link 可达的 Workspace | **GLOSSARY:64-68 六层模型**；00:100 Subagent 行；03 |
| B11 | 新增 8 个顶层包：`amsp` `a2ui` `ui` `ui-gallery` `web-plugin` `theme-pack` `browser-extension`（+ `library/`） | `473c94704`(#1000)、`4e1ee86ad`(2026-11-05 #1474 A2UI 离开 core)、`1249e00d9`(2026-10-01 #892 ui+ui-gallery)、`506efc07c`(2026-11-21 #1648 web-plugin 构建期接槽)、`369e84c8c`(2026-11-11 #1529 theme-pack)、`210914500`(2026-10-04 #955 browser-extension) | PART3:59-98 包所有权表、PART3:224-228 |

### C. Agent / Session / Trace

| # | 变更 | 证据（tip） | 影响旧文档 |
|---|---|---|---|
| C1 | `Session.run` / `steer` 签名改为 `AmspRecord`；`run` 返回 `RunCutoff \| null` | `packages/core/src/session.ts:628-631`、`:959` | 00:33/89/118；GLOSSARY:15/25 |
| C2 | 子 Session 用真实 sessionId 寻址与停止；stop hook 派生的 detached Session 不再画 subagent 行 | `8f1ff14fc`(2026-11-24 #1766)、`751624eb4`(#1869)、`d5b4846d2`(#1852)、`740cc6a26`(#1735)、`fc5b1fc25`(#1361) | PART2 Subagent 章、04 场景 |
| C3 | Session 流与 API socket 的访问权复核、socket 竞态修复 | `69e9ceb0a`(#1359)、`c28cef5ff`(#1373)、`280005678`(#1909) | 02、PART3 表面章（Human 边界鉴权） |
| C4 | 工具数仍是 **7 个内置**（`read/edit/write/exec_command/input_command/run_subagent/input_subagent`），base→tip **无增减**；新增 `fs-port.ts`/`fs-worker.ts` | `packages/core/src/environment/tools/registry.ts:39-47`（7 个 factory，base 同样 7） | **PART3:426「极简 9 内置」= 数字错**（在名义基线也已是 7） |

### D. 表面与 CLI

| # | 变更 | 证据（tip） | 影响旧文档 |
|---|---|---|---|
| D1 | **CLI 顶层命令换了一批**：`auth / chat / exec / plugin / run / server / session / update / version / web`。**`config` 已从 `packages/cli` 移到 `packages/server/src/cli/commands/config.ts`**（0.2.2 的 `config.ts`/`agent.ts`/`org.ts`/`project.ts`/`schedule.ts`/`cost.ts`/`logs.ts` 在 cli 下已无） | `ls packages/cli/src/commands`（无 config/agent/org/project/schedule/cost/logs，新增 exec/session/plugin/auth）；`rg 'command\("config' packages/cli` 0 命中；`packages/server/src/cli/commands/config.ts` | **GLOSSARY:13** |
| D2 | 插件可以贡献 CLI 命令（构建期固定，运行时不加载） | `PRFC-0024-cli-modules.md`；`packages/cli/src/cli-modules.ts`；`plugins/{browser-automation,storage}/package.json` 导出 `./cli`；`scripts/gen-cli-modules.mjs` | 01:48「固定三接口…」；PART3 CLI 章 |
| D3 | 官方新增 **AST 生成的 API 参考站** `/docs/reference/` | `75ac71394`(2026-12-01 #1936) | README「权威以官方 docs 为准」的成本结构，见 §5 |

### E. CI / 依赖 / 仓库工程

| # | 变更 | 证据（tip） | 影响旧文档 |
|---|---|---|---|
| E1 | **CI workflow 6 → 13**；新增 `nightly.yml`、`check-rfcs.yml`、`ci-full-label.yml`、`agent-state-git.yml`、`computer-use-smoke.yml`、`linux-pty.yml`、`label-rfc-prs.yml`；`ci.yml` job 13 → 16；依赖图按需 CI 规划（`scripts/ci-plan.mjs` + `scripts/test/ci-plan.test.mjs` 1631 行） | `git ls-tree 475cd3e87:.github/workflows` vs `9eebc91c0`；tip 提交 `475cd3e87`(#2010)；`66a938767`(#1984) | 无（文档未写 CI）——但意味着「改哪块跑哪些检查」有权威源可查 |
| E2 | **`rfcs/` 新顶层目录**：PRFC-0001…0024（中英双份），其中 **PRFC-0018-amsp** 就是消息协议 RFC；PRFC-0003/0005/0006 是插件形态/版本/分发 | `ls rfcs`；`rfcs/PRFC-0018-amsp.zh.md` 里正是 OmniMessage→AMSP 的改名论证 | 00 权威声明（应把 00 的边界论断挂到 PRFC 上） |
| E3 | **`tests/scenarios/` 新顶层目录**：`install/from-ref`、`usability/{changed-feature,use-cli,use-ui}` 任务脚本 | `git ls-tree -r 475cd3e87:tests` | PART3 可扩展性/测试章 |
| E4 | 版本 `0.2.13 → 0.2.20`（名义基线 → tip）；**Node `>=24` 与 `pnpm@11.18.0` 未变** | `package.json:3/8/44` | 01:224-228 目录树、README |
| E5 | 官方 docs 页新增：`plugins` `goal-mode` `remote-control` `builtin-browser` `company-mode` `computer-use` 等（0.2.2 无） | `git ls-tree 475cd3e87:packages/docs/content` | 03:29「官方短文仍在 `packages/docs/content/`」仍成立，但清单大改 |

---

## 3. 文档失效点清单

> 「旧文档位置」= 文件:行（本目录现行内容）。「源码证据」= tip 工作区路径:行，即 `475cd3e87` 的行号。

| # | 旧文档位置 | 旧说法 | 现行事实（tip） | 源码证据 |
|---|---|---|---|---|
| 1 | 00:5 | 权威 = `packages/core/src/{agent,session,engine,interfaces,trace,environment}.ts` | `interfaces.ts` **不存在**（已拆目录）；权威面还应含 `packages/amsp`、`library/*` | `ls packages/core/src/` → `interfaces/`；`packages/core/package.json:69` |
| 2 | 00:30 | 设计目标：`Environment` 内置工具 + `Skill` 文件；**「无插件运行时」** | **插件运行时存在**：22 模块 + 21 插件包 + 官方 `plugins.zh.md` | `packages/core/src/plugin/`（22 文件）；`ls plugins`；`packages/docs/content/plugins.zh.md` |
| 3 | 00:31 / 33 / 45 / 72 / 94 / 145 / 166-167 / 196 / 231 / 252 | `OmniMessage` 为唯一信封（含类图节点） | 改名 **`AmspRecord`**，且搬到独立包；core 里 0 命中 | `packages/amsp/src/records/types.ts:743`；`packages/core/src/session.ts:628-631` |
| 4 | 00:44 / 67 / 76 / 91 / 248 | 「core 不直连厂商 SDK」的承担者是 **`AgentHub` / GenerativeModel**；「AgentHub（厂商协议）」 | 网关换 **`@prismshadow/mmsp`**；`@prismshadow/agenthub` 已不是任何包的依赖 | `packages/core/package.json:70`（mmsp ^0.5.12）；`packages/core/src/llm/generative-model.ts:35,48`；base 处为 `agenthub ^0.4.15` |
| 5 | 00:51-78（分层图 + 分层表） | 只有「表面 / 组合 / 编排 / 端口 / 适配 / 真源」，包只有 `cli/server/web/desktop` + `core` | 多出 **`library/` 20 个领域包**一层（server 单向依赖），另有 ui / web-plugin / a2ui / amsp | `pnpm-workspace.yaml:2-6`；`ls library`（20）；`git ls-tree 475cd3e87:packages`（16） |
| 6 | 00:99 | `Goal` 循环归 core 拥有，外环叫 **`runGoalLoop`** | Goal 在 **`goal` 插件的 stop hook**；core 无 `goal/` 目录、无 `runGoalLoop` | `plugins/goal/hooks/stop.mjs:1-8`；`rg runGoalLoop packages library` = 0；`git log --diff-filter=D -- packages/core/src/goal` = `d9b4c2030` |
| 7 | 00:93 / 185 / 195 / 247；GLOSSARY:40 | `ApproveFn` = 每个 tool_call 一次「允许与否」（二值） | 第三种答案 **`forbidden`**：`Session.run` 用 Project 命令策略包住注入回调 | `interfaces/shared.ts:66-82`；`session.ts:628-640`；`internal/command-policy.ts` |
| 8 | 00:100；GLOSSARY:58 | Subagent 深度上限（默认 1） | **仍成立**（列出以示边界未烂） | `packages/core/src/agent.ts:134` `MAX_SUBAGENT_DEPTH = 1` |
| 9 | GLOSSARY:30 | `stop_reason` **六值**：`completed\|failed\|aborted\|timeout\|malformed\|auth` | `StopReason` = **4 值**；Task 收束另有 `RunCutoff` 4 值 | `packages/amsp/src/records/types.ts:67`；`packages/core/src/interfaces/shared.ts:43-47` |
| 10 | GLOSSARY:55 | 「**官方明确：Penguin 无 plugin 机制**」 | 官方自己写了两篇插件文档（中英） | `packages/docs/content/plugins.{en,zh}.md` |
| 11 | GLOSSARY:13 | `penguin` = `web / chat / run / server / config` | `config` 不在 `packages/cli`；实际顶层 = `auth chat exec plugin run server session update version web` | `ls packages/cli/src/commands`；`packages/server/src/cli/commands/config.ts` |
| 12 | GLOSSARY:64-68 | 六层运行模型 `Project → Agent → Workspace → Session → Task → Request` | 缺 **Machine**：Session / Agent / terminal / browser 都按机器归属 | `library/machine/`；`packages/server/src/machines` |
| 13 | GLOSSARY:57 | `Goal / GOAL.yaml` | 目标文件是 **`GOAL.json`**，且由插件 stop hook 读写 | `plugins/goal/hooks/stop.mjs`（第 2-3 行注释） |
| 14 | GLOSSARY:23 / 41 | `OmniMessage`、`AgentHub = @prismshadow/agenthub` | 见 #3、#4；协议有 RFC 编号 | `rfcs/PRFC-0018-amsp.zh.md` |
| 15 | 03:66 | OmniMessage 挂点 = `packages/core/src/omnimessage/` | 目录已删 | `git ls-tree -r 475cd3e87:packages/core/src` 无该目录 |
| 16 | 03:82 | 「真正的 Provider 差异在 `@prismshadow/agenthub`」 | 见 #4 | 同 #4 |
| 17 | 03:97 | 挂点含 `state/model-catalog.ts` | 已从 core 移到 server | `test -e packages/core/src/state/model-catalog.ts` = 不存在；`packages/server/src/model-catalog/index.ts` |
| 18 | 04:209-220（S9 Goal 多轮） | 步骤 2 = 「`runGoalLoop` 每轮调用一次普通 `runTask`」 | 无 `runGoalLoop`；轮次由 stop hook 注入，服务端产出 `goal_round`/`goal_finished`；未装插件 409 | `plugins/goal/hooks/stop.mjs`；`packages/server/src/runtime/session-manager.ts:1800,1832,1849`；`packages/docs/content/server-api.zh.md:1055` |
| 19 | PART3:124 | core 内部目录直觉：`engine/ environment/ goal/ llm/ omnimessage/ state/ trace/ session.ts agent.ts interfaces.ts` | `goal/`、`omnimessage/`、`interfaces.ts` **三者都没了**；新增 `plugin/ gen-ifaces/ kernel/ hooks/ internal/` | `git ls-tree --name-only 475cd3e87:packages/core/src` |
| 20 | PART3:407 / 418 / 429 / 449 / 465（vs DSH 对照） | 「扩展 = **无**插件运行时」「Cordis 插件 → —」「为什么『没有插件』不是残缺」 | 对照的**前提**变了：Penguin 有插件，只是插件只能贡献数据槽、不能换 loop | 同 #2 + `plugin/contributions.ts:26-34`；`cli-modules.ts:28` |
| 21 | PART3:339 / 357 | 引 `packages/server/src/db/schema.ts` | db 已迁到 `library/db`（#1574） | `git log --format=… -- packages/server/src/db/schema.ts` → `9719eef48 refactor: move db to library/` |
| 22 | PART3:426 | 「极简 **9** 内置 + MCP」 | 内置 factory = **7**（基线也是 7） | `environment/tools/registry.ts:39-47` |
| 23 | PART3:59-98（包所有权表） | 8 个 `packages/*`；core 依赖 `@prismshadow/agenthub`、`penguin-skills` | 16 个 `packages/*` + 20 个 `library/*`；core 依赖 `amsp` + `mmsp` + `skills` | `packages/core/package.json:69,70,81` |
| 24 | source/01:54,101,142,210,246 | 5 个 `context-engine.ts` 行范围（如 `455:472`） | **5 个全部在 tip 找不到对应内容** | tip 该行范围是别的代码；`runTurn` 实际在 `:1377` |
| 25 | source/02:48,127,168 | 3 个 `types.ts` / `environment.ts` 行范围 | 3 个全部找不到 | 同上（`environment.ts` 已增长） |
| 26 | source/03:49,60,69,117,139,179,200 | 7 个 `agent.ts` / `session.ts` / `trace/*.ts` 行范围 | 5 找不到、2 位置漂移（`writer.ts:1:17` 仍在 L1） | `packages/core/src/trace/writer.ts:1-17` 头注释仍成立；`agent.ts:71-76` 那段现在在约 L129 |
| 27 | PART1 / PART2 / PART3 全部代码块 | 29 / 23 / 10 个 `file:line` 锚点 | tip 上分别 **19/14/2 not-found + 8/5/6 引用文件已删**；三篇合计 **0 exact** | 见 §1.3 表 |

**锚点总量结论**：77 个锚点 → tip 上 **exact 0、漂移 10、内容变了 48、引用文件已删 19**。

---

## 4. 仍然成立的部分

改名换壳不改判断，这些是本次核查确认还能直接用的：

| 论断 | 旧文档 | tip 证据 |
|---|---|---|
| **ReAct 内环固定在 `ContextEngine`，没有换 loop 的插件机制**（`setFactory` 之类） | 00:217/223/253；PART3:37/408/420 | tip 全仓 `setFactory` / `LoopFactory` / `loopFactory` **0 命中** |
| **Trace JSONL 是 append-only、Session 恢复真源；compaction 换段就 rotate 新文件** | 00:32/95/197/209；GLOSSARY:51；PART3:411 | `packages/core/src/trace/writer.ts:1-17`（含路径约定 `<tracesDir>/<yyyy-mm-dd>/<sessionId>_<index3>.jsonl`）；`trace/resume.ts:1-14` |
| **端口方法名不变**：`LLMInterface.streamGenerate`、`EnvironmentInterface.listTools/executeTool` | 00:91-92/129-137；GLOSSARY:38-39 | `interfaces/llm.ts:192-193`；`interfaces/environment.ts:556-558` |
| **`createAgent` / `Agent.createSession` / `Agent.resumeSession` 仍是对外入口** | 00:87-88/108-116 | `packages/core/src/agent.ts:500 / 745 / 868` |
| **`MergeQueue` 合流语义不变** | 00:90；GLOSSARY:27；source/01 | `internal/merge-queue.ts:12`；`engine/context-engine.ts:94,1384,2019` |
| **steer 走 `[user_steering]` user 消息、无 Inbox / 无事件溯源排队** | 00:42/198/237；GLOSSARY:28 | `session.ts:949`；`engine/context-engine.ts:655,690,713,727` |
| **模型身份恒为 `(provider, model_id)` 二元组，禁止字符串拼接** | GLOSSARY:42；03:84 | `state/project-config.ts:17-23,46` |
| **`PENGUIN_HOME` / 默认 `~/.penguin/data`；Web 默认 `127.0.0.1:7364`** | GLOSSARY:12,14；PART3:167 | `state/paths.ts:24-31`；`packages/cli/src/commands/serve.ts:55`（core `DEFAULT_SERVER_PORT`） |
| **首次 run 的 bootstrap 在 `Session.ensureReady`，Engine 在其后才构造** | GLOSSARY:78；source/01 §0 | `session.ts:464,873,1216` |
| **内置工具只有个位数、MCP 补工具**（数字要改成 7） | 00:30；PART3:426 | `environment/tools/registry.ts:39-47`；`environment/mcp/` |
| **Subagent 深度上限 1、继承父审批策略** | 00:100；GLOSSARY:58 | `agent.ts:134,610,655`；`interfaces/shared.ts:69-70` |
| **DOC_QUALITY 的写作标准本身（实体表 / 写入归属 / 固定 vs 扩展）没有被源码变化削弱** | DOC_QUALITY 全篇 | 本次核查反证：有实体表的段落更容易判真伪 |

---

## 5. 建议

### 5.1 优先级（按 DOC_QUALITY:62-63「先改 00 再改分册」）

| 优先级 | 文件 | 为什么 | 具体动作 |
|---|---|---|---|
| **P0** | **`GLOSSARY.md`** | 术语表是**第一个烂的地方**，且它是所有分册的入口（README:13 排第 2）。现在 4 个词条直接指向不存在的名字/文件/命令，读者一上来就被教错 | 改名 `OmniMessage → AmspRecord（AMSP）`；删 `AgentHub` 条改 `MMSP`；`stop_reason` 改 4 值 + 补 `RunCutoff`；CLI 子命令更新；六层模型加 Machine；`GOAL.yaml → GOAL.json`；「官方明确无 plugin 机制」改写 |
| **P0** | **`00-顶层设计与实体边界.md`** | DOC_QUALITY:62 指定它是标准示范篇与单一真源；现在它有一处**边界论断被推翻**（无插件运行时）、一整层缺失（`library/`）、一处需拆开（ApproveFn 三值） | ①把「无插件运行时」拆成两条：**有插件（数据槽：skills/hooks/mcpServers/workbenches/cards/features/deps）** + **无可换 loop（无 `setFactory`）**；②分层表补 `library/` 行（拥有领域契约与实现 / 不拥有 server HTTP 层，禁止 server 反向 import）；③实体表 `Goal` 行改成「`goal` 插件 stop hook（core 外）」；④类图 `OmniMessage → AmspRecord`，加 `library/*`；⑤§1.2「故意不做」的 Cordis/Profile/Bundle 措辞收紧到「不换 Driver、不热插内核」 |
| **P1** | `04-关键场景详解.md`（S9） | 整节步骤按已删除的 `runGoalLoop` 写，照着读会去 core 里找不存在的函数 | 重写为「装 `goal` 插件 → stop hook 注入下一轮 → 服务端 `goal_round/goal_finished`」 |
| **P1** | `ARCHITECTURE_PART3.md` | vs DSH/Pi 对照的**前提**（无插件）已变；包地图从 8 变 36；两处引用文件已删 | 重写 §5 对照表「扩展」行；包地图重画；删 `server/src/db/schema.ts` 引用 |
| **P1** | `03-子系统全景.md` | 每节都有「挂点」路径，其中 3 个已失效（omnimessage/、agenthub、model-catalog） | 逐个改路径；新增 workbench / machine 两节 |
| **P2** | `source/01-03` | 走读的价值在讲解，锚点全废但叙述多数仍对；`source/01` 需补 `compaction-carry.ts` | 只做**锚点重定位**（见 §5.3），不重写叙述 |
| **P2** | `ARCHITECTURE_PART1/2.md` | 52 个锚点、0 exact；讲解段落多数仍可复用 | 只重定位锚点 + 替换 `OmniMessage`/`AgentHub` 字样 |
| **P3** | `01-项目介绍与设计思路.md`、`02-总体架构与端到端.md` | 主张层面仍对（§4），只是措辞含「没有插件运行时」 | 两处措辞修正 + 目录树更新 |

### 5.2 止血顺序（最小工作量）

1. **先改名**：全目录 `OmniMessage → AmspRecord`（含该词的 **165 行**），并把 `AgentHub → MMSP`。这一步单独就能让 4 篇入门文档重新可读，且不涉及判断改动。
2. **再改边界**：只改 00 的实体表 + GLOSSARY（P0 两篇）。DOC_QUALITY:62-63 已规定分册不得与 00 打架，所以改完 00 之前**不要**去改分册。
3. **再修场景**：04 的 S9。
4. **最后机械修锚点**：PART*/source/*。

### 5.3 关于「锚点全废」这件事的根因与对策

本次测得 **77 个 ```` ```N:M:path ```` 引用块在 tip 上 0 个 exact**——不是漂移慢，是**手抄行号**这种写法本身不可维护（上游 3.5 个月 872 提交）。而官方现在已有 **AST 生成的 API 参考站 `/docs/reference/`（#1936）**，机器生成的符号引用一定比手抄行号准。

对策（建议写进 DOC_QUALITY）：

- 引用改成**符号锚点**（`file` + `export 名` + 一行注释原文），不写行号；或最多写 `file` 不带范围。
- 若坚持保留行号，配一个校验脚本（本次核查用的比对逻辑即可复用：逐块比对引用范围与正文），把「锚点命中率」当 lint 门禁跑。

### 5.4 「权威以官方 docs 为准」这条自我限制声明的实际作用（README:3、README:72）

README 已经写明「权威行为以官方 `packages/docs/content/`、包 README、测试为准；改产品行为前仍以官方文档 + 测试为准」。**这条声明降低了行为细节的维护成本，但没有降低本目录的风险**，理由要说清楚：

| 声明能保护的 | 声明保护不到的 |
|---|---|
| 参数表、事件 payload 字段、HTTP 端点、错误码——这类「行为细节」写错了，读者被指到官方源纠正，成本可控 | **词汇与结构**：`OmniMessage → AmspRecord`（#1304）、插件运行时出现（#542）、`library/` 分层（#1574…#2003）——本目录的**骨架论断**本身失效，读者不会「顺手去官方查」，因为他正是来学骨架的 |
| 「故意不做」类价值判断（不换 loop）——这类判断源码里查不到，本目录有独立价值 | 「无插件运行时」这类**可被一次 refactor 推翻的事实性否定句**，是本目录最脆的写法 |

因此：

- 这条声明**应当保留**，并加一句可执行的版本戳：**「本目录内容对应上游 `v0.2.2`（2026-08 中旬）」**。目前没有版本戳，是 §1.3 混淆的直接原因——README 的日期（2026-09-24）会被误当源码基线，而实际内容基线早 6 周。
- 维护成本的正确算法不是「上次改动 vs 现在」，而是 **「内容基线 vs 现在」**。上游有 `CHANGELOG.md` / `CHANGELOG.zh.md` 与 `changelog/<版本>/` 目录（0.2.19、0.2.20…），加上 `rfcs/PRFC-*.zh.md` 中英双份，已经把每次破坏性变更写成成人话——**下次更新文档应从 `changelog/0.2.3..0.2.20` 与 PRFC-0018/0003/0024 起手，而不是从 `git log` 872 条起手**。
- 新增的 `rfcs/` 值得挂链：00 的边界论断（固定 loop、插件只做数据槽）现在都有编号可引（PRFC-0003-plugin、PRFC-0018-amsp、PRFC-0024-cli-modules），比「见源码」稳。

---

## 附：核查中用到的可复现命令（源码仓只读，未执行任何写操作）

```bash
cd /Users/gqli/work/deepagents/penguin-harness
git log --before=2026-09-25 -1 --format="%h %ad %s" --date=short   # 9eebc91c0（名义基线）
git describe --tags 475cd3e87                                     # v0.2.20-49-g475cd3e87
git diff --stat 475cd3e87 -- . ':(exclude)doc-sn'                 # 空 ⇒ 工作区源码 == tip
git diff --stat 9eebc91c0..475cd3e87 | tail -1                    # 7841 files, +932038 -195698
git log --diff-filter=D --format="%h %ad %s" --date=short -- packages/core/src/goal
#    → d9b4c2030 2026-09-02  Hooks as a core capability, goal mode … as plugins (#542)
git log --diff-filter=D --format="%h %ad %s" --date=short -- packages/core/src/omnimessage
#    → c45a56cd3 2026-10-24  retire the name OmniMessage — a record is an AMSP record (#1304)
```


---

## 复核更正（2026-12-03 · 正文重写时的实测）

正文按本清单重写（D 档）时对每一条都重新实测过。下面只列**本清单自身**说错或撑不住的地方，以及重写中新坐实的事实。全部对上游 tip `475cd3e87` 实测，**没有任何证据取自本目录 `docs/*.md`**。

### 本清单的错误

| # | 出处 | 原说法 | 实测 |
|---|------|--------|------|
| R1 | §2 B1 | 插件清单叫 **`plugin.json`** | 全仓 `plugin.json` **0 命中**。清单 = `package.json`（keyword `penguin-plugin`：21 个插件目录里 20 个带，`plugins/penguin-support` 没有）+ 构建生成的 `ifaces.json`（`packages/core/src/plugin/package-json.ts:6`） |
| R2 | §2 B2 | 「The CLI never loads plugin code at runtime」在 `cli-modules.ts:28` | 该行在 **`packages/cli/src/cli-modules.ts:31`**（core 侧另一处在 `packages/core/src/cli/module.ts:16`） |
| R3 | §2 E2 | `rfcs/` 为「PRFC-0001…0024（中英双份）」 | 只有 **16 个编号**存在（0001-0003、0005-0007、0009、0014-0015、0018-0024；**缺 0004、0008、0010–0013、0016、0017**），共 35 个文件（含 README/TEMPLATE） |
| R4 | §1.3 exact 匹配表 | 「44/77 exact at `7d237349d`/`9c88a849e`」等分桶数字 | **复现不了**。三种口径（严格逐行、去空白、先反改名再比）在任何快照上 exact 都是 0；若按文档块头的 `N:M` 惯例实为 `src[N+1:M]`（正文首行 = N+1，本目录块头**系统性 off-by-one**）去比，v0.2.2 处 39、`9eebc91c0` 处 10、tip 处 2。另：重写前现存文本里「文件已删」的块我数 **16**（清单写 19；差额是 3 个改过名的路径其实还在） |
| R5 | §4（仍有效表） | 7364 端口挂 `state/paths.ts` 语境 | `DEFAULT_SERVER_PORT = 7364` 在 **`packages/core/src/internal/ports.ts:53`**（`ports.ts:16` 注释还有端口表） |
| R6 | §4 | `session.ts:464,873,1216` | 只有 **873**（`ensureReady`）成立；464 是注释行；**1216 未验证** |
| R7 | §4 | `state/project-config.ts:17-23,46` | **未验证**（行号对不上现行声明位置，重写中未采用） |
| R8 | §2 A7 / §1.1 | 「8 个 TS 模块」/「15 个新增文件（7132 行）」 | **未验证**——两个计数在 tip 都没能复算出来；正文里没引用 |

### 重写中新坐实（本清单没给全的）

1. **`runGoalLoop` / `runGoal` / `writeGoalFile` / `readGoalStatus` / `downgradeCarriedGoalInput` 在 tip 全部 0 命中**。Goal 的全部实现：`plugins/goal/hooks/{start,stop,lib}.mjs` + `packages/server/src/runtime/{goal-events,goal-plugin}.ts` + `session-manager.ts::startGoal/goalStream`（`goal_round` L1832/1849、`goal_finished` L1862/1884、`goal_started` L1781-1786）+ `http/routes/sessions.ts::parseGoalField`（L469，注释 464-468）。409 在 `goal-plugin.ts::goalPluginNotInstalled`（L29-35）。
2. **`goal_state` 表已被迁移删除**：`library/db/src/migrations/steps/2026-09-02-drop-goal-state.ts`（0.2.9→0.2.10；注释明写 goal 运行态改由 scratchpad `GOAL.json` 承载）。`schema.ts` 里 0 命中。
3. **内置工具 = 7 个工厂**（`environment/tools/registry.ts::BUILTIN_TOOL_FACTORIES` L39-47），不是 9。
4. **`StopReason` = 4 值**（`completed`/`aborted`/`retryable`/`fatal`，`packages/amsp/src/records/types.ts:67`）；旧 per-item `stop_reason` 字段「readers ignore」（`types.ts:63`）。core 内部另有细粒度 `LLMOutcome`（`context-engine.ts:428`），不是协议字段。`RETRY_STATUSES` 作为 core 符号 **0 命中**，只在 `library/trace/src/trace-service.ts:1734` 注释里作为历史名出现（重连门是 `status === "retryable"`，`context-engine.ts:901/967/987`）。`maxReconnects` 默认 5（`context-engine.ts:246/588`）。
5. **goal objective 的权威在磁盘不在内存**：每轮由 `lib.mjs::roundMessage/objectiveLines` 从 `GOAL.json` 读出重注——PART2 旧文「权威在 loop 内存、篡改文件不改变重注文本」**不成立**，已改。
6. **Goal 路径图片总折路径行**（PART2 §4.6）：tip 找不到实现分支，**未验证**，正文已标。
7. **workbench / machine 两域**：`library/workbench/src/workbench.ts::WorkbenchInfo`（L16-30，`revision`/`uiRev`/page id）；`library/db/src/schema.ts` 的 `machine`/`machines`/`machine_project`（L258/262/272）；拆域提交 `ec4d39bf7` (#1931)、`2c0911bae` (#2003)、browser 接管 `ed6ea3c53` (#1912)。
8. **包计数**：`packages/*` = **16**、`library/*` = **20**、根 `plugins/*` = **21**（workspace 三组 globs：`pnpm-workspace.yaml:2-13`；plugins 不属于 harness）。
9. **锚点纪律**：本目录旧的 77 个 `N:M:path` 块（重写前文本）对 tip 严格比 **0 exact**（与清单 tip 行结论一致），且块头惯例系统性 off-by-one。已全部换成 `文件::符号名  L起-止` 格式并从 tip 重新取正文，**每块带 keyword 断言**（77/77 过）。
10. `@prismshadow/mmsp` 的 `UniMessage`/`UniEvent` 在**外部包**里（core 依赖 `^0.5.12`，`packages/core/package.json:70`），本仓看不到定义——相关内部形状一律标 **未验证**。

### 正文落地口径

- 标题保留但正文标「计数更正」的两处（为稳住 TOC 锚点）：PART1 `## 4.5 stop_reason 六值`、PART2 `### 2.4 九个内置工具目录（拥有什么）`。
- PART2 `### 4.4` 标题按事实改成 `GOAL.json`（该标题在目录里无引用，TOC 锚点未断）。
- 全部 12 篇改前后都跑了 fence-aware 标题序列比对与围栏配平检查。

---

## 对上一节「复核更正」的再复核（2026-12-04 · 我重测 R1–R8）

上一节的 R 表是重写 agent 自查的结果。我把 8 条全部重新实测一遍：**R2/R3/R4/R5/R7 成立**，
但 **R1 实质错误**、**R6/R8 是过度更正**（把本来对的说成不对）。差异如下——

| # | agent 的说法 | 我的实测 | 判定 |
|---|---|---|---|
| **R1** | 「全仓 `plugin.json` **0 命中**」→ 据此判 §2 B1 的插件清单说法不成立 | `plugin.json` 确实**存在过**：`git log --diff-filter=D -- 'plugins/*/plugin.json'` = **`9ce25f849`（2026-10-11，#1024）「a plugin's manifest is its package.json」**；引入点 `183862091`。tip 上 0 个文件为真，但**在名义基线 `9eebc91c0`（2026-09-23）上是真的**——`git ls-tree -r 9eebc91c0 -- plugins` 下有 **13 个 `plugin.json`**（`plugins/agent-company/plugin.json` 等），且 `9eebc91c0` 确为 `9ce25f849` 的祖先（`merge-base --is-ancestor` 真） | **原 §2 B1 的措辞在其基线上成立**，属「基线后失效」而非「从来不存在」。正文按现行写 `package.json` + `ifaces.json` 是对的；R1 的**归因**错了 |
| **R6** | 「`session.ts:464,873,1216` 只有 873 成立；464 是注释行；1216 未验证」 | 三行都实测：`:873` `private async *ensureReady(...)` 定义；`:464` 与 `:1216` 都是**明文断言该论点的注释**——464「The engine itself is built by ensureReady() on the first run, once the bootstrap has…」，1216「No engine yet: it is built by the first run's bootstrap (ensureReady)」 | **§4 那行成立**。「引擎在 `ensureReady` 之后才构造」正是这两条注释所述；引注释作证据是合法的。**R6 是过度更正** |
| **R8** | 「『8 个 TS 模块』/『15 个新增文件（7132 行）』未复算成功」 | `git ls-tree --name-only 475cd3e87:packages/core/src/gen-ifaces` = **8**（cli / collect-modules / emit / extract-features / literals / project / type-projector / types）；`git show --shortstat 9678d3238` = **`15 files changed, 7132 insertions(+)`** | **两个计数都对**。R8 撤回 |
| R2 | 该行在 `cli-modules.ts:31` | 该文件里**没有**这行（我只读到 `:30` 结束的注释块）；真实命中在 **`packages/core/src/cli/module.ts:16`** | **原 §2 B2 的 `cli-modules.ts:28` 错，但 agent 给的 `:31` 也错**；正确锚点只有 `packages/core/src/cli/module.ts:16` |
| R3 / R4 / R5 / R7 | 见上节 | R3（16 个编号、35 文件）、R5（`internal/ports.ts:53` `DEFAULT_SERVER_PORT = 7364`，`:16` 有端口表）、R7（`project-config.ts:17-23,46` 对不上）均复现一致 | **成立** |

### 我在重写后又补的 4 处（agent 未清）

`source/01-context-engine.md:21/313`、`source/02-environment-tools.md:30` 仍是 `OmniMessage` 行文；
`source/02-environment-tools.md:225` 的 `ApproveFn` 伪签名写的是旧的两值形式。已按 tip 改为：

- `shared.ts:79-82`：`ApproveFn = (toolCall: AmspRecord<ToolCallPayload>, context?: ApprovalContext) => Promise<ApprovalDecision>`；
- `ApprovalDecision` = `"allow" | "deny" | "forbidden"`（`packages/amsp/src/records/types.ts:106`，`forbidden` 是命令策略的否决）。

改后 `penguin-harness/` 内除 GLOSSARY:24（改名说明本身）与 CHANGES 外，`OmniMessage` 命中 **0**；12 篇围栏全部闭合。

### 方法论（本轮第三次同型错误，记下来）

R1 的错法是：**只 grep 现行 tip，就断言某说法「从来不成立」**。penguin 的文档基线不是 tip。
判定「文档说错」之前必须分两步：① 该事实在**文档基线**上是否成立（决定这是回归还是原错），
② 在 tip 上是否成立（决定该怎么改写正文）。把 ① 跳过，就会把「基线后失效」误记成「文档虚构」，
而这两种在 CHANGES 里是完全不同的条目类别（本文 §3 的「判定口径」正是为此而设）。
