# D6「她从没说完一句就被打断」服务端处置：endpointing 灰度 + 首句链路取证与埋点 — 2026-12-01

对应取证报告：`side-session-notes/local_0c440dde-…/interruption-forensics-20261130.md` §7-2（端点判定）
与 §7-3（首句提速）。**本报告 = 仓库改动 + 上线交接**。104 上没有任何参数被改、没有任何服务被
重启——endpointing 生效的那一步必须用户单独授权（见 §3）。

## 1. 首句链路取证分解（先定位最贵的一段，再动刀）

数据源：`/tmp/forensics1130/voice.jsonl`（11-30 全天 journal dump，去重后 3396 行；日志字段全部
现成，无需新埋点即可分段）。n 为样本数——窗口只有 5 个会话，**p95≈max，只看量级不看小数**。
所有毫秒为该日志行自带字段（字段口径见表内）。

| 段 | 字段（出处） | n | p50 | p95 | max |
|---|---|---|---|---|---|
| ① 尾事件游标 | `turn submit done cursor_ms` | 26 | 193 | 1960 | 1960 |
| ② 提交回合合计 | `turn submit done submit_ms` | 26 | 2083 | 2951 | 2951 |
| ②a ├ 上游落库+锁 | `voice submit chain upstream_ms` | 26 | 1391 | 2260 | 2260 |
| ②b └ note_activity 合规 | `voice submit chain activity_ms` | 26 | 690 | 728 | 728 |
| ③ 回合 prelude | `turn prelude ms` | 20 | 708 | 2150 | 2150 |
| ④ voice prepare（上下文装配） | `voice prepare ms` | 22 | 2036 | 2296 | 2296 |
| ⑤ 大脑首个 graph chunk | `brain first graph chunk ms` | 22 | 3253 | **17327** | 17327 |
| ⑥ voice 首 delta（文本出流） | `first delta … after_ms` | 14 | 9980 | 36949 | 36949 |
| ⑦ **TTS 引擎首帧** | `tts first … first_frame_ms` | 12 | **8802** | **13270** | 13270 |
| ⑧ voice reply first_ms（文本） | `voice reply … first_ms` | 14 | 17876 | 45765 | 45765 |
| 端到端（端点提交→首个 TTS 帧，按 pid 配对） | `voice turn user=` → `tts first` 墙钟 | 6 | 27739 | 52699 | 52699 |

**最贵的段（按稳态可回收量排序）：**

1. **⑦ TTS 引擎首帧：p50 8.8s / p95 13.3s** —— 单段最大、且每回合必付。与
   `tools/qa_tts_firstframe.py` 冷路径实测（P50 7.5s / P95 12.6s）吻合：火山 TTS 每句独立开流，
   没有进程级连接复用。**这不是 LLM 慢，是合成供应商首包慢**——本次未改（属于语音栈供应商
   专项），但 ⑦ 被单独埋了点（`tts first` 行，F16 后已有，本次补 turn= join）。
2. **⑤ 大脑首 chunk 的长尾：p50 3.3s → p95 17.3s** —— 与 `llm_ttft`（2.3–2.7s）之间的差额
   ≈1s（p50）到 ~15s（p95）花在 **checkpoint 读 + 中间件** 到第一个 chunk 之前。样本里
   3253/2410/2570… 与 14165/16446/17327 两个族群并存——尾族集中在重连/排队后的回合。
   下一步查 checkpoint 读与 memory 中间件在长会话上的放大（留给下一刀，见 §6）。
3. **queued 不消化**（11-30 ooOB 会话）：`voice turn timed out … mode=queued` 123s、0 delta——
   前回合被 interrupt 后 drain 没收尾。**归 chat 侧刀**（SubmitService/TurnRunner），不在本仓
   voice 改动范围内；本次给 `voice turn drained` 补了 `after_ms=`，下次取证能把
   「排队等待」与「模型产出」用同一个 turn= 干净切开。
4. ②提交链 p50 2.1s、③prelude p50 0.7–2.2s、④prepare p50 2.0s：都在，但都不是最大头。
   ④ 里发现并**修掉了一个实打实的 bug**（见 §2.2）。

