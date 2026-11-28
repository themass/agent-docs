#!/usr/bin/env bash
set -euo pipefail

###############################################################################
# GitHub Analyst — 手动触发后门
#
# 用法:
#   ./github-analyst.sh daily              # 触发日报（当日覆盖）
#   ./github-analyst.sh radar              # 触发生产级工具雷达
#   ./github-analyst.sh weekly             # 触发周报
#   ./github-analyst.sh video              # 触发视频脚本
#   ./github-analyst.sh latest-video       # 显示最新视频路径
#   ./github-analyst.sh open-latest-video  # 打开最新视频
#   ./github-analyst.sh library            # 刷新并查看报告库索引
#   ./github-analyst.sh all                # 全部触发
#   ./github-analyst.sh daily 2026-05-29   # 指定日期
#
# 依赖: hermes CLI (hermes-agent/.venv/bin/hermes)
###############################################################################

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROFILE_DIR="$(dirname "$SCRIPT_DIR")"
_env_file="$PROFILE_DIR/.env"
if [ -f "$_env_file" ]; then
  set -a
  # shellcheck disable=SC1090
  source "$_env_file"
  set +a
fi
unset _env_file
# shellcheck source=../skills/github-analyst/lib/paths.sh
source "$PROFILE_DIR/skills/github-analyst/lib/paths.sh"
ACTION="${1:-help}"
TARGET_DATE="${2:-$(date +%Y-%m-%d)}"
REPORT_DIR="$PROFILE_DIR/reports"

HERMES_BIN="${HERMES_BIN:-/Users/gqli/work/deepagents/venv/bin/hermes}"

if [ ! -x "$HERMES_BIN" ]; then
  HERMES_BIN="/Users/gqli/work/deepagents/hermes-dev/_hermes-cli.sh"
fi

if [ -z "$HERMES_BIN" ] && [[ "$ACTION" != "library" && "$ACTION" != "reports" && "$ACTION" != "index" && "$ACTION" != "help" && "$ACTION" != "--help" && "$ACTION" != "-h" ]]; then
  echo "❌ 找不到 hermes CLI。请设置 HERMES_BIN 环境变量或确保 hermes 在 PATH 中。"
  exit 1
fi

export HERMES_HOME="$PROFILE_DIR"

YEAR="$(echo "$TARGET_DATE" | cut -d- -f1)"
MONTH="$(echo "$TARGET_DATE" | cut -d- -f2)"
mkdir -p "$REPORT_DIR/$YEAR/$MONTH"

dispatch_report() {
  local report_file="$1"
  if [ -f "$GA_REPORT_DISPATCHER" ] && [ -f "$report_file" ]; then
    "$GA_PYTHON" "$GA_REPORT_DISPATCHER" "$report_file" --report-dir "$REPORT_DIR" --stdout || true
  elif [ -f "$GA_REPORT_INDEX" ]; then
    "$GA_PYTHON" "$GA_REPORT_INDEX" --report-dir "$REPORT_DIR" || true
  fi
}

require_nonempty_file() {
  local file="$1"
  local label="$2"
  if [ ! -s "$file" ]; then
    echo "❌ $label 未生成或为空: $file"
    return 1
  fi
}

cleanup_empty_file() {
  local file="$1"
  if [ -f "$file" ] && [ ! -s "$file" ]; then
    rm -f "$file"
    echo "🧹 已删除空文件: $file"
  fi
}

run_hermes_chat() {
  local skill="$1"
  local prompt="$2"
  local timeout_seconds="${GITHUB_ANALYST_CHAT_TIMEOUT:-75}"
  HERMES_BIN="$HERMES_BIN" "$GA_PYTHON" - "$timeout_seconds" "$skill" "$prompt" <<'PY'
from __future__ import annotations

import os
import subprocess
import sys

timeout = int(sys.argv[1])
skill = sys.argv[2]
prompt = sys.argv[3]
cmd = [os.environ["HERMES_BIN"], "chat", "-s", skill, "-Q", "-q", prompt]
try:
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
except subprocess.TimeoutExpired as exc:
    if exc.stdout:
        sys.stdout.write(exc.stdout if isinstance(exc.stdout, str) else exc.stdout.decode(errors="replace"))
    if exc.stderr:
        sys.stderr.write(exc.stderr if isinstance(exc.stderr, str) else exc.stderr.decode(errors="replace"))
    print(f"⚠️  Hermes chat 超时（{timeout}s）: {skill}", file=sys.stderr)
    sys.exit(124)
sys.stdout.write(result.stdout)
sys.stderr.write(result.stderr)
sys.exit(result.returncode)
PY
}

