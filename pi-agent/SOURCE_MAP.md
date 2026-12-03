# Pi 源码索引：按问题找文件

> 这是面向源码阅读的导航，不是把每个文件逐行重述。
>
> **导航基线（2026-12-03 重跑）**：官方最新发布 **`v1.7.0`** / tag commit `fb0fe823539f6d04850f6e34748c01f01f212e1f`（2026-11-27）。本页 §1/§4/§5/§6/§7/§8 已按 `v1.7.0` 重新核对，源码链接固定到该 tag。**未发布 tip** `4fcd17e92adaf1595e206768dbbd2904b1147595`（2026-12-03；本地 `c2a571d43` 的父提交，其 `packages/` 与 tip 逐字节一致）造成的额外差异单列在 [CHANGES_v1.3_to_v1.7.md](./CHANGES_v1.3_to_v1.7.md) §3，本页不把它当作已发布 API。
>
> 上一轮的 v1.3.0 基线（tag commit `71023aec1546d6d677a65669c5665c0927ce0dd0`，2026-10-17 核验）见 [VERSION_ALIGNMENT.md](./VERSION_ALIGNMENT.md)；v1.3.0 → v1.7.0 的断代改动与 30 条失效点见 [CHANGES_v1.3_to_v1.7.md](./CHANGES_v1.3_to_v1.7.md)。

## 1. 模块边界总表

| 想回答的问题 | 先读 | 再读 |
|---|---|---|
| Agent 为什么会继续请求 | `packages/agent/src/agent-loop.ts` `runLoop` | `packages/agent/test/agent-loop.test.ts` |
| 工具为什么并行/串行 | `agent-loop.ts` `executeToolCalls` | `agent/src/types.ts` `AgentTool.executionMode` |
| 模型实际看到什么 | `coding-agent/src/core/agent-session.ts` `_installAgentRequestProjection` | `session-manager.ts`, `ai/src/utils/transcript.ts` |
| Prompt 如何增量更新 | `coding-agent/src/core/system-prompt.ts` | `agent-session.ts` `_preparePromptAndToolLoadout` |
| 会话如何分支和恢复 | `coding-agent/src/core/session-manager.ts` | `core/messages.ts`, `agent-session-tree-navigation.test.ts` |
| 自动压缩如何决定切点 | `coding-agent/src/core/compaction/` | `agent-session.ts` `_checkCompaction` |
| Provider 如何统一 | `ai/src/models.ts` | `ai/src/api/`, `ai/src/providers/`, `ai/src/auth/` |
| MCP 如何接工具 | `mcp/src/client.ts` | `coding-agent/src/extensions/mcp/` |
| Code Mode 如何限制脚本 | `codemode/src/runtime/` | `coding-agent/src/extensions/codemode/` |
| Durable 任务如何恢复 | `durable/src/harness/scheduler.ts` | `durable/src/types.ts`, `registry.ts` |
| Durable 模型请求如何分 phase | `durable/src/harness/generation.ts` | `compaction.ts`, `tool.ts` |
| Durable 上下文如何生成 | `durable/src/harness/context.ts` | `entries.ts`, `documents.ts` |
| JSONL 后端如何提交 | `durable/src/storage/jsonl/storage.ts` | `storage/memory.ts` |
| SQLite 后端如何提交 | `durable/src/storage/sqlite/storage.ts` | `sqlite/migrations.ts`, runtime adapters |
| 跨进程 state/RPC 如何工作 | `chord/src/host/`（`host.ts`、`reference.ts`、`facet.ts`）, `chord/src/contracts/`（`contract.ts`、`declare.ts`） | `chord/src/state/`, `chord/src/delta/`, `chord/src/link/` |
| 工具参数由谁校验 | `ai/src/utils/validation.ts`（`compile(schema,{formats,coerce:true,unresolvedRefs:"reject"})`） | `packages/schema/src/`（`compiler.ts`、`builders.ts`、`formats/`） |
| Durable 任务为什么会停住不跑 | `durable/src/harness/parks.ts`, `durable/src/signals.ts` | `durable/src/types.ts` 的 `sleeping` 状态与 `TaskRuntime.sleepUntil()` |
| SSH 远程执行如何恢复连接 | `env/src/connection.ts` | `env/src/remote-env.ts`, `daemon/src/frame.rs` |
| 项目资源什么时候可信 | `coding-agent/src/core/trust-manager.ts` | `project-trust.ts`, `resource-loader.ts` |
| 扩展如何影响一轮请求 | `coding-agent/src/core/extensions/runner.ts` | `extensions/types.ts`, `agent-session.ts` |
| 终端 UI 如何渲染 | `tui/src/tui.ts` | `tui/src/layout.ts`, `components/`, `terminal-image.ts` |

