# AgentScope 架构文档变更对照（基线 → 现行）

| 项 | 值 |
|----|-----|
| **结构级基线** | tag **`v2.0.10`** = `e6c014f0`（2026-10-12，`__version__ = "2.0.10"`） |
| **论断级基线** | **`976e2ffc`**（2026-10-15，`src/agentscope` 当时 tip，`__version__ = "2.0.11dev"`） |
| **文档最后改动时的源码 tip** | **`f386f284`**（2026-11-30，`__version__ = "2.0.13dev"`） |
| **现行源码** | **`328b635c`**（2026-12-03，`__version__ = "2.0.13dev"`，`git describe` = `v2.0.12-194-g328b635c`） |
| **检查日期** | 2026-12-03 |
| **源码仓 HEAD 说明** | HEAD `5a064165`（msg "111111"）**只新增 `docs/` 下 5 个 md**（把本套分析文档拷进源码仓），**不含任何 `src/` 变更**。因此本文全部核查以 **`328b635c`** 为准，不引用 `5a064165` 里的内容。 |

**路径简写**：源码 = `/Users/gqli/work/deepagents/agentscope/`，包根 = `src/agentscope/`；文档 = `/Users/gqli/work/deepagents/docs/agentscope/`。文中 `file:line` 均指 `328b635c` 工作树状态。

---

## 1. 版本与基线说明

### 1.1 为什么给两条基线

| 文档 | 首次提交 | 最后一次实质改动 | 推断的源码基线 |
|------|----------|------------------|----------------|
| `AGENTSCOPE.md` | `e14575b8`（2026-10-14） | `6026f238`（2026-11-30 22:03，+57 行，全部落在 App §5 wakeup/inbox 处） | 正文主体 = 2026-10-13/14 的 `src`；**仅** App §5 那段是 2026-11-30 追加 |
| `MODULE_ARCHITECTURE_ATLAS.md` | `e14575b8`（2026-10-14） | 无（此后未改） | 2026-10-13/14 |
| `PROMPTS_CATALOG.md` | `e14575b8`（2026-10-14） | 无 | 2026-10-13/14 |
| `TOPICS_AND_GAPS.md` | `e14575b8`（2026-10-14），正文自述「最后更新 2026-10-13」 | 无 | 2026-10-13 |

所以：

- **结构级基线 `v2.0.10`**（`e6c014f0`）：做目录树/包清单对照用它最干净（一个正式 tag，且 `_version.py` 与文档自述的 `2.0.10dev` release note 引用一致）。文档写作时 `2.0.11dev` 尚未切出（`bcf908f6` bump 2.0.11dev 在 2026-10-13）。
- **论断级基线 `976e2ffc`**：正文里所有「409 / 无队列 / 无 steer」这类行为论断，在 `976e2ffc`（2026-10-15 tip）都能对上；用它做失效判定不会把「文档写的时候就不对」和「后来代码变了」混成一堆。

文档正文的**版本声明**是 `AGENTSCOPE.md` L7「**版本** | AgentScope v2 `main`」——没有写死 tag。正文内嵌的官方链接是 `docs.agentscope.io/en/versions/**2.0.10dev**/release-notes`（`AGENTSCOPE.md` L3744、L3780）。按「正文声明为准」的规则：主体对应 **2.0.10 / 2.0.11dev 时代**，追加段对应 **2.0.13dev 未发布态**。

### 1.2 现行与基线之间的量

| 区间 | 触及 `src/agentscope/` 的提交 | 文件级（A/M/R） | 非 YAML 的 A/D/R |
|------|------------------------------|------------------|-------------------|
| `v2.0.10..328b635c` | **381** | 96 A / 351 M / 1 R096 | — |
| `976e2ffc..328b635c`（论断级基线 → 现行） | **364** | 88 A / 350 M / 1 R096 | **44**（含 43 个新 `.py`） |
| `v2.0.12..328b635c` | **174** | — | — |
| `f386f284..328b635c`（文档最后改动 → 现行） | **22** | — | **6**：`credential/_zhipu.py`、`formatter/_zhipu_formatter.py`、`model/_zhipu/{__init__,_model}.py`、`rag/_vdb/_zvec.py`、`workspace/_lease.py` |

包内文件数：`976e2ffc` 652 → `328b635c` **740**（`.py`：502 → **545**）。

**唯一的文件删除**：`app/_service/_errors.py` → `exception/_classification.py`（`R096`，`26df0b37` 2026-11-30）。其余全是新增/修改，**没有任何库级或 App 级子系统被移除**。

### 1.3 目录树对照（结构级基线 `v2.0.10` → 现行）

**顶层包**：`v2.0.10` 没有 `asr/`；现行多出 **`asr/`**（`812eaecd` 2026-10-13 引入，正好卡在基线边界上：`v2.0.10` 无、`976e2ffc` 有）。其余 30 个顶层条目完全一致。

**新增模块（`976e2ffc..328b635c`，按包）**：

| 包 | 新增 | 引入提交 |
|----|------|----------|
| `app/`（根） | `_chat_input_store.py`、`_chat_receipts.py`、`_client_external_tool.py` | `2350af90`(10-30) / `8cdcc4f9`(11-26) / `6dd669b0`(11-12) |
| `app/_manager/` | `_chat_input_queue.py`（`ChatInputQueue`） | `2350af90` 2026-10-30 |
| `app/_router/` | `_asr.py`、`_background_task.py`、`_voice_profile.py`、`_media_types.py` + 3 个 `_schema/_*` | `9c006f38`(11-03) / `cfd3d999`(11-09) / `41c3ada4`(10-30) |
| `app/middleware/` | `_steering_middleware.py`、`_chat_tts_middleware.py` | `9a2d631f`(11-02) / `8cdcc4f9`(11-26) |
| `app/channel/` | `_approval.py` | `28bfe6eb` 2026-11-19 |
| `app/storage/` | `_model/_voice_profile.py`、`_model/_session_list.py`、`_sql/_session_list.py`、`_alembic/versions/0005_voice_profiles.py`、`0006_session_list_index.py` | `41c3ada4` / `515befdb`(11-25) |
| `app/_service/` | `_asr_model.py`（另 `_errors.py` 迁出） | `9c006f38` |
| `middleware/`（库） | `_steering.py`、`_steering_queue.py` | `9a2d631f` 2026-11-02 |
| `model/` | `_zhipu/`（新 Provider）、`_content_block.py` | `c1074849`(12-03) / `051c7a77`(11-11) |
| `credential/` `formatter/` | `_zhipu.py` / `_zhipu_formatter.py` | `c1074849` |
| `rag/_vdb/` | `_zvec.py`（`ZvecStore`） | `298bd80b` 2026-12-02 |
| `realtime/` | `_openai_live/`（`OpenAILiveModel`） | `692066f3` 2026-11-10 |
| `tts/` | `_minimax/`、`_voice_cloning_client_base.py`、`_voice_utils.py`、`_dashscope/_endpoints.py` + 3 家 `_voice_cloning_client.py` | `7b5b37d5`(11-13) / `41c3ada4`(10-30) / `533bf41e`(11-16) |
| `asr/` | `_dashscope/`（含 `_realtime_model.py`）；`asr/` 本身在 `v2.0.10..976e2ffc` 间新建 | `9c006f38` 2026-11-03 |
| `workspace/` | `_lease.py`、`_overwrite.py` | `b9a9a1c3`(12-02) / `1a53ecde`(11-26) |

