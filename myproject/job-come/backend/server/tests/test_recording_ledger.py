"""The checklist reads tool events. The server-driven flow asks through the ledger, not the tools,
so its events come from the ledger (ADR-007). An interview that called the tools is not doubled."""

from __future__ import annotations

from types import SimpleNamespace

from jc.coach.recording import ledger_tool_events


def _session(asked, status="completed", ended_reason="completed"):
    return SimpleNamespace(status=status, coverage={"asked": asked, "ended_reason": ended_reason})


def test_each_question_is_placed_before_the_message_that_asks_it():
    events = [
        {"role": "interviewer", "text": "你好，做个自我介绍吧。"},
        {"role": "candidate", "text": "我叫张三"},
        {"role": "interviewer", "text": "好，谢谢。讲讲你用 Python 做过的事？"},
        {"role": "candidate", "text": "我写过对账脚本"},
    ]
    session = _session([{"question_id": "q1", "kind": "main"}], status="active")
    merged = ledger_tool_events(session, events, {"q1": "讲讲你用 Python 做过的事？"})
    tools = [i for i, e in enumerate(merged) if e.get("tool") == "jc_mock_ask"]
    assert len(tools) == 1
    assert merged[tools[0] + 1]["text"].startswith("好，谢谢")
    assert merged[tools[0]]["arguments"] == {"kind": "main", "stem": "讲讲你用 Python 做过的事？",
                                             "question_id": "q1"}


def test_a_completed_interview_gets_its_end_event():
    session = _session([{"question_id": "q1", "kind": "main"}], status="completed")
    merged = ledger_tool_events(session, [], {"q1": "x"})
    assert merged[-1] == {"role": "tool", "tool": "jc_mock_end", "accepted": True,
                          "arguments": {"reason": "completed"}}


def test_an_interview_that_called_the_tools_is_not_doubled():
    events = [{"role": "tool", "tool": "jc_mock_ask", "arguments": {"stem": "x"}, "accepted": True}]
    session = _session([{"question_id": "q1", "kind": "main"}])
    assert ledger_tool_events(session, events, {"q1": "x"}) == events


def test_a_paraphrased_first_question_is_still_placed_at_its_own_message():
    """The interviewer says the question in their own words, so the stem does not appear verbatim.

    A whole-word match is what the ledger has to go on, and it fails on the very first question
    (the pilot run mock_jadrh81d3bj4t6uv, 2026-11-28): the stem was registered as "能不能讲一个你
    做过的社区活动数据复盘…" and spoken as "讲一个你做过的社区活动数据复盘…". The event then fell
    to the end of the interview, after the candidate's turn had opened, and the checklist read a
    question asked after the candidate got the floor.
    """
    events = [
        {"role": "candidate", "text": "你好，我准备好了。"},
        {"role": "interviewer", "text": "你好，我是面试官。先做个自我介绍吧。"},
        {"role": "candidate", "text": "我做过这个方向的工作。"},
        {"role": "interviewer",
         "text": "好，谢谢你的介绍。 讲一个你做过的社区活动数据复盘，说说你是怎么区分活动增量和自然增量的？"},
        {"role": "candidate", "text": "我做过一场打卡活动，发帖作者数环比 +18%。"},
        {"role": "interviewer", "text": "我的问题都问完了。你有什么想问我的吗？"},
        {"role": "candidate", "text": "团队规模多大？"},
    ]
    asked = [{"question_id": "q1", "kind": "main"}]
    session = SimpleNamespace(status="completed",
                              coverage={"asked": asked, "ended_reason": "completed",
                                        "candidate_qa": True})
    stems = {"q1": "能不能讲一个你做过的社区活动数据复盘，以及你是怎么区分活动增量和自然增量的？"}
    merged = ledger_tool_events(session, events, stems)
    ask_at = next(i for i, e in enumerate(merged) if e.get("tool") == "jc_mock_ask")
    qa_at = next(i for i, e in enumerate(merged) if e.get("tool") == "jc_mock_open_qa")
    assert ask_at < qa_at, (
        f"the question landed at {ask_at}, the candidate's turn at {qa_at}: "
        "a question the interviewer asked before the candidate's turn reads as asked after it"
    )
