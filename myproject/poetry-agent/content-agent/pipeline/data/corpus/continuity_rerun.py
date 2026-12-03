#!/usr/bin/env python3
"""字节连续性重放：对当位快照重跑 11-24 两条 proof 路的**判定规则本身**，逐行比对已提交账。

为什么需要（2026-12-03）：快照被回收换新后，「已入库的 V018 正文还是不是页面原文」
这个问题不能用近似比对回答——第一版用「DB 行是否子串于页面原文」扫，假阳性成灾：
页面上 `{{另|長征人|征夫尚}}` 这类校勘模板、鄉/鄕 这类登记折叠，都能让逐字子串失败
而判定其实成立。唯一可信的复现是**调用当初生成账的那两个脚本里的函数**
（tang300_ws_poems 的区块抽取+两读法+分段 containment；tang300_verify_wikisource 的
strip_markup/norm_page/锚回找），不重写近似版。

判据：
  路一：committed verdict 非 PAGE_NOT_FETCHED 的行，今天同页重放 verdict 与 page_len 不变；
  路二：committed WS_RAW/WS_FOLD_EXACT 且有锚（=V018 vol 路线）的行，今天仍 EXACT、
        锚不变、FOLD 行折叠字符对不变。
  PAGE_NOT_FETCHED（目录 link 是重定向别名）→ 按规范名文件判：判出 EXACT 是**新覆盖**
  （当年抓不到，现在有了），不是漂移；进候选池前要走与 V018 相同的资格规则。

用法: python3 -I continuity_rerun.py        # 对 /tmp/src-dl 当位快照跑，打印逐路比对
2026-12-03 快照结果（见 docs/corpus-drift-2026-12-03.md 补记）：路二 38/38 全同；
路一两行 page_len 变（將進酒 (李白) 154→150、靜夜思 60→20）但 verdict 不变，
且两行本就不是入库行（WP_VARIANT / WP_CIRCULAR）——V018 依赖面零漂移。
"""
import json
import pathlib
import re
import sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tang300_dual_proof import fold, strip_punct                    # noqa: E402
from tang300_ws_poems import PAGES, SEL_PATH, poem_regions, page_body, compare, provenance  # noqa: E402
from tang300_verify_wikisource import strip_markup, norm_page, anchor_before                # noqa: E402

SNAP_QTS = pathlib.Path('/tmp/src-dl/quantangshi')
ALIASES = json.loads((HERE / 'tang300-ws-aliases-2026-12-03.json').read_text(encoding='utf-8'))
name = lambda t: re.sub(r'[^0-9A-Za-z一-鿿]', '_', t) + '.txt'


def page_file(title):
    """字面名文件不在→按 alias 账的规范名找（名实分离，非缺内容）。"""
    f = PAGES / name(title)
    if f.exists():
        return f
    canon = ALIASES.get(title)
    return PAGES / name(canon) if canon else None


def paras_of(sel, seq):
    return [strip_punct(x) for x in (sel[seq - 1].get('paragraphs') or []) if strip_punct(x)]


def replay_ws(text, paras):
    """复刻 tang300_ws_poems.main 单首路径（含两读法择优与底本定档）。"""
    best = None
    for tag in ('甲', '乙'):
        body = page_body(text, tag)
        v, d = compare(paras, body, fold(body))
        score = {'EXACT': 0, 'FOLD': 1, 'VARIANT': 2, 'MISS': 3}[v]
        cand = (score, v, d, len(body))
        if best is None or cand[0] < best[0]:
            best = cand
        if score == 0:
            break
    _, v, d, page_len = best
    prov, _why = provenance(text)
    if v in ('EXACT', 'FOLD'):
        same = v == 'EXACT'
        tier = ('WP_CIRCULAR' if prov == 'T300' else
                ('WP_RAW_EXACT' if same else 'WP_FOLD_EXACT') if prov == 'QTS' else
                ('WP_XBOOK_RAW_EXACT' if same else 'WP_XBOOK_FOLD_EXACT') if prov == 'OTHER' else
                'WP_UNSOURCED_EXACT')
    else:
        tier = 'WP_VARIANT' if v == 'VARIANT' else 'WP_MISS'
    return tier, page_len, d