`workspace/` 的沙箱**谱系没有新增后端**（`_applecontainer/_bubblewrap/_daytona/_docker/_e2b/_k8s/_opensandbox` 与基线逐一同名），新增的两个文件是**租约契约**与**归档型容器写回工具**，不是新隔离技术。

### 1.4 `_archive/` 状态

`_archive/` 仍是历史归档（`_archive/README.md`：「**阅读请只用上级目录的 AGENTSCOPE.md**」），本次不核查其内容。注意 `AGENTSCOPE.md` 里指向 `_archive/REALTIME_AGENT_ARCHITECTURE.md`、`_archive/ARCHITECTURE_FULL.md` 的链接**仍然有效**（文件在）；但见 §3 F1–F3 的三个同级链接已断。

---

## 2. 重大变更清单（按主题）

> 每条：**变更内容 | 证据 | 影响的旧文档章节**。「失效」= 旧文档明确说反了；「缺口」= 旧文档没写但已成为主线能力。

### A. App 运行时控制面：聊天输入队列 + steer（本文档集最大的失效点）

1. **新增服务端可编辑聊天 FIFO（每 session 一条 durable 队列）** —— `POST /chat` 的普通用户消息不再「直接 spawn 或 409」，而是一律入队，返回 `status="queued"` + `queue_item_id`。
   证据：`app/_router/_chat.py:593-644`（`if isinstance(request.input, (Msg, list))` → `enqueue_chat_input(...)` → `ChatTriggerResponse(status="queued", ...)`）；`app/_manager/_chat_input_queue.py:68` `class ChatInputQueue`；`app/message_bus/_keys.py:272-303`（`_CHAT_INPUTS`、dispatch/mutation lock、pending/inflight registry、recovery、per-user quota lock + `CHAT_INPUT_MAX_LEN=100`、`CHAT_INPUT_USER_MAX_LEN=500`）；`app/_bus_ops.py:402` `enqueue_chat_input`。引入：`2350af90`（2026-10-30，#2236，已含在 tag `v2.0.12`）。
   影响：`AGENTSCOPE.md` **§4.2.3**（L3253-3265）**失效**；§4.2 格子总表 L3284/L3296 **失效**；§4.3 入格图 L3310、L2994 **失效**；§6.7 表 L4115 **失效**；`MODULE_ARCHITECTURE_ATLAS.md` §C4 无此队列（缺口）。

2. **队列 REST 面**：`GET /chat/queue`、`PATCH /chat/queue/order`、`POST /chat/queue/{item_id}/steer`、`PATCH /chat/queue/{item_id}`、`DELETE /chat/queue/{item_id}`、`POST /chat/submissions`、`POST /chat/submissions/{id}/cancel`。
   证据：`app/_router/_chat.py:106,129,188-192,233-237,293-298,359-362,426-429`。
   影响：`AGENTSCOPE.md` §4 路由清单、App §3 模块地图 L2869（缺口）。

3. **steer 成为一等 API（库 + App 两层）**：库级 `SteeringMiddleware`（`on_reply`/`on_reasoning`，把 steering 输入合成 `HintBlock` 注入当前 reply）+ 协议类型 `SteeringInput/SteeringQueue/SteeringReceipt/SteeringSource`；App 级 `SteeringMiddleware(SDKSteeringMiddleware)` 绑 bus 队列。
   证据：`middleware/_steering.py:25,48,87,126,199`；`middleware/_steering_queue.py`；`middleware/__init__.py:15-21`（已导出）；`app/middleware/_steering_middleware.py:24,152`；装配位置 `app/_service/_chat.py:1490`（在 `InboxMiddleware` **之前**）。引入：`9a2d631f`（2026-11-02，#3638，tag `v2.0.12`）。
   影响：`AGENTSCOPE.md` L3260 **失效**；`TOPICS_AND_GAPS.md` L38、§5.3 L113-120 **失效**；§6 优先级 P2 L132 **已完成**；L164「总目录未单独列出 steer」**失效**；`AGENTSCOPE.md` Middleware Part **缺口**（§1/§2/§3/§7 源码索引全无 steering）。

4. **wakeup 新增第 4 种 kind `queued_message`**（浏览器队列泵信号），`enqueue_run_trigger` 的 `kind` 联合类型随之扩到 4 个。
   证据：`app/message_bus/_keys.py:53`；`app/_bus_ops.py:259-296`（docstring 逐 kind 释义）；`app/_manager/_wakeup_dispatcher.py:347,363-374`。
   影响：`AGENTSCOPE.md` L3730 **失效**；`MODULE_ARCHITECTURE_ATLAS.md` L837 **失效**。

5. **`ChatService.run` 签名扩展**（`queue_item_id`、`input_persisted`、`submission_id`、`client_external_tools`、`client_builtin_tools`、`pipeline_tts_config`、`pipeline_chat_config`）；`ChatRequest` 新增 `mode`/`submission_id`/`client_request_id`/`client_builtin_tools`/`client_external_tools`；`ChatTriggerResponse.status` 由 `str` 收窄成 `Literal["started","queued"]`。
   证据：`app/_service/_chat.py:401-419` vs 基线 `976e2ffc` 同函数仅 10 个参数；`app/_router/_schema/_chat.py:23-25,60-66,111,121`。
   影响：`AGENTSCOPE.md` 类图 L291（`+run(user_id, session_id, msg)`）、L3515、L3762（`await chat_service.run(session_id)`）—— **签名级失真**（L3762 那行连参数都不对）。

6. **HITL resume 与 Channel 语义不变，但 409 的角色缩小**：现在 409 只剩三处（`ChatSubmissionConflictError`、直接 `None` 续跑的 registry 冲突、`SessionBusyError` 全局 handler），新增 **429（队列配额）/503（队列变更锁忙）**。
   证据：`app/_router/_chat.py:628-639`、`649-672`（`None` 仍 `chat_run_registry.spawn`，`RuntimeError → 409`，见 `app/_manager/_chat_run_registry.py:80`）；`app/_app.py:480-488`（`SessionBusyError → 409`）；`app/_bus_ops.py:70-80`（三个新异常）。
   影响：`AGENTSCOPE.md` §4.3.1（L3458-3494）**部分失效**——「session_lock vs Registry 409」的分析框架仍成立，但**触发面**已变（新用户消息不再走 Registry）。

### B. 客户端声明的外部工具 / 交互输入

7. **`ClientExternalToolDefinition` + `ClientBuiltinToolName = Literal["AskUser"]`**：客户端在 run 级声明外部工具与原生外部工具，随 trigger 透传，run 内作用域隔离。
   证据：`app/_client_external_tool.py:30,134,239`；`app/_router/_chat.py:585-586,613-614`；`app/_service/_chat.py:413-417`。引入：`6dd669b0`（2026-11-12，#2394）。
   影响：`AGENTSCOPE.md` 库内核 §6 HITL 行 L564、App §4/§6（缺口）。

### C. 语音栈（ASR / TTS / 音色 / 管线语音模式）

8. **`asr/` 从「只有 OpenAI 批量」扩到 DashScope 批 + DashScope 实时**；`asr/__init__.py` 导出 `ASRModelBase/ASRModelCard/ASRResponse/DashScopeASRModel/DashScopeRealtimeASRModel/OpenAIASRModel`。
   证据：`asr/__init__.py`；`asr/_dashscope/{_model,_realtime_model}.py` + 3 个模型 yaml。引入：`9c006f38`（2026-11-03）。
   影响：`AGENTSCOPE.md` 扩展 §7 L5390、源码索引 L5455（缺口）。

