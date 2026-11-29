"""heard 前缀回传的接线契约测试（2026-11-28 契约 §2/§5/§7 验收口径）。

决策层的纯函数语义在 ``test_heard_decision.py``；这里钉**接线**：
- ``control.barge_in`` 带 ``heard_text`` → memory 用它（原样、含空串）；
- 键缺失 → 回落 est_ms（与 11-24 契约 §2.2 一致）；
- 字段不合法 → 回落 + 日志留名（禁静默无效，降级可观测）；
- 同一 speech 只手术一次（重发不二次改写）；
- 手术形态：``heard + "..."`` + user 注记 ``[Interrupted by user]``（OLLMV 语义）。
"""

from __future__ import annotations

import logging
from typing import Any

import pytest

from companion.api.livekit.barge_in import BargeInRelay
from companion.api.livekit.speech_publisher import SpeechPublisher
from companion.service.chat.heard import (
    HEARD_NOTE_TEXT,
    HeardRecord,
    SOURCE_CLIENT,
    parse_heard,
)
from companion.service.chat.history import HistoryService


class _FakeBridge:
    def __init__(self) -> None:
        self.calls: list[tuple[str, Any]] = []

    async def speech_seg(self, speech_id: str, seg: Any) -> bool:
        self.calls.append(("seg", (speech_id, seg.idx)))
        return True

    async def speech_end(self, speech_id: str) -> bool:
        self.calls.append(("end", speech_id))
        return True

    async def cancel_speech(self, speech_id: str, reason: str = "user_barge_in") -> bool:
        self.calls.append(("cancel", (speech_id, reason)))
        return True


async def _open_speech(pub: SpeechPublisher, texts: tuple[str, ...], *, turn_id: str = "T1"):
    for t in texts:
        await pub.say(t, turn_id=turn_id)
    return pub.open_speech_id


# ------------------------------------------------ publisher 口径（§5 替换点 1/2）

async def test_client_prefix_wins_over_est_verbatim():
    """heard_text 在场：原样用它，不拿 played_ms 再估一遍覆盖（§2 规则 4）。

    played_ms 故意给到能折算出更长前缀的位置——裁决必须仍取端侧文本。
    """
    pub = SpeechPublisher(_FakeBridge())  # type: ignore[arg-type]
    await _open_speech(pub, ("第一句完整的话。", "第二句也没播完。"))
    prefix = await pub.cancel(played_ms=99_999,
                              heard=parse_heard({"heard_text": "第一句完整的话。第二句也"}))
    assert prefix is not None
    assert prefix.text == "第一句完整的话。第二句也"
    assert prefix.chars == len("第一句完整的话。第二句也")
    assert prefix.source == SOURCE_CLIENT


async def test_empty_heard_is_evidence_not_missing():
    """空串 = 「一个字没播出」的事实：source=client、chars=0，不走 est 回落。"""
    pub = SpeechPublisher(_FakeBridge())  # type: ignore[arg-type]
    await _open_speech(pub, ("她本来要说很多。",))
    prefix = await pub.cancel(played_ms=1, heard=parse_heard({"heard_text": ""}))
    assert prefix is not None
    assert prefix.text == "" and prefix.chars == 0 and prefix.source == SOURCE_CLIENT


async def test_missing_key_falls_back_to_est_ms():
    """老端缺键：按 played_ms 折算 est（11-24 契约 §2.2 原行为）。

    每段 4 字 → est ≈ 727ms（5.5 字/秒）。played_ms=800 = 第一句播完 + 第二句开了个
    头但按比例不足 1 字 → 前缀就是第一句。
    """
    pub = SpeechPublisher(_FakeBridge())  # type: ignore[arg-type]
    await _open_speech(pub, ("第一句。", "第二句。"))
    args = {"speech_id": "whatever", "played_ms": 800, "reason": "vad"}
    prefix = await pub.cancel(played_ms=args["played_ms"], heard=parse_heard(args))
    assert prefix is not None
    assert prefix.source == "est_ms"
    assert prefix.text == "第一句。"


async def test_invalid_heard_falls_back_and_is_logged(caplog):
    """禁静默无效：字段坏了要显式回落 + 日志留名（验收口径 §7）。"""
    pub = SpeechPublisher(_FakeBridge())  # type: ignore[arg-type]
    await _open_speech(pub, ("第一句。", "第二句。"))
    with caplog.at_level(logging.WARNING, logger="companion.api.livekit.speech_publisher"):
        prefix = await pub.cancel(played_ms=1500, heard=parse_heard({"heard_text": 123}))
    assert prefix is not None and prefix.source == "est_ms"
    assert any("heard_text_not_string" in r.getMessage() or "heard_text_not_string" in str(r.args)
               for r in caplog.records)


async def test_truncated_flag_is_carried():
    pub = SpeechPublisher(_FakeBridge())  # type: ignore[arg-type]
    await _open_speech(pub, ("够长的一段话够长的一段话。",))
    prefix = await pub.cancel(heard=parse_heard({"heard_text": "够长的一段", "heard_truncated": True}))
    assert prefix is not None
    assert prefix.source == SOURCE_CLIENT and prefix.truncated is True


async def test_second_cancel_for_same_speech_is_no_prefix_note():
    """§2 规则 3「手术只生效一次」：作废后 open_speech 清空，重发只收到 None。"""
    pub = SpeechPublisher(_FakeBridge())  # type: ignore[arg-type]
    await _open_speech(pub, ("说一句。",))
    first = await pub.cancel(heard=parse_heard({"heard_text": "说一句"}))
    again = await pub.cancel(heard=parse_heard({"heard_text": "说一句的更晚快照"}))
    assert first is not None and first.text == "说一句"
    assert again is None


