"""heard 前缀回传的纯决策层（契约 2026-11-28 §2/§5）。

不碰 Redis、不碰语音栈：只管三件事——
1. 解析 ``control.barge_in`` args 里的 ``heard_text``，**禁「静默无效」**：
   字段缺失走回落（老端），字段不合法必须显式记问题并可观测；
2. 幂等：同一 ``speech_id`` 的重复回传只生效一次，重发带不同的（更晚的）快照也不覆盖——**第一次入库为准**；
3. 乱序：迟到前缀不能覆盖更新的记录（键按 turn 划分 + 首次落库胜出）。
"""

from __future__ import annotations

import pytest

from companion.service.chat.heard import (
    ACTION_SKIP_DUPLICATE,
    ACTION_SKIP_STALE,
    ACTION_WRITE_CLIENT,
    ACTION_WRITE_EST,
    DECIDE_FIRST_WINS,
    HEARD_NOTE_TEXT,
    MAX_HEARD_CHARS,
    SOURCE_CLIENT,
    SOURCE_EST,
    HeardRecord,
    decide_heard,
    interrupt_note_id,
    parse_heard,
)


# ---------------------------------------------------------------- 解析（§2 规则 1/2）

def test_heard_text_absent_is_old_client_not_error():
    """键缺失 = 老端：回落 est_ms，不报错（契约 §2 规则 1）。"""
    obs = parse_heard({"speech_id": "sp_1", "played_ms": 800, "reason": "vad"})
    assert obs.key_present is False
    assert obs.text is None
    assert obs.problems == ()


def test_heard_text_empty_string_is_explicit_evidence_not_absence():
    """键存在 + 空串 = 这个端会回前缀，事实是「一个字没播出」——与缺失是两回事。"""
    obs = parse_heard({"speech_id": "sp_1", "played_ms": 12, "reason": "hand", "heard_text": ""})
    assert obs.key_present is True
    assert obs.text == ""
    assert obs.problems == ()


def test_heard_text_exact_prefix_is_kept_verbatim():
    obs = parse_heard({"speech_id": "sp_1", "played_ms": 900, "reason": "hand",
                       "heard_text": "她说出"})
    assert obs.key_present is True and obs.text == "她说出"
    assert obs.truncated is False and obs.problems == ()


def test_non_string_heard_text_is_reported_not_silently_ignored():
    """禁静默无效：非字符串的 heard_text 必须显式记问题（消费侧据此走回落 + 可见）。"""
    obs = parse_heard({"speech_id": "sp_1", "heard_text": 123})
    assert obs.key_present is True
    assert obs.text is None
    assert "heard_text_not_string" in obs.problems

    obs2 = parse_heard({"speech_id": "sp_1", "heard_text": None})
    assert obs2.key_present is True and "heard_text_not_string" in obs2.problems


def test_over_cap_heard_text_is_clamped_and_marked():
    long_text = "字" * (MAX_HEARD_CHARS + 500)
    obs = parse_heard({"speech_id": "sp_1", "heard_text": long_text})
    assert obs.text == "字" * MAX_HEARD_CHARS
    assert obs.clamped is True
    assert "heard_text_over_cap" in obs.problems


def test_truncated_flag_true_is_recorded():
    obs = parse_heard({"speech_id": "sp_1", "heard_text": "她说出", "heard_truncated": True})
    assert obs.truncated is True and obs.problems == ()


def test_non_bool_truncated_flag_is_reported_and_ignored_value():
    obs = parse_heard({"speech_id": "sp_1", "heard_text": "x", "heard_truncated": "yes"})
    assert obs.truncated is False
    assert "heard_truncated_not_bool" in obs.problems


def test_non_dict_args_is_a_problem_not_a_crash():
    obs = parse_heard(None)  # type: ignore[arg-type]
    assert obs.key_present is False and "args_not_dict" in obs.problems


# ---------------------------------------------------------------- 裁决（§2 规则 3/4）

def _obs_new_client(heard: str):
    return parse_heard({"speech_id": "sp_1", "played_ms": 900, "reason": "hand", "heard_text": heard})


def test_decide_writes_client_prefix_when_present():
    decision = decide_heard(None, _obs_new_client("她说出"), speech_id="sp_1", played_ms=900)
    assert decision.action == ACTION_WRITE_CLIENT
    assert decision.record.text == "她说出"
    assert decision.record.chars == len("她说出")
    assert decision.record.source == SOURCE_CLIENT


