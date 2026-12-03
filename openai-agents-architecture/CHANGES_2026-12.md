# OpenAI Agents SDK 文档变更对照（基线 v0.17.2 → 2026-11-09 tip）

| 项 | 值 |
|----|-----|
| 名义基线（分析正文自称） | `v0.17.2` = `55e4a850`（2026-05-12，`pyproject.toml version = "0.17.2"`） |
| 基线内部自相矛盾处 | `OPENAI_AGENTS_SDK_ANALYSIS_SUMMARY.md:317` 尾注写「基于SDK版本: v0.17.4」（= `6d5b888f`，2026-05-26）；`OPENAI_AGENTS_SDK_ARCHITECTURE_DEEP_DIVE.md:5` 标「最后更新 2026-04-29」，该日源码仓在 `v0.14.8`（`7029ea8f`）——比声称的基线还早 3 个版本 |
| 文档壳（README + diagrams）基线 | 2026-09-10（README 尾注「整理日期」）；该日源码仓 tip = `83c737fd`（`v0.22.2`） |
| 现行 tip（核查基准） | `1fc77bbc`（2026-11-09 07:06 UTC，`fix: use gpt-6-luna for session compaction by default (#5646)`）= `v0.24.0-72-g1fc77bbc` |
| 远端实际 tip | `origin/main` = `d6896165`（2026-11-10）；`1fc77bbc..origin/main` 只 2 个 commit（translated docs + pytest bump），**不触碰 `src/agents/`**（`git diff --name-only 1fc77bbc origin/main \| grep -c '^src/agents'` → 0），所以以 `1fc77bbc` 为源码基准是安全的 |
| 本地 HEAD | `72a278c3`（message `111111`），父提交就是 `1fc77bbc` |
| 检查日期 | 2026-12-03 |
| 源码仓库 | `/Users/gqli/work/deepagents/openai-agents-python/`（只读核查；未 checkout / 未修改 / 未 commit） |

> **一个重要的前提**：源码仓工作树的 `src/agents/` **完全干净**，且与 `1fc77bbc` 逐字节一致（`git diff 1fc77bbc -- src/agents` 空输出）。也就是说，下文所有「现行事实」的 `file:line` 都可以直接用工作树路径引用，不需要 checkout。421 个脏文件全部落在 `docs/` 里（见 §1.2），不影响源码结论。

---

## 1. 版本与基线说明

### 1.1 基线为什么取 v0.17.2

分析正文里没有 git commit 声明，只有版本号，且三处版本口径不一致：

| 来源 | 版本声明 | 日期声明 |
|---|---|---|
| `OPENAI_AGENTS_SDK_ANALYSIS_SUMMARY.md:3` | 「分析对象: OpenAI Agents Python SDK v0.17.2」 | 2026-05-13 |
| `OPENAI_AGENTS_SDK_ANALYSIS_SUMMARY.md:16,303` | 「确认当前版本为 v0.17.2」 | 同上 |
| `OPENAI_AGENTS_SDK_ANALYSIS_SUMMARY.md:317` | 「基于SDK版本: **v0.17.4**」 | 同上 |
| `OPENAI_AGENTS_SDK_ARCHITECTURE_INDEX.md:3,529,585` | 「版本 v0.17.2」 | 2026-05-13 |
| `OPENAI_AGENTS_SDK_ARCHITECTURE_DEEP_DIVE.md:4-5` | 文档版本 v1.0 | 2026-04-29 |
| `DOCUMENT_REORGANIZATION_RECORD.md:3-4` | 整理版本 v2.0 | 2026-05-17 |

正文对源码的引用（`run_internal/` 已有 22 个模块、`items.py` 的 `RunItem` 联合 13 个成员、`run.py:197 Runner.run`、`openai>=2.26.0`）与 `v0.17.2` 完全吻合，与 `v0.14.8`（DEEP_DIVE 落笔日）不吻合。因此本对照以 **`v0.17.2` = `55e4a850`** 为论断级基线；DEEP_DIVE 的版本标签视为笔误。

**核查范围**：`git log v0.17.2..1fc77bbc -- src/agents/` = **619 个 commit**（全仓 1032 个），跨 **25 个正式版 tag**（`v0.17.3` … `v0.24.0`）+ 2 个 alpha。

### 1.2 垃圾提交 `72a278c3` 与 421 个脏文件的性质判断

**性质判断：这是「本地分析文档被提交进上游仓」+「一次 autostash 未恢复」两件事叠在一起，不是上游代码变更，也不是上游代码被破坏。**

拆开看：

**(a) `72a278c3`（HEAD，message `111111`）= 本地污染提交，父提交正是 tip `1fc77bbc`。**

```
git show --stat 72a278c3
 → 16 files changed, 17574 insertions(+)   （纯新增，零删除）
```

它加进源码仓的东西只有 4 类，**全部不在 `src/agents/`**：

| 加入内容 | 数量 |
|---|---|
| `docs/OPENAI_AGENTS_SDK_*.md` + `docs/{PART2_*,ROLLOUT_*,SELF_EVOLUTION_*,SKILL_AUTO_*,MERGE_INSTRUCTIONS,DOCUMENT_REORGANIZATION_RECORD}.md` | 13 个 md |
| `docs/merge_part2.py` | 1 个合并脚本 |
| `examples/mytest/debug_quick.py`、`tests/test_runitem_session_rollout_doc_examples.py` | 2 个本地示例/测试 |

`git log --all -- '**/DESIGN_THINKING_SERIES.md'` 返回空 —— README 指向的 `DESIGN_THINKING_SERIES.md` **从未进过这个源码仓**（详见 §3 第 1 行）。

该 commit 作者时间 2026-09-06，committer 时间 2026-11-09：reflog 显示它被反复 `pull --rebase --autostash` 顶到每个新 upstream tip 之上（2026-09-06 / 10-12 / 10-13 / 10-15 / 10-19 / 10-20 / 10-27 / 11-09 共 8 次），所以它是长期挂在本地 main 上的一个「文档载体 commit」。

**(b) 421 个脏文件 = 419 个已 staged 的删除（`D `）+ 2 个未合并路径（`UD`），全部在 `docs/` 下，`src/` / `pyproject.toml` 一个都没有。**

```
git status --porcelain | cut -c1-2 | sort | uniq -c
  419 D
    2 UD
git status --porcelain | sed 's/^...//' | sed 's|/.*||' | sort | uniq -c
  421 docs
```

按归属拆：

