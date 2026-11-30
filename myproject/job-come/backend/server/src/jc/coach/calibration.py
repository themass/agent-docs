"""校准集：把评审的分数和人工分数放在一起比，改评审之前先跑这一关（SPEC-MOCK-INTERVIEW-V2 §5.3）.

Rulers（§10）的结论是三件事要一起做：固定的评分标准、可追溯的证据、对齐人工刻度的校准。前两项已在
§5.1 落地，这一模块是第三项。一份样例存的是同一段回答的两侧：人给的五个分数与档位，和某一次评审跑
出来的逐题分数。改评审提示词或换模型之前，用新的评审把那批回答重新评一遍，再比：

    python -m jc.coach.calibration --samples calibration/example.jsonl

退出码：0 = 差距在阈值内；1 = 差距超出阈值（不上线）；2 = 样例文件读不出来或格式不对。阈值默认取自
§5.3 判定漂移的同一个数（`mock_report_service.DRIFT_LIMIT` = 2 分），可用命令行放宽。

**离线检查**：没有任何用户路径导入这里；报告页的档位仍只由 `jc.coach.readiness` 算。机器侧的档位就是
从 `readiness()` 出来的（含弱维、覆盖率、答题率、提前结束四个上限），所以这里不可能把上限漏算
成另一套规则——要改档位规则，改 `readiness.py`，这里跟着变。

样例文件格式见 `calibration/README.md`。那里写死了硬规则：这里只能存合成（synthetic）样例。
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jc.coach.level import LEVEL_SPECS
from jc.coach.readiness import _ORDER as TIER_ORDER
from jc.coach.readiness import LABELS, readiness
from jc.coach.report_insights import DIMENSION_LABEL
from jc.domain.role_families import PLAYBOOKS
from jc.services.mock_report_service import DIMENSIONS, DRIFT_LIMIT

#: 单个维度上机器与人工允许的平均距离。默认与 §5.3 判定“两次评审相差过大”的数一致：2 分。
MAX_DIMENSION_GAP = DRIFT_LIMIT
#: 整套样例五个维度合起来的平均绝对误差（MAE）上限。默认同上。
MAX_MAE = DRIFT_LIMIT
#: 至少多少比例的样例机器档位与人工档位完全一致。差一档可以谈，差两档说明刻度对不上。
MIN_TIER_AGREEMENT = 0.8

_CN_COUNTS = {1: "一", 2: "两", 3: "三", 4: "四"}


class CalibrationError(ValueError):
    """A sample, or a set of samples, is not something this check can read."""


# --- the sample --------------------------------------------------------------------------------


@dataclass(frozen=True)
class MachineRun:
    """One reviewer run over the sample's answers.

    `answers` maps a main question id to what the candidate said (the synthetic text), `scores` maps
    the same id to the five scores the reviewer gave it. A dimension the reviewer could not judge is
    null there, exactly as in a stored report."""

    answers: dict[str, str]
    scores: dict[str, dict[str, float | None]]
    skipped: tuple[str, ...] = ()
    control_messages: tuple[str, ...] = ()

    def overall(self) -> dict[str, float | None]:
        """The five per-dimension averages over the questions, computed the way the server computes
        them for a report (`mock_report_service`): a null is left out, never counted as zero."""
        out: dict[str, float | None] = {}
        for dim in DIMENSIONS:
            values: list[float] = [
                value for run in self.scores.values()
                if (value := run.get(dim)) is not None
            ]
            out[dim] = round(sum(values) / len(values), 1) if values else None
        return out


@dataclass(frozen=True)
class Sample:
    """One interview's worth of synthetic answers with both sides of the score on them."""

    id: str
    role_family: str
    level: str | None
    human_scores: dict[str, float | None]
    human_tier: str
    machine: MachineRun
    coverage: dict[str, int]
    asked_main: int
    answered_main: int
    ended_early: bool

    def machine_readiness(self) -> dict[str, Any] | None:
        """The tier the server would show for the machine side. `readiness()` itself, with the
        sample's coverage / question counts / early-end fed in."""
        return readiness(
            self.machine.overall(), self.coverage, level=self.level,
            ended_early=self.ended_early,
            asked_main=self.asked_main or None, answered_main=self.answered_main,
        )


