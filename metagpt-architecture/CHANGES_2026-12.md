# MetaGPT 文档核查与版本对照

- **源码 checkout**: `11cdf466`（2026-01-21，`git describe` = `v0.8.2-1427-g11cdf466`，即 v0.8.2+1427）
- **文档成文**: 2026-09-24（docs 仓提交 `ea131754` "sync docs"；分卷自署版本 1.0 / 2026-09-09）
- **检查日期**: 2026-12-03
- **核查方式**: 只读。未 `git fetch`、未 `checkout`、未修改源码仓、未清理脏状态。证据一律以**工作树里的 `MetaGPT/metagpt/` 现有内容**为准，行号为本次实测行号。

---

## 1. 重要说明：源码 checkout 早于文档，无成文后漂移

本项目与 `crewai-architecture` / `deeptutor-architecture` 那类「文档成文后源码继续移动」的情形**相反**：

| 事实 | 数据 | 证据 |
|------|------|------|
| 源码 HEAD 日期 | **2026-01-21** | `git log -1` → `11cdf466d042aece04fc6cfd13b28e1a70341b1f 2026-01-21 18:12:32 +0800` |
| 文档成文日期 | **2026-09-24** | docs 仓 `git log -1 -- metagpt-architecture/` → `ea131754 2026-09-24 18:59:12 +0800 sync docs` |
| 文档成文后源码是否移动 | **否** | `git reflog` 只有一条：`11cdf466 HEAD@{2026-04-07 15:21:16}: clone: from https://github.com/FoundationAgents/MetaGPT`；`.git/refs/heads/main` mtime = 2026-04-07 |

**推论（决定了本文的形态）**：

1. **不存在「成文后漂移」**，因此没有「文档当年正确、现在过期」这一类结论可给。文档写于 2026-09，但它所依据的源码与今天工作树里的是同一份（clone 于 2026-04-07，HEAD 之后从未移动）。
2. 因此第 3 节的性质等价于 **grok-build 那种「论断在当年是否真的成立」**：所有成立/不成立都是**对现行 checkout 的静态事实判定**，与版本时间窗无关。换句话说，第 3 节里判为「不成立」的条目，**成文当天就已经是错的**，不是后来失效。
3. 文档正文里「版本: 1.0（2026-09-09）」之类的自署日期，实际描述的是 2026-01-21 的代码状态。

**源码仓脏状态（历史遗留，非本次造成，未处理）**：`MetaGPT/` 有 **100 个脏文件** = 93 删除 + 4 修改 + 3 未跟踪。

- 83 个删除在 `docs/` 下（但 `docs/.well-known/skills.yaml` 等仍在，`learn/skill_loader.py:70` 的默认路径仍可解析）；
- **另有 10 个删除在 `metagpt/provider/` 下**（见 §3.3-M，会影响「provider 支持多厂商」的运行时可见性）；
- 4 个修改：`config/config2.yaml`、`metagpt/provider/__init__.py`、`requirements.txt`、`setup.py`（后三者是把 Python 上限放到 `<3.13` 并裁掉本地不用的 provider 入口，属本地 demo 适配）；
- 3 个未跟踪：`examples/run_software_company_demo.sh`、`examples/software_company_team_demo.py`、`requirements-demo-py312.txt`。

---

## 2. 源码落后情况（可判定程度）

**结论：本次可判定，且判定为「不落后」。** 这与「无远程 tracking ref 所以无法判断」的常见情形不同——本仓有完整的 `origin/*` refs，且有**今天**的 `FETCH_HEAD`。

| 判据 | 实测 | 说明 |
|------|------|------|
| 远程 | `origin https://github.com/FoundationAgents/MetaGPT` | 单一上游 |
| `HEAD` vs `origin/main` | `git rev-list --left-right --count HEAD...origin/main` → **`0  0`** | 与本地缓存的上游 main 完全一致 |
| **`.git/FETCH_HEAD` mtime** | **2026-12-03 12:54**（今天） | 今天有人 fetch 过 |
| `FETCH_HEAD` 内容 | 首行 `11cdf466… branch 'main' of https://github.com/FoundationAgents/MetaGPT`；共 28 条 refs | 今天 fetch 到的**上游 main tip 就等于本地 HEAD** |
| 最新 tag | `v0.8.2`（tag 对象日期 2025-03-03）；其后 `v0.8.1`(2024-04-22)、`v0.8.0`、`v0.7.x` | 本地 tag 列表里**没有 v0.8.3 及以后** |
| HEAD 相对最新 tag | `v0.8.2-1427-g11cdf466`（领先 v0.8.2 共 1427 个提交） | 已在 tag 之后很远的开发线上 |
| 上游提交节奏 | HEAD 前 12 个月内 166 个提交；HEAD 之后（截至 2026-12-03 12:54 的 fetch）**0 个** | 上游处于低频/停滞状态 |
| `setup.py version` | `1.0.0`（`setup.py:100`） | 与 git tag 体系脱钩，不能用来判断新旧 |

**判定边界（诚实标注）**：

- 「不落后」的证据强度 = **2026-12-03 12:54 的那次 fetch**。本次核查未重新 fetch，所以 12:54 之后上游是否又动了，属于**未验证**。
- 「落后上游多久」这个问句在本项目**不适用**：落后量 = 0。真正要记住的是**上游最后一次动是 2026-01-21**，最后一次发版是 2025-03-03（v0.8.2）。
- 没有 `upstream` 之外的 fork remote，因此也无法对照第三方分支——不在本次范围内。

---

## 3. 文档论断核查表

判定分三类：**成立** / **不成立**（成文当天即错，或路径、名称错）/ **未验证**。
`file:line` 均为 `MetaGPT/` 下的现行工作树路径与实测行号。

