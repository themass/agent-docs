# ADR-013：i18n 采用 next-intl v4 + `app/[locale]` + `localePrefix: 'as-needed'`

- **状态**：**Accepted**（2026-12-04 实施；底数与取证见 [I18N-GROUNDWORK-2026-11-30](../discussions/I18N-GROUNDWORK-2026-11-30.md)，本 ADR 只写决定与取舍）
- **日期**：2026-11-30（2026-12-04 接受）

## Context

前端 250 个 ts/tsx 中 167 个含中文（约 2,500–3,500 条消息量，93 个 client 组件），无任何 i18n 架构；后端已有三条**内容**语言轴（`reply_locale`/`resume_locale`/`localize`），互不打通，且 `agent/coach_task.py` 硬编码「只用中文」与 `reply_locale` 直接冲突。SEO 刚完成一轮中文收录（sitemap/canonical/ads 均按无前缀路径）。

## Decision（若接受）

1. **库**：`next-intl@4`。理由：规模决定消息下发/ICU/类型/格式化必须用库；手写 `[locale]` 只解决路由，省下 1 个依赖换来自己实现消息系统。内置 Next i18n 在 App Router 不存在（官方迁移指南：「no longer necessary in the `app` directory」），排除。
2. **路由**：`app/[locale]` + `defineRouting({ locales: ['zh-CN','en-US'], defaultLocale: 'zh-CN', localePrefix: 'as-needed' })`。**中文 URL 一个字节不变**——不触发 301 链、不动 sitemap 主结构；英文以 `/en/*` 增量进 `alternates.languages` + hreflang。`sitemap.ts`/`robots.ts`/`opengraph-image.tsx`/`icon.tsx` 按官方要求留在 `app/` 根。
3. **UI locale 与 content locale 不合并**。英文界面里用户完全可以要中文简历：三条内容轴语义保留，i18n 只做「UI locale → content locale 默认值」播种。
4. **`/` 不做 Accept-Language 自动跳转**；语言切换显式（header/footer）。`/` 永远渲染中文（保收录稳定），middleware 对无前缀路径的判定要用测试钉死，不吃默认行为。
5. **分批翻译按价值排序**：先公开 SEO 面（`/`、`/about`、两个 resume 页、`/auth/*`）；`guides` 不在英文第一批（英文市场要重写选题，不是翻译）；**admin 不翻**（内部工具，明确排除在 locale 路由外）。
6. **防漏翻**：`AppConfig` 严格 key 类型 + messages 对称性检查进 CI；不用 inline extraction（保持 messages 集中可读）。`createMessagesDeclaration` 截至取证仍在 `experimental` 命名空间下（next-intl main 分支文档 2026-11-30 复核）——**不把它当 stable 依赖**，严格类型走 AppConfig augmentation。
7. **后端语言的最低修**：`coach_task.py` 的硬编码「只用中文」改为走 `reply_language_instruction()`；`subtask`/`single` 路径补 `jc_reply_locale` 注入。这是 bug 级欠账，不依赖出海决策。**英文面试官人设/rubric 重写是独立产品决策**（另立 ADR），不在本 ADR 范围。
8. **价格与 i18n 解耦**：新建 pricing 模块持 `(market, currency, amount)`，i18n 只负责呈现。先于 Stripe，否则「25 元」6 处硬编码会先被机械翻成 `$25` 再拆第二遍。
9. **写法按 Next 15**（`setRequestLocale` + `generateStaticParams` 必需）；不为未来 16.3 的 `next/root-params` 预留写法。

## 顺序（决定接受后的执行序）

阶段 0 收口（无 locale 参与）：路由白/黑名单函数化（`cache-isolation.test.ts` 同步改）→ `lib/datetime.ts` locale 化 → pricing 模块 → 消灭 `toLocaleString("zh-CN")` 9 处 → `lib/brand.ts` 按 locale 取 title/description。
阶段 1 骨架：装库、`[locale]` 段、messages 机械抽取（**不翻译**）验证无回归。
阶段 2 英文：只做公开面 + sitemap alternates。
阶段 3：后端语言轴最低修 + 邮件模板。

## 已决问题（2026-12-04 接受时定案）
1. **英文市场域名**：采用现有域名路径，英文入口为 `/en/*`。首发面向全球英语用户、暂不接支付，当前目标是低成本验证需求；沿用域名可共享品牌、SEO 权重与基础设施。等英文用户/品牌验证后再评估独立域名。
2. **报告历史数据**：DB 里已存的中文 summary/逐题点评在英文界面原样显示，并明确标注报告原始语言；不做机器回译，避免把中文 rubric 产出的结论伪装成英文评估。
3. **AdSense**：现有 display unit 按中文页创建；英文页不投放这些单元（组件按 locale 返回 null），待英文流量验证后再单独申请。
4. **支付**：首轮海外验证不引入 Stripe/MoR；价格、税务与订阅接口只做设计边界，不实现收费。重新考虑支付的触发条件为英文用户出现稳定留存和明确付费意愿。
5. **英文面试官**：不直接翻译现有中文提示词，按英语市场的面试语境另行设计；产品方案见 [ADR-014（草案）](ADR-014-english-interview-experience.md)，其质量门槛未通过前英文面试保持关闭。

6. **UI locale 扩展到 8 种（2026-12-04 追加）**：在 zh-CN + en 之上增加 zh-TW、ja、ko、fr、es、de，URL 形如 `/ja/*`，`zh-CN` 仍无前缀；`localeDetection: false` 保证 `/` 永不按 cookie/Accept-Language 跳转。后端 `SUPPORTED_REPLY_LOCALES` 早已是这 8 种，Web UI 与之对齐；移动端只做 zh/en。**法律页**在非中文 locale 显示「译文仅供参考、以中文版为准」提示（由 `lib/locale.ts` 统一提供），不把机器译文当作法律正本。`guides` 与 `admin` 仍只提供中文；`/ja/guides` 等一律 307 回无前缀中文 URL。

## 原始开放问题（保留备查）

1. **英文市场域名**：采用现有域名路径 `jc.sspacee.com/en`。依据：首发面向全球英语用户、暂不接支付，当前目标是低成本验证需求；沿用域名可共享品牌、SEO 权重与基础设施，不必先运营第二个域名。等英文用户/品牌验证后再评估独立域名。
2. 报告历史数据（DB 里已存的中文 summary/逐题点评）在英文界面原样显示还是标记不可翻译。
3. AdSense 单元按中文页建的（5 个 display unit），英文页是否同批。
4. 暂不接支付：首轮海外验证先不引入 Stripe/MoR；价格、税务与订阅接口只做设计边界，不实现收费。重新考虑支付的触发条件建议设为英文用户出现稳定留存和明确付费意愿。
5. 英文面试官：不直接翻译现有中文提示词，按英语市场的面试语境另行设计；产品方案见 [ADR-014（草案）](ADR-014-english-interview-experience.md)。

## Consequences（若接受）

- 中文侧零迁移成本是本方案的核心赌注；代价是 URL 形态不完全对称（中文无前缀、英文带前缀），换来收录连续性。
- e2e 有 19 个含中文断言的文件要跟着改；阶段 0+1 是最大体力活（167 文件机械抽取 + 一轮回归）。
- admin 不翻要落成路由排除规则，否则 `[locale]` 段覆盖范围与 `headers()`/`robots.ts` 形状不一致。
