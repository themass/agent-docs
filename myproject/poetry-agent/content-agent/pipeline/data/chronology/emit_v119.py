#!/usr/bin/env python3
"""阶段 D 第 100 首：生成 V119——《初發揚子寄元大校書》(work-t300-334, 韋應物·V018 已立·页面路) 四层背景。

**底本断链判例（链在·卷缺·凭证缺）**：页注自书 ↑[[全唐詩/卷187#…|全唐詩·卷187]] 恰一入引
断言（链还在页上），但 **卷187 不在快照**：qts 118 卷无 vol187（snap 键缺断言）+fetch.log 全 167 行
**连一行卷187都没有**（既无成功行也无 FAILED 行——16 行 FAILED 里无 187，逐行断言）——链指着一张
快照里不存在的纸。回环谱系九例皆「链在且卷在」（骨架页），此为**断链第一例**：不新建源（无物可立、
无凭可立）、不补采（快照即基线）、只把「链在/卷缺/凭证缺」三层如实登账。

**零校记框页断言（续枚）**：本页 <poem> 零框零一作注（拆行==存储八行逐字全同——V105/V118 先例续）。

**校書郎官阶坐标判例**：寄「元大校書」——通鑑長壽元年「太后引見存撫使所舉人，無問賢愚，悉加擢用，
高者試鳳閣舍人、給事中，次試員外郎、侍御史、補闕、拾遺、校書郎。試官自此始。」入引断言（window
長壽·切片止于「試官自此始。」——讥语「碗脫校書郎」V090 已引域[V090]零重开——切片即止语断言）；
校書在史书里是**试官序列的末阶**，与诗的称呼坐标对照不坐实；**元大校書名面全库唯一**（ws 2/qts 0/
tj 0/hist 0——tj「元大」7 见逐面皆他词（改元大足/開元大衍历…）断言——与 V114 馮著四卷/V116 李儋
三卷名面网络成反面：**无处可查的一个人**）。

KNOWN 零如实记录第七十五例。零枚新建源第十五例（V106=9/V107=10/V108=11/V110=12/V116=13/V117 有立
→V118 有立——零枚谱系续枚；回滚零 source DELETE 断言）。

用法: python3 -I emit_v119.py --out-sql <path> --out-rollback <path> [--dry-run]
"""
import argparse
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from emit_common import (  # noqa: E402
    POETRY_SQL_DIR, Premises, Snap, background_rows, bgline_union, cited_blob,
    citation_union, claim_rows, claim_selection_rows, check_bgline_count,
    check_id_unique, check_idempotent, check_no_cast, check_no_textline_touch,
    check_not_reopen, check_pairs, check_phrases, check_shape, check_slices,
    check_sources, check_zero_known, check_widths, content_rows, guard, join,
    need, rollback_sql, slice_between, sql_s, version_row, window)

LEDGER = pathlib.Path(HERE.parent / 'corpus' / 'snapshot-ledger-2026-12-03.json')
_e = json.loads(LEDGER.read_text(encoding='utf-8'))['expect']
SNAP = Snap(expect_ws=_e['ws'], expect_qts=_e['qts'], expect_tj=_e['tj'])   # 320/118/75——12-03 新账
PAGE = '初發揚子寄元大校書.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
TJ205 = SNAP.tj['tj-205.txt']
FETCH = pathlib.Path('/tmp/src-dl/quantangshi/fetch.log').read_text(encoding='utf-8')

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>\n悽悽去親愛', '沿洄安得住。',
                        'ws 选本页 <poem> 八行零框面（锚各恰一）')
WS_UP = slice_between(WS, '↑ [[全唐詩/卷187', '全唐詩·卷187]]',
                      'ws 页注 ↑底本锚面（链在页上——卷缺凭证缺在生成段断言）')
TJ_SHIGUAN = slice_between(TJ205, '太后引見存撫使所舉人', '試官自此始。',
                           '通鑑長壽元年 试官序列面（切片止于試官自此始——讥语不入切片）')

# ---------- V018 存储面重建（五律八行：零框断言） ----------
def _stored(work):
    rows = re.findall(rf"SELECT 'text-work-{work}-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
    if len(rows) != 8:
        raise SystemExit(f'V018 {work} 存储面不是八行——存储面账须重估')
    return [c for _, c in sorted(rows, key=lambda x: int(x[0]))]
_st = _stored('t300-334')
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))
if _sel[333]['title'] != '初發揚子寄元大校書' or _sel[333]['author'] != '韋應物':
    raise SystemExit('选本 334 题面/作者面变了——本迁移地基须重估')
if [''.join(_st[i:i + 2]) for i in range(0, 8, 2)] != _sel[333]['paragraphs']:
    raise SystemExit('存储两两相连 != 选本 json[333] 四段——存储即选本断言失效')
