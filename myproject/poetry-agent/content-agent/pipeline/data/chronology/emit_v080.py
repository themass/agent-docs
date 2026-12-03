#!/usr/bin/env python3
"""阶段 D 第 61 首：生成 V080——杜甫《月夜憶舍弟》(work-t300-211, V018 已立) 四层背景。

**恰新建 source 一枚：source-ws-t300-211**——《唐詩三百首》选本页源（此诗第一次有选本页源：
V018 立此诗正文走的是**卷页路**（version_code=vol-fold，底本 全唐詩/卷225，锚 ==月夜憶舍弟==），
选本页从未立源——本迁移把选本页的实存面（异文所在面）第一次入册；audit 断言恰一枚 source
INSERT、回滚恰删此一枚；source-quantangshi-225（V018 立，V021 复用——第三次复用零新建）、
source-zizhi-tongjian-events（V014/V015）、source-jiutangshu-dufu / source-xintangshu-wenyi
（V016）全部复用）。

**存储面即定読面·卷页定読第一枚**：此诗是 V018 三十八枚 vol 路线行中存储面≠选本面的一枚——
选本页「戍鼓斷人行，**邊秋**一雁聲。」「寄書長**不達**」与卷页「**秋邊**一雁聲」「寄書長**不避**」
两处两字之差（词序倒置+用字异），另有 鄕/鄉 登记折叠；V018 存储八行逐字=卷页面折鄕→鄉
（生成时双向断言：卷页两物理行=存储行拼合、存储四行对=选本四行对差恰两处）。**选本页零 {{另}}
标记**（全页机器断言）——两字之差不是编者登记的异读装置，是页面实存面：
**异文跨面见证对第三枚·零标记枚首见**（V077 两面互异各带标记——本页裸差）。

**通鉴账不考系年只立天下**：「況乃未休兵」——通鑑 75 卷「未休兵」全零、「息兵」12/「休兵」7
（同字两界第二十五形态：史书谋息兵、诗人身在兵未休之中），乾元二年（己亥，七五九）段
九節度使潰於相州：「大風忽起，吹沙拔木，天地晝晦，咫尺不相辨」+「九節度之潰於相州也，
魯炅…飲藥而死」两段逐字入引（年标题窗口机器断言——人相食句在**上元元年**标题之下，
本迁移不引不触）；诗语 戍鼓/雁聲/故鄉明/問死生/舍弟 通鑑全零（闭域）。

PERSON：杜甫传两史未引句第一次入册——旧唐書「時關畿亂離，糓食踊貴，甫寓居成州同谷縣，
自負薪採稆，兒女餓殍者數人。」+新唐書「關輔饑，輒棄官去，客秦州，負薪采橡栗自給。」+
「甫又善陳時事，律切精深，至千言不少衰，世號「詩史」。」（各全快照恰一，域零机器断言）；
两史行迹措辞互异（同谷/採稆 vs 秦州/橡栗）只登不裁；V018 作者判定（锚点无署名，LIKELY）
在册零重开。KNOWN 零第卅六例；正文第二引第二十八例（V018 句读式「戍鼓斷人行，……況乃未休兵。」
一引在先零重开硬断言）。八句五律 shape **2/2/2/2**（V033 判例顺次）。

用法: python3 -I emit_v080.py --out-sql <path> --out-rollback <path> [--dry-run]
"""
import argparse
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from emit_common import (  # noqa: E402
    POETRY_SQL_DIR, Premises, Snap, background_rows, bgline_union, cited_blob,
    citation_union, claim_rows, claim_selection_rows, check_bgline_count,
    check_id_unique, check_idempotent, check_no_cast, check_no_textline_touch, need,
    check_not_reopen, check_pairs, check_phrases, check_shape, check_slices,
    check_sources, check_widths, check_zero_known, content_rows, guard, join,
    rollback_sql, slice_between, sql_s, version_row, window)

import json
LEDGER = pathlib.Path(HERE.parent / 'corpus' / 'snapshot-ledger-2026-12-03.json')
_e = json.loads(LEDGER.read_text(encoding='utf-8'))['expect']
SNAP = Snap(expect_ws=_e['ws'], expect_qts=_e['qts'], expect_tj=_e['tj'])   # 320/118/75——12-03 新账
WS = SNAP.ws['月夜憶舍弟.txt']
V225 = SNAP.qts['vol225.txt']
TJ221 = SNAP.tj['tj-221.txt']
JTS = SNAP.hist['jts-卷190下.txt']
XTS = SNAP.hist['xts-卷201.txt']
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')

# ---------- 切片（唯一锚点，逐字节；2026-12-03 快照实测全部页内恰一/全域恰一注明处除外） ----------
WS_POEM_A = slice_between(WS, '戍鼓斷人行，邊秋一雁聲。', '戍鼓斷人行，邊秋一雁聲。',
                          'ws 选本页 poem 行1存原样(邊秋——选本词序面)')
WS_POEM_B = slice_between(WS, '露從今夜白，月是故鄉明。', '露從今夜白，月是故鄉明。',
                          'ws 选本页 poem 行2存原样(鄉——选本字形面)')
WS_POEM_C = slice_between(WS, '有弟皆分散，無家問死生。', '有弟皆分散，無家问死生。'.replace('问', '問'),
                          'ws 选本页 poem 行3存原样')
WS_POEM_D = slice_between(WS, '寄書長不達，況乃未休兵。 ', '寄書長不達，況乃未休兵。 ',
                          'ws 选本页 poem 行4存原样(不達——选本用字面+行尾随行空格照登)')
WS_NOTE = slice_between(WS, '| notes    = {{Textquality|50%}}', '| notes    = {{Textquality|50%}}',
                        'ws notes 整值独立成行(五〇评级无底本回指——17 页闭域含本页)')
WS_300 = slice_between(WS, '\n{{唐詩三百首}}\n', '\n{{唐詩三百首}}\n',
                       'ws {{唐詩三百首}}独立行挂法(62 页闭域含本页——与 V077 随尾 160 页闭域对成挂法账新基线)')
WS_CAT = slice_between(WS, '[[Category:杜甫]]\n[[Category:唐诗]]\n[[Category:五言律詩]]\n[[Category:懷鄉詩]]',
                       '[[Category:懷鄉詩]]',
                       'ws 页尾类目四行四元组(杜甫/唐诗简体/五律/怀乡——全库恰一页——简体类目行 34 页/怀乡 3 页闭域含本页——整理者动作不升格 V048)')
VOL_POEM_A = slice_between(V225, '戍鼓斷人行，秋邊一雁聲。露從今夜白，月是故鄕明。',
                           '戍鼓斷人行，秋邊一雁聲。露從今夜白，月是故鄕明。',
                           '卷225 poem 物理行1存原样(秋邊+鄕——御定面=存储面)')