def test_decide_empty_prefix_is_still_a_client_record():
    """空串前缀也要落库：它是有价值的证据（她一个字没播出），不是「没有数据」。"""
    decision = decide_heard(None, _obs_new_client(""), speech_id="sp_1", played_ms=5)
    assert decision.action == ACTION_WRITE_CLIENT
    assert decision.record.text == "" and decision.record.chars == 0


def test_decide_falls_back_to_est_ms_when_key_absent():
    decision = decide_heard(None, parse_heard({"speech_id": "sp_1", "played_ms": 900}),
                            speech_id="sp_1", played_ms=900)
    assert decision.action == ACTION_WRITE_EST
    assert decision.record.source == SOURCE_EST


def test_decide_invalid_heard_falls_back_to_est_and_keeps_problem_visible():
    obs = parse_heard({"speech_id": "sp_1", "played_ms": 700, "heard_text": ["坏了"]})
    decision = decide_heard(None, obs, speech_id="sp_1", played_ms=700)
    assert decision.action == ACTION_WRITE_EST
    assert decision.record.problems == ("heard_text_not_string",)


def test_decide_duplicate_same_speech_id_keeps_first_record():
    """同一 speech_id 第二次到达（网络重发）：第一次入库的为准，第二次不覆盖。"""
    first = decide_heard(None, _obs_new_client("她说出"), speech_id="sp_1", played_ms=900)
    again = decide_heard(first.record, _obs_new_client("她说出更多内容"),
                         speech_id="sp_1", played_ms=1500)
    assert again.action == ACTION_SKIP_DUPLICATE
    assert again.record is first.record


def test_decide_stale_for_different_speech_id_on_same_turn():
    """同一个 turn 只有一条打开的 speech：换了 id 的迟到前缀不许改写这一轮的记录。"""
    first = decide_heard(None, _obs_new_client("她说出"), speech_id="sp_1", played_ms=900)
    late = decide_heard(first.record, _obs_new_client("另一句"), speech_id="sp_0", played_ms=100)
    assert late.action == ACTION_SKIP_STALE


def test_decide_est_record_is_not_upgraded_by_later_client_prefix():
    """键缺失先行落库后，同 speech_id 的迟到前缀同样被拒——turn 内一次手术，口径不来回摆。"""
    first = decide_heard(None, parse_heard({"speech_id": "sp_1", "played_ms": 900}),
                         speech_id="sp_1", played_ms=900)
    assert first.action == ACTION_WRITE_EST
    late = decide_heard(first.record, _obs_new_client("她说出"), speech_id="sp_1", played_ms=950)
    assert late.action == ACTION_SKIP_DUPLICATE


def test_decide_is_a_pure_function_of_arguments():
    obs = _obs_new_client("她说出")
    a = decide_heard(None, obs, speech_id="sp_1", played_ms=900)
    b = decide_heard(None, obs, speech_id="sp_1", played_ms=900)
    assert a.record == b.record


# ---------------------------------------------------------------- 线程注记（§5.2）

def test_interrupt_note_wording_is_fixed_for_prompt_contract():
    assert HEARD_NOTE_TEXT == "[Interrupted by user]"


def test_interrupt_note_id_is_stable_and_not_a_message_id():
    from companion.agent.brain.conversation import message_id_of

    assert interrupt_note_id(9) == interrupt_note_id(9)
    assert interrupt_note_id(9) != interrupt_note_id(10)
    # 不能撞进 m/a 命名空间（会被当成消息表里的行）
    assert message_id_of(interrupt_note_id(9)) is None


def test_heard_record_helpers_for_history_surgery():
    rec = HeardRecord(text="她说出", chars=3, source=SOURCE_CLIENT, truncated=False,
                      speech_id="sp_1", played_ms=900, problems=())
    assert rec.from_client is True
    assert rec.thread_text == "她说出..."

    empty = HeardRecord(text="", chars=0, source=SOURCE_CLIENT, truncated=False,
                        speech_id="sp_1", played_ms=5, problems=())
    # 契约 §2 规则 1 + OLLMV：空串前缀的线程形态是 "..."（切在开头的痕迹），不是全量
    assert empty.from_client is True and empty.thread_text == "..."

    est = HeardRecord(text=None, chars=4, source=SOURCE_EST, truncated=False,
                      speech_id="sp_1", played_ms=730, problems=())
    assert est.from_client is False and est.thread_text is None


def test_first_wins_constant_matches_redis_semantics():
    assert DECIDE_FIRST_WINS == "nx"
