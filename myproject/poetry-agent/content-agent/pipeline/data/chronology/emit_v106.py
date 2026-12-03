#!/usr/bin/env python3
"""阶段 D 第 87 首：生成 V106——元稹《遣悲懷三首 二》(work-t300-045, V018 已立·页面路) 四层背景。

**自declare底本断链面（判例第一枚）**：本页 header 自书 from=全唐詩/卷404——而 fetch.log 卷404 恰
「FAILED both name forms」在册：选本页自证的底本在快照缺卷。全 ws 带 from= 声明恰 11 页（9 卷闭域），
其中指向 FAILED 卷的恰 5 页断言——**页面路是唯一读得到页面自证断链的路**；「遣悲懷」三字 qts 全零
正是缺卷的账（不是此诗不传，是我们没抓到那一卷）。

**首读重演在立策之诗上**：045 是 V018 页面路立诗的本家——页面 {{另|皆|都}}（ws 全快照恰一页断言）
重演取首读「皆」拆半==存储八行断言==json 四段断言——V102 重演 V018 政策，V106 重演在政策本家身上。

**悼亡者零面（判例第一枚）**：此诗所悼 韋叢 在四语料全快照 qts0/tj0/hist0/ws0 全零断言——诗哭的人在
史部通鉴选本里都不存在；「貧賤夫妻」四字 ws 恰一（只此页）断言——诗的名句在快照里也只有诗自己在说。

**零枚新建源（第九例）**：source-ws-t300-045 已 V018 立（页面路本家），tongjian/jts 文苑/xts 文艺复用。
KNOWN 零如实记录第六十二例。

用法: python3 -I emit_v106.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '遣悲懷之二.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
TJ238 = SNAP.tj['tj-238.txt']
JTS_UP = SNAP.hist['jts-卷190上.txt']
XTS201 = SNAP.hist['xts-卷201.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>\n昔日戲言身後意', '貧賤夫妻百事哀。\n</poem>',
                        'ws 选本页 <poem> 八行面（{{另|皆|都}} 标记原面在面内+两行行尾空格面——锚各恰一）')
WS_CHAIN = slice_between(WS, '| previous = [[遣悲懷之一]]', '| next     = [[遣悲懷之三]]',
                         'ws 组诗连环面（previous/next 互链——三首相连的页面账）')
WS_FROM = slice_between(WS, '| from     =全唐詩/卷404', '| notes    ={{Textquality|75%}}',
                        'ws 页自证底本面（from=声明+质量标记——断链判例的面）')
TJ_FUSHUI = slice_between(TJ238, '東台監察御史元稹奏攝之', '貶江陵士曹。',
                          '通鑑元和初 元稹奏攝房式→敷水驛內侍破門馬鞭擊傷面→貶江陵士曹面（window 元和）')
JTS_CE = slice_between(JTS_UP, '元稹、劉蕡之對策', '王維、杜甫之雕蟲',
                       '旧唐書文苑傳序以元稹對策與王維杜甫並齒面（恰一）')
XTS_CE = slice_between(XTS201, '言詩則杜甫、李白、元稹', '皆卓然以所長為一世冠',
                       '新唐書文藝傳序诗歌一脉名录面（元稹在册——恰一）')

# ---------- V018 存储面重建（页面路取首读重演==存储八行==json 四段） ----------
_V45 = re.findall(r"SELECT 'text-work-t300-045-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V45) != 8:
    raise SystemExit('V018 t300-045 存储面不是八行——存储面账须重估')
_stored = [c for _, c in sorted(_V45, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[44]
if _sel['title'] != '遣悲懷三首 二' or _sel['author'] != '元稹':
    raise SystemExit('选本 045 题面/作者面变了——题面账须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 8, 2)] != _sel['paragraphs']:
    raise SystemExit('存储两两相连 != 选本 json 四段——存储面即选本 json 面断言失效')
_wface = re.search(r'<poem>\n(.*?)\n</poem>', WS, re.S).group(1)
if '{{另|皆|都}}' not in _wface:
    raise SystemExit('页面校记面变了——首读重演断言的地基失效')
_res = _wface.replace('{{另|皆|都}}', '皆')          # V018 取标注首读
_half = [p.strip() for ln in _res.splitlines() for p in re.split(r'(?<=，)|(?<=。)', ln) if p.strip()]
if _half != _stored:
    raise SystemExit('页面取首读拆半不再与存储八行逐字全同——V018 政策重演失效（判例地基）')
if '皆' not in ''.join(_stored) or any(l.endswith(' ') for l in _stored):
    raise SystemExit('存储不再是首读面/存储面出现行尾空格——重演断言须重估')
if not any(ln.endswith(' ') for ln in _wface.splitlines()):
    raise SystemExit('页面行尾空格面消失——页面账须重估')

# ---------- 断链面机器断言 ----------
if SNAP.fetch.count('卷404: FAILED both name forms') != 1:
    raise SystemExit('fetch.log 卷404 FAILED 行变了——自证底本断链判例须重估')
_pat_from = re.compile(r'\|\s*from\s*=\s*全唐詩/卷(\d+)')
_nfrom = sum(1 for t in SNAP.ws.values() if _pat_from.search(t))
_vols = {_pat_from.search(t).group(1) for t in SNAP.ws.values() if _pat_from.search(t)}
_nfailed = sum(1 for t in SNAP.ws.values()
               if (m := _pat_from.search(t)) and f'卷{m.group(1)}: FAILED' in SNAP.fetch)
if _nfrom != 11 or len(_vols) != 9 or _nfailed != 5:
    raise SystemExit(f'ws from= 声明账变了（页 {_nfrom}/卷 {len(_vols)}/指向 FAILED 卷 {_nfailed}）')
if 'vol404.txt' in SNAP.qts:
    raise SystemExit('vol404 竟然在册——断链判例须重估')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
_allws = SNAP.all_ws
# ① 悼亡者零面：韋叢 四语料全零
if _allq.count('韋叢') or _alltj.count('韋叢') or _hist.count('韋叢') or _allws.count('韋叢'):
    raise SystemExit('「韋叢」不再是全零面——悼亡者零面判例须重估')
# ② 诗题账：遣悲懷 ws 恰 7（三页闭域）而 qts/tj/hist 全零（缺卷账）
if _allws.count('遣悲懷') != 7 or sum(1 for t in SNAP.ws.values() if '遣悲懷' in t) != 3:
    raise SystemExit('「遣悲懷」ws 账（恰7三页闭域）变了——组诗账须重估')
if _allq.count('遣悲懷') != 0 or _alltj.count('遣悲懷') != 0 or _hist.count('遣悲懷') != 0:
    raise SystemExit('「遣悲懷」qts/tj/hist 不再全零——缺卷如实账须重估')
# ③ 名句账：貧賤夫妻 只此页一面；針線/婢僕 各恰一入诗面
if _allq.count('貧賤夫妻') != 0 or _alltj.count('貧賤夫妻') != 0 or _hist.count('貧賤夫妻') != 0 or _allws.count('貧賤夫妻') != 1:
    raise SystemExit('「貧賤夫妻」账（qts0/tj0/hist0/ws恰一）变了——名句只此页断言须重估')
if _allq.count('針線') != 1 or _alltj.count('針線') != 0 or _hist.count('針線') != 0 or _allws.count('針線') != 1:
    raise SystemExit('「針線」词账（qts1/tj0/hist0/ws1）变了——私物词账须重估')
if _allq.count('婢僕') != 1 or _alltj.count('婢僕') != 0 or _hist.count('婢僕') != 0 or _allws.count('婢僕') != 1:
    raise SystemExit('「婢僕」词账（qts1/tj0/hist0/ws1）变了——私物词账须重估')
# ④ 校记闭域：{{另|皆|都}} 全快照恰一页
if sum(1 for t in SNAP.ws.values() if '{{另|皆|都}}' in t) != 1:
    raise SystemExit('{{另|皆|都}} 页闭域不是恰一——本页独一断言须重估')
# ⑤ 作者面簇：元稹 qts10/tj12/hist6/ws4；传面在（jts×2/xts119+201）
_a = _allq.count('元稹'); _b = _alltj.count('元稹'); _c = _hist.count('元稹'); _d = _allws.count('元稹')
if (_a, _b, _c, _d) != (10, 12, 6, 4):
    raise SystemExit(f'「元稹」词账（qts10/tj12/hist6/ws4）变了（实 {_a}/{_b}/{_c}/{_d}）——传主面拆账须重估')
if JTS_UP.count('元稹') != 1 or XTS201.count('元稹') != 2:
    raise SystemExit('两唐书序面落点变了——PERSON 序面拆账须重估')
# 带窗复查：韋氏不得在元稹任一面 500 字邻域内（xts119「韋氏之變」是韋后事——异人不撞账）
for _n, _t in SNAP.hist.items():
    if not _n.startswith(('jts-', 'xts-')):
        continue
    for _m in re.finditer('元稹', _t):
        _w = _t[max(0, _m.start() - 500):_m.start() + 500]
        if '韋氏' in _w:
            raise SystemExit(f'{_n} 元稹面 500 字邻域内出现韋氏——悼亡者零面须重估')
# ⑥ 类目/装置闭域账
_n7 = sum(1 for t in SNAP.ws.values() if '[[Category:七言律詩]]' in t)
_n75 = sum(1 for t in SNAP.ws.values() if '{{Textquality|75%}}' in t)
if _n7 != 38 or _n75 != 162:
    raise SystemExit(f'ws 类目/装置闭域账变了（七言律詩页 {_n7}/Textquality75% 页 {_n75}）')
# ⑦ 通鑑面分布
if sorted(f for f, t in SNAP.tj.items() if '元稹' in t) != ['tj-237.txt', 'tj-238.txt', 'tj-241.txt', 'tj-242.txt', 'tj-245.txt']:
    raise SystemExit('元稹通鑑五卷面落点变了——仕迹账须重估')

# ---------- 通鉴窗口断言 ----------
window(TJ238, TJ_FUSHUI, '元和')

# ---------- 前提全库查重 ----------
PREM = Premises(exclude_prefixes=('V106',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want, _mode in (
        ('045 存储句在册(V018 句读式一引——零重开前提)', '昔日戲言身後意，……貧賤夫妻百事哀。', ['V018'], 'excerpt'),
        ('045 首读存储面在册(V018 立——重演前提)', '今朝皆到眼前來', ['V018'], 'whole'),
        ('045 页源已立(V018 页面路立——复用前提·零新建)', 'source-ws-t300-045', None, 'whole'),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None, 'whole'),
        ('旧唐書文苑源已立(V016 立——复用前提)', 'source-jiutangshu-wenyuan', None, 'whole'),
        ('新唐書源已立(V016 立——复用前提)', 'source-xintangshu-wenyi', None, 'whole'),
        ('署名人物面已立(V018 立 PENDING——复用零重开前提)', 'person-tang-yuan-zhen', None, 'whole'),
        ('悼亡者名从未入引(零面前提)', '韋叢', [], 'whole'),
        ('本迁移 content id 未立前提', 'bg-045-scene', [], 'whole')):
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        PREM.must_be_first(_premise, _needle)
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 面首行针(域空首引)', '<poem>\n昔日戲言身後意'),
        ('ws 有标校记针(域空首引——首读重演的面)', '{{另|皆|都}}'),
        ('ws 组诗互链针(域空首引)', '| previous = [[遣悲懷之一]]'),
        ('ws 组诗互链尾针(域空首引——存證)', '| next     = [[遣悲懷之三]]'),
        ('ws 页自证底本针(域空首引——断链判例的面)', '| from     =全唐詩/卷404'),
        ('通鑑 奏攝针(域空首引——WORLD 仕迹面)', '東台監察御史元稹奏攝之'),
        ('通鑑 貶江陵针(域空首引——存證)', '貶江陵士曹。'),
        ('旧唐書序 对策略针(域空首引——PERSON 序面)', '元稹、劉蕡之對策'),
        ('新唐書序 诗歌名录针(域空首引——PERSON 序面)', '言詩則杜甫、李白、元稹')):
    PREM.must_be_first(_first, _needle)

# ---------- 四层背景正文 ----------
BG = {
    'bg-045-scene':
        '**首读重演在立策之诗上**：045 是 V018 **页面路**立诗的本家——页面 {{另|皆|都}}（ws 全快照**恰一页**'
        '断言）重演取标注首读「皆」拆半**逐字节全同**存储八行断言、==选本 json 四段两两相连断言——V102 是别处'
        '重演 V018 政策，本迁移重演在政策本家身上。页面账两面：行 1/3 带**行尾空格**而存储不带（拆半前 strip'
        '断言）；标记原面照登入引（引文带 {{另|皆|都}} 不清洗）。**正文第二引第五十四例**：V018 句读式'
        '「昔日戲言身後意，……貧賤夫妻百事哀。」一引在先零重开硬断言。七律八行形制 **2/2/2/2**',
    'bg-045-city':
        '**页面自证底本断链（判例第一枚）**：本页 header 自书 from=全唐詩/卷404，而 fetch.log 卷404 恰'
        '「FAILED both name forms」在册断言+vol404 不在快照断言——选本页自证的底本是缺卷。「遣悲懷」三字'
        'qts/tj/hist **全零**而 ws 恰 7（三页闭域——本诗题+两两互链）断言：qts 零面不是此诗不传，是我们'
        '没抓到那一卷。全 ws 带 from= 声明**恰 11 页/9 卷闭域**、其中指向 FAILED 卷**恰 5 页**断言——'
        '组诗连环面（previous/next 互链首引）+类目两行**有**类目断言（Category:七言律詩 恰 38 页闭域——'
        '类目针 V078/V081 等已引在先只登账零重开）。**零枚新建源（第九例）**：页源 V018 已立（页面路本家'
        'source-ws-t300-045——回滚零删源四复用零删除断言）',
    'bg-045-world':
        '**诗的私物与史的仕迹**：诗说「針線猶存」「婢僕」可憐——私物词账：貧賤夫妻 qts/tj/hist 全零而 ws'
        '恰一（只此页——名句在快照里也只有诗自己在说）断言+針線 qts1/tj0/hist0/ws1+婢僕 qts1/tj0/hist0/ws1'
        '断言。通鑑里这个人只有仕迹：元和初東台監察御史奏攝房式→敷水驛被內侍破門馬鞭擊傷面→貶江陵士曹'
        '（window 元和断言·只立该段纪年；全快照此面恰一域空首引断言）+元稹通鑑五卷面（tj-237/238/241/242/'
        '245 落点闭域断言）。**悼亡之年史不载**：韋氏之卒通鑑无一字——诗的悼的年不在史账里：系年第八十一'
        '次判决，**零铸造不变量**——注与诗都不给铸年',
    'bg-045-person':
        '**悼亡者零面（判例第一枚）**：此诗所悼的 韋叢 在四语料快照**全零断言**（qts/tj/hist/ws 逐层机器'
        '复查）——诗哭的人在史部通鉴选本里都不存在；两唐书元稹传也不为她说一字（传面带稹带韋氏零面复查'
        '断言）。她的全部史料是那八行诗本身。传主两面在序不在传主事（序面两枚首引）：旧唐書文苑傳序「元稹、劉蕡之對策，'
        '王維、杜甫之雕蟲」恰一断言+新唐書文藝傳序诗歌一脉名录「言詩則杜甫、李白、元稹…」恰一断言——'
        '史部记得的是他的对策与诗，不是他的丧妻。person-tang-yuan-zhen V018 已立 PENDING 照登零重开断言。'
        'KNOWN 零如实记录第六十二例（audit 反向断言）',
}

BG_LINES = {'bg-045-scene': (1, 2), 'bg-045-city': (3, 4),
            'bg-045-world': (5, 6), 'bg-045-person': (7, 8)}
BG_AUDIENCE = {'bg-045-scene': 'PRIMARY', 'bg-045-city': 'JUNIOR',
               'bg-045-world': 'SENIOR', 'bg-045-person': 'JUNIOR'}
BG_TITLES = {
    'bg-045-scene': '眼前：校记取首读，重演在立策的那首诗上',
    'bg-045-city': '这座城：页面自己说底本是卷404，而那卷没抓到',
    'bg-045-world': '这个天下：诗存针线婢仆，史记敷水一鞭',
    'bg-045-person': '这个人：他哭的人，四库快照里全是零',
}
CLAIMS = {
    'claim-bg-045-scene': ('FACT', 'LIKELY',
        '首读重演在立策之诗上：页面 {{另|皆|都}} ws 恰一页断言，重演取首读「皆」拆半逐字节全同存储八行=json '
        '四段两两相连断言（V102 他处重演、本迁移重演在 V018 政策本家）；页面行 1/3 行尾空格而存储无断言+标记'
        '原面照登入引不清洗；正文第二引第五十四例零重开（V018 句读式不重开断言）；七律 2/2/2/2'),
    'claim-bg-045-city': ('FACT', 'LIKELY',
        '页面自证底本断链（判例第一枚）：页 header 自书 from=全唐詩/卷404 而 fetch 卷404 FAILED 恰一在册+ '
        'vol404 不在快照断言；遣悲懷 qts/tj/hist 全零而 ws 恰 7 三页闭域断言（缺卷账不判不传）；from= 声明'
        '恰 11 页/9 卷/指向 FAILED 恰 5 页断言；组诗互链面首引+七言律詩类目 38 页闭域已引只登账；零枚新建源'
        '（第九例——页源 V018 已立复用）'),
    'claim-bg-045-world': ('FACT', 'LIKELY',
        '私物 vs 仕迹词账：貧賤夫妻 qts0/tj0/hist0/ws恰一（名句只此页）+針線 qts1/tj0/hist0/ws1+婢僕 qts1/'
        'tj0/hist0/ws1 断言；通鑑元和初敷水驛面（恰一域空首引·window 元和·只立该段纪年）+元稹通鑑五卷面闭域'
        '断言；悼亡之年史不载（韋氏之卒通鑑零字）——系年第八十一次判决·零铸造不变量'),
    'claim-bg-045-person': ('FACT', 'LIKELY',
        '悼亡者零面（判例第一枚）：韋叢四语料全零断言（逐层机器复查）+传面带稹带韋氏零面复查断言——她的全部'
        '史料是那八行诗；传主两面在序：jts 文苑傳序对策略恰一+xts 文藝傳序诗歌名录恰一断言——史部记得对策与'
        '诗不是丧妻；person V018 PENDING 照登零重开；KNOWN 零如实记录第六十二例'),
}
CITATIONS = [
    ('claim-bg-045-scene', 'source-ws-t300-045',
     '选本页 <poem> 八行面（{{另|皆|都}} 标记原面照登+行 1/3 行尾空格面——首读重演与 strip 断言在生成段；'
     '本源 V018 已立——复用零新建；V018 句读式在册零重开不碰）',
     WS_POEM),
    ('claim-bg-045-city', 'source-ws-t300-045',
     '页头两面：组诗连环面（previous/next 互链——三首页面账）……页自证底本面（from=全唐詩/卷404+Textquality'
     '|75% 162 页闭域——断链判例的面见 fetch 断言在生成段；类目两行只登账不引入断言）',
     join(WS_CHAIN, WS_FROM)),
    ('claim-bg-045-world', 'source-zizhi-tongjian-events',
     '通鑑元和初 元稹仕迹面（奏攝房式→敷水驛內侍破門馬鞭擊傷面→貶江陵士曹——恰一断言在生成段；window 元和'
     '断言·只立该段纪年；与诗之私物只作对照不坐实断言；本源 V015 已立——复用零新建）',
     TJ_FUSHUI),
    ('claim-bg-045-person', 'source-jiutangshu-wenyuan',
     '旧唐書文苑傳序面（「元稹、劉蕡之對策，王維、杜甫之雕蟲」恰一——序面：史部记得的是对策；本源 V016 已立'
     '——复用零新建）',
     JTS_CE),
    ('claim-bg-045-person', 'source-xintangshu-wenyi',
     '新唐書文藝傳序面（「言詩則杜甫、李白、元稹、白居易、劉禹錫…皆卓然以所長為一世冠」恰一——序面诗歌一脉'
     '名录；本传他面在册零重开；本源 V016 已立——复用零新建）',
     XTS_CE),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 87 首·七律八行 **2/2/2/2**）；史实句均有逐字引证；**首读重演在'
                 '立策之诗上**：045 是 V018 页面路立诗本家——页面 {{另|皆|都}}（ws 恰一页断言）重演取首读'
                 '「皆」拆半逐字节全同存储八行=json 四段两两相连断言（V102 他处重演、此处重演在政策本家）；'
                 '页面行 1/3 行尾空格而存储无断言+标记原面照登入引；**页面自证底本断链（判例第一枚）**：页 '
                 'header 自书 from=全唐詩/卷404 而 fetch 卷404「FAILED both name forms」恰一在册断言——'
                 '「遣悲懷」qts/tj/hist 全零而 ws 恰 7 三页闭域断言（缺卷账不判不传）；全 ws from= 声明恰 '
                 '11 页/9 卷闭域/指向 FAILED 恰 5 页断言；组诗互链面首引+七言律詩类目 38 页闭域已引只登账；'
                 '**悼亡者零面（判例第一枚）**：此诗所悼 韋叢 四语料快照全零断言（逐层机器复查）——诗哭的人'
                 '在史部通鉴选本里都不存在，她的全部史料是那八行诗；**私物 vs 仕迹**：貧賤夫妻 qts0/tj0/'
                 'hist0/ws恰一（名句在快照里也只有诗自己在说）+針線/婢僕各恰入账断言；通鑑元和初敷水驛面'
                 '（恰一·window 元和·只立该段纪年）+元稹通鑑五卷面闭域；**悼亡之年史不载**：韋氏之卒通鑑'
                 '零字——系年第八十一次判决·零铸造不变量；传主两面在序不在事（jts 对策略+xts 诗歌名录恰一'
                 '各断言）；person V018 PENDING 照登零重开；正文第二引第五十四例零重开；**零枚新建源（第九'
                 '例）**（页源 source-ws-t300-045 V018 已立复用——回滚零删源·四复用源零删除断言）；KNOWN 零'
                 '如实记录第六十二例（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'Yuan Zhen\'s "Quelling Grief (II)" (work-t300-045) background layers (stage-D poem 87; regulated verse, bgline 2/2/2/2). Dating verdict eighty-first: Wei\'s death year is absent from Tongjian — the poem\'s grief-year is not in history\'s ledger — zero minting. FIRST-READING RE-ENACTMENT ON THE POLICY\'S HOME POEM: 045 is V018\'s own page-road poem — re-enacting {{另|皆|都}} to the marked first reading 皆, split line-by-line, equals the eight stored lines byte-for-byte and the json\'s four couplets (V102 re-enacted the policy elsewhere; here on the policy\'s home ground). Page ledger: lines 1/3 carry trailing spaces, storage does not (strip asserted); the mark is quoted as-is. THE PAGE SELF-DECLARES ITS BROKEN BASE (first precedent): the header itself says from=全唐詩/卷404 — and the fetch log carries exactly one "卷404: FAILED both name forms" line; vol404 is absent from the snapshot. "遣悲懷" has ZERO faces in collection/tongjian/history while ws shows exactly 7 across three interlinked pages: the zero is our fetch ledger, not the poem\'s survival. from= declarations: exactly 11 pages / 9 volumes closed domain / exactly 5 pointing at FAILED volumes. THE MOURNER HAS NO FACE (first precedent): Wei Cong — the woman this poem mourns — has ZERO faces across all four corpora (per-layer machine recheck); biographies say nothing of her; her entire historical record is these eight lines. PERSON faces live in prefaces: old Book of Tang literary preface pairing 元稹\'s policy answers with 王維/杜甫, and the new Book\'s verse lineage list — history remembers his examinations and poems, not his bereavement; the person node stands PENDING since V018. WORLD: private-object ledgers (貧賤夫妻 exactly one ws face — even the famous line exists only in the poem itself; 針線/婢僕 qts1 each) versus the Tongjian career face (Tianbao-era Fushui station: struck by a eunuch\'s whip, demoted to Jiangling — window, only that segment dated). ZERO NEW SOURCES (ninth instance; page source V018\'s own — rollback deletes no source). Body use-ceiling fifty-fourth. KNOWN zero honestly recorded (sixty-second instance).'


def build():
    L = []
    A = L.append
    A("""-- V106：元稹《遣悲懷三首 二》(work-t300-045) 四层背景（阶段 D 第 87 首·页面自证断链·悼亡者零面）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V105 已执行
