# MetaGPT 架构文档目录

源码基线：`MetaGPT/` @ `11cdf466`（2026-01-21，`v0.8.2+1427`）· 文档成文：2026-09-24

> **核查与版本对照**：[CHANGES_2026-12.md](./CHANGES_2026-12.md) —— 26 条核心论断逐条验证（成立 21 / 不成立 4 / 未验证 1）、引用路径存在性全查、源码落后判定。**读其它文档前先看这份，4 处硬错在里面。**

## 文档清单

| 文档 | 内容 |
|------|------|
| [ARCHITECTURE.md](./ARCHITECTURE.md) | 合并主文档（PART1 / PART2 / SOP 与消息总线 / Action 走读 / ATLAS 全维度 / 源码注解）。从这里入门 |
| [CLASS_DIAGRAM_AND_RUNTIME.md](./CLASS_DIAGRAM_AND_RUNTIME.md) | 类图、继承关系、三层 Loop、消息投递 vs 唤醒 |
| [PLAN_MODE.md](./PLAN_MODE.md) | 默认 MGX + RoleZero 下的 `schema.Plan`、Message 存储、`_think`/`_act`、贪吃蛇与 hello.py 逐步走查 |
| [REACT_THINK_ACT_AND_WRITEPRD.md](./REACT_THINK_ACT_AND_WRITEPRD.md) | 经典 ReAct 映射、`_think`/`_act`、WritePRD 是否为 ReAct Agent |
| [ROLE_PROMPTS_ZH.md](./ROLE_PROMPTS_ZH.md) | 默认五人组 Prompt 中文译稿 + 常量落点索引 |
| [TEAMLEADER_E2E_SOFTWARE_COMPANY.md](./TEAMLEADER_E2E_SOFTWARE_COMPANY.md) | 默认 `software_company` 端到端（MGX 路由 / Leader 派活 / 多轮 `env.run`） |
| [HOOKS_AND_EXTENSION_POINTS.md](./HOOKS_AND_EXTENSION_POINTS.md) | 「没有统一 Hook 框架」的论证 + 扩展点清单 |
| [EXTERNAL_AND_COGNITIVE_MODULES.md](./EXTERNAL_AND_COGNITIVE_MODULES.md) | `provider` / `tools` / `rag` / `document_store` 与 `memory` / `strategy` / `exp_pool` / `learn` |
| [CHANGES_2026-12.md](./CHANGES_2026-12.md) | 核查结论、错误清单、升级影响推测 |
| [diagrams/](./diagrams/README.md) | 8 张交互式 Archify 图解（architecture / sequence / dataflow / workflow） |
