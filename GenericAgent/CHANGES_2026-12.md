# GenericAgent 架构文档变更对照（基线 → 现行）

- **文档基线**：源码 `e86ca72`（2026-09-22 23:42 `fix(tui): polish rendering, history preview, and copy behavior (#816)`）——本 docs 仓最后一次 `sync docs`（docs 仓 `ea131754`，2026-09-24 19:01）时源码所处位置。基线之前最近的 tag：`desktop-portable-v0.2.0`（2026-08-24，是基线的祖先）。
- **现行源码**：`e40f741`（`git describe` = `v0.2.1-93-ge40f741`）；其父 `9c63ffa`（2026-12-03 11:51 `Move the Desktop Hub adapter under frontends/desktop`）是上游最后一提交。区间 `e86ca72..HEAD` 共 **123 个提交**（122 上游 + 1 个本地提交，见 §1.3）。
- **中间 tag**：`v0.2.1` = `eaa2e6f`（2026-10-19），在基线之后、HEAD 之前。
- **检查日期**：2026-12-03
- 下文源码路径均相对 `/Users/gqli/work/deepagents/GenericAgent/`；docs 路径指 `/Users/gqli/work/deepagents/docs/GenericAgent/`。

---

## 1. 版本与基线说明

### 1.1 文档正文的版本声明与真实基线不符

`DESIGN_DOCUMENT.md:3-4` 自称「版本：2.2 | 最后更新：2026-06 | 适用源码：GenericAgent main (v1.0+)」。但工作区 8 个文档文件**逐字节等于源码仓 `e86ca72` 的 `docs/` 副本**（已用 `git show e86ca72:docs/<f> | diff` 逐一验证：`GETTING_STARTED.md`、`SETUP_FEISHU.md`、`installation.md`、`installation_zh.md`、`macos_desktop_installation_zh.md` 与基线一致；`DESIGN_DOCUMENT.md`、`MEMORY_EVOLUTION_QUICKSTART.md`、`RUNTIME_PROMPT_AND_MEMORY_ZH.md` 在基线的 `docs/` 里**根本不存在**）。

结论：**文档正文实际锚定的是 2026-06 前后的源码**，不是 `e86ca72`。因此下面有一部分失效点属于「基线之前就已失效」，本文如实标注 `(基线前已失效)`，不计入本轮变更。

### 1.2 两套 docs，不要混

| 文件 | docs 工作区 | 源码仓 `docs/`（上游） | 说明 |
|---|---|---|---|
| `GETTING_STARTED.md` | ✅（=基线） | ✅ 已更新（2 处措辞） | 工作区副本落后于上游 |
| `SETUP_FEISHU.md` | ✅ | ✅ 未变 | — |
| `installation.md` / `installation_zh.md` | ✅ | ✅ 未变 | — |
| `macos_desktop_installation_zh.md` | ✅（=基线） | ✅ 已加「旧 DMG 说明」提示 | 工作区副本缺该提示 |
| `DESIGN_DOCUMENT.md` | ✅ | ⚠️ 仅因本地垃圾提交 `e40f741` 存在 | 上游无此文件 |
| `MEMORY_EVOLUTION_QUICKSTART.md` | ✅ | ⚠️ 同上 | 上游无此文件 |
| `RUNTIME_PROMPT_AND_MEMORY_ZH.md` | ✅ | ⚠️ 同上 | 上游无此文件 |
| `desktop_components.md` | ❌ 未收录 | ✅ 新增（2026-10-16 `250a7c2`） | 本轮新增，工作区没有 |
| `shadow_model.md` | ❌ 未收录 | ✅ 新增（2026-11-17 `2c275ff`） | 本轮新增，工作区没有 |

另：源码仓当前工作树里 `docs/DESIGN_DOCUMENT.md` 等 8 个文件处于**已删除未提交**状态（`git status` 显示 8 个 ` D`），即用户把这三份长文档从源码仓删掉、只保留 docs 仓那份副本。本次未做任何改动。

### 1.3 关于本地提交 `e40f741`（"111111"）的额外改动

`e40f741`（author `“liguoqing”`，2026-09-06 19:21，提交信息 `111111`）除拷贝 3 份文档（`docs/DESIGN_DOCUMENT.md` 1514 行、`docs/MEMORY_EVOLUTION_QUICKSTART.md` 221 行、`docs/RUNTIME_PROMPT_AND_MEMORY_ZH.md` 2207 行）外，还带 3 项非文档改动，共 6457 行：

| 改动 | 性质判断 | 证据 |
|---|---|---|
| `assets/tmwd_cdp_bridge/config.js`（新增 1 行 `const TID = '__ljq_ac886f';`） | **本地调试痕迹 / 死配置**。`manifest.json` 的 `background.service_worker=background.js`、`content_scripts=[disable_dialogs.js, content.js]` 均未加载 `config.js`；全仓 grep `config.js` 与标识符 `TID` 只有该文件自身一处命中，无任何引用方。基线 `e86ca72` 的 `assets/tmwd_cdp_bridge/` 无此文件。判定为个人调试用的浏览器桥会话标记，不是上游功能，也不是当前功能的依赖。 | `assets/tmwd_cdp_bridge/manifest.json`（无 config.js）；`grep -rn TID` 仅命中 `config.js:1`；`git diff e86ca72 HEAD -- assets/` |
| `demo_quick.py`（94 行） | **很可能是用户真实工作（本地一键调试入口）**，不是垃圾。它调用的 API 在现行源码全部存在（`llmcore.reload_mykeys` → `llmcore.py:68`；`GenericAgent.list_llms` → `agentmain.py:115`；`next_llm` → `:103`；`run` → `:166`；`put_task` → `:145`；`abort` → `:126`），因此仍具可运行性；但它依赖本地 `mykey.py` 里的 `native_oai_debug_config` 条目，且内含 `yuaiweiwu.com` → OpenRouter 的自动降级分支，属个人环境适配。上游从未有过同名文件（`git log --all -- demo_quick.py` 只命中两个 `111111` 提交）。**按用户要求保留、不清理。** | `demo_quick.py`；`agentmain.py:103,115,126,145,166`；`llmcore.py:68` |
| `uv.lock`（2420 行） | **本地包管理生成物**。上游从未跟踪 `uv.lock`（`git cat-file -e 9c63ffa:uv.lock` → 不在树中），`.gitignore` 也没有忽略它，所以是被 `git add` 进来的。属于本地 `uv` 锁文件。 | `git show --stat e40f741`；`cat-file -e 9c63ffa:uv.lock` 失败 |