| 脏文件类别 | 数量 | 含义 |
|---|---|---|
| `72a278c3` 拷进来的 13 个 md + `merge_part2.py` | 14 | **已 staged 删除**：正文已从源码仓 `docs/` 摘出（磁盘上已不存在），但删除没 commit。这一步方向是对的 |
| 上游自带文档（`docs/index.md`、`docs/handoffs.md`、`docs/ja/**`、`docs/zh/**`、`docs/sessions/**`、`docs/assets/**`、`docs/llms.txt` …） | 407 | **被误 staged 删除**：源码仓 tip 的 `docs/` 有 409 个文件，工作树只剩 4 个 |

**(c) `docs/agents.md` 与 `docs/sandbox/clients.md` 处于 `UD`（unmerged，deleted-by-us）。**

`git ls-files -u` 只有 stage 1（base）和 stage 2（ours），**没有 stage 3**；`.git/AUTO_MERGE` 残留；`grep -c '^<<<<<<<' docs/agents.md` → 0（无冲突标记）。也就是说这是 rebase 留下的空壳状态，不是内容冲突。而且工作树里这两个文件的 blob 哈希（`docs/agents.md` → `c4d2adf8`）**与 upstream tip 和 `72a278c3` 里的完全相同**——文件内容就是上游原版，没有任何本地改写。

**(d) 剩下的 2 个工作树里的 `docs/` 文件（`docs/sandbox/custom-providers.md`、`docs/ref/run_internal/agent_tool_configuration.md`）是上游文件**（`1fc77bbc` 里存在），不属于污染。

> **给维护者的结论**：这 421 个脏改动**不影响本文任何源码级论断**（源码干净）。但它是「上游 407 个文档页被 staged 删除」的破损状态，需要有人决定是 `git restore --staged --worktree docs/` 复原，还是有意精简。本次核查**未做任何修改/清理/commit**。

---

## 2. 重大变更清单（v0.17.2 → 1fc77bbc）

格式：**变更内容** | 首个包含 tag（`git describe --tags --contains <commit>`）| 源码证据 | 影响哪份文档。「tip 未发布」= 在 `v0.24.0` 之后、尚未打 tag。

### 2.1 执行核（Runner / run_loop / run_state）

1. **`run_internal/` 拆出 4 个新模块** | v0.19.0–v0.24.0 期间 | `agent_tool_configuration.py`、`blocked_output.py`、`model_provider_lifecycle.py`、`tool_caller.py`（`git diff --name-status --diff-filter=A v0.17.2 1fc77bbc -- src/agents/run_internal`）；`run_internal` 从 22 → 26 文件、12,483 → 20,859 行 | PART1 §2.2/§2.3、DEEP_DIVE 模块依赖图

2. **`run_loop.py` 从 1,920 行涨到 3,103 行**；主循环 `while True` 从 `:671` 移到 **`:1355`** | — | 见 §3 第 12 行 | PART1 §3.3、INDEX「按源码文件查找」

3. **`run_state.py` 从 3,305 → 5,700 行**（+3,073/−678） | — | `wc -l src/agents/run_state.py`；新增 `_run_state_agent_identity.py` | PART2/PART3 的 RunState 恢复章节

4. **RunState 新增 durable pending input（`pending_input` / `add_input` / `clear_pending_input`）** | `7bf73afa` → **v0.20.0** | `src/agents/run_state.py:1056,1060,1107`；`_pending_input` 字段 `:889` | PART2 §恢复、README「状态 RunState」

5. **RunItem 联合新增 `InputItem`（13 → 14 成员）** | `7bf73afa` → **v0.20.0** | `src/agents/items.py:157`（class）、`:686-701`（TypeAlias） | PART3 §13.4「RunItem 类型系统（12 种）」

6. **模型调用超时成为一等公民** | `b4faf709 feat(core): add model call timeouts (#4428)` → **v0.21.1** | `src/agents/model_settings.py:215 timeout: ... \| None = None` | PART1 §4.1 Agent/ModelSettings

7. **新增官方 scripted model 测试工具包 `src/agents/testing/`** | `05d6850d` → **v0.21.0** | `src/agents/testing/model.py:249 class ScriptedModel`；另有 `testing/sandbox.py`；realtime/voice 也各加了 `testing.py` | 全部文档未覆盖

8. **run-wide 工具异常格式化** | `8fd9a7cd` → **v0.24.0** | `run_config.py:86-104`（`kind: Literal["approval_rejected","tool_not_found","tool_exception"]`；baseline 只有 `"approval_rejected"`，见 `v0.17.2:src/agents/run_config.py:72`） | PART1/PART2 工具错误处理

9. **SDK 配置全面接受 dict 或类型对象** | `f78df37e` → **v0.19.0** | 新文件 `src/agents/_config_coercion.py`；`Runner.run(..., run_config: RunConfig \| dict[str, Any] \| None)`（`run.py:289`）；`SessionSettings` 同样收 dict（`memory/session_settings.py:20,74,88`） | PART1 §4.1 示例

10. **新增 `decorators.py` 装饰器别名层**（`function_tool` / `input_guardrail` / `output_guardrail` / `tool_*_guardrail` 再导出） | `509b4147` → **v0.19.0** | `src/agents/decorators.py:6-8` | PART2 Guardrails 章节 import 路径

11. **新增顶层模块 `_function_tool_arguments.py`、`_tool_invocation.py`、`_httpx_compat.py`** | v0.20–v0.24 | 例：`_function_tool_arguments.py:28 class FunctionToolApproval`；`_httpx_compat.py` 配合 httpx2 | DEEP_DIVE 模块清单

### 2.2 Agent 定义与模型默认值

12. **默认模型 `gpt-5.4-mini` → `gpt-5.6-luna`** | `5a249592` → **v0.20.0** | `src/agents/models/default_models.py:103`（`return os.getenv(..., "gpt-5.6-luna")`）；对比 `git show v0.17.2:src/agents/models/default_models.py` 第 99 行的 `"gpt-5.4-mini"`；Agent docstring 也已写明 `agent.py:368` | ANALYSIS_SUMMARY / INDEX / PART1 §4.1（凡出现默认模型处）

13. **GPT-5.6 系列默认值与请求控制** | `13320838` → v0.18.1、`df2ddd41` → v0.18.2 | `default_models.py:16-47` 按 reasoning effort 分档；`openai_chatcompletions.py:688` 出现 `gpt-6-sol`/`gpt-6-luna` | 同上

14. **Agent 默认 model_settings 改为「隐式设置」工厂** | `a88d2919` → tip 前 | `agent.py:371 default_factory=_default_agent_model_settings`（baseline 是 `get_default_model_settings`，见 `v0.17.2:src/agents/agent.py:318`）；`agent.py:621 _uses_implicit_settings` | PART1 §4.1 字段表

15. **`Agent` 继承层次澄清：`AgentBase` → `Agent` → `SandboxAgent`** | （结构一直如此，但 Sandbox 侧扩张） | `agent.py:191 class AgentBase`、`:323 class Agent(AgentBase, ...)`；`sandbox/sandbox_agent.py:31 class SandboxAgent(Agent[TContext])` | PART1 §4.1 把 `Agent` 写成独立 dataclass