generate_social_brief_fallback() {
  local daily_report="$1"
  local social_file="$2"
  "$GA_PYTHON" "$GA_SOCIAL_FALLBACK" "$daily_report" "$social_file" "$TARGET_DATE"
}

generate_video_script_fallback() {
  local daily_report="$1"
  local script_file="$2"
  "$GA_PYTHON" "$GA_VIDEO_SCRIPT_FALLBACK" "$daily_report" "$script_file" "$TARGET_DATE"
}

validate_social_brief() {
  local daily_report="$1"
  local social_file="$2"
  "$GA_PYTHON" "$GA_SOCIAL_VALIDATE" "$daily_report" "$social_file"
}

run_daily() {
  echo "📊 触发日报 — $TARGET_DATE"
  echo "   输出: ${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}.md"
  echo ""

  "$GA_PYTHON" "$GA_GENERATE_DAILY_REPORT" \
    --date "$TARGET_DATE" \
    --report-dir "$REPORT_DIR" \
    --limit 25 || {
      if [ -s "${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}.md" ]; then
        echo "⚠️  GitHub Trending 抓取失败，复用已存在的非空日报继续执行: ${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}.md"
      else
        return 1
      fi
    }

  if require_nonempty_file "${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}.md" "日报"; then
    echo ""
    echo "✅ 日报已生成: ${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}.md"
    dispatch_report "${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}.md"
    if [ "${GITHUB_ANALYST_SKIP_AUTO_VIDEO:-0}" != "1" ]; then
      echo ""
      echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
      echo "🎬 自动触发视频 Pipeline…"
      echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
      echo ""
      if ! run_video_pipeline; then
        echo "❌ 日报后的视频 Pipeline 失败" >&2
        return 1
      fi
    fi
  else
    echo ""
    echo "⚠️  日报文件未找到，请检查 Hermes 输出日志"
    return 1
  fi
}

run_radar() {
  echo "🧭 触发生产级工具雷达 — $TARGET_DATE"
  echo "   输出: ${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-production-radar.md"
  echo ""

  run_hermes_chat production-tool-radar \
    "今天是 ${TARGET_DATE}。请执行 production-tool-radar skill 的完整流程，检索生产级或非常有用的 GitHub 工具和项目，生成工具雷达报告。必须将报告写入 ${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-production-radar.md（已有则覆盖）。" \
    2>&1 || true

  if require_nonempty_file "${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-production-radar.md" "工具雷达"; then
    echo ""
    echo "✅ 工具雷达已生成: ${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-production-radar.md"
    dispatch_report "${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-production-radar.md"
  else
    echo ""
    echo "⚠️  工具雷达文件未找到，请检查 Hermes 输出日志"
    return 1
  fi
}

run_weekly() {
  echo "📈 触发周报 — $TARGET_DATE"
  echo "   输出: ${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-weekly.md"
  echo ""

  run_hermes_chat weekly-deep-analysis \
    "今天是 ${TARGET_DATE}。请执行 weekly-deep-analysis skill 的完整流程，生成本周 GitHub 深度分析周报。必须包含本周去重后的项目总览列表和简介。将报告写入 ${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-weekly.md（已有则覆盖）。" \
    2>&1 || true

  if require_nonempty_file "${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-weekly.md" "周报"; then
    echo ""
    echo "✅ 周报已生成: ${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-weekly.md"
    dispatch_report "${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-weekly.md"
  else
    echo ""
    echo "⚠️  周报文件未找到，请检查 Hermes 输出日志"
    return 1
  fi
}