| # | 文档位置 + 章节 | 说法 | 结论 | 源码证据 |
|---|---|---|---|---|
| 1 | ARCHITECTURE §5「Team.run 外层公司循环」；§0.1 心智模型 | `Team.run(n_round)`：有 `idea` 先 `run_project` → `while n_round>0`：`env.is_idle` 则 break → `n_round--` → `_check_balance()` → `await env.run()` → 收尾 `env.archive(auto_archive)`，返回 `env.history` | **成立** | `metagpt/team.py:122-139`（`@serialize_decorator` 122；`is_idle` break 129-131；`_check_balance()` 133；`await self.env.run()` 134；`archive` 137；`return self.env.history` 138） |
| 2 | ARCHITECTURE §4.6「CostManager」 | `invest` 设 `max_budget`；每轮 `_check_balance()` 超支抛 `NoMoneyException` | **成立** | `metagpt/team.py:92-96`（`self.cost_manager.max_budget = investment`）、`98-100`（`raise NoMoneyException`）；异常类 `metagpt/utils/common.py:323`；预算对象挂在 `Context`：`metagpt/context.py:66` |
| 3 | TEAMLEADER §A.2；ARCHITECTURE §5 图 | 首条用户需求是 `Message(content=idea)`，`cause_by` 空 → 被校验填成 `UserRequirement`，`send_to` 默认 `{<all>}` | **成立** | `metagpt/team.py:102-107`；`metagpt/schema.py:266-269`（`check_cause_by` → `import_class("UserRequirement", …)`）；默认 `send_to` `schema.py:241`；`MESSAGE_ROUTE_TO_ALL = "<all>"` `metagpt/const.py:81` |
| 4 | ARCHITECTURE 内嵌 §3「代码切换逻辑」；CLASS_DIAGRAM 多处 | `Team` 用 `use_mgx=True/False` 切换 `MGXEnv` / `Environment`，默认 `True` | **成立** | `metagpt/team.py:43`（`use_mgx: bool = Field(default=True)`）、`48-51`（`else: self.env = MGXEnv(context=ctx)`） |
| 5 | ARCHITECTURE §5「**关键**：一轮 `env.run()` = 并行执行所有非 idle Role」 | `env.run(k=1)` 对所有非 idle Role 建 future 并 `asyncio.gather` | **成立** | `metagpt/environment/base_env.py:197-211`（`for role in self.roles.values(): if role.is_idle: continue` → `await asyncio.gather(*futures)`） |
| 6 | ARCHITECTURE 内嵌 §1「类继承关系」+ §5 Mermaid；**CLASS_DIAGRAM §2.1 标题「注意：MGX 不继承经典 Environment」**；ARCHITECTURE §3.2 类图却写 `Environment <|-- MGXEnv` | `Environment` 与 `MGXEnv` **平级**，都直接继承 `ExtEnv`，**不是** `MGXEnv` 继承 `Environment` | **不成立** | `metagpt/environment/mgx/mgx_env.py:11` → **`class MGXEnv(Environment, SerializationMixin):`**；`metagpt/environment/base_env.py:124` → `class Environment(ExtEnv)`；`base_env.py:53` → `class ExtEnv(BaseEnvironment, BaseModel)`。即继承链是 `ExtEnv → Environment → MGXEnv`，**单链而非平级**。`MGXEnv._publish_message` 里 `return super().publish_message(message, peekable)`（`mgx_env.py:22`）调到的正是 `base_env.py:175` 的 `Environment.publish_message`。两份文档在此互相矛盾（§3.2 类图对、CLASS_DIAGRAM §2.1 错），图解 JSON 也带同一错句（见 §3.3-D） |
| 7 | TEAMLEADER §A.3；CLASS_DIAGRAM §4.2；ARCHITECTURE §4.2「MGXEnv 增强」 | `MGXEnv.publish_message` 让 Leader 接管：常规消息走 `else` 分支 `message.send_to.add(tl.name)`；`publicer == tl.profile` 才真正下发；`user_defined_recipient` 走直连；`send_to == {"no one"}` 直接丢弃 | **成立** | `metagpt/environment/mgx/mgx_env.py:24-62`（四分支依次 27 `user_defined_recipient`、39 `sent_from in direct_chat_roles`、48 `publicer == tl.profile`（49-51 `return True` 跳过 dummy）、56-58 `else: message.send_to.add(tl.name)`）；`tl = self.get_role(TEAMLEADER_NAME)` 在 28 |
| 8 | PLAN_MODE §3.1；TEAMLEADER §A.3 / B.2；CLASS_DIAGRAM §4.2 | 公开聊天默认给所有消息加 `<all>`；MGX 把消息改写成 `[Message] from X to Y: …` 的 content 前缀 | **成立** | `mgx_env.py:8-9`（`is_public_chat: bool = True`）、`18-22`（`message.send_to.add(MESSAGE_ROUTE_TO_ALL)`）；前缀改写 `mgx_env.py:73-90`，字面量在 `:88`；`send_to` 显示规则注释在 `:82-83` |
| 9 | PLAN_MODE §3.2「全局 Message：`env.history`」 | 框架里**没有** `global_memory` 对象；唯一按时间追加、全队共用的一份是 `Environment.history`；MGX 下仍是继承来的这份；它**不进** `_think`；`Team.run()` 返回的就是它 | **成立** | 字段 `metagpt/environment/base_env.py:134`（`history: Memory = Field(default_factory=Memory)  # For debug`）；`grep -rn "global_memory" metagpt/` **0 命中**；读取方只有 `team.py:138`；`_think` 侧取的是 `self.rc.memory.get(self.memory_k)`（`metagpt/roles/di/role_zero.py:241`） |
| 10 | PLAN_MODE §3.2 表格「每次 publish 都 `history.add`」+ §3.3 速查「每条 publish +1」 | 每次 publish 在全局 history 里**只追加一条** | **不成立**（MGX 路径实际 **+2**） | 一次 `MGXEnv.publish_message` 走两遍追加：`mgx_env.py:22` → `base_env.py:193`（加改写后的副本）+ `mgx_env.py:60`（加原对象）。`Memory.add` 的去重是整对象比较（`metagpt/memory/memory.py:29-32` `if message in self.storage: return`），两份 `content` 不同（副本带 `[Message] from …` 前缀）→ **两条都留下**。结论：MGX 下 history 是「每 publish 两条」，用它复盘/计数会双倍；经典 `Environment`（`use_mgx=False`）路径仍是 +1 |
| 11 | ARCHITECTURE 内嵌 §2「MGXEnv（新）… 存储：**事件队列 + 订阅 watch 标签机制（pub/sub）**；每条消息带元数据 `sender, receiver, tags, timestamp, msg_id`；按 tag **定向投递**、不再全量广播；**预留接入外部 broker（Redis / WebSocket）**，目标支持分布式跨进程/跨机器」 | MGX 的底层通信是「标签订阅 + 定向投递 + 外部 broker」 | **不成立** | `Message` 字段只有 `id/content/instruct_content/role/cause_by/sent_from/send_to/metadata`（`metagpt/schema.py:233-242`）——**无 `tags`、无 `timestamp`**；`id` 是 uuid（`schema.py:234,244-247`）勉强对应 `msg_id`。投递仍走老机制：`base_env.py:187-189`（`for role, addrs in self.member_addrs.items(): if is_send_to(message, addrs): role.put_message(message)`）+ `metagpt/utils/common.py:423-432`（`is_send_to`：`MESSAGE_ROUTE_TO_ALL in send_to` 即命中）。MGX 反而**更广播**（`is_public_chat` 一律加 `<all>`）。`grep -rni "websocket\|broker\|rabbit\|kafka" metagpt/environment/` **0 命中**；`redis` 在 `metagpt/` 只出现于 `config2.py`/`const.py`/`memory/brain_memory.py`/`utils/redis.py`/`configs/redis_config.py`/`utils/tree.py`，**均不在 `environment/`**。该段其余部分（「开源版仍是单机内存队列、分布式没打通」）方向正确，但机制描述是错的；此段整体是外部问答粘贴文本（`:262-264` 残留「豆包 / 你的 AI 助手，助力每日工作学习」），不是源码走读结论 |
| 12 | ARCHITECTURE §4.3；PLAN_MODE §3.1；CLASS_DIAGRAM §4.2 唤醒表 | `_observe` 的过滤式是 `cause_by ∈ rc.watch` **或** `self.name ∈ msg.send_to`；`observe_all_msg_from_buffer=True` 时 buffer 全量入 memory（「听说过」但未必 react） | **成立** | `metagpt/roles/role.py:410-412`（列表推导就是这两个条件）；`role.py:413-417`（`if self.observe_all_msg_from_buffer: memory.add_batch(news) else: add_batch(self.rc.news)`）；开关定义 `metagpt/roles/di/role_zero.py:94`（`= True`） |
| 13 | PLAN_MODE §3.1 括号「（默认组员 **watch 空** → 只靠点名）」 | 默认 MGX 五人组的 `rc.watch` 都是空集 | **不成立**（Architect 例外） | `ProductManager` 的 `_watch([UserRequirement, PrepareDocuments])` 确实只在 `use_fixed_sop` 分支里：`metagpt/roles/product_manager.py:43-46`；`Engineer2` / `DataAnalyst` / `TeamLeader` 全文无 `_watch`。但 **`Architect` 无条件 `_watch({WritePRD})`**：`metagpt/roles/architect.py:52`（该行不在任何 `use_fixed_sop` 守卫内；`:46` 的 NOTE 只覆盖 `enable_memory`/`set_actions`）。因此默认组队里 Bob 的 `watch = {WritePRD}`。默认链不触发的真实原因是 **PM 在 RoleZero 模式下产出 `cause_by=RunCommand`（不是 `WritePRD`）**（`role_zero.py:295-301`），而非「watch 空」。CLASS_DIAGRAM §2.2.5 的「容易踩坑 1」把这一点讲对了，与 PLAN_MODE 这句自相矛盾 |
| 14 | ARCHITECTURE §6.1「Role.run() 流程」；§4.4 状态图 | `Role.run()`：`with_message` 灌信 → `_observe()` 无 news 则 return（idle）→ `react()` → `set_todo(None)` → `publish_message(rsp)`；`is_idle = not news and not todo and msg_buffer.empty()` | **成立** | `metagpt/roles/role.py:529-556`（`if not await self._observe(): return` 543-545；`rsp = await self.react()` 547；`self.set_todo(None)` 550；`self.publish_message(rsp)` 552）；`role.py:557-559`（`is_idle` 三条件） |
| 15 | HOOKS §1 对照表 + §3.2「生命周期装饰器」+「**没有**全局 Middleware 链 / 统一 `on_message` 注册 API」 | MetaGPT 主仓没有统一 Hook/Middleware 框架；只有 `Role.run` 上的 `role_raise_decorator` 与 `Team.run` 上的 `serialize_decorator`，且都在 `utils/common.py` | **成立** | `metagpt/roles/role.py:529`（`@role_raise_decorator` 紧邻 `async def run`）、`metagpt/team.py:122`（`@serialize_decorator`）；定义 `metagpt/utils/common.py:675-688`（异常/KeyboardInterrupt → `self.serialize()`）、`689-712`（`self.rc.memory.delete(self.latest_observed_msg)` 后重抛）；`grep -rni "middleware" metagpt/` **0 命中**；`grep -rni "hook" metagpt/` 只命中 `utils/custom_decoder.py` 的 json `object_hook`（无关）。`_think`/`_act`/`Action.run` 上确无 before/after 列表 |
| 16 | ARCHITECTURE §6.2 `_think()` 选 Action 表；REACT §2/§3；§4.5「产出 `AIMessage(cause_by=self)`」 | 经典 `_think`：单 Action → `state=0`；`BY_ORDER` → `state++`；`REACT` → `STATE_TEMPLATE` + `llm.aask` 回**状态编号**（`-1` 收尾）；`_act` → `todo.run(rc.history)` → 包成 `AIMessage(cause_by=self.rc.todo, sent_from=self)` | **成立** | `metagpt/roles/role.py:340-378`（单 Action 342-345；recovered 347-350；`BY_ORDER` 353-357；`STATE_TEMPLATE` 拼装 359-365；`extract_state_value_from_output` 366-367；`-1` 判定 371-374）；模板 `role.py:54`；`_act` `role.py:381-397`（`AIMessage(content=…, instruct_content=…, cause_by=self.rc.todo, sent_from=self)` 384-389）；`_react` 循环 `role.py:454-471`（`while actions_taken < self.rc.max_react_loop` 461） |
| 17 | ARCHITECTURE §3.3 RoleReactMode 表 + §4.4 表 | 三模式 `by_order` / `react` / `plan_and_act`；`react()` 按模式分派到 `_react()` 或 `_plan_and_act()` | **成立** | `metagpt/roles/role.py:82-86`（`REACT/BY_ORDER/PLAN_AND_ACT`）；`role.py:512-523`（514 分派 `_react`、516 分派 `_plan_and_act`、518 否则 `ValueError`、519 收尾 `_set_state(-1)`）；`_plan_and_act` `role.py:472-496` |
| 18 | ARCHITECTURE §6.3；PLAN_MODE §4.5；CLASS_DIAGRAM §3.2 | RoleZero 固定 `react_mode="react"`、`max_react_loop=50`（TeamLeader 3）、`observe_all_msg_from_buffer=True`、`memory_k=200`、`set_actions([RunCommand])`、`set_plan_and_tool` 里另建 `Planner` | **成立** | `metagpt/roles/di/role_zero.py:55`（`class RoleZero(Role)`）、`70`（`react_mode: Literal["react"]`）、`71`（`max_react_loop: int = 50`）、`94`、`97`（`memory_k = 200`）、`105`（`assert self.react_mode == "react"`）、`111`（`self.set_actions([RunCommand])`）、`115`（`self.planner = Planner(goal="", working_memory=self.rc.working_memory, auto_run=True)`）；`metagpt/roles/di/team_leader.py:29`（`max_react_loop: int = 3`）；`metagpt/roles/di/engineer2.py:55`（`max_react_loop: int = 40`，文档未列，属补充）；配置侧默认 `metagpt/configs/role_zero_config.py:9`（`memory_k default=200`） |
| 19 | PLAN_MODE §4.5.2；TEAMLEADER §B.2；REACT §4 | RoleZero `_react` 先 `_quick_think` 短路（只在 `rc.news[-1].cause_by == UserRequirement` 时才分类；类别 `QUICK`/`SEARCH`/`TASK`/`AMBIGUOUS`；命中 QUICK 直接回，不进入正式 think-act 环）；正式环内每轮再 `_observe()` | **成立** | `role_zero.py:303-336`（`_set_state(0)` 305；`quick_rsp, _ = await self._quick_think()` 308；`if quick_rsp: return quick_rsp` 309-310；循环内 `await self._observe()` 317）；`role_zero.py:342-360`（`if self.rc.news[-1].cause_by != any_to_str(UserRequirement): return rsp_msg, ""` 345-347；`"QUICK" in intent_result or "AMBIGUOUS"` 356）；四类标签见 prompt `metagpt/prompts/di/role_zero.py:148,156,160,163,181`。另有文档未提的 `max_react_loop>=10` 时向人类确认续跑的分支（`role_zero.py:328-335`） |
| 20 | ARCHITECTURE §4.5 / §6.3；PLAN_MODE §4.5.3-4.5.4；REACT §4；EXTERNAL §1.3 | RoleZero `_think` → 拼 `memory.get(memory_k)` + `plan_status` + 工具 schema → `llm_cached_aask`（被 `@exp_cache` 装饰）得 `command_rsp`；`_act` → `parse_commands` → `_run_commands` → 把输出以 `UserMessage(cause_by=RunCommand)` 写回 memory，并返回 `AIMessage(cause_by=RunCommand)`；`use_fixed_sop=True` 时 `_think`/`_act` 委托回经典 `Role` | **成立** | `role_zero.py:198-266`（`memory = self.rc.memory.get(self.memory_k)` 241；`state_data=dict(plan_status=…, current_task=…, instruction=…)` 247-251；`self.command_rsp = await self.llm_cached_aask(...)` 254）；`role_zero.py:267-268`（`@exp_cache(context_builder=RoleZeroContextBuilder(), serializer=RoleZeroSerializer())` + `async def llm_cached_aask`）；`role_zero.py:280-301`（201-202 与 281-282 为 `if self.use_fixed_sop: return await super()._think()/_act()`；`parse_commands` 284；`outputs = await self._run_commands(commands)` 293；`UserMessage(content=outputs, cause_by=RunCommand)` 295；返回 `AIMessage(..., cause_by=RunCommand)` 297-301）；`RunCommand` 类 `metagpt/actions/di/run_command.py:4`；辅助 `metagpt/utils/role_zero_utils.py:98`（`parse_commands`） |
| 21 | HOOKS §3.5 表；EXTERNAL §1.3「`tool_execution_map["Editor.write"] = self.editor.write`」；ARCHITECTURE §6.3 | `tool_execution_map` 默认含 `Plan.append_task/reset_task/replace_task`、`RoleZero.ask_human/reply_to_human`、`Browser.*`、`Editor.*`（`config.enable_search` 时加 `SearchEnhancedQA.run`）；子类 `_update_tool_execution()` 扩展（`TeamLeader` 加 `publish_team_message`，`ProductManager` 把 `WritePRD.run` 注册成工具） | **成立** | `role_zero.py:76`（字段）、`119-130`（Plan 三条 + ask/reply + `SearchEnhancedQA`）、`130-146`（Browser 11 个方法）、`147-170`（Editor 13 个方法）、`170`（`self._update_tool_execution()`）；`metagpt/roles/di/team_leader.py:37-43`（`"TeamLeader.publish_team_message"` + alias）；`metagpt/roles/product_manager.py:48-50`（`tool2name(WritePRD, ["run"], wp.run)`）；执行侧 `role_zero.py:395-396,444`；`Plan.finish_current_task` **不在 map 里**，走 `special_tool_commands`（`role_zero.py:77`、`424-426`）——文档未写这一分流，属可补细节，不影响该条判定 |
| 22 | PLAN_MODE §1 + §3 + §7；CLASS_DIAGRAM §2.7 ③；EXTERNAL §2.2 | 「不是全局一张表」：每人一张私有 `planner.plan`；`Plan.*` 以 `@register_tool` 暴露为命令工具；`assignee` 只作为 prompt 文本呈现，**不会**自动路由（要 `publish_team_message` 才开工）；`Planner.update_plan`（`WritePlan` + `AskReview`）是 `plan_and_act`/`DataInterpreter` 那条路，RoleZero 不走 | **成立** | `Role.planner: Planner = Field(default_factory=Planner)` `metagpt/roles/role.py:152`（每实例私有）；注册 `metagpt/schema.py:488-495`（`@register_tool(... "finish_current_task" ...)`）、方法 `schema.py:685 append_task`、`569 reset_task`、`702 replace_task`、`662 finish_current_task`；`assignee` 字段 `schema.py:466`，仅被格式化进文本 `metagpt/utils/role_zero_utils.py:163`（`[Assign to {task['assignee']}]`），无任何按 assignee 投递的代码；`update_plan` 走 `WritePlan`+`AskReview`：`metagpt/strategy/planner.py:77-92`（84 行 `WritePlan().run`）、`134-138`；`plan_and_act` 属 DataInterpreter：`metagpt/roles/di/data_interpreter.py:45`（`react_mode: Literal["plan_and_act","react"] = "plan_and_act"`）；派活靠 `team_leader.py:75-87` |
| 23 | REACT §6.1-6.2「WritePRD 没有 Tool、不是 ReAct Agent」 | `WritePRD.run` 内部是 `WP_ISSUE_TYPE_NODE.fill` → bugfix/精修/新 PRD 三分支 → `WRITE_PRD_NODE.fill` → `repo.docs.prd.save` → `git_repo.rename_root`；bugfix 分支产出 `cause_by=FixBug`；**不**经 `tool_execution_map`，内部无 `_think`/`_act` 环 | **成立** | `metagpt/actions/write_prd.py:76`（`class WritePRD(Action)`）、`86`（`async def run`）、`241`（`WP_ISSUE_TYPE_NODE.fill`）、`197`（`cause_by=FixBug`）、`258`（`REFINED_PRD_NODE.fill`）、`213`（`WRITE_PRD_NODE.fill`）、`224`（`self.repo.docs.prd.save(...)`）、`294`（`self.repo.git_repo.rename_root(self.project_name)`）、`188`（`cause_by=self`）；节点定义 `metagpt/actions/write_prd_an.py:220-222`。`WritePRD` 全文无 `tool_execution_map` / `_think` 引用 |
| 24 | ARCHITECTURE §7.3 入口源码表 + §0.1；TEAMLEADER §A.1；CLASS_DIAGRAM §2.2.4 | CLI 入口 `setup.py` → `metagpt.software_company:app`；`generate_repo()` 默认 hire `TeamLeader + ProductManager + Architect + Engineer2 + DataAnalyst`（无 ProjectManager、无 QaEngineer）；默认 `investment=3.0`、`n_round=5`；`invest` 后 `asyncio.run(company.run(n_round, idea))` | **成立** | `setup.py:117-119`（`"metagpt=metagpt.software_company:app"`）；`metagpt/software_company.py:14-17`（签名默认 `investment=3.0, n_round=5`）、`45-53`（五人 hire，`# ProjectManager()` 注释掉）、`71-72`；角色默认名 `Mike`(`metagpt/const.py:161` + `team_leader.py:24`)、`Alice`(`product_manager.py:32`)、`Bob`(`architect.py:28`)、`Alex`(`engineer2.py:33`)、`David`(`di/data_analyst.py:27`) |
| 25 | ARCHITECTURE §0「校正」§7.2、HOOKS §3.5 把 `use_fixed_sop` 当默认路径上的可切换项 | 「经典 PM→Architect→Engineer 链需 `use_fixed_sop` 等**显式配置**」——但默认 CLI 是否真能一键切？ | **成立**（并补一处限制） | `use_fixed_sop` 只是 `RoleZero` 的模型字段：`role_zero.py:98`（`use_fixed_sop: bool = False`）；使用点仅 `product_manager.py:43,55`、`role_zero.py:201,281`、architect/engineer 的 NOTE 注释（`architect.py:46`、`project_manager.py:38`）。**`generate_repo()` 参数表里没有 `use_fixed_sop`，也没有 `use_mgx`**（`software_company.py:14-27`、CLI 参数 `78-95`），`metagpt/` 里 `use_mgx` 只出现在 `team.py:43,48,50`。所以想跑固定 SOP 必须**自己在 Python 里构造** `Team(use_mgx=False)` / `ProductManager(use_fixed_sop=True)`（官方样例见 `tests/metagpt/environment/mgx_env/run_mgx_env.py:15-32`），文档没把这层说破 |
| 26 | ARCHITECTURE 内嵌 §「一句话结论」§4「关键坑」 | 「`MGX` = MetaGPT X，是商业化产品代号」；「MGX 后续重心全部转移到商业产品 Atoms，开源 MGXEnv 的分布式能力没有继续完善」；「老 `Environment` 代码不再维护」 | **未验证** | 这是上游**产品与组织层面**的说法，源码里无从证实：全仓 `grep` 无 `Atoms`、无 MGX 产品开关。可间接旁证的只有提交节奏（上游最后一次提交 2026-01-21；`metagpt/environment/` 无分布式实现），但这不构成对「重心转移到 Atoms」的验证。**按「外部说法，未核」处理** |

