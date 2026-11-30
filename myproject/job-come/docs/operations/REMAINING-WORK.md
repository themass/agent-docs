# REMAINING-WORK：遗留事项总表

- **核对日期**：2026-11-06；2026-11-28 复核（第二节 10/11/12 关闭、9 完成、第一节第 4 项作废；§五 事实修正与 A7 草稿入库、§八/§九 过期项结清——均对照代码与仓库现状重跑）
- **范围**：舟卡（job-come）模拟面试，以及 naviforge 的广告接入。
- **怎么用**：状态只有四种：**已完成（提交号）**、**未完成**、**未确认**（需要外部信息才能判断）、**需你决定**。完成后改状态，不删行。

## 〇、已修复：`main` 的测试套件坏了（我的失误）

| 项 | 内容 |
|---|---|
| 原因 | 合并 `111111`（`936c967`）时，带入了 71 个 `main` 上没有的文件：52 个测试、19 个脚本。这些测试依赖的实现不在 `main` 上。 |
| 现象 | 收集错误 4 个（`test_evaluate_writing_script`、`test_export_html`、`test_standing_block_injection`、`test_tool_name_contract`）；另有约 40 个测试在 `test_skill_packages`、`test_system_prompt_capture`、`test_paths`、`test_resume_*` 等文件中失败。 |
| 之前为什么没发现 | 之前的"801 通过"是在旧分支上跑的，没有在干净的 `main` 上跑。 |
| 修法 | 从 `main` 撤回这 71 个文件，在干净的 `main` 上确认回到合并前的基线。 |
| 状态 | **已完成（`4cf4c6a`，已推送）**。撤回后 `main` 的后端测试为 805 通过、1 失败（第二节第 11 项）。全部 19 个脚本也一并撤回，哪些要留见第一节第 8 项。 |

## 一、需要真实环境或外部人员

| # | 事项 | 状态（核对结果） | 完成标准 |
|---|---|---|---|
| 1 | 真模型下跑一场模拟面试（五个岗位族，含弱答、跑题、拒答、夹带指令） | **部分完成 → 2026-11-29 已跑到 4 族 × 5 persona = 20 场**（pm/operations/design/sales；backend 族未跑）。两轮检查器裁决与全部复测数字在 [REVIEW-ACCEPTANCE-ROUND2](REVIEW-ACCEPTANCE-ROUND2.md)：`no_questions_after_candidate_turn` 判为测量错误已修（`55efc5c3`，复测 0/20）；`follow_up_quotes_the_candidate` 判为混合（清单过严 + ~9 真缺陷，`4f77d31b`，复测 29 实例，待逐对复读后再定性）；报告 failed 一场（operations/inject，can_retry）未重试。历史：2026-11-24 生产全量复测 M1-M5 PASS。
| 2 | 面试官与评审在真实模型下的表现（SPEC-V2 §7.2 的 G、J、K） | **部分完成（2026-11-29）**：机器清单已在 20 场上跑通并裁决两条规则（见 [REVIEW-ACCEPTANCE-ROUND2](REVIEW-ACCEPTANCE-ROUND2.md)）；G/J/K 的人工清单仍未读——待读项在 Round2 §4（registers×3、evaluate×1、conclusion×1、候选人提问回复 20 场全量）。 | 人工读记录，过验收手册 §5 的清单 |
| 3 | 15 个岗位族的追问方向审校 | **部分完成（`82eb6b9c`）**。生成表 60 格仍留给行业人士（那是发出去的工具，测试要求它与代码逐字一致，意见不写进表）；主线意见在 [REVIEW-ROLE-FAMILIES-OPINIONS](REVIEW-ROLE-FAMILIES-OPINIONS.md)：逐族标了「结构性可判 ✓」与「需行业确认 ?」，并回答表的级别问法——级别轴已由 `LEVEL_SPECS` 的 depth/follow_up 进入面试官提示词（`coach_task.py`），岗位族追问方向刻意不分级。已同步改码 2 处（sales 删「管辖区域或团队规模」、management「团队规模与结构」→「团队规模变化（扩编/缩编）」），TDD 红→绿，生成表重出，全套 1166 通过。 | 行业人士过表（? 项逐条确认或否决） |
| 4 | MySQL 5.6 验证（迁移 023、024） | **作废（2026-11-28 核对）**。业务库已在 `bc9cd6ad`（2026-11-12）迁到 PostgreSQL，生产 `.env` 是 `JC_DATABASE_URL=postgresql+psycopg://…`，生产已无 MySQL；023–028 都已在 PostgreSQL 上运行（2026-11-24 生产测试取证）。验证对象不存在。 | — |
| 5 | 轮换火山引擎 Access Key | **用户已关闭（2026-11-24：忽略）**。补充查证：本仓库中 `3fb17a2` 对象已不存在（reflog 亦无），泄露面仅剩曾推送过的远端/克隆。 | — |
| 6 | 删除残留分支 | **已完成**：`claude/nifty-chebyshev-ea3307`、`claude/youthful-lewin-1695b5` 已删除，它们都只含 `3fb17a2`（即第 5 项的 Key 所在提交）。为此移除了干净的 worktree `friendly-lehmann-b3e4be`。远端没有这两个分支。 | |
| 6a | 本地 reflog 仍保留含 Key 的 `3fb17a2` | **用户已关闭（2026-11-24：忽略）**；且查证该对象在本仓库已不可达，无需操作。 | — |
| 7 | naviforge 广告上线 | **未完成**，见第五节 | 见第五节 |
| 8 | 保留哪些脚本 | **已完成（决定 2026-11-24：全部不保留）**。19 个一次性验证脚本维持撤回状态，不恢复；`scripts/` 现仅存部署/dev/lib 脚本。 | — |