run_video() {
  echo "🎬 触发视频脚本 — $TARGET_DATE"
  echo "   输出: ${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-video-script.md"
  echo ""

  local script_file="${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-video-script.md"
  local daily_report="${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}.md"
  local weekly_report
  local source_prompt
  if [ -f "$daily_report" ]; then
    source_prompt="基于今日日报（${daily_report}）生成日报短视频脚本，项目必须严格限制在日报 GitHub Trending Top 10 内"
  else
    weekly_report="$(find "$REPORT_DIR" -name "*-weekly.md" -type f | sort | tail -1)"
    if [ -z "$weekly_report" ]; then
      echo "❌ 找不到日报或周报，视频脚本生成中止"
      return 1
    fi
    source_prompt="基于最近一期周报（${weekly_report}）生成周报深度视频脚本"
  fi

  run_hermes_chat video-script-generator \
    "今天是 ${TARGET_DATE}。请按 video-script-generator Skill 的「GitHub 趋势分析师」模式，${source_prompt}。不要做普通项目安利，必须输出本期主题 thesis、入选项目叙事链、完整口播文本、分镜表、小红书发布素材和质量自检。开场第一句必须是行业判断，不要用「哈喽大家」；每个项目必须有链上角色；完整口播文本不要写（开场）（第一个）【结尾】等舞台标记。将脚本写入 ${script_file}（已有则覆盖）。" \
    2>&1 || true

  if require_nonempty_file "$script_file" "视频脚本"; then
    echo ""
    echo "✅ 视频脚本已生成: $script_file"
    dispatch_report "$script_file"
  else
    echo ""
    echo "⚠️  视频脚本文件未找到，请检查 Hermes 输出日志"
    return 1
  fi
}

render_video_assets() {
  local script_file="$1"
  local video_file="$2"
  local daily_report="$3"

  echo "⏳ Stage 2: 生成视频（可能需要 2-5 分钟）…"
  echo "🐍 Python: $GA_PYTHON ($("$GA_PYTHON" --version 2>&1))"
  if [ -d "$PROFILE_DIR/home" ]; then
    export HOME="$PROFILE_DIR/home"
    echo "🏠 Playwright HOME: $HOME"
  fi
  local audio_args=()
  local tts_config="${GITHUB_ANALYST_TTS_CONFIG:-$PROFILE_DIR/config/tts-providers.yaml}"
  export GITHUB_ANALYST_TTS_CONFIG="$tts_config"
  if [ -n "${GITHUB_ANALYST_VIDEO_AUDIO_FILE:-}" ]; then
    audio_args=(--audio-file "$GITHUB_ANALYST_VIDEO_AUDIO_FILE")
    echo "🎙️  使用固定音频: $GITHUB_ANALYST_VIDEO_AUDIO_FILE"
  elif [ "${GITHUB_ANALYST_FORCE_PLACEHOLDER_AUDIO:-}" = "1" ] && [ -f "$PROFILE_DIR/audio_cache/github-video-placeholder.mp3" ]; then
    audio_args=(--audio-file "$PROFILE_DIR/audio_cache/github-video-placeholder.mp3")
    echo "🎙️  强制使用占位音频（MVP 验证）: $PROFILE_DIR/audio_cache/github-video-placeholder.mp3"
  elif [ -f "$PROFILE_DIR/audio_cache/github-video-placeholder.mp3" ] && [ -z "${VOLCENGINE_APP_ID:-}" ] && [ ! -s "$tts_config" ]; then
    audio_args=(--audio-file "$PROFILE_DIR/audio_cache/github-video-placeholder.mp3")
    echo "🎙️  使用占位音频（MVP 验证）: $PROFILE_DIR/audio_cache/github-video-placeholder.mp3"
  elif [ -s "$tts_config" ]; then
    echo "🎙️  使用 TTS 配置: $tts_config"
  fi
  local video_cmd=(
    "$GA_PYTHON" -u "$GA_VIDEO_GENERATOR"
    --script "$script_file"
    --output "$video_file"
    --engine auto
    --tts auto
    --source-report "$daily_report"
    --source-project-limit 10
    --visual-project-limit 3
  )
  if [ "${#audio_args[@]}" -gt 0 ]; then
    video_cmd+=("${audio_args[@]}")
  fi
  if ! "${video_cmd[@]}" 2>&1; then
    cleanup_empty_file "$video_file"
    cleanup_empty_file "${video_file%.mp4}-cover.jpg"
    echo "❌ 视频生成失败：GitHub 页面滚动方案未成功，未输出视频文件" >&2
    echo "   排查：确认 Playwright Chromium 已安装在 \$PROFILE_DIR/home，且可访问 github.com" >&2
    echo "   手动重试：$GA_PYTHON -u $GA_VIDEO_GENERATOR --script $script_file --output $video_file --engine fallback --source-report $daily_report" >&2
    return 1
  fi

  if ! require_nonempty_file "$video_file" "视频"; then
    cleanup_empty_file "$video_file"
    cleanup_empty_file "${video_file%.mp4}-cover.jpg"
    return 1
  fi
}