## 2. Agent Core 精确阅读顺序

```text
packages/agent/src/types.ts
  AgentMessage / AgentContext / AgentEvent / AgentLoopConfig / AgentTool
      ↓
packages/agent/src/agent-loop.ts
  agentLoop → runAgentLoop → runLoop → streamAssistantResponse
      ↓
packages/agent/src/agent.ts
  state reducer、pending queues、prompt/continue、事件订阅
      ↓
packages/agent/src/proxy.ts
  代理/包装不同 Agent 实例时的边界
```

`agent-loop.ts` 里的 `streamAssistantResponse` 是消息变换的最后一道边界：

```text
AgentMessage[]
  -- transformContext --> AgentMessage[]
  -- convertToLlm --> Message[]
  -- normalizeContext --> LLM Context
  -- streamFn --> AssistantMessageEvent stream
```

## 3. Coding Agent 精确阅读顺序

```text
src/main.ts / cli.ts
  -> core/sdk.ts
  -> core/agent-session-runtime.ts
  -> core/agent-session-services.ts
  -> core/agent-session.ts
      -> settings / model-runtime / resource-loader / extensions / tools
      -> agent-core
  -> core/session-manager.ts
  -> modes/{print-mode,json-event}.ts 或 rpc-entry.ts
```

常见的“入口错觉”：

- `sdk.ts` 创建 Agent 和 AgentSession，但不是每个模式都从同一个 UI 入口进入。
- `AgentSession.prompt()` 先处理 extension command（`/foo`），再处理 input handlers、skill/template expansion，最后才进入 Agent run。
- Agent event 的 `_handleAgentEvent()` 先给 extension，再给 public listeners，然后在 `message_end` 处持久化；因此“监听到消息”和“写入 session”的相对顺序是有设计的。

## 4. Durable 精确阅读顺序

```text
src/types.ts
  TaskState（pending/running/waiting/sleeping/completing/terminal）
  TaskDefinition / TaskRuntime（含 sleepUntil()）/ Storage / CommitResult
      ↓
src/session/session.ts + transaction.ts
  mutation line / committed publication / failure guard / observeCommits()
      ↓
src/storage/memory.ts
  reference commit semantics
      ↓
src/storage/jsonl/storage.ts 或 storage/sqlite/storage.ts
  physical backend（v1.4.0 起还有 storage/indexeddb.ts，v1.5.0 起还有 storage/store/）
      ↓
src/harness/harness.ts
  Conversation facade + TaskScheduler wiring
      ↓
src/harness/scheduler.ts
  reserve / running / waiting / sleeping / abort cascade / recovery
      ↓
src/harness/registry.ts
  built-in tasks: GenerationTask / ToolTask / CompactionTask
      ↓
src/harness/generation.ts + tool.ts + compaction.ts
  concrete phase machines
      ↓
src/harness/parks.ts + src/signals.ts（v1.6.0 起）
  工具与门禁的 park：{kind:"sleep"|"wait"}、唤醒后重跑整个 phase、signal 读取
```

