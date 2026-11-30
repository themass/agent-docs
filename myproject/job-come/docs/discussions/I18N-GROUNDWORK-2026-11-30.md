# JC i18n 底数与方案调研（2026-11-30）

调研笔记，不改代码。目的：在真正开工多语言之前，把「有多少东西要翻」「现有 SEO 骨架能不能接住 locale」「后端提示词的语言轴在哪」三件事量化清楚，并给出一个可执行的推荐。

事实来源：本仓库 grep/读码（路径均为项目根相对路径）+ Next.js 与 next-intl 官方文档。文档部分单独标注取证强度。

---

## 一、代码底数（带 file:line）

### 1.1 前端硬编码中文的规模

统计口径：`*.ts / *.tsx`，CJK 字符匹配，排除 `node_modules`、`.next`。

| 目录 | 文件总数 | 含中文的文件 | 含中文的行数 |
|---|---|---|---|
| `frontend/web/app/` | 58 | 45 | 1041 |
| `frontend/web/components/` | 84 | 67 | 855 |
| `frontend/web/lib/` | 105 | 54 | 669 |
| `frontend/web/hooks/` | 3 | 1 | 12 |
| 合计（不含 e2e/tests） | 250 | **167** | **2577** |
| `frontend/web/e2e/` | 23 | 19 | — |
| `frontend/web/tests/` | 6 | 3 | — |

CJK 字符总量（app+components+lib+hooks）≈ **32,132**。按「一句 UI 文案 8–12 字」粗估，需要独立成条的消息在 **2,500–3,500 条** 量级——这是一个中等规模、但绝对不小的一次性翻译工作，且其中约 1/3 在 admin 后台（`app/admin/*` 7 个文件、`components/admin/*` 6 个文件），出海初期可以明确**不翻**（内部工具）。

按子目录的分布（含中文文件数）：

- `app/`：admin 7、auth 6、bank 3、jobs/interviews/guides/coach-agent/campaign/apply-agent/applications 各 2，其余各 1
- `components/`：resume 15、profile 12、agent 12、admin 6、coach 4、auth 4、membership 3、feedback 3、layout 2、ui/notifications/legal/job/consent/agents 各 1
- `lib/`：api 8、seo 5、agent-ui-kit 5、hooks 4、agent-ui-kit/conversation 4、agent 2、types/ads 各 1

**中文最重的 8 个文件**（含中文行数 / 文件总行数）：

| # | 文件 | CJK 行 | 总行 | 性质 |
|---|---|---|---|---|
| 1 | `frontend/web/lib/seo/roles.ts` | 129 | 311 | SEO：岗位角色词表（JSON-LD、keywords） |
| 2 | `frontend/web/lib/agent/jobcome-conversation-labels.ts` | 114 | 151 | Agent 会话 UI 标签（工具名/步骤名的中文呈现） |
| 3 | `frontend/web/lib/seo/content.ts` | 96 | 282 | 4 篇 guides 的**正文**（服务端预渲染、SEO 主力） |
| 4 | `frontend/web/app/admin/redeem/page.tsx` | 80 | 593 | 后台（可不翻） |
| 5 | `frontend/web/app/mock-reports/[id]/page.tsx` | 72 | 470 | 面试报告页（维度名、评分说明全是中文） |
| 6 | `frontend/web/app/page.tsx` | 63 | 292 | 落地页（营销文案 + `price: "0 元"`） |
| 7 | `frontend/web/lib/api/user-error.ts` | 59 | 264 | 服务端错误码 → 中文用户文案映射表 |
| 8 | `frontend/web/components/coach/CoachFlywheel.tsx` | 57 | 592 | 教练飞轮（中文阶段名与说明） |

要点：

- **中文不是散在 JSX 里的一小撮，而是已经集中在几个数据模块里**（`lib/seo/*`、`lib/agent/jobcome-conversation-labels.ts`、`lib/api/user-error.ts`）。这对 i18n 是好消息：`user-error.ts` 和 `roles.ts` 本质上已经是「消息字典」的形状，只是 key 是错误码/角色 id、value 是中文。
- **`lib/seo/content.ts` 是最大的一块独立工作**：4 篇中文 SEO 长文（`why-resume-rejected`、`resume-quantification`、`outsourcing-experience`、`mock-interview-preparation`，见 `lib/seo/content.ts:54,113,168,222`）。这些不是 UI 文案，是需要重写（不是翻译）的营销/内容资产——英文市场「外包经历怎么写」这类选题本身不成立。
- 93 个文件带 `"use client"`：UI 文案里相当一部分在客户端组件里，意味着消息需要下发到 client（`NextIntlClientProvider` 一类），不是纯服务端取值。
- `package.json`：`next ^15.1.0`、`react ^19`、`typescript ^5.7.2`；**没有任何 intl / i18n / formatjs 依赖**，也没有 date-fns/dayjs/moment。

### 1.2 日期 / 货币 / 数字格式化散落的清单

**（a）硬编码 `zh-CN` 的数字/日期格式化** —— 这些是 i18n 之后必须换成 locale 感知的调用：

- `frontend/web/app/admin/metrics/page.tsx:346`、`:355`、`:361`、`:365` — `x.toLocaleString("zh-CN")`
- `frontend/web/app/admin/llm/page.tsx:49` — `return n.toLocaleString("zh-CN")`
- `frontend/web/app/admin/llm/page.tsx:106`、`:110` — 同上
- `frontend/web/components/admin/metrics/MetricsCharts.tsx:62` — `d.value.toLocaleString("zh-CN")`
- `frontend/web/components/admin/metrics/MetricsCharts.tsx:253` — `{usable.length} 个时间点 · 峰值 {max.toLocaleString("zh-CN")}`（拼接 + 中文标签双重问题）
- `frontend/web/components/notifications/NotificationCenter.tsx:31` — `d.toLocaleString("zh-CN", { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" })`（非 admin 页面，用户可见）

**（b）手写日期字符串拼接** —— 全站日期都走这一个函数，收口点很好：