9. **App 侧 ASR 面新增**：`GET /asr-model/`、`POST /asr/transcriptions`、`POST /asr/realtime/token`、**`WebSocket /asr/realtime`**（浏览器 PCM 代理到服务端实时 ASR）；服务侧 `app/_service/_asr_model.py`。
   证据：`app/_router/_asr.py:58,91,189,243`；`app/_service/_asr_model.py`。
   影响：`AGENTSCOPE.md`「ASR **没有**默认 Middleware / 要么自己调」L5390 → 现需限定为「库 middleware 层没有；App 有 REST/WS 面」；`MODULE_ARCHITECTURE_ATLAS.md` §0.2 App 清单 **缺 `_router/_asr.py`**。

10. **TTS 新增 MiniMax 家族 + 三家 voice cloning client + 音色档案（voice profile）持久化 + REST**：`VoiceProfileRecord`、`/voice-profile` 8 条路由（`/available-engines`、`/`、`/{profile_id}`、`/openai-consent`、`/clone` …）、SQL 迁移 `0005_voice_profiles`。
    证据：`tts/_minimax/_model.py`；`tts/_voice_cloning_client_base.py`；`tts/{_dashscope,_openai,_minimax}/_voice_cloning_client.py`；`app/storage/_model/_voice_profile.py:101`；`app/_router/_voice_profile.py:49`（prefix `/voice-profile`）；`app/storage/_sql/_alembic/versions/0005_voice_profiles.py`。引入：`41c3ada4`（2026-10-30）、`7b5b37d5`（2026-11-13）、`533bf41e`（2026-11-16）。
    影响：`AGENTSCOPE.md` 扩展 §语音（缺口）；`AGENTSCOPE.md` App §9 Storage 模型表 L4193-4200 **不完整**。

11. **管线语音模式（pipeline voice mode）**：`ChatRequest.mode="pipeline_voice"` + `ChatTTSMiddleware`（run 内按 session 快照的 model/TTS 配置驱动）+ receipt 机制 `app/_chat_receipts.py`。
    证据：`app/_router/_schema/_chat.py:23`；`app/middleware/_chat_tts_middleware.py:19`；`app/_service/_chat.py:1587`、`603-606`；`app/_chat_receipts.py`。引入：`8cdcc4f9`（2026-11-26，#4118）。
    影响：`AGENTSCOPE.md` Middleware §3 表 L2247-2253 **缺 2 个类**；`MODULE_ARCHITECTURE_ATLAS.md` §C12（缺口）。

### D. RAG / 向量库 / 知识库

12. **新增向量后端 `ZvecStore`**：`rag/_vdb/` 现 5 个实现（`_elasticsearch/_milvus_lite/_mongodb/_qdrant/_zvec`）。
    证据：`rag/_vdb/_zvec.py:75`；`rag/_vdb/__init__.py:25`；`rag/__init__.py:52`。引入：`298bd80b`（2026-12-02，#4387）。
    影响：`AGENTSCOPE.md` **L4633 VectorStore 列表失效**（少一个）。

13. **MongoDB 索引自愈 + KB 建库失败回滚 + 文档就绪判定前移**：`app/_service/_index_sweeper.py`/`_index_worker.py` 语义收紧；路由侧新增 `_router/_media_types.py`（上传 content-type 路由）。
    证据：`bed264e6`（12-03 #3987）、`328b635c`（12-03 #4519）、`4e0ae4ab`（12-01 #4385）；`app/_router/_media_types.py`。
    影响：`AGENTSCOPE.md` Part·RAG §6 App 托管流程、L4525（缺口/需补就绪判定）。

### E. Workspace / 沙箱

14. **沙箱租约（lease）契约与续租**：`workspace/_lease.py` 提供 `SandboxLeaseLost` + `validate_renew_interval`；E2B/OpenSandbox/Daytona 长 turn 期间按 `renew_interval_seconds` 续租，Daytona 暴露 `auto_stop_interval`。
    证据：`workspace/_lease.py:6,13`；`workspace/_e2b/_e2b_workspace.py:96,168-172,217,230`；`app/workspace_manager/_e2b_workspace_manager.py:44`、`_daytona_workspace_manager.py:66,114,142`。引入：`b9a9a1c3`(12-02)、`0195ed90`(12-01)、`8eb7d561`(12-01)、`7c548f1f`(12-02 整 run 租住 workspace)。
    影响：`AGENTSCOPE.md` Part·Workspace §4/§7（**缺口**，且 §7 若暗示「一次分配长期有效」需修订）。

15. **归档型容器后端的原子写回**：`workspace/_overwrite.py`（`WriteUnconfirmedError` + 先读完 stdin 再落盘的命令构造）。
    证据：`workspace/_overwrite.py:6,13`。引入：`1a53ecde`（2026-11-26，#4284）。
    影响：`AGENTSCOPE.md` Workspace §2.1 Backend 三原语表（缺口：`write_file` 的确认语义）。

16. **Web UI 可从聊天浏览/预览/编辑 workspace 文件**：`/workspace` 路由扩出 `/directories`、`/status`、`/files/download-token`，`_router/_workspace.py` +151/−39。
    证据：`app/_router/_workspace.py:431,490,534`。
    影响：`AGENTSCOPE.md` App §3 模块地图 `workspace_manager/` 行（缺口）。

### F. Model / Provider / Credential / Formatter

17. **新增智谱（Zhipu/GLM）Provider 全套**：`model/_zhipu/`（`glm-4.6`、`glm-5.3`）、`credential/_zhipu.py`（`ZhipuCredential`）、`formatter/_zhipu_formatter.py`（`ZhipuChatFormatter`/`ZhipuMultiAgentFormatter`）。
    证据：`model/_zhipu/_model.py`；`credential/__init__.py:16,33`；`formatter/__init__.py:50-51,78-79`。引入：`c1074849`（2026-12-03，#4466）——**在 `f386f284` 之后**，即文档最后一次改动后 3 天。
    影响：`AGENTSCOPE.md` §5 Model（缺口）。

18. **OpenAI Chat API / Responses API 可选**：credential 层决定走哪条，`model/_openai_response/` 与 `_openai_chat/` 双份模型卡。
    证据：`credential/_base.py`、`credential/_openai.py`、`model/_base.py`、`model/_model_card.py`（同一提交 `7fded253`）。引入：`7fded253`（2026-10-26，#1937）。
    影响：`AGENTSCOPE.md` §5 classDiagram 与 L529「Provider 列表与 YAML 配置：归档」（缺口；归档不可依赖）。

19. **thinking 三态化（unset 不再强行下发）**：跨 DashScope/DeepSeek/Moonshot/Ollama/Gemini adapter 统一「未显式配置就不发 thinking 参数」。
    证据：`867ad839`/`692db60a`/`07fda8fa`/`2599410f`/`57bcda2e`（均 2026-10-29）+ `9ce66c35`（tri-state 跨 adapter 与 UI）。
    影响：`AGENTSCOPE.md` §5（缺口）。

20. **Provider 报错的内容块归一化（opt-in）**：`model/_content_block.py`。
    证据：`model/_content_block.py:50,126`。引入：`051c7a77`（2026-11-11）。
    影响：`AGENTSCOPE.md` §5（缺口）。

21. **模型卡批量更新**（`model/*/_models/*.yaml` 约 30 个新文件：`claude-fable-5-2`/`claude-opus-5-5`/`gpt-6-sol`/`gemini-4-argon`/`kimi-k3.1-pro`/`doubao-seed-evolving`/`grok-4.7` …），并按发布日期排序。
    证据：`git diff --stat 976e2ffc..328b635c -- src/agentscope/model`（123 files, +3205/−336）；`484a6d9a`(11-13)、`a451ec70`(11-16)。
    影响：文档正文未列具体模型名 → **无失效**，仅归档 §5 的旧清单更旧。

