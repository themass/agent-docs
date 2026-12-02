#!/usr/bin/env bash
# 构建学生端（诗词时空 /app/）并把产物发布到应用机的静态目录。
#
#   ./scripts/deploy/publish-student-app.sh                # 构建 + 发布（默认 ssh 主机别名 104）
#   ./scripts/deploy/publish-student-app.sh --dry-run      # 只看会放什么进去，不动线上
#   PAP_SSH_HOST=xxx PAP_TARGET=/path ./scripts/deploy/publish-student-app.sh
#
# 为什么单独一个脚本：student-app 的 dist 是 .gitignore 的构建产物，publish.sh（git 跟踪文件
# 通道）永远带不上它；publish-studio.sh 发的是老师端（poetry-studio）。学生端此前只能手工
# scp——2026-11-30 与 12-01 各断过一次，断因都是**忘了 --base /app**：dist/web 默认按站点根
# 生成引用，挂到 /app/ 下 sw.js 注册与 manifest 全部指错。本脚本把 --base /app 写死在流程里，
# 并校验产物里确实带上了前缀，才允许上线。
#
# 在开发机（有 node 的机器）跑，不依赖服务器 node：应用机上没有 node。
# 静态目录 = 服务器上 bootstrap-prod.yml 的 student.app.root（现值
# /home/web/webroot/poetry-student-app，2026-12-02 实测）。SEO 落地页（seo/dist/poems）与
# robots/sitemap 一并同步——线上 /app/poems/ 与 /app/robots.txt 就在吃这个目录。
#
# Java 侧（StudentStaticResources）直接服务该目录，nginx 不缓存 index.html（no-cache），
# 换内容不需要 reload。
set -euo pipefail

log() { printf '[student-app] %s\n' "$*"; }
die() { printf '[student-app] ERROR: %s\n' "$*" >&2; exit 1; }

FRONTEND="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../student-app/frontend" && pwd -P)"
SEO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../student-app/seo" && pwd -P)"
SSH_HOST="${PAP_SSH_HOST:-104}"
TARGET="${PAP_TARGET:-/home/web/webroot/poetry-student-app}"
STUDIO_TARGET="${PAP_STUDIO_DIR:-/home/web/webroot/poetry-studio}"   # 站点根 robots/sitemap 的家
BASE="/app"

DRY_RUN=false
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=true ;;
    -h | --help) sed -n '2,22p' "$0"; exit 0 ;;
    *) die "unknown argument: $1" ;;
  esac
  shift
done

command -v node >/dev/null 2>&1 || die "本机需要 node（应用机上没有 node，构建只能在开发机做）"
command -v ssh  >/dev/null 2>&1 || die "本机需要 ssh（目标主机：$SSH_HOST）"

# 1) 构建：--base 写死，杜绝「忘了改写」这一类断站
log "node build.mjs --web --base $BASE（$FRONTEND）"
( cd "$FRONTEND" && node build.mjs --web --base "$BASE" )
[[ -f "$FRONTEND/dist/web/index.html" ]] || die "构建完没有 dist/web/index.html"

# 2) 闸门：产物必须带 /app 前缀（断站根因的机器化检查）
grep -q "register('/app/sw.js')" "$FRONTEND/dist/web/src/main.js" \
  || die "main.js 里没有 /app/sw.js —— --base 改写没生效，禁止发布"
grep -q "'/app/" "$FRONTEND/dist/web/sw.js" \
  || die "sw.js 的 SHELL 没有 /app 前缀 —— 禁止发布"

# 3) SEO 落地页
log "node gen.mjs（$SEO）"
( cd "$SEO" && node gen.mjs )
[[ -f "$SEO/dist/poems/index.html" ]] || die "seo/dist/poems/index.html 不存在"

if [[ "$DRY_RUN" == true ]]; then
  log "将发布的内容（--dry-run，没动 ${SSH_HOST}:${TARGET}）："
  ( cd "$FRONTEND/dist/web" && find . -type f | sed 's/^/  web  /' | sort )
  ( cd "$SEO/dist" && find . -type f | sed 's/^/  seo  /' | sort )
  exit 0
fi

# 4) 打包上传：COPYFILE_DISABLE=1 + --no-mac-metadata 防 macOS AppleDouble 与 xattr 噪音
#    （线上目录里的 ._ 垃圾就是历史手工 scp 留下的）
STAGE_LOCAL="$(mktemp -d)"; trap 'rm -rf "$STAGE_LOCAL"' EXIT
COPYFILE_DISABLE=1 tar --no-mac-metadata --exclude='._*' --exclude='.DS_Store' -czf "$STAGE_LOCAL/app.tgz" -C "$FRONTEND/dist/web" .
COPYFILE_DISABLE=1 tar --no-mac-metadata --exclude='._*' --exclude='.DS_Store' -czf "$STAGE_LOCAL/seo.tgz" -C "$SEO/dist" .