握手侧（新端复现 `hello_sent` n=3→7 才 ack ≈12s）：服务端 attach→hello 之间此前**没有任何计时
字段**，无法归因是端侧重试还是服务端慢。本次补 `since_attach_ms`（§2.3），下次取证直接可读。

## 2. 本次仓库改动

### 2.1 endpointing min_delay 可配置 + 灰度起点 1.0s（§7-2 主因处置）

- 现网曾写死 0.75s：框架 WARNING「transcript arrives after turn has been committed. consider
  raising min_delay」全天出现 6 次（去重）；ooOB 会话第一个 ≥0.75s 停顿即提交回合，回复未出话
  即被紧随的 ASR final 掐掉（三回合 `said=''`）。
- `entrypoint.build_session_options` 装配时读 `Settings`：
  `COMPANION_VOICE_ENDPOINTING_MIN_DELAY`（默认 **1.0**）/ `COMPANION_VOICE_ENDPOINTING_MAX_DELAY`
  （默认 4.0）。`min ≥ max` 夹到 max/2 并留 WARNING（框架侧 min≥max 行为未定义，必须可见）。
- 「连续长段 + 短停顿」场景（ooOB 型）不该靠 0.75s 硬切：靠 `max_delay=4.0` 封顶 + 后续语义端点。
- 测试：`tests/test_voice_endpointing_config.py`（默认值、env 调 1.2、回滚 0.75、min≥max 夹取）。

### 2.2 relationship read failed ×22（dump 全天计数）根因修复

`service/relationship/sql.py::get` 用 `row["col"]` 索引 SQLAlchemy 2.0 的 `Row`——
`TypeError: tuple indices must be integers or slices, not str`，与 journal 里的
`error=TypeError(...)` 一字不差。该失败使 voice prepare 的关系上下文**每回合走回退路径**
（④ 里的固定开销 + 上下文质量下降）。修复 = `.mappings().first()`（仓内 db/sql.py 既有约定）。
测试：`tests/test_relationship_sql.py`（含钉住原报错路径的往返用例）。

### 2.3 首句链路计时埋点（为下一次取证补齐 join key）

- `voice reply` 行加 `turn=`：全链终点，此前只能按时间近似配 submit/prelude/prepare/first delta/tts
  first，多回合与打断重开窗会配错。
- `voice turn drained` 加 `after_ms=`：排队等待 vs 模型产出的分界（after_ms − first delta after_ms）。
- `protocol negotiated` 加 `since_attach_ms=`：进房→握手完成的服务端侧耗时（此前为零观测）。
- 测试：`tests/test_voice_timing_probes.py` 三条各钉一行日志。

## 3. 上线时要执行的一步（灰度 / 回滚）—— **需用户单独授权，本次未执行**

**生效语义（重要，别按"每房间 fresh import"理解）**：`Settings` 在 worker 进程 import 时构造一次；
房间 job 进程（Linux=forkserver 派生）的环境继承自 worker，且 worker 启动时 `load_env` 已把当时
`.env` 的值写进环境（环境变量优先于文件）。所以**改 `.env` 必须重启 `companion-voice` worker**
才吃到新值；运行中的房间不受影响，新房间吃到。重启=部署动作。

灰度阶梯（生产现值 0.75 是 f29af98f 之前的部署残留；f29af98f 曾一步提 1.2，批准口径是从 1.0 起灰）：

1. **第一档（随下次部署）**：仓库默认已给 1.0——104 的 `.env` **不需要**写这个变量（缺省即 1.0）。
   重启 worker（`./run.sh voice` 对应的 systemd 单元），确认新房间日志装配正常。
2. **观察一个晚间高峰**（判定指标见 §4）：误提交（框架 WARNING）与「未出话即被掐」应显著下降；
   若用户抱怨「她接话变慢」超过可接受度，进 3。
3. **第二档**：`COMPANION_VOICE_ENDPOINTING_MIN_DELAY=1.2` 写入 104 的 server `.env`，重启 worker。
   不改代码。
4. **一键回滚**：`.env` 设回 `COMPANION_VOICE_ENDPOINTING_MIN_DELAY=0.75`，重启 worker。
   代码无需回滚（0.75 路径有测试钉住）。

