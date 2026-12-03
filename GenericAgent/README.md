# GenericAgent 架构文档集

针对 [GenericAgent](https://github.com/lsdefine/GenericAgent)（本地源码：`/Users/gqli/work/deepagents/GenericAgent/`）的中文架构文档。

| 文档 | 内容 |
|---|---|
| [DESIGN_DOCUMENT.md](./DESIGN_DOCUMENT.md) | 主设计文档（v2.2，1571 行）：概述 / 设计哲学 / 三种运行模式与 Task I/O / C4 架构 / Agent Loop / 工具层 / 记忆实现 / 多 Agent / 全链路时序 / 文件索引 |
| [MEMORY_EVOLUTION_QUICKSTART.md](./MEMORY_EVOLUTION_QUICKSTART.md) | 自我进化与 L0–L4 记忆的速读 + 端到端例子（建议先读这篇再回主文档 §2.3） |
| [RUNTIME_PROMPT_AND_MEMORY_ZH.md](./RUNTIME_PROMPT_AND_MEMORY_ZH.md) | 运行时 Prompt 与记忆文件全集（2752 行）：拼装顺序、System 固定块、交互协议、每轮动态块（含现行护栏节拍与 L1 写保护）、L0/L1/L2/L4 与 25 份 L3 SOP 原文收录 |
| [GETTING_STARTED.md](./GETTING_STARTED.md) | 零基础快速上手（环境、`mykey.py`、首次运行、前端选择） |
| 上游 `GenericAgent/docs/installation.md` / `docs/installation_zh.md` | 安装部署（英文 / 中文）。在源码仓的 git 树里，**本目录没有副本**；且该仓当前工作树把这几份 `docs/*` 删除未提交（见 CHANGES §1.2），故不可做成链接 |
| 上游 `GenericAgent/docs/macos_desktop_installation_zh.md` | macOS 桌面版安装（上游已加「旧 DMG 说明」提示）。同上：不可做成链接 |
| [SETUP_FEISHU.md](./SETUP_FEISHU.md) | 飞书机器人接入配置 |

**变更对照**：源码从文档基线（`e86ca72`，2026-09-22）到现行（`e40f741` / `v0.2.1-93-ge40f741`）改了什么、上面哪些说法已失效 → [CHANGES_2026-12.md](./CHANGES_2026-12.md)（检查日期 2026-12-03）

> **2026-12-03 记忆章节重写**：三份记忆文档（`RUNTIME_PROMPT_AND_MEMORY_ZH.md`、`MEMORY_EVOLUTION_QUICKSTART.md`、`DESIGN_DOCUMENT.md` §2.3/§5）已按源码 tip `e40f741` 的现行实现重写——章节骨架保留，正文换成现行 L0（未来预测四问 + 按使用范围定层）、现行运行时闸门与现行 SOP 原文。