show_video_package() {
  local script_file="$1"
  local video_file="$2"
  local publish_file="$3"

  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo "📦 视频素材包"
  [ -s "$video_file" ]   && echo "  📹 视频  : $video_file"   || echo "  📹 视频  : （待生成）$video_file"
  [ -f "$script_file" ]  && echo "  📝 脚本  : $script_file"
  [ -f "$publish_file" ] && echo "  📋 发布  : $publish_file"
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo ""

  if [ -f "$publish_file" ]; then
    echo "👉 发布指引："
    head -40 "$publish_file"
    echo ""
  fi
}

run_video_render() {
  echo "🎬 只渲染视频 — $TARGET_DATE"
  echo "   Stage 1: 跳过脚本生成，复用已有 video-script.md"
  echo "   Stage 2: 视频生成（TTS + GitHub 页面滚动，失败即中止）"
  echo "   Stage 3: 输出小红书发布素材包"
  echo ""

  local script_file="${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-video-script.md"
  local video_file="${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-video.mp4"
  local daily_report="${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}.md"
  local publish_file="${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-video-publish.md"

  if ! require_nonempty_file "$script_file" "视频脚本"; then
    echo "❌ 已跳过脚本生成，但找不到可用脚本: $script_file"
    echo "   先运行: github-analyst.sh video-pipeline $TARGET_DATE"
    return 1
  fi
  if ! require_nonempty_file "$daily_report" "日报"; then
    echo "❌ 已跳过日报/脚本生成，但找不到日报: $daily_report"
    echo "   先运行: github-analyst.sh daily $TARGET_DATE"
    return 1
  fi

  if ! render_video_assets "$script_file" "$video_file" "$daily_report"; then
    echo "❌ video-render 失败：未生成视频文件" >&2
    return 1
  fi
  echo ""
  show_video_package "$script_file" "$video_file" "$publish_file"
  echo "💡 预览视频：open $video_file"

  dispatch_report "$script_file"
}

run_video_pipeline() {
  local auto_mode="${2:-}"
  echo "🎬 触发视频 Pipeline — $TARGET_DATE"
  echo "   Stage 1: 生成视频脚本"
  echo "   Stage 2: 视频生成（TTS + GitHub 页面滚动，失败即中止）"
  echo "   Stage 3: 输出小红书发布素材包"
  echo ""

  local script_file="${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-video-script.md"
  local video_file="${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-video.mp4"

  # --- Stage 1: 生成视频脚本 ---
  # 优先从日报生成（日报版 60-90s），若日报不存在则降级到周报版
  local daily_report="${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}.md"
  local daily_source_prompt
  if [ -f "$daily_report" ]; then
    daily_source_prompt="基于今日日报（${daily_report}）"
  else
    echo "❌ 今日日报不存在，视频 Pipeline 中止: $daily_report"
    return 1
  fi

  if ! run_hermes_chat video-script-generator \
    "今天是 ${TARGET_DATE}。${daily_source_prompt}，请按 video-script-generator Skill 的「GitHub 趋势分析师」模式生成一条 90-150 秒的小红书/抖音短视频脚本，并写入 ${script_file}（已有则覆盖）。项目来源必须严格限制在今日日报 GitHub Trending Top 10 内，不允许引入日报之外的项目。不要做普通 TOP3 安利，必须先提炼「本期主题」和一句话 thesis，再选择 3 个能形成叙事链的项目；每个项目必须保留原始排名、GitHub URL 和「链上角色」（例如标准制定者、工程增强包、成本压缩网关、落地载体）。脚本必须包含：## 基本信息、## 本期主题、## 入选项目、## 完整口播文本、## 分镜表、## 小红书发布素材、## 质量自检。完整口播文本必须是纯口播，不要写（开场）（第一个）【结尾】等舞台标记；开场第一句必须是行业判断，不要用「哈喽大家」；结尾必须有长期思考或落地建议。分镜表必须为每个项目安排至少一个 github_scroll_callout，并包含 concept_card / ranking_chart / summary_card 等画面规划。数字保留阿拉伯数字写法（如 1200、3600），视频流水线会自动转换 TTS 读法。" \
    2>&1; then
    echo "❌ Stage 1 失败：Hermes 视频脚本生成超时或异常，Pipeline 中止" >&2
    echo "   日志：$PROFILE_DIR/logs/agent.log" >&2
    return 1
  fi

  if ! require_nonempty_file "$script_file" "视频脚本"; then
    echo "❌ Stage 1 失败：视频脚本文件未生成: $script_file" >&2
    return 1
  fi
  echo "✅ Stage 1 完成: $script_file"
  echo ""

  # --- Stage 2: 视频生成 ---
  if ! render_video_assets "$script_file" "$video_file" "$daily_report"; then
    echo "❌ Stage 2 失败：GitHub 页面滚动视频未生成，Pipeline 中止" >&2
    return 1
  fi

  echo ""

  # --- Stage 3: 显示素材包 ---
  local publish_file="${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-video-publish.md"
  show_video_package "$script_file" "$video_file" "$publish_file"

  # 是否自动打开创作者中心（需要用户确认）
  if [ "$auto_mode" != "--auto" ]; then
    echo "💡 在浏览器发布：open https://creator.xiaohongshu.com/publish/publish"
    echo "   （或运行 'open $video_file' 先预览视频）"
  else
    echo "🌐 打开小红书创作者中心…"
    open "https://creator.xiaohongshu.com/publish/publish" 2>/dev/null || true
  fi

  dispatch_report "$script_file"
}

