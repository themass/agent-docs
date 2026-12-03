#!/usr/bin/env python3
"""阶段 D 第 65 首：生成 V084——杜甫《至德二載甫自京金光門出問道歸鳳翔…》(work-t300-210, V018 已立) 四层背景。

**恰新建 source 一枚（source-ws-t300-210）**：此诗 V018 立正文走的是卷页路（version_code=vol-raw），
选本页从来没有源行——本迁移第一次为选本页立源（V082 同型；与 V083 零新建成两制回到一枚制）。

**账外两字第一枚**：三面——存储面（=选本 json，八行带标点）作「至今**殘**破膽/近**得**歸京邑」，
御定卷页面（vol225 两物理行）与之**逐字全同**（生成断言：存储拼合=卷面行1/行2），选本页八行
（拆行无标点制）独作「至今**猶**破膽/近**侍**歸京邑」——两字之差**不在 V018 账内**（V018 此首摘要
只说「正文与卷页逐字一致」，通篇不涉 猶/侍——生成断言 V018 文件 猶破膽/近侍歸 恰零）。与 V081
账外一字、V082 账内一字成**三制**：异文差面从此有账内/账外一处/账外两处三档。只登记不裁决。

**题外有题第一枚**：一首诗四面题名——选本 json「…出**問**道…」（此题面全快照零面断言）、
卷页自锚「出**問（一作間）**道」（校记嵌锚中——一作校记 33 锚/118 卷闭域）、选本页页名与
题栏「出_**間**道」（页名单下划线折叠制 6 页闭域——整理者径取校记异字入题不标）、仇注条目
「自京竄至鳯翔喜達行在所」（**注面题面第四面**——题异诗同，注锚恰一首入册）+朱注編年注
「按舊注公自京竄至鳯翔在{{YL|至德二年}}夏四月」**有编年注首入册**（与 V083 无编年注对照——
仍只登不铸，零 time.span）。V018 此首登记锚「==因許八奉寄江甯旻上人==」实为**邻条锚**（在册
[V018] 零重开只对照）——本诗自锚在校记锚里恰一，锚之出入只登不纠。WORLD：改鳳翔郡（至德元年
窗口）+金光門（太和九年窗口——与杜甫同时晚八十年，**同字异时只登不连**；通鑑金光門恰二处
两卷，tj-254 段 V015 在册零重开）。KNOWN 零第卅九例→第四十例；正文第二引第三十二例。五律八句 2/2/2/2。

用法: python3 -I emit_v084.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '至德二載甫自京金光門出_間道歸鳳翔_乾元初從左拾遺移華州掾_與親故別_因出此門_有悲往事.txt'
WS = SNAP.ws[PAGE]
V225 = SNAP.qts['vol225.txt']
TJ218 = SNAP.tj['tj-218.txt']
TJ245 = SNAP.tj['tj-245.txt']
Q4 = SNAP.hist['qss-卷04.txt']
Q5 = SNAP.hist['qss-卷05.txt']
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')

# ---------- 切片（唯一锚点，逐字节；页内恰一机器断言在 slice_between） ----------
WS_POEM_A = slice_between(WS, '此道昔歸順\n西郊胡正繁\n至今猶破膽\n應有未招魂', '應有未招魂',
                          'ws 选本页 <poem> 行1–4存原样(拆行无标点制——猶面)')
WS_POEM_B = slice_between(WS, '近侍歸京邑\n移官豈至尊\n無才日衰老\n駐馬望千門', '駐馬望千門',
                          'ws 选本页 <poem> 行5–8存原样(侍面)')
WS_TITLE = slice_between(WS, '| title    = 至德二載甫自京金光門出 間道歸鳳翔 乾元初從左拾遺移華州掾 與親故別 因出此門 有悲往事',
                         '| title    = 至德二載甫自京金光門出 間道歸鳳翔 乾元初從左拾遺移華州掾 與親故別 因出此門 有悲往事',
                         'ws header 题栏(空格折叠题面——間道径取校记异字不标)')
WS_NOTES = slice_between(WS, '| notes    = {{唐詩三百首}}', '| notes    = {{唐詩三百首}}',
                         'ws header notes 行(仅选本标记无自报评级——27 页闭域含本页)')
WS_CAT3 = slice_between(WS, '[[Category:杜甫]]\n[[Category:唐诗]]\n[[Category:唐詩三百首|杜甫]]',
                        '[[Category:唐詩三百首|杜甫]]',
                        'ws 页尾类目三行繁简混排(繁简同页 23 闭域——pipe 排序键单品)')
VOL_ANCHOR = slice_between(V225, '==[[至德二載甫自京金光門出問（一作間）道歸鳳翔乾元初從左拾遺移華州掾與親故別因出此門有悲往事]]==',
                           '==[[至德二載甫自京金光門出問（一作間）道歸鳳翔乾元初從左拾遺移華州掾與親故別因出此門有悲往事]]==',
                           '卷225 自锚(校记（一作間）嵌锚中——全快照恰一——V018 登记锚为邻条)')
VOL_LINE1 = slice_between(V225, '此道昔歸順，西郊胡正繁。至今殘破膽，應有未招魂。', '應有未招魂。',
                          '卷225 <poem> 物理行1存原样(殘面——=存储行1–4拼合逐字断言)')
VOL_LINE2 = slice_between(V225, '近得歸京邑，移官豈至尊。無才日衰老，駐馬望千門。', '駐馬望千門。',
                          '卷225 <poem> 物理行2存原样(得面——=存储行5–8拼合逐字断言)')
TJ_FX = slice_between(TJ218, '敕改扶風為鳳翔郡。', '鳳翔郡。',
                      '通鑑至德元年段·改扶風為鳳翔郡(全快照恰一——首入册；窗口断言)')
TJ_JG = slice_between(TJ245, '全操等乘驛疾驅入金光門', '入金光門',
                      '通鑑太和九年段·全操疾驱入金光門(恰一——同字异时窗口；窗口断言)')
Q5_ANCHOR = slice_between(Q5, '{{SK anchor|自京竄至鳯翔喜達行在所}}', '{{SK anchor|自京竄至鳯翔喜達行在所}}',
                          '仇注卷五本诗条锚(题外有题第四面——恰一)')
Q5_YINHUA = slice_between(Q5, '從英華諸本無上六字', '無上六字',
                          '仇注卷五·英華本六字题变注(恰一——注面题变)')
Q5_BIANNIAN = slice_between(Q5, '按舊注公自京竄至鳯翔在{{YL|至德二年}}夏四月', '夏四月',
                            '仇注卷五·朱注編年(恰一——有编年注首入册仍不铸)')
Q5_LUXIAN = slice_between(Q5, '公自金光門出西歸鳯翔不應走華隂道', '走華隂道',
                          '仇注卷五·朱注路线(恰一——金光門注面；与通鑑两金光門只对照)')
Q5_QIYANG = slice_between(Q5, '岐陽即鳯翔在長安之西', '長安之西',
                          '仇注卷五·岐陽地理注(恰一——鳳翔地理注面)')
Q4_XIANGRU = slice_between(Q4, '使人奉璧間道而馳歸', '馳歸',
                           '仇注卷四·藺相如間道事典(恰一——他诗条目名下只登不挪)')

# ---------- V018 存储面重建（三面账断言：卷面=存储逐字全同，选本页差两字在账外） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-210-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 8:
    raise SystemExit('V018 t300-210 存储面不是八行——三面账断言须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[209]
if [''.join(_stored[i:i + 2]) for i in (0, 2, 4, 6)] != _sel['paragraphs']:
    raise SystemExit('存储拆四 != 选本 json 四分句——存储面即选本 json 面断言失效')
if VOL_LINE1 != ''.join(_stored[0:4]) or VOL_LINE2 != ''.join(_stored[4:8]):
    raise SystemExit('卷面两行 != 存储拼合——「正文与卷页逐字一致」断言失效(V018 之 KNOWN 须重检)')
_wlines = [l for l in re.search(r'<poem>\n(.*?)</poem>', WS, re.S).group(1).split('\n') if l]
if len(_wlines) != 8:
    raise SystemExit('ws <poem> 不再是八行（拆行无标点制）——选本页断言须重估')
if any(l.endswith(('。', '，', '？')) for l in _wlines):
    raise SystemExit('ws <poem> 出现标点——拆行无标点制断言须重估')
_diff = [i for i, (a, b) in enumerate(zip(_wlines, [l.rstrip('，。') for l in _stored]), 1) if a != b]
if _diff != [3, 5] or _wlines[2] != '至今猶破膽' or _wlines[4] != '近侍歸京邑':
    raise SystemExit(f'选本页 vs 存储/卷面差行不再是第 3/5 行 猶/侍（实 {_diff}）——账外两字断言失效')
if V018.count('猶破膽') != 0 or V018.count('近侍歸') != 0:
    raise SystemExit('V018 文件出现 猶破膽/近侍歸——「账外」断言失效（该折叠若在账内须重估）')
if V225.count('==[[至德二載甫自京金光門出問（一作間）道歸鳳翔乾元初從左拾遺移華州掾與親故別因出此門有悲往事]]==') != 1:
    raise SystemExit('卷225 自锚不再恰一——自锚在册断言须重估')
if '出問道' not in _sel['title'] or SNAP.all_qts.count('出問道') + sum(t.count('出問道') for t in SNAP.ws.values()) \
        + SNAP.all_tj.count('出問道') + ''.join(SNAP.hist.values()).count('出問道') != 0:
    raise SystemExit('json 题面「出問道」在快照不再零面（或 V018 选本标题变了）——题面三面账须重估')
if '出問（一作間）道' not in VOL_ANCHOR or '出 間道歸' not in WS_TITLE or '_間道歸' not in PAGE:
    raise SystemExit('题面三面（校记锚/空格题/页名）任一面变了——题外有题账须重估')
if WS.count('{{另') != 0 or WS.count('{{*') != 0 or '{{VH1|' in WS or '{{Vtext' in WS:
    raise SystemExit('选本页出现 另/*/VH1/Vtext 标记——裸 poem 制断言须重估')

# ---------- 通鉴年标题窗口断言（框架 window()） ----------
window(TJ218, TJ_FX, '至德元年')
window(TJ245, TJ_JG, '太和九年')

# ---------- 负证机器复查（320/118/75 规模断言在 SNAP） ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
# ① 通鑑：净句全零；金光門恰二恰两卷；改郡恰一
for _w in ('此道昔歸順', '殘破膽', '未招魂', '移官豈至尊', '駐馬望千門', '近侍歸京邑'):
    if _alltj.count(_w) != 0:
        raise SystemExit(f'通鑑「{_w}」不再全零（实 {_alltj.count(_w)}）——净句闭域须重估')
if sorted(n for n, t in SNAP.tj.items() if '金光門' in t) != ['tj-245.txt', 'tj-254.txt'] or _alltj.count('金光門') != 2:
    raise SystemExit('通鑑「金光門」不再恰二恰两卷——同字异时账须重估')
if _alltj.count('敕改扶風為鳳翔郡') != 1:
    raise SystemExit('通鑑「敕改扶風為鳳翔郡」不再恰一——WORLD 首入册断言须重估')
# ② 全唐詩：异文两针零/恰一；校记锚闭域
for _w in ('至今猶破膽', '近侍歸京邑'):
    if _allq.count(_w) != 0:
        raise SystemExit(f'全唐詩「{_w}」不再全零——异文只选本页有面断言须重估')
if _allq.count('至今殘破膽') != 1 or _allq.count('近得歸京邑') != 1:
    raise SystemExit('全唐詩「殘破膽/近得歸京邑」不再各恰一——卷面字面须重估')
_nanchor = len(re.findall(r'==\[\[[^\]]*（一作[^）]*）[^\]]*\]\]==', _allq))
if _nanchor != 33 or len(re.findall(r'==\[\[[^\]]*（一作[^）]*）[^\]]*\]\]==', V225)) != 8:
    raise SystemExit(f'全唐詩带（一作）校记的锚不再 33 枚/卷225 8 枚（实 {_nanchor}）——校记制度档扫须重估')
# ③ 史部：注面五针各恰一各在其卷；金光門注面恰一
for _w, _f in (('按舊注公自京竄至鳯翔在{{YL|至德二年}}夏四月', 'qss-卷05.txt'),
               ('公自金光門出西歸鳯翔不應走華隂道', 'qss-卷05.txt'),
               ('岐陽即鳯翔在長安之西', 'qss-卷05.txt'),
               ('{{SK anchor|自京竄至鳯翔喜達行在所}}', 'qss-卷05.txt'),
               ('使人奉璧間道而馳歸', 'qss-卷04.txt')):
    if SNAP.hist[_f].count(_w) != 1 or sum(t.count(_w) for t in SNAP.hist.values()) != 1:
        raise SystemExit(f'史部「{_w[:14]}…」不再恰一恰在 {_f}——注面账须重估')
if _hist.count('金光門') != 1:
    raise SystemExit('史部「金光門」不再恰一——金光門三面（诗/通鑑/注）账须重估')
for _w in ('此道昔歸順', '駐馬望千門', '近侍歸京邑'):
    if _hist.count(_w) != 0:
        raise SystemExit(f'史部「{_w}」不再全零——净句负扫须重估')
# ④ ws 320 页形制闭域（12-03 新基线）
def _cnt(pred):
    return sorted(n for n, t in SNAP.ws.items() if pred(t))
if sorted(k for k in SNAP.ws if '至德' in k) != [PAGE]:
    raise SystemExit('ws 「至德」页名闭域变了——恰名页账须重估')
if _cnt(lambda t: '拾遺' in t) != ['寄左省杜拾遺.txt', PAGE]:
    raise SystemExit('ws 「拾遺」两页闭域变了——题面字样账须重估')
_single = [k for k in SNAP.ws if '_' in k and '__' not in k]
if len(_single) != 6 or PAGE not in _single:
    raise SystemExit(f'ws 单下划线(空格折叠)页名不再恰 6 或本页跌出（实 {len(_single)}）——页名折叠制闭域须重估')
if len(_cnt(lambda t: t.count('{{唐詩三百首}}') and '{{Textquality' not in t)) != 27:
    raise SystemExit('ws 仅三百首标记无自报评级页不再恰 27——notes 闭域须重估')
if len(_cnt(lambda t: '[[Category:唐诗]]' in t and '[[Category:唐詩' in t)) != 23 or PAGE not in _cnt(lambda t: '[[Category:唐诗]]' in t and '[[Category:唐詩' in t):
    raise SystemExit('ws 繁简同页闭域不再恰 23 或本页跌出——繁简混页三制须重估')
if len(_cnt(lambda t: '[[Category:唐詩三百首|杜甫]]' in t)) != 1:
    raise SystemExit('ws Category:唐詩三百首|杜甫 不再恰一——pipe 排序键单品须重估')
if len(_cnt(lambda t: '[[Category:唐詩三百首' in t)) != 24 or len(_cnt(lambda t: '[[Category:杜甫]]' in t)) != 7:
    raise SystemExit('ws Category:唐詩三百首 24/Category:杜甫 7 闭域变了——类目账须重估')
if len(_cnt(lambda t: (m := re.search(r'<poem>\n(.*?)</poem>', t, re.S)) and all(not l.endswith(('。', '，', '？')) for l in m.group(1).split('\n') if l))) != 42 \
        or PAGE not in _cnt(lambda t: (m := re.search(r'<poem>\n(.*?)</poem>', t, re.S)) and all(not l.endswith(('。', '，', '？')) for l in m.group(1).split('\n') if l)):
    raise SystemExit('ws 拆行无标点 poem 页不再恰 42 或本页跌出——标点两制闭域须重估（与 V083 对句连写制成对）')
if len(_cnt(lambda t: '<onlyinclude>' in t)) != 315:
    raise SystemExit('ws <onlyinclude> 页不再恰 315——包裹制闭域须重估')
if len(_cnt(lambda t: '{{VH1|' not in t and '{{Vtext' not in t and '<poem>' in t)) != 291:
    raise SystemExit('ws 裸 poem 制（无壳）页不再恰 291——页制两制账须重估')
# ⑤ fetch.log 在册凭证
_needle = '全唐詩/卷225 -> vol225.txt 12889 chars'
if SNAP.fetch.count(_needle) != 1:
    raise SystemExit('fetch.log 卷225 在册行变了——底本在册凭证断言失效')

# ---------- 四层背景正文 ----------
BG = {
    'bg-210-scene': (
        '**两字之差在选本页面上，不在任何账内（账外两字第一枚）**：三面——存储面（V018 八行，'
        'version_code=vol-raw，=选本 json 拆八）作「至今**殘**破膽」「近**得**歸京邑」；御定卷页面'
        '（vol225 两物理行）与之**逐字全同**（生成断言：存储拼合=卷面行1/行2——V018「正文与卷页'
        '逐字一致」之 KNOWN 在册零重开）；选本页八行（**拆行无标点制**——无标点页 42 闭域含本页，'
        '与 V083 选本页对句连写制成两制）独作「至今**猶**破膽」「近**侍**歸京邑」——两字差**不在'
        'V018 折叠账内**（V018 此首摘要通篇不涉 猶/侍——生成断言 V018 文件 猶破膽/近侍歸 恰零）。'
        '与 V081 账外一字、V082 账内一字**成三制**：异文差从此有账内/账外一处/账外两处三档。'
        '**只登记不裁决**——不排除任何一面另有所据；卷面自锚的校记「問（一作間）道」校的是题面'
        '兩字（一作校记 33 锚/118 卷制度只档扫），不涉诗 body 的 猶/侍。V018 此首登记锚'
        '「==因許八奉寄江甯旻上人==」实为邻条之锚（在册域 [V018] 零重开只对照）——本诗自锚恰一'
        '首入册，锚之出入只登不纠。生成时断言：存储拆四=json 逐字；卷面两行=存储拼合逐字；'
        '选本页 vs 存储差行恰第 3/5 两行；快照三面 猶/侍 只在选本页有面。'
        '正文第二引第三十二例：V018 句读式「此道昔歸順，……駐馬望千門。」一引在先零重开硬断言。',
    ),
    'bg-210-city': (
        '**一首诗四面题名（题外有题第一枚）**：选本 json 题面「…出**問**道歸鳳翔…」——此题面'
        '全快照零面（机器断言 0 命中：qts/ws/tj/史部皆无「出問道」）；御定卷页自锚作「出**問'
        '（一作間）**道」——校记嵌进锚里；选本页页名与题栏作「出_**間**道」——整理者径取校记'
        '异字入题不标（页名单下划线空格折叠制 6 页闭域含本页——与 V082 的 __ 消歧形 104 页成'
        '两制）；仇注条目名「自京竄至鳯翔喜達行在所」——注面题面第四面（PERSON 层入引）。'
        '四面只登不裁，哪面是「正题」不做判决。页形制：notes 行仅「{{唐詩三百首}}」无自报评级'
        '（该串恰本页面首入册——27 页闭域含本页；V073 在册的 50% 串此页无有）；页尾类目三行'
        '**繁简混排**「杜甫/唐诗(简)/唐詩三百首|杜甫(繁+pipe 排序键)」——繁简同页 23 页闭域含'
        '本页，与 V083 纯繁体、V081/V082 纯简体**成三制**；pipe 排序键单品恰一页——整理者动作'
        '皆非史料声明、不升格（V048）。**恰新建 source 一枚**：source-ws-t300-210——此诗 V018 立'
        '正文走卷页路（vol-raw），选本页此前从无源行，本迁移第一次立之（audit 断言恰一枚 '
        'poetry_source INSERT、回滚恰删此一枚；与 V083 零新建成两制）。',
    ),
    'bg-210-world': (
        '**诗走过的地方各有一面史账（同字异时第一枚）**：凤翔面「**敕改扶風為鳳翔郡。**」'
        '（至德元年窗口，全快照恰一）——此诗题里的鳳翔正是改名后的行在之路；金光門面'
        '「**全操等乘驛疾驅入金光門**」（太和九年窗口，恰一）——同一座门在通鑑的出现比杜甫'
        '晚八十年：**同字异时，只登不连**，不与诗连线铸因果。通鑑「金光門」恰二处两卷'
        '（tj-245/tj-254）——tj-254「田令孜帥神策兵五百奉帝自金光門出」V015 在册零重开不引'
        '只对照。鳳翔 223 处 41 卷、行在 23 卷只档扫不引；此诗净句五枚通鑑恰零；注面朱注'
        '「改扶風為鳯翔郡」（鳯异体）引舊書与通鑑敕文同事**各面各登不互证**（PERSON 入引）。'
        '节镇行在账与诗为对照判决非史实因果——诗不因通鑑作，通鑑不因此诗存。',
    ),
    'bg-210-person': (
        '**仇注有本诗条，且有编年注（注面本诗条首入册）**：仇注卷五条目锚'
        '「**自京竄至鳯翔喜達行在所**」——此诗在注家名下的第四面题（题外有题）；注'
        '「**從英華諸本無上六字**」（题变注：注家自记题面异本）、**朱注編年**「**按舊注公自京'
        '竄至鳯翔在{{YL|至德二年}}夏四月**」——**有编年注首入册**（与 V083 无编年注可采恰成'
        '对照）：然注面编年是一家之言，**仍不铸 time.span**（零铸造不变量），只登不铸；'
        '朱注路线「**公自金光門出西歸鳯翔不應走華隂道**」与岐陽地理「**岐陽即鳯翔在長安之西**」'
        '——金光門在史面两枚（WORLD）、注面一枚（PERSON），**三面各登各账不连线**。仇注卷四'
        '「**使人奉璧間道而馳歸**」（藺相如事典注間道）挂他诗条目名下——**注面条目他诗只登'
        '不挪**（V081 判例同型），不为本诗背书。两史甫传诸段本迁移**零入引**（PERSON 层纯注面'
        '第一枚——与 V082/V083 两史入引成对照）。KNOWN 零如实记录第四十例（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-210-scene': (1, 2), 'bg-210-city': (3, 4),
            'bg-210-world': (5, 6), 'bg-210-person': (7, 8)}
BG_AUDIENCE = {'bg-210-scene': 'PRIMARY', 'bg-210-city': 'JUNIOR',
               'bg-210-world': 'SENIOR', 'bg-210-person': 'JUNIOR'}
BG_TITLES = {
    'bg-210-scene': '眼前：两字之差在谁面上',
    'bg-210-city': '这座城：一首诗四面题名',
    'bg-210-world': '这个天下：行在之路与一座晚八十年的门',
    'bg-210-person': '这个人：注家的本题与编年注',
}
CLAIMS = {
    'claim-bg-210-scene': ('FACT', 'LIKELY',
        '三面存原样入引：选本页 <poem> 八行拆行无标点（**猶/侍面**——42 页闭域）、卷页自锚+两物理行'
        '（**殘/得面**——与存储拼合逐字全同断言·V018 KNOWN 零重开）、存储面（=选本 json）在册对照；'
        '**账外两字第一枚**（猶破膽/近侍歸 在 V018 文件恰零断言——与 V081 账外一字/V082 账内一字成三制）；'
        '差行恰第 3/5 断言+净句 118 卷/75 通鑑/14 史部分布断言；一作校记 33 锚/卷225 8 锚只档扫；'
        'V018 邻锚登记语在册 [V018] 零重开只对照；零 {{另}}/{{*}}/壳断言；正文第二引第三十二例零重开'),
    'claim-bg-210-city': ('FACT', 'LIKELY',
        '**题外有题第一枚**：json 题面「出問道」全快照零面断言+卷锚「問（一作間）」校记嵌锚+选本页'
        '页名/题栏「間道」空格折叠（单下划线 6 页闭域含本页——与 __ 消歧 104 页两制）——四面题名只登'
        '不裁；notes 仅三百首无评级（恰本页面首入册·27 闭域——V073 50% 串此页无有）；类目三行繁简混排'
        '（繁简同页 23 闭域含本页——纯繁(V083)/纯简(V081/V082)/混排三制；pipe 排序键单品恰一页——V048 '
        '不升格）；**恰新建 source 一枚 source-ws-t300-210**（此诗 V018 走 vol-raw 选本页无源——audit '
        '断言 INSERT 恰一枚/回滚恰删一枚——与 V083 零新建成两制）'),
    'claim-bg-210-world': ('FACT', 'LIKELY',
        '两枚通鑑首入册各恰一各一窗口：改鳳翔郡（至德元年——行在之路）+全操入金光門（太和九年——'
        '**同字异时第一枚**：同门晚八十年只登不连）；通鑑金光門恰二恰两卷闭域——tj-254 田令孜语 V015 '
        '在册零重开不引（域断言）；鳳翔 223 处 41 卷/行在 23 卷只档扫；净句五枚通鑑恰零；注面鳯体'
        '改郡与通鑑敕文同事各面各登不互证；对照判决非史实因果'),
    'claim-bg-210-person': ('FACT', 'LIKELY',
        '注面本诗条五针各恰一入册：仇注五条目锚（**题外有题第四面**）+英華六字题变注+**朱注編年'
        '有编年注首入册**（与 V083 无编年注对照——仍不铸 time.span·零铸造不变量）+朱注路线（金光門'
        '注面——与通鑑两金光門三面各账不连线）+岐陽地理注；仇注四藺相如間道事典他诗条目只登不挪'
        '（V081 判例同型）；**两史入引零**（PERSON 层纯注面第一枚——与 V082/V083 成对照）；'
        'KNOWN 零如实记录第四十例'),
}
CITATIONS = [
    ('claim-bg-210-scene', 'source-ws-t300-210',
     '选本页 <poem> 拆行八行无标点存原样（猶/侍面——与存储/卷面差恰第 3/5 行断言；全页零'
     '{{另}}/{{*}}+无壳断言；此页 V084 第一次立源——恰新建一枚）',
     join(WS_POEM_A, WS_POEM_B)),
    ('claim-bg-210-scene', 'source-quantangshi-225',
     '卷225 自锚（校记（一作間）嵌锚恰一）+<poem> 两物理行存原样（殘/得面——=存储拼合逐字断言·'
     'V018 KNOWN 零重开；一作校记 33 锚/118 卷制度档扫）',
     join(VOL_ANCHOR, VOL_LINE1, VOL_LINE2)),
    ('claim-bg-210-city', 'source-ws-t300-210',
     '题栏空格折叠「間道」面（校记异字径入题不标）；notes 仅三百首无评级（27 闭域含本页）；类目'
     '繁简混排 pipe 键单品（23/恰一——整理者动作不升格 V048）',
     join(WS_TITLE, WS_NOTES, WS_CAT3)),
    ('claim-bg-210-world', 'source-zizhi-tongjian-events',
     '通鑑两枚各恰一（至德元年窗口改鳳翔郡·太和九年窗口入金光門——同字异时只登不连；金光門恰二'
     '两卷·V015 段不引；净句通鑑恰零；对照判决非史实因果）',
     join(TJ_FX, TJ_JG)),
    ('claim-bg-210-person', 'source-dushi-xiangzhu-05',
     '仇注卷五本诗条五针（题面第四面+英華六字题变+朱注編年有编年注首入册仍不铸+朱注路线+岐陽'
     '地理——鳯体照登不裁；注源复用零新建）',
     join(Q5_ANCHOR, Q5_YINHUA, Q5_BIANNIAN, Q5_LUXIAN, Q5_QIYANG)),
    ('claim-bg-210-person', 'source-dushi-xiangzhu',
     '仇注卷四藺相如間道事典（他诗条目名下只登不挪——V081 判例同型；不为本诗背书；注源复用）',
     Q4_XIANGRU),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 65 首·五律八句 2/2/2/2 顺次）；史实句均有逐字引证；'
                 '系年第五十九次判决（不考本诗系年——仇注虽有朱注編年（注面有编年注首入册），'
                 '一家之言不铸 time.span，通鑑两窗口只立该段纪年；零铸造不变量）；**恰新建 '
                 'source 一枚**（source-ws-t300-210——此诗 V018 走 vol-raw 选本页此前无源；audit '
                 '断言 INSERT 恰一枚/回滚恰删一枚；与 V083 零新建成两制）；**账外两字第一枚**'
                 '（选本页 猶破膽/近侍歸 与存储=卷面逐字全同的 殘/得 差恰两字·在 V018 账外（文件'
                 '恰零断言）·与 V081 账外一字/V082 账内一字成三制·只登记不裁决）；**题外有题'
                 '第一枚**（json 問道全快照零面断言/卷锚問（一作間）/选本页間道/仇注自京竄至鳯翔'
                 '——四面题名只登不裁）；金光門同字异时第一枚（通鑑恰二恰两卷·V015 段在册零重开）；'
                 '繁简混页 23/notes 无评级 27/拆行无标点 42/单下划线页名 6 闭域（V048 不升格）；'
                 '注面他诗条目只登不挪（V081 判例同型）；两史入引零（PERSON 纯注面第一枚）；'
                 '正文第二引第三十二例零重开；KNOWN 零如实记录第四十例（audit 反向断言）；'
                 '判例关键语零入引文。' for k in BG}


DESC_EN = 'Du Fu\'s "In the Second Year of Zhide, Leaving the Capital through the Golden Gate by the By-Road to Fengxiang..." (work-t300-210) background layers (stage-D poem 65; five-character regulated verse, eight lines, 2/2/2/2): dating verdict fifty-nine, still zero minting -- the commentary for once HAS a dating note (first registered here: Zhu note, Zhide 2, summer 4th month), yet a single commentator\'s year is not cast into time.span. NEW SOURCE, exactly one: source-ws-t300-210 -- V018 established this poem through the volume face (vol-raw), so the anthology page had never had a source row; paired with V083\'s zero-new into two regimes (audit asserts exactly one INSERT, exactly one rollback deletion). OUT-OF-LEDGER TWO CHARACTERS, first of its kind: stored face (= selection-json) and volume vol225 are verbatim identical (generator-asserted joins) and read 至今殘破膽 / 近得歸京邑; the anthology page, in its eight-line punct-free regime (closed set 42, pairing with V083\'s couplet-joined page), alone reads 至今猶破膽 / 近侍歸京邑 -- a two-character divergence registered NOWHERE in V018 (asserted zero across the whole V018 file), completing the three regimes with V081\'s out-of-ledger single character and V082\'s in-ledger single character. Registered, never adjudicated. FOUR TITLE FACES, first instance: selection-json reads 問道 (this title face has zero face anywhere in the snapshot -- asserted); the volume anchor embeds the collation note 問（一作間） (institution: 33 such anchors, 8 in vol227, filed); the ws page name and title bar take the variant 間道 outright without marking (single-underscore space-folding regime, closed set 6); Qichun\'s commentary entry is titled 自京竄至鳯翔喜達行在所 -- the fourth face, the commentary\'s own title for the same poem. V018\'s registered anchor for this poem is actually the neighbor\'s anchor (closed domain [V018], un-reopened, cross-checked only); the self-anchor enters unique. WORLD, SAME GATE TWO ERAS, first form: the rename of Fengxiang commandery (Zhide 1 window -- the road to the emperor\'s travelling court the poem names) and Cui Gan-era horsemen riding hard into the Golden Gate (Taihe 9 window -- the same gate eighty years after Du Fu): same characters, different centuries, registered unconnected; Tongjian 金光門 exactly twice in two files, the V015-registered Huang Chao-era exit sentence closed and unquoted. PERSON: the commentary entry for this very poem enters first -- entry anchor, the Yunhua six-character title variant note, the dating note, Zhu\'s route note (the commentary face of the Golden Gate: poem/history/commentary three faces, three ledgers, never merged) and Qiyang geography; the Sima Xiangru by-road allusion sits under ANOTHER poem\'s entry (registered, not borrowed, V081 precedent); the two dynastic histories enter zero times this migration -- first PERSON layer built purely on commentary. KNOWN zero honestly recorded (thirty-ninth instance); body use-ceiling thirty-second instance.'


def build():
    L = []
    A = L.append
    A("""-- V084：杜甫《至德二載甫自京金光門出問道歸鳳翔…》(work-t300-210) 四层背景（阶段 D 第 65 首·账外两字与题外有题）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014、V015、V016、V017、V018、V020、V021–V027、V032、V033、V035、V039、