### G. Realtime

22. **`realtime/_openai_live/` + `OpenAILiveModel`**（GPT Live 语音接入 + 与文本 Agent 委派）。
    证据：`realtime/_openai_live/{__init__,_model}.py`、`_models/gpt-live-1.yaml`；`realtime/__init__.py:58`（导出 `OpenAILiveModel`）。引入：`692066f3`（2026-11-10，#3272）。
    影响：`AGENTSCOPE.md` 扩展 §7.1 L5395「RealtimeModel（OpenAI/Gemini/DashScope…）」——表述仍不算错但落后；`MODULE_ARCHITECTURE_ATLAS.md` §C14（缺口）。

### H. MCP / Tool / 安全

23. **MCP 客户端新增两个行为开关**：`stream_progress`（工具进度流）与 `trust_annotations`（默认信任 server 自报注解 → 只读自动放行；可关）。
    证据：`mcp/_mcp_client.py:133,142,747-748`。引入：`44b5d520`（2026-10-26 MCP SDK 2.x + progress）、`74d34ba5`（2026-11-18 distrust）。
    影响：`AGENTSCOPE.md` 库内核 §6 表 L556-566（缺口）；与 Permission「只读自动 ALLOW」链条相关。

24. **`create_app` 新增 `tool_offload_timeout_secs`（默认 10.0）与 `allowed_stdio_commands`（stdio MCP 白名单）**：参数 24 → **26**；内置路由 17 → **20**（+`asr_router`/`background_task_router`/`voice_profile_router`）。
    证据：`app/_app.py:135,142`；`app/_app.py:459-479`（路由循环）。引入：`fc3445e3`（11-02）、`f5ee54f9`（11-24）、`cfd3d999`/`9c006f38`/`41c3ada4`。
    影响：`AGENTSCOPE.md` App §2.1 `create_app(...)` 示例 L2542-2547（缺口）；`MODULE_ARCHITECTURE_ATLAS.md` §C1（缺口）。

25. **后台任务 REST 面**：`GET /background-tasks`、`GET /background-tasks/{task_id}`（此前只有内部 `BackgroundTaskManager`）。
    证据：`app/_router/_background_task.py:14,20,59`。引入：`cfd3d999`（2026-11-09，#1865）。
    影响：`AGENTSCOPE.md` Middleware §3.1 图 L2255-2271 与 L2875（缺口）。

26. **渠道审批卡片决策加固**：`app/channel/_approval.py`（配 `_handle_decision`/`_authorize_decision`/`_validate_decision`）。
    证据：`app/channel/_gateway.py:111,151,161`；`app/channel/_approval.py`。引入：`28bfe6eb`（2026-11-19）。
    影响：`AGENTSCOPE.md` §6.8 源码表 L4123-4131（缺口）。

### I. 内部重构 / 迁移

27. **异常分类从 App 迁到库**：`app/_service/_errors.py` → `exception/_classification.py`（`R096`），按类名匹配 httpx/openai/anthropic/aiohttp 的连接/超时故障。
    证据：`git diff --name-status 976e2ffc..328b635c` 的 `R096` 行；`exception/_classification.py:5-24`；`exception/__init__.py:21-29`。引入：`26df0b37`（2026-11-30）。
    影响：`AGENTSCOPE.md` L366「`exception` / `types` / `_utils` 读源码即可」——仍成立，但 App 侧异常落点变了。

28. **SQL 存储迁移到 alembic `0006`**（`0001_initial → 0006_session_list_index`），并新增 session 列表索引化读取（避免大 payload 排序）。
    证据：`app/storage/_sql/_alembic/versions/`（6 个）；`app/storage/_sql/_session_list.py`；`app/storage/_model/_session_list.py:10`（`SessionListItem`）。引入：`515befdb`（11-25）、`41c3ada4`（10-30）。
    影响：`AGENTSCOPE.md` App §9 L4200-4202（缺口）。

29. **MessageBus 键面大幅扩张**：`MessageBusKeys` 新增 chat-input 家族 9 个键、session event checkpoint、SOP 三层锁、cancel/interrupt、bg_tasks、channel_* 等。`dequeue_wakeups` / `enqueue_wakeup` / `subscribe_wakeup_signal` / `bg_task_register` 均已标 `@deprecated`，改用 `queue_drain(MessageBusKeys.wakeup_queue())` + `enqueue_run_trigger()`。
    证据：`app/message_bus/_keys.py`（`:33-53` kinds、`:166-224` locks/inbox、`:272-303` chat inputs、`:453-472` wakeup/cancel、`:523-552` index tasks）；`app/message_bus/_base.py:979,1026-1036`（`@deprecated`）。
    影响：`AGENTSCOPE.md` §5.1 关键键表 L3718-3728（**不完整**）；`MODULE_ARCHITECTURE_ATLAS.md` §C4.2「MessageBusKeys **全表**」L820-835（**已不是全表**）。

---

## 3. 文档失效点清单

**判定口径**：`基线后失效` = 论断在 `976e2ffc` 成立、在 `328b635c` 不成立（真回归）；`基线时已失效` = 论断在文档写下那天就不对（非回归，但必须修）。

