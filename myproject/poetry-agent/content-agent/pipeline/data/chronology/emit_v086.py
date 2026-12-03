#!/usr/bin/env python3
"""阶段 D 第 67 首：生成 V086——王昌齡《出塞二首 一》(work-t300-169, V018 已立) 四层背景。

**恰新建 source 一枚（source-ws-t300-169）**：此诗 V018 立正文走卷页路（version_code=vol-raw，
底本 全唐詩/卷018——乐府合卷），选本页此前没有源行——本迁移第一次为选本页立源
（V082/V084/V085 同型第四枚；与 V083 零新建成两制）。

**多字式校记入行面第一枚**：三面账——存储面（V018 四行，=选本 json 两联）作「萬里**長征人**
未還」；御定卷页面（vol018 王昌齡块两行）与存储逐字全同；选本页两联行把一处校记**显式嵌进
行里**：「萬里{{另|長征人|征夫尚}}未還」——三字式对三字式，本册各迁移此前的入行校记（V085
六处）全是单字，多字式入行面第一枚（全快照多字式 marker 114 处只档扫）。异文式「征夫尚」
快照全零（118 卷+320 页+通鑑+史部断言）。拆记取正式=存储逐字断言。只登记不裁决。

**一诗两卷两面第一枚 + 题面三面**：乐府面 vol018——组标锚「== 橫吹曲辭·出塞 ==」恰 ×12
（每诗人一枚，组标制；本册引文从不碰锚——V018 在册锚点语「==橫吹曲辭出塞==」是转写、快照
零命中：**V018 锚点语转写账第一枚**——只登不引不重开）；编年面 vol143——
「==[[出塞 (王昌齡)|出塞二首]]==」+转录指针「{{:出塞 (秦時明月漢時關)}}」（页面文字不重复、
只指针；该卷源行未立——只登不引）。其一文本两面各恰一（vol018 乐府面 1 + vol143 转录指针面
1 = 「秦時明月漢時關」qts 恰二）。其二面各卷各面（「白花垣上望京師」面 vol018 独有；转录目标
页名「出塞 (騮馬新跨白玉鞍)」与卷面其二首句不同式——只登不裁）。题面三面：选本 json「出塞
二首 一」全快照零面断言；选本页 header title+section 两字段拆题（「| section  = 一」恰 10
页闭域含本页——与 V085「其一」4 页成两式）；乐府标签面「橫吹曲辭 出塞 一」（另一选本 work
之题面、该 work 未立、零面）。

**ws 页面形制两第一枚**：notes 行 **↑ 跨卷回指第一枚**（「{{Textquality|75%}}↑
[[全唐詩/卷143#出塞二首|全唐詩·卷143]]」——整行域空；notes 含↑页恰 146 只档扫）；**有声
页面件第一枚**（{{Spoken Wikisource|…ogg|2020年|9月11日|普通话}}——4 页闭域含本页，
Category:有声文献 恰 2 页闭域——只登不升格）。类目 邊塞詩 13 / 七言絕句 42 闭域含本页
（V048 不升格）。

WORLD：阴山线通鑑三净句两窗口——「虜遷之陰山。」（武德八年）→「李靖破突厥頡利可汗於陰山。
」「斥地自陰山北至大漠，露布以聞。」（貞觀四年×2）；「陰山」全通鑑恰十恰七文件闭域；
**應龍城面已册**（通鑑「龍城」恰一 tj-216——与诗中「龍城飛將」不同名面，域 V078 在册，
只登不引）；「飛將」通鑑全零；净句四针通鑑/史部全零断言。

PERSON：**两史王昌齡传册已近满**——新史「貶龍標尉」句全史部恰一域空（**首引**）；旧史传
三句（進士登第/不護細行屢見貶斥/文緒微而思清）全在 V016 册、新史「緒密而思淸」在 V016 册、
「王昌齡之親，欲與誰養」在 V052 册、「同知名者王昌齡」在 V038 册、旧书总评句在 V031/V038 册
——零入引只对照（与 V085「册已满」不同因成两制——本次恰剩一句干净针）。注面「出塞」十处
全挂杜甫前出塞/後出塞/夢李白条目（仇注是杜集注——他诗条目只登不挪，V081 判例同型）。
貶龍標尉面与诗无直连线——不连不断。

KNOWN 零第四十二例；正文第二引第三十四例；系年第六十一次。七绝四句 **1/1/1/1 每层一句**
（V085 五言古诗 4/4/4/4 为非律形制首枚——本次七绝形制首枚）。

用法: python3 -I emit_v086.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '出塞__秦時明月漢時關_.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V18 = SNAP.qts['vol018.txt']
V143 = SNAP.qts['vol143.txt']
TJ191 = SNAP.tj['tj-191.txt']
TJ193 = SNAP.tj['tj-193.txt']
XTS203 = SNAP.hist['xts-卷203.txt']

# ---------- 切片（唯一锚点，逐字节；页内恰一机器断言在 slice_between） ----------
WS_POEM = slice_between(WS, '秦時明月漢時關，萬里{{另|長征人|征夫尚}}未還。',
                        '不教胡馬度陰山。',
                        'ws 选本页 <poem> 两联行存原样（**多字式 {{另|長征人|征夫尚}} 校记入行第一枚**）')
WS_HDR = slice_between(WS, '| title    = 出塞二首\n| section  = 一',
                       '| section  = 一',
                       'ws header title+section 两行（「| section  = 一」恰 10 闭域含本页——两式之一）')
WS_NOTES = slice_between(WS, '| notes    = {{Textquality|75%}}↑ [[全唐詩/卷143#出塞二首|全唐詩·卷143]]',
                         '↑ [[全唐詩/卷143#出塞二首|全唐詩·卷143]]',
                         'ws header notes 行（**↑ 跨卷回指第一枚**——整行域空；notes 含↑页恰 146 只档扫）')
WS_AUDIO = slice_between(WS, '{{Spoken Wikisource|Zh-出塞(秦时明月汉时关)(王昌龄).ogg|2020年|9月11日|普通话}}',
                         '{{Spoken Wikisource|Zh-出塞(秦时明月汉时关)(王昌龄).ogg|2020年|9月11日|普通话}}',
                         'ws 有声页面件（**有声件第一枚**——4 页闭域含本页；有声文献 2 页闭域——只登不升格）')
WS_CAT = slice_between(WS, '[[Category:唐詩]]',
                       '[[Category:有声文献]]',
                       'ws 页尾类目四行（七言絕句 42/邊塞詩 13/有声文献 2 闭域含本页——V048 不升格）')
VOL_LINE1 = slice_between(V18, '秦時明月漢時關，萬里長征人未還。\n但使龍城飛將在，不教胡馬度陰山。',
                          '不教胡馬度陰山。',
                          '卷018 乐府面王昌齡块其一两行存原样（=存储/json 逐字断言；组标锚 ×12 不碰）')
VOL_LINE2 = slice_between(V18, '白花垣上望京師，黃河水流無盡時。',
                          '黃河水流無盡時。',
                          '卷018 乐府面王昌齡块其二首句（vol018 独有面——同诗第二首不入本迁移正文）')
TJ_WD8 = slice_between(TJ191, '虜遷之陰山。', '虜遷之陰山。',
                       '通鑑武德八年段·虜遷之陰山（温彦博事——恰一·窗口断言）')
TJ_ZG4A = slice_between(TJ193, '李靖破突厥頡利可汗於陰山。', '李靖破突厥頡利可汗於陰山。',
                        '通鑑貞觀四年段·李靖破頡利於陰山（恰一·窗口断言）')
TJ_ZG4B = slice_between(TJ193, '斥地自陰山北至大漠，露布以聞。', '斥地自陰山北至大漠，露布以聞。',
                        '通鑑貞觀四年段·斥地陰山大漠（恰一·窗口断言）')
XTS_LONGBIAO = slice_between(XTS203, '不護細行，貶龍標尉。', '貶龍標尉。',
                             '新唐書卷203附王昌齡·貶龍標尉（全史部恰一·域空·**首引**）')

# ---------- V018 存储面重建（三面账断言：存储=卷面逐字；选本页校记入行） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-169-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 4:
    raise SystemExit('V018 t300-169 存储面不是四行——三面账断言须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[168]
if [''.join(_stored[i:i + 2]) for i in range(0, 4, 2)] != _sel['paragraphs']:
    raise SystemExit('存储拆二 != 选本 json 两联——存储面即选本 json 面断言失效')
if _sel['title'] != '出塞二首 一':
    raise SystemExit('选本 169 题面不再是「出塞二首 一」——题面三面账须重估')
_vlines = re.search(r'== 橫吹曲辭·出塞 ==\n\n王昌齡\n\n(.*?)\n\n\n', V18, re.S).group(1).split('\n')
if _vlines[:2] != _sel['paragraphs']:
    raise SystemExit('卷018 乐府面王昌齡块其一两行 != 选本 json 两联——「正文与卷页逐字一致」断言失效')
_wlines = [l for l in re.search(r'<poem>\n(.*?)</poem>', WS, re.S).group(1).split('\n') if l]
if len(_wlines) != 2:
    raise SystemExit('ws <poem> 不再是两联行（对句连写制）——选本页断言须重估')
_m = re.search(r'\{\{另\|(長征人)\|(征夫尚)\}\}', WS)
if not _m:
    raise SystemExit('选本页多字式校记标记不再是 {{另|長征人|征夫尚}}——校记入行账须重估')
_clean = re.sub(r'\{\{另\|([^|}]+)\|([^|}]+)\}\}', r'\1', ''.join(_wlines))
if _clean != ''.join(_sel['paragraphs']):
    raise SystemExit('选本页取正式拆记 != 存储/json——「另前=正式=存储」断言失效')
if V18.count('== 橫吹曲辭·出塞 ==') != 12 or SNAP.all_qts.count('== 橫吹曲辭·出塞 ==') != 12:
    raise SystemExit('卷018 组标锚不再恰 ×12——组标制断言须重估')
if SNAP.all_qts.count('==橫吹曲辭出塞==') != 0:
    raise SystemExit('V018 在册锚点语「==橫吹曲辭出塞==」在快照不再零命中——转写账断言失效')
if SNAP.all_qts.count('秦時明月漢時關') != 2:
    raise SystemExit('「秦時明月漢時關」qts 不再恰二（乐府面+转录指针面）——一诗两卷账须重估')
if SNAP.all_qts.count('白花垣上望京師') != 1:
    raise SystemExit('「白花垣上望京師」qts 不再恰一（vol018 独有面）——两面账须重估')
if SNAP.all_qts.count('{{:出塞 (秦時明月漢時關)}}') != 1:
    raise SystemExit('vol143 转录指针不再恰一——编年面指针账须重估')
for _var in ('征夫尚',):
    _ws_others = sum(t.count(_var) for k, t in SNAP.ws.items() if k != PAGE)
    if (SNAP.all_qts.count(_var) + _ws_others
            + SNAP.all_tj.count(_var) + ''.join(SNAP.hist.values()).count(_var)) != 0:
        raise SystemExit(f'异文式「{_var}」在快照（除本页 markup）不再全零——校记只此页有面断言须重估')
if (SNAP.all_qts.count('出塞二首 一') + sum(t.count('出塞二首 一') for t in SNAP.ws.values())
        + SNAP.all_tj.count('出塞二首 一') + ''.join(SNAP.hist.values()).count('出塞二首 一')) != 0:
    raise SystemExit('json 题面「出塞二首 一」在快照不再零面——题面三面账须重估')

# ---------- 通鉴年标题窗口断言（框架 window()） ----------
window(TJ191, TJ_WD8, '武德八年')
window(TJ193, TJ_ZG4A, '貞觀四年')
window(TJ193, TJ_ZG4B, '貞觀四年')

# ---------- 负证机器复查（320/118/75 规模断言在 SNAP） ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
# ① 通鑑：净句全零；陰山恰十恰七文件；龍城恰一 tj-216（應龍城面已册只对照）；飛將全零
for _w in ('秦時明月漢時關', '萬里長征人未還', '但使龍城飛將在', '不教胡馬度陰山'):
    if _alltj.count(_w) != 0 or _hist.count(_w) != 0:
        raise SystemExit(f'净句「{_w}」在通鑑/史部不再全零——净句负扫须重估')
_yin = sorted(n for n, t in SNAP.tj.items() if '陰山' in t)
if _alltj.count('陰山') != 10 or len(_yin) != 7:
    raise SystemExit(f'通鑑「陰山」不再恰十恰七文件（实 {_alltj.count("陰山")} / {len(_yin)} 文件）——阴山线闭域须重估')
if sorted(n for n, t in SNAP.tj.items() if '龍城' in t) != ['tj-216.txt'] or _alltj.count('龍城') != 1:
    raise SystemExit('通鑑「龍城」不再恰一恰 tj-216——應龍城面已册账须重估')
if _alltj.count('飛將') != 0:
    raise SystemExit('通鑑「飛將」不再全零——净针负扫须重估')
# ② 全唐詩：两面各恰一；组标 ×12；转录指针恰一
if _allq.count('白花垣上望京師') != 1 or _allq.count('窮秋曠野行人絕') != 1:
    raise SystemExit('vol018 其二两行不再各恰一——乐府面账须重估')
if _allq.count('==[[出塞 (王昌齡)|出塞二首]]==') != 1 or _allq.count('{{:出塞 (秦時明月漢時關)}}') != 1:
    raise SystemExit('vol143 编年面锚/指针不再各恰一——编年面账须重估')
# ③ 史部：貶龍標尉恰一域空；在册句计数不变（只对照）
if XTS203.count('不護細行，貶龍標尉。') != 1 or _hist.count('不護細行，貶龍標尉。') != 1:
    raise SystemExit('「不護細行，貶龍標尉。」不再恰一——新史首引账须重估')
for _w in ('王昌齡者，進士登第', '不護細行，屢見貶斥，卒。', '昌齡為文緒微而思清，有集五卷。',
           '昌齡工詩，緒密而思淸', '王昌齡之親，欲與誰養', '同知名者王昌齡、崔顥，皆位不顯'):
    if _hist.count(_w) != 1:
        raise SystemExit(f'两史在册句「{_w[:12]}…」计数变了（实 {_hist.count(_w)}）——满册对照账须重估')
# ④ ws 320 页形制闭域（12-03 新基线）
def _cnt(pred):
    return sorted(n for n, t in SNAP.ws.items() if pred(t))
if len(_cnt(lambda t: '{{Spoken Wikisource' in t)) != 4 or PAGE not in _cnt(lambda t: '{{Spoken Wikisource' in t):
    raise SystemExit('ws 有声件 4 页闭域或本页跌出——有声件第一枚须重估')
if len(_cnt(lambda t: '[[Category:有声文献]]' in t)) != 2 or PAGE not in _cnt(lambda t: '[[Category:有声文献]]' in t):
    raise SystemExit('ws 有声文献 2 页闭域或本页跌出——类目账须重估')
if len(_cnt(lambda t: '[[Category:邊塞詩]]' in t)) != 13 or PAGE not in _cnt(lambda t: '[[Category:邊塞詩]]' in t):
    raise SystemExit('ws 邊塞詩 13 页闭域或本页跌出——类目账须重估')
if len(_cnt(lambda t: '[[Category:七言絕句]]' in t)) != 42 or PAGE not in _cnt(lambda t: '[[Category:七言絕句]]' in t):
    raise SystemExit('ws 七言絕句 42 页闭域或本页跌出——类目账须重估')
if len(_cnt(lambda t: any('| notes' in l and '↑' in l for l in t.splitlines()))) != 146 \
        or PAGE not in _cnt(lambda t: any('| notes' in l and '↑' in l for l in t.splitlines())):
    raise SystemExit('ws notes 含↑页不再恰 146 或本页跌出——↑跨卷回指账须重估')
if len(_cnt(lambda t: '| section  = 一' in t)) != 10 or PAGE not in _cnt(lambda t: '| section  = 一' in t):
    raise SystemExit('ws「section = 一」闭域不再恰 10 或本页跌出——拆题两式账须重估')
if sorted(k for k in SNAP.ws if '出塞' in k) != ['出塞__王之渙_.txt', '出塞__秦時明月漢時關_.txt']:
    raise SystemExit('ws「出塞」页名闭域不再恰双页——组诗双页账须重估')
if len(_cnt(lambda t: '| author   = 王昌齡' in t)) != 8 or PAGE not in _cnt(lambda t: '| author   = 王昌齡' in t):
    raise SystemExit('ws「author = 王昌齡」8 页闭域或本页跌出——署名面账须重估')
if '{{VH1|' in WS or '{{Vtext' in WS:
    raise SystemExit('选本页出现壳标记——裸 poem 制断言须重估')
# ⑤ fetch.log 在册凭证
for _needle in ('全唐詩/卷018 -> vol018.txt 9340 chars', '全唐詩/卷143 -> vol143.txt 2726 chars'):
    if SNAP.fetch.count(_needle) != 1:
        raise SystemExit(f'fetch.log 在册行「{_needle[:18]}…」变了——底本凭证断言失效')

# ---------- 四层背景正文 ----------
BG = {
    'bg-169-scene': (
        '**一处校记写在诗行里，这次是三个字（多字式校记入行第一枚）**：三面账——存储面（V018 '
        '四行，version_code=vol-raw）作「萬里**長征人**未還」；御定卷页面（vol018 乐府面王昌齡块'
        '两行）与存储**逐字全同**（生成断言——V018「正文与卷页逐字一致」之 KNOWN 在册零重开）；'
        '选本页两联行把校记**显式嵌进行里**：「萬里{{另|長征人|征夫尚}}未還」——三字式对三字式，'
        '本册各迁移此前的入行校记（V085 六处）全是单字式，多字式入行面第一枚（全快照多字式 marker '
        '114 处只档扫）。异文式「征夫尚」快照全零——只此页 markup 有面。拆记取正式=存储逐字断言。'
        '**只登记不裁决**——不排除任何一面另有所据。正文第二引第三十四例：V018 句读式「秦時明月漢時'
        '關，……不教胡馬度陰山。」一引在先零重开硬断言。',
    ),
    'bg-169-city': (
        '**一首诗在《全唐詩》有两个卷面（一诗两卷两面第一枚）**：乐府面——vol018 把「橫吹曲辭·'
        '出塞」按**组标**排：同一枚锚「== 橫吹曲辭·出塞 ==」在卷里恰 ×12（每写此曲的诗人一枚：'
        '竇威、陳子昂、張易之、沈佺期、王維、王昌齡、馬戴……）——锚是乐府组标、不是诗人锚；'
        '王昌齡块下四行装其一其二（本迁移只引其一两行+其二首句对照面）。编年面——vol143 是**转录'
        '指针**：「==[[出塞 (王昌齡)|出塞二首]]==」+「{{:出塞 (秦時明月漢時關)}}」，页面不重复文字、'
        '只指回乐府面所在页；其二的转录目标页名「出塞 (騮馬新跨白玉鞍)」与卷面其二首句「白花垣上'
        '望京師」不同式——只登不裁。其一文本两面各恰一（乐府面文字 1 + 转录指针面 1）。「秦時明月'
        '漢時關」qts 恰二即此两卷。**V018 锚点语转写账第一枚**：V018 在册语「==橫吹曲辭出塞==」是'
        '转写（无空格无中点），快照零命中——本册首见在册锚点语与快照实际面不一致；只登不引不重开。'
        '**题面三面**：选本 json「出塞二首 一」全快照零面断言；选本页 header title+section 两字段'
        '拆题（「| section  = 一」恰 10 页闭域含本页——与 V085「其一」4 页成两式）；乐府标签面「橫吹'
        '曲辭 出塞 一」（另一选本 work 之题面，该 work 未立、零面）。**恰新建 source 一枚**：'
        'source-ws-t300-169——此诗 V018 立正文走卷页路（vol-raw 底本卷018），选本页此前从无源行，'
        '本迁移第一次立之（audit 断言恰一枚 poetry_source INSERT、回滚恰删此一枚；V082/V084/V085 '
        '同型第四枚——与 V083 零新建成两制）。有声件/↑回指/类目/拆题系整理者动作：非史料声明、'
        '不升格（V048）。',
    ),
    'bg-169-world': (
        '**「陰山」在通鑑是一整条防线（阴山线三句两窗口）**：「**虜遷之陰山。**」（武德八年·温彦博'
        '被突厥迁往阴山）→「**李靖破突厥頡利可汗於陰山。**」「**斥地自陰山北至大漠，露布以聞。**」'
        '（貞觀四年×2——阴山在唐初是北线军事地理的实指）。「陰山」全通鑑恰十恰七文件闭域（V015/V018 '
        '各段已册只对照）。**應龍城面已册**：通鑑「龍城」恰一处系哥舒翰在靑海的「應龍城」（tj-216，'
        '域 V078 在册——与诗中「龍城飛將」不同名面，只登不引）；「飛將」通鑑全零。**不连不断**：'
        '诗中「陰山」是乐府旧题意象还是贞观阴山前线，史部不裁决——净句四针通鑑/史部恰零；诗不考'
        '系年（零铸造不变量——窗口只立该段纪年）；兵事与诗为对照判决非史实因果。',
    ),
    'bg-169-person': (
        '**新史附传只剩一句干净针（貶龍標尉首引）**：新唐書卷203「===附 王昌齡===」——「昌齡，字'
        '少伯，江甯人。第進士，補秘書郎。又中宏辭，遷汜水尉。**不護細行，貶龍標尉。**以世亂還鄕-{里}-，'
        '爲刺史閭丘曉所殺。」——「貶龍標尉」句全史部恰一、域空，**首引**（域断言生成时钉死）。'
        '**册已近满**：旧史传三句（「王昌齡者，進士登第」「不護細行，屢見貶斥，卒」「昌齡為文緒微而'
        '思清，有集五卷」）与新史「昌齡工詩，緒密而思淸」全在 V016 册；「王昌齡之親，欲與誰養」在 '
        'V052 册；「同知名者王昌齡、崔顥，皆位不顯」在 V038 册——其余零入引只对照（与 V085「册已'
        '满」不同因成两制——V085 干净针已无，本次恰剩一句）。**貶龍標尉面与诗无直连线**——边塞诗'
        '作者与龙标贬谪的先后，两史不给系年，不连不断。**注面「出塞」十处全挂杜甫条目**（前出塞/後'
        '出塞/夢李白——仇注是杜集注，**他诗条目只登不挪**，V081 判例同型），不为本诗背书。KNOWN '
        '零如实记录第四十二例（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-169-scene': (1,), 'bg-169-city': (2,),
            'bg-169-world': (3,), 'bg-169-person': (4,)}
BG_AUDIENCE = {'bg-169-scene': 'PRIMARY', 'bg-169-city': 'JUNIOR',
               'bg-169-world': 'SENIOR', 'bg-169-person': 'JUNIOR'}
BG_TITLES = {
    'bg-169-scene': '眼前：三个字写进诗行里的校记',
    'bg-169-city': '这座城：一首诗的两个卷面',
    'bg-169-world': '这个天下：阴山线与已册的龙城',
    'bg-169-person': '这个人：新史附传与满册的两史',
}
CLAIMS = {
    'claim-bg-169-scene': ('FACT', 'LIKELY',
        '三面存原样入引：选本页 <poem> 两联行+**{{另|長征人|征夫尚}} 多字式校记入行第一枚**（114 处'
        '多字式 marker 全快照只档扫·本页恰一）、卷018 乐府面王昌齡块其一两行（与存储/json 逐字全同'
        '断言·V018 KNOWN 零重开）、存储面（=选本 json 两联）在册对照；异文式「征夫尚」快照全零断言；'
        '净句四针通鑑/史部恰零；正文第二引第三十四例零重开'),
    'claim-bg-169-city': ('FACT', 'LIKELY',
        '**一诗两卷两面第一枚**：乐府面 vol018 组标锚「== 橫吹曲辭·出塞 ==」恰 ×12（每诗人一枚——组标'
        '制）+王昌齡块其一两行入引/其二首句「白花垣上望京師」对照面；编年面 vol143 锚+转录指针各恰一'
        '（**转录指针面只登不引**——该卷源行未立）；其一文本两面各恰一（qts「秦時明月漢時關」恰二）；'
        '**V018 锚点语转写账第一枚**（在册语「==橫吹曲辭出塞==」快照零命中——只登不引不重开）；题面三面'
        '（json「出塞二首 一」全快照零面断言/title+section 拆题恰 10 闭域含本页/乐府标签面零面）；**恰'
        '新建 source 一枚 source-ws-t300-169**（V018 走 vol-raw 选本页无源——audit 恰一枚/回滚恰删一枚'
        '——V082/V084/V085 同型第四枚·与 V083 两制）；有声件/↑回指/类目闭域含本页（V048 不升格）'),
    'claim-bg-169-world': ('FACT', 'LIKELY',
        '阴山线三净句两窗口入册各恰一：武德八年「虜遷之陰山。」→貞觀四年「李靖破突厥頡利可汗於陰山。」'
        '「斥地自陰山北至大漠，露布以聞。」（两窗口断言）；「陰山」全通鑑恰十恰七文件闭域（V015/V018 段'
        '已册只对照）；**應龍城面已册**（通鑑「龍城」恰一 tj-216 域 V078——不同名面只登不引）；「飛將」'
        '通鑑全零；净句四针通鑑/史部恰零；窗口只立该段纪年零铸造；对照判决非史实因果'),
    'claim-bg-169-person': ('FACT', 'LIKELY',
        '新唐書卷203附王昌齡「不護細行，貶龍標尉。」全史部恰一域空**首引**（域断言生成时钉死）；'
        '**册已近满**：旧史三句+新史「緒密而思淸」域 V016、「王昌齡之親，欲與誰養」域 V052、'
        '「同知名者王昌齡」域 V038——零入引只对照（与 V085「册已满」不同因成两制——恰剩一句干净针）；'
        '貶龍標尉面与诗无直连线不连不断；**注面「出塞」十处全挂杜甫条目只登不挪**（V081 判例同型）；'
        'KNOWN 零如实记录第四十二例'),
}
CITATIONS = [
    ('claim-bg-169-scene', 'source-ws-t300-169',
     '选本页 <poem> 两联行存原样（**{{另|長征人|征夫尚}} 多字式校记入行第一枚**——恰一/114 处多字式'
     'marker 全快照只档扫/拆记取正式=存储逐字断言/异文式「征夫尚」快照全零断言；校记只登记不裁决；'
     '此页 V086 第一次立源——恰新建一枚）',
     WS_POEM),
    ('claim-bg-169-scene', 'source-quantangshi-18',
     '卷018 乐府面王昌齡块其一两行存原样（与存储/json 逐字全同断言·V018 KNOWN 零重开；组标锚 ×12/'
     'V018 转写锚语快照零命中断言在生成段——锚本身不引；其二首句「白花垣上望京師」对照面同块）',
     join(VOL_LINE1, VOL_LINE2)),
    ('claim-bg-169-city', 'source-ws-t300-169',
     'header title+section 拆题两行（「| section  = 一」恰 10 闭域含本页）；notes 行 **↑ 跨卷回指第一枚**'
     '（整行域空；notes 含↑页恰 146 只档扫）；有声件 {{Spoken Wikisource}}（4 页闭域含本页）；类目四行'
     '（七言絕句 42/邊塞詩 13/有声文献 2 闭域含本页——整理者动作不升格 V048）',
     join(WS_HDR, WS_NOTES, WS_AUDIO, WS_CAT)),
    ('claim-bg-169-world', 'source-zizhi-tongjian-events',
     '阴山线三净句两窗口（武德八年/貞觀四年×2——各恰一窗口断言；「陰山」恰十恰七文件闭域 V015/V018 段'
     '已册只对照；應龍城面 tj-216 域 V078 已册零入引——不同名面只登；「飛將」全零；净句四针恰零；'
     '对照判决非史实因果）',
     join(TJ_WD8, TJ_ZG4A, TJ_ZG4B)),
    ('claim-bg-169-person', 'source-xintangshu-wenyi',
     '新唐書卷203「===附 王昌齡===」附传「不護細行，貶龍標尉。」句（全史部恰一·域空·**首引**；'
     '同传其余句在册满册零入引——域 V016/V038/V052 只对照；「-{}-」系录入本繁简转换标记、引文原样'
     '保留——V016 判例同型；注源复用零新建）',
     XTS_LONGBIAO),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 67 首·七绝四句 **1/1/1/1 每层一句**——七绝形制首枚）；'
                 '史实句均有逐字引证；系年第六十一次判决（不考本诗系年——通鑑两窗口只立该段纪年；'
                 '零铸造不变量）；**恰新建 source 一枚**（source-ws-t300-169——V018 走 vol-raw 选本页'
                 '此前无源；audit 断言 INSERT 恰一枚/回滚恰删一枚；V082/V084/V085 同型第四枚·与 V083 '
                 '零新建成两制）；**多字式校记入行第一枚**（选本页「{{另|長征人|征夫尚}}」三字式对三字式'
                 '——拆记取正式=存储=卷面逐字全同断言·异文式「征夫尚」快照全零·与 V085 单字式六处成'
                 '两式·只登记不裁决）；**一诗两卷两面第一枚**（乐府面 vol018 组标锚 ×12/王昌齡块其一入引'
                 '其二对照面+编年面 vol143 转录指针面只登不引——其一文本两面各恰一）+**V018 锚点语转写账'
                 '第一枚**（在册锚语「==橫吹曲辭出塞==」快照零命中·只登不引不重开）+题面三面（json「出塞'
                 '二首 一」零面断言/title+section 恰 10 闭域含本页/乐府标签面零面）；ws 页面形制两第一枚'
                 '（**↑ 跨卷回指第一枚** notes 整行域空·notes 含↑页恰 146 只档扫/**有声页面件第一枚** 4 页'
                 '闭域·有声文献 2 页闭域——只登不升格 V048；类目 邊塞詩 13/七言絕句 42 含本页）；阴山线'
                 '三净句两窗口（武德八年/貞觀四年×2）恰十恰七文件闭域+**應龍城面已册**（通鑑「龍城」恰一 '
                 'tj-216 域 V078——不同名面只登不引）+「飛將」全零；新史「貶龍標尉」**首引**（全史部恰一'
                 '域空——与 V085「册已满」不同因成两制）+两史其余满册零入引（域 V016/V038/V052 只对照）；'
                 '注面「出塞」十处全挂杜甫条目只登不挪（V081 判例）；正文第二引第三十四例零重开；KNOWN 零'
                 '如实记录第四十二例（audit 反向断言）；判例关键语零入引文。' for k in BG}


DESC_EN = 'Wang Changling\'s "Setting Out Beyond the Frontier (I)" (work-t300-169) background layers (stage-D poem 67; seven-character quatrain, four lines, 1/1/1/1 one line per layer — first quatrain shape). Dating verdict sixty-first, still zero minting: the two Tongjian windows only date their own passages. NEW SOURCE, exactly one: source-ws-t300-169 (V018 established the text through volume vol018, vol-raw; the anthology page never had a source row) — fourth of its kind with V082/V084/V085, paired against V083\'s zero into two regimes. MULTI-CHARACTER COLLATION-INSIDE-THE-LINE, first of its kind: the stored face (= selection-json) and volume vol018 read 長征人, while the anthology page embeds the three-character reading {{另|長征人|征夫尚}} directly inside the line — every prior inline collation in this ledger (V085\'s six) was single-character; the variant reading 征夫尚 has zero face across the whole snapshot. Stripping the marker to its primary form reproduces the stored text byte-for-byte (asserted). Registered, never adjudicated. ONE-POEM-TWO-VOLUMES, first form: the lyric-verse face vol018 carries the repeated group-label anchor == 橫吹曲辭·出塞 == exactly 12 times (one per poet of the tune — a group label, not a poet anchor; Wang\'s block holds both poems), while the chronological face vol143 is a transclusion page whose pointer {{:出塞 (秦時明月漢時關)}} never repeats the text (its volume source row was never established — ledgered, never quoted). Poem I\'s text appears exactly once on each face (qts 秦時明月漢時關 exactly two). V018 ANCHOR-TRANSCRIPTION LEDGER, first of its kind: V018\'s on-record anchor wording "==橫吹曲辭出塞==" (no spaces, no middle dot) is a transcription with zero hits in the snapshot — ledgered, never quoted or reopened. Title faces three-way: selection-json 「出塞二首 一」 zero face (asserted); ws header title+section field-split (「| section  = 一」 closed set 10); the tune-label face 「橫吹曲辭 出塞 一」 belongs to another unregistered work, zero face. WS PAGE-LEVEL FIRSTS, two: notes line with an up-arrow cross-volume back-link (first instance; the full line is domain-empty; notes-with-arrow pages exactly 146 ledger-scan only); an audio-page widget {{Spoken Wikisource|...}} (first instance; 4-page closed set; Category:有声文献 exactly 2 — ledgered, never upgraded). WORLD: the Yinshan line enters through three clean Tongjian sentences in two windows (Wude 8 "虜遷之陰山" → Zhenguan 4 "李靖破突厥頡利可汗於陰山" + "斥地自陰山北至大漠"), with 陰山 exactly ten across seven volumes; the Dragon-City face is already on the books (Tongjian 龍城 exactly once, tj-216, the Ying-Long city — a different name-face from the poem\'s 龍城飛將, domain V078, ledgered not quoted); 飛將 zero in the Tongjian. PERSON: the Xintangshu attached biography leaves exactly one clean needle — 不護細行，貶龍標尉 (file-wide exactly one, domain empty, FIRST citation); the rest of both dynastic histories is nearly full (JTS three sentences + XTS 緒密而思淸 in V016; 欲與誰養 in V052; 同知名者 in V038 — zero quoted, contrast only — a different reason from V085\'s fully-full ledger: this time exactly one clean needle remained). The demotion-to-Longbiao face has no direct connection to the poem — neither linking nor denying. Commentary "出塞" ×10 all hang under Du Fu\'s entries (Bao Qinzhi/Hu Yinglin on Du\'s 前出塞/後出塞/夢李白 — other-poem entries ledgered not relocated, V081 precedent). KNOWN zero honestly recorded (forty-second instance); body use-ceiling thirty-fourth instance.'


def build():
    L = []
    A = L.append
    A("""-- V086：王昌齡《出塞二首 一》(work-t300-169) 四层背景（阶段 D 第 67 首·多字式校记与一诗两卷）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014、V015、V016、V017、V018、V020–V027、V031、V032、V033、V035、V038、
