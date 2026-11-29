# heard 前缀回传：服务端消费侧（2026-11-30）

上游契约（端上定稿）：Android 仓库 `docs/design/2026-11-28-heard-prefix-feedback-contract.md`。
本篇记服务端怎么消费它、以及**两处对契约字面的偏离及理由**（契约允许「如需改动写进文档并说明理由」）。
催话 `control.input{kind:"nudge"}` 不在本刀范围。

## 1. 数据流（接线）

```
control.barge_in (args 含 heard_text/heard_truncated)
  → BargeInRelay                    parse_heard(args) → HeardObservation
  → SpeechPublisher.cancel          decide_heard(...) → SpokenPrefix(source=client|est_ms)
  → RedisTurnControl.note_spoken_prefix   turn:{tid}:prefix  SET NX ex=3600（首次胜出）
  → TurnRunner._finish_body         read_spoken_prefix → meta + TurnOutcome(heard_record)
  → bootstrap/platform after_turn   HistoryService.note_interrupted_heard
  → ConversationStatePort           append_assistant("heard...") + append_user("[Interrupted by user]")
```

- 纯决策层在 `server/src/companion/service/chat/heard.py`（不碰 Redis/语音栈/DB），
  单测 `tests/test_heard_decision.py`；接线契约 `tests/test_heard_wiring.py`；
  Redis 落库（NX 幂等、旧格式兼容、坏值可观测）在 `tests/test_turn_redis.py` 末段。

## 2. 与契约一致的裁决（复述，防口径漂移）

1. **键存在与否是能力信号**：`heard_text` 键缺失（老端）→ 回落 est_ms（11-24 契约 §2.2 原行为）；
   键存在（含空串）→ 端侧播放器证据，原样采信。
2. **禁静默无效**：非字符串 / 超预算（服务端兜底 `MAX_HEARD_CHARS=1500` 码点，`heard_text_over_cap`）/
   标志位类型错 → 记入 `problems`，走 est 回落并 `logger.warning` 留名；`source` 进 meta 可分
   「老端没发」vs「发了但坏了」。读 Redis 坏值同样 warning + None（退回全量），不抛。
3. **幂等/乱序**：进程内 `open_speech_id` 权威（作废后重发只收到 None）+ Redis `SET NX`
   （跨进程重发带更晚快照也不覆盖第一次入库的）。换 `speech_id` 的迟到前缀按 `skip_stale` 丢弃——
   那条 speech 已作废，它的前缀不属于这一轮 memory。
4. **前缀优先**：绝不拿 `played_ms` 重估覆盖 `heard_text`；est 只在键缺失/字段坏时用。

## 3. meta 与线程形态

- `ca_chat_message.content` **仍存全量**（不丢信息，无需迁移）；口径进 meta：
  `heard_source`（"client"|"est_ms"）、`spoken_prefix_chars`、`heard_truncated`（仅裁过时写）。
- 线程手术（OLLMV `basic_memory_agent` 语义）：
  assistant 条目 = `heard + "..."`；随后 user 条目 = `"[Interrupted by user]"`（`HEARD_NOTE_TEXT`，
  词面固定——改词等于改提示词契约）。注记 lc id 用独立命名空间 `n{assistant_message_id}`
  （`interrupt_note_id`）：不撞 `a`（助手正文）、不撞 `m`（消息表行）；同一轮重复手术 id 稳定，
  线程按 id 合并天然幂等。`lc_ids_of` 带上 `n{id}`：删该助手回复时连注记一起从线程移除。
- est 回落走旧的 `note_interrupted`（全量正文按 chars 截 + 「（回复被中断）」），heard 手术只认
  client 证据——两条路径不叠加。
- 一字未播出的取消回合：正文零输出不落库行（空 AI 气泡取证 2026-11-26 口径不变），但 client
  heard 记录的手术照做，锚点退到 `turn_id`（`a{turn_id}` / `n{turn_id}`，都不是消息表行）。

## 4. 对契约字面的两处偏离（理由）

1. **空串 heard 的线程形态：`"..."` 而非「内容写空串」**（契约 §2 规则 1 括注）。
   服务端按 OLLMV 公式 `heard + "..."` 统一执行，heard="" 时得到 `"..."`。理由：
   LangChain/提供商对空 content 消息的行为不一（部分 API 直接拒空串），而 `"..."` 与 OLLMV
   对「说到一半被切」的形态同构——都是「她的话 + 省略号」，语义上就是「切在开头」；
   同时保住 assistant/user 角色交替（只有一条孤零零的 user 注记会让模型读不懂上下文）。
   事实「一个字没播出」没有丢：meta 里 `spoken_prefix_chars=0`、`heard_source=client`。
2. **`heard_truncated:true` 不做 est 补尾**（契约 §2 规则 2 说「按 est_ms 口径补齐尾部」）。
   服务端只把标记记进 meta（`heard_truncated:true`）并在 `thread_text` 里以 `...` 收口，
   不用 est 估的字符续写 heard。理由：est 是 5.5 字/秒的猜测速率，补尾等于把「用户未必
   听到的字」以确证口吻写进 memory——与 C2「禁静默无效、也不许编造」同源；1500 码点的预算
   裁切只在超长speech才触发，线程里的 `...` 已表明话没说完，注记表明被打断，模型读到的
   上下文不受实质影响。降级可观测（meta + 计数），线上数据若显示补尾有收益，再按 est 口径
   加回（改动只在 `heard.py` 一处）。

## 5. 部署窗口兼容

- `turn:{tid}:prefix` 键从裸 int（11-24 刀）换成 JSON `{chars,text,source,truncated}`，TTL 3600s：
  新版上线时在途回合的旧键按 est_ms 口径读（不假降级、不丢前缀），一小时内自然出清。
- `read_spoken_prefix` 的假对象兼容（返回 int）在 `TurnRunner` 里包装成 est 记录，旧测试/旧
  控制面不炸。
- 无 DB 迁移、无新列。上线顺序无要求（端上新键缺失 = 老行为）。
