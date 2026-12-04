#!/usr/bin/env python3
"""阶段 D 第 96 首：生成 V115——《寄全椒山中道士》(work-t300-285, 韋應物·V018 已立·页面路) 四层背景。

**三框谱系续枚**：本页校记框恰三枚——「{{另|束|采}}」「{{另|慰|寄}}」「{{另|滿|遍}}」
（与 V112 三框同形——三框页第二例）；V018 存储取三第一枝——剥框拆半==存储八行逐字全同断言。

**底本回环第六例**：页注 ↑[[全唐詩/卷188#寄全椒山中道士|全唐詩·卷188]]；卷188 在册
（fetch 恰一行 2140 chars）63/64 骨架（不对称如实登账）+本体五针全零断言；
{{:寄全椒山中道士}} 指回选本页（V109 115/V111 147/V112 193/V113 191/V114 190 之后第六张）。

**同句异域判例**：「落葉滿空山」五字连写 ws **零**页（本页作「落葉{{另|滿|遍}}空山」带框）/
qts 恰一（vol815《{{另|秋晚|晚秋}}宿破山寺》「秋風落葉滿空山」——异卷异诗）——同五字各归各诗
断言，只登账不校不并；「一瓢酒」ws恰一/qts0/tj0/hist0；「一瓢」2/2 大词登账。

**寄题面判例**：本页 title 行「| title    = 寄全椒山中道士」域空首引入引——寄题无主：
道士不名，寄题只把「寄」写进题里；「道士」大词 ws5/qts116/tj36/hist12 只登账断言。

**全椒一面（坐标判例）**：通鑑全椒恰一面断言——咸亨三年「典膳丞全椒邢文偉輒減所供膳，並上書諫太子」
入引（window 咸亨——县的史脸是**谏太子的臣的本贯**）；邢文偉 tj5 登账；**坐标对照不坐实**：
邢文偉的全椒不是寄道士的注脚。

KNOWN 零如实记录第七十一例。单源补立第十九例（新建一枚——回滚恰删一枚）。

用法: python3 -I emit_v115.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '寄全椒山中道士.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V188 = SNAP.qts['vol188.txt']
V815 = SNAP.qts['vol815.txt']
TJ202 = SNAP.tj['tj-202.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>\n今朝郡齋冷', '何處尋行跡。\n</poem>',
                        'ws 选本页 <poem> 八行标点面（三框——锚各恰一）')
WS_TITLE = slice_between(WS, '| title    = 寄全椒山中道士', '| title    = 寄全椒山中道士',
                         'ws 页题面（寄题无主判例——恰一）')
WS_UP = slice_between(WS, '↑ [[全唐詩/卷188', '全唐詩·卷188]]',
                      'ws 页注 ↑底本锚面（自证 卷188——链在凭证在生成段）')
V188_ANCHOR = slice_between(V188, '==[[寄全椒山中道士]]==', '{{:寄全椒山中道士}}',
                            '卷188 题锚+收录锚对（回环另一头——恰一）')
TJ_XW = slice_between(TJ202, '典膳丞全椒邢文偉', '並上書諫太子',
                      '通鑑咸亨三年 邢文偉谏太子面（全椒=本贯——window 咸亨断言）')

# ---------- V018 存储面重建（八行律诗：三框剥枝断言） ----------
def _stored(work):
    rows = re.findall(rf"SELECT 'text-work-{work}-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
    if len(rows) != 8:
        raise SystemExit(f'V018 {work} 存储面不是八行——存储面账须重估')
    return [c for _, c in sorted(rows, key=lambda x: int(x[0]))]
_st = _stored('t300-285')
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))
if _sel[284]['title'] != '寄全椒山中道士' or _sel[284]['author'] != '韋應物':
    raise SystemExit('选本 285 题面/作者面变了——本迁移地基须重估')
if [''.join(_st[i:i + 2]) for i in range(0, 8, 2)] != _sel[284]['paragraphs']:
    raise SystemExit('存储两两相连 != 选本 json[284] 四段——存储即选本断言失效')
_wface = re.search(r'<poem>\n(.*?)\n</poem>', WS, re.S).group(1)
if WS.count('{{另|') != 3:
    raise SystemExit('本页校记框恰三枚账变了——三框页地基须重估')
for _f in ('{{另|束|采}}', '{{另|慰|寄}}', '{{另|滿|遍}}'):
    if _f not in _wface:
        raise SystemExit(f'三框面「{_f}」变了——择枝断言须重估')
_strip = re.sub(r'\{\{另\|([^|]+)\|[^}]*\}\}', r'\1', _wface)
_half = [p.strip() for ln in _strip.splitlines() for p in re.split(r'(?<=，)|(?<=。)', ln) if p.strip()]
if _half != _st:
    raise SystemExit('剥框拆半不再与存储八行逐字全同——存储取第一枝断言失效')

# ---------- 回环机器断言（链在且卷在·63/64 骨架本体零枚） ----------
if SNAP.fetch.count('全唐詩/卷188 -> vol188.txt 2140 chars') != 1:
    raise SystemExit('卷188 fetch 在册恰一行账变了——链在凭证失效')
if '卷188: FAILED both name forms' in SNAP.fetch:
    raise SystemExit('卷188 竟有 FAILED 行——链在断言须重估')
if V188.count('==[[') != 63 or V188.count('{{:') != 64:
    raise SystemExit('卷188 骨架锚账（63/64——不对称如实登账）变了——骨架断言须重估')
for _w in ('郡齋冷', '煮白石', '一瓢酒', '何處尋行跡', '落葉'):
    if V188.count(_w) != 0:
        raise SystemExit(f'卷188 本体针「{_w}」非零——本体零枚断言须重估')
if V188.count('寄全椒山中道士') != 2:
    raise SystemExit('卷188 寄全椒山中道士恰两见账变了（题锚+收录锚各一）')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
_allws = ''.join(SNAP.ws.values())
# ① 题面词账
if _allws.count('寄全椒山中道士') != 2 or _allq.count('寄全椒山中道士') != 2 or _alltj.count('寄全椒山中道士') != 0 or _hist.count('寄全椒山中道士') != 0:
    raise SystemExit('「寄全椒山中道士」词账（ws2/qts2/tj0/hist0）变了——题面账须重估')
# ② 全椒异域账
if _allws.count('全椒') != 2 or _allq.count('全椒') != 2 or _alltj.count('全椒') != 1 or _hist.count('全椒') != 0:
    raise SystemExit('「全椒」词账（ws2/qts2/tj1/hist0）变了——同词异域断言须重估')
if _alltj.count('邢文偉') != 5 or _hist.count('邢文偉') != 0:
    raise SystemExit('「邢文偉」通鑑恰五账变了——谏臣面大词登账须重估')
# ③ 同句异域（落葉滿空山连写）
if _allws.count('落葉滿空山') != 0 or _allq.count('落葉滿空山') != 1 or _alltj.count('落葉滿空山') != 0 or _hist.count('落葉滿空山') != 0:
    raise SystemExit('「落葉滿空山」连写词账（ws0/qts1/tj0/hist0）变了——同句异域判例须重估')
if V815.count('秋風落葉滿空山') != 1:
    raise SystemExit('vol815「秋風落葉滿空山」恰一账变了——异域他诗面断言须重估')
# ④ 诗语零史面
for _w in ('忽念山中客', '煮白石', '一瓢酒'):
    if _allws.count(_w) != 1 or _allq.count(_w) != 0 or _alltj.count(_w) != 0 or _hist.count(_w) != 0:
        raise SystemExit(f'「{_w}」词账（ws1/全零余）变了——诗语零史面断言须重估')
if _allws.count('一瓢') != 2 or _allq.count('一瓢') != 2 or _alltj.count('一瓢') != 0:
    raise SystemExit('「一瓢」词账（ws2/qts2/tj0）变了——大词登账须重估')
if _allws.count('荆薪') != 1 or _allq.count('荆薪') != 0:
    raise SystemExit('「荆薪」词账（ws1/qts0）变了——诗语零史面断言须重估')
# ⑤ 道士大词登账
if _allws.count('道士') != 5 or _allq.count('道士') != 116 or _alltj.count('道士') != 36 or _hist.count('道士') != 12:
    raise SystemExit('「道士」大词账（ws5/qts116/tj36/hist12）变了——只登账断言须重估')

# ---------- 通鉴窗口断言 ----------
window(TJ202, TJ_XW, '咸亨')

# ---------- 前提全库查重 ----------
PREM = Premises(exclude_prefixes=('V115',))

for _premise, _needle, _want, _mode in (
        ('285 存储句读式在册(V018 一引——零重开前提)', '今朝郡齋冷，……何處尋行跡。', ['V018'], 'excerpt'),
        ('285 页源已立(V018 页面路立——复用零新建)', 'source-ws-t300-285', None, 'whole'),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None, 'whole'),
        ('署名人物面已立(V018 立 PENDING——照登零重开)', 'person-tang-wei-yingwu', None, 'whole'),
        ('V112 补立源在册(186——复用池在册前提·本迁移不复用)', 'source-quantangshi-186', None, 'whole'),
        ('V112 传面已引(稱陶韋云——excerpt 域含 V113 locator 提及——单行引文行域)', '稱陶韋云', ['V112', 'V113'], 'excerpt'),
        ('V113 书志面已引(集十卷今編十卷——零重开互指前提)', '集十卷，今編詩十卷。', ['V113'], 'whole'),
        ('V110 自白面已引(域[V110]——互指不引前提)', '若韋應物、沈亞之、閻防、祖詠', ['V110'], 'whole'),
        ('V114 假消息面已引(域[V114]——互指不引前提)', '朱泚至長安', ['V114'], 'whole'),
        ('V112 貶滁面已引(嶠爲滁州別駕——零重开互指前提)', '嶠爲滁州別駕', ['V112'], 'whole'),
        ('本迁移 content id 未立前提', 'bg-285-scene', [], 'whole')):
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        PREM.must_be_first(_premise, _needle)
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 面三框针(域空首引——三框页续枚)', '<poem>\n今朝郡齋冷'),
        ('ws 页题面针(域空首引——寄题无主判例)', '| title    = 寄全椒山中道士'),
        ('ws ↑底本锚针(域空首引——链在凭证)', '↑ [[全唐詩/卷188'),
        ('卷188 题锚针(域空首引——回环另一头)', '==[[寄全椒山中道士]]=='),
        ('卷188 收录锚针(域空首引——存證)', '{{:寄全椒山中道士}}'),
        ('通鑑 邢文偉针(域空首引——全椒本贯面)', '典膳丞全椒邢文偉'),
        ('通鑑 諫太子针(域空首引——存證)', '並上書諫太子'),
        ('新源 188 id 未立前提', 'source-quantangshi-188')):
    PREM.must_be_first(_first, _needle)

# ---------- 四层背景正文 ----------
BG = {
    'bg-285-scene':
        '**三框谱系续枚（三框页第二例）**：本页 <poem> 校记框**恰三枚**断言（{{另|束|采}}/{{另|慰|寄}}/'
        '{{另|滿|遍}}——与 V112 三框同形）；V018 存储「澗底束荆薪」「遠慰風雨夕」「落葉滿空山」——剥框取'
        '三第一枝后拆半==存储八行逐字全同断言（照登不裁决——V111 单框/V112 三框/V113/V114 谱系续枚）；'
        '「忽念山中客」「煮白石」「一瓢酒」「荆薪」ws 恰一/余域全零断言——诗语零史面；V018 句读式在册'
        '零重开不碰——**正文第二引第六十三例**。八行律诗形制 **2/2/2/2**',
    'bg-285-city':
        '**底本回环第六例**：页注自书 ↑[[全唐詩/卷188#寄全椒山中道士|全唐詩·卷188]] 恰一入引断言；卷188 '
        '在册（fetch 恰一行 2140 chars——链在且卷在）但为 63/64 骨架断言（不对称——如实登账不猜因）+本体'
        '五针（郡齋冷/煮白石/一瓢酒/何處尋行跡/落葉）全零断言：{{:寄全椒山中道士}} 指回的就是选本页指上'
        '去的那张纸（V109 115/V111 147/V112 193/V113 191/V114 190 之后**第六张回环纸**——题锚+收录锚对'
        '入引）；**补立单源 source-quantangshi-188（第十九例）**——回滚恰删这一枚，其余复用源零删除断言',
    'bg-285-world':
        '**全椒一面（坐标判例）+同句异域**：通鑑全椒恰一面断言——咸亨三年「典膳丞全椒邢文偉輒減所供膳，'
        '並上書諫太子」入引断言（window 咸亨断言·各恰一断言·只立该段纪年——县的史脸是**谏太子的臣的本贯**）；'
        '邢文偉通鑑恰五大词登账断言；**坐标对照不坐实**：邢文偉的全椒不是寄道士的注脚。**同句异域判例**：'
        '「落葉滿空山」五字连写 ws **零**页断言（本页作「落葉{{另|滿|遍}}空山」带框——连写只在异域）/qts '
        '恰一断言（vol815《秋晚宿破山寺》「秋風落葉滿空山」恰一——异卷异诗异作者面只登账不校不并）；'
        '「一瓢」ws2/qts2 大词登账断言。系年第九十次判决：本诗零窗口立年——谏臣面只立该段纪年，诗不借——'
        '**零铸造不变量**',
    'bg-285-person':
        '**寄题无主（寄题面判例）**：本页 title 行「| title    = 寄全椒山中道士」域空首引入引断言——寄题'
        '无主：山中道士不名，全诗只把「寄」写进题里（欲持一瓢酒，遠慰風雨夕——寄的动作在诗里，寄的对象'
        '无处寻）；「道士」大词 ws5/qts116/tj36/hist12 只登账断言——道士满库，本诗的道士仍无名；'
        '「何處尋行跡」ws恰一/余全零断言——无处寻只在诗里；署名 person-tang-wei-yingwu V018 已立 PENDING '
        '照登零重开断言；**互指零重开**：V112 传面域[V112]/V113 书志面域[V113]/V110 自白面域[V110]/'
        'V114 假消息面域[V114] 各零重开断言。KNOWN 零如实记录第七十一例（audit 反向断言）',
}

BG_LINES = {'bg-285-scene': (1, 2), 'bg-285-city': (3, 4),
            'bg-285-world': (5, 6), 'bg-285-person': (7, 8)}
BG_AUDIENCE = {'bg-285-scene': 'PRIMARY', 'bg-285-city': 'JUNIOR',
               'bg-285-world': 'SENIOR', 'bg-285-person': 'JUNIOR'}
BG_TITLES = {
    'bg-285-scene': '眼前：三个动作都留着两个写法',
    'bg-285-city': '这条链：底本已是第六张回环纸',
    'bg-285-world': '这个县：通鑑只写过一个谏太子的人',
    'bg-285-person': '这个人：题里写寄，寄的对象无处寻',
}
CLAIMS = {
    'claim-bg-285-scene': ('FACT', 'LIKELY',
        '三框择枝（三框页第二例）：框恰三枚（束/采·慰/寄·滿/遍——V112 同形）+剥框取三第一枝拆半==存储'
        '八行逐字全同断言（照登不裁决）；忽念山中客/煮白石/一瓢酒/荆薪 ws恰一余全零诗语断言；V018 句读式'
        '零重开——正文第二引第六十三例；八行律诗 2/2/2/2'),
    'claim-bg-285-city': ('FACT', 'LIKELY',
        '底本回环第六例：页 ↑卷188 锚恰一入引+fetch 在册恰一行+卷188 63/64 骨架（不对称如实登账）+本体'
        '五针全零断言（{{:指回选本页——V109/V111/V112/V113/V114 后第六张）；补立单源 source-quantangshi-'
        '188（第十九例）——回滚恰删一枚其余零删除'),
    'claim-bg-285-world': ('FACT', 'LIKELY',
        '全椒一面坐标判例：通鑑全椒恰一——咸亨三年邢文偉減供膳諫太子面入引（window 咸亨·只立该段纪年·'
        '邢文偉 tj5 登账）；坐标对照不坐实；同句异域判例：落葉滿空山连写 ws0/qts1（vol815 秋風落葉滿空山'
        '恰一——只登账不校不并）；一瓢 2/2 登账；系年第九十次判决·零铸造不变量'),
    'claim-bg-285-person': ('FACT', 'LIKELY',
        '寄题无主寄题面判例：title 行域空首引入引（寄题不名——寄的动作在题里·对象无处寻）；道士大词 '
        '5/116/36/12 只登账；何處尋行跡 ws恰一诗自绘断言；署名 PENDING 照登；互指零重开（V112[V112]/'
        'V113[V113]/V110[V110]/V114[V114]）；KNOWN 零如实记录第七十一例'),
}
CITATIONS = [
    ('claim-bg-285-scene', 'source-ws-t300-285',
     '选本页 <poem> 八行标点面（三框「{{另|束|采}}」「{{另|慰|寄}}」「{{另|滿|遍}}」——三框页第二例硬卡；'
     '剥框拆半==存储八行断言在生成段；页源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-285-city', 'source-ws-t300-285',
     '页注 ↑底本锚面（↑[[全唐詩/卷188#寄全椒山中道士|全唐詩·卷188]]——链在且卷在自证恰一；fetch 恰一行与'
     '63/64 骨架+本体零枚账在生成段）',
     WS_UP),
    ('claim-bg-285-city', 'source-quantangshi-188',
     '卷188 题锚+收录锚对（==[[寄全椒山中道士]]==+{{:寄全椒山中道士}}——回环另一头恰一；骨架 63/64 不对称'
     '断言在生成段；本源本迁移补立——第十九例）',
     V188_ANCHOR),
    ('claim-bg-285-world', 'source-zizhi-tongjian-events',
     '通鑑咸亨三年 邢文偉谏太子面（「典膳丞全椒邢文偉輒減所供膳」+「並上書諫太子」——全椒=本贯恰一；'
     'window 咸亨断言·只立该段纪年；邢文偉 tj5 大词只登账断言在生成段；与诗的寄道士只作坐标对照不坐实'
     '断言；本源 V015 已立——复用零新建）',
     TJ_XW),
    ('claim-bg-285-person', 'source-ws-t300-285',
     '页题面（| title    = 寄全椒山中道士——寄题无主判例硬卡恰一；道士满库本诗道士不名——大词账在生成段；'
     '页源 V018 已立——复用零新建）',
     WS_TITLE),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 96 首·八行律诗 **2/2/2/2**——n=8）；史实句均有逐字引证；'
                 '**三框谱系续枚**：本页框恰三枚（束/采·慰/寄·滿/遍——V112 同形三框页第二例）——剥框取'
                 '三第一枝拆半==存储八行逐字全同断言（照登不裁决）；忽念山中客/煮白石/一瓢酒/荆薪 ws恰一'
                 '余全零诗语零史面断言；**底本回环第六例**：页 ↑卷188 锚入引+fetch 在册恰一行（2140 chars）'
                 '+63/64 骨架（不对称如实登账不猜因）+本体五针全零断言（V109/V111/V112/V113/V114 后第六'
                 '张回环纸）；**补立单源 source-quantangshi-188（第十九例）**——回滚恰删一枚；**全椒一面**：'
                 '通鑑全椒恰一——咸亨三年典膳丞全椒邢文偉減供膳諫太子面入引（window 咸亨·只立该段纪年·'
                 '邢文偉 tj5 登账）——本贯与寄道士坐标对照不坐实；**同句异域判例**：落葉滿空山连写 ws零/'
                 'qts恰一（vol815 秋風落葉滿空山恰一——异卷异诗只登账不校不并）·一瓢 2/2 登账；**寄题无主'
                 '判例**：title 行域空首引入引——道士不名·寄的动作在题里·道士大词 5/116/36/12 只登账·'
                 '何處尋行跡 ws恰一诗自绘；**互指零重开**：V112[V112]/V113[V113]/V110[V110]/V114[V114]；'
                 '署名 PENDING 照登；正文第二引第六十三例零重开；KNOWN 零如实记录第七十一例（audit 反向'
                 '断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'The "Sent to a Daoist in the Hills of Quanjiao" (work-t300-285, Wei Yingwu) background layers (stage-D poem 96; eight-line regulated verse, bgline 2/2/2/2). Dating verdict ninetieth: zero windows for the poem — the remonstrance face carries only its own segment-year, the poem borrows none — zero minting. THREE-FRAME GENEALOGY, SECOND THREE-FRAME PAGE: exactly three collation frames (束/采, 慰/寄, 滿/遍 — same shape as V112, asserted); V018 stored the first branch of each and strip-and-split is byte-identical to all eight stored lines; registered, not adjudicated. THE CIRCLE, SIXTH TIME: the page points up to juan-188, present in the snapshot (one fetch line, 2140 chars) yet a 63/64 transclusion skeleton (asymmetry ledgered as-is) with zero body tokens (five needles asserted); {{:寄全椒山中道士}} points back at the page that points up. One new source enthroned (nineteenth single-source instance); rollback deletes exactly it. QUANJIAO, ONE FACE: the Tongjian mentions the county exactly once (asserted) — in 咸亨 3 Xing Wenwei, "of Quanjiao," remonstrates with the crown prince (window, quoted, only that segment dated — the county\'s historical face is the native-place label of an official; Xing 5 times, ledgered); coordinates side by side, never glued. SAME-LINE-ELSEWHERE PRECEDENT: the running five characters 落葉滿空山 appear on ZERO ws pages (this page carries the framed variant) and exactly once in the whole collection — in juan-815 another poem, another poet, "秋風落葉滿空山" — ledgered, never collated or merged. A TITLE THAT SENDS: the page title line (first-cited) shows the addressee is nameless — the act of sending lives in the title; the word 道士 is everywhere (5/116/36/12, ledgered) yet this Daoist stays unnamed. Cross-pointed, never reopened: V112 [V112], V113 colophon [V113], V110 self-confession [V110], V114 disinformation [V114]. Person node PENDING since V018. Body use-ceiling sixty-third. KNOWN zero honestly recorded (seventy-first instance).'


def build():
    L = []
    A = L.append
    A("""-- V115：《寄全椒山中道士》(work-t300-285·韋應物) 四层背景（阶段 D 第 96 首·三框谱系续枚·回环第六例·寄题无主判例）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V114 已执行