16. **会话压缩默认模型 `gpt-4.1` → `gpt-6-luna`（tip 这一改动本身）** | `1fc77bbc`（tip，未发布） | `src/agents/memory/openai_responses_compaction_session.py:119 model: str = "gpt-6-luna"`（baseline 同位置是 `"gpt-4.1"`，见 `v0.17.2:...:92`）；新增 `max_rollback_items` 参数 `:122` | PART2 §7.2 压缩、ROLLOUT_AND_SESSION_EXAMPLES

### 2.3 Handoff 与多 Agent

17. **`handoff()` 新增 `failure_error_function`（可选 handoff 错误恢复）** | `a6ed84f3` → **v0.24.0-alpha.6** | `src/agents/handoffs/__init__.py:284-294`（baseline `v0.17.2:src/agents/handoffs/__init__.py:222` 无该参数） | PART1 §5.2、PART3 §15

18. **嵌套 handoff 记录边界保留 + handoff 历史映射** | `b040da59` → v0.24.0-alpha.6；`handoff_history_mapper` baseline 已有 | `handoffs/__init__.py:127-150`（`Handoff` 的 `tool_name` / `tool_description` / `input_json_schema` / `on_invoke_handoff`）；`run_config.py:385 nest_handoff_history`、`:400 handoff_history_mapper` | PART1 §5.4、PART3 §15.1

19. **hosted multi-agent（beta）扩展** | `0354f482` → **v0.18.2** | 新目录 `src/agents/extensions/experimental/hosted_multi_agent/` | 全部文档未覆盖；README「多 Agent = Handoff」需补一句「还有 hosted MA」

### 2.4 Session 持久化（改动量最大的一块：`memory`+`extensions/memory` 38 commits，+4,294/−1,010 行）

20. **第三方 Session 适配器工具化** | `16fdb209` → **v0.24.0-alpha.6** | `src/agents/memory/session.py:243 _get_session_wrapper`、`:253 _call_session_method`（被 `run_internal/session_persistence.py:48` 引用） | PART2 §7 自定义 Session 写法

21. **自定义 Session 可拿到 run context** | `c48dd4c1` → **v0.20.0** | `session_persistence.py` 的 `_session_get_items:270` / `_session_add_items:297` / `_session_pop_item:322` 包装层 | PART2 §7

22. **加密 Session 成为一条硬约束链**（envelope 强校验、错 key 的 pop 保留、压缩前刷新可见性、可选扫描预算） | `bb7cd2ef` v0.23.0、`0f87da2b` v0.23.0、`92a2c606` v0.23.0、`a2fdb946` v0.23.0 | `extensions/memory/encrypt_session.py`（+299 行） | PART2 §7、INDEX 最佳实践

23. **Redis Session 大改（+723 行）+ Redis Cluster 早期拒绝 + 压缩历史原子替换** | `911f106d` v0.23.0、`8068c373` v0.23.0、`f50525c8` v0.24.0 | `extensions/memory/redis_session.py` | PART2 §7 后端矩阵

24. **SQLAlchemy Session：Unicode 存储选项 + append 顺序修复** | `4fde807f` v0.18.0、`89a3ea4b` tip 未发布 | `extensions/memory/sqlalchemy_session.py`（+428 行） | PART2 §7

25. **OpenAI Conversation Session 写入按 API 上限批处理；compaction 与 pending approval 互相让路；有界 replay** | `26345c1e` v0.24.0、`5eb47a5b` v0.24.0、`4920e5bb` tip 未发布 | `memory/openai_conversations_session.py`（+129 行）、`openai_responses_compaction_session.py`（+655 行） | PART2 §7.2「CompactionSession（上下文压缩，最关键）」

### 2.5 Guardrails

26. **审批前的 tool input guardrails（可选）** | `a4ba63f7` → **v0.17.6** | `run_config.py:153 pre_approval_tool_input_guardrails: bool = False` | PART2 第8章 / `PART2_CHAPTERS_8-12.md`

27. **MCP server-wide guardrails** | `e87236ec` → **v0.22.1** | `src/agents/mcp/`（`server.py` +1,656 行改动） | PART2 第8章 + MCP 章节

28. **output guardrail 阻断消息可定制** | `89fab0fc` → **v0.22.1** | `run_config.py` 新增 `blocked_output` 相关；新模块 `run_internal/blocked_output.py`（"Canonical data-free function-tool payloads rejected by an output guardrail"） | PART2 第8章

29. **审批作用域收归 owning agent（含嵌套审批检查点）** | `de25d82b` v0.23.0、`3599632d`/`c200ae8b` tip 未发布 | `run_state.py:1183,1221,1612`（`_find_current_approval_item` / `_find_nested_approval_state` / `_has_nested_approval_owner`）；`tool_execution.py:1306 function_needs_approval` | PART3 §14 工具审批

### 2.6 Tools / MCP

30. **Programmatic Tool Calling（新工具类型）** | `965335ab` → **v0.19.0** | `tool.py:1658 class ProgrammaticToolCallingTool`，并加入 `Tool` 联合 `tool.py:1666-1680`；`__init__.py:166,547` 导出 | PART1 §6.1 工具层次图

31. **同时支持 MCP Python SDK v1 与 v2** | `8f7e6d76` → **v0.20.0** | 新文件 `src/agents/mcp/_compat.py`（按 `importlib.metadata.version` 动态取模块）、`mcp/_logging.py` | PART1/INDEX MCP 相关

32. **MCP 转换后的工具暴露 annotations；列表分页可配** | `75813f83` v0.24.0、`9a21ab19` v0.23.0 | `mcp/util.py:604 function_tool._mcp_annotations = copy.deepcopy(tool.annotations)` | PART1 §6 / MCP 章节

33. **工具联合从 12 → 13 成员**（新增 `ProgrammaticToolCallingTool`）；`WebSearchTool` 支持图片结果、`ImageGenerationTool` 选项更新 | `67169f64` v0.22.1、`2b5057f6` v0.22.2 | `tool.py:1666-1680`（tip）对比 `v0.17.2:src/agents/tool.py:1230-1243` | PART1 §6.1

34. **工具输出可挂 SDK-only 自定义数据；`LocalShellTool` 作为一等工具类型沿用** | `7fc489eb` → v0.17.6 | `tool.py:112,129,149 *CustomDataContext`；`tool.py:1297 class LocalShellTool` | PART1 §6.1

### 2.7 Realtime / Voice

