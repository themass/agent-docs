#!/usr/bin/env bash
# install-last30days.sh — 把上游 last30days 技能装到 Hermes host 级技能目录。
# 上游是独立开源项目（mvanhorn/last30days-skill，MIT），我们不 vendoring 其源码，
# 只 pin 版本 + 校验，换机器重跑本脚本即可重建。
#
# 用法:
#   ./install-last30days.sh            # 安装/升级到 PINNED_VERSION
#   ./install-last30days.sh --check    # 只对比已装版本与 PINNED_VERSION
set -euo pipefail

PINNED_VERSION="4.8.1"          # 2026-11-28 发布；升级时改这里并重跑验证（见下）
REPO="https://github.com/mvanhorn/last30days-skill.git"
SKILLS_ROOT="${HERMES_SKILLS_ROOT:-$HOME/.hermes/skills}"
DST="$SKILLS_ROOT/research/last30days"
BACKUP_ROOT="${HERMES_SKILLS_BACKUP:-$HOME/.hermes/skills-backup}"

log() { printf '\033[1;36m[l30d]\033[0m %s\n' "$*"; }
die() { printf '\033[1;31m[l30d] ERROR:\033[0m %s\n' "$*" >&2; exit 1; }

realpath_compat() {  # BSD readlink 没有 -f，用 python 跨平台解引用
  python3 -c 'import os,sys; print(os.path.realpath(sys.argv[1]))' "$1"
}

installed_version() {
  [[ -f "$DST/SKILL.md" ]] || { echo "(none)"; return; }
  grep -m1 -E '^\s*version:' "$DST/SKILL.md" 2>/dev/null \
    | sed -E 's/.*"([^"]+)".*/\1/'
}

if [[ "${1:-}" = "--check" ]]; then
  have="$(installed_version)"
  [[ "$have" = "$PINNED_VERSION" ]] && { log "OK: installed $have == pinned $PINNED_VERSION"; exit 0; }
  die "已装 $have != pinned $PINNED_VERSION（跑本脚本升级）"
fi

# 1) 拉 pin 的版本到临时目录（浅克隆指定 tag）
tmp="$(mktemp -d /tmp/l30d-install.XXXX)"
trap 'rm -rf "$tmp"' EXIT
git clone -q --depth 1 --branch "v$PINNED_VERSION" "$REPO" "$tmp/repo"
[[ -f "$tmp/repo/skills/last30days/SKILL.md" ]] || die "上游 tag v$PINNED_VERSION 缺 skills/last30days"
grep -m1 -E "\"version\"" "$tmp/repo/skills/last30days/SKILL.md" | grep -q "$PINNED_VERSION" \
  || die "tag v$PINNED_VERSION 的 SKILL.md 版本号不符"

# 2) 备份现状（真实内容，-h 解引用软链；0600，不进 git）
mkdir -p "$BACKUP_ROOT"
if [[ -e "$DST" ]]; then
  prev="$(installed_version)"
  tar -czhf "$BACKUP_ROOT/last30days-${prev}-$(date +%Y%m%d).tar.gz" -C "$SKILLS_ROOT/research" last30days
  chmod 600 "$BACKUP_ROOT/last30days-${prev}-$(date +%Y%m%d).tar.gz"
  log "backed up: $prev -> $BACKUP_ROOT (0600)"
  rm -rf "$DST"
fi

# 3) 安装（官方 HERMES_SETUP.md 的手动通道；hub 通道在本机 hermes 版本会触发
#    rich MarkupError——扫描报告文本含方括号被当 markup，见 2026-11-29 记录）
cp -R "$tmp/repo/skills/last30days" "$DST"
chmod +x "$DST/scripts/"*.sh 2>/dev/null || true
log "installed: v$PINNED_VERSION -> $DST ($(find "$DST" -type f | wc -l | tr -d ' ') files)"

# 4) 引擎自检（Python 3.12+ 由 ~/.config/last30days/.env 的 LAST30DAYS_PYTHON 固定）
PY="${LAST30DAYS_PYTHON:-$(grep -m1 '^LAST30DAYS_PYTHON=' "$HOME/.config/last30days/.env" 2>/dev/null | cut -d= -f2)}"
[[ -n "$PY" && -x "$PY" ]] || die "缺 Python 3.12+：在 ~/.config/last30days/.env 设 LAST30DAYS_PYTHON（勿用 hermes venv 的 3.11）"
"$PY" "$DST/scripts/last30days.py" --help >/dev/null 2>&1 || die "引擎 CLI 无法启动（$PY）"
log "engine OK ($PY)"
log "下一步: $PY $DST/scripts/last30days.py doctor   # 11 源健康检查"