## 4. first-delta SLO 提案与测法

**口径**：SLO 计的是「用户说完（端点提交）→ 第一个 TTS 帧进入发布器」的墙钟，即 §1 最后一行。
文本 first_ms（⑧）不算——用户等的是声音。

**提案**：分两级，先钉观测再收紧——

- **观测基线（现在）**：p50 ≈ 27.7s / p95 ≈ 52.7s（n=6，样本小但分量级明确）。
- **第一阶段 SLO**（TTS 连接复用 + checkpoint 尾治之后）：**P95 ≤ 5s，P50 ≤ 2.5s**。
  预算分解：提交链 2.1（可压到 ~1）+ prelude 0.7 + prepare 0.5（关系修复后）+ 首 chunk 1.5 +
  首句断句 + TTS 首帧 1.5（复用后）≈ 上限 5s 有余量。
- 未达 P95 前不改 endpointing 第二档——两刀叠加会互相掩蔽归因。

**测法（全部现成日志 + 本次埋点）**：

```
1. 取一次通话窗：journalctl -u companion-voice --since … -o json
2. 对每个 turn_id：
   起点 = `voice turn user= …`（llm_node 进入，端点提交后几 ms）
   终点 = 同 turn 的 `tts first turn=…`（首个合成帧）
   墙钟差 = first-audio waitMs（服务端口径）
3. QUEUED 回合单列（`voice turn drained … after_ms=` 有值即为排队），不混进 P50——
   排队是 chat 侧容量问题，声学体验问题是另一条曲线。
4. 端侧对账：TurnTrace 的 `turn_first_audio waitMs` 含网络与端侧播放，应 ≥ 服务端值；
   两条曲线差 = 传输/端侧预算，各自可归因。
```

## 5. 上线前必测清单

- [ ] 新房间日志出现 `endpointing min_delay=1.00`（装配值）——或在下次 WARNING 里看见夹取。
- [ ] 真机「连续两段、中间停顿 ~1s」：不再出现 `consider raising min_delay` WARNING；
      停顿 <0.75s 连说应合成**一个**回合（不是两个）。
- [ ] 每回合 `voice reply … turn=<ULID>` 与 `first delta turn=`、`tts first turn=` 三行 turn 一致。
- [ ] `relationship read failed` 消失（grep 全天为 0）；voice prepare ms 无回退膨胀。
- [ ] 新端装真通话首窗：`protocol negotiated … since_attach_ms=` 出值，<1500ms 为健康。
- [ ] 打断路径不回归：用户真插话仍能掐断（interruption 参数本次未动）。
- [ ] 回滚演练（测试环境）：设 0.75 + 重启 → 新房间装配出 0.75。

## 6. 明确不做 / 遗留（避免下次重复发现）

- **不在本次生效 104**：参数、重启、部署均未执行——§3 那一步等用户授权。
- `api/livekit/barge_in.py` 的 BargeInRelay 日志与队列 drain：并行会话领域，本次未触碰。
- ⑦ TTS 首帧 8.8s：供应商专项（连接复用/预热），未改。
- ⑤ checkpoint/中间件 p95 尾族（14–17s）：下一刀，先按 §1-2 的分族群线索查长会话放大。
- queued 123s 超时：chat 侧 drain 收尾缺陷，另案。

## 7. 测试与验证证据（2026-12-01）

- 环境：main checkout `.venv`（Python 3.12），跑本 worktree 代码
  （`PYTHONPATH=$PWD/src`），worktree tip 见 commit。
- 定向（本刀全部测试）：**82 passed**（含 3 个新测试文件 + test_voice_entry 修改）。
- 全量：`pytest tests -q` → **1828 passed / 103 skipped / 21 failed**；21 条全部是
  `test_api_routes.py` 的 `RuntimeError: COMPANION_DATABASE_URL … required`——
  在 `origin/main`（a2d93904）的**全新 worktree** 上复现同样的 21 failed（1.4s），
  环境缺库/Redis 所致，先前 C3 交接已知签名，**非本刀引入**。
- `lint-imports --config .importlinter`：6 kept / 1 broken——broken 边
  `prewarm -> catalog_cache` 为既有（latency-blade-c3 交接已记录）。