_wface = re.search(r'<poem>\n(.*?)\n</poem>', WS, re.S).group(1)
if WS.count('{{另|') != 0 or WS.count('{{*|') != 0:
    raise SystemExit('本页零框零一作注账变了——零框页地基须重估')
_half = [p.strip() for ln in _wface.splitlines() for p in re.split(r'(?<=，)|(?<=。)', ln) if p.strip()]
if _half != _st:
    raise SystemExit('拆行不再与存储八行逐字全同——零框直取断言失效')

# ---------- 断链机器断言（链在·卷缺·凭证缺·三层） ----------
if '↑ [[全唐詩/卷187' not in WS or WS.count('全唐詩·卷187]]') != 1:
    raise SystemExit('页 ↑卷187 锚账变了——链在断言失效')
if 'vol187.txt' in SNAP.qts:
    raise SystemExit('vol187 竟在快照——卷缺断言须重估')
if SNAP.qts and len(SNAP.qts) != 118:
    raise SystemExit('qts 118 卷账变了——快照基线须重估')
if '卷187' in FETCH:
    raise SystemExit('fetch.log 竟出现卷187 行——凭证缺断言须重估')
if FETCH.count('FAILED') != 16:
    raise SystemExit('fetch.log FAILED 16 行账变了——FAILED 谱系（无187）断言须重估')
if SNAP.fetch.count('全唐詩/卷186 -> vol186.txt 1541 chars') != 1 or SNAP.fetch.count('全唐詩/卷188 -> vol188.txt 2140 chars') != 1:
    raise SystemExit('卷186/188 邻卷在册恰行账变了——孤缺非乱账断言须重估')

# ---------- 试官序列面机器断言 ----------
if TJ205.count('太后引見存撫使所舉人') != 1 or TJ205.count('試官自此始。') != 1:
    raise SystemExit('tj-205 试官序列锚恰一账变了——官阶坐标判例须重估')
_alltj = SNAP.all_tj
if _alltj.count('試官自此始') != 1:
    raise SystemExit('「試官自此始」通鑑恰一账变了——判例孤面断言须重估')
if '補闕連車載' in TJ_SHIGUAN or '碗脫校書郎' in TJ_SHIGUAN:
    raise SystemExit('试官切片含讥语——止语断言失效（讥语域[V090]零重开）')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_allhist = ''.join(SNAP.hist.values())
_allws = ''.join(SNAP.ws.values())
# ① 题面词账（全库只此页）
if _allws.count('初發揚子寄元大校書') != 2 or _allq.count('初發揚子寄元大校書') != 0 or _alltj.count('初發揚子寄元大校書') != 0 or _allhist.count('初發揚子寄元大校書') != 0:
    raise SystemExit('「初發揚子寄元大校書」词账（ws2/余全零）变了——题面孤账须重估')
# ② 元大校書名面全库唯一
if _allws.count('元大校書') != 2 or _allq.count('元大校書') != 0 or _alltj.count('元大校書') != 0 or _allhist.count('元大校書') != 0:
    raise SystemExit('「元大校書」词账（ws2/余全零）变了——无处可查断言须重估')
_tj_yuanda = []
for _v in SNAP.tj.values():
    _tj_yuanda += re.findall(r'[^\n]{0,12}元大[^\n]{0,12}', _v)
if len(_tj_yuanda) != 7 or not all(not re.search(r'元大校', s) for s in _tj_yuanda):
    raise SystemExit('tj「元大」7 见皆他词账变了——假同面断言须重估')
# ③ 校書官称登账
if _allws.count('校書') != 3 or _allq.count('校書') != 110 or _alltj.count('校書') != 9 or _allhist.count('校書') != 15:
    raise SystemExit('「校書」词账（ws3/qts110/tj9/hist15）变了——官称登账须重估')
# ④ 诗语零史面
for _w in ('殘鐘', '沿洄'):
    if _allws.count(_w) != 1 or _allq.count(_w) != 0 or _alltj.count(_w) != 0 or _allhist.count(_w) != 0:
        raise SystemExit(f'「{_w}」词账（ws1/全零余）变了——诗语零史面断言须重估')
# ⑤ 地理词登账
if _allws.count('廣陵') != 5 or _allq.count('廣陵') != 28 or _alltj.count('廣陵') != 63 or _allhist.count('廣陵') != 7:
    raise SystemExit('「廣陵」词账（ws5/qts28/tj63/hist7）变了——地名登账须重估')
if _allws.count('揚子') != 2 or _allq.count('揚子') != 10 or _alltj.count('揚子') != 5 or _allhist.count('揚子') != 7:
    raise SystemExit('「揚子」词账（ws2/qts10/tj5/hist7）变了——地名登账须重估')

