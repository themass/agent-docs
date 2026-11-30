"""The 校准集 check (SPEC-MOCK-INTERVIEW-V2 §5.3).

A calibration sample holds one interview's worth of synthetic answers, the five scores a *person*
gave them, the tier that person chose, and the machine scores from one reviewer run over the same
answers. Before a reviewer prompt or model change ships, the samples are re-scored and this
compares the two sides. The machine tiers come from `jc.coach.readiness` — the same rules the
report page uses — so a cap cannot be quietly missed here.

It is an offline check: nothing in the API path imports it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from jc.coach import calibration
from jc.coach.calibration import (
    MAX_DIMENSION_GAP,
    MAX_MAE,
    MIN_TIER_AGREEMENT,
    TIER_ORDER,
    CalibrationError,
    compare,
    load_samples,
    main,
    parse_sample,
    parse_samples,
)
from jc.coach.readiness import _ORDER as READINESS_ORDER
from jc.coach.readiness import LABELS
from jc.services.mock_report_service import DRIFT_LIMIT, validate_report

DIMS = ("structure", "relevance", "depth", "communication", "reflection")
EXAMPLE = Path(__file__).resolve().parents[1] / "calibration" / "example.jsonl"


def _dims(**overrides: float | None) -> dict[str, float | None]:
    base: dict[str, float | None] = {dim: 8.0 for dim in DIMS}
    base.update(overrides)
    return base


def _human(tier: str = "solid", **overrides: float | None) -> dict[str, Any]:
    return {"dimensions": _dims(**overrides), "tier": tier}


def _machine(**question_overrides: dict[str, float | None]) -> dict[str, Any]:
    scores = {qid: _dims() for qid in ("q1", "q2")}
    scores.update(question_overrides)
    return {
        "answers": {
            "q1": "示例回答一：我们把结算接口拆成两张表，用了三周。",
            "q2": "示例回答二：上线后没有回滚，也没有投诉。",
        },
        "scores": scores,
    }


def _raw(sample_id: str = "s1", **overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": sample_id,
        "role_family": "pm",
        "level": "mid",
        "human": _human(),
        "machine": _machine(),
        "coverage": {"total": 4, "asked": 4},
        "asked_main": 4,
        "answered_main": 4,
        "ended_early": False,
    }
    data.update(overrides)
    return data


def _one(**overrides: Any) -> calibration.Comparison:
    return compare([parse_sample(_raw(**overrides))])


# --- thresholds, and what they are anchored to -------------------------------------------------


def test_the_distance_budget_is_the_same_two_points_spec_53_calls_drift():
    assert MAX_MAE == MAX_DIMENSION_GAP == DRIFT_LIMIT
    assert 0.0 < MIN_TIER_AGREEMENT <= 1.0


def test_the_tier_order_is_the_one_readiness_uses():
    assert set(TIER_ORDER) == set(LABELS) == set(READINESS_ORDER)
    assert calibration.tier_gap("solid", "targeted") == 2


# --- both sides agree --------------------------------------------------------------------------


def test_identical_scores_agree_exactly_and_report_no_gap():
    result = _one()
    assert result.ok is True and result.reasons == ()
    assert result.mae == 0.0 and result.exact_tier_agreement == 1.0
    assert (result.one_level_apart, result.two_or_more_apart) == (0, 0)
    (only,) = result.samples
    assert only.machine_tier == only.human_tier == "solid"
    assert all(value == 0.0 for value in only.deltas.values())


def test_deltas_are_machine_minus_human_and_exactly_the_limit_is_not_a_failure():
    result = _one(machine=_machine(q1=_dims(reflection=10.0), q2=_dims(reflection=10.0)))
    (only,) = result.samples
    assert only.deltas["reflection"] == 2.0
    assert result.ok is True and result.mae == 0.4


def test_the_pooled_mae_averages_over_every_comparable_pair_not_over_samples():
    quiet = parse_sample(_raw(sample_id="quiet"))
    rough = parse_sample(_raw(
        sample_id="rough",
        machine=_machine(**{qid: _dims(**{dim: 7.0 for dim in DIMS}) for qid in ("q1", "q2")}),
    ))
    result = compare([quiet, rough])
    assert result.comparable_pairs == 10
    assert result.mae == 0.5
    by_id = {c.sample_id: c.mae for c in result.samples}
    assert by_id == {"quiet": 0.0, "rough": 1.0}


# --- a gap that must not ship ------------------------------------------------------------------


def test_a_dimension_gap_above_the_limit_fails_and_names_the_dimension_and_distance():
    result = _one(machine=_machine(q1=_dims(depth=5.0), q2=_dims(depth=5.0)))
    assert result.ok is False
    assert result.samples[0].deltas["depth"] == -3.0
    joined = "；".join(result.reasons)
    assert "深度" in joined and "3" in joined and "s1" in joined
    assert result.max_dimension_gap == 3.0


def test_a_two_tier_disagreement_fails_even_when_every_dimension_score_matches():
    result = _one(human=_human(tier="solid"), coverage={"total": 4, "asked": 1})
    assert result.ok is False
    assert (result.one_level_apart, result.two_or_more_apart) == (0, 1)
    assert result.samples[0].tier_gap == 2
    joined = "；".join(result.reasons)
    assert "两档" in joined and "必备项" in joined


def test_a_two_point_dimension_gap_and_a_two_tier_difference_fail_together():
    result = _one(
        human=_human(tier="solid", **{dim: 9.0 for dim in DIMS}),
        machine=_machine(q1=_dims(depth=2.0), q2=_dims(depth=2.0)),
    )
    assert result.ok is False
    assert result.samples[0].deltas["depth"] == -7.0
    assert result.samples[0].tier_gap == 2
    assert result.two_or_more_apart == 1
    assert result.exact_tier_agreement == 0.0
    joined = "；".join(result.reasons)
    assert "深度" in joined and "两档" in joined


def test_the_thresholds_are_configurable_and_a_one_level_difference_is_not_a_veto():
    # The person called this one 基本可以上场; the early end caps the machine one tier lower.
    early = parse_sample(_raw(ended_early=True, human=_human(tier="ready")))
    assert compare([early]).ok is False            # 0 of 1 tiers agree, below the default floor
    assert compare([early], min_tier_agreement=0.0).ok is True
    assert compare([early], min_tier_agreement=0.9).ok is False
    # The person called this one 需针对性补强, so loosening the numeric thresholds is not
    # contradicted by a two-tier disagreement.
    wide = parse_sample(_raw(
        sample_id="harsh",
        human=_human(tier="targeted"),
        machine=_machine(q1=_dims(depth=1.0), q2=_dims(depth=1.0)),
    ))
    assert compare([wide], max_mae=9.0, max_dimension_gap=9.0).ok is True


# --- the machine side really runs through readiness --------------------------------------------


def test_a_weak_dimension_caps_the_machine_tier_and_readiness_says_so():
    result = _one(
        human=_human(tier="targeted", **{**{dim: 9.0 for dim in DIMS}, "depth": 3.0}),
        machine=_machine(
            q1=_dims(**{**{dim: 9.0 for dim in DIMS}, "depth": 3.0}),
            q2=_dims(**{**{dim: 9.0 for dim in DIMS}, "depth": 2.0}),
        ),
    )
    (only,) = result.samples
    assert only.machine_overall["depth"] == 2.5
    # 7.7 would read as 基本可以上场 on the mean alone; the 2.5 dimension caps it to 需针对性补强.
    assert any("7.7" in line for line in only.basis)
    assert any("深度" in line and "2.5" in line for line in only.basis)
    assert only.machine_tier == "targeted" == only.human_tier
    assert result.ok is True


def test_a_null_human_dimension_is_excluded_rather_than_counted_as_zero():
    result = _one(human=_human(reflection=None),
                  machine=_machine(q1=_dims(reflection=None), q2=_dims(reflection=None)))
    (only,) = result.samples
    assert "reflection" not in only.deltas
    assert result.comparable_pairs == 4
    assert result.mae == 0.0
    assert result.ok is True


def test_a_machine_run_that_scored_nothing_has_no_tier_and_is_not_agreement():
    nulls = {dim: None for dim in DIMS}
    result = _one(machine=_machine(q1=nulls, q2=nulls))
    (only,) = result.samples
    assert only.machine_tier is None and only.tier_gap is None
    assert only.deltas == {} and only.mae is None
    assert result.ok is False and result.two_or_more_apart == 1
    assert "没有算出档" in "；".join(result.reasons)


def test_the_inputs_readiness_needs_come_from_the_sample():
    low_answered = _one(answered_main=1, asked_main=4)
    assert any("只回答了 1" in line for line in low_answered.samples[0].basis)
    assert low_answered.samples[0].machine_tier == "targeted"


# --- the sample schema -------------------------------------------------------------------------


def test_an_unknown_field_is_rejected_rather_than_ignored():
    with pytest.raises(CalibrationError, match="未知字段"):
        parse_sample(_raw(notes="手写的备注"))


def test_a_tier_outside_the_four_readiness_uses_is_rejected():
    with pytest.raises(CalibrationError, match="档位"):
        parse_sample(_raw(human=_human(tier="pretty_good")))


def test_an_unknown_dimension_is_rejected():
    bad = _raw()
    bad["human"]["dimensions"]["confidence"] = 8
    with pytest.raises(CalibrationError, match="confidence"):
        parse_sample(bad)


def test_a_score_outside_0_to_10_is_rejected_on_both_sides():
    for human in (True, False):
        raw = _raw()
        target = raw["human"]["dimensions"] if human else raw["machine"]["scores"]["q1"]
        target["depth"] = 11
        with pytest.raises(CalibrationError, match="0-10"):
            parse_sample(raw)


def test_a_machine_score_for_a_question_with_no_stored_answer_is_rejected():
    raw = _raw()
    del raw["machine"]["answers"]["q2"]
    with pytest.raises(CalibrationError, match="q2"):
        parse_sample(raw)


def test_a_missing_id_or_a_duplicate_id_is_rejected():
    no_id = _raw()
    del no_id["id"]
    with pytest.raises(CalibrationError, match="id"):
        parse_sample(no_id)
    with pytest.raises(CalibrationError, match="重复"):
        parse_samples(json.dumps(_raw()) + "\n" + json.dumps(_raw()))


def test_an_unknown_role_family_or_level_is_rejected():
    with pytest.raises(CalibrationError, match="岗位族"):
        parse_sample(_raw(role_family="astrology"))
    with pytest.raises(CalibrationError, match="级别"):
        parse_sample(_raw(level="p9"))


def test_coverage_that_asks_more_than_the_job_has_is_rejected():
    with pytest.raises(CalibrationError, match="asked"):
        parse_sample(_raw(coverage={"total": 4, "asked": 5}))


def test_a_non_boolean_ended_early_is_rejected():
    with pytest.raises(CalibrationError, match="ended_early"):
        parse_sample(_raw(ended_early="yes"))


def test_jsonl_skips_blank_lines_and_blames_the_line_that_broke():
    good = json.dumps(_raw(sample_id="a"))
    assert len(parse_samples(f"{good}\n\n{good.replace('\"a\"', '\"b\"')}\n")) == 2
    with pytest.raises(CalibrationError, match="第 2 行"):
        parse_samples(f"{good}\nnot json\n")


def test_the_optional_fields_default_to_what_the_machine_answers_show():
    raw = _raw()
    for key in ("level", "coverage", "asked_main", "answered_main", "ended_early"):
        del raw[key]
    sample = parse_sample(raw)
    assert sample.level is None and sample.ended_early is False
    assert sample.asked_main == 2 and sample.answered_main == 2
    assert sample.coverage == {"total": 0, "asked": 0}


def test_the_machine_scores_can_be_taken_from_a_validated_report_and_a_recording():
    answers = {"q1": "我们把结算接口拆成两张表。"}
    report = validate_report(
        {"questions": [{"question_id": "q1",
                        "scores": {dim: 7 for dim in DIMS},
                        "evidence": {dim: "拆成两张表" for dim in DIMS}}],
         "summary": {"verdict": "有依据。", "strengths": [], "priorities": []}},
        answers=answers,
        profile_text="结算接口拆表",
    )
    scores = calibration.machine_scores_from_report(report)
    assert scores["q1"]["depth"] == 7.0
    run = calibration.machine_from_recording(
        {"answers": answers, "skipped": ["q9"], "control_messages": ["跳过"]}
    )
    assert run.answers == answers and run.skipped == ("q9",)
    assert run.control_messages == ("跳过",)


# --- the checked-in example --------------------------------------------------------------------


def test_the_example_file_holds_synthetic_samples_and_the_math_holds():
    samples = load_samples(EXAMPLE)
    assert len(samples) == 3
    assert all(sample.id.startswith("synth-") for sample in samples)
    # calibration/README.md's hard rule: what is checked in here is invented text.
    assert all("（合成）" in text for s in samples for text in s.machine.answers.values())
    result = compare(samples)
    by_id = {c.sample_id: c for c in result.samples}
    assert by_id["synth-pm-001"].deltas == {"structure": 0.0, "relevance": 0.0, "depth": -0.5,
                                            "communication": 0.0, "reflection": 0.0}
    # The null human dimension is excluded: four comparable pairs, not five.
    assert by_id["synth-pm-002"].deltas == {"structure": 0.0, "relevance": 0.0, "depth": -0.5,
                                           "communication": 0.0}
    assert by_id["synth-be-003"].deltas["structure"] == -0.5
    assert result.comparable_pairs == 14
    assert result.mae == pytest.approx(1.5 / 14)
    assert result.exact_tier_agreement == 1.0 and result.ok is True


def test_the_example_machine_tiers_are_what_readiness_says():
    samples = {s.id: s for s in load_samples(EXAMPLE)}
    assert samples["synth-pm-001"].machine_readiness()["tier"] == "ready"
    assert samples["synth-pm-002"].machine_readiness()["tier"] == "targeted"   # 2.5 深度 caps it
    assert samples["synth-be-003"].machine_readiness()["tier"] == "ready"


# --- the command -------------------------------------------------------------------------------


def test_the_command_passes_on_the_example_file_and_prints_a_table(
    capsys: pytest.CaptureFixture[str],
):
    assert main(["--samples", str(EXAMPLE)]) == 0
    out = capsys.readouterr().out
    assert "synth-pm-001" in out and "synth-pm-002" in out and "synth-be-003" in out
    assert "深度" in out and "-0.5" in out and "通过" in out


def test_the_command_fails_and_shows_the_gap_for_a_set_a_human_would_reject(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
):
    bad = _raw(sample_id="synth-bad-001",
               human=_human(tier="solid", **{dim: 9.0 for dim in DIMS}),
               machine=_machine(q1=_dims(depth=2.0), q2=_dims(depth=2.0)))
    path = tmp_path / "set.jsonl"
    path.write_text(json.dumps(bad, ensure_ascii=False) + "\n", encoding="utf-8")
    assert main(["--samples", str(path)]) == 1
    out = capsys.readouterr().out
    assert "synth-bad-001" in out and "深度" in out and "-7" in out


def test_the_thresholds_can_be_loosened_on_the_command_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
):
    bad = _raw(sample_id="synth-bad-001",
               human=_human(tier="ready"),
               machine=_machine(q1=_dims(depth=5.0), q2=_dims(depth=5.0)))
    path = tmp_path / "set.jsonl"
    path.write_text(json.dumps(bad, ensure_ascii=False) + "\n", encoding="utf-8")
    assert main(["--samples", str(path)]) == 1
    assert main(["--samples", str(path), "--max-mae", "1.0", "--max-dimension-gap", "1.0"]) == 1
    assert main(["--samples", str(path), "--max-dimension-gap", "4.0"]) == 0
    capsys.readouterr()


def test_a_file_that_is_not_a_calibration_set_exits_two(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
):
    path = tmp_path / "junk.jsonl"
    path.write_text("{}", encoding="utf-8")
    assert main(["--samples", str(path)]) == 2
    assert "读不到" in capsys.readouterr().err