补充：`git reflog` 显示同一个 `111111` 提交在多次 `git pull --rebase --autostash` 中被反复重放（`fd97bbc` 为其在 `6e0c54f`（2026-10-12）上的旧版本，已游离在任何分支之外）。也就是说这是**长期存在的本地脏提交**，随每次 rebase 换一次 hash，不是本次才出现的意外。核查源码事实时本文一律以 HEAD 工作树内容为准（因此 `demo_quick.py` 计入现行树）。

---

## 2. 重大变更清单（按主题）

### 2.1 Agent Loop 与工具层（`agent_loop.py` / `ga.py`）

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| 1 | **Plan 模式（引擎侧）整体删除**。`ga.py` 不再有 `_in_plan_mode / _exit_plan_mode / enter_plan_mode / _check_plan_completion`；`do_no_tool` 里的「⛔ [验证拦截] … [VERIFY]」分支和「plan.md 0 个 `[ ]` 残留则退出 plan 模式」全部移除；`turn_end_callback` 里的 `[Plan Hint]` 与「Plan 模式 190 轮上限」移除。`memory/plan_sop.md` 文件仍在，但已无引擎支撑。 | `5205f40`（2026-10-18）；`git grep -n "def enter_plan_mode" HEAD` → 空；`ga.py:471-490`（现行 `do_no_tool` 无 plan 分支）、`ga.py:554-576` | DESIGN §6.1（表 Plan 行）、§6.4 全节、§4.1.5 第 2 条、§4.3（mermaid `Plan 模式?` 节点）、§4.8.3 表 Plan 行、§13.3；RUNTIME §一（`K["Plan Hint"]`）、§4.3 后两行 |
| 2 | **轮次护栏节拍全部改动**：`turn % 13` → `% 17`；`turn % 31` → `% 41`；`turn % 10` 裸注入 `get_global_memory()` → `turn % 15` 且包 `<global_memory>…</global_memory>` 标签；`turn % 175` 去掉 `and (not _plan)` 条件。 | `5205f40`、`67817cc`（`fix(ga): fold periodic global_memory re-injection like <history> (#832) (#834)`）；`ga.py:564,566,568,570` | DESIGN §4.3（`turn % 7/10/75?`）、§4.8.3「每 7 轮 DANGER／每 10 轮重载／每 75 轮 ask_user」；RUNTIME §一 表（`turn % 7 / 10 / 75`）、§4.3 表 |
| 3 | **引擎新增工具名别名归一**：`dispatch()` 把 `Bash` / `PowerShell` 直接改写成 `code_run`（补 `type` 与 `script`），用于兼容走原生 function-calling 的第三方模型。 | `agent_loop.py:19`（`5ec4b12`） | DESIGN §3.3「引擎内置（不在 schema）：`no_tool`、`bad_json`」——现在还有第三个隐式入口 |
| 4 | **`code_run` 在 `type` 缺省时按命令前缀猜 shell**（`ls/cd/pwd/dir/echo/cat/git/pip/npm/curl/ssh`）。 | `ga.py:310`（`f7cadb6`） | DESIGN §3.3 工具表（`code_run`「subprocess 执行 Python/PowerShell」） |
| 5 | **`do_no_tool` 新增「DSML / XML 标签收尾」拦截**：回复尾部 50 字符含 `DSML` 或以 `>` 结尾 → 重试/退出。 | `ga.py:482-484`（`f7e4cc5` → `a9a36b4` → `5d17ade`） | DESIGN §4.1.5 四条决策清单（缺该条）；RUNTIME §四 |
| 6 | **`web_execute_js` 对非字符串 `script` 归一化**（dict/list → `json.dumps`），避免中断 loop。 | `ga.py:356`（`545017c`） | DESIGN §4.5（仅一句「页内执行 JS」） |
| 7 | **新增 L1 写保护硬闸门**：`file_write` 命中 `global_mem_insight.txt` 直接返回 error（"L1 must be patched carefully, no whole write!"）。记忆红线由「文档约定」升级为「运行时强制」。 | `ga.py:402-403`（前置提交 + `754acfd` 措辞修正） | DESIGN §2.1 / §5.3「索引必须极简、禁 overwrite」；RUNTIME §6.3 红线段——旧文档只当纪律描述，未提运行时会拒绝 |