- `frontend/web/lib/datetime.ts:7` — `${getFullYear()}-${MM}-${DD} ${HH}:${mm}:${ss}`，注释明说是「跨 locale/浏览器稳定」。它被 **17 处**引用：
  `app/resume-versions/page.tsx:16`、`app/mock-reports/[id]/page.tsx:18`、`app/admin/llm/page.tsx:17`、`app/admin/feedback/page.tsx:18`、`app/bank/[questionId]/page.tsx:12`、`app/admin/sessions/page.tsx:24`、`app/admin/redeem/page.tsx:23`、`app/interviews/page.tsx:19`、`app/admin/users/page.tsx:14`、`app/feedback/page.tsx:21`、`components/admin/AdminProfileDetail.tsx:7`、`components/resume/ResumeExportStep.tsx:14`、`components/admin/SessionDrawerPanels.tsx:12`、`components/admin/SessionAuditPanels.tsx:5`（别名 `fmtTime`）、`components/feedback/FeedbackThread.tsx:6`、`components/membership/MembershipPanel.tsx:7`、`lib/agent-session-display.ts:3`
- `frontend/web/lib/profile-utils.ts:16` — `parseYear(exp.end_date) ?? new Date().getFullYear()`
- `frontend/web/components/layout/SiteFooter.tsx:11` — `© {new Date().getFullYear()}`（无问题）
- `frontend/web/components/resume/ResumeStructuredPreview.tsx:328` — `content.split(/[,，；;]/)`：**分词分隔符同时含中英文标点**，属于内容解析而不是展示格式化，多语言简历要留意（英文简历里的 `,` 与中文的 `，；` 混用会直接影响技能切分）

**（c）货币** —— 「25 元」这件事在 6 个地方各自写了一遍，加上后端一个常量：

- `frontend/web/app/page.tsx:118` — `price: "0 元"`
- `frontend/web/app/resume-template/page.tsx:72` — 「导出需要会员（25 元 / 30 天）」
- `frontend/web/app/admin/redeem/page.tsx:268` — 「月会员 25 元 / 30 天」
- `frontend/web/app/membership-terms/page.tsx:15` — 「月会员：人民币 25 元，有效期 30 天」
- `frontend/web/components/membership/MembershipPanel.tsx:55` — `月会员 ¥{membership.monthly_price_cny} / {membership.monthly_days} 天`（**符号与数字分离在 JSX 文本里**）
- `frontend/web/components/membership/MembershipDialog.tsx:81` — `¥{membership?.monthly_price_cny ?? 25}`（默认值 `25` 在这里又写了一遍）
- `frontend/web/lib/seo/pricing.ts:16` — `export const MEMBERSHIP_PRICE_CNY = 25;`，`:21` — `MEMBERSHIP_PRICE_TEXT = \`${MEMBERSHIP_PRICE_CNY} 元 / ${MEMBERSHIP_DAYS} 天\``
- `frontend/web/lib/seo/site.ts:206` — JSON-LD `offers: { price: "0", priceCurrency: "CNY" }`
- 后端真源：`backend/server/src/jc/services/membership_service.py:33` `MONTHLY_PRICE_CNY = 25`，经 `api/membership_router.py:29` → `schemas/membership.py:17` `monthly_price_cny` 下发

**Stripe 落点就在这里**：现在价格模型是单币种、单市场、字符串拼接。加 Stripe 意味着「按市场给价格与币种」和「用 `Intl.NumberFormat` 格式化」两件事，而它们目前是同一个硬编码。建议在 i18n 落地时就把价格拆成 `(currency, amount, period)` 数据 + 格式化，而不是先翻成 `"$25"` 再拆。

**（d）其它语言相关但容易漏**

- `frontend/web/lib/ads/slots.ts` — AdSense 单元 id 表（`lib/ads/slots.ts:3` 记录 2026-11-29 建了 display_1..display_5）。英文市场的广告位/合规与中文不同，`lib/ads/feed.ts:11` 的注释已说明「25 元/30 天会员永远不该看到广告」——会员判定与定价一起变。
- `frontend/web/lib/brand.ts` — `PRODUCT_NAME = "舟卡"`、`PRODUCT_NAME_EN = "JobCome"`、`DOCUMENT_TITLE_TEMPLATE`、`DOCUMENT_DESCRIPTION`、`ABOUT_COMPANY_INTRO`。品牌双名已经有了，但没有按 locale 取名的机制：`DOCUMENT_TITLE`/`DOCUMENT_DESCRIPTION` 现在是中文常量，被 `app/layout.tsx:26-33` 直接用于 metadata。
- `frontend/web/app/opengraph-image.tsx` — 注释明确：`next/og` 的 Noto Sans 子集无 CJK 字形，所以图里刻意只用拉丁文。**这条对英文 locale 反而是便利**，但反过来意味着中文 locale 的 OG 卡一直是「只有文字 meta 是中文」。

### 1.3 后端提示词模板在哪、语言轴现状

**结论先说：后端已经有三条「语言轴」，但它们都不是 UI i18n，且互不贯通。**

| 轴 | 位置 | 现状 |
|---|---|---|
| 模型回复语言 | `backend/server/src/jc/agent/reply_locale.py` | `zh-CN \| en-US`；`reply_language_instruction()` 返回一整段中文或英文指令（`reply_locale.py:15-27`）。文件 docstring 直言：「product UI stays Chinese; this is model output」 |
| 简历输出语言 | `backend/server/src/jc/resume_locale.py` | `zh-CN \| en-US \| zh-en`（双语 track），并决定模板 id：`template_id_for_locale()` → `zh-one-page / en-two-page / zh-en-bilingual`；`detect_source_locale()` 用 CJK 比例 ≥0.15 判定源语言 |
| 档案字段翻译 | `backend/server/src/jc/services/localize_service.py` + `backend/agent/skills/public/localize/SKILL.md` | 已有中英互译能力（翻译展示字段，保留事实与数字） |
| 前端选择器 | `frontend/web/lib/agent-locale.ts`（`localStorage` 键 `jc-agent-reply-locale`）、`components/agent/AgentReplyLocaleSelect.tsx`、`hooks/useAgentSession.ts:463,683`、`schemas/agent.py:114` | 只在 agent 会话里切换**回复语言**，默认 `zh-CN` |

