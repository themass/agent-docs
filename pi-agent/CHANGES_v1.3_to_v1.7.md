# Pi 文档变更对照（v1.3.0 已对齐基线 → v1.7.0 / 2026-12-03 tip）

- 基线：**v1.3.0**，tag commit `71023aec1546d6d677a65669c5665c0927ce0dd0`（2026-10-15 发布）
- 现行上游 tip：**`4fcd17e92adaf1595e206768dbbd2904b1147595`**（2026-12-03）
- 漂移量：**3,297 commits**（`v1.3.0..4fcd17e92`）；期间发布 v1.4.0 / v1.5.0 / v1.5.1 / v1.5.2 / v1.6.0 / v1.6.1 / v1.7.0
- 检查日期：**2026-12-03**，Asia/Shanghai
- 方法沿用 [VERSION_ALIGNMENT.md](./VERSION_ALIGNMENT.md) §2：只读比对 tag/commit 树与 CHANGELOG，不 checkout、不修改、不运行 build/test

## 目录

1. [基线与方法（承接 VERSION_ALIGNMENT.md）](#1-基线与方法承接-version_alignmentmd)
2. [按版本的变更清单](#2-按版本的变更清单)
3. [main 未发布变化（v1.7.0 → tip）](#3-main-未发布变化v170--tip)
4. [文档失效点清单](#4-文档失效点清单)
5. [仍然成立的部分](#5-仍然成立的部分)
6. [建议](#6-建议)

---

## 1. 基线与方法（承接 VERSION_ALIGNMENT.md）

上一轮（2026-10-17）已把本目录基线从本地 `1.2.0` 校正到官方 **v1.3.0**，证据见 [version-audit/2026-10-17.json](./version-audit/2026-10-17.json)。**本轮不重做那一轮**，只做 v1.3.0 → v1.7.0/tip 这一段。

### 1.1 本轮版本事实

| 项目 | 实测值 | 说明 |
|---|---|---|
| 本地 HEAD | `c2a571d4363b04d6f31a237f33ec1d21de6d6acc`，msg `111111` | **本地垃圾提交**：只往源码仓 `docs/` 拷贝了 5 个文档，`git diff 4fcd17e92 HEAD -- packages/` 为空 |
| 真实上游 tip | `4fcd17e92`（2026-12-03） | HEAD 的父提交；本轮现行基线 |
| 最新发布标签 | **v1.7.0** = `fb0fe823539f6d04850f6e34748c01f01f212e1f`（2026-11-27） | 本地 tag 列表中 v1.7.0 之后无更新标签 |
| tip 各包 version | 全部 `1.7.0` | `packages/*/package.json` |
| 脏文件 | ` M docs/ARCHITECTURE.md`、` M docs/pi-plugins-design.md`、`?? docs/ARCHITECTURE_DOCS_ZH.md`、`?? docs/PI_DESIGN_GUIDE_ZH.md`、`?? docs/README.md` | **全部位于源码仓 `docs/`，`packages/` 干净**；不改变任何源码结论。仅说明，未修改 |

### 1.2 分版本 commit 数与 diff 量

| 区间 | commits | `packages/` diff | 备注 |
|---|---:|---|---|
| v1.3.0 → v1.4.0 | 81 | 328 files, +16,996 / −3,089 | 遥测重构 + Durable sleep |
| v1.4.0 → v1.5.0 | 308 | 1,553 files, +210,328 / −13,579 | **最大破坏版本**：pi-schema、Chord v2、Durable watch/commit 重写 |
| v1.5.0 → v1.5.1 | 373 | — | Chord v2 转正、v1 删除 |
| v1.5.1 → v1.5.2 | 22 | — | 补丁 |
| v1.5.2 → v1.6.0 | 368 | — | signals / park / namespace |
| v1.6.0 → v1.6.1 | 115 | — | tagged union 清扫 |
| v1.6.1 → v1.7.0 | 781 | 495 files, +31,444 / −7,200 | remote contract 重写 |
| v1.7.0 → tip | **1,249** | 784 files, +79,001 / −8,956 | 未发布 |
| 合计 v1.3.0 → tip | **3,297** | — | — |

> 区间和（81+308+373+22+368+115+781）= 2,048 已发布；未发布 1,249。`v1.5.0..v1.5.1 = 373` 大于直觉，因为标签从 main 切出后主线继续推进；**commit 数不等于变更规模**，v1.5.2（22 commits）与 v1.6.1（115 commits）实际变更很小，v1.5.0 才是断代点。

### 1.3 包地图变化（`packages/*/src` 文件数）

| 包 | v1.3.0 | tip | 变化 |
|---|---:|---:|---|
| agent | 6 | 6 | 稳定 |
| ai | 199 | 222 | +23 |
| **chord** | **32** | **388** | **几乎重写**：v1 扁平文件删除，v2 目录化 |
| codemode | 17 | 17 | 稳定 |
| coding-agent | 262 | 277 | +15 |
| **durable** | **82** | **113** | +31（park/signals/store/indexeddb） |
| env | 8 | 9 | +`process.ts` |
| evals | 5 | 5 | 稳定 |
| mcp | 18 | 33 | +15（config/input/result schema、stateless） |
| **schema** | **不存在** | **43** | **新增第 12 个包** `@earendil-works/pi-schema`，首现于 **v1.5.0** |
| telemetry | 6 | 8 | +`metrics.ts`、`render.ts` |
| tui | 46 | 47 | +`program-resume.ts`（v1.7.0） |

**结论**：本目录多处写的「**11 个 workspace 包**」自 v1.5.0 起为 **12 个**（README.md:29、PI_SOURCE_DEEP_DIVE_2026.md:81/693、SOURCE_MAP.md:131、V1.3-durable.md:132、COVERAGE_AND_CHANGES.md:11、ARCHITECTURE.md:16）。

### 1.4 证据口径

- 每版本变更取自各包 `CHANGELOG.md`（1.4.0–1.7.0 共 **923 条** bullet：1.4.0=114、1.5.0=264、1.5.1=205、1.5.2=5、1.6.0=146、1.6.1=108、1.7.0=81），并**逐个回到源码核实**关键论断；changelog 单独出现、源码未证实的条目在下文标注「仅 changelog」。
- 源码链接固定到 tag 或 tip commit，不跳本地 checkout。
- 未运行 build/test，未调用付费模型；「未验证」处显式标注。

---

## 2. 按版本的变更清单

每条格式：**变更 | 证据 | 影响文档**。

### 2.1 v1.4.0（tag `4a080252f`，2026-10-22）

| 变更 | 证据 | 影响文档 |
|---|---|---|
| **Durable 移除 `TaskRuntime.sleep()`**：等待不再发生在 phase 内；改为 `runtime.sleepUntil(until, checkpoint, ctx)` 或 `commit()` 返回 `{status:"sleeping"}` | `packages/durable/CHANGELOG.md` [1.4.0] Breaking；tip 源码无 `sleep()`，`sleepUntil()` 在 [types.ts:368](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/types.ts) | V1.3-durable.md:1810、2317、2319 |
| **任务新增 `sleeping` 状态**（处理 `TaskState`/`TaskGraphState`/`TaskInspection` 的代码必须加分支） | tip [durable/src/types.ts:689,719](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/types.ts) 含 `status:"sleeping"`；v1.3.0 只有 pending/running/waiting/terminal | V1.3-durable.md:2032、2275 |
| **SQLite 打开即迁移到 schema v2**，重建 task 表；迁移后 **不能回滚到 1.3.0 及更早** | tip `durable/src/storage/sqlite/migrations.ts` 有 version 1→2→3（v1.3.0 只有 1） | BACKEND_RUNTIME.md §7、SOURCE_MAP.md:109 |
| **崩溃循环保护**：连续 5 次未提交新状态即 `parked`（`settings.restartLimit`，`TaskInspection` 新增 `restart_limit`） | durable CHANGELOG [1.4.0]；tip `scheduler.ts` `restartLimit` | V1.3-durable.md 恢复章节、BACKEND_RUNTIME.md:190 |
| **`defineDoc()`/`defineDocFamily()` 必须显式给 `checkpointWhen`**，无默认 | durable CHANGELOG [1.4.0] Breaking | V1.3-durable.md 文档/快照章节 |
| **遥测契约重构**：`telemetryContext` → `telemetry?: TelemetrySpan`（无兼容别名）；Chord `Context` 必须提供 `telemetry`，禁用时用 `NOOP_TELEMETRY_CONTEXT`；adapter 必须实现 `TelemetrySpan.addLink()`；能力经 `TelemetryContext.metrics/.propagation` 携带 | ai + chord + telemetry CHANGELOG [1.4.0] Breaking | PI_SOURCE_DEEP_DIVE_2026.md:111、RUNTIME_SERVICES.md |
| **User-Agent 改为 `pi/<version> (<platform>; <runtime>; <arch>)`**；`pi-ai/utils/pi-user-agent`（`getPiUserAgent()`）删除，改用 `formatUserAgent()` | ai CHANGELOG [1.4.0] | 本目录无引用（仅记录） |
| `resolveTranscriptTools()` 取 `TranscriptToolSupport`（`none`/`additions`/`changes`）取代 boolean；`anchorsAdditions` → `foldedSystemMessages` | ai CHANGELOG [1.4.0] | 投影相关章节（若有） |
| **压缩/分支摘要取消固定输出上限**，走模型输出上限 | coding-agent CHANGELOG [1.4.0] New Features | **VERSION_ALIGNMENT.md §5 第 1 行已因此失效**（当年是 main 未发布，现已发布） |
| **Durable `compaction.modelOverrides` 已发布**；`ToolControl.terminate` 放宽为 `terminate?: boolean` | `v1.4.0:packages/durable/src/harness/compaction.ts:261-264`、`harness/types.ts:198` | **VERSION_ALIGNMENT.md §5 第 2、3 行失效**；BACKEND_RUNTIME.md:462 |
| codemode 并行脚本排队而非失败（`PI_CODEMODE_MAX_WORKERS`）；分类器接受图片；`models.json` 全字段参考文档；Rex 终端支持 | coding-agent CHANGELOG [1.4.0] New Features | EXTENSIONS.md、RUNTIME_SERVICES.md |
| Durable 新增 **IndexedDB 存储后端** | `git cat-file -e v1.4.0:packages/durable/src/storage/indexeddb.ts` 成功 | SOURCE_MAP.md:87、BACKEND_RUNTIME.md 存储矩阵 |

### 2.2 v1.5.0（tag `f9a263655`，2026-11-02）——断代版本

| 变更 | 证据 | 影响文档 |
|---|---|---|
| **新增包 `@earendil-works/pi-schema`**（第 12 个包）；工具 schema 统一为 JSON Schema + pi-schema 编译校验 | [packages/schema/src](https://github.com/earendil-works/pi/tree/v1.7.0/packages/schema/src) 43 文件；`v1.4.0` 无该包、`v1.5.0` 有 | 「11 包」全部表述 |
| **pi-ai 不再 re-export TypeBox**（`Type`/`Static`/`TSchema`），`typebox` 不再是 ai 的公开面；`Tool.parameters` 变为 `TParameters extends object` | [ai/src/types.ts:803-807](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/types.ts)；`git show v1.3.0:packages/ai/src/index.ts` 第 1-2 行有 `export { Type }`，tip 无 | V1.3-durable.md:515、ARCHITECTURE.md:2963 注解 |
| **工具参数校验改由 pi-schema 执行**：`Type.Refine()`、`Type.BigInt()/Undefined()/Void()`、`Type.Codec()`、`Format.Set()` 注册格式、正则属性名 **均不再生效**；`$ref` 解析失败只拒绝该位置 | [ai/src/utils/validation.ts:1,15](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/utils/validation.ts) `compile(schema,{formats,coerce:true,unresolvedRefs:"reject"})` | EXTENSIONS.md:187/205、V1.3-durable.md:515、DESIGN_THINKING_SERIES.md:156 |
| `utils/typebox-helpers.ts` **改名** `utils/string-enum.ts`（`StringEnum` 从 typebox helper 变成独立模块；本目录文档未点名旧路径，故不计失效点） | `git diff --name-status v1.3.0 4fcd17e92 -- packages/ai/src/utils/` → `R068` | 无（仅记录） |
| **Chord v2 落地**（v1.5.0 时为 `chord/src/next`，156 文件）：schema 改由 pi-schema 校验；`traceIn(options, fn, context)` 参数顺序调整；Watch 监听器改为单 change 对象；`SqliteExecutor.runCounted()`；retirement 由「结束」变为「标志」 | chord CHANGELOG [1.5.0] Breaking；tip `packages/chord/src/{watch.ts,sqlite/,state/}` | PI_SOURCE_DEEP_DIVE_2026.md §13、SOURCE_MAP.md:23 |
| **`Storage.commit()` 由 `commit(writes, adopt, ctx)` 改为 `commit(batches, receive, ctx): Promise<CommitResult>`**：一次调用存多组原子批次；`adopt` 参数消失 | [durable/src/types.ts:1391-1395](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/types.ts)；v1.3.0 为 `commit(writes, adopt, context)` | BACKEND_RUNTIME.md:57/59/315、V1.3-durable.md:294/1585/1613、JSONL_TREE_GUIDE.md:177 |
| **删除 `watchEvents()` 及 `AgentEvent`/`AgentEventStream`/`SnapshotEvent`/`MessageChange`/`ToolEventCall`（spec §9.4）**：渲染器改为「渲染状态」而非拼装事件 | v1.3.0 有 `durable/src/harness/events.ts`；tip 该文件不存在，`git grep watchEvents 4fcd17e92 -- packages/durable/src` = 0 | BACKEND_RUNTIME.md:375、DESIGN_THINKING_SERIES.md:59/182 |
| **删除 Chord state getter**：`Session.documentState()`、`Conversation.viewState()`、`Harness.taskGraph()`、`DocumentState` 类型；改用 `watchDoc()`/`Conversation.watch()`/`Harness.watchTaskGraph()`；Durable 不再用 Chord `replicatedState()` | v1.3.0 `harness/harness.ts:307 taskGraph(...)`；tip `git grep 'viewState\|documentState' packages/durable/src` = 0，`taskGraph(` in harness.ts = 0 | V1.3-durable.md:277/1363/2801/2842/2852/2889 |
| **`pi.live` 升到 version 2 再到 3**：`CompactionStatus.reason`→`trigger`；`run.turns` 必填 | [durable/src/harness/live.ts:203-204](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/harness/live.ts) `kind:"pi.live", version:3`（v1.3.0 为 `version: 1`） | V1.3-durable.md 全部 25 处 `pi.live` |
| **进度提交改为 deferred**（`CommitPersistence`）：部分回答与运行中工具输出晚于显示落库，最迟 `settings.progress.persistWithinMs`（默认 1000ms） | durable CHANGELOG [1.5.0]；tip `live.ts:239-241` | BACKEND_RUNTIME.md §3/§6 |
| **Watch/Observer 全面改名**：`subscribeCommits()` → `observeCommits()`；`Observer` 取 Chord tagged 形态；`SessionEnd`/`ReportFrom`/`FileChange`/`WatchEnd` 改为 `kind` 标签；`Watch.cancel()`→`abort()`；`FileSystem.watch()` 的 `WatchChange` → `FileChange` | tip [session/session.ts:901](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/session/session.ts)、[types.ts:1154](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/types.ts) | V1.3-durable.md:1343；BACKEND_RUNTIME.md:67（`observation.ts`） |
| **`ConversationView.entries` 变为 transcript 窗口**（fork-aware 历史 + head marker 就地追加）；`Conversation.watch(ctx, window?)` 取 `ConversationWindow`（min 50 / max 2×min） | durable CHANGELOG [1.5.0] | V1.3-durable.md 视图章节 |
| **重启受限任务不再 park 而是可见地结束**；请求在途时宿主死掉 → 该次尝试算失败，不重发 | durable CHANGELOG [1.5.0] | BACKEND_RUNTIME.md §7/§8 |
| `afterTool` 在 **每一条** 工具任务写出的结果上运行（含 `tool_unavailable`/`invalid_arguments`/`blocked`/`interrupted`/`restart_limit`/`aborted`） | [durable/src/harness/types.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/harness/types.ts) `afterTool` 文档注释 | V1.3-durable.md:2342、EXTENSIONS.md:721 |
| `SubmissionRecord` 新增 `type:"continue"`；`RunFailureReason` 新增 `nothing_to_answer`/`turn_limit` | durable CHANGELOG [1.5.0] | V1.3-durable.md 提交/inbox 章节 |
| 新特性：扩展包更新 changelog、流式渲染提速（增量解析工具参数 + 复用高亮）、`PI_SELF_UPDATE_COMMAND`、GPT-6.1 Terra | coding-agent CHANGELOG [1.5.0] | EXTENSIONS.md、RUNTIME_SERVICES.md |

### 2.3 v1.5.1（tag `dd30101cf`，2026-11-10）

| 变更 | 证据 | 影响文档 |
|---|---|---|
| **Chord v2 成为包根**：`@earendil-works/chord` 导出 v2（原 `/next`）；v1 先移到 `/old`，随后 **v1 连同 `src/old`、测试与文档整体删除** | chord CHANGELOG [1.5.1] 两条；`git cat-file -e v1.5.1:packages/chord/src/{cell,host,state}.ts` 全部失败（v1.5.0 仍在） | **SOURCE_MAP.md:143 整行 21 个文件路径、SOURCE_MAP.md:23、PI_SOURCE_DEEP_DIVE_2026.md:745-747、VERSION_ALIGNMENT.md:123** |
| Chord v1 的测试文件同步消失 | `chord/test/{replicated-state,reload,requests}.test.ts`：v1.3.0 存在 → tip 不存在 | SOURCE_MAP.md:123 |
| Chord v2：`startWorker` 去掉 `telemetry`；`createWorkers` 返回 Promise 且 worker base 构建失败即 reject；`host.reload` 重启所有受影响对象（取消原地 swap） | chord CHANGELOG [1.5.1] | PI_SOURCE_DEEP_DIVE_2026.md §13 |
| `openai-completions` 无工具但会话含工具调用/结果时 **不再发 `"tools": []`**（修 vLLM 0.20+ 400） | ai + coding-agent CHANGELOG [1.5.1] Breaking | RUNTIME_PROMPT.md tools 数组说明 |
| 新特性：`pi auth login/logout`（不启动会话）、**空闲 prompt cache warming**（≤30 分钟）、Anthropic message threads、更丰富 Mermaid、Copilot 分类器、`pi update --extensions` | coding-agent CHANGELOG [1.5.1]；新增 [ai/src/cache-warming.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/cache-warming.ts)（v1.5.1 首现） | RUNTIME_SERVICES.md、RUNTIME_PROMPT.md |
| Breaking：自定义 `GrepOperations.readFile` 不再为上下文行被调用（字段保留为 deprecated） | coding-agent CHANGELOG [1.5.1] | EXTENSIONS.md 工具实现章节 |

### 2.4 v1.5.2（tag `b4afdddf4`，2026-11-10）

| 变更 | 证据 | 影响文档 |
|---|---|---|
| 会话原目录被移动/删除时可 **fork 到当前目录**（不只是 continue） | coding-agent CHANGELOG [1.5.2] New Features（本版仅 5 条 bullet） | JSONL_TREE_GUIDE.md、RUNTIME_SERVICES.md |

### 2.5 v1.6.0（tag `faac58588`，2026-11-20）

| 变更 | 证据 | 影响文档 |
|---|---|---|
| **Signals**：`defineSignal({name,version,schema,migrate?})`，外部用 `harness.signal(...)` 或 `tx.signal(...)` 投递给活动任务 | 新增 [durable/src/signals.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/signals.ts)（v1.6.0 首现） | V1.3-durable.md 任务通信章节（原本无对应概念） |
| **工具可 park**：`execute()` 可返回 `{sleep:{checkpoint?,until?,signals?}}` 或 `{wait:{checkpoint?,on,policy}}`，唤醒后带 `api.wake`/`api.checkpoint` 重跑 | 新增 [durable/src/harness/parks.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/harness/parks.ts)（v1.6.0 首现；v1.5.2 无） | V1.3-durable.md §工具 phase 机 |
| **`beforeTool` 门禁**：hook 可返回 `{sleep:{until?,signals?}}` 在调用前 park；每次唤醒/registry 变更重跑整个 `call` phase | [durable/src/harness/types.ts:1182-1204](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/harness/types.ts)（`GateSleep`；v1.3.0 只有 `{arguments?,block?}`） | EXTENSIONS.md:720、PI_SOURCE_DEEP_DIVE_2026.md:246、V1.3-durable.md:2356 |
| **hooks 可启动任务**：`afterTools`/`onYield` 返回 `{tasks}`，作为 generation 子任务运行；`afterTools` 任务可用 `{terminate:true}` 结束 run | durable CHANGELOG [1.6.0]；tip `harness/types.ts:1134-1175` `AfterToolsDecision` | V1.3-durable.md:1087/2266/2322 |
| **`RunEndTask`/`runEndTask` 改名 `HookTask`/`hookTask`** | durable CHANGELOG [1.6.0] Breaking | V1.3-durable.md run-end 章节 |
| **codemode 命名空间来自 extension，不再靠名字前缀**：`Extension.namespace`（`ToolNamespace`）；`CodemodeNamespace`、其 `prefix`、`namespaceOf` 相关 API 移除 | [coding-agent/src/core/extensions/types.ts:560,638](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/src/core/extensions/types.ts) | EXTENSIONS.md:688/696/703/708 |
| **`Component.render()` 返回 `readonly string[]`**，`Container.render()` 子节点未变时返回同一缓存数组；就地改渲染输出的代码必须复制（tui 同步 breaking） | tui + coding-agent CHANGELOG [1.6.0] Breaking | 本目录未直接写 `Component.render()` 的返回类型，**故不计失效点**；相关自定义渲染面在 ARCHITECTURE.md:2977-2978（`renderCall/renderResult → Component`）与 EXTENSIONS.md:594，属受影响但未被否定的位置 |
| `durationMs` 语义改为「工具任务首次 run 到结果的跨度」，含 hooks/park/宕机/重跑 | durable CHANGELOG [1.6.0] | BACKEND_RUNTIME.md 用量与计时 |
| `pi.tool` → version 4、`pi.generation` → version 3；本版写的库不能被更早 Harness 打开（`task_too_old`） | durable CHANGELOG [1.6.0] | SOURCE_MAP.md:105-111「三个版本面」 |
| 新特性：GPT-6.2 Astra/Sol，Sol 成为 openai/azure/openai-codex 默认 | coding-agent CHANGELOG [1.6.0] | 模型清单类描述 |
| Chord：`createWorkers` 必须传 `store`；`telemetryIngestFacet` 需 `admit(principal)`；`HostError.query_failed` 带 `query` 取代 `table` | chord CHANGELOG [1.6.0] | PI_SOURCE_DEEP_DIVE_2026.md §13 |

### 2.6 v1.6.1（tag `ef4a1cfcc`，2026-11-25）

| 变更 | 证据 | 影响文档 |
|---|---|---|
| **tagged-union 清扫（Durable）**：工具 park `{kind:"sleep"}`/`{kind:"wait"}`；`Wrap` `{kind:"tool"|"section"}`；`onYield` 结果 `{kind:"continue"|"tasks"}`；`beforeCompact` 结果 `{kind:"decline"}`/`{kind:"summary"}`；`SignalState` `{kind:"value"|"expired"}`；`CommitResult` `{kind:"stored"|"refused"}` | durable CHANGELOG [1.6.1] Breaking；tip [types.ts:1359](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/types.ts) | V1.3-durable.md、BACKEND_RUNTIME.md 所有返回对象写法 |
| **`Conversation.submit(tx, draft)` → `admit(tx, draft)`**（`submit(draft, context)` 不变） | durable CHANGELOG [1.6.1] | V1.3-durable.md inbox/admission 图 |
| **tagged-union（Chord）**：`RolloutHost`、`PluginSource`、`SeriesResult` 加 `kind`；sync **writer epochs 移除**（`uploadSession` 不再收 `epoch`，无 `stale_epoch`） | chord CHANGELOG [1.6.1] | PI_SOURCE_DEEP_DIVE_2026.md §13 |
| coding-agent：`showCacheMissNotices` **拆成** `notices.cacheMisses` / `notices.cacheWarming` / `notices.compactionCosts` / `notices.reasoningDrops` | coding-agent CHANGELOG [1.6.1] Breaking | 本目录未点名该设置（属预防项，非失效点） |
| coding-agent：`ctx.ui.select/confirm/input` 接受 `blockedKind`（permission / question / login）；codemode 可调用 Copilot `gpt-6-luna-decisions` 与 Radius decision models | tip [coding-agent/src/cli/startup-ui.ts:174](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/src/cli/startup-ui.ts) `blockedKind` | EXTENSIONS.md:114/196/593 |

### 2.7 v1.7.0（tag `fb0fe8235`，2026-11-27）

| 变更 | 证据 | 影响文档 |
|---|---|---|
| **Chord remote contract 重写：variants 移除**。统一为 `remote(name, {version, params, hostAddress, admission?, state, methods, events, flags})`；成员由 `grantable(...)` 的准入决定；`useVariant(ref,variant)`/`TuiScope.variant()` → `useLive(ref)`/`TuiScope.live(ref)`；`VariantRef`/`VariantOf` 消失 | chord CHANGELOG [1.7.0] Breaking | PI_SOURCE_DEEP_DIVE_2026.md §13「权限变体」表述 |
| flag 标签改为 message（`defineMessages` 目录键），不再接受英文字面量；link `bound` 条目带 `granted` 取代 `variant`；**`PROTOCOL_VERSION` = 2**，旧协议 host 在握手期被拒 | chord CHANGELOG [1.7.0] | 跨进程兼容说明 |
| 命名查询参数 schema 仅允许 strict JSON（`bytes()` 叶子在声明期即拒绝） | chord CHANGELOG [1.7.0] | Chord 章节 |
| **终端会话恢复（program resume）**：兼容终端可在重启后按原 profile/工具限制/指令重开当前会话 | 新增 [tui/src/program-resume.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/program-resume.ts)（v1.7.0 首现） | PI_SOURCE_DEEP_DIVE_2026.md §11 TUI 能力清单 |
| codemode 图像生成（Radius；OpenRouter 宽高比/尺寸）；Copilot prompt caching（换 thinking level 保缓存） | coding-agent CHANGELOG [1.7.0] New Features | EXTENSIONS.md、RUNTIME_PROMPT.md |
| **安装遥测整体移除**：`/api/report-install`、`enableInstallTelemetry` 设置（及 `SettingsManager.get/setEnableInstallTelemetry()`）、`PI_TELEMETRY` | tip `git grep enableInstallTelemetry 4fcd17e92 -- packages/coding-agent/src` = **0**（v1.3.0 有 5 处，含 `settings-schema.ts`、`settings-manager.ts`） | **COVERAGE_AND_CHANGES.md:31 第 9 条现在不成立** |
| Chord `SyncFileSystem` 新增 `flushFile(path, ctx)`（fsync），对齐 Durable `FileSystem` | chord CHANGELOG [1.7.0] | BACKEND_RUNTIME.md durability 段 |

---

## 3. main 未发布变化（v1.7.0 → tip `4fcd17e92`）

**1,249 commits（2026-11-27 → 2026-12-03），未发布。** 按 README 约定单列，**不得写成已发布 API**；下列均已核对源码，但对应标签尚不存在。

| 位置 | main 的变化 | 阅读 v1.7.0 时注意 |
|---|---|---|
| Chord 文档 DSL | `defineState` → **`defineDocument`**，`self.state(def)` → **`self.document(def)`**，`StateDefinition` → `DocumentDefinition` | v1.7.0 仍是 `defineState`/`self.state` |
| Chord remote | **`ticks` 取代 `grantable(...)` 与 `flags`**：`remote(name, {…, ticks: { write: { label?, gives: ["add","edit"] }, export: {} }})`；`evolve` 增加 `addTick/removeTick/renameTick/changeTick/splitTick`；`CurrentTicks<C>` 转公开 | v1.7.0 仍是 grantable + flags |
| Chord link | link 协议升到 **version 3（后续 4）**：`hold.follows`/`follow` 携带编号 follow set | v1.7.0 是 protocol 2 |
| Chord 缓存表 | 新增 `self.cache(table, {columns,indexes,ordered,where,map,intern})`、`cache.subscribe()`、`self.subscribeCommit()`、`tx.check(read)`、`cached(cachedFacts(...))`、`self.ordered(...)`、`listOf(Row)`/`whileFollowed(schema)`、`WholeList<T>` | v1.7.0 完全没有这套 API |
| Chord surfaces | `webSurface(options, ctx)`/`tuiSurface(options, ctx)` 不再收 server host，改收 context；`WebScripts`/`TuiScripts` version 2（`{kind:"building"|"built"}`）；`applyChanges` 返回 `AppliedChanges`（含 `restartNeeded`） | v1.7.0 签名不同 |
| Chord/Durable 文件系统 | `SyncFileSystem` 的 `flushDir(path, ctx)` 变必填；`FileSystemSyncRemote` 不再自动创建 root（缺 root 写入失败 `not_found`） | v1.7.0 只有 `flushFile` |
| Durable | `FileSystem` 要求 `flushDir`；**indexed strings（task kind、submission request ID、document kind/key）改存纯文本**而非 JSON 字符串字面量；新增第二套图像处理 `@earendil-works/pi-images`（WASM）；`JsonlStorage` `fsync:true` 会先落目录名；扫描 `LIMIT` 用 `BOUND_LIMIT`；修 `observeConversation`/`observeTaskGraph` 首版本钉死 | 手写 SQL 查询与图像处理代码按 v1.7.0 写会与新格式不符 |
| ai | **`openrouter-images` 语义改名**：chat-completions 图像 API 改叫 `openrouter-chat-images`，`openrouter-images` 改指 `POST <baseUrl>/images`；自定义 `models.json` 需迁移，1.7.0 写入 model store 的图像模型加载时自动迁移；`ClassifierOptions`/`ImagesOptions` 新增 `sessionId` | v1.7.0 的 `openrouter-images` 含义不同 |
| coding-agent | **`getShellConfig()` 对 Windows Git Bash/`bash.exe` 返回 `commandTransport: "env"`**（命令走 `SHELL_COMMAND_ENV_VAR`，不再追加到 `args`）；**`SessionManager.open(path)` 不带 `sessionDir` 时，`/new`/`/fork`/`/clone` 改写到该 cwd 的默认会话目录**（而不是被打开文件所在目录）；`usesDefaultSessionDir()` 语义改为「是否给了自定义目录」，新增 `getCustomSessionDir()` | **本目录会话/存储文档最可能被改写的一条**；v1.7.0 仍是旧行为 |
| MCP | 支持 **MCP 2026-07-28 无状态 revision**（服务器拒绝 `initialize` 时启用；`mcp.json` 里 `"protocol":"2026-07-28"` 可强制）；发布 `mcp.json` JSON Schema（`"$schema": "https://pi.dev/schemas/mcp.schema.json"`） | v1.7.0 无 2026-07-28；`mcp/src/protocol/stateless.ts` 只在 tip 存在 |
| 结构 | `mcp/src` 新增 `config-schema.ts`/`input-schema.ts`/`result-schema.ts`/`model-content.ts`（tip） | SOURCE_MAP.md mcp 行 |

> **仅 changelog、源码未逐条复核**：chord 未发布段落里的性能类 Changed 条目（缓存表索引循环、`formatTime` formatter 复用、`rows()` 分页 100 行等）。**未验证**：VERSION_ALIGNMENT §5 的「空白工具输出占位」是否已发布（在 ai CHANGELOG 1.4–1.7 中未检索到对应条目）。

---

## 4. 文档失效点清单

核查方法：把文档里出现的 `packages/**` 路径逐一 `git cat-file -e 4fcd17e92:<path>` 验证存在性，再把关键类名/签名/字段/持久化版本与 tip 源码对比，并同时用大小写不敏感二次 grep 确认文档确实写过该说法。**只列「旧说法现在为假」的条目**；新版新增而文档从未提及的标识符不计入失效点。

> **注意「失效」的含义**：本目录多数源码链接固定到 `v1.3.0` tag（README/VERSION_ALIGNMENT 的约定），所以这些链接**在 GitHub 上仍然可点、仍然指向 v1.3.0 的正确内容**。下表说的失效是**「作为现行导航/现行 API 依据」已失效**，不是链接 404。SOURCE_MAP.md §8 自己写明「按官方 v1.3.0 重新清点」，因此它作为 v1.3.0 快照仍诚实；问题在于它被当作当前入口使用。

| # | 文档 | 位置 | 旧说法 | 现行事实（tip） | 源码证据 |
|---|---|---|---|---|---|
| F1 | SOURCE_MAP.md | :143 | chord 行清点 32 个文件：`cell.ts cluster.ts connection.ts contract.ts declare.ts errors.ts host.ts json.ts link.ts loader.ts manager.ts node.ts object.ts publish.ts registry.ts reload.ts remote.ts schema.ts state.ts types.ts websocket.ts wire.ts` | **其中 21 个路径已不存在**。Chord v2 目录化：`context/ contracts/ data/ delta/ documents/ host/ jobs/ link/ node/ react/ registries/ remote/ sqlite/ state/ store/ surfaces/ sync/ telemetry-ingest/ telemetry-sqlite/ tui/ web/` + `index.ts json.ts lists.ts output.ts small-set.ts telemetry.ts watch.ts`（388 文件） | `git ls-tree -r --name-only 4fcd17e92 packages/chord/src`；`git cat-file -e 4fcd17e92:packages/chord/src/cell.ts` 失败 |
| F2 | SOURCE_MAP.md | :23 | 「跨进程 state/RPC」读 `chord/src/host.ts`、`contract.ts`、`state.ts`、`link.ts` | 这四个扁平文件都不在；改读 `chord/src/host/`、`chord/src/contracts/`、`chord/src/state/`、`chord/src/link/` | 同上 |
| F3 | PI_SOURCE_DEEP_DIVE_2026.md | :745-747 | 深读清单列 `packages/chord/src/contract.ts`、`host.ts`、`state.ts` | 三条全部失效（v1.5.1 删除） | 同上 |
| F4 | SOURCE_MAP.md | :123 | Chord 测试入口 `chord/test/replicated-state.test.ts`、`reload.test.ts`、`requests.test.ts` | 三个文件 **v1.3.0 存在、tip 全部消失**（随 Chord v1 删除） | `git cat-file -e v1.3.0:…` 成功；`4fcd17e92` 失败 |
| F5 | PI_SOURCE_DEEP_DIVE_2026.md | :95 | 依赖图 `CH --> TB[TypeBox]` | tip `packages/chord/package.json` **已无 typebox**，改为 `@earendil-works/pi-schema` 1.7.0；agent/durable 同样去掉 typebox | [chord/package.json](https://github.com/earendil-works/pi/blob/v1.7.0/packages/chord/package.json) |
| F6 | PI_SOURCE_DEEP_DIVE_2026.md | :531 | 「**Contract**：用 **TypeBox** 描述输入、方法、状态、host family 和权限变体」 | schema 由 **pi-schema** 校验（TypeBox 仍作为 JSON Schema 被接受，但类型退化为 `unknown`）；「权限变体」自 v1.7.0 起 **variants 已移除** | chord CHANGELOG [1.5.0]/[1.7.0] Breaking |
| F7 | BACKEND_RUNTIME.md | :67 | 「源码：`durable/src/session/observation.ts`」 | 该文件已删除；观察面改在 `session/session.ts`（`observeCommits`）与 `types.ts` 的 `Observer`/`CommitObserver` | tip [session/session.ts:901](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/session/session.ts)、[types.ts:1154](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/types.ts)；v1.3.0 有 `session/observation.ts` |
| F8 | BACKEND_RUNTIME.md | :375 | 「源码：`durable/src/harness/events.ts`」 | 该文件已删除：Durable 侧 `watchEvents()` 与其 `AgentEvent`/`AgentEventStream`/`SnapshotEvent`/`MessageChange`/`ToolEventCall` 于 v1.5.0 整体移除（spec §9.4 取消）。**注意不要外溢**：agent-core 的 `AgentEvent`（DESIGN_THINKING_SERIES.md:59/182、ARCHITECTURE.md:1179 等）**仍然存在于 `packages/agent/src/types.ts`**，那些引用没有失效 | tip 无 `harness/events.ts`；`git grep watchEvents 4fcd17e92 -- packages/durable/src` = 0 |
| F9 | BACKEND_RUNTIME.md / V1.3-durable.md / JSONL_TREE_GUIDE.md | :57,:59,:315 / :294,:1585,:1613 / :177 | 提交协议写成 `commit(writes)` + `adopt`（单批写入 + 内存 adopt） | 现行 `commit(batches: readonly (readonly StorageWrite[])[], receive, context): Promise<CommitResult>`；**`adopt` 参数不存在**；`CommitResult` 是 `{kind:"stored"|"refused"}` tagged union | [types.ts:1391-1395](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/types.ts)、:1359 |
| F10 | V1.3-durable.md | :1343 | `Session` 接口 `+subscribeCommits(listener)` | 改名 **`observeCommits(observer)`**，observer 形态 `{advance(publication, ctx), end(end)}`，返回 `{detach()}` | session.ts:901 |
| F11 | V1.3-durable.md | :277, :1363 | `Conversation.+viewState(context)`；`HarnessImpl.-taskGraph: TaskGraphView` | `Conversation.viewState()`、`Harness.taskGraph()`、`Session.documentState()`、`DocumentState` **全部删除**；用 `watchDoc()`/`Conversation.watch()`/`Harness.watchTaskGraph()` | tip `git grep 'viewState\|documentState' packages/durable/src` = 0；`taskGraph(` 在 harness.ts = 0（v1.3.0 `harness.ts:307` 有） |
| F12 | V1.3-durable.md | :2801, 2842, 2852, 2889 | 以 **`ReplicatedState`** 描述 Durable 侧状态复制 | Chord 侧已无该类型，Durable 也已不再使用 `replicatedState()` | tip `git grep ReplicatedState packages/chord/src` = 0 |
| F13 | V1.3-durable.md | :1810, 2317, 2319 | 「`retry`/`poll` 的 `runtime.sleep()` 是该 invocation 内的等待」 | `TaskRuntime.sleep()` **v1.4.0 移除**；改为 `sleepUntil(until, checkpoint, ctx)` 或 commit 返回 `{status:"sleeping"}` | tip types.ts:368 |
| F14 | V1.3-durable.md | :2032, 2275 | 调度状态四态 `pending / running / waiting / terminal` | **五态**：新增 `sleeping`（可只等信号，`until` 在 v1.6.0 起可选） | tip types.ts:689,719,239 |
| F15 | V1.3-durable.md | 全文 25 处 `pi.live` | `pi.live` 结构按 version 1 描述 | **`pi.live` 现为 version 3**：v2 把 `CompactionStatus/Failure.reason` 改名 `trigger`，v3 给 `run` 加必填 `turns`；旧代码读新库会失败 | [live.ts:203-204](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/harness/live.ts)（v1.3.0 为 `version: 1`） |
| F16 | V1.3-durable.md :515（`PREP --> VALIDATE[TypeBox schema 校验]`）| — | 工具参数由 **TypeBox validator** 校验 | 由 **pi-schema** `compile(schema,{formats,coerce:true,unresolvedRefs:"reject"})` 校验；TypeBox 的 `Refine/BigInt/Undefined/Void/Codec/Format.Set/正则属性名` **不再作用于工具参数** | [ai/src/utils/validation.ts:1,15](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/utils/validation.ts) |
| F17 | EXTENSIONS.md | :187, :205 | 扩展示例 `import { Type } from "typebox"` + `parameters: Type.Object({...})` | 示例**仍能编译运行**（coding-agent 的 `ToolDefinition` 仍是 `<TParams extends TSchema>`），但**校验语义已变**（见 F16），且 pi-ai 的 `Tool` 已是 `TParameters extends object`；官方迁移写法是 `obj({…})` from `@earendil-works/pi-schema` | [coding-agent/src/core/extensions/types.ts:605,617](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/src/core/extensions/types.ts)；[ai/src/types.ts:803-807](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/types.ts) |
| F18 | ARCHITECTURE.md | :2963 注解 `// TypeBox JSON Schema` | 把 `parameters` 注解成「TypeBox JSON Schema」 | 对 **coding-agent 扩展 API 仍然正确**（`TParams extends TSchema`）；对 **pi-ai / Durable `defineTool()` 不再正确**（任意 JSON Schema + pi-schema 定类型） | 同 F17 |
| F19 | EXTENSIONS.md:720 / PI_SOURCE_DEEP_DIVE_2026.md:246 / V1.3-durable.md:2356 | — | Durable `beforeTool` 「可 block 或返回 `arguments`」 | 现在还接受 **`{sleep: GateSleep}`**（park 门禁），且 park 形态是 tagged `{kind:"sleep"|"wait"}` | [harness/types.ts:1182-1204](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/harness/types.ts) |
| F20 | BACKEND_RUNTIME.md | :462 | 「`terminate?: true` **仍是**其公开类型；`modelOverrides` 属 main 未发布，不能倒灌」 | **两条都已成为发布事实**：`terminate?: boolean` 与 `compaction.modelOverrides` 自 **v1.4.0** 起存在 | tip `harness/types.ts:198`；`v1.4.0:harness/compaction.ts:261-264` |
| F21 | VERSION_ALIGNMENT.md | :129-136（§5 表） | 「main 的未发布变化」：摘要取消 maxTokens、`compaction.modelOverrides`、`terminate?: boolean` | **前三行全部已发布（v1.4.0）**；仅「空白工具输出占位」**未验证** | coding-agent CHANGELOG [1.4.0] New Features；上述源码 |
| F22 | COVERAGE_AND_CHANGES.md | :31（第 9 条） | 「coding-agent telemetry 文件是安装遥测**选择**」 | 安装遥测**已被移除**：`/api/report-install`、`enableInstallTelemetry`、`get/setEnableInstallTelemetry()`、`PI_TELEMETRY` 在 tip 全部为 0 命中（v1.3.0 有 5 处） | `git grep -c enableInstallTelemetry 4fcd17e92 -- packages/coding-agent/src` = 0 |
| F23 | README.md:29 / PI_SOURCE_DEEP_DIVE_2026.md:81,693 / SOURCE_MAP.md:131 / V1.3-durable.md:132 / COVERAGE_AND_CHANGES.md:11 / ARCHITECTURE.md:16 | — | 「**11 个** workspace 包」 | **12 个**：新增 `packages/schema`（`@earendil-works/pi-schema`，src 43 文件），首现 v1.5.0 | `git ls-tree --name-only 4fcd17e92 packages/` |
| F24 | SOURCE_MAP.md | :87 | Durable 物理后端 = `storage/jsonl/storage.ts` 或 `storage/sqlite/storage.ts`（两选） | 现行 **5 个**：memory、jsonl、sqlite、**indexeddb**（v1.4.0 新增）、**store/**（v1.5.0 新增，`StoreStorage`） | [storage/store/index.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/storage/store/index.ts)、`storage/indexeddb.ts` |
| F25 | SOURCE_MAP.md | :149 | mcp：18 文件，子目录 `oauth/ protocol/ testing/ transports/` | 33 文件，新增 `config-schema.ts naming.ts output-limit.ts`（v1.6.0），tip 再加 `input-schema.ts result-schema.ts model-content.ts protocol/stateless.ts` | `git ls-tree -r --name-only 4fcd17e92 packages/mcp/src` |
| F26 | PI_SOURCE_DEEP_DIVE_2026.md | :111（telemetry 行） | telemetry = 「vendor-neutral span/event/schema contracts」，6 文件 | 8 文件（新增 `metrics.ts`、`render.ts`）；契约在 v1.4.0 破坏式改动：`TelemetrySpan.addLink()` 必实现、能力走 `TelemetryContext.metrics/.propagation` | `git ls-tree -r --name-only 4fcd17e92 packages/telemetry/src` |
| F27 | PI_SOURCE_DEEP_DIVE_2026.md | :623（TUI 能力清单） | 列举 TUI 能力：layout tree / viewport / 差分渲染 / 终端能力探测 / Kitty-iTerm2 图片 / 编辑器 / Markdown / autocomplete / overlay / 原生剪贴板。**属清单不完整，不是错误论断** | v1.7.0 起还应包含 **program resume**（终端级会话恢复，新文件 `tui/src/program-resume.ts`） | `git cat-file -e v1.7.0:packages/tui/src/program-resume.ts` 成功、`v1.6.1` 失败 |
| F28 | V1.3-durable.md:2342（并对照 EXTENSIONS.md:721 的 `afterToolCall`） | — | `afterTool` 只在「已执行调用」的结果上运行 | v1.5.0 起 **每条** 工具任务写出的结果都跑：含 `tool_unavailable`/`invalid_arguments`/`blocked`/`interrupted`/`restart_limit`/`aborted`/`abandoned`；重启到上限后 hooks 不再运行 | [harness/types.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/harness/types.ts) `afterTool` 注释 |
| F29 | SOURCE_MAP.md | :142、:147（§8 包清点表） | ai 行写 `199` 个 src 文件、env 行写 `8` 个并逐个列出文件名 | ai 现为 **222**；env 现为 **9**（新增 `src/process.ts`，v1.5.1 首现）。整张表按 v1.3.0 生成，需重跑 | `git ls-tree -r --name-only 4fcd17e92 packages/ai/src \| wc -l`；同 env；`git cat-file -e v1.5.1:packages/env/src/process.ts` 成功、v1.5.0 失败 |
| F30 | PI_SOURCE_DEEP_DIVE_2026.md:531 等 Chord 权限描述处 | — | 「Principal 拿到不同 **facet/权限变体**」 | v1.7.0 **variants 移除**，改 `grantable` + admission；tip 又改为 **ticks**，link 协议 2 → 3（→4） | chord CHANGELOG [1.7.0] + Unreleased |

**失效点合计：30 条**（10 条「路径/文件已不存在」、12 条「签名或字段改名/语义变化」、5 条「整块机制删除」、3 条「计数与清单过期」）。

> **明确不构成失效点的区域**（已 grep 确认文档从未写过这些新名字，因此无需改写）：`showCacheMissNotices`、`enableInstallTelemetry`、`PI_TELEMETRY`、`pi auth`、`selfUpdateCommand`、`cacheWarming`、`--session-dir`、`SessionManager.open`、`defineDoc`/`checkpointWhen`、`CodemodeNamespace`/`namespaceOf`、`WatchEnd`/`WatchHandle`/`WatchChange`、`restartLimit`/`parked`、`TaskInspection`、`RunEndTask`、`SnapshotEvent`/`MessageChange`/`ToolEventCall`、`beforeCompact`/`onYield` 的新形态。这些只作为 §2 的变更记录存在。

---

## 5. 仍然成立的部分

这些是本轮**主动复核过、tip 依然成立**的结论，不必重写：

| 结论 | 复核方式 |
|---|---|
| **CLI 会话 JSONL schema 未变**：`session-manager.ts` 的 `SessionEntry` 联合仍是 `message / thinking_level_change / model_change / usage / compaction / branch_summary / custom / custom_message / context_edit / label / session_info`，`SessionHeader` 仍独立 | 对比 `v1.3.0` 与 tip 的 `type: "..."` 声明列表（行号 44-183 完全一致）→ JSONL_TREE_GUIDE.md §3、§10.1、§10.4 示例仍可用 |
| **`leafId` 是 SessionManager 游标，不存在 `type:"leaf"`** | tip 联合中无 leaf |
| **Durable JSONL 与 CLI JSONL 是两种格式**；Durable JSONL `FORMAT_VERSION` 仍为 **1** | `storage/jsonl/storage.ts:31` |
| **agent-core 的 `beforeToolCall` 仍是 `{block?, reason?, terminate?}`**（不含改参/改结果） | [agent/src/types.ts:66-76](https://github.com/earendil-works/pi/blob/v1.7.0/packages/agent/src/types.ts) → COVERAGE_AND_CHANGES.md:27、EXTENSIONS.md:140、ARCHITECTURE.md:1265 仍对 |
| `prepareArguments → validateToolArguments → beforeToolCall → execute → afterToolCall` 这条 CLI 顺序仍成立 | ARCHITECTURE.md:1469-1475；tip `validation.ts:37,54` |
| **包边界与主要入口文件仍在**：`agent/{agent-loop,agent,proxy,types}.ts`、`coding-agent/core/{agent-session,session-manager,messages,settings-manager,trust-manager,resource-loader,project-trust,sdk}.ts`、`core/extensions/{types,runner}.ts`、`core/compaction/branch-summarization.ts`、`modes/print-mode.ts`、`rpc-entry.ts`、`durable/harness/{scheduler,registry,view,harness}.ts`、`chord/src/output.ts`、`env/{connection,remote-env,ssh,terminal,watch}.ts`、`tui/{tui,layout}.ts`、`env/daemon/src/frame.rs` | 逐个 `git cat-file -e 4fcd17e92:<path>` 通过 |
| **`kimi-coding` 仍走 OpenAI Chat Completions，base URL 仍是 `https://api.kimi.com/coding/v1`** | tip [providers/kimi-coding.ts:22](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/providers/kimi-coding.ts) → PI_SOURCE_DEEP_DIVE_2026.md:787、V1.3-durable.md:792 仍对 |
| **coding-agent 内置工具仍用 TypeBox schema**（bash/edit/find/grep/ls/read/write） | tip `core/tools/*.ts` 导入 `from "typebox"` → RUNTIME_PROMPT.md:473 仍对 |
| **两套执行路径（CLI 直接循环 vs Durable task/phase）并存**这一根本框架成立 | `agent/` 与 `durable/harness/` 结构未合并 |
| **不能宣称 exactly-once；Durable 恢复只在存储与策略都安全时重跑** | 核心不变；但需注意新增的 park/restart-limit 语义（§2.5、F14） |
| JSONL 默认不 fsync —— 仍然成立，且 tip 正在**加强** fsync（`flushDir`、`JsonlStorage fsync:true`），方向一致 | Unreleased durable 条目 |
| project trust ≠ OS sandbox；QuickJS 不自动提供 OS 隔离 | 未见反向变化 |
| 测试映射大多有效：`agent/test/agent-loop.test.ts`、`coding-agent/test/agent-session-auto-compaction-queue.test.ts`、`durable/test/session-checkpoints-migrations.test.ts` | 均存在 |

---

## 6. 建议

### 6.1 必须重新对齐的文档（按优先级）

1. **SOURCE_MAP.md** —— 失效最集中（§1 表格 2 行、§4 阅读顺序、§6 测试映射、§8 整张包清点表）。§8 需按 tip 重新生成，chord 行要按 v2 目录结构重写，并补 `schema` 行；§1 的 `chord/src/host.ts` 类条目全部改指目录。
2. **V1.3-durable.md** —— 见 §6.2。
3. **BACKEND_RUNTIME.md** —— `observation.ts`/`events.ts` 两处链接已失效；提交协议 `commit(writes, adopt)` 需改成 `commit(batches, receive, ctx)`；§11.4「不提前使用 main 的未发布配置」整节应删或改写为「v1.4.0 已发布」。
4. **PI_SOURCE_DEEP_DIVE_2026.md** —— 「11 包」两处、`CH --> TB[TypeBox]`、§13 Chord 概念（Contract/权限变体）、§14.3 深读清单三条 chord 路径、§11 TUI 能力清单。
5. **EXTENSIONS.md** —— 在 :187/:205 示例上方加一段「TypeBox 仍可编译，但校验语义变了（pi-schema；Refine/Codec/Format.Set 失效）」；`beforeTool` 段补 `{sleep}` 门禁；补 `ToolNamespace`。
6. **COVERAGE_AND_CHANGES.md** —— 第 9 条（安装遥测）作废；「11 个包」改 12。
7. **RUNTIME_PROMPT.md / RUNTIME_SERVICES.md / SKILLS_LIFECYCLE.md** —— 结构类结论基本成立，只需把版本横幅从「v1.3.0」改成「基线 v1.3.0，未对齐 v1.7.0，见变更对照」。

### 6.2 `V1.3-durable.md` 怎么处理

- **它对应且只对应 v1.3.0**（文首已写 tag `71023aec1`，核验 2026-10-19）。**不要**把它当作「Pi 当前统一设计文档」。
- 建议：**保留原文 + 文首加版本边界声明**（「本版按 v1.3.0 写；v1.4–v1.7 的断代改动见 CHANGES_v1.3_to_v1.7.md」），不逐段重写——4,058 行逐段改的成本高，且它作为「设计意图/为什么」的价值不随 API 改名消失。
- **已被 v1.4–v1.7 推翻、读时必须对照本页的段落**：
  - 提交协议（`commit(writes, adopt)`、`Storage.commit` 时序图，:294/:1585/:1613）
  - 观察面（`subscribeCommits`、`viewState`、`taskGraph`、`ReplicatedState`）
  - 任务状态机（四态、`runtime.sleep()`）→ 五态 + `sleepUntil` + park
  - 工具 hook（`beforeTool` 只能 block/改参、`afterTool` 只跑已执行调用）
  - `pi.live` 全部时序图（version 1 → 3；`run.turns`、`trigger`）
  - `TypeBox schema 校验`（:515）
  - 重启/崩溃恢复段（新增 restart-limit 可见结束、在途请求不重发）
- 若要继续把它当作「现行文档」用，唯一稳妥做法是**新写 `V1.7-durable.md`**，而不是就地修补。

### 6.3 `version-audit/` 是否补 `2026-12-03.json`

**建议补，但本轮未写**（按任务约定）。理由：该目录已经是本仓库的审计记录惯例——`VERSION_ALIGNMENT.md` §7 明确「生成机器可读源码差异证据」，README.md 与 VERSION_ALIGNMENT.md §1 都点名引用 [version-audit/2026-10-17.json](./version-audit/2026-10-17.json)。补一份同体例的 `2026-12-03.json` 可固化本轮事实，字段沿用旧文件即可：

```
checked_on / timezone / release(v1.7.0, tag commit fb0fe8235…, published_at)
baseline_commit = 71023aec1…      # v1.3.0
tip_commit      = 4fcd17e92…      # 2026-12-03，未发布
local_head      = c2a571d43…      # 本地垃圾提交；packages/ 与 tip 完全一致
per_version     = [{tag, tag_commit, date, commits, diff_shortstat}]   # 见 §1.2
packages        = [{package, files_v1_3_0, files_tip, release_package_version:"1.7.0"}]  # 见 §1.3
failure_points  = ["F1"…"F30"]    # 见 §4
```

**不建议**复制旧文件里「逐文件 SHA-256」那部分：v1.3.0→tip 的 `packages/` 改动面在 1,500+ 文件量级，逐文件哈希没有可读性收益；按包 + 按版本聚合（§1.2/§1.3）更有用。

### 6.4 阅读顺序调整建议

在 README.md 的推荐阅读路径里，把 `CHANGES_v1.3_to_v1.7` 插在 `VERSION_ALIGNMENT` 之后、`V1.3-durable` 之前，并把 `V1.3-durable` 的说明从「v1.3 + Durable 统一设计文档」改成「**v1.3.0 基线**统一设计文档（v1.4–v1.7 断代见变更对照）」。

### 6.5 本轮边界（未做的事）

- 未修改源码仓（含 5 个脏文件，一律未动）；未 checkout、未 commit、未 pull。
- 未运行 build/test，未调用任何 Provider。
- 未逐行核验每个 Provider adapter 的请求字段、第三方 Pi 插件仓库、`pi-architecture/` 上层产品文档。
- 未发布标签之后的变化（§3）按定义**可能继续变化**，不会自动改变本页基线。
- changelog 的性能类 Changed 条目与「空白工具输出占位」标为**未验证**（见 §2、§3）。

---

## 复核更正（2026-12-03 · 就地重写落地时的实测）

> 重写 agent 按约定**没有改本文**（本文是工作清单），把它撞出的错误写进 `version-audit/2026-12-03.json`。下面 10 条是我**自己重新测过**后确认成立的，逐条给出可复现命令的结论。本地 clone：`pi` @ HEAD `c2a571d43`（提交信息 `111111`，其父即上游 tip `4fcd17e92`），`git describe` = `v1.7.0-1250-gc2a571d43`；`git diff --stat 4fcd17e92 c2a571d43 -- packages/` 为空。

### 1. 「`adopt` 参数消失」不存在——`adopt` 从来不是 `commit` 的参数

`v1.3.0:packages/durable/src/types.ts:1063` 原文即
`commit(writes: readonly StorageWrite[], context: Context): Promise<Seq>;`
只有两个参数。**F9 的「签名从 `commit(writes, adopt)` 变成 …」是本文自己虚构的中间态。**

### 2. F14 的「四态 → 五态」错：v1.3.0 已是 **5** 个成员

只数 `export type TaskState<S, R> = …` 这个 union 内的 `status:`（全文 grep 会把 `NextTaskState`、`Extract<…>` 等旁支算进来）：

| ref | union 成员 |
|---|---|
| v1.3.0 | `pending / running / waiting / completing / terminal` = **5** |
| v1.4.0 | 上 5 **+ `sleeping`** = 6 |
| v1.7.0 | 6（`until?` / `signals?` 是 v1.6.0 起可选） |

所以「四态→五态」是本文漏写 `completing`；**真正的增量是 `sleeping`，在 v1.4.0 加入**。

### 3. F14 的证据行号：v1.7.0 `sleeping` 在 `types.ts:719`，不是 `:689`

`git show v1.7.0:packages/durable/src/types.ts` 里 `:689` 是 `pending`，`:719` 才是 `sleeping`，`:727` 是 `completing`；v1.4.0 的 `sleeping` 在 `:627`。
（注意要用 `status: "…"` 而不是 `kind: "…"`——`kind:` 写法在这两个文件里不存在，用它 grep 会全空。）

### 4. `pi.live` 的 version：**1 → 3**，version 2 从未出现在任何 tag

| ref | `harness/live.ts` 里的 `version:` | 行 |
|---|---|---|
| v1.3.0 | **1** | :113 |
| v1.4.0 | **1** | :113 |
| v1.5.0 | **3** | :196 |
| v1.7.0 | **3** | :204 |

写「1→2→3」会让人以为存在过 version 2 的已发布形态。

### 5. §2.5/F29 SQLite migrations：**v1.7.0 只有 1→2**，version 3 只在未发布 tip

`git grep -hn -A2 "version:" <ref> -- packages/durable/src/storage`：v1.3.0 = `1`；v1.4.0/v1.7.0 = `1,2`；`4fcd17e92` = `1,2,3`（`version: 3` = `plainIndexedStrings`）。
**方法警告**：我第一遍对整个 `packages/durable` grep `version: [0-9]+`，得到 `0..4` 的假序列——那是别的 `version:` 字段混进来的。必须限定到 `src/storage`。

### 6. §3 `mcp` 包的文件首现点全部偏后一个版本

`naming.ts` / `output-limit.ts` / `input-schema.ts` / `config.ts` 首现 **v1.5.1**（不是 v1.6.0）；`result-schema.ts` / `model-content.ts` 首现 **v1.6.1**；`config-schema.ts` **只在 tip**，v1.7.0 没有。

### 7. §3 `pi-images` 不是 `packages/*` 包

它只存在于 tip 的 `packages/durable/src/images/pi-images/`（tip `ls-tree` 命中 7 个文件），**v1.7.0 完全没有**（`ls-tree v1.7.0 -- packages/durable | grep -c images/pi-images` = 0），且 v1.7.0 的 `durable/package.json` 里也没有该依赖。写成「新增 package `pi-images`」错两处。

### 8. F17 行号差一行

`v1.7.0:packages/coding-agent/src/core/extensions/types.ts`：`/** Parameter schema (TypeBox) */` 在 **`:616`**，`export interface ToolDefinition` 在 **`:605`**。本文引的 `:605/:617` 各差一行。

### 9. F9 引的 `JSONL_TREE_GUIDE.md:177` 不是签名失效

该行只是指向 `JsonlStorage.commit` 的源码链接（目标文件仍在）；**全文 grep `adopt` = 0**，没有任何「`commit(writes, adopt)`」表述。按「链接可用性」处理即可，别当成签名断言失效。

### 10. §1.3 漏了一层：`apps/*` glob 早已声明，目录却很晚才出现

`package.json` 的 `workspaces` 里 `apps/*` 从 **v1.3.0** 就在；`apps/` 目录**首次出现于 v1.5.1**（`apps/p2`、`apps/p3`），v1.6.0 加 `apps/p2-mac`，tip 有 6 个（`p2-mac / p2 / p3-mac / p3-windows / p3 / p4`）。所以「workspace glob」与「workspace 实际目录」是两个时间线。

### 附：本轮扫描的两类噪声（不改，记录以免下轮重复排查）

- `V1.3-durable.md:1896`、`:2049` 被「链接」正则命中，实为 **mermaid / 代码块内**的文本，不是 markdown 链接。
- `pi-plugins-design.md:74/80` 引 `pi-plan-collaboration.png` / `pi-plan-sequence.png` **文件不存在**——这是**既有**缺陷（`git show HEAD:pi-agent/pi-plugins-design.md` 已含该引用），本轮未触碰该文件。