### 2.2 记忆体系（L0–L4 / `memory/`）

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| 8 | **L0 `memory_management_sop.md` 全文重写**（92 行 → 64 行）。新结构为 `## 0. 核心公理` / `## 1. 未来预测原则（反向 + 归纳，动笔前统一判据）` / `## 2. 落盘执行规约（三步）`。新增概念：反向推理（预测未来起点并倒推，禁从当前终点正向复述）、真归纳（剥离特例 → 抽不变量 → 吞并旧条）、信息差底层原理、复用性硬筛、`*.py` 须按「未来可 import 的通用包」设计（接口未想清则不入库）、按**使用范围**而非重要程度定层（跨 >10 场景才进 L1）、L3 单份 ≤50 行/3KB（硬上限 100 行/10KB）、L2 统一单文件 <30KB、L1 指针「优先改名，99% 禁加括号」、单条目 ≤20 字节。删除：独立公理「神圣不可删改性」、`记忆层级架构` 图示段、`L1 ↔ L2/L3 同步规则` 表、「信息分类快速决策树」整节。 | `memory/memory_management_sop.md:1,26,34,36,42,44,48,52,56`；`grep -c "信息分类快速决策树\|核心公理 (Core Axioms"` → 0；演进链 `5205f40 → b70079d → e4d956f → 5ec4b12 → fb49f86 → 7395dfd → 84bd389 → 847981d → 77a7e37`（终态 2026-12-01） | **RUNTIME §五（全文收录，整节失效）**；DESIGN §2.3.0/§2.3.1（决策树、L1 两层映射、公理 4 条表述）、§5.3（「完整决策树见 L0 文档『信息分类快速决策树』」→ 该节已不存在）、§5.2 表 L0/L3 行 |
| 9 | **`memory_cleanup_sop.md`（专管 L1 的 L3）改内容**：删除「L2 瘦身流程（冗余长段→L3）」4 步与「坑：L2 历史脏字符导致 file_patch 匹配失败」整段；新增「简单判断：99% sop 没有必要加括号触发词」、「压缩四原则」的推论与触发词判定法、「整理流程」新增第 4 步审计幽灵条目、第 5 步禁值存储，以及新的「## L2/L3 整理」四条（禁 `_archive/`、`.bak`、`_old` 归档副本）。 | `memory/memory_cleanup_sop.md`（现行全文）；`git diff e86ca72 HEAD -- memory/memory_cleanup_sop.md`（`847981d`、`f308ee7`） | RUNTIME §6.3（全文收录，两处段落已不存在）；DESIGN §5.3 |
| 10 | **`subagent.md` 新增 Hub 投递路径**：「通过 Hub 向已有 agent 投递消息：查 GA 代码根 `frontends/hub.py`」；`--func` 定位收窄为「仅用于快速一次性任务，难以中途干预」；Map 模式新增浏览器 tab 约束（不共用 tab、每 agent ≤3 个、读完即关）。 | `memory/subagent.md`（`fb49f86`）；`frontends/hub.py:119-123,318-320` | DESIGN §6.2（只描述 `--task` 文件信箱）；RUNTIME §9 附录 `subagent.md` |
| 11 | **L4 归档脚本两处行为变化**：目标文件名冲突时自动加 `_2/_3…` 后缀再写；`all_histories.txt` 的历史行按首次出现顺序去重。 | `memory/L4_raw_sessions/compress_session.py:62-67`（`3f66861`）、`:141`（`4812364`） | DESIGN §5.4「Phase 1 详解：去重检查」与 Phase 3 |
| 12 | **`start_long_term_update` 的注入提示词重写**：旧「### [总结提炼经验] …」长模板改为「【记忆提纯】…」四条压缩式指令（融入旧条目、合并重复、禁无脑追加、完成后仍须向用户报告原任务结果），且 `get_global_memory()` 从尾部改到**前置**；L0 路径由相对 `'./memory/…'` 改为按代码根解析；新增「L1 超过 6000 字符 → 要求按 cleanup SOP 先整理」。 | `ga.py:513-526`（`f308ee7`、`1a44b3f`） | DESIGN §5.5（引用文案）；RUNTIME §4.6（全文引用，逐行不符） |
| 13 | **`vision_sop.md` / `ljqCtrl_sop.md` / `macljqCtrl.py` / `ocr_utils.py` / `ui_detect.py` 视觉-键鼠链路改版**：macOS 截图改为**进程内 Quartz**（不再 `screencapture` 子进程）；macOS 控件定位改为「优先 AX（`AXElements/AXFind/AXClick`），不可用再图像识别」；「Click 后 0% 像素变化 = 点歪了」判据改为「局部 diff=0 或 AXClick=False 未必失败，看控件值/焦点/截图」；新增 `ljqCtrl.TypeText`（macOS）；`ui_detect` 移除基于模板的图标命名（`8f6de5c`），改为轻量本地图标标签（`e15b763`）并修 YOLO daemon cuDNN 冲突（`2f3347e`）；vision 默认**保留原始分辨率**（缩放改为 opt-in）。 | `memory/macljqCtrl.py:2,41-53`（`0763061`）；`memory/ljqCtrl_sop.md` diff（`695147f`/`2bacbf6`）；`memory/vision_api.template.py:68`（`2eab21c`、`9fb4ead`）；`memory/ui_detect.py`（`8f6de5c`） | RUNTIME §9 附录 `ljqCtrl_sop.md` / `vision_sop.md` 全文；RUNTIME §2.4 键鼠行 |

### 2.3 LLM 适配层（`llmcore.py` / 新 `legacy_llmcore.py`）

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| 14 | **文本协议三件套从 `llmcore.py` 拆出到新文件 `legacy_llmcore.py`**：`ClaudeSession`、`LLMSession`、`ToolClient` 移走，靠 `legacy_llmcore.py` 尾部 `llmcore.ClaudeSession = …` 回挂名 + `llmcore.py` 末行 `try: import legacy_llmcore` 完成互相注册；`resolve_session()` 对非 native 配置打 `[Legacy] … 非native文本协议路径(待淘汰)` 日志。文件头明确「删除条件：[Legacy] 日志零引用后删本文件」。 | `legacy_llmcore.py:1-3,6,25,29,142-144`；`llmcore.py:1160-1166,1179`；`4ca9028`（2026-10-30） | DESIGN §4.2 双通道表、§4.4.3/§4.4.4「源文件：`llmcore.py`」与继承体系句、§3.1 容器图 `LC[llmcore.ToolClient / NativeToolClient]`、§13.1 核心文件表；RUNTIME §三（协议全文来源） |
| 15 | **`claude_compat`（`off`/`simple`/`half`）取代 `fake_cc_system_prompt` 开关**，新增 `assets/cc_system_template.txt`，system 块改由 `_cc_system()` 组装（CC 身份行 + 可选 CC 主提示 + 用户 system）。 | `llmcore.py:823-826,832-833,878`；`assets/cc_system_template.txt`（12 行，新增）；`be17b0a` | DESIGN §4.4.3/§7.3（system 块与 cache 描述）；`mykey_template` 相关段落 |
| 16 | **Gemini 经 OpenAI 通道支持**：`_parse_openai_sse/_parse_openai_json/_openai_stream/_msgs_claude2oai` 加 `gemini` 形参，新增 `_gemini_call_signature()` 以在历史回放中保留工具 signature。 | `llmcore.py:276,279,431,571,649`；`509f518` | DESIGN §4.2/§4.4.3（Session 变体表只列 Claude/OAI） |
| 17 | **Claude 流式思考可见性 `show_thinking`**（默认按 Claude Code 隐藏，置 True 时移除 `redact-thinking-2026-02-12` beta）。 | `llmcore.py:840,853`；`121a089`（PR #858） | 文档未提及（新增面） |
| 18 | **Codex/OpenAI 通道细节**：per-turn id、平台派生 fingerprint、`service_tier` 枚举新增 `ultrafast`；修复 OpenAI SSE 中 `tool_call` index 冲突。 | `llmcore.py:558,598,727`；`c756c46`、`c7defaf` | 文档未覆盖 |
| 19 | **`mykeys` 配置装载改为 `MyKeys` 类**（带 lock / mtime 判定 / `snapshot()`），`resolve_session()`、`resolve_client()`、`fast_ask()` 增加可选 `cfg=` 形参；按 agent 跟踪已应用的 mykeys 快照，热重载与运行中切换模型不再互相覆盖。 | `llmcore.py:16-77,1160,1169`；`a5979ea`、`2ba5529` | DESIGN §3.3「LLM 热重载」行、§4.8.2 ③ `extra_sys_prompt` 说明 |

