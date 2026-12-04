#!/usr/bin/env python3
"""阶段 D 第 94 首：生成 V113——《夕次盱眙縣》(work-t300-290, 韋應物·V018 已立·页面路) 四层背景。

**补立源复用第一例（判例）**：source-quantangshi-186 是 V112 补立的卷页源——本迁移复用之
（引其「集十卷，今編詩十卷。」书志面——V112 传面止於稱陶韋云，书志面未引过，零重开）——
补立源进入复用池：迁移自立的源此后与 V015/V016 立的源同格可复用；回滚绝不删它。

**底本回环第四例**：页注 ↑[[全唐詩/卷191#夕次盱眙縣|全唐詩·卷191]]；卷191 在册
（fetch 恰一行 2161 chars）但 59/60 骨架+本体五针全零断言——{{:夕次盱眙縣}} 指回选本页
（V109 115/V111 147/V112 193 之后第四张回环纸）。补立单源 source-quantangshi-191（第十八例）。

**择枝又一框**：本页首行带框「落帆{{另|逗|透}}淮鎮」恰一枚——V018 存储「落帆逗淮鎮」
剥框取第一枝拆半==存储八行逐字全同断言（V111 第七句/V112 三框之后的又一例——框在首行）。

**盱眙两世（坐标判例）**：诗是晚泊盱眙——通鑑盱眙恰三面：光宅元年徐敬業之亂
「盱眙人劉行舉獨據縣不從，敬業遣其將尉遲昭攻盱眙，行舉拒卻之」入引（window 光宅断言——
县的史脸是**一个拒叛的本地人**）；建中四年「（陳少游）屯盱眙」**窗口可立（建中）而不引**
——引用预算（12-04 框架修注后立 window 机器断言防「无年」伪账回潮）。坐标对照不坐实。

KNOWN 零如实记录第六十九例。单源补立第十八例（一枚新建——回滚恰删一枚）。

用法: python3 -I emit_v113.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '夕次盱眙縣.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V191 = SNAP.qts['vol191.txt']
V186 = SNAP.qts['vol186.txt']
TJ203 = SNAP.tj['tj-203.txt']
TJ229 = SNAP.tj['tj-229.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>\n落帆{{另|逗|透}}淮鎮', '聽鐘未眠客。\n</poem>',
                        'ws 选本页 <poem> 八行标点面（首行带框——锚各恰一）')
WS_UP = slice_between(WS, '↑ [[全唐詩/卷191', '全唐詩·卷191]]',
                      'ws 页注 ↑底本锚面（自证 卷191——链在凭证在生成段）')
V191_ANCHOR = slice_between(V191, '==[[夕次盱眙縣]]==', '{{:夕次盱眙縣}}',
                            '卷191 题锚+收录锚对（回环另一头——恰一）')
TJ_LX = slice_between(TJ203, '盱眙人劉行舉獨據縣不從', '行舉拒卻之',
                      '通鑑光宅元年 徐敬業之亂盱眙面（據縣不從+攻+拒卻——window 光宅断言）')
V186_BOOK = slice_between(V186, '集十卷，今編詩十卷。', '今編詩十卷。',
                          'vol186 书志面（集十卷今編十卷——恰一·V112 传面止於稱陶韋云未及此面）')

# ---------- V018 存储面重建（八行律诗：剥框取第一枝断言） ----------
def _stored(work):
    rows = re.findall(rf"SELECT 'text-work-{work}-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
    if len(rows) != 8:
        raise SystemExit(f'V018 {work} 存储面不是八行——存储面账须重估')
    return [c for _, c in sorted(rows, key=lambda x: int(x[0]))]
_st = _stored('t300-290')
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))
if _sel[289]['title'] != '夕次盱眙縣' or _sel[289]['author'] != '韋應物':
    raise SystemExit('选本 290 题面/作者面变了——本迁移地基须重估')
if [''.join(_st[i:i + 2]) for i in range(0, 8, 2)] != _sel[289]['paragraphs']:
    raise SystemExit('存储两两相连 != 选本 json[289] 四段——存储即选本断言失效')
_wface = re.search(r'<poem>\n(.*?)\n</poem>', WS, re.S).group(1)
if WS.count('{{另|') != 1:
    raise SystemExit('本页校记框恰一枚账变了——首行框判例地基须重估')
if '落帆{{另|逗|透}}淮鎮' not in _wface:
    raise SystemExit('首行两读框面变了——存储取第一枝断言须重估')
_strip = re.sub(r'\{\{另\|([^|]+)\|[^}]*\}\}', r'\1', _wface)
_half = [p.strip() for ln in _strip.splitlines() for p in re.split(r'(?<=，)|(?<=。)', ln) if p.strip()]
if _half != _st:
    raise SystemExit('剥框拆半不再与存储八行逐字全同——存储取第一枝断言失效')

# ---------- 回环机器断言（链在且卷在·59/60 骨架本体零枚） ----------
if SNAP.fetch.count('全唐詩/卷191 -> vol191.txt 2161 chars') != 1:
    raise SystemExit('卷191 fetch 在册恰一行账变了——链在凭证失效')
if '卷191: FAILED both name forms' in SNAP.fetch:
    raise SystemExit('卷191 竟有 FAILED 行——链在断言须重估')
if V191.count('==[[') != 59 or V191.count('{{:') != 60:
    raise SystemExit('卷191 骨架锚账（59/60）变了——体骨架断言须重估')
for _w in ('落帆', '停舫', '浩浩風起波', '蘆洲', '獨夜憶秦關'):
    if V191.count(_w) != 0:
        raise SystemExit(f'卷191 本体针「{_w}」非零——本体零枚断言须重估')
if V191.count('夕次盱眙縣') != 2:
    raise SystemExit('卷191 夕次盱眙縣恰两见账变了（题锚+收录锚各一）')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
_allws = ''.join(SNAP.ws.values())
# ① 题面词账
if _allws.count('夕次盱眙縣') != 2 or _allq.count('夕次盱眙縣') != 2 or _alltj.count('夕次盱眙縣') != 0 or _hist.count('夕次盱眙縣') != 0:
    raise SystemExit('「夕次盱眙縣」词账（ws2/qts2/tj0/hist0）变了——题面账须重估')
# ② 盱眙两世账
if _allws.count('盱眙') != 2 or _allq.count('盱眙') != 7 or _alltj.count('盱眙') != 3 or _hist.count('盱眙') != 0:
    raise SystemExit('「盱眙」词账（ws2/qts7/tj3/hist0）变了——同词异域断言须重估')
if _alltj.count('盱眙人劉行舉獨據縣不從') != 1 or _alltj.count('行舉拒卻之') != 1:
    raise SystemExit('通鑑光宅拒叛面恰一账变了——WORLD 引证地基失效')
if _alltj.count('屯盱眙') != 1:
    raise SystemExit('建中屯盱眙面恰一账变了——可窗不引断言须重估')
if _alltj.count('劉行舉') != 1:
    raise SystemExit('「劉行舉」通鑑恰一账变了——县民史脸断言须重估')
if _alltj.count('陳少游') != 16:
    raise SystemExit('「陳少游」通鑑 16 见大词账变了——只登账断言须重估')
# ③ 诗语零史面
for _w in ('停舫', '聽鐘未眠客'):
    if _allws.count(_w) != 1 or _allq.count(_w) != 0 or _alltj.count(_w) != 0 or _hist.count(_w) != 0:
        raise SystemExit(f'「{_w}」词账（ws1/全零余）变了——诗语零史面断言须重估')
if _allws.count('秦關') != 2 or _allq.count('秦關') != 3 or _alltj.count('秦關') != 0 or _hist.count('秦關') != 0:
    raise SystemExit('「秦關」词账（ws2/qts3/tj0/hist0）变了——忆乡词账须重估')
# ④ 书志面恰一
if _allq.count('集十卷，今編詩十卷。') != 1:
    raise SystemExit('「集十卷，今編詩十卷。」恰一账变了——书志面断言须重估')

# ---------- 通鉴窗口断言 ----------
window(TJ203, TJ_LX, '光宅')
window(TJ229, '屯盱眙', '建中')   # 可窗而不引——机器断言立此防「无年」伪账回潮

# ---------- 前提全库查重 ----------
PREM = Premises(exclude_prefixes=('V113',))

for _premise, _needle, _want, _mode in (
        ('290 存储句读式在册(V018 一引——零重开前提)', '落帆逗淮鎮，……聽鐘未眠客。', ['V018'], 'excerpt'),
        ('290 页源已立(V018 页面路立——复用零新建)', 'source-ws-t300-290', None, 'whole'),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None, 'whole'),
        ('署名人物面已立(V018 立 PENDING——照登零重开)', 'person-tang-wei-yingwu', None, 'whole'),
        ('补立源复用前提(source-quantangshi-186 已 V112 立——复用第一例)', 'source-quantangshi-186', None, 'whole'),
        ('V112 传面已引(稱陶韋云——零重开互指前提)', '稱陶韋云', ['V112'], 'whole'),
        ('V112 转身面已引(三衛郎事明皇——零重开互指前提)', '三衛郎事明皇', ['V112'], 'whole'),
        ('V110 自白面已引(域[V110]——互指不引前提)', '若韋應物、沈亞之、閻防、祖詠', ['V110'], 'whole'),
        ('本迁移 content id 未立前提', 'bg-290-scene', [], 'whole')):
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        PREM.must_be_first(_premise, _needle)
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 面首行带框针(域空首引——首行框判例)', '<poem>\n落帆{{另|逗|透}}淮鎮'),
        ('ws ↑底本锚针(域空首引——链在凭证)', '↑ [[全唐詩/卷191'),
        ('卷191 题锚针(域空首引——回环另一头)', '==[[夕次盱眙縣]]=='),
        ('卷191 收录锚针(域空首引——存證)', '{{:夕次盱眙縣}}'),
        ('通鑑 據縣针(域空首引——拒叛面)', '盱眙人劉行舉獨據縣不從'),
        ('通鑑 拒卻针(域空首引——存證)', '行舉拒卻之'),
        ('vol186 书志针(域空首引——书志面判例)', '集十卷，今編詩十卷。'),
        ('新源 191 id 未立前提', 'source-quantangshi-191')):
    PREM.must_be_first(_first, _needle)

# ---------- 四层背景正文 ----------
BG = {
    'bg-290-scene':
        '**择枝又一框（框在首行）**：本页 <poem> 校记框**恰一枚**断言（「落帆{{另|逗|透}}淮鎮」两读）；'
        'V018 存储「落帆逗淮鎮」——剥框取第一枝后拆半==存储八行逐字全同断言（V111 第七句框/V112 三框'
        '之后的又一例——此框在**首行**：诗第一动词就留两读，逗/透照登不裁决）；「停舫」「聽鐘未眠客」'
        'ws 恰一/余域全零断言——诗语零史面；「秦關」ws2/qts3/tj0/hist0 断言（忆乡词只活在诗集里）；'
        'V018 句读式在册零重开不碰——**正文第二引第六十一例**。八行律诗形制 **2/2/2/2**',
    'bg-290-city':
        '**底本回环第四例**：页注自书 ↑[[全唐詩/卷191#夕次盱眙縣|全唐詩·卷191]] 恰一入引断言；卷191 '
        '在册（fetch 恰一行 2161 chars——链在且卷在）但为 59/60 骨架断言+本体五针（落帆/停舫/浩浩風起波/'
        '蘆洲/獨夜憶秦關）全零断言：{{:夕次盱眙縣}} 指回的就是选本页指上去的那张纸（V109 115/V111 147/'
        'V112 193 之后**第四张回环纸**——题锚+收录锚对入引）；**补立单源 source-quantangshi-191'
        '（第十八例）**——回滚恰删这一枚，其余复用源零删除断言',
    'bg-290-world':
        '**盱眙两世（坐标判例）**：诗题写晚泊——夕次，盱眙县。通鑑盱眙恰三面断言：光宅元年徐敬業之亂'
        '「盱眙人劉行舉獨據縣不從，敬業遣其將尉遲昭攻盱眙，行舉拒卻之」入引断言（window 光宅断言·各恰一'
        '断言·只立该段纪年——县的史脸是**一个拒叛的本地人**，劉行舉通鑑恰一断言）；建中四年'
        '「（陳少游）屯盱眙」**窗口可立（建中）而不引**——引用预算断言（window 建中机器断言立此——'
        '12-04 框架修注：旧「无年」说系 _YEAR_HEAD 窄式伪账）；晚唐一面只登断言。**坐标对照不坐实**：'
        '刘行举的县不是夜泊客的注脚。大词只登账：陳少游 tj16 断言；盱眙 ws2/qts7/tj3/hist0 断言'
        '（四域各归各事不挪不并）。系年第八十八次判决：本诗零窗口立年——拒叛面只立该段纪年，诗不借——'
        '**零铸造不变量**',
    'bg-290-person':
        '**补立源复用第一例（判例）+书志面**：source-quantangshi-186 是 **V112 补立**的卷页源——本迁移'
        '复用之引其**书志面**「集十卷，今編詩十卷。」入引断言（恰一断言——书志在卷尾；V112 传面止於'
        '稱陶韋云未及此面零重开断言）——**迁移自立的源进入复用池**：此后与 V015/V016 立的源同格，回滚'
        '绝不删它断言；**互指不重开**：V112 传面（稱陶韋云/三衛郎事明皇）域[V112]、V110 自白名单面'
        '（若韋應物…史家逸其行事——他在名单里）域[V110]——各零重开断言；诗自绘的人面：「獨夜憶秦關，'
        '聽鐘未眠客」——失眠客只活在页上（聽鐘未眠客 ws恰一/余全零断言）。署名 person-tang-wei-yingwu '
        'V018 已立 PENDING 照登零重开断言。KNOWN 零如实记录第六十九例（audit 反向断言）',
}

BG_LINES = {'bg-290-scene': (1, 2), 'bg-290-city': (3, 4),
            'bg-290-world': (5, 6), 'bg-290-person': (7, 8)}
BG_AUDIENCE = {'bg-290-scene': 'PRIMARY', 'bg-290-city': 'JUNIOR',
               'bg-290-world': 'SENIOR', 'bg-290-person': 'JUNIOR'}
BG_TITLES = {
    'bg-290-scene': '眼前：第一行就留下两个读法',
    'bg-290-city': '这条链：底本已是第四张回环纸',
    'bg-290-world': '这个县：有人拒过叛军，有人屯过兵',
    'bg-290-person': '这个人：书志写在卷尾，失眠写在诗里',
}
CLAIMS = {
    'claim-bg-290-scene': ('FACT', 'LIKELY',
        '首行框择枝：框恰一枚（逗/透）+剥框取第一枝拆半==存储八行逐字全同断言（照登不裁决）；停舫/'
        '聽鐘未眠客 ws恰一余全零诗语断言；秦關 ws2/qts3/tj0/hist0 忆乡词账；V018 句读式零重开——正文'
        '第二引第六十一例；八行律诗 2/2/2/2'),
    'claim-bg-290-city': ('FACT', 'LIKELY',
        '底本回环第四例：页 ↑卷191 锚恰一入引+fetch 在册恰一行+卷191 59/60 骨架+本体五针全零断言'
        '（{{:指回选本页——V109/V111/V112 后第四张）；补立单源 source-quantangshi-191（第十八例）——'
        '回滚恰删一枚其余零删除'),
    'claim-bg-290-world': ('FACT', 'LIKELY',
        '盱眙两世坐标判例：通鑑三面断言——光宅元年劉行舉據盱眙拒敬業面入引（window 光宅·只立该段纪年·'
        '劉行舉恰一）；建中屯盱眙面 window 可立而不引（引用预算——12-04 框架修注机器断言）；晚唐只登；'
        '坐标对照不坐实；陳少游 tj16 大词登账；盱眙 2/7/3/0；系年第八十八次判决·零铸造不变量'),
    'claim-bg-290-person': ('FACT', 'LIKELY',
        '补立源复用第一例判例：source-quantangshi-186（V112 立）复用引书志面「集十卷，今編詩十卷。」恰一'
        '入引（V112 传面止稱陶韋云未及此面——零重开）；迁移自立源入复用池回滚不删断言；V112 传面域[V112]/'
        'V110 自白面域[V110] 互指零重开断言；聽鐘未眠客诗自绘人面 ws恰一；署名 PENDING 照登；KNOWN 零'
        '如实记录第六十九例'),
}
CITATIONS = [
    ('claim-bg-290-scene', 'source-ws-t300-290',
     '选本页 <poem> 八行标点面（首行带两读框「落帆{{另|逗|透}}淮鎮」——首行框判例硬卡；剥框拆半==存储'
     '八行断言在生成段；页源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-290-city', 'source-ws-t300-290',
     '页注 ↑底本锚面（↑[[全唐詩/卷191#夕次盱眙縣|全唐詩·卷191]]——链在且卷在自证恰一；fetch 恰一行与'
     '59/60 骨架+本体零枚账在生成段）',
     WS_UP),
    ('claim-bg-290-city', 'source-quantangshi-191',
     '卷191 题锚+收录锚对（==[[夕次盱眙縣]]==+{{:夕次盱眙縣}}——回环另一头恰一；骨架 59/60 断言在生成段；'
     '本源本迁移补立——第十八例）',
     V191_ANCHOR),
    ('claim-bg-290-world', 'source-zizhi-tongjian-events',
     '通鑑光宅元年 徐敬業之亂盱眙面（「盱眙人劉行舉獨據縣不從」+攻+「行舉拒卻之」——拒叛本地人恰一；'
     'window 光宅断言·只立该段纪年；建中屯盱眙面窗口可立而不引——引用预算断言在生成段；与诗的晚泊只作'
     '坐标对照不坐实断言；本源 V015 已立——复用零新建）',
     TJ_LX),
    ('claim-bg-290-person', 'source-quantangshi-186',
     'vol186 书志面（「集十卷，今編詩十卷。」恰一——书志在卷尾；**本源 V112 补立——补立源复用第一例**；'
     'V112 传面止於稱陶韋云未引此面——零重开断言在生成段）',
     V186_BOOK),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 94 首·八行律诗 **2/2/2/2**——n=8）；史实句均有逐字引证；'
                 '**首行框择枝**：本页框恰一枚（落帆{{另|逗|透}}淮鎮——诗第一动词留两读）——剥框取第一枝'
                 '拆半==存储八行逐字全同断言（照登不裁决——V111 第七句/V112 三框谱系续枚）；停舫/聽鐘'
                 '未眠客 ws恰一余全零诗语零史面断言；**底本回环第四例**：页 ↑卷191 锚入引+fetch 在册恰一'
                 '行（2161 chars）+59/60 骨架+本体五针全零断言（V109/V111/V112 后第四张回环纸）；**补立'
                 '单源 source-quantangshi-191（第十八例）**——回滚恰删一枚；**补立源复用第一例（判例）**：'
                 'source-quantangshi-186（V112 补立）复用引书志面「集十卷，今編詩十卷。」恰一入引（V112 '
                 '传面止稱陶韋云未及此面零重开）——迁移自立源进入复用池，回滚绝不删它；**盱眙两世**：通鑑'
                 '三面——光宅元年劉行舉據縣拒敬業面入引（window 光宅·只立该段纪年·劉行舉恰一）·建中屯'
                 '盱眙面窗口可立（建中·12-04 框架修注后机器断言）而不引——引用预算·晚唐一面只登——拒叛/'
                 '屯泊/夜泊三面各归各年坐标对照不坐实（盱眙 2/7/3/0；陳少游 tj16 登账）；系年第八十八次'
                 '判决·零铸造不变量；**互指零重开**：V112 传面域[V112]/V110 自白面域[V110]；署名 PENDING '
                 '照登；正文第二引第六十一例零重开；KNOWN 零如实记录第六十九例（audit 反向断言）；判例'
                 '关键语零入引文。'
                 for k in BG}


DESC_EN = 'The "Lying-off at Dusk in Xuyi County" (work-t300-290, Wei Yingwu) background layers (stage-D poem 94; eight-line regulated verse, bgline 2/2/2/2). Dating verdict eighty-eighth: zero windows for the poem — the rebellion face carries only its own segment-year, the poem borrows none — zero minting. THE FIRST BRANCH, AGAIN, ON LINE ONE: exactly one collation frame on this page (逗/透 in the very first verb, asserted); V018 stored 逗 and strip-and-split is byte-identical to all eight stored lines; registered, not adjudicated. THE CIRCLE, FOURTH TIME: the page points up to juan-191, present in the snapshot (one fetch line, 2161 chars) yet a 59/60 transclusion skeleton with zero body tokens (five needles asserted) — {{:夕次盱眙縣}} points back at the page that points up. One new source enthroned (eighteenth single-source instance); rollback deletes exactly it. ENTHRONED SOURCES JOIN THE REUSE POOL (precedent): source-quantangshi-186, enthroned by V112, is reused here to quote the colophon face 集十卷，今編詩十卷。 (exactly once; V112\'s biography face stopped at 稱陶韋云 and never quoted it — zero reopen); a source a migration enthroned is thereafter reusable like V015/V016\'s, and rollback must never delete it. XUYI, TWO WORLDS: in 光宅 1, during the Xu Jingye revolt, Liu Xingju of Xuyi alone held the county against the rebel army and beat off his general (window, quoted, only that segment dated — the county\'s historical face is a local who refused a rebellion; Liu exactly once); in 建中 4 a garrison commander camps at Xuyi (window available, NOT quoted — citation budget, machine-asserted per the 12-04 framework fix note); one late face ledger only. Coordinates side by side, never glued; ledgers 盱眙 2/7/3/0, 陳少游 16. Cross-pointed, never reopened: V112\'s biography face [V112], V110\'s self-confession list [V110]. Person node PENDING since V018. Body use-ceiling sixty-first. KNOWN zero honestly recorded (sixty-ninth instance).'


def build():
    L = []
    A = L.append
    A("""-- V113：《夕次盱眙縣》(work-t300-290·韋應物) 四层背景（阶段 D 第 94 首·首行框择枝·回环第四例·补立源复用第一例）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V112 已执行
