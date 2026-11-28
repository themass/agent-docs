#!/usr/bin/env bash
set -euo pipefail

###############################################################################
# GitHub Analyst — Cron 定时任务配置
#
# 创建定时任务：
#   1. daily-trending          — 每日 08:00
#   2. production-tool-radar   — 每日 08:30
#   3. social-trend-brief      — 每日 08:45
#   4. video-pipeline          — 每日 09:00
#   5. weekly-deep-analysis    — 每周一 08:00
#
# 用法: ./setup-cron.sh
# 前提: Gateway 必须在运行中
###############################################################################

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROFILE_DIR="$(dirname "$SCRIPT_DIR")"

export HERMES_HOME="$PROFILE_DIR"

HERMES_BIN="${HERMES_BIN:-/Users/gqli/work/deepagents/venv/bin/hermes}"
if [ ! -x "$HERMES_BIN" ]; then
  HERMES_BIN="/Users/gqli/work/deepagents/hermes-dev/_hermes-cli.sh"
fi

if [ -z "$HERMES_BIN" ]; then
  echo "❌ 找不到 hermes CLI"
  exit 1
fi

echo "🔧 配置 GitHub Analyst 定时任务"
echo ""

chmod +x \
  "$SCRIPT_DIR/github-analyst-daily.sh" \
  "$SCRIPT_DIR/github-analyst-radar.sh" \
  "$SCRIPT_DIR/github-analyst-weekly.sh" \
  "$SCRIPT_DIR/github-analyst-video-pipeline.sh" \
  "$SCRIPT_DIR/github-analyst-social-brief.sh"

# --- 日报：每 24 小时 ---
echo "📊 创建日报定时任务 (每日)"
"$HERMES_BIN" cron create \
  --name "daily-trending" \
  --profile github \
  --deliver local \
  --script "github-analyst-daily.sh" \
  --no-agent \
  "0 8 * * *" \
  2>&1 && echo "  ✅ 日报任务已创建" || echo "  ⚠️  日报任务创建失败（可能已存在）"

echo ""

# --- 工具雷达：每 24 小时 ---
echo "🧭 创建生产级工具雷达定时任务 (每日)"
"$HERMES_BIN" cron create \
  --name "production-tool-radar" \
  --profile github \
  --deliver local \
  --script "github-analyst-radar.sh" \
  --no-agent \
  "30 8 * * *" \
  2>&1 && echo "  ✅ 工具雷达任务已创建" || echo "  ⚠️  工具雷达任务创建失败（可能已存在）"

echo ""

# --- 周报：每 168 小时（7天）---
echo "📈 创建周报定时任务 (每周)"
"$HERMES_BIN" cron create \
  --name "weekly-deep-analysis" \
  --profile github \
  --deliver local \
  --script "github-analyst-weekly.sh" \
  --no-agent \
  "0 8 * * 1" \
  2>&1 && echo "  ✅ 周报任务已创建" || echo "  ⚠️  周报任务创建失败（可能已存在）"

echo ""

# --- 视频 Pipeline：每 24 小时 ---
echo "🎬 创建视频 Pipeline 定时任务 (每日)"
"$HERMES_BIN" cron create \
  --name "video-pipeline" \
  --profile github \
  --deliver local \
  --script "github-analyst-video-pipeline.sh" \
  --no-agent \
  "0 9 * * *" \
  2>&1 && echo "  ✅ 视频 Pipeline 任务已创建" || echo "  ⚠️  视频 Pipeline 任务创建失败（可能已存在）"

echo ""

# --- 社区简报：每日 08:45（依赖日报）---
echo "📰 创建社区趋势简报定时任务 (每日 08:45)"
"$HERMES_BIN" cron create \
  --name "social-trend-brief" \
  --profile github \
  --deliver local \
  --script "github-analyst-social-brief.sh" \
  --no-agent \
  "45 8 * * *" \
  2>&1 && echo "  ✅ 社区简报任务已创建" || echo "  ⚠️  社区简报任务创建失败（可能已存在）"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# --- 查看任务列表 ---
echo "📋 当前定时任务列表："
"$HERMES_BIN" cron list 2>&1 || true

echo ""
echo "✅ 配置完成！"
echo ""
echo "管理命令："
echo "  hermes cron list                           # 查看任务"
echo "  hermes cron run daily-trending              # 立即执行日报"
echo "  hermes cron run production-tool-radar       # 立即执行工具雷达"
echo "  hermes cron run weekly-deep-analysis        # 立即执行周报"
echo "  hermes cron run video-pipeline              # 立即执行视频 Pipeline"
echo "  hermes cron run social-trend-brief          # 立即执行社区简报"
echo "  hermes cron pause daily-trending            # 暂停日报"
echo "  hermes cron resume daily-trending           # 恢复日报"
echo ""
echo "手动触发后门："
echo "  \$HERMES_HOME/scripts/github-analyst.sh daily"
echo "  \$HERMES_HOME/scripts/github-analyst.sh radar"
echo "  \$HERMES_HOME/scripts/github-analyst.sh weekly"
echo "  \$HERMES_HOME/scripts/github-analyst.sh video-pipeline"
echo "  \$HERMES_HOME/scripts/github-analyst.sh social-brief"
echo "  \$HERMES_HOME/scripts/github-analyst.sh sop"
echo ""
echo "Skill 脚本（直接调用）："
echo "  skills/github-analyst/daily-trending/scripts/generate_daily_report.py"
echo "  skills/github-analyst/video-pipeline/scripts/video_generator.py"
echo "  skills/github-analyst/report-library/scripts/report_index.py"
