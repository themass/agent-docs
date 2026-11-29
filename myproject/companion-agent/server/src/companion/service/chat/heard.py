"""``control.barge_in`` 的 heard 前缀：解析、幂等与乱序裁决（契约 2026-11-28 §2/§5）。

纯决策层：不碰 Redis、不碰语音栈、不碰 DB——单测直接喂 args 字典。
消费方（``BargeInRelay`` / turn 收尾 / memory 手术）按这里的裁决行事。

三条硬规则（端上契约钉死，服务端照抄语义）：

1. **键存在与否是能力信号**（§2 规则 1）：
   ``heard_text`` 键缺失 = 老端 → 回落 est_ms 估算；键存在（哪怕空串）= 新端，
   空串是「一个字没播出」的**事实**，不是「没有数据」。
2. **禁「静默无效」**（C2 红线）：字段不合法（非字符串、超预算、标志位类型错）不装看不见——
   记进 ``problems``，消费侧走可见的降级路径（回落 est_ms + 日志/计数）。
3. **幂等与乱序**（§2 规则 3/4）：一个 turn 只有一条打开的 speech，memory 手术只生效一次。
   同一 speech_id 的重复回传（网络重发，快照可能更晚）**以第一次入库为准**；
   换了 speech_id 的迟到前缀不许改写这一轮的记录（它属于另一条 speech——那条早就作废了）。

``decide_heard`` 是纯函数：喂 (已有记录|None, 新观测) → 裁决。Redis 的
first-writer-wins（``SET NX``）与端侧墓碑去重都在这个语义下各防一层。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

#: 端侧预算是 UTF-8 ≤ 1500 B（``HeardPrefix.MAX_HEARD_BYTES``）且超预算**只裁前缀**；
#: 信封另有 4096 B 上限。服务端按码点留同样的余量再收一道——端上已裁过的不会命中，
#: 命中说明有异常发送方，必须可观测，不能让一条超长的 heard 撑爆 memory。
MAX_HEARD_CHARS = 1500

#: memory 注记词面（§5.2）：与 OLLMV ``basic_memory_agent.py:195-223`` 一致，
#: 词面固定进提示词契约——改词等于改契约，要两端一起动。
HEARD_NOTE_TEXT = "[Interrupted by user]"

#: 前缀来源：端侧播放器证据 vs 服务端 est_ms 估算（回落路径）。
SOURCE_CLIENT = "client"
SOURCE_EST = "est_ms"

#: 裁决动作。
ACTION_WRITE_CLIENT = "write_client"   # 用端侧前缀落库
ACTION_WRITE_EST = "write_est"         # 键缺失/不合法：回落 est_ms 落库
ACTION_SKIP_DUPLICATE = "skip_dup"     # 同 speech_id 重发：第一次入库为准
ACTION_SKIP_STALE = "skip_stale"       # 换 id 的迟到前缀：不覆盖本轮记录

#: Redis 落库采用的写入语义（``SET NX``）：与 ``decide_heard`` 的首次胜出一致。
#: 房间 worker 进程内的裁决与跨进程落库必须同向，否则「谁先到」在两处答案相反。
DECIDE_FIRST_WINS = "nx"


@dataclass(frozen=True)
class HeardObservation:
    """一次 ``control.barge_in`` 里 heard 字段的可观测解析结果。

    ``key_present`` 与 ``text`` 分开是有原因的：老端缺键（回落）和新端的空串
    （事实证据）在 JSON 里都「没有内容」，只有按键存在性分得开。
    """

    key_present: bool
    text: str | None
    #: 端侧声明前缀被预算裁过（``heard_truncated:true``）：它是真前缀的真前缀，没编字，直接入库。
    truncated: bool
    #: 服务端兜底裁切过（异常发送方）。与端侧的 truncated 分开记，别混成一个信号。
    clamped: bool
    #: 显式问题清单。空 = 干净。禁静默无效：每个拒收决定都要在这里留名，
    #: 消费侧据此打日志/计数（线上要分得开「老端没发」和「发了但坏了」）。
    problems: tuple[str, ...]


def parse_heard(args: dict[str, Any] | None) -> HeardObservation:
    """从 ``control.barge_in`` args 解析 heard 字段；任何不合法都只记账不抛。

    打断本体（speech_id/played_ms/reason）永远比前缀重要——解析坏了也不能挡住
    打断与回落，这是 §2 规则 2「骨架必在」的服务端镜像。
    """
    if not isinstance(args, dict):
        return HeardObservation(key_present=False, text=None, truncated=False, clamped=False,
                                problems=("args_not_dict",))

    present = "heard_text" in args
    raw = args.get("heard_text")
    problems: list[str] = []

    text: str | None = None
    clamped = False
    if present:
        if isinstance(raw, str):
            if len(raw) > MAX_HEARD_CHARS:
                text = raw[:MAX_HEARD_CHARS]
                clamped = True
                problems.append("heard_text_over_cap")
            else:
                text = raw
        else:
            problems.append("heard_text_not_string")

    truncated = False
    raw_flag = args.get("heard_truncated")
    if isinstance(raw_flag, bool):
        truncated = raw_flag
    elif raw_flag is not None:
        problems.append("heard_truncated_not_bool")

    return HeardObservation(key_present=present, text=text, truncated=truncated,
                            clamped=clamped, problems=tuple(problems))


@dataclass(frozen=True)
class HeardRecord:
    """一轮（turn）的已播前缀记录——memory 手术的输入。

    与 ``ca_chat_message.meta`` 的对应（§5.3）：``source`` → ``heard_source``，
    ``chars`` → ``spoken_prefix_chars``，``truncated`` → ``heard_truncated``。
    ``text`` 只在 ``source=client`` 时有值（端侧证据原文）；est 回落只带 ``chars``，
    截断动作留给回合收尾在**全量正文**上做（回合收尾才有正文，这里没有）。
    """

    text: str | None
    chars: int
    source: str
    truncated: bool
    speech_id: str
    played_ms: int | None
    problems: tuple[str, ...]

    @property
    def from_client(self) -> bool:
        return self.source == SOURCE_CLIENT

    @property
    def thread_text(self) -> str | None:
        """线程补记用的文本（OLLMV 语义 ``heard + "..."``）。est 来源返回 None——
        由回合收尾按 chars 在全量正文上截。空串前缀得到 ``"..."``：一个字没播出也要
        在轮次里留一条「她开口前就被切」的助手痕迹（OLLMV 同款），并保住
        assistant/user 的角色交替——只有一条孤零零的注记会让模型读不懂上下文。"""
        if not self.from_client or self.text is None:
            return None
        return self.text + "..."


@dataclass(frozen=True)
class HeardDecision:
    action: str
    record: HeardRecord | None


def decide_heard(existing: HeardRecord | None, obs: HeardObservation, *,
                 speech_id: str, played_ms: int | None,
                 est_text: str | None = None, est_chars: int = 0) -> HeardDecision:
    """(已有记录, 新观测) → 裁决。纯函数；调用方把结果原子化（SET NX / 进程内一次落库）。

    ``est_text``/``est_chars`` 是 est_ms 回落口径下由 ``SpeechPublisher`` 按段折算好的
    前缀（只有它知道声明过的段序列）——client 前缀在场时它们不参与。

    首次胜出：一个 turn 只有一条打开的 speech（``open_speech_id`` 权威），所以
    - 已有记录 + 同 speech_id → 重发（快照更晚也不换，§2 规则 3「以第一次入库为准」）；
    - 已有记录 + 不同 speech_id → 迟到的、属于另一条 speech 的前缀 → 丢弃本轮改写
      （那条 speech 已被作废，它的前缀再准也不属于这一轮的 memory）。
    """
    if existing is not None:
        if existing.speech_id == speech_id:
            return HeardDecision(ACTION_SKIP_DUPLICATE, existing)
        return HeardDecision(ACTION_SKIP_STALE, existing)

    if obs.key_present and obs.text is not None:
        rec = HeardRecord(text=obs.text, chars=len(obs.text), source=SOURCE_CLIENT,
                          truncated=obs.truncated, speech_id=speech_id, played_ms=played_ms,
                          problems=obs.problems)
        return HeardDecision(ACTION_WRITE_CLIENT, rec)

    # 键缺失或字段不合法：回落 est_ms。不合法（key_present 但 text=None）的 problems
    # 挂在记录上，消费侧会把它们带进日志——降级路径可观测（验收口径 §7）。
    rec = HeardRecord(text=est_text, chars=max(0, est_chars), source=SOURCE_EST, truncated=False,
                      speech_id=speech_id, played_ms=played_ms, problems=obs.problems)
    return HeardDecision(ACTION_WRITE_EST, rec)


def interrupt_note_id(assistant_message_id: int | str) -> str:
    """``[Interrupted by user]`` 注记在线程里的消息 id。

    独立命名空间（``n`` 前缀）：不能复用 ``a{message_id}``——那是助手正文的 id，
    注记是另一条消息；也不能撞 ``m`` 命名空间，否则历史手术会把它当消息表里的行。
    同一轮重复手术时这个 id 稳定，配合线程按 id 合并的语义天然幂等。
    """
    return f"n{assistant_message_id}"