| # | 旧文档位置 · 章节 | 旧说法 | 现行事实 | 源码证据 | 判定 |
|---|-------------------|--------|----------|----------|------|
| F1 | `AGENTSCOPE.md` L24（「怎么读」） | 「目录说明见 [README.md](./README.md)」 | 该目录**没有** `README.md`（`e14575b8` 已删）；本次已补一份 | `ls /Users/gqli/work/deepagents/docs/agentscope/`；`git log --diff-filter=D -- agentscope/README.md` | 基线时已失效（断链） |
| F2 | `AGENTSCOPE.md` L9/16/29/30/332、`MODULE_ARCHITECTURE_ATLAS.md` L8/L1300、`TOPICS_AND_GAPS.md` L129/L130（共 9 处） | 「速览见 `ARCHITECTURE_DIAGRAMS.md`」 | **文件从未存在过**（`git log --all -- agentscope/ARCHITECTURE_DIAGRAMS.md` 无记录） | 同上 | 基线时已失效（断链，最普遍） |
| F3 | `AGENTSCOPE.md` L8/365/1115/1889/1908/2037/5517、`TOPICS_AND_GAPS.md` L41/42/146 | 「ReMe 另读 `REME_ARCHITECTURE.md`」 | 该文件已在 `929992e4`（2026-10-15，文档第 2 次提交）删除，链接全断 | `git log --diff-filter=D -- agentscope/REME_ARCHITECTURE.md` | 基线时已失效（断链） |
| F4 | `AGENTSCOPE.md` L3255 **§4.2.3** | 「网页 `POST /chat` **不支持**把用户新话排进队列、下一轮自动接着发」 | 服务端 durable per-session FIFO 已内置，`POST /chat/` 对 `Msg`/`list[Msg]` 返回 `status="queued"` + `queue_item_id`，由队列泵按序接着跑 | `app/_router/_chat.py:593-644`；`app/_router/_schema/_chat.py:111`；`app/_manager/_chat_input_queue.py:68`；`app/message_bus/_keys.py:272-303` | **基线后失效**（`2350af90` 2026-10-30，入 `v2.0.12`） |
| F5 | `AGENTSCOPE.md` L3259 表行、L3016、L3027、L3296、L4115、L3310、L2994、L2578 | 「运行中再发一条用户话 → **409**，话**不落库、不进 Bus**」 | 入队（进 Bus 的 `agentscope:chat:inputs:{sid}`），只在 submission 冲突时 409；配额满 **429**，队列锁忙 **503** | `app/_router/_chat.py:628-639`；`app/_bus_ops.py:70-80`；`app/message_bus/_keys.py:272` | **基线后失效** |
| F6 | `AGENTSCOPE.md` L3245 | 「Web `POST /chat` 正忙：连 Hint 路径都没有，直接 409」 | 队列条目被 steering/泵消费后正是以 `HintBlock` 注入 | `middleware/_steering.py:199`（`_to_hints`）、`:239`（`_append_hints`）；`app/_router/_chat.py:293-329` | **基线后失效** |
| F7 | `AGENTSCOPE.md` L3260；`TOPICS_AND_GAPS.md` L38、§5.3 L113-120、L164；§6 优先级 L132 | 「**没有**名为 `steer` 的 API」／「无一等 API」／「总目录未单独列出 steer」 | 一等 API 存在：`POST /chat/queue/{item_id}/steer`（`steer_chat_queue_item`）+ 库 `SteeringMiddleware`/`SteeringQueue`/`SteeringSource`/`SteeringReceipt`，且已装进默认 ChatService middleware 链首位 | `app/_router/_chat.py:62,293-298,308,320-329`；`middleware/__init__.py:15-21`；`middleware/_steering.py:25`；`app/middleware/_steering_middleware.py:152`；`app/_service/_chat.py:1490` | **基线后失效**（`9a2d631f` 2026-11-02，入 `v2.0.12`） |
| F8 | `AGENTSCOPE.md` L3453、L3467、L3482 **§4.3.1** | 「新用户消息 / `None` 续跑：**直接 spawn** → 409 = 双提交护栏」 | 只有 `None` 续跑仍直接 spawn + 409；新用户消息改走 `enqueue_chat_input`（`_router/_chat.py` 模块 docstring 已改写为「New user message(s) … appended to a per-session FIFO」） | `app/_router/_chat.py:10-20`、`:593` vs `:649-672` | **基线后失效**（半条：`None` 那半仍成立） |
| F9 | `AGENTSCOPE.md` L2855、L2912、L3460-3470 | 「`ChatRunRegistry`：同 Pod 连点 → **409**」 | Registry 仍对直接 spawn 抛 409，但连点用户消息不再经 Registry | `app/_manager/_chat_run_registry.py:80`；`app/_router/_chat.py:650` | **基线后失效**（表述范围） |
| F10 | `AGENTSCOPE.md` L3494 | 「**幂等键**（当前 `POST /chat` 无内置）」 | `ChatRequest` 已有 `client_request_id` / `submission_id`，但语义是**通知关联**与**迟到语音提交围栏**，不是去重幂等键；`_bus_ops` 明写「Correlates the start notification」，且队列 id 与 message id 有意分离 | `app/_router/_schema/_chat.py:24-25`；`app/_bus_ops.py:444-446`、`:465-470` | **部分失效**（结论仍近似成立，字段名需更新） |
| F11 | `AGENTSCOPE.md` L3730；`MODULE_ARCHITECTURE_ATLAS.md` L837 | 「Wakeup 种类：`wake` · `resume` · `message`」 | 4 种：新增 `queued_message`（`WAKEUP_KIND_QUEUED_MESSAGE`） | `app/message_bus/_keys.py:53`；`app/_bus_ops.py:259-296`；`app/_manager/_wakeup_dispatcher.py:347,363-374` | **基线后失效** |
| F12 | `MODULE_ARCHITECTURE_ATLAS.md` L820「**C4.2 MessageBusKeys 全表**」 | 13 行键表即「全表」 | 缺 chat-input 家族 9 键（queue + dispatch/mutation/quota/recovery lock + pending/inflight/active_reply registry）及其 TTL/配额常量 | `app/message_bus/_keys.py:272-303,355-447` | **基线后失效**（不再是全表） |
| F13 | `AGENTSCOPE.md` L3744、L3758-3768、L3788、L3801 | 「`chat_service.run` 第一步抢 session 锁，抢锁失败 → **直接 return，本轮唤醒直接丢弃**」「信号永久消失」 | Dispatcher 在锁被占用时 **`_schedule_retry` 退避重投**（仅 `queued_message` 因走 durable 泵而跳过重投）；唤醒不会永久丢。基线 `976e2ffc` 同函数已是 retry 语义 | `app/_manager/_wakeup_dispatcher.py:413-431`（注释「it must be retried until the run lock is free」）；基线同文件 `:275-293`；引入 `393e029d`（2026-08-12，tag `v2.0.7`） | **基线时已失效**（2026-11-30 追加段写的是 v2.0.7 之前的旧语义） |
| F14 | `AGENTSCOPE.md` L3744、L3758、L3788、L3801 | API 名 `bus.pop_wakeup()` | **该名字在 git 全历史中从未出现**（`git log --all -S"pop_wakeup" -- src/agentscope` = 0）。现行是 `queue_drain(MessageBusKeys.wakeup_queue(), max_count=64)`；`dequeue_wakeups` 已 `@deprecated` | `app/_manager/_wakeup_dispatcher.py:281`；`app/message_bus/_base.py:1026-1036` | **基线时已失效**（名字错） |
| F15 | `AGENTSCOPE.md` L3751、L3788 | 「还在 Redis 的 **`inbox:{sid}` list** 里」／「wakeup queue（**全局 list**）」 | 键名是 `agentscope:inbox:{sid}`、`agentscope:wakeups`；底层是 **Redis Stream**（`XADD` + `XRANGE`/`XDEL` 的 Lua 原子 drain），不是 list | `app/message_bus/_keys.py:220-222,453`；`app/message_bus/_redis_message_bus.py:37,128-135,360-383`（`_QUEUE_DRAIN_LUA`） | **基线时已失效**（键名与数据结构；「Lua 原子出队、消费即删」这半句是对的） |
| F16 | `AGENTSCOPE.md` L226、L253、L469、**L480 小节标题 `_check_next_action`**、L502、L1200；`TOPICS_AND_GAPS.md` L29；`MODULE_ARCHITECTURE_ATLAS.md` L257 | 方法名 **`_check_next_action`** | 现名 **`_next_action(final_msg)`**，返回 `Reasoning \| Acting \| Exit` 数据类（`match` 解构 `Exit(exit_msg=…, exit_events=…)`）；重命名发生在 `77318e01`（2026-07-22），基线 `976e2ffc` 已是新名 | `agent/_agent.py:3670-3673`、`:1179-1199` | **基线时已失效** |
| F17 | `TOPICS_AND_GAPS.md` L45「并发 tool」 | 实现位置写作 `agent/_agent.py` **`_execute_tool_calls`** | 无此名；现行为 `_execute_concurrent_tool_calls` / `_execute_tool_call` + 串行/并发分批逻辑 | `agent/_agent.py:2228`、`:2470`、`:1257-1259`、`:2146-2157`；基线 `976e2ffc` 同样无该复数名 | **基线时已失效** |
| F18 | `TOPICS_AND_GAPS.md` L54 | A2A 实现位置 `a2a/`（若在包内） | 无顶层 `a2a/` 包；在 `agent/_a2a_agent.py`（`A2AAgent:189`）与 `state/_a2a_state.py` | `ls src/agentscope/`；`agent/__init__.py:10` | 基线时已失效（含糊表述） |
| F19 | `AGENTSCOPE.md` **L4633** RAG §4.1 组件导出表 | VectorStore = `QdrantStore, MilvusLiteStore, ElasticsearchStore, MongoDBStore` | 5 个：新增 **`ZvecStore`** | `rag/_vdb/__init__.py:25`；`rag/_vdb/_zvec.py:75`；`rag/__init__.py:52` | **基线后失效**（`298bd80b` 2026-12-02） |
| F20 | `AGENTSCOPE.md` L5390 扩展 §7 | 「ASR（`asr/`）= 语音→文字模型包，**没有**默认 Middleware；要么自己调，要么走 Realtime 内置听写」 | 库 `middleware/__init__.py` 确实无 ASR middleware（成立），但 App 已提供 ASR REST + WebSocket + `_service/_asr_model.py`，且 pipeline voice mode 把 ASR/TTS 做成服务端管线 | `app/_router/_asr.py:58,91,189,243`；`app/_service/_asr_model.py`；`app/_router/_schema/_chat.py:23` | **基线后失效**（范围须限定） |
| F21 | `AGENTSCOPE.md` **L2243-2253** Middleware §3 App 级表（5 行）+ L2281-2284 装配顺序 + L2314-2324 源码索引 | App middleware = Inbox / StateChange / ToolOffload / TeamMemberLoop / AGUI；装配顺序 Inbox 最先 | `app/middleware/` 现 7 个中间件类：新增 **`SteeringMiddleware`**（装配在**首位**）、**`ChatTTSMiddleware`**；`SOPStepSubmitMiddleware` 基线也已漏。`AGUIProtocolMiddleware` 在 `app/middleware/_protocol/_agui.py:44`，基类是 `ProtocolMiddlewareBase(BaseHTTPMiddleware, ABC)`（不是 `MiddlewareBase`） | `app/middleware/_steering_middleware.py:152`；`_chat_tts_middleware.py:19`；`_sop_step_middleware.py:15`；`_protocol/_base.py:17`；`app/_service/_chat.py:1489-1518` | **基线后失效**（缺 2 新类 + 顺序变了） |
| F22 | `MODULE_ARCHITECTURE_ATLAS.md` §0.2（L44-62）与 `AGENTSCOPE.md` L2866-2880 App 模块地图 | App 目录清单（无 chat-input/queue、无 asr/voice-profile/background-task 路由、无 `_approval`） | 需补：`app/{_chat_input_store,_chat_receipts,_client_external_tool}.py`、`_manager/_chat_input_queue.py`、`_router/{_asr,_background_task,_voice_profile,_media_types}.py`、`channel/_approval.py`、`storage/{_model/_session_list,_model/_voice_profile,_sql/_session_list}.py`、`_service/_asr_model.py` | 见 §1.3 新增模块表 | **基线后失效**（清单落后） |
| F23 | `AGENTSCOPE.md` L4193-4200 App §9 Storage 模型表 | 4 个记录类；实现 `RedisStorage`/`AsyncSQLAlchemyStorage` | 记录面已扩（`VoiceProfileRecord`、`SessionListItem`…），SQL 迁移到 alembic `0006` | `app/storage/__init__.py:93-129`；`app/storage/_model/_voice_profile.py:101`；`app/storage/_model/_session_list.py:10`；`app/storage/_sql/_alembic/versions/`（6 个） | **基线后失效**（不完整） |
| F24 | `AGENTSCOPE.md` L291、L3515、L3762（类图/时序里的 `ChatService.run`） | `+run(user_id, session_id, msg)` / `await chat_service.run(session_id)` | `run(user_id, session_id, agent_id, input_msg, client_external_tools, client_builtin_tools, sop_dispatch, queue_item_id, input_persisted, pipeline_tts_config, pipeline_chat_config, submission_id)` | `app/_service/_chat.py:401-419` | **基线后失效**（参数集；基线 `976e2ffc` 已含 `agent_id`，L3762 连基本签名都不对） |
| F25 | `AGENTSCOPE.md` L1922 §14.1 最小可用示例 | `agentscope.init(project="demo")` + `OpenAIChatModel(model_name=…, api_key=…)` | 与同文档 L576「无 `agentscope.init()`」自相矛盾：包里**没有** `init`；模型构造吃 `credential=OpenAICredential(...)` + `model=` | `agentscope/__init__.py:17-21`；`model/_openai_chat/_model.py:127`；`model/_base.py:66-76` | 基线时已失效（文档内部矛盾；基线亦无 `init`） |
| F26 | `AGENTSCOPE.md` L1122-1128 §14 ContextConfig 代码块 | `tool_result_limit: int = 3000`；未列 `context_buffer_ratio`/`compression_fallback_to_truncation`/`compression_tool_enabled`/`max_image_num` | 默认值是 **50000**；`ContextConfig` 字段集基线→现行**未变**（10 个），缺项属文档一直偏简 | `agent/_config.py:57-190`；基线/现行该类字段名集合相同 | 基线时已失效（默认值写错）；**非回归** |
| F27 | `TOPICS_AND_GAPS.md` L49 | 「WebRTC ❌ 主文档几乎无」 | 主文档已有：扩展 §7 表 L5388 + 源码索引 L5457；ATLAS 已有 **§C14 Realtime（App WebRTC）**（锚点 `#c14-realtime`，L1240，且 `e14575b8` 时已存在） | `MODULE_ARCHITECTURE_ATLAS.md:62,1240-1258`；`AGENTSCOPE.md:5388,5457` | **基线时已失效**（缺口清单自身过期） |
| F28 | `TOPICS_AND_GAPS.md` L51、L53 | Budget / Classifier 主文档「❌」 | `AGENTSCOPE.md` 已有 `ReplyBudgetControlMiddleware`（Middleware §2 表 L2213 + §2.3 L2235）与 **Classifier 整节 §6 L5357-5369**（`e14575b8` 时已有） | 见行号 | **基线时已失效**（缺口清单自身过期） |
| F29 | `TOPICS_AND_GAPS.md` L50、L135、L164 | ModelRouter 主文档「❌」 | **仍成立**：`AGENTSCOPE.md` 中 `ModelRouter`/`ChatModelCandidate` 0 次命中；类确实存在且已导出 | `middleware/_model_router.py`；`middleware/__init__.py:13-14` | 仍然成立（真缺口，非回归） |
| F30 | `MODULE_ARCHITECTURE_ATLAS.md` L39 | 库层清单 `tts` / `asr` 一行带过 | `asr/` 已含 DashScope 批 + 实时，`tts/` 已含 MiniMax + 三家 voice cloning client | `asr/__init__.py`；`tts/__init__.py:16-28` | **基线后失效**（清单粒度落后） |