### 2.4 前端 / Desktop / Hub / P2P

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| 20 | **主仓内的 Tauri 桌面前端源码被整体删除**（`frontends/desktop/static/`（含 6245 行 `app.js`）、`dist/`、`src-tauri/`、`packaging/`、`release_qualification/`、`DESIGN.md`、`package.json`）。桌面改为**独立私有 Desktop 仓**构建 standalone 组件，主仓只放置产物：Windows `frontends/GenericAgent.exe`、macOS `frontends/GenericAgent.app`、Linux `frontends/GenericAgent.AppImage`；**主仓 CI 全部删除**（`.github/workflows/desktop-*.yml`）。 | `5a4b6fa`（删除 desktop/）、`7fb22a2`（删 CI）、`250a7c2`（源码部署组装）；`git ls-tree HEAD frontends/desktop/` 现仅 7 个文件；新增 `docs/desktop_components.md` | DESIGN §3.2 分层图、§8.2「desktop_bridge.py \| Tauri 桥」、§12 UI 选型「Desktop = desktop_bridge + Tauri」；`macos_desktop_installation_zh.md` 通篇 DMG 流程 |
| 21 | **GA 侧接管桌面页面呈现**：新增 `frontends/desktop/sidebar.js`（641 行）+ `sidebar.css` + `chat-view.js` + `chat.css` + `SIDEBAR.md`，2026-12-03 一天内 20 余提交打磨本地/远端会话列表、远端工具载荷折叠、Markdown 渲染、composer 布局。 | `63db0d3`、`6ccdeda`、`9c63ffa` 及 `5278d32…a472438` 系列；`frontends/desktop/SIDEBAR.md` | DESIGN §8 前端章节完全未提该结构 |
| 22 | **新增 3 个前端模块**：`frontends/desktop_history.py`（桌面会话只存元数据，历史从 model_responses/L4 回放）、`frontends/desktop/remote_hub.py`（HubUnion 会话视图，不自建 hub）、`frontends/hub_host.py`（`HostSupervisor` 按需托管对等 agent）。配套新增 6 个测试文件。 | `a2eb541`、`9c63ffa`、`2ae8483`；`frontends/desktop_history.py:1`；`frontends/desktop/remote_hub.py:1`；`frontends/tests/test_{bridge_hub,desktop_history,desktop_remote_hub,hub_host,hub_p2p_wait,conductor_rendering}.py` | DESIGN §3.3 模块职责矩阵、§13 附录 |
| 23 | **Hub 子系统大幅扩展**：token 持久化到 `temp/.hub_token`；新增 `intervene` / `keyinfo` 注入 op（与 Task I/O 的 `_intervene`/`_keyinfo` 同语义，走 HTTP）；新增 `hub.call/peers` helper；手机会话按需 spawn；`WEB_PORT` 明确 localhost-only，远端只经 `hub_p2p`。P2P 侧新增 **HubUnion**（多 hub 同 UUID 房间形成并集 API：`name@hub`、`/api/hubs`、`POST /api/sessions {"hub"}`）、多 hub/多客户 group、lobby 呼叫式按需 pair、组 UUID 并入会话密钥 HKDF salt（防信令中间人）、重连退避策略。 | `frontends/hub.py:12,119-123,215-217,318-320`（`9dcbf5a`、`aab769f`、`e6ed9b3`）；`frontends/p2p_ws_client.py:1286,1391`（`56547d3`）；`f47403a`、`f462eab`、`29c93b8` | DESIGN §6（多 Agent 协作只写「文件 IPC + BBS」）、§8（通信协议只写双队列） |
| 24 | **Conductor 行为与安全边界变化**：分页 feed + 增量卡片渲染；用户消息打 `[用户消息]` 标签、`<user_msg>` / `<user_last_msg>` 每轮重注入（修「派发后不停止」）；CORS 与 `TrustedHostMiddleware` 收紧到 localhost；模型选择只存 agent memory。`hub.pyw` → **`service_manager.pyw`** 重命名（服务管理器）。 | `frontends/conductor.py:6-9,126,136,338`；`0b249bd`、`d4c2c54`、`eaba500`、`5ec4b12`、`24f7d6a`；`9f358ea`（rename，`git diff --name-status` 显示 `R098 hub.pyw → service_manager.pyw`） | DESIGN §3.2 分层图 `L0 Presentation … hub.pyw`、§6.8 Conductor |
| 25 | **新增 opt-in 旁路模型插件 `plugins/shadow_model.py`**（单个 `llm_before` hook，复制历史后台调用 `client.chat`，日志写 `temp/shadow_model/*.log`），上游并配 `docs/shadow_model.md`。 | `plugins/shadow_model.py`（`2c275ff` → `895a46f`）；`docs/shadow_model.md` | DESIGN §4.7 Plugin Hook 表（只有 hooks/langfuse） |

### 2.5 配置与上游文档

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| 26 | **`mykey_template.py` 大幅简化重写（333 → 66 行）**：开头两段 quick-start（Claude 兼容 / OpenAI 兼容，各 3 个字段），「到这里就可以用了」之后的集中高级选项区（`show_thinking` / `claude_compat` / `api_mode` / `context_win` / `proxy` 等），mixin 故障转移与聊天平台配置移到后半。**删除**「Session 类型速查」长注释、Prompt Cache 说明、以及 Zhipu / MiniMax / Kimi / OpenRouter 等渠道端点示例清单。 | `mykey_template.py:1-66`（`e4e610d`）；`git show e86ca72:mykey_template.py`（333 行，含渠道清单） | `GETTING_STARTED.md:86,128`；`installation_zh.md` 的 mykey 段落（路径仍对，措辞滞后） |
| 27 | **上游自身文档同步**：`docs/GETTING_STARTED.md` 两处措辞改为匹配新模板；`docs/macos_desktop_installation_zh.md` 首段加「以下为旧DMG说明…参见 Desktop组件与源码部署」。 | `git diff e86ca72 HEAD -- docs/GETTING_STARTED.md docs/macos_desktop_installation_zh.md` | 工作区两文件副本落后 |

**未变的主题**（同样需要说明）：9 个工具 schema（`assets/tools_schema.json`）**零 diff**（名称、描述、数量完全一致）；`assets/sys_prompt.txt`、`assets/insight_fixed_structure.txt`、`assets/global_mem_insight_template*.txt` 在本区间**零 diff**（最后修改分别早于基线）；`pyproject.toml` **零 diff**；`reflect/` 五个脚本文件集合与 `INTERVAL` 常量**零 diff**；`frontends/fsapp.py`（飞书）**零 diff**；`memory/` 下 29 个 SOP/脚本文件集合基线与 HEAD **完全相同**（无新增、无删除，只有 11 个文件内容变）。

