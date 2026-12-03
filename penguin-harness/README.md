# PenguinHarness — 设计文档目录（doc-sn）

> 学习用中文文档。权威行为以官方 `packages/docs/content/`、包 README、测试为准。  
> **怎么读**：先读 **[00-顶层设计与实体边界](./00-顶层设计与实体边界.md)**（封装边界 + 顶层目标），再查词、再全景。  
> **写作标准**：[DOC_QUALITY.md](./DOC_QUALITY.md) — **禁止**再出「只有流程图、新词墙、看不出谁封装什么」。

---

**内容基线（重要）**

| | |
|--|--|
| **本目录正文对应的上游快照** | **`475cd3e87`**（2026-12-03，`feat(ci): tighten dependency-graph on-demand CI planning and add nightly workflow (#2010)`）= `git describe` 的 **`v0.2.20-49-g475cd3e87`** |
| **不要拿本地 HEAD 当基线** | 本仓 HEAD 是 **`9678d3238`**（commit message 就是 `111111`），它是 `475cd3e87` 的**唯一本地子提交**，只把本目录整套中文文档以 `doc-sn/` 拷进源码仓，**不在上游历史线内**。以它为准会把「文档副本」当成上游内容（上一轮核查就被这种自证坑过一次：**凡是命中 `docs/*.md` 的证据都不算数**）。 |
| **正文成文时的原始基线** | 上游 **`v0.2.2`** 前后（≈ `7d237349d` / `9c88a849e`，2026-08-14/16）。详见 [CHANGES_2026-12.md](./CHANGES_2026-12.md) §1.3 |
| **失效点与变更清单** | [CHANGES_2026-12.md](./CHANGES_2026-12.md)（含 2026-12-03 复核更正） |
| **锚点写法** | 一律以 **`文件::符号名`** 为准，行号只作辅助。手抄行号在 872 提交/3.5 月的节奏下必然失效（实测 77 个旧行锚 **0 个 exact**） |

---

## 推荐阅读顺序

```text
① 顶层与实体边界  00-顶层设计与实体边界.md   ←【先读】拥有/不拥有/类图/决策树
② 术语表          GLOSSARY.md
③ 项目介绍        01-项目介绍与设计思路.md
④ 总体架构        02-总体架构与端到端.md       ← 流程须写「谁写入」（见 DOC_QUALITY）
⑤ 子系统全景      03-子系统全景.md
⑥ 关键场景        04-关键场景详解.md
⑦ 机制 PART1–3    ARCHITECTURE_PART*.md
⑧ 源码附录        source/
```

**不要**套用 DSH 的 Cordis / Profile / Bundle / Inbox splice。  
**不要**一上来只扫时序图——没有实体表等于没读懂。

---

## 总目录

### 入门

| 序号 | 文档 | 内容 |
|------|------|------|
| **0** | **[00-顶层设计与实体边界.md](./00-顶层设计与实体边界.md)** | 设计目标/非目标、分层、**实体封装表**、类图、run 协作、决策树 |
| 0′ | [DOC_QUALITY.md](./DOC_QUALITY.md) | doc-sn 写作铁律（防再水） |
| 1 | [GLOSSARY.md](./GLOSSARY.md) | 术语 |
| 2 | [01-项目介绍与设计思路.md](./01-项目介绍与设计思路.md) | 定位与动机 |
| 3 | [02-总体架构与端到端.md](./02-总体架构与端到端.md) | 模块与 E2E |
| 4 | [03-子系统全景.md](./03-子系统全景.md) | 广度 |
| 5 | [04-关键场景详解.md](./04-关键场景详解.md) | 场景 |

### 机制与源码

| 文档 | 内容 |
|------|------|
| [ARCHITECTURE_PART1.md](./ARCHITECTURE_PART1.md) | **~2k 行**：三接口/Session/Engine/AmspRecord/Trace；实体边界+写入归属+源码 |
| [ARCHITECTURE_PART2.md](./ARCHITECTURE_PART2.md) | **~1.2k 行**：Skills/Env/Model/Goal/Subagent/Compaction/ApproveFn |
| [ARCHITECTURE_PART3.md](./ARCHITECTURE_PART3.md) | **~1.2k 行**：包地图（16 个 `packages/*` + 20 个 `library/*`）、表面、PENGUIN_HOME、vs DSH/Pi |
| [source/](./source/README.md) | 源码走读 |

---

## 文档结构逻辑

```text
谁封装什么、顶层取舍     → 00 + DOC_QUALITY
查词                     → GLOSSARY
为什么做这个产品         → 01
块与调用链               → 02–04（须带写入归属）
机制深挖                 → PART*
代码                     → source
变更账本                 → CHANGES_2026-12.md
```

---

## 与官方 docs/

| | 官方 `packages/docs/` | `doc-sn/` |
|--|----------------------|----------|
| 用途 | 产品文档站；另有 **AST 生成的 API 参考站 `/docs/reference/`**（`75ac71394` #1936） | 学习向；**00 强制实体边界** |
| 入口 | https://penguin.ooo/docs/ | 本目录 |

改产品行为前仍以官方文档 + 测试为准。上游另有 `rfcs/PRFC-*.zh.md`（中英双份）与 `changelog/<版本>/`——**下次更新本目录应从 changelog 与 PRFC 起手，而不是从 `git log` 起手**（见 CHANGES §5.4）。