统计：**30 条核查点 = 14 条基线后新失效（真回归）+ 13 条基线时已失效（文档自身错误/断链/过期缺口清单）+ 3 条部分失效或须限定范围**（F8 半条、F10、F20）。

---

## 4. 文档仍然成立的部分

逐条在 `328b635c` 复核过，**没有变化，不必重写**：

- **分层与三条数据平面**（`AGENTSCOPE.md` L50-64）：库/App/应用三层职责、推理-持久-观测三平面仍一致（Storage 快照真源 + Bus 可丢观测）。
- **库内核定位**（L377-393）：单 `Agent` ReAct、`ChatModelBase` 直吃 `list[Msg]`、`Toolkit + ToolGroup + MCPClient + Skill`、`PermissionEngine`、`AgentEvent` 流、库无 Server → `create_app`。全部成立。
- **v0.x 已移除清单**（L451、`TOPICS_AND_GAPS.md` L57）：`memory.MemoryBase`、`session.JSONSession`、`pipeline.MsgHub`（含 `FanoutPipeline`）在 `328b635c` 全仓 0 命中 → 论断仍对。
- **`agent` 主循环其余方法名**：`_reply_impl:1060`、`_reasoning_impl:1727`、`_acting_impl:2843`、`_execute_tool_call:2470`、`_prepare_model_input:3368`、`_save_to_context:3601`、`compress_context:381`、`_compress_context_impl:489`、`_split_context_for_compression:2948`、`_split_tool_result_for_compression:3129`、`_handle_incoming_messages:2075`、`observe:376`、`reply_stream:283`、`structured_schema=` → 与 L222-230、§4、§19.1 一致（只有 `_check_next_action` 一处例外，见 F16）。
- **`AgentState` 字段集合**（`state/_state.py:229-311`）：`session_id/summary/context/reply_context/permission_context/tool_context/tasks_context/middle_context` 基线与现行**完全相同**；文档 §19.1 类图只列其中 4 个（一直偏简，非回归）。
- **`ContextConfig` 字段集合**（`agent/_config.py:51-190`）：基线→现行字段名无变化；`trigger_ratio=0.8 (gt 0, le 0.9)`、`reserve_ratio=0.1`、`summary_template` 五段式、`summary_schema` 由 `SummarySchema` 生成 → Memory §9/§10 的压缩算法与送模投影整体仍成立（除 F26 默认值笔误）。
- **Middleware 七钩子**（`middleware/_base.py:68,101,124,170,213,241,264` + `is_implemented:55`）：`on_reply/on_reasoning/on_acting/on_check_permission/on_model_call/on_compress_context/on_system_prompt`，与基线一致；`list_tools`/`get_middleware_key` 仍在。
- **库级 Middleware 清单**（`middleware/__init__.py`）：`AgenticMemoryMiddleware/Mem0Middleware/ReMeMiddleware/RAGMiddleware/ReplyBudgetControlMiddleware/TTSMiddleware/TracingMiddleware` 全在；`RAGMiddleware` 的 `static`/`agentic` 两模式与 `search_knowledge` 工具（`middleware/_rag.py:712,139`）未变。
- **`Offloader` 协议三方法**（`workspace/_offload_protocol.py:11,25,43`）与 Workspace 目录布局 `.mcp/data/skills(.seed)/sessions`（`workspace/_base.py:39-42`）—— 与 §3/§5 逐字一致。
- **Workspace/Backend 谱系 8 类**（`workspace/__init__.py:9-15`）：`Local/Docker/E2B/Daytona/K8s/OpenSandbox/AppleContainer/Bubblewrap` + 同名 Backend；`BackendBase` 三原语 `exec_shell:458 / read_file:495 / write_file:508`（`tool/_builtin/_backend.py:204`）→ §2.1、§4 成立（缺 lease/overwrite，见 §2-E）。
- **Message / Event 模型**：`Msg/UserMsg/AssistantMsg/SystemMsg` + `TextBlock/ThinkingBlock/HintBlock/ToolCallBlock/ToolResultBlock/DataBlock`（`message/__init__.py:22-38`）；`event/_event.py` 的 `ReplyStart/ReplyEnd/ModelCall*/Text*/Data*/Thinking*/HintBlockEvent/ToolCall*/ToolResult*/ExceedMaxIters/RequireUserConfirm/RequireExternalExecution/UserConfirmResult/UserInterrupt/ExternalExecutionResult/Custom` 全部在位 → Memory §6、内核 §11 成立。
- **权限模型**：`PermissionMode` = `DEFAULT/ACCEPT_EDITS/EXPLORE/BYPASS/DONT_ASK`（`permission/_types.py:81-85`），`PermissionBehavior` = `ALLOW/DENY/ASK/PASSTHROUGH`（`:99-102`）；`mcp__{client}__{tool}` 命名（`tool/_adapters.py:300`）；`ToolGroup`/`activated_groups`（`tool/_toolkit.py:251,433`）→ 内核 §6 表成立。
- **无 `agentscope.init()`**（L576 与 v0→v2 对照表 L605-609）：`agentscope/__init__.py` 只导出 `logger/setup_logger/set_id_factory/set_timestamp_factory/__version__` → 该节成立（问题只在 L1922 的示例与它打架）。
- **App 主流程骨架**：`create_app → lifespan → WakeupDispatcher/CancelDispatcher/BackgroundTaskManager/SchedulerManager/ChannelLifecycleDispatcher/IndexTaskConsumer/IndexSweeper`（`app/_lifespan.py:10-21,80-95,122-154,262-272,290-298`）；`ChatService.run → _run_impl`（`app/_service/_chat.py:401,1245`）；`session_lock` + `session_events` replay+pubsub + `GET /sessions/{id}/stream` + 30s 心跳（`app/_router/_session.py:160,1162-1166,1400`，`_HEARTBEAT_INTERVAL_SECS=30` :874）；`POST /chat` 不再返回事件流（`app/_router/_chat.py:4-8`）→ §4.1/§5.2 成立。
- **inbox consumer 机制**（§5「v2.0.7 之后的增强」整段）：`_INBOX_CONSUMER` 注册/释放与「生产者发现已有 consumer 就不发 wakeup」确实如此（`app/_bus_ops.py:1767-1801`，`deliver_to_inbox` 仅在 `consumer is None` 时 `enqueue_run_trigger`），由 `register_inbox_consumer` 在 run 早期注册（`app/_service/_chat.py:1400,1842`），收尾靠 `has_pending_inbox_or_release` 再循环一轮（`app/_service/_chat.py:2184-2196`）；引入提交 `393e029d`（2026-08-12）确实在 tag `v2.0.7` → **该节版本叙述准确**，只有同段的 `pop_wakeup`/list/「直接丢弃」三处错（F13-F15）。
- **Team / SOP / GoalPipeline 结构**：`pipeline/_goal_pipeline.py:55 GoalPipeline`、`pipeline/_team_pipeline.py:52-57`（外部工具 `TeamAssign`）、`sop/_engine.py:24 SOPEngine`；App 侧 `app/_tool/` = `TeamCreate/TeamDelete/AgentCreate/AgentInvite/TeamSay/SubmitHandover/SubmitVerdict`（`app/_tool/__init__.py:42-48`、`_sop_submit.py:143`）与扩展 §2/§3、App §7 一致（`_tool/` 目录基线→现行**无增删文件**）。
- **Storage 双实现与「Storage ≠ MessageBus」法则**：`StorageBase/RedisStorage/AsyncSQLAlchemyStorage`（`app/storage/__init__.py:93-95`，SQL 侧懒加载 :75-83）；`SessionRecord.state: AgentState`（`app/storage/_model/_session.py:500`）→ §9/§11 法则成立。
- **`SessionService.cancel_session_run` + `CancelDispatcher`**（`app/_service/_session.py:273`、`app/_manager/_cancel_dispatcher.py:39`）→ `TOPICS_AND_GAPS.md` L39 interrupt 行的实现位置仍对。
- **`tool/_task/` 待办工具 + `state.tasks_context`**：`TaskCreate/TaskGet/TaskList/TaskUpdate`（`tool/_task/*.py`）+ `AgentState.tasks_context:305` + `InjectionConfig.inject_runtime_state`（`agent/_config.py:228`）→ L37「无 Plan 专章」仍是真缺口（未补，实现未变）。
- **`Classifier` 模块 API**（`classifier/__init__.py:25-35`：`ClassifierModelBase/BinaryQuestion/ChoiceQuestion/JevClassifierModel` …）与 `AGENTSCOPE.md` §6 L5357-5369 一致。
- **测试锚点**：`tests/storage_redis_test.py`、`tests/storage_sql_test.py`、`tests/service_cancel_dispatcher_test.py`、`tests/service_chat_channel_delivery_test.py` 均存在；`tests/` 下 `service_*` 共 31 个 → L147 仍可用（另有新 `tests/chat_input_queue_test.py` 未被文档引用）。

