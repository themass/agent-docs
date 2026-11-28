#!/usr/bin/env bash
# Shared path helpers for GitHub Analyst skills and orchestrator scripts.

if [ -z "${GITHUB_ANALYST_PROFILE_DIR:-}" ] && [ -n "${HERMES_HOME:-}" ]; then
  GITHUB_ANALYST_PROFILE_DIR="$HERMES_HOME"
fi

if [ -z "${GITHUB_ANALYST_PROFILE_DIR:-}" ]; then
  _paths_lib="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  _candidate="$(cd "$_paths_lib/../../.." && pwd)"
  if [ -f "$_candidate/SOUL.md" ] && [ -d "$_candidate/reports" ]; then
    GITHUB_ANALYST_PROFILE_DIR="$_candidate"
  fi
  unset _paths_lib _candidate
fi

GITHUB_ANALYST_PROFILE_DIR="${GITHUB_ANALYST_PROFILE_DIR:-$HOME/.hermes/profiles/github}"
GA_PROFILE_DIR="$GITHUB_ANALYST_PROFILE_DIR"
GA_REPORT_DIR="$GA_PROFILE_DIR/reports"
GA_SKILL_ROOT="$GA_PROFILE_DIR/skills/github-analyst"

GA_DAILY_TRENDING_DIR="$GA_SKILL_ROOT/daily-trending"
GA_VIDEO_PIPELINE_DIR="$GA_SKILL_ROOT/video-pipeline"
GA_REPORT_LIBRARY_DIR="$GA_SKILL_ROOT/report-library"
GA_SOCIAL_BRIEF_DIR="$GA_SKILL_ROOT/social-trend-brief"
GA_VIDEO_SCRIPT_DIR="$GA_SKILL_ROOT/video-script-generator"

GA_GENERATE_DAILY_REPORT="$GA_DAILY_TRENDING_DIR/scripts/generate_daily_report.py"
GA_TRENDING_SNAPSHOT="$GA_DAILY_TRENDING_DIR/scripts/github_trending_snapshot.py"
GA_VIDEO_GENERATOR="$GA_VIDEO_PIPELINE_DIR/scripts/video_generator.py"
GA_REPORT_INDEX="$GA_REPORT_LIBRARY_DIR/scripts/report_index.py"
GA_REPORT_DISPATCHER="$GA_REPORT_LIBRARY_DIR/scripts/report_dispatcher.py"
GA_SOCIAL_VALIDATE="$GA_SOCIAL_BRIEF_DIR/scripts/validate_social_brief.py"
GA_SOCIAL_FALLBACK="$GA_SOCIAL_BRIEF_DIR/scripts/generate_social_brief_fallback.py"
GA_VIDEO_SCRIPT_FALLBACK="$GA_VIDEO_SCRIPT_DIR/scripts/generate_video_script_fallback.py"

# Python for all github-analyst skill scripts.
# Override: export GITHUB_ANALYST_PYTHON=/path/to/python3
# Default: monorepo venv → GITHUB_ANALYST_PYTHON → pyenv → python3
_DEEPAGENTS_PYTHON_DEFAULT="/Users/gqli/work/deepagents/venv/bin/python3"
_ga_resolve_python() {
  if [ -n "${GITHUB_ANALYST_PYTHON:-}" ] && [ -x "$GITHUB_ANALYST_PYTHON" ]; then
    printf '%s\n' "$GITHUB_ANALYST_PYTHON"
    return 0
  fi
  if [ -x "$_DEEPAGENTS_PYTHON_DEFAULT" ]; then
    printf '%s\n' "$_DEEPAGENTS_PYTHON_DEFAULT"
    return 0
  fi
  local candidate=""
  for candidate in \
    "${PYENV_ROOT:+$PYENV_ROOT/shims/python3}" \
    "$HOME/.pyenv/shims/python3" \
    "$(command -v python3.12 2>/dev/null || true)" \
    "$(command -v python3.11 2>/dev/null || true)" \
    "$(command -v python3 2>/dev/null || true)"; do
    if [ -n "$candidate" ] && [ -x "$candidate" ]; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done
  return 1
}

GA_PYTHON="$(_ga_resolve_python || true)"
unset -f _ga_resolve_python 2>/dev/null || true
if [ -z "$GA_PYTHON" ]; then
  echo "❌ 未找到可用的 Python。请安装 pyenv/python3.12 或设置 GITHUB_ANALYST_PYTHON" >&2
  exit 1
fi
export GA_PYTHON GITHUB_ANALYST_PYTHON="${GITHUB_ANALYST_PYTHON:-$GA_PYTHON}"
