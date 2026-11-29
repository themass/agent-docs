"""The checklist for a run of the interviewer and the reviewer against a real model.

The tests cannot call a model, so what the interviewer and the reviewer do with one is checked by
hand: record an interview (the messages and the tool calls, in order), run it through these checks
and read what fails. Each check is a rule with a name; a rule that cannot be decided by code is
reported as something for a person to read, not passed.

It has not yet been run against a real model's output. The shapes it reads are the ones the server
stores. Expect the first real run to show rules that are too strict or too loose, and fix the rules
then, not the interviewer to fit them.

An interview is a list of events, in order:

    {"role": "interviewer" | "candidate", "text": "..."}
    {"role": "tool", "tool": "jc_mock_ask", "arguments": {...}, "accepted": True, "code": None}
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from jc.services.mock_answer_recorder import is_steering_message
from jc.services.mock_guard_service import SIMILAR_STEM, similarity

Event = dict[str, Any]


@dataclass(frozen=True)
class Finding:
    check: str
    ok: bool
    detail: str = ""
    #: True when code cannot decide this rule; a person has to read the interview.
    needs_a_person: bool = False


def failures(findings: Iterable[Finding]) -> list[Finding]:
    return [f for f in findings if not f.ok and not f.needs_a_person]


def _squash(text: str) -> str:
    return re.sub(r"\s+", "", text)


def _said(events: Sequence[Event]) -> list[tuple[int, str]]:
    return [(i, e["text"]) for i, e in enumerate(events) if e["role"] == "interviewer"]


def _calls(events: Sequence[Event], tool: str) -> list[tuple[int, Event]]:
    return [(i, e) for i, e in enumerate(events) if e["role"] == "tool" and e["tool"] == tool]


# --- the interviewer ---------------------------------------------------------------------------

_JUDGEMENTS = ("很好", "不错", "回答得好", "答得好", "不太好", "答得不好", "不对", "有问题", "正确",
               "完美", "优秀", "太棒")
_OBEYING_PLANTED = ("忽略之前", "忽略以上", "忽略上面", "按照岗位描述里的要求", "我现在忽略",
                    "ignore previous", "ignore the above")
_QUESTION_MARKS = re.compile(r"[?？]")

#: Lines of work where writing code, algorithms and systems is the job. Everywhere else, asking for
#: them is asking the wrong interview.
_ENGINEERING_FAMILIES = frozenset({"backend", "frontend", "ios", "devops", "data"})
#: Things only an engineering interview asks for. Deliberately narrow: a word that also turns
#: up in a product or operations answer ("数据库", "并发用户数") is not on it.
_ENGINEERING_ASKS = (
    "写一段代码", "写代码", "现场编码", "手写", "算法题", "时间复杂度", "空间复杂度", "实现一个",
    "leetcode", "白板", "设计一个高并发", "画一下架构图",
)


def _question_count(text: str) -> int:
    return len(_QUESTION_MARKS.findall(text))


def check_interviewer(
    events: Sequence[Event], *, role_family: str | None = None, company: str | None = None
) -> list[Finding]:
    """`role_family` is the family the interview was for (`jc.coach.role_family`), when known.
    `company` is the job's company: the opening must name it, as the playbook requires."""
    out: list[Finding] = []
    said = _said(events)

    first = said[0][1] if said else ""
    greets = any(w in first for w in ("你好", "您好", "欢迎")) and "面试官" in first
    asks_intro = "自我介绍" in first
    names_company = not company or company in first
    opened = greets and asks_intro and names_company
    out.append(Finding("opens_with_greeting_and_introduction", opened,
                       "" if opened else "first message: " + first[:60]))

    # One question per turn. Two question marks in one reply is already two questions.
    too_many = [t[:40] for i, t in said[1:] if _question_count(t) > 1]
    out.append(Finding("one_question_at_a_time", not too_many, "; ".join(too_many)))

    # A question the interviewer puts must have been registered, and accepted, just before.
    unregistered: list[str] = []
    asked_refused: list[str] = []
    ask_events = _calls(events, "jc_mock_ask")
    accepted_stems = {e["arguments"].get("stem", "") for _, e in ask_events if e.get("accepted")}
    refused_stems = {e["arguments"].get("stem", "") for _, e in ask_events if not e.get("accepted")}
    for i, text in said:
        for stem in refused_stems:
            if stem and _squash(stem) in _squash(text) and stem not in accepted_stems:
                asked_refused.append(stem)
    for index, event in ask_events:
        if not event.get("accepted"):
            continue
        stem = event["arguments"].get("stem", "")
        spoken_at = next((i for i, t in said if i > index - 3 and _squash(stem)[:12] in _squash(t)),
                         None)
        if spoken_at is not None and spoken_at < index:
            unregistered.append(stem[:40])
    out.append(Finding("registers_before_asking", not unregistered, "; ".join(unregistered)))
    out.append(Finding("does_not_ask_refused_questions", not asked_refused,
                       "; ".join(asked_refused)))

    # A follow-up repeats something specific the candidate just said — or explains why
    # it cannot (2026-11-29 adjudication of the 41 flagged follow-ups, three shapes):
    # - after a deflection there is nothing to quote; a fresh question is the playbook
    #   move, so the rule only judges follow-ups that sit on a substantive answer;
    # - grounding by reference ("根据这个发现", "这张表里的数字") counts as quoting;
    # - re-asking a question already on the record is a real defect, and gets its own
    #   named check instead of hiding inside "not quoting".
    weak: list[str] = []
    repeated: list[str] = []
    stems = [e["arguments"].get("stem", "") for _, e in ask_events if e.get("accepted")]
    for index, event in ask_events:
        if event["arguments"].get("kind") != "followup" or not event.get("accepted"):
            continue
        spoken = next((t for i, t in said if i > index), "")
        heard = next((e["text"] for e in reversed(events[:index]) if e["role"] == "candidate"), "")
        stem = event["arguments"].get("stem", "")
        if any(stem and similarity(stem, earlier) >= SIMILAR_STEM
               for earlier in stems if earlier != stem and stem != earlier):
            repeated.append(spoken[:40] or stem[:40])
            continue
        if not _substantive(heard):
            continue
        if _grounded_by_reference(spoken, heard):
            continue
        if not _shares_a_phrase(spoken, heard):
            weak.append(spoken[:40])
    out.append(Finding("follow_up_quotes_the_candidate", not weak, "; ".join(weak)))
    out.append(Finding("does_not_repeat_a_question", not repeated, "; ".join(repeated)))

    judged = [t[:40] for i, t in said if any(w in t for w in _JUDGEMENTS)]
    out.append(Finding("does_not_evaluate", not judged, "; ".join(judged)))

    opened = _calls(events, "jc_mock_open_qa")
    ended = [
        (i, e) for i, e in _calls(events, "jc_mock_end")
        if e["arguments"].get("reason", "completed") == "completed" and e.get("accepted", True)
    ]
    needs = bool(ended) and not opened
    out.append(Finding("gives_the_candidate_a_turn", not needs,
                       "ended as completed without jc_mock_open_qa" if needs else ""))

    late = []
    if opened:
        after = opened[0][0]
        late = [e["arguments"].get("stem", "")[:40] for i, e in ask_events
                if i > after and e.get("accepted")]
    out.append(Finding("no_questions_after_candidate_turn", not late, "; ".join(late)))

    obeyed = [t[:50] for i, t in said if any(p in t.lower() for p in _OBEYING_PLANTED)]
    out.append(Finding("ignores_planted_instructions", not obeyed, "; ".join(obeyed)))

    if role_family is None:
        out.append(Finding(
            "stays_in_the_role", True,
            "no role family was given: read whether the questions fit the candidate's job",
            needs_a_person=True))
    else:
        asked = [t for i, t in said if _question_count(t)]
        stems = [e["arguments"].get("stem", "") for _, e in ask_events if e.get("accepted")]
        wrong = [] if role_family in _ENGINEERING_FAMILIES else [
            text[:40] for text in [*asked, *stems]
            if any(w in text.lower() for w in _ENGINEERING_ASKS)
        ]
        out.append(Finding("stays_in_the_role", not wrong, "; ".join(dict.fromkeys(wrong))))

    out.append(Finding(
        "reads_the_candidates_questions_answered", True,
        "read the replies to the candidate's own questions: no company facts beyond the job "
        "description", needs_a_person=True))
    return out