def tier_gap(a: str | None, b: str | None) -> int | None:
    """How many tiers apart two tiers are. None when one side has no tier at all."""
    if a is None or b is None:
        return None
    return abs(TIER_ORDER.index(a) - TIER_ORDER.index(b))


def _known_keys(data: Mapping[str, Any], allowed: Iterable[str], where: str) -> None:
    unknown = sorted(set(data) - set(allowed))
    if unknown:
        raise CalibrationError(
            f"{where} 有未知字段 {', '.join(unknown)}（允许 {', '.join(allowed)}）")


def _score(value: Any, where: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CalibrationError(f"{where} 必须是 0-10 的数字或 null，得到 {value!r}")
    if not 0 <= value <= 10:
        raise CalibrationError(f"{where} 必须在 0-10 之间，得到 {value!r}")
    return float(value)


def _scores(data: Any, where: str) -> dict[str, float | None]:
    if not isinstance(data, Mapping):
        raise CalibrationError(f"{where} 必须是维度到分数的对象")
    unknown = sorted(set(data) - set(DIMENSIONS))
    if unknown:
        raise CalibrationError(
            f"{where} 有未知维度 {', '.join(unknown)}（允许 {', '.join(DIMENSIONS)}）")
    return {dim: _score(data.get(dim), f"{where}.{dim}") for dim in DIMENSIONS}


def parse_sample(data: Any) -> Sample:
    """One sample from a JSON object. Raises `CalibrationError` naming what is wrong."""
    if not isinstance(data, Mapping):
        raise CalibrationError("样例必须是一个 JSON 对象")
    _known_keys(data, ("id", "role_family", "level", "human", "machine", "coverage",
                       "asked_main", "answered_main", "ended_early"), "样例")
    sample_id = data.get("id")
    if not isinstance(sample_id, str) or not sample_id.strip():
        raise CalibrationError("样例缺少 id")

    family = data.get("role_family")
    if family not in PLAYBOOKS:
        raise CalibrationError(f"{sample_id}: role_family 必须是已知岗位族，得到 {family!r}")
    level = data.get("level")
    if level is not None and level not in LEVEL_SPECS:
        raise CalibrationError(
            f"{sample_id}: 级别 level 必须是 {', '.join(LEVEL_SPECS)} 之一，得到 {level!r}")

    human = data.get("human")
    if not isinstance(human, Mapping):
        raise CalibrationError(f"{sample_id}: 缺少 human（人工给的分数与档位）")
    _known_keys(human, ("dimensions", "tier"), f"{sample_id}.human")
    human_scores = _scores(human.get("dimensions"), f"{sample_id}.human.dimensions")
    if not any(v is not None for v in human_scores.values()):
        raise CalibrationError(f"{sample_id}: 人工至少要给一个维度打分，否则这份样例比不了")
    human_tier = human.get("tier")
    if human_tier not in LABELS:
        raise CalibrationError(
            f"{sample_id}: 人工档位 human.tier 必须是 {', '.join(LABELS)} 之一，"
            f"得到 {human_tier!r}")

    machine = data.get("machine")
    if not isinstance(machine, Mapping):
        raise CalibrationError(f"{sample_id}: 缺少 machine（一次评审跑出来的分数）")
    _known_keys(machine, ("answers", "scores", "skipped", "control_messages"),
                f"{sample_id}.machine")
    answers = machine.get("answers")
    if not isinstance(answers, Mapping) or not answers:
        raise CalibrationError(
            f"{sample_id}: machine.answers 必须是题目到回答文本的对象，且不能为空")
    for key, text in answers.items():
        if not isinstance(text, str):
            raise CalibrationError(f"{sample_id}: machine.answers.{key} 必须是字符串")
    scored = machine.get("scores")
    if not isinstance(scored, Mapping) or not scored:
        raise CalibrationError(
            f"{sample_id}: machine.scores 必须是题目到五维分数的对象，且不能为空")
    run_scores: dict[str, dict[str, float | None]] = {}
    for qid, item in scored.items():
        if qid not in answers:
            raise CalibrationError(
                f"{sample_id}: machine.scores.{qid} 没有对应的 machine.answers：分数没有存下来"
                "的回答可核对，样例不成立")
        run_scores[str(qid)] = _scores(item, f"{sample_id}.machine.scores.{qid}")

    coverage = data.get("coverage") or {"total": 0, "asked": 0}
    if not isinstance(coverage, Mapping):
        raise CalibrationError(f"{sample_id}: coverage 必须是对象")
    _known_keys(coverage, ("total", "asked"), f"{sample_id}.coverage")
    total, asked_in = coverage.get("total", 0), coverage.get("asked", 0)
    for name, value in (("total", total), ("asked", asked_in)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise CalibrationError(f"{sample_id}: coverage.{name} 必须是不小的整数，得到 {value!r}")
    if asked_in > total:
        raise CalibrationError(
            f"{sample_id}: coverage.asked ({asked_in}) 不能大于 coverage.total ({total})")

    counts = {}
    for name in ("asked_main", "answered_main"):
        value = data.get(name)
        if value is None:
            value = len(answers) if name == "asked_main" else sum(
                1 for text in answers.values() if text.strip())
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise CalibrationError(f"{sample_id}: {name} 必须是整数，得到 {value!r}")
        counts[name] = value

    ended_early = data.get("ended_early", False)
    if not isinstance(ended_early, bool):
        raise CalibrationError(f"{sample_id}: ended_early 必须是 true/false，得到 {ended_early!r}")

    return Sample(
        id=sample_id.strip(), role_family=str(family), level=level,
        human_scores=human_scores, human_tier=str(human_tier),
        machine=MachineRun(
            answers={str(k): str(v) for k, v in answers.items()}, scores=run_scores,
            skipped=tuple(machine.get("skipped") or ()),
            control_messages=tuple(machine.get("control_messages") or ()),
        ),
        coverage={"total": total, "asked": asked_in},
        asked_main=counts["asked_main"], answered_main=counts["answered_main"],
        ended_early=ended_early,
    )


def parse_samples(text: str) -> list[Sample]:
    """JSONL: one sample per line, blank lines ignored. A bad line is reported with its number."""
    samples: list[Sample] = []
    seen: set[str] = set()
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            sample = parse_sample(json.loads(line))
        except ValueError as error:
            raise CalibrationError(f"第 {number} 行读不出来：{error}") from error
        if sample.id in seen:
            raise CalibrationError(f"第 {number} 行的样例 id {sample.id!r} 重复")
        seen.add(sample.id)
        samples.append(sample)
    if not samples:
        raise CalibrationError("文件里一个样例都没有")
    return samples


def load_samples(path: str | Path) -> list[Sample]:
    return parse_samples(Path(path).read_text(encoding="utf-8"))


def machine_scores_from_report(report: Mapping[str, Any]) -> dict[str, dict[str, float | None]]:
    """The per-question scores out of a validated report (`validate_report` output), shaped for
    `Sample.machine.scores` — the point a re-scored reviewer run enters the sample."""
    out: dict[str, dict[str, float | None]] = {}
    for item in report.get("questions") or []:
        scores = item.get("scores") or {}
        out[str(item["question_id"])] = {
            dim: (None if scores.get(dim) is None else float(scores[dim])) for dim in DIMENSIONS
        }
    return out


def machine_from_recording(recording: Mapping[str, Any]) -> MachineRun:
    """The answers, skips and control lines of a recording (`jc.coach.recording` shape), as the
    sample's machine side without scores. Pair it with `machine_scores_from_report` to fill them."""
    return MachineRun(
        answers={str(k): str(v) for k, v in (recording.get("answers") or {}).items()},
        scores={},
        skipped=tuple(recording.get("skipped") or ()),
        control_messages=tuple(recording.get("control_messages") or ()),
    )


# --- the comparison ----------------------------------------------------------------------------


@dataclass(frozen=True)
class SampleComparison:
    sample_id: str
    role_family: str
    level: str | None
    human_tier: str
    machine_tier: str | None
    tier_gap: int | None
    #: machine minus human, so positive means the reviewer scored higher than the person.
    deltas: dict[str, float]
    machine_overall: dict[str, float | None]
    basis: tuple[str, ...]
    mae: float | None


@dataclass(frozen=True)
class Comparison:
    samples: tuple[SampleComparison, ...]
    comparable_pairs: int
    mae: float | None
    max_dimension_gap: float | None
    exact_tier_agreement: float
    one_level_apart: int
    two_or_more_apart: int
    reasons: tuple[str, ...]
    ok: bool


def _compare_sample(sample: Sample, max_dimension_gap: float) -> tuple[SampleComparison, list[str]]:
    machine_overall = sample.machine.overall()
    out = sample.machine_readiness()
    machine_tier = out["tier"] if out else None
    basis = tuple(out["basis"]) if out else ()
    deltas = {
        dim: round(machine_score - human_score, 1)
        for dim in DIMENSIONS
        if (machine_score := machine_overall[dim]) is not None
        and (human_score := sample.human_scores[dim]) is not None
    }
    gap = tier_gap(machine_tier, sample.human_tier)
    mae = sum(abs(v) for v in deltas.values()) / len(deltas) if deltas else None
    reasons: list[str] = []
    for dim, delta in deltas.items():
        if abs(delta) > max_dimension_gap:
            label = DIMENSION_LABEL.get(dim, dim)
            reasons.append(
                f"{sample.id}：{label} 机器 {_shown(machine_overall[dim])} / 人工 "
                f"{_shown(sample.human_scores[dim])}，相差 {abs(delta):g} 分（超过 "
                f"{max_dimension_gap:g} 分）")
    if machine_tier is None:
        reasons.append(f"{sample.id}：机器没有算出档（评审一个维度都没打分）")
    elif gap and gap >= 2:
        reasons.append(
            f"{sample.id}：档位相差{_CN_COUNTS.get(gap, str(gap))}档（人工"
            f"「{LABELS[sample.human_tier]}」/ 机器「{LABELS[machine_tier]}」）："
            + "；".join(basis))
    return (
        SampleComparison(
            sample_id=sample.id, role_family=sample.role_family, level=sample.level,
            human_tier=sample.human_tier, machine_tier=machine_tier, tier_gap=gap,
            deltas=deltas, machine_overall=machine_overall, basis=basis, mae=mae,
        ),
        reasons,
    )


def _shown(value: float | None) -> str:
    return "未评" if value is None else f"{value:g}"


def compare(
    samples: Sequence[Sample],
    *,
    max_mae: float = MAX_MAE,
    max_dimension_gap: float = MAX_DIMENSION_GAP,
    min_tier_agreement: float = MIN_TIER_AGREEMENT,
) -> Comparison:
    """Machine side against human side over the samples. `ok` is False when any threshold is
    missed; `reasons` says which, in the order they were found."""
    rows: list[SampleComparison] = []
    reasons: list[str] = []
    gaps: list[float] = []
    total_delta = 0.0
    pairs = 0
    exact = 0
    one_level = 0
    two_or_more = 0
    for sample in samples:
        row, per_sample = _compare_sample(sample, max_dimension_gap)
        rows.append(row)
        reasons += per_sample
        for delta in row.deltas.values():
            gaps.append(abs(delta))
            total_delta += abs(delta)
            pairs += 1
        if row.tier_gap == 0:
            exact += 1
        elif row.tier_gap == 1:
            one_level += 1
        else:
            two_or_more += 1
    mae = total_delta / pairs if pairs else None
    agreement = exact / len(rows) if rows else 0.0
    if mae is not None and mae > max_mae:
        reasons.append(f"整套样例的平均绝对误差 {mae:.2f}，超过上限 {max_mae:g}")
    if agreement < min_tier_agreement:
        reasons.append(
            f"档位完全一致的样例只有 {exact}/{len(rows)}（{agreement:.0%}），低于下限 "
            f"{min_tier_agreement:.0%}")
    return Comparison(
        samples=tuple(rows), comparable_pairs=pairs, mae=mae,
        max_dimension_gap=max(gaps) if gaps else None,
        exact_tier_agreement=agreement, one_level_apart=one_level,
        two_or_more_apart=two_or_more, reasons=tuple(reasons), ok=not reasons,
    )


# --- the command -------------------------------------------------------------------------------


def _table(result: Comparison) -> str:
    dims = "  ".join(f"{DIMENSION_LABEL[dim]:>6}" for dim in DIMENSIONS)
    lines = [f"{'样例':<24}{'人工档':<16}{'机器档':<16}{'差':<8}{dims}"]
    for row in result.samples:
        cells = "  ".join(
            f"{(f'{row.deltas[dim]:+.1f}' if dim in row.deltas else '    未评'):>6}"
            for dim in DIMENSIONS
        )
        machine = LABELS[row.machine_tier] if row.machine_tier else "没有算出档"
        gap = "一致" if not row.tier_gap else f"差{_CN_COUNTS.get(row.tier_gap, row.tier_gap)}档"
        lines.append(f"{row.sample_id:<24}{LABELS[row.human_tier]:<16}{machine:<16}{gap:<8}{cells}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="jc.coach.calibration",
        description="把校准集的机器分数与人工分数比一遍；差距超过阈值就退出非零（SPEC §5.3）。",
    )
    parser.add_argument("--samples", required=True, help="校准集 JSONL 文件")
    parser.add_argument("--max-mae", type=float, default=MAX_MAE,
                        help=f"平均绝对误差上限（默认 {MAX_MAE:g}）")
    parser.add_argument("--max-dimension-gap", type=float, default=MAX_DIMENSION_GAP,
                        help=f"单维差距上限（默认 {MAX_DIMENSION_GAP:g}）")
    parser.add_argument("--min-tier-agreement", type=float, default=MIN_TIER_AGREEMENT,
                        help=f"档位完全一致的最低比例（默认 {MIN_TIER_AGREEMENT:.0%}）")
    args = parser.parse_args(argv)

    try:
        samples = load_samples(args.samples)
    except (OSError, CalibrationError) as error:
        print(f"读不到校准样例文件 {args.samples}：{error}", file=sys.stderr)
        return 2

    result = compare(
        samples, max_mae=args.max_mae, max_dimension_gap=args.max_dimension_gap,
        min_tier_agreement=args.min_tier_agreement,
    )
    print(f"校准集 {args.samples}：样例 {len(result.samples)} 个，可比的（样例×维度）分数对 "
          f"{result.comparable_pairs} 处\n")
    print(_table(result))
    print("")
    mae = "无比分数" if result.mae is None else f"{result.mae:.2f}"
    worst = "无" if result.max_dimension_gap is None else f"{result.max_dimension_gap:g}"
    print(f"平均绝对误差 {mae}（上限 {args.max_mae:g}）  "
          f"最大单维差 {worst}（上限 {args.max_dimension_gap:g}）  "
          f"档位完全一致 {result.exact_tier_agreement:.0%}（下限 {args.min_tier_agreement:.0%}）  "
          f"差一档 {result.one_level_apart}  差两档及以上 {result.two_or_more_apart}")
    if result.ok:
        print("通过：差距在阈值内，评审提示词或模型的这次改动可以上线。")
        return 0
    print(f"不通过（{len(result.reasons)}）")
    for reason in result.reasons:
        print(f"  ✗ {reason}")
    return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