## 二、开发任务

> 2026-11-28 的 9/10/11/12 四项已在 `31bc82c`（含 24h 空闲守卫、漂移「待复核」）部署到生产并重启验证：`/health` 200，代码落 webroot 确认。

| # | 事项 | 状态（核对结果） | 说明 |
|---|---|---|---|
| 8 | 校准集（SPEC-V2 §5.3） | **未完成**。代码与数据都没有。 | 需要人工打分的样例，我只能建结构 |
| 9 | 分数漂移复核（差距超过 2 分标为待复核） | **已完成（2026-11-28）**。`write_report` 比较新旧 `overall`（SPEC §5.3 严格 >2 分；null=不可评不计）；命中则新报告带 `drift:{flagged, delta, previous_overall, previous}`——两次结果都保留。API `MockReportResponse.needs_review` 透出，报告页显示「待复核」提示。触发场景真实存在：租约超时后第二个 reviewer 会对同一记录二次落库。TDD 三测（>2 保留两侧、=2 静默通过、null 不触发），报告测试 76 通过；整套 1164 通过 / 1 失败（pdf 缺 playwright，与本改无关）；前端 tsc + vitest 44 通过。注：「重新生成」按钮仍只接受 FAILED 报告（用户路径不变），漂移保护覆盖的是 worker 二次写入路径。 |
| 10 | 重试按钮的前端测试 | **已完成（`1da42f4f`，2026-11-28 核对）**。重试逻辑已抽成纯函数 `lib/agent-retry.ts:retryPlan`；`tests/agent-retry.test.cjs` 5 条断言含「重试沿用首次的 clientMessageId」。组件侧 `hooks/useAgentSession.ts:815` 确认调用 retryPlan 并把 `plan.clientMessageId` 传进 sendMessage。本地 `node --test` 7/7 通过。台账原记「未完成」核对过期。 |
| 11 | `test_preview_execution.py` 套件污染 | **已完成（2026-11-28）**。症状已反转：整套跑该文件全绿；**单跑**挂 3 个（连带 `test_resume_repair.py` 单跑挂 2 个）。根因不是日志污染：测试 patch 的是 `jc.agent.single` 里的 `get_llm_router` 绑定，而 `resume_elevator.py` 调用的是自己模块级导入的副本；整套跑能过靠的是前面测试把 `jc.llm.router.get_llm_router` 的 `@lru_cache` 热实例泄漏进来。修法：conftest 的 `_isolate_router_cache` 同时清 transport 与 `get_llm_router` 两个缓存；5 处 patch 同时 patch `resume_elevator` 的绑定（断言未放松）。验证：单跑 15/15；整套 1159 通过 / 1 失败（`test_export_three_real_formats[pdf]` 缺 `jc[export]` 的 playwright，环境问题，基线起就有）。 |
| 12 | 24 小时空闲超时（记录回答时不应用） | **已完成（2026-11-28）**。守卫的超时关闭抽成 `mock_guard_service.close_if_idle`（原 `_owned_session` 内联逻辑），`record_mock_answer` 写库前调用：迟到超过 IDLE_LIMIT 的回答不再写进一场本该 timeout 关闭的面试（先关闭，reason=timeout）。TDD：新测试先红（迟到回答被记成 attm_…）后绿，含 23h 通过侧；recorder+guard 104 通过；整套 1161 通过 / 1 失败（pdf 缺 playwright，环境问题，与本改无关）。 |

## 三、已完成（本轮之前列为遗留的）