贯通路径：`api/agent_router.py:153` → `services/agent_service.py:296,562` → `adapters/deerflow_harness_client.py:795`（`jc_reply_locale` 进 `authz_attributes`）→ `deerflow_middleware.py:71-74`（每 run 注入回复语言指令）。

**关键缺口：`jc_reply_locale` 只在会话（session）路径注入。** 我在 `agent/subtask.py` 里没有搜到 `reply_locale`/`jc_reply_locale`。也就是说 subtask 角色（`interview-reviewer`、`resume-reviewer`）和 single 角色（`resume-writer`、`jd-parser`）的提示词语言，**不跟随用户选择的 locale**——见 `services/interview_reviewer.py:22` 的 `REVIEW_MESSAGE` 是硬编码中文（「请评审模拟会话…写入报告一次：逐题评分，并写总评 summary」）。

**中文提示词文件清单（按含中文行数）**

Agent assets（`backend/agent/`）：

- `backend/agent/deerflow/product_rules.md` — 43/55 行中文，产品级 system 层规则（由 `JCProductRulesMiddleware` 注入）
- `backend/agent/roles.yaml` — 角色声明（注释英文，字段值英文；不是提示词）
- Skills（`backend/agent/skills/public/<id>/SKILL.md` 及 `references/`）中英混杂，中文最重的：
  - `profile-interview/SKILL.md` 37/55；`profile-interview/references/method.md` 27/41
  - `interview-reviewer/references/rubric.md` 30/46（**五维评分锚点全文中文**：「结构/相关性/深度/表达/复盘」）
  - `resume-coach/references/method.md` 32/48；`resume-coach/SKILL.md` 14/24
  - `resume-reviewer/references/china-context.md` 27/41、`method.md` 17/24、`structure.md` 23/101、`severity.md` 8/36
  - `resume-writer/references/structure.md` 23/101、`method.md` 13/101、`family-*.md` 各 8–12 行中文（16 个 role family 文件）、`targeting.md` 8/68
  - `coach-mock/SKILL.md` 16/26；`resume-coach/references/framing.md`、`profile-interview/references/framing.md` 各 1 行中文（任务定调）
  - 偏英文的：`jd-parser/SKILL.md` 0、`fit-scorer/SKILL.md` 1/66、`profile-structurer/SKILL.md` 9/90、`localize/SKILL.md` 2/42（其规则里已含中英双语输出要求）

Python 内联提示词（这才是「分散」的地方）：

| 文件 | CJK 行 | 内容 |
|---|---|---|
| `backend/server/src/jc/domain/role_families.py` | 158 | 16 个 role family 的 playbook 片段 |
| `backend/server/src/jc/services/resume_blueprint.py` | 105 | 蓝图生成与 `as_prompt_block()`（`:254`），且 `:393,434,546` 有中文 `detail=` 直接进工具返回 |
| `backend/server/src/jc/services/profile_intake.py` | 60 | `_HIGHLIGHT_PROMPTS`（`:81`）、`:467` 拼中文引导句 |
| `backend/server/src/jc/services/elevation_techniques.py` | 47 | 改写技法库（进 prompt） |
| `backend/server/src/jc/services/metric_prompts.py` | 38 | 指标提问提示 |
| `backend/server/src/jc/services/writing_invariants.py` | 31 | 写作不变量 + `:395` 中文 `detail=` |
| `backend/server/src/jc/agent/resume_task.py` | 27 | 简历任务包装 |
| `backend/server/src/jc/services/mock_guard_service.py` | 25 | 模拟面试守卫规则 |
| `backend/server/src/jc/agent/coach_task.py` | — | `wrap_coach_mock_message()`：整段中文任务头，含「**只用中文**」硬编码（这是回复语言规则的第二处、且与 `reply_locale` 冲突） |
| `backend/server/src/jc/services/framing_presets.py` | 19 | `as_prompt_line()`（`:61`）、`as_prompt_block()`（`:189`） |
| `backend/server/src/jc/agent/standing_instructions.py` | 16 | `_CONDUCT_RULES` 全中文；`build_standing_block()` 把「回复语言 / 本会话任务 / 行为约束 / 技能与方法」四段拼成 system 层 |
| `backend/server/src/jc/services/interview_reviewer.py` | — | `REVIEW_MESSAGE` 中文（`:22`） |
| `backend/server/src/jc/services/resume_draft_builder.py` | 21 | 草稿构建 |
| `backend/server/src/jc/services/evidence_gaps.py` / `profile_patch_ops.py` / `resume_coverage.py` | 24 / 18 / 16 | 规则与提示片段 |

`backend/server/src/jc` 下含中文的 `.py` 共 **127 个**（其中多数是注释与中文 `detail=`/用户可见字符串混杂，不能直接等同于「要翻 127 个文件」）。

**简历/面试内容会不会写进 report 文本？会。**

- 面试报告：`services/interview_reviewer.py` → 工具 `jc_mock_report_write` → `services/mock_report_service.write_report` 落库；报告正文（`summary`、逐题点评）由 LLM 生成，其评分锚点来自全中文的 `interview-reviewer/references/rubric.md`，任务指令是中文 → **report 文本当前必然是中文**。读回侧 `schemas/coach.py:266-272`（`MockReportSummary`），洞察加工 `coach/report_insights.py`。
- 简历：`services/approved_resume_text.py`、`resume_draft_builder.py` 等保存的是用户内容 —— 属于用户数据，**不翻译**（要翻译时走已有的 `localize` skill，产出 `ProfileI18nPack`）。
- 所以「用户数据不翻译」这条边界要精化为一句话：**用户提供的数据不翻译；LLM 生成的、面向 UI 的文本（报告 summary、逐题点评、洞察、证据缺口说明、工具 `detail=`）必须跟随 locale**，否则英文界面里嵌一段中文报告。