**主表计数：26 条 → 成立 21 · 不成立 4（#6、#10、#11、#13）· 未验证 1（#26）。**

### 3.2 引用源码路径存在性（重点项）

把 8 份文档里所有反引号包住的源码路径抽出来逐条落盘检查（不靠人眼扫）：

| 抽样口径 | 条数 | 存在 | 缺失 |
|---|---|---|---|
| `metagpt/...` 或 `MetaGPT/metagpt/...` 全路径 | 25 | **25** | 0 |
| `roles/…`、`actions/…`、`utils/…`、`tools/…`、`prompts/…`、`environment/…` 等相对路径（按 `metagpt/` 前缀解析） | 52 | **51** | 1 |
| ARCHITECTURE §18 目录索引里的一级/二级目录与文件（`base/`、`ext/aflow`、`provider/bedrock`、`actions/requirement_analysis/{requirement,trd,framework}`、`rag/{benchmark,engines,factories,parsers,prompts,rankers,retrievers}`、`tools/{libs,swe_agent_commands}` 等） | 38 | **38** | 0 |
| 文档引用的测试/示例文件（`tests/metagpt/environment/mgx_env/run_mgx_env.py`、`examples/ui_with_chainlit/app.py`） | 2 | **2** | 0 |

**没有发现伪源码**——这一点在别的项目上确实查出过问题，本项目干净。唯一不精确的一处：