35. **Realtime 默认模型 `gpt-realtime-2` → `gpt-realtime-2.1`** | `909c5c43` → **v0.18.0** | `realtime/openai_realtime.py:168 DEFAULT_REALTIME_MODEL = "gpt-realtime-2.1"`（baseline `v0.17.2:...:155` = `"gpt-realtime-2"`） | 全部文档（仅 PART2 提过 Realtime）

36. **Realtime 新增工具过滤/校验模块 + 确定性测试传输** | — | `realtime/_tool_filtering.py`、`realtime/_tool_validation.py`、`realtime/testing.py`；`realtime/config.py:21-26` 模型白名单已含 `gpt-realtime-2.1-mini` | PART2 扩展能力

37. **Voice 默认 STT 改为 `gpt-transcribe`；流式转写选项开放；新增 `voice/testing.py`** | `430da63b` → **v0.23.0**、`5f9f4f09` → v0.22.1 | `voice/model.py:148,153`（`gpt-transcribe` / `gpt-live-transcribe`）；`voice/` 12 文件 +1,369/−251 行 | PART2 扩展能力

### 2.8 Sandbox

38. **Runloop sandbox provider 被删除** | `12ce34d8` → **v0.24.0-alpha.6** | `git diff --name-status --diff-filter=D v0.17.2 1fc77bbc -- src/agents/` 唯一命中就是 `extensions/sandbox/runloop/{__init__,mounts,sandbox}.py`；现 `ls src/agents/extensions/sandbox` = `blaxel cloudflare daytona e2b modal vercel`（6 个） | 分析正文里凡列 provider 清单处

39. **Sandbox 硬化成为主线工作（`src/agents/sandbox` 95 commits）**：Docker 删除保护 + 独立删除 worker、UnixLocal 快照/特殊文件/硬链接、挂载安全、有界 outbox 读取 | `ae5803f3` v0.23.0 及大量 `sandbox-hardening` 提交 | 新增 `sandbox/_mount_security.py`、`sandboxes/{_docker_removal_worker,_unix_local_file_ops,_unix_local_files,docker_removal}.py`、`session/{bounded_read,pty_output}.py`、`util/blocking_io.py` | PART2 Sandbox 章、DEEP_DIVE 沙箱章

40. **run-scoped sandbox 工作目录；memory consolidation 轮次可配；Vercel 迁到自有 provider client + 云挂载** | `cb8a2e7e` v0.21.1、`daa1bcbc` v0.23.0、`104b490b` v0.19.0 / `97060131` v0.23.0 | `extensions/sandbox/vercel/{_provider,_network_policy,mounts}.py`（新） | DEEP_DIVE §Rollout/Memory

### 2.9 依赖与运行时边界

41. **`openai` 从 `>=2.26.0,<3` 跳到 `>=3.0.0,<4`（大版本）** | `fc461eeb feat: support OpenAI Python 3 and HTTPX2 (#4380)` → **v0.21.0** | `pyproject.toml:10`（对比 `git show v0.17.2:pyproject.toml` 的 `"openai>=2.26.0,<3"`） | **ANALYSIS_SUMMARY:27-31 依赖块直接失效**

42. **MCP 依赖地板抬到 `>=1.30.0,<3, !=2.0.*, !=2.1.*`（安全公告 GHSA-rwrf-2pqf-9j8j），并新增 httpx2/certifi/pyjwt/urllib3 等安全地板** | — | `pyproject.toml:17,20` 及注释 | ANALYSIS_SUMMARY:27-31

43. **`requires-python` 仍为 `>=3.10`**（未变，可放心引用） | — | `pyproject.toml:6` | —

### 2.10 规模变化（用于校准「源码统计」类章节）

| 指标 | v0.17.2 | tip `1fc77bbc` |
|---|---|---|
| `src/agents/**/*.py` 文件数 | 279 | **317** |
| `src/agents/**/*.py` 行数 | 91,569 | **134,565** |
| `src/agents/run_internal/` 行数 | 12,483 | 20,859 |
| `run.py` | 1,868 | 2,922 |
| `run_state.py` | 3,305 | 5,700 |
| `tool.py` | 1,980 | 3,032 |
| `agent.py` | 977 | 1,195 |
| `items.py` | 864 | 1,034 |
| `run_internal/run_loop.py` | 1,920 | 3,103 |
| `run_internal/turn_resolution.py` | 1,964 | 4,101 |
| `run_internal/tool_execution.py` | 2,375 | 2,875 |
| `run_internal/session_persistence.py` | 30,973 B | 84 KB |

---

## 3. 文档失效点清单

「文档」列中：`README` = `docs/openai-agents-architecture/README.md`；`SUMMARY` / `INDEX` / `PART1` / `PART2` / `PART3` / `DEEP_DIVE` / `DIAGRAMS` 指源码仓 `docs/` 里那套分析正文（工作树已 staged 删除、磁盘上不存在；读取路径见 §5）。`docs/openai-agent/` 是同一套正文在文档仓里的可读写副本（已核对：`PART1.md` / `INDEX.md` / `SUMMARY.md` 与 `72a278c3` 里的版本逐字节相同）。