--       V039、V042、V047、V048、V049、V052、V053、V055–V085 已执行
--       （work-t300-169 与其 text-work-t300-169-ws 四行（version_code=vol-raw——V018 立此诗正文
--       走卷页路：底本 全唐詩/卷018——乐府合卷，组标锚「== 橫吹曲辭·出塞 ==」恰 ×12（每诗人一枚）；
--       存储四行=选本 json 两联=卷面乐府面两行逐字全同（生成断言）；
--       claim-t300-169-text 之 KNOWN 句读式「秦時明月漢時關，……不教胡馬度陰山。」在册零重开不碰；
--       source-quantangshi-18（V018 立——本迁移再复用零新建）、
--       source-zizhi-tongjian-events（V014/V015 立）、source-xintangshu-wenyi（V016 立）
--       是既有行；**本迁移恰新建一枚 source：source-ws-t300-169**（《唐詩三百首》选本页源——
--       audit 断言本文件恰一枚 poetry_source INSERT、回滚恰删此一枚）；
--       person-tang-wang-changling 挂 PENDING 署名；判例在册句（V018 句读式与锚点语、V016/V031/V038/
--       V052 两史王昌齡传诸句、V078 應龍城句、V015/V018 阴山各段句——只对照不重开）。
--
-- 数据源（可复现）：emit_v086.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/出塞__秦時明月漢時關_.txt（恰名页存在——出塞双页之一；<poem> 两联行+一处
--   {{另|長征人|征夫尚}} 多字式校记入行（本页恰一断言；114 处多字式 marker 全快照只档扫；
--   拆记取正式=存储/json 逐字断言；异文式「征夫尚」快照全零断言）；header title+section 拆题；
--   notes 行 ↑ 跨卷回指第一枚（整行域空；notes 含↑页恰 146 只档扫）；有声件
--   {{Spoken Wikisource}}（4 页闭域含本页）；类目唐詩+七言絕句+邊塞詩+有声文献（闭域含本页））；
--   全唐詩快照卷018（乐府面组标锚 ×12 断言+王昌齡块其一两行=选本 json 逐字断言+其二首句对照面
--   各恰一）+卷143（编年面转录指针恰一断言——源行未立只登不引）、选本 json（第 169 首——题面
--   「出塞二首 一」全快照零面断言）、V018 存储面重建三面账断言、fetch.log（卷018 9340/卷143 2726
--   chars 在册凭证只断言不入引）、通鑑卷191/193（阴山线三净句逐字入引+两窗口断言 武德八年/貞觀四年）
--   +通鑑 75 卷负证（净句四针全零；陰山恰十恰七文件；龍城恰一 tj-216 應龍城面已册；飛將全零）+
--   全唐詩负证（异文式全零；两面各恰一）+史部负证（貶龍標尉恰一域空首引；在册满册句计数不变）+
--   既有迁移引文域逐句查重——在册零重开、新源未立/复用源在册前提全部生成时断言。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（(claim,source) 主键每对恰一行）+
--   4 background_line（七绝四句 **1/1/1/1 每层一句**：scene→1 city→2 world→3 person→4，
--   绑 text-work-t300-169-ws 的 4 行）+ 恰新建 source 一枚（source-ws-t300-169）+
--   不碰 poetry_text_line。
-- 不做：**不新建除 ws-t300-169 外的任何 source**（audit 断言恰一枚、回滚恰删此一枚）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「校记三个字写在行里，诗有两个卷面，锚点语是转写」）：
--   * **多字式校记（{{另|長征人|征夫尚}}）只登记不裁决**：正异两式并列于选本页一行内，拆记取
--     正式恰=存储=卷面（断言）；不排除编者另有所据本；异文式只在选本页 markup 有面（快照全零
--     断言）；
--   * **一诗两卷两面只登不拆**：乐府面组标制与编年面转录指针制是两制体例——转录指针面只登不引
--     （vol143 源行未立）；其二首句「白花垣上望京師」只作同块对照面入引，不立本迁移正文之外的断言；
--   * **V018 锚点语「==橫吹曲辭出塞==」是转写**（快照零命中——V018 锚点语转写账第一枚）——
--     在册 [V018] 零重开，本迁移引其诗行不引锚本身；
--   * 本诗不考系年：通鑑两窗口只立该段纪年——**不主张本诗作于任何年**（零铸造不变量）；
--   * 诗中「陰山」是乐府旧题意象还是贞观阴山前线，史部不裁决——**不连不断**；
--   * **應龍城面（tj-216「謂之應龍城」）域 V078 已册**——与诗中「龍城飛將」不同名面，零入引只对照；
--   * 兵事与诗为对照判决非史实因果——诗不因通鑑作，通鑑不因此诗存此段；
--   * 两史王昌齡传**册已近满**（V016/V038/V052 诸句在册）——本迁移只首引「貶龍標尉」一句；
--   * 注面「出塞」十处全挂杜甫前出塞/後出塞/夢李白条目（仇注是杜集注）——**他诗条目只登不挪**
--     （V081 判例同型），不为本诗背书；
--   * notes-75% 串他页在册（V055–V077）——本页整行是另一面（含 ↑ 跨卷回指），只登记；
--     页名消歧/拆题/类目/有声件/导航模板系整理者动作：非史料声明、不升格，V048 判例；
--   * 「通鉴无名/净句全零」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第四十二例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014–V018/V020–V027/V031/V032/V033/V035/V038/V039/V042/V047–V049/V052/V053/
--     V055–V085 已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 85，不含 86
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-169-%';             -- 空
--   SELECT id FROM poetry_source WHERE id = 'source-ws-t300-169';       -- 空（本迁移新建）
--   SELECT id FROM poetry_source WHERE id IN ('source-quantangshi-18',
--     'source-zizhi-tongjian-events','source-xintangshu-wenyi');        -- 恰三行（全既有）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-169-ws';  -- 恰 4
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-169-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-169';                                  -- 4（1/1/1/1）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-169-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id = 'source-ws-t300-169'; -- 1
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-169'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-169';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-169-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V086_rollback.sql（按 id 全枚举删除；source 恰删 source-ws-t300-169 一枚——
--   本迁移新建（恰一枚，审计断言）；quantangshi-18 系 V018 所立、tongjian/xintangshu-wenyi
--   各系他迁移所立——绝不删；work-t300-169 本体与其 text_line 4 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. 新建选本页源一枚（source-ws-t300-169——此诗选本页第一次立源） ----------')
    src = [{'id': 'source-ws-t300-169',
            'title': '维基文库《唐詩三百首》页面：出塞二首·一（页名首句消歧形）',
            'author': None, 'edition': '维基文库《唐詩三百首》录入本',
            'url': 'https://zh.wikisource.org/wiki/' + PAGE,
            'rights_note': '维基文库录入本，公有领域古籍。本行由 emit_v086.py 对 /tmp/src-dl 快照逐字定位。此诗 V018 立正文用的是《御定全唐詩》卷018（source-quantangshi-18，version_code vol-raw，组标锚「== 橫吹曲辭·出塞 ==」恰 ×12）——三面账：存储面（=选本 json）与卷面逐字全同（長征人面），选本页一行嵌一处 {{另|長征人|征夫尚}} 多字式校记并列正异两式（拆记取正式=存储逐字断言——多字式校记入行第一枚，只登记不裁决）。header 两字段拆题（title+section=一）、页名取首句消歧、notes 自报 75% 并 ↑ 回指全唐詩/卷143——整理者动作只登记。核验状态保持 PENDING。',
            'verification_status': 'PENDING', 'source_kind': 'ANTHOLOGY_PAGE',
            'reliability': 'MEDIUM'}]
    A(guard('poetry_source',
            ['id', 'title', 'author', 'edition', 'url', 'rights_note',
             'verification_status', 'source_kind', 'reliability'],
            src, 'x.id = t.id'))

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
            background_rows(BG, 'work-t300-169',
                            {'bg-169-scene': 'SCENE', 'bg-169-city': 'CITY',
                             'bg-169-world': 'WORLD', 'bg-169-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文 ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（七绝四句 1/1/1/1：scene→1 city→2 world→3 person→4） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-169-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(86, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        86, BG, CLAIMS, ['source-ws-t300-169'],
        ['-- V086 精确回滚：只删 V086 插入的行（id 全枚举）。source 恰删新建一枚——',
         '-- source-ws-t300-169（本迁移所立，恰一枚，审计断言）；quantangshi-18 系 V018 所立、',
         '-- tongjian/xintangshu-wenyi 各系他迁移所立——绝不删；',
         '-- work-t300-169 本体与其 text_line 4 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V086',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '秦時明月漢時關，……不教胡馬度陰山。', ['V018']),
        ('本诗底本卷页源已立(V018 立——再复用前提)', 'source-quantangshi-18', None),
        ('通鉴事件源已立(V014/V015——复用前提)', 'source-zizhi-tongjian-events', None),
        ('新唐書文苑源已立(V016 立——复用前提)', 'source-xintangshu-wenyi', None),
        ('两史王昌齡传在册语(V016——满册零入引对照前提)', '王昌齡者，進士登第，補秘書省，校書郎。', ['V016']),
        ('两史王昌齡传在册语(V052——满册零入引对照前提)', '王昌齡之親，欲與誰養', ['V052']),
        ('两史王昌齡传在册语(V038——满册零入引对照前提)', '同知名者王昌齡、崔顥，皆位不顯', ['V038']),
        ('75% notes 串他页在册(V055–V077——整行另面只登前提)', '{{Textquality|75%}}', None),
        ('本迁移 content id 未立前提', 'bg-169-scene', [])):
    _mode = 'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('选本页 poem 两联行(多字式校记入行第一枚)', WS_POEM),
        ('header title+section 两行(拆题两式之一)', WS_HDR),
        ('notes ↑跨卷回指整行(第一枚)', WS_NOTES),
        ('有声件 Spoken Wikisource 行(第一枚)', WS_AUDIO),
        ('类目四行(七言絕句/邊塞詩/有声文献)', WS_CAT),
        ('卷018 乐府面王昌齡块其一两行(長征人面)', VOL_LINE1),
        ('卷018 乐府面王昌齡块其二首句(对照面)', VOL_LINE2),
        ('通鑑武德8 虜遷之陰山段', TJ_WD8),
        ('通鑑貞觀4 李靖破頡利於陰山段', TJ_ZG4A),
        ('通鑑貞觀4 斥地陰山大漠段', TJ_ZG4B),
        ('新唐書203附王昌齡貶龍標尉句(首引)', XTS_LONGBIAO)):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_HDR, WS_NOTES, WS_AUDIO, WS_CAT,
              VOL_LINE1, VOL_LINE2, TJ_WD8, TJ_ZG4A, TJ_ZG4B, XTS_LONGBIAO]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：三面要素各入其源引文；拆记=存储（生成段断言）；卷面引文不得含校记 markup
    ws_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-169-scene' and s == 'source-ws-t300-169')
    v_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-169-scene' and s == 'source-quantangshi-18')
    for tok in ('{{另|長征人|征夫尚}}', '秦時明月漢時關', '不教胡馬度陰山'):
        if tok not in ws_s:
            bad.append(f'选本面要素「{tok[:14]}…」未入 SCENE 选本引文（多字式校记入行硬卡）')
    for tok in ('秦時明月漢時關，萬里長征人未還。', '但使龍城飛將在，不教胡馬度陰山。', '白花垣上望京師'):
        if tok not in v_s:
            bad.append(f'卷页面要素「{tok[:14]}…」未入 SCENE 卷页引文（与存储逐字全同硬卡+其二对照面）')
    for tok in ('{{另|', '征夫尚'):
        if tok in v_s:
            bad.append(f'校记面要素「{tok}」混入卷页引文——各面各从其录硬断言失效')
    if '秦時明月漢時關，……不教胡馬度陰山。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样面，句读式不重开')
    if '==橫吹曲辭出塞==' in cited or '== 橫吹曲辭·出塞 ==' in cited:
        bad.append('V018 在册锚点语/快照组标锚重开了——组标结构只对照不入引')
    # CITY：拆题/notes ↑/有声件/类目件入引；不升格声明入 locator
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-169-city' and s == 'source-ws-t300-169')
    for tok in ('| section  = 一', '↑ [[全唐詩/卷143#出塞二首|全唐詩·卷143]]',
                '{{Spoken Wikisource|Zh-出塞(秦时明月汉时关)(王昌龄).ogg|2020年|9月11日|普通话}}',
                '[[Category:邊塞詩]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（闭域判决硬卡）')
    _c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-169-city' and s == 'source-ws-t300-169')
    if '不升格' not in _c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    # WORLD：三枚入引；窗口声明入 locator；在册面/陷阱面零入引
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-169-world' and s == 'source-zizhi-tongjian-events')
    for tok in ('虜遷之陰山。', '李靖破突厥頡利可汗於陰山。', '斥地自陰山北至大漠，露布以聞。'):
        if tok not in w_ex:
            bad.append(f'WORLD 通鉴引文缺要素「{tok[:14]}」（阴山线三句硬卡）')
    for tok in ('應龍城', '謂之應龍城', '哥舒翰'):
        if tok in cited:
            bad.append(f'已册應龍城面「{tok}」混入本迁移引文（零入引硬断言失效）')
    w_loc = next(loc for c, src, loc, _ in CITATIONS if c == 'claim-bg-169-world' and src == 'source-zizhi-tongjian-events')
    for tok in ('武德八年', '貞觀四年'):
        if tok not in w_loc:
            bad.append(f'WORLD locator 须点出{tok}窗口')
    # PERSON：貶龍標尉句入引；满册对照面零入引
    p_x = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-169-person' and s == 'source-xintangshu-wenyi')
    for tok in ('不護細行，貶龍標尉。',):
        if tok not in p_x:
            bad.append(f'PERSON 新史要素「{tok}」未入引文（首引硬卡）')
    for tok in ('進士登第，補秘書省，校書郎', '昌齡為文緒微而思清', '王昌齡之親，欲與誰養',
                '同知名者王昌齡', '緒密而思淸'):
        if tok in cited:
            bad.append(f'满册对照面「{tok[:12]}…」混入本迁移引文（零入引硬断言失效）')
    _px_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-169-person' and s == 'source-xintangshu-wenyi')
    if '首引' not in _px_loc:
        bad.append('PERSON locator 须含「首引」声明（域空恰一断言在生成段）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '秦時明月漢時關，……不教胡馬度陰山。', '==橫吹曲辭出塞==', '== 橫吹曲辭·出塞 ==',
        '王昌齡者，進士登第，補秘書省，校書郎。', '不護細行，屢見貶斥，卒。',
        '昌齡為文緒微而思清，有集五卷。', '昌齡工詩，緒密而思淸',
        '王昌齡之親，欲與誰養', '同知名者王昌齡、崔顥，皆位不顯',
        '以世亂還鄕-{里}-，爲刺史閭丘曉所殺。',
        '死別已吞聲，……無使蛟龍得。', '==夢李白二首==',
        '永王謀亂，兵敗，白坐長流夜郎。', '有詔長流夜郎。會赦，還尋陽',
        '代宗立，以左拾遺召，而白已卒', '田令孜帥神策兵五百奉帝自金光門出',
        '此道昔歸順，……駐馬望千門。', '==因許八奉寄江甯旻上人==',
        '遠送從此別，……寂寞養殘生。', '| notes    = {{Textquality|50%}}{{唐詩三百首}}',
        '==[[野望 (杜甫)|野望]]==', '==[[客至（喜崔明府相過）]]==',
        '戍鼓斷人行，……況乃未休兵。', '| author   = 杜甫', 'header author=杜甫',
        '嚴武鎮成都，奏為節度', '會嚴武節度劍南東、西川，往依焉。',
        '武與甫世舊，待遇甚隆', '近鄉情更怯', '時所在寇奪', '甫家寓鄜'), bad)
    check_shape(BG_LINES, {'bg-169-scene': (1,), 'bg-169-city': (2,),
                           'bg-169-world': (3,), 'bg-169-person': (4,)}, bad)
    check_bgline_count(sql, 'text-work-t300-169-ws', 4, bad)
    # 恰新建 source 一枚（正反断言；三复用源零删除）
    check_sources(sql, rb, ['source-ws-t300-169'],
                  ('source-quantangshi-18', 'source-zizhi-tongjian-events',
                   'source-xintangshu-wenyi'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-169',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '多字式校记入行第一枚',      # SCENE
        '只登记不裁决',              # SCENE
        '正文第二引第三十四例',      # SCENE
        '一诗两卷两面第一枚',        # CITY
        'V018 锚点语转写账第一枚',   # CITY
        '恰新建 source 一枚',        # CITY
        '不升格',                    # CITY V048
        '阴山线',                    # WORLD
        '應龍城面已册',              # WORLD
        '对照判决非史实因果',        # WORLD
        '貶龍標尉首引',              # PERSON（claim 面）
        '只登不挪',                  # PERSON V081 判例同型
        '不连不断',                  # PERSON/世界
        '册已近满',                  # PERSON 两史近满
        'KNOWN 零如实记录第四十二例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 86, bad)
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-sql', required=True)
    ap.add_argument('--out-rollback', required=True)
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()
    sql = build()
    rb = build_rollback()
    bad = audit(sql)
    if bad:
        print('AUDIT FAIL:')
        for b in bad:
            print(' -', b)
        raise SystemExit(1)
    if args.dry_run:
        print(f'dry-run: sql {len(sql)} B, rollback {len(rb)} B — 引文 11 切片逐字过审且全部进引文；'
              f'V018 存储四行=选本 json 两联逐字断言+卷018 乐府面王昌齡块其一两行=json 两联逐字全同'
              f'断言（V018 KNOWN 面三面对齐）+选本页拆记取正式=存储逐字断言+{{{{另|長征人|征夫尚}}}}'
              f'恰一断言+异文式「征夫尚」快照全零断言（**多字式校记入行第一枚**——与 V085 单字式六处'
              f'成两式）+组标锚恰 ×12 断言（**组标制**）+V018 转写锚语快照零命中断言（**V018 锚点语'
              f'转写账第一枚**）+json 题面「出塞二首 一」全快照零面断言+两面各恰一断言（**一诗两卷两面'
              f'第一枚**）；三处年标题窗口断言（武德八年/貞觀四年×2）；负证机器复查五层（通鉴净句四针全零'
              f'+陰山恰十恰七文件+龍城恰一 tj-216 應龍城面已册+飛將全零+全唐詩异文式全零与两面各恰一'
              f'+史部貶龍標尉恰一域空首引与在册满册句计数不变+ws320 有声件 4 页/有声文献 2 页/邊塞詩 13'
              f'/七言絕句 42/notes 含↑ 146/section=一 恰 10/出塞页名恰双页/author=王昌齡 恰 8 闭域含本页'
              f'+裸 poem 制断言+fetch 018/143 在册行断言，快照变动即中止）；前提全库查重硬卡九件（V018 '
              f'句读式/quantangshi-18 域 [V018]/tongjian/xintangshu-wenyi 复用在册/两史三句域 [V016]/'
              f'[V052]/[V038]/75% 串在册/bg-169-scene 未立）+十一首引句零域断言；SCENE 三面要素入引+校记'
              f'面零串入卷页引文硬断言+V018 句读式与两组锚语零入引断言；CITY 四形制件入引+不升格声明入 '
              f'locator；WORLD 三要素入引+應龍城面零入引硬断言+两窗口声明入 locator；PERSON 首引句入引+'
              f'满册对照面零入引硬断言+首引声明入 locator；判例只引不重开断言（含 V018/V016/V031/V038/'
              f'V052/V073/V081–V085 诸句在内）；七绝四句 1/1/1/1 形制断言（七绝形制首枚）；零 KNOWN 反向'
              f'断言；**恰新建 source 正反断言（INSERT 恰一枚/回滚恰删此一枚）+三既有源零删除断言**；'
              f'幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