- `EXTERNAL_AND_COGNITIVE_MODULES.md:210` 写「与 `tools/search_engine` 有重叠」——**没有名为 `search_engine` 的目录**，实际是文件族 `metagpt/tools/search_engine{,_bing,_ddg,_googleapi,_meilisearch,_serpapi,_serper}.py`。属表述不精确，不是路径虚构。

### 3.3 顺带核对（不计入主表 26 条）

| | 说法（文档位置） | 结论 | 证据 |
|---|---|---|---|
| A | ARCHITECTURE §18.1 目录表把 `learn/` 的锚点写成 `skill_manager.py` | **不成立（路径错）** | `metagpt/learn/` 下只有 `google_search.py skill_loader.py text_to_embedding.py text_to_image.py text_to_speech.py`；`skill_manager.py` 实际在 **`metagpt/management/skill_manager.py`** |
| B | `metagpt/skills/` 与 `SummarizeSkill/`、`WriterSkill/`（ARCHITECTURE :2077、:2095；EXTERNAL :214） | **成立** | `metagpt/skills/{SummarizeSkill,WriterSkill}` 存在；`learn/skill_loader.py:70` 的默认 YAML 是 `docs/.well-known/skills.yaml`——该文件在工作树里仍在（尽管 `docs/` 其余 83 个文件被本地删除），路径仍可解析 |
| C | ARCHITECTURE §5 的 ProjectRepo 目录树只列 `docs/ srcs/ tests/ resources/` | **基本成立，有遗漏** | `metagpt/utils/project_repo.py:92-107`：还有 **`test_outputs`**（`:105`）；`docs` 子仓是 `prd/system_design/task`（`:44-58`），`resources` 是 `prd/system_design/api_spec_and_task`（`:65-85`）；`srcs` 需 `with_src_path` 才可用（`:128-131`，否则 `ValueError`） |
| D | 图解 JSON 里的继承描述 | **与 #6 同错并传播** | `diagrams/metagpt-core-domain.architecture.json` 含字面句「经典 Environment 与 MGXEnv 平级继承 ExtEnv」；HTML/PNG 由此生成，改文档时要一并重生成（见 `diagrams/README.md` 的重新生成段） |
| E | ROLE_PROMPTS §9 文件索引 + §1-§6 各 prompt 常量落点 | **成立** | `ROLE_INSTRUCTION`/`SYSTEM_PROMPT`/`CMD_PROMPT`/`THOUGHT_GUIDANCE`/`SUMMARY_PROMPT` → `prompts/di/role_zero.py:3/25/57/95/255`；`TL_INSTRUCTION`/`TL_THOUGHT_GUIDANCE` → `prompts/di/team_leader.py:3/41`；`ARCHITECT_INSTRUCTION` → `prompts/di/architect.py:59`；`EXTRA_INSTRUCTION` → `prompts/di/engineer2.py:6`、`prompts/di/data_analyst.py:3`、`prompts/product_manager.py:3`；`WRITE_CODE_SYSTEM_PROMPT`/`WRITE_CODE_PROMPT` → `prompts/di/engineer2.py:73/82`；`PREFIX` → `roles/prompt.py:10`；`STATE_TEMPLATE` → `roles/role.py:54` |
| F | ROLE_PROMPTS 附录 B「`THOUGHT_GUIDANCE` 全文」译了 **4 条**（一~四） | **不完整（漏第 5 条）** | 源码是 **5 段**：`prompts/di/role_zero.py:95-106` 的 `First/Second/Third/Fourth/Fifth`，**Fifth 是用 `end` 命令终止的三条判据**——恰是决定 RoleZero 何时结束循环的关键，译稿漏掉；`TL_THOUGHT_GUIDANCE` 还在其后追加 Sixth/Seventh（`team_leader.py:41-46`） |
| G | ROLE_PROMPTS §5.1「Engineer2 `EXTRA_INSTRUCTION`（共 29 条）」 | **成立** | `prompts/di/engineer2.py:6` 起内编号条目实测 **29** 条（`1.`…`29.`） |
| H | ROLE_PROMPTS 附录 A「`ROLE_INSTRUCTION` 全文」5 条注意 + `Plan.*` 列举 | **成立（逐句对应）** | `prompts/di/role_zero.py:3-16`：`one to 3 tasks`、`Plan.finish_current_task, Plan.append_task, Plan.reset_task, Plan.replace_task`、`RoleZero.reply_to_human`、`RoleZero.ask_human`、注意 1~5，与译稿一一对应 |
| I | HOOKS §3.3 Reporter（`set_report_fn`/`set_async_report_fn`、`METAGPT_REPORTER_URL`、URL 空则多数 report 是 no-op）、`ThoughtReporter(enable_llm_stream=True)` | **成立** | `metagpt/utils/report.py:77`(`set_report_fn`)、`:90`(`set_async_report_fn`)、`:101-104`（`if not self.callback_url: return`）；默认 URL 取环境变量 `metagpt/const.py:148`；Reporter 族 `report.py:49,192,211,232,246,258,264,270,296,302,308,314`；RoleZero 用法 `role_zero.py:252,357,481` |
| J | HOOKS §3.4 / EXTERNAL §2.3 `exp_cache` 可插拔、默认不保证开启；EXTERNAL §2.1 `memory/` 四类 | **成立** | `metagpt/exp_pool/decorator.py:29`（`def exp_cache`）、`:64-68`（`if not config.exp_pool.enabled: rsp = func(...)` 直通）；默认全关 `metagpt/configs/exp_pool_config.py:15-22`（`enabled=False`、`enable_read=False`、`enable_write=False`）；另一处 `@exp_cache` 在 `actions/action_node.py:596`；`Memory` 的 `cause_by` 索引 `memory/memory.py:21,33-34`、`get_by_actions:99`；`LongTermMemory.find_news`+`search_similar` `memory/longterm_memory.py:50-64`；`RoleZeroLongTermMemory` `memory/role_zero_memory.py:24`，`get()` 把检索结果 **prepend**（`:90-100`，`final_memories = related_memories + memories`），开关 `configs/role_zero_config.py:7`（`enable_longterm_memory default=False`）；底层 `SimpleEngine` 在 `rag/engines/simple.py:64`（若写成 `engines/simple_engine.py` 则该文件不存在，文档写目录 `engines/` 是对的） |
| K | HOOKS §3.6 注册表、§3.7 `SubscriptionRunner`、§3.8 `compress_type` | **成立** | `tools/tool_registry.py:94`(`register_tool`)/`:27`(`ToolRegistry`)；`provider/llm_provider_registry.py:12,24,38`（`create_llm_instance` 被 `context.py:18` 使用）；`mark_as_readable/mark_as_writeable` `environment/base_env.py:41,47`；`SubscriptionRunner` `subscription.py:11-66`（`trigger`/`callback`），且 `team.py`、`environment/`、`software_company.py` **均不引用它**；`compress_type` 默认 `NO_COMPRESS` `configs/llm_config.py:107`，在 `BaseLLM.aask`（`provider/base_llm.py:179`）内发 API 前调用 `compress_messages`（`:207`，函数体 `:340-410`），不回写 memory |
| L | CLASS_DIAGRAM §2.2.3/§2.2.4 角色名表与「常见组队」 | **成立** | 默认名逐条对上：`Mike`(const:161)/`Alice`(pm:32)/`Bob`(arch:28)/`Eve`(project_manager:24)/`Alex`(engineer:86 与 engineer2:33 同名)/`Edward`(qa_engineer:40)/`David`(di/data_analyst:27、di/data_interpreter:37、researcher:29 同名)/`Lily`(assistant:40、teacher:26)/`Stitch`(invoice_ocr:52、tutorial_assistant:31)/`Xiaomei`(customer_service:28)/`John Smith`(sales:19)/`Swen`(swe_agent:18)/`Zero`(role_zero:59)；`env.roles` 按 `role.name` 建索引，同名会覆盖 → `base_env.py:160,168`（`self.roles[role.name] = role`）；Chainlit 组队确为 `ProductManager+Architect+ProjectManager+Engineer(n_borg=5)+QaEngineer`，无 Mike → `examples/ui_with_chainlit/app.py:57-63`；`Teacher.profile` 是模板串 `"{teaching_language} Teacher"` → `teacher.py:27` |
| M | 「provider 支持 OpenAI/Anthropic/多厂商」 | **成立（HEAD）/ 运行时可见性受本地脏状态影响** | `HEAD` 的 `metagpt/provider/__init__.py` 导出 13 个 provider；**工作树里 10 个 provider 文件被删除**（`ark_api/azure_openai_api/bedrock_api/dashscope_api/google_gemini_api/metagpt_api/ollama_api/qianfan_api/spark_api/zhipuai_api.py`），`__init__.py` 被本地裁剪到 `OpenAILLM/AnthropicLLM/HumanProvider/OpenrouterReasoningLLM`。这是本地脏状态（**未处理**），不是上游事实；引用「多厂商」时要注明 |

