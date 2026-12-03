# CrewAI 中文文档

这是 CrewAI 官方文档的中文翻译版本。

## 📚 文档结构

### 核心概念

1. **[介绍](introduction.mdx)** - 了解 CrewAI 整体架构和核心概念
   - CrewAI 是什么
   - Flows 和 Crews 的关系
   - 何时使用 Crews vs Flows
   - 关键特性

2. **[Flows（流程）](concepts/flows.mdx)** - 掌握 Flow 概念和使用方法
   - Flow 概述和核心优势
   - 快速入门示例
   - @start() 和 @listen() 装饰器
   - 状态管理（结构化 vs 非结构化）
   - Flow 持久化
   - 条件逻辑（or_, and_, router）
   - 在 Flows 中集成 Agents 和 Crews
   - Flow 可视化

3. **[Crews（智能体团队）](concepts/crews.mdx)** - 掌握 Crew 概念和使用方法
   - Crew 概述和属性
   - 创建 Crews（YAML 配置 vs 直接代码定义）
   - Crew 输出和日志
   - 记忆和缓存利用
   - Crew 执行流程
   - 同步和异步启动方式
   - 流式执行
   - 任务重放

4. **[生产架构](concepts/production-architecture.mdx)** - 生产环境最佳实践
   - Flow-First 思维模式
   - 为什么选择 Flows
   - 典型生产架构
   - 状态管理最佳实践
   - 控制原语（任务护栏、结构化输出、LLM Hooks）
   - 部署模式

## 🎯 学习路径建议

### 第一阶段：理解核心概念（1-2天）
1. 阅读 [介绍](introduction.mdx)
2. 阅读 [Flows](concepts/flows.mdx)
3. 阅读 [Crews](concepts/crews.mdx)
4. 阅读 [生产架构](concepts/production-architecture.mdx)

### 第二阶段：动手实践（3-5天）
- 运行文档中的示例代码
- 创建简单的 Flow + Crew 项目
- 尝试不同的状态管理方式

### 第三阶段：深入源码（5-7天）
- 查看 `lib/crewai/src/crewai/flow/flow.py`
- 查看 `lib/crewai/src/crewai/agent/core.py`
- 查看 `lib/crewai/src/crewai/crew.py`

## 📝 翻译说明

- 本翻译基于 CrewAI 官方英文文档
- 代码示例保持英文不变
- 技术术语保留英文原文，并在首次出现时提供中文解释
- 如有翻译不准确之处，请参考英文原版文档

## 🔗 相关链接

- [CrewAI 官方文档（英文）](https://docs.crewai.com)
- [CrewAI GitHub](https://github.com/crewAIInc/crewAI)
- [CrewAI 社区](https://community.crewai.com)
- [CrewAI 示例仓库](https://github.com/crewAIInc/crewAI-examples)

## 🤝 贡献

欢迎提交改进翻译的 PR！

---

**注意**：此中文文档仅供学习参考，如需在生产环境中使用，建议同时参考英文官方文档以获取最新信息。