**服务端还有两处非提示词的用户可见中文（会被漏掉）**

- 邮件正文全中文：`backend/server/src/jc/services/email_service.py:29-34`（「JC — 重置密码」）、`:45-51`（「JC — 验证邮箱」）。Stripe/出海后这必须是 locale 化的邮件模板。
- 后台 `detail=` 中文文案会经工具结果/错误进入前端：`resume_blueprint.py:393,434,546`、`writing_invariants.py:395`。前端 `lib/api/user-error.ts` 的设计哲学明确写着「不依赖服务端自己的措辞」——**这是现成的正确模式**：服务端返回 `code`，前端按 locale 出文案。应把它确立为规则，而不是让中文继续从后端流到前端。

### 1.4 next.config.ts / middleware / sitemap.ts / robots.ts 现状

- `frontend/web/next.config.ts`：**没有 `i18n` 配置**。有 `experimental.proxyTimeout: 300_000`；`headers()` 按 `PRIVATE_ROUTE_DIRS`（`resume-agent`、`coach-agent`、`apply-agent`、`applications`、`interviews`、`mock`、`mock-reports`、`resume-versions`、`settings`、`bank`、`admin`、`auth`）发 `Cache-Control: private, no-store`；`rewrites()` 把 `/api/v1/*`、`/health/*` 反代到后端。`PUBLIC_SEO_ROUTES`（`/`、`/about`、`/guides`、`/resume-template`、`/resume-format`）是导出的常量，被缓存/SEO 测试引用。
  **i18n 影响**：`headers()` 的 `source: /${dir}/:path*` 和 `PUBLIC_SEO_ROUTES` 都是**无前缀路径假设**。一旦引入 `/en/...`，这两处白/黑名单必须同步改，否则英文的登录页会落到「没有 no-store」的一类、英文 SEO 页会从 CDN 白名单里掉出去。
- **没有 `middleware.ts`（也没有 `proxy.ts`）** —— 全仓库 `find` 无结果。路由/鉴权靠 `lib/auth/AuthProvider.tsx` 与 Next 自身。所以 locale 检测是**新增**一个 middleware 槽位，不和现有 middleware 打架。
- `frontend/web/app/layout.tsx:58` — `<html lang="zh-CN">` 硬编码；`app/layout.tsx:32` openGraph `locale: "zh_CN"`；metadata 全部来自 `lib/brand.ts` 中文常量。**这是 i18n 后第一个必改的点**（`lang` 必须跟 locale）。
- `frontend/web/app/sitemap.ts` — 单语言 sitemap：`PUBLIC_SITEMAP_PATHS`（`lib/seo/site.ts:86-106+`：`/`、`/resume-format`、`/resume-template`、`/resume-agent`、`/jobs`、`/coach-agent`、`/apply-agent`、`/about`、`/campaign`、`/bank`、`/applications`…）+ `/guides` + 4 篇 guide。**没有 `alternates`**。注意 sitemap 里包含 `resume-agent`/`jobs`/`coach-agent` 这类需要登录的工作台页（注释承认它们在爬虫眼里是空壳）—— 多语言时这是要不要顺手清理的判断题。
- `frontend/web/app/robots.ts` — 单 `sitemap:` 指向 `${SITE_URL}/sitemap.xml`；三组 rules（`*`、GPT 系/Baiduspider）共享同一 `disallow: ["/admin/", "/api/", "/settings/", "/mock/", "/auth/", "/feedback/"]`。同样是无前缀假设：`/en/admin/` 不在 disallow 里。
- `frontend/web/lib/seo/site.ts:131` — `alternates: { canonical: url }`，**只有 canonical，没有 `languages`（hreflang）**。`metadataBase` 已在 `app/layout.tsx:24` 设好（`SITE_URL` 来自 `NEXT_PUBLIC_SITE_URL`，默认 `http://localhost:3000`；生产注释举例 `https://www.jobcome.com`）。
- `frontend/web/app/guides/[slug]/page.tsx` — 服务端预渲染、正文中文，`generateMetadata` 走 `pageMetadata`。这是 SEO 内容主力，也是多语言内容成本最高的地方。
- `docs/SEO_LAUNCH_CHECKLIST.md` 里没有任何 `lang`/`hreflang`/出海相关条目（grep 无命中）—— SEO 那一轮做完了，但没给多语言留钩子。

---

## 二、方案对比

以下文档结论由子代理从 Next.js 官方文档与 next-intl 官方文档（`next-intl.dev` 直连不稳，部分内容改从其官方仓库 `amannn/next-intl` 的 `docs/src/pages/**.mdx` 原文取证，与线上同源）取得。取证强度标注在条目里。

### 2.1 Next.js 内置 i18n 在 App Router 的状态：确认不可用

- **App Router 的 `next.config.js` 选项索引里没有 `i18n` 这一项**（已核对当前选项列表）。内置 i18n 路由（`locales`/`defaultLocale`/`domains`/`localeDetection`）只在 **Pages Router 指南**里文档化（`/docs/pages/guides/internationalization`），并明确「默认 locale 不加前缀」。
- 官方最正面的表述在 **App Router 迁移指南**：「The locale, locales, defaultLocale, domainLocales values have been removed because **built-in i18n Next.js features are no longer necessary in the `app` directory**。」措辞是「不再需要」，不是「不支持」；社区常见的 "only supported for the Pages Router" 报错串在官方文档里找不到出处（属运行时行为）。
- App Router 的 i18n 指南**不做路由自动化**，教你手写：用 `@formatjs/intl-localematcher` + `negotiator` 在 **`proxy.js`** 里选 locale，「Routing can be internationalized by either the sub-path (`/fr/products`) or domain」，并强调「ensure all special files inside `app/` are nested under `app/[lang]`」。
- **两个会影响我们文档命名的版本事实**：Next.js 16（2025-10-21）把 `middleware.ts` → **`proxy.ts`**（`middleware.ts` 已 deprecated）；Next.js **16.3** 引入 **`next/root-params`**（`import { lang } from 'next/root-params'` → `await lang()`），官方 i18n 指南已把它作为「全站共享 locale」的推荐做法（仅 Server Component 侧）。**我们在 `next ^15.1.0`，两者都用不上**——文档里要写清楚这是升级后的事。
- 官方在 App Router i18n 指南 Resources 里列的第三方：`next-intl`、`next-international`、`next-intl-router`、`paraglide-next`（inlang）、`lingui`、`tolgee`、`next-intlayer`、`gt-next`。