| 事项 | 提交 |
|---|---|
| 迁移 024 不写中文、可重跑（latin1 上的 1366 缺陷） | `a48221d` |
| 验收手册（真模型验收） | `363a9fb` |
| 录制工具 `jc.coach.recording` 与 CLI | `ea87ec0` |
| 上线前检查写入部署文档 | `99027d0` |
| 同一条消息重发不重复记录回答（后端 `client_message_id`，前端请求体） | `609fb75` |
| 岗位族审校表生成器与漂移测试 | `73c55bb` |

## 四、搁置（按你的决定，不在本轮做）

| 事项 | 状态 | 接口 / 位置 |
|---|---|---|
| 题库包（`question_bank/<岗位族>-<级别>.yaml`） | **未完成**（搁置） | `jc.coach.sources`（已有 10 个函数的扩展点） |
| 题单蓝图（SPEC-V2 §4.2） | **未完成**（搁置） | `jc.coach.sources` |
| 种子题库（SPEC-V2 §4.1） | **未完成**（搁置） | `jc.coach.sources` |
| 档案库 | **未完成**（搁置） | `jc.coach.sources` |
| 手机布局 | ~~你决定不做~~ → **进行中**（2026-11-30 [ADR-012](../decisions/ADR-012-mobile-responsive-web.md)：响应式 Web，第一、二轮已完成） | `frontend/web`（split-pane 堆叠、面试条/按钮 44px 触控、admin 表格、375px e2e）；登录态 rail/bar e2e 待凭证执行 |

## 五、naviforge 广告接入（AdSense）

**状态（2026-11-24）**：**用户决定整节搁置——非 JC 项目，不再跟踪。** 下表保留备查。

**现状**：代码就绪，**没有广告显示**。

| # | 事项 | 状态（核对结果） | 谁 |
|---|---|---|---|
| A1 | AdSense 账号开通并通过站点审核 | **未确认**，仓库里无法判断 | 你 |
| A2 | 发布商页 HTTPS，允许扩展 iframe 嵌入（不设 `X-Frame-Options: DENY`） | **未完成**（服务器侧）。2026-11-29 只读探测：`file.ok123find.top` 现有响应**既无 `X-Frame-Options` 也无 CSP `frame-ancestors`**，HTTPS 证书有效（带 HSTS）——A2 这一半**当前已满足**；5 个文件上传后按 runbook §4 C2 复验，别被后加的全局 `add_header` 破坏。 | 你 |
| A3 | 为 NVF-ADS-03、04、05 建互不相同的展示广告单元 | **未完成**（5 个 HTML 中 `data-ad-slot` 仍是 `PASTE_SLOT_NVF-ADS-0x`）。2026-11-29 新增子项：**`https://file.ok123find.top/ads.txt` 是 404**（apex `https://ok123find.top/ads.txt` 已存在）——ads.txt 必须在**投放广告页所在主机**根，缺了 AdSense 视为未授权、不投广告（静默零填充）。单元格式选 **responsive/horizontal**，不要固定 728×90。 | 你 |
| A4 | 把 `ca-pub` 与 slot 填入 `docs/store-assets/ads/*.html` | **未完成**（5 个文件的 `data-ad-client` 仍是 `ca-pub-XXXXXXXXXXXXXXXX`）。2026-11-28 复核：占位在每个文件出现 **2 次**；且整块广告代码包在 **HTML 注释**里——填 ID 之外还要解注释，只填 ID 不会出广告。 | 等 A1、A3 的 ID，我可以做 |
| A5 | 5 个 HTML 上传到公网 `…/file/ads/` | **未完成**。2026-11-29 探测：5 个 `…/file/ads/*.html` 全 404（http/https 均 nginx 默认 404），`/file/ads/` 目录也不存在。 | 你 |
| A6 | 设置 `AD_EMBED_BASE_URL` | **未完成**（`ads-config.ts` 中仍为 `''`；`AD_ENABLED_SURFACES` 为 `options`、`ocr`、`screenshot`，符合要求）。2026-11-28 复核：`ads-config.self-check.ts` 硬断言 `AD_EMBED_BASE_URL === ''`——开启时两处必须**同步改**，否则 `npm run check` 必挂。 | 我可以做，等 A5 |
| A7 | 线上 `privacy_navi.html` 加广告段落；同步商店 Data safety 与"可能展示广告" | **草稿已入库（`8105a2ca`：`myproject/naviforge/docs/privacy-ads-draft.md`）**。核对：英文 §6 已存在（`privacy_navi.html:279`），草稿只补退订链接（myadcenter / aboutads.info）；中文段落与 Data safety 清单在草稿里。合入与上传待广告上线节奏（A5/A6）。 | 你上传 |
| A8 | `npm run check` → `npm run zip` → 上传新版扩展 | **未完成** | 你 |
| A9 | 自测：设置页、Toolkit、截图工作室有 iframe；Agent 对话与 Thinking 条下没有 | **未完成** | 你 |
| A10 | 第二波把 `agentFeed` 加入 `AD_ENABLED_SURFACES`（只在空状态） | **未完成**，`agentThinking` 不建议开 | 你决定 |

