#!/usr/bin/env python3
"""阶段 D 第 62 首：生成 V081——杜甫《客至》(work-t300-214, V018 已立) 四层背景。

**恰新建 source 一枚：source-ws-t300-214**——《唐詩三百首》选本页源（此诗第一次有选本页源：
V018 立此诗正文走**卷页路**（version_code=vol-fold，底本 全唐詩/卷226，锚 ==客至（喜崔明府相過）==））；
source-quantangshi-226（V018 立——第二次复用）、source-zizhi-tongjian-events（V014/V015）、
source-jiutangshu-dufu（V010 立/V011 核验）、source-xintangshu-wenyi（V016）、
source-dushi-xiangzhu-05（《杜詩詳註》卷五——复用）全部既有。

**异文三面见证第一枚·存储面即选本 json 面（与 V080 卷页定読恰成对）**：此诗存三面——
存储面（V018 八行=选本 json 四分句拆八）作「羣鷗」「爲君」「盤餐」「餘**桮**」；
御定卷页面（vol226 三物理行）作「羣鷗」「爲君」「盤餐」「餘**杯**」——与存储面差恰一处
（存储之 桮 卷页无有：卷226 全卷 桮 恰零——**存储面即选本 json 面·选本 json 定読第一枚**，
V018 版本行自注「存选本原样」在册）；选本 wiki 页面作「群鷗」「為君」「盤**飧**」「餘杯」——
与存储差恰四处（羣/群、爲/為、餐/飧、桮/杯），与卷页差恰三处。**V018 折叠账只列 桮/杯——
盤飧/盤餐 之差不在其账**（不重开 V018 text 判定——KNOWN 在册零触碰，只登三面差异）。
选本页零 {{另}}/{{*}} 标记（全页机器断言）。锚点原面「==[[客至（喜崔明府相過）]]==」
带链带括号恰一入引——V018 登记语「==客至喜崔明府相過==」（括号脱落形）在册零重开，
原面与登记语之形差只登不判。

WORLD：「喜崔明府相過」的「明府」在通鑑恰两处——周興「周明府可去矣」（永昌元年窗口）、
吐蕃呼瓜州县令「明府既不降」（開元十五年窗口）——同字两界第二十六形态：尊称在史书
落在两位县令身上，在诗题落在崔姓县令身上；「明府本謂太守唐直屬縣令矣」（杜詩詳註卷四
九日楊奉先㑹白水崔明府注——首入册，只登称谓账不考崔明府何人）。剑南兵乱两枚入引：
「癸巳，劍南兵馬使徐知道反，以兵守要害，拒嚴武，武不得進」+「己未，徐知道為其將李忠勇所殺，
劍南悉平」（寶應元年（壬寅，七六二）窗口双断言；通鑑「嚴武」恰九处 220/222/223/224 闭域档扫；
诗面语 舍南/花徑/蓬門/盤飧/舊醅/鄰翁/崔明府 通鑑全零；「喜崔」通鑑恰一处（tj-192 崔仁師——
只计数不入引）。

PERSON：两唐书杜甫传未引段首入册——旧唐書「甫性褊躁無器度，恃恩放恣，甞慿醉登武之牀
瞪視武曰：「嚴挺之乃有此兒！」」+「甫於成都浣花里種竹植樹，結廬枕江，縱酒嘯詠，與田夫野老
相狎」（褊躁/登床/浣花/田夫野老/傲誕 各全史部快照恰一——首入册；严武奏段 V016/V022/V023/
V024 在册零重开——本迁移不引）；新唐書杜甫赞「至甫，渾涵汪茫…沾丐後人多矣」+「故元稹謂：
「詩人以來，未有如子美者。」」（各恰一——首入册）。醉登武床与隔篱呼翁同册对照——
**对照非主张**；KNOWN 零第卅七例；正文第二引第二十九例（V018 句读式「舍南舍北皆春水，
……隔籬呼取盡餘桮。」一引在先零重开硬断言）。八句七律 shape **2/2/2/2**（V033 判例顺次）。

用法: python3 -I emit_v081.py --out-sql <path> --out-rollback <path> [--dry-run]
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
    check_sources, check_widths, check_zero_known, content_rows, guard, join,
    need, rollback_sql, slice_between, sql_s, version_row, window)

LEDGER = pathlib.Path(HERE.parent / 'corpus' / 'snapshot-ledger-2026-12-03.json')
_e = json.loads(LEDGER.read_text(encoding='utf-8'))['expect']
SNAP = Snap(expect_ws=_e['ws'], expect_qts=_e['qts'], expect_tj=_e['tj'])   # 320/118/75——12-03 新账
WS = SNAP.ws['客至.txt']
V226 = SNAP.qts['vol226.txt']
TJ204 = SNAP.tj['tj-204.txt']
TJ213 = SNAP.tj['tj-213.txt']
TJ222 = SNAP.tj['tj-222.txt']
JTS = SNAP.hist['jts-卷190下.txt']
XTS = SNAP.hist['xts-卷201.txt']
QSS4 = SNAP.hist['qss-卷04.txt']
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')

# ---------- 切片（唯一锚点，逐字节；页内恰一机器断言在 slice_between） ----------
WS_POEM_A = slice_between(WS, '舍南舍北皆春水，\n但見群鷗日日來。', '但見群鷗日日來。',
                          'ws 选本页 poem 物理行1..2存原样(群——选本字形面)')
WS_POEM_B = slice_between(WS, '花徑不曾緣客掃，\n蓬門今始為君開。', '蓬門今始為君開。',
                          'ws 选本页 poem 物理行3..4存原样(為——选本字形面)')
WS_POEM_C = slice_between(WS, '盤飧市遠無兼味，\n樽酒家貧只舊醅。', '樽酒家貧只舊醅。',
                          'ws 选本页 poem 物理行5..6存原样(飧——选本用字面)')
WS_POEM_D = slice_between(WS, '肯與鄰翁相對飲，\n隔籬呼取盡餘杯。', '隔籬呼取盡餘杯。',
                          'ws 选本页 poem 物理行7..8存原样(杯——与卷页同、与存储面桮异)')
WS_HATNOTE = slice_between(WS, '{{Other uses|客至 (宦儒章)|other=宦儒章詩}}', 'other=宦儒章詩}}',
                           'ws 页首消歧帽(宦儒章同名诗——{{Other uses 18 页闭域含本页——首引)')
WS_VH1 = slice_between(WS, '{{VH1|客至}}', '{{VH1|客至}}', 'ws VH1 标题壳({{VH1| 24 页闭域含本页)')
WS_VTEXT5 = slice_between(WS, '{{Vtext|盤飧市遠無兼味}}', '{{Vtext|盤飧市遠無兼味}}',
                          'ws Vtext 裸行5(飧面——双转录裸/句读分工在册系列)')
WS_VTEXT8 = slice_between(WS, '{{Vtext|隔籬呼取盡餘杯}}', '{{Vtext|隔籬呼取盡餘杯}}',
                          'ws Vtext 裸行8(杯面)')
WS_NOTES = slice_between(WS, '| notes    = {{唐詩三百首}}\n}}', '\n}}',
                         'ws notes 仅挂三百首无评级(无 Textquality——无评级页 37 页闭域含本页——首引)')
WS_CAT = slice_between(WS, '[[Category:杜甫]]\n[[Category:唐诗]]\n[[Category:七言律詩]]',
                       '[[Category:七言律詩]]',
                       'ws 页尾类目三行(简体唐诗 34/七律 38/杜甫 7 闭域均含本页——整理者动作不升格 V048)')
VOL_A = slice_between(V226, '舍南舍北皆春水，但見羣鷗日日來。花徑不曾緣客掃，',
                      '花徑不曾緣客掃，', '卷226 poem 物理行1存原样(羣——御定面)')
VOL_B = slice_between(V226, '蓬門今始爲君開。盤餐市遠無兼味，樽酒家貧只舊醅。',
                      '樽酒家貧只舊醅。', '卷226 poem 物理行2存原样(爲+餐——御定面)')
VOL_C = slice_between(V226, '肯與鄰翁相對飲，隔籬呼取盡餘杯。',
                      '肯與鄰翁相對飲，隔籬呼取盡餘杯。', '卷226 poem 物理行3存原样(杯——与存储面桮差恰此一字)')
VOL_ANCHOR = slice_between(V226, '==[[客至（喜崔明府相過）]]==', '==[[客至（喜崔明府相過）]]==',
                           '卷226 条目锚原面(带链带括号恰一——V018 登记语括号脱落形在册零重开，本迁移引原面)')
JTS_BIAOZAO = slice_between(JTS, '甫性褊躁無器度，恃恩放恣，甞慿醉登武之牀瞪視武曰：「嚴挺之乃有此兒！」武雖急暴，不以為忤。',
                            '不以為忤。', '旧唐書杜甫传·褊躁登床段(褊躁/登武之牀/嚴挺之兒各全史部恰一——首入册)')
JTS_CAO = slice_between(JTS, '甫於成都浣花里種竹植樹，結廬枕江，縱酒嘯詠，與田夫野老相狎，蕩無拘檢，嚴武過之，有時不冠，其傲誕如此。',
                        '其傲誕如此。', '旧唐書杜甫传·浣花里草堂段(浣花恰一/田夫野老恰一——首入册——客至的草堂在传里)')
XTS_BED = slice_between(XTS, '而性褊躁傲誕，嘗醉登武床，瞪視曰：「嚴挺之乃有此兒！」武亦暴猛，外若不為忤，中銜之。',
                        '中銜之。', '新唐書杜甫传·登床段另一形(褊躁傲誕/嘗醉登武床无「之」/瞪視曰/武亦暴猛/中銜之各全史部恰一——与旧史同事两形——首入册)')
XTS_ZAN = slice_between(XTS, '至甫，渾涵汪茫，千匯萬狀，兼古今而有之，它人不足，甫乃厭餘，殘膏賸馥，沾丐後人多矣。',
                        '沾丐後人多矣。', '新唐書杜甫赞·渾涵汪茫段(全快照恰一——史臣对甫诗的定语——首入册)')
XTS_YUAN = slice_between(XTS, '故元稹謂：「詩人以來，未有如子美者。」', '未有如子美者。」',
                         '新唐書赞引元稹语(全快照恰一——元稹定语的转引面——首入册)')
TJ_XU1 = slice_between(TJ222, '癸巳，劍南兵馬使徐知道反，以兵守要害，拒嚴武，武不得進。',
                       '拒嚴武，武不得進。', '通鑑寶應元年段·徐知道反拒严武(全快照恰一——客至所在剑南的兵乱实面；窗口断言)')
TJ_XU2 = slice_between(TJ222, '己未，徐知道為其將李忠勇所殺，劍南悉平。', '劍南悉平。',
                       '通鑑寶應元年段·徐知道死剑南平(全快照恰一；窗口断言)')
TJ_MF1 = slice_between(TJ204, '謂之曰：「周明府可去矣。」', '周明府可去矣。」',
                       '通鑑永昌元年段·魏玄同呼周興为周明府(明府恰二之一——尊称落史书一位县令；窗口断言)')
TJ_MF2 = slice_between(TJ213, '吐蕃曰：「明府既不降，宜斂城中財相贈，吾當退。」', '吾當退。」',
                       '通鑑開元十五年段·吐蕃呼瓜州县令为明府(明府恰二之二——贾师顺守城；窗口断言)')
QSS_ANCHOR = slice_between(QSS4, '{{SK anchor|九日楊奉先㑹白水崔明府}}', '{{SK anchor|九日楊奉先㑹白水崔明府}}',
                           '杜詩詳註卷四·九日楊奉先㑹白水崔明府条目锚(崔明府全史部恰一在此——另题非本诗，只登称谓账)')
QSS_NOTE = slice_between(QSS4, '明府本謂太守唐直屬縣令矣', '明府本謂太守唐直屬縣令矣',
                         '杜詩詳註注·明府称谓考(全史部恰一——清注对唐称谓的账——首入册)')

# ---------- V018 存储面重建（存储面即选本 json 面——三面拼合双向断言） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-214-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 8:
    raise SystemExit('V018 t300-214 存储面不是八行——三面拼合断言须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[213]
if [''.join(_stored[i:i + 2]) for i in (0, 2, 4, 6)] != _sel['paragraphs']:
    raise SystemExit('存储面拆四 != 选本 json 四分句——选本 json 定読断言失效')
if VOL_A != _stored[0] + _stored[1] + _stored[2] or VOL_B != _stored[3] + _stored[4] + _stored[5]:
    raise SystemExit('卷页物理行1/2 != 存储行拼合——卷页面三行对账失效')
if VOL_C[:-2] != (_stored[6] + _stored[7])[:-2] or not VOL_C.endswith('杯。') or not (_stored[6] + _stored[7]).endswith('桮。'):
    raise SystemExit('卷页末行与存储末行不再是杯/桮一字差——存储面即选本 json 面断言失效')
if V226.count('桮') != 0:
    raise SystemExit('卷226 出现 桮——「存储之桮卷页无有」断言失效')
if WS.count('桮') != 0 or WS.count('羣') != 0 or WS.count('爲') != 0 or WS.count('餐') != 0:
    raise SystemExit('选本页出现 桮/羣/爲/餐——三面字形面断言须重估')
_wlines = [l for l in re.search(r'<poem>\n(.*?)</poem>', WS, re.S).group(1).split('\n') if l]
_diff = [(i, w.rstrip(), s) for i, (w, s) in enumerate(zip(_wlines, _stored), 1) if w.rstrip() != s]
if [d[0] for d in _diff] != [2, 4, 5, 8]:
    raise SystemExit(f'选本面 vs 存储面差行不再是 2/4/5/8（实 {[d[0] for d in _diff]}）——三面账须重估')
if WS.count('{{另') != 0 or WS.count('{{*') != 0:
    raise SystemExit('ws 选本页出现 {{另}}/{{*}} 标记——裸差判决失效')
if 'Textquality' in WS:
    raise SystemExit('ws 选本页出现 Textquality——无评级页断言须重估')
if V226.count('==[[客至（喜崔明府相過）]]==') != 1:
    raise SystemExit('卷226 锚原面不再恰一——CITY 锚切片失效')

# ---------- 通鉴年标题窗口断言（框架 window()） ----------
window(TJ222, TJ_XU1, '寶應元年')
window(TJ222, TJ_XU2, '寶應元年')
window(TJ204, TJ_MF1, '永昌元年')
window(TJ213, TJ_MF2, '開元十五年')

# ---------- 负证机器复查（320/118/75 规模断言在 SNAP） ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_allh = SNAP.all_hist
# ① 通鑑：诗面语全零；明府恰二；严武九处闭域；喜崔恰一（只计数不入引）
for _w in ('舍南', '花徑', '緣客', '蓬門', '盤飧', '盤餐', '舊醅', '鄰翁', '崔明府', '客至（喜崔'):
    if _alltj.count(_w) != 0:
        raise SystemExit(f'通鑑「{_w}」不再全零（实 {_alltj.count(_w)}）——诗面语闭域档扫须重估')
if _alltj.count('明府') != 2:
    raise SystemExit(f'通鑑「明府」不再恰二（实 {_alltj.count("明府")}）——同字两界第二十六形态账须重估')
if sorted(n for n, t in SNAP.tj.items() if '嚴武' in t) != ['tj-220.txt', 'tj-222.txt', 'tj-223.txt', 'tj-224.txt'] \
        or _alltj.count('嚴武') != 9:
    raise SystemExit('通鑑「嚴武」九处四卷闭域变了——WORLD 档扫须重估')
if _alltj.count('徐知道') != 2 or SNAP.tj['tj-222.txt'].count('徐知道') != 2:
    raise SystemExit(f'通鑑「徐知道」不再恰二恰在 222（实 {_alltj.count("徐知道")}）——WORLD 切片唯一性失效')
if _alltj.count('喜崔') != 1:
    raise SystemExit(f'通鑑「喜崔」不再恰一（实 {_alltj.count("喜崔")}——崔仁師籍贯，只计数不入引）——负扫须重估')
# ② 全唐詩 118 卷：三面用字各归其卷
for _w, _want in (('但見羣鷗日日來', ['vol226.txt']), ('但見群鷗日日來', []),
                  ('盤餐市遠無兼味', ['vol226.txt']), ('盤飧市遠無兼味', []),
                  ('隔籬呼取盡餘杯', ['vol226.txt']), ('隔籬呼取盡餘桮', []),
                  ('==[[客至（喜崔明府相過）]]==', ['vol226.txt'])):
    _got = sorted(n for n, t in SNAP.qts.items() if _w in t)
    if _got != _want:
        raise SystemExit(f'全唐詩快照「{_w}」卷分布 {_got} ≠ {_want}——卷页面唯一在册面判决须重估')
# ③ 史部：两传段/赞段/元稹语/注 各恰一恰在其书
for _w, _f in (('甫性褊躁無器度', 'jts-卷190下.txt'), ('醉登武之牀', 'jts-卷190下.txt'),
               ('武雖急暴，不以為忤', 'jts-卷190下.txt'), ('浣花', 'jts-卷190下.txt'),
               ('田夫野老', 'jts-卷190下.txt'), ('其傲誕如此', 'jts-卷190下.txt'),
               ('褊躁傲誕', 'xts-卷201.txt'), ('嘗醉登武床', 'xts-卷201.txt'),
               ('武亦暴猛', 'xts-卷201.txt'), ('中銜之', 'xts-卷201.txt'),
               ('渾涵汪茫', 'xts-卷201.txt'), ('沾丐後人多矣', 'xts-卷201.txt'),
               ('詩人以來，未有如子美者', 'xts-卷201.txt'),
               ('崔明府', 'qss-卷04.txt'), ('明府本謂太守唐直屬縣令矣', 'qss-卷04.txt')):
    if _allh.count(_w) != 1 or SNAP.hist[_f].count(_w) != 1:
        raise SystemExit(f'史部快照「{_w}」不再恰一恰在 {_f}——PERSON/WORLD 切片失效')
# 登床事两史双录：「嚴挺之乃有此兒」全史部恰二（旧唐書一/新唐書一）——分布闭域断言
if _allh.count('嚴挺之乃有此兒') != 2 or SNAP.hist['jts-卷190下.txt'].count('嚴挺之乃有此兒') != 1 \
        or SNAP.hist['xts-卷201.txt'].count('嚴挺之乃有此兒') != 1:
    raise SystemExit('「嚴挺之乃有此兒」不再恰二分布 jts1/xts1——同事两形断言须重估')
# ④ ws 320 页形制闭域（12-03 新基线）
def _cnt(pred):
    return sorted(n for n, t in SNAP.ws.items() if pred(t))
_hn = _cnt(lambda t: '{{Other uses' in t)
if len(_hn) != 18 or '客至.txt' not in _hn:
    raise SystemExit(f'ws {{Other uses 消歧帽页不再恰 18 或本页跌出（实 {len(_hn)}）——帽注闭域须重估')
_vh = _cnt(lambda t: '{{VH1|' in t)
if len(_vh) != 24 or '客至.txt' not in _vh:
    raise SystemExit(f'ws {{VH1| 页不再恰 24 或本页跌出（实 {len(_vh)}）——VH1 壳闭域须重估')
_vt = _cnt(lambda t: '{{Vtext|' in t)
if len(_vt) != 24:
    raise SystemExit(f'ws {{Vtext| 页不再恰 24（实 {len(_vt)}）——双转录闭域须重估（与 VH1 同页集）')
if _vh != _vt:
    raise SystemExit('VH1 页集与 Vtext 页集不再相同——两壳同挂断言须重估')
_nt = _cnt(lambda t: '| notes    = {{唐詩三百首}}\n}}' in t)
if len(_nt) != 16 or '客至.txt' not in _nt:
    raise SystemExit(f'ws notes 仅挂三百首页不再恰 16 或本页跌出（实 {len(_nt)}）——notes 裸挂闭域须重估')
_ur = _cnt(lambda t: 'Textquality' not in t)
if len(_ur) != 37 or '客至.txt' not in _ur:
    raise SystemExit(f'ws 无评级页不再恰 37 或本页跌出（实 {len(_ur)}）——无评级闭域须重估')
_qi = _cnt(lambda t: any(l.startswith('[[Category:七言律詩]]') for l in t.splitlines()))
if len(_qi) != 38 or '客至.txt' not in _qi:
    raise SystemExit(f'ws Category:七言律詩 页不再恰 38 或本页跌出（实 {len(_qi)}）——七律类目闭域须重估')
_sx = _cnt(lambda t: any(l.startswith('[[Category:唐诗]]') for l in t.splitlines()))
if len(_sx) != 34 or '客至.txt' not in _sx:
    raise SystemExit(f'ws 简体 Category:唐诗 页不再恰 34 或本页跌出（实 {len(_sx)}）——简体类目闭域须重估')
_duf = _cnt(lambda t: any(l.startswith('[[Category:杜甫]]') for l in t.splitlines()))
if len(_duf) != 7:
    raise SystemExit(f'ws Category:杜甫 页不再恰 7（实 {len(_duf)}）——诗人类目闭域须重估')
_pm = _cnt(lambda t: '蓬門' in t)
if _pm != ['客至.txt', '貧女_秦韜玉_.txt']:
    raise SystemExit(f'ws 「蓬門」页分布变了（实 {_pm}）——蓬门两页闭域（只计数不入引）须重估')
for _w in ('舍南', '盡餘杯', '舊醅', '鄰翁'):
    _pg = sorted(n for n, t in SNAP.ws.items() if _w in t)
    if _pg != ['客至.txt']:
        raise SystemExit(f'ws 「{_w}」页分布不再是恰本页（实 {_pg}）——诗面净句唯一在册面须重估')
# ⑤ fetch.log 在册凭证
_needle = '全唐詩/卷226 -> vol226.txt 8060 chars'
if SNAP.fetch.count(_needle) != 1:
    raise SystemExit('fetch.log 卷226 在册行变了——底本在册凭证断言失效')

# ---------- 四层背景正文 ----------
BG = {
    'bg-214-scene': (
        '**异文三面：一首诗存了三张页面，字在各页各写**：存储面（V018 八行，version_code=vol-fold）作'
        '「羣鷗」「爲君」「盤餐」「餘**桮**」；御定卷页面（卷226 三物理行）作「羣鷗」「爲君」'
        '「盤餐」「餘**杯**」；选本页（wiki）作「群鷗」「為君」「盤**飧**」「餘杯」。**存储面即'
        '选本 json 面·选本 json 定読第一枚**（与 V080 卷页定読恰成对——相邻两首一存御定面'
        '一存选本面，version_code 却同为 vol-fold）：存储之 桮 卷页无有（卷226 全卷 桮 恰零、'
        '选本页亦无），生成时断言存储拆四=选本 json 四分句逐字、卷页行1/行2=存储行拼合逐字、'
        '末行差恰 杯/桮 一字。**V018 折叠账只列 桮/杯——盤飧/盤餐 之差不在其账**：选本页行5'
        '「飧」与存储面「餐」之差是折叠账外的一字，本迁移只登三面差异、**不重开 V018 text 判定'
        '（KNOWN 在册零触碰）**。选本页零 {{另}}/{{*}} 标记（全页机器断言）——三处差都不是编者'
        '登记的异读装置，**只登记不裁决**。锚点原面「==[[客至（喜崔明府相過）]]==」带链带括号'
        '入引——V018 登记语「==客至喜崔明府相過==」是括号脱落形，在册零重开，形差只登不判。'
        '正文第二引第二十九例：V018 句读式「舍南舍北皆春水，……隔籬呼取盡餘桮。」一引在先'
        '零重开硬断言，此后此诗正文关闭。',
    ),
    'bg-214-city': (
        '**此诗第一次有了选本页源**：V018 立正文走卷页路（底本 全唐詩/卷226），选本页从未'
        '立源——本迁移恰新建 source-ws-t300-214 一枚（audit 正反断言+回滚恰删此一枚），'
        '承载选本页的实存面（字形面+形制面）。**无评级页**：notes 整值只挂 {{唐詩三百首}}、'
        '全页无 Textquality 评级（37 页闭域含本页——与 V080 的五〇自报页恰成两态：一自评五成、'
        '一根本不自评——不自评页在此承载上面那三处裸差）。页首消歧帽「{{Other uses|客至 (宦儒章)|'
        'other=宦儒章詩}}」——整理者提醒此题另有宦儒章诗（18 页闭域含本页——首引：同名之患在'
        '选本之前）。{{VH1}} 标题壳+{{Vtext|}} 裸八行与 poem 句读块双转录（24 页闭域含本页——'
        '裸行存 飧/杯 面与句读块同页各从其录）。页尾类目三行「杜甫/唐诗(简体)/七言律詩」'
        '（简体 34/七律 38/杜甫 7 闭域均含本页——整理者动作：非史料声明、不升格，V048 判例）。'
        '「蓬門」全库两页（本页+秦韜玉《貧女》——只计数不入引）。source-quantangshi-226 '
        '第二次复用零新建。',
    ),
    'bg-214-world': (
        '**诗题里那个「明府」，通鑑里有两处同样的称呼**：永昌元年段魏玄同对周興「**周明府可去矣**」、'
        '開元十五年段吐蕃对瓜州县令贾师顺「**明府既不降，宜斂城中財相贈，吾當退**」——通鑑 75 卷'
        '「明府」恰二，两处都落在县令身上（年标题窗口机器断言各一）；杜詩詳註卷四另有一笔称谓账'
        '「**明府本謂太守唐直屬縣令矣**」（全史部恰一——清注对唐称谓的考订；其条目「九日楊奉先㑹白水'
        '崔明府」是另一首杜诗的题，崔明府三字全史部恰在此一处——**称谓只登账，崔明府何人不考**）。'
        '**同字两界第二十六形态**：尊称「明府」在史书是两位县令的当下称呼，在诗题是杜甫待客的'
        '门牌——同一个称呼，两处人间。**客至所在的剑南在通鑑的这一年有兵乱**：寶應元年（壬寅，'
        '七六二）段「**癸巳，劍南兵馬使徐知道反，以兵守要害，拒嚴武，武不得進**」+「**己未，'
        '徐知道為其將李忠勇所殺，劍南悉平**」（各全快照恰一、窗口断言）；「嚴武」通鑑九处四卷'
        '（220/222/223/224 闭域档扫——严武其人通鑑自有一账，不挪用为本诗证明）。诗面语 舍南/'
        '花徑/蓬門/盤飧/舊醅/鄰翁/崔明府 通鑑全零（闭域档扫）；「喜崔」通鑑恰一处（tj-192 崔仁師'
        '籍贯——字面撞、只计数不入引）。**春水旧醅是诗面对照、兵乱尊称是史面实账**——对照判决，'
        '非史实因果。',
    ),
    'bg-214-person': (
        '**两部唐书里没被引过的杜甫，都在成都——连同一件事的两副笔墨**：旧唐書——「**甫性褊躁'
        '無器度，恃恩放恣，甞慿醉登武之牀瞪視武曰：「嚴挺之乃有此兒！」武雖急暴，不以為忤**」'
        '（褊躁無器度/醉登武**之**牀/瞪視**武**曰/武雖急暴各全史部恰一——首入册）；新唐書同一事'
        '作另一形——「**而性褊躁傲誕，嘗醉登武床，瞪視曰：「嚴挺之乃有此兒！」武亦暴猛，外若'
        '不為忤，中銜之**」（褊躁傲誕/嘗醉登武床无「之」字/瞪視曰无「武」字/武亦暴猛/中銜之'
        '各恰一；「嚴挺之乃有此兒」全史部恰二恰分两书——**同事两形只登不裁**：孰近实录两书'
        '自账，本迁移不判）。旧唐書又「**甫於成都浣花里種竹植樹，結廬枕江，縱酒嘯詠，與田夫'
        '野老相狎，蕩無拘檢，嚴武過之，有時不冠，其傲誕如此**」（浣花恰一/田夫野老恰一——'
        '首入册：**客至的草堂就登记在这段传里**——严武奏段 V016/V022/V023/V024 在册零重开，'
        '本迁移不引）。新唐書杜甫赞——「**至甫，渾涵汪茫…殘膏賸馥，沾丐後人多矣**」+「**故'
        '元稹謂：「詩人以來，未有如子美者。」**」（各恰一——首入册：史臣定语与其转引元稹语的'
        '在册面）。**醉登武床的褊躁与隔篱呼翁的随便是同一个传主的两笔**——登床对严武、呼翁对'
        '邻翁；新史「中銜之」一笔与旧史「不以為忤」一笔亦只并登——**对照非主张**此诗即传所指。'
        'V018 作者判定（锚点无署名，LIKELY）在册零重开；KNOWN 零如实记录第卅七例（audit 反向'
        '断言）。传次序非纪年——本迁移一律不铸年代。草堂中人、简傲之名——系读法声明。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-214-scene': (1, 2), 'bg-214-city': (3, 4),
            'bg-214-world': (5, 6), 'bg-214-person': (7, 8)}
BG_AUDIENCE = {'bg-214-scene': 'PRIMARY', 'bg-214-city': 'JUNIOR',
               'bg-214-world': 'SENIOR', 'bg-214-person': 'JUNIOR'}
BG_TITLES = {
    'bg-214-scene': '眼前：三张页面，字各写各的',
    'bg-214-city': '这座城：无评级页与同名消歧帽',
    'bg-214-world': '这个天下：明府两处称县令，剑南有兵乱',
    'bg-214-person': '这个人：醉登武床，种竹浣花里',
}
CLAIMS = {
    'claim-bg-214-scene': ('FACT', 'LIKELY',
        '诗三面逐字入引：选本页 poem 四组物理行（群/為/飧/杯）、卷页 poem 三物理行（羣/爲/餐/杯）、'
        '**存储面即选本 json 面·选本 json 定読第一枚**——V018 八行拆四=选本 json 四分句逐字断言、'
        '存储之 桮 卷页无有（卷226 桮恰零）——与 V080 卷页定読恰成对；三面差账：存储vs卷页恰一处'
        '(杯/桮)、存储vs选本恰四处、卷页vs选本恰三处（生成时逐行断言 2/4/5/8）；**V018 折叠账只列'
        ' 桮/杯——盤飧/盤餐 系折叠账外一字**（不重开 V018 text 判定 KNOWN 在册）；选本页零 {{另}}/'
        '{{*}} 标记机器断言——裸差只登记不裁决；锚点原面带链带括号入引——V018 括号脱落登记语在册'
        '零重开；正文第二引第二十九例零重开硬断言'),
    'claim-bg-214-city': ('FACT', 'LIKELY',
        '**此诗选本页第一次立源**：恰新建 source-ws-t300-214 一枚（audit 正反断言+回滚恰删此一枚）；'
        'notes 整值仅挂 {{唐詩三百首}} 全页无 Textquality——无评级页 37 页闭域含本页（与 V080 五〇'
        '自报页成两态）；消歧帽 {{Other uses|客至 (宦儒章)}} 18 页闭域含本页首引；{{VH1|}}+{{Vtext|}}'
        ' 双转录壳 24 页闭域含本页（两壳同页集断言）；类目三行（简体 34/七律 38/杜甫 7 闭域含本页——'
        '整理者动作不升格 V048）；蓬門两页闭域只计数不入引；source-quantangshi-226 第二次复用零新建'),
    'claim-bg-214-world': ('FACT', 'LIKELY',
        '「明府」的通鉴账恰二：周明府（永昌元年窗口）+吐蕃呼瓜州县令（開元十五年窗口）——各逐字'
        '入引；杜詩詳註「明府本謂太守唐直屬縣令矣」全史部恰一首入册（条目九日楊奉先㑹白水崔明府'
        '系另题——崔明府只登账不考其人）；同字两界第二十六形态（尊称两处落县令、诗题落门牌——'
        '闭域机器断言入引）；劍南兵乱两枚：徐知道反拒嚴武+徐知道死劍南悉平（寶應元年七六二窗口'
        '双断言、全快照各恰一）；嚴武九处四卷闭域档扫（其人不挪用为诗证）；诗面语全零；喜崔恰一处'
        '（崔仁師籍贯——只计数不入引硬断言）；对照判决非史实因果'),
    'claim-bg-214-person': ('FACT', 'LIKELY',
        '两唐书未引段首入册：旧唐書褊躁登床段（褊躁無器度/醉登武之牀/武雖急暴不以為忤各恰一）'
        '+浣花里草堂段（浣花恰一/田夫野老恰一/其傲誕如此恰一——客至的草堂登记在此段传内）；'
        '新唐書同一登床事另一形（褊躁傲誕/嘗醉登武床无之字/瞪視曰无武字/武亦暴猛/中銜之各恰一；'
        '「嚴挺之乃有此兒」全史部恰二恰分两书——同事两形只登不裁）；新唐書赞渾涵汪茫段+元稹语'
        '（各恰一——史臣定语与转引面）；严武奏段 V016/V022/V023/V024 在册零重开本迁移不引（域断言）；'
        '登床对严武/呼翁对邻翁同传主两笔+中銜之与不以為忤并登只登不裁；对照非主张；'
        'V018 作者判定在册零重开；KNOWN 零如实记录第卅七例；传次序非纪年一律不铸'),
}
CITATIONS = [
    ('claim-bg-214-scene', 'source-ws-t300-214',
     '页面 客至（《唐詩三百首》第 214 首选本页——poem 四组物理行存原样以「……」相连：'
     '群/為/飧/杯 四面；全页零 {{另}}/{{*}} 标记机器断言——裸差不系编者异读装置；'
     '全页无 Textquality——无评级页；本迁移恰新建此页源一枚）',
     join(WS_POEM_A, WS_POEM_B, WS_POEM_C, WS_POEM_D)),
    ('claim-bg-214-scene', 'source-quantangshi-226',
     '卷二百二十六·poem 三物理行存原样（羣/爲/餐/杯——御定面；与 V018 存储面对账：行1/行2'
     '逐字=存储拼合、末行差恰杯/桮一字——存储之桮卷页无有（全卷桮恰零）——**存储面即选本'
     'json 面·选本 json 定読第一枚**；正文第二引第二十九例零重开）',
     join(VOL_A, VOL_B, VOL_C)),
    ('claim-bg-214-city', 'source-ws-t300-214',
     '页面 客至（页首消歧帽 {{Other uses|客至 (宦儒章)}}——18 页闭域含本页首引；notes 仅挂'
     '三百首全页无评级——37 页闭域含本页；{{VH1|}}+{{Vtext|}} 裸行（24 页闭域含本页——'
     '双转录各从其录）；页尾类目三行（简体唐诗 34/七律 38/杜甫 7 闭域含本页——整理者动作：'
     '非史料声明、不升格，V048））',
     join(WS_HATNOTE, WS_VH1, WS_VTEXT5, WS_VTEXT8, WS_NOTES, WS_CAT)),
    ('claim-bg-214-city', 'source-quantangshi-226',
     '卷二百二十六·条目锚原面「==[[客至（喜崔明府相過）]]==」恰一（带链带括号——V018 归属账'
     '以锚点立（其括号脱落登记语「==客至喜崔明府相過==」在册零重开，形差只登不判），'
     '本迁移引卷页原面；226 卷源第二次复用零新建）',
     VOL_ANCHOR),
    ('claim-bg-214-world', 'source-zizhi-tongjian-events',
     '通鑑三段逐字（永昌元年段「周明府可去矣」+開元十五年段「明府既不降…吾當退」——明府'
     '全 75 卷恰二各在其年窗口——尊称落两位县令；寶應元年（壬寅七六二）段徐知道反拒嚴武+'
     '徐知道為其將李忠勇所殺劍南悉平——窗口双断言各全快照恰一；嚴武九处四卷闭域只档扫不'
     '挪用；对照判决非史实因果）',
     join(TJ_MF1, TJ_MF2, TJ_XU1, TJ_XU2)),
    ('claim-bg-214-world', 'source-dushi-xiangzhu-05',
     '《杜詩詳註》卷四（清仇兆鰲注——注源复用零新建）·称谓注「明府本謂太守唐直屬縣令矣」'
     '全史部恰一首入册；其条目锚「九日楊奉先㑹白水崔明府」系另首杜诗题——崔明府三字全'
     '史部恰在此一处：称谓只登账不考其人；本诗诗面语此注无涉零引）',
     join(QSS_ANCHOR, QSS_NOTE)),
    ('claim-bg-214-person', 'source-jiutangshu-dufu',
     '卷一百九十下·杜甫传两段（褊躁登床段：醉登武之牀瞪視武曰嚴挺之乃有此兒——褊躁無器度/'
     '醉登武之牀/武雖急暴各恰一、嚴挺之语恰二恰分两书各引其面——首入册；浣花里草堂段：種竹'
     '植樹結廬枕江與田夫野老相狎——浣花/田夫野老各恰一首入册：'
     '客至的草堂登记在此段传内；严武奏段在册四迁移零重开本迁移不引；传次序非纪年不铸年代）',
     join(JTS_BIAOZAO, JTS_CAO)),
    ('claim-bg-214-person', 'source-xintangshu-wenyi',
     '卷二百一·文藝上·杜甫传登床段另一形+赞两段（「而性褊躁傲誕，嘗醉登武床，瞪視曰…武亦暴猛，'
     '外若不為忤，中銜之」——与旧唐書段同事两形：无「之」床/无「武」瞪視曰/「中銜之」对'
     '「不以為忤」——各恰一首入册只登不裁；「嚴挺之乃有此兒」全史部恰二恰分两书各引其面；'
     '「至甫，渾涵汪茫…沾丐後人多矣」+「故元稹謂：「詩人以來，未有如子美者。」」——各恰一'
     '首入册：史臣定语与其转引元稹语的在册面；不挪用为本诗证明）',
     join(XTS_BED, XTS_ZAN, XTS_YUAN)),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 62 首·八句七律 2/2/2/2 顺次）；史实句均有逐字引证；'
                 '系年第五十六次判决（不考本诗系年——通鉴只立寶應元年剑南兵乱与明府两处尊称，'
                 '四处年标题窗口机器断言，零铸造）；异文三面见证第一枚（存储面/御定卷页面/'
                 '选本页三面各逐字入引——三面差账 1/4/3 生成时逐行断言）；存储面即选本 json 面·'
                 '选本 json 定読第一枚（存储拆四=选本 json 逐字、存储之桮卷页无有——与 V080 '
                 '卷页定読恰成对）；V018 折叠账外一字（盤飧/盤餐不在其 桮/杯 账——不重开 KNOWN）；'
                 '选本页零 {{另}}/{{*}} 裸差只登记不裁决；锚原面带链带括号入引——V018 括号脱落'
                 '登记语在册零重开；恰新建 source-ws-t300-214 一枚+226 卷源第二次复用+详注卷四'
                 '注源复用；无评级页 37 闭域（与五〇自报页成两态）+消歧帽 18 闭域+VH1/Vtext '
                 '双壳 24 闭域+类目三行闭域（V048 不升格）+蓬門两页只计数；同字两界第二十六'
                 '形态（明府恰二落县令——诗题落门牌）；嚴武九处四卷只档扫；徐知道两枚窗口'
                 '断言；喜崔恰一（籍贯撞——只计数不入引硬断言）；两唐书未引段首入册（褊躁'
                 '登床/浣花草堂/赞浑涵/元稹语——登床事两史同事两形（嚴挺之语恰二恰分两书——'
                 '中銜之对不以為忤并登只登不裁）；登床对严武呼翁对邻翁同传主两笔；'
                 '严武奏段四迁移在册零重开）；正文第二引第二十九例零重开；KNOWN 零如实记录'
                 '第卅七例（audit 反向断言）；判例关键语零入引文。' for k in BG}


DESC_EN = 'Du Fu\'s "A Guest Arrives" (work-t300-214) background layers (stage-D poem 62; seven-character regulated verse, eight lines, 2/2/2/2): dating verdict fifty-six, no dating minted -- the Tongjian only establishes the world (the Jianan rebellion of Baoying 1, 762, and two uses of the honorific 明府, all under machine-asserted year-heading windows). THREE-FACE VARIANT WITNESS, first of its series: this poem lives on three faces -- the stored face (V018, eight lines) reads 羣/爲/餐/餘桮; the imperial volume face (vol226, three physical lines) reads 羣/爲/餐/餘杯; the anthology wiki page reads 群/為/飧/餘杯. THE STORED FACE IS THE SELECTION-JSON FACE, first instance paired with V080\'s volume-face reading: the stored 桮 exists on neither other face (vol226 has zero 桮), and the generator asserts stored-pairs == selection-json paragraphs verbatim, volume lines 1/2 == stored join verbatim, final line differing in exactly the single character 杯/桮. Face-diff ledger computed at generation: stored-vs-volume = 1, stored-vs-anthology = 4, volume-vs-anthology = 3. V018\'s fold note registers only 桮/杯 -- the 盤飧/盤餐 divergence is outside its ledger; registered, its KNOWN text claim untouched and un-reopened. The anthology page carries zero {{另}}/{{*}} markers (whole-page machine assertion) -- naked divergences, registered not adjudicated. The anchor\'s live face "==[[客至（喜崔明府相過）]]==" (with link and brackets) is quoted verbatim; V018\'s bracket-dropped register wording stays closed. NEW SOURCE: exactly one -- source-ws-t300-214; the 226 volume source is reused for the second time; the Du-shi xiangzhu commentary source is reused. Page form on the 320-page baseline: an UNRATED page (notes hangs only {{唐詩三百首}}, no Textquality anywhere -- closed set of 37 including this one, pairing with V080\'s 50%-self-rated page into two states); a {{Other uses}} disambiguation hatnote naming a same-titled poem by 宦儒章 (closed set of 18, first cite); {{VH1|}}+{{Vtext|}} twin shells (closed set of 24, identical page sets asserted); the three-line category footer (simplified 34 / seven-character 38 / Du Fu 7 -- curator action, not upgraded, V048); 蓬門 on exactly two pages (counted only). WORLD: same-character-two-realms, twenty-sixth shape -- the Tongjian uses 明府 exactly twice, both for county magistrates (周明府 under Yongchang 1; the Tibetan appeal to Jia Shixun under Kaiyuan 15), while the poem\'s title wears it as a doorplate; the xiangzhu note "明府本謂太守唐直屬縣令矣" enters first (its host entry 九日楊奉先㑹白水崔明府 is a different Du Fu poem -- the name 崔明府 appears exactly once in the history snapshot; the title-holder is registered, never identified). Jianan arms: "the Jianan commander Xu Zhidao rebelled, holding the passes against Yan Wu, who could not advance" and "Xu Zhidao was killed by his own officer Li Zhongyong; Jianan was entirely pacified" (both unique, both under the Baoying-1 window); Yan Wu himself appears nine times across four Tongjian volumes (filed, never borrowed as proof). Poem words zero across the Tongjian; 喜崔 occurs once (a birthplace of Cui Renshi -- counted only, never quoted). PERSON: never-cited biography segments enter first -- old Tangshu "Fu was temperamental and narrow... once drunk he climbed Yan Wu\'s bed, glaring: ‘Such a son of Yan Tingzhi!’ Wu, though impetuous, took no offense" and "Fu, in the Huanhua ward of Chengdu, planted bamboo and trees, built his hut against the river, sang drinking with field-elders and old farmers" (each needle exactly once; the thatched hut of this poem stands inside that biography passage); the new Tangshu records the same bed anecdote in a second shape -- "temperamental, arrogant and reckless... once drunk he climbed Wu\'s bed (without the particle), glared (without naming Wu): the same quote; Wu too was violent, outwardly unoffended, inwardly nursing it" (褊躁傲誕/醉登武床/瞪視曰/武亦暴猛/中銜之 each exactly once; the quoted line itself occurs exactly twice in the whole history snapshot, once per history -- same event two shapes, registered not adjudicated); new Tangshu eulogy "arriving at Fu, vast and brimming... his leftovers nourished later ages" plus "hence Yuan Zhen said: since poets were, none has been like Zimei" (each exactly once). Climbing Wu\'s bed and calling the neighbor-old over the hedge are two strokes of one传主 -- registered, not adjudicated; the Yan-Wu memorial segment cited by V016/V022/V023/V024 stays closed and unquoted. V018\'s anchor-based authorship claim (LIKELY) stays closed; KNOWN zero honestly recorded (thirty-seventh instance); body use-ceiling twenty-ninth instance -- V018\'s punctuated excerpt stays first and un-reopened.'


def build():
    L = []
    A = L.append
    A("""-- V081：杜甫《客至》(work-t300-214) 四层背景（阶段 D 第 62 首·异文三面见证与无评级页）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014、V015、V016、V018、V020、V021–V024、V026、V027、V033、V035、V039、