**所以三条可选路：next-intl（库）/ 手写 `[locale]` 段 + proxy / 内置 i18n（排除）。**

### 2.2 next-intl 现状（v4 线，npm latest `4.16.2`）

- **locale 判定优先级（官方原文顺序，已核对）**：pathname 前缀 → cookie（上次检测到的 locale）→ `accept-language` 头 → `defaultLocale`。
- **`[locale]` 段**：v4 的入门默认**不再要求** URL 里有 locale（「If your app doesn't require unique pathnames per locale, you can provide a locale to `next-intl` based on user preferences」，示例直接在 `src/i18n/request.ts` 读 cookie）。若要 `/en/about` 这种每 locale 独立 URL，官方说「you can **continue to set up** a top-level `[locale]` segment」——即 path-based 仍走 `[locale]`，前缀有无由 `localePrefix` 控制。
- **`defineRouting({ locales, defaultLocale, localePrefix, alternateLinks, … })`** + `createMiddleware(routing)`。`localePrefix`：`'always'`（默认）/ `'as-needed'`（默认 locale 无前缀）/ `'never'`；支持 `prefixes` 自定义映射。
- **官方点名的坑**：用 `'as-needed'` / `'never'` 时「**make sure that your `matcher` detects unprefixed pathnames**」，推荐 `matcher: '/((?!api|trpc|_next|_vercel|.*\\..*).*)'`；有 `basePath` 要额外显式加 `'/'`。
- **v4.0（2025-03-12）破坏性变更要点**：类型集中到单个 `AppConfig` augmentation → `Locale` 与 ICU 参数严格类型；新增 `hasLocale()`；locale cookie 默认 session-only 且**只在用户真的切换时才写**，关掉要显式 `localeCookie: false`；`domains` 每域必须自带 `locales`；ESM-only；`getRequestConfig` 里必须 `await requestLocale`；`NextIntlClientProvider` 默认自动继承服务端 messages。
- **静态渲染**：用 `[locale]` 段就必须 `generateStaticParams`（官方明说）。`setRequestLocale` 在 **v3.22 转正为 stable**（不是 v4 才转正），但当前文档把它描述成「stopgap solution」；只有 **Next ≥ 16.3** 才能靠 `next/root-params` 免掉它。**我们 Next 15 → `setRequestLocale` + `generateStaticParams` 是必需写法。**
- **hreflang 自动化**：middleware 默认对 `/` 发 `Link` HTTP response header 做 hreflang（含 `x-default` 指向 detection 入口）；`defineRouting({ alternateLinks: false })` 可关掉，改用 sitemap 或 Metadata API 自己给 alternates。（此条机制经 raw mdx 与搜索摘要双重确认，具体 header 示例字符串只来自搜索摘要——写进 ADR 前建议再核一次线上页。）

### 2.3 手写 `[locale]` 段的代价

官方 App Router 指南给的路子（proxy + `app/[lang]` + `intl-localematcher`）。优点：零依赖、完全可控、和现有 `headers()`/`rewrites()` 心智一致。代价（对我们而言具体）：

- 全站 ~2,500–3,500 条消息要自己定义取用 API（`t()`）、自己做 client 消息下发（93 个 `"use client"` 文件）、自己做 ICU 复数/插值、自己做类型检查、自己做日期数字格式化。
- 「special files 必须嵌在 `app/[lang]` 下」这条要求会波及 `sitemap.ts`/`robots.ts`/`opengraph-image.tsx`/`icon.tsx` 的摆放（见 §2.4）。
- 手写方案的失败模式不是「功能不实现」，而是**边界条件（cookie / redirect / cache / metadata）在上线后才被发现**。

### 2.4 前缀策略与 SEO（这是真正的决策点）

- **官方对「默认 locale 加不加前缀」没有任何 SEO 建议**（App Router 指南、metadata 参考、sitemap 参考都没有；Next 14 的 App Router i18n 页也没有 SEO 段落 —— 子代理逐页核对过）。Pages 指南里唯一的 SEO 段只说 hreflang 得你自己加。第三方 SEO 文章倾向 `'always'`，**这是非官方观点**。
- 官方给的 SEO 零件（App Router）：
  - `metadata.alternates.languages` + `canonical`（`generate-metadata` 参考里就是 hreflang 示例）。**注意 metadata 是「浅合并 + 后段覆盖」**：`alternates` 这类嵌套字段会被最后一个定义它的 segment **整体替换**，所以 hreflang 集合必须放在正确层级（每 locale 都能互相指认）。
  - `sitemap.ts` 每项可带 `alternates: { languages: {...} }` → 输出 `<xhtml:link rel="alternate" hreflang>`；**版本历史 `v14.2.0` "Add localizations support"**（我们 Next 15 → 可用）。
  - sitemap index：多个 segment 下嵌套 `sitemap.*` 自动产生 index，或用 `generateSitemaps`（Next 16.0 起 `id` 是 `Promise<string>`）。
  - next-intl 的 sitemap 做法：用 `@/i18n/navigation` 的 `getPathname({ locale, href })` 生成每 URL 的 `alternates.languages`；且 **`sitemap.ts`/manifest 必须放在 `app/` 根、`[locale]` 段之外**（放进 `[locale]` 里会变成 per-locale 路由）。