# 5) 服务器侧：先解到 staging，校验后换名；失败还原，绝不把一个在服务的站点清空
#    落位按线上 nginx 真实路由（studio-site-https.conf，2026-12-02 实测）：
#      /app/poems/**  → location ^~ /app/poems/ → Java 读 student.app.root/poems/
#      /robots.txt、/sitemap.xml（**站点根**，不是 /app/ 下）→ nginx 直接吃
#        poetry-studio 那个 webroot；/app/robots.txt 与 /app/sitemap.xml 无 location，
#        落到 location /app/ → Java → errno 10000。所以 robots/sitemap 只进 studio webroot。
scp -q "$STAGE_LOCAL/app.tgz" "$STAGE_LOCAL/seo.tgz" "$SSH_HOST:/tmp/"
ssh "$SSH_HOST" bash -s -- "$TARGET" "$STUDIO_TARGET" <<'REMOTE'
set -euo pipefail
TARGET="$1"; STUDIO="$2"
STAGE="$(mktemp -d "${TARGET}.staging.XXXXXX")"
trap 'rm -rf "$STAGE"; rm -f /tmp/app.tgz /tmp/seo.tgz' EXIT
tar xzf /tmp/app.tgz -C "$STAGE"
rm -rf /tmp/seo-extract; mkdir -p /tmp/seo-extract
tar xzf /tmp/seo.tgz -C /tmp/seo-extract
# poems/ 进学生端 webroot（location ^~ /app/poems/ 吃它）；robots/sitemap 不进（那里没有
# location 能吃 /app/robots.txt，它们只属于站点根的 studio webroot）
mkdir -p "$STAGE/poems"
cp -r /tmp/seo-extract/poems/. "$STAGE/poems/"
[[ -f "$STAGE/index.html" ]] || { echo "staging 里没有 index.html，放弃" >&2; exit 1; }
grep -q '/app/' "$STAGE/src/main.js" || { echo "staging 的 main.js 不带 /app 前缀，放弃" >&2; exit 1; }
[[ -f "$STAGE/poems/index.html" ]] || { echo "staging 里没有 poems/index.html，放弃" >&2; exit 1; }
# 清掉历史手工发布留下的 AppleDouble 垃圾
find "$STAGE" -name '._*' -delete
find "$STAGE" -type d -exec chmod 755 {} +
find "$STAGE" -type f -exec chmod 644 {} +
chown -R web:web "$STAGE"
OLD="${TARGET}.old.$$"
mv "$TARGET" "$OLD"
if mv "$STAGE" "$TARGET"; then
  trap - EXIT
  rm -rf "$OLD"
else
  mv "$OLD" "$TARGET" 2>/dev/null || true
  echo "换名失败，已还原 $TARGET" >&2
  exit 1
fi
# 站点根的 robots/sitemap：先备份再换（它们不在本目录，nginx 从 studio webroot 直接吃）
if [[ -d "$STUDIO" && -w "$STUDIO" ]]; then
  for f in robots.txt sitemap.xml; do
    [[ -f "$STUDIO/$f" ]] && cp -p "$STUDIO/$f" "$STUDIO/$f.bak-$(date +%Y%m%d-%H%M%S)"
    cp "/tmp/seo-extract/$f" "$STUDIO/$f" && chown web:web "$STUDIO/$f" && chmod 644 "$STUDIO/$f"
  done
  echo "根 robots/sitemap 已更新（备份留在 $STUDIO）"
else
  echo "⚠ $STUDIO 不可写，根 robots/sitemap 未更新（poems 已发布）" >&2
fi
rm -rf /tmp/app.tgz /tmp/seo.tgz /tmp/seo-extract
# 起来后自检（Java 直接服务该目录，无需 reload；根 robots/sitemap 归 nginx，走公网域名验）
code=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8888/app/index.html)
poems=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8888/app/poems/)
rootsm=$(curl -s -o /dev/null -w '%{http_code}' https://studio.sspacee.com/sitemap.xml)
echo "published: index=$code poems=$poems sitemap(公网)=$rootsm -> $TARGET"
[[ "$code" == "200" && "$poems" == "200" ]] || { echo "自检不是 200，检查 student.app.root 与 jar" >&2; exit 1; }
REMOTE
log "完成。nginx 不用 reload：静态目录换名，Java 侧 StudentStaticResources 每次现读。"