run_social_brief() {
  echo "📰 触发社区趋势简报 — $TARGET_DATE"
  echo "   输出: ${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-social-brief.md"
  echo ""

  local daily_report="${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}.md"
  if [ ! -f "$daily_report" ]; then
    echo "⚠️  今日日报不存在，先触发日报…"
    run_daily
  fi

  run_hermes_chat social-trend-brief \
    "今天是 ${TARGET_DATE}。请执行 social-trend-brief Skill 完整流程：必须只从 ${daily_report} 提取 Trending Top 3，调用 last30days 检索各项目社区讨论，合成中文简报写入 ${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-social-brief.md（已有则覆盖），并更新 reports/index.md。禁止使用其他日期或历史报告里的项目。" \
    2>&1 || {
      echo "⚠️  社区检索超时或失败，生成降级社区简报"
      generate_social_brief_fallback "$daily_report" "${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-social-brief.md" || true
    }

  if require_nonempty_file "${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-social-brief.md" "社区简报" && validate_social_brief "$daily_report" "${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-social-brief.md"; then
    echo ""
    echo "✅ 社区简报已生成: ${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-social-brief.md"
    dispatch_report "${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-social-brief.md"
  else
    echo ""
    echo "⚠️  社区简报无效，请检查 Hermes 输出日志"
    mv "${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-social-brief.md" "${REPORT_DIR}/${YEAR}/${MONTH}/${TARGET_DATE}-social-brief.invalid.md" 2>/dev/null || true
    return 1
  fi
}

REPORT_VIEWER_PORT="${REPORT_VIEWER_PORT:-18765}"
REPORT_VIEWER_PID_FILE="${HERMES_HOME:-$HOME/.hermes}/.runtime/reports-viewer.pid"

run_library() {
  echo "📚 刷新 GitHub 分析师报告库"
  echo "   目录: $REPORT_DIR"
  echo ""

  if [ -f "$GA_REPORT_INDEX" ]; then
    "$GA_PYTHON" "$GA_REPORT_INDEX" --report-dir "$REPORT_DIR" --html || true
  fi

  local index_file="$REPORT_DIR/index.md"
  if [ -f "$index_file" ]; then
    echo ""
    echo "✅ 报告索引: $index_file"
    if [ -f "$REPORT_DIR/index.html" ]; then
      echo "🌐 网页浏览: github-analyst.sh browse"
      echo "   或 Chat 里说「打开报告库网页」"
    fi
  else
    echo "⚠️  报告索引未找到，请检查 report_index.py"
  fi
}

