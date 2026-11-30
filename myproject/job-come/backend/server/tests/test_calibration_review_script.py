"""`scripts/calibration_review.py` — the reviewer run that fills `machine.scores`.

The seed's `machine.scores` may only hold what the *current production reviewer* said, so the
script's job is assembly and validation, never invention. These tests keep the model out of the
loop (an injected caller) and pin the four things that make the filled file trustworthy:

- the prompt is the reviewer's own production text — SKILL.md contract plus the always-loaded
  rubric plus this sample's role-family block — with the sample's answers, JD must-haves and
  synthetic resume handed to it as the two tool payloads the agent would have read;
- what comes back goes through `validate_report()`, so an evidence quote the candidate did not say
  loses its score, and a row whose every score was rejected keeps `{}` and is listed as failed
  (nothing is written for it);
- a question the seed left empty (skipped) is never offered as something to score, and never gets
  a score back;
- one bad row does not stop the rest, and a filled file is something `load_samples()` reads end to
  end — measured on a temporary copy, because the real seed must never carry a made-up number.
"""

from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
from typing import Any

from jc.coach.calibration import load_samples

SERVER_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = SERVER_ROOT / "scripts" / "calibration_review.py"
SEED = SERVER_ROOT / "calibration" / "seed-2026-11.jsonl"

DIMS = ("structure", "relevance", "depth", "communication", "reflection")