--       V042、V048、V049、V053、V055–V080 已执行
--       （work-t300-214 与其 text-work-t300-214-ws（version_code=vol-fold——V018 立此诗正文
--       走的是**卷页路**：底本 全唐詩/卷226，锚 ==[[客至（喜崔明府相過）]]==——而存储八行
--       实为**选本 json 面**拆八（存储之 桮 卷页无有——**存储面即选本 json 面·选本 json 定読
--       第一枚**，与 V080 卷页定読恰成对））与其源 source-quantangshi-226（V018 立——本迁移
--       第二次复用零新建）；source-zizhi-tongjian-events（V014/V015 立）、source-jiutangshu-dufu
--       （V010 立/V011 核验）、source-xintangshu-wenyi（V016 立）、source-dushi-xiangzhu-05
--       （《杜詩詳註》卷五）是既有行；person-tang-du-fu 挂 PENDING 署名；
--       **本迁移恰新建一枚 source：source-ws-t300-214**——《唐詩三百首》选本页源（字形面+
--       形制面；audit 断言本文件恰一枚 poetry_source INSERT、回滚恰删此一枚）；判例在册句
--       （V018 句读式「舍南舍北皆春水，……隔籬呼取盡餘桮。」、V018 锚点括号脱落登记语、
--       V016/V022/V023/V024 严武奏段「嚴武鎮成都，奏為節度…」——在册零重开、本迁移不引；
--       V078 Category:七言律詩 类目行在册（本迁移以三行连写首引）、V080 三面账诸句——
--       只对照不重开）。
--
-- 数据源（可复现）：emit_v081.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（exit 0：V018 依赖面不断链，
--   214 vol 锚+fold 逐字符复现）：
--   ws-poems/客至.txt（poem 四组物理行存原样——群/為/飧/杯；全页零 {{另}}/{{*}}+全页无
--   Textquality 机器断言；消歧帽 18 闭域/VH1+Vtext 双壳 24 闭域/notes 裸挂 16 闭域/无评级页
--   37 闭域均含本页；类目三行——简体 34/七律 38/杜甫 7）、
--   全唐詩快照卷226（poem 三物理行羣/爲/餐/杯——行1/行2=存储拼合逐字、末行差杯/桮一字断言；
--   锚原面恰一；全卷 桮恰零）、选本 json 四分句=存储拆四逐字断言（chinese-poetry 唐诗三百首.json
--   第 214 首）、V018 存储面重建比对（三面拼合双向断言：2/4/5/8 差行断言）、
--   fetch.log（卷226 在册行「全唐詩/卷226 -> vol226.txt 8060 chars」——底本在册凭证只断言
--   不入引）、通鑑卷204/213/222（明府两处+徐知道两枚逐字入引+四处年窗口断言）+通鑑 75 卷
--   负证（诗面语全零；明府恰2/嚴武恰9 四卷/徐知道恰2 在222/喜崔恰1 只计数）+全唐詩负证
--   （羣/群、餐/飧、杯/桮 三面用字卷分布断言）+史部负证（褊躁/登床/嚴挺之兒/浣花/田夫野老/
--   傲誕 恰一在 jts-190下；渾涵汪茫/沾丐/未有如子美者 恰一在 xts-201；崔明府/明府本謂 恰一
--   在 qss-卷04）+ws 闭域（蓬門两页只计数）+既有迁移引文域逐句查重——在册零重开、新源未立/
--   复用源在册前提全部生成时断言。
--
-- 做：4 BACKGROUND content/claim/background + 8 组逐字引用（(claim,source) 主键每对恰一行）+
--   4 background_line（八句七律 **2/2/2/2 顺次**：scene→1,2 city→3,4 world→5,6 person→7,8，
--   绑 text-work-t300-214-ws 的 8 行）+ 恰新建 source 一枚（source-ws-t300-214）+
--   不碰 poetry_text_line。
-- 不做：**不新建除 ws-t300-214 外的任何 source**（audit 断言恰一枚、回滚恰删此一枚）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「三张页面都在，存储面认的是选本，账上只折了一个字」）：
--   * 三面异文（2/4/5/8 行、差 1/4/3 处）**只登记不裁决**（异文只登记不裁决总判例）——
--     不排除编者另有所据本；V018 以 vol-fold 名号存选本 json 面是其存储事实的登记，
--     非本迁移裁定孰优；
--   * **V018 折叠账外一字**（盤飧/盤餐不在其 桮/杯 账）：只登差异，不重开 V018 text 判定
--     （KNOWN 在册零触碰）——账外一字不构成对 V018 的指摘，V018 的比较轴是选本 json 对卷页；
--   * 本诗不考系年：寶應元年窗口只立通鉴该段的纪年，**不主张本诗作于该年**（无编年注可采）；
--   * 徐知道兵乱与诗为对照判决非史实因果——通鑑不因此诗存此段，诗不因通鑑作此句；
--   * 「明府」两处尊称只立称谓账——**崔明府何人不考**（详注条目系另题；不与任何崔姓人物挂钩）；
--   * 嚴武九处通鉴自有一账——不挪用为本诗证明；褊躁登床与隔篱呼翁同传主两笔只登不裁；
--   * 「醉登武牀」与「与田夫野老相狎」对读是读法声明——**不主张此诗即传所指**；
--   * 卷226 锚原面入引不重开 V018 括号脱落登记语（V018 的归属账 LIKELY 在册）；
--   * 页尾类目/双壳/消歧帽/无评级系整理者动作：非史料声明、不升格，V048 判例；
--   * 「通鉴无名」严格限于本地 75 卷快照——不排除全鉴另有名字（无快照即不能说）；
--   * KNOWN 零如实记录（第卅七例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向
--     断言本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014/V015/V016/V018/V020/V021–V024/V026/V027/V033/V035/V039/V042/V048/V049/
--     V053/V055–V080 已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 80，不含 81
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-214-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-quantangshi-226',
--     'source-ws-t300-214','source-zizhi-tongjian-events','source-jiutangshu-dufu',
--     'source-xintangshu-wenyi','source-dushi-xiangzhu-05');            -- 恰五行（ws-t300-214 新建前不存在）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-214-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-214-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-214';                                  -- 8（2/2/2/2）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-214-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id='source-ws-t300-214';   -- 恰 1（本迁移所立）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-214'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-214';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-214-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V081_rollback.sql（按 id 全枚举删除；**source 只删一行**——
--   source-ws-t300-214 是本迁移新建的选本页源（恰一枚，审计断言）按 id 删除；
--   source-quantangshi-226 是 V018 所立的卷页源（本迁移复用），绝不删；
--   source-zizhi-tongjian-events / source-jiutangshu-dufu / source-xintangshu-wenyi /
--   source-dushi-xiangzhu-05 为他迁移所立，零删除；
--   work-t300-214 本体与其 text_line 8 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. 新建选本页源一枚（source-ws-t300-214——此诗选本页第一次立源） ----------')
    src = [{'id': 'source-ws-t300-214', 'title': '维基文库《唐詩三百首》页面：客至',
            'author': None, 'edition': '维基文库《唐詩三百首》录入本',
            'url': 'https://zh.wikisource.org/wiki/客至',
            'rights_note': '维基文库录入本，公有领域古籍。本行由 emit_v081.py 对 /tmp/src-dl 快照逐字定位。此诗 V018 立正文用的是《御定全唐詩》卷226 卷页（source-quantangshi-226，version_code vol-fold）——三面独立见证：选本页作「群鷗」「為君」「盤飧」「餘杯」，卷页作「羣鷗」「爲君」「盤餐」「餘杯」，存储面（=选本 json）作「羣鷗」「爲君」「盤餐」「餘桮」；选本页全页零 {{另}}/{{*}} 标记、无 Textquality 评级（裸差非编者异读装置，不自评级，只登记不裁决）。本迁移引选本页非新源不能承载（audit 断言恰一枚 source INSERT、回滚恰删此一枚）。核验状态保持 PENDING。',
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
            background_rows(BG, 'work-t300-214',
                            {'bg-214-scene': 'SCENE', 'bg-214-city': 'CITY',
                             'bg-214-world': 'WORLD', 'bg-214-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文 ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（八句七律 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-214-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(81, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        81, BG, CLAIMS, ['source-ws-t300-214'],
        ['-- V081 精确回滚：只删 V081 插入的行（id 全枚举）。**source 只删一行**——',
         '-- source-ws-t300-214 是本迁移新建的选本页源（恰一枚，审计断言），按 id 删除；',
         '-- source-quantangshi-226 是 V018 所立的卷页源（本迁移复用），绝不删；',
         '-- source-zizhi-tongjian-events / source-jiutangshu-dufu / source-xintangshu-wenyi /',
         '-- source-dushi-xiangzhu-05 为他迁移所立，零删除；',
         '-- work-t300-214 本体与其 text_line 8 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V081',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '舍南舍北皆春水，……隔籬呼取盡餘桮。', ['V018']),
        ('本诗作者锚点账(V018 括号脱落登记语在册零重开)', '锚点「==客至喜崔明府相過==」（不含作者名）', ['V018']),
        ('本诗底本卷页源已立(V018 立——第二次复用前提)', 'source-quantangshi-226', ['V018']),
        ('新源未立前提(source-ws-t300-214 系本迁移新建)', 'source-ws-t300-214', []),
        ('杜甫传源已立(V010 立/V011 核验——复用前提)', 'source-jiutangshu-dufu', None),
        ('通鉴事件源已立(V014/V015——复用前提)', 'source-zizhi-tongjian-events', None),
        ('杜甫赞源已立(V016——复用前提)', 'source-xintangshu-wenyi', None),
        ('杜诗详注源已立(复用前提)', 'source-dushi-xiangzhu-05', None),
        ('严武奏段四迁移在册零重开(本迁移不引前提)', '嚴武鎮成都，奏為節度', ['V016', 'V022', 'V023', 'V024'])):
    _mode = 'whole' if _needle.startswith('source-') else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('选本页 poem 行1..2(群面)', '舍南舍北皆春水，\n但見群鷗日日來。'),
        ('选本页 poem 行3..4(為面)', '花徑不曾緣客掃，\n蓬門今始為君開。'),
        ('选本页 poem 行5..6(飧面)', '盤飧市遠無兼味，\n樽酒家貧只舊醅。'),
        ('选本页 poem 行7..8(杯面)', '肯與鄰翁相對飲，\n隔籬呼取盡餘杯。'),
        ('消歧帽', '{{Other uses|客至 (宦儒章)|other=宦儒章詩}}'),
        ('VH1 壳', '{{VH1|客至}}'),
        ('Vtext 裸行5', '{{Vtext|盤飧市遠無兼味}}'),
        ('Vtext 裸行8', '{{Vtext|隔籬呼取盡餘杯}}'),
        ('notes 裸挂三百首(针含换行)', '| notes    = {{唐詩三百首}}\n}}'),
        ('类目三行连写', '[[Category:杜甫]]\n[[Category:唐诗]]\n[[Category:七言律詩]]'),
        ('卷页 poem 物理行1(羣面)', '舍南舍北皆春水，但見羣鷗日日來。花徑不曾緣客掃，'),
        ('卷页 poem 物理行2(爲+餐面)', '蓬門今始爲君開。盤餐市遠無兼味，樽酒家貧只舊醅。'),
        ('卷页 poem 物理行3(杯面)', '肯與鄰翁相對飲，隔籬呼取盡餘杯。'),
        ('卷页锚原面(带链带括号)', '==[[客至（喜崔明府相過）]]=='),
        ('旧唐書褊躁登床段', '甫性褊躁無器度，恃恩放恣，甞慿醉登武之牀瞪視武曰'),
        ('旧唐書嚴挺之语', '嚴挺之乃有此兒！'),
        ('旧唐書浣花草堂段', '甫於成都浣花里種竹植樹，結廬枕江，縱酒嘯詠，與田夫野老相狎'),
        ('新唐書登床段另一形', '而性褊躁傲誕，嘗醉登武床，瞪視曰：「嚴挺之乃有此兒！」武亦暴猛'),
        ('新唐書中銜之语', '中銜之。'),
        ('新唐書赞渾涵段', '至甫，渾涵汪茫，千匯萬狀'),
        ('新唐書赞沾丐语', '沾丐後人多矣。'),
        ('新唐書引元稹语', '故元稹謂：「詩人以來，未有如子美者。」'),
        ('通鑑周明府语', '周明府可去矣。'),
        ('通鑑吐蕃明府语', '明府既不降，宜斂城中財相贈'),
        ('通鑑徐知道反拒严武', '癸巳，劍南兵馬使徐知道反，以兵守要害，拒嚴武，武不得進。'),
        ('通鑑徐知道死剑南平', '己未，徐知道為其將李忠勇所殺，劍南悉平。'),
        ('详注九日杨奉先锚', '{{SK anchor|九日楊奉先㑹白水崔明府}}'),
        ('详注明府称谓注', '明府本謂太守唐直屬縣令矣')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM_A, WS_POEM_B, WS_POEM_C, WS_POEM_D, WS_HATNOTE, WS_VH1,
              WS_VTEXT5, WS_VTEXT8, WS_NOTES, WS_CAT, VOL_A, VOL_B, VOL_C, VOL_ANCHOR,
              JTS_BIAOZAO, JTS_CAO, XTS_BED, XTS_ZAN, XTS_YUAN, TJ_XU1, TJ_XU2, TJ_MF1, TJ_MF2,
              QSS_ANCHOR, QSS_NOTE]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：三面要素各入其源引文；V018 句读式零重开；锚原面 vs 登记语
    ws_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-214-scene' and s == 'source-ws-t300-214')
    v_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-214-scene' and s == 'source-quantangshi-226')
    for tok in ('群鷗', '為君', '盤飧', '盡餘杯'):
        if tok not in ws_s:
            bad.append(f'选本面要素「{tok}」未入 SCENE 选本引文（三面账硬卡）')
    for tok in ('羣鷗', '爲君', '盤餐', '盡餘杯'):
        if tok not in v_s:
            bad.append(f'卷页面要素「{tok}」未入 SCENE 卷页引文（三面账硬卡）')
    if '隔籬呼取盡餘桮' in ws_s or '隔籬呼取盡餘桮' in v_s:
        bad.append('存储面 桮 面混入了三面存原样引文（三面各从其录硬卡——桮只存在于存储/V018 面，本迁移引三面存原样面）')
    if '舍南舍北皆春水，……隔籬呼取盡餘桮。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引三面存原样面，句读式不重开')
    if '==[[客至（喜崔明府相過）]]==' not in cited:
        bad.append('锚点原面未入引文（V018 登记语对照硬卡）')
    if '锚点「==客至喜崔明府相過==」（不含作者名）' in cited:
        bad.append('V018 锚点括号脱落登记语重开了——本迁移引卷页原面带链带括号')
    # CITY：形制四件入引；locator 含不升格声明；蓬門只计数不得入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-214-city' and s == 'source-ws-t300-214')
    for tok in ('{{Other uses|客至 (宦儒章)|other=宦儒章詩}}', '{{VH1|客至}}',
                '| notes    = {{唐詩三百首}}', '[[Category:七言律詩]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（闭域判决硬卡）')
    if '不升格' not in next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-214-city' and s == 'source-ws-t300-214'):
        bad.append('CITY 引文 locator 须含「不升格」声明')
    if '貧女' in cited or '秦韜玉' in cited:
        bad.append('只计数件「貧女/秦韜玉」混入本迁移引文（蓬門两页闭域只计数硬卡）')
    # WORLD：四枚通鉴+两枚详注入引；窗口/只计数声明入 locator；诗面语不得入史源引文
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-214-world' and s == 'source-zizhi-tongjian-events')
    wq_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-214-world' and s == 'source-dushi-xiangzhu-05')
    for tok in ('周明府可去矣', '明府既不降', '劍南兵馬使徐知道反', '徐知道為其將李忠勇所殺'):
        if tok not in w_ex:
            bad.append(f'WORLD 通鉴引文缺要素「{tok}」（明府两处+剑南兵乱判决硬卡）')
    for tok in ('九日楊奉先㑹白水崔明府', '明府本謂太守唐直屬縣令矣'):
        if tok not in wq_ex:
            bad.append(f'WORLD 详注引文缺要素「{tok}」（称谓账首入册硬卡）')
    for tok in ('舍南', '舊醅', '盤飧市遠'):
        if tok in w_ex or tok in wq_ex:
            bad.append(f'WORLD 史源引文混入诗面语「{tok}」（诗面/史面各归各源硬卡）')
    if '崔仁師' in cited:
        bad.append('「崔仁師」（喜崔籍贯撞——只计数）混入引文——负扫硬断言失效')
    w_loc = next(loc for c, src, loc, _ in CITATIONS
                 if c == 'claim-bg-214-world' and src == 'source-zizhi-tongjian-events')
    for tok in ('永昌元年', '開元十五年', '寶應元年'):
        if tok not in w_loc:
            bad.append(f'WORLD locator 须点出{tok}窗口')
    if '不考其人' not in next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-214-world' and s == 'source-dushi-xiangzhu-05'):
        bad.append('WORLD 详注 locator 须含「不考其人」声明')
    # PERSON：两史各要素入引；严武奏段零入引（在册零重开硬卡）
    p_j = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-214-person' and s == 'source-jiutangshu-dufu')
    p_x = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-214-person' and s == 'source-xintangshu-wenyi')
    for tok in ('甫性褊躁無器度', '醉登武之牀', '嚴挺之乃有此兒', '武雖急暴，不以為忤', '浣花里種竹植樹', '田夫野老相狎'):
        if tok not in p_j:
            bad.append(f'PERSON 旧史引文缺要素「{tok}」（首入册硬卡）')
    for tok in ('褊躁傲誕', '嘗醉登武床', '瞪視曰：「嚴挺之乃有此兒！」', '武亦暴猛', '中銜之',
                '渾涵汪茫', '沾丐後人多矣', '未有如子美者'):
        if tok not in p_x:
            bad.append(f'PERSON 新史引文缺要素「{tok}」（首入册/同事两形硬卡）')
    if '嚴武鎮成都，奏為節度' in cited:
        bad.append('V016/V022/V023/V024 在册严武奏段重开了——本迁移不引此段')
    # 判例只引不重开
    check_not_reopen(cited, (
        '舍南舍北皆春水，……隔籬呼取盡餘桮。', '锚点「==客至喜崔明府相過==」（不含作者名）',
        '戍鼓斷人行，……況乃未休兵。', '锚点「==月夜憶舍弟==」（不含作者名）',
        'header author=杜甫', '| author   = 杜甫', '嚴武鎮成都，奏為節度', '時所在寇奪', '甫家寓鄜',
        '十五載，禄山䧟京師', '大曆中，出瞿唐', '戎馬關山北', '吳楚東南坼',
        '昔聞洞庭水', '凝碧池', '{{Textquality|50%}}{{唐詩三百首}}↑ [[全唐詩/卷539#風雨',
        '近鄉情更怯', '世號「詩史」。', '九節度之潰於相州也', '大風忽起，吹沙拔木',
        '關畿亂離', '兒女餓殍者數人。'), bad)
    check_shape(BG_LINES, {'bg-214-scene': (1, 2), 'bg-214-city': (3, 4),
                           'bg-214-world': (5, 6), 'bg-214-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-214-ws', 8, bad)
    # 恰新建 source 一枚（选本页源第一枚 for 214）
    check_sources(sql, rb, ['source-ws-t300-214'],
                  ('source-quantangshi-226', 'source-zizhi-tongjian-events',
                   'source-jiutangshu-dufu', 'source-xintangshu-wenyi',
                   'source-dushi-xiangzhu-05'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=8)
    check_no_cast(sql, ('work-t300-214',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '异文三面',              # SCENE 三面见证第一枚
        '存储面即选本 json 面',  # SCENE
        '只登记不裁决',          # SCENE
        '不重开 V018 text 判定',  # SCENE 折叠账外一字
        '正文第二引第二十九例',  # SCENE
        '恰新建 source-ws-t300-214',  # CITY
        '无评级页',              # CITY
        '不升格',                # CITY V048
        '同字两界第二十六形态',  # WORLD
        '崔明府何人不考',        # WORLD
        '寶應元年',              # WORLD
        '对照判决，非史实因果',  # WORLD
        '首入册',                # PERSON
        '对照非主张',            # PERSON
        '不铸年代',              # PERSON 次序非纪年
        '读法声明',
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 81, bad)
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-sql', required=True)
    ap.add_argument('--out-rollback', required=True)
    ap.add_argument('--dry-run', action='store')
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
        print(f'dry-run: sql {len(sql)} B, rollback {len(rb)} B — 引文 25 切片逐字过审且全部进引文；'
              f'V018 存储八行=选本 json 拆四逐字断言+卷页行1/行2=存储拼合逐字断言+末行杯/桮'
              f'一字差断言+卷226 桮恰零断言+选本面 2/4/5/8 差行断言+选本页零 {{{{另}}}}/{{{{*}}}}'
              f'标记断言+全页无 Textquality 断言+锚原面恰一断言（**异文三面见证第一枚·选本 json '
              f'定読第一枚**）；四处年标题窗口断言（永昌元年/開元十五年/寶應元年七六二——'
              f'明府两处/徐知道两枚）；负证机器复查五层（通鉴诗面语七针全零+明府恰2/嚴武恰9'
              f'四卷闭域/徐知道恰2在222/喜崔恰1只计数/全唐诗三面用字卷分布六针断言/史部十五'
              f'针各恰一各在其书+嚴挺之语恰二恰分两书断言/ws320 页消歧帽恰18+VH1恰24=Vtext页集+notes裸挂恰16+无评级恰37'
              f'+七律类目恰38+简体唐诗恰34+杜甫恰7+蓬門两页闭域+四净句闭域恰本页+fetch 226 在册行'
              f'断言，快照变动即中止）；前提全库查重硬卡九件（严武奏段四迁移在册零重开）+二十八'
              f'首引句零域断言+新源未立前提（source-ws-t300-214 零域）断言；SCENE 两面要素入引'
              f'+V018 句读式零重开断言+锚原面入引与登记语零重开断言；CITY 四形制件入引+「不升格」'
              f'硬卡+貧女/秦韜玉只计数不入引断言；WORLD 六要素入引+诗面语零混入断言+崔仁師零入'
              f'引硬断言+窗口/不考其人声明入 locator；PERSON 旧史六要素+新史八要素（登床两形）入引硬卡+严武'
              f'奏段零入引硬断言；判例只引不重开断言（含 V018/V020/V027/V016/V019/V026/V073/V080 '
              f'诸句在内）；八句 2/2/2/2 形制断言；零 KNOWN 反向断言；恰新建 source 一枚正反断言+'
              f'回滚恰删此一枚断言+既有五源零删除断言；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
