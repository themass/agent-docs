#!/usr/bin/env bash
# 改写产物的验收门（只读）：逐首检查 /tmp/rewrite-out/<bg-id>.txt 能不能落库。
#
# 为什么要它：132 行由并行 agent 改写，agent 的自报计数不可信（本次实测有 agent
# 声称写完 21 行、盘上 0 个文件）。只有落盘核验算数。本脚本按 registry 的期望
# id 清单逐一查：文件在否、非空否、黑话残留、是否比原文长（改写只该更短或等长）。
#
#   ./scripts/review/verify-rewrites.sh [目录]      # 默认 /tmp/rewrite-out
#
# 退出码：0 = 全绿可落库；1 = 有缺口（打印逐条）。落库用 apply-background-bodies.sh
# （它另有防覆盖哈希门禁）。
set -uo pipefail
HERE=$(cd "$(dirname "$0")/../.." && pwd)
OUT=${1:-/tmp/rewrite-out}
REG="$HERE/rewrites/registry.json"
JARGON='闭域|快照|在册|机器断言|断言|V0[0-9]{2}|ws 页|ws页|恰[一二三四五六七八九十]|[0-9]恰|全零|poem 块|迁移|升格|判例|certainty|locator|零铸造|铸造|绑定|三件套|域断言|audit|上限用满|零域|壳|revision|slug'

python3 -I - "$REG" "$OUT" "$JARGON" "$HERE" <<'PY'
import json, pathlib, re, sys
reg_path, out_dir, jargon, here = sys.argv[1], pathlib.Path(sys.argv[2]), re.compile(sys.argv[3]), pathlib.Path(sys.argv[4])
reg = json.loads("".join(l for l in open(reg_path, encoding="utf-8") if not l.startswith("#")))
want = {r["id"]: r for r in reg}
applied = {l.strip() for l in open(here / "rewrites" / "applied.txt", encoding="utf-8")
           if l.strip() and not l.startswith("#")}
for bid in applied:
    want.pop(bid, None)          # 已落库的行不再要求盘上有文件
missing, empty, hits, longer, note = [], [], [], [], []
for bid, e in sorted(want.items()):
    f = out_dir / f"{bid}.txt"
    if not f.exists():
        missing.append(bid); continue
    t = f.read_text(encoding="utf-8").strip()
    if not t:
        empty.append(bid); continue
    if jargon.search(t):
        hits.append((bid, jargon.findall(t)[:6]))
    if len(t) > e["chars"] * 1.10:
        longer.append((bid, len(t), e["chars"]))
    elif len(t) > e["chars"]:
        note.append((bid, len(t), e["chars"]))
by_work = {}
for bid in missing:
    by_work.setdefault(want[bid]["work"], []).append(bid)
print(f"期望 {len(want)} 行（已落库 {len(applied)} 行不计）；盘上 {len(want)-len(missing)} 行")
if missing:
    print(f"\n缺 {len(missing)} 行（按首）：")
    for w in sorted(by_work):
        print(f"  {w}: {' '.join(sorted(by_work[w]))}")
if empty:  print(f"\n空文件：{' '.join(empty)}")
if hits:
    print(f"\n黑话残留 {len(hits)} 行：")
    for b, ws in hits: print(f"  {b}: {','.join(sorted(set(ws)))}")
if longer:
    print(f"\n比原文长 {len(longer)} 行：")
    for b, n, m in longer: print(f"  {b}: {n} > {m}")
ok = not (missing or empty or hits or longer)
print("\n" + ("全绿：可走 apply-background-bodies.sh" if ok else "有缺口：先补齐再落库"))
sys.exit(0 if ok else 1)
PY
