"""The 2026-11 校准集种子（calibration/README.md「头 10–20 份样例怎么造」）.

`calibration/seed-2026-11.jsonl` is the 12-sample set a person scores *first*: the five
`human` dimensions and `human.tier` are `null` placeholders until that happens, and
`machine.scores` waits for the current production reviewer to be run over the same answers.
So the file is not yet something `load_samples` can read end to end — it becomes a loadable
calibration set once those placeholders are filled. What these tests pin down *before* scoring:

- the synthetic hard rule, over **every** checked-in `calibration/*.jsonl` (not just
  `example.jsonl`): ids start with `synth-`, non-empty answers carry 「（合成）」;
- the schema, checked through `calibration`'s own parser — only the two placeholder slots
  (un-scored human side, empty `machine.scores`) get patched in-test, so an unknown field,
  an unknown family or a broken coverage pair still fails here;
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
    """Patch *only* the two placeholder slots README says get filled later — the un-scored human
    side and the empty `machine.scores` — with parse-valid stand-ins, then hand the row to
    `calibration`'s own parser instead of re-implementing it. Every other field goes through
    untouched, so an unknown field name, an unknown family/level or asked > total still raises.
    The 5s and "ready" are parser probes, not scores: nothing in the seed file is being claimed
    about quality here."""
    row = copy.deepcopy(raw)
    dims = row["human"]["dimensions"]
    if all(value is None for value in dims.values()):
        for dim in DIMS:
            dims[dim] = 5
    if row["human"]["tier"] is None:
        row["human"]["tier"] = "ready"
    if not row["machine"]["scores"]:
        row["machine"]["scores"] = {
            qid: {dim: None for dim in DIMS} for qid in row["machine"]["answers"]
        }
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
    for row in _raw_rows(SEED):
        assert all(value is None for value in row["human"]["dimensions"].values()), row["id"]
        assert row["human"]["tier"] is None, row["id"]
        # 分数由线上现行评审跑出来再填，造样例的人不能替它写。
        assert row["machine"]["scores"] == {}, row["id"]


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