| # | 文档 | 位置 | 旧说法 | 现行事实 | 源码证据 |
|---|---|---|---|---|---|
| 1 | README | `:10-18`「上游文档（源码仓）」表 5 行 | 正文在 `../../openai-agents-python/docs/{DESIGN_THINKING_SERIES,OPENAI_AGENTS_SDK_ARCHITECTURE_INDEX,PART1,PART2,ROLLOUT_AND_SESSION_EXAMPLES}.md` | **5 条链接全部不可解析**。源码仓工作树 `docs/` 只剩 4 个文件；tip `1fc77bbc:docs` 里也**从来没有**这些文件（`git log --all -- '**/DESIGN_THINKING_SERIES.md'` 空）。正文实际在文档仓 `docs/openai-agent/` | 工作树 `openai-agents-python/docs/` → `agents.md, ref/, sandbox/`；`docs/openai-agent/` 15 个文件 |
| 2 | README | `:4`「体例参照」 | `../../agent-framework/docs/README.md` | **不存在**，`docs/agent-framework/` 整个目录都没有 | `ls docs/agent-framework` → No such file |
| 3 | README | `:24-29`「30 秒心智模型」 | `Runner.run（外层：多轮…）└── run_loop 单轮（内层…）` | 概念成立，但**外层多轮循环不在 `run.py`**：`Runner.run` 只是转发到 `start_streaming`，外层 `while True` 在 `run_internal/run_loop.py`；`run.py` 里那个 `while True:1032` 是 output-guardrail/恢复包装，不是 turn 循环 | `run.py:2889 await start_streaming(`；`run_internal/run_loop.py:1355 while True:`（baseline `:671`） |
| 4 | README | `:52` | 「要改 run_loop → `src/agents/run_internal/run_loop.py`」 | 文件对，但当前该文件 3,103 行，`start_streaming` 在 `:989-2420`，与 PART1 写的「第400-1399行」差 600 行 | `run_internal/run_loop.py:989`、下一个 def 在 `:2421` |
| 5 | README | `:37-43` 图解 + `:43` 规格源 | 5 个 HTML 图与 `diagrams/*.json` | **5 个 HTML 图解全部可解析**（这部分是好的）；但 `agent-loop.sequence.json` 里的 `needs_another_turn` 标签在源码里**没有对应符号** | `grep -rn needs_another_turn src/agents` → 空 |
| 6 | SUMMARY | `:3` `:16` `:303`；INDEX `:3` `:529` `:585` | 「v0.17.2 … 这是非常新的版本（2026-05）」 | 已过时约 6 个月、25 个 release：现 `version = "0.24.0"`，tip 又在 v0.24.0 之后 72 个 commit | `pyproject.toml`（工作树）；`git describe --tags 1fc77bbc` → `v0.24.0-72-g1fc77bbc` |
| 7 | SUMMARY | `:317` 尾注 | 「基于SDK版本: v0.17.4」 | 与同文件 `:3` 的 v0.17.2 自相矛盾；两版都不等于现行 | 同上 |
| 8 | SUMMARY | `:24-31` 依赖块 | `openai>=2.26.0`、`pydantic>=2.12.2`、`griffelib>=2` | `openai` 已跨大版本 → **`openai>=3.0.0,<4`**；`mcp` 抬到 `>=1.30.0,<3, !=2.0.*, !=2.1.*`；新增 `httpx2>=2.12.0` 与 5 条安全地板；`types-requests` 已移出运行时依赖 | `pyproject.toml:10,17,20` vs `v0.17.2:pyproject.toml` |
| 9 | SUMMARY | `:83-86` 三层抽象图 | Layer 1 `Runner` 提供 `run() / run_sync() / start_streaming()` | `Runner` **没有 `start_streaming` 方法**（它是 `run_internal/run_loop.py` 的私有函数）；公开入口只有 `run` / `run_sync` / `run_streamed` | `run.py:281,386,489`；`grep -n 'def start_streaming' src/agents/run.py` → 空 |
| 10 | SUMMARY | `:106-115` RunItem 清单 | 列 5 个 RunItem 子类 | 现 `RunItem` 联合有 **14** 个成员（含 `InputItem`、`ToolSearch*`、`MCP*`、`Compaction`、`ToolApproval`） | `items.py:686-701` |
| 11 | SUMMARY | `:136-145` 运行时流程图 | `start_streaming()` → `run_single_turn()` 内联 5 个 Phase | 名字仍在但位置/规模大变；`run_single_turn` 在 `:2811`，另有 `run_single_turn_streamed:2421`；Phase 划分未见于源码（是文档归纳） | `run_internal/run_loop.py:989,2421,2811` |
| 12 | SUMMARY | `:176-184` 源码统计表 | 「总计 123+ 文件 / ~40,000 行」「沙箱环境 18 文件 ~4,000 行，核心 `local_shell.py`, `daytona.py`」 | 三处错：(a) 规模现 317 文件 / 134,565 行（v0.17.2 当时已是 279 / 91,569，「123+」在基线就不对）；(b) **`local_shell.py` 从来不是文件**（`find src/agents -name 'local_shell*'` 空），`local_shell` 是工具类型/符号；(c) `daytona.py` 实际是 `extensions/sandbox/daytona/sandbox.py` | `find` 空；`ls src/agents/extensions/sandbox/daytona` → `__init__.py mounts.py sandbox.py` |
| 13 | SUMMARY | `:119-124` NextStep 图 | `NextStep` 四类 | **仍成立**（列入此表仅为口径核对：类名一致，位置在 `run_steps.py:164-190`） | `run_internal/run_steps.py:164,169,174,179` |
| 14 | SUMMARY | `:166-171` 工具系统 | `FunctionTool / CustomTool / ComputerTool / ShellTool / HostedMCPTool` | 5 个类名都还在（行号已移），但 `Tool` 本身**不是基类而是 Union**，共 13 成员 | `tool.py:455,908,1158,1493,1586`；union `tool.py:1666-1680` |
| 15 | PART1 | `:107-145` §2.2 核心目录结构 | `run.py ~500行`、`agent.py ~300`、`items.py ~400`、`tool.py ~2000`、`run_loop.py ~1921`、`turn_resolution ~1965`、`tool_execution ~2376`、`handoffs/__init__.py ~200`、`models/openai_chat_completions.py`、`sandbox/{local_shell,daytona}.py` | 行数全部过期（见 §2.10）；**`openai_chat_completions.py` 文件名错**（无下划线，应为 `openai_chatcompletions.py`，基线起就错）；**`sandbox/local_shell.py`、`sandbox/daytona.py` 不存在** → 实际 `sandbox/sandboxes/{docker,unix_local}.py` + provider 在 `extensions/sandbox/`；`run_internal/` 少列 12 个模块（含 4 个新增） | `ls src/agents/models`、`ls src/agents/sandbox/sandboxes`、`run_internal` 现有 26 个 `.py` |
| 16 | PART1 | `:147-158` §2.3 职责矩阵 | 同一批行数 + `stream_events.py` 63 行 | 行号过期；`stream_events.py` 实际 62 行（基线也是 62，「63」是 off-by-one） | `wc -l src/agents/stream_events.py` → 62 |
| 17 | PART1 | `:246` §3.3 | 「`start_streaming()` 函数（第400-1399行）」 | tip 是 **`:989-2420`**（基线 `:440-1241`）；「第400行」在基线就不准 | `run_internal/run_loop.py:989`，下一个 `async def` 在 `:2421` |
| 18 | PART1 | `:289-299` `start_streaming` 签名 | 参数里带 `session: Session \| None = None`、**`rollout_id: str \| None = None`** | **`rollout_id` 参数不存在**（基线与 tip 都没有）。rollout id 是 `run.py` 里算好后注入 `SandboxRuntime` 的，不在 `start_streaming` 签名上；tip 另多出 `error_handlers / previous_response_id / auto_previous_response_id / conversation_id / run_state / trace_workflow_name / is_resumed_state / sandbox_runtime` | `run_internal/run_loop.py:989-1006`；`run.py:251 _sandbox_memory_rollout_id`、`:864` 调用点 |
| 19 | PART1 | `:720-780` §4.1 Agent 字段表 | 声称 `Agent` 有 `retries: int \| RetryConfig \| None`、`tool_error_function`、`trace_include_sensitive_data` | **三个字段都不在 `Agent` 上（基线也不在）**。`trace_include_sensitive_data` 属于 `RunConfig`；`RetryConfig` 类不存在；工具错误回调现叫 `default_tool_error_function`（由 `function_tool` 参数 / run-wide 格式化使用） | `agent.py:194-422`（字段全清单）；`run_config.py:421`；`grep -rn 'class RetryConfig' src/agents` → 空；`tool.py:1997` |
| 20 | PART1 | `:784-801` Agent 关键方法 | `get_system_prompt(context)`、`get_all_tools()`（无参）、`return self.tools + self._mcp_tools_cache`、`clone(**overrides)` | 现签名：`get_system_prompt(run_context) -> str \| None`；`get_all_tools(run_context)`（基线起就有参）；**`_mcp_tools_cache` 属性不存在**（走 `get_mcp_tools`）；`clone(**kwargs)` | `agent.py:1154`、`:290`、`:266`、`:580` |
| 21 | PART1 | `:807-820` `RunItemBase` | 字段 `agent` / `raw_item` / `_agent_ref`，并有 `agent_name` property | 字段与弱引用模式成立；**`agent_name` property 不存在**；`_agent_ref` 现为 `weakref.ReferenceType \| None` 且由 `__post_init__` 赋值，另有 `release_agent()` | `items.py:97-98`（`@dataclass`）、`:108`、`:115-130`；`grep -rn 'def agent_name' src/agents/items.py` → 空 |
| 22 | PART1 | `:475` §3.4 | 引用 `# src/agents/run_internal/run_steps.py:181` 的 `next_step` union | 该行在 tip 移到 **`:207`**（基线 181 正确） | `run_internal/run_steps.py:207` |
| 23 | PART1 | `:1226-1276` §6.1 mermaid | `Tool <\|-- FunctionTool / CustomTool / ComputerTool / ShellTool / HostedMCPTool`（继承关系） | **无继承关系**：`Tool` 是一个 `(...)` Union，成员是 13 个互不相关的 dataclass；图应改成「union 成员」 | `tool.py:1666-1680`；`class FunctionTool:` `tool.py:455`（无基类） |
| 24 | PART1 | `:1600-1610`、`:1692-1700` §7.3.1 | `run.py — _sandbox_memory_rollout_id()`；「Session 每 Turn 增量 + Run 前写用户输入」；「Rollout 在整次 `run()` 的 `finally` 写一次」 | **这一段是现行正确的**（列入表内以便与 PART3 的相反说法对齐） | `run.py:251`、`run.py:2447-2470`（`finally:` → `enqueue_memory_result`）、`sandbox/runtime.py:153-170` |
| 25 | PART2 / PART3 | `PART2:496`、`PART3:1796` | 「准备函数 `session_persistence.py:54-188`」 | `prepare_input_with_session` 在 tip 是 **`:424`**（基线 `:54` 正确） | `run_internal/session_persistence.py:424` |
| 26 | PART2 / PART3 | `PART2:410`、`PART3:1795` | 「保存函数 `session_persistence.py:225-389`」 | `save_result_to_session` 在 tip 是 **`:780`**（基线 `:247`）；该文件已膨胀到 2,079 行 / 84 KB | `run_internal/session_persistence.py:780` |
| 27 | PART2 / PART3 | `PART2:254`、`PART3:1498,1794` | 「转换函数 `run_internal/items.py:66-82`」 | `run_item_to_input_item` 在 tip 是 **`:179-196`** | `run_internal/items.py:179` |
| 28 | PART3 | `:116-139` §13.4 标题「RunItem 类型系统（12 种）」+ 代码块 `# src/agents/items.py:632-646` | 12 种（实际列了 13 个），无 `InputItem` | 现 **14 个成员**，`InputItem` 自 v0.20.0 起在列；引用行号移到 **`:686-701`** | `items.py:686-701`、`items.py:157` |
| 29 | PART3 vs PART1 | `PART3:196-231` §13.7 对比表「Rollout 写入时机：每轮 Turn 后」 | 与 PART1 的「整次 `run()` 的 `finally` 写一次」互相矛盾 | **PART1 的说法符合现行源码**：`run.py` 的 `finally` 里调 `enqueue_memory_result` / `enqueue_memory_payload`，每 run 一次；没有 turn-end 钩子写 rollout。`PART3:181` 那句「写入 Rollout 发生在 Compaction 之前」在顺序上仍大致成立，但「每轮 Turn-end 追加」不成立 | `run.py:2447-2470`；`sandbox/runtime.py:153-170,172-191`；`grep -rn 'rollout' src/agents/run_internal/` 仅剩一条注释 |
| 30 | DEEP_DIVE | `:1116,1146,1218,1233,1244,1247,1248,1265,1267` 等（全库 **54 处**） | 存在一个叫 `SessionRunner` 的类，负责「创建 Run + 载入会话历史 + 追加回 Session」 | **`SessionRunner` 在 `src/agents/` 里从来不存在**（基线与 tip 都没有；仓库里唯一命中是测试类名 `TestOpenAIConversationsSessionRunnerIntegration`）。真实承担者是 `run.py` 的 `Runner._run_impl` + `run_internal/session_persistence.py`（`prepare_input_with_session` / `save_result_to_session`） | `git grep -c SessionRunner v0.17.2 -- src/agents` → 空；`grep -rn SessionRunner src/agents` → 空；`run.py:629 _run_impl` |
| 31 | DEEP_DIVE | `:1620-1628,1661-1662,1708-1729,1893-1895` 等（**16 处**） | `Run.messages` 是一个只读计算属性，由 `_run_items` 投影出 `TResponseInputItem` | 类名与属性名都不对：没有 `Run` 类，也没有 `messages` 属性（两版都无）。真实对象是 `RunResultBase`，属性是 `new_items`，投影方法是 `to_input_list(mode="preserve_all"\|"normalized")` | `grep -rn 'def messages' src/agents` → 空；`result.py:369 class RunResultBase`、`result.py:496 to_input_list` |
| 32 | DEEP_DIVE | `:206` 及沙箱章 | 「扩展沙箱（E2B/Modal/Vercel/Cloudflare/…）」、`CloudflareSandboxSession` / `E2BSandboxSession` | 目录成立，但 provider 集合现为 **6 个：`blaxel cloudflare daytona e2b modal vercel`**；`Runloop` provider 已删除（`12ce34d8`）。注：文档里 125 次出现的「Runloop」经核查全部指 run loop 本身，**不是** Runloop 供应商，所以这不是文档错误，只是易误读 | `ls src/agents/extensions/sandbox`；`git diff --name-status --diff-filter=D v0.17.2 1fc77bbc -- src/agents/` |
| 33 | DEEP_DIVE | `:5` | 「最后更新 2026-04-29」 | 该日期源码仓在 **v0.14.8**（`7029ea8f`），比正文自称的 v0.17.2 还早 3 个版本；正文其余引用与 v0.17.2 吻合 → 日期/版本标签需二选一更正 | `git rev-list -1 --before=2026-04-29 1fc77bbc` → `7029ea8f`，`git describe` → `v0.14.8` |
| 34 | INDEX | `:527-533` 附录 A 版本信息 | 「SDK版本: v0.17.2」 | 见 §2.10：279 → 317 文件、91,569 → 134,565 行；默认模型、依赖均已变 | 同 §2.10 |
| 35 | INDEX | `:536-545`「按源码文件查找」9 行 | `run.py / run_loop.py / agent.py / items.py / tool.py / handoffs/__init__.py / session_persistence.py / guardrail.py / tracing/spans.py` | 9 个文件都还在（这部分成立），但章节指向需加：工具执行现在拆到 `run_internal/{tool_actions,tool_planning,tool_execution,tool_caller}.py`；MCP 现在集中在 `mcp/{manager,server,util,_compat}.py`（`mcp/` 6 文件 +2,158/−451 行） | `ls src/agents/mcp`；`ls src/agents/run_internal` |
| 36 | `PART2_README.md` / `MERGE_INSTRUCTIONS.md` | 全文 | 「❌ 待完成：将第8-12章合并到 `PART2.md`」 | **状态过期**：`PART2.md` 已含第8章（`:1274 ## 第8章：Guardrails 护栏系统`），合并脚本 `merge_part2.py` 因此是死代码。同时 `PART2_CHAPTERS_8-12.md` 仍在，形成重复正文 | 对比 `grep -c '第8章\|第9章' PART2.md` → 命中 vs `PART2_CHAPTERS_8-12.md` 12 命中 |
| 37 | DIAGRAMS | `runner-stack.architecture.json` card | 「session_persistence 支持恢复与 rewind」 | **仍成立**：`rewind_session_items` 还在（移到 `:1624`）、`wait_for_session_cleanup:1731` | `run_internal/session_persistence.py:1624,1731` |
| 38 | DIAGRAMS | `session-memory.dataflow.json` card | 「optional trim 由 `SessionSettings.limit` 控制」 | **仍成立**（且现在 `SessionSettings` 也接受 dict） | `memory/session_settings.py:44` |

