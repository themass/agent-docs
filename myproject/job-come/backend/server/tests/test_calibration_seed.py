"""The 2026-11 校准集种子（calibration/README.md「头 10–20 份样例怎么造」）.

`calibration/seed-2026-11.jsonl` is the 12-sample set a person scores: the five `human`
dimensions and `human.tier` are still `null` placeholders until that happens. `machine.scores`
are no longer placeholders — `scripts/calibration_review.py` ran the current production reviewer
over the same answers and wrote what it returned (a row whose scores all died at the evidence
check keeps `{}` and is reported as failed, never hand-filled). So the file is still not something
`load_samples` can read end to end: it becomes a loadable calibration set once the human side is
filled in. What these tests pin down meanwhile:

- the synthetic hard rule, over **every** checked-in `calibration/*.jsonl` (not just
  `example.jsonl`): ids start with `synth-`, non-empty answers carry 「（合成）」;
- the schema, checked through `calibration`'s own parser — only the un-scored human side gets
  patched in-test, so an unknown field, an unknown family or a broken coverage pair still fails;
- family / level coverage, and the boundary samples README requires (coverage <50%,
  answer rate <50%, `ended_early`, answers a person will have to mark `null`);
- and, in reverse, that the synthetic rule really bites.
"""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

import pytest

from jc.coach.calibration import parse_sample

CALIB_DIR = Path(__file__).resolve().parents[1] / "calibration"
SEED = CALIB_DIR / "seed-2026-11.jsonl"

DIMS = ("structure", "relevance", "depth", "communication", "reflection")
#: written into an answer that trails off, so the scorer knows to write null, not a low score.
TRUNCATED = "（回答不完整）"


def _raw_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def assert_synthetic_rule(sample_id: str, answers: dict[str, str]) -> None:
    """README's hard rule for anything checked into the repo: invented samples only. A real
    interview's id, or an answer that stopped carrying the synthetic mark, must not pass."""
    if not sample_id.startswith("synth-"):
        raise ValueError(f"{sample_id}: 仓库内的样例 id 必须以 synth- 开头")
    for qid, text in answers.items():
        if text.strip() and "（合成）" not in text:
            raise ValueError(f"{sample_id}: machine.answers.{qid} 缺少「（合成）」标记")


def _scorable(raw: dict[str, Any]) -> dict[str, Any]:
    """Patch *only* the placeholder slot README says a person fills later — the un-scored human
    side — with parse-valid stand-ins, then hand the row to `calibration`'s own parser instead of
    re-implementing it. `machine.scores` go through **as stored**: they are the reviewer run's
    output, so a row whose scores had regressed to `{}` (or carried a dimension name the parser
    does not know) fails here rather than being quietly patched back to life. Every other field is
    untouched too, so an unknown field name, an unknown family/level or asked > total still raises.
    The 5s and "ready" are parser probes, not scores: nothing in the seed file is being claimed
    about quality here."""
    row = copy.deepcopy(raw)
    dims = row["human"]["dimensions"]
    if all(value is None for value in dims.values()):
        for dim in DIMS:
            dims[dim] = 5
    if row["human"]["tier"] is None:
        row["human"]["tier"] = "ready"
    return row


# --- the synthetic hard rule, over every checked-in file ----------------------------------------


def test_every_checked_in_calibration_file_holds_only_synthetic_samples():
    names = {path.name for path in CALIB_DIR.glob("*.jsonl")}
    assert {"example.jsonl", "seed-2026-11.jsonl"} <= names
    for path in sorted(CALIB_DIR.glob("*.jsonl")):
        rows = _raw_rows(path)
        assert rows, f"{path.name} 是空的"
        for row in rows:
            assert_synthetic_rule(row["id"], row["machine"]["answers"])


# --- the seed's shape, through calibration's own parser ------------------------------------------


