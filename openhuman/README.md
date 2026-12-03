# OpenHuman 架构文档（中文）

> **版本**: 8.0 · 2026-12-03
> **源码基线**：OpenHuman `dd1077e9f5`（核查 2026-12-03；vendor 论断以 [CHANGES_2026-12.md](./CHANGES_2026-12.md) §5.3 的 tip pin 为准）
> **本轮**：源码 Rust 化重构（单包 `src/` → `crates/` workspace）+ memory-v2 + turn 编排上移 vendor 后，**就地重写**了各篇正文；**章节标题骨架保持不变**。

## 文档地图

| 文档 | 读什么 |
|------|--------|
| **[DESIGN_THINKING_SERIES.md](./DESIGN_THINKING_SERIES.md)** | **循序渐进导读**（~40min）：编排 vs harness、QueueMode、五本账 |
| **[diagrams/design-thinking-series.html](./diagrams/design-thinking-series.html)** | **浏览器图解速览**（可本地打开；**本轮未同步**，与 .md 冲突时以 .md 为准） |
| **[JSONL_TRANSCRIPT_GUIDE.md](./JSONL_TRANSCRIPT_GUIDE.md)** | 五本账、四层变换、QueueMode×账本矩阵 |
| **[ARCHITECTURE.md](./ARCHITECTURE.md)** | **架构主文档** Part I：产品骨架、**五本账唯一权威 I.6**、记忆双通路、多 Agent 三轨、长生命周期、tiny-* 映射；Part II：**仅** Memory/Plan/多 Agent 领域语义 |
| **[IMPLEMENTATION.md](./IMPLEMENTATION.md)** | **改代码图册**：QueueMode 三枚举、中间件全链、会话宿主字段、RPC/Socket、委派、附录流程 |
| **[MODULES.md](./MODULES.md)** | **模块手册**（三合一）：分层流程 + **`crates/openhuman-core/src/` 域目录（第二篇 = 43 个 `pub mod` 全表）** + vendor `tiny-*` 对照 |
| **[PRODUCT.md](./PRODUCT.md)** | 陪伴产品用户视角：为什么、用户可感知行为 |
| **[OPENHUMAN_RUNTIME_PROMPTS.md](./OPENHUMAN_RUNTIME_PROMPTS.md)** | 模型真正看到的 prompt / 注入块（memory-v2 口径） |
| **[CHANGES_2026-12.md](./CHANGES_2026-12.md)** | **变更对照**：文档基线 2026-09-04 → 源码 tip 2026-12-01；重大变更 + 失效点清单 |

**实质文档 7 篇 + README + 5 个跳转 stub + 1 个归档 `.bak`**（旧版顶格写「五文档体系」与自己列的 7 项矛盾，已改口径）。

## 单一权威（避免三处重复互相矛盾）

| 主题 | 唯一权威 | 其它文档 |
|------|----------|----------|
| **五本账 + 账本字母（A–E）** | [ARCHITECTURE I.6](./ARCHITECTURE.md#i6-多份对话副本谁才是真相) | JSONL guide §2、DESIGN 第 8 步只引用/复述，**不另立字母** |
| **目录地图（crate 级）** | [ARCHITECTURE I.0.1](./ARCHITECTURE.md#i01-逻辑分层与目录映射) + [MODULES 第二篇](./MODULES.md)（43 mods 全表） | DESIGN 第 1 步只给极简版并链接过去 |
| **QueueMode 三枚举辨析** | [IMPLEMENTATION §1](./IMPLEMENTATION.md)（wire `QueueMode` / `QueueDisposition` / `run_queue::QueueMode`） | ARCHITECTURE I.6 给「动哪本账」，MODULES §3.3 给摘要 |
| **内置 agent 定义清单** | [MODULES 第一篇 §4.4](./MODULES.md) | 其它处只引用 |

## 按任务找

| 我要… | 打开 |
|--------|------|
| 理解整体架构 / 五本账 | ARCHITECTURE Part I |
| 理解聊天/打断/Steer | IMPLEMENTATION §1 + ARCHITECTURE I.6 |
| 改中间件/审批/压缩 | IMPLEMENTATION §2 |
| 改会话宿主字段/工具可见性 | IMPLEMENTATION §3 |
| 对接前端 RPC/Socket | IMPLEMENTATION §4（事件名是 `text_delta`，**不是** `chat_delta`） |
| 改记忆注入（memory-v2，**无 MEMORY.md**） | ARCHITECTURE Part II §4.1 + MODULES §7 |
| 改委派/Plan（Plan 确有实现） | ARCHITECTURE Part II §4.2–4.3 + IMPLEMENTATION §6 |
| 找某个目录/模块在哪 | MODULES 第二篇 |
| 对照 tiny-* 概念与源码 | MODULES 第三篇（21 个 submodule） |
| 产品叙事 / 用户旅程 | PRODUCT |

## 推荐阅读路径

```text
① DESIGN_THINKING_SERIES（循序渐进导读，~40min）
② ARCHITECTURE Part I（图表与五本账权威）
③ IMPLEMENTATION（改代码图册）
④ JSONL_TRANSCRIPT_GUIDE（五本账专题）
⑤ Part II / MODULES（按需）
```

## 旧文件名（跳转 stub · 已归档）

以下文件已合并，**保留短 stub 只为外链不断**；内容一律以目标文档为准：

| 旧文件 | 新归宿 |
|--------|--------|
| `IMPLEMENTATION_REFERENCE.md` | [IMPLEMENTATION.md](./IMPLEMENTATION.md) |
| `MODULES_AND_FLOWS.md` | [MODULES.md](./MODULES.md) 第一篇 |
| `PACKAGE_MODULES.md` | [MODULES.md](./MODULES.md) 第二篇（**注意：旧 PACKAGE_MODULES 那张表是全套文档里错得最多的一张**，已按 tip `lib.rs` 重做） |
| `sub_modle.md` | [MODULES.md](./MODULES.md) 第三篇 |
| `OpenHuman 长生命周期…md` | [PRODUCT.md](./PRODUCT.md) |

另：`ARCHITECTURE.v6.bak.md` 是 **2026-09-04 重组前的自动合并归档**，**不随本轮更新**，仅作 diff/检索；不要照它改代码。

---

**核查方法（重要）**：源码仓 `vendor/*` 的本机 checkout **不等于** tip（一次垃圾提交把 submodule 指针指歪了）。对 vendor 的任何论断必须用 `git -C vendor/<name> show <tip-pin>:<path>`。tip pins：tinyagents `28cf21e3d9`、tinychannels `a1d0cfffc8`、tinymemory `54c08b4742`、tinycomputer `6fcd5f5302`、tinysecurity `0254d54d64`（见 [CHANGES_2026-12.md §5.3](./CHANGES_2026-12.md)）。源码仓只读，本轮未做任何 checkout/stash/commit。