**注意**：不要在 content script、popup、登录回调、`apps/host` 里加广告；扩展包内不要加载 `adsbygoogle.js`。
**2026-11-28 复核补充（ads 支线）**：iframe 默认高 72px，AdSense 建议单元高 90px（A3 建站时按 90 选）；`PRIVACY_POLICY_URL` 现为 **http**（`compliance.ts:5`），换 HTTPS 要三处同步：代码、开发者后台、`LAUNCH_CHECKLIST.md`。

**2026-11-29 补充（ads 支线，执行就绪）**：填空与解注释的确切行号、curl 自检清单、AdSense 建站步骤（含 ads.txt 必须放 `file.ok123find.top` 根）与「iframe 72→90 改 `global.css:276`」的结论，全在 `myproject/naviforge/docs/ads-launch-runbook.md`。base URL 定 `https://file.ok123find.top/file/ads`。开广告那一版必须**同一提交**改 `ads-config.ts:7` + `ads-config.self-check.ts:11`（并同步该文件 `:12`、`:13` 两条依赖空 base 的断言）。

## 六、naviforge 其他未审计的遗留

下列文档里有"缺口"或"待办"的描述，本次没有逐条核对，**状态未知**：

- `BEST_PRACTICES_REVIEW.md`（如跨 iframe 定位符的缺口）
- `SCRAPER_AGENT_RELIABILITY_PLAN.md`
- `GENERAL_BROWSER_AGENT_REFACTOR_PHASE_1.md`
- `ARCHITECTURE_OPTIMIZATION.md`（§2.5A 的 store 端口类型"待收敛"）

## 七、已知的限制（不是待办，但上线前要知道）

- **级别的年限区间和准备度阈值**：已确认（2026-11-30，见 [REVIEW-LEVEL-READINESS](REVIEW-LEVEL-READINESS.md) 四节）——区间与阈值维持现值，P 序列对标已从 UI 撤下（文档保留），阈值等校准集再调。
- **登录态手机 e2e 尚未实跑**（[ADR-012](../decisions/ADR-012-mobile-responsive-web.md) 第二轮已加 `mobile-auth` project；需 `JC_E2E_EMAIL` / `JC_E2E_PASSWORD`）。
- **录制工具**的结果格式是按代码推断的，没在真实运行中见过（见验收手册 §3）。
- **MySQL 锁行为**没有在 5.6 上验证（第一节第 4 项）。
- **没有 `client_message_id` 的请求**仍会记两次回答；带 id 的已去重。

## 八、本地环境（不是仓库内容，但需要清理）

| 项 | 状态 |
|---|---|
| worktree `friendly-lehmann-b3e4be` 和两个残留分支 | **已完成**：已移除并删除（见第一节第 6 项） |
| worktree `mystifying-shirley-395a1c` 检出的分支停在旧基线（`73c55bb` 之上），不能用来跑测试 | **已了结（2026-11-28）**：`git worktree list` 里已无此 worktree；它承载的本台账文档已在 `main`（见第九节第 4 项同步关闭） |
| 本地 reflog 里仍有含 Key 的 `3fb17a2` | 见第一节第 6a 项 |
| `myproject/job-come/.claude/` 未被忽略，每次 `git status` 都显示 | **已完成（`8cd449c9`）**：已加入 `myproject/job-come/.gitignore` |
| 配置报错时曾把本地 `.env` 的凭据打印到命令输出中（S3、LLM、SMTP、数据库），这些值不在 git 中 | **用户决定 2026-11-28：忽略** |

## 九、建议的顺序

1. 第一节第 6a 项（reflog 是否清理）和第 8 项（保留哪些脚本）需要你的决定。
2. 确认第一节第 5 项（Key 是否已轮换）。
3. 第二节第 10、11 项我可以接着做；第 8、9 项需要你先定要不要做。
4. ~~分支 `claude/mystifying-tesla-88a6fa` 上的这个文档（`ee82be4`）还没有合进 `main`。~~ **已了结（2026-11-28）**：分支与提交都已不在仓库（`git branch -a`、`git log --all` 无匹配），本台账已在 `main`。
5. 第一节第 1、2、3、4 项需要真实环境或外部人员。
6. 广告（第五节）等 A1、A3 的 ID。