--       （work-t300-045 与其 text-work-t300-045-ws 八行（version_code=ws-raw——V018 立此诗走**页面路**：
--       页源 source-ws-t300-045 已 V018 立（edition 字段即记着底本 全唐詩/卷404）——**本迁移零枚新建**
--       （第九例）；页面 {{另|皆|都}} 重演取首读「皆」拆半逐字节全同存储八行=选本 json 四段两两相连断言
--       （生成时硬断言——V018 政策重演在政策本家）；claim-t300-045-text 之 KNOWN 句读式
--       「昔日戲言身後意，……貧賤夫妻百事哀。」在册零重开不碰；source-zizhi-tongjian-events（V015 立——
--       复用敷水驛面）；source-jiutangshu-wenyuan（V016 立——复用文苑傳序面）；source-xintangshu-wenyi
--       （V016 立——复用文藝傳序面）；person-tang-yuan-zhen（V018 已立，归属 PENDING——照登零重开）；
--       判例在册句（V018 045 两引与 028/036/037/189/048 句读式、V016 李商隱传诸面、V071 悼亡账与哥舒翰面、
--       V081 元稹语论杜甫面、V101–V105 诸面、V015 本紀馬嵬段、类目针 V065/V079/V059/V078——只对照不重开）。
--
-- 数据源（可复现）：emit_v106.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V016/V018 依赖面不断链）：
--   ws-poems/遣悲懷之二.txt（页头 from=/连环/Textquality 面+<poem> 八行 {{另|皆|都}} 标记原面+行尾空格面）
--   +通鑑 tj-238（元和初敷水驛面——window 元和断言）+旧唐書 jts-卷190上（文苑傳序对策略面）
--   +新唐書 xts-卷201（文藝傳序诗歌名录面）+选本 json（第 045 首）+V018 存储面重建（八行=页面取首读
--   拆半逐字全同=json 四段断言）+fetch.log（卷404 FAILED 恰一行在册——**断链如实**；from= 声明 11 页/
--   9 卷/FAILED 5 页闭域）+负证（韋叢四语料全零·遣悲懷 qts/tj/hist 全零 ws 恰 7 三页·貧賤夫妻 ws 恰一·
--   針線/婢僕词账·{{另|皆|都}} 恰一页·元稹词账 qts10/tj12/hist6/ws4+通鑑五卷面落点·传面帶韋氏零面复查）
--   +既有迁移引文域逐句查重——在册零重开、复用四源在册前提全部生成时断言。**系年第八十一次判决**：
--   韋氏之卒通鑑零字——诗的悼之年不铸——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（SCENE 页面标记原面；CITY 连环面+from= 面；
--   WORLD 敷水驛仕迹面；PERSON 两序面）+ 8 background_line（七律 **2/2/2/2**：scene→1,2 city→3,4
--   world→5,6 person→7,8，绑 text-work-t300-045-ws 的 8 行）+ **零枚新建 source**（页源已 V018 立）
--   + 不碰 poetry_text_line。
-- 不做：**不新建任何 source**（ws-045/tongjian/两唐书序四源复用——第九例零新建）；**不给诗铸 time.span、
--   不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「底本没抓到、悼的人没记载、年不在史账」）：
--   * **断链是 fetch 的账不是诗的账**：qts 零面=快照缺卷404——不判此诗不传，也不据选本外材料补卷面；
--   * **悼亡者零面照登**：韋叢零面是我们四语料的账——不引外书（传/墓志在快照外）补她的生平；
--   * **取首读是 V018 政策的机械重演**，不裁决皆/都优劣——标记原面照登入引；
--   * **序面不替代传面**：两序记的是对策与诗派——元稹本传诸面在册零重开，本迁移只补序面两枚；
--   * **敷水驛面不坐实诗事**：仕迹是公的坐标，针线婢仆是私的账——两面不连读；
--   * KNOWN 零如实记录（第六十二例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V105
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 105，不含 106
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-045-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-045','source-zizhi-tongjian-events',
--     'source-jiutangshu-wenyuan','source-xintangshu-wenyi');           -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-045-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-045-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-045';                                  -- 8（2/2/2/2 绑八行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-045-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_citation WHERE claim_id LIKE 'claim-bg-045-%';  -- 5
--   SELECT COUNT(*) FROM poetry_source WHERE id LIKE 'source-%' AND id NOT IN
--     (SELECT DISTINCT source_id FROM poetry_citation);                 -- 不因本迁移变化（零新建）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-045'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-045';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-045-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V106_rollback.sql（按 id 全枚举删除；**零 source 删除**——本迁移零枚新建（第九例），
--   ws-045/tongjian-events/jts 文苑/xts 文艺诸源系 V018/V015/V016 所立——绝不删；
--   work-t300-045 本体与其 text_line 8 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：零枚新建（第九例——页源 V018 已立，四源全复用） ----------')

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
            background_rows(BG, 'work-t300-045',
                            {'bg-045-scene': 'SCENE', 'bg-045-city': 'CITY',
                             'bg-045-world': 'WORLD', 'bg-045-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 标记原面；CITY 连环+自证底本；WORLD 仕迹面；PERSON 两序面） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（七律 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-045-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(106, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        106, BG, CLAIMS, [],
        ['-- V106 精确回滚：只删 V106 插入的行（id 全枚举）。**零 source 删除**——本迁移零枚新建（第九例）；',
         '-- ws-t300-045/tongjian-events/jutangshu-wenyuan/xintangshu-wenyi 系 V018/V015/V016 所立——绝不删；',
         '-- work-t300-045 本体与其 text_line 8 行都是 V018 的行，绝不删。'])


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, join(WS_CHAIN, WS_FROM), TJ_FUSHUI, JTS_CE, XTS_CE]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：标记原面入引（照登不清洗断言）
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-045-scene')
    if '{{另|皆|都}}' not in s_ws:
        bad.append('SCENE 标记原面未照登入引——首读重演判例硬卡')
    if '昔日戲言身後意' not in s_ws or '貧賤夫妻百事哀。' not in s_ws:
        bad.append('SCENE 页面八行未齐入引文（重演地基硬卡）')
    if '昔日戲言身後意，……貧賤夫妻百事哀。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引原面，句读式不重开')
    # CITY：连环面+自证底本面入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-045-city')
    for tok in ('| previous = [[遣悲懷之一]]', '| next     = [[遣悲懷之三]]',
                '| from     =全唐詩/卷404', '{{Textquality|75%}}'):
        if tok not in c_ws:
            bad.append(f'CITY 页面形制件「{tok[:14]}…」未入引文（连环+自证底本硬卡）')
    if '[[Category:' in c_ws:
        bad.append('CITY 引文混入类目行——类目已引只登账不引入')
    # WORLD：仕迹面入引
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-045-world')
    if '貶江陵士曹' not in w_ex or '元稹奏攝' not in w_ex:
        bad.append('WORLD 敷水驛仕迹面未入引文（史面坐标硬卡）')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-045-world')
    if '坐标' not in w_loc and '对照' not in w_loc:
        bad.append('WORLD locator 须含「对照/只立该段纪年」声明')
    # PERSON：两序面入引
    p_ex = [ex for c, s, _, ex in CITATIONS if c == 'claim-bg-045-person']
    if len(p_ex) != 2:
        bad.append('PERSON 序面应有两枚入引')
    if not any('對策' in ex for ex in p_ex) or not any('言詩則杜甫' in ex for ex in p_ex):
        bad.append('PERSON 两序面（对策略+诗歌名录）未齐入引文（序面判例硬卡）')
    if '韋' in ' '.join(p_ex):
        bad.append('PERSON 引文出现韋字——悼亡者零面判例不许外物补面')
    # 判例只引不重开
    check_not_reopen(cited, (
        '昔日戲言身後意，……貧賤夫妻百事哀。',      # V018 本诗句读式
        '雲母屏風燭影深，……碧海青天夜夜心。',      # V018 028/V104
        '誰謂傷心畫不成，……老木寒雲滿故城。',      # V018 036/V103
        '江雨霏霏江草齊，……依舊煙籠十里堤。',      # V018 037/V101
        '蓬門未識綺羅香，……爲他人作嫁衣裳。',      # V018/V102
        '北斗七星高，……不敢過臨洮。',              # V018/V105
        '{{另|偏|纖}}',                              # V102 有标校记面（本面是另一枚，不得互串）
        '{{另|嫦|常}}娥',                            # V104 有标校记面
        '天寶中，哥舒翰爲安西節度使',                # V105 页注面
        '客路青山外，……歸雁洛陽邊。',              # V018 052
        '隱隱飛橋隔野煙，……洞在清谿何處邊。',      # V018 053
        '李商隐，字义山', '李商隱字義山',            # V016 传面
        '府罷，客滎陽，卒。',                        # V016 卒面
        '丙辰，次馬嵬驛',                            # V015 本紀馬嵬段
        '崔顥者，登進士第。',
        '力陳忠嗣之冤請以己官爵贖之叩頭隨之言與淚俱',  # V071
        '前封丘尉高適為掌書記',                      # V096
        '金陵有王氣', '妄希金陵王氣',                # V103
        '無情最是臺城柳', '則同錄兩首',
        '遣判官韋莊入貢',                            # V101（韋面——本迁不得借）
        '===臺城===', '===泊秦淮===', '===金谷園===',
        '輪臺城頭夜吹角，……今見功名勝古人。',      # V089 句读式
        '御史大夫杜淹曰',
        '杜甫，字子美', '名可久，以字行，越州人。',
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-045-scene': (1, 2), 'bg-045-city': (3, 4),
                           'bg-045-world': (5, 6), 'bg-045-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-045-ws', 8, bad)
    # 零枚新建 source（正反断言；复用四源零删除）
    check_sources(sql, rb, [],
                  ('source-ws-t300-045', 'source-zizhi-tongjian-events',
                   'source-jiutangshu-wenyuan', 'source-xintangshu-wenyi'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-045',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '立策之诗',                   # SCENE 重演本家
        '恰一页',                     # SCENE 校记闭域
        '逐字节全同',                 # SCENE 重演
        '行尾空格',                   # SCENE 页面账
        '照登入引',                   # SCENE 不清洗
        '正文第二引第五十四例',       # SCENE
        '断链',                       # CITY 判例
        'FAILED both name forms',     # CITY fetch 凭证
        '恰 7',                       # CITY 题面 ws 账
        '恰 11 页',                   # CITY from= 账
        '恰 5 页',                    # CITY FAILED 指向
        '只登账零重开',               # CITY 类目
        '零枚新建源（第九例）',       # CITY 源账
        '只此页',                     # WORLD 名句账
        '敷水',                       # WORLD 仕迹面
        'window 元和',                # WORLD
        '只立该段纪年',               # WORLD
        '第八十一次判决',             # WORLD
        '全零断言',                   # PERSON 悼亡者零面
        '全部史料是那八行诗',         # PERSON
        '序面',                       # PERSON 两面在序
        'PENDING 照登零重开',         # PERSON
        'KNOWN 零如实记录第六十二例', # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 106, bad)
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
        print('dry-run: sql', len(sql), 'B, rollback', len(rb), 'B — 引文 5 组逐字过审且全部进引文；'
              '**首读重演在立策之诗上**（页面 {{另|皆|都}} 恰一页断言重演取首读「皆」拆半逐字节全同存储八行'
              '=json 四段两两相连断言——V102 他处重演、本处重演在 V018 政策本家；页面行 1/3 行尾空格而存储无'
              '断言+标记原面照登入引断言+V018 句读式零重开断言）；**页面自证底本断链（判例第一枚）**（页 header'
              ' 自书 from=全唐詩/卷404 而 fetch 卷404「FAILED both name forms」恰一在册断言+vol404 不在快照'
              '断言；遣悲懷 qts/tj/hist 全零而 ws 恰 7 三页闭域断言——缺卷账不判不传；from= 声明恰 11 页/9 卷/'
              '指向 FAILED 恰 5 页闭域断言——快照变动即中止）；**悼亡者零面（判例第一枚）**（韋叢四语料全零断言'
              '+传面带稹带韋氏零面复查断言+PERSON 引文零韋字断言——她的全部史料是那八行诗）；**私物 vs 仕迹**'
              '（貧賤夫妻 qts0/tj0/hist0/ws恰一+針線/婢僕各 qts1/tj0/hist0/ws1 断言；敷水驛面恰一域空首引·'
              'window 元和·只立该段纪年；元稹通鑑五卷面落点闭域断言）；**悼亡之年史不载**（系年第八十一次判决·'
              '零铸造不变量）；传主两面在序（jts 文苑序对策略恰一+xts 文藝序诗歌名录恰一断言）；元稹词账 qts10/'
              'tj12/hist6/ws4 断言；类目账：七言律詩 38 页闭域已引只登账（引文零类目行断言）；**零枚新建源（第'
              '九例）**（页源 V018 已立复用——audit 零 INSERT/回滚零删源/四复用源零删除断言）；负证机器复查七层'
              '（韋叢全零+题面账+名句账+私物词账+校记闭域+词账与面簇+类目装置账与通鑑面落点，快照变动即中止）；'
              '前提全库查重硬卡九件（V018 句读式域 [V018]/首读存储面域 [V018]/复用四源+person 面在册/韋叢与 bg '
              'id 未立）+九首引句零域断言；CITY 四形制件入引；WORLD 仕迹面入引+声明入 locator；PERSON 两序面入'
              '引+零韋字断言；七律 **2/2/2/2** 形制断言绑八行；零 KNOWN 反向断言；幂等/宽度/主键/版本账本守卫全数'
              '过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
