# OpenHuman 会话 Transcript 与五本账导读

> **版本**: 3.0 · 2026-12-03
> **源码基线**：OpenHuman `dd1077e9f5`（核查 2026-12-03；vendor 论断以 CHANGES §5.3 的 tip pin 为准）
> **定位**：持久化专题 — thread 消息如何变换、落盘、投影；QueueMode 动哪本账。  
> **循序渐进导读**：[DESIGN_THINKING_SERIES.md §8](./DESIGN_THINKING_SERIES.md#第-8-步五本账与记忆双通路) · [图解 HTML](./diagrams/design-thinking-series.html)（**HTML 本轮未同步**）  
> **深潜**：[ARCHITECTURE.md §I.6–I.9](./ARCHITECTURE.md#i6-多份对话副本谁才是真相) · `crates/openhuman-core/src/threads/store/`（facade）+ vendor `tinyagents-session`

> **账本字母声明**：本系列的**唯一权威**是 [ARCHITECTURE I.6](./ARCHITECTURE.md#i6-多份对话副本谁才是真相) 的 **A 会话本 / B 送模本 / C 屏幕本 / D 长期本 / E 控制面**。旧版本文自设的 A=Socket、B=harness 工作集、E=history、V=vault、T=turn_state 一套**已废弃**（与 ARCHITECTURE 冲突），下文全部改用 I.6 字母。

---

## 先回答一个问题

**用户发了一句 chatSend，这句话最后落在哪？**

答案不是「一个 JSONL 文件」这么简单。OpenHuman 同时维护 **五本账**（概念账本），UI 只见其中一本的 **Socket 投影**。读 bug 时先问：**哪本账错了？**

tip 的关键变化：**transcript 的真源不在 host**。`threads/` 只是 facade（re-export + `spawn_blocking` 包装 + bus 镜像），行与表都在 vendor `tinyagents-session`，落盘进 **单一 storage v2**（`OPENHUMAN_STORAGE_URL` / `[storage] url` / 默认 `sqlite:<workspace>/storage`）。

---

## 1. 与 Pi / Codex 对照（迁移心智用）

| 概念 | Pi | Codex | OpenHuman（tip） |
|------|-----|-------|-----------|
| 磁盘主格式 | JSONL `Entry` 树 | Rollout `RolloutItem` 行 | **storage v2 里的 transcript 行**（vendor `tinyagents-session`；旧的 per-domain `.db` / `session_raw/*.jsonl` 只作一次性只读导入） |
| 模型当前所见 | entries 投影 | `ContextManager` | harness working transcript（账 **B**） |
| UI 所见 | AgentEvent / TUI | `EventMsg` | Socket `text_delta` 等（账 **C**） |
| 长记忆 | notes 扩展 | Memories pipeline | **memory-v2 引擎**（账 **D**）：cortexdb / tinyhumans / none |
| 中途输入 | steer 队列 | `pending_input` 邮箱 | **QueueMode** 五态（wire）→ `QueueDisposition`（harness） |

**校正**：OpenHuman **没有** Codex 式三真相分裂到三个子系统；但 **A/B/C/E 仍可能短暂不一致**（例如 Steer 已注入 B，A 尚未 commit）。

---

## 2. 五本账速查

| 账 | 存储 | 权威消费者 | QueueMode 谁动它 |
|----|------|------------|------------------|
| **A 会话本** | **storage v2**（vendor `tinyagents-session` threads/transcript；host `threads/store/` 只是 facade） | 下轮 prompt、Resume | **Interrupt** 换新；**Parallel** 快照后 append |
| **B 送模本** | 内存（harness working transcript） | 当前 turn LLM | **Steer / Collect** 注入 |
| **C 屏幕本** | 无（流）：Socket `text_delta` / `chat_*`，按 `request_id` + `seq` 分轨 | React UI | 随 request 生命周期 |
| **D 长期本** | memory 引擎（CortexDB / TinyHumans）+ `memory/lifecycle/` | 召回注入、跨 session | **ingest** 异步，非 steer 目标 |
| **E 控制面** | vendor `TurnRunner` in-flight 表 + `tinyagents_harness::run_queue::RunQueue` lanes | 打断 / 排队 / Steer | 五态直接改这层 |

### 为什么需要五本账

| 若只有一本 | 会出的问题 |
|------------|------------|
| 只有 Socket 流 | 无法 Resume、无法审计 |
| 只有 transcript | Steer 中途注入无法在不落盘前让模型看见 |
| 只有记忆引擎 | 对话 compact 会污染长期画像 |
| 合并 B 与 A | Steer 会破坏 user/assistant pairing |
| 合并 E 与 A | 「已受理」会被误当成「已写入对话」 |

→ 产品哲学：[ARCHITECTURE.md §I.6](./ARCHITECTURE.md#i6-多份对话副本谁才是真相)

---

## 3. 四层消息变换（一次请求的变换树）

**为什么先看这里**：调试「UI 有字但模型不知道」「history 有但界面没更新」时，要能对上 **当前在第几层**。

```text
L0  用户输入 (React)
      ↓ chatSend（openhuman-rpc /rpc）
L1  start_chat 规范化
      · 附件预处理与信任标记（避免 MB 级 data URI 进扫描/落库）
      · prompt 注入扫描
      · parse_mode(:183) → QueueDisposition(:209–215)
      ↓
L2  会话宿主 turn 输入（web_chat/turn_host.rs → OpenHumanSessionHost）
      ↓
L3  harness 消息（LLM API 形：role/content/tool_calls）＝账 B
      ↓
L4  transcript 行 ＝ 账 A（vendor tinyagents-session → storage v2）
      ↓
L5  Socket 投影 text_delta / chat_done ＝ 账 C
```

| 层 | 典型 bug 症状 | 先查 |
|----|---------------|------|
| L1 | 附件导致 embed 失败 | `web_chat/ops/start_chat.rs`（旧 `ops_part_02.rs` 已拆） |
| L3 | 工具结果未回注 | vendor harness（host 侧看 `agent/tinyagents/middleware/`） |
| L4 | Resume 后缺消息 | `threads/store/` facade → vendor `tinyagents-session`；import 报告 `storage/import/` |
| L5 | RPC 成功但 UI 空白 | Socket 订阅 / `request_id` 关联 |

**权威顺序**：L3–L4 以 vendor harness + `tinyagents-session` 为准；**L5 不可当真相**。

---

## 4. Thread / Session / Agent 关系树

```text
Thread（用户可见对话 thread_id；per-tenant 唯一）
│
├── web_chat 编排态
│     ├── thread_sessions(ctx)         会话宿主缓存（ctx slot；key = tenant_key + thread_id）
│     ├── TurnRunner in-flight         主 turn 与 Parallel 旁路（vendor；旧 IN_FLIGHT statics 已删）
│     └── RunQueue lanes               steer / followup / collect 积压（vendor）
│
├── OpenHumanSessionHost               会话对象（agent/session_host/types.rs:139）
│     └── runtime_session              tinyagents_runtime::Session（唯一 history / transcript 行）
│
└── 持久层（storage v2，单一 URL）
      ├── transcript / threads 行（账 A）
      ├── turn_state 快照（由 tinyagents_session::turn_state 持有，host 只有 mirror）
      └── memory 引擎（账 D，thread 可关联）
```

### Parallel 分叉树（与主 turn 并列）

```text
主 turn (fork=false)
  └── 复用 thread_sessions(ctx) → 读写共享会话宿主

Parallel turn (fork=true)
  └── 历史快照 at-start → 新宿主 → 完成后 append 到 A
  └── 永不读写 thread_sessions（防 clobber）
```

→ [MODULES.md §3.2–3.3](./MODULES.md) · `web_chat/ops/start_chat.rs` 的 `fork` 参数

---

## 5. QueueMode × 账本动作矩阵

**为什么先看这里**：改 QueueMode 或修并发 bug，必须明确 **动哪本账、是否 cancel**。

| 模式 | 账 B | 账 A | 账 C | E 控制面 | 旧 turn |
|------|------|------|------|-----------|---------|
| **interrupt** | 丢弃 | 新 turn 新 user | 旧 `chat_error` + 新流 | TurnRunner 取代 | cancel drop |
| **steer** | checkpoint 注入 | 滞后（commit 后） | 继续当前流 | lane push | 继续 |
| **collect** | 同 steer + 上下文前缀 | 滞后 | 继续 | lane push | 继续 |
| **followup** | 不变 | turn 自然收尾后再写 | 当前流结束后新流 | lane 积压→派发 | 跑完再开一轮 |
| **parallel** | 独立 B' | 快照 + 完成后 append | 独立 Socket 流 | 旁路 fork | 主 turn 不受影响 |

### Steer 时序（账 B 先于 E）

> 标题里的「E」是旧字母（旧 `E` = history）；按 [I.6](./ARCHITECTURE.md#i6-多份对话副本谁才是真相) 现在应读作「B 先于 A」。标题保留只为锚点稳定。

```text
turn 进行中（账 B 已有 assistant+tool）
  → start_chat(steer) → RunQueue Steer lane
  → vendor SteeringForwarder（POLL_INTERVAL 50 ms）注入 SteeringHandle
  → harness 下一 iteration：B 注入 [User steering message]:
  → 模型在**同一 turn**内看见新 user
  → turn commit → A 落 storage v2
```

**校正**：Steer **不**等于 Interrupt；工具可在 checkpoint 前跑完。轮询循环本体在 vendor，host 只提供 `queue_feed` 事件 sink（`agent/tinyagents/steering_forwarder.rs`）。

→ [IMPLEMENTATION.md §1.4](./IMPLEMENTATION.md)

---

## 6. 记忆双通路（两棵不同的树）

**一句话**：**compact 动对话树；ingest 动知识树**——不要混写成一个「记忆模块」。

```text
通路 A — 短时对话（账 A/B）
  user/assistant/tool 行
    → token 压力 → compact / microcompact / trim
    → 仍在 transcript 语义内

通路 B — 长效知识（账 D）
  对话片段 / 文件 / 多源 sources（memory/sources + jobs）
    → memory-v2 引擎（CortexDB / TinyHumans；embedding + 检索）
    → pre_turn 记忆 pack → <memory> system 块（仅新 transcript generation 渲染）
    → TurnMemoryPack 以 ephemeral instruction 注入每次 model request
```

| 操作 | 影响通路 | 用户感知 |
|------|----------|----------|
| 对话 compact | A/B only | 「它还记得刚才吗」（短时） |
| sources / jobs ingest | D | 「它记得我是谁」（长期） |
| Steer | B（当次） | 立刻改当前 turn 方向 |

### 读写时序（概念）

```text
读：turn 前
  session_hooks 取/刷 pack → <memory> 块 + ephemeral pack + 最近对话（A）

写：turn 后
  A commit（transcript 行）；post_turn hook 记 reply/tool calls；
  jobs/queue 异步更新 D（与 turn 解耦）
```

**已退役**：`MEMORY.md` / `PROFILE.md` 注入、`update_memory_md` / `omit_memory_md` / `ArchivistHook`（tip 0 命中）。`omit_memory_context` / `omit_memory_log` 仍在，含义是「是否注入记忆上下文 / 是否跑记忆日志 hook」。

→ [ARCHITECTURE.md §I.9 / II.4.1](./ARCHITECTURE.md#i9-记忆双通路短期对话-vs-长期知识库)

---

## 7. 失配症状与排查

| 症状 | 可能账本 | 排查方向 |
|------|----------|----------|
| UI 无字，RPC 有 request_id | C | Socket 连接、`request_id` 过滤、是否订了不存在的 `chat_delta` |
| 模型「失忆」上一轮 | A 或 B | Interrupt 是否 cancel；Parallel 是否看错 thread；fingerprint 是否重建 |
| Steer 无效 | B/E | 该 thread 是否有主 turn（`TurnRunner.is_in_flight`）；是否误用 interrupt |
| 长期画像错误 | D | sources / jobs；compact 是否误写引擎 |
| 审批卡住 | E | turn_state mirror（`threads/turn_state/mirror`）；审批 RPC 短路（`start_chat`） |
| Parallel 互相覆盖 | 会话缓存 | 是否 `fork: true`；thread id 是否 per-tenant 唯一（`key_for`） |
| 当轮看不见新记忆 | D→B | 记忆写异步；`<memory>` 块还要等新 transcript generation |

---

## 8. 源码速查

| 行为 | 路径 |
|------|------|
| chatSend 入口 | `app/src/services/chatService.ts` → `/rpc`（`crates/openhuman-rpc/src/server/http/`） |
| start_chat / QueueMode 映射 | `web_chat/ops/start_chat.rs`（:183 `parse_mode`，:209 `disposition`） |
| turn 受理与终态 | `web_chat/runner.rs` + `turn_host.rs` → vendor `tinyagents_harness::turn_runner::TurnRunner` |
| wire `QueueMode` 枚举 | `vendor/tinychannels` `crates/tinychannels-bus/src/web/types.rs:189`（@a1d0cfffc8）；`QueueDisposition` 在 `vendor/tinyagents` `…/turn_runner/types.rs:194`（@28cf21e3d9） |
| Steer 队列 | vendor `run_queue::{RunQueue, QueueLane}` + forwarder（`forwarder.rs:581`，`POLL_INTERVAL = 50ms`）；host 适配 `agent/tinyagents/steering_forwarder.rs` |
| Transcript 投影/存储 | vendor `tinyagents-session`（threads / transcript / turn_state / run_ledger）；host `threads/store/`（facade） |
| 落盘与导入 | `storage/mod.rs`、`storage/import/sessions.rs`（`session_raw` 只读导入）、`storage/layout/plan.rs:127`（DELETE 表） |
| Turn 状态 / 审批 | `threads/turn_state/{mirror,rpc_types}`；`security/approval/` |
| 会话对象 turn | `agent/session_host/runtime_session.rs`（旧 `agent/harness/session/turn.rs` 已不存在） |
| 记忆 | `memory/{engine.rs,lifecycle/session_hooks.rs,lifecycle/memory_block.rs,sources/}` |

> 旧表里指向 `docs/MEMORY_TREE_AND_STORE.md` 的链接已删：**该文件在基线与 tip 都不存在**（只存在于那个垃圾提交里，是坏死链）。

---

## 9. 阅读路径

```text
DESIGN_THINKING_SERIES（运行路径 + QueueMode）
    → 本文件（五本账 + 变换树）
    → IMPLEMENTATION §1 时序图（改代码）
    → ARCHITECTURE §I.6–I.9（图表与账本权威）
```

## 相关

- [diagrams/design-thinking-series.html](./diagrams/design-thinking-series.html) — 浏览器速览（**未同步本轮校正**）  
- [DESIGN_THINKING_SERIES.md](./DESIGN_THINKING_SERIES.md) — 循序渐进全文

---

**核查方法（重要）**：源码仓 `vendor/*` 的本机 checkout **不等于** tip。对 vendor 的任何论断必须用 `git -C vendor/<name> show <tip-pin>:<path>`。tip pins：tinyagents `28cf21e3d9`、tinychannels `a1d0cfffc8`、tinymemory `54c08b4742`、tinycomputer `6fcd5f5302`、tinysecurity `0254d54d64`（见 [CHANGES_2026-12.md §5.3](./CHANGES_2026-12.md)）。