--       （work-t300-290 与其 text-work-t300-290-ws 八行（version_code=ws-raw——V018 立此诗走**页面路**：
--       页源 source-ws-t300-290 已 V018 立（复用）；
--       claim-t300-290-text 之 KNOWN 句读式「落帆逗淮鎮，……聽鐘未眠客。」在册零重开不碰——
--       本迁移引带框原面不引句读式；
--       source-zizhi-tongjian-events（V015 立——复用光宅元年拒叛面）；
--       **source-quantangshi-186（V112 补立——本迁移复用：补立源复用第一例——回滚绝不删）**；
--       person-tang-wei-yingwu（V018 立——PENDING 照登零重开）；
--       **V112 传面（稱陶韋云/三衛郎事明皇）在册零重开**（域[V112]——互指不引）；
--       **V110 自白面「若韋應物…史家逸其行事」在册零重开**（域[V110]——互指不引）；
--       **本迁移补立一枚 source-quantangshi-191（第十八例）**；
--       判例在册句（V018 诸句读式、V093/V097/V111/V112 校记诸面、V101–V112 诸面——只对照不重开）。
--
-- 数据源（可复现）：emit_v113.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/夕次盱眙縣.txt（<poem> 带框面+↑卷191 锚面——两面对入引）
--   +全唐詩 vol191（题锚/收录锚对——回环另一头+59/60 骨架+本体五针全零断言）
--   +全唐詩 vol186（书志面——集十卷今編十卷·V112 未引面）
--   +通鑑 tj-203（光宅元年 劉行舉據盱眙拒敬業面——window 光宅断言）
--   +通鑑 tj-229（建中四年 屯盱眙面——window 可立而不引·引用预算机器断言）
--   +选本 json（第 290 首）+V018 存储面重建（剥框拆半==存储八行）
--   +fetch.log（vol191 在册恰一行——链在凭证）
--   +负证（夕次盱眙縣 ws2/qts2/tj0/hist0·盱眙 2/7/3/0·劉行舉 tj恰一·屯盱眙恰一·陳少游 tj16·
--   停舫/聽鐘未眠客 ws1 余全零·秦關 2/3/0/0·集十卷今編十卷恰一）
--   +既有迁移引文域逐句查重——在册零重开、复用源在册前提（含 V112 补立源）、新源 id 未立前提全部生成时断言。
--   **系年第八十八次判决**：本诗零窗口立年——拒叛面只立该段纪年，诗不借——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（SCENE 带框八行面；CITY ↑锚面+卷191 锚对；
--   WORLD 拒叛面；PERSON 书志面[复用 186]）+ 4 background_line（八行律诗 **2/2/2/2**：scene→1,2
--   city→3,4 world→5,6 person→7,8，绑 text-work-t300-290-ws 的 8 行）+ **一枚新建 source**
--   （quantangshi-191——第十八例）+ 不碰 poetry_text_line。
-- 不做：**不裁决逗/透**（照登 V018 取第一枝）；**不给诗铸 time.span、不写 event.name、不挂
--   written_during、零 poetry_relation 行**——见下；**不重开 V112 传面/V110 自白面**（互指不引）；
--   **不引建中屯盱眙面**（窗口可立而不引——引用预算）；**不删 V112 补立源**（复用——回滚白名单外）。
--
-- 诚实边界（这首的边界是「诗的第一行就留着两个读法，县的史脸是别人拒叛，诗人的书志写在别人补立的卷页上」）：
--   * **框不裁决**：逗/透——V018 取了第一枝，本迁移照登其选择；不判哪个对；
--   * **骨架不猜因**：59/60 收录锚而无正文是文库收录方式——只登账；
--   * **可窗不引**：建中屯盱眙面窗口可立——不引是预算选择不是无年（12-04 框架修注后此语有据）；
--   * **异域不挪**：盱眙四域各归各事——拒叛不是夜泊的注脚；
--   * KNOWN 零如实记录（第六十九例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V112
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 112，不含 113
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-290-%';             -- 空
--   SELECT id FROM poetry_source WHERE id='source-quantangshi-191';     -- 空（本迁移补立）
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-290',
--     'source-zizhi-tongjian-events','source-quantangshi-186');         -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-290-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-290-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-290';                                  -- 8（2/2/2/2 绑八行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-290-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_citation WHERE claim_id LIKE 'claim-bg-290-%';  -- 5
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-290'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-290';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-290-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V113_rollback.sql（按 id 全枚举删除；**恰删一枚 source（quantangshi-191——本迁移补立）**；
--   ws-t300-290/tongjian-events/**quantangshi-186（V112 补立——复用不删）** 绝不删；
--   work-t300-290 本体及其 text_line 是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：一枚新建（quantangshi-191——第十八例；186 复用 V112 补立源——复用第一例） ----------')
    NEW_SOURCES = [{
        'id': 'source-quantangshi-191',
        'title': '全唐詩·卷191（維基文庫卷页——快照内为 transclusion 骨架）',
        'author': None,
        'edition': '全唐詩卷一百九十一（维基文库卷页；快照 vol191.txt 2161 chars——59 个==[[标题锚+60 个{{: 收录锚，诗文本体零枚——正文各在独立页上；此卷无卷首小传（韋應物传在 vol186 卷首——见 source-quantangshi-186））',
        'url': 'https://zh.wikisource.org/wiki/全唐詩/卷191',
        'rights_note': '御定全唐詩为公有领域古籍；维基文库卷页为整理层（骨架），录入本本身可能需据扫描版校对，核验状态保持 PENDING。',
        'verification_status': 'PENDING',
        'source_kind': 'POETRY_COLLECTION_VOL',
        'reliability': 'MEDIUM'}]
    A(guard('poetry_source', ['id', 'title', 'author', 'edition', 'url', 'rights_note',
                              'verification_status', 'source_kind', 'reliability'],
            NEW_SOURCES, 'x.id = t.id'))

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
            background_rows(BG, 'work-t300-290',
                            {'bg-290-scene': 'SCENE', 'bg-290-city': 'CITY',
                             'bg-290-world': 'WORLD', 'bg-290-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 带框八行面；CITY ↑锚面+卷191 锚对；WORLD 拒叛面；PERSON 书志面[复用 186]） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（八行律诗 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-290-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(113, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        113, BG, CLAIMS, ['source-quantangshi-191'],
        ['-- V113 精确回滚：只删 V113 插入的行（id 全枚举）。**恰删一枚 source（quantangshi-191——',
         '-- 本迁移补立之骨架卷页）**；ws-t300-290/tongjian-events/quantangshi-186（V112 补立——本迁移复用）',
         '-- 系 V018/V015/V112 所立——绝不删；work-t300-290 本体及其 text_line 是 V018 的行，绝不删。'])


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_UP, V191_ANCHOR, TJ_LX, V186_BOOK]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：带框八行面入引+句读式零重开
    s_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-290-scene')
    if '落帆{{另|逗|透}}淮鎮' not in s_ex or '聽鐘未眠客' not in s_ex:
        bad.append('SCENE 带框 <poem> 面未入引文（首行框判例硬卡）')
    if s_ex.count('{{另|') != 1:
        bad.append('SCENE 引文框数非一（恰一枚账硬卡）')
    if '落帆逗淮鎮，……聽鐘未眠客。' in cited:
        bad.append('V018 句读式重开了——本迁移引带框原面不引句读式')
    # CITY：↑锚+骨架锚对入引
    c_exs = [ex for c, s, _, ex in CITATIONS if c == 'claim-bg-290-city']
    if not any('全唐詩/卷191' in e and '全唐詩·卷191]]' in e for e in c_exs):
        bad.append('CITY ↑底本锚面未入引文（链在判例硬卡）')
    if not any('{{:夕次盱眙縣}}' in e for e in c_exs):
        bad.append('CITY 卷191 骨架锚对未入引文（回环第四例硬卡）')
    # WORLD：拒叛面入引+建中面零入引+旧面零重开
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-290-world')
    if '盱眙人劉行舉獨據縣不從' not in w_ex or '行舉拒卻之' not in w_ex:
        bad.append('WORLD 拒叛面未入引文（盱眙两世硬卡）')
    if '屯盱眙' in cited:
        bad.append('建中屯盱眙面入引了——窗口可立而不引（引用预算）')
    if '攻陷滁州' in cited or '嶠爲滁州別駕' in cited:
        bad.append('V112 滁州诸面重开了——各归各账')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-290-world')
    if '坐标' not in w_loc or '只立' not in w_loc:
        bad.append('WORLD locator 须含「坐标对照」+「只立该段纪年」声明')
    # PERSON：书志面入引+V112 传面零重开
    p_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-290-person')
    if '集十卷，今編詩十卷。' not in p_ex:
        bad.append('PERSON 书志面未入引文（补立源复用判例硬卡）')
    if '稱陶韋云' in cited or '三衛郎事明皇' in cited or '京兆長安人' in cited:
        bad.append('V112 传面重开了——互指不引')
    if '史家逸其行事' in cited:
        bad.append('V110 自白面重开了——互指不引')
    # 一枚新建 source（正反断言；复用源零删除——含 V112 补立源）
    check_sources(sql, rb, ['source-quantangshi-191'],
                  ('source-ws-t300-290', 'source-zizhi-tongjian-events', 'source-quantangshi-186'), bad)
    # 判例只引不重开
    check_not_reopen(cited, (
        '落帆逗淮鎮，……聽鐘未眠客。',              # V018 290 句读式（本迁移引带框原面）
        '獨憐幽草澗邊生，……野渡無人舟自橫。',      # V018/V112 292
        '鄉心新歲切，……從今又幾年。',              # V018/V111 097
        '終南陰嶺秀，……城中增暮寒。',              # V018/V110 157
        '寥落古行宮，……閑坐說玄宗。',              # V018/V107/V108
        '客路青山外，……歸雁洛陽邊。',              # V018/V109 052
        '昔日戲言身後意，……貧賤夫妻百事哀。',      # V018/V106 045
        '雲母屏風燭影深，……碧海青天夜夜心。',      # V018/V104 028
        '北斗七星高，……不敢過臨洮。',              # V018/V105 048
        '一作王建詩',                              # V107 页注一作面
        '一作祖詠詩',                              # V109 疑面
        '《河嶽英靈集》題作《江南意》',            # V109 整本异文面
        '↑ [[全唐詩/卷115#次北固山下',              # V109 上指锚面
        '↑ [[全唐詩/卷147',                        # V111 上指锚面
        '↑ [[全唐詩/卷193',                        # V112 上指锚面（本迁移上指 191 不撞）
        '{{:滁州西澗}}',                           # V112 骨架锚
        '{{:新年作 (劉長卿)}}',                    # V111 骨架锚
        '有司試此題',                              # V110 注事面
        '曰意盡。',                                # V110 意盡面
        '史家逸其行事',                            # V110 自白面
        '稱陶韋云',                                # V112 名望面
        '三衛郎事明皇',                            # V112 转身面
        '京兆長安人',                              # V112 传首面
        '嶠爲滁州別駕',                            # V112 貶滁面
        '{{另|幽|芳}}',                            # V112 三框面
        '{{另|是|似}}',                            # V111 单框面
        '力士，潘州人也',                          # V111 潘州面
        '吳仲孺誣奏',                              # V111 诬奏面
        '此乃仕宦之疾徑耳',                        # V047/V054 引尽——对后来关闭
        '{{另|春怨|伊州歌}}',                      # V077
        '曙字文初，',
        '崔顥者，登進士第。',), bad)
    check_shape(BG_LINES, {'bg-290-scene': (1, 2), 'bg-290-city': (3, 4),
                           'bg-290-world': (5, 6), 'bg-290-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-290-ws', 8, bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-290',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '择枝又一框',               # SCENE 判例
        '恰一枚',                   # SCENE 框账
        '第一动词就留两读',         # SCENE 判例语
        '照登不裁决',               # SCENE 边界
        'V112 三框',                # SCENE 谱系
        '正文第二引第六十一例',     # SCENE
        '底本回环第四例',           # CITY 判例
        '2161 chars',               # CITY fetch 凭证
        '59/60 骨架',               # CITY 骨架账
        '第四张回环纸',             # CITY 谱系
        '第十八例',                 # CITY 源账
        '盱眙两世',                 # WORLD 判例
        '劉行舉獨據縣不從',         # WORLD 入引语
        '拒叛的本地人',             # WORLD 判例语
        '窗口可立（建中）而不引',   # WORLD 引用预算语
        '引用预算',                 # WORLD
        '坐实',                     # WORLD（不坐实——防 bold 拆，取短针）
        '第八十八次判决',           # WORLD
        '陳少游',                   # WORLD 登账大词（正文繁体——checker 与正文一致）
        '补立源复用第一例',         # PERSON 判例语（正文简体）
        '集十卷，今編詩十卷。',     # PERSON 书志面
        '书志面',                   # PERSON 判例语
        '复用池',                   # PERSON 判例语
        'PENDING 照登零重开',       # PERSON
        'KNOWN 零如实记录第六十九例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 113, bad)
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
              '**首行框择枝**（框恰一枚+剥框拆半==存储八行逐字全同机器断言——第一动词留两读+照登不裁决'
              '声明+V111/V112 谱系续枚）；**底本回环第四例**（↑锚入引+fetch 在册恰一 2161 chars+59/60 '
              '骨架+本体五针全零机器断言——四张回环纸成族）；**补立单源第十八例**（191 骨架卷页——回滚'
              '恰删一枚断言）；**补立源复用第一例**（186 系 V112 补立——本迁移复用引书志面恰一入引+V112 '
              '传面未及此面零重开断言+回滚白名单含 186 绝不删）；**盱眙两世**（通鑑三面断言+光宅拒叛面'
              '入引 window 光宅恰一断言+建中面 window 可立而不引机器断言（12-04 框架修注）+2/7/3/0 断言'
              '+陳少游 16 登账+坐标对照声明入 locator）；**互指零重开**（V112 传面域[V112]/V110 自白面域'
              '[V110] 机器断言+入 cited 即中止断言）；V018 句读式零重开断言；负证机器复查七层（题面+县'
              '异域+拒叛恰一+诗语零史面+忆乡词+书志恰一+骨架，快照变动即中止）；前提全库查重硬卡九件'
              '（290 句读式域[V018]/页源在册/tj 源在册/person 在册/186 在册/稱陶韋云域[V112]/三衛郎域'
              '[V112]/V110 自白域[V110]/bg id 未立）+八首引句零域断言；八行律诗 **2/2/2/2** 形制断言；'
              '零 KNOWN 反向断言；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
