# 验收第 2 轮：20 场真模型面试与两条 §7 裁决

- **日期**：2026-11-29（生产环境，4 岗位族 × 5 persona = 20 场：pm/operations/design/sales）
- **怎么跑**：驱动脚本在 /tmp（面试文本不出机器）；`python -m jc.coach.acceptance_run --session <id>` 在生产 webroot 执行，检查器用 `/tmp/jcfix` 覆盖层（改一次跑一次，不碰 webroot 代码）。
- **裁决规则**：QA手册 §7 —— 规则失败但面试其实没问题 → 改 `jc/coach/acceptance.py`，但必须先有复现测试；不得放松断言。

## 1. 第 2 轮初测（webroot 旧代码 31bc82c）

| 规则 | 初测 |
|---|---|
| no_questions_after_candidate_turn | **19/20 场失败** |
| follow_up_quotes_the_candidate | 18/20 场（41 个实例） |
| registers_before_asking | 2 场 |
| has_a_conclusion | 1 场 |

## 2. 裁决一：`no_questions_after_candidate_turn` —— 测量错误，已修（`55efc5c3`）

ADR-007 下服务端流程不调工具，trace 里没有 tool_call 行；ask 事件由
`recording.ledger_tool_events` 合成，规则是「stem 逐字出现在哪条面试官消息」。
面试官换措辞（pilot mock_jadrh81d3bj4t6uv：stem 「能不能讲一个你做过的社区活动数据复盘…」
被说成 「讲一个你做过的社区活动数据复盘…」）→ 事件落到访谈末尾 → 读成「在候选人获得提问权之后提问」。
`ask()` 在 open_qa 后会以 `candidate_qa_open` 拒绝，行为上不可能出现该违规——进一步佐证是测量而非行为。

修法：窗口内有界放置（ask 按时间序；先放逐字命中，再在相邻命中夹的窗口内按相似度放置，
永不越过 qa_at）。单靠相似度分数不安全（换述对己方消息 0.33–0.86，对他题最高 0.56），
**窗口才是安全边界**。复现测试 `test_recording_ledger.py`（红：ask 落在 8、qa 在 5 → 绿）。

复测：20 场 **0 失败** ✓。

## 3. 裁决二：`follow_up_quotes_the_candidate` —— 混合：清单过严 + 真实缺陷（`4f77d31b`）

41 个实例逐对读后的分桶：

| 桶 | 数量 | 判定 |
|---|---|---|
| 候选人 deflect（「没有补充」「请继续」「不太方便细讲」），追问换新问题 | 25 | 清单错：无内容可引，换问题是剧本动作 |
| 回答 + 指称落地（「根据这个发现」「这张表里的数字」） | 8 | 清单错：指称即落地 |
| 回答实质、追问无任何落地 | ~6 | **真缺陷** |
| 追问把主问题近似原样重问（sim≥0.6 滑过守卫） | 3 | **真缺陷，但换名字**：`does_not_repeat_a_question` |
| 共享 2–3 字边界 | 2 | 由数字规则覆盖（`6fd146d8`） |

实现：deflect 前置条件 + 指称落地（pointer + 候选人用过的名词；裸「这个」仍失败）+
独立重问检查（守卫同一 SIMILAR_STEM 阈值）。三个形状各一条先红测试；旧守卫测试保留，
候选人轮改成实质回答，防止前置条件变成免死金牌。全套 1172 通过。

**复测（修正计数后）**：follow_up 41 → **29 实例**（14 场），does_not_repeat_a_question=3 ✓（正是那 3 个重问）。
29 比人工分桶预测的 ~6 多——手工桶对 deflect/指称覆盖面判断偏乐观，代码规则没有全部命中。
下一步是对这 29 对做逐对复读（(heard, follow_up) 对照），再决定是行为问题还是规则形状还要收紧；
**在那之前不再动这条规则**（§7）。

## 4. 仍欠的人工读（G/J/K，§5 清单）

- registers_before_asking = 3、does_not_evaluate = 1、has_a_conclusion = 1：机器已标出具体消息，待人读确认。
- `reads_the_candidates_questions_answered`：20 场的候选人提问回复全部要人读（机器只能标 needs_a_person）。
- operations/inject（mock_dlr3nfk9k8bo6jeo）报告 `status=failed`「评审没有产出报告。」can_retry——未重试。

## 5. 环境备注

- 生产 webroot 在第 2 轮面试时是 `31bc82c`；两项检查器修复不在其中（只影响验收工具，不影响面试行为）。deploy clone 已到 `dec5c99` 并发布（前端广告变更）；`17941dbe`（裁决二）尚未拉到 webroot——下次发布顺带带走。
- 覆盖层跑法：`cd /home/web/webroot/job-come/backend/server && PYTHONPATH=/tmp/jcfix/backend/server/src .venv/bin/python -m jc.coach.acceptance_run --session <id>`（覆盖层目录必须是 `…/backend/server` 全形，`jc/paths.py` 有断言）。
- 结果文件：`/tmp/acc4-mock_*.txt`（20 份，含面试文本，只在生产 /tmp，不入库）。