# ------------------------------------------------ relay 端到端（barge args → 回合状态）

class _Session:
    def __init__(self) -> None:
        self.interrupts = 0

    def interrupt(self, *, force: bool = False) -> None:
        self.interrupts += 1


class _Pipeline:
    def __init__(self) -> None:
        self.cancels = 0

    async def cancel(self) -> None:
        self.cancels += 1


class _Control:
    def __init__(self) -> None:
        self.prefixes: list[dict[str, Any]] = []

    async def note_spoken_prefix(self, *, turn_id: str, chars: int, text=None,
                                 source="est_ms", truncated=False) -> None:
        self.prefixes.append({"turn_id": turn_id, "chars": chars, "text": text,
                              "source": source, "truncated": truncated})


def _relay_with_real_publisher() -> tuple[BargeInRelay, _FakeBridge, SpeechPublisher, _Control]:
    bridge = _FakeBridge()
    pub = SpeechPublisher(bridge)  # type: ignore[arg-type]
    control = _Control()
    relay = BargeInRelay(_Session(), pub, pipeline=_Pipeline(), control=control, cooldown_s=0.0)
    return relay, bridge, pub, control


async def test_relay_end_to_end_records_client_text_source_and_truncated():
    relay, bridge, pub, control = _relay_with_real_publisher()
    await pub.say("第一句要说的话。", turn_id="T42")
    await relay({"speech_id": "sp_x", "played_ms": 500, "reason": "hand",
                 "heard_text": "第一句要", "heard_truncated": True})
    assert control.prefixes == [{"turn_id": "T42", "chars": len("第一句要"), "text": "第一句要",
                                 "source": SOURCE_CLIENT, "truncated": True}]
    assert any(c[0] == "cancel" for c in bridge.calls)


async def test_relay_resend_within_same_speech_notes_once():
    """端侧重发（网络抖动）：第一次落库为准，第二次 publisher 已无可作废 → 不再 note。"""
    bridge = _FakeBridge()
    pub = SpeechPublisher(bridge)  # type: ignore[arg-type]
    control = _Control()
    relay = BargeInRelay(_Session(), pub, pipeline=_Pipeline(), control=control, cooldown_s=0.0)
    await pub.say("只说一句。", turn_id="T7")
    await relay({"speech_id": "sp_1", "played_ms": 300, "reason": "vad", "heard_text": "只说"})
    await relay({"speech_id": "sp_1", "played_ms": 900, "reason": "vad", "heard_text": "只说一句。"})
    assert len(control.prefixes) == 1
    assert control.prefixes[0]["text"] == "只说"  # 第一次入库的为准


async def test_relay_old_client_notes_est_without_text():
    """老端（无 heard_text）：note 带 est chars、text=None、source=est_ms——收尾按 chars 截全量。"""
    bridge = _FakeBridge()
    pub = SpeechPublisher(bridge)  # type: ignore[arg-type]
    control = _Control()
    relay = BargeInRelay(_Session(), pub, pipeline=_Pipeline(), control=control, cooldown_s=0.0)
    await pub.say("第一句。", turn_id="T9")
    await relay({"speech_id": "sp_1", "played_ms": 1500, "reason": "vad"})
    assert len(control.prefixes) == 1
    note = control.prefixes[0]
    assert note["source"] == "est_ms" and note["text"] is None
    assert note["chars"] == len("第一句。")


# ------------------------------------------------ 线程手术（§5.2 / OLLMV 语义）

class _Conversation:
    def __init__(self) -> None:
        self.appended: list[tuple[str, str, str]] = []  # (role, lc_id, text)

    async def append_assistant(self, *, session_id: int, lc_id: str, text: str) -> None:
        self.appended.append(("assistant", lc_id, text))

    async def append_user(self, *, session_id: int, lc_id: str, text: str) -> None:
        self.appended.append(("user", lc_id, text))


class _NoOp:
    async def acquire_lock(self, *, session_id: int, owner: str) -> bool:
        return True

    async def release_lock(self, *, session_id: int, owner: str) -> None:
        pass


def _history(conv: _Conversation) -> HistoryService:
    return HistoryService(messages=_NoOp(), control=_NoOp(), conversation=conv)  # type: ignore[arg-type]


async def test_surgery_writes_heard_prefix_and_interrupt_note():
    conv = _Conversation()
    rec = HeardRecord(text="她说出", chars=3, source=SOURCE_CLIENT, truncated=False,
                      speech_id="sp_1", played_ms=900, problems=())
    await _history(conv).note_interrupted_heard(session_id=5, assistant_message_id=9, record=rec)
    assert conv.appended == [
        ("assistant", "a9", "她说出..."),
        ("user", "n9", "[Interrupted by user]"),
    ]


async def test_surgery_empty_heard_marks_cut_at_start():
    """一个字没播出：助手痕迹是 "..."（切在开头），注记照加；不是静默跳过。"""
    conv = _Conversation()
    rec = HeardRecord(text="", chars=0, source=SOURCE_CLIENT, truncated=False,
                      speech_id="sp_1", played_ms=2, problems=())
    await _history(conv).note_interrupted_heard(session_id=5, assistant_message_id=9, record=rec)
    assert conv.appended == [
        ("assistant", "a9", "..."),
        ("user", "n9", HEARD_NOTE_TEXT),
    ]


async def test_surgery_ignores_est_records():
    """est 回落走旧的 note_interrupted 路径——heard 手术只认端侧证据，别叠两次。"""
    conv = _Conversation()
    rec = HeardRecord(text=None, chars=4, source="est_ms", truncated=False,
                      speech_id="sp_1", played_ms=730, problems=())
    await _history(conv).note_interrupted_heard(session_id=5, assistant_message_id=9, record=rec)
    assert conv.appended == []
