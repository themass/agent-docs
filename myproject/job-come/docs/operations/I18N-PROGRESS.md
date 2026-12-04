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
- [x] A10 错误 code→文案：lib/api/user-error.ts 按 locale 映射 — Batch 1
- [x] A11 e2e：playwright 中文断言文件适配（先公开面，私有面随 A7）— Batch 2

## B. 后端（backend/server）——ADR-013 §7 欠账 + 多语言内容轴

- [x] B0 现状：reply_locale 轴已存在（agent chat 走 standing block）；resume 有 TRACK_EN/BILINGUAL；localize 服务已有
- [x] B1 `coach_task.py` 「只用中文」硬编码 → 语言表（bug 级）— Batch 1
- [x] B2 `reply_locale.py` 扩成语言表：zh-CN/zh-TW/en-US/ja-JP/ko-KR/fr-FR/es-ES/de-DE — Batch 1
- [x] B3 locale 传播：TurnContext → coach_task；subtask / interview_reviewer / deerflow 客户端注入 `jc_reply_locale` — Batch 1
- [x] B4 邮件模板双语（重置/验证链接），默认 zh，向后兼容 — Batch 1
- [x] B5 schemas 校验表化：接受短前缀（en/ja/ko/fr/es/de）并归一 — Batch 1
- [x] B6 backend pytest 全绿 — Batch 1
- [ ] B7（可选，后续）MockSession 加 `reply_locale` 列（迁移 029）：报告语言跟随场次创建语言；缺列不阻塞本轮

## C. 验证与部署

- [x] C1 web: tsc + vitest + next build 全绿
- [x] C2 后端: backend venv 测试 + alembic upgrade 演练
- [x] C3 部署：app 机 publish.sh --deploy --restart
- [x] C4 冒烟：/ /about 200 中文不变；/en /en/about 200 英文；登录可用；e2e 两脚本重跑
- [ ] C5 ADR-013 状态 Proposed → Accepted — **已完成 2026-12-04**

顺序：Batch 1 并行 → Batch 2 → C*。

## 部署记录（2026-12-04）

- 推送：`origin/main` → `a35106e7`（i18n 六次提交 rebase 到当时的 origin/main，零冲突）
- 后端：`publish.sh --deploy -- --skip-frontend`（uv sync + alembic，无新迁移）
- 前端：服务器可用内存仅 432MB，按 OPS-DEPLOYMENT 走异地构建：本机 `next build` → 打包 `.next`（67M）→ 服务器解压 → `npm ci`（354 包）→ `frontend.sh restart`
- lockfile：npm 11 生成的 lock 与服务器 npm 10 不兼容（缺 `@swc/helpers@0.5.24`），用 npm 10 重新生成并提交
- 生产日志抓到 `workbench.resumeAgent.workflow.*` 六个 MISSING_MESSAGE（helper 命名空间错配），已修复并补回归测试后重发
- 冒烟：`/` `/about` `/en` `/en/about` `/admin/sessions` `/sitemap.xml` `/health` 均 200；`/zh-CN/about`→`/about` 307；`/en/guides`→`/guides` 307；hreflang 正确；英文页无中文关键词
- e2e：`e2e_mock_interview.py`、`e2e_resume_coach.py` 生产全过（一次性 `jc-e2e-*` 账号）