---

## 3. 文档失效点清单

「旧文档位置」为工作区文件与行号；「源码证据」为 HEAD 工作树。

| # | 旧文档位置 + 章节 | 旧说法 | 现行事实 | 源码证据 |
|---|---|---|---|---|
| 1 | DESIGN_DOCUMENT.md:449（§3.2 逻辑分层） | `L0 Presentation … launch.pyw, hub.pyw` | `hub.pyw` 已改名为 `service_manager.pyw`（R098） | 顶层无 `hub.pyw`；`service_manager.pyw:20-32`（`EXCLUDES`/服务扫描） |
| 2 | DESIGN_DOCUMENT.md:594（§4.1.2 终止条件表） | `turn >= max_turns`，「默认 80」 | `agent_runner_loop(..., max_turns=40)`，`agentmain.run()` 实传 **180**（基线即如此，文档口径错） | `agent_loop.py:44`；`agentmain.py:201` `(基线前已失效)` |
| 3 | DESIGN_DOCUMENT.md:681（§4.1.5 `do_no_tool` 决策 第 2 条） | 「Plan 模式声称完成但未 `[VERIFY]` → 打回」 | 该拦截已从 `do_no_tool` 删除；Plan 模式在引擎侧不存在 | `ga.py:471-490`（无 plan 分支）；`5205f40` |
| 4 | DESIGN_DOCUMENT.md:935（§4.8.3 `next_prompt` 来源表） | 「每 7 轮 DANGER；每 10 轮重载 `get_global_memory()`；每 75 轮强制 `ask_user`」 | 现行为 `% 17` / `% 41` / `% 15`（且包 `<global_memory>` 标签）/ `% 175` | `ga.py:564,566,568,570` |
| 5 | DESIGN_DOCUMENT.md:729-734（§4.3 mermaid） | `C{turn % 7/10/75?}` → `E{Plan 模式?}` → `F[Plan Hint / 轮数上限]` | 节拍为 17/41/15/175；Plan 分支整体不存在 | 同上 |
| 6 | DESIGN_DOCUMENT.md:953（§4.8.3 WORKING MEMORY 锚点结构） | 锚点含 `<related_sop>path</related_sop>` | 锚点只有 `earlier_context` / `history` / `Current turn` / `key_info`，无 `related_sop`（基线也没有） | `ga.py:542-553` `(基线前已失效)` |
| 7 | RUNTIME…ZH.md:170（§4.1 WORKING MEMORY 模板） | `有不清晰的地方请再次读取{related_sop 若有}` | 现行不输出该行 | `ga.py:542-553` `(基线前已失效)` |
| 8 | RUNTIME…ZH.md:44（§一 拼装表）与 :27（mermaid） | 「轮次护栏 turn % 7 / 10 / 75（Plan 另有 120 轮上限）」 | 17/41/15/175；Plan 上限（旧代码为 190，非 120）已随 Plan 模式一起删除 | `ga.py:564-570`；`git show e86ca72:ga.py`（`turn >= 190`） |
| 9 | RUNTIME…ZH.md:183-189（§4.3 `[DANGER]` 表） | 5 行：`turn % 75` / `turn % 7` / `turn % 10` / Plan `% 5` / Plan `>=120` | 现行 4 行：`% 175` / `% 17` / `% 41` / `% 15`；文档漏 `% 41` 那条文案，Plan 两行整体失效 | `ga.py:564-570` |
| 10 | RUNTIME…ZH.md:204-220（§4.6 `start_long_term_update` 触发块全文） | 「### [总结提炼经验] …」+ 尾部再附 `get_global_memory()` | 文案改为「【记忆提纯】…」（4 条压缩指令），`get_global_memory()` 改为**前置**；L0 路径按代码根解析；新增 L1>6000 报警；`current_turn<10` 时改为拒绝执行 | `ga.py:513-526`（`f308ee7`、`1a44b3f`） |
| 11 | RUNTIME…ZH.md:224-317（§五 全文收录 L0） | 「核心公理 4 条 / 记忆层级架构 / L1·L2·L3 职责 / L1↔L2/L3 同步规则表 / 信息分类快速决策树」 | 现行 L0 已重写为 `0. 核心公理（5 条）` + `1. 未来预测原则（四问）` + `2. 落盘执行规约（三步）`；上述三节标题**均已不存在**，「神圣不可删改性」不再作为独立公理 | `memory/memory_management_sop.md`（64 行；headings 见 `:1,26,34,36,42,44,48,52,56`） |
| 12 | DESIGN_DOCUMENT.md:1015（§5.3 末句） | 「完整决策树见 L0 文档『信息分类快速决策树』」 | L0 中该节已被删除 | `grep -c "信息分类快速决策树" memory/memory_management_sop.md` → 0 |
| 13 | RUNTIME…ZH.md:363-402（§6.3 `memory_cleanup_sop.md` 全文） | 含「L2 瘦身流程（冗余长段→L3，事实无损）」4 步与「坑：L2 历史脏字符导致 file_patch 匹配失败」 | 两节已删；新增「简单判断：99% sop 没必要加括号」「审计幽灵条目」「禁值存储」「L2/L3 整理（禁 `_archive/`/`.bak`/`_old`）」 | `memory/memory_cleanup_sop.md`（现行全文） |
| 14 | RUNTIME…ZH.md:438（§九 引言）+ 附录 | 「以下 22 个文件为仓库**原文收录**」；附录含 `### verify_sop.md` | 附录确有 22 个 `### *.md`，但 **`memory/verify_sop.md` 在基线与 HEAD 都不存在**（幽灵条目）；`subagent.md / goal_hive_sop.md / ljqCtrl_sop.md / vision_sop.md / memory_cleanup_sop.md` 正文已变，收录内容不再等于原文 | `git cat-file -e HEAD:memory/verify_sop.md` 失败；`git diff --name-only e86ca72 HEAD -- memory/` |
| 15 | DESIGN_DOCUMENT.md:695,795（§4.2 双通道表 / §4.4.4 继承体系） | 「`ToolClient` 文本协议，Session 示例 `ClaudeSession`, `LLMSession`」「继承体系：`BaseSession` → `ClaudeSession`/`LLMSession`/…（均在 `llmcore.py`）」 | 三件套已移到 **`legacy_llmcore.py`**，标记「待淘汰」；`resolve_session()` 走非 native 时打 `[Legacy]` 日志；只有靠 `llmcore.py:1179` 的尾部 import 才能 `from llmcore import ToolClient` | `legacy_llmcore.py:1-3,6,25,29,142-144`；`llmcore.py:1160-1166,1179` |
| 16 | DESIGN_DOCUMENT.md:1290（§7.3 Prompt Cache） | 「`ClaudeSession` / `NativeClaudeSession`：system 块 `cache_control: persistent`」 | `NativeClaudeSession` 的 system 由 `_cc_system()` 生成，**没有 `persistent`**（只有 CC 身份行用 `ephemeral`）；`persistent` 只出现在 `legacy_llmcore.py` 的 `ClaudeSession`；此外现行还会给最后一个 tool 打 `ephemeral`（基线即如此，文档口径错） | `llmcore.py:823-826,878,880-882`；`legacy_llmcore.py:12` `(基线前已失效)` |
| 17 | DESIGN_DOCUMENT.md:1132,1196-1207（§6.1 表 + §6.4 Plan 模式全节）、:1505（§13.3） | Plan 模式由 `code_run` + `enter_plan_mode` 驱动，`do_no_tool` 会拦截未 `[VERIFY]` 的完成声明 | 引擎无 `enter_plan_mode`；只有前端 `plan_state.py` / `continue_cmd.py` **只读解析日志里的 `enter_plan_mode(...)` 文本**，并在必要时直接写 `working['in_plan_mode']` 作 fallback（前端行为，不影响 loop 语义） | `git grep "def enter_plan_mode" HEAD` → 空；`frontends/plan_state.py:194,270-277`；`frontends/continue_cmd.py:664-671` |
| 18 | DESIGN_DOCUMENT.md:1254（§6.9 reflect 表） | `goal_mode.py` INTERVAL = **3s** | `INTERVAL = 5`（基线也是 5，文档错） | `reflect/goal_mode.py:6` `(基线前已失效)` |
| 19 | DESIGN_DOCUMENT.md:1330（§8.2，章节号误编为 7.2）与 :1465（§12） | 「`frontends/desktop_bridge.py` \| Tauri 桥」「Desktop = `desktop_bridge` + Tauri」 | `desktop_bridge.py` 是 **HTTP 命令/数据通道 + WS 仅推 session-state 通知**的桥（文件头列出全部 HTTP API）；Tauri UI 与静态资源已移出主仓，由独立 Desktop 仓产物放入 `frontends/GenericAgent.{exe,app,AppImage}` | `frontends/desktop_bridge.py:1-40`；`5a4b6fa`、`docs/desktop_components.md` |
| 20 | DESIGN_DOCUMENT.md:449,458（§3.2 分层）与 §3.3 职责矩阵 | L4 Drivers / frontends 未列 hub / hub_p2p / hub_host / desktop_history / shadow_model；无 Hub 协作模式 | 现行 frontends 下 39 个 py/pyw，含 `hub.py`/`hub_host.py`/`hub_p2p.py`/`p2p_ws_client.py`/`desktop_history.py`/`desktop/remote_hub.py`/`worldline.py`/`genericagent_acp_bridge.py` 等 | `git ls-tree --name-only HEAD frontends/` |
| 21 | GETTING_STARTED.md:128 | 「完整字段说明（`thinking_type` / `reasoning_effort` / `context_win` / `proxy` / **Zhipu / MiniMax / Kimi / OpenRouter 等渠道示例**）见 `mykey_template.py` 顶部注释」 | 新模板仅 66 行，**渠道示例清单已删除**；高级选项在「===== 到这里就可以用了 =====」之后，mixin 与平台配置在后半。上游已把这句改为「常用高级选项、自动故障转移和聊天平台配置见 `mykey_template.py` 后半部分」 | `mykey_template.py:22-40,41-52,54-66`；`git diff e86ca72 HEAD -- docs/GETTING_STARTED.md` |
| 22 | GETTING_STARTED.md:86 | 「填入你的 API 信息。**选一种填就行**」 | 上游改为「按接口协议选择开头的一段配置，**取消整段注释，填好地址、API Key 和模型名**」——与新模板注释一致（模板首行明确「按服务商的接口协议选择，不是按模型名字选择」） | `mykey_template.py:1-2`；上游 `docs/GETTING_STARTED.md:86` |
| 23 | macos_desktop_installation_zh.md 全文（:5 `GenericAgent_x.x.x_aarch64.dmg`） | 通篇「双击 DMG → 拖到 Applications → `xattr -cr`」 | 上游已加首段提示：「以下为旧DMG说明。新的源码部署使用独立签名 `.app`」；现行分发为 Desktop 仓产物 `GenericAgent-Desktop-macOS-arm64.zip` → 解压为 `frontends/GenericAgent.app`（ad-hoc 签名，仅 Apple Silicon） | 上游 `docs/macos_desktop_installation_zh.md:3`；`docs/desktop_components.md` |
| 24 | DESIGN_DOCUMENT.md:67（§1 概述） | 「核心约 **3K 行** Python（`agent_loop.py` + `agentmain.py` + `ga.py` 主干）」 | 三个被点名文件合计 **1095 行**（133/365/597；基线 1092）；加上 `llmcore.py` 1180 与 `legacy_llmcore.py` 145 共 2420 行。口径与数字均不自洽（基线时即如此） | `wc -l agent_loop.py agentmain.py ga.py llmcore.py legacy_llmcore.py` |
| 25 | RUNTIME…ZH.md:56-61（§2.1 `assets/sys_prompt.txt` 全文摘录） | 摘录 6 行，「必须在回复文本**中**用 `<summary>`」 | 现行文件 10 行：措辞为「必须在回复文本**头部用小于30词** `<summary>`」，并多出 4 条行动原则（行动也是认识 / 自主闭环 / 完成发生在现实中 / 受阻或预算耗尽时交付最大可用结果） | `assets/sys_prompt.txt`（10 行，最后修改 `3327a6c` 2026-08-25） `(基线前已失效)` |
| 26 | RUNTIME…ZH.md:75-80（§2.3 / §6.1「宪法」五条） | 第 3 条含「…；**3 次失败请求干预**」 | 现行 `insight_fixed_structure.txt` 第 3 条为「分步执行，控制粒度，限制失败半径」，该短语已删（constitution#3 dedupe） | `assets/insight_fixed_structure.txt`（最后修改 `1b6442f` 2026-09-14） `(基线前已失效)` |
| 27 | RUNTIME…ZH.md:83-108（§2.4）与 :336-360（§6.2）「当前 `global_mem_insight.txt`」 | 作为「当前文件内容」列出，L3 清单含 `skill_search`、`plan_sop` | 该文件**不在仓库里**：`.gitignore:39` `memory/*` 未放行，`global_mem_insight.txt` 与 `global_mem.txt` 均被忽略；运行时若不存在则由 `assets/global_mem_insight_template{,_en}.txt` 生成。模板 L3 清单为 `… | adb_ui.py | project_mode_sop`，**无 `skill_search`、无 `plan_sop`**（`skill_search` 全仓查无此文件） | `agentmain.py:29-33`；`git check-ignore -v memory/global_mem_insight.txt`；`assets/global_mem_insight_template.txt:6-8` |

