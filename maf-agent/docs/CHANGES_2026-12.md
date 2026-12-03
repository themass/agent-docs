# Microsoft Agent Framework 文档变更对照（基线 → 现行）

- **文档基线（结构级）**：`74a144085a5fd05921b473001528f3ae0725b76a`（2026-08-05 15:33 -0400，".NET: Bound the tool-approval auto-approval loop (#7472) (#7474)"），Python core `pyproject.toml` 版本 **1.13.0** —— 对应 `README.md` 声明的「合并: 2026-08-05」。
- **文档基线（论断级，优先采用）**：`95511ff025d81cc546c44e653d4be65de5bd7f35`（2026-10-14 17:18 UTC，"Python: Protect standalone FIDES session state from AG-UI request state (#9367)"），Python **1.21.0**。
  说明：`COVERAGE_AND_CHANGES.md:20` 自称基线为 HEAD `056a0d4f50…`、版本 1.21.0。版本号对得上，但 `056a0d4f5` 本身是个**本地垃圾提交**（commit message `111111`），且**不是**上游 tip 的祖先；它的父提交 `95511ff02` 才是真实上游锚点，其 `core/pyproject.toml` 同样是 1.21.0。故本文以 `95511ff02` 作论断级基线。
- **现行上游 tip**：`ebcf4db7f9462ef6c377761e0b3159c4c5a73027`（2026-10-18 11:15 UTC，"Bump the aspire group with 1 update (#9496)"），`git describe` = **python-1.22.0-47-gebcf4db7f**，Python **1.22.0**。
- **本地 HEAD**：`fb2ca2a88`（= `ebcf4db7f` + 一个 `111111` 垃圾提交），`git describe` = python-1.22.0-**48**-gfb2ca2a88。
- **检查日期**：2026-12-03。核查以 `ebcf4db7f` 的 blob 与本地工作树源码为准（工作树 `python/` 与 `ebcf4db7f` 内容一致，仅 3 个 examples 文件有本地差异）。

> **两个窗口的量级**
> - 结构级窗口 `74a144085..ebcf4db7f`：**887** 个提交，其中 **548** 个触及 `python/packages/`。
> - 论断级窗口 `95511ff02..ebcf4db7f`：**53** 个提交，其中 **34** 个触及 `python/packages/`（含 5 个 `[BREAKING]`）。
> 本文的重大变更清单以**结构级窗口**为主（三卷正文写于 2026-08-05），论断级窗口单独列在 §2.7。

> **本地仓库比上游更旧**：`origin/main` tip = `2b97ed509`（2026-12-02），比 `ebcf4db7f` 领先 **427** 个提交（**208** 个触及 `python/packages/`）；`python-1.23.0 … python-1.26.0`（至 2026-11-12）这些 tag 都在 `origin/main` 上，**不是** `ebcf4db7f` 的祖先。所以本文的「现行」其实是 2026-10-18 的源码，距今天约 6 周；把文档校准到 1.26.0 需要再走一次同样的对照。

---

## 1. 版本与基线说明

### 1.1 本地垃圾提交 `fb2ca2a88`（"111111"）

`HEAD = fb2ca2a88`，父提交正是真实 tip `ebcf4db7f`。它做的不是产品变更，而是把本目录的中文文档拷进源码仓，同时**删掉上游文件**：

| 动作 | 内容 |
|---|---|
| 新增 | `docs/ARCHITECTURE.md`(+9)、`docs/ARCHITECTURE_PART1.md`(+4062)、`docs/ARCHITECTURE_PART2.md`(+4337)、`docs/ARCHITECTURE_PART3.md`(+1475)、`docs/README.md`(+62) |
| 删除 | `docs/FAQS.md`（54 行）、`docs/assets/*`（6 png + 6 svg，含 1.5MB `readme-banner.png`）、`docs/decisions/` 下 20+ 个 ADR（0002/0004/0005/0007/0009/0010/0012/0013/0014/0015/0016/0017/0018/0020/0021/0022…） |

工作树里这些删除**仍未提交撤销**（`git status` 显示 ` D docs/ARCHITECTURE.md`、` D docs/decisions/0035-…` 等）。两个直接后果：

1. **`agent-framework-architecture/README.md` 的 6 条「上游文档」链接在当前 checkout 全部失效** —— 它指向 `../../agent-framework/docs/DESIGN_THINKING_SERIES.md`、`ARCHITECTURE.md`、`ARCHITECTURE_PART1/2/3.md`、`decisions/`。真实上游 tip **从来没有** `DESIGN_THINKING_SERIES.md` 或 `ARCHITECTURE*.md`（`git ls-tree -r ebcf4db7f \| grep -iE 'ARCHITECTURE\|DESIGN_THINKING'` → 0 命中），而 `docs/ARCHITECTURE*.md` 在工作树里已被删除。
2. **`docs/` 下的 ADR 在工作树里残缺**：tip 有 53 个 ADR 文件，工作树只剩 16 个。被文档引用的 `0023-foundry-evals-integration`、`0024-prompt-injection-defense`、`0026-hosted-session-identity-context`、`0027-hosting-channels`、`0030-hosted-platform-context-agentserver-2.0`、`0035-foundry-hosting-resilient-long-running-agents` 在工作树里**都不存在**（tip 存在）。`0001`、`0019`、`0031` 三个还在。

真实 tip 的 `docs/` 只有：`FAQS.md`、`design/python-package-setup.md`、`decisions/`、`specs/`、`features/`。

### 1.2 三卷自述基线

| 文档 | 自述 | 判定 |
|---|---|---|
| `README.md:4` | 合并 2026-08-05 | 与 `74a144085` 对齐（该日最后一个提交） |
| `ARCHITECTURE_PART1.md:5` / `PART2.md:5` / `PART3.md:5` | 合并版 2026-08-05（PART2/3 注明 2026-08-12 增补） | 同上 |
| `SOURCE_DEEP_DIVE_2026.md:3` | 核对日期 2026-10-15，基线 `056a0d4f5`，Python 1.21.0 | 版本对，commit 是垃圾提交；真实锚 `95511ff02` |
| `COVERAGE_AND_CHANGES.md:20` | 基线 `056a0d4f5`，1.21.0 | 同上 |

### 1.3 包集合变化（`python/packages/`）

`git ls-tree -r --name-only 74a144085 python/packages` vs 现行 43 个包：

- **新增 8 个**：`azure-documentdb`、`duckdb`、`mongodb`、`oracle`、`postgres`、`qdrant`、`sql-server`、`typesafe`（清一色 vector store / 连接器）。
- **删除 0 个**。
- `azurefunctions` / `durabletask` **两个基线都不存在**（`git ls-tree -r … \| grep -icE 'azurefunctions\|durabletask'` = 0）。见 §3 失效点 F14。

---

## 2. 重大变更清单（按主题）

证据列给 commit 短 sha；`wc` 数字是 `git show <rev>:<path> \| wc -l` 实测。