失效点合计：**38 条核查项，其中 34 条确认为失效/错误，4 条经核查仍成立（第 13、24、37、38 行，列出是为了防止误删正确内容）**。第 32 行的「Runloop 供应商」经核查**不构成**失效，只是命名易误读。

---

## 4. 仍然成立的部分（可放心保留）

1. **双层循环 + `NextStep` 四类决策**：`NextStepHandoff / NextStepFinalOutput / NextStepRunAgain / NextStepInterruption` 类名与语义不变，仍在 `run_internal/run_steps.py:164-179`；`SingleStepResult.next_step` union 在 `:207`。
2. **`Runner` 三个公开入口的形状**：`run` / `run_sync` / `run_streamed`（`run.py:281,386,489`），关键字参数集合（`context / max_turns / hooks / run_config / error_handlers / previous_response_id / auto_previous_response_id / conversation_id / session`）与基线一致，只是 `run_config` 新增接受 dict。
3. **`DEFAULT_MAX_TURNS = 10`** 未变（`run_config.py:45`；基线 `:33`），文档里的 `max_turns=10` 示例可留。
4. **Guardrails 类族与异常名**：`GuardrailFunctionOutput / InputGuardrail / OutputGuardrail`（`guardrail.py:20,72,134`）、`input_guardrail` / `output_guardrail` 装饰器；`InputGuardrailTripwireTriggered` / `OutputGuardrailTripwireTriggered` / `Tool{Input,Output}GuardrailTripwireTriggered`（`exceptions.py:429,442,455,470`）—— 两版都成立，`tool_guardrails.py` 在区间内**零 commit**（类结构完全一致，只是 overload 类型微调）。
5. **Session 协议四方法**：`get_items(limit)` / `add_items` / `pop_item` / `clear_session`，`Session` Protocol 与 `SessionABC` 并存（`memory/session.py:70-158`）；`OpenAIResponsesCompactionAwareSession.run_compaction` 仍在（`:188-191`）。协议本体未破。
6. **`RunItem → to_input_item() → session.add_items()` 这条主线**成立：`items.py:151,188,202,462` 等 `to_input_item`；`run_internal/items.py:179 run_item_to_input_item`。
7. **「`ToolApprovalItem` 不进 Session」成立**，而且在 `run_item_to_input_item` 里是硬编码第一条：`if run_item.type == "tool_approval_item": return None`（`run_internal/items.py:184`）。
8. **Handoff = 一个 function tool** 这个核心论断成立：`Handoff` 携带 `tool_name / tool_description / input_json_schema / on_invoke_handoff`（`handoffs/__init__.py:127-150`），`handoff()` helper 在 `:284`。
9. **弱引用避免内存泄漏**成立（`items.py:108 _agent_ref`、`__post_init__:115`、`release_agent()`；`result.py:449 release_agents(release_new_items=...)`）。
10. **StreamEvent 三类**：`RawResponsesStreamEvent / RunItemStreamEvent / AgentUpdatedStreamEvent`（`stream_events.py:11,24,52`），未变。
11. **追踪的 span/processor 骨架**成立（`tracing/spans.py`、`processors.py`；区间内 +501/−152 行，属增强而非重构），且新增 `RunConfig.tracing: TracingConfig`（`run_config.py:418`）与可配 task/turn span（`7369b73c` v0.18.3）。
12. **Sandbox 的 Docker / UnixLocal 双本地后端 + `memory` phase-one/two rollout 提取模型**成立（`sandbox/sandboxes/{docker,unix_local}.py`、`sandbox/memory/{rollouts,phase_one,storage}.py`），只是硬化代码大量增加。
13. **README 的 5 个 Archify 图解**（HTML + JSON 规格）全部可解析，`README:54` 的 `../codex-architecture/FULL_LIFECYCLE_SEQUENCE.md` 也可解析。

