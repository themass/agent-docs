# 校准集（SPEC-MOCK-INTERVIEW-V2 §5.3）

评审是模型。改它的提示词或换模型之前，先把这批样例重新评一遍，和**人工分数**比：差距超过阈值就不上线。
这是 Rulers 那篇论文（SPEC §10）说的第三件事——分数要校准到人工刻度；固定的评分标准（§5.1 的锚点与
rubric）和可追溯的证据（证据必须是用户原话）已经在别处落地，这里是第三件。

代码在 `src/jc/coach/calibration.py`。**离线检查**：没有任何用户路径或 API 导入它，报告页的档位仍然只由
`jc.coach.readiness` 算。机器侧的档位就是调 `readiness()` 得到的，四个上限（弱维 ≤3.0、必备项覆盖率
<50%、主问题答题率 <50%、提前结束）都在里面——不要在别处另写一套档位规则。

## 跑一遍

```bash
cd backend/server
python -m jc.coach.calibration --samples calibration/example.jsonl
```

退出码：`0` 差距在阈值内；`1` 差距超出阈值（这次改动不上线）；`2` 样例文件读不出来或不是校准集。

默认阈值（可在命令行放宽）：

| 参数 | 默认 | 含义 |
|---|---|---|
| `--max-mae` | `2` | 整套样例五个维度合起来的平均绝对误差 |
| `--max-dimension-gap` | `2` | 单个样例单个维度上机器与人工的距离 |
| `--min-tier-agreement` | `80%` | 档位**完全一致**的样例比例 |

前两个默认值取自 §5.3 判定“两次评审相差过大”的同一个数 `mock_report_service.DRIFT_LIMIT`（2 分）——
同一份记录自己重跑都不能差这么多，机器与人工的差距更没有理由放宽。档位差一档算可谈（会打印出来），
差两档直接列为不通过：那说明刻度对不上，不是措辞问题。

## 硬规则：这里只准存合成（synthetic）样例

**样例里存的是面试对话文本。** 本目录（`backend/server/calibration/`）以及仓库里任何位置，都**不得**存真实
面试的校准文件：真实回答属于用户数据，进仓库就是把它复制到版本库、备份、CI 和每个 clone 里，而 JC 的用户
数据只应存在生产数据库里。

- 仓库里的样例必须是**自己编的合成回答**，id 以 `synth-` 开头，回答文本里带“（合成）”标记。测试会检查这一条。
- 真实面试的校准文件放在**仓库之外**：自己的私有目录，或生产机上。用
  `python -m jc.coach.acceptance_run --session <id> --save recording.json` 导出的记录（它同样含对话文本，
  按面试本身对待），再用 `calibration.machine_from_recording()` / `machine_scores_from_report()` 拼成样例，
  存到仓库外，跑校准集时用绝对路径指过去：
  `python -m jc.coach.calibration --samples ~/private/jc-calibration/real-2026-11.jsonl`。
- 不要把真实样例 commit，也不要为了“让测试有数据”把真实回答改成“看起来像合成”的文本。合成样例要自己写。

## JSONL 格式

一行一个样例，空行忽略，`id` 不能重复。字段名固定，**未知字段会被拒绝**（写错字段名不会静默通过）。

```json
{"id":"synth-pm-001","role_family":"pm","level":"mid",
 "human":{"dimensions":{"structure":7,"relevance":7,"depth":6,"communication":7,"reflection":6},"tier":"ready"},
 "machine":{"answers":{"q1":"（合成）……","q2":"（合成）……"},
            "scores":{"q1":{"structure":8,"relevance":7,"depth":6,"communication":7,"reflection":6},
                      "q2":{"structure":6,"relevance":7,"depth":5,"communication":7,"reflection":6}},
            "skipped":[],"control_messages":[]},
 "coverage":{"total":4,"asked":3},"asked_main":2,"answered_main":2,"ended_early":false}
```

| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | 是 | 样例 id。仓库内的必须以 `synth-` 开头 |
| `role_family` | 是 | 已知岗位族（`jc.domain.role_families.PLAYBOOKS` 的 key，如 `pm`、`backend`） |
| `level` | 否 | `junior` / `mid` / `senior` / `expert`。只影响报告措辞，不改打分锚点 |
| `human.dimensions` | 是 | 人工给的五个维度分数：`structure` `relevance` `depth` `communication` `reflection`，每个 0–10 或 `null`。至少要有一个不是 `null` |
| `human.tier` | 是 | 人工选的档位，必须是 `readiness.LABELS` 的 key：`need_more` / `targeted` / `ready` / `solid` |
| `machine.answers` | 是 | 主问题 id → 候选人的回答文本（合成文本）。这是评分的唯一依据，也是核对分数的地方 |
| `machine.scores` | 是 | 同一批 id → 某一次评审给的五个分数。`scores` 里的 id 必须在 `answers` 里有回答 |
| `machine.skipped` / `machine.control_messages` | 否 | 从录制记录带过来的跳过题和控制消息，方便复查，不参与算分 |
| `coverage` | 否 | `{"total": 岗位必备项数, "asked": 问到的数量}`，默认 `{0,0}`（= 不触发覆盖上限） |
| `asked_main` / `answered_main` | 否 | 问了几个主问题 / 答了几个。缺省时用 `answers` 的数量和其中非空的条数 |
| `ended_early` | 否 | 这场是否提前结束，默认 `false` |

