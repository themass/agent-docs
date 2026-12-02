#!/usr/bin/env bash
# 把改写后的背景正文经草稿通道写回库（只改 body_text）。
#
#   DRY=1 ./scripts/review/apply-background-bodies.sh rewrites/bg-010-*   # 先看
#   ./scripts/review/apply-background-bodies.sh rewrites/bg-010-*         # 落库
#
# 通道：PUT /api/poetry/v1/draft/background/{id}（X-Poetry-Draft-Token，
# 取 poetry.authorToken，缺省回落 reviewToken）。代码事实（PoetryTextService
# .updateBackground）：只写 body_text，layer/audience 缺省即留原值，
# **claim/claimId/citation 一概不碰**——改写正文不动史实与出处。
# PUBLISHED 行的 body 改完立刻进 student pack，无需重新发布
# （2026-12-02 春晓四条就是这么改的）。
#
# 防覆盖门禁（不是装饰）：rewrites/registry.json 记着每行 2026-12-02 导出时的
# 正文哈希。落库前 GET /draft/backgrounds?work=… 读库里当前正文，哈希对上才写；
# 对不上说明别人改过，该行拒写（--force 才越过）。136 行分批改，没有这道门
# 就会盲覆盖。
#
# 文件名即背景 id：<id>.txt。token 只在服务器侧从 config 读进变量，绝不打印。
set -euo pipefail

SSH_HOST="${PAP_SSH_HOST:-104}"
DRY="${DRY:-0}"
FORCE=0
FILES=()
HERE=$(cd "$(dirname "$0")/../.." && pwd)   # poetry-agent 根
REG="$HERE/rewrites/registry.json"
for a in "$@"; do
  case "$a" in
    --force) FORCE=1 ;;
    -h|--help) sed -n '2,20p' "$0"; exit 0 ;;
    *) FILES+=("$a") ;;
  esac
done
[[ ${#FILES[@]} -gt 0 ]] || { echo "用法: $0 rewrites/bg-*.txt" >&2; exit 1; }
[[ -f "$REG" ]] || { echo "缺 $REG（基线哈希登记，防覆盖门禁的数据源）" >&2; exit 1; }

STAGE=$(mktemp -d); trap 'rm -rf "$STAGE"' EXIT
cp "$REG" "$STAGE/registry.json"
for f in "${FILES[@]}"; do
  base=$(basename "$f" .txt)
  [[ "$base" =~ ^bg-[A-Za-z0-9-]+$ ]] || { echo "文件名应是 <background id>.txt：$f" >&2; exit 1; }
  [[ -s "$f" ]] || { echo "空文件：$f" >&2; exit 1; }
  cp "$f" "$STAGE/$base.txt"
done
n=$(ls "$STAGE" | grep -c '\.txt$')
echo "[bg-rewrite] $n 行待发（dry-run=$DRY force=$FORCE）"

tar czf /tmp/bg-payload.tgz -C "$STAGE" .
scp -q /tmp/bg-payload.tgz "$SSH_HOST:/tmp/bg-payload.tgz"
rm -f /tmp/bg-payload.tgz

ssh "$SSH_HOST" bash -s -- "$DRY" "$FORCE" <<'REMOTE'
set -euo pipefail
DRY="$1"; FORCE="$2"
A=/home/web/webroot/testserverV/config/application-prod.yml
TOK=$(awk '/^poetry:/{f=1;next} /^[a-z]/{f=0} f && /^  authorToken:/{print $2}' "$A" | tr -d '"')
[[ -n "$TOK" ]] || TOK=$(awk '/^poetry:/{f=1;next} /^[a-z]/{f=0} f && /^  reviewToken:/{print $2}' "$A" | tr -d '"')
[[ -n "$TOK" ]] || { echo "没取到 draft token（poetry.authorToken/reviewToken）" >&2; exit 1; }
D=/tmp/bg-apply; rm -rf "$D"; mkdir -p "$D"
trap 'rm -rf "$D"' EXIT
tar xzf /tmp/bg-payload.tgz -C "$D"; rm -f /tmp/bg-payload.tgz

python3 - "$D" "$TOK" "$DRY" "$FORCE" <<'PY'
import hashlib, json, pathlib, subprocess, sys, collections
D, tok = pathlib.Path(sys.argv[1]), sys.argv[2]
dry, force = sys.argv[3] == "1", sys.argv[4] == "1"
reg_text = (D / "registry.json").read_text(encoding="utf-8")
reg = {r["id"]: r for r in json.loads("\n".join(
    l for l in reg_text.splitlines() if not l.startswith("#")))}
files = sorted(D.glob("bg-*.txt"))
works = sorted({reg[f.stem]["work"] for f in files if f.stem in reg})
# 按 work 各读一次当前正文（GET /draft/backgrounds?work=）
cur = {}
for w in works:
    r = subprocess.run(["curl", "-s", "-H", f"X-Poetry-Draft-Token: {tok}",
                        f"http://127.0.0.1:8888/api/poetry/v1/draft/backgrounds?work={w}"],
                       capture_output=True, text=True)
    try:
        data = json.loads(r.stdout).get("data") or []
    except Exception:
        sys.exit(f"读 {w} 的当前正文失败：{r.stdout[:150]}")
    for b in data:
        cur[b["id"]] = b.get("bodyText") or ""
fails = 0
for f in files:
    bid = f.stem
    body = f.read_text(encoding="utf-8").strip()
    e = reg.get(bid)
    if not e:
        print(f"  FAIL {bid}: 不在 registry（导出口径外，先补导出）"); fails += 1; continue
    want = e["sha256"]
    db = cur.get(bid)
    if db is None:
        print(f"  FAIL {bid}: 草稿通道读不到该行（id 错或 work 不匹配）"); fails += 1; continue
    got = hashlib.sha256(db.encode("utf-8")).hexdigest()[:16]
    if got != want and not force:
        print(f"  HOLD {bid}: 库里正文已变（导出后别人改过？）local-baseline={want} db={got}；"
              f"核对后 --force 或重导 registry"); fails += 1; continue
    if dry:
        print(f"  [dry] {bid}  {len(body)} 字  {body[:40]}…"); continue
    payload = json.dumps({"bodyText": body}, ensure_ascii=False)
    r = subprocess.run(
        ["curl", "-s", "-X", "PUT", "-H", f"X-Poetry-Draft-Token: {tok}",
         "-H", "Content-Type: application/json; charset=utf-8", "--data-binary", "@-",
         f"http://127.0.0.1:8888/api/poetry/v1/draft/background/{bid}"],
        input=payload, capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
    except Exception:
        print(f"  FAIL {bid}: 非 JSON 响应 {r.stdout[:120]}"); fails += 1; continue
    if d.get("errno") == 0:
        print(f"  ok   {bid}  ({len(body)} 字)")
    else:
        print(f"  FAIL {bid}: errno={d.get('errno')} {d.get('error')}"); fails += 1
sys.exit(1 if fails else 0)
PY
rc=$?
rm -rf "$D"
exit $rc
REMOTE

echo "[bg-rewrite] 完成。复跑 scripts/review/background-jargon.sh 看命中是否下降。"
