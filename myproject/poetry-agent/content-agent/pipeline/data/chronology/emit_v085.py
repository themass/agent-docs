#!/usr/bin/env python3
"""阶段 D 第 66 首：生成 V085——杜甫《夢李白二首 一》(work-t300-248, V018 已立) 四层背景。

**恰新建 source 一枚（source-ws-t300-248）**：此诗 V018 立正文走卷页路（version_code=vol-raw，
底本 全唐詩/卷218），选本页此前没有源行——本迁移第一次为选本页立源（V082/V084 同型第三枚；
与 V083 零新建成两制）。

**校记入面第一枚**：三面账第五态——存储面（=选本 json=卷页面，V018 KNOWN 在册逐字零重开，
作 逐/遠/葉/魂/以/照）之外，选本页八行把六处校记**显式写进诗行里**：「{{另|逐|遠}}客」
「路{{另|遠|迷}}不可測」「楓{{另|葉|林}}青」「{{另|魂|夢}}返」「何{{另|以|似}}有羽翼」
「猶疑{{另|照|見}}顏色」——正异两式并列在行（{{另|}} 486 处/142 页制度闭域，本页恰六）。
与 V081 账外一字、V082 账内折叠、V083 转录指针、V084 账外两字**成五态**：异文差面从此有
账外一处/账内一处/不露面/账外两处/校记入面五档。异文六式（遠客/路迷/楓林/夢返/何似/見顏色）
118 卷全零断言——只此页 markup 有面。只登记不裁决。

**组诗题面三面 + 一锚两首第一枚**：选本 json 题面「夢李白二首 一」（此面全快照零面断言）；
选本页 header **title+section 两字段拆题第一枚**（「| title = 夢李白二首」+「| section = 其一」
——「其一」恰 4 页闭域含本页）；卷面**一锚管两首**（==夢李白二首== 恰一，锚下 <poem> 十九行
装其一其二——组题只登不拆）。双页在册：夢李白 页名恰 2（其一/其二各一页，其二在待磨册）。
WORLD：永王璘通鑑六句四卷四窗口（天寶十四年→至德元年→至德二年→乾寧四年）——**史引史第一枚**
（乾寧四年王建奏疏引永王璘故事为前例，距其事百四十年——注家/奏疏引事只登，不与诗连线）；
夜郎陷阱：通鑑「夜郎」恰一处衞包貶夜郎尉（同地名异人——只计数不引）。PERSON：仇注卷五诗话
三句（唐汝詢直呼「夢李白」题面——**注面直呼本题题名第一枚**；顧宸論永王璘与少陵交谊）邻条
只登不挪；**两史李白传诸句全部在册**（V016/V032/V058——针干净而册已满，零入引只对照——
与 V084「无干净针」不同因成两制）。KNOWN 零第四十一例；正文第二引第三十三例；系年第六十次。
五言古诗十六句 4/4/4/4 顺次。

用法: python3 -I emit_v085.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '夢李白__死別已吞聲_.txt'
PAIR = '夢李白__浮雲終日行_.txt'
WS = SNAP.ws[PAGE]
V218 = SNAP.qts['vol218.txt']
TJ217 = SNAP.tj['tj-217.txt']
TJ218 = SNAP.tj['tj-218.txt']
TJ219 = SNAP.tj['tj-219.txt']
TJ261 = SNAP.tj['tj-261.txt']
Q5 = SNAP.hist['qss-卷05.txt']
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')

# ---------- 切片（唯一锚点，逐字节；页内恰一机器断言在 slice_between） ----------
WS_POEM_A = slice_between(WS, '死別已吞聲，生別常惻惻。', '路{{另|遠|迷}}不可測。',
                          'ws 选本页 <poem> 行1–4存原样（另·逐/遠校记入行）')
WS_POEM_B = slice_between(WS, '魂來楓{{另|葉|林}}青，{{另|魂|夢}}返關塞黑。', '無使蛟龍得。',
                          'ws 选本页 <poem> 行5–8存原样（另·葉/魂/以/照四校记入行）')
WS_HDR = slice_between(WS, '| title    = 夢李白二首\n| section  = 其一', '| section  = 其一',
                       'ws header title+section 两行（两字段拆题第一枚——其一恰 4 闭域）')
WS_NOTES = slice_between(WS, '| notes    = {{Textquality|75%}}{{唐詩三百首}}',
                         '| notes    = {{Textquality|75%}}{{唐詩三百首}}',
                         'ws header notes 行（75%+三百首整行恰 6 页闭域含本页）')
WS_CAT = slice_between(WS, '[[Category:唐詩]]\n[[Category:五言古詩]]', '[[Category:五言古詩]]',
                       'ws 页尾类目两行（五言古詩 16 闭域——杜甫恰此双页两页）')
VOL_P1 = slice_between(V218, '死別已吞聲，生別常惻惻。', '路遠不可測。',
                       '卷218 <poem> 其一前四物理行存原样（逐/遠面——=存储拼合逐字断言）')
VOL_P2 = slice_between(V218, '魂來楓葉青，魂返關塞黑。', '無使蛟龍得。',
                       '卷218 <poem> 其一后四物理行存原样（葉/魂/以/照面）')
TJ_W1 = slice_between(TJ217, '以永王璘為山南節度使', '以永王璘為山南節度使',
                      '通鑑天寶十四年段·以永王璘為山南節度使（恰一——窗口断言）')
TJ_W2 = slice_between(TJ218, '永王璘充山南東道、嶺南、黔中、江南西道節度都使',
                      '永王璘充山南東道、嶺南、黔中、江南西道節度都使',
                      '通鑑至德元年段·上皇制永王璘充四道節度都使（恰一）')
TJ_W3 = slice_between(TJ219, '璘領四道節度都使，鎮江陵', '璘領四道節度都使，鎮江陵',
                      '通鑑至德元年段·璘領四道鎮江陵（恰一——江陵租賦账）')
TJ_W4 = slice_between(TJ219, '甲辰，永王璘擅引舟師東巡', '甲辰，永王璘擅引舟師東巡',
                      '通鑑至德元年段·擅引舟師東巡（恰一——「江南」兵祸正面）')
TJ_W5 = slice_between(TJ219, '戊戌，永王璘敗死，其黨薛鏐等皆伏誅', '戊戌，永王璘敗死，其黨薛鏐等皆伏誅',
                      '通鑑至德二年段·永王璘敗死（恰一——李白罪案之时）')
TJ_W6 = slice_between(TJ261, '玄宗之末，永王璘暫出江南，遽謀不軌', '玄宗之末，永王璘暫出江南，遽謀不軌',
                      '通鑑乾寧四年段·王建奏引永王璘前例（恰一——史引史第一枚）')
Q5_TANGRX = slice_between(Q5, '夢李白寫懷見其高', '見其高',
                          '仇注卷五·唐汝詢诗话直呼「夢李白」（恰一——注面直呼本题题名第一枚）')
Q5_GUC1 = slice_between(Q5, '供奉之從永王璘司户之汚禄山偽命皆文人敗名事', '文人敗名事',
                        '仇注卷五·顧宸論供奉從永王璘（恰一——注面永王璘面）')
Q5_GUC2 = slice_between(Q5, '少陵當二公貶謫時深悲極痛至欲與同生死', '至欲與同生死',
                        '仇注卷五·顧宸論少陵深悲極痛（恰一——交谊注面）')

# ---------- V018 存储面重建（三面账断言：存储=卷面逐字全同；选本页校记入行） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-248-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 16:
    raise SystemExit('V018 t300-248 存储面不是十六行——三面账断言须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[247]
if [''.join(_stored[i:i + 2]) for i in range(0, 16, 2)] != _sel['paragraphs']:
    raise SystemExit('存储拆二 != 选本 json 八联——存储面即选本 json 面断言失效')
if _sel['title'] != '夢李白二首 一':
    raise SystemExit('选本 248 题面不再是「夢李白二首 一」——组诗题面账须重估')
_v1lines = [l for l in re.search(r'==夢李白二首==\n<poem>\n(.*?)</poem>', V218, re.S).group(1).split('\n') if l]
if len(_v1lines) < 8:
    raise SystemExit('卷218 其一物理行不足八——一锚两首结构断言须重估')
if _v1lines[:8] != [x for x in _sel['paragraphs']]:
    raise SystemExit('卷面其一八行 != 选本 json 八联——「正文与卷页逐字一致」断言失效(V018 之 KNOWN 须重检)')
_wlines = [l.strip() for l in re.search(r'<poem>\n(.*?)</poem>', WS, re.S).group(1).split('\n') if l]
if len(_wlines) != 8:
    raise SystemExit('ws <poem> 不再是八行（对句连写制）——选本页断言须重估')
_nling = WS.count('{{另|')
if _nling != 6:
    raise SystemExit(f'选本页校记标记不再是恰六处（实 {_nling}）——校记入面账须重估')
_clean = re.sub(r'\{\{另\|(.)\|(.)\}\}', r'\1', ''.join(_wlines))
if _clean != ''.join(_sel['paragraphs']):
    raise SystemExit('选本页取正式拆记 != 存储/json——「另前=正式=存储」断言失效（校记读法须重估）')
if V218.count('==夢李白二首==') != 1 or SNAP.all_qts.count('==夢李白二首==') != 1:
    raise SystemExit('卷218 锚不再恰一——一锚两首断言须重估')
if len(re.findall(r'\n', V218.split('==夢李白二首==')[1].split('</poem>')[0])) < 18:
    raise SystemExit('锚下 <poem> 不再装两首（行数<16）——一锚两首第一枚断言须重估')
for _var in ('遠客無消息', '路迷不可測', '楓林青', '夢返關塞黑', '何似有羽翼', '猶疑見顏色'):
    if SNAP.all_qts.count(_var) != 0:
        raise SystemExit(f'异文式「{_var}」在 118 卷不再全零——校记只此页有面断言须重估')
if SNAP.all_qts.count('夢李白二首 一') + sum(t.count('夢李白二首 一') for t in SNAP.ws.values()) \
        + SNAP.all_tj.count('夢李白二首 一') + ''.join(SNAP.hist.values()).count('夢李白二首 一') != 0:
    raise SystemExit('json 题面「夢李白二首 一」在快照不再零面——题面三面账须重估')

# ---------- 通鉴年标题窗口断言（框架 window()） ----------
window(TJ217, TJ_W1, '天寶十四年')
window(TJ218, TJ_W2, '至德元年')
window(TJ219, TJ_W3, '至德元年')
window(TJ219, TJ_W4, '至德元年')
window(TJ219, TJ_W5, '至德二年')
window(TJ261, TJ_W6, '乾寧四年')

# ---------- 负证机器复查（320/118/75 规模断言在 SNAP） ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
# ① 通鑑：净句全零；永王璘恰六恰四卷闭域；夜郎恰一恰卷216（陷阱只计数）
for _w in ('死別已吞聲', '生別常惻惻', '明我長相憶', '落月滿屋梁', '無使蛟龍得', '君今在羅網'):
    if _alltj.count(_w) != 0:
        raise SystemExit(f'通鑑「{_w}」不再全零（实 {_alltj.count(_w)}）——净句闭域须重估')
_yw = sorted(n for n, t in SNAP.tj.items() if '永王璘' in t)
if _yw != ['tj-217.txt', 'tj-218.txt', 'tj-219.txt', 'tj-261.txt'] or _alltj.count('永王璘') != 6:
    raise SystemExit(f'通鑑「永王璘」不再恰六恰四卷（实 {len(_yw)} 文件）——永王璘弧闭域须重估')
if sorted(n for n, t in SNAP.tj.items() if '夜郎' in t) != ['tj-216.txt'] or _alltj.count('夜郎') != 1:
    raise SystemExit('通鑑「夜郎」不再恰一恰 tj-216——同地名异人陷阱账须重估')
# ② 全唐詩：锚恰一；其一二首各恰一
if _allq.count('死別已吞聲') != 1 or _allq.count('浮雲終日行') != 1:
    raise SystemExit('全唐詩其一/其二首句不再各恰一——组诗卷面须重估')
# ③ 史部：注面三针各恰一恰在卷五；净句全零；两史在册句仍各恰一（只对照前提）
for _w in ('夢李白寫懷見其高', '供奉之從永王璘司户之汚禄山偽命皆文人敗名事',
           '少陵當二公貶謫時深悲極痛至欲與同生死'):
    if Q5.count(_w) != 1 or sum(t.count(_w) for t in SNAP.hist.values()) != 1:
        raise SystemExit(f'史部「{_w[:14]}…」不再恰一恰在卷五——注面账须重估')
for _w in ('死別已吞聲', '落月滿屋梁', '無使蛟龍得'):
    if _hist.count(_w) != 0:
        raise SystemExit(f'史部「{_w}」不再全零——净句负扫须重估')
for _w, _n in (('永王謀亂，兵敗，白坐長流夜郎。', 1), ('有詔長流夜郎。會赦，還尋陽', 1),
               ('代宗立，以左拾遺召，而白已卒', 1)):
    if _hist.count(_w) != _n:
        raise SystemExit(f'两史在册句「{_w[:14]}…」计数变了（实 {_hist.count(_w)}）——零入引对照账须重估')
# ④ ws 320 页形制闭域（12-03 新基线）
def _cnt(pred):
    return sorted(n for n, t in SNAP.ws.items() if pred(t))
if _cnt(lambda t: '{{另|' in t) == [] or len(_cnt(lambda t: '{{另|' in t)) != 142:
    raise SystemExit('ws 含 {{另|}} 页闭域不再恰 142——校记制度档扫须重估')
if sum(t.count('{{另|') for t in SNAP.ws.values()) != 486:
    raise SystemExit('ws {{另|}} 总处数不再恰 486——校记制度档扫须重估')
if PAGE not in _cnt(lambda t: t.count('{{另|') == 6):
    raise SystemExit('本页 {{另|}} 恰六跌出闭域——六处校记入面断言须重估')
if len(_cnt(lambda t: '| notes    = {{Textquality|75%}}{{唐詩三百首}}' in t)) != 6 or PAGE not in _cnt(lambda t: '| notes    = {{Textquality|75%}}{{唐詩三百首}}' in t):
    raise SystemExit('ws notes-75%+三百首整行闭域不再恰 6 或本页跌出——notes 整行闭域须重估')
if len(_cnt(lambda t: '| section  = 其一' in t)) != 4 or PAGE not in _cnt(lambda t: '| section  = 其一' in t):
    raise SystemExit('ws「section=其一」闭域不再恰 4 或本页跌出——拆题制须重估')
if len(_cnt(lambda t: '| section' in t)) != 308:
    raise SystemExit('ws | section 行页不再恰 308——拆题制档扫须重估')
_gushi = _cnt(lambda t: '[[Category:五言古詩]]' in t)
if len(_gushi) != 16 or PAGE not in _gushi or sorted(k for k in _gushi if '夢李白' in k) != [PAGE, PAIR]:
    raise SystemExit('ws 五言古詩 16 闭域（杜甫恰夢李白双页）变了——类目账须重估')
if sorted(k for k in SNAP.ws if '夢李白' in k) != [PAGE, PAIR]:
    raise SystemExit('ws「夢李白」页名闭域不再恰双页——组诗双页在册账须重估')
if _cnt(lambda t: '浮雲終日行' in t) != [PAIR]:
    raise SystemExit('ws 其二首句只在其二页断言失效——双页不串账须重估')
if len(_cnt(lambda t: '{{唐朝作品}}' in t)) != 313 or PAGE not in _cnt(lambda t: '{{唐朝作品}}' in t):
    raise SystemExit('ws {{唐朝作品}} 页不再恰 313——导航模板闭域须重估')
if len(_cnt(lambda t: '<onlyinclude>' in t)) != 315:
    raise SystemExit('ws <onlyinclude> 页不再恰 315——包裹制闭域须重估')
if len(_cnt(lambda t: '{{VH1|' not in t and '{{Vtext' not in t and '<poem>' in t)) != 291:
    raise SystemExit('ws 裸 poem 制（无壳）页不再恰 291——页制两制账须重估')
if '{{VH1|' in WS or '{{Vtext' in WS:
    raise SystemExit('选本页出现壳标记——裸 poem 制断言须重估')
# ⑤ fetch.log 在册凭证
_needle = '全唐詩/卷218 -> vol218.txt 8825 chars'
if SNAP.fetch.count(_needle) != 1:
    raise SystemExit('fetch.log 卷218 在册行变了——底本在册凭证断言失效')

# ---------- 四层背景正文 ----------
BG = {
    'bg-248-scene': (
        '**六处校记写在诗行里（校记入面第一枚）**：三面账第五态——存储面（V018 十六行，'
        'version_code=vol-raw，=选本 json 八联拆二）作「**逐**客」「路**遠**」「楓**葉**」'
        '「**魂**返」「何**以**」「猶疑**照**」；御定卷页面（vol218 其一八物理行）与之**逐字全同**'
        '（生成断言：卷面八行=选本 json 八联——V018「正文与卷页逐字一致」之 KNOWN 在册零重开）；'
        '选本页八行（对句连写有标点制）把六处校记**显式嵌进行里**：「{{另|逐|遠}}客」'
        '「路{{另|遠|迷}}」「楓{{另|葉|林}}」「{{另|魂|夢}}返」「何{{另|以|似}}」「猶疑{{另|照|見}}」'
        '——正异两式并列（{{另|}} 486 处/142 页制度闭域只档扫，本页恰六——拆记取正式=存储逐字断言）。'
        '与 V081 账外一字、V082 账内折叠、V083 转录指针、V084 账外两字**成五态**：异文差面从此'
        '有账外一处/账内一处/不露面/账外两处/校记入面五档。异文六式 118 卷全零——只此页 markup'
        '有面。**只登记不裁决**——不排除任何一面另有所据。生成时断言：存储拆二=json 逐字；卷面'
        '八行=json 八联逐字；选本页拆记=存储逐字；异文六式快照全零。正文第二引第三十三例：'
        'V018 句读式「死別已吞聲，……無使蛟龍得。」一引在先零重开硬断言。',
    ),
    'bg-248-city': (
        '**组诗的题面有三面，卷页一锚管两首（一锚两首第一枚）**：选本 json 题面「夢李白二首 一」'
        '——此面全快照零面（机器断言 0 命中）；选本页 header **两字段拆题第一枚**——'
        '「| title = 夢李白二首」+「| section = 其一」（「其一」恰 4 页闭域含本页；| section 行'
        '308 页只档扫）；卷面**一锚两首**——==夢李白二首== 恰一，锚下一个 <poem> 十九行装其一'
        '其二（组题只登不拆——其一其二在选本是两首，卷页是一题）。**双页在册**：ws 页名含'
        '「夢李白」恰 2（其一取其首句「死別已吞聲」/其二取「浮雲終日行」为消歧后缀——各页只'
        '有己诗断言）。页形制：notes 整行「{{Textquality|75%}}{{唐詩三百首}}」恰 6 页闭域含'
        '本页（75% 串在他页已册 V055–V077——整行另面只登不重开）；类目「唐詩+五言古詩」——'
        '五言古詩 16 页闭域，杜甫恰此**双页两页**；{{唐朝作品}} 313 页——整理者动作非史料'
        '声明、不升格（V048）。**恰新建 source 一枚**：source-ws-t300-248——此诗 V018 立正文走'
        '卷页路（vol-raw 底本卷218），选本页此前从无源行，本迁移第一次立之（audit 断言恰一枚 '
        'poetry_source INSERT、回滚恰删此一枚；V082/V084 同型第三枚——与 V083 零新建成两制）。',
    ),
    'bg-248-world': (
        '**诗所系的兵祸在通鑑有四窗口六句，百年后还被人引作前例（史引史第一枚）**：永王璘弧'
        '「**以永王璘為山南節度使**」（天寶十四年）→「**永王璘充山南東道、嶺南、黔中、江南西道'
        '節度都使**」「**璘領四道節度都使，鎮江陵**」「**甲辰，永王璘擅引舟師東巡**」（至德元年'
        '三句——诗里「江南瘴癘地」「路遠不可測」所指兵祸正面）→「**戊戌，永王璘敗死，其黨薛鏐等'
        '皆伏誅**」（至德二年——李白罪案之时）→「**玄宗之末，永王璘暫出江南，遽謀不軌**」'
        '（乾寧四年王建奏疏引为前例——**史引史**：奏疏距其事百四十年，引事不系人，只登不连'
        '本诗）。通鑑「永王璘」恰六处恰四卷闭域（tj-217/218/219/261）。**夜郎陷阱只计数不引**：'
        '通鑑「夜郎」恰一处（tj-216 衞包貶夜郎尉——同地名异人）。此诗净句六枚通鑑恰零；'
        '诗不考系年（零铸造不变量——窗口只立该段纪年）；兵祸与诗为对照判决非史实因果。',
    ),
    'bg-248-person': (
        '**注家诗话直呼此诗题面（注面直呼本题题名第一枚）**：仇注卷五唐汝詢诗话'
        '「**夢李白寫懷見其高**」——注家把本题题面直接列入杜诗集评（此前各迁移注面多引人事'
        '注语，引题面入评第一枚）；顧宸「**供奉之從永王璘司户之汚禄山偽命皆文人敗名事**」'
        '「**少陵當二公貶謫時深悲極痛至欲與同生死**」——注面永王璘面与通鑑面各登各账不互证；'
        '皆挂 general 诗话条目名下——**注面条目他诗只登不挪**（V081 判例同型），不为本诗背书。'
        '**两史李白传诸句全部在册**：「永王謀亂，兵敗，白坐長流夜郎。」（域 V016/V032）、'
        '「有詔長流夜郎。會赦，還尋陽」（域 V032）、「代宗立，以左拾遺召，而白已卒」（域 '
        'V016/V032）——针面干净而**册已满**，本迁移零入引只对照（与 V084「无干净针」不同因'
        '成两制）。KNOWN 零如实记录第四十一例（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-248-scene': tuple(range(1, 5)), 'bg-248-city': tuple(range(5, 9)),
            'bg-248-world': tuple(range(9, 13)), 'bg-248-person': tuple(range(13, 17))}
BG_AUDIENCE = {'bg-248-scene': 'PRIMARY', 'bg-248-city': 'JUNIOR',
               'bg-248-world': 'SENIOR', 'bg-248-person': 'JUNIOR'}
BG_TITLES = {
    'bg-248-scene': '眼前：六处校记写在诗行里',
    'bg-248-city': '这座城：组诗三面题与一锚两首',
    'bg-248-world': '这个天下：四窗口的兵祸与百年后的前例',
    'bg-248-person': '这个人：诗话直呼题名与满册的两史',
}
CLAIMS = {
    'claim-bg-248-scene': ('FACT', 'LIKELY',
        '三面存原样入引：选本页 <poem> 八行对句连写+**六处 {{另|}} 校记嵌行**（恰六断言——'
        '486 处/142 页制度只档扫）、卷页其一八物理行（与存储/json 逐字全同断言·V018 KNOWN 零重开）、'
        '存储面（=选本 json 拆二）在册对照；**校记入面第一枚**（拆记取正式=存储逐字断言——与 V081 '
        '账外一字/V082 账内折叠/V083 转录指针/V084 账外两字成五态）；异文六式 118 卷全零断言；'
        '净句六枚通鑑/史部恰零；正文第二引第三十三例零重开'),
    'claim-bg-248-city': ('FACT', 'LIKELY',
        '**一锚两首第一枚**：==夢李白二首== 恰一锚下十九行装其一其二断言（组题只登不拆）；json 题面'
        '「夢李白二首 一」全快照零面断言+选本页 title+section **两字段拆题第一枚**（其一恰 4 闭域含'
        '本页）——三面题面只登不裁；**双页在册**（頁名恰 2/各页只有己诗断言）；notes-75%+三百首整行'
        '恰 6 闭域含本页（75% 串他页在册只对照）；五言古詩 16 闭域杜甫恰此双页；{{唐朝作品}} 313/'
        'onlyinclude 315/裸 poem 291——整理者动作不升格 V048；**恰新建 source 一枚 source-ws-t300-248**'
        '（V018 走 vol-raw 选本页无源——audit 恰一枚/回滚恰删一枚——V082/V084 同型第三枚与 V083 两制）'),
    'claim-bg-248-world': ('FACT', 'LIKELY',
        '通鑑六句四窗口入册各恰一：天寶十四年（授节度）→至德元年三句（四道都使/镇江陵/擅引舟師東巡'
        '——江南兵祸正面）→至德二年（敗死——李白罪案之时）→乾寧四年（王建奏引前例——**史引史第一枚**'
        '：引事不系人只登不连本诗）；永王璘恰六恰四卷闭域；**夜郎陷阱只计数不引**（通鑑恰一 tj-216 '
        '衞包——同地名异人）；净句六枚通鑑恰零；窗口只立该段纪年零铸造；对照判决非史实因果'),
    'claim-bg-248-person': ('FACT', 'LIKELY',
        '注面三针各恰一入册：唐汝詢「夢李白寫懷見其高」（**注面直呼本题题名第一枚**）+顧宸供奉從永王璘/'
        '少陵深悲極痛（注面永王璘面与通鑑各账不互证）——挂 general 条目只登不挪（V081 判例同型）；'
        '**两史在册满册零入引**（白坐長流夜郎 V016/V032/有詔長流夜郎 V032/代宗立 V016/V032——域断言'
        '只对照——与 V084 无针不同因成两制）；KNOWN 零如实记录第四十一例'),
}
CITATIONS = [
    ('claim-bg-248-scene', 'source-ws-t300-248',
     '选本页 <poem> 八行对句连写存原样（**六处 {{另|}} 校记嵌行**——恰六/拆记取正式=存储逐字断言；'
     '校记入面第一枚；此页 V085 第一次立源——恰新建一枚）',
     join(WS_POEM_A, WS_POEM_B)),
    ('claim-bg-248-scene', 'source-quantangshi-218',
     '卷218 其一八物理行存原样（与存储/json 逐字全同断言·V018 KNOWN 零重开；锚==夢李白二首==在册'
     '[V018] 只对照不入引——一锚两首结构断言在生成段）',
     join(VOL_P1, VOL_P2)),
    ('claim-bg-248-city', 'source-ws-t300-248',
     'header title+section 两字段拆题（其一恰 4 闭域）；notes-75%+三百首整行恰 6 闭域（75% 串他页'
     '在册只对照）；类目唐詩+五言古詩（16 闭域杜甫恰双页——整理者动作不升格 V048）',
     join(WS_HDR, WS_NOTES, WS_CAT)),
    ('claim-bg-248-world', 'source-zizhi-tongjian-events',
     '通鑑六枚各恰一四窗口（天寶十四年/至德元年×3/至德二年/乾寧四年——史引史第一枚只登不连；'
     '永王璘恰六恰四卷闭域；夜郎恰一 tj-216 陷阱只计数不引；净句通鑑恰零；对照判决非史实因果）',
     join(TJ_W1, TJ_W2, TJ_W3, TJ_W4, TJ_W5, TJ_W6)),
    ('claim-bg-248-person', 'source-dushi-xiangzhu-05',
     '仇注卷五诗话三针（注面直呼本题题名第一枚+顧宸注面永王璘面与通鑑各账不互证；general 条目'
     '只登不挪 V081 判例；注源复用零新建）',
     join(Q5_TANGRX, Q5_GUC1, Q5_GUC2)),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 66 首·五言古诗十六句 **4/4/4/4 顺次**——非律诗形制'
                 '首枚）；史实句均有逐字引证；系年第六十次判决（不考本诗系年——通鑑四窗口只立'
                 '该段纪年；零铸造不变量）；**恰新建 source 一枚**（source-ws-t300-248——V018 走 '
                 'vol-raw 选本页此前无源；audit 断言 INSERT 恰一枚/回滚恰删一枚；V082/V084 同型'
                 '第三枚·与 V083 零新建成两制）；**校记入面第一枚**（选本页八行嵌六处 {{另|}}——'
                 '拆记取正式=存储=卷面逐字全同断言·异文六式 118 卷全零·与 V081/V082/V083/V084 '
                 '成异文五态·只登记不裁决）；**一锚两首第一枚**（==夢李白二首== 恰一锚下十九行'
                 '装两首——组题只登不拆）+题面三面（json「二首 一」全快照零面断言/选本页 title+'
                 'section 拆题第一枚/卷面组题）+**双页在册**（頁名恰 2·各页只有己诗）；notes-75%'
                 '整行 6/其一 4/五言古詩 16（杜甫恰双页）/{{唐朝作品}} 313/onlyinclude 315/裸 poem '
                 '291 闭域（V048 不升格；75% 串他页在册只对照）；永王璘通鑑六句四窗口闭域恰六恰'
                 '四卷+**史引史第一枚**（乾寧四年王建奏引前例·只登不连）；夜郎陷阱只计数（通鑑'
                 '恰一衞包·同地名异人）；注面直呼本题题名第一枚+两史满册零入引（域 V016/V032/'
                 'V058——与 V084 无针不同因成两制）；注面 general 条目只登不挪（V081 判例）；'
                 '正文第二引第三十三例零重开；KNOWN 零如实记录第四十一例（audit 反向断言）；'
                 '判例关键语零入引文。' for k in BG}


DESC_EN = 'Du Fu\'s "Dreaming of Li Bai (I)" (work-t300-248) background layers (stage-D poem 66; five-character ancient verse, sixteen lines, 4/4/4/4 — first non-regulated shape). Dating verdict sixtieth, still zero minting: the Tongjian windows only date their own passages. NEW SOURCE, exactly one: source-ws-t300-248 (V018 established the text through volume vol218, vol-raw; the anthology page never had a source row) — third of its kind with V082/V084, paired against V083\'s zero into two regimes. COLLATION-INSIDE-THE-LINE, first of its kind: stored face (= selection-json) and volume vol218 are verbatim identical (generator-asserted) reading 逐/遠/葉/魂/以/照; the anthology page embeds SIX inline {{另|}} collations right inside the poem lines ({{另|逐|遠}}客, 路{{另|遠|迷}}, 楓{{另|葉|林}}, {{另|魂|夢}}返, 何{{另|以|似}}, 猶疑{{另|照|見}}) — stripping each marker to its primary form reproduces the stored text byte-for-byte (asserted), and all six variant readings have zero face across the 118 volumes. Completing the five regimes with V081 (one char out-of-ledger), V082 (in-ledger fold), V083 (transclusion pointer, text absent), V084 (two chars out-of-ledger). Registered, never adjudicated. ONE-ANCHOR-TWO-POEMS, first instance: the single volume anchor 夢李白二首 (unique) heads a nineteen-line poem block covering both poems, while the selection splits them into two numbered works — and ws keeps two disambiguated pages (each page contains only its own poem, asserted). Title faces: selection-json 「夢李白二首 一」 has zero face anywhere (asserted); the ws header splits the title across title+section fields (first field-split instance; 「其一」 closed set 4). HISTORY QUOTING HISTORY, first form: the Yong Lin arc enters through six Tongjian sentences in four windows (Tianbao 14 → Zhide 1 ×3 → Zhide 2 → Qianing 4 — where a memorialist cites the affair as precedent 140 years later; quoted events never linked to the poem). Yelang trap count-only: Tongjian 夜郎 exactly once (a different man demoted there). PERSON: the commentary\'s shihua names this very title (夢李白寫懷見其高 — first direct title mention); Gu Chen\'s notes give the commentary face of Yong Lin, ledgered separately from the Tongjian face; the two dynastic histories\' Li Bai sentences are ALL already on the books (domains V016/V032/V058) — clean needles, full ledger: zero quoted, a different reason from V084\'s clean-needle shortage, forming two regimes. KNOWN zero honestly recorded (forty-first instance); body use-ceiling thirty-third instance.'


def build():
    L = []
    A = L.append
    A("""-- V085：杜甫《夢李白二首 一》(work-t300-248) 四层背景（阶段 D 第 66 首·校记入面与一锚两首）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014、V015、V016、V017、V018、V020–V027、V032、V033、V035、V039、