- **对 jc.sspacee.com 已有中文收录的迁移影响**：现有公开中文页在**根路径**（`/`、`/guides/*`、`/resume-format`、`/resume-template`、`/about`…），`sitemap.ts` 与 `robots.ts` 都按无前缀生成。
  - 选 `'always'`（`/zh-CN/...` + `/en/...`）：需要把已收录 URL 301 到新前缀，或让根路径变重定向。SEO 上一轮刚做完（`SEO_LAUNCH_CHECKLIST`、verification tokens、`llms.txt`、guides 集群），301 链会重新洗牌，成本真实。
  - 选 `'as-needed'` + `defaultLocale: 'zh-CN'`：**中文 URL 一个都不变**，`/en/*` 是纯增量 + hreflang 互指 + sitemap alternates。代价是官方案里点名的两个副作用：matcher 必须匹配无前缀路径；无前缀时 middleware 靠 cookie/`accept-language` 判定，`/` 有可能 307 跳到 `/en`，而冗余的 `/zh-CN/...` 会被 redirect 回无前缀形式。
  - 关于「`/` 按 `accept-language` 跳转」：Google 用不同地区 IP 抓取，`/` 对中文用户与英文用户返回不同内容而不互相 hreflang，容易被判为软 404/cloaking 类问题。稳妥做法是 **`/` 不做基于 `Accept-Language` 的自动跳出（保持已收录的中文 `/` 稳定），英文靠显式入口 + hreflang + sitemap alternates**，把 cookie 记忆只用在已经带前缀的路径上。

### 2.5 翻译工作流（消息格式 / ICU / 防漏翻）

- **消息文件**：next-intl 官方只给 **JSON**（`messages/en.json`），支持嵌套对象 + namespace（`useTranslations('Account.Settings')`）与 dot notation。另有 **extraction 工作流**（`useExtracted`/`getExtracted`）：代码里写 inline default message，编译期生成 ID，catalog 自动同步，支持 `.json` 与 `.po`。官方 workflow 文档**没有** YAML/XLIFF/Crowdin 的直接支持说明。
- **ICU**：插值 `{name}`；`plural` 与 `selectordinal`；`select`（必须有 `other`）；rich text `t.rich`（映射 React 组件）/`t.markup`/`t.raw`；消息内日期/数字 `{orderDate, date, ::yyyyMMMd}`（内置 `full|long|medium|short` + skeleton）；消息外的格式化用 **`useFormatter()` → `dateTime`/`dateTimeRange`/`relativeTime`/`number`（含 currency、percent）**，配 `useNow`，全局命名格式在 `getRequestConfig` 的 `formats` 里定义。
  ⚠️ 更正一条易错点：官方 usage 页里 API 是 `format.dateTime(...)`（`useFormatter()` 返回对象的方法），**不是**独立导出的 `formatDate/formatNumber`（那是 Intl 原生或旧命名）。我们文档里不要按 `formatDate/formatNumber` 写。
- **防漏翻**：
  - 运行时默认行为：解析失败时 console 打日志并渲染 `${namespace}.${key}`，应用不崩。
  - `getRequestConfig` 可配 `onError` 与 `getMessageFallback`（官方示例按 `IntlErrorCode.MISSING_MESSAGE` 返回「尚未翻译」，其余错误视为 bug）：官方措辞「Missing translations are expected and should only log an error」/「Other errors indicate a bug」。
  - `t.has(key)` 判断当前 locale 是否有该消息。
  - **Fallback messages**：把默认 locale 的 messages 与当前 locale merge，补全未翻译项 —— 这是「灰度上线英文」的关键机制。
  - **坑**：`onError`/`getMessageFallback` 是函数，**不会自动继承到 Client Component**（React 只允许 serializable props），需要在 layout 里嵌一个自定义 client provider。
  - 官方文档里**没有** `missingTranslation` 这个 key；错误码是 `IntlErrorCode.MISSING_MESSAGE`（来自 formatjs）。
- **类型安全**：
  - v4 的 `AppConfig` augmentation 里把 messages 对象赋给 `Messages` → **key 级严格类型（stable，v4.0）**。这是「漏 key 编译不过」的主机制。
  - **从 message 文件生成 `.d.json.ts`（ICU 参数类型）的 `createMessagesDeclaration`，在当前 main 分支文档里仍然挂在 `experimental` 下**。子代理明确说没有取到「v3 experimental → v4 stable」的佐证 —— 写进 ADR 前建议再核 `next-intl.dev/docs/workflows/typescript`。
  - 一致性检查工具：官方 workflow 文档提到 **`@eloqnt/cli`**（AST 分析「missing translations」「inconsistent ICU arguments」，`npx eloqnt lint`，可接 CI，`.eloqnt/config.ts` 以 `sourceLocale` 为基线）。
  - **Paraglide JS（inlang）**：只出现在 Next.js 官方 i18n 指南的 Resources 列表（`paraglide-next`），Next 与 next-intl 文档都没展开其机制；如果要引用它的编译期类型安全主张，需要另行取证 inlang 文档。

---

## 三、推荐

**推荐：next-intl v4 + `app/[locale]` 段 + `localePrefix: 'as-needed'`（`defaultLocale: 'zh-CN'`），中文 URL 保持原样不动，英文做增量。**

理由（按我们项目的具体约束，不是泛泛而谈）：

1. **规模决定必须用库。** 167 个文件含中文、~32k CJK 字符、93 个 client 组件要消息、还要日期/数字/货币 locale 化。手写 `[locale]` 段只解决路由，不解决消息下发、ICU、类型、格式化——那部分工作量比路由大一个数量级。next-intl 把这块是 stable 的。
2. **`'as-needed'` + 中文做默认，是把 SEO 沉没成本保住的唯一低成本解。** 中文 URL 全部不变（不触发 301 链、不动 sitemap 主结构、不动 `llms.txt`/verification），英文 `/en/*` 纯增量，靠 `alternates.languages`（Next ≥14.2 已在 sitemap 支持）与 hreflang 互指。选 `'always'` 会为了一致性去重排刚做完的那轮 SEO，收益/成本不对。
3. **我们现在没有任何 middleware**（`find` 无 `middleware.ts`/`proxy.ts`），所以引入 `createMiddleware(routing)` 不会和既有 middleware 冲突 —— 这是难得干净的空地。但要一并处理 §1.4 列的三处无前缀假设：`next.config.ts` 的 `headers()`（`PRIVATE_ROUTE_DIRS`）、`PUBLIC_SEO_ROUTES`、`robots.ts` 的 `disallow`。
4. **Next 15 的现实**：`setRequestLocale`（next-intl v3.22 起 stable）+ `generateStaticParams` 是必需写法；`next/root-params`（16.3）和 `middleware`→`proxy` 改名（16）都还不是我们的东西。文档里把这两条标成「升级 Next 16 后可简化」，不要按 16 的写法设计。
5. **和已有三条语言轴的关系**：`reply_locale`（模型回复）、`resume_locale`（简历输出 track）、`localize`（档案翻译）都是 **content locale**，不是 **UI locale**。不要合并成一个全局开关——它们语义不同（英文界面里用户完全可以要一份中文简历）。要做的是一次「UI locale → content locale 默认值」的播种，而不是统一。
6. **防漏翻机制够用**：`AppConfig` 严格 key 类型（stable）+ merge fallback（英文灰度期不空屏）+ `@eloqnt lint` 接 CI。不必为此换 Paraglide。

