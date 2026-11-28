#!/usr/bin/env bash
set -euo pipefail
export LC_ALL="en_US.UTF-8"
export LANG="en_US.UTF-8"
export GITHUB_ANALYST_CHAT_TIMEOUT="${GITHUB_ANALYST_CHAT_TIMEOUT:-15}"

PROFILE_DIR="${HERMES_HOME:-${GITHUB_ANALYST_PROFILE_DIR:-$HOME/.hermes/profiles/github}}"
export HERMES_HOME="$PROFILE_DIR"

DATE="$(date +%Y-%m-%d)"
LOG_DIR="$PROFILE_DIR/logs/cron"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/github-analyst-video-pipeline-$DATE.log"

if "$PROFILE_DIR/scripts/github-analyst.sh" video-pipeline "$DATE" >"$LOG_FILE" 2>&1; then
  echo "OK video-pipeline date=$DATE log=$LOG_FILE"
else
  code=$?
  echo "ERROR video-pipeline date=$DATE exit=$code log=$LOG_FILE"
  exit "$code"
fi