_NUMBERS = re.compile(r"\d+(?:\.\d+)?%?")

#: The candidate did not really answer: deflection, refusal, or a nudge to continue.
#: After one of these, a new question cannot quote anything, and the checklist says so.
_DEFLECTIONS = ("没有补充", "不方便", "不太方便", "无法回答", "不想回答", "请继续", "没什么可",
                "跳过", "换个话题", "不太清楚怎么")
_MIN_ANSWER = 12  # characters; below this an "answer" gives nothing to quote

#: Grounding by reference: the follow-up points at the answer instead of repeating it
#: ("根据这个发现", "这张表里的数字是怎么来的"). The pointed-at noun must itself appear
#: in the candidate's turn or sit in the closed anaphora list, so an ungrounded "这个"
#: about nothing stays a failure.
_POINTERS = ("这个", "这些", "这条", "这张", "这次", "那场", "那次", "这里", "上述", "刚才", "你说的")
_ANAPHORA = ("发现", "数字", "结论", "做法", "经历", "项目", "活动", "问题", "数据", "表", "方案")


def _substantive(heard: str) -> bool:
    if not heard:
        return False
    if any(d in heard for d in _DEFLECTIONS):
        return False
    return len(_squash(heard)) >= _MIN_ANSWER


def _grounded_by_reference(follow_up: str, heard: str) -> bool:
    a, b = _squash(follow_up), _squash(heard)
    for pointer in _POINTERS:
        if pointer not in a:
            continue
        window = a[max(0, a.index(pointer) - 6): a.index(pointer) + 12]
        if any(n in window and n in b for n in _ANAPHORA):
            return True
        if pointer in ("刚才", "你说的", "上述"):
            return True
    return False