---

## 4. 文档仍然成立的部分

以下逐条在 HEAD 复核过，**基线 → 现行未变**，可放心保留：

1. **9 个原子工具的名称与语义**：`assets/tools_schema.json` 在本区间**零 diff**，仍是 `code_run / file_read / file_patch / file_write / web_scan / web_execute_js / update_working_checkpoint / ask_user / start_long_term_update`（DESIGN §3.3 表、RUNTIME §3.1 仍准确）。引擎内置仍含 `no_tool` / `bad_json`（`agent_loop.py:26,28`），另有新增的 `Bash/PowerShell` 别名（见 §2 变更 #3）。
2. **`agent_runner_loop` 骨架与「约 100 行」的口径**：`agent_loop.py` 在本区间只新增 1 行；函数体 43-108 行（66 行），控制流、`StepOutcome` 三字段、`_done_hooks`、每 10 轮 `client.last_tools=''`、末轮 `messages=[{user, tool_results}]` 全部与 DESIGN §4.1.4 伪代码逐行一致（DESIGN_DOCUMENT.md:632-674）。
3. **三种运行模式与全部 CLI 开关**：`--task / --func / --reflect / --input / --history / --llm_no / --verbose / --nobg / --nolog / --no-user-tools` 在 HEAD 与基线逐行相同（`agentmain.py:235-244`）；`force_non_stream`（`agentmain.py:59,197`）与 `put_task(query, source=…)`（`:145`）未变。DESIGN §2.2 整节仍成立。
4. **Task I/O 信箱协议**：`input.txt` / `outputN.txt` + `[ROUND END]` / `reply.txt` / `_intervene` / `_keyinfo` / `_stop` / `_history.json` 全部仍在（`agentmain.py:275,285,289,291-294`；`ga.py:572-575`）。DESIGN §2.2.2–§2.2.4、§6.2、§6.3 仍准确。
5. **`get_system_prompt()` 拼装顺序**：`sys_prompt{lang_suffix}` + `Today: %Y-%m-%d %a` + `get_global_memory()`，再按 `peer_hint` 追加 `[Peer]`（`agentmain.py:35-39,187`）。RUNTIME §一 / §2.2 / §2.5 成立。
6. **`get_global_memory()` 的组成**：`assets/insight_fixed_structure{suffix}.txt` + `memory/global_mem_insight.txt` + `cwd = <CodeRoot>/temp`（`ga.py:577-589`）。RUNTIME §2.3 结构成立（仅措辞见失效点 #26）。
7. **`MixinSession` 容灾语义**：`llm_nos` / `max_retries` / `base_delay`（退避 `min(30, base*1.5^n)`）/ `spring_back`（默认 300s 回切）。DESIGN §4.2 / §4.4.4 成立（`llmcore.py:1016-1020,1094`）。
8. **对话侧压缩三机制与参数**：`compress_history_tags(keep_recent=10, max_len=800, interval=5)`、`trim_messages_history` 以 `context_win*3` 为阈值、`trim_keep_rate` 默认 0.6（`BaseSession` 对特定渠道设 0.3）。DESIGN §7.1 表仍准确（`llmcore.py:80,139-141,704`）。
9. **L4 归档四阶段与阈值**：格式检测 / `_compress_raw`（剔 System Prompt、剔 ASSISTANT 段）/ <4.5KB 跳过 / `<history>` 滑窗去重 / 月度 `YYYY-MM.zip` / 删除已处理原始日志——全部仍在（`memory/L4_raw_sessions/compress_session.py:59,159-224`），且 `reflect/scheduler.py:65` 仍是 `43200s` 触发、`INTERVAL = 120`。DESIGN §5.4 长图与 §6.9 表的 `scheduler.py 120s` 成立。
10. **Plugin Hook 事件集与装载方式**：`agent_before/after`、`turn_before/after`、`llm_before/after`、`tool_before/after` 与 `discover_and_load()` 扫 `plugins/*.py` 未变（`agent_loop.py:33,56-58,84,104`；`agentmain.py:12`；`plugins/hooks.py:46`）。DESIGN §4.7 成立（只是未收录新插件）。
11. **浏览器桥双通道端口**：`TMWebDriver` WS `18765`，HTTP 通道为 `port+1 = 18766`（`TMWebDriver.py:41,51`），文件本区间零 diff。DESIGN §4.5 / §3.3 成立。
12. **`display_queue` 消息形状**：`{next | done, source, turn, outputs}`（`agentmain.py:208-217`）与 `source` 取值 `user/task/func/reflect/hub` 未变。DESIGN §8.1 成立。
13. **记忆五层的文件位置与「L1/L2 默认注入、L3 按需 `file_read`、L4 不注入」**：分层骨架不变（`ga.py:577-589`、`agentmain.py:26-33`）。DESIGN §2.3.0 图书馆类比表、§5.1、§5.2、MEMORY_EVOLUTION_QUICKSTART §4 仍成立——但**写入判据**已换（见 §2 变更 #8/#9），需要改写文字而非删除结构。
14. **`memory/` 文件集合无增无删**：29 个 `.md`（含 `plan_sop.md`、`supervisor_sop.md`、`checklist_sop.md` 等）与 `adb_ui.py`/`ocr_utils.py`/`ui_detect.py`/`vision_api.template.py` 在基线与 HEAD 完全同名存在。DESIGN §13.2、RUNTIME §9 的文件清单（除 `verify_sop.md` 幽灵条目）仍对得上。
15. **SETUP_FEISHU.md 全文仍有效**：`frontends/fsapp.py` 本区间**零 diff**；`fs_app_id` / `fs_app_secret` / `fs_allowed_users` 配置键与 `open_id` 语义不变（`frontends/fsapp.py:346-348,851`），`assets/configure_mykey.py:420-425` 也仍按同一组键生成。
16. **installation.md / installation_zh.md 的路径与命令**：`uv venv && uv pip install -e ".[ui]"`、`python agentmain.py`、`python frontends/tuiapp_v2.py`、`python launch.pyw`、`python assets/configure_mykey.py`、`frontends/GenericAgent.exe` 全部仍在原位（`pyproject.toml` 零 diff；`ga`/`ga.cmd`/`ga_cli/` 未变）。只有 `GenericAgent.exe` 的**来源**变了（现由 Desktop 仓产物放入），不是路径失效。
17. **MEMORY_EVOLUTION_QUICKSTART.md 的骨架**（§3「两套记忆别混」、§7「Prompt 里到底带了什么」的层级示意、§10 自检 4 问）在现行实现下仍然成立；只有 §5 例子里的 L1 写法 `gbrain_install_sop(gbrain安装)` 与新 L0「99% 禁加括号」的规约冲突（示例与新规则不一致，不是机制失效）。

