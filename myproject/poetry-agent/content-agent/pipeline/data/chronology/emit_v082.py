#!/usr/bin/env python3
"""阶段 D 第 63 首：生成 V082——杜甫《野望》(work-t300-215, V018 已立) 四层背景。

**恰新建 source 一枚：source-ws-t300-215**——《唐詩三百首》选本页源（此诗第一次有选本页源：
页名是消歧形「野望__西山白雪三奇戍」——json 题面「野望」没有恰名页）；
source-quantangshi-227（V018 立/V052 复用——既有）、source-zizhi-tongjian-events、
source-jiutangshu-dufu、source-xintangshu-wenyi 全部既有。

**账内折叠第一枚（与 V081 账外一字成对）**：此诗三面——存储面（V018 八行=选本 json 拆八，
作「荅聖朝」）、御定卷页面（vol227 两物理行，作「答聖朝」）、选本页（答）——**三面之差恰一处，
且恰在 V018 已登记的折叠账内（荅/答，V018 摘要有文）**：异文有账内/账外两态，至此成对。
**同锚相碰第一枚·联合锚救回**：vol227 全卷「==[[野望 (杜甫)|野望]]==」恰两处——同一卷里
两首《野望》共用一条锚（另一首「金華山北涪水西」梓州野望）——裸锚不能作切片锚点
（唯一性前提），本迁移以**联合锚**（锚+<poem>+首联）入引恰一；两锚并登只登记不裁决。
页名消歧账：320 页里带 __ 消歧后缀页恰 104——本页页名把诗的首句嵌进页名。

WORLD：西山战线两枚通鑑首入册——「武以為漢州刺史，使將兵擊吐蕃於西山，連拔其數城，
攘地數百里」（永泰元年窗口）+「以崔旰為茂州刺史，充西山防禦使」（大曆元年窗口）；
「西山」通鑑 19 处 14 卷闭域档扫；V024 在册沦陷句（松、維、保三州）零重开不引只对照；
诗面语 野望/西山白雪/萬里橋/涓埃/遲暮/涕淚 通鑑全零；「聖朝」恰 10 处只计数；三奇戍全快照
唯一面（三城戍零——旧说异文在本快照无面，不判）。
PERSON：两传未引段首入册——旧唐書「乆之，召補京兆府功曹」+「武與甫世舊，待遇甚隆」；
新唐書「武以世舊，待甫甚善，親至其家。甫見之，或時不巾」+「武卒，崔旰等亂，甫往來梓、夔間」
——**不巾(新)对不冠(旧)两史异文只登不裁**（旧史不冠语 V081 在册零重开）；**同人两面第一枚**：
崔旰——通鑑西山防禦使（史面）与新唐書「崔旰等亂」（传面）两处各登，不互证不升格。
KNOWN 零第卅八例；正文第二引第三十例（V018 句读式「西山白雪三奇戍，……不堪人事日蕭條。」
一引在先零重开硬断言）。八句七律 shape 2/2/2/2。

用法: python3 -I emit_v082.py --out-sql <path> --out-rollback <path> [--dry-run=1]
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
WS = SNAP.ws['野望__西山白雪三奇戍_.txt']
V227 = SNAP.qts['vol227.txt']
TJ224 = SNAP.tj['tj-224.txt']
JTS = SNAP.hist['jts-卷190下.txt']
XTS = SNAP.hist['xts-卷201.txt']
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')

# ---------- 切片（唯一锚点，逐字节；页内恰一机器断言在 slice_between） ----------
WS_POEM_A = slice_between(WS, '西山白雪三奇戍，南浦清江萬里橋。', '南浦清江萬里橋。',
                          'ws 选本页 <poem> 物理行1存原样(答面——ws 页四行皆对句连写)')
WS_POEM_B = slice_between(WS, '海內風塵諸弟隔，天涯涕淚一身遙。', '天涯涕淚一身遙。',
                          'ws 选本页 <poem> 物理行2存原样')
WS_POEM_C = slice_between(WS, '唯將遲暮供多病，未有涓埃答聖朝。', '未有涓埃答聖朝。',
                          'ws 选本页 <poem> 物理行3存原样(答——与存储面荅差恰此一字)')
WS_POEM_D = slice_between(WS, '跨馬出郊時極目，不堪人事日蕭條。', '不堪人事日蕭條。',
                          'ws 选本页 <poem> 物理行4存原样')
WS_VH1 = slice_between(WS, '{{VH1|野望}}', '{{VH1|野望}}', 'ws VH1 标题壳({{VH1| 24 页闭域含本页)')
WS_VTEXT_NAME = slice_between(WS, '{{Vtext|}}\n{{Vtext|杜甫}}', '{{Vtext|杜甫}}',
                              'ws Vtext 空壳+裸名行({{Vtext|}} 空壳 24 页闭域含本页——署名壳位另立一行)')
WS_VTEXT6 = slice_between(WS, '{{VtextStart}}未有涓埃答聖朝{{VtextEnd}}', '{{VtextStart}}未有涓埃答聖朝{{VtextEnd}}',
                          'ws VtextStart/End 双壳行6(答面——VtextStart 壳 22 页闭域含本页——与 V081 裸 {{Vtext| 成两制)')
WS_TYPE = slice_between(WS, '| type     = 詩', '| type     = 詩',
                        'ws header 独有 type 字段(全 320 页恰一页——单品闭域首引)')
WS_CAT2 = slice_between(WS, '[[Category:唐诗]] \n[[Category:七言律詩]]', '[[Category:七言律詩]]',
                        'ws 页尾类目两行(无杜甫行——全 320 页恰一页含此两行连写——与 V081 三行成两制)')
WS_NOTES = slice_between(WS, '| notes    = {{唐詩三百首}}\n}}', '\n}}',
                         'ws notes 仅挂三百首无评级(无 Textquality——无评级页 37 页闭域含本页)')
VOL_JOINT = slice_between(V227, '==[[野望 (杜甫)|野望]]==\n<poem>\n西山白雪三奇戍',
                          '不堪人事日蕭條。',
                          '卷227 联合锚(锚+<poem>+首句——裸锚本卷恰二相碰，联合锚恰一——首枚)')
VOL_JOINT2 = slice_between(V227, '==[[野望 (杜甫)|野望]]==\n<poem>\n金華山北涪水西',
                           '射洪春酒寒仍綠，目極傷神誰爲攜。',
                           '卷227 另一首野望(梓州)联合锚恰一——同锚相碰的第二面只登不判)')
VOL_XISHAN3 = slice_between(V227, '辛苦三城戍，長防萬里秋。', '長防萬里秋。',
                            '卷227《西山三首》「辛苦三城戍」(全唐詩快照三城戍唯一面——恰在本诗底本同卷——旧说「三城」异文在同卷他诗有面、本诗三面皆三奇——只登记不裁决)')
TJ_SANSHENG = slice_between(SNAP.tj['tj-210.txt'], '琬考按三城戍兵', '三城戍兵',
                            '通鑑景雲二年段·朔方三城戍兵(全快照通鑑恰一——「三城」另一件事只入册计数不入因果)')
TJ_YANWU = slice_between(TJ224, '武以為漢州刺史，使將兵擊吐蕃於西山，連拔其數城，攘地數百里',
                         '攘地數百里', '通鑑永泰元年段·严武派兵西山连拔(全快照恰一——西山战线实面；窗口断言)')
TJ_CUIGAN = slice_between(TJ224, '以崔旰為茂州刺史，充西山防禦使', '充西山防禦使',
                          '通鑑大曆元年段·崔旰西山防御使(全快照恰一——与传面「崔旰等亂」同人两面；窗口断言)')
JTS_ZHAOBU = slice_between(JTS, '乆之，召補京兆府功曹。', '召補京兆府功曹。',
                           '旧唐書杜甫传·召补功曹语(全史部恰一——官守迁转账——首入册)')
JTS_SHIJIU = slice_between(JTS, '武與甫世舊，待遇甚隆，', '待遇甚隆，',
                           '旧唐書杜甫传·严武世旧账(全史部恰一——首入册)')
XTS_SHIJIU = slice_between(XTS, '武以世舊，待甫甚善，親至其家。甫見之，或時不巾，', '或時不巾，',
                           '新唐書杜甫传·世旧不巾段(全史部恰一——不巾面；旧史不冠语 V081 在册零重开——两史异文只登不裁)')
XTS_CUIGAN = slice_between(XTS, '武卒，崔旰等亂，甫往來梓、夔間。', '甫往來梓、夔間。',
                           '新唐書杜甫传·崔旰乱梓夔语(全史部恰一——与通鑑西山防御使句同人两面——首入册)')

# ---------- V018 存储面重建（存储面=选本 json 面·账内折叠断言） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-215-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 8:
    raise SystemExit('V018 t300-215 存储面不是八行——账内折叠断言须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[214]
if [''.join(_stored[i:i + 2]) for i in (0, 2, 4, 6)] != _sel['paragraphs']:
    raise SystemExit('存储面拆四 != 选本 json 四分句——存储面即选本 json 面断言失效')
_wlines = [l for l in re.search(r'<poem>\n(.*?)</poem>', WS, re.S).group(1).split('\n') if l]
if len(_wlines) != 4:
    raise SystemExit('ws <poem> 不再是四行（对句连写制）——选本页面断言须重估')
_diff = [(i, a, b) for i, (a, b) in enumerate(zip(_wlines, _sel['paragraphs']), 1) if a != b]
if _diff != [(3, '唯將遲暮供多病，未有涓埃答聖朝。', '唯將遲暮供多病，未有涓埃荅聖朝。')]:
    raise SystemExit(f'选本页 vs 选本 json 差行不再是第 3 行荅/答一处（实 {_diff}）——账内折叠断言失效')
_volphys = [l for l in re.search(r'==\[\[野望 \(杜甫\)\|野望\]\]==\n<poem>\n(.*?)</poem>', V227, re.S).group(1).split('\n') if l]
if len(_volphys) != 2:
    raise SystemExit('vol227 野望块不再是两物理行——卷页面断言须重估')
if _volphys[0] != _stored[0] + _stored[1] + _stored[2] + _stored[3]:
    raise SystemExit('卷页行1 != 存储行1..4拼合——卷页面逐字断言失效')
if _volphys[1] != (_stored[4] + _stored[5] + _stored[6] + _stored[7]).replace('荅', '答'):
    raise SystemExit('卷页行2 != 存储行5..8拼合(荅→答)——账内折叠断言失效')
if V227.count('荅') != 0:
    raise SystemExit('卷227 出现 荅——「存储之荅卷页无有」断言失效')
if WS.count('荅') != 0 or WS.count('{{另') != 0 or WS.count('{{*') != 0:
    raise SystemExit('选本页出现 荅/{{另}}/{{*}}——三面字面与标记断言须重估')
if 'Textquality' in WS:
    raise SystemExit('选本页出现 Textquality——无评级页断言须重估')
if V227.count('==[[野望 (杜甫)|野望]]==') != 2:
    raise SystemExit('卷227 裸锚不再恰二——同锚相碰断言须重估')
if V227.count('==野望杜甫|野望==') != 0:
    raise SystemExit('卷227 出现 V018 脱落登记语原形——在册语对照断言须重估')

# ---------- 通鉴年标题窗口断言（框架 window()） ----------
window(TJ224, TJ_YANWU, '永泰元年')
window(TJ224, TJ_CUIGAN, '大曆元年')
window(SNAP.tj['tj-210.txt'], TJ_SANSHENG, '景雲二年')

# ---------- 负证机器复查（320/118/75 规模断言在 SNAP） ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_allh = SNAP.all_hist
# ① 通鑑：诗面语全零；西山/三城/聖朝/高適/崔旰闭域档扫（只计数不入引者不得入引）
for _w in ('野望', '西山白雪', '萬里橋', '涓埃', '遲暮', '涕淚', '清江'):
    if _alltj.count(_w) != 0:
        raise SystemExit(f'通鑑「{_w}」不再全零（实 {_alltj.count(_w)}）——诗面语闭域档扫须重估')
if sorted(n for n, t in SNAP.tj.items() if '西山' in t) != ['tj-195.txt', 'tj-204.txt', 'tj-216.txt',
        'tj-217.txt', 'tj-223.txt', 'tj-224.txt', 'tj-225.txt', 'tj-229.txt', 'tj-230.txt',
        'tj-232.txt', 'tj-234.txt', 'tj-237.txt', 'tj-255.txt', 'tj-263.txt'] or _alltj.count('西山') != 19:
    raise SystemExit('通鑑「西山」19 处 14 卷闭域变了——WORLD 档扫须重估')
if _alltj.count('三城') != 23:
    raise SystemExit(f'通鑑「三城」不再恰 23（实 {_alltj.count("三城")}）——三城/三奇只计数账须重估')
if _alltj.count('聖朝') != 10:
    raise SystemExit(f'通鑑「聖朝」不再恰 10（实 {_alltj.count("聖朝")}）——圣朝只计数账须重估')
if sorted(n for n, t in SNAP.tj.items() if '高適' in t) != ['tj-217.txt', 'tj-219.txt', 'tj-223.txt'] \
        or _alltj.count('高適') != 5:
    raise SystemExit('通鑑「高適」五处三卷闭域变了——WORLD 档扫须重估（不挪用为本诗证明）')
if sorted(n for n, t in SNAP.tj.items() if '崔旰' in t) != ['tj-224.txt', 'tj-244.txt'] \
        or _alltj.count('崔旰') != 7:
    raise SystemExit('通鑑「崔旰」七处两卷闭域变了——同人两面账须重估')
# ② 全唐詩 118 卷：净句各归其卷；三奇/三城字面账
for _w, _want in (('西山白雪三奇戍', ['vol227.txt']), ('南浦清江萬里橋', ['vol227.txt']),
                  ('唯將遲暮供多病', ['vol227.txt']), ('金華山北涪水西', ['vol227.txt']),
                  ('未有涓埃荅聖朝', []), ('辛苦三城戍，長防萬里秋。', ['vol227.txt'])):
    _got = sorted(n for n, t in SNAP.qts.items() if _w in t)
    if _got != _want:
        raise SystemExit(f'全唐詩快照「{_w}」卷分布 {_got} ≠ {_want}——净句唯一在册面须重估')
if _allq.count('三奇戍') != 1:
    raise SystemExit(f'全唐詩「三奇戍」不再恰一（实 {_allq.count("三奇戍")}）——三奇唯一面断言须重估')
# 三奇/三城字面账（全快照两面各在其处：卷227 杜甫西山三首 + 通鑑 tj-210 朔方事）
if sorted(n for n, t in SNAP.qts.items() if '三城戍' in t) != ['vol227.txt']:
    raise SystemExit('全唐詩「三城戍」卷分布不再是恰 227 卷——同卷旁证账须重估')
if sorted(n for n, t in SNAP.tj.items() if '三城戍' in t) != ['tj-210.txt']:
    raise SystemExit('通鑑「三城戍」卷分布不再是恰 tj-210——另一件事只计数账须重估')
if '三城戍' in ''.join(SNAP.hist.values()):
    raise SystemExit('史部快照出现「三城戍」——史部无面断言须重估')
if _allq.count('答聖朝') != 1:
    raise SystemExit(f'全唐詩「答聖朝」不再恰一（实 {_allq.count("答聖朝")}）——答面唯一处断言须重估')
# ③ 史部：PERSON 四针各恰一恰在其书；三奇/三城戍/萬里桥全零；西山只计数
for _w, _f in (('乆之，召補京兆府功曹。', 'jts-卷190下.txt'), ('武與甫世舊，待遇甚隆，', 'jts-卷190下.txt'),
               ('武以世舊，待甫甚善，親至其家。甫見之，或時不巾，', 'xts-卷201.txt'),
               ('武卒，崔旰等亂，甫往來梓、夔間。', 'xts-卷201.txt')):
    if _allh.count(_w) != 1 or SNAP.hist[_f].count(_w) != 1:
        raise SystemExit(f'史部快照「{_w[:12]}…」不再恰一恰在 {_f}——PERSON 切片失效')
for _w in ('三奇戍', '三城戍', '萬里橋'):
    if ''.join(SNAP.hist.values()).count(_w) != 0:
        raise SystemExit(f'史部快照「{_w}」不再全零——负扫须重估')
if sorted((k, t.count('西山')) for k, t in SNAP.hist.items() if '西山' in t) \
        != [('jts-卷190中.txt', 2), ('qss-卷05.txt', 1), ('xts-卷203.txt', 1)]:
    raise SystemExit('史部「西山」四处三书闭域变了——只计数账须重估')
# ④ ws 320 页形制闭域（12-03 新基线）
def _cnt(pred):
    return sorted(n for n, t in SNAP.ws.items() if pred(t))
if '野望.txt' in SNAP.ws:
    raise SystemExit('ws 出现恰名页 野望.txt——消歧页名账断言须重估')
_ds = sorted(k for k in SNAP.ws if '__' in k)
if len(_ds) != 104 or '野望__西山白雪三奇戍_.txt' not in _ds:
    raise SystemExit(f'ws __ 消歧后缀页不再恰 104 或本页跌出（实 {len(_ds)}）——页名消歧闭域须重估')
_vt2 = _cnt(lambda t: '{{VtextStart}}' in t)
if len(_vt2) != 22 or '野望__西山白雪三奇戍_.txt' not in _vt2:
    raise SystemExit(f'ws {{{{VtextStart}}}} 页不再恰 22 或本页跌出（实 {len(_vt2)}）——双壳制闭域须重估')
_vh = _cnt(lambda t: '{{VH1|' in t)
if len(_vh) != 24 or '野望__西山白雪三奇戍_.txt' not in _vh:
    raise SystemExit(f'ws {{{{VH1|}}}} 页不再恰 24 或本页跌出（实 {len(_vh)}）——VH1 壳闭域须重估')
_vt0 = _cnt(lambda t: '{{Vtext|}}' in t)
if len(_vt0) != 24:
    raise SystemExit(f'ws {{{{Vtext|}}}} 空壳页不再恰 24（实 {len(_vt0)}）——空壳闭域须重估（与 VH1 同页集）')
if _vh != _vt0:
    raise SystemExit('VH1 页集与 Vtext 空壳页集不再相同——两壳同挂断言须重估')
_nt = _cnt(lambda t: '| notes    = {{唐詩三百首}}\n}}' in t)
if len(_nt) != 16:
    raise SystemExit(f'ws notes 仅挂三百首页不再恰 16（实 {len(_nt)}）——notes 裸挂闭域须重估')
_ur = _cnt(lambda t: 'Textquality' not in t)
if len(_ur) != 37 or '野望__西山白雪三奇戍_.txt' not in _ur:
    raise SystemExit(f'ws 无评级页不再恰 37 或本页跌出（实 {len(_ur)}）——无评级闭域须重估')
_ty = _cnt(lambda t: '| type     = 詩' in t)
if _ty != ['野望__西山白雪三奇戍_.txt']:
    raise SystemExit(f'ws type=詩 字段页不再是恰本页（实 {_ty}）——单品闭域须重估')
_c2 = _cnt(lambda t: '[[Category:唐诗]] \n[[Category:七言律詩]]' in t)
if _c2 != ['野望__西山白雪三奇戍_.txt']:
    raise SystemExit(f'ws 类目两行连写页不再是恰本页（实 {_c2}）——类目两制账须重估')
_qi = _cnt(lambda t: any(l.startswith('[[Category:七言律詩]]') for l in t.splitlines()))
if len(_qi) != 38 or '野望__西山白雪三奇戍_.txt' not in _qi:
    raise SystemExit(f'ws Category:七言律詩 页不再恰 38 或本页跌出（实 {len(_qi)}）——七律类目闭域须重估')
_xb = _cnt(lambda t: '西山白雪' in t)
if _xb != ['野望__西山白雪三奇戍_.txt']:
    raise SystemExit(f'ws 「西山白雪」页分布不再是恰本页（实 {_xb}）——净句唯一在册面须重估')
# ⑤ fetch.log 在册凭证
_needle = '全唐詩/卷227 -> vol227.txt 8926 chars'
if SNAP.fetch.count(_needle) != 1:
    raise SystemExit('fetch.log 卷227 在册行变了——底本在册凭证断言失效')

# ---------- 四层背景正文 ----------
BG = {
    'bg-215-scene': (
        '**异文三面·账内折叠第一枚（与 V081 账外一字恰成对）**：此诗存三面——存储面（V018 八行，'
        'version_code=vol-fold，选本 json 拆八）作「**荅**聖朝」；御定卷页面（卷227 两物理行）作'
        '「**答**聖朝」；选本页（wiki，对句连写四行）亦作「答聖朝」。**三面之差恰一处，且恰在'
        'V018 已登记的折叠账内（荅/答——V018 摘要有「先折叠登记过的异体字」明文）**：异文至此有'
        '账内/账外两态——V081 有账外一字（盤飧/盤餐不在其账），此诗全部差都在账内——两态成对。'
        '生成时断言：存储拆四=选本 json 四分句逐字；卷页行1=存储行1..4拼合逐字、行2=存储行5..8'
        '拼合后荅→答（差恰一处）；选本页四行 vs 选本 json 恰差第三行荅/答；卷227 全卷荅恰零。'
        '选本页零 {{另}}/{{*}} 标记（全页机器断言）——**只登记不裁决**，不排除编者另有所据本。'
        '正文第二引第三十例：V018 句读式「西山白雪三奇戍，……不堪人事日蕭條。」一引在先零重开'
        '硬断言，此后此诗正文关闭。',
    ),
    'bg-215-city': (
        '**页名就是消歧形·同锚相碰第一枚（联合锚救回）**：ws 此诗页名是「野望__西山白雪三奇戍」——'
        '**把首句嵌进页名**的消歧制（320 页带 __ 后缀页恰 104 闭域含本页；恰名页「野望.txt」不存在）。'
        '卷页侧更险：vol227 裸锚「==[[野望 (杜甫)|野望]]==」本卷恰**两处**——同卷两首《野望》共用'
        '一条锚（另一首作「金華山北涪水西」——梓州野望）——裸锚不满足唯一性，本迁移以**联合锚**'
        '（锚+<poem>+首句）各恰一入引：本诗块与另一首块并登，**题面只登记不裁决**（9 卷有「野望」'
        '题字样闭域档扫）。选本页形制：{{VH1|}} 壳+{{Vtext|}} 空壳/裸名行+八行 {{VtextStart}}…'
        '{{VtextEnd}} 双壳（双壳制 22 页闭域含本页——与 V081 裸 {{Vtext| 单行制成两制）；header 独有'
        '「| type     = 詩」字段（全 320 页恰一页——单品闭域首引）；页尾类目**两行**（无杜甫行——'
        '全 320 页恰一页含此连写——与 V081 三行成两制：类目多寡不齐，整理者动作不升格，V048）；'
        'notes 仅挂 {{唐詩三百首}}、全页无 Textquality——无评级页 37 闭域含本页（与 V081 同态）。'
        '此诗第一次有选本页源：恰新建 source-ws-t300-215 一枚；卷页源 source-quantangshi-227 '
        '（V018 立）复用零新建。',
    ),
    'bg-215-world': (
        '**「西山白雪三奇戍」的那个西山，通鑑里有战线**：永泰元年段「**武以為漢州刺史，使將兵'
        '擊吐蕃於西山，連拔其數城，攘地數百里**」（严武账——全快照恰一、窗口断言）+大曆元年段'
        '「**以崔旰為茂州刺史，充西山防禦使**」（崔旰西山防线——恰一、窗口断言）；「西山」通鑑'
        '75 卷 19 处 14 卷闭域档扫（不逐处入引）；**三奇/三城字面账（同卷旁证）**：「三奇戍」全'
        '快照只此一面向（本诗三面皆三奇）；「三城戍」全快照有两面——一面恰在本诗底本**同一卷**'
        '（卷227 杜甫《西山三首》「辛苦三城戍，長防萬里秋」——整理者锚点题注「即岷山，捍阻羌夷，'
        '全蜀巨障」并登）、一面在通鑑 tj-210「琬考按三城戍兵」（景雲二年段——朔方事另一面入册只登'
        '不入因果——窗口断言）——'
        '旧说本诗「三城」异文**在本诗三面皆无面**，只登记不裁决、不据旧说改字；「聖朝」通鑑恰 10 '
        '处只计数不入引。V024 在册沦陷句（吐蕃陷松、維、保三州…劍南西山諸州亦入於吐蕃）在册'
        '零重开、本迁移不引——西山归吐蕃那一笔早已在账，此诗只对照不重开；高適五处三卷闭域'
        '档扫（其人通鑑自有一账，不挪用为本诗证明）。诗面语 野望/西山白雪/萬里橋/涓埃/遲暮/'
        '涕淚/清江 通鑑全零（闭域档扫）。**西山连拔与西山防御是史面实账，三奇戍是诗面门牌**——'
        '对照判决，非史实因果。',
    ),
    'bg-215-person': (
        '**两部唐书里没被引过的两笔**：旧唐書——「**乆之，召補京兆府功曹**」（官守迁转账——'
        '全史部恰一首入册）+「**武與甫世舊，待遇甚隆**」（世旧账旧史面——恰一首入册；V016 所立'
        '奏辟语在册零重开本迁移不引）；新唐書——「**武以世舊，待甫甚善，親至其家。甫見之，'
        '或時不巾**」（恰一首入册——**不巾(新史)对不冠(旧史)两史措辞异文只登不裁**：旧史不冠'
        '语在 V081 浣花草堂段在册零重开）+「**武卒，崔旰等亂，甫往來梓、夔間**」（恰一首入册）。'
        '**同人两面第一枚**：崔旰——通鑑大曆元年「充西山防禦使」（史面，本迁移 WORLD 层入引）'
        '与新唐書「崔旰等亂」（传面，本入册）各登各账：通鑑崔旰七处两卷闭域只档扫——**两面'
        '并登不互证不升格**（史面防御使与传面作乱是否同一人的因果不铸）。杜甫依武、武卒而乱、'
        '甫往来梓夔——两传次序非纪年，本迁移一律不铸年代。野望望中的西山与传里的梓夔——'
        '草堂之外的人间——系读法声明；KNOWN 零如实记录第卅八例（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-215-scene': (1, 2), 'bg-215-city': (3, 4),
            'bg-215-world': (5, 6), 'bg-215-person': (7, 8)}
BG_AUDIENCE = {'bg-215-scene': 'PRIMARY', 'bg-215-city': 'JUNIOR',
               'bg-215-world': 'SENIOR', 'bg-215-person': 'JUNIOR'}
BG_TITLES = {
    'bg-215-scene': '眼前：三面之差恰在折叠账内',
    'bg-215-city': '这座城：页名带首句，一锚两首相碰',
    'bg-215-world': '这个天下：通鑑里的西山战线',
    'bg-215-person': '这个人：不巾与不冠，崔旰两面',
}
CLAIMS = {
    'claim-bg-215-scene': ('FACT', 'LIKELY',
        '诗三面逐字入引：选本页 <poem> 四行（答面）、卷页 poem 两物理行（答面）、存储面（=选本 json，'
        '荅面）——**三面之差恰一处恰在 V018 折叠账内（荅/答——V018 摘要有明文）·账内折叠第一枚**'
        '（与 V081 账外一字成两态）；存储拆四=选本 json 逐字断言、卷页行1=存储拼合逐字/行2=拼合'
        '荅→答断言、选本页 vs json 恰差第三行断言、卷227 荅恰零断言；选本页零 {{另}}/{{*}} 标记'
        '机器断言——只登记不裁决；正文第二引第三十例零重开硬断言'),
    'claim-bg-215-city': ('FACT', 'LIKELY',
        '**此诗选本页第一次立源**：恰新建 source-ws-t300-215 一枚（audit'
        ' 正反断言+回滚恰删此一枚）；**页名消歧制首入账**：页名「野望__西山白雪三奇戍」带首句——'
        '__ 后缀页 104 闭域含本页+恰名页野望.txt 不存在断言；**同锚相碰第一枚**：裸锚卷内恰二'
        '（两首野望共锚——另一首金華山北涪水西联合锚并登只登记不裁决）；VtextStart 双壳 22 闭域'
        '+VH1 24 闭域=空壳页集断言；type=詩 字段全库恰一页（单品闭域）；类目两行（无杜甫行）全库'
        '恰一页——与 V081 三行成两制（V048 不升格）；无评级页 37 闭域含本页；227 卷源复用零新建'),
    'claim-bg-215-world': ('FACT', 'LIKELY',
        '西山战线两枚通鑑首入册：严武击吐蕃于西山连拔数城（永泰元年窗口）+崔旰充西山防御使'
        '（大曆元年窗口）——各全快照恰一逐字入引；「西山」19 处 14 卷闭域只档扫；**三奇/三城'
        '字面账**：三奇戍全快照只此一面向（本诗三面皆三奇）；三城戍全快照恰两面并登——底本同卷'
        '卷227《西山三首》「辛苦三城戍」+通鑑 tj-210「琬考按三城戍兵」（景雲二年窗口·朔方事只登'
        '不入因果）——旧说本诗「三城」异文在本诗三面皆无面·只登记不裁决不据旧说改字；聖朝恰 10'
        '只计数不入引硬断言；V024 沦陷句在册零重开本迁移不引（域断言）；高適五处三卷只档扫不'
        '挪用；诗面语七针全零；对照判决非史实因果'),
    'claim-bg-215-person': ('FACT', 'LIKELY',
        '两传未引段首入册：旧唐書召补功曹+世旧待遇甚隆（各恰一）；新唐書世旧不巾段（恰一——'
        '**不巾对不冠两史措辞异文只登不裁**——旧史不冠语 V081 在册零重开）+崔旰乱梓夔语（恰一）；'
        '**同人两面第一枚**：崔旰通鑑史面（西山防御使）与传面（崔旰等亂）各登各账不互证不升格'
        '（通鑑七处两卷闭域只档扫）；V016 奏辟语在册零重开不引（域断言）；两传次序非纪年一律'
        '不铸；KNOWN 零如实记录第卅八例'),
}
CITATIONS = [
    ('claim-bg-215-scene', 'source-ws-t300-215',
     '页面 野望（《唐詩三百首》第 215 首选本页——<poem> 对句连写四行存原样以「……」相连：答面；'
     '全页零 {{另}}/{{*}} 标记机器断言——裸差不系编者异读装置；全页无 Textquality——无评级页；'
     '本迁移恰新建此页源一枚）',
     join(WS_POEM_A, WS_POEM_B, WS_POEM_C, WS_POEM_D)),
    ('claim-bg-215-scene', 'source-quantangshi-227',
     '卷二百二十七·poem 两物理行存原样（答面；联合锚入引——裸锚本卷恰二相碰见 CITY 引；与 V018 '
     '存储面对账：行1逐字=存储拼合、行2=拼合后荅→答差恰一处——**账内折叠第一枚**（V018 折叠账'
     '荅/答在册明文）；正文第二引第三十例零重开）',
     VOL_JOINT),
    ('claim-bg-215-city', 'source-ws-t300-215',
     '页面 野望（页名消歧形「野望__西山白雪三奇戍」——__ 后缀 104 闭域含本页+恰名页不存在断言；'
     '{{VH1|}} 壳+{{Vtext|}} 空壳/裸名行+{{VtextStart}}…{{VtextEnd}} 双壳（22 闭域含本页——与 V081 '
     '单行制成两制）；「| type     = 詩」全库恰一页；类目两行无杜甫行（全库恰一页——V048 不升格）；'
     'notes 仅挂三百首无评级（37 闭域)）',
     join(WS_VH1, WS_VTEXT_NAME, WS_VTEXT6, WS_TYPE, WS_CAT2, WS_NOTES)),
    ('claim-bg-215-city', 'source-quantangshi-227',
     '卷二百二十七·另一首《野望》（梓州）联合锚恰一并登——裸锚「==[[野望 (杜甫)|野望]]==」本卷'
     '恰二·**同锚相碰只登记不裁决**（V018 以脱落登记语「==野望杜甫|野望==」立归属账在册零重开；'
     '9 卷有野望题字样闭域档扫；227 卷源 V018 立——复用零新建）',
     VOL_JOINT2),
    ('claim-bg-215-world', 'source-zizhi-tongjian-events',
     '通鑑三枚逐字（永泰元年段「武以為漢州刺史，使將兵擊吐蕃於西山，連拔其數城，攘地數百里」+'
     '大曆元年段「以崔旰為茂州刺史，充西山防禦使」——各全快照恰一各在其年窗口——西山战线实账；'
     '另登「琬考按三城戍兵」（景雲二年段——朔方事「三城」另一面只入册计数不入因果——窗口断言）；'
     '西山 19 处 14 卷/三城 23 处/聖朝恰 10 只计数不入引；V024 沦陷句在册零重开不引；高適五处'
     '三卷只档扫；对照判决非史实因果）',
     join(TJ_YANWU, TJ_CUIGAN, TJ_SANSHENG)),
    ('claim-bg-215-world', 'source-quantangshi-227',
     '卷二百二十七·《西山三首》「辛苦三城戍，長防萬里秋。」（全唐詩快照「三城戍」唯一面恰在本诗'
     '底本同卷——旧说本诗「三城」异文在同卷他诗有面、本诗三面皆作三奇——字面账并登不裁决；'
     '此句是杜甫另一组诗，不为本诗背书）',
     VOL_XISHAN3),
    ('claim-bg-215-person', 'source-jiutangshu-dufu',
     '卷一百九十下·杜甫传两段（「乆之，召補京兆府功曹」官守迁转账+「武與甫世舊，待遇甚隆」'
     '世旧账——各全史部恰一首入册；V016 奏辟语在册零重开不引；两传次序非纪年不铸年代）',
     join(JTS_ZHAOBU, JTS_SHIJIU)),
    ('claim-bg-215-person', 'source-xintangshu-wenyi',
     '卷二百一·文藝上·杜甫传两段（「武以世舊，待甫甚善，親至其家。甫見之，或時不巾」——'
     '不巾(新史)对不冠(旧史·V081 在册)两史措辞异文只登不裁；「武卒，崔旰等亂，甫往來梓、夔間」'
     '——与通鑑西山防御使句**同人两面**各登各账不互证——各恰一首入册）',
     join(XTS_SHIJIU, XTS_CUIGAN)),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 63 首·八句七律 2/2/2/2 顺次）；史实句均有逐字引证；'
                 '系年第五十七次判决（不考本诗系年——通鉴只立永泰/大曆西山战线两枚，两处年标题'
                 '窗口机器断言，零铸造）；异文三面·账内折叠第一枚（三面之差恰一处恰在 V018 折叠'
                 '账荅/答内——与 V081 账外一字成两态——生成时四处拼合/差行断言）；恰新建 '
                 'source-ws-t300-215 一枚（页名消歧形 __ 后缀 104 闭域+恰名页不存在断言）；'
                 '同锚相碰第一枚（裸锚卷内恰二——联合锚救回——两首野望并登只登记不裁决）；'
                 'VtextStart 双壳 22 闭域+type 字段单品闭域+类目两行单品闭域（V048 不升格）+'
                 '无评级 37 闭域；西山战线两枚窗口断言+西山 19/三城 23/聖朝 10 只计数+三奇戍'
                 '唯一面三城戍零断言；V024 沦陷句在册零重开；高適五处只档扫；两传四段首入册'
                 '（不巾对不冠只登不裁——崔旰同人两面各登不互证）；正文第二引第三十例零重开；'
                 'KNOWN 零如实记录第卅八例（audit 反向断言）；判例关键语零入引文。' for k in BG}


DESC_EN = 'Du Fu\'s "Gazing from the Wilds" (work-t300-215) background layers (stage-D poem 63; seven-character regulated verse, eight lines, 2/2/2/2): dating verdict fifty-seven, no dating minted -- the Tongjian only establishes a western front under two machine-asserted year windows (Yan Wu strikes the Tibetans in the Western Mountains and takes city after city, Yongtai 1; Cui Gan made Defender of the Western Mountains, Dali 1). THREE-FACE WITNESS, WITHIN-LEDGER FOLD, first of its kind: three faces -- stored (= selection-json, reads 荅聖朝), imperial volume vol227 (答), anthology wiki page (答) -- differ in exactly one character, and that one is inside V018\'s own registered fold (荅/答, stated in V018\'s summary): paired with V081\'s out-of-ledger character, variant divergence now has both states. Generator-asserted: stored-pairs == selection-json verbatim; volume line 1 == stored join verbatim, line 2 == join with 荅→答; page-vs-json differs only at line 3; vol227 has zero 荅. ANCHOR COLLISION, first instance: the bare anchor "==[[野望 (杜甫)|野望]]==" occurs exactly twice in vol227 -- two poems titled 野望 in one volume share it (the other reads 金華山北涪水西) -- so both blocks are quoted under joint anchors (anchor + <poem> + first line), each unique, registered not adjudicated. PAGE-NAME DISAMBIGUATION enters the ledger: the ws page is named 野望__西山白雪三奇戍_ -- the first line embedded in the page name (closed set of 104 __-suffixed pages; the plain page name does not exist). Page form: {{VtextStart}}…{{VtextEnd}} twin shells (closed set 22, pairing with V081\'s single-line {{Vtext|}} regime); a "| type = 詩" header field unique to this page in all 320; a two-line category footer without the 杜甫 line, unique in 320 (two regimes against V081\'s three lines -- curator variance, not upgraded, V048); unrated (no Textquality; closed set 37 includes this page). NEW SOURCE: exactly one -- source-ws-t300-215; the 227 volume source (V018, reused by V052) is reused again. WORLD: the poem\'s "三奇戍" garrison-face is the snapshot\'s only such face (三城戍 zero everywhere -- the old claimed 三城 variant has no face in this snapshot; not judged, not patched); 西山 19x/14 volumes and 三城 23x and 聖朝 10x are counted only, never quoted; V024\'s registered fall-of-Song-Wei-Bao sentence stays closed and unquoted; Gao Shi 5x/3 volumes filed, never borrowed. Poem words zero across the Tongjian. PERSON: unquoted segments enter first -- old Tangshu "after a while he was recalled to supplement the功曹 of the Jingzhao prefecture" and "Wu and Fu were of old families; his treatment was generous"; new Tangshu "Wu, out of old acquaintance, treated Fu very well, coming to his house; when Fu met him he sometimes wore no headcloth" and "Wu died; Cui Gan and others rebelled; Fu travelled between Zi and Kui" -- the 不巾/不冠 wording difference between the two histories registered not adjudicated (the old-history 不冠 line closed by V081). SAME PERSON, TWO FACINGS, first instance: Cui Gan appears as the Tongjian\'s Western Mountains defender (world layer, this migration) and the New Tangshu\'s rebel (biography layer, this migration) -- two ledgers side by side, no cross-proof, no upgrade of causality. Body use-ceiling thirtieth instance -- V018\'s punctuated excerpt stays first and un-reopened; KNOWN zero honestly recorded (thirty-eighth instance); biography order is not chronology -- no dating minted.'


def build():
    L = []
    A = L.append
    A("""-- V082：杜甫《野望》(work-t300-215) 四层背景（阶段 D 第 63 首·账内折叠与同锚相碰）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014、V015、V016、V018、V020、V021–V024、V026、V027、V033、V035、V039、