---

## 4. 若升级 checkout 会受影响的部分（**推测项**）

前提：本次判定上游 main 截至 2026-12-03 12:54 仍在 `11cdf466`，所以**今天升级 = 无变化**。以下只针对「将来上游动了」的情形，均为**推测**，标 (推测)。

| 受影响面 | 为什么最先碎 | 强度 |
|---|---|---|
| **全部行号引用**（本表 26 条 + 8 份文档里的 `file:line`） | 文档体系高度依赖精确行号；上游任何一次 rebase/格式化都会整体错位。建议升级后**只信符号名，不信行号** | (推测) 高 |
| **`MGXEnv` / `RoleZero` 的私有方法名**（`_publish_message`、`move_message_info_to_content`、`attach_images`、`llm_cached_aask`、`_quick_think`、`_run_commands`、`_update_tool_execution`） | HEAD 里这些是内部 API，`role_zero.py:115` 就挂着 `# HACK: Init Planner… Consider formalizing as a react mode`，说明作者自己认为 RoleZero/Planner 的接法未定型 | (推测) 高 |
| **`use_fixed_sop` 及其经典 SOP 链** | 该字段默认 `False`（`role_zero.py:98`），经典 Action 只剩注释里的 NOTE（`architect.py:46`、`project_manager.py:38`）。低维护面最容易先被删 | (推测) 中高 |
| **默认 CLI 组队与默认参数**（五人组、`n_round=5`、`investment=3.0`） | 整段 hire 被注释过（`software_company.py:56-62` 的 `Engineer`/`QaEngineer` 分支），说明这是常被改的样例代码而非稳定契约 | (推测) 中 |
| **Hook/扩展点清单** | 「没有统一 Hook 框架」是**对现行代码的观察**，不是设计约束。上游一旦引入 middleware 抽象，HOOKS 整篇结论要重写 | (推测) 中 |
| **`tools/` 与 `provider/` 清单** | 本地已经删了 10 个 provider 文件（§3.3-M），上游也常增删 provider；工具名（`Editor.*` 13 个、`Browser.*` 11 个）同理 | (推测) 中 |
| **`diagrams/` 8 张 HTML/PNG** | 由 JSON 生成，且 JSON 里已经带一条错误继承句（§3.3-D）；文档一改就得重生成 | (推测) 确定 |
| **不受影响的部分** | `Message` 路由语义（`cause_by`/`send_to`/`<all>`/`is_send_to`）、`RoleReactMode` 三模式、`Memory` 的 `storage+index`、`ProjectRepo` 目录族——这些是 MetaGPT 的稳定抽象，多年未变 | (推测) 低 |