VOL_POEM_B = slice_between(V225, '有弟皆分散，無家問死生。寄書長不避，況乃未休兵。',
                           '有弟皆分散，無家問死生。寄書長不避，況乃未休兵。',
                           '卷225 poem 物理行2存原样(不避——御定面=存储面)')
VOL_ANCHOR = slice_between(V225, '==[[月夜憶舍弟]]==', '==[[月夜憶舍弟]]==',
                           '卷225 条目锚原面(链式锚恰一——V018 锚点账「锚点「==月夜憶舍弟==」」在册零重开，本迁移引原面不重开归 V018 的登记语)')
TJ_WIND = slice_between(TJ221, '大風忽起，吹沙拔木，天地晝晦，咫尺不相辨。兩軍大驚，官軍潰而南，賊潰而北，棄甲仗輜重委積於路。',
                        '棄甲仗輜重委積於路。',
                        '通鑑乾元二年段·相州之敗大風句(吹沙拔木天地晝晦全快照恰一——九節度溃局的天气实面；窗口断言)')
TJ_NINE = slice_between(TJ221, '九節度之潰於相州也，魯炅所部兵剽掠尤甚，聞郭子儀退屯河上，李光弼還太原，炅慚懼，飲藥而死。',
                        '炅慚懼，飲藥而死。',
                        '通鑑乾元二年段·九節度溃后一笔(鲁炅饮药——溃散将帅的下场；「九節度」75 卷恰三处(221×2/235×1)；窗口断言)')
JTS_BIO = slice_between(JTS, '時關畿亂離，糓食踊貴，甫寓居成州同谷縣，自負薪採稆，兒女餓殍者數人。',
                        '兒女餓殍者數人。',
                        '旧唐書杜甫传·關畿亂離同谷段(「關畿」「同谷」「採稆」「兒女餓殍」全史部快照恰一——传文次序非纪年不铸年代)')
XTS_BIO = slice_between(XTS, '關輔饑，輒棄官去，客秦州，負薪采橡栗自給。', '負薪采橡栗自給。',
                        '新唐書杜甫传·關輔饑客秦州段(「關輔饑」「客秦州」全快照恰一、「橡栗」传内恰一——与旧史同谷/採稆措辞互异只登不裁)')
XTS_SHISHI = slice_between(XTS, '甫又善陳時事，律切精深，至千言不少衰，世號「詩史」。', '世號「詩史」。',
                           '新唐書·「詩史」之號段(世號「詩史」全快照恰一——世人号非诗自谓，引以为时人与史臣对甫诗的定语的登记)')

