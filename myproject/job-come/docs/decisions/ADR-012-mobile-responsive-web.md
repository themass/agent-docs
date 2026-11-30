# ADR-012：手机端走响应式 Web（推翻 2026-11-05 的「不做移动端」范围）

- **状态**：Accepted（2026-11-30 与作者确认开工；两轮已实施（第一轮 `d66b3cbc`，第二轮待发布））
- **日期**：2026-11-30
- **推翻/取代**：SPEC-MOCK-INTERVIEW-V2 §6.1「手机布局不在范围内（2026-11-05 决定）」与 §「搁置的」里的手机布局条目；REMAINING-WORK §四「手机布局：你决定不做」。原文按历史保留，各加一行指向本 ADR。

## Context

2026-11-05 的「不考虑移动端」是 V1 交付范围决定，不是技术否定。PRD-ROADMAP 已把手机端列为下一版 **P0**，进入开发的前置条件之一就是「响应式或原生路线决策」。本次决策前做了全量审计（壳层 vs 内容层）：

- 壳层已经是手机可用的：`AppHeader` 有 `lg:` 断点 hamburger 面板，footer 换行，PageHeader 专为窄屏降级，弹窗/抽屉/下拉普遍有 `min(Xvw, Npx)` 兜底。
- 破点集中且可枚举，共两类：**表格无横向滚动**（admin 四页 + SessionAuditPanels 裸 `<table>`）、**固定像素下限的多栏布局**（`ResizableSplitPane` 的 `MIN_WIDTH=300` 在 375px 下把三个核心工作台页的内容栏挤到 ~50px；`admin/sessions` 的 `w-72` 固定侧栏）。
- e2e 此前只有 Desktop Chrome 一个 project——移动端从来没有过一条测试。

## Decision

1. **路线：响应式 Web，不做原生**。现有 Web 壳层基础好、破点集中，响应式改造一次覆盖全部页面；原生只在「离线练习/系统级录音」这类需求出现时重新评估（LiveKit 语音面试那条 P0 届时会逼这个问题，本 ADR 不预判）。
2. **窄屏契约 = 375px**（iPhone SE 3rd gen 宽；注意 Playwright 的 `devices["iPhone SE"]` 是 320px，测试里显式写 375）。公开页无横向溢出由 `e2e/mobile.spec.ts` + playwright `mobile` project（WebKit）钉住。
3. **split-pane 窄屏行为：上下堆叠**（文档在上、聊天在下），阈值 47.9375rem——与 `.studio-columns` 的 48rem 同点翻转，**纯 CSS**，不引入 JS resize 第二套真相。拖拽分隔条在窄屏隐藏（触屏无效交互不留）。
4. **表格策略：滚动而非压缩**——`overflow-x-auto` + 按列数派生的 `min-w` 下限（只包滚动容器不够，列会挤瘪）。
5. **回归红线用源码级契约测试**（照 `perf-budget.test.ts` 模式，`tests/mobile-layout.test.ts` 15 例）：admin 含 `<table>` 的页必须有滚动容器与下限；窄屏堆叠规则必须存在且可达。源码契约证明「规则在」，渲染行为由 mobile e2e 补——两层各管各的，不假称覆盖。

## 第一轮范围之外（不是遗漏，是边界）

- 登录后工作台页的移动端 e2e（需 `JC_E2E_PASSWORD` + 后端栈）。
- 登录态工作台交互的手机 e2e 尚未实跑（`mobile-auth` 已写，待 `JC_E2E_EMAIL` / `JC_E2E_PASSWORD`）。
- 平板专档适配（375 与桌面两端先立住，中间端靠既有断点顺带覆盖）。
- 原生/pwa。

## 第二轮补充（2026-11-30）

- 面试条拆为状态行与操作行，窄屏由 CSS 控制分行；跳过/换题/结束按钮窄屏高度至少 44px。
- 折叠 rail 修复 `h-full` 继承造成的 500px 高竖条：窄屏改为全宽 44px 横条。构建后真实 CSS 测量：375px 下 bar/rail 都不溢出，桌面按钮尺寸与 rail 几何保持。
- 新增 `e2e/mobile-auth.spec.ts` + `mobile-auth` project；无登录凭证时 2 项自跳过。**真实登录点击流程尚未验证**。
- 第二轮后 vitest 127 passed（8 files）、`tsc` 干净、build 通过；公开 mobile e2e 4 passed。

## Consequences

- 三个工作台页（resume/coach/apply）在手机上首次可用——这是本轮最大单项收益（一处 CSS 救三页）。
- admin 页手机可用度：能看能查（横向滚动），不是舒适——内部工具，接受。
- 从此任何新的多栏/表格组件都会被红线测试拦下，「先桌面后补手机」的模式被测试封死。
- SPEC-V2 的历史措辞保留原样加指向，不重写历史决定。