---

## 5. 建议

1. **不建议为了这份文档去升级 checkout。** 判定是「本地 = 上游 main（今天 fetch 的证据），且上游最后一次动是 2026-01-21」。升级不会带来新事实，也**不需要重做分析**——文档所依据的源码就是今天这份。
2. **改文档（4 处硬错，按性价比排序）**，可在同一轮做完：
   - **#6 继承关系**（最伤）：`MGXEnv` **确实继承** `Environment`（`mgx_env.py:11`）。ARCHITECTURE §3.2 类图是对的，CLASS_DIAGRAM §2.1 的标题「MGX **不**继承经典 Environment」及其 `ExtEnv <|-- MGXEnv` 边是错的，ARCHITECTURE 内嵌 §1/§5 的「两者平级」同错，图解 JSON `metagpt-core-domain.architecture.json` 带同一句话。这是**会让读者去代码里找不到继承关系**的那类错误。
   - **#11 MGXEnv 机制**：删掉「tags / timestamp / 按标签定向投递 / 预留 Redis-WebSocket broker」这段（它来自外部问答粘贴文本，`:262-264` 还残留「豆包 / 你的 AI 助手」字样）。正确表述：MGX 的改动是 **Leader 中转 + 更广播（`is_public_chat` 加 `<all>`）+ content 前缀改写**，投递仍走 `member_addrs`/`is_send_to`。
   - **#13 watch 空**：改成「默认组员里 **Architect 无条件 `_watch({WritePRD})`**；固定链不触发是因为 RoleZero 模式下 PM 产出 `cause_by=RunCommand`」。顺手消掉 PLAN_MODE §3.1 与 CLASS_DIAGRAM §2.2.5 的自相矛盾。
   - **#10 `env.history` 计数**：注明 MGX 路径每次 publish 追加 **2 条**（`base_env.py:193` + `mgx_env.py:60`），用它复盘要按条数翻倍预期。
   - 小项：§18 的 `learn/skill_manager.py` → `management/skill_manager.py`；附录 B 补 `THOUGHT_GUIDANCE` 的 **Fifth（`end` 终止判据）**；ProjectRepo 补 `test_outputs`；`tools/search_engine` 改写成文件族；把内嵌那段外部问答文本标注来源或删净。
