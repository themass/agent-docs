# AgentScope 架构文档目录

> **先看 [`CHANGES_2026-12.md`](./CHANGES_2026-12.md)** —— 源码从文档基线（`v2.0.10` / `976e2ffc`）到现行 `328b635c` 的变更对照与**文档失效点清单**（30 条核查点）。读下面任何一份之前，先按它核对锚点。

| 文档 | 内容 | 行数 |
|------|------|------|
| [`AGENTSCOPE.md`](./AGENTSCOPE.md) | 主规范：库内核（Agent/Model/Tool/Permission/Event/Middleware）+ App 运行时（ChatService/Storage/MessageBus/Team/Workspace）+ RAG + 扩展能力 | 5549 |
| [`MODULE_ARCHITECTURE_ATLAS.md`](./MODULE_ARCHITECTURE_ATLAS.md) | 模块图谱：包清单、App 控制面（§C4 MessageBusKeys / wakeup / 锁）、Realtime（§C14） | 1300 |
| [`PROMPTS_CATALOG.md`](./PROMPTS_CATALOG.md) | 提示词目录：17 节，真源 `agentscope/src/agentscope/` | 421 |
| [`TOPICS_AND_GAPS.md`](./TOPICS_AND_GAPS.md) | 主题与缺口清单（含优先级）；**注意：缺口清单本身有多条已过期，见 CHANGES §3 F7/F27/F28** | 171 |
| [`CHANGES_2026-12.md`](./CHANGES_2026-12.md) | **变更对照（基线 → 现行）**：29 条重大变更 + 30 条失效点 + 仍成立部分 + 修订建议 | 325 |
| [`_archive/`](_archive/README.md) | 维护者备份（`merged-sources/`、`tools/`、`ARCHITECTURE_FULL.md`）。原话：「**阅读请只用上级目录的 AGENTSCOPE.md**」 | — |

**源码**：`/Users/gqli/work/deepagents/agentscope/`（只读），Python 包在 `src/agentscope/`。