---

## 5. 建议

### 5.1 分析正文应该迁出源码仓 —— 而且已经迁了一半

**结论：应该迁出，但目标目录不该新建，而是并到已存在的 `docs/openai-agent/`。**

事实：`docs/openai-agent/`（文档仓，已 tracked，`ea131754 sync docs`）已经有 15 个文件，其中 `OPENAI_AGENTS_SDK_ARCHITECTURE_{PART1,INDEX,ANALYSIS_SUMMARY}.md` 与垃圾提交 `72a278c3` 里的版本 **逐字节相同**（`diff -q` → IDENTICAL），且多出一份源码仓里从来没有过的 `DESIGN_THINKING_SERIES.md`（166 行，九幕导读，正是 README 想指的东西）。

所以：

1. **正文的正确归属是文档仓，不是源码仓。** 源码仓 `docs/` 里那 14 个文件是历史污染（`72a278c3`），已被 staged 删除 —— 方向对，只是没落 commit。建议在源码仓侧不要再 reintroduce；下次 `pull --rebase` 时若 autostash 又把 `docs/` 带回来，注意甄别（见 5.4）。
2. **不要新建 `docs/openai-agents-architecture/` 作为正文目录。** 现在文档仓里同时存在 `docs/openai-agent/`（正文 15 文件）和 `docs/openai-agents-architecture/`（README 壳 + diagrams 40 文件），两仓互指且都指错。建议：正文留 `docs/openai-agent/`，图解留 `docs/openai-agents-architecture/diagrams/`，然后**把 README 与 `openai-agent/DESIGN_THINKING_SERIES.md` 合成一个入口**（二者角色重复）。
3. **README 的链接改法**（最小改动、可立刻让文档可读）：
   - `:14-18` 五条 `../../openai-agents-python/docs/X.md` → `../openai-agent/X.md`（`DESIGN_THINKING_SERIES` / `ARCHITECTURE_INDEX` / `PART1` / `PART2` / `ROLLOUT_AND_SESSION_EXAMPLES` 同理）
   - `:4` 的 `../../agent-framework/docs/README.md` 要么删掉，要么改成本仓里真实存在的同类目录