---

## 5. 建议

### 5.1 必须重写（照现状会误导实现）

1. **DESIGN §6.4 Plan 模式整节 + §6.1 Plan 行 + §13.3 Plan 行**：引擎侧已无 `enter_plan_mode`，`do_no_tool` 的 `[VERIFY]` 拦截已删。要么标注「Plan 现为 SOP/前端层约定，loop 不提供强制」，要么整节移到「已退役」附录。
2. **RUNTIME §五（L0 全文收录）**：现行 `memory_management_sop.md` 是另一份文件（64 行，反向推理 + 未来预测四问 + 落盘三步）。这是全套文档里失效最严重的一节，因为它 100% 是「原文收录」而原文已换。
3. **RUNTIME §4.3 / §4.6 与 DESIGN §4.3 / §4.8.3 / §5.5（护栏节拍 + 记忆结算提示词）**：按 `ga.py:513-526,564-570` 重写为 `% 17 / % 41 / % 15(<global_memory> 包裹) / % 175` 与「【记忆提纯】…」。
4. **DESIGN §4.2 / §4.4.3-4.4.4 / §13.1 的 `ToolClient`/`ClaudeSession`/`LLMSession` 归属**：改为「native 为默认路径（`llmcore.py`），文本协议三件套在 `legacy_llmcore.py`，标记待淘汰、靠尾部 import 回挂名」，并补 `claude_compat` 与 `_cc_system()`。
5. **DESIGN §8 前端章节 / §12 UI 选型 / §3.2 分层图**：桌面形态改为「主仓 `desktop_bridge.py`（HTTP 命令 + WS 状态）+ 独立 Desktop 仓的 Tauri 组件产物」；补 `frontends/desktop/{sidebar,chat-view}.js`、`desktop_history.py`、`desktop/remote_hub.py`。
6. **新增「Hub / HubUnion / hub_p2p」一节**（DESIGN §6 或 §8）：这是本轮最大的新增子系统（token 文件、inject op、HubUnion 并集 API、HKDF salt、`hub_host.py` 按需托管），旧文档完全空白，而 `memory/subagent.md`、`memory/goal_hive_sop.md` 都已把 Hub 当主路径引用。
7. **RUNTIME §九 附录**：删掉不存在的 `verify_sop.md`，并重新生成 `subagent.md`、`goal_hive_sop.md`、`ljqCtrl_sop.md`、`vision_sop.md`、`memory_cleanup_sop.md` 五节（文件末尾已承诺「更新 SOP 后请重新生成本文件」）。
8. **`macos_desktop_installation_zh.md`**：与上游一样在首段加「旧 DMG 说明」提示，或直接改写为 `desktop_components.md` 的 mac 分支。