不推荐的两个：内置 i18n（App Router 根本没有，官方迁移指南说「no longer necessary」）；手写 `[locale]`（省下 1 个依赖，换来自己实现消息系统与 metadata 一致性）。

---

## 四、迁移草案

阶段 0 与 1 是「不改用户可见行为」的地基；2 才开始真正翻。

**阶段 0 — 收口与地基（无 locale 参与）**

1. `next.config.ts`：把路由前缀白/黑名单（`PUBLIC_SEO_ROUTES`、`PRIVATE_ROUTE_DIRS`）改成「能同时匹配前缀与无前缀」的生成函数，加测试（现有 `tests/cache-isolation.test.ts` 是要一起改的对象）。
2. `lib/datetime.ts`：改成 locale-aware（签名加 locale/由上层注入），17 个调用点不变（这是当初收口的回报）。
3. 价格：`lib/seo/pricing.ts` 与两处 JSX 的 `¥{price}`/「25 元」统一成 `{ currency, amount, period }` + `Intl.NumberFormat`；后端 `membership_service.py:33` 仍是真源。**这一步同时也是 Stripe 的前置。**
4. 消灭硬编码 `toLocaleString("zh-CN")`（§1.2(a) 9 处）。
5. `lib/brand.ts` 把 `DOCUMENT_TITLE`/`DOCUMENT_DESCRIPTION`/`DOCUMENT_TITLE_TEMPLATE` 从常量改成按 locale 取值（其余品牌名保留双语现状）。

**阶段 1 — 骨架接通（默认 zh-CN，URL 不变，行为不变）**

6. 装 `next-intl@4`；`src/i18n/routing.ts`（`defineRouting({ locales: ['zh-CN','en-US'], defaultLocale: 'zh-CN', localePrefix: 'as-needed' })`）+ `i18n/request.ts` + middleware（**matcher 必须匹配无前缀路径**，照官方 `'/((?!api|trpc|_next|_vercel|.*\\..*).*)'`）。
7. `app/` → `app/[locale]/`，但 `sitemap.ts`/`robots.ts`/`opengraph-image.tsx`/`icon.tsx` **留在 `app/` 根**（官方要求）。`app/layout.tsx:58` 的 `<html lang>` 改为跟 locale；openGraph `locale` 跟 locale。
8. 每个 page 加 `generateStaticParams` + `setRequestLocale`（Next 15 必需）。
9. 消息字典 `messages/zh-CN.json`（先由现有中文文案机械抽取，**不翻译**）→ 验证「抽取无回归」。这一步是最大体力活，按目录分批：`lib/api/user-error.ts` → `lib/agent/jobcome-conversation-labels.ts` → `lib/seo/roles.ts` → `app/auth/*` → `components/profile|resume|agent` → `app/mock-reports|coach` → **admin 最后**（或明确不翻）。
10. `AppConfig` augmentation 打开严格类型；CI 加 messages 一致性检查（key 对称 + ICU 参数对称）。

**阶段 2 — 英文（按价值排序，不是一次铺开）**

11. **只做公开 SEO 面的英文**：`/`、`/about`、`/resume-format`、`/resume-template`、`/auth/*`。理由：只有这些页有 SEO 价值，其余是登录后的工作台，翻译成本换不到搜索流量。
12. `guides`（`lib/seo/content.ts` 4 篇）**不在英文第一批**：英文市场选题要重写，不是翻译。先留 merge fallback（显示中文或 `getMessageFallback`），等英文内容有了再放开。
13. metadata：每 locale 的 `alternates.canonical` + `languages`（注意浅合并覆盖特性，hreflang 集合放对 segment）；`sitemap.ts` 每项加 `alternates.languages`；`robots.ts` 的 `disallow` 扩到带前缀路径。
14. **`/` 不做基于 `Accept-Language` 的自动跳转**；语言切换器显式（header），英文入口在 footer + header。cookie 只记住「用户主动切换」的结果（next-intl v4 默认即如此）。
15. 邮件模板 locale 化（`email_service.py:29-51`）。

**阶段 3 — 服务端语言轴**

16. 把 subtask/single 角色的语言接上：`agent/subtask.py` 与 `agent/single.py` 的 `authz_attributes` 带上 `jc_reply_locale`（对齐 `adapters/deerflow_harness_client.py:795` 的会话路径）。
17. **`agent/coach_task.py` 里硬编码的「只用中文」必须改成走 `reply_language_instruction()`** —— 这是与 `reply_locale` 直接冲突的第二处语言规则，不修则英文用户仍被强制中文。
18. 报告语言：`interview-reviewer` 需要 **英文 rubric 变体**（`references/rubric.md` 全中文锚点）与英文 `REVIEW_MESSAGE`（`services/interview_reviewer.py:22`）；评分维度名在 `app/mock-reports/[id]/page.tsx`（72 CJK 行）与后端报告文本两处出现，**必须共用同一套 key**，否则界面英文、报告中文。
19. 确立规则：**后端只返回 `code`，不返回中文句子**（`lib/api/user-error.ts` 已是正确范式）；`resume_blueprint.py:393,434,546`、`writing_invariants.py:395` 这类中文 `detail=` 归入待清理。
20. 简历 content locale 保持独立（`resume_locale.py` 三 track 已够用），UI locale 只做默认值播种。