def main():
    sel = json.loads(SEL_PATH.read_text(encoding='utf-8'))
    com_ws = json.loads((HERE / 'tang300-ws-poems-proof.json').read_text(encoding='utf-8'))
    com_vol = json.loads((HERE / 'tang300-wikisource-proof.json').read_text(encoding='utf-8'))

    print('=== 路一：ws 诗页 ===')
    mat = Counter()
    drift = []
    for rec in com_ws:
        if 'ws_page' not in rec:
            continue
        f = page_file(rec['ws_page'])
        if not f:
            mat['缺文件(别名账外)'] += 1
            continue
        tier, page_len, d = replay_ws(f.read_text(encoding='utf-8'), paras_of(sel, rec['seq']))
        gained = rec['verdict'] == 'PAGE_NOT_FETCHED'
        mat[f'{rec["verdict"]}->{"新覆盖:" if gained else ""}{tier}'] += 1
        if gained:
            continue
        # 分级：verdict 变=硬漂移（判定结果不再成立，入库依据动摇）；
        # verdict 不变但 page_len 变=页面被动过（有修订），判定未受影响——如实记，不算断链。
        if tier != rec['verdict']:
            drift.append(('HARD', rec['seq'], rec['title'], rec['ws_page'], rec['verdict'],
                          rec.get('page_len'), tier, page_len, (d or '')[:120]))
        elif page_len != rec.get('page_len'):
            drift.append(('TOUCHED', rec['seq'], rec['title'], rec['ws_page'], rec['verdict'],
                          rec.get('page_len'), tier, page_len, ''))
    for k, c in sorted(mat.items()):
        print(f'  {k}: {c}')
    hard = [x for x in drift if x[0] == 'HARD']
    touched = [x for x in drift if x[0] == 'TOUCHED']
    print(f'路一硬漂移 {len(hard)} 行，页面有修订但判定不变 {len(touched)} 行')
    for x in drift:
        print(' ', x)

    print('=== 路二：全唐詩卷页（V018 vol 路线，仅已映射卷号，不联网）===')
    mat2 = Counter()
    drift2 = []
    rows = [r for r in com_vol
            if r.get('ws') in ('WS_RAW_EXACT', 'WS_FOLD_EXACT') and r.get('ws_anchor')]
    for rec in rows:
        vol_no = int(re.search(r'卷(\d+)', rec['ws_page']).group(1))
        snap = SNAP_QTS / f'vol{vol_no:03d}.txt'
        if not snap.exists():
            mat2['卷页缺'] += 1
            drift2.append((rec['seq'], rec['title'], rec['ws_page'], '卷页不在快照'))
            continue
        raw = snap.read_text(encoding='utf-8')
        page = norm_page(raw)
        body = fold(strip_punct(''.join(sel[rec['seq'] - 1]['paragraphs'])))
        pos = page.find(body)
        if pos < 0:
            mat2['今天找不到'] += 1
            drift2.append((rec['seq'], rec['title'], rec['ws_page'], '正文未命中'))
            continue
        a = anchor_before(page, pos)
        unp = strip_punct(strip_markup(raw))
        raw_body = strip_punct(''.join(sel[rec['seq'] - 1]['paragraphs']))
        if raw_body in unp:
            ws, pairs = 'WS_RAW_EXACT', ''
        else:
            ws = 'WS_FOLD_EXACT'
            pairs = '、'.join(sorted({f'{x}/{y}' for x, y in
                                     zip(raw_body, unp[pos:pos + len(raw_body)]) if x != y}))
        same = (ws == rec['ws'] and a == rec['ws_anchor']
                and (ws == 'WS_RAW_EXACT' or pairs == rec.get('ws_fold_chars')))
        mat2['同' if same else '变'] += 1
        if not same:
            drift2.append((rec['seq'], rec['title'], rec['ws_page'],
                           f'{rec["ws"]}/{rec.get("ws_anchor")}/{rec.get("ws_fold_chars")} -> '
                           f'{ws}/{a}/{pairs}'))
    for k, c in sorted(mat2.items()):
        print(f'  {k}: {c}')
    print(f'路二（{len(rows)} 行）漂移 {len(drift2)} 行'); [print(' ', x) for x in drift2]
    ok = not hard and not drift2
    print('结论:', ('V018 依赖面字节连续（2 页有修订但判定不变，见 TOUCHED），快照可作后续生成的地基'
                    if ok else '存在硬漂移，先逐行核再开工'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