### 2.1 ChatAgent / core

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| C1 | `_tools.py` 从 **3329 → 6462** 行（diff +4069）。`FunctionInvocationLayer` 类位置 **2836 → 5543**，`FunctionInvocationConfiguration` **1325 → 1865**。整卷所有 `_tools.py` 行号锚点作废 | `74a144085..ebcf4db7f`；`wc` 实测 | Part1 §3.1、§6.1、§6.2、§16.1；Part2 §1 源码地图、§10、§11.1 |
| C2 | Tool Loop 新增**墙钟预算** `max_duration_seconds`（`FunctionInvocationConfiguration`，默认 `None`）与预算耗尽的 stop 语义；旧文档只列 4 个字段 | `0d3ea14fd` feat(core): add max_duration_seconds bound and stop_reason signal to tool loop (#7587/#7772)；`_tools.py:1949` `max_duration_seconds: float \| None` | Part1 §3.1（字段表 1024-1029）；Part2 §11 |
| C3 | 新增 core 模块 `_vectors.py`（+3459 行）与 `_agent_hooks.py`（+1710 行）；两文件在 `74a144085` **不存在** | `git cat-file -e 74a144085:…_vectors.py` 失败；tip 存在 | Part1 §16.1 源码索引；SDD §1.1 包级地图 |
| C4 | **[BREAKING] Consolidate content identity and protocol metadata** — `Content` 身份/协议元数据统一，新增 ADR-0044 与 `docs/specs/005-python-content-identity-and-protocol-metadata.md` | `8ec38c481` (#8886)；`docs/decisions/0044-…`、`docs/specs/005-…` | Part1 §13（Message/content blocks）；Part2 §11.2 |
| C5 | `Content.from_dict` 重建 image-generation / MCP 结果的嵌套 Content；`Message` 接受单个 string 视为一条 text；示例改用 public URI 构造函数 | `48b45acf9` (#9304)、`c72f5ea88` (#9327)、`5dc7949cf` (#9332) | Part1 §13；Part2 §11.2 |
| C6 | `service_url` 加到 `OpenAIChatClient` / `OllamaChatClient`；`max reasoning effort` 选项；Responses 客户端原生 computer use | `524f79c15` (#9225)、`b2ee38473` (#9222)、`df4f41d15` (#8857)、`3b27cd338` (#8751) | Part3 §3 OpenAI 包要点 |
| C7 | `OpenAIChatClient`（`_chat_client.py:4560`）已成为包内主客户端，`OpenAIChatCompletionClient`（`_chat_completion_client.py:1431`）仍在；`openai/_chat_client.py` 是本轮第二高改动文件（+1817） | 实测两处 class 定义 | Part1 §1.2 monorepo 表（只写 `OpenAIChatCompletionClient`）、§1.3 图 2a/2b、§17 |
| C8 | Python 3.15 支持 + 依赖刷新；补齐全部 `py.typed` marker 并加 CI 检查 | `de9d46812` (#9363)、`e9cb7fe68` (#8823) | Part1 §16.3 本地运行 |

### 2.2 Workflow graph / Runner

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| C9 | **[BREAKING] Align workflow state attribute lookup** — workflow state 属性查找语义对齐 | `3d39258d7` (#8893) | Part3 §2 类关系、§6 Checkpoint |
| C10 | **[BREAKING] bound PowerFx state construction** (#8511)、**[BREAKING] Normalize workflow HTTP request URLs** (#8588)、**[BREAKING] preserve expression results in SendActivity output** (#8509) | `08ba0a997`、`a19277538`、`57cdbf6b4` (#8509) | Part3 声明式 §4 状态与 PowerFx、§3 `_executors_http` |
| C11 | pause 时保留并发步骤（`Preserve concurrent steps across workflow pause`） | `0cc867d96` (#9291) | Part3 §9 Concurrent、§6 Checkpoint |
| C12 | 编排 workflow 获得**稳定名字**；`AgentExecutor` checkpoint state 公开 `TypedDict` | `85fdd7fe9` (#8384)、`435012e55` (#8201/#8284) | Part3 §5 AgentExecutor、§6 Checkpoint |
| C13 | `SequentialBuilder` 新增 **`ensure_trailing_user_turn`**（默认 False），给「assistant 结尾 prompt 返回空文本」的 provider 补一条 user turn；`AgentExecutor` 也有同名参数 | `c9b237c60` (#8779)；`orchestrations/_sequential.py:108`；`core/tests/workflow/test_agent_executor.py:589` | Part3 §10 Sequential 管道节点 |
| C14 | Handoff 新增**关闭 return-to-previous 路由**的开关；workflow 边类型检查接受 `Literal` 源类型 | `7fb41d673` (#8639)、`8396734e7` (#9355) | Part1 §11、Part3 §11 HandoffAgentExecutor |
| C15 | 每个工具的 `AgentModeProvider` 暴露控制；sequential function invocation 选项 | `0c07eb6a3` (#8450)、`d5749bc83` (#8453) | Part2 §4.7 AgentModeProvider |

### 2.3 Tool Loop / 审批

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| C16 | **[BREAKING] Treat matched function results as terminal**（匹配到的 function result 视为终态） | `c9d63b565` (#8579) | Part1 §6.2、§6.4；SDD §5.3 |
| C17 | **[BREAKING] Modify replayed history treatment for approvals**（审批重放历史的处理方式改变） | `f9310e5ac` (#8750) | SDD §5；Part2 §4.4 |
| C18 | 早退时关闭 loop 内层 stream（`fix: close loop inner stream on early exit`） | `7809945f2` (#9331) | SDD §6.1 ResponseStream 收尾 |
| C19 | 审批复用（approval reuse）考量入档 | `f20d214f3` (#9390)、.NET 侧 `1ab3430a4` (#9389) | SDD §5.2 occurrence identity |

### 2.4 MCP

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| C20 | **`_mcp.py` 3398 → 4639 行**（Aug→tip；校准窗口内 `95511ff02` 为 4830，tip 反而收缩 191 行 —— MCP v2 重构删了代码）。所有 `_mcp.py` 行号锚点作废；`connect()` 现签名带 `*, reset: bool = False`（`_mcp.py:2289`），`load_tools()` 在 `2991` | `wc` 实测；`17b1a14bd` (#9451)、`9127b8978` (#9237) | Part2 §1.0.3、§1.0.9、§1.1 |
| C21 | **[BREAKING] Add MCP 2.x compatibility foundation**；新 ADR-0045-python-mcp-v2-client-lifecycle | `28e984455` (#9236) | Part2 §1 MCP 全章 |
| C22 | **[BREAKING] Preserve MCP runtime and approval context**；新 ADR-0043-python-mcp-runtime-context | `4f0cc5be7` (#8589) | Part2 §1.0.5、§6 |
| C23 | MCP sampling callback **弃用**；MCP skill 归档限制为 ZIP 格式 **[BREAKING]**（.NET+Python） | `66d74f387` (#8401)、`c744b16af` (#8290) | Part2 §3.3 `MCPSkillsSource` |
| C24 | `use_progressive_disclosure=True` 现在**要求** `load_tools=True`（否则 `ValueError`） | `_mcp.py:1130-1131` | Part2 §1.0.6、§3.4 |

### 2.5 AG-UI / Hosting / Foundry hosting

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| C25 | **AG-UI 信任边界连修 4 处 BREAKING**：要求显式 authorization scope (#9413)；把 tool approval state 与 client Shared State 隔离 (#9368)；workflow interrupt 绑定解析后的 thread id (#9365)；整体 harden trust boundaries (#9316) | `9a1d66b3e`、`abeed6c62`、`0d5af0fd4`、`4a90089f3` | Part3 §12 Hosting；SDD §5、§9 |
| C26 | AG-UI 线程快照保留所有排队审批结果 (#8851)；保留重复的单 chunk text delta (#9339)；新增 MCP Host history conversion (#8130)；`ag-ui/_agent_run.py` +2973，新目录 `ag-ui/_a2ui/` (+1348) | `5ffe5cac4`、`29ac364f3`、`ae0d17d6e` | Part3 §6 UI/协议包 |
| C27 | **Foundry hosting 大改**（`foundry_hosting/_responses.py` 是本轮最大改动文件，+4227）：parsed & durable Invocations agent runs **[BREAKING]** (#8894)；Responses agent history/options/background **[BREAKING]** (#8794)；按 sandbox 隔离 MAF state **[BREAKING]** (#8741)；持久化 Foundry invocation sessions **[BREAKING]** (#8593)；request-scoped Foundry agent factories **[BREAKING]** (#8372)；Foundry-Features header (#8722)；OAuth consent origin allowlist (#8713) | commit 标题逐一核对；`ResponsesHostServer` `foundry_hosting/_responses.py:773`、`InvocationsHostServer` `_invocations.py:329` | Part3 §5 Foundry Hosted、§6、§7 Samples/ADR；SDD §9 |
| C28 | 新 ADR-0035-foundry-hosting-resilient-long-running-agents、ADR-0039-python-foundry-hosting-history-source —— DTS 第 7 幕引用的 resilient long-running 决策**此时才正式立档** | `docs/decisions/0035-foundry-hosting-resilient-long-running-agents.md` 在 `74a144085` 不存在，tip 存在 | DTS 第 7 幕、§156 阅读路径 |
| C29 | **ADR-0032-durable-azure-functions-extraction**：Durable Task + Azure Functions hosting（`agent-framework-durabletask`、`agent-framework-azurefunctions` 及其 samples/docs/CI）**迁出本仓**至 `microsoft/agent-framework-durable-extension` | `docs/decisions/0032-durable-azure-functions-extraction.md`（status Accepted，date 2026-07-21）；tip `python/samples/04-hosting/durabletask/README.md` 只剩「Samples Have Moved」跳转 | Part1 §12.2 hosting 包表、Part3 §6 Azure Functions / Durable Task |
| C30 | Foundry checkpoint store 限制反序列化 **[BREAKING]** (#8045)；Redis history key 加 tenant/scope 作用域 **[BREAKING]** (#8236)；HTTP cookie 持久化改为显式 **[BREAKING]** (#8371)；`SecretString` 处理收紧 **[BREAKING]** (#8127)；path normalization 移入共享代码 **[BREAKING]** (#8123)；GitHubCopilotAgent workspace file hooks 改 opt-in **[BREAKING]** (#7517)；Lab 隔离以支持 Projects 2.6 **[BREAKING]** (#8188, ADR-0040) | commit 标题逐一核对 | Part2 §4.2 Redis；Part3 §6、§7；SDD §4.2 |

### 2.6 Providers / 记忆 / 工具

| # | 变更内容 | 证据 | 影响的旧文档章节 |
|---|---|---|---|
| C31 | **11 个 vector store 连接器集中落地**：Azure AI Search (#8153)、Qdrant (#8154)、Redis HASH/JSON (#8156)、MongoDB (#8184)、Azure DocumentDB (#8185)、Azure Cosmos DB NoSQL (#8186)、PostgreSQL pgvector (#8155)、DuckDB (#8675)、SQL Server (#8686)、Oracle (#8676)、TypeSafe AI (#8592)；加 portable vector filters + in-memory store (#8115) 与 generic vector store providers (#8421)。新 `SupportsVectorSearch` / `SupportsVectorUpsert` / `SupportsGetEmbeddings` 协议 | commit 标题；`_vectors.py:1183 BaseVectorCollection`；`Supports*` 类实测 | Part3 §5 记忆与检索扩展包（完全没提 vector store）、§13 包一览 |
| C32 | Memory 与 Todos 改**原子写** | `220aec433` (#9412) | Part2 §5.2、§4.6 |
| C33 | core 新增 **session-scoped file access isolation** | `87d4d0a5c` (#8542) | Part2 §4.8 FileAccessProvider |
| C34 | skill 脚本可选注入 `FunctionInvocationContext`；Cosmos memory provider 专用 User-Agent token；Cosmos memory 拒绝越界 search 参数 + 修正 state scoping 文档 | `853c45644` (#8749)、`723d8caf8` (#9223)、`f34d6d61f` (#9318)、`8a365f472` (#9443) | Part2 §4.4 Skills、§5.4 Cosmos |
| C35 | `tools/shell/_docker.py` 大改（188 行）：**[BREAKING] docker 参数改名 + 语义澄清**（`_validate_extra_run_args` → `_validate_unsafe_extra_run_args` 等） | `ba4f6b3ec` (#9453)；`tools/agent_framework_tools/shell/_docker.py` | Part3 §7 工具与沙箱 |
| C36 | Purview：streaming buffering + 文档 (#8702)、更多 content types (#8370)；declarative 修 `SetValue` variable 字段 (#9428)、bound HTTP response bodies **[BREAKING]** (#9358)、bound custom-function matches (#9176)；A2AExecutor 接受 request metadata 转发的 run kwargs (#9193) | commit 标题 | Part3 声明式 §6 错误类型、§2 入口类；§2.3 扩展包 `A2AExecutor` |

### 2.7 论断级窗口（`95511ff02 → ebcf4db7f`，34 个 python 提交）

这一窗口对 `SOURCE_DEEP_DIVE_2026.md` / `COVERAGE_AND_CHANGES.md` 直接生效：

- 5 个 `[BREAKING]`：AG-UI authorization scope (#9413)、MCP 2.x foundation (#9236)、AG-UI approval state 隔离 (#9368)、AG-UI interrupt↔thread id (#9365)、docker 参数改名 (#9453)。
- `_handoff.py` 1237 行（与 `95511ff02` **相同**）、`_group_chat.py` 1079（相同）、`_magentic.py` 1859（相同）、`_sessions.py` 2582（相同）、`_tools.py` 6462（相同）、`_compaction.py` 2393（相同）。**只有 `_mcp.py` 在窗口内变化（4830 → 4639）**。
- 结论：SDD/COVERAGE 的论断级基线**非常新**，其结论绝大多数仍成立；需要改的主要是 `_mcp.py` 行号与 AG-UI 的 4 处 BREAKING 语义。

---

## 3. 文档失效点清单

「旧说法」列给文档内位置；「现行事实」以 `ebcf4db7f` 实测。「基线归属」标明该说法是 **8 月基线才成立**（锚点整体漂移），还是 **两个基线都不成立**（写错/跨框架借词）—— 后者不能靠重新取锚点解决，必须改写正文。

| # | 旧文档位置+章节 | 旧说法 | 现行事实 | 源码证据（`file:line`） | 基线归属 |
|---|---|---|---|---|---|
| F1 | Part1 §5.1 `PART1:1124` | `RawAgent.run` 位于 `_agents.py` **993–1071** | 现 run 重载在 **1177/1192/1207/1221**，实现体 1221–1311（内嵌 `_prepare_run_context` 1270、`_run_non_streaming` 1293、`_run_streaming` 1301） | `core/agent_framework/_agents.py:891`（class RawAgent）、`:1221`、`:1270`、`:1293`、`:1301` | 8 月成立（Aug `def run` 在 994），现行 +180 行 |
| F2 | Part1 §5.2 `PART1:1138` | `_prepare_run_context` ~**1268–1479** | 方法定义 **1523**；Aug 1257 | `_agents.py:1523` | 8 月成立，现行 +266 行 |
| F3 | Part1 §5.3 `PART1:1158` / §16.1 | `_prepare_session_and_messages` **1481–1563** | 现 **1777**；Aug 1482 | `_agents.py:1777` | 8 月成立，现行 +295 行 |
| F4 | Part1 §5.4/§5.5 `PART1:1195,1209` | `_call_chat_client` **1089–1115**；`_parse_non_streaming_response` **1117–1147** | 现 **1313/1321/1328** 与 **1388**；Aug 1075 / 1118 | `_agents.py:1313`、`:1388` | 8 月成立，现行 +238 行 |
| F5 | Part1 §5.6 `PART1:1217` + §16.1 `PART1:2565` | `_run_after_providers` **526–558** / "~526" | 现 **602**；Aug 527 | `_agents.py:602` | 8 月成立，现行 +75 行 |
| F6 | Part1 §1.3 图 3 `PART1:715` | `BaseAgent.__init__` 里 `self.client = client`，`_agents.py` ~**827** | 现 **1053**（属 `RawAgent.__init__`）；Aug 828 | `_agents.py:1053` | 8 月成立 |
| F7 | Part2 §1.0.9 `PART2:3310` | `Agent.__init__` 分离 mcp_tools 在 **L838-842**；run 时展开在 `_prepare_run_context` **L1375-1382** | 现 **1067**（`self.mcp_tools: list[MCPTool] = …`）与 **1655/1670**（`_append_unique_tools(…, mcp_server.functions)`） | `_agents.py:1067`、`:1655`、`:1670` | 8 月成立（Aug 838/1375 逐行命中），现行 +229 行 |
| F8 | Part1 §3.1 `PART1:1022` | `FunctionInvocationConfiguration` 在 `_tools.py` ~**1329** | 现 **1865**；Aug 1325 | `core/agent_framework/_tools.py:1865` | 8 月成立 |
| F9 | Part1 §3.1 `PART1:1024-1029` | FIC 字段 = `max_iterations=40` / `max_consecutive_errors_per_request=3` / `max_function_calls=None` / `enabled=True` | 4 条仍对（`DEFAULT_MAX_ITERATIONS=40`、`DEFAULT_MAX_CONSECUTIVE_ERRORS_PER_REQUEST=3`），但**缺 `max_duration_seconds: float \| None`（默认 None）** | `_tools.py:108`、`:109`、`:1949`、`:1965` | 现行新增（Aug 基线确实只有 4 条） |
| F10 | Part1 §6.1 `PART1:1232` | `FunctionInvocationLayer.get_response` 在 `_tools.py` **~2528+** | 现 **6256/6270/6284/6297**；Aug 是 **3162** —— 2528 在 Aug 也落在类外（Aug `FunctionInvocationLayer` = 2836） | `_tools.py:6256`；Aug `class FunctionInvocationLayer` = 2836 | **两基线都不成立** |
| F11 | Part1 §6.2 `PART1:1236`、§16.1、Part2 §10 | 非流式主循环方法叫 **`_get_response`**，在 **2614–2700+** | **没有名为 `_get_response` 的方法**；实际是 `_get_response_with_function_invocation`，现 **5685**（另有 5913 流式变体）；Aug 2614 是 `class _FunctionProcessingResult`，Aug 该方法在 2873 | `_tools.py:5685`、`:5913` | **两基线都不成立**（方法名+锚点双错） |
| F12 | Part2 §11.1 `PART2:2106-2119` | Tool Loop 局部变量名 `prepped_messages`、`fcc_messages`，并附「代码」引用 | 现名 **`prepared_messages`** 与 **`function_call_messages`**；`prepped_messages` / `fcc_messages` 在 **Aug 与 tip 都是 0 命中** | `_tools.py:4875`（`_prepare_messages_for_next_iteration(prepared_messages, …)`）、`:4655`（`_prepend_function_call_messages`）、`:5032` | **两基线都不成立** |
| F13 | Part1 §4.2 `PART1:1053` / §4.3 `PART1:1072` | `AgentSession` 字段锚 `_sessions.py` ~**967**；`SessionContext` 锚 ~**177** | 现 `AgentSession` **1844**（Aug 1391）、`SessionContext` **516**（Aug 509）—— 177 与 967 在 Aug 也不对 | `core/agent_framework/_sessions.py:516`、`:1844`、`:1824`（新 `AgentSessionDict` TypedDict） | **两基线都不成立** |
| F14 | Part1 §12.2 `PART1:2477-2478`、Part3 §6 `PART3:1092-1093` | hosting 包表含 **`azurefunctions`**、**`durabletask`** | 两个包在 **Aug 与 tip 的 `python/packages/` 都不存在**；已按 **ADR-0032** 迁到 `microsoft/agent-framework-durable-extension`；tip 只留 `python/samples/04-hosting/durabletask/README.md` 跳转页 | `git ls-tree -r 74a144085/ebcf4db7f python/packages \| grep -icE 'azurefunctions\|durabletask'` = 0；`docs/decisions/0032-durable-azure-functions-extraction.md`；`python/samples/04-hosting/durabletask/README.md` | **两基线都不成立** |
| F15 | Part3 §6 `PART3:1095` | 文件 `features/durable-agents/README.md` 存在 | tip 存在（`docs/features/durable-agents/README.md`），但**本地工作树已被 `fb2ca2a88` 删除** → 按当前 checkout 打不开 | `git cat-file -e ebcf4db7f:docs/features/durable-agents/README.md` OK；`ls docs/features/` 只剩 `vector-stores-and-embeddings` | 上游在、工作树缺（垃圾提交所致） |
| F16 | Part3 §7 `PART3:1102` | **`ToolApprovalIdMap`** 存在，保存在 `session.state` | 全仓 **0 命中**（Aug 也 0）。现行机制是 AG-UI 的 approval **occurrence** 生命周期与状态机 | `ag-ui/agent_framework_ag_ui/_approval_lifecycle.py:96-103`（8 状态）；全仓 grep 无 `ToolApprovalIdMap` | **两基线都不成立** |
| F17 | Part2 §1.0.9 `PART2:3310` + §1.0.3（`_mcp.py` 锚） | `_mcp.py` 的 `connect`/`load_tools`/`get_mcp_client` 隐含旧布局 | 现 `connect` **2289**、`load_tools` **2991**、`get_mcp_client` **3220/3785/4116**；`_mcp.py` 已 4639 行，且 `connect()` 带 `*, reset: bool = False` | `core/agent_framework/_mcp.py:2289`、`:2991`、`:3220` | 8 月成立，现行大改 |
| F18 | Part3 声明式 §3 `PART3:246-252` | 执行器文件清单含 **`_graph_executors.py`** | **不存在**（Aug 也没有）。实际：`_executors_agents/basic/control_flow/external_input/http/mcp/tools.py` + `_declarative_base.py` | `ls declarative/agent_framework_declarative/_workflows/`；`git cat-file -e 74a144085:…_graph_executors.py` 失败 | **两基线都不成立** |
| F19 | Part3 §5 `PART3:273` | `DeclarativeLoader` 类存在（YAML → `DeclarativeLoader` → `WorkflowFactory`） | **没有 `DeclarativeLoader` 类**，只有异常 `DeclarativeLoaderError`。入口类是 `AgentFactory` 与 `WorkflowFactory` | `declarative/_loader.py:130`（`DeclarativeLoaderError`）、`:144`（`AgentFactory`）、`_workflows/_factory.py:43`（`WorkflowFactory`） | **两基线都不成立** |
| F20 | Part3 声明式 §3 `PART3:248-249` | `HttpRequestAction`、`InvokeMcpTool` 是「类型」 | 二者是 YAML **action kind 字符串**，Python 侧实现类是 `HttpRequestActionExecutor` / `InvokeMcpToolActionExecutor` | `declarative/_workflows/_declarative_builder.py:92-93,539,552`；`_executors_http.py:115,388`；`_executors_mcp.py:157,602` | **两基线都不成立**（命名层级错） |
| F21 | Part3 §10 源码索引 `PART3:1135` | `hosting/agent_framework_hosting/_state.py` 定义 `AgentState`, **`SessionStore`** | `AgentState` 在此（`:75`）✓，但 `SessionStore` 是**从 `agent_framework` 导入**的，定义在 **core `_sessions.py:1927`**。SDD 附录 A:515 已自行更正，两处自相矛盾 | `hosting/agent_framework_hosting/_state.py:33`（import）、`core/agent_framework/_sessions.py:1927` | 两基线都不成立（Aug 也已 import） |
| F22 | Part2 Compaction 全章 fenced 标签 | `_compaction.py` 锚点 `1231:1244`(apply_compaction)、`593:612`(set_excluded)、`1329:1341`(before_run)、`1355:1368`(after_run)、`1451:1487`(ContextWindowCompactionStrategy) | 现 **2052 / 1104 / 2144 / 2192 / 2226**；Aug 是 **1475 / 718 / 1494 / 1561 / 1620** —— 文档 5 个锚点**与两个基线都不匹配** | `core/agent_framework/_compaction.py:2052`、`:1104`、`:2073`、`:2144`、`:2192`、`:2226` | **两基线都不成立** |
| F23 | Part2 §6 `PART2:307-310` | 策略名 `SlidingWindowCompactionStrategy`、`TruncationCompactionStrategy` | **0 命中**（Aug 也 0）。正确名：`SlidingWindowStrategy`、`TruncationStrategy`、`ToolResultCompactionStrategy`、`SelectiveToolCallCompactionStrategy`(`:1313`)、`ContextWindowCompactionStrategy`(`:2226`)、`SummarizationStrategy` | `grep -c SlidingWindowCompactionStrategy _compaction.py` = 0；`_compaction.py:1313` | **两基线都不成立**（且与 Part1 §9.3 自相矛盾） |
| F24 | Part2 §9 `PART2:803-821` | `_harness/_agent.py` 锚 `81:141`（`_assemble_compaction`）、`670:672`（`compaction_strategy=before_compaction` / `require_per_service_call_history_persistence=True`） | 现 **146**、**694/696**；Aug 82、673。漂移 +21 行（Aug 锚基本可用） | `core/agent_framework/_harness/_agent.py:146`、`:694`、`:696` | 8 月成立，现行 +21 行 |
| F25 | Part2 §3.3 `PART2:114-126` | Harness 默认 Provider 顺序里 **Memory 排第 3**（10 项含 Memory） | `_assemble_context_providers` 实际顺序：History → Compaction → Todo → Mode → **FileMemory** → FileAccess → Skills → BackgroundAgents →（opt-in）Shell；**`MemoryContextProvider` 不在默认列表**。（与本档 §2 的另一处列表不一致） | `_harness/_agent.py:146-215`（append 序列） | **两基线都不成立**（内部也不一致） |
| F26 | Part1 §19.1 `PART1:2812-2818` | Progress ledger 字段含 **`task_complete`**、`instruction` | `task_complete` 在 `_magentic.py` **0 命中**；实际 `is_request_satisfied` / `is_in_loop` / `is_progress_being_made` / `next_speaker` / `instruction_or_question`（`MagenticProgressLedger` 字段 313-317）。本档 §19.4.6 的版本是对的 | `orchestrations/_magentic.py:223-240`、`:313-317` | **两基线都不成立** |
| F27 | Part1 §19.4 `PART1:3397` / Part2 §4.2 | `DEFAULT_SKILLS_INSTRUCTION_PROMPT` 在 `_skills.py` 约 **L1789** | 现 **2045**；Aug **1795**。**模板正文 Aug→tip 逐字未变**（diff 无 +/- 命中） | `core/agent_framework/_skills.py:2045` | 8 月成立（Aug 1795），现行 +250 行 |
| F28 | Part1 §19.5 `PART1:3341` | `AgentBasedGroupChatOrchestrator._invoke_agent` 约 **L508–540** | 现 **498**（`async def _invoke_agent(self, ctx)`），helper **510**；Aug 489 且签名是 `_invoke_agent(self)` **无 ctx** —— 签名已变（新增 `ctx` 参数） | `orchestrations/_group_chat.py:498`、`:510` | 锚 8 月成立；**签名已变** |
| F29 | Part1 §20.3 `PART1:3593` | `GroupChatState(round, participants, conversation)` | 实际字段是 **`current_round`**、`participants`、`conversation` | `orchestrations/_group_chat.py:76-88` | **两基线都不成立** |
| F30 | Part1 §17/附录A `PART1:2640,3938-4034` | 把 `ChatAgent` / `AgentThread` / `AgentRunResponse` / `ChatMessage` 当作（旧）现行名并列 `Message`/`AgentState` | core `__init__.py` **不含** `ChatAgent`/`AgentThread`/`AgentRunResponse`（Aug 与 tip 均 0 命中）；现行是 `Agent` + `AgentSession` + `AgentResponse`/`AgentResponseUpdate` | `grep -cE 'AgentThread\|AgentRunResponse\|ChatAgent' core/agent_framework/__init__.py` = 0（两 rev） | **两基线都不成立** |
| F31 | DTS 第 3 幕 `DTS:43`；DTS 第 6 幕 `DTS:94` | Chat Agent 外层是 **`Runner.run`**；存在 **`RunItem`** 类型（"统一 run 产出物"） | core **没有 `Runner` 类**（`^class Runner\b` 0 命中，只有异常 `WorkflowRunnerException`）；`RunItem` 全仓 0 命中。SDD 附录 A:516 已标为跨框架类比 | `core/agent_framework/exceptions.py:251`（`WorkflowRunnerException`）；`_workflows/_runner.py:44`（`RunnerImpl`）；全仓无 `RunItem` | **两基线都不成立** |
| F32 | DTS 第 2 幕 `DTS:30` + 第 7 幕 `DTS:111-119` | `WorkflowRunState` + `WorkflowRunState.IDLE_WITH_PENDING_REQUESTS` | **成立**（先前评审曾怀疑这一族有误）：`class WorkflowRunState(str, Enum)` 在 `_workflows/_events.py:81`，`IDLE_WITH_PENDING_REQUESTS` 出现在 6 个文件 | `core/agent_framework/_workflows/_events.py:81`；`_checkpoint.py`、`_workflow.py`、`_agent.py`、`_workflow_executor.py`、`_functional.py` 各有命中 | 现行成立（列此对照） |
| F33 | Part1 §16.1 / §1.2 | monorepo 包表只列 7 个包（core/openai/foundry/orchestrations/hosting/hosting-responses/foundry_hosting） | 现行 `python/packages/` = **43 个**（新增 8 个 vector store 类；`ag-ui`、`declarative`、`chatkit`、`devui`、`a2a`、`monty`、`hyperlight`、`purview`、`typesafe` 等均未列） | `ls python/packages` = 43 项 | 覆盖不足 |
| F34 | Part1 §1.3 图 2a、§17、§16.1 | `OpenAIChatCompletionClient` 是 OpenAI 包的对外客户端 | 包内**并存**两个客户端，且主推已是 `OpenAIChatClient`；`openai/_chat_client.py` 是本轮改动第二大的 provider 文件（+1817） | `openai/agent_framework_openai/_chat_client.py:4560`、`_chat_completion_client.py:1431` | 现行需改写 |
| F35 | Part1 §17 `PART1:435` | `RawAgent[OptionsCoT]` 抽象，声明抽象 `_run_core()` / `_run_stream_core()` | `_agents.py` **无 `_run_core`/`_run_stream_core`**（0 命中）；`RawAgent.run` 是具体入口（重载 + 内嵌闭包）。`_run_core` 只存在于 `_workflows/_workflow.py:901` | `grep -c '_run_core' _agents.py` = 0；`_agents.py:1221`、`:891` | **两基线都不成立** |
| F36 | Part1 §12.1 `PART1:2462`、Part3 §12 章首 `PART3:995` | ADR-0027：Hosting 包**不含 HTTP Server**（无限定） | ADR-0027-hosting-channels.md 在 tip 存在、结论仍对；但 `foundry_hosting` **确实提供 server host 类**（`ResponsesHostServer`、`InvocationsHostServer`），「无 HTTP server」必须限定为「`hosting` 协议 helper 包不含」 | `docs/decisions/0027-hosting-channels.md`（tip）；`foundry_hosting/_responses.py:773`、`_invocations.py:329` | 结论需限定 |
| F37 | Part2 §4.2 `PART2:153-155` | Redis history key 格式 `{key_prefix}:{session_id}` | **#8236 [BREAKING] 已改为作用域 key**：默认 `key_prefix="chat_messages"`；scoped 模式用 `_storage_key_segment(...)` 组合，旧格式仅作兼容保留 | `redis/agent_framework_redis/_history_provider.py:81`、`:116`、`:215`、`:219-238` | 现行已变 |
| F38 | Part2 Security 章首 `PART2:4232` | `security.py`「约 3000 行，单文件公开面」 | 现 **4888 行**（Aug 3532；Aug→tip diff +3016） | `wc -l core/agent_framework/security.py` = 4888 | 数字过期 |
| F39 | Part1 §11.0.9 `PART1:2165` | 样本路径 `samples/03-workflows/orchestrations/agents/handoff_workflow_as_agent.py`（及 concurrent / magentic 同名） | 该 `agents/` 子目录在 `orchestrations/` 下**不存在**；实际在 `python/samples/03-workflows/agents/`（8 个 workflow_as_agent 样本）。`orchestrations/` 下只有 `handoff_simple.py`/`handoff_autonomous.py`/`handoff_with_tool_approval_checkpoint_resume.py` 等扁平文件 | `git cat-file -e ebcf4db7f:python/samples/03-workflows/orchestrations/agents/handoff_workflow_as_agent.py` MISSING；`python/samples/03-workflows/agents/*_workflow_as_agent.py` 存在 | **两基线都不成立** |
| F40 | Part1 §16.3 `PART1:2605` + `README.md:60-62` | 本地运行 `uv run python examples/mytest/debug_quick.py` | 该文件**不在上游**（tip 无 `python/examples/`），只存在于本地工作树 —— 由垃圾提交 `056a0d4f5` 加入（+176 行）。不能作为「上游可运行」的依据 | `git cat-file -e ebcf4db7f:python/examples/mytest/debug_quick.py` 失败；工作树 `python/examples/mytest/debug_quick.py` 存在 | 本地产物 |
| F41 | DTS:4,5,21 / `README.md:41` / `agent-framework-architecture/README.md:14-19` | 链接 `./decisions/`、`../../docs/agent-doc-template/CROSS_AGENT_CONCEPT_MAP.md`、`../../pi/docs/DESIGN_THINKING_SERIES.md`、`../../agent-framework/docs/ARCHITECTURE*.md` | 目标**全部不可达**：文档目录无 `decisions/`；两个跨仓路径在本仓不存在；上游从未有 `ARCHITECTURE*.md`/`DESIGN_THINKING_SERIES.md`，工作树里的副本又已删除 | `ls docs/maf-agent/docs/decisions` 失败；`git ls-tree -r ebcf4db7f \| grep -iE 'ARCHITECTURE\|DESIGN_THINKING'` = 0；`git status` 显示 ` D docs/ARCHITECTURE*.md` | 链接债（垃圾提交放大） |
| F42 | Part3 §2.3 扩展包 / §2.3 Core 清单 `PART3:419-439` | `FunctionExecutor`、`WorkflowExecutor`、`WorkflowAgent`、`MagenticAgentExecutor`、`AgentApprovalExecutor`、`AgentRequestInfoExecutor`、`A2AExecutor`、`DeclarativeActionExecutor` | **全部仍成立**（见 §4） | `_workflows/_function_executor.py:40`、`_workflow_executor.py:152`、`_agent.py:57`；`orchestrations/_magentic.py:1369`；`_orchestration_request_info.py:107,187`；`a2a/_a2a_executor.py:47`；`declarative/_workflows/__init__.py:20` | 现行成立（列此对照） |

**失效点合计 42 条**：其中 **20 条属「两个基线都不成立」**（必须改正文，重取锚点救不回来）、**13 条是纯行号/数字漂移**（重取锚点即可）、**9 条属覆盖不足 / 限定语缺失 / 链接债 / 本地产物**。

---

## 4. 仍然成立的部分

以下逐条实测于 `ebcf4db7f`，是这套文档最有价值、**不需要重写**的骨架：

**Workflow 引擎骨架（Aug→tip 一字未变，最稳）**
- `RunnerImpl` `_workflows/_runner.py:44`、`run_until_convergence()` **108**、`_run_iteration()` **187**、`create_checkpoint_if_enabled()` **250** —— Aug 基线分别是 44/108/187，**完全一致**。Part3 §3、§12 与 SDD §7.1 的这一族锚点仍可用。
- `DEFAULT_MAX_ITERATIONS = 100`（`_workflows/_const.py:4`），`Workflow(max_iterations=DEFAULT_MAX_ITERATIONS)`（`_workflow.py:327`）；Tool Loop 侧 `DEFAULT_MAX_ITERATIONS = 40`（`_tools.py:108`）。Part1 §0.3「双 Loop」的两个默认值对。
- `WorkflowConvergenceException`（`exceptions.py:263`）、`WorkflowRunnerException`（`:251`）；`State.commit()`（`_workflows/_state.py:106`）；`RunnerContext.has_messages()`（`_runner_context.py:123,372`）；`RequestInfoMixin`（`_request_info_mixin.py:36`）。
- 事件名 `superstep_started` / `superstep_completed` / `group_chat` / `magentic_orchestrator`（`_workflows/_events.py:144-154`）。
- `WorkflowCheckpoint` 字段族（`workflow_name`、`graph_signature_hash`、`checkpoint_id`、`previous_checkpoint_id`、`timestamp`、`messages`、`state`、`pending_request_info_events`、`iteration_count`）= `_checkpoint.py:87-99`；`CheckpointStorage` protocol 的 `save/load/list_checkpoints/delete/get_latest` = `:137-184`；`FileCheckpointStorage` = `:505`。SDD §7.2/§7.4 的类图对得上。
- `WorkflowRunState` + `IDLE_WITH_PENDING_REQUESTS`（`_events.py:81`）—— DTS 第 7 幕的核心论断成立。

**Orchestrations（Aug→tip 几乎没动）**
- `_base_group_chat_orchestrator.py` **600 → 600 行**：`ParticipantRegistry` 仍在 **:86**、`BaseGroupChatOrchestrator(Executor, ABC)` 仍在 **:130** —— Part1 §20.1/§20.2 的两个锚点**精确命中**，这是全仓最准的两条。
- `GroupChatRequestMessage:34`、`GroupChatParticipantMessage:42`；`handle_participant_response:236`、`_append_messages:298`、`_process_participant_response:314`、`_increment_round:334`、`_broadcast_messages_to_participants:411`、`_send_request_to_participant:443`。Part1 §20.2.3/§20.2.4 与 Part3 §12 最小模板的方法名全对。
- `_handoff.py`：`get_handoff_tool_name:130`、`HANDOFF_FUNCTION_RESULT_KEY = "handoff_to":139`、`_AutoHandoffMiddleware:142`、`_AUTONOMOUS_MODE_DEFAULT_PROMPT = "User did not respond. Continue assisting autonomously.":237`、`HandoffAgentUserRequest:199`、`HandoffAgentExecutor:243`、`_prepare_agent_with_handoffs:299`、`_create_handoff_tool:397`（默认 doc `f"Handoff to the {target_id} agent."` @ **:400**）、`_run_agent_and_emit:415`、`_is_handoff_requested:556`、`HandoffBuilder:643`、`add_handoff:791`、`with_autonomous_mode:923`、`build():1038`。**Aug 锚点（132/202/352/486/568/931）全部命中 Aug**，现行需 +40~110 行平移；文案逐字未变。
- `_magentic.py`：7 个 `ORCHESTRATOR_*_PROMPT` 常量在 **110/140/150/171/188/196/247**（Aug 同序）；`MagenticProgressLedger:310`、`MagenticContext:340`（字段 `task`/`chat_history`/`participant_descriptions`/`round_count`/`stall_count`/`reset_count`）、`MagenticResetSignal:808`、`MagenticManagerBase:486`、`StandardMagenticManager:531`、`MagenticPlanReviewRequest:868`、`MagenticOrchestrator:897`、`MagenticAgentExecutor:1369`、`with_plan_review:1565`。Aug→tip 的 diff 只改了 markdown fence 解析（换用 `extract_markdown_fence_bodies`）与新增 `DEFAULT_WORKFLOW_NAME = "Magentic"`，**prompt 模板正文未改**。Part1 §19.4 逐字引用的 7 段模板**仍与源码一致**。
- `clean_conversation_for_handoff`（`_orchestrator_helpers.py:22`）、`resolve_agent_id`（core `_workflows/_agent_utils.py:12`）、`OrchestrationState`（`_orchestration_state.py:34`）。

**Skills / MCP / Provider 管道**
- `DEFAULT_SKILLS_INSTRUCTION_PROMPT`（`_skills.py:2045`）与 `RESOURCE_INSTRUCTIONS` / `SCRIPT_RUNNER_INSTRUCTIONS` 的**逐字文本 Aug→tip 未变** —— Part2 §4.2/§4.3 与 Part1 §19.7 的引用可直接沿用（只需改行号）。
- `MCPSkillsSource:5332`；`skill://index.json` 约定（`_skills.py:4514,4537,4557`）。
- 渐进披露：`_MCP_PROGRESSIVE_LIST_TOOL_NAME = "list_mcp_tools"`（`_mcp.py:196`）、`use_progressive_disclosure`（`:1112`）、`_progressive_loaded_tool_names`（`:1208`）、`MCPTool.functions`（`:1575`）。
- Session 族：`SessionContext:516`、`ContextProvider:752`、`HistoryProvider:988`、`PerServiceCallHistoryPersistingMiddleware:1587`、`MessageInjectionMiddleware:1435`、`SessionStore:1927`、`FileSessionStore:2004`、`InMemoryHistoryProvider:2219`、`FileHistoryProvider:2304`；`extend_messages:583 / extend_instructions:659 / extend_tools:670 / extend_middleware:687`（`:703-704` 抛 `MiddlewareException("Context providers may only add chat or function middleware.")` —— Part1 §8.3 与 Part2 §2.2 的禁令成立）。
- `_clients.py` **1012 → 1016 行**几乎未变：`BaseChatClient:221`、`STORES_BY_DEFAULT: ClassVar[bool] = False:283`、`_prepare_messages_for_model_call:370`、`_resolve_compaction_overrides:400`、调用点 `514/531/551`。Part1 §4.5 的双轨历史模型与 Part2 §2.3「HTTP 前唯一压缩点」仍成立（注意 `STORES_BY_DEFAULT` 默认是 **False**，文档若被读成 True 需校）。
- Harness：`DEFAULT_HARNESS_INSTRUCTIONS:55`、`create_harness_agent:312`、`_assemble_instructions:73`、`_assemble_compaction:83`、`_assemble_context_providers:146`；`ToolApprovalMiddleware`（`_harness/_tool_approval.py:379`）、`AgentLoopMiddleware`（`_harness/_loop.py:229`）、`BackgroundAgentsProvider.release_session`（`_harness/_background_agents.py:358`）；`RawAgent.open()`（`_agents.py:1100`）、`as_tool(propagate_session=…)`（`_agents.py:666`）、`service_session_state_keys`（`_agents.py:123`）。
- Agent 继承式：**`class Agent(AgentMiddlewareLayer, AgentTelemetryLayer, RawAgent[OptionsCoT], Generic[…])`**（`_agents.py:1999-2004`）与 `class RawAgent(BaseAgent, Generic[…])`（`:891`）、`class BaseAgent(SerializationMixin)`（`:428`）—— Part1 §1.3.0 的 MRO 描述与卷末「源码校准补充」一致，成立。

**Evaluation / Hosting / AG-UI**
- `_evaluation.py` 存在（79 KB）：`ConversationSplitter:79`、`EvalItem:183`、`EvalItemResult:328`、`EvalResults:374`、`Evaluator` protocol `:684`、`keyword_check:1025`、`tool_called_check:1053`、`tool_calls_present:1142`、`tool_call_args_match:1184`、`evaluator:1377/1385`、`LocalEvaluator:1488`、`evaluate_agent:1600`、`evaluate_workflow:1804`；`FoundryEvals`（`foundry/_foundry_evals.py:806`）。Part3 §14 整章**基本无需改**。
- `ExperimentalFeature`（`core/agent_framework/_feature_stage.py:43`）含 `DECLARATIVE_AGENTS:55`、`EVALS:56`、`FIDES:58`、`HARNESS:62` —— 文档引用的三个 flag 都在（文件是 `_feature_stage.py`）。
- Hosting：`AgentState:75`、`WorkflowState:194`；`get_target:120`、`get_or_create_session:164`、`set_session:184`。`hosting-responses/_parsing.py` `responses_to_run:330`、`responses_from_run:357`；`hosting-mcp/_conversion.py` `mcp_to_run:19`、`mcp_from_run:65`，`AgentMCPTool:22`、`WorkflowMCPTool:23`；`hosting-a2a/_adapters.py` `a2a_to_run:177`。Part3 §2/§3/§4 的类与函数名全对（只有 `SessionStore` 的归属错，见 F21）。
- AG-UI 审批状态机 8 态 `PENDING/CLAIMED/EXECUTING/SETTLED/REJECTED/CANCELLED/EXPIRED/INDETERMINATE`（`_approval_lifecycle.py:96-103`）—— SDD §5.1 的 8 态描述**逐条命中**。
- `ResponseStream`（`_types.py:4074`）、`AgentResponse:3560`、`AgentResponseUpdate:3890`；`mcp_server_tool_call` content type（`_types.py` 5 处命中）。
- Provider mixin 家族文档列的 7 个全部存在：`SupportsChatGetResponse`、`SupportsWebSearchTool`、`SupportsShellTool`、`SupportsMCPTool`、`SupportsFileSearchTool`、`SupportsCodeInterpreterTool`、`SupportsImageGenerationTool`（`get_web_search_tool` 见 FoundryChatClient 用例；`get_shell_tool` 在 `tools/…/shell/_tool.py:79`；`ShellEnvironmentProvider` 在 `tools/…/shell/_environment.py`；`LocalShellTool` / `DockerShellTool` 在 `tools/…/shell/__init__.py:12`）。
- COVERAGE §6 列的 7 个回归入口**在 tip 全部存在**（`core/tests/core/test_sessions.py`、`test_harness_agent.py`、`test_harness_background_agents.py`、`workflow/test_runner.py`、`workflow/test_checkpoint.py`、`hosting/tests/hosting/test_state.py`、`ag-ui/tests/ag_ui/test_approval_lifecycle.py`），另 `orchestrations/tests/test_handoff.py`、`core/tests/core/test_harness_memory.py` 也在。Part1 §16.1 引的 `packages/orchestrations/tests/test_handoff.py` 也对。
- `docs/specs/004-python-function-calling-loop.md` 在 tip 存在，SDD §4.3 提到的 coverage gap 追踪项仍是有效的引用对象（本次未复核 gap #6851 是否已关闭 —— **未验证**）。

**.NET 侧（只核对高层论断，未深挖）**
- 「Python / .NET 双实现」成立：`dotnet/src/` 存在，含 `Microsoft.Agents.AI`、`.Abstractions`、`.Workflows`、`.Foundry(.Hosting)`、`.Harness`、`.AGUI`、`.A2A`、`.Mem0`、`.Purview`、`.Hyperlight`、`.Mcp` 等；`dotnet/src` 子项目在 `74a144085 → ebcf4db7f` **无增减**。
- 「AIAgent 是 .NET 基类」成立：`dotnet/src/Microsoft.Agents.AI.Abstractions/AIAgent.cs:38 public abstract partial class AIAgent`。文档若写 **`AFAgent`** 则不成立（tip 全 `dotnet/src` 0 命中 `AFAgent`，`AIAgent` 在 216 个文件命中）。
- .NET 里没有 `ChatAgent` 类型（`grep -rln 'class ChatAgent' dotnet/src` → 0）。
- Part3 附录 B「.NET FAQ」是上游 `docs/FAQS.md` 的转录，tip 仍在；其中示例版本 `0.0.1-nightly-250731.6-alpha` 是**上游原文如此**（FAQS.md:50），但 .NET 已发到 `dotnet-1.28.0`（2026-11-06 tag），不要把该字符串当版本事实。

---

## 5. 建议

### 5.1 必须重写（结论本身错，重取锚点救不回来）

1. **Part1 §6.1–§6.2 + §16.1 + Part2 §10/§11.1 —— Tool Loop 一节整段重写。** 方法名 `_get_response` 不存在（实际 `_get_response_with_function_invocation`，`_tools.py:5685`），局部变量 `prepped_messages`/`fcc_messages` 在两个基线都是 0 命中（实际 `prepared_messages`/`function_call_messages`）。这两段最容易被读者照抄，优先处理（F11、F12）。
2. **Part2 Compaction 全章的 5 个 fenced 锚点全部作废且与两个基线都不匹配**（F22），同时 §6 的 `SlidingWindowCompactionStrategy` / `TruncationCompactionStrategy` 是**不存在的类名**，与 Part1 §9.3 的正确短名自相矛盾（F23）。策略名统一为 `SlidingWindowStrategy / TruncationStrategy / ToolResultCompactionStrategy / SelectiveToolCallCompactionStrategy / ContextWindowCompactionStrategy / SummarizationStrategy`。
3. **Part1 §19.1 的 progress ledger 字段 `task_complete` 删掉**，统一到 `is_request_satisfied / is_in_loop / is_progress_being_made / next_speaker / instruction_or_question`（F26）；**§20.3 的 `GroupChatState(round, …)` 改 `current_round`**（F29）。
4. **Part1 §17/附录 A 的旧名对照表要重画**：`ChatAgent`/`AgentThread`/`AgentRunResponse`/`ChatMessage` 从未出现在 core 导出（两个基线都是 0），把它们标成「其它框架的对应物」而不是「本仓旧名」（F30）；`RawAgent` 的抽象方法 `_run_core/_run_stream_core` 删掉（F35）。
5. **Part3 声明式 §3/§5 重写**：删 `_graph_executors.py`（F18）、`DeclarativeLoader` 类（F19）、把 `HttpRequestAction`/`InvokeMcpTool` 改写成「YAML kind → `HttpRequestActionExecutor`/`InvokeMcpToolActionExecutor`」（F20）。
6. **Part1 §12.2 / Part3 §6 的 `azurefunctions`、`durabletask` 包行删除**，改为「已按 ADR-0032 迁至 `microsoft/agent-framework-durable-extension`」，并把 `docs/features/durable-agents/README.md` 的引用改成 ADR 本体（F14、F15）。
7. **Part3 §7 的 `ToolApprovalIdMap` 删除**，替换为 AG-UI `_approval_lifecycle.py` 的 occurrence/8 态模型（F16）。
8. **DTS 第 3 幕 `Runner.run` 与第 6 幕 `RunItem` 删除或改注**：Python 侧是 `RunnerImpl` / `AgentResponseUpdate` / `ChatResponseUpdate` / `WorkflowEvent`（F31）。
9. **Part2 §3.3 的 Harness Provider 顺序删掉 Memory 槽位**，与 §2 列表合并为唯一一份（F25）。
10. **Part1 §11.0.9 与 §16.3 的样本/运行路径**：`orchestrations/agents/*_workflow_as_agent.py` → `03-workflows/agents/…`（F39）；`examples/mytest/debug_quick.py` 标注为**本地脚本，非上游样本**（F40）。

### 5.2 锚点更新（结论对，只需重取行号；建议整卷把「file:line」改成「file:symbol」）

- `_agents.py`：F1–F6、F7（+75 ~ +295 行）。
- `_tools.py`：F8、F10（类位置 +540 / 方法 +3220）。
- `_sessions.py`：F13（+455 行）。
- `_skills.py`：F27（+250 行）。
- `_group_chat.py`：F28（+9 行，**且签名新增 `ctx` 参数，属于必须改正文**）。
- `_harness/_agent.py`：F24（+21 行）。
- `_handoff.py`：Aug 锚全命中，现行 +40 ~ 110 行平移。
- `_mcp.py`：F17；另注意 `connect(*, reset=False)` 新参数。
- `security.py`：F38（3000 → **4888** 行）。

三卷的行号绝大多数只对 2026-08-05 有效。SDD 附录 A:514 自己已经警告过「固定行号已位移」—— 建议按它自己的建议执行：**把行号锚换成 `file:symbol` 锚**（本文件 §4 已给出现行 symbol→line 对照，可作为一次性替换表）。

### 5.3 建议新增（现行有、文档无）

1. **Vector Store / Embeddings 专章**（Part3 §5 或新卷）：8 个新包（`postgres`/`qdrant`/`duckdb`/`mongodb`/`azure-documentdb`/`oracle`/`sql-server`/`typesafe`）+ `azure-ai-search`/`redis`/`azure-cosmos` 的 vector store 角色 + core `_vectors.py`（`BaseVectorCollection:1183`、`VectorStoreField:187`、`SearchResults:862`）+ 新协议 `SupportsVectorSearch` / `SupportsVectorUpsert` / `SupportsGetEmbeddings`；上游有现成入口 `docs/features/vector-stores-and-embeddings/README.md`（C31）。
2. **Tool Loop 预算与停止语义**：`max_duration_seconds` + 三种互补限制（model round-trips / 累计调用数 / 墙钟）的选型说明（F9、C2）。
3. **MCP v2 与 runtime context**：ADR-0043、ADR-0045 + `#9236/#8589/#9451/#9237` 的生命周期影响，补进 Part2 §1（C20–C23）。
4. **AG-UI 信任边界专章**：4 个 BREAKING（authorization scope、Shared State 隔离、interrupt↔thread id、trust boundaries）+ `ag-ui/_a2ui/` 新目录（C25、C26）—— 这块是文档目前最薄、本轮改动最密的地方。
5. **Foundry hosting「长运行」章**：以 ADR-0035 + ADR-0039-python-foundry-hosting-history-source 为骨架重写 Part3 §5（C27、C28）。
6. **§「本仓已迁出的部分」**：ADR-0032（Durable / Azure Functions）、Lab 隔离（ADR-0040）—— 避免读者继续在 monorepo 里找不存在的东西。
7. **§「本仓比上游落后多少」**：把前言里的 origin/main / tag 落后事实写进 `README.md`，否则「现行」会被误读成今天（本次实测落后 427 commits）。

### 5.4 结构性建议

- 消解三处**文档内部自相矛盾**（同一文档集两说）：`SessionStore` 归属（Part3 §10 vs SDD 附录 A，见 F21）、compaction 策略命名（Part1 §9.3 vs Part2 §6）、Harness provider 顺序（Part2 §3.3 vs §2 vs §8.2）。矛盾比错更伤信任。
- `README.md:41` 与 DTS:21 的 `./decisions/` 链接要么补上 ADR 副本，要么改成指向源码仓 tip 的说明文字；`agent-framework-architecture/README.md:14-19` 的 6 条上游链接应改指本目录 `../docs/`（上游从来没有那些文件）。
- 建议把本文 §4 的 symbol→line 表当作三卷的一次性锚点刷新源，并在每卷卷首声明「本卷锚点基准 = `ebcf4db7f` / python-1.22.0」，避免下次再靠 README 的日期猜基线。
- 若要把文档校准到真正的上游最新（`python-1.26.0` / 2026-11-12 线），先 `git fetch` 后以 `origin/main` 或 `python-1.26.0` 重跑本流程；本次**没有**基于 1.23–1.26 的任何结论（那些提交不在本地 HEAD 的祖先链上）。

### 5.5 明确未做 / 未验证

- 未执行任何 Python 测试（沿用 COVERAGE §6 的结论：依赖不匹配，不能宣称测试通过）。
- `FunctionInvocationContext.parent_service_session_state_keys` 的**确切参数名**未逐字确认（只确认到 `_provider_service_session_state_keys` 辅助函数，`_agents.py:118-123`）—— **未验证**。
- MCP `execution.taskSupport == "required"` → `call_tool_as_task`（Part2 §1.0.5）**未复核**。
- spec 004 的 coverage gap `#6851` 是否已关闭 **未验证**。
- SessionContext `__init__` 的逐字段签名（Part1 §7.2 的完整签名块）**未逐字段核对**；只确认了字段集合与四个 `extend_*` 的现行位置（`_sessions.py:583/659/670/687`）。
- .NET 侧仅核对高层论断（AIAgent、目录集合、FAQS、durable 外迁），未深挖 API。