# ---------- 通鉴窗口断言 ----------
window(TJ205, TJ_SHIGUAN, '長壽')

# ---------- 前提全库查重 ----------
PREM = Premises(exclude_prefixes=('V119',))

for _premise, _needle, _want, _mode in (
        ('334 存储句读式在册(V018 一引——零重开前提)', '悽悽去親愛，……沿洄安得住。', ['V018'], 'excerpt'),
        ('334 页源已立(V018 页面路立——复用零新建)', 'source-ws-t300-334', None, 'whole'),
        ('通鑑事件源已立(V015 立——复用试官序列面前提)', 'source-zizhi-tongjian-events', None, 'whole'),
        ('署名人物面已立(V018 立 PENDING——照登零重开)', 'person-tang-wei-yingwu', None, 'whole'),
        ('讥语面已引(V090 立——零重开止语前提)', '碗脫校書郎', ['V090'], 'whole'),
        ('V117 立源已两度复用(V118 引在册——零重开互指前提·观测域[V117,V118])', 'source-quantangshi-239', ['V117', 'V118'], 'whole'),
        ('名面题锚 V018 已引(元大校書——零重开前提)', '元大校書', ['V018'], 'excerpt'),
        ('本迁移 content id 未立前提', 'bg-334-scene', [], 'whole')):
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        PREM.must_be_first(_premise, _needle)
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 面零框八行针(域空首引——零框页续枚)', '<poem>\n悽悽去親愛'),
        ('ws ↑底本锚针(域空首引——链在页上断言)', '↑ [[全唐詩/卷187'),
        ('通鑑 試官序列针(域空首引——官阶坐标判例)', '太后引見存撫使所舉人'),
        ('通鑑 試官自此始针(域空首引——止语存證)', '試官自此始。'),
        ('断链凭证针(域空首引——链在卷缺第一例)', '全唐詩·卷187]]')):
    PREM.must_be_first(_first, _needle)

# ---------- 四层背景正文 ----------
BG = {
    'bg-334-scene':
        '**零校记框页断言（续枚）**：本页 <poem> {{另|}} 框**恰零枚**+一作注恰零枚断言——拆行==存储'
        '八行逐字全同（无枝可择——V105/V118 先例续枚）；页注带 {{Textquality|75%}} 质量标记面（快照'
        '162 页有此标记——只登账）；「殘鐘/沿洄」ws 恰一/余域全零断言——诗语零史面；V018 句读式在册'
        '零重开不碰——**正文第二引第六十七例**。五律形制 **2/2/2/2**',
    'bg-334-city':
        '**底本断链判例（链在·卷缺·凭证缺——第一例）**：页注自书 ↑[[全唐詩/卷187#初發揚子寄元大校書|'
        '全唐詩·卷187]] 恰一入引断言（链还在页上）——但 **卷187 不在快照**：qts 118 卷无此卷（键缺'
        '断言）+fetch.log 全 167 行连一行卷187 都没有（16 行 FAILED 无 187——逐行断言；邻卷 186/188 '
        '各在册恰一行——孤缺非乱账断言）：链指着一张快照里不存在的纸。回环九例皆「链在且卷在」（骨架'
        '页），此为**断链第一例**——不新建源（无物可立、无凭可立）、不补采（快照即基线），只把'
        '「链在/卷缺/凭证缺」三层如实登账；**零枚新建源第十五例**——回滚零 source DELETE 断言',
    'bg-334-world':
        '**校書郎官阶坐标判例**：寄「元大校書」——通鑑長壽元年「太后引見存撫使所舉人，無問賢愚，悉加'
        '擢用，高者試鳳閣舍人、給事中，次試員外郎、侍御史、補闕、拾遺、校書郎。試官自此始。」入引断言'
        '（window 長壽断言·恰一断言·切片**止于「試官自此始。」**——讥语「碗脫校書郎」V090 已引域[V090]'
        '零重开，止语即边界断言）；校書在史书里是**试官序列的末阶**（则天朝试官自此始），与诗的称呼'
        '坐标对照不坐实；「校書」ws3/qts110/tj9/hist15、「廣陵」5/28/63/7、「揚子」2/10/5/7 断言（官称'
        '地名满库各归各人不挪）。系年第九十四次判决：本诗零窗口立年——试官面只立该段纪年，诗不借——'
        '**零铸造不变量**',
    'bg-334-person':
        '**无处可查的一个人（名面网络反面判例）**：「元大校書」ws2/qts0/tj0/hist0 断言——全库只在标题'
        '里存在（ws 2 见皆本页：题面+页锚）；tj「元大」7 见**逐面皆他词**（改元大足/開元大衍歷/尊號'
        '…——正则逐面断言无一「元大校」）——与 V114 馮著四卷名面网络/V116 李儋元錫成**反面**：那边是'
        '网络密而不可坐实，这边是**全库零网络**；名字（排行「大」）+官称（校書）在史书与诗库合起来'
        '仍给不出这个人——不猜身份不挪面；署名 person-tang-wei-yingwu V018 已立 PENDING 照登零重开断言'
        '（韋應物谱系 V112–V116 五枚在前）。KNOWN 零如实记录第七十五例（audit 反向断言）',
}

