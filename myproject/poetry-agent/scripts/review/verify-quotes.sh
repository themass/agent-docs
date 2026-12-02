#!/usr/bin/env bash
# 改写产物的引文溯源门（只读）：改写里每个「」必须能逐字溯源，
# 来源限于两处——该行背景原文，或这首诗已录入的诗行。
#
# 为什么要它：并行 agent 改写 132 行时实测出三类毛病：
#  (1) 把自己造的解说词包进「」（「另有写法」「没有名字」「转见《风雨》专页」）——
#      引号本身在撒谎，比黑话更糟；
#  (2) 引诗时用简体（原文录入是繁体「休問梁園舊賓客」写成「休问梁园旧宾客」）——
#      违反「引文一字不改、繁简照登」；
#  (3) 把范例诗（《錦瑟》）的事实串进别的诗。
# 溯源按字比对（只剥标点/空白/加粗），繁体简体不互认——(2) 就是要它失败。
# SCENE 层引诗是正当的，所以诗行（poetry_text_line, version_code=ws-raw）也是合法来源。
#
#   ./scripts/review/verify-quotes.sh [改写目录]
# 需要两份只读导出：/tmp/bg-jargon.json（背景原文）与 /tmp/poem-lines-all.tsv
# （work_id \t line_seq \t content，由 scripts/review 记录的查询在服务器侧导出）。
# 退出码 0=全部可溯；1=有不可溯引号（逐条打印）。
set -uo pipefail
OUT=${1:-/tmp/rewrite-out}
SRC=${2:-/tmp/bg-jargon.json}
POEMS=${3:-/tmp/poem-lines-all.tsv}
[[ -f "$SRC" ]] || { echo "缺导出 $SRC（background-jargon.sh 同口径的 JSON 版）" >&2; exit 2; }
[[ -f "$POEMS" ]] || { echo "缺导出 $POEMS（诗行：work_id, line_seq, content）" >&2; exit 2; }

python3 -I - "$SRC" "$POEMS" "$OUT" <<'PY'
import json, pathlib, re, sys
bg_path, poems_path, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
bodies = {}
for l in open(bg_path, encoding="utf-8"):
    r = json.loads(l); bodies[r["id"]] = r["body"]
# work id 从 bg id 推（bg-064-* → work-t300-064；bg-xy-* 等别名靠导出里的 work 字段）
work_of = {r["id"]: r["work"] for r in
           (json.loads(l) for l in open(bg_path, encoding="utf-8"))}
poem_lines = {}
for l in open(poems_path, encoding="utf-8"):
    p = l.rstrip("\n").split("\t")
    if len(p) >= 3:
        poem_lines.setdefault(p[0], []).append(p[2])

PUNCT = r"[，。、；：！？\s「」『』（）()·—…\-*]"
def norm(s):
    # 原文里引文常被 wiki 标记拦腰截断（↑ [[全唐詩/卷183#聽蜀僧濬彈琴|全唐詩·卷183]]），
    # 所以先把 [[a|b]] 折成 b、剥 {{…}} 与 <…>，再剥标点——否则真引文判失败。
    s = re.sub(r"\[\[[^\]|]*\|([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"[\[\]{}<>|]", "", s)
    return re.sub(PUNCT, "", s)

def traceable(frag, srcs):
    """整段命中，或（被原文加粗/省略打断的长段）6 字滑窗全部命中。"""
    for s in srcs:
        if frag in s:
            return True
    if len(frag) >= 6:
        for s in srcs:
            if all(frag[i:i+6] in s for i in range(len(frag) - 5)):
                return True
    return False

bad = 0
for f in sorted(out.glob("bg-*.txt")):
    bid = f.stem
    if bid not in bodies:
        print(f"?? {bid} 不在导出里（id 或导出问题）"); bad += 1; continue
    srcs = [norm(bodies[bid])]
    w = work_of.get(bid)
    if w:
        srcs.append(norm("".join(poem_lines.get(w, []))))
    for raw in re.findall(r"「([^」]{4,})」", f.read_text(encoding="utf-8")):
        for piece in [p for p in re.split(r"…+|……", raw) if len(norm(p)) >= 4]:
            if not traceable(norm(piece), srcs):
                print(f"UNSOURCED {bid}: 「{piece[:48]}」")
                bad += 1
print(f"\n{'全部引文可溯（含引诗对照录入行）' if bad == 0 else str(bad) + ' 段不可溯——逐条判：自造话（去引号）/繁简走样（照登原文）/串诗（删）'}")
sys.exit(0 if bad == 0 else 1)
PY
