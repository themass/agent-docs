"""Build a daily GitHub Trending ranking chart image from the daily report Markdown."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass
class DailyOverviewRow:
    """One row from the daily report overview table."""

    rank: int
    name: str
    url: str
    stars_today: str
    summary: str
    stars_total: int | None = None


_OVERVIEW_HEADER = re.compile(r"##\s*一、今日总览")
_TABLE_ROW = re.compile(
    r"^\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|\s*(https://github\.com/[^|]+)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*(.+?)\s*\|\s*$"
)
_SCRIPT_REPO_LINE = re.compile(
    r"^\d+\.\s+#\d+\s+\[([^\]]+)\]\([^)]+\)(?:\s*[—–-]\s*([^\n]+))?\s*$",
    re.MULTILINE,
)


def _parse_script_repos(script_path: Path) -> list[str]:
    """Return repo slugs from the 入选项目 section in order."""
    if not script_path.is_file():
        return []
    text = script_path.read_text(encoding="utf-8", errors="replace")
    marker = "## 入选项目"
    if marker not in text:
        return []
    section = text.split(marker, 1)[1].split("---", 1)[0]
    repos: list[str] = []
    for match in _SCRIPT_REPO_LINE.finditer(section):
        repos.append(match.group(1).strip())
    return repos


def extract_narration_summaries(script_path: Path) -> dict[str, str]:
    """Extract Chinese one-line summaries from the narration body."""
    if not script_path.is_file():
        return {}

    text = script_path.read_text(encoding="utf-8", errors="replace")
    marker = "## 完整口播文本"
    if marker not in text:
        return {}

    body = text.split(marker, 1)[1].split("---", 1)[0]
    repos = _parse_script_repos(script_path)
    if not repos:
        return {}

    blocks = re.split(r"第[一二三123]个，", body)
    summaries: dict[str, str] = {}
    for repo, block in zip(repos, blocks[1:]):
        sentences = [part.strip() for part in block.split("。") if part.strip()]
        for sentence in sentences[1:]:
            if len(sentence) >= 8:
                summaries[repo.lower()] = sentence
                break
    return summaries


def report_date_from_path(report_path: Path) -> str:
    """Extract YYYY-MM-DD from a daily report filename or content."""
    match = re.search(r"(\d{4}-\d{2}-\d{2})", report_path.stem)
    if match:
        return match.group(1)
    text = report_path.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"📅\s*(\d{4}-\d{2}-\d{2})", text)
    if match:
        return match.group(1)
    return "today"


def format_chart_title_date(date_str: str) -> str:
    """Format 2026-06-04 as 2026.06.04 for the chart banner."""
    parts = date_str.split("-")
    if len(parts) == 3:
        return ".".join(parts)
    return date_str


def parse_daily_overview_table(report_path: Path, *, limit: int = 10) -> list[DailyOverviewRow]:
    """Parse rows from the daily report overview markdown table."""
    if not report_path.is_file():
        return []

    text = report_path.read_text(encoding="utf-8", errors="replace")
    header = _OVERVIEW_HEADER.search(text)
    if not header:
        return []

    section = text[header.end() :]
    rows: list[DailyOverviewRow] = []
    for line in section.splitlines():
        if line.startswith("## "):
            break
        match = _TABLE_ROW.match(line.strip())
        if not match:
            continue
        rank = int(match.group(1))
        rows.append(
            DailyOverviewRow(
                rank=rank,
                name=match.group(2).strip(),
                url=match.group(3).strip(),
                stars_today=match.group(4).strip(),
                summary=match.group(7).strip(),
            )
        )
        if len(rows) >= limit:
            break
    return rows


def merge_script_summaries(rows: list[DailyOverviewRow], script_path: Path) -> list[DailyOverviewRow]:
    """Prefer Chinese one-line summaries from the video script when available."""
    if not script_path.is_file():
        return rows

    text = script_path.read_text(encoding="utf-8", errors="replace")
    summaries: dict[str, str] = dict(extract_narration_summaries(script_path))
    for match in _SCRIPT_REPO_LINE.finditer(text):
        repo = match.group(1).strip()
        inline = (match.group(2) or "").strip()
        if inline and inline not in {"--", "-"}:
            summaries[repo.lower()] = inline

    merged: list[DailyOverviewRow] = []
    for row in rows:
        key = row.name.lower()
        summary = summaries.get(key, row.summary)
        merged.append(
            DailyOverviewRow(
                rank=row.rank,
                name=row.name,
                url=row.url,
                stars_today=row.stars_today,
                summary=summary,
                stars_total=row.stars_total,
            )
        )
    return merged


def enrich_overview_stars(rows: list[DailyOverviewRow]) -> None:
    """Fill total star counts via gh CLI when available."""
    for row in rows:
        try:
            result = subprocess.run(
                ["gh", "api", f"repos/{row.name}", "--jq", ".stargazers_count"],
                capture_output=True,
                text=True,
                timeout=12,
                check=False,
            )
            if result.returncode != 0:
                continue
            row.stars_total = int(result.stdout.strip())
        except (OSError, ValueError, subprocess.TimeoutExpired):
            continue


def _format_stars(count: int | None) -> str:
    if count is None:
        return "-"
    if count >= 1_000_000:
        value = count / 1_000_000
        return f"{value:.1f}M".replace(".0M", "M")
    if count >= 10_000:
        value = count / 1_000
        return f"{value:.1f}k".replace(".0k", "k")
    if count >= 1_000:
        value = count / 1_000
        return f"{value:.1f}k".replace(".0k", "k")
    return str(count)


def _truncate(text: str, max_len: int = 26) -> str:
    compact = re.sub(r"\s+", " ", text.strip())
    if len(compact) <= max_len:
        return compact
    return compact[: max_len - 1] + "…"


def _load_font(size: int, *, bold: bool = False):
    from PIL import ImageFont

    candidates = (
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
    )
    for candidate in candidates:
        if Path(candidate).exists():
            try:
                index = 1 if bold and candidate.endswith(".ttc") else 0
                return ImageFont.truetype(candidate, size, index=index)
            except OSError:
                continue
    return ImageFont.load_default()


def generate_daily_ranking_chart(
    rows: list[DailyOverviewRow],
    *,
    title_date: str,
    featured_repos: set[str],
    dest: Path,
    cover_dest: Path | None = None,
) -> bool:
    """Render a vertical ranking chart PNG (and optional JPG cover)."""
    if not rows:
        return False

    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("⚠️  未安装 Pillow，无法生成日榜排行图", file=__import__("sys").stderr)
        return False

    width, height = 1080, 1920
    image = Image.new("RGB", (width, height), "#FFFFFF")
    draw = ImageDraw.Draw(image)

    banner_h = 92
    draw.rectangle((0, 0, width, banner_h), fill="#E53935")
    draw.line((0, banner_h, width, banner_h), fill="#E53935", width=4)

    title_font = _load_font(40, bold=True)
    header_font = _load_font(28, bold=True)
    cell_font = _load_font(24)
    small_font = _load_font(22)

    title = f"{format_chart_title_date(title_date)} 日榜排行"
    draw.text((36, 24), title, font=title_font, fill="#FFFFFF")

    table_top = banner_h + 28
    columns = [
        ("排名", 70),
        ("项目名", 300),
        ("Star", 120),
        ("今日增长", 150),
        ("一句话总结", width - 70 - 300 - 120 - 150 - 48),
    ]
    x = 24
    for label, col_w in columns:
        draw.text((x + 8, table_top), label, font=header_font, fill="#111827")
        x += col_w

    draw.line((24, table_top + 42, width - 24, table_top + 42), fill="#D1D5DB", width=2)

    row_top = table_top + 54
    row_h = 118
    featured_lower = {repo.lower() for repo in featured_repos}

    for index, row in enumerate(rows):
        y0 = row_top + index * row_h
        y1 = y0 + row_h - 8
        if y1 > height - 40:
            break

        highlight = row.name.lower() in featured_lower
        if highlight:
            draw.rectangle((24, y0, width - 24, y1), fill="#FFF1F2")
            draw.rectangle((24, y0, 30, y1), fill="#E53935")

        draw.line((24, y1, width - 24, y1), fill="#E5E7EB", width=1)

        x = 24
        values = [
            str(row.rank),
            row.name,
            _format_stars(row.stars_total),
            row.stars_today.replace("+", "▲").replace(",", ""),
            _truncate(row.summary, 24),
        ]
        fonts = [cell_font, cell_font, cell_font, cell_font, small_font]
        colors = ["#111827", "#2563EB", "#111827", "#E53935", "#374151"]

        for col_index, ((_, col_w), value, font, color) in enumerate(
            zip(columns, values, fonts, colors)
        ):
            text_x = x + 8
            text_y = y0 + 18 if col_index != 4 else y0 + 14
            if col_index == 4:
                # Wrap summary to two lines when needed.
                line = _truncate(value, 24)
                draw.text((text_x, text_y), line, font=font, fill=color)
            else:
                draw.text((text_x, text_y), value, font=font, fill=color)
            x += col_w

    if featured_repos:
        note = "今日视频重点讲解：" + "、".join(sorted(featured_repos, key=str.lower)[:3])
        draw.text((24, height - 72), _truncate(note, 42), font=small_font, fill="#6B7280")

    dest.parent.mkdir(parents=True, exist_ok=True)
    image.save(dest, format="PNG")
    if cover_dest is not None:
        rgb = image.convert("RGB")
        rgb.save(cover_dest, format="JPEG", quality=92)
    return dest.exists() and dest.stat().st_size > 0
