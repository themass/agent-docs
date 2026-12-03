# GenericAgent：自我进化与 L0–L4 记忆（速读 + 例子）

> 若 `DESIGN_DOCUMENT.md` 太长、顺序绕，**先读本文**；细节再回主文档 §2.3 / §5 / §4.7。  
> 全文运行时 Prompt 原文见 [RUNTIME_PROMPT_AND_MEMORY_ZH.md](./RUNTIME_PROMPT_AND_MEMORY_ZH.md)；新旧对照见 [CHANGES_2026-12.md](./CHANGES_2026-12.md)。  
> 校准基线：源码 tip `e40f741`（检查日期 2026-12-03）。

---

## 1. 一句话

GenericAgent **不预装 Skill**，只靠 9 个原子工具干活；**跑通并验证**的经验，用 `file_patch` 写进 `memory/` 里的文本文件，下次对话自动带上索引，Agent 就「越用越聪明」——这叫**自我进化**（改的是记忆文件，不是模型权重）。

现行 L0 把门槛说得更狠：**记忆只用来补未来的「信息差」**——写之前先过「未来预测四问」，构想不出未来触发场景、或届时低成本就能重建的，**直接跳过**（原文：「不是什么垃圾都需要记忆！」）。

---

## 2. 为什么文档难懂？

| 现象 | 原因 |
|------|------|
| L0–L4 讲了好几遍 | 分散在 §2.3（原理）、§4.5（指针）、§4.7（Prompt）、§5（实现）、§11（数据流） |
| Task I/O 插在记忆前面 | §2.2 很长，容易以为和 L1–L4 是一回事（其实是**两套东西**） |
| 架构图在前、故事在后 | §3–§4 偏实现，§2.3.2 例子埋得深 |

**建议阅读顺序（只关心记忆与进化）**：

1. 本文（例子）
2. `DESIGN_DOCUMENT.md` §2.3.0 → §2.3.2
3. §4.7（记忆怎么进 Prompt）
4. §5（压缩与 `start_long_term_update`）
5. 需要多 Agent 时再读 §2.2、§6

---

## 3. 两套「记忆」别混了

| | **Working 工作记忆** | **L0–L4 长期记忆** |
|---|---------------------|-------------------|
| 存在哪 | 内存 `key_info` / `history_info` | 磁盘 `memory/` 下文本 |
| 活多久 | **当前这一次任务** | **跨会话永久** |
| 谁看 | 每轮自动塞进 Prompt 锚点 | **L1** 开头注入 + 每 15 轮 `<global_memory>` 重注入；L3 按需 `file_read` |
| 例子 | 「第 3 步正在装 bun」 | 「gbrain 安装要先装 bun」 |

| | **Task I/O `temp/任务名/`** | **L0–L4 `memory/`** |
|---|---------------------------|---------------------|
| 目的 | 主 Agent ↔ **子进程**传话 | **下次任务**更聪明 |
| 生命周期 | 单次子任务，可删 | 长期保留 |
| 例子 | `input.txt` / `output.txt` | `global_mem_insight.txt` |

---

## 4. L0–L4：图书馆类比 + 文件

```
memory/
├── memory_management_sop.md      ← L0 编目规范（怎么写记忆；现行 64 行，已全文重写）
├── global_mem_insight.txt        ← L1 索引牌（≤30 行 / <1k tokens；不进 git）
├── global_mem.txt                ← L2 环境事实（统一单文件 <30KB；不进 git）
├── *_sop.md / *.py               ← L3 任务 SOP 与工具库（仓库现有 27 份 .md）
└── L4_raw_sessions/              ← L4 旧对话压缩档案（compress_session.py 生成）
```

| 层 | 记什么 | 不记什么 | 硬约束（现行 L0） |
|----|--------|----------|-------------------|
| **L0** | 规则本身（元 SOP） | 业务步骤 | — |
| **L1** | **一行指针**（优先靠文件改名索引） | 安装命令全文、参数值（IP/端口/凭证） | ≤30 行、<1k tokens；RULES 单条 ≤10 字、单条目 ≤20 字节；运行时 >6000 字符强制先整理 |
| **L2** | `OpenRouter key 在 ~/.hermes/.env` | 未验证猜测、今天日期 | 统一单文件 <30KB；过大主题另存文件、L2 只留路径 |
| **L3** | 「先 `bun install` 再…」的**缺口与坑**（不是教程） | 泛泛常识、排查经过 | 同场景单份：通常 ≤50 行/3KB，硬上限 100 行/10KB |
| **L4** | 「2026-05-01 会话：讨论了…」摘要 | 一般不手改 | 压缩后 <4.5KB 的会话直接跳过 |