3. **把「文档成文日期」与「源码基线」显式写进文档头部。** ARCHITECTURE.md 现在只写「源码根: `MetaGPT/metagpt/`」，没有 commit。建议头部补一行 `基线: MetaGPT @ 11cdf466 (2026-01-21, v0.8.2+1427)`——本项目所有核查类文档都该带这一行，否则「源码比文档旧」这种反常关系没人看得出来。
4. **对本地脏状态设一条硬规则**（不改仓库，只改用法）：10 个 provider 文件被删 + `provider/__init__.py` 被裁剪，意味着**「provider 支持哪些厂商」这类问题不能从工作树回答**，只能从 `git show HEAD:…` 回答。核查/引用 provider 清单时统一走 `git show HEAD:<path>`。这条同样适用于 `docs/`（83 个删除会让 `grep docs/` 得到假阴性）。
5. **若要重跑一遍验证**，最省力的锚点组合（本次全部命中，可复用）：`team.py:122-139`、`base_env.py:124/175-211`、`mgx_env.py:11/24-62`、`role.py:82-86/340-397/512-559`、`role_zero.py:55-170/198-336`、`team_leader.py:22-87`、`schema.py:232-300/488-712`、`software_company.py:14-72`、`const.py:81/161`。

---

### 附：本次核查未做的事

未 `fetch` / `checkout` / `commit`；未修改源码仓任何文件；未清理那 100 个脏文件；未运行 MetaGPT（全部为静态阅读 + 只读 `git` 查询）。#26 标未验证；除此之外的 26 条均有 `file:line` 直接证据。
