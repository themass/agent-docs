#!/usr/bin/env bash
# sync.sh — Hermes profiles 的「源 ⇄ 运行时」同步器。
# 换机器三步走：git clone 本仓库 → sync.sh backup 包拷过来 restore-secrets → install-all。
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROFILES_HOME="${HERMES_PROFILES_HOME:-$HOME/.hermes/profiles}"
SECRETS_DIR="${HERMES_SECRETS_DIR:-$HOME/.hermes/secrets-backup}"
# 有独立 install.sh 的角色用自己的（更细的合并策略）；其余走本脚本的通用拷贝。
HAS_OWN_INSTALLER=(github content-studio her-production)
PLAIN=(coder stocks)

log() { printf '\033[1;36m[profiles]\033[0m %s\n' "$*"; }
die() { printf '\033[1;31m[profiles] ERROR:\033[0m %s\n' "$*" >&2; exit 1; }

install_plain() {  # coder/stocks：SOUL+profile.yaml+config 覆盖式；.env 只补不覆盖；skills 不动（内置）
  local name="$1" src="$HERE/$name" dst="$PROFILES_HOME/$name"
  [[ -f "$src/SOUL.md" ]] || die "缺 $src/SOUL.md"
  mkdir -p "$dst"
  cp "$src/SOUL.md" "$dst/SOUL.md"
  [[ -f "$src/profile.yaml" ]] && cp "$src/profile.yaml" "$dst/profile.yaml"
  if [[ ! -f "$dst/.env" && -f "$src/.env.example" ]]; then
    cp "$src/.env.example" "$dst/.env"
    log "⚠️  $dst/.env 由 example 生成 —— 填密钥后再用。"
  fi
  log "installed: $name -> $dst"
}

cmd_install_all() {
  for n in "${HAS_OWN_INSTALLER[@]}"; do
    local sh="$HERE/$n/install.sh"
    # content-studio 的入口在 bundle/ 下（profile+ops+stack 整套）
    [[ -x "$sh" ]] || sh="$HERE/$n/bundle/install.sh"
    [[ -x "$sh" ]] || die "$n 缺 install.sh"
    log "install.sh: $n ($sh)"
    "$sh"
  done
  for n in "${PLAIN[@]}"; do install_plain "$n"; done
  # host 级第三方技能（上游开源项目，pin 版本重装，不进 git）
  if [[ -d "$HERE/host-skills" ]]; then
    for sh in "$HERE"/host-skills/install-*.sh; do
      [[ -x "$sh" ]] || continue
      log "host-skill: $(basename "$sh")"
      "$sh"
    done
  fi
  log "全部装好：$(ls "$PROFILES_HOME")"
  log "验证: hermes gateway list"
}

cmd_pull() {  # 把运行态里「源级」文件回收到本目录（SOUL/profile.yaml/scripts；不拉密钥与状态）
  local names=("$@"); [[ ${#names[@]} -gt 0 ]] || names=("${PLAIN[@]}")
  for n in "${names[@]}"; do
    local src="$PROFILES_HOME/$n" dst="$HERE/$n"
    [[ -d "$src" ]] || { log "跳过 $n（运行时不存在）"; continue; }
    mkdir -p "$dst"
    [[ -f "$src/SOUL.md" ]] && cp "$src/SOUL.md" "$dst/SOUL.md" && log "pulled: $n/SOUL.md"
    [[ -f "$src/profile.yaml" ]] && cp "$src/profile.yaml" "$dst/profile.yaml" && log "pulled: $n/profile.yaml"
    [[ -d "$src/scripts" ]] && rsync -a --delete "$src/scripts/" "$dst/scripts/" && log "pulled: $n/scripts/"
  done
  log "记得 git diff + commit"
}

cmd_backup_secrets() {
  mkdir -p "$SECRETS_DIR"
  local stamp; stamp="$(date +%Y%m%d)"
  local hit=0
  for d in "$PROFILES_HOME"/*/; do
    local n; n="$(basename "$d")"
    [[ -f "$d/.env" ]] || continue
    tar -C "$d" -czf "$SECRETS_DIR/$n-$stamp.tar.gz" --exclude='.env.bak*' .env
    chmod 600 "$SECRETS_DIR/$n-$stamp.tar.gz"
    log "backed up: $n -> $SECRETS_DIR/$n-$stamp.tar.gz (0600)"
    hit=1
  done
  # 宿主网关的 key 也备一份（多路复用鉴权在 root .env）
  [[ -f "$HOME/.hermes/.env" ]] && tar -C "$HOME/.hermes" -czf "$SECRETS_DIR/host-$stamp.tar.gz" --exclude='.env.bak*' .env \
    && chmod 600 "$SECRETS_DIR/host-$stamp.tar.gz" \
    && log "backed up: host -> $SECRETS_DIR/host-$stamp.tar.gz (0600)"
  [[ $hit = 1 ]] || die "没找到任何 .env"
  log "把这个目录拷去新机：$SECRETS_DIR"
}

cmd_restore_secrets() {  # sync.sh restore-secrets <备份目录>
  local from="${1:-$SECRETS_DIR}"
  [[ -d "$from" ]] || die "没有 $from"
  for t in "$from"/*.tar.gz; do
    local base; base="$(basename "$t")"; local n="${base%%-[0-9]*}"
    if [[ "$n" = host ]]; then
      tar -C "$HOME/.hermes" -xzf "$t" && log "restored: host .env"
    else
      mkdir -p "$PROFILES_HOME/$n"
      tar -C "$PROFILES_HOME/$n" -xzf "$t" && log "restored: $n/.env"
    fi
  done
}

case "${1:-help}" in
  install-all)    cmd_install_all;;
  pull)           shift; cmd_pull "$@";;
  backup-secrets) cmd_backup_secrets;;
  restore-secrets) shift; cmd_restore_secrets "$@";;
  *) cat <<EOF
用法: sync.sh {install-all|pull [names...]|backup-secrets|restore-secrets <dir>}
  install-all      把本目录全部 profile 装进 $PROFILES_HOME（幂等，不动 .env/state）
  pull             把运行态的 SOUL/scripts 回收到本目录（默认 coder stocks）
  backup-secrets   各 profile 的 .env 打包到 $SECRETS_DIR（0600；换机器必跑）
  restore-secrets  从备份目录解回 .env
EOF
     exit 2;;
esac
