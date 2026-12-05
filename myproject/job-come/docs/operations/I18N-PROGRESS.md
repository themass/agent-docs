# 全站 i18n 执行清单（2026-12-04）

依据：ADR-013（**Accepted**，2026-12-04）+ 用户指令「前后端都需要支持 i18n，支持多种语言；做完部署」。
架构定则：locale 列表可扩展（zh-CN 默认 + en 首发）；新增语言 = messages 文件 + routing 一项 + 后端语言表一项，不改结构。

## 分三批执行（后台 Worker 连续跑，不逐文件停下）

| 批次 | Worker | 范围 | 状态 |
| --- | --- | --- | --- |
| Batch 1 | Worker-Backend | B1–B6 后端多语言 | **完成（commit 9a58bde4，pytest 194 全绿）** |
| Batch 1 | Worker-Web-Core | A2–A6, A8–A10 共享 chrome / 公开页 / auth / metadata / datetime / 对称性测试 | **完成（commit 69a7099f，tsc 0 / vitest 134 / next build OK）** |
| Batch 2 | Worker-Web-Workbench | A7 私有工作台全量 + A11 | **完成（commit 52acdd98，tsc 0 / vitest 134 / node 139 / build 89 页）** |
| Batch 3 | 主会话 | 合并 → main → 生产部署 → 冒烟（C*） | **完成（main a35106e7，生产已上线）** |
| Batch 4 | Worker-Backend-Closure | B7 `MockSession.reply_locale`（迁移 029）；推送 token 表 + Expo 投递（迁移 030）；`DELETE /auth/account` 硬删除 + 脱敏账本 | **完成（pytest 全绿）** |
| Batch 4 | Worker-Web-Locales | UI 语言扩到 8 种（zh-CN/zh-TW/en/ja/ko/fr/es/de）+ 下拉切换器 + hreflang/sitemap + 法律页译文提示 + Web 删号 UI | **完成（commit fb00627c；tsc 0 / vitest 154 / node 138 / build 全 locale）** |
| Batch 4 | Worker-Mobile-I18N | 原生 App 中英 UI（486 条文案、SecureStore 持久化、档案页切换） | **完成（tsc/eslint 0）** |
| Batch 4 | Worker-Mobile-Features | 推送注册/撤销与点击落点、设置页、删号、隐私/条款入口、错误重试审计 | **完成（commit 2a691508；tsc/eslint 0；真机行为待设备验证）** |

## A. Web（frontend/web）

- [x] A1 骨架：next-intl v4 + `app/[locale]` + as-needed；admin 留 locale 内但强制回落中文；headers 规则覆盖 `/<locale>/` 形状（commit 83ad6668）
- [x] A2 共享 chrome：AppHeader / SiteFooter / ConsentBanner / not-found / loading 文案进 messages + 语言切换器（显式 cookie，无 Accept-Language）— Batch 1
- [x] A3 公开 SEO 页抽取+英文：`/` `/about` `/resume-template` `/resume-format` `/privacy` `/terms` `/membership-terms`（guides 保持中文，按 ADR）— Batch 1
- [x] A4 auth 页抽取+英文：login / register / forgot / reset / verify / change-password — Batch 1
- [x] A5 metadata 按 locale：brand.ts 增 locale 感知（title/description/OG locale），layout metadata 本地化 — Batch 1
- [x] A6 sitemap：英文增量进 alternates；hreflang 正确；英文页 AdSense 置空 — Batch 1
- [x] A7 私有工作台页抽取+英文（体量最大，按路由分批）：resume-agent coach-agent apply-agent applications interviews mock mock-reports resume-versions settings bank jobs campaign feedback — Batch 2
- [x] A8 日期/数字按 locale：`toLocaleString("zh-CN")` 收口；lib/datetime.ts locale 参数化 — Batch 1
- [x] A9 防漏翻：messages/{zh-CN,en}.json 对称性测试进 vitest — Batch 1
- [x] A10 错误 code→文案：lib/api/user-error.ts 按 locale 映射 — Batch 1；8 种 locale 全量错误文案见 D10
- [x] A11 e2e：playwright 中文断言文件适配（先公开面，私有面随 A7）— Batch 2