def test_the_seed_holds_twelve_unique_rows_the_calibration_parser_accepts():
    rows = _raw_rows(SEED)
    assert len(rows) == 12
    ids = [row["id"] for row in rows]
    assert len(set(ids)) == 12, "样例 id 不能重复"
    for row in rows:
        assert re.fullmatch(rf"synth-{row['role_family']}-{row['level']}-\d+", row["id"]), row["id"]
        assert parse_sample(_scorable(row)).id == row["id"]


def test_the_seed_still_holds_every_placeholder_a_human_has_to_fill():
    """`machine.scores` are no longer a placeholder — `scripts/calibration_review.py` filled them by
    running the current production reviewer over the same answers. What still may not be filled in
    by hand is the human side, and the machine side must still be shaped like *reviewer output*:
    one entry per answered question and none for a skipped one, five dimensions each, and every
    score an integer 1-10 or null (`validate_report` can only produce that)."""
    for row in _raw_rows(SEED):
        assert all(value is None for value in row["human"]["dimensions"].values()), row["id"]
        assert row["human"]["tier"] is None, row["id"]

        answers = row["machine"]["answers"]
        answered = {qid for qid, text in answers.items() if text.strip()}
        scores = row["machine"]["scores"]
        assert set(scores) == answered, row["id"]
        for qid, item in scores.items():
            assert set(item) == set(DIMS), (row["id"], qid)
            for dim, value in item.items():
                if value is None:
                    continue
                assert isinstance(value, int) and not isinstance(value, bool), (row["id"], qid, dim)
                assert 1 <= value <= 10, (row["id"], qid, dim, value)
        # A reviewer that could not ground a dimension leaves it null; a row whose every dimension
        # came back null has no machine side at all, and the script keeps `{}` there and reports the
        # row as failed rather than inventing a number.
        assert any(v is not None for item in scores.values() for v in item.values()), row["id"]


def test_the_seed_covers_enough_families_and_levels():
    rows = _raw_rows(SEED)
    families = {row["role_family"] for row in rows}
    levels = {row["level"] for row in rows}
    assert len(families) >= 3, families
    assert {"junior", "mid", "senior"} <= levels, levels


# --- the boundary samples the readiness caps exist for -------------------------------------------


def test_the_boundary_samples_the_readiness_caps_exist_for_are_all_present():
    rows = _raw_rows(SEED)
    assert any(row["coverage"]["asked"] / row["coverage"]["total"] < 0.5 for row in rows), \
        "缺 coverage <50% 的样例"
    assert any(row["answered_main"] / row["asked_main"] < 0.5 for row in rows), \
        "缺答题率 <50% 的样例"
    assert any(row["ended_early"] is True for row in rows), "缺 ended_early 样例"
    assert any(TRUNCATED in text for row in rows
               for text in row["machine"]["answers"].values()), \
        "缺残缺回答（人要写 null）的样例"


def test_the_low_answer_rate_sample_left_the_questions_it_skipped_empty():
    sparse = [row for row in _raw_rows(SEED)
              if row["answered_main"] / row["asked_main"] < 0.5]
    assert sparse
    for row in sparse:
        empties = sum(1 for text in row["machine"]["answers"].values() if not text.strip())
        assert empties == row["asked_main"] - row["answered_main"], row["id"]


# --- reverse: the synthetic rule actually rejects -------------------------------------------------


def test_the_synthetic_rule_rejects_a_real_looking_id_and_an_unmarked_answer():
    row = _raw_rows(SEED)[0]

    leaked = copy.deepcopy(row)
    leaked["id"] = "baidu-pm-mid-7f3a"          # a real session id would not carry the prefix
    with pytest.raises(ValueError, match="synth-"):
        assert_synthetic_rule(leaked["id"], leaked["machine"]["answers"])

    unmarked = copy.deepcopy(row)
    answers = unmarked["machine"]["answers"]
    first = next(iter(answers))
    answers[first] = answers[first].replace("（合成）", "")
    with pytest.raises(ValueError, match="（合成）"):
        assert_synthetic_rule(unmarked["id"], answers)