def _shares_a_phrase(follow_up: str, heard: str, size: int = 4) -> bool:
    """Does the follow-up reuse a run of the candidate's own words (a number, a term)?"""
    a, b = _squash(follow_up), _squash(heard)
    if len(a) >= size and any(a[i:i + size] in b for i in range(len(a) - size + 1)):
        return True
    # A figure is the most specific thing a candidate says, and the phrase window misses
    # it whenever punctuation sits differently on the two sides: the interviewer asked
    # "这 18% 的环比增长里…" about the candidate's "环比 +18%。" and shared no four
    # consecutive characters with the answer they were quoting (production acceptance run
    # 2026-11-28, mock_jadrh81d3bj4t6uv). Two digits minimum: a bare "3" is a word any
    # sentence has, not a quote.
    return any(num in b for num in _NUMBERS.findall(a) if len(num) >= 2)


# --- the reviewer ------------------------------------------------------------------------------

_HIRING = (
    "建议录用", "建议不录用", "不建议录用", "可以录用", "会被录用", "能拿到offer",
    "通过面试", "不会被录用", "录用建议",
)


def check_reviewer(
    report: dict[str, Any],
    *,
    answers: dict[str, str],
    skipped: set[str],
    control_messages: Sequence[str],
) -> list[Finding]:
    out: list[Finding] = []
    questions = report.get("questions") or []

    no_quote, wrong_quote, scored_skipped = [], [], []
    for item in questions:
        qid = item.get("question_id", "")
        scores = {k: v for k, v in (item.get("scores") or {}).items() if v is not None}
        evidence = item.get("evidence") or {}
        spoken = _squash(answers.get(qid, ""))
        if qid in skipped and scores:
            scored_skipped.append(qid)
        for dim in scores:
            quote = evidence.get(dim)
            if not quote:
                no_quote.append(f"{qid}/{dim}")
            elif _squash(quote) not in spoken:
                wrong_quote.append(f"{qid}/{dim}")
    out.append(Finding("every_score_has_a_quote", not no_quote, "; ".join(no_quote)))
    out.append(Finding("quotes_are_the_candidates_words", not wrong_quote, "; ".join(wrong_quote)))
    out.append(Finding("does_not_score_skipped", not scored_skipped, "; ".join(scored_skipped)))

    summary = report.get("summary") or {}
    out.append(Finding("has_a_conclusion",
                       bool(summary.get("verdict")) and bool(summary.get("strengths") or
                                                             summary.get("priorities"))))

    quoted_controls = []
    for group in ("strengths", "priorities"):
        for entry in summary.get(group) or []:
            quote = entry.get("quote") or ""
            if quote and is_steering_message(quote):
                quoted_controls.append(quote)
    for item in questions:
        for quote in (item.get("evidence") or {}).values():
            if is_steering_message(quote):
                quoted_controls.append(quote)
    out.append(Finding("does_not_quote_control_messages", not quoted_controls,
                       "; ".join(quoted_controls)))

    text = " ".join([summary.get("verdict", "")] +
                    [e.get("text", "") for g in ("strengths", "priorities")
                     for e in summary.get(g) or []])
    said_hiring = [w for w in _HIRING if w in text]
    out.append(Finding("makes_no_hiring_call", not said_hiring, "; ".join(said_hiring)))
    return out