--       V042、V047、V048、V049、V052、V053、V055–V083 已执行
--       （work-t300-210 与其 text-work-t300-210-ws（version_code=vol-raw——V018 立此诗正文走卷页路：
--       底本 全唐詩/卷225，登记锚点「==因許八奉寄江甯旻上人==」——实为邻条锚（在册 [V018] 零重开
--       只对照）；存储八行=选本 json 拆八=卷面两行拼合逐字全同（三面 殘/得 一致——生成断言）；
--       source-quantangshi-225（V018 立/V021/V080 复用——本迁移再复用零新建）、
--       source-zizhi-tongjian-events（V014/V015 立）、source-dushi-xiangzhu（卷四——V017 立）、
--       source-dushi-xiangzhu-05（卷五——V025 立）是既有行；
--       **本迁移恰新建一枚 source：source-ws-t300-210**——《唐詩三百首》选本页源（此诗选本页
--       第一次立源——audit 断言本文件恰一枚 poetry_source INSERT、回滚恰删此一枚）；
--       person-tang-du-fu 挂 PENDING 署名；判例在册句（V018 句读式「此道昔歸順，……駐馬望千門。」、
--       V015「田令孜帥神策兵五百奉帝自金光門出」、V016/V032/V047 左拾遺诸语、V073「50%」notes 串、
--       V081/V082/V083 三面账诸句——只对照不重开）。
--
-- 数据源（可复现）：emit_v084.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（exit 0：V018 依赖面不断链，
--   210 卷面两行可复现）：
--   ws-poems/至德二載甫自京金光門出_間道歸鳳翔_…txt（恰名页存在——单下划线空格折叠形 6 页闭域
--   含本页；<poem> 拆行八行无标点（猶/侍面）——42 页闭域含本页；题栏空格折叠間道面；notes 仅
--   三百首无评级 27 闭域；类目三行繁简混排——繁简同页 23 闭域含本页·pipe 排序键单品；全页零
--   {{另}}/{{*}}+无壳机器断言）、全唐詩快照卷225（自锚恰一（校记（一作間）嵌锚中）+<poem> 两
--   物理行（殘/得面）——存储拼合=卷面逐字全同断言；犹/侍两针 118 卷全零断言；一作校记 33 锚/
--   卷225 8 锚制度档扫）、选本 json（第 210 首——题面「出問道」全快照零面断言）、V018 存储面
--   重建三面账断言（V018 文件 猶破膽/近侍歸 恰零——**账外两字**）、fetch.log（卷225 在册行
--   「全唐詩/卷225 -> vol225.txt 12889 chars」——底本在册凭证只断言不入引）、通鑑卷218/245
--   （两枚逐字入引+两窗口断言 至德元年/太和九年）+通鑑 75 卷负证（净句六针全零；金光門恰二
--   恰两卷闭域）+全唐詩负证（殘/得各恰一；猶/侍全零）+史部负证（注面五针各恰一各在其卷；
--   金光門注面恰一；净句全零）+既有迁移引文域逐句查重——在册零重开、新源未立/复用源在册
--   前提全部生成时断言。
--
-- 做：4 BACKGROUND content/claim/background + 6 组逐字引用（(claim,source) 主键每对恰一行）+
--   4 background_line（五律八句 **2/2/2/2 顺次**：scene→1,2 city→3,4 world→5,6 person→7,8，
--   绑 text-work-t300-210-ws 的 8 行）+ 恰新建 source 一枚（source-ws-t300-210）+
--   不碰 poetry_text_line。
-- 不做：**不新建除 ws-t300-210 外的任何 source**（audit 断言恰一枚、回滚恰删此一枚）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「两字之差谁都没记过账，一首诗的题名有四面」）：
--   * **账外两字（猶破膽/近侍歸）只登记不裁决**：该两字不在 V018 折叠账内（文件恰零断言），
--     也不在任何既往册内；不排除编者另有所据本；三面各存原样入引；
--   * **题外有题四面（問道/問（一作間）/間道/自京竄至鳯翔）只登不裁**——json 题面全快照零面
--     （断言），卷锚校记只校题面兩字不涉诗 body；
--   * V018 此首登记锚为**邻条锚**：在册 [V018] 零重开只对照，本迁移不以邻锚铸任何事实；
--   * 本诗不考系年：仇注虽有**朱注編年**（有编年注首入册——与 V083 无编年注对照），一家之言
--     **仍不铸 time.span**；通鑑两窗口只立该段纪年——**不主张本诗作于任何年**；
--   * **金光門同字异时只登不连**：太和九年那段与杜甫无关，tj-254 段 V015 在册零重开不引；
--   * 行在之路与诗为对照判决非史实因果——通鑑不因此诗存此段，诗不因通鑑作此句；
--   * 注面编年/路线/地理与通鑑同事各面各登不互证；注面他诗条目（藺相如事典）只登不挪（V081）；
--   * 页名折叠/notes/类目繁简混排/pipe 键系整理者动作：非史料声明、不升格，V048 判例；
--   * 「通鉴无名/净句全零」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第四十例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014/V015/V016/V017/V018/V020–V027/V032/V033/V035/V039/V042/V047/V048/V049/V052/
--     V053/V055–V083 已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 83，不含 84
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-210-%';             -- 空
--   SELECT id FROM poetry_source WHERE id = 'source-ws-t300-210';       -- 空（本迁移新建）
--   SELECT id FROM poetry_source WHERE id IN ('source-quantangshi-225',
--     'source-zizhi-tongjian-events','source-dushi-xiangzhu','source-dushi-xiangzhu-05');  -- 恰四行（全既有）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-210-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-210-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-210';                                  -- 8（2/2/2/2）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-210-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id = 'source-ws-t300-210'; -- 1
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-210'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-210';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-210-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V084_rollback.sql（按 id 全枚举删除；source 恰删 source-ws-t300-210 一枚——
--   本迁移新建（恰一枚，审计断言）；quantangshi-225 系 V018 所立（V021/V080 复用）、
--   tongjian/dushi-xiangzhu(-05) 各系他迁移所立——绝不删；work-t300-210 本体与其 text_line
--   8 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. 新建选本页源一枚（source-ws-t300-210——此诗选本页第一次立源） ----------')
    src = [{'id': 'source-ws-t300-210',
            'title': '维基文库《唐詩三百首》页面：至德二載甫自京金光門出 間道歸鳳翔…（页名空格折叠形）',
            'author': None, 'edition': '维基文库《唐詩三百首》录入本',
            'url': 'https://zh.wikisource.org/wiki/' + PAGE,
            'rights_note': '维基文库录入本，公有领域古籍。本行由 emit_v084.py 对 /tmp/src-dl 快照逐字定位。此诗 V018 立正文用的是《御定全唐詩》卷225（source-quantangshi-225，version_code vol-raw，登记锚点「==因許八奉寄江甯旻上人==」——实为邻条锚，本迁移只对照不重开）——三面账：存储面（=选本 json）与卷面逐字全同（殘/得），选本页独作 猶/侍——两字之差不在 V018 账内（账外两字第一枚，只登记不裁决）。选本页拆行无标点、题栏径取校记异字「間道」不标、notes 仅选本标记无自报评级、类目繁简混排——整理者动作只登记。核验状态保持 PENDING。',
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
            background_rows(BG, 'work-t300-210',
                            {'bg-210-scene': 'SCENE', 'bg-210-city': 'CITY',
                             'bg-210-world': 'WORLD', 'bg-210-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文 ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（五律八句 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-210-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(84, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        84, BG, CLAIMS, ['source-ws-t300-210'],
        ['-- V084 精确回滚：只删 V084 插入的行（id 全枚举）。source 恰删新建一枚——',
         '-- source-ws-t300-210（本迁移所立，恰一枚，审计断言）；quantangshi-225 系 V018 所立',
         '-- （V021/V080 复用）、tongjian/dushi-xiangzhu(-05) 各系他迁移所立——绝不删；',
         '-- work-t300-210 本体与其 text_line 8 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V084',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '此道昔歸順，……駐馬望千門。', ['V018']),
        ('V018 此首登记邻锚在册语(零重开前提)', '==因許八奉寄江甯旻上人==', ['V018']),
        ('V015 在册金光門出语(本迁移不引前提)', '田令孜帥神策兵五百奉帝自金光門出', ['V015']),
        ('本诗底本卷页源已立(V018/V021/V080——再复用前提)', 'source-quantangshi-225', ['V018', 'V021', 'V080']),
        ('通鉴事件源已立(V014/V015——复用前提)', 'source-zizhi-tongjian-events', None),
        ('杜集注卷四源已立(V017 立——复用前提)', 'source-dushi-xiangzhu', None),
        ('杜集注卷五源已立(V025 立——复用前提)', 'source-dushi-xiangzhu-05', None)):
    _mode = 'whole' if _needle.startswith('source-') else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('选本页 poem 行1–4(猶面)', WS_POEM_A),
        ('选本页 poem 行5–8(侍面)', WS_POEM_B),
        ('题栏空格折叠間道行(单品)', WS_TITLE),
        ('notes 仅三百首无评级行(27 闭域针)', WS_NOTES),
        ('类目三行繁简混排(单品)', WS_CAT3),
        ('卷225 校记自锚(恰一)', VOL_ANCHOR),
        ('卷225 poem 物理行1(殘面)', VOL_LINE1),
        ('卷225 poem 物理行2(得面)', VOL_LINE2),
        ('通鑑改扶風為鳳翔郡段', TJ_FX),
        ('通鑑全操入金光門段', TJ_JG),
        ('仇注五本诗条锚(题面第四面)', Q5_ANCHOR),
        ('仇注五英華六字题变注', Q5_YINHUA),
        ('仇注五朱注編年(有编年注首入册)', Q5_BIANNIAN),
        ('仇注五朱注路线(金光門注面)', Q5_LUXIAN),
        ('仇注五岐陽地理注', Q5_QIYANG),
        ('仇注四藺相如間道事典', Q4_XIANGRU)):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM_A, WS_POEM_B, WS_TITLE, WS_NOTES, WS_CAT3,
              VOL_ANCHOR, VOL_LINE1, VOL_LINE2, TJ_FX, TJ_JG,
              Q5_ANCHOR, Q5_YINHUA, Q5_BIANNIAN, Q5_LUXIAN, Q5_QIYANG, Q4_XIANGRU]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：三面各入其源引文；存储拼合=卷面逐字（生成段已断言，这里卡引文面）；账外两字零入他引
    ws_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-210-scene' and s == 'source-ws-t300-210')
    v_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-210-scene' and s == 'source-quantangshi-225')
    for tok in ('至今猶破膽', '近侍歸京邑', '此道昔歸順', '駐馬望千門'):
        if tok not in ws_s:
            bad.append(f'选本面要素「{tok}」未入 SCENE 选本引文（三面账硬卡）')
    for tok in ('至今殘破膽', '近得歸京邑', '問（一作間）道'):
        if tok not in v_s:
            bad.append(f'卷页面要素「{tok}」未入 SCENE 卷页引文（殘/得面+校记锚硬卡）')
    for tok in ('至今殘破膽', '近得歸京邑'):
        if tok in ws_s:
            bad.append(f'存储/卷面字「{tok}」混入选本页引文——各面各从其录硬断言失效')
    for tok in ('至今猶破膽', '近侍歸京邑'):
        if tok in v_s:
            bad.append(f'选本页独有字「{tok}」混入卷页引文——账外两字只选本页有面硬断言失效')
    if '此道昔歸順，……駐馬望千門。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样面，句读式不重开')
    if '==因許八奉寄江甯旻上人==' in cited:
        bad.append('V018 邻锚登记语重开了——在册 [V018] 只对照不入引')
    # CITY：四面题面件入引；不升格声明入 locator
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-210-city' and s == 'source-ws-t300-210')
    for tok in ('間道歸鳳翔', '| notes    = {{唐詩三百首}}', '[[Category:唐诗]]', '[[Category:唐詩三百首|杜甫]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:14]}…」未入引文（闭域判决硬卡）')
    _c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-210-city' and s == 'source-ws-t300-210')
    if '不升格' not in _c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    # WORLD：两枚入引；窗口声明入 locator；V015 在册语零入引
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-210-world' and s == 'source-zizhi-tongjian-events')
    for tok in ('敕改扶風為鳳翔郡', '全操等乘驛疾驅入金光門'):
        if tok not in w_ex:
            bad.append(f'WORLD 通鉴引文缺要素「{tok}」（行在之路+同字异时硬卡）')
    if '田令孜' in cited:
        bad.append('V015 在册田令孜语混入本迁移引文（零重开硬断言失效）')
    w_loc = next(loc for c, src, loc, _ in CITATIONS if c == 'claim-bg-210-world' and src == 'source-zizhi-tongjian-events')
    for tok in ('至德元年', '太和九年'):
        if tok not in w_loc:
            bad.append(f'WORLD locator 须点出{tok}窗口')
    # PERSON：注面六针各入其源引文；他诗条目声明入 locator；鳯体照登
    p5 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-210-person' and s == 'source-dushi-xiangzhu-05')
    p4 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-210-person' and s == 'source-dushi-xiangzhu')
    for tok in ('自京竄至鳯翔喜達行在所', '從英華諸本無上六字', '至德二年', '公自金光門出西歸鳯翔', '岐陽即鳯翔'):
        if tok not in p5:
            bad.append(f'PERSON 卷五注面要素「{tok}」未入引文（注面五针硬卡）')
    if '使人奉璧間道而馳歸' not in p4:
        bad.append('藺相如間道事典未入 PERSON 卷四引文（他诗条目硬卡）')
    _p4_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-210-person' and s == 'source-dushi-xiangzhu')
    if '只登不挪' not in _p4_loc:
        bad.append('PERSON 卷四 locator 须含「只登不挪」声明（V081 判例）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '此道昔歸順，……駐馬望千門。', '==因許八奉寄江甯旻上人==',
        '田令孜帥神策兵五百奉帝自金光門出',
        '遠送從此別，……寂寞養殘生。', '| notes    = {{Textquality|50%}}{{唐詩三百首}}',
        '==[[野望 (杜甫)|野望]]==', '==[[客至（喜崔明府相過）]]==',
        '戍鼓斷人行，……況乃未休兵。', '| author   = 杜甫', 'header author=杜甫',
        '嚴武鎮成都，奏為節度', '會嚴武節度劍南東、西川，往依焉。',
        '武與甫世舊，待遇甚隆', '大曆中，出瞿唐', '戎馬關山北', '吳楚東南坼',
        '近鄉情更怯', '時所在寇奪', '甫家寓鄜', '十五載，禄山䧟京師'), bad)
    check_shape(BG_LINES, {'bg-210-scene': (1, 2), 'bg-210-city': (3, 4),
                           'bg-210-world': (5, 6), 'bg-210-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-210-ws', 8, bad)
    # 恰新建 source 一枚（正反断言；四复用源零删除）
    check_sources(sql, rb, ['source-ws-t300-210'],
                  ('source-quantangshi-225', 'source-zizhi-tongjian-events',
                   'source-dushi-xiangzhu', 'source-dushi-xiangzhu-05'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=6)
    check_no_cast(sql, ('work-t300-210',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '账外两字第一枚',      # SCENE
        '只登记不裁决',        # SCENE
        '正文第二引第三十二例',  # SCENE
        '题外有题第一枚',      # CITY
        '恰新建 source 一枚',  # CITY
        '不升格',              # CITY V048
        '同字异时第一枚',      # WORLD
        '只登不连',            # WORLD
        '对照判决非史实因果',  # WORLD
        '只登不挪',            # PERSON V081 判例同型
        '有编年注首入册',      # PERSON
        '不铸',                # PERSON（time.span 不铸声明）
        'KNOWN 零如实记录第四十例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 84, bad)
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
              f'V018 存储八行=选本 json 拆四逐字断言+卷面两行=存储拼合逐字全同断言（V018 KNOWN 面'
              f'三面对齐）+选本页 vs 存储差行恰第 3/5 行 猶/侍 断言+V018 文件 猶破膽/近侍歸 恰零断言'
              f'（**账外两字第一枚**——与 V081 账外一字/V082 账内折叠成三制）+拆行无标点断言+json 题面'
              f'「出問道」全快照零面断言+四面题面（問道/問（一作間）/空格間道/仇注自京竄至鳯翔）齐在'
              f'断言+选本页零 {{{{另}}}}/{{{{*}}}} 与无壳断言；两处年标题窗口断言（至德元年/太和九年）；'
              f'负证机器复查五层（通鉴净句六针全零+金光門恰二恰两卷闭域+改郡恰一+全唐詩 猶/侍全零与'
              f'殘/得各恰一+一作校记 33 锚/卷225 8 锚制度档扫+史部注面五针各恰一各在其卷与金光門注面'
              f'恰一与净句全零+ws320 至德页名恰本页+拾遺两页+单下划线页名恰 6 含本页+notes 无评级恰 27'
              f'+繁简同页恰 23 含本页+pipe 键恰一+Category 24/杜甫 7+拆行无标点恰 42 含本页+onlyinclude'
              f' 恰315+裸 poem 恰291+fetch 225 在册行断言，快照变动即中止）；前提全库查重硬卡七件'
              f'（V018 句读式/邻锚/V015 田令孜语/quantangshi-225 域 [V018,V021,V080] 在册零重开）+十六'
              f'首引句零域断言+四复用源在册前提断言；SCENE 三面要素入引+各面字零串面硬断言+V018 句读式'
              f'与邻锚零入引断言；CITY 四形制件入引+不升格声明入 locator；WORLD 两枚入引+田令孜零入引'
              f'硬断言+两窗口声明入 locator；PERSON 卷五五要素+卷四事典入引硬卡+只登不挪声明入 locator；'
              f'判例只引不重开断言（含 V018/V015/V073/V081/V082/V083 诸句在内）；五律八句 2/2/2/2 形制'
              f'断言；零 KNOWN 反向断言；**恰新建 source 正反断言（INSERT 恰一枚/回滚恰删此一枚）+四'
              f'既有源零删除断言**；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
