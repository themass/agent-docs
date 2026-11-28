# GitHub Analyst — Skill Package

Hermes profile skill group for daily GitHub Trending analysis, weekly deep dives, community briefs, and Xiaohongshu-style vertical video production.

## Layout (AgentSkills / Hermes convention)

```text
skills/github-analyst/
├── README.md
├── DESCRIPTION.md
├── lib/
│   ├── profile_paths.py      # Resolve profile root from any script
│   └── paths.sh              # Bash path constants for orchestrator
├── playbook/                 # Router SOP (no scripts)
├── help-manual/              # User manual (no scripts)
├── daily-trending/
│   ├── SKILL.md
│   └── scripts/
│       ├── generate_daily_report.py
│       └── github_trending_snapshot.py
├── production-tool-radar/    # LLM-only skill
├── weekly-deep-analysis/     # LLM-only skill
├── video-script-generator/
│   ├── SKILL.md
│   └── scripts/
│       └── generate_video_script_fallback.py
├── video-pipeline/
│   ├── SKILL.md
│   ├── scripts/
│   │   └── video_generator.py
│   ├── assets/
│   │   └── tts-providers.example.yaml
│   └── references/
│       └── TTS_CONFIG.md
├── social-trend-brief/
│   ├── SKILL.md
│   └── scripts/
│       ├── validate_social_brief.py
│       └── generate_social_brief_fallback.py
└── report-library/
    ├── SKILL.md
    ├── scripts/
    │   ├── report_index.py
    │   └── report_dispatcher.py
    └── assets/
        └── dispatcher_config.yaml

profile/scripts/              # Orchestrator (cron + manual CLI)
├── github-analyst.sh
├── github-analyst-*.sh
└── setup-cron.sh

profile/config/               # Runtime secrets (not in skill assets)
└── tts-providers.yaml

profile/reports/              # Generated artifacts
└── YYYY/MM/
```

## Environment

| Variable | Purpose |
|----------|---------|
| `HERMES_HOME` | Profile root (default `~/.hermes/profiles/github`) |
| `GITHUB_ANALYST_PROFILE_DIR` | Same as `HERMES_HOME` when set |
| `GITHUB_ANALYST_TTS_CONFIG` | TTS config path (default `config/tts-providers.yaml`) |
| `GITHUB_ANALYST_SKIP_AUTO_VIDEO` | Set `1` to skip auto video after daily report |
| `GITHUB_ANALYST_PYTHON` | Python for pipeline scripts (default: pyenv shims → `python3.12` → `python3`) |

## Quick start

```bash
export HERMES_HOME=~/.hermes/profiles/github

# Manual orchestrator
"$HERMES_HOME/scripts/github-analyst.sh" daily
"$HERMES_HOME/scripts/github-analyst.sh" video-pipeline
"$HERMES_HOME/scripts/github-analyst.sh" browse

# Direct skill scripts
python3 "$HERMES_HOME/skills/github-analyst/daily-trending/scripts/generate_daily_report.py" \
  --date "$(date +%Y-%m-%d)" \
  --report-dir "$HERMES_HOME/reports"

# 完整视频 pipeline（推荐）
"$HERMES_HOME/scripts/github-analyst.sh" video-pipeline

# 仅查看底层生成器帮助（开发调试用，不要用于 Chat 生产流程）
python3 "$HERMES_HOME/skills/github-analyst/video-pipeline/scripts/video_generator.py" --help
```

## Cron

```bash
"$HERMES_HOME/scripts/setup-cron.sh"
```

Cron wrappers call `github-analyst.sh`, which delegates to skill scripts under `skills/github-analyst/*/scripts/`.

## Design principles

1. **Skill = SOP + colocated scripts** — Agent reads `SKILL.md` and runs `scripts/` in the same directory.
2. **Profile orchestrator** — `github-analyst.sh` chains skills for cron and one-shot SOP (`sop` command).
3. **Shared lib** — `lib/profile_paths.py` lets scripts find `reports/` and `config/` regardless of skill depth.
4. **Legacy wrappers** — Thin delegators at `profile/scripts/*.py` remain for old bookmarks; prefer skill paths.
