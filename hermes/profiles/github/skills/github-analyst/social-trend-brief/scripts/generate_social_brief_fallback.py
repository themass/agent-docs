#!/usr/bin/env python3
"""Generate a degraded social brief from the daily report Top 3."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

_ITEM_PATTERN = re.compile(
    r"###\s+(\d+)\.\s+([^\n]+).*?\| GitHub \| (https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+) \|",
    re.S,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("daily_report", help="Path to daily report markdown.")
    parser.add_argument("social_file", help="Output social brief path.")
    parser.add_argument("date", help="Report date YYYY-MM-DD.")
    args = parser.parse_args()

    daily = Path(args.daily_report)
    out = Path(args.social_file)
    text = daily.read_text(encoding="utf-8", errors="replace")
    items = _ITEM_PATTERN.findall(text)[:3]
    if len(items) < 3:
        return 1

    lines = [
        f"# GitHub 社区趋势简报 — {args.date}",
        "",
        "## 说明",
        "",
        "本简报由日报 Top 3 降级生成。社区检索步骤超时或不可用时，先保留可发布的项目摘要，稍后可重新运行 `social-brief` 补充 Reddit/HN/X 讨论。",
        "",
        "## Top 3 项目",
        "",
    ]
    for rank, name, url in items:
        lines.extend(
            [
                f"### #{rank} {name.strip()}",
                "",
                f"- GitHub: {url}",
                "- 社区观察: 待补充。建议关注 README、Issues、Discussions 与 Hacker News/Reddit 是否出现集中讨论。",
                "- 可传播角度: 结合项目定位提炼一个明确使用场景，避免只复述 Star 增长。",
                "",
            ]
        )
    out.write_text("\n".join(lines), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