# ---------- V018 存储面重建（存储面即定読面·卷页定読第一枚——双向断言） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-211-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 8:
    raise SystemExit('V018 t300-211 存储面不是八行——卷页定読断言须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_blkA = VOL_POEM_A.replace('鄕', '鄉')
_blkB = VOL_POEM_B
if _blkA != _stored[0] + _stored[1] + _stored[2] + _stored[3]:
    raise SystemExit('卷页物理行1 ≠ 存储行1..4 拼合(折鄕→鄉)——定読断言失效')
if _blkB != _stored[4] + _stored[5] + _stored[6] + _stored[7]:
    raise SystemExit('卷页物理行2 ≠ 存储行5..8 拼合——定読断言失效')
# 选本面与存储面差恰两处（邊秋 vs 秋邊、不達 vs 不避），其余两行全同
if WS_POEM_A.replace('邊秋', '秋邊') + WS_POEM_B.strip() != _blkA.replace('鄕', '鄉') \
        or WS_POEM_C != _stored[4] + _stored[5] \
        or WS_POEM_D.strip().replace('不達', '不避') != _stored[6] + _stored[7]:
    raise SystemExit('选本面/存储面对账变了——两字之差判决须重估')
if WS.count('{{另') != 0 or WS.count('{{*') != 0:
    raise SystemExit('ws 选本页出现 {{另}}/{{*}} 标记——零标记判决（异文跨面见证第三枚）失效')
if V225.count('==[[月夜憶舍弟]]==') != 1 or V225.count('月夜憶舍弟') != 1:
    raise SystemExit('卷225 锚不再恰一——CITY 锚切片失效')
if V225.count('鄕') != 7 or V225.count('鄉') != 0:
    raise SystemExit('卷225 鄕/鄉 计数变了（恰七/恰零）——登记折叠账须重估')
if WS.count('鄕') != 0:
    raise SystemExit('选本页出现 鄕——字形面断言须重估')

# ---------- 通鉴年标题窗口断言（框架 window()） ----------
window(TJ221, TJ_WIND, '乾元二年')
window(TJ221, TJ_NINE, '乾元二年')
# 负触边界：乾元二年段内零「人相食」，且该句挂上元元年标题（本迁移不引不触）
_hpat = re.compile(r'[^\n]*(?:（[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]，公元[〇零一二三四五六七八九十百千]+年）'
                   r'|\{\{\*\|[甲乙丙丁戊己庚辛壬癸]，西元[〇零一二三四五六七八九十百千]+年\}\})')
_hs = [m.start() for m in _hpat.finditer(TJ221)]
_qy = next((h0, _hs[k + 1] if k + 1 < len(_hs) else len(TJ221))
           for k, h0 in enumerate(_hs) if '乾元二年' in TJ221[h0:h0 + 40])
if TJ221[_qy[0]:_qy[1]].count('人相食') != 0:
    raise SystemExit('「人相食」混入乾元二年段——负触边界断言须重估（本迁移不引此句）')
_i = TJ221.find('人相食')
_prev = [h for h in _hs if h < _i]
if '上元元年' not in TJ221[_prev[-1]:_prev[-1] + 90]:
    raise SystemExit('「人相食」不再挂上元元年标题——负触边界断言须重估（本迁移不引此句）')

# ---------- 负证机器复查（320/118/75 规模断言在 SNAP） ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_allh = SNAP.all_hist
_allws = SNAP.all_ws
# ① 通鑑：诗语全零；息兵/休兵有账而未休兵无账（同字两界第二十五形态）
for _w in ('未休兵', '戍鼓', '雁聲', '故鄉明', '故鄕明', '問死生', '舍弟', '月夜憶舍弟'):
    if _alltj.count(_w) != 0:
        raise SystemExit(f'通鑑「{_w}」不再全零（实 {_alltj.count(_w)}）——诗面语闭域档扫须重估')
if _alltj.count('息兵') != 12 or _alltj.count('休兵') != 7:
    raise SystemExit(f'通鑑「息兵」12/「休兵」7 计数变了（实 {_alltj.count("息兵")}/{_alltj.count("休兵")}）——同字两界第二十五形态账须重估')
if _alltj.count('大風忽起') != 1 or _alltj.count('吹沙拔木') != 1 or _alltj.count('天地晝晦') != 1:
    raise SystemExit('通鑑大風忽起/吹沙拔木/天地晝晦 不再各恰一——WORLD 切片唯一性失效')
if _alltj.count('九節度') != 3:
    raise SystemExit(f'通鑑「九節度」不再恰三（实 {_alltj.count("九節度")}）——WORLD 闭域须重估')
# ② 全唐詩 118 卷：此诗净句只在 225；未休兵两卷（697 系晚唐《鑷白》别诗——只计数不入引）
for _w, _want in (('秋邊一雁聲', 1), ('邊秋一雁聲', 0), ('寄書長不避', 1), ('寄書長不達', 0),
                  ('戍鼓斷人行', 1), ('月夜憶舍弟', 1)):
    if _allq.count(_w) != _want:
        raise SystemExit(f'全唐詩快照「{_w}」计数 { _allq.count(_w)} ≠ {_want}——卷页唯一在册面判决须重估')
_q225 = sorted(n for n, t in SNAP.qts.items() if '月夜憶舍弟' in t)
if _q225 != ['vol225.txt']:
    raise SystemExit(f'含题卷分布变了（实 {_q225}）——底本唯一性须重估')
_qws = sorted(n for n, t in SNAP.qts.items() if '未休兵' in t)
if _qws != ['vol225.txt', 'vol697.txt']:
    raise SystemExit(f'全唐詩含「未休兵」卷分布变了（实 {_qws}）——第二卷只计数账须重估')
# ③ 史部+通鑑：两传句/诗史句首入册的机器前提（恰一恰在传内；橡栗另有分布只计数）
for _w, _f in (('關畿', 'jts-卷190下.txt'), ('兒女餓殍', 'jts-卷190下.txt'), ('採稆', 'jts-卷190下.txt'),
               ('關輔饑', 'xts-卷201.txt'), ('客秦州', 'xts-卷201.txt'),
               ('世號「詩史」', 'xts-卷201.txt'), ('甫又善陳時事', 'xts-卷201.txt')):
    if _allh.count(_w) != 1 or SNAP.hist[_f].count(_w) != 1:
        raise SystemExit(f'史部快照「{_w}」不再恰一恰在 {_f}——PERSON 切片失效')
_qd = sorted(n for n, t in SNAP.hist.items() if '橡栗' in t)
if _allh.count('橡栗') != 3 or SNAP.hist['xts-卷201.txt'].count('橡栗') != 1 \
        or _qd != ['qss-卷05.txt', 'xts-卷201.txt'] or SNAP.hist['qss-卷05.txt'].count('橡栗') != 2:
    raise SystemExit(f'「橡栗」分布变了（实 {len(_qd)} 卷 {_qd} 总 {_allh.count("橡栗")}）——'
                     '新史传一+《北征》诗面及注二（只计数不入引）的账须重估')
# ④ ws 320 页形制闭域（12-03 新基线）
def _cnt(pred):
    return sorted(n for n, t in SNAP.ws.items() if pred(t))
_s300 = _cnt(lambda t: re.search(r'^\{\{唐詩三百首\}\}$', t, re.M) is not None)
if len(_s300) != 62 or '月夜憶舍弟.txt' not in _s300:
    raise SystemExit(f'ws {{唐詩三百首}} 独立行挂法页不再恰 62 或本页跌出（实 {len(_s300)}）——挂法新基线账须重估')
_t300 = _cnt(lambda t: '}}{{唐詩三百首}}' in t)
if len(_t300) != 160 or '月夜憶舍弟.txt' in _t300:
    raise SystemExit(f'ws 随尾挂法页不再恰 160 或本页混入（实 {len(_t300)}）——挂法两式总账须重估')
_nt50 = _cnt(lambda t: '| notes    = {{Textquality|50%}}\n}}' in t)
if len(_nt50) != 17 or '月夜憶舍弟.txt' not in _nt50:
    raise SystemExit(f'ws notes 独立整值五〇页不再恰 17 或本页跌出（实 {len(_nt50)}）——评级独立成行闭域须重估')
_cat = _cnt(lambda t: WS_CAT in t)
if _cat != ['月夜憶舍弟.txt']:
    raise SystemExit(f'ws 类目四元组不再全库恰本页（实 {_cat}）——唯一类目面断言失效')
_sx = _cnt(lambda t: any(l.startswith('[[Category:唐诗]]') for l in t.splitlines()))
if len(_sx) != 34 or '月夜憶舍弟.txt' not in _sx:
    raise SystemExit(f'ws 简体 Category:唐诗 页不再恰 34 或本页跌出（实 {len(_sx)}）——简体类目闭域须重估')
_hx = _cnt(lambda t: any(l.startswith('[[Category:懷鄉詩]]') for l in t.splitlines()))
if len(_hx) != 3 or '月夜憶舍弟.txt' not in _hx:
    raise SystemExit(f'ws Category:懷鄉詩 页不再恰 3 或本页跌出（实 {len(_hx)}）——怀乡类目闭域须重估')
_duf = _cnt(lambda t: any(l.startswith('[[Category:杜甫]]') for l in t.splitlines()))
if len(_duf) != 7:
    raise SystemExit(f'ws Category:杜甫 页不再恰 7（实 {len(_duf)}）——诗人类目闭域须重估')

# ---------- 四层背景正文 ----------
BG = {
    'bg-211-scene': (
        '**诗存了两个页面，八个字不同两处**：《唐詩三百首》选本页作「戍鼓斷人行，**邊秋**一雁聲。'
        '……寄書長**不達**」，御定《全唐詩》卷225 作「**秋邊**一雁聲」「寄書長**不避**」——'
        '词序倒置加用字之差，另有一处 鄕/鄉 字形折叠。**存储面即定読面·卷页定読第一枚**：'
        'V018 为此诗存的八行净文（version_code=vol-fold）逐字等于**卷页面**折鄕→鄉——生成时'
        '双向断言：卷页两物理行=存储行拼合、选本四行对与存储八行对差恰两处（邊秋/不達 从未入库）。'
        '**选本页零 {{另}} 标记**（全页机器断言）：这两字之差不是编者登记的异读装置，是页面'
        '各自实存的面——**异文跨面见证对第三枚、零标记枚首见**（V077 两面各带标记，此页裸差），'
        '**只登记不裁决**孰是孰非。选本页 poem 四物理行行尾一个随行空格照登（41 页闭域旧账、'
        '本页在卷页面无随行空格——两面行制各照各面）。正文第二引第二十八例：V018 句读式'
        '「戍鼓斷人行，……況乃未休兵。」一引在先零重开硬断言，此后此诗正文关闭。',
    ),
    'bg-211-city': (
        '**此诗第一次有了选本页源**：V018 立正文走卷页路（底本 全唐詩/卷225），选本页从未立源——'
        '本迁移恰新建 source-ws-t300-211 一枚，承载选本页的实存面（异文所在面、评级与类目面）。'
        'notes 整值独立成行「{{Textquality|50%}}」——**五〇评级、无底本回指**（17 页闭域含本页；'
        '与 V069/V073 带 ↑ 回指的 notes 成两态——此页自报五〇恰是上面那两处裸差的注脚）。'
        '{{唐詩三百首}} 走独立行挂法（62 页闭域含本页——与 V077 随尾挂法 160 页闭域对成'
        '320 页新基线的挂法账）。页尾类目四行「杜甫/唐诗(简体)/五言律詩/懷鄉詩」四元组'
        '**全库恰一页**（简体 Category:唐诗 34 页、Category:懷鄉詩 恰 3 页、Category:杜甫 7 页'
        '闭域均含本页——整理者动作：非史料声明、不升格，V048 判例）。卷页条目锚原面'
        '「==[[月夜憶舍弟]]==」恰一入引——V018 的锚点账（「锚点「==月夜憶舍弟==」（不含作者名）」）'
        '在册零重开，本迁移引的是卷页原面不是 V018 的登记语。**恰新建 source 一枚**，'
        'source-quantangshi-225 第三次复用零新建（audit 正反断言）。',
    ),
    'bg-211-world': (
        '**诗的末句是通鉴里没账的三个字**：「況乃未休兵」——通鑑 75 卷「未休兵」全零，'
        '而「息兵」12 见、「休兵」7 见（同字两界第二十五形态：史书在谋息兵，诗人身在兵'
        '未休之中）。通鑑不记这首诗，也不记杜甫这个名字在此时的秦州——但乾元二年（己亥，'
        '公元七五九年）这一年的账在：郭子儀等九節度使圍鄴城，安陽河一戰「**大風忽起，'
        '吹沙拔木，天地晝晦，咫尺不相辨。兩軍大驚，官軍潰而南，賊潰而北，棄甲仗輜重委積於路**」'
        '——全快照恰一处的大风；随后一笔「**九節度之潰於相州也**，魯炅所部兵剽掠尤甚……'
        '炅慚懼，飲藥而死」。两段逐字入引、年标题窗口机器断言（两段均在乾元二年标题之下；'
        '「人相食」句挂**上元元年**标题——不在本迁移窗口，不引不触）。诗语 戍鼓/雁聲/故鄉明/'
        '問死生/舍弟 通鑑全零（闭域档扫）。**风沙溃兵是天下实面、月夜忆舍弟是诗面对照**——'
        '对照判决，非史实因果：通鑑从不因此诗存此段，此诗也不因通鑑作此句。',
    ),
    'bg-211-person': (
        '**两部唐书各有一句没被引过的杜甫**：旧唐書——「時關畿亂離，糓食踊貴，甫寓居成州'
        '同谷縣，自負薪採稆，兒女餓殍者數人。」（「關畿」「同谷」「採稆」「兒女餓殍」各全'
        '史部快照恰一——首入册）；新唐書——「關輔饑，輒棄官去，客秦州，負薪采橡栗自給。」'
        '（「關輔饑」「客秦州」各全史部快照恰一——首入册；「橡栗」传内恰一，另两处在《杜詩詳註》'
'《北征》诗面与其注（只计数不入引、不互证））。两史措辞互异（同谷/採稆 vs 秦州/'
        '橡栗），**只登两史异文不裁行迹细目**；传文次序非纪年——本迁移一律不铸年代。'
        '「有弟皆分散，無家問死生」的诗面与「兒女餓殍者數人」的传面在同一个乱离里对照——'
        '**对照，非主张此诗即传所指**。新唐書又一笔「甫又善陳時事，律切精深，至千言不少衰，'
        '世號「詩史」」——「诗史」是世人与史臣对杜甫的定语（全快照恰一），引以登记这个定语'
        '的出处，不用它证明这首诗。V018 作者判定（锚点无署名，LIKELY）在册零重开；'
        'KNOWN 零如实记录第卅六例（audit 反向断言）。断兵中之人、乱离之家——系读法声明。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-211-scene': (1, 2), 'bg-211-city': (3, 4),
            'bg-211-world': (5, 6), 'bg-211-person': (7, 8)}
BG_AUDIENCE = {'bg-211-scene': 'PRIMARY', 'bg-211-city': 'JUNIOR',
               'bg-211-world': 'SENIOR', 'bg-211-person': 'JUNIOR'}
BG_TITLES = {
    'bg-211-scene': '眼前：两个页面，八句中差两处',
    'bg-211-city': '这座城：选本页五〇自报与唯一类目面',
    'bg-211-world': '这个天下：九节度溃于相州，风沙昼晦',
    'bg-211-person': '这个人：关畿乱离，寓居同谷，负薪采稆',
}
CLAIMS = {
    'claim-bg-211-scene': ('FACT', 'LIKELY',
        '诗的两面逐字入引：选本页 poem 四物理行（邊秋/不達+鄉+行4行尾随行空格照登）与卷页 '
        'poem 两物理行（秋邊/不避+鄕）；**存储面即定読面·卷页定読第一枚**——V018 vol-fold '
        '八行=卷页面折鄕→鄉（生成时拼合双向断言）、选本面与存储面差恰两处（選本读法从未'
        '入库）；**选本页零 {{另}}/{{*}} 标记**机器断言——异文跨面见证对第三枚·零标记枚首见，'
        '只登记不裁决；正文第二引第二十八例（V018 句读式一引在先零重开硬断言）'),
    'claim-bg-211-city': ('FACT', 'LIKELY',
        '**此诗选本页第一次立源**：恰新建 source-ws-t300-211 一枚（audit 正反断言+回滚恰删此'
        '一枚）；notes 整值「{{Textquality|50%}}」独立成行无底本回指（17 页闭域含本页）；'
        '{{唐詩三百首}} 独立行挂法 62 页闭域含本页、与随尾挂法 160 页闭域成 320 页新基线挂法'
        '账；类目四行四元组全库恰一页（简体 Category:唐诗 34/懷鄉詩 3/杜甫 7 闭域含本页——'
        '整理者动作不升格 V048）；卷页锚原面「==[[月夜憶舍弟]]==」恰一入引——V018 锚点登记语'
        '在册零重开；source-quantangshi-225 第三次复用零新建'),
    'claim-bg-211-world': ('FACT', 'LIKELY',
        '「況乃未休兵」的通鉴账：未休兵 75 卷全零/息兵 12/休兵 7（同字两界第二十五形态——'
        '闭域机器断言入引）；乾元二年（己亥七五九）段安陽河大風「大風忽起，吹沙拔木，'
        '天地晝晦，咫尺不相辨…委積於路」+「九節度之潰於相州也…飲藥而死」两段逐字入引'
        '（吹沙拔木/天地晝晦全快照各恰一、九節度恰三处 221×2/235×1；两段年标题窗口机器断言；'
        '「人相食」挂上元元年标题不引不触——负触边界断言）；诗语全零；对照判决非史实因果'),
    'claim-bg-211-person': ('FACT', 'LIKELY',
        '两唐书未引句首入册：旧唐書「時關畿亂離…兒女餓殍者數人。」（關畿/同谷/採稆/兒女餓殍'
        '各史部快照恰一）+新唐書「關輔饑…負薪采橡栗自給。」（關輔饑/客秦州各恰一、橡栗传内'
        '恰一——详注《北征》面两处只计数不入引）+新'
        '唐書「甫又善陳時事…世號「詩史」。」（恰一）——各域零机器断言；两史措辞互异只登'
        '不裁、传次序非纪年不铸年代；诗面与传面同乱离对照非主张；V018 作者判定在册零重开；'
        'KNOWN 零如实记录第卅六例'),
}
CITATIONS = [
    ('claim-bg-211-scene', 'source-ws-t300-211',
     '页面 月夜憶舍弟（《唐詩三百首》第 211 首选本页——poem 四物理行存原样以「……」相连：'
     '行1 邊秋词序面/行4 不達用字面+行尾随行空格照登；全页零 {{另}}/{{*}} 标记机器断言——'
     '裸差不系编者异读装置；本迁移恰新建此页源一枚）',
     join(WS_POEM_A, WS_POEM_B, WS_POEM_C, WS_POEM_D)),
    ('claim-bg-211-scene', 'source-quantangshi-225',
     '卷二百二十五·poem 两物理行存原样（秋邊/不避/鄕——御定面=V018 存储面：vol-fold 八行='
     '本两面拼合折鄕→鄉，生成时双向断言；选本读法 邊秋/不達 从未入库；**存储面即定読面·'
     '卷页定読第一枚**；正文第二引第二十八例零重开）',
     join(VOL_POEM_A, VOL_POEM_B)),
    ('claim-bg-211-city', 'source-ws-t300-211',
     '页面 月夜憶舍弟（notes 整值独立成行 {{Textquality|50%}} 无底本回指——17 页闭域含本页；'
     '{{唐詩三百首}} 独立行挂法 62 页闭域含本页——与随尾挂法 160 页闭域成 320 页挂法新基线；'
     '页尾类目四行四元组全库恰一页（简体唐诗 34/懷鄉詩 3/杜甫 7 闭域含本页——整理者动作：'
     '非史料声明、不升格，V048））',
     join(WS_NOTE, WS_300, WS_CAT)),
    ('claim-bg-211-city', 'source-quantangshi-225',
     '卷二百二十五·条目锚原面「==[[月夜憶舍弟]]==」恰一（链式锚——V018 归属账以锚点立'
     '（其登记语「锚点「==月夜憶舍弟==」（不含作者名）」在册零重开），本迁移引卷页原面'
     '不重开 V018 登记语；225 卷源第三次复用零新建）',
     VOL_ANCHOR),
    ('claim-bg-211-world', 'source-zizhi-tongjian-events',
     '卷二百二十一·乾元二年（己亥，公元七五九年）段：安陽河之敗「大風忽起，吹沙拔木，'
     '天地晝晦，咫尺不相辨…棄甲仗輜重委積於路」（全快照恰一）+「九節度之潰於相州也…'
     '飲藥而死」（两段年标题窗口机器断言；「人相食」挂上元元年标题——不引不触；未休兵'
     '全零/息兵 12/休兵 7——同字两界第二十五形态；对照判决非史实因果）',
     join(TJ_WIND, TJ_NINE)),
    ('claim-bg-211-person', 'source-jiutangshu-dufu',
     '卷一百九十下·杜甫传·關畿亂離同谷段逐字入引（「關畿」「同谷」「採稆」「兒女餓殍」'
     '各全史部快照恰一——首入册；传文次序非纪年——不铸任何年代；与新唐書措辞互异只登不裁）',
     JTS_BIO),
    ('claim-bg-211-person', 'source-xintangshu-wenyi',
     '卷二百一·文藝上·杜甫传两段（「關輔饑，輒棄官去，客秦州，負薪采橡栗自給。」首入册——'
     '關輔饑/客秦州各恰一、橡栗传内恰一（详注《北征》面另两处只计数不入引）；「甫又善陳時事，律切精深，至千言不少衰，世號「詩史」。」'
     '首入册——世人与史臣定语之出处登记，不用它证明这首诗）',
     join(XTS_BIO, XTS_SHISHI)),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 61 首·八句五律 2/2/2/2 顺次）；史实句均有逐字引证；'
                 '系年第五十五次判决（不考本诗系年——通鉴只立乾元二年天下，年标题窗口机器断言，'
                 '零铸造）；存储面即定読面·卷页定読第一枚（V018 vol-fold 八行=卷页面折鄕→鄉——'
                 '选本读法 邊秋/不達 从未入库，生成时双向断言）；异文跨面见证对第三枚·零标记枚'
                 '首见（选本页全页零 {{另}}/{{*}}——裸差只登记不裁决）；此诗选本页第一次立源——'
                 '恰新建 source-ws-t300-211 一枚（audit 正反断言）+225 卷源第三次复用；'
                 'notes 五〇独立成行 17 页闭域/独立行挂法 62 页/类目四元组全库恰一页（V048 不升格）；'
                 '同字两界第二十五形态（未休兵通鉴全零、息兵 12/休兵 7）；乾元二年九节度溃相州'
                 '大风段逐字入引（人相食句挂上元元年——不引不触）；两唐书杜甫传未引句首入册'
                 '（關畿同谷/關輔秦州措辞互异只登不裁；「世號詩史」登记出处不证诗）；'
                 '正文第二引第二十八例零重开；KNOWN 零如实记录第卅六例（audit 反向断言）；'
                 '判例关键语零入引文。' for k in BG}


DESC_EN = 'Du Fu\'s "Thinking of My Younger Brothers on a Moonlit Night" (work-t300-211) background layers (stage-D poem 61; five-character regulated verse, eight lines, 2/2/2/2): dating verdict fifty-five, no dating minted -- the Tongjian only establishes the world of Qianyuan 2 (759) under machine-asserted year-heading windows. THE STORED FACE IS THE READING FACE, first volume-face instance of the series: V018 stored this poem as the Quan-Tangshi volume-225 face (version_code vol-fold, fold 鄕→鄉) -- generator re-joins both volume lines against the eight stored lines and diffs the anthology page against storage: the anthology reads 邊秋 / 不達 where the volume reads 秋邊 / 不避, and the anthology readings were never stored. VARIANT-WITNESS PAIR, third of its series, first UNMARKED one: the anthology page carries zero {{另}}/{{*}} markers (machine-asserted over the whole page) -- a naked two-character divergence between two live faces, registered not adjudicated. NEW SOURCE: exactly one -- source-ws-t300-211, the anthology page, sourced here for the first time (V018 built this poem through the volume route); the 225 volume source is reused for the third time; audit asserts exactly one source insert and exactly one source delete in the rollback. Page form registered on the 320-page baseline: notes field alone on its own line reading {{Textquality|50%}} with no base-book backlink (closed set of 17 pages including this one); the {{唐詩三百首}} marker in standalone-line hang (closed set of 62, paired with the trailing hang\'s 160 for the new ledger); the four-line category quadruple unique in the corpus (simplified 唐诗 34 pages, 懷鄉詩 3, 杜甫 7 -- curator action, not upgraded, V048). WORLD: same-character-two-realms, twenty-fifth shape -- the Tongjian has 未休兵 zero times but 息兵 twelve and 休兵 seven: the histories plot the ending of war while the poem stands inside war-not-yet-ended. Quoted verbatim from the Qianyuan-2 section: the battle of Anyang river ("a great wind suddenly rose, blowing away sand and uprooting trees, heaven and earth dark in broad daylight, within a shi and a chi nobody could tell friend from foe... armor and baggage piled up along the road") and "when the Nine Governors were routed at Xiangzhou... Lu Jiong was ashamed and afraid and drank poison and died" -- year-heading windows machine-asserted; the 人相食 sentence sits under the SHANGYUAN 1 heading and is neither quoted nor touched. Poem words zero across 75 Tongjian volumes; the second 未休兵 volume (697, a late-Tang poem) counted only. PERSON: two never-cited Du Fu biography sentences enter the record first -- old Tangshu "when the Guanci region was in chaos and grain prices soared, Fu lodged in Tonggu county in Chengzhou, carrying firewood and gathering acorns himself, while his children starved to death by the dozens" and new Tangshu "when Guanzhong was famine-stricken he simply abandoned office, sojourning in Qinzhou, supporting himself carrying firewood and gathering oak chestnuts" (needles exactly once in the history snapshot, domain-zero asserted; 橡栗 appears twice more in the Du-shi xiangzhu face of 《北征》 -- counted only, never cross-cited); the two histories\' phrasings differ (Tonggu/採稆 vs Qinzhou/橡栗) -- registered, not adjudicated, and biographical order is not chronology: no dates minted. The new Tangshu "世號「詩史」" is cited as the record of the label, not as proof about this poem. V018\'s anchor-based authorship claim (LIKELY) stays closed; KNOWN zero honestly recorded (thirty-sixth instance); body use-ceiling twenty-eighth instance -- V018\'s punctuated excerpt stays first and un-reopened.'


def build():
    L = []
    A = L.append
    A("""-- V080：杜甫《月夜憶舍弟》(work-t300-211) 四层背景（阶段 D 第 61 首·卷页定読与零标记裸差）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014、V015、V016、V018、V020、V021、V026、V027、V033、V035、V039、V042、
--       V048、V049、V053、V055–V079 已执行
--       （work-t300-211 与其 text-work-t300-211-ws（version_code=vol-fold——V018 立此诗正文
--       走的是**卷页路**：底本 全唐詩/卷225，锚 ==月夜憶舍弟==，八行净文=卷页面折鄕→鄉——
--       **存储面即定読面·卷页定読第一枚**：选本读法 邊秋/不達 从未入库）与其源
--       source-quantangshi-225（V018 立、V021 复用——本迁移第三次复用零新建）；
--       source-zizhi-tongjian-events（V014/V015 立）、source-jiutangshu-dufu /
--       source-xintangshu-wenyi（V016 立）是既有行；person-tang-du-fu 挂 PENDING 署名；
--       **本迁移恰新建一枚 source：source-ws-t300-211**——《唐詩三百首》选本页源，此诗第一次
--       有选本页源（异文所在面+评级类目面；audit 断言本文件恰一枚 poetry_source INSERT、
--       回滚恰删此一枚）；判例在册句（V018 句读式「戍鼓斷人行，……況乃未休兵。」、V018 锚点
--       登记语「锚点「==月夜憶舍弟==」（不含作者名）」、V020 月夜诸句、V027 登岳阳楼诸句、
--       V016/V019 杜甫传诸句、V026 九節度（乾元元年段）、V073 Textquality|50% 整行——
--       只对照不重开）。
--
-- 数据源（可复现）：emit_v080.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（exit 0：V018 依赖面不断链，
--   211 vol 锚+fold 逐字符复现）：
--   ws-poems/月夜憶舍弟.txt（poem 四物理行存原样——邊秋/不達+行4行尾随行空格照登；全页零
--   {{另}}/{{*}} 机器断言；notes 独立整值五〇 17 页闭域含本页；{{唐詩三百首}} 独立行挂法
--   62 页闭域含本页；类目四元组全库恰一页——简体唐诗 34/懷鄉詩 3/杜甫 7 闭域含本页）、
--   全唐詩快照卷225（poem 两物理行秋邊/不避/鄕=存储面——双向拼合断言；锚原面恰一；鄕恰七/
--   鄉恰零；含题卷恰一=225；未休兵恰两卷 225/697——697《鑷白》只计数不入引）、
--   V018 存储面重建比对（vol-fold 八行 vs 卷页拼合折鄕→鄉 双向断言+选本面对账差恰两处断言）、
--   fetch.log（卷225 在册行「全唐詩/卷225 -> vol225.txt 12889 chars」——底本在册凭证只断言
--   不入引）、通鑑卷221（乾元二年段大风+九節度溃两段逐字入引+窗口断言；人相食挂上元元年
--   负触断言）+通鑑 75 卷负证（未休兵/戍鼓/雁聲/故鄉明/問死生/舍弟全零；息兵恰12/休兵恰7/
--   九節度恰3/大風忽起恰一/吹沙拔木恰一/天地晝晦恰一）+全唐詩负证（秋邊一雁聲/寄書長不避/
--   戍鼓斷人行各恰一在225；邊秋一雁聲/寄書長不達全零）+史部负证（關畿/同谷/採稆/兒女餓殍
--   恰一在 jts-190下；關輔饑/客秦州/世號「詩史」/甫又善陳時事 恰一在 xts-201、橡栗传内恰一
--   +详注《北征》面两处（只计数不入引））+
--   既有迁移引文域逐句查重——在册零重开、新源未立/复用源在册前提全部生成时断言。
--
-- 做：4 BACKGROUND content/claim/background + 7 组逐字引用（(claim,source) 主键每对恰一行）+
--   4 background_line（八句五律 **2/2/2/2 顺次**：scene→1,2 city→3,4 world→5,6 person→7,8，
--   绑 text-work-t300-211-ws 的 8 行）+ 恰新建 source 一枚（source-ws-t300-211）+
--   不碰 poetry_text_line。
-- 不做：**不新建除 ws-t300-211 外的任何 source**（audit 断言恰一枚、回滚恰删此一枚）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「两个页面都在，谁也不是谁的抄本」）：
--   * 邊秋/秋邊、不達/不避 两面裸差：**只登记不裁决**（异文只登记不裁决总判例）；选本页零标记
--     意味着这两字不是编者登记的异读——不排除编者另有所据本；V018 取御定面存储是其存储事实的
--     登记，非本迁移裁定御定优于选本；
--   * 本诗不考系年：乾元二年窗口只立通鉴该段的纪年，**不主张本诗作于该年**（无编年注可采）；
--     「人相食」挂上元元年标题——本迁移不引不触；
--   * 大风溃兵与诗为对照判决非史实因果——通鑑不因此诗存此段，诗不因通鑑作此句；
--   * 两唐书行迹措辞互异（同谷/採稆 vs 秦州/橡栗）只登不裁；传文次序非纪年——零铸造；
--   * 「兒女餓殍」与「有弟皆分散」同乱离对照——**不主张此诗即传所指**；
--   * 「世號「詩史」」是史臣对杜甫全集的定语——不挪用为本诗证明；
--   * 卷225 锚原面入引不重开 V018 锚点登记语（V018 的归属账 LIKELY 在册）；
--   * 页尾类目/挂法/评级系整理者动作：非史料声明、不升格，V048 判例；
--   * 「通鉴无名」严格限于本地 75 卷快照——不排除全鉴另有名字（无快照即不能说）；
--   * KNOWN 零如实记录（第卅六例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向
--     断言本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014/V015/V016/V018/V020/V021/V026/V027/V033/V035/V039/V042/V048/V049/V053/
--     V055–V079 已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 79，不含 80
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-211-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-quantangshi-225',
--     'source-ws-t300-211','source-zizhi-tongjian-events','source-jiutangshu-dufu',
--     'source-xintangshu-wenyi');                                       -- 恰四行（ws-t300-211 本迁移新建前不存在）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-211-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-211-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-211';                                  -- 8（2/2/2/2）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-211-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id='source-ws-t300-211';   -- 恰 1（本迁移所立）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-211'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-211';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-211-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V080_rollback.sql（按 id 全枚举删除；**source 只删一行**——
--   source-ws-t300-211 是本迁移新建的选本页源（恰一枚，审计断言）按 id 删除；
--   source-quantangshi-225 是 V018 所立、V021 复用的卷页源（本迁移复用），绝不删；
--   work-t300-211 本体与其 text_line 8 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. 新建选本页源一枚（source-ws-t300-211——此诗选本页第一次立源） ----------')
    src = [{'id': 'source-ws-t300-211', 'title': '维基文库《唐詩三百首》页面：月夜憶舍弟',
            'author': None, 'edition': '维基文库《唐詩三百首》录入本',
            'url': 'https://zh.wikisource.org/wiki/月夜憶舍弟',
            'rights_note': '维基文库录入本，公有领域古籍。本行由 emit_v080.py 对 /tmp/src-dl 快照逐字定位。此诗 V018 立正文用的是《御定全唐詩》卷225 卷页（source-quantangshi-225，version_code vol-fold）——选本页与卷页是独立见证面：选本页作「邊秋一雁聲」「寄書長不達」，卷页作「秋邊一雁聲」「寄書長不避」，另有 鄕/鄉 折叠；选本页全页零 {{另}}/{{*}} 标记（裸差非编者异读装置，只登记不裁决）。本迁移引选本页非新源不能承载（audit 断言恰一枚 source INSERT、回滚恰删此一枚）。核验状态保持 PENDING。',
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
            background_rows(BG, 'work-t300-211',
                            {'bg-211-scene': 'SCENE', 'bg-211-city': 'CITY',
                             'bg-211-world': 'WORLD', 'bg-211-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文 ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（八句五律 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-211-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(80, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        80, BG, CLAIMS, ['source-ws-t300-211'],
        ['-- V080 精确回滚：只删 V080 插入的行（id 全枚举）。**source 只删一行**——',
         '-- source-ws-t300-211 是本迁移新建的选本页源（恰一枚，审计断言），按 id 删除；',
         '-- source-quantangshi-225 是 V018 所立、V021 复用的卷页源（本迁移复用），绝不删；',
         '-- source-zizhi-tongjian-events / source-jiutangshu-dufu / source-xintangshu-wenyi 为他迁移所立，零删除；',
         '-- work-t300-211 本体与其 text_line 8 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V080',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '戍鼓斷人行，……況乃未休兵。', ['V018']),
        ('本诗作者锚点账(V018 登记语在册零重开)', '锚点「==月夜憶舍弟==」（不含作者名）', ['V018']),
        ('本诗底本卷页源已立(V018 立/V021 复用——第三次复用前提)', 'source-quantangshi-225',
         ['V018', 'V021'], ),
        ('新源未立前提(source-ws-t300-211 系本迁移新建)', 'source-ws-t300-211', []),
        ('杜甫传源已立(V016——复用前提)', 'source-jiutangshu-dufu', None),
        ('通鉴事件源已立(V014/V015——复用前提)', 'source-zizhi-tongjian-events', None)):
    _mode = 'whole' if _needle.startswith('source-') else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('选本页 poem 行1(邊秋面)', '戍鼓斷人行，邊秋一雁聲。'),
        ('选本页 poem 行2(鄉面)', '露從今夜白，月是故鄉明。'),
        ('选本页 poem 行3', '有弟皆分散，無家問死生。'),
        ('选本页 poem 行4(不達面+随行空格)', '寄書長不達，況乃未休兵。 '),
        ('选本页 notes 独立整值(针含换行——V073 三连挂法前缀撞不上独立态；17 页闭域断言在负证层)', '| notes    = {{Textquality|50%}}\n}}'),
        ('选本页独立行挂法切片', '\n{{唐詩三百首}}\n'),
        ('类目四行四元组', '[[Category:杜甫]]\n[[Category:唐诗]]'),
        ('卷页 poem 物理行1(秋邊+鄕面)', '戍鼓斷人行，秋邊一雁聲。露從今夜白，月是故鄕明。'),
        ('卷页 poem 物理行2(不避面)', '有弟皆分散，無家問死生。寄書長不避，況乃未休兵。'),
        ('卷页条目锚原面', '==[[月夜憶舍弟]]=='),
        ('通鑑大风句', '大風忽起，吹沙拔木'),
        ('通鑑九節度溃句', '九節度之潰於相州也'),
        ('旧唐書關畿亂離同谷段', '甫寓居成州同谷縣'),
        ('旧唐書兒女餓殍句', '兒女餓殍者數人。'),
        ('新唐書關輔饑客秦州段', '客秦州，負薪采橡栗自給。'),
        ('新唐書詩史号段', '世號「詩史」。'),
        ('甫又善陳時事', '甫又善陳時事')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM_A, WS_POEM_B, WS_POEM_C, WS_POEM_D, WS_NOTE, WS_300, WS_CAT,
              VOL_POEM_A, VOL_POEM_B, VOL_ANCHOR, TJ_WIND, TJ_NINE, JTS_BIO, XTS_BIO, XTS_SHISHI]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：两面对账——卷页面须带 鄕、选本面须带 邊秋/不達；V018 句读式零重开
    ws_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-211-scene' and s == 'source-ws-t300-211')
    v_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-211-scene' and s == 'source-quantangshi-225')
    if '邊秋' not in ws_s or '不達' not in ws_s:
        bad.append('选本面裸差要素 邊秋/不達 未入 SCENE 引文（卷页定読判决硬卡）')
    if '鄕' not in v_s or '秋邊' not in v_s or '不避' not in v_s:
        bad.append('卷页面要素 鄕/秋邊/不避 未入 SCENE 引文（存储面即定読面硬卡）')
    if WS_POEM_D[-1] != ' ':
        bad.append('选本页行4 行尾随行空格面未入引文（照登硬卡）')
    if '戍鼓斷人行，……況乃未休兵。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引两面存原样面，句读式不重开')
    # CITY：notes/挂法/类目三件入引；locator 含不升格声明；只计数件不得入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-211-city' and s == 'source-ws-t300-211')
    for tok in ('| notes    = {{Textquality|50%}}', '{{唐詩三百首}}', '[[Category:懷鄉詩]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:14]}…」未入引文（闭域判决硬卡）')
    if '不升格' not in next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-211-city' and s == 'source-ws-t300-211'):
        bad.append('CITY 引文 locator 须含「不升格」声明')
    if '锚点「==月夜憶舍弟==」（不含作者名）' in cited:
        bad.append('V018 锚点登记语重开了——本迁移引卷页原面「==[[月夜憶舍弟]]==」')
    for tok in ('vol697', '鑷白'):
        if tok in cited:
            bad.append(f'只计数件「{tok}」混入本迁移引文（697《鑷白》第二卷只计数硬卡）')
    # WORLD：两段逐要素入引；人相食零入引（负触边界硬卡）；诗语不得入通鉴引文
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-211-world')
    for tok in ('大風忽起，吹沙拔木', '天地晝晦', '九節度之潰於相州也', '飲藥而死'):
        if tok not in w_ex:
            bad.append(f'WORLD 引文缺通鉴要素「{tok}」（乾元二年天下判决硬卡）')
    if '人相食' in cited:
        bad.append('「人相食」（上元元年句）混入引文——负触边界硬断言失效')
    for tok in ('戍鼓斷人行', '月是故鄕明', '況乃未休兵'):
        if tok in w_ex:
            bad.append(f'WORLD 通鉴引文混入诗语项「{tok}」（诗面/史面各归各源硬卡）')
    w_loc = next(loc for c, _, loc, _ in CITATIONS if c == 'claim-bg-211-world')
    if '乾元二年' not in w_loc or '上元元年' not in w_loc:
        bad.append('WORLD locator 须点出乾元二年窗口与上元元年负触边界')
    # PERSON：两史句+诗史号入引；措辞互异声明
    p_j = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-211-person' and s == 'source-jiutangshu-dufu')
    p_x = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-211-person' and s == 'source-xintangshu-wenyi')
    for tok in ('關畿亂離', '同谷縣', '採稆', '兒女餓殍者數人。'):
        if tok not in p_j:
            bad.append(f'PERSON 旧史引文缺要素「{tok}」（首入册硬卡）')
    for tok in ('關輔饑', '客秦州', '橡栗', '世號「詩史」。'):
        if tok not in p_x:
            bad.append(f'PERSON 新史引文缺要素「{tok}」（首入册硬卡）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '戍鼓斷人行，……況乃未休兵。', '锚点「==月夜憶舍弟==」（不含作者名）',
        'header author=杜甫', '| author   = 杜甫', '時所在寇奪', '甫家寓鄜',
        '十五載，禄山䧟京師', '大曆中，出瞿唐', '戎馬關山北', '吳楚東南坼',
        '昔聞洞庭水', '肅宗文明武德大聖大宣孝皇帝中之下乾元元年', '凝碧池',
        '{{Textquality|50%}}{{唐詩三百首}}↑ [[全唐詩/卷539#風雨', '近鄉情更怯',
        '露白），'), bad)
    check_shape(BG_LINES, {'bg-211-scene': (1, 2), 'bg-211-city': (3, 4),
                           'bg-211-world': (5, 6), 'bg-211-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-211-ws', 8, bad)
    # 恰新建 source 一枚（选本页源第一枚 for 211）
    check_sources(sql, rb, ['source-ws-t300-211'],
                  ('source-quantangshi-225', 'source-zizhi-tongjian-events',
                   'source-jiutangshu-dufu', 'source-xintangshu-wenyi'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=7)
    check_no_cast(sql, ('work-t300-211',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '存储面即定読面',       # SCENE 卷页定読第一枚
        '异文跨面见证对第三枚',  # SCENE 零标记枚首见
        '只登记不裁决',         # SCENE
        '正文第二引第二十八例',  # SCENE
        '恰新建 source-ws-t300-211',  # CITY
        '不升格',              # CITY V048
        '同字两界第二十五形态',  # WORLD
        '乾元二年',             # WORLD
        '上元元年',             # WORLD 负触边界
        '对照判决，非史实因果',  # WORLD
        '首入册',              # PERSON
        '不铸',                # PERSON 次序非纪年
        '读法声明',
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 80, bad)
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
        print(f'dry-run: sql {len(sql)} B, rollback {len(rb)} B — 引文 15 切片逐字过审且全部进引文；'
              f'V018 vol-fold 八行 vs 卷页两面拼合（折鄕→鄉）双向断言+选本面对账差恰两处断言+'
              f'选本页零 {{{{另}}}}/{{{{*}}}} 标记断言+卷页 鄕恰七/鄉恰零断言；'
              f'两处年标题窗口断言（乾元二年七五九——大风段/九節度段；人相食挂上元元年负触断言）；'
              f'负证机器复查五层（通鉴未休兵/戍鼓/雁聲/故鄉明/問死生/舍弟全零+息兵恰12/休兵恰7/'
              f'九節度恰3+大风三语各恰一/全唐诗秋邊恰一+邊秋全零+不避恰一+不達全零+含题卷恰225+'
              f'未休兵恰两卷225,697/史部八针各恰一各在其传/卷225 锚恰一/fetch 225 在册行断言/'
              f'ws320 页独立行挂法恰62含本页+随尾恰160不含本页+notes五〇独立恰17含本页+'
              f'类目四元组恰本页+简体唐诗恰34含本页+懷鄉詩恰3含本页+杜甫类目恰7，快照变动即中止）；'
              f'前提全库查重硬卡六件+十七首引句零域断言+新源未立前提（source-ws-t300-211 零域）断言；'
              f'SCENE 两面要素入引+V018 句读式零重开断言+行尾随行空格照登断言；'
              f'CITY 三形制件入引+「不升格」硬卡+V018 锚点登记语零重开断言+697/鑷白只计数不入引断言；'
              f'WORLD 四要素入引+人相食零入引硬断言+诗语零混入断言+窗口/负触声明入 locator；'
              f'PERSON 两史各四要素入引硬卡；判例只引不重开断言（含 V018/V020/V027/V016/V019/V026/'
              f'V073 诸句在内）；八句 2/2/2/2 形制断言；零 KNOWN 反向断言；恰新建 source 一枚正反断言+'
              f'回滚恰删此一枚断言+既有四源零删除断言；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