## B. 后端（backend/server）——ADR-013 §7 欠账 + 多语言内容轴

- [x] B0 现状：reply_locale 轴已存在（agent chat 走 standing block）；resume 有 TRACK_EN/BILINGUAL；localize 服务已有
- [x] B1 `coach_task.py` 「只用中文」硬编码 → 语言表（bug 级）— Batch 1
- [x] B2 `reply_locale.py` 扩成语言表：zh-CN/zh-TW/en-US/ja-JP/ko-KR/fr-FR/es-ES/de-DE — Batch 1
- [x] B3 locale 传播：TurnContext → coach_task；subtask / interview_reviewer / deerflow 客户端注入 `jc_reply_locale` — Batch 1
- [x] B4 邮件模板双语（重置/验证链接），默认 zh，向后兼容 — Batch 1
- [x] B5 schemas 校验表化：接受短前缀（en/ja/ko/fr/es/de）并归一 — Batch 1
- [x] B6 backend pytest 全绿 — Batch 1
- [x] B7 MockSession 加 `reply_locale` 列（迁移 029）：场次创建即持久化；reviewer 优先读列，缺列时回落 coverage — Batch 4
- [x] B8 推送：`jc_push_token`（迁移 030）+ `POST/DELETE /notifications/push-tokens` + Expo 投递（`JC_EXPO_PUSH_ENABLED`，默认关，best-effort）— Batch 4
- [x] B9 账号删除：`DELETE /auth/account`（密码确认、硬删用户数据、会员账本/审计脱敏、管理员拒绝）— Batch 4

## D. 语言扩展（Batch 4）

- [x] D1 UI locale 扩到 8 种：`routing.locales` + `lib/locale.ts` registry；`localeDetection: false` 保证 `/` 永远中文
- [x] D2 新增 `messages/{zh-TW,ja,ko,fr,es,de}.json`，与 en 同 key 树/占位符；vitest 对称性测试遍历全部 locale
- [x] D3 语言切换器改为原生 `<select>`（8 项，保留当前路径）；App 内语言名使用本地写法
- [x] D4 SEO：`localeAlternates()` 统一生成 hreflang（含 x-default），sitemap 每个产品页声明全部 locale
- [x] D5 法律页非中文 locale 显示“译文仅供参考，以中文版为准”
- [x] D6 私有路由 `headers()` 覆盖全部 locale 前缀（此前只匹配无前缀）
- [x] D7 Web 账户设置增加删号入口（密码确认）
- [x] D8 原生 App 中英 UI + 持久化语言选择（SecureStore）
- [x] D9 原生 App 推送/设置/删号/法律页：opt-in 注册 token，无 EAS projectId 时明示不可用；设置页含语言、通知开关、隐私/条款、删号（密码确认）— Batch 4
- [x] D10 API 错误文案 8 locale：`lib/api/error-messages.ts` 统一 code/状态/兜底文案，`user-error.ts` 按 locale 取词；`zh-TW` 使用繁体，未知 locale 回落 zh-CN/en

## C. 验证与部署

- [x] C1 web: tsc + vitest + next build 全绿
- [x] C2 后端: backend venv 测试 + alembic upgrade 演练
- [x] C3 部署：app 机 publish.sh --deploy --restart
- [x] C4 冒烟：/ /about 200 中文不变；/en /en/about 200 英文；登录可用；e2e 两脚本重跑
- [x] C5 ADR-013 状态 Proposed → Accepted — **已完成 2026-12-04**
- [x] C6 Batch 4 生产部署与冒烟（8 locale 路由、hreflang、删号端到端、Playwright 回归）— 见下方 2026-12-04 Batch 4 记录

顺序：Batch 1 并行 → Batch 2 → C*。

## 部署记录（2026-12-04）