---

## 5. 建议

### 5.1 必须重写（说反了，会误导实现）

| 位置 | 动作 |
|------|------|
| `AGENTSCOPE.md` **§4.2.3（L3253-3265）** | 整节重写为「App 内置 per-session 聊天 FIFO」：`POST /chat` 普通消息 → `enqueue_chat_input` → `status="queued"`；队列 CRUD/排序/steer 端点；`queued_message` kind；409/429/503 三种失败语义；库级 `SteeringMiddleware` 把队列条目合成 `HintBlock` 注入当前 reply（这才是真 steer）。删掉「需要自建」整段。 |
| `AGENTSCOPE.md` **§4.3 / §4.3.1（L3444-3494）** | 保留「session_lock vs 本机 Registry」框架，把触发面改成：用户消息 → 队列；`None` 续跑 → 直接 spawn（409）；HITL resume → wakeup 队列。补 `SessionBusyError → 409` handler 与新状态码。 |
| `AGENTSCOPE.md` **App §5.1 键表（L3718-3730）** | 补 chat-input 家族键与 `queued_message`；把「`inbox:{sid}` list」「全局 list」改成 `agentscope:inbox:{sid}` / `agentscope:wakeups` = **Redis Stream**（`XADD` + `XRANGE`/`XDEL` Lua drain）。 |
| `AGENTSCOPE.md` **L3744-3801 追加段**（2026-11-30 新加的 57 行） | 本次最错的一段：`pop_wakeup` → `queue_drain(wakeup_queue())`；「抢锁失败 → 直接丢弃 / 信号永久消失」→「`_schedule_retry` 退避重投，仅 `queued_message` 跳过」；`inbox:{sid}` list → Stream。其余（consumer 标记、v2.0.7、收尾 drain、inbox 不丢）**保留**——已核实正确。 |
| `AGENTSCOPE.md` **Middleware §3 表 + 装配顺序 + 源码索引（L2243-2324）** | 补 `SteeringMiddleware`（首位）、`ChatTTSMiddleware`、`SOPStepSubmitMiddleware`；装配顺序按 `app/_service/_chat.py:1489-1518` 重画；源码索引补 `middleware/_steering*.py`、`app/middleware/_steering_middleware.py`、`_chat_tts_middleware.py`；注明 `AGUIProtocolMiddleware` 基类是 `ProtocolMiddlewareBase`。 |
| `MODULE_ARCHITECTURE_ATLAS.md` **§C4.2「全表」（L820-837）** | 补齐 chat-input 家族 + checkpoint + 4 种 kind，或把标题改成「关键键」并把真源指向 `app/message_bus/_keys.py`；同时给 §C4 增「聊天输入队列」键族与 pump 时序图。 |
| `TOPICS_AND_GAPS.md` **§2 表（L38/45/54）与 §5.3（L111-120）与 L164** | steer 行 ❌→✅ 并指向新章节；`_execute_tool_calls` → `_execute_concurrent_tool_calls`；`a2a/` → `agent/_a2a_agent.py`；§6 优先级 P2「Steer 与 interrupt」标为已完成；L49/L51/L53（WebRTC/Budget/Classifier）过期缺口需撤销。 |
| `AGENTSCOPE.md` **§14.1 示例（L1922）** | 删掉 `agentscope.init(project="demo")`（与 L576 自相矛盾），改用 L582-597 那套 `setup_logger + OpenAICredential`。 |