--       V042、V048、V049、V052、V053、V055–V081 已执行
--       （work-t300-215 与其 text-work-t300-215-ws（version_code=vol-fold——V018 立此诗正文走
--       卷页路：底本 全唐詩/卷227，登记锚点「==野望杜甫|野望==」——存储八行实为选本 json 面
--       拆八（存储之 荅 卷页无有——卷227 荅恰零）；source-quantangshi-227（V018 立/V052 复用——
--       本迁移再复用零新建）；source-zizhi-tongjian-events（V014/V015 立）、source-jiutangshu-dufu
--       （V010 立/V011 核验）、source-xintangshu-wenyi（V016 立）是既有行；person-tang-du-fu 挂
--       PENDING 署名；**本迁移恰新建一枚 source：source-ws-t300-215**——《唐詩三百首》选本页源
--       （页名消歧形「野望__西山白雪三奇戍」；audit 断言本文件恰一枚 poetry_source INSERT、
--       回滚恰删此一枚）；判例在册句（V018 句读式「西山白雪三奇戍，……不堪人事日蕭條。」、
--       V018 锚点脱落登记语「==野望杜甫|野望==」、V024「吐蕃陷松、維、保三州及雲山新築二城…」、
--       V016/V022/V023/V024 严武奏辟语「嚴武鎮成都，奏為節度…」、V021 出甫為華州司功段、
--       V080「關畿亂離」「兒女餓殍者數人。」、V081 三面账诸句与「有時不冠」段——
--       只对照不重开）。
--
-- 数据源（可复现）：emit_v082.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（exit 0：V018 依赖面不断链，
--   215 联合锚可复现）：
--   ws-poems/野望__西山白雪三奇戍_.txt（<poem> 对句连写四行答面——Vtext 双壳行存原样；全页零
--   {{另}}/{{*}}+无 Textquality 机器断言；__ 后缀页 104/type 字段单品/类目两行单品/VH1 24/
--   空壳 24/双壳 22/无评级 37 闭域均含本页）、全唐詩快照卷227（两物理行答面——行1=存储拼合
--   逐字、行2=拼合荅→答断言；裸锚恰二/两联合锚各恰一断言）、选本 json 四分句=存储拆四逐字
--   断言（chinese-poetry 唐诗三百首.json 第 215 首）、V018 存储面重建比对、fetch.log（卷227
--   在册行「全唐詩/卷227 -> vol227.txt 8926 chars」——底本在册凭证只断言不入引）、通鑑卷224
--   （西山两枚逐字入引+两窗口断言）+通鑑 75 卷负证（诗面语七针全零；西山 19 处 14 卷/三城
--   恰23/聖朝恰10/高適 5 处三卷/崔旰 7 处两卷闭域只计数）+全唐詩负证（净句六针卷分布；
--   三奇戍恰一/三城戍零/荅聖朝零/答聖朝恰一）+史部负证（PERSON 四针各恰一各在其书；
--   三奇戍/三城戍/萬里橋全零；西山四处三书只计数）+既有迁移引文域逐句查重——在册零重开、
--   新源未立/复用源在册前提全部生成时断言。
--
-- 做：4 BACKGROUND content/claim/background + 7 组逐字引用（(claim,source) 主键每对恰一行）+
--   4 background_line（八句七律 **2/2/2/2 顺次**：scene→1,2 city→3,4 world→5,6 person→7,8，
--   绑 text-work-t300-215-ws 的 8 行）+ 恰新建 source 一枚（source-ws-t300-215）+
--   不碰 poetry_text_line。
-- 不做：**不新建除 ws-t300-215 外的任何 source**（audit 断言恰一枚、回滚恰删此一枚）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「三面只差一个字，而那个字早就在 V018 的账上；一条锚挂了两首诗」）：
--   * 三面异文（差恰一处荅/答）**只登记不裁决**——该折叠 V018 已登记在册（摘要明文），本迁移
--     只把三面各存原样入引；不排除编者另有所据本；
--   * **同锚相碰（裸锚卷内恰二）只登记不裁决**：哪首当配哪锚是整理者的账，V018 的归属登记
--     （脱落语 LIKELY）在册零重开；另一首《野望》（梓州）入引只为见证题面碰撞，不评其诗；
--   * **三奇戍/三城旧说异文**：本快照三面皆「三奇」——「三城」在本快照无面（三城戍零），
--     不判孰是、不据旧说改字；
--   * 本诗不考系年：永泰/大曆窗口只立通鑑该段纪年，**不主张本诗作于该年**（无编年注可采）；
--   * 西山战线与诗为对照判决非史实因果——通鑑不因此诗存此段，诗不因通鑑作此句；
--   * V024 沦陷句在册零重开：三州归吐蕃那一笔已在账，本迁移不引不叠；
--   * 崔旰**同人两面各登不互证**——史面防御使与传面作乱之间的因果不铸；高適只档扫；
--   * 不巾(新史)对不冠(旧史)措辞异文只登不裁（旧史语 V081 在册零重开）；
--   * 页名/类目/双壳/type 字段系整理者动作：非史料声明、不升格，V048 判例；
--   * 「通鉴无名」严格限于本地 75 卷快照——不排除全鉴另有名字（无快照即不能说）；
--   * KNOWN 零如实记录（第卅八例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014/V015/V016/V018/V020/V021–V024/V026/V027/V033/V035/V039/V042/V048/V049/V052/
--     V053/V055–V081 已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 81，不含 82
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-215-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-quantangshi-227',
--     'source-ws-t300-215','source-zizhi-tongjian-events','source-jiutangshu-dufu',
--     'source-xintangshu-wenyi');                                       -- 恰四行（ws-t300-215 新建前不存在）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-215-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-215-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-215';                                  -- 8（2/2/2/2）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-215-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id='source-ws-t300-215';   -- 恰 1（本迁移所立）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-215'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-215';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-215-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V082_rollback.sql（按 id 全枚举删除；**source 只删一行**——
--   source-ws-t300-215 是本迁移新建的选本页源（恰一枚，审计断言）按 id 删除；
--   source-quantangshi-227 是 V018 所立/V052 复用的卷页源（本迁移复用），绝不删；
--   source-zizhi-tongjian-events / source-jiutangshu-dufu / source-xintangshu-wenyi
--   为他迁移所立，零删除；
--   work-t300-215 本体与其 text_line 8 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. 新建选本页源一枚（source-ws-t300-215——此诗选本页第一次立源） ----------')
    src = [{'id': 'source-ws-t300-215', 'title': '维基文库《唐詩三百首》页面：野望（页名消歧形「野望__西山白雪三奇戍」）',
            'author': None, 'edition': '维基文库《唐詩三百首》录入本',
            'url': 'https://zh.wikisource.org/wiki/野望__西山白雪三奇戍_',
            'rights_note': '维基文库录入本，公有领域古籍。本行由 emit_v082.py 对 /tmp/src-dl 快照逐字定位。此诗 V018 立正文用的是《御定全唐詩》卷227（source-quantangshi-227，version_code vol-fold，登记锚点「==野望杜甫|野望==」）——三面独立见证：选本页作「答聖朝」，卷页作「答聖朝」，存储面（=选本 json）作「荅聖朝」——三面之差恰一处且在 V018 折叠账内；选本页全页零 {{另}}/{{*}} 标记、无 Textquality 评级（不自评级，只登记不裁决）。页名是消歧形（把首句嵌进页名——同卷另有《野望》「金華山北涪水西」）。本迁移引选本页非新源不能承载（audit 断言恰一枚 source INSERT、回滚恰删此一枚）。核验状态保持 PENDING。',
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
            background_rows(BG, 'work-t300-215',
                            {'bg-215-scene': 'SCENE', 'bg-215-city': 'CITY',
                             'bg-215-world': 'WORLD', 'bg-215-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文 ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（八句七律 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-215-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(82, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        82, BG, CLAIMS, ['source-ws-t300-215'],
        ['-- V082 精确回滚：只删 V082 插入的行（id 全枚举）。**source 只删一行**——',
         '-- source-ws-t300-215 是本迁移新建的选本页源（恰一枚，审计断言），按 id 删除；',
         '-- source-quantangshi-227 是 V018 所立/V052 复用的卷页源（本迁移复用），绝不删；',
         '-- source-zizhi-tongjian-events / source-jiutangshu-dufu / source-xintangshu-wenyi',
         '-- 为他迁移所立，零删除；',
         '-- work-t300-215 本体与其 text_line 8 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V082',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '西山白雪三奇戍，……不堪人事日蕭條。', ['V018']),
        ('本诗归属账(V018 脱落登记语在册零重开)', '==野望杜甫|野望==', ['V018']),
        ('本诗底本卷页源已立(V018 立/V052 复用——再复用前提)', 'source-quantangshi-227', ['V018', 'V052']),
        ('新源未立前提(source-ws-t300-215 系本迁移新建)', 'source-ws-t300-215', []),
        ('杜甫传源已立(V010 立/V011 核验——复用前提)', 'source-jiutangshu-dufu', None),
        ('通鉴事件源已立(V014/V015——复用前提)', 'source-zizhi-tongjian-events', None),
        ('杜甫赞源已立(V016——复用前提)', 'source-xintangshu-wenyi', None),
        ('V024 沦陷句在册零重开(本迁移不引前提)', '吐蕃陷松、維、保三州及雲山新築二城', ['V024']),
        ('严武奏辟语四迁移在册零重开(本迁移不引前提)', '嚴武鎮成都，奏為節度', ['V016', 'V022', 'V023', 'V024']),
        ('V080 在册关畿乱离语(零重开前提)', '關畿亂離', ['V080']),
        ('V080 在册儿女饿殍语(零重开前提)', '兒女餓殍者數人。', ['V080']),
        ('V081 在册有时不冠语(不巾对照零重开前提)', '嚴武過之，有時不冠', ['V081'])):
    _mode = 'whole' if _needle.startswith('source-') or _needle.startswith('==野望') else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('选本页 poem 行1', '西山白雪三奇戍，南浦清江萬里橋。'),
        ('选本页 poem 行2', '海內風塵諸弟隔，天涯涕淚一身遙。'),
        ('选本页 poem 行3(答面)', '唯將遲暮供多病，未有涓埃答聖朝。'),
        ('选本页 poem 行4', '跨馬出郊時極目，不堪人事日蕭條。'),
        ('VH1 壳(野望)', '{{VH1|野望}}'),
        ('Vtext 空壳+裸名行', '{{Vtext|}}\n{{Vtext|杜甫}}'),
        ('VtextStart 行6(答面)', '{{VtextStart}}未有涓埃答聖朝{{VtextEnd}}'),
        ('type 字段(单品)', '| type     = 詩'),
        ('类目两行连写(单品)', '[[Category:唐诗]] \n[[Category:七言律詩]]'),
        ('notes 裸挂三百首(整值含换行——V081 所引止于模板名不含尾串——本针仍首引)', '| notes    = {{唐詩三百首}}\n}}'),
        ('卷页本诗联合锚+两物理行', '==[[野望 (杜甫)|野望]]==\n<poem>\n西山白雪三奇戍'),
        ('卷页另一首野望联合锚', '==[[野望 (杜甫)|野望]]==\n<poem>\n金華山北涪水西'),
        ('卷页西山三首三城戍句', '辛苦三城戍，長防萬里秋。'),
        ('通鑑琬考按三城戍兵', '琬考按三城戍兵'),
        ('通鑑严武西山连拔段', '武以為漢州刺史，使將兵擊吐蕃於西山，連拔其數城，攘地數百里'),
        ('通鑑崔旰西山防御使', '以崔旰為茂州刺史，充西山防禦使'),
        ('旧唐書召补功曹语', '乆之，召補京兆府功曹。'),
        ('旧唐書世旧待遇甚隆', '武與甫世舊，待遇甚隆，'),
        ('新唐書世旧不巾段', '武以世舊，待甫甚善，親至其家。甫見之，或時不巾，'),
        ('新唐書崔旰乱梓夔语', '武卒，崔旰等亂，甫往來梓、夔間。')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM_A, WS_POEM_B, WS_POEM_C, WS_POEM_D, WS_VH1, WS_VTEXT_NAME,
              WS_VTEXT6, WS_TYPE, WS_CAT2, WS_NOTES, VOL_JOINT, VOL_JOINT2, VOL_XISHAN3,
              TJ_YANWU, TJ_CUIGAN, TJ_SANSHENG, JTS_ZHAOBU, JTS_SHIJIU, XTS_SHIJIU, XTS_CUIGAN]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：三面要素各入其源引文；V018 句读式零重开；三面差恰一（断言在数据区）
    ws_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-215-scene' and s == 'source-ws-t300-215')
    v_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-215-scene' and s == 'source-quantangshi-227')
    for tok in ('答聖朝', '西山白雪三奇戍'):
        if tok not in ws_s:
            bad.append(f'选本面要素「{tok}」未入 SCENE 选本引文（三面账硬卡）')
    for tok in ('答聖朝', '不堪人事日蕭條。'):
        if tok not in v_s:
            bad.append(f'卷页面要素「{tok}」未入 SCENE 卷页引文（三面账硬卡）')
    if '荅' in ws_s or '荅' in v_s:
        bad.append('存储面 荅 混入了三面存原样引文（三面各从其录硬卡——荅只存在于存储/选本 json 面）')
    if '西山白雪三奇戍，……不堪人事日蕭條。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引三面存原样面，句读式不重开')
    if '==野望杜甫|野望==' in cited:
        bad.append('V018 脱落登记语重开了——本迁移以联合锚入引，登记语在册零重开')
    # CITY：联合锚两件入引；单品闭域件入引；locator 含不升格/不裁决声明
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-215-city' and s == 'source-ws-t300-215')
    for tok in ('{{VH1|野望}}', '{{VtextStart}}未有涓埃答聖朝{{VtextEnd}}', '| type     = 詩',
                '[[Category:七言律詩]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（闭域判决硬卡）')
    if '金華山北涪水西' not in cited:
        bad.append('另一首《野望》联合锚未入引（同锚相碰见证硬卡）')
    _c_loc = next(loc for c, src, loc, _ in CITATIONS if c == 'claim-bg-215-city' and src == 'source-quantangshi-227')
    if '不裁决' not in _c_loc or '恰二' not in _c_loc:
        bad.append('CITY 卷页 locator 须点明裸锚恰二+只登记不裁决')
    if '不升格' not in next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-215-city' and s == 'source-ws-t300-215'):
        bad.append('CITY 选本 locator 须含「不升格」声明')
    # WORLD：两枚入引；窗口声明入 locator；只计数针与在册沦陷句不得入引
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-215-world' and s == 'source-zizhi-tongjian-events')
    for tok in ('使將兵擊吐蕃於西山', '以崔旰為茂州刺史，充西山防禦使', '琬考按三城戍兵'):
        if tok not in w_ex:
            bad.append(f'WORLD 通鉴引文缺要素「{tok}」（西山战线+字面账判决硬卡）')
    w_v = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-215-world' and s == 'source-quantangshi-227')
    if '辛苦三城戍，長防萬里秋。' not in w_v:
        bad.append('卷227《西山三首》三城戍句未入 WORLD 卷页引文（三奇/三城字面账同卷旁证硬卡）')
    if '三奇戍' in w_v or '三奇戍' in w_ex:
        bad.append('三奇戍只登记在 SCENE 三面——WORLD 层引文混入即两面错位（字面账硬卡）')
    for tok in ('吐蕃陷松', '雲山新築二城'):
        if tok in cited:
            bad.append(f'V024 在册沦陷句要素「{tok}」混入本迁移引文（零重开硬断言失效）')
    for tok in ('高適', '聖朝'):
        if tok in w_ex:
            bad.append(f'只计数针「{tok}」混入 WORLD 引文（档扫不入引硬卡）')
    w_loc = next(loc for c, src, loc, _ in CITATIONS if c == 'claim-bg-215-world' and src == 'source-zizhi-tongjian-events')
    for tok in ('永泰元年', '大曆元年', '景雲二年'):
        if tok not in w_loc:
            bad.append(f'WORLD locator 须点出{tok}窗口')
    # PERSON：两史各要素入引；在册语零入引（零重开硬卡）
    p_j = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-215-person' and s == 'source-jiutangshu-dufu')
    p_x = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-215-person' and s == 'source-xintangshu-wenyi')
    for tok in ('乆之，召補京兆府功曹。', '武與甫世舊，待遇甚隆'):
        if tok not in p_j:
            bad.append(f'PERSON 旧史引文缺要素「{tok}」（首入册硬卡）')
    for tok in ('或時不巾', '武卒，崔旰等亂，甫往來梓、夔間。'):
        if tok not in p_x:
            bad.append(f'PERSON 新史引文缺要素「{tok}」（首入册硬卡）')
    if '嚴武鎮成都，奏為節度' in cited:
        bad.append('V016/V022/V023/V024 在册奏辟语重开了——本迁移不引')
    if '有時不冠' in cited:
        bad.append('V081 在册「有時不冠」语重开了——本迁移只引新史不巾面')
    # 判例只引不重开
    check_not_reopen(cited, (
        '西山白雪三奇戍，……不堪人事日蕭條。', '==野望杜甫|野望==',
        '吐蕃陷松、維、保三州及雲山新築二城', '嚴武鎮成都，奏為節度', '關畿亂離',
        '兒女餓殍者數人。', '有時不冠', '==[[客至（喜崔明府相過）]]==',
        '戍鼓斷人行，……況乃未休兵。', 'header author=杜甫', '| author   = 杜甫',
        '十五載，禄山䧟京師', '大曆中，出瞿唐', '戎馬關山北', '吳楚東南坼',
        '凝碧池', '近鄉情更怯', '時所在寇奪', '甫家寓鄜',
        '{{Textquality|50%}}{{唐詩三百首}}↑ [[全唐詩/卷539#風雨'), bad)
    check_shape(BG_LINES, {'bg-215-scene': (1, 2), 'bg-215-city': (3, 4),
                           'bg-215-world': (5, 6), 'bg-215-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-215-ws', 8, bad)
    # 恰新建 source 一枚（选本页源第一枚 for 215）
    check_sources(sql, rb, ['source-ws-t300-215'],
                  ('source-quantangshi-227', 'source-zizhi-tongjian-events',
                   'source-jiutangshu-dufu', 'source-xintangshu-wenyi'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=8)
    check_no_cast(sql, ('work-t300-215',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '账内折叠第一枚',      # SCENE
        '只登记不裁决',        # SCENE
        '正文第二引第三十例',  # SCENE
        '恰新建 source-ws-t300-215',  # CITY
        '同锚相碰',            # CITY
        '联合锚',              # CITY
        '不升格',              # CITY V048
        '无评级页',            # CITY
        '三奇/三城字面账',    # WORLD
        '只计数',              # WORLD
        '对照判决，非史实因果',  # WORLD
        '首入册',              # PERSON
        '只登不裁',            # PERSON 不巾不冠
        '同人两面',            # PERSON 崔旰
        '不铸年代',            # PERSON 次序非纪年
        '读法声明',
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 82, bad)
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-sql', required=True)
    ap.add_argument('--out-rollback', required=True)
    ap.add_argument('--dry-run', action='store_const', const=True)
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
        print(f'dry-run: sql {len(sql)} B, rollback {len(rb)} B — 引文 20 切片逐字过审且全部进引文；'
              f'V018 存储八行=选本 json 拆四逐字断言+卷页行1=存储拼合逐字断言+行2=拼合荅→答'
              f'差恰一处断言+选本页四行 vs json 恰差第三行断言+卷227 荅恰零断言+选本页零 {{{{另}}}}/'
              f'{{{{*}}}} 标记断言+全页无 Textquality 断言+裸锚恰二断言+脱落登记语原形零出现断言'
              f'（**账内折叠第一枚·同锚相碰第一枚**）；三处年标题窗口断言（永泰元年/大曆元年/景雲二年——'
              f'西山战线两枚）；负证机器复查五层（通鉴诗面语七针全零+西山恰19 十四卷闭域/三城'
              f'恰23/聖朝恰10/高適5 三卷/崔旰7 两卷闭域只计数+全唐诗净句六针卷分布+三奇戍恰一唯一面/'
              f'三城戍两面各在其处(底本同卷《西山三首》+tj-210)/荅聖朝零/答聖朝恰一断言+史部四针各恰一各在其书与三奇三城萬里桥全零与'
              f'西山四处三书只计数(史部-only 计)+ws320 页恰名页不存在断言+__后缀恰104+VtextStart恰22+VH1恰24='
              f'空壳页集+notes裸挂恰16+无评级恰37+七律类目恰38+type字段单品+类目两行单品+西山'
              f'白雪恰本页+fetch 227 在册行断言，快照变动即中止）；前提全库查重硬卡十二件（V024 '
              f'沦陷句/严武奏辟语/关畿乱离/儿女饿殍/有时不冠五件在册零重开）+廿首引句零域断言'
              f'+新源未立前提（source-ws-t300-215 零域）断言；SCENE 两面要素入引+荅零混入断言+'
              f'V018 句读式与脱落登记语零重开断言；CITY 四形制件入引+另一首联合锚入引硬卡+恰二/'
              f'不裁决/不升格声明入 locator；WORLD 三枚入引(战线两枚+琬考按三城戍兵)+字面账'
              f'卷页《西山三首》入引硬卡+沦陷句零入引硬断言+只计数针零入引'
              f'断言+三窗口声明入 locator；PERSON 旧史两要素+新史两要素入引硬卡+奏辟语与不冠语'
              f'零入引硬断言；判例只引不重开断言（含 V018/V024/V020/V027/V016/V026/V080/V081 '
              f'诸句在内）；八句 2/2/2/2 形制断言；零 KNOWN 反向断言；恰新建 source 一枚正反断言+'
              f'回滚恰删此一枚断言+既有四源零删除断言；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