**定层规则变了**：不按「重要程度」升层，按**使用范围**——仅单场景复用→L3；跨任务共用→L2；跨 >10 场景通用→L1；其余一律丢弃。

**铁律（L0）**：**No Execution, No Memory** —— 没经工具验证成功的，不准写入 L1–L3。配套两道**运行时**硬闸（不是文档约定）：

1. `file_write` 命中 `global_mem_insight.txt` 被引擎**直接拒绝**（L1 只能 `file_patch`）——`ga.py:402-403`。
2. L0 明令**严禁写入臆想规定或防御仪式**（如「不准删除/需要备份/比对 sha」），并**禁留归档副本**（`_archive/`、`.bak`、`_old` 一律不建）。

---

## 5. 完整例子：第一次安装 gbrain

### 场景

用户在 TUI 说：「帮我在本机安装 gbrain。」

### 时间线

```text
【第 1 次对话 — 还没进化】

用户: 安装 gbrain
  ↓
System Prompt 里只有 L1 索引（可能没有 gbrain 相关行）
  ↓
Agent: code_run("npm install -g gbrain")  → 失败
Agent: file_read README…                  → 发现需要 bun
Agent: code_run("bun install")            → 成功
Agent: code_run("…启动命令…")              → 成功
  ↓
Working: key_info 记下「bun 已装、启动命令是 xxx」  ← 仅本次任务
  ↓
Agent 调用工具: start_long_term_update
  ↓ （护栏：current_turn < 10 会被拒绝——短任务不结算）
  1) 工具结果自动附上 L0 全文 → 先过「未来预测四问」
     （场景预测 / 查询期望 / 成分拆解 / 范围定层；过不了就跳过）
  2) 新建 L3: memory/gbrain_install_sop.md（只写未来重做时的缺口与坑，非教程）
  3) file_patch L2: 加一节「gbrain 依赖 bun，路径 …」（跨任务共用才进 L2）
  4) L1: 优先给文件起个贴近未来触发词的名字（gbrain_install_sop 本身就够）；
     99% 不加括号触发词，现有索引能定位就不动 L1

【一周后 — 已进化】

用户: 再装一台机器上的 gbrain
  ↓
每次对话开头 System 已带 L1 索引；每 15 轮还会 <global_memory> 整段重注入
  ↓
Agent: file_read memory/gbrain_install_sop.md
  ↓
直接按 SOP 执行，跳过上周的试错
```

> 旧版例子把 L1 写成 `gbrain_install_sop(gbrain安装)`。**按现行 L0 这个括号不合格**——文件名与触发词已字面相关。现行规则是「优先改名，99% 禁加括号」，括号只在同时满足「未来出现该词**每次**都必查此文件」且「两者字面无关」时才准用（正例 `tmwebdriver_sop(cookie)`、`game_download(百度网盘)`）。

### 各层在例子里的对应

| 步骤 | 层级 |
|------|------|
| 「正在试 npm」 | Working |
| `start_long_term_update` 读 L0（未来预测四问） | L0 |
| L1 索引（优先靠文件名，不加括号） | L1 |
| L2 写 bun 路径、配置位置 | L2 |
| L3 写安装 SOP 正文（缺口与坑） | L3 |
| 旧对话日志压缩进档案 | L4（后台 scheduler，不阻塞用户） |

若安装**从未**跑通任何命令，按 L0 **不得**写 L2/L3，最多留在 Working，关会话就没了。

---

## 6. 「进化」闭环（现行 5 步）

```mermaid
flowchart LR
    A[用户任务] --> B[ReAct + 9 工具]
    B --> C{工具成功?}
    C -->|否| D[Working 或丢弃]
    C -->|是| E[start_long_term_update<br/>turn<10 直接拒绝]
    E --> F[读 L0：未来预测四问]
    F -->|过不了| X[跳过，不写]
    F -->|过| G[融入旧条目：合并重复<br/>压缩冗述，禁无脑追加]
    G --> H[索引按需同步<br/>非必要不加触发词]
    H --> I[下次 Prompt 带 L1<br/>+ 每15轮重注入]
    I --> B
```

与旧版闭环的关键差异：`F→G` 不再是「按决策树分类后新建」，而是**先筛后写、写必融入**——新条目要吞并旧条目（「真归纳，越写越短」：写完反而变长且未吞并旧条，说明仍在记流水账）；工具返回还带收尾约束「完成或跳过后，仍须向用户报告原任务结果」。

---

## 7. Prompt 里到底带了什么？（例子）