### 5.2 锚点更新（表述不错但引用失真）

- `_check_next_action` → **`_next_action`**：`AGENTSCOPE.md` L226/253/469/**480（小节标题）**/502/1200、`TOPICS_AND_GAPS.md` L29、`MODULE_ARCHITECTURE_ATLAS.md` L257；顺带把返回值改成 `Reasoning \| Acting \| Exit`。
- `ChatService.run` 签名：L291、L3515、L3762。
- 断链三处最紧急：`README.md`（F1，本目录已补）、`ARCHITECTURE_DIAGRAMS.md`（F2，9 处，文件从未存在 → 删除引用或真写一页速览）、`REME_ARCHITECTURE.md`（F3，10 处指向已删文件 → 移进 `_archive/` 或删引用）。
- `AGENTSCOPE.md` L4633 VectorStore 补 `ZvecStore`；L366 关于 `exception` 的说明补一句「App 异常分类已并入 `exception/_classification.py`」。
- `AGENTSCOPE.md` L2548 注释 `uvicorn agentscope.app:app` 有误：`agentscope.app` 只导出 `create_app`/`SubAgentTemplate`，无模块级 `app`（基线亦如此）→ 改成 `uvicorn your_module:app`。
- `_archive/` 建议在总目录处明确「已归档，不作为阅读入口」（引 `_archive/README.md` 原话）。

### 5.3 建议新增（已成主线却没有文档）

1. **新 Part 或 App 子章「聊天输入队列与 steer」**（P0）：队列数据模型（`agentscope:chat:inputs:{sid}` + pending/inflight/active_reply registry + 配额）、`ChatInputQueue` 的 durable claim/重试/恢复/receipt、steer 协议（reserve → 注入 → rollback，`middleware/_steering.py:254-270`）、与 inbox「格子 B」的分工（最易混）。
2. **App 路由清单 + 三块新面**（P1）：`/asr*`（含 WebSocket `/asr/realtime`）、`/background-tasks`、`/voice-profile`（8 条）；`create_app` 26 参数（含 `tool_offload_timeout_secs`、`allowed_stdio_commands`）；内置路由 20 个。
3. **语音 Part 扩写**（P1）：ASR 双家族（批 / 实时）、TTS MiniMax、voice profile + 三家 cloning client、pipeline voice mode（`mode="pipeline_voice"` + `ChatTTSMiddleware`）。
4. **Workspace 增补「沙箱租约」小节**（P1）：`SandboxLeaseLost`、`renew_interval_seconds`、Daytona `auto_stop_interval`、整 run 租住（`7c548f1f`）、`_overwrite.py` 写确认语义。
5. **Model Part 补 Provider 矩阵**（P2）：zhipu 全套、OpenAI Chat/Responses 二选一、thinking 三态、`model/_content_block.py` 报错归一化；别再以「见归档」代替清单。
6. **RAG Part 补 `ZvecStore` 与索引就绪判定**（P2）：`328b635c` / `bed264e6` 的 ready-before-mark 与 MongoDB 索引自愈语义。
7. **`TOPICS_AND_GAPS.md` §2 表整体重跑**（P1）：L49/L51/L53 已过期，L50（ModelRouter）仍有效——缺口清单本身需注明「核对基线」。

### 5.4 维护建议

- 四份文档都**没有版本锚**（只写 `v2 main`）。建议在每份头部加一行「核对源码：`<sha>` / `<tag>` / 日期」，否则下一次同类对照只能靠猜（本文即靠 release-note 链接与 `976e2ffc` 反推）。
- `TOPICS_AND_GAPS.md` §9 已有「新增一级包或 App 子系统时先更新 §2 与 §6」的契约，但 ATLAS §0 清单无对应规则 → 建议把 ATLAS §0 纳入同一契约（本文 §1.3 的表可直接当更新素材）。