`Storage.commit()` 的签名在 v1.5.0 变过：v1.3.0 是 `commit(writes, context): Promise<Seq>`；v1.5.0 起是 `commit(batches, receive, context): Promise<CommitResult>`，`CommitResult = {kind:"stored", stored} | {kind:"refused", stored, refused}`。`adopt` 作为参数在两个版本里都不存在（内存 adopt 是 Session 内部动作）。读旧材料按这条边界对齐，详见 [BACKEND_RUNTIME.md §2.1](./BACKEND_RUNTIME.md#21-session-的-mutation-line)。

## 5. Durable 的三个版本面

| 版本面 | 位置 | 影响 | v1.7.0 实测值 |
|---|---|---|---|
| npm/workspace package | `packages/*/package.json` | 安装和依赖解析 | 全部 `1.7.0`（tip 仍是 `1.7.0`：v1.7.0 之后未再发版） |
| task definition | `TaskDefinition.version` | input/checkpoint migration | `pi.generation` = 3、`pi.tool` = 4、`pi.compaction` = 1（v1.3.0 为 1 / 2 / 1） |
| storage schema | `FORMAT_VERSION` 或 SQLite migrations | 物理数据读取/升级 | JSONL `FORMAT_VERSION = 1`（各版本都未变）；SQLite migrations **1 → 2**：v1.7.0 只有这两条，v2 给 `tasks.status` 的 CHECK 加 `sleeping`（v1.3.0 只有 1，且其 CHECK 里没有 `sleeping`）。未发布 tip 另加 **v3**（indexed string 改存纯文本），v1.7.0 读不到 |

调试恢复问题时必须记录三者，不能只说“Pi 版本”。

**升级方向不可逆**：SQLite 打开即迁到当前最高 schema（v1.7.0 是 v2，未发布 tip 是 v3），之后不能回滚到 v1.3.0 及更早。task definition 版本同理：调度器按 `task.definition.version < record.version` 判 `task_too_old` 并把该任务置 blocked（v1.7.0 `harness/scheduler.ts:101`、`:2193`），所以用较新版本写过的库不能交给更早的 Harness 打开。

## 6. 关键测试映射

| 子系统 | 测试 |
|---|---|
| Agent loop | `packages/agent/test/agent-loop.test.ts`, `agent.test.ts` |
| CLI session | `packages/coding-agent/test/agent-session-*.test.ts`, `session-*.test.ts` |
| compaction | `coding-agent/test/agent-session-auto-compaction-queue.test.ts` |
| Durable generation/tool | `durable/test/harness-generation.test.ts`, `harness-nested-tools.test.ts` |
| Durable recovery | `durable/test/session-checkpoints-migrations.test.ts` |
| Durable backends | `durable/test/jsonl-storage.test.ts`, `sqlite-migrations.test.ts` |
| Chord（v2） | `chord/test/host/host.test.ts`, `chord/test/contracts/contract.test.ts`, `chord/test/state-value.test.ts`, `chord/test/link/`, `chord/test/store/`（v1.3.0 的 `replicated-state/reload/requests.test.ts` 已随 Chord v1 一起删除） |
| pi-schema | `schema/test/validator.test.ts`, `builders.test.ts`, `typebox-static.test.ts`, `conformance.test.ts` |
| Durable park / signals / hook tasks | `durable/test/harness-tool-parks.test.ts`, `harness-signals.test.ts`, `harness-hook-tasks.test.ts` |
| Durable store / indexeddb 后端 | `durable/test/store-storage.test.ts`, `indexeddb-storage.test.ts` |
| Code Mode | `codemode/test/worker-lifetime.test.ts`, `portable.test.ts` |
| MCP | `mcp/test/client.test.ts`, `streamable-http.test.ts`, `oauth.test.ts` |
| Remote env | `env/test/conformance.test.ts`, `remote.test.ts`, `terminal.test.ts` |
| TUI | `tui/test/editor.test.ts`, `tui-alt-screen.test.ts`, `markdown.test.ts` |

## 7. 本次核对的边界

已按源码核对：**12 个 `packages/*` 包**（v1.5.0 起新增 `packages/schema` = `@earendil-works/pi-schema`；另自 v1.5.1 起仓库根还有 `apps/*` workspace，不计入本目录的 `packages/` 清点范围）、`packages/*/src` 主要入口、coding-agent core/extensions、Durable harness/session/storage/env、MCP、Code Mode、Chord 和测试目录。本轮取证只读 `git ls-tree` / `git cat-file` / `git grep`，未 checkout、未运行 build/test。

未在本轮逐一核验：外部第三方 Pi 插件的最新仓库实现、Pi-chat/Prime 等上层产品、Provider 每一个单独 adapter 的全部请求字段。涉及这些内容时应在相应仓库和 commit 上另做证据链，不要把生态文档当作 core 源码事实。

## 8. 本地源码目录清点：避免再次遗漏整包

下表按官方 **v1.7.0** 重新清点 `packages/*/src` 的全部一级目录和一级文件（2026-12-03 重跑；v1.3.0 的旧清点保留在 git 历史与 [VERSION_ALIGNMENT.md](./VERSION_ALIGNMENT.md) 里）。文件数含 `.d.ts`、生成代码及目录内 JSON/原生资源，因此与仅统计 TS 的旧表口径不同；它证明文件存在，不表示每个文件都已逐行分析。`env/daemon/src` 是另一个 Rust 实现入口，另行列出。计数给两列：`v1.7.0` 是发布基线（一级链接指向该 tag），`tip` 是 2026-12-03 的未发布头 `4fcd17e92`；两列相差哪些文件见 CHANGES §3。

| 包 | v1.7.0 src 文件数 | tip src 文件数 | 一级子目录 | 一级文件入口 |
|---|---:|---:|---|---|
| agent | 6 | 6 | — | [agent-loop.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/agent/src/agent-loop.ts), [agent.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/agent/src/agent.ts), [index.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/agent/src/index.ts), [proxy.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/agent/src/proxy.ts), [stream-fn.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/agent/src/stream-fn.ts), [types.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/agent/src/types.ts) |
| ai | 219 | 222 | [api/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/ai/src/api), [auth/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/ai/src/auth), [compat/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/ai/src/compat), [providers/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/ai/src/providers), [utils/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/ai/src/utils) | [bedrock-provider.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/bedrock-provider.ts), [bun-oauth.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/bun-oauth.ts), [cache-warming.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/cache-warming.ts), [cli.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/cli.ts), [compat.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/compat.ts), [env-api-keys.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/env-api-keys.ts), [image-models.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/image-models.ts), [images-api-registry.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/images-api-registry.ts), [images.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/images.ts), [index.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/index.ts), [lazy-bedrock-provider.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/lazy-bedrock-provider.ts), [lazy-oauth.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/lazy-oauth.ts), [legacy-api-aliases.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/legacy-api-aliases.ts), [model-catalog.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/model-catalog.ts), [models-store.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/models-store.ts), [models.generated.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/models.generated.ts), [models.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/models.ts), [oauth.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/oauth.ts), [session-resources.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/session-resources.ts), [telemetry.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/telemetry.ts), [types.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/ai/src/types.ts) |
| chord | 349 | 388 | [context/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/context), [contracts/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/contracts), [data/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/data), [delta/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/delta), [documents/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/documents), [host/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/host), [jobs/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/jobs), [link/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/link), [node/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/node), [react/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/react), [registries/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/registries), [remote/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/remote), [sqlite/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/sqlite), [state/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/state), [store/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/store), [surfaces/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/surfaces), [sync/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/sync), [telemetry-ingest/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/telemetry-ingest), [telemetry-sqlite/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/telemetry-sqlite), [tui/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/tui), [web/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/chord/src/web) | [index.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/chord/src/index.ts), [json.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/chord/src/json.ts), [lists.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/chord/src/lists.ts), [output.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/chord/src/output.ts), [small-set.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/chord/src/small-set.ts), [telemetry.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/chord/src/telemetry.ts), [watch.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/chord/src/watch.ts) |
| codemode | 17 | 17 | [runtime/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/codemode/src/runtime) | [cloudflare-modules.d.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/codemode/src/cloudflare-modules.d.ts), [cloudflare.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/codemode/src/cloudflare.ts), [declarations.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/codemode/src/declarations.ts), [identifier.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/codemode/src/identifier.ts), [index.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/codemode/src/index.ts), [portable.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/codemode/src/portable.ts), [source.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/codemode/src/source.ts), [types.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/codemode/src/types.ts), [wasm.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/codemode/src/wasm.ts) |
| coding-agent | 276 | 277 | [bun/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/coding-agent/src/bun), [cli/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/coding-agent/src/cli), [core/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/coding-agent/src/core), [experimental/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/coding-agent/src/experimental), [extensions/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/coding-agent/src/extensions), [modes/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/coding-agent/src/modes), [utils/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/coding-agent/src/utils) | [cli.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/src/cli.ts), [config.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/src/config.ts), [index.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/src/index.ts), [main.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/src/main.ts), [migrations.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/src/migrations.ts), [package-manager-cli.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/src/package-manager-cli.ts), [rpc-entry.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/coding-agent/src/rpc-entry.ts) |
| durable | 103 | 113 | [codemode/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/durable/src/codemode), [env/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/durable/src/env), [harness/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/durable/src/harness), [images/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/durable/src/images), [session/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/durable/src/session), [storage/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/durable/src/storage), [testing/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/durable/src/testing), [tool-search/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/durable/src/tool-search), [tools/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/durable/src/tools) | [documents.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/documents.ts), [entries.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/entries.ts), [errors.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/errors.ts), [ids.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/ids.ts), [index.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/index.ts), [search.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/search.ts), [signals.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/signals.ts), [tasks.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/tasks.ts), [timers.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/timers.ts), [truncate.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/truncate.ts), [types.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/durable/src/types.ts) |
| env | 9 | 9 | — | [connection.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/env/src/connection.ts), [errors.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/env/src/errors.ts), [index.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/env/src/index.ts), [list-files.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/env/src/list-files.ts), [process.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/env/src/process.ts), [remote-env.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/env/src/remote-env.ts), [ssh.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/env/src/ssh.ts), [terminal.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/env/src/terminal.ts), [watch.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/env/src/watch.ts) |
| evals | 5 | 5 | — | [cli.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/evals/src/cli.ts), [docker.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/evals/src/docker.ts), [harness.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/evals/src/harness.ts), [plan.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/evals/src/plan.ts), [report.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/evals/src/report.ts) |
| mcp | 30 | 33 | [oauth/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/mcp/src/oauth), [protocol/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/mcp/src/protocol), [testing/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/mcp/src/testing), [transports/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/mcp/src/transports) | [auth-provider.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/mcp/src/auth-provider.ts), [client.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/mcp/src/client.ts), [config.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/mcp/src/config.ts), [index.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/mcp/src/index.ts), [input-schema.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/mcp/src/input-schema.ts), [model-content.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/mcp/src/model-content.ts), [naming.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/mcp/src/naming.ts), [output-limit.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/mcp/src/output-limit.ts), [result-schema.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/mcp/src/result-schema.ts) |
| schema | 43 | 43 | [formats/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/schema/src/formats) | [annotations.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/schema/src/annotations.ts), [builders.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/schema/src/builders.ts), [checks.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/schema/src/checks.ts), [coerce.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/schema/src/coerce.ts), [compiler.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/schema/src/compiler.ts), [explain.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/schema/src/explain.ts), [index.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/schema/src/index.ts), [resolver.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/schema/src/resolver.ts), [shared.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/schema/src/shared.ts), [typebox-static.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/schema/src/typebox-static.ts), [types.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/schema/src/types.ts), [validator.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/schema/src/validator.ts) |
| telemetry | 8 | 8 | [testing/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/telemetry/src/testing) | [index.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/telemetry/src/index.ts), [memory.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/telemetry/src/memory.ts), [metrics.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/telemetry/src/metrics.ts), [noop.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/telemetry/src/noop.ts), [render.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/telemetry/src/render.ts) |
| tui | 47 | 47 | [components/](https://github.com/earendil-works/pi/tree/v1.7.0/packages/tui/src/components) | [alt-screen-search.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/alt-screen-search.ts), [autocomplete.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/autocomplete.ts), [colors.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/colors.ts), [editor-component.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/editor-component.ts), [fuzzy.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/fuzzy.ts), [index.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/index.ts), [keybindings.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/keybindings.ts), [keys.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/keys.ts), [kill-ring.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/kill-ring.ts), [latex.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/latex.ts), [layout-node.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/layout-node.ts), [layout.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/layout.ts), [native-modifiers.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/native-modifiers.ts), [native-module-path.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/native-module-path.ts), [native-platform.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/native-platform.ts), [oklab.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/oklab.ts), [program-resume.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/program-resume.ts), [program-status.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/program-status.ts), [stdin-buffer.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/stdin-buffer.ts), [terminal-colors.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/terminal-colors.ts), [terminal-image.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/terminal-image.ts), [terminal.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/terminal.ts), [tui-alt-screen.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/tui-alt-screen.ts), [tui-main-screen.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/tui-main-screen.ts), [tui.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/tui.ts), [undo-stack.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/undo-stack.ts), [utils.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/utils.ts), [wheel-scroll.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/wheel-scroll.ts), [word-navigation.ts](https://github.com/earendil-works/pi/blob/v1.7.0/packages/tui/src/word-navigation.ts) |

补充：[env Rust daemon](https://github.com/earendil-works/pi/tree/v1.7.0/packages/env/daemon/src)。各包 `test/`、scripts、examples 和生成工具不计入上面的 src 数量。两点结构提示：`chord` 的 21 个一级目录就是 Chord v2 的形态（v1.5.0 以 `src/next` 落地、v1.5.1 成为包根并删除 v1 的扁平文件），旧的 `cell.ts/host.ts/state.ts/contract.ts/...` 全部不存在；`durable/src/storage` 现有 memory、jsonl、sqlite、indexeddb、store 五种后端。完整逐文件讲解仍是后续深化任务。