def _load_script():
    assert SCRIPT.is_file(), f"missing {SCRIPT}"
    spec = importlib.util.spec_from_file_location("calibration_review", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys_modules = __import__("sys").modules
    sys_modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


runner = _load_script()


def _rows() -> list[dict[str, Any]]:
    return [json.loads(line) for line in SEED.read_text(encoding="utf-8").splitlines()
            if line.strip()]


class FakeCaller:
    """Stands in for the reviewer model call; records everything it was asked."""

    def __init__(self, build) -> None:
        self.build = build
        self.calls: list[dict[str, Any]] = []

    async def __call__(self, *, sample_id: str, system: str, user: str) -> dict[str, Any]:
        self.calls.append({"sample_id": sample_id, "system": system, "user": user})
        return self.build(sample_id)


def _verbatim_report(row: dict[str, Any]) -> dict[str, Any]:
    """A report whose every quote is copied out of the answer it scores, so nothing is rejected."""
    answers = row["machine"]["answers"]
    questions = []
    for qid, text in answers.items():
        if not text.strip():
            continue
        quote = text[:20]
        questions.append({
            "question_id": qid,
            "scores": {dim: 6 for dim in DIMS},
            "evidence": {dim: quote for dim in DIMS},
        })
    return {"questions": questions, "summary": {"verdict": "（合成）整体还行。"}}


def _scored_rows(rows: list[dict[str, Any]], results) -> list[dict[str, Any]]:
    """Rows with each row's machine.scores replaced by what the run produced."""
    by_id = {result.sample_id: result for result in results}
    out = []
    for row in rows:
        result = by_id.get(row["id"])
        if result is not None and result.failure is None:
            row = {**row, "machine": {**row["machine"], "scores": result.scores}}
        out.append(row)
    return out


# --- the prompt the reviewer is given -------------------------------------------------------------


async def test_the_prompt_is_the_production_reviewer_text_plus_the_samples_own_material():
    rows = _rows()
    row = next(r for r in rows if r["id"] == "synth-pm-mid-001")
    caller = FakeCaller(lambda sid: _verbatim_report(row))
    await runner.review_row(row, caller=caller)

    system = caller.calls[0]["system"]
    # The SKILL.md contract, the always-loaded rubric, and the family's interview view — the same
    # three layers a production reviewer run gets through `build_standing_block`.
    assert "独立评审" in system
    assert "模拟面试评分标准（五维，1–10 分）" in system
    assert "证据优先" in system
    assert "这场面试的岗位族" in system
    assert "技能与方法" in system

    user = caller.calls[0]["user"]
    assert "jc_mock_session_history" in user and "jc_profile_get" in user
    assert row["machine"]["answers"]["q1"] in user
    resume = (SERVER_ROOT / "tests" / "regression_assets" / "resumes" / "sample_pm_zh.txt")
    # The profile arrives as the JSON `jc_profile_get` returns, so its text shows up escaped.
    assert json.dumps(resume.read_text(encoding="utf-8"), ensure_ascii=False)[1:-1] in user
    payload = runner.history_payload(row)
    assert payload["job"]["must_have"], payload["job"]
    assert payload["job"]["must_have"][0] in user
    assert payload["level"]["key"] == "mid" and payload["level"]["depth"] in user
    assert payload["style"], payload


async def test_every_sample_maps_to_a_resume_and_to_a_jd_whose_must_have_count_matches_coverage():
    for row in _rows():
        job = runner.job_for(row)
        assert job["company"] and job["title"], row["id"]
        assert len(job["must_have"]) == row["coverage"]["total"], (row["id"], job["must_have"])
        assert runner.resume_for(row).strip(), row["id"]


async def test_the_scoring_doc_supplies_a_stem_for_every_question_the_seed_asked():
    stems = runner.load_stems()
    for row in _rows():
        for qid in row["machine"]["answers"]:
            assert stems[row["id"]][qid].strip(), (row["id"], qid)


# --- skipped and empty answers are never offered as answers ---------------------------------------


async def test_a_question_the_seed_left_empty_is_never_offered_and_never_scored():
    row = next(r for r in _rows() if r["id"] == "synth-devops-mid-008")
    caller = FakeCaller(lambda sid: _verbatim_report(row))
    result = await runner.review_row(row, caller=caller)

    history = runner.history_payload(row)
    by_id = {turn["question_id"]: turn for turn in history["turns"]}
    assert by_id["q1"]["skipped"] is False and by_id["q1"]["user_answer"]
    for qid in ("q2", "q3", "q4"):
        assert by_id[qid]["skipped"] is True
        assert by_id[qid]["user_answer"] is None, "空回答不能当成可评分的回答送出去"
    assert '"user_answer": ""' not in caller.calls[0]["user"]
    assert set(result.scores) == {"q1"}, result.scores
    assert result.failure is None


async def test_a_report_that_scores_a_skipped_question_is_told_that_question_is_not_scorable():
    row = next(r for r in _rows() if r["id"] == "synth-devops-junior-009")

    def build(sample_id: str) -> dict[str, Any]:
        report = _verbatim_report(row)
        report["questions"].append({
            "question_id": "q3",
            "scores": {dim: 1 for dim in DIMS},
            "evidence": {dim: "没答过的一段话" for dim in DIMS},
        })
        return report

    result = await runner.review_row(row, caller=FakeCaller(build))
    assert "q3" not in result.scores, result.scores
    assert any("stray_question_ids" in note for note in result.notes), result.notes


# --- the validate_report gate, including the reject side ------------------------------------------


async def test_a_row_whose_evidence_is_not_the_candidates_own_words_keeps_empty_scores():
    row = next(r for r in _rows() if r["id"] == "synth-data-junior-011")

    def build(sample_id: str) -> dict[str, Any]:
        report = _verbatim_report(row)
        for question in report["questions"]:
            question["evidence"] = {dim: "这段回答里根本没有这句话" for dim in DIMS}
        return report

    result = await runner.review_row(row, caller=FakeCaller(build))
    assert result.scores == {}
    assert result.failure == "no_scored_dimension"
    assert any(note.startswith("rejected_evidence:") for note in result.notes), result.notes


async def test_a_partial_evidence_rejection_keeps_the_surviving_scores_and_says_what_was_dropped():
    row = next(r for r in _rows() if r["id"] == "synth-backend-junior-005")

    def build(sample_id: str) -> dict[str, Any]:
        report = _verbatim_report(row)
        for question in report["questions"]:
            question["evidence"]["depth"] = "回答里没有这句话"
        return report

    result = await runner.review_row(row, caller=FakeCaller(build))
    assert result.failure is None
    for scores in result.scores.values():
        assert scores["depth"] is None
        assert scores["structure"] == 6
    assert any(note.startswith("rejected_evidence:") for note in result.notes)


async def test_a_malformed_report_is_a_failed_row_not_a_crash_and_the_others_still_run():
    rows = _rows()[:3]
    by_id = {row["id"]: row for row in rows}

    def build(sample_id: str) -> dict[str, Any]:
        if sample_id == rows[1]["id"]:
            raise ValueError("not json at all")
        return _verbatim_report(by_id[sample_id])

    results = await runner.review_rows(rows, caller=FakeCaller(build))
    by_id = {r.sample_id: r for r in results}
    assert by_id[rows[1]["id"]].failure.startswith("reviewer_call_failed")
    assert by_id[rows[1]["id"]].scores == {}
    assert by_id[rows[0]["id"]].failure is None and by_id[rows[2]["id"]].failure is None


# --- what lands in the file -----------------------------------------------------------------------


async def test_the_filled_file_is_a_calibration_set_load_samples_can_read(tmp_path):
    rows = _rows()
    caller = FakeCaller(lambda sid: _verbatim_report(next(r for r in rows if r["id"] == sid)))
    results = await runner.review_rows(rows, caller=caller)
    assert all(r.failure is None for r in results), [r.failure for r in results]

    # The human placeholders are scored only in this throwaway copy: the checked-in seed must keep
    # them null until a person does it (calibration/README.md「人先打分」).
    scored = []
    for row in _scored_rows(rows, results):
        row = copy.deepcopy(row)
        for dim in DIMS:
            row["human"]["dimensions"][dim] = 5
        row["human"]["tier"] = "ready"
        scored.append(row)

    path = tmp_path / "seed-filled.jsonl"
    runner.write_rows(path, scored)
    samples = load_samples(path)
    assert len(samples) == 12
    by_id = {s.id: s for s in samples}
    assert by_id["synth-devops-mid-008"].machine.scores == {
        "q1": {dim: 6.0 for dim in DIMS}}
    assert set(by_id["synth-pm-mid-001"].machine.scores) == {"q1", "q2", "q3"}


async def test_dry_run_leaves_the_checked_in_seed_byte_identical():
    before = SEED.read_bytes()
    code = await runner.main(["--samples", str(SEED), "--dry-run", "--caller", "fake"])
    assert code == 0
    assert SEED.read_bytes() == before
    # And a dry run never touches the network: the real caller is only reachable by asking for it.
    assert runner.production_caller.__doc__


def test_the_test_helpers_cannot_reach_the_checked_in_seed():
    """Guard the guard: the helpers that invent stand-in scores are pure.

    They exist to make a throwaway copy loadable in one test. Pinned here: they copy rather than
    mutate, and reading the seed next to them leaves its bytes alone — the checked-in file's human
    side stays null and its `machine.scores` stay whatever the reviewer run wrote."""
    before = SEED.read_bytes()
    rows = _rows()
    snapshot = copy.deepcopy(rows)
    _scored_rows(rows, [])
    runner.fill(rows, [])
    assert rows == snapshot, "the helpers mutated the rows handed to them"
    assert SEED.read_bytes() == before
    for row in _rows():
        assert all(v is None for v in row["human"]["dimensions"].values()), row["id"]
        assert row["human"]["tier"] is None, row["id"]


async def test_a_smoke_test_reviewer_can_never_write_into_the_seed():
    """`--caller fake` exists to smoke-test the plumbing. Writing its made-up numbers into the
    calibration set is the exact failure README forbids, so it is refused before any call."""
    before = SEED.read_bytes()
    assert await runner.main(["--samples", str(SEED), "--caller", "fake"]) == 2
    assert SEED.read_bytes() == before


async def test_scores_written_are_the_integers_the_reviewer_gave_not_reformatted(
        tmp_path,
):
    row = next(r for r in _rows() if r["id"] == "synth-data-mid-010")
    result = await runner.review_row(row, caller=FakeCaller(lambda sid: _verbatim_report(row)))
    assert result.failure is None
    assert all(isinstance(value, int) for one in result.scores.values() for value in one.values())
    path = tmp_path / "one.jsonl"
    runner.write_rows(path, runner.fill([row], [result]))
    written = json.loads(path.read_text(encoding="utf-8"))
    assert written["machine"]["scores"] == {qid: {dim: 6 for dim in DIMS}
                                           for qid in runner.answered(row)}
    # Everything the calibration parser pins about a row still holds after the write.
    assert written["human"]["dimensions"]["structure"] is None
    assert written["asked_main"] == row["asked_main"] and written["coverage"] == row["coverage"]