### 5.2 锚点更新（内容对、指针错，改动成本低）

| 位置 | 改法 |
|---|---|
| DESIGN:449 | `hub.pyw` → `service_manager.pyw` |
| DESIGN:594 | 「默认 80」→ 「签名默认 40（`agent_loop.py:44`），`agentmain.run()` 实传 180（`agentmain.py:201`）」 |
| DESIGN:1254 | `goal_mode.py` `3s` → `5s` |
| DESIGN:953 / RUNTIME:170 | 删除 `<related_sop>` 行 |
| DESIGN:1290 | `cache_control` 说明拆成 legacy（persistent）与 native（ephemeral + `claude_compat`）两种 |
| DESIGN:67 | 行数口径改为「`agent_loop`+`agentmain`+`ga` 约 1.1K 行，加 `llmcore`/`legacy_llmcore` 约 2.4K 行」 |
| DESIGN 内部编号 | §8 下的「7.1 / 7.2」（:1296、:1324）与 §11 下的「10.1 / 10.2」（:1436、:1448）重复编号需修正 |
| MEMORY_EVOLUTION_QUICKSTART:191 | `reflect/bbs.py` → `reflect/agent_team_worker.py`（`reflect/bbs.py` 在基线与 HEAD 都不存在） |
| RUNTIME:145-152（§3.2） | `THINKING_PROMPT_ZH` 锚点仍有效（`llmcore.py:1100`），但需补 `show_thinking` 与 `claude_compat` 两个新配置面 |
| GETTING_STARTED:86,128 | 直接采用上游已改好的两行（与新 `mykey_template.py` 一致） |
| 各文档首部版本声明 | `DESIGN_DOCUMENT.md:3-4` 的「版本 2.2 / 最后更新 2026-06 / 适用 v1.0+」应更新为「对齐源码 `9c63ffa`（`v0.2.1` 后 92 提交）」 |

### 5.3 建议新增（现行有、文档无）

1. `docs/shadow_model.md` 与 `docs/desktop_components.md` 的中文对照（上游本轮新增，工作区未收录）。
2. **记忆写入判据的新旧对照表**：旧 L0「环境事实 / 通用规律 / 特定任务技术」三分决策树 vs 新 L0「未来预测四问 + 按使用范围定层 + 复用性硬筛」，并补上运行时新增的两道硬闸门（`file_write` 拒绝整写 L1、L1>6000 报警）。
3. **模型通道矩阵**：`native_claude` / `native_oai`（含 `api_mode: responses`、Gemini）、`claude_compat: off|simple|half`、`show_thinking`、`service_tier: …|ultrafast`、`MyKeys` 热重载语义。
4. **本地脚本说明**：`demo_quick.py`（本地一键调试入口，依赖 `native_oai_debug_config`）——若继续使用应在 GETTING_STARTED 写一句；不用则建议清理。
5. **Conductor 的 localhost-only 边界**（CORS + `TrustedHostMiddleware`）与 `stapp` 长答案折叠行为。

---

*本文件由源码核查生成，未改动 GenericAgent 源码仓（未 checkout / 未 commit / 未清理脏提交）。所有论断可用文中给出的 `file:line` 与 commit hash 复核。*