- 推送：`origin/main` → `a35106e7`（i18n 六次提交 rebase 到当时的 origin/main，零冲突）
- 后端：`publish.sh --deploy -- --skip-frontend`（uv sync + alembic，无新迁移）
- 前端：服务器可用内存仅 432MB，按 OPS-DEPLOYMENT 走异地构建：本机 `next build` → 打包 `.next`（67M）→ 服务器解压 → `npm ci`（354 包）→ `frontend.sh restart`
- lockfile：npm 11 生成的 lock 与服务器 npm 10 不兼容（缺 `@swc/helpers@0.5.24`），用 npm 10 重新生成并提交
- 生产日志抓到 `workbench.resumeAgent.workflow.*` 六个 MISSING_MESSAGE（helper 命名空间错配），已修复并补回归测试后重发
- 冒烟：`/` `/about` `/en` `/en/about` `/admin/sessions` `/sitemap.xml` `/health` 均 200；`/zh-CN/about`→`/about` 307；`/en/guides`→`/guides` 307；hreflang 正确；英文页无中文关键词
- e2e：`e2e_mock_interview.py`、`e2e_resume_coach.py` 生产全过（一次性 `jc-e2e-*` 账号）

## Batch 4 部署记录（2026-12-04）

- 推送：`origin/main` → `c818a6a9`（Web 8 语言、移动端中英+推送/设置/删号、后端 B7–B9）
- 后端：`publish.sh --deploy -- --skip-frontend`；迁移 `029_mock_session_reply_locale`、`030_push_tokens` 已在生产应用；`backend.sh restart` 健康
- 前端：本机 `next build`（全部 8 locale 预渲染，BUILD_ID `0c22jNmaA6ksFhpbMQ7jp323M`）→ 76M `.next` 打包上传 → 服务器解压 → `frontend.sh restart` 健康；依赖未变，无需 `npm ci`
- 冒烟（生产）：`/` `/about` `/en/about` `/zh-TW/about` `/ja/about` `/ko/about` `/fr/about` `/es/about` `/de/about` `/guides` 均 200，`html lang` 各自正确；`/zh-CN/about`→`/about` 307；`/en/guides` `/ja/guides`→`/guides` 307；`/about` hreflang 8 语言 + `x-default`；sitemap 含 108 条 hreflang；`/fr/privacy` `/de/privacy` 显示译文提示
- 新接口（生产）：`DELETE /api/v1/auth/account`、`POST /api/v1/notifications/push-tokens` 未登录均 401（已挂载、受鉴权保护）
- 删号端到端：两个一次性 `jc-e2e-*` 账号登录 → `DELETE /auth/account` 返回 204 → 再登录 401；当日 e2e 账号数据已用 `scripts/jc-purge.py` 清理（176 行 + 2 个对象）
- 错误文案（D10）：`17afb8aa` 本机 `next build`（335 页）→ 上传 `.next` → `frontend.sh restart`；生产静态 chunk 已确认包含 de/fr 文案，`/de/about` `/fr/auth/login` 200 且 `html lang` 正确
- 删号补丁（同日）：`DELETE /auth/account` 在删行后 best-effort 删除对象存储 blob（commit `5f1b0115`），后端已重新发布；再次用一次性 `jc-e2e-del-*` 账号验证注册 200 → 登录 200 → 删号 204 → 再登录 401
- Playwright（生产）：`z-i18n` + `a-auth` 15/15；`mobile` + `mobile-auth` 5 通过 1 跳过；`b-profile` `b-upload` `c-focus` `c-options` `c-rail` `m-isolation` `j-feedback` 全过，`d-export` 1 通过 2 失败（免费账号仅 1 次下载，第二个格式起 403 `download_quota_exhausted`；非回归），1 跳过
- 已知缺口：推送需 EAS projectId，当前 App 构建下设置页明确显示“不可用”，真机投递未验证。对象存储 blob 已在删号时 best-effort 删除（ProfileSource / ExportJob / MediaUpload 三类 key，行提交后按 key 删；单个对象失败只记 warning，不回滚删号），无对象存储配置的环境下该步跳过
- 错误文案：D10 `lib/api/error-messages.ts` 为 8 种 locale 各提供同一组 42 个错误 code、401/403/404/409/422/429 状态文案与兜底文案；vitest 断言各 locale key 集合一致，未知 code 回落英文、未知 locale 回落 en/zh-CN