run_browse() {
  echo "🌐 打开报告库网页"
  echo "   目录: $REPORT_DIR"
  echo ""

  if [ -f "$GA_REPORT_INDEX" ]; then
    "$GA_PYTHON" "$GA_REPORT_INDEX" --report-dir "$REPORT_DIR" --html || true
  fi

  if [ ! -f "$REPORT_DIR/index.html" ]; then
    echo "❌ 未生成 index.html，请检查 report_index.py"
    return 1
  fi

  mkdir -p "$(dirname "$REPORT_VIEWER_PID_FILE")"
  local url="http://127.0.0.1:${REPORT_VIEWER_PORT}/index.html"

  if [ -f "$REPORT_VIEWER_PID_FILE" ]; then
    local old_pid
    old_pid="$(cat "$REPORT_VIEWER_PID_FILE" 2>/dev/null || true)"
    if [ -n "$old_pid" ] && kill -0 "$old_pid" 2>/dev/null; then
      echo "✅ 报告库服务已在运行 (pid $old_pid)"
      echo "   $url"
      if command -v open >/dev/null 2>&1; then
        open "$url" || true
      fi
      return 0
    fi
    rm -f "$REPORT_VIEWER_PID_FILE"
  fi

  (
    cd "$REPORT_DIR" || exit 1
    exec "$GA_PYTHON" -m http.server "$REPORT_VIEWER_PORT" --bind 127.0.0.1
  ) >/dev/null 2>&1 &
  local pid=$!
  echo "$pid" >"$REPORT_VIEWER_PID_FILE"
  sleep 0.4

  if ! kill -0 "$pid" 2>/dev/null; then
    echo "❌ 无法启动本地浏览服务（端口 ${REPORT_VIEWER_PORT} 可能被占用）"
    rm -f "$REPORT_VIEWER_PID_FILE"
    return 1
  fi

  echo "✅ 已在浏览器打开报告库"
  echo "   $url"
  echo "   停止服务: github-analyst.sh stop-browse"
  if command -v open >/dev/null 2>&1; then
    open "$url" || true
  fi
}

stop_browse() {
  if [ ! -f "$REPORT_VIEWER_PID_FILE" ]; then
    echo "报告库浏览服务未运行"
    return 0
  fi
  local pid
  pid="$(cat "$REPORT_VIEWER_PID_FILE" 2>/dev/null || true)"
  if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
    kill "$pid" 2>/dev/null || true
    echo "✅ 已停止报告库浏览服务 (pid $pid)"
  else
    echo "报告库浏览服务未运行（已清理 pid 文件）"
  fi
  rm -f "$REPORT_VIEWER_PID_FILE"
}

show_latest_video() {
  local latest_video
  latest_video="$("$GA_PYTHON" - "$REPORT_DIR" <<'PY'
from pathlib import Path
import sys

root = Path(sys.argv[1])
videos = [p for p in root.glob("*/*/*-video.mp4") if p.is_file()]
videos.sort(key=lambda p: p.stat().st_mtime, reverse=True)
print(videos[0] if videos else "")
PY
)"

  if [ -z "$latest_video" ]; then
    echo "❌ 未找到视频文件（*-video.mp4）"
    echo "   报告目录: $REPORT_DIR"
    return 1
  fi

  local latest_cover="${latest_video%.mp4}-video-cover.jpg"
  if [ ! -f "$latest_cover" ]; then
    latest_cover="${latest_video%.mp4}-cover.jpg"
  fi
  local latest_publish="${latest_video%-video.mp4}-video-publish.md"

  echo "🎬 最新视频"
  echo "  视频: $latest_video"
  if [ -f "$latest_cover" ]; then
    echo "  封面: $latest_cover"
  fi
  if [ -f "$latest_publish" ]; then
    echo "  发布指引: $latest_publish"
  fi
}

open_latest_video() {
  local latest_video
  latest_video="$("$GA_PYTHON" - "$REPORT_DIR" <<'PY'
from pathlib import Path
import sys

root = Path(sys.argv[1])
videos = [p for p in root.glob("*/*/*-video.mp4") if p.is_file()]
videos.sort(key=lambda p: p.stat().st_mtime, reverse=True)
print(videos[0] if videos else "")
PY
)"

  if [ -z "$latest_video" ]; then
    echo "❌ 未找到可打开的视频文件（*-video.mp4）"
    echo "   报告目录: $REPORT_DIR"
    return 1
  fi

  show_latest_video
  echo ""
  echo "🌐 正在打开视频文件…"
  open "$latest_video" 2>/dev/null || {
    echo "⚠️  自动打开失败，请手动执行："
    echo "   open \"$latest_video\""
    return 1
  }
}

run_daily_sop() {
  echo "🚀 重跑 GitHub 分析师日常 SOP — $TARGET_DATE"
  echo "   顺序: 日报 → 工具雷达 → 社区简报 → 视频 Pipeline → 报告库"
  echo ""

  GITHUB_ANALYST_SKIP_AUTO_VIDEO=1 run_daily
  echo ""
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo ""
  run_radar
  echo ""
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo ""
  run_social_brief
  echo ""
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo ""
  run_video_pipeline
  echo ""
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo ""
  run_library
}