**每次新开对话，模型大致看到：**

```text
[System]
  assets/sys_prompt.txt          # 角色：必须用工具，禁止空谈
  Today: 2026-12-03
  get_global_memory()            # ← cwd 行 + 固定结构(assets) + L1 全文（不是 L3 全文）
  [Peer] 多会话提示（仅主会话；--reflect/--subagent 关闭）
  工具 JSON …

[User 每轮]
  用户任务 / 工具结果
  ### [WORKING MEMORY]           # ← 仅当前任务
  <history>…</history>           # 奇数轮刷新；超过 30 条时更早折成（N turns）
  <key_info>第 2 步 bun 已装好</key_info>
  turn % 15 == 0 时：<global_memory>{L1 全文}</global_memory>
```

**L3 全文不会自动塞进来**，除非 L1 里有指针，Agent 自己 `file_read`。

**写记忆的运行时闸门**（都在 `ga.py`）：

| 闸门 | 行为 | 位置 |
|------|------|------|
| `file_write` → L1 | 直接返回 error：`L1 must be patched carefully, no whole write!` | `:402-403` |
| `start_long_term_update` 且 `turn < 10` | 拒绝：`only used after completing a long turn task!` | `:525` |
| L1 > 6000 字符 | 工具结果追加：按 L0 + cleanup SOP 先整理 | `:524` |

---

## 8. 其它核心概念（小例子）

### 8.1 九工具 ReAct 一轮

```text
用户: 查 github.com 某 repo 的 star 数

[Agent 思考 + <summary>准备打开网页</summary>]
<tool_use>{"name":"web_scan","arguments":{"url":"https://github.com/..."}}</tool_use>

[tool_result] HTML 摘要…

[Agent] <summary>star 约 12k</summary>
回答用户
```

Loop 在 `agent_runner_loop` 里重复「想 → 调工具 → 看结果」，直到不再调工具或 `ask_user`。

### 8.2 三种运行模式

| 模式 | 例子 |
|------|------|
| **Interactive** | 你在 TUI 里聊一句「帮我写脚本」 |
| **Task I/O** | 主 Agent 执行 `python agentmain.py --task explore_repo`，子进程写 `temp/explore_repo/output.txt` |
| **Reflect** | `agentmain --reflect <script>` 加载监控脚本；如 `reflect/scheduler.py` 每 **120 秒** `check()` 一次（L4 归档借它每 12h 触发），团队 worker 用 `reflect/agent_team_worker.py` |

> 旧文写「每 60 秒跑 `reflect/bbs.py` 的 `check()`」——**`bbs.py` 在仓库里不存在**（基线与 tip 都没有），节拍也不是 60 秒（`reflect/scheduler.py:11` `INTERVAL = 120`）。

### 8.3 Session 压缩 vs 记忆压缩（易混）

| | 对话压缩 §7 | 记忆压缩 §5 |
|---|------------|------------|
| 裁什么 | `backend.history` 聊天太长 | L1 行数、L4 归档、Working 折叠 |
| 目的 | 单会话不超 token | 跨会话索引不爆、旧对话可检索 |

---

## 9. 回主文档查什么

| 你想搞懂… | 去主文档 |
|-----------|----------|
| Task I/O 文件协议 | §2.2 |
| L0–L4 表与动机 | §2.3.0–2.3.3 |
| C4 / 类图 | §3 |
| Loop 状态机 | §4.1 |
| Prompt 拼装全文 | §4.7 + [RUNTIME_PROMPT_AND_MEMORY_ZH.md](./RUNTIME_PROMPT_AND_MEMORY_ZH.md) |
| L1 同步规则、L4 定时任务 | §5 |
| Supervisor / Hub | §6（**引擎侧 Plan 模式已删除**，见 CHANGES #1） |

---

## 10. 自检：我真的懂了没有？

1. L1 里能写「先 cd 再 npm install」吗？ → **不能**，只能写指针/关键词；括号触发词 99% 禁用，优先改文件名。  
2. 子任务 `temp/foo/output.txt` 算 L3 吗？ → **不算**，那是 Task I/O。  
3. 进化改的是模型权重吗？ → **不是**，改 `memory/*.txt`。  
4. L3 每次对话都会进 Prompt 吗？ → **不会**，靠 L1 触发再 `file_read`。  
5. 「今天用户心情不错」能进记忆吗？ → **不能**——易变状态 + 构想不出未来触发场景，四问第一关就过不了。  
6. 想把旧 SOP 改名留个 `.bak` 保底？ → **不能**，L0 禁留归档副本；错误内容直接删（「果断遗忘」）。
