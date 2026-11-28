#!/usr/bin/env bash
set -euo pipefail

# Install GitHub Analyst profile into ~/.hermes/profiles/github
#
# Usage:
#   ./install.sh
#   ./install.sh /path/to/custom/profile

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
TARGET="${1:-$HOME/.hermes/profiles/github}"

echo "Installing GitHub Analyst profile to: $TARGET"
mkdir -p "$TARGET/reports" "$TARGET/logs/cron" "$TARGET/config"

rsync -a \
  --exclude 'reports/.gitkeep' \
  "$SCRIPT_DIR/skills/" "$TARGET/skills/"

rsync -a "$SCRIPT_DIR/scripts/" "$TARGET/scripts/"
chmod +x "$TARGET/scripts/"*.sh "$TARGET/skills/github-analyst/"**/scripts/*.py 2>/dev/null || true

if [ ! -f "$TARGET/config/tts-providers.yaml" ] && [ -f "$SCRIPT_DIR/config/tts-providers.example.yaml" ]; then
  cp "$SCRIPT_DIR/config/tts-providers.example.yaml" "$TARGET/config/tts-providers.yaml"
  echo "Created $TARGET/config/tts-providers.yaml from example (edit before video pipeline)."
fi

if [ -f "$SCRIPT_DIR/SOUL.md" ] && [ ! -f "$TARGET/SOUL.md" ]; then
  cp "$SCRIPT_DIR/SOUL.md" "$TARGET/SOUL.md"
fi

mkdir -p "$TARGET/scripts/dispatchers"
ln -sf "../../skills/github-analyst/report-library/assets/dispatcher_config.yaml" \
  "$TARGET/scripts/dispatchers/dispatcher_config.yaml"

echo "Done."
echo "  HERMES_HOME=$TARGET"
echo "  Run: $TARGET/scripts/github-analyst.sh help"