case "$ACTION" in
  daily)
    run_daily
    ;;
  weekly)
    run_weekly
    ;;
  radar|tools|production)
    run_radar
    ;;
  video)
    run_video
    ;;
  video-render|render-video|render|vr)
    run_video_render
    ;;
  video-pipeline|pipeline|vp)
    run_video_pipeline "$ACTION" "${3:-}"
    ;;
  social-brief|social|last30days|l30d)
    run_social_brief
    ;;
  latest-video|video-latest|最新视频)
    show_latest_video
    ;;
  open-latest-video|video-open|打开最新视频)
    open_latest_video
    ;;
  library|reports|index)
    run_library
    ;;
  browse|open-library|web|网页|打开报告库)
    run_browse
    ;;
  stop-browse|stop-web)
    stop_browse
    ;;
  sop|rerun|full|all)
    run_daily_sop
    ;;
  help|--help|-h|*)
    cat <<'USAGE'
GitHub Analyst — 手动触发后门

用法:
  github-analyst.sh <command> [date]

命令:
  daily              生成日报（当日覆盖）[日报完成后自动触发 video-pipeline]
  radar              生成生产级工具雷达（当日覆盖）
  weekly             生成周报（当日覆盖）
  video              生成趋势分析视频脚本（thesis → 叙事链 → 分镜表）
  video-pipeline     完整视频 Pipeline：趋势脚本 → GitHub 滚动红框视频 → 发布素材包
  video-render       只渲染视频：复用已有脚本 → GitHub 滚动红框视频 → 发布素材包
  latest-video       显示最新视频路径
  open-latest-video  打开最新视频（macOS 使用 open）
  social-brief       社区趋势简报（last30days：Reddit/HN 社区讨论）
  library            刷新报告库索引（生成 index.md + index.html）
  browse             在浏览器打开报告库（推荐，普通用户用这个）
  stop-browse        停止报告库本地浏览服务
  sop|rerun|full|all 重跑日常 SOP（日报 → 工具雷达 → 社区简报 → 视频 Pipeline → 报告库）
  help               显示此帮助

视频内容体系:
  人设              GitHub 趋势分析师，不是热榜搬运工
  脚本框架          本期主题 thesis → 项目叙事链 → 完整口播 → 分镜表 → 长期思考
  分镜规范          concept_card / ranking_chart / github_scroll_callout / summary_card
  生产策略          GitHub 页面滚动红框失败即中止，不生成旧 card-scroll 截图版
  规范产物          *-video-script.md / *-storyboard.md / *-production-spec.yaml / *-video.mp4

可选参数:
  date               指定日期，格式 YYYY-MM-DD（默认今天）
  --auto             video-pipeline 专用，跳过审核自动打开浏览器

示例:
  github-analyst.sh daily                        # 今日日报 + 自动触发视频 pipeline
  github-analyst.sh daily 2026-05-29             # 补昨天的日报
  github-analyst.sh video                         # 只生成趋势分析脚本和分镜表
  github-analyst.sh video 2026-05-29              # 指定日期只生成趋势分析脚本
  github-analyst.sh video-pipeline               # 运行视频 pipeline（趋势脚本+视频+素材包）
  github-analyst.sh video-pipeline 2026-05-29    # 指定日期运行视频 pipeline
  github-analyst.sh video-render                 # 复用今天脚本，只重新生成视频/封面/发布指引
  github-analyst.sh video-render 2026-05-29      # 指定日期只重新生成视频
  github-analyst.sh social-brief                 # 今日社区简报（基于日报 Top 3）
  github-analyst.sh social-brief 2026-05-30      # 指定日期社区简报
  github-analyst.sh latest-video                 # 显示最新视频路径
  github-analyst.sh open-latest-video            # 打开最新视频
  github-analyst.sh video-pipeline today --auto  # 生成后自动打开小红书发布页
  github-analyst.sh radar                        # 今日生产级工具雷达
  github-analyst.sh weekly                       # 本周周报
  github-analyst.sh library                      # 刷新报告库索引
  github-analyst.sh browse                       # 浏览器打开报告库（推荐）
  github-analyst.sh sop                          # 重跑今天完整日常 SOP
  github-analyst.sh sop 2026-05-31               # 重跑指定日期完整日常 SOP

报告归档位置:
  ~/.hermes/profiles/github/reports/YYYY/MM/

USAGE
    ;;
esac