BG_LINES = {'bg-334-scene': (1, 2), 'bg-334-city': (3, 4),
            'bg-334-world': (5, 6), 'bg-334-person': (7, 8)}
BG_AUDIENCE = {'bg-334-scene': 'PRIMARY', 'bg-334-city': 'JUNIOR',
               'bg-334-world': 'SENIOR', 'bg-334-person': 'JUNIOR'}
BG_TITLES = {
    'bg-334-scene': '眼前：无一处异文，只有一枚质量标记',
    'bg-334-city': '这条链：底本指着一张不存在的纸',
    'bg-334-world': '这朝代：校書是试官序列的末阶',
    'bg-334-person': '这个人：全库只有他的称呼，没有他',
}
CLAIMS = {
    'claim-bg-334-scene': ('FACT', 'LIKELY',
        '零框直取续枚：{{另|}} 框恰零枚+一作注恰零枚断言（拆行==存储八行逐字全同——V105/V118 先例续）；'
        '75% 质量标记面 162 页登账；殘鐘/沿洄 ws恰一余全零诗语断言；V018 句读式零重开——正文第二引'
        '第六十七例；五律 2/2/2/2'),
    'claim-bg-334-city': ('FACT', 'LIKELY',
        '底本断链判例第一例：页 ↑卷187 锚恰一入引（链在）+vol187 不在 qts 118 卷（键缺断言）+fetch.log '
        '167 行无卷187 一行（16 行 FAILED 无 187 逐行断言·邻卷 186/188 各恰在册——孤缺非乱账）——链在/'
        '卷缺/凭证缺三层如实登账；不新建源不补采——零枚新建源第十五例·回滚零 source DELETE'),
    'claim-bg-334-world': ('FACT', 'LIKELY',
        '校書郎官阶坐标判例：通鑑長壽元年试官序列面入引（window 長壽·太后引見存撫使所舉人/試官自此始'
        '恰一·切片止于試官自此始——讥语碗脫校書郎 V090 已引域[V090]零重开止语断言）；试官末阶与诗称呼'
        '坐标对照不坐实；校書 3/110/9/15·廣陵 5/28/63/7·揚子 2/10/5/7 满库登账；系年第九十四次判决·'
        '零铸造不变量'),
    'claim-bg-334-person': ('FACT', 'LIKELY',
        '无处可查反面判例：元大校書 ws2/qts0/tj0/hist0 全库只在标题断言+tj元大7见逐面皆他词正则断言'
        '（无一元大校）——与 V114 馮著网络/V116 李儋元錫成反面（全库零网络）；不猜身份不挪面；署名 '
        'PENDING 照登零重开（韋應物谱系 V112–V116 五枚在前）；KNOWN 零如实记录第七十五例'),
}
CITATIONS = [
    ('claim-bg-334-scene', 'source-ws-t300-334',
     '选本页 <poem> 八行零框面（{{另|}} 框恰零枚+一作注恰零枚断言——零框页续枚硬卡；拆行==存储八行'
     '机器断言在生成段；75% 质量标记面 162 页登账；页源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-334-city', 'source-ws-t300-334',
     '页注 ↑底本锚面（↑[[全唐詩/卷187#初發揚子寄元大校書|全唐詩·卷187]]——链在页上恰一入引；**卷缺+凭证'
     '缺**断言在生成段：qts 118 卷无 vol187+fetch.log 167 行无卷187 一行（16 行 FAILED 无 187·邻卷 '
     '186/188 各在册）——断链第一例三层登账）',
     WS_UP),
    ('claim-bg-334-world', 'source-zizhi-tongjian-events',
     '通鑑長壽元年 试官序列面（「太后引見存撫使所舉人」+次試序列至校書郎+「試官自此始。」——各恰一断言；'
     'window 長壽断言·只立该段纪年；切片**止于試官自此始**——讥语碗脫校書郎 V090 已引零重开断言在生成段；'
     '与诗寄元大校書只作官阶坐标对照不坐实断言；本源 V015 已立——复用零新建）',
     TJ_SHIGUAN),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 100 首·五律 **2/2/2/2**——n=8）；史实句均有逐字引证；'
                 '**零校记框页断言续枚**：框恰零枚+一作注恰零枚（拆行==存储八行逐字全同机器断言——V105/'
                 'V118 先例续）+{{Textquality|75%}} 标记面（162 页只登账）；殘鐘/沿洄 ws恰一余全零诗语'
                 '零史面断言；**底本断链判例第一例（链在·卷缺·凭证缺）**：页 ↑卷187 锚恰一入引（链还在'
                 '页上）+vol187 不在 qts 118 卷（键缺断言）+fetch.log 167 行连一行卷187 都没有（16 行 '
                 'FAILED 无 187 逐行断言·邻卷 186/188 各在册恰一行——孤缺非乱账）——回环九例皆链在卷在，'
                 '此独断链；不新建源（无物可立无凭可立）不补采（快照即基线）——**零枚新建源第十五例**·'
                 '回滚零 source DELETE 断言；**校書郎官阶坐标判例**：通鑑長壽元年试官序列「次試員外郎、'
                 '侍御史、補闕、拾遺、校書郎。試官自此始。」入引（window 長壽·恰一·切片止于試官自此始——'
                 '讥语碗脫校書郎 V090 已引域[V090]零重开止语断言）——试官末阶与诗称呼坐标对照不坐实'
                 '（校書 3/110/9/15·廣陵 5/28/63/7·揚子 2/10/5/7 满库登账）；系年第九十四次判决·零铸造'
                 '不变量；**无处可查反面判例**：元大校書 ws2/qts0/tj0/hist0 全库只在标题+tj元大7见逐面'
                 '皆他词正则断言——与 V114 馮著网络/V116 李儋元錫成反面（全库零网络）不猜身份不挪面；'
                 '署名 PENDING 照登（韋應物谱系 V112–V116 在前）；正文第二引第六十七例零重开；KNOWN 零'
                 '如实记录第七十五例（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'The "Setting Out from Yangzi, Sent to Reviewer Yuan the Elder" (work-t300-334, Wei Yingwu) background layers (stage-D poem 100; five-character regulated verse, bgline 2/2/2/2). Dating verdict ninety-fourth: zero windows — the examination-official face carries only its own segment-year, the poem borrows none — zero minting. ZERO-FRAME PAGE (continuing): exactly zero frames and zero variant notes (asserted); splitting equals all eight stored lines byte for byte — V105/V118 precedents; a 75% Textquality note (162 such pages, ledgered); 殘鐘/沿洕 exist only inside poetry. THE BROKEN CIRCLE, FIRST OF ITS KIND: the page points up to juan-187, quoted once (the chain survives on the page) — but juan-187 is not in the snapshot: no vol187 among the 118 juan files (key-absence asserted) and the fetch log, all 167 lines, carries no line for 187 at all — not even one of its 16 FAILED lines (line-by-line asserted), while the neighbors 186 and 188 each sit on record exactly once (an isolated gap, not ledger chaos). The chain points at a sheet that does not exist here. No new source is enthroned (nothing to enthronize, nothing to evidence it with) and nothing is re-fetched (the snapshot is the baseline); the three layers — chain-present / volume-absent / evidence-absent — are simply ledgered. Fifteenth zero-new-source instance; rollback contains zero source DELETEs. THE RANK COORDINATE: the addressee is a xiaoshu (collator); the Tongjian under 長壽 1 records the Empress testing the presented candidates down the sequence to 校書郎 — "testing-officials begins here" (window, quoted, only that segment dated; the slice STOPS at that sentence — the mocking verse about collators was already quoted by V090, domain [V090], not reopened: the slice-edge is the boundary). In the histories the rank is the bottom rung of the testing sequence; coordinates, never glued. THE UNFINDABLE MAN (counter-precedent): 元大校書 2/0/0/0 — the name exists only inside this title; all 7 tongjian hits on 元大 are other words (era-rename, the calendar — regex-asserted one by one). Where V114\'s Feng Zhu and V116\'s Li Dan have dense name-networks that still cannot pin a person, here there is no network at all: surname + seniority + office yield nobody. No identity guessed, no face moved. Person node PENDING since V018 (Wei Yingwu line already five entries deep). Body use-ceiling sixty-seventh. KNOWN zero honestly recorded (seventy-fifth instance).'


def build():
    L = []
    A = L.append
    A("""-- V119：《初發揚子寄元大校書》(work-t300-334·韋應物) 四层背景（阶段 D 第 100 首·底本断链第一例·零枚新建源第十五例）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V118 已执行
--       （work-t300-334 与其 text-work-t300-334-ws 八行（version_code=ws-raw——V018 立此诗走**页面路**：
--       页源 source-ws-t300-334 已 V018 立（复用——两面复用：POEM/↑锚）；
--       claim-t300-334-text 之 KNOWN 句读式「悽悽去親愛，……沿洄安得住。」在册零重开不碰——
--       本迁移引零框原面不引句读式；
--       source-zizhi-tongjian-events（V015 立——复用長壽元年试官序列面）；
--       person-tang-wei-yingwu（V018 立——PENDING 照登零重开——韋應物谱系 V112–V116 五枚在前）；
--       **讥语面「碗脫校書郎/補闕連車載」已 V090 引在册零重开**（域[V090]——切片止语即边界）；
--       **元大校書名面题锚 V018 已引在册零重开**（excerpt 域[V018]——名面只此一处）；
--       **本迁移零枚新建 source（第十五例）**——卷187 不在快照，无物可立无凭可立（三层断链断言见下）；
--       判例在册句（V018 诸句读式、V090 讥语面、V092 十才子面、V097/V111–V118 诸面——只对照不重开）。
--
-- 数据源（可复现）：emit_v119.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/初發揚子寄元大校書.txt（<poem> 零框八行面+↑卷187 锚面——两面对入引）
--   +通鑑 tj-205（長壽元年 试官序列面——window 長壽断言·切片止于試官自此始）
--   +fetch.log（**断链三层**：全 167 行无卷187 一行·16 行 FAILED 无 187·邻卷 186/188 各在册恰一行）
--   +选本 json（第 334 首）+V018 存储面重建（拆行==存储八行——零框直取断言）
--   +负证（初發揚子寄元大校書 ws2/余全零·元大校書 ws2/余全零·tj元大7见逐面皆他词正则断言·
--   校書 3/110/9/15·廣陵 5/28/63/7·揚子 2/10/5/7·殘鐘/沿洄 1/0/0/0·試官自此始 tj恰一）
--   +既有迁移引文域逐句查重——在册零重开、复用源在册前提、讥语域[V090]前提全部生成时断言。
--   **系年第九十四次判决**：本诗零窗口立年——试官面只立该段纪年，诗不借——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 3 组逐字引用（SCENE 零框八行面；CITY ↑卷187 锚面[链在]；
--   WORLD 試官序列面）+ 4 background_line（五律 **2/2/2/2**：scene→1,2 city→3,4 world→5,6 person→7,8，
--   绑 text-work-t300-334-ws 的 8 行）+ **零枚新建 source**（第十五例——断链故无源可立）+ 不碰 poetry_text_line。
-- 不做：**不补采卷187**（快照即基线——断链如实登账不修复）；**不猜元大校書身份**（全库零网络不挪面）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下；
--   **不重开 V090 讥语面**（切片止语即边界）；**不重开 V018 元大校書名面**（互指不引）。
--
-- 诚实边界（这首的边界是「底本指向一张不存在的纸，收诗的人查无此人」）：
--   * **断链三层各归各**：链在（页上有锚）≠卷在（快照无卷）≠凭证在（fetch 无行）——三层各自断言，
--     不作「快照漏采」之因断（16 行 FAILED 是另一种账——尝试过而失败；187 连尝试记录都没有）；
--   * **无源即无源**：不为断链造占位源——poetry_source 零新行；
--   * **零网络即零网络**：元大校書只在标题——排行「大」+官称「校書」不合成人物；tj 元大 7 面逐面皆他词；
--   * **官阶坐标不坐实**：试官序列不是元大的注脚——则天朝的试与中唐的寄各归各年各人；
--   * KNOWN 零如实记录（第七十五例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V118
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 118，不含 119
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-334-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-334',
--     'source-zizhi-tongjian-events');                                  -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-334-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-334-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-334';                                  -- 8（2/2/2/2 绑八行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-334-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_citation WHERE claim_id LIKE 'claim-bg-334-%';  -- 3
--   SELECT COUNT(*) FROM poetry_source;                                 -- 与执行前相同（零枚新建）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-334'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-334';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-334-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V119_rollback.sql（按 id 全枚举删除；**零 source DELETE——本迁移未立任何源**；
--   ws-t300-334/tongjian-events 系 V018/V015 所立——绝不删；
--   work-t300-334 本体及其 text_line 是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：零枚新建（第十五例——断链故无源可立；凭证断言见文件头与生成段） ----------')

    A('\n-- ---------- 1. BACKGROUND content identities ----------')
    A(guard('poetry_content', ['id', 'entity_type', 'slug', 'title', 'summary', 'time_precision'],
            content_rows(BG, BG_TITLES, BG_SUMMARY), 'x.id = t.id'))

    A('\n-- ---------- 2. claims ----------')
    A(guard('poetry_claim', ['id', 'subject_id', 'property_key', 'value_text', 'claim_kind', 'certainty'],
            claim_rows(CLAIMS), 'x.id = t.id'))
    A(guard('poetry_claim_selection', ['subject_id', 'property_key', 'claim_id'],
            claim_selection_rows(CLAIMS),
            'x.subject_id = t.subject_id AND x.property_key = t.property_key'))

    A('\n-- ---------- 3. background rows ----------')
    A(guard('poetry_background', ['id', 'work_id', 'layer', 'body_text', 'audience', 'claim_id'],
            background_rows(BG, 'work-t300-334',
                            {'bg-334-scene': 'SCENE', 'bg-334-city': 'CITY',
                             'bg-334-world': 'WORLD', 'bg-334-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 零框八行面；CITY ↑卷187 锚面[链在]；WORLD 試官序列面） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（五律 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-334-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(119, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        119, BG, CLAIMS, [],
        ['-- V119 精确回滚：只删 V119 插入的行（id 全枚举）。**零 source DELETE——本迁移未立任何源',
         '--（断链第一例：卷187 不在快照，无物可立无凭可立）**；ws-t300-334/tongjian-events 系 V018/V015',
         '-- 所立——绝不删；work-t300-334 本体及其 text_line 是 V018 的行，绝不删。'])


def audit():
    sql = build()
    rb = build_rollback()
    bad = []
    slices = [WS_POEM, WS_UP, TJ_SHIGUAN]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：零框面入引+句读式零重开
    s_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-334-scene')
    if s_ex.count('{{另|') != 0 or s_ex.count('{{*|') != 0:
        bad.append('SCENE 引文含框或一作注——零框页硬卡')
    if '悽悽去親愛，……沿洄安得住。' in cited:
        bad.append('V018 句读式重开了——本迁移引零框原面不引句读式')
    # CITY：↑锚入引（链在）
    c_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-334-city')
    if '全唐詩/卷187' not in c_ex or '全唐詩·卷187]]' not in c_ex:
        bad.append('CITY ↑卷187 锚面未入引文（断链·链在层硬卡）')
    # WORLD：试官面入引+讥语零重开+止语
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-334-world')
    if '太后引見存撫使所舉人' not in w_ex or '試官自此始。' not in w_ex:
        bad.append('WORLD 试官序列面未入引文（官阶坐标硬卡）')
    if '碗脫校書郎' in cited or '補闕連車載' in cited:
        bad.append('V090 讥语面重开了——切片止语即边界')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-334-world')
    if '坐标' not in w_loc or '止于' not in w_loc:
        bad.append('WORLD locator 须含「坐标对照」+「切片止于試官自此始」声明')
    # 零枚新建 source（正反断言：SQL 无 source INSERT、rb 无 source DELETE）
    check_sources(sql, rb, [], ('source-ws-t300-334', 'source-zizhi-tongjian-events'), bad)
    # 判例只引不重开
    check_not_reopen(cited, (
        '悽悽去親愛，……沿洄安得住。',              # V018 334 句读式（本迁移引零框原面）
        '泉壑帶茅茨，……昨與故人期。',              # V018/V118 274
        '二月黃鶯飛上林，……羞將白髮對華簪。',      # V018/V117 276
        '去年花裏逢君別，……西樓望月幾廻圓。',      # V018/V116 284
        '今朝郡齋冷，……何處尋行跡。',              # V018/V115 285
        '客從東方來，……鬢絲生幾縷。',              # V018/V114 289
        '落帆逗淮鎮，……聽鐘未眠客。',              # V018/V113 290
        '獨憐幽草澗邊生，……野渡無人舟自橫。',      # V018/V112 292
        '↑ [[全唐詩/卷115#次北固山下',              # V109 上指锚面
        '↑ [[全唐詩/卷147',                        # V111 上指锚面
        '↑ [[全唐詩/卷193',                        # V112 上指锚面
        '↑ [[全唐詩/卷191',                        # V113 上指锚面
        '↑ [[全唐詩/卷190',                        # V114 上指锚面
        '↑ [[全唐詩/卷188#寄全椒山中道士',          # V115 上指锚面
        '↑ [[全唐詩/卷188#寄李儋元錫',              # V116 上指锚面
        '↑ [[全唐詩/卷239#贈闕下裴舍人',            # V117 上指锚面
        '↑ [[全唐詩/卷237#谷口書齋寄楊補闕',        # V118 上指锚面（本迁移上指 卷187 不撞）
        '{{:滁州西澗}}',                           # V112 骨架锚
        '{{:新年作 (劉長卿)}}',                    # V111 骨架锚
        '{{:夕次盱眙縣}}',                         # V113 骨架锚
        '{{:長安遇馮著}}',                         # V114 骨架锚
        '{{:寄全椒山中道士}}',                     # V115 骨架锚
        '{{:寄李儋元錫}}',                         # V116 骨架锚
        '{{:贈闕下裴舍人}}',                       # V117 骨架锚
        '{{:谷口書齋寄楊補闕}}',                   # V118 骨架锚
        '{{:山中酬楊補闕見過}}',                   # V118 复用锚对
        '{{:送馮著受李廣州署爲錄事}}',             # V114 名面锚对
        '{{:送元錫楊凌}}',                         # V116 名面锚对
        '太后命鑄銅為匭',                          # V117 投匭面
        '===附 錢起===',                           # V117 附传面
        '是歳，玄宗封東嶽',                        # V118 封東嶽面
        '曖嘗進官，大集客',                        # V118 李端轶事面
        '稱陶韋云',                                # V112 名望面
        '集十卷，今編詩十卷。',                    # V113 书志面
        '典膳丞全椒邢文偉',                        # V115 全椒面
        '典膳丞全椒',                              # V115 全椒面短针
        '補闕連車載',                              # V090 讥语面
        '碗脫校書郎',                              # V090 讥语面二
        '崔顥者，登進士第。',), bad)
    check_shape(BG_LINES, {'bg-334-scene': (1, 2), 'bg-334-city': (3, 4),
                           'bg-334-world': (5, 6), 'bg-334-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-334-ws', 8, bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=3)
    check_no_cast(sql, ('work-t300-334',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '零校记框页断言',           # SCENE 判例
        '恰零枚',                   # SCENE 框账
        'V105/V118 先例续枚',       # SCENE 谱系
        '162 页',                   # SCENE 标记面登账
        '正文第二引第六十七例',     # SCENE
        '底本断链判例',             # CITY 判例
        '链在·卷缺·凭证缺',         # CITY 三层
        '118 卷无此卷',             # CITY 键缺账
        '167 行连一行卷187',        # CITY fetch 账
        '16 行 FAILED 无 187',      # CITY FAILED 账
        '孤缺非乱账',               # CITY 邻卷对照
        '断链第一例',               # CITY 判例语
        '零枚新建源第十五例',       # CITY 源账
        '校書郎官阶坐标判例',       # WORLD 判例
        '試官自此始',               # WORLD 入引语
        '试官序列的末阶',           # WORLD 判例语
        '止语即边界',               # WORLD 讥语边界
        '第九十四次判决',           # WORLD
        '廣陵」5/28/63/7',          # WORLD 地名登账
        '无处可查的一个人',         # PERSON 判例
        '元大校書」ws2/qts0/tj0/hist0',  # PERSON 孤账
        '逐面皆他词',               # PERSON 假同面断言
        '全库零网络',               # PERSON 反面判例
        'V112–V116 五枚在前',       # PERSON 韋谱系
        'PENDING 照登零重开',       # PERSON
        'KNOWN 零如实记录第七十五例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 119, bad)
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-sql', required=True)
    ap.add_argument('--out-rollback', required=True)
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()
    bad = audit()
    if bad:
        print('AUDIT FAIL:')
        for b in bad:
            print(' -', b)
        raise SystemExit(1)
    sql = build()
    rb = build_rollback()
    if args.dry_run:
        print('dry-run: sql', len(sql), 'B, rollback', len(rb), 'B — 引文 3 组逐字过审且全部进引文；'
              '**底本断链第一例**（页 ↑卷187 锚恰一入引[链在]+vol187 不在 qts 118 卷[键缺断言]+fetch.log '
              '167 行无卷187 一行·16 行 FAILED 无 187[逐行断言]+邻卷 186/188 各在册恰一行[孤缺非乱账]——'
              '三层如实登账不补采不造源）；**零枚新建源第十五例**（check_sources 正反断言：SQL 零 source '
              'INSERT+rb 零 source DELETE）；**零校记框页续枚**（框恰零枚+一作注恰零枚+拆行==存储八行'
              '逐字全同机器断言——V105/V118 先例+75% 标记 162 页登账）；**校書郎官阶坐标**（window 長壽'
              '机器断言+試官序列/試官自此始恰一断言+切片止语断言+讥语碗脫校書郎/補闕連車載域[V090] 零重开'
              '+入引即中止断言）；**无处可查反面判例**（元大校書 ws2/qts0/tj0/hist0+tj元大7见逐面皆他词'
              '正则断言——与 V114 馮著/V116 李儋网络成反面不猜身份）；V018 句读式零重开断言；负证机器复查'
              '六层（题面孤账+名面孤账+校書大词+诗语零史面+地理词两笔，快照变动即中止）；前提全库查重硬卡'
              '八件（334 句读式域[V018]/页源在册/tj 源在册/person 在册/讥语域[V090]/239 域[V117]/元大校書'
              'excerpt 域/bg id 未立）+五首引句零域断言；五律 2/2/2/2 形制断言；零 KNOWN 反向断言；幂等/'
              '宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