**成本感觉**：阶段 0+1 的量级在 167 个文件的机械抽取 + 一轮回归（e2e 有 19 个含中文文件要跟着改断言）；阶段 2 的英文 UI 是 ~2,500+ 条消息的一次翻译；阶段 3 的提示词多语言是**独立的一次产品决策**（英文面试官的人设与中文面试官不是同一件事），不要顺手做。

---

## 五、开放问题

1. **英文市场要不要独立域名/子域？** 现在 `SITE_URL` 由 `NEXT_PUBLIC_SITE_URL` 注入（`lib/seo/site.ts:12`，生产注释举例 `https://www.jobcome.com`），而实际收录在 `jc.sspacee.com`。path-based（`jc.sspacee.com/en`）vs 英文站独立域，对 hreflang 与品牌（舟卡/JobCome）含义完全不同。i18n 方案本身两种都支持，但**先定这个再定前缀策略**，否则 next-intl 的 `domains` 配置会引导错方向。
2. **`localePrefix: 'as-needed'` 与「`/` 不跳转」如何共存**：`'as-needed'` 下 `/en/...` 与无前缀共存，middleware 对无前缀路径靠 cookie/accept-language 判定。需要明确：`/` 永远渲染中文（已收录 URL 稳定）—— 那 middleware 对 `/` 到底要不要 `redirect`？这条必须在设计阶段用测试钉死，不能靠默认行为。
3. **admin 后台翻不翻**：7 个 `app/admin/*` 页面（redeem 80 CJK 行、metrics 49、llm 49）是内部工具。若不翻，就要把 `/admin` 明确排除在 locale 路由外（或只 zh）；这会影响 `[locale]` 段的覆盖范围与 `headers()`/`robots.ts` 规则形状。
4. **`setRequestLocale` 的必要性会不会随 Next 升级反转**：我们现在 Next 15，必须写；升到 16.3 后 `next/root-params` 让它可以撤（next-intl 官方博客 2026-08-04）。若近期打算升 Next 16，阶段 1 的写法要不要预先按 root-params 预留，需要决定（我倾向：先按 15 写稳，升级时一并撤，别提前引 risk）。
5. **提示词多语言是产品问题不是 i18n 问题**：英文面试官（`coach-mock` 的「口语、简短、一次只说一件事」是中文面试语境的设定）、`interview-reviewer` 的五维锚点、`profile-interview` 的追问方法、`resume-reviewer/references/china-context.md`（中文简历语境规则）——英文市场这些都需要重写，且 `family-*.md` 16 个岗位族要 ×2。这是独立立项的规模，需要一次单独决策（ADR）。
6. **`createMessagesDeclaration` 是否已 stable**：当前 next-intl 官方 main 分支文档仍把它放在 `experimental` 下（取证明确标注「没有取到 v4 stable 的佐证」）。写 ADR 前需再核线上页。同理 next-intl middleware 的 hreflang `Link` header 具体格式建议再核一次。
7. **报告文本的历史数据**：DB 里已有的中文 mock report summary/逐题点评，在英文界面里怎么显示（原样中文 / 标记为不可翻译 / 重新生成）？涉及 `mock_report_service` 与 `schemas/coach.py:266-272`。
8. **会员/支付本地化与 i18n 的耦合边界**：现在 `MONTHLY_PRICE_CNY = 25` 是单市场单币种。Stripe 接入时「按市场定价」是 i18n 的一部分还是独立一层（建议独立：`pricing` 模块持 `(market, currency, amount)`，i18n 只负责呈现）。这需要一条明确决定，否则「25 元」的 6 处硬编码会先被翻成 `"$25"`，再拆第二遍。
9. **AdSense 与英文页**：现有 5 个 display 单元是按中文页建的（`lib/ads/slots.ts:3`）。英文页是否同批广告单元、会员判定口径是否随定价变化，需要确认。
10. **谁来做翻译、怎么进 CI**：机械抽取后需要人/LLM 译 + 人审。要不要引入 extraction 工作流（`useExtracted`，inline default message + 自动 catalog）以换取「漏 key 不会发生」，代价是所有文案变成 inline、可读性下降。倾向不用（保持 messages 集中可读），但要有决定。

---

## 附：取证来源

Next.js 官方：App Router Internationalization guide（`/docs/app/guides/internationalization`，lastUpdated 2026-11-06）、Pages Router 同名指南、App Router Migration guide（「built-in i18n … no longer necessary in the `app` directory」）、`next.config.js` 选项索引（App Router 无 `i18n` 条目）、`generate-metadata`（`alternates.languages`、`metadataBase`、浅合并）、`sitemap` file convention（`alternates.languages`、`v14.2.0` localizations、`generateSitemaps`）、`next/root-params`、Next 16 / 16.3 release notes。

next-intl 官方（`next-intl.dev` 直连不稳，改从 `amannn/next-intl` main 分支 `docs/src/pages/**.mdx` 原文取证）：getting-started/app-router、routing/setup、routing/configuration（`defineRouting`/`localePrefix`/`alternateLinks`）、routing/middleware（matcher、locale 判定优先级）、routing/navigation（`getPathname`）、usage/translations、usage/dates-times、usage/numbers、usage/configuration（`getRequestConfig`/`onError`/`getMessageFallback`/`formats`）、workflows/typescript（`AppConfig`、`experimental.createMessagesDeclaration`）、workflows/messages（JSON/.po、`@eloqnt/cli`）、blog next-intl-4-0 / next-intl-3-22 / next-root-params。npm registry `next-intl` latest = `4.16.2`。

未取证（不可引用为结论）：Paraglide JS / inlang 的机制、第三方 SEO 站点对前缀策略的倾向、next-intl hreflang header 的精确字符串（仅搜索摘要）。