--       （work-t300-285 与其 text-work-t300-285-ws 八行（version_code=ws-raw——V018 立此诗走**页面路**：
--       页源 source-ws-t300-285 已 V018 立（复用——三次复用：POEM/↑锚/题面三面）；
--       claim-t300-285-text 之 KNOWN 句读式「今朝郡齋冷，……何處尋行跡。」在册零重开不碰——
--       本迁移引带框原面不引句读式；
--       source-zizhi-tongjian-events（V015 立——复用咸亨三年邢文偉面）；
--       person-tang-wei-yingwu（V018 立——PENDING 照登零重开）；
--       **V112 传面（稱陶韋云/三衛郎事明皇/嶠爲滁州別駕）在册零重开**（域[V112]——互指不引）；
--       **V113 书志面（集十卷今編詩十卷）在册零重开**（域[V113]——互指不引）；
--       **V110 自白面「若韋應物…史家逸其行事」在册零重开**（域[V110]——互指不引）；
--       **V114 假消息面（朱泚至長安/奉天破矣）在册零重开**（域[V114]——互指不引）；
--       **本迁移补立一枚 source-quantangshi-188（第十九例）**；
--       判例在册句（V018 诸句读式、V093/V097/V111/V112/V113/V114 校记诸面、V101–V114 诸面——只对照不重开）。
--
-- 数据源（可复现）：emit_v115.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/寄全椒山中道士.txt（<poem> 三框面+↑卷188 锚面+title 题面——三面入引）
--   +全唐詩 vol188（题锚/收录锚对——回环另一头+63/64 骨架+本体五针全零断言）
--   +全唐詩 vol815（秋風落葉滿空山恰一——同句异域他诗面只登账不引）
--   +通鑑 tj-202（咸亨三年 邢文偉減供膳諫太子面——window 咸亨断言）
--   +选本 json（第 285 首）+V018 存储面重建（三框剥枝拆半==存储八行）
--   +fetch.log（vol188 在册恰一行——链在凭证）
--   +负证（寄全椒山中道士 ws2/qts2/tj0/hist0·全椒 2/2/1/0·邢文偉 tj5/hist0·落葉滿空山连写 0/1/0/0·
--   忽念山中客/煮白石/一瓢酒/荆薪 ws1 余全零·一瓢 2/2/0/0·道士 5/116/36/12 大词登账）
--   +既有迁移引文域逐句查重——在册零重开、复用源在册前提、新源 id 未立前提全部生成时断言。
--   **系年第九十次判决**：本诗零窗口立年——谏臣面只立该段纪年，诗不借——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（SCENE 三框八行面；CITY ↑锚面+卷188 锚对；
--   WORLD 邢文偉面；PERSON 页题面）+ 4 background_line（八行律诗 **2/2/2/2**：scene→1,2
--   city→3,4 world→5,6 person→7,8，绑 text-work-t300-285-ws 的 8 行）+ **一枚新建 source**
--   （quantangshi-188——第十九例）+ 不碰 poetry_text_line。
-- 不做：**不裁决三框两读**（照登 V018 取第一枝）；**不并同句**（落葉滿空山 与 vol815 他诗不校不并）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下；
--   **不重开 V112/V113/V110/V114 已立面**（互指不引）；**不引 vol815 他诗面**（只登账——引用预算）。
--
-- 诚实边界（这首的边界是「三个动作都留着两个写法，县的史脸是谏臣的本贯，寄的对象从头到尾没有名字」）：
--   * **框不裁决**：束/采、慰/寄、滿/遍——V018 取了第一枝，本迁移照登其选择；不判哪个对；
--   * **骨架不对称不猜因**：63 标题锚/64 收录锚——差一枚是文库收录方式，只登账；
--   * **同句不并**：五字连写撞句不校异同——两诗各归各卷；
--   * **异域不挪**：邢文偉的全椒不是寄道士的注脚；
--   * KNOWN 零如实记录（第七十一例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V114
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 114，不含 115
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-285-%';             -- 空
--   SELECT id FROM poetry_source WHERE id='source-quantangshi-188';     -- 空（本迁移补立）
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-285',
--     'source-zizhi-tongjian-events');                                  -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-285-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-285-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-285';                                  -- 8（2/2/2/2 绑八行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-285-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_citation WHERE claim_id LIKE 'claim-bg-285-%';  -- 5
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-285'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-285';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-285-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V115_rollback.sql（按 id 全枚举删除；**恰删一枚 source（quantangshi-188——本迁移补立）**；
--   ws-t300-285/tongjian-events 系 V018/V015 所立——绝不删；work-t300-285 本体及其 text_line 是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：一枚新建（quantangshi-188——第十九例） ----------')
    NEW_SOURCES = [{
        'id': 'source-quantangshi-188',
        'title': '全唐詩·卷188（維基文庫卷页——快照内为 transclusion 骨架）',
        'author': None,
        'edition': '全唐詩卷一百八十八（维基文库卷页；快照 vol188.txt 2140 chars——63 个==[[标题锚+64 个{{: 收录锚（不对称——只登账不猜因），诗文本体零枚——正文各在独立页上；此卷无卷首小传（韋應物传在 vol186 卷首——见 source-quantangshi-186））',
        'url': 'https://zh.wikisource.org/wiki/全唐詩/卷188',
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
            background_rows(BG, 'work-t300-285',
                            {'bg-285-scene': 'SCENE', 'bg-285-city': 'CITY',
                             'bg-285-world': 'WORLD', 'bg-285-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 三框八行面；CITY ↑锚面+卷188 锚对；WORLD 邢文偉面；PERSON 页题面） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（八行律诗 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-285-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(115, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        115, BG, CLAIMS, ['source-quantangshi-188'],
        ['-- V115 精确回滚：只删 V115 插入的行（id 全枚举）。**恰删一枚 source（quantangshi-188——',
         '-- 本迁移补立之骨架卷页）**；ws-t300-285/tongjian-events 系 V018/V015 所立——绝不删；',
         '-- work-t300-285 本体及其 text_line 是 V018 的行，绝不删。'])


def audit():
    sql = build()
    rb = build_rollback()
    bad = []
    WS_UP = CITATIONS[1][3]
    slices = [WS_POEM, WS_UP, V188_ANCHOR, TJ_XW, WS_TITLE]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：三框八行面入引+句读式零重开
    s_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-285-scene')
    if s_ex.count('{{另|') != 3:
        bad.append('SCENE 引文框数非三（恰三枚账硬卡）')
    for _f in ('{{另|束|采}}', '{{另|慰|寄}}', '{{另|滿|遍}}'):
        if _f not in s_ex:
            bad.append(f'SCENE 三框面缺「{_f}」（三框页第二例硬卡）')
    if '今朝郡齋冷，……何處尋行跡。' in cited:
        bad.append('V018 句读式重开了——本迁移引带框原面不引句读式')
    # CITY：↑锚+骨架锚对入引
    c_exs = [ex for c, s, _, ex in CITATIONS if c == 'claim-bg-285-city']
    if not any('全唐詩/卷188' in e and '全唐詩·卷188]]' in e for e in c_exs):
        bad.append('CITY ↑底本锚面未入引文（链在判例硬卡）')
    if not any('{{:寄全椒山中道士}}' in e for e in c_exs):
        bad.append('CITY 卷188 骨架锚对未入引文（回环第六例硬卡）')
    # WORLD：邢文偉面入引+他诗面零入引+互指面零重开
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-285-world')
    if '典膳丞全椒邢文偉' not in w_ex or '並上書諫太子' not in w_ex:
        bad.append('WORLD 邢文偉面未入引文（全椒一面硬卡）')
    if '秋風落葉滿空山' in cited or '落葉滿空山，古' in cited:
        bad.append('vol815 他诗面入引了——同句异域只登账不校不并')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-285-world')
    if '坐标' not in w_loc or '只立' not in w_loc:
        bad.append('WORLD locator 须含「坐标对照」+「只立该段纪年」声明')
    if '稱陶韋云' in cited or '集十卷，今編詩十卷。' in cited or '史家逸其行事' in cited or '朱泚至長安' in cited:
        bad.append('V112/V113/V110/V114 已立面重开了——互指不引')
    # PERSON：页题面入引
    p_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-285-person')
    if '| title    = 寄全椒山中道士' not in p_ex:
        bad.append('PERSON 页题面未入引文（寄题无主判例硬卡）')
    # 一枚新建 source（正反断言；复用源零删除）
    check_sources(sql, rb, ['source-quantangshi-188'],
                  ('source-ws-t300-285', 'source-zizhi-tongjian-events'), bad)
    # 判例只引不重开
    check_not_reopen(cited, (
        '今朝郡齋冷，……何處尋行跡。',              # V018 285 句读式（本迁移引带框原面）
        '客從東方來，……鬢絲生幾縷。',              # V018/V114 289
        '落帆逗淮鎮，……聽鐘未眠客。',              # V018/V113 290
        '獨憐幽草澗邊生，……野渡無人舟自橫。',      # V018/V112 292
        '鄉心新歲切，……從今又幾年。',              # V018/V111 097
        '終南陰嶺秀，……城中增暮寒。',              # V018/V110 157
        '寥落古行宮，……閑坐說玄宗。',              # V018/V107/V108
        '↑ [[全唐詩/卷115#次北固山下',              # V109 上指锚面
        '↑ [[全唐詩/卷147',                        # V111 上指锚面
        '↑ [[全唐詩/卷193',                        # V112 上指锚面
        '↑ [[全唐詩/卷191',                        # V113 上指锚面
        '↑ [[全唐詩/卷190',                        # V114 上指锚面（本迁移上指 188 不撞）
        '{{:滁州西澗}}',                           # V112 骨架锚
        '{{:新年作 (劉長卿)}}',                    # V111 骨架锚
        '{{:夕次盱眙縣}}',                         # V113 骨架锚
        '{{:長安遇馮著}}',                         # V114 骨架锚
        '有司試此題',                              # V110 注事面
        '史家逸其行事',                            # V110 自白面
        '稱陶韋云',                                # V112 名望面
        '三衛郎事明皇',                            # V112 转身面
        '京兆長安人',                              # V112 传首面
        '嶠爲滁州別駕',                            # V112 貶滁面
        '集十卷，今編詩十卷。',                    # V113 书志面
        '朱泚至長安',                              # V114 假消息面
        '{{另|幽|芳}}',                            # V112 三框面
        '{{另|是|似}}',                            # V111 单框面
        '{{另|逗|透}}',                            # V113 首行框面
        '{{另|何爲來|來何爲}}',                    # V114 整语倒序框面
        '力士，潘州人也',                          # V111 潘州面
        '吳仲孺誣奏',                              # V111 诬奏面
        '盱眙人劉行舉獨據縣不從',                  # V113 拒叛面
        '送馮著受李廣州署爲錄事',                  # V114 名面锚对
        '此乃仕宦之疾徑耳',                        # V047/V054 引尽——对后来关闭
        '{{另|春怨|伊州歌}}',                      # V077
        '曙字文初，',
        '崔顥者，登進士第。',), bad)
    check_shape(BG_LINES, {'bg-285-scene': (1, 2), 'bg-285-city': (3, 4),
                           'bg-285-world': (5, 6), 'bg-285-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-285-ws', 8, bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-285',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '三框谱系续枚',             # SCENE 判例
        '三框页第二例',             # SCENE 判例语
        '恰三枚',                   # SCENE 框账
        '照登不裁决',               # SCENE 边界
        '正文第二引第六十三例',     # SCENE
        '底本回环第六例',           # CITY 判例
        '2140 chars',               # CITY fetch 凭证
        '63/64 骨架',               # CITY 骨架账
        '不对称——如实登账',         # CITY 边界语
        '第六张回环纸',             # CITY 谱系
        '第十九例',                 # CITY 源账
        '全椒一面',                 # WORLD 判例
        '邢文偉輒減所供膳',         # WORLD 入引语
        '谏太子的臣的本贯',         # WORLD 判例语
        '邢文偉通鑑恰五',           # WORLD 大词登账
        '坐实',                     # WORLD（不坐实——防 bold 拆，取短针）
        '同句异域判例',             # WORLD 判例
        '秋風落葉滿空山',           # WORLD 异域他诗面
        '第九十次判决',             # WORLD
        '寄题无主',                 # PERSON 判例
        '寄题面判例',               # PERSON 判例语
        '道士不名',                 # PERSON 判例语
        '道士」大词',               # PERSON 大词登账
        '何處尋行跡',               # PERSON 诗自绘
        'PENDING 照登零重开',       # PERSON
        'KNOWN 零如实记录第七十一例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 115, bad)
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
        print('dry-run: sql', len(sql), 'B, rollback', len(rb), 'B — 引文 5 组逐字过审且全部进引文；'
              '**三框谱系续枚**（框恰三枚——束/采·慰/寄·滿/遍 V112 同形·三框页第二例——剥框拆半==存储八行'
              '逐字全同机器断言+照登不裁决声明）；**底本回环第六例**（↑锚入引+fetch 在册恰一 2140 chars+'
              '63/64 骨架不对称+本体五针全零机器断言——六张回环纸成族）；**补立单源第十九例**（188 骨架'
              '卷页——回滚恰删一枚断言）；**全椒一面**（通鑑全椒恰一断言+咸亨邢文偉面入引 window 咸亨机器'
              '断言+邢文偉 tj5 登账+坐标对照声明入 locator）；**同句异域判例**（落葉滿空山连写 ws0/qts1 '
              '机器断言+vol815 秋風落葉滿空山恰一断言+入引即中止断言——只登账不校不并）；**寄题无主判例**'
              '（title 行域空首引硬卡+道士 5/116/36/12 大词登账+何處尋行跡诗自绘断言）；**互指零重开**'
              '（V112[V112]/V113[V113]/V110[V110]/V114[V114] 机器断言+入 cited 即中止断言）；V018 句读式'
              '零重开断言；负证机器复查七层（题面+县异域+邢文偉恰五+同句连写+诗语零史面+一瓢账+道士大词，'
              '快照变动即中止）；前提全库查重硬卡十一件（285 句读式域[V018]/页源在册/tj 源在册/person 在册/'
              '186 在册池/稱陶韋云 excerpt 域/V113 书志域/V110 自白域/V114 假消息域/V112 貶滁域/bg id 未立）'
              '+八首引句零域断言；八行律诗 **2/2/2/2** 形制断言；零 KNOWN 反向断言；幂等/宽度/主键/版本账本'
              '守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