--       V042、V047、V048、V049、V052、V053、V055–V084 已执行
--       （work-t300-248 与其 text-work-t300-248-ws 十六行（version_code=vol-raw——V018 立此诗正文
--       走卷页路：底本 全唐詩/卷218，锚点「==夢李白二首==」恰一且**一锚两首**——锚下十九行装其一
--       其二；存储十六行=选本 json 八联拆二=卷面八行拼合逐字全同（生成断言）；
--       claim-t300-248-text 之 KNOWN 句读式「死別已吞聲，……無使蛟龍得。」在册零重开不碰；
--       source-quantangshi-218（V018 立——本迁移再复用零新建）、
--       source-zizhi-tongjian-events（V014/V015 立）、source-dushi-xiangzhu-05（卷五——V025 立）
--       是既有行；**本迁移恰新建一枚 source：source-ws-t300-248**（《唐詩三百首》选本页源——
--       audit 断言本文件恰一枚 poetry_source INSERT、回滚恰删此一枚）；
--       person-tang-du-fu 挂 PENDING 署名；判例在册句（V018 句读式与锚点语、V016/V032 两史李白传
--       诸句「永王謀亂，兵敗，白坐長流夜郎。」等、V055–V077 他页 75% notes 串、V081/V082/V083/V084
--       三面账诸句——只对照不重开）。
--
-- 数据源（可复现）：emit_v085.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/夢李白__死別已吞聲_.txt（恰名页存在——双页之一；<poem> 八行对句连写+六处 {{另|}}
--   校记嵌行（恰六断言；拆记取正式=存储/json/卷面逐字断言；异文六式 118 卷全零断言）；header
--   title+section 两字段拆题；notes-75%+三百首整行 6 闭域含本页；类目唐詩+五言古詩（16 闭域
--   杜甫恰此双页）；{{唐朝作品}}/onlyinclude/裸 poem 闭域含本页；无壳断言）、全唐詩快照卷218
--   （锚恰一一锚两首结构断言+其一八行=选本 json 逐字断言+其二首句恰一在册对照）、选本 json
--   （第 248 首——题面「夢李白二首 一」全快照零面断言）、V018 存储面重建三面账断言、fetch.log
--   （「全唐詩/卷218 -> vol218.txt 8825 chars」在册凭证只断言不入引）、通鑑卷217/218/219/261
--   （六枚逐字入引+六窗口断言 天寶十四年/至德元年×3/至德二年/乾寧四年）+通鑑 75 卷负证（净句
--   六针全零；永王璘恰六恰四卷闭域；夜郎恰一恰 tj-216 陷阱只计数）+全唐詩负证（异文六式全零；
--   其一二首各恰一）+史部负证（注面三针各恰一恰在卷五；净句全零；两史在册句计数不变）+既有
--   迁移引文域逐句查重——在册零重开、新源未立/复用源在册前提全部生成时断言。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（(claim,source) 主键每对恰一行）+
--   4 background_line（五言古诗十六句 **4/4/4/4 顺次**：scene→1–4 city→5–8 world→9–12
--   person→13–16，绑 text-work-t300-248-ws 的 16 行）+ 恰新建 source 一枚（source-ws-t300-248）+
--   不碰 poetry_text_line。
-- 不做：**不新建除 ws-t300-248 外的任何 source**（audit 断言恰一枚、回滚恰删此一枚）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「校记写在行里，题面有三个，锚只管到组」）：
--   * **六处校记（{{另|}}）只登记不裁决**：正异两式并列于选本页一行内，拆记取正式恰=存储=卷面
--     （断言）；不排除编者另有所据本；异文六式只在选本页 markup 有面（118 卷全零断言）；
--   * **一锚两首只登不拆**：卷页组题与其一其二之分为两制体例——不以锚铸「一首」事实；
--   * V018 此首锚点语「==夢李白二首==」在册 [V018] 零重开——本迁移引其诗行不引锚本身；
--   * 本诗不考系年：通鑑四窗口只立该段纪年——**不主张本诗作于任何年**（零铸造不变量）；
--   * **乾寧四年王建奏引永王璘前例：史引史只登不连**——奏疏不涉李白，本诗不涉奏疏；
--   * 通鑑「夜郎」恰一处系衞包貶尉——同地名异人只计数不引；
--   * 兵祸与诗为对照判决非史实因果——诗不因通鑑作，通鑑不因此诗存此段；
--   * 注面诗话/顧宸语挂 general 条目名下只登不挪（V081 判例同型），不为本诗背书；
--   * 两史李白传诸句**全部在册**（V016/V032/V058）——本迁移零入引只对照；
--   * notes-75% 串他页在册（V055–V077）——本页整行是另一面，只登记；页名消歧/拆题/类目/导航
--     模板系整理者动作：非史料声明、不升格，V048 判例；
--   * 「通鉴无名/净句全零」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第四十一例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014–V018/V020–V027/V032/V033/V035/V039/V042/V047–V049/V052/V053/V055–V084
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 84，不含 85
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-248-%';             -- 空
--   SELECT id FROM poetry_source WHERE id = 'source-ws-t300-248';       -- 空（本迁移新建）
--   SELECT id FROM poetry_source WHERE id IN ('source-quantangshi-218',
--     'source-zizhi-tongjian-events','source-dushi-xiangzhu-05');       -- 恰三行（全既有）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-248-ws';  -- 恰 16
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-248-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-248';                                  -- 16（4/4/4/4）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-248-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id = 'source-ws-t300-248'; -- 1
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-248'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-248';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-248-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V085_rollback.sql（按 id 全枚举删除；source 恰删 source-ws-t300-248 一枚——
--   本迁移新建（恰一枚，审计断言）；quantangshi-218 系 V018 所立、tongjian/dushi-xiangzhu-05
--   各系他迁移所立——绝不删；work-t300-248 本体与其 text_line 16 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. 新建选本页源一枚（source-ws-t300-248——此诗选本页第一次立源） ----------')
    src = [{'id': 'source-ws-t300-248',
            'title': '维基文库《唐詩三百首》页面：夢李白二首·其一（页名首句消歧形）',
            'author': None, 'edition': '维基文库《唐詩三百首》录入本',
            'url': 'https://zh.wikisource.org/wiki/' + PAGE,
            'rights_note': '维基文库录入本，公有领域古籍。本行由 emit_v085.py 对 /tmp/src-dl 快照逐字定位。此诗 V018 立正文用的是《御定全唐詩》卷218（source-quantangshi-218，version_code vol-raw，锚点「==夢李白二首==」恰一且一锚两首）——三面账：存储面（=选本 json）与卷面逐字全同（逐/遠/葉/魂/以/照），选本页八行嵌六处 {{另|}} 校记并列正异两式（拆记取正式=存储逐字断言——校记入面第一枚，只登记不裁决）。header 两字段拆题（title+section=其一）、页名取首句消歧、notes 自报 75%——整理者动作只登记。核验状态保持 PENDING。',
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
            background_rows(BG, 'work-t300-248',
                            {'bg-248-scene': 'SCENE', 'bg-248-city': 'CITY',
                             'bg-248-world': 'WORLD', 'bg-248-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文 ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（五言古诗十六句 4/4/4/4：scene→1–4 city→5–8 world→9–12 person→13–16） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-248-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(85, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        85, BG, CLAIMS, ['source-ws-t300-248'],
        ['-- V085 精确回滚：只删 V085 插入的行（id 全枚举）。source 恰删新建一枚——',
         '-- source-ws-t300-248（本迁移所立，恰一枚，审计断言）；quantangshi-218 系 V018 所立、',
         '-- tongjian/dushi-xiangzhu-05 各系他迁移所立——绝不删；',
         '-- work-t300-248 本体与其 text_line 16 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V085',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '死別已吞聲，……無使蛟龍得。', ['V018']),
        ('本诗卷页锚点在册语(V018 引锚——本迁移只对照不重开前提)', '==夢李白二首==', ['V018']),
        ('本诗底本卷页源已立(V018 立——再复用前提)', 'source-quantangshi-218', ['V018']),
        ('两史李白传在册语(V016/V032——零入引前提)', '永王謀亂，兵敗，白坐長流夜郎。', ['V016', 'V032']),
        ('两史在册语(V032——零入引前提)', '有詔長流夜郎。會赦，還尋陽', ['V032']),
        ('两史在册语(V016/V032——零入引前提)', '代宗立，以左拾遺召，而白已卒', ['V016', 'V032']),
        ('75% notes 串他页在册(V055–V077——整行另面只登前提)', '{{Textquality|75%}}', None),
        ('通鉴事件源已立(V014/V015——复用前提)', 'source-zizhi-tongjian-events', None),
        ('杜集注卷五源已立(V025 立——复用前提)', 'source-dushi-xiangzhu-05', None),
        ('本迁移 content id 未立前提', 'bg-248-scene', [])):
    _mode = 'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('选本页 poem 行1–4(另·逐/遠面)', WS_POEM_A),
        ('选本页 poem 行5–8(另×4面)', WS_POEM_B),
        ('header title+section 两行(拆题第一枚)', WS_HDR),
        ('notes 75%+三百首整行(6 闭域针)', WS_NOTES),
        ('类目唐詩+五言古詩两行', WS_CAT),
        ('卷218 其一前四行(逐/遠面)', VOL_P1),
        ('卷218 其一后四行(葉/魂/以/照面)', VOL_P2),
        ('通鑑天寶14授节度段', TJ_W1),
        ('通鑑至德1上皇制段', TJ_W2),
        ('通鑑至德1镇江陵段', TJ_W3),
        ('通鑑至德1擅引舟師段', TJ_W4),
        ('通鑑至德2敗死段', TJ_W5),
        ('通鑑乾寧4王建奏引段(史引史第一枚)', TJ_W6),
        ('仇注五唐汝詢直呼题名', Q5_TANGRX),
        ('仇注五顧宸供奉從永王璘', Q5_GUC1),
        ('仇注五顧宸深悲極痛', Q5_GUC2)):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM_A, WS_POEM_B, WS_HDR, WS_NOTES, WS_CAT,
              VOL_P1, VOL_P2, TJ_W1, TJ_W2, TJ_W3, TJ_W4, TJ_W5, TJ_W6,
              Q5_TANGRX, Q5_GUC1, Q5_GUC2]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：三面要素各入其源引文；拆记=存储（生成段断言）；异文入引只准并列式
    ws_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-248-scene' and s == 'source-ws-t300-248')
    v_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-248-scene' and s == 'source-quantangshi-218')
    for tok in ('{{另|逐|遠}}', '{{另|遠|迷}}', '死別已吞聲', '無使蛟龍得'):
        if tok not in ws_s:
            bad.append(f'选本面要素「{tok}」未入 SCENE 选本引文（校记入面第一枚硬卡）')
    for tok in ('江南瘴癘地，逐客無消息。', '路遠不可測。', '魂來楓葉青，魂返關塞黑。'):
        if tok not in v_s:
            bad.append(f'卷页面要素「{tok}」未入 SCENE 卷页引文（与存储逐字全同硬卡）')
    for tok in ('{{另|', '遠客無消息', '路迷不可測'):
        if tok in v_s:
            bad.append(f'校记面要素「{tok[:10]}」混入卷页引文——各面各从其录硬断言失效')
    if '死別已吞聲，……無使蛟龍得。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样面，句读式不重开')
    if '==夢李白二首==' in cited:
        bad.append('V018 在册锚点语重开了——一锚两首结构只对照不入引')
    # CITY：拆题/notes/类目件入引；不升格声明入 locator
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-248-city' and s == 'source-ws-t300-248')
    for tok in ('| section  = 其一', '| notes    = {{Textquality|75%}}{{唐詩三百首}}',
                '[[Category:五言古詩]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（闭域判决硬卡）')
    _c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-248-city' and s == 'source-ws-t300-248')
    if '不升格' not in _c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    # WORLD：六枚入引；窗口声明入 locator；在册两史语与陷阱句零入引
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-248-world' and s == 'source-zizhi-tongjian-events')
    for tok in ('以永王璘為山南節度使', '璘領四道節度都使，鎮江陵', '永王璘擅引舟師東巡',
                '永王璘敗死', '永王璘暫出江南'):
        if tok not in w_ex:
            bad.append(f'WORLD 通鉴引文缺要素「{tok}」（四窗口硬卡）')
    for tok in ('白坐長流夜郎', '有詔長流夜郎', '代宗立，以左拾遺召', '衞包', '貶夜郎尉'):
        if tok in cited:
            bad.append(f'在册语/陷阱面「{tok}」混入本迁移引文（零入引硬断言失效）')
    w_loc = next(loc for c, src, loc, _ in CITATIONS if c == 'claim-bg-248-world' and src == 'source-zizhi-tongjian-events')
    for tok in ('天寶十四年', '至德元年', '至德二年', '乾寧四年'):
        if tok not in w_loc:
            bad.append(f'WORLD locator 须点出{tok}窗口')
    # PERSON：注面三针入引；只登不挪声明入 locator
    p5 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-248-person' and s == 'source-dushi-xiangzhu-05')
    for tok in ('夢李白寫懷見其高', '供奉之從永王璘', '深悲極痛'):
        if tok not in p5:
            bad.append(f'PERSON 注面要素「{tok}」未入引文（三针硬卡）')
    _p5_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-248-person' and s == 'source-dushi-xiangzhu-05')
    if '只登不挪' not in _p5_loc:
        bad.append('PERSON locator 须含「只登不挪」声明（V081 判例）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '死別已吞聲，……無使蛟龍得。', '==夢李白二首==',
        '永王謀亂，兵敗，白坐長流夜郎。', '有詔長流夜郎。會赦，還尋陽',
        '代宗立，以左拾遺召，而白已卒', '田令孜帥神策兵五百奉帝自金光門出',
        '此道昔歸順，……駐馬望千門。', '==因許八奉寄江甯旻上人==',
        '遠送從此別，……寂寞養殘生。', '| notes    = {{Textquality|50%}}{{唐詩三百首}}',
        '==[[野望 (杜甫)|野望]]==', '==[[客至（喜崔明府相過）]]==',
        '戍鼓斷人行，……況乃未休兵。', '| author   = 杜甫', 'header author=杜甫',
        '嚴武鎮成都，奏為節度', '會嚴武節度劍南東、西川，往依焉。',
        '武與甫世舊，待遇甚隆', '近鄉情更怯', '時所在寇奪', '甫家寓鄜'), bad)
    check_shape(BG_LINES, {'bg-248-scene': tuple(range(1, 5)), 'bg-248-city': tuple(range(5, 9)),
                           'bg-248-world': tuple(range(9, 13)), 'bg-248-person': tuple(range(13, 17))}, bad)
    check_bgline_count(sql, 'text-work-t300-248-ws', 16, bad)
    # 恰新建 source 一枚（正反断言；三复用源零删除）
    check_sources(sql, rb, ['source-ws-t300-248'],
                  ('source-quantangshi-218', 'source-zizhi-tongjian-events',
                   'source-dushi-xiangzhu-05'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-248',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '校记入面第一枚',        # SCENE
        '成五态',                # SCENE
        '只登记不裁决',          # SCENE
        '正文第二引第三十三例',  # SCENE
        '一锚两首第一枚',        # CITY
        '双页在册',              # CITY
        '两字段拆题第一枚',      # CITY
        '恰新建 source 一枚',    # CITY
        '不升格',                # CITY V048
        '史引史第一枚',          # WORLD
        '只计数不引',            # WORLD（夜郎陷阱）
        '对照判决非史实因果',    # WORLD
        '注面直呼本题题名第一枚',  # PERSON
        '只登不挪',              # PERSON V081 判例同型
        '册已满',                # PERSON 两史满册零入引
        'KNOWN 零如实记录第四十一例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 85, bad)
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
        print(f'dry-run: sql {len(sql)} B, rollback {len(rb)} B — 引文 16 切片逐字过审且全部进引文；'
              f'V018 存储十六行=选本 json 八联拆二逐字断言+卷面其一八行=json 八联逐字全同断言'
              f'（V018 KNOWN 面三面对齐）+选本页拆记取正式=存储逐字断言+{{{{另|}}}} 恰六断言+异文六式'
              f' 118 卷全零断言（**校记入面第一枚**——与 V081/V082/V083/V084 成异文五态）+锚恰一/锚下'
              f'十九行装两首断言（**一锚两首第一枚**）+json 题面「夢李白二首 一」全快照零面断言+两字段'
              f'拆题断言（**拆题第一枚**）；六处年标题窗口断言（天寶十四年/至德元年×3/至德二年/乾寧四年）；'
              f'负证机器复查五层（通鉴净句六针全零+永王璘恰六恰四卷闭域+夜郎恰一恰 tj-216 陷阱只计数+全唐詩'
              f'异文六式全零与其一二首各恰一+史部注面三针各恰一恰在卷五与净句全零与两史在册句计数不变+ws320'
              f' {{ {{另}} }} 142 页/486 处制度档扫+本页恰六+notes-75% 整行恰 6 含本页+其一恰 4 含本页+section'
              f' 行 308+五言古詩恰 16（杜甫恰夢李白双页）+夢李白页名恰双页+各页只有己诗+{{{{唐朝作品}}}} 313'
              f'+onlyinclude 恰315+裸 poem 恰291+fetch 218 在册行断言，快照变动即中止）；前提全库查重硬卡十件'
              f'（V018 句读式/锚点语/quantangshi-218 域 [V018]/两史三句域 [V016,V032]/[V032]/75% 串在册/'
              f'bg-248-scene 未立）+十六首引句零域断言+三复用源在册前提断言；SCENE 三面要素入引+校记面零'
              f'串入卷页引文硬断言+V018 句读式与锚点语零入引断言；CITY 三形制件入引+不升格声明入 locator；'
              f'WORLD 五要素入引+两史语与陷阱面零入引硬断言+四窗口声明入 locator；PERSON 三要素入引硬卡+'
              f'只登不挪声明入 locator；判例只引不重开断言（含 V018/V016/V032/V073/V081–V084 诸句在内）；'
              f'五言古诗十六句 4/4/4/4 形制断言（非律诗首枚）；零 KNOWN 反向断言；**恰新建 source 正反断言'
              f'（INSERT 恰一枚/回滚恰删此一枚）+三既有源零删除断言**；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