4. **正文里的 `src/agents/...` 路径引用保持指向源码仓是合理的**（源码只读、可 grep），但**行号引用应当全部改成「符号名 + 文件」**——本表 §3 里 8 条纯行号失效（第 17、22、25、26、27、28 行等），行号在 619 commit 跨度上必然腐坏，而符号名几乎都还在。

### 5.2 正文需要重写的优先级（按失效密度）

| 优先级 | 对象 | 动作 |
|---|---|---|
| P0 | `DEEP_DIVE` 的 `SessionRunner`（54 处）与 `Run.messages`（16 处） | **不是"过期"，是根本不存在的类/属性**。要么改名成 `Runner._run_impl` + `session_persistence` + `RunResultBase.new_items` / `to_input_list()`，要么整节删掉。这两处会直接教错人 |
| P0 | `SUMMARY:24-31` 依赖块 | 改成 `openai>=3.0.0,<4` 等；`openai` 跨大版本，任何照抄的版本判断都会错 |
| P0 | `README` 5 条正文链接 + 1 条体例链接 | 见 5.1(3)，一次性修好 |
| P1 | `PART1 §2.2/§2.3`（目录结构与行数矩阵） | 用 §2.10 的表整体替换；顺手修 `openai_chat_completions.py` → `openai_chatcompletions.py`、删掉 `sandbox/{local_shell,daytona}.py` |
| P1 | `PART1 §4.1` Agent 字段表 | 删掉 `retries` / `tool_error_function` / `trace_include_sensitive_data` 三行（两版都没有）；修 `get_all_tools(run_context)`、删 `_mcp_tools_cache`、删 `agent_name`、`clone(**kwargs)` |
| P1 | `PART3 §13.4` RunItem 清单 | 改成 14 成员（补 `InputItem`）；标题「（12 种）」改成「（14 种）」 |
| P1 | `PART3 §13.7` Rollout 写入时机 | 采纳 PART1 的「整次 `run()` 的 finally 写一次」，删掉「每轮 Turn-end」叙述（两处自相矛盾，必须挑一个） |
| P2 | `PART1 §6.1` Tool 类图 | `Tool` 改成 Union（13 成员，补 `ProgrammaticToolCallingTool`），去掉 5 条 `<\|--` 继承箭头 |
| P2 | `PART2_README.md` / `MERGE_INSTRUCTIONS.md` / `merge_part2.py` | 合并已完成 → 把这两个状态文件归档或改成「已完成」，并处理 `PART2.md` 与 `PART2_CHAPTERS_8-12.md` 的重复正文 |
| P2 | `SUMMARY:176-184` 源码统计 | 换成 §2.10 的表；删「`local_shell.py` 是沙箱核心文件」 |
| P3 | `INDEX:527-533` 附录 A | 版本改 v0.24.0（tip `v0.24.0-72`），加一行「默认模型 `gpt-5.6-luna`」 |

### 5.3 正文完全没覆盖、但已经是主干的能力（补写清单）

`src/agents/testing/`（ScriptedModel，官方测试替身）、`Programmatic Tool Calling`、`extensions/experimental/hosted_multi_agent/`（hosted 多 Agent beta）、MCP SDK v1+v2 双支持、`RunState.pending_input`、模型调用 timeout、`_config_coercion` 的 dict/typed 统一、加密 Session 约束链、Sandbox 硬化（Docker 删除保护 / UnixLocal 快照边界 / mount 安全）、Realtime `gpt-realtime-2.1` 与 `realtime/testing.py`、Voice `gpt-transcribe`。

### 5.4 源码仓卫生（只提示，不动手）

本次核查**没有**在源码仓做任何 checkout / 修改 / 清理 / commit。需要有人显式决定：

- 上游 407 个 `docs/` 文件目前是 staged-deleted 状态（工作树只剩 4 个）。若是误删，`git restore --staged --worktree docs/` 可复原；若是有意精简，应 commit 并说明。
- `docs/agents.md`、`docs/sandbox/clients.md` 处于 `UD`（只有 stage 1+2、无 stage 3、无冲突标记、磁盘内容就是上游 blob `c4d2adf8`）。这是 rebase 残留，不保留任何本地内容。
- `72a278c3` 里的 `examples/mytest/debug_quick.py` 与 `tests/test_runitem_session_rollout_doc_examples.py` 也在跟踪中，且**不在**上面那 421 个脏文件里（它们是干净的已跟踪文件）。如果正文迁到文档仓，这两个本地文件也应一并处理，否则每次 rebase 都会继续跟着走。
- 反复 `pull --rebase --autostash` 会把 `docs/` 删除状态一次次卷回来（reflog 里 8 次），这是当前破损状态的成因。

### 5.5 未验证项

- `docs/openai-agent/` 与源码仓正文的差异只核对了 PART1 / INDEX / SUMMARY 三个文件（IDENTICAL）与 `DESIGN_THINKING_SERIES.md`（源码仓无此文件）。其余 11 个文件**未逐字节比对** —— 未验证。
- 默认模型变更的**行为影响**（默认 reasoning effort / verbosity 的具体取值差异）未逐一核到 `default_models.py` 的档位语义 —— 未验证。
- 是否有 deprecation 期 / 兼容垫片（例如 `_httpx_compat.py`、`mcp/_compat.py` 的过渡窗口）未追代码细节 —— 未验证。
- v0.24.0 之后那 30 个 `src/agents` commit 的发布计划（是否会打 v0.24.1）无法从 git 判断 —— 未验证。