`null` 的含义和线上报告一致：**“没法评”**，不是 0 分。两侧某一边是 `null` 的维度不参与比较，也不进 MAE。

机器分数怎么来：线上报告存的是 `validate_report()` 的输出，它的 `questions[].scores` 可以直接喂给
`calibration.machine_scores_from_report(report)`；回答文本从 `jc.coach.recording` 的记录里取
（`calibration.machine_from_recording(recording)`）。手写合成样例时直接写 `scores` 就行。

## 人怎么打分

1. **人先打分，模型后跑。** 顺序反了就会被机器的措辞带跑。
2. 打分人只读 `machine.answers` 里的回答文本（和这份样例的岗位族、级别、题干），按 §5.1 的通用锚点给五个
   维度各一个 0–10 的整数分。看不下去、没有依据可评的维度写 `null`，不要给低分凑数。
3. 人自己选的 `tier` 是按这场面试整体给的印象档，**不需要**按 `readiness` 的规则去算——恰恰相反，机器那侧
   的规则（含上限）就是要比的对象。如果人和机器的档位不同，看输出里列出的 `basis`（机器为什么这么判）再判断
   是规则没覆盖到这种情况，还是人给的分离谱。
4. 一个人打完了，最好再让另一个人打一遍同一批。两份人工分差超过 2 分的维度，说明锚点本身在人身上的离散度
   就比 2 分大——那批样例的阈值放宽之前，先修锚点的措辞。
5. 分数和档位都写进 JSONL 一行里，并在 commit 前确认 `id` 是 `synth-` 开头。

## 头 10–20 份样例怎么造

现成的合成素材在 `tests/regression_assets/`（这些文件本来就是编的，可以放仓库）：

- `resumes/sample_pm_zh.txt`、`sample_backend_zh.txt`、`sample_devops_zh.txt`、`sample_analyst_zh.txt`、
  `sample_fullstack_en.txt` —— 五份合成简历，各带经历和数字。
- `jds/` —— 十个合成岗位描述，`jd_product_baidu.txt`、`jd_backend_tencent.txt` 等，`coverage.total` 就从
  这里摘 4–5 条必备项。
- `mock/golden_behavioral_star.json` —— 一条已有的合成问答（带五维分数），可作“回答 + 分数”的写法参照。

一份样例的步骤：

1. 挑一份简历 + 一个 JD，定 `role_family` 和 `level`；`coverage.total` = 从 JD 摘的必备项条数。
2. 按 SPEC §4.1 的题型给这场编 2–4 个主问题（题干只用来给打分人看语境，不存进样例；存的是回答文本），
   写 `machine.answers` 里的合成回答。**故意造出好坏差别**：一份 STAR 完整带指标和复盘的好回答，一份只讲
   流程不讲取舍的中等回答，一份跑题或空心的差回答。校准集要的是分数拉开，全是对付不出漂移。
3. 按上面的“人怎么打分”填 `human`。
4. 用当前评审（线上那版提示词和模型）跑这批回答，把输出的 `questions[].scores` 填进 `machine.scores`
   （离线跑法见 `docs/operations/QA-MOCK-INTERVIEW-ACCEPTANCE.md`；不要为了造样例去写用户数据）。
5. `python -m jc.coach.calibration --samples calibration/example.jsonl` 应该退出 0——头一批样例要和**当前**
   评审一致，它的用处是从这一刻之后的改动。
6. 凑到 10–20 份：覆盖至少 3 个岗位族、2 个级别，并且**必须**包含这几类边界各一份：一个维度 ≤3.0（触发弱维
   上限）、覆盖率 <50%、答题率 <50%、`ended_early: true`、以及若干维度为 `null`。`calibration/example.jsonl`
   里的三份就是这三类里的前两类加一个 `null`，照着扩。

`example.jsonl` 是格式与算法的示例（3 份合成样例），不是校准集本体。`tests/test_calibration.py` 会读它并
核对比较的数学，所以改它里面的数字时，测试里那些期望的差值也要一起改。

## 还没定的

- 人工打分目前还没有正式做过一轮：`example.jsonl` 里的分数是造格式时随手写的，**不能**当作校准基准。真正
  上线这道关卡之前，需要人按上面的方法打出一批 10–20 份。
- 阈值（2 分 / 80%）是从 §5.3 的漂移数借来的起点，不是标定出来的值。第一批人工分数打完后应该回头看离散度，
  再决定要不要收紧。
