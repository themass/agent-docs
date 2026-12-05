#!/usr/bin/env python3
"""阶段 D 第 97 首：生成 V116——《寄李儋元錫》(work-t300-284, 韋應物·V018 已立·页面路) 四层背景。

**零枚新建源第十三例**：V110 之后首次零新建——四源全复用（V018 页源 + V015 通鑑源 +
**V115 补立的 source-quantangshi-188** + **V114 补立的 source-quantangshi-189**）——
补立源复用第二例（188）+ 第三例（189）：迁移自立源的复用池已成常态；回滚零删源断言。

**底本回环第七例·同卷双锚第一例**：本页与 V115 同指卷188——V115 已引该卷「寄全椒山中道士」
锚对，本迁移引该卷「寄李儋元錫」锚对（==[[寄李儋元錫]]==/{{:寄李儋元錫}} 各恰一断言）——
同一张回环纸上的第二对锚：卷188 在册（fetch 恰一行 2140 chars）63/64 骨架+本体五针全零断言。

**寄题有主（寄题谱系对照判例）**：V115 立「寄题无主」（寄全椒山中道士——道士不名）；本页题面
**两个名字都在题里**——李儋、元錫——且两人在诗集题面上各有名面（李儋 ws2/qts10：贈李儋侍御/
送李儋/寄別李儋/酬李儋；元錫 ws2/qts6：郡中對雨贈元錫兼簡楊凌/送元錫楊凌——引 189《送元錫楊凌》
锚对一枚）；**不坐实同人**：题面名各归各卷，贈/送/寄/酬多题不并成一张友人通讯录——引一枚，
余三面只登账断言。

**流亡九卷（坐标判例）**：邑有流亡愧俸錢——刺史自责句。通鑑流亡恰九卷断言（tj 九卷/史部六见
大词只登账）；贞元二年曲環面「（陳許）流亡復業」入引断言（window 貞元——流亡在史书里是**招抚
复业的政绩面**，在诗里是**俸钱有愧的自责面**——坐标对照不坐实）；西樓 ws1/qts25/tj1/hist1
登账不挪。

KNOWN 零如实记录第七十二例。

用法: python3 -I emit_v116.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '寄李儋元錫.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V188 = SNAP.qts['vol188.txt']
V189 = SNAP.qts['vol189.txt']
V190 = SNAP.qts['vol190.txt']
TJ232 = SNAP.tj['tj-232.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>\n去年花裏逢君別', '西樓望月幾廻圓。\n</poem>',
                        'ws 选本页 <poem> 八行标点面（单框——锚各恰一）')
WS_UP = slice_between(WS, '↑ [[全唐詩/卷188', '全唐詩·卷188]]',
                      'ws 页注 ↑底本锚面（自证 卷188——链在凭证在生成段）')
V188_ANCHOR = slice_between(V188, '==[[寄李儋元錫]]==', '{{:寄李儋元錫}}',
                            '卷188 题锚+收录锚对（同卷双锚第一例——恰一）')
V189_ANCHOR = slice_between(V189, '==[[送元錫楊凌]]==', '{{:送元錫楊凌}}',
                            '卷189 送元錫楊凌锚对（元錫名面——复用 V114 补立源）')
TJ_QH = slice_between(TJ232, '曲環以勤儉率下', '流亡復業',
                      '通鑑貞元二年 曲環陳許流亡復業面（window 貞元断言——招抚政绩面）')

# ---------- V018 存储面重建（八行律诗：单框剥枝断言） ----------
def _stored(work):
    rows = re.findall(rf"SELECT 'text-work-{work}-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
    if len(rows) != 8:
        raise SystemExit(f'V018 {work} 存储面不是八行——存储面账须重估')
    return [c for _, c in sorted(rows, key=lambda x: int(x[0]))]
_st = _stored('t300-284')
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))
if _sel[283]['title'] != '寄李儋元錫' or _sel[283]['author'] != '韋應物':
    raise SystemExit('选本 284 题面/作者面变了——本迁移地基须重估')
if [''.join(_st[i:i + 2]) for i in range(0, 8, 2)] != _sel[283]['paragraphs']:
    raise SystemExit('存储两两相连 != 选本 json[283] 四段——存储即选本断言失效')
_wface = re.search(r'<poem>\n(.*?)\n</poem>', WS, re.S).group(1)
if WS.count('{{另|') != 1:
    raise SystemExit('本页校记框恰一枚账变了——单框页地基须重估')
if '春愁{{另|黯黯|忽忽}}獨成眠' not in _wface:
    raise SystemExit('单框面（黯黯/忽忽）变了——择枝断言须重估')
_strip = re.sub(r'\{\{另\|([^|]+)\|[^}]*\}\}', r'\1', _wface)
_half = [p.strip() for ln in _strip.splitlines() for p in re.split(r'(?<=，)|(?<=。)', ln) if p.strip()]
if _half != _st:
    raise SystemExit('剥框拆半不再与存储八行逐字全同——存储取第一枝断言失效')

# ---------- 回环机器断言（链在且卷在·63/64 骨架本体零枚·同卷双锚） ----------
if SNAP.fetch.count('全唐詩/卷188 -> vol188.txt 2140 chars') != 1:
    raise SystemExit('卷188 fetch 在册恰一行账变了——链在凭证失效')
if '卷188: FAILED both name forms' in SNAP.fetch:
    raise SystemExit('卷188 竟有 FAILED 行——链在断言须重估')
if V188.count('==[[') != 63 or V188.count('{{:') != 64:
    raise SystemExit('卷188 骨架锚账（63/64——与 V115 同账）变了——骨架断言须重估')
for _w in ('去年花裏', '世事茫茫', '愧俸錢', '幾廻圓', '邑有流亡'):
    if V188.count(_w) != 0:
        raise SystemExit(f'卷188 本体针「{_w}」非零——本体零枚断言须重估')
if V188.count('寄李儋元錫') != 2:
    raise SystemExit('卷188 寄李儋元錫恰两见账变了（题锚+收录锚各一）')
if V188.count('==[[寄全椒山中道士]]==') != 1:
    raise SystemExit('卷188 寄全椒山中道士锚（V115 已引对）恰一账变了——同卷双锚断言须重估')

# ---------- 名面网络断言（李儋/元錫各卷题锚——只登账，引一枚） ----------
if V188.count('==[[贈李儋侍御]]==') != 1 or V188.count('{{:贈李儋侍御}}') != 1:
    raise SystemExit('卷188 贈李儋侍御锚对（只登账）账变了')
if V188.count('==[[郡中對雨贈元錫兼簡楊凌]]==') != 1 or V188.count('{{:郡中對雨贈元錫兼簡楊凌}}') != 1:
    raise SystemExit('卷188 贈元錫兼簡楊凌锚对（只登账）账变了')
if V189.count('==[[送李儋]]==') != 1 or V189.count('{{:送李儋}}') != 1:
    raise SystemExit('卷189 送李儋锚对（只登账）账变了')
if V189.count('==[[寄別李儋]]==') != 1:
    raise SystemExit('卷189 寄別李儋题面（只登账）账变了')
if V189.count('==[[送元錫楊凌]]==') != 1 or V189.count('{{:送元錫楊凌}}') != 1:
    raise SystemExit('卷189 送元錫楊凌锚对（入引面）账变了')
if V190.count('==[[酬李儋]]==') != 1 or V190.count('{{:酬李儋}}') != 1:
    raise SystemExit('卷190 酬李儋锚对（只登账）账变了')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
_allws = ''.join(SNAP.ws.values())
# ① 题面词账
if _allws.count('寄李儋元錫') != 2 or _allq.count('寄李儋元錫') != 2 or _alltj.count('寄李儋元錫') != 0 or _hist.count('寄李儋元錫') != 0:
    raise SystemExit('「寄李儋元錫」词账（ws2/qts2/tj0/hist0）变了——题面账须重估')
# ② 名面账
if _allws.count('李儋') != 2 or _allq.count('李儋') != 10 or _alltj.count('李儋') != 0 or _hist.count('李儋') != 0:
    raise SystemExit('「李儋」词账（ws2/qts10/tj0/hist0）变了——名面网络断言须重估')
if _allws.count('元錫') != 2 or _allq.count('元錫') != 6 or _alltj.count('元錫') != 0 or _hist.count('元錫') != 0:
    raise SystemExit('「元錫」词账（ws2/qts6/tj0/hist0）变了——名面网络断言须重估')
if _allws.count('楊凌') != 0 or _allq.count('楊凌') != 4:
    raise SystemExit('「楊凌」词账（ws0/qts4）变了——随行名面断言须重估')
# ③ 流亡大词账
if _allws.count('流亡') != 1 or _allq.count('流亡') != 0 or _alltj.count('流亡') != 9 or _hist.count('流亡') != 6:
    raise SystemExit('「流亡」词账（ws1/qts0/tj9/hist6）变了——九卷大词登账须重估')
if _alltj.count('流亡復業') != 1 or _hist.count('流亡復業') != 0:
    raise SystemExit('「流亡復業」通鑑恰一账变了——复业面地基失效')
if _alltj.count('曲環以勤儉率下') != 1:
    raise SystemExit('「曲環以勤儉率下」通鑑恰一账变了——政绩面恰一断言须重估')
# ④ 诗语零史面
for _w in ('邑有流亡', '世事茫茫', '愧俸錢'):
    if _allws.count(_w) != 1 or _allq.count(_w) != 0 or _alltj.count(_w) != 0 or _hist.count(_w) != 0:
        raise SystemExit(f'「{_w}」词账（ws1/全零余）变了——诗语零史面断言须重估')
if _allws.count('西樓') != 1 or _allq.count('西樓') != 25 or _alltj.count('西樓') != 1 or _hist.count('西樓') != 1:
    raise SystemExit('「西樓」词账（ws1/qts25/tj1/hist1）变了——同词异域断言须重估')
if _allws.count('黯黯') != 2 or _allq.count('黯黯') != 2:
    raise SystemExit('「黯黯」词账（ws2/qts2）变了——框词账须重估')

# ---------- 通鉴窗口断言 ----------
window(TJ232, TJ_QH, '貞元')

# ---------- 前提全库查重 ----------
PREM = Premises(exclude_prefixes=('V116',))

for _premise, _needle, _want, _mode in (
        ('284 存储句读式在册(V018 一引——零重开前提)', '去年花裏逢君別，……西樓望月幾廻圓。', ['V018'], 'excerpt'),
        ('284 页源已立(V018 页面路立——复用零新建)', 'source-ws-t300-284', None, 'whole'),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None, 'whole'),
        ('署名人物面已立(V018 立 PENDING——照登零重开)', 'person-tang-wei-yingwu', None, 'whole'),
        ('复用池 188 已 V115 立(补立源复用第二例前提)', 'source-quantangshi-188', ['V115'], 'whole'),
        ('复用池 189 已 V114 立(补立源复用第三例前提)', 'source-quantangshi-189', ['V114'], 'whole'),
        ('V115 寄全椒锚对已引(域[V115]——同卷双锚互指前提)', '{{:寄全椒山中道士}}', ['V115'], 'whole'),
        ('V115 题面已引(寄题无主——互指不重开前提)', '| title    = 寄全椒山中道士', ['V115'], 'whole'),
        ('V112 传面已引(稱陶韋云——excerpt 域含 V113 locator 提及)', '稱陶韋云', ['V112', 'V113'], 'excerpt'),
        ('V113 书志面已引(集十卷今編十卷——零重开互指前提)', '集十卷，今編詩十卷。', ['V113'], 'whole'),
        ('V110 自白面已引(域[V110]——互指不引前提)', '若韋應物、沈亞之、閻防、祖詠', ['V110'], 'whole'),
        ('V114 假消息面已引(域[V114]——互指不引前提·excerpt 域=真引处·V115 仅头注提及)', '朱泚至長安', ['V114'], 'excerpt'),
        ('本迁移 content id 未立前提', 'bg-284-scene', [], 'whole')):
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        PREM.must_be_first(_premise, _needle)
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 面单框针(域空首引——单框页续枚)', '<poem>\n去年花裏逢君別'),
        ('ws ↑底本锚针 284(域空首引——链在凭证·V115 引的是寄全椒面不撞)', '↑ [[全唐詩/卷188#寄李儋元錫'),
        ('卷188 寄李儋题锚针(域空首引——同卷双锚)', '==[[寄李儋元錫]]=='),
        ('卷188 寄李儋收录锚针(域空首引——存證)', '{{:寄李儋元錫}}'),
        ('卷189 送元錫楊凌锚针(域空首引——名面入引)', '==[[送元錫楊凌]]=='),
        ('卷189 送元錫楊凌收录锚针(域空首引——存證)', '{{:送元錫楊凌}}'),
        ('通鑑 曲環针(域空首引——复业政绩面)', '曲環以勤儉率下'),
        ('通鑑 流亡復業针(域空首引——存證)', '流亡復業')):
    PREM.must_be_first(_first, _needle)

# ---------- 四层背景正文 ----------
BG = {
    'bg-284-scene':
        '**单框谱系续枚**：本页 <poem> 校记框**恰一枚**断言（「春愁{{另|黯黯|忽忽}}獨成眠」两读）；V018 '
        '存储「春愁黯黯獨成眠」——剥框取第一枝后拆半==存储八行逐字全同断言（照登不裁决——V111 单框谱系'
        '续枚；「黯黯」ws2/qts2 框词账断言）；「邑有流亡」「世事茫茫」「愧俸錢」ws 恰一/余域全零断言——'
        '诗语零史面；V018 句读式在册零重开不碰——**正文第二引第六十四例**。八行律诗形制 **2/2/2/2**',
    'bg-284-city':
        '**底本回环第七例·同卷双锚第一例**：页注自书 ↑[[全唐詩/卷188#寄李儋元錫|全唐詩·卷188]] 恰一入引'
        '断言；本页与 V115《寄全椒山中道士》**同指卷188**——该卷已在复用池（V115 补立·恰一域[V115]断言——'
        '**补立源复用第二例**），本迁移复用该纸引第二对锚「==[[寄李儋元錫]]==+{{:寄李儋元錫}}」恰一入引'
        '断言（**同一张回环纸上的双锚——同卷双锚第一例**）；卷188 在册（fetch 恰一行 2140 chars）63/64 '
        '骨架断言+本体五针（去年'
        '花裏/世事茫茫/愧俸錢/幾廻圓/邑有流亡）全零断言；**本迁移零枚新建源（第十三例——V110 之后首次）**：'
        '四源全复用——回滚零删源断言',
    'bg-284-world':
        '**流亡九卷（坐标判例）**：邑有流亡愧俸錢——刺史自责句。通鑑流亡恰九卷断言+史部六见断言（大词'
        '只登账）；貞元二年曲環陳許面「（曲環以勤儉率下……）數年之間，流亡復業」入引断言（window 貞元'
        '断言·各恰一断言·只立该段纪年——流亡在史书里是**招抚复业的政绩面**）；自责面与政绩面**坐标对照'
        '不坐实**：曲環的陈许不是韦应物的邑；「西樓」ws1/qts25/tj1/hist1 断言（楼名满库各归各楼不挪）。'
        '系年第九十一次判决：本诗零窗口立年——复业面只立该段纪年，诗不借——**零铸造不变量**',
    'bg-284-person':
        '**寄题有主（寄题谱系对照判例）+不坐实同人**：V115 立「寄题无主」（道士不名）——本页题面**两个'
        '名字都在题里**：李儋、元錫；名面网络断言：李儋 ws2/qts10/tj0/hist0（vol188 贈李儋侍御锚对·vol189 '
        '送李儋/寄別李儋·vol190 酬李儋锚对——各恰一只登账）；元錫 ws2/qts6/tj0/hist0（vol188 郡中對雨贈'
        '元錫兼簡楊凌·vol189 送元錫楊凌锚对恰一入引——**复用 V114 补立的 source-quantangshi-189**）；'
        '楊凌 ws0/qts4 随行名断言；**贈/送/寄/酬诸题面不并成友人通讯录**——各归各卷不坐实同人（引一枚，'
        '余只登账）；署名 person-tang-wei-yingwu V018 已立 PENDING 照登零重开断言；**互指零重开**：V115 '
        '寄全椒锚对域[V115]/V112 传面域[V112]/V113 书志面域[V113]/V110 自白面域[V110]/V114 假消息面域'
        '[V114] 各零重开断言。KNOWN 零如实记录第七十二例（audit 反向断言）',
}

BG_LINES = {'bg-284-scene': (1, 2), 'bg-284-city': (3, 4),
            'bg-284-world': (5, 6), 'bg-284-person': (7, 8)}
BG_AUDIENCE = {'bg-284-scene': 'PRIMARY', 'bg-284-city': 'JUNIOR',
               'bg-284-world': 'SENIOR', 'bg-284-person': 'JUNIOR'}
BG_TITLES = {
    'bg-284-scene': '眼前：春愁的写法留着两个',
    'bg-284-city': '这条链：同一张回环纸的第二对锚',
    'bg-284-world': '这些年：史书里的流亡是政绩，诗里的流亡是愧',
    'bg-284-person': '这两人：名字都在题里，名面各归各卷',
}
CLAIMS = {
    'claim-bg-284-scene': ('FACT', 'LIKELY',
        '单框择枝：框恰一枚（春愁{{另|黯黯|忽忽}}獨成眠）+剥框取第一枝拆半==存储八行逐字全同断言（照登'
        '不裁决——V111 单框谱系续枚）；邑有流亡/世事茫茫/愧俸錢 ws恰一余全零诗语断言；黯黯 ws2/qts2 框词'
        '账；V018 句读式零重开——正文第二引第六十四例；八行律诗 2/2/2/2'),
    'claim-bg-284-city': ('FACT', 'LIKELY',
        '底本回环第七例·同卷双锚第一例：页 ↑卷188 锚（寄李儋元錫面）恰一入引+复用 V115 补立的 source-'
        'quantangshi-188（域[V115]断言——复用池）+该卷第二对锚（==[[寄李儋元錫]]==/{{:寄李儋元錫}}恰一'
        '入引）+fetch 在册恰一行+63/64 骨架+本体五针全零断言；本迁移零枚新建源（第十三例——V110 后首次）'
        '——回滚零删源'),
    'claim-bg-284-world': ('FACT', 'LIKELY',
        '流亡九卷坐标判例：通鑑流亡恰九卷+史部六见大词登账；貞元二年曲環陳許流亡復業面入引（window 貞元·'
        '只立该段纪年·流亡復業/曲環以勤儉率下各恰一）；政绩面与自责面坐标对照不坐实；西樓 1/25/1/1 异域'
        '登账；系年第九十一次判决·零铸造不变量'),
    'claim-bg-284-person': ('FACT', 'LIKELY',
        '寄题有主对照判例：题面双名在册——李儋 ws2/qts10/tj0/hist0（188/189/190 三面只登账各恰一）·元錫 '
        'ws2/qts6（vol189 送元錫楊凌锚对恰一入引——复用 V114 补立源 189 域[V114]断言）·楊凌 ws0/qts4 随行'
        '名；諸题面不并成友人通讯录不坐实同人；署名 PENDING 照登；互指零重开（V115[V115]/V112[V112]/V113'
        '[V113]/V110[V110]/V114[V114]）；KNOWN 零如实记录第七十二例'),
}
CITATIONS = [
    ('claim-bg-284-scene', 'source-ws-t300-284',
     '选本页 <poem> 八行标点面（单框「春愁{{另|黯黯|忽忽}}獨成眠」——单框续枚硬卡；剥框拆半==存储八行断言'
     '在生成段；页源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-284-city', 'source-ws-t300-284',
     '页注 ↑底本锚面（↑[[全唐詩/卷188#寄李儋元錫|全唐詩·卷188]]——链在且卷在自证恰一；与 V115 寄全椒面'
     '同卷不同锚——同卷双锚第一例；fetch 恰一行与 63/64 骨架+本体零枚账在生成段）',
     WS_UP),
    ('claim-bg-284-city', 'source-quantangshi-188',
     '卷188 题锚+收录锚对（==[[寄李儋元錫]]==+{{:寄李儋元錫}}——同一张回环纸的第二对锚恰一；V115 已引'
     '该卷寄全椒锚对——**补立源复用第二例**；骨架 63/64 断言在生成段）',
     V188_ANCHOR),
    ('claim-bg-284-world', 'source-zizhi-tongjian-events',
     '通鑑貞元二年 曲環陳許流亡復業面（「曲環以勤儉率下」+「數年之間，流亡復業」——招抚政绩面恰一；'
     'window 貞元断言·只立该段纪年；流亡 tj9/hist6 大词只登账断言在生成段；与诗的邑有流亡自责只作坐标'
     '对照不坐实断言；本源 V015 已立——复用零新建）',
     TJ_QH),
    ('claim-bg-284-person', 'source-quantangshi-189',
     '卷189 送元錫楊凌锚对（==[[送元錫楊凌]]==+收录锚——元錫名面恰一入引；**本源 V114 补立——补立源复用'
     '第三例**；李儋三面/元錫 188 面只登账不引断言在生成段——不坐实同人）',
     V189_ANCHOR),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 97 首·八行律诗 **2/2/2/2**——n=8）；史实句均有逐字引证；'
                 '**单框谱系续枚**：本页框恰一枚（春愁{{另|黯黯|忽忽}}獨成眠）——剥框取第一枝拆半==存储'
                 '八行逐字全同断言（照登不裁决）；邑有流亡/世事茫茫/愧俸錢 ws恰一余全零诗语零史面断言；'
                 '**底本回环第七例·同卷双锚第一例**：与 V115 同指卷188（该卷 V115 补立已在复用池·域[V115]）'
                 '——本页引该纸第二对锚恰一入引+fetch 在册恰一行（2140 chars）+63/64 骨架+本体五针全零断言；'
                 '**零枚新建源第十三例（V110 后首次）**：四源全复用（V018 页源/V015 通鑑/V115 立 188/V114 '
                 '立 189——补立源复用第二例+第三例）——回滚零删源断言；**流亡九卷**：通鑑流亡恰九卷+史部六'
                 '见大词登账·貞元二年曲環陳許流亡復業面入引（window 貞元·只立该段纪年）——政绩面与自责面'
                 '坐标对照不坐实（西樓 1/25/1/1 登账不挪）；系年第九十一次判决·零铸造不变量；**寄题有主'
                 '对照判例**：题面双名（V115 寄题无主的对照面）——李儋 2/10/0/0·元錫 2/6/0/0（vol189 送'
                 '元錫楊凌锚对入引——复用 189）·楊凌 0/4 随行名·贈/送/寄/酬诸题面不并成友人通讯录不坐实'
                 '同人；**互指零重开**：V115 寄全椒锚对域[V115]/V112 传面域[V112]/V113 书志面域[V113]/'
                 'V110 自白面域[V110]/V114 假消息面域[V114]；署名 PENDING 照登；正文第二引第六十四例零重开；'
                 'KNOWN 零如实记录第七十二例（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'The "Sent to Li Dan and Yuan Xi" (work-t300-284, Wei Yingwu) background layers (stage-D poem 97; eight-line regulated verse, bgline 2/2/2/2). Dating verdict ninety-first: zero windows for the poem — the repopulation face carries only its own segment-year, the poem borrows none — zero minting. ZERO NEW SOURCES, THIRTEENTH TIME (first since V110): all four sources reused — V018\'s page source, V015\'s Tongjian, juan-188 enthroned by V115 and juan-189 enthroned by V114 (second and third reuse of migration-enthroned sources); the reuse pool is now routine; rollback deletes zero sources. THE CIRCLE, SEVENTH TIME — FIRST DOUBLE ANCHOR ON ONE PAGE: this poem points up to the very same juan-188 sheet V115 already reuses; here the second anchor pair on that sheet (==[[寄李儋元錫]]== / {{:寄李儋元錫}}, exactly once, asserted), on the same 63/64 transclusion skeleton with zero body tokens (five needles asserted). SINGLE-FRAME LINEAGE: one collation frame (春愁{{另|黯黯|忽忽}}獨成眠 — asserted); V018 stored the first branch and strip-and-split is byte-identical to all eight stored lines; registered, not adjudicated. LIUWANG ACROSS NINE SCROLLS: the Tongjian speaks of displaced people in nine scrolls and the histories six times (ledgered); in 貞元 2 Qu Huan governs Chen-Xu frugally and within years 流亡復業 (window, quoted, only that segment dated — in the histories flight-and-return is a governance score; in the poem the same word is a magistrate\'s shame: 邑有流亡愧俸錢) — coordinates side by side, never glued; 西樓 1/25/1/1 stays put. A SENDING-TITLE WITH ADDRESSEES (contrast with V115\'s addressee-less sending): both names sit in the title, and each carries faces on other volume title-anchors (李儋 2/10/0/0; 元錫 2/6/0/0 — one pair quoted from juan-189, the rest ledgered; 楊凌 0/4 trailing name); gift/farewell/sending/reply titles are never merged into one friends\' directory. Cross-pointed, never reopened: V115 [V115], V112 [V112], V113 [V113], V110 [V110], V114 [V114]. Person node PENDING since V018. Body use-ceiling sixty-fourth. KNOWN zero honestly recorded (seventy-second instance).'


def build():
    L = []
    A = L.append
    A("""-- V116：《寄李儋元錫》(work-t300-284·韋應物) 四层背景（阶段 D 第 97 首·零枚新建源第十三例·回环第七例同卷双锚·寄题有主对照判例）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V115 已执行
--       （work-t300-284 与其 text-work-t300-284-ws 八行（version_code=ws-raw——V018 立此诗走**页面路**：
--       页源 source-ws-t300-284 已 V018 立（复用——两面复用：POEM/↑锚）；
--       claim-t300-284-text 之 KNOWN 句读式「去年花裏逢君別，……西樓望月幾廻圓。」在册零重开不碰——
--       本迁移引带框原面不引句读式；
--       source-zizhi-tongjian-events（V015 立——复用貞元二年曲環面）；
--       **source-quantangshi-188（V115 补立——本迁移复用：补立源复用第二例——回滚绝不删）**；
--       **source-quantangshi-189（V114 补立——本迁移复用：补立源复用第三例——回滚绝不删）**；
--       person-tang-wei-yingwu（V018 立——PENDING 照登零重开）；
--       **V115 寄全椒锚对/题面在册零重开**（域[V115]——同卷双锚互指不引）；
--       **V112 传面/V113 书志面/V110 自白面/V114 假消息面在册零重开**（各域——互指不引）；
--       **本迁移零枚新建 source（第十三例——V110 之后首次——回滚零删源）**；
--       判例在册句（V018 诸句读式、V093/V097/V111/V112/V113/V114/V115 校记诸面、V101–V115 诸面——只对照不重开）。
--
-- 数据源（可复现）：emit_v116.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/寄李儋元錫.txt（<poem> 单框面+↑卷188 锚面——两面对入引）
--   +全唐詩 vol188（寄李儋元錫锚对——同卷双锚第一例+63/64 骨架+本体五针全零断言；
--    寄全椒锚对恰一只作互指断言不重开；贈李儋侍御/郡中對雨贈元錫兼簡楊凌锚对只登账）
--   +全唐詩 vol189（送元錫楊凌锚对入引——复用 V114 补立源；送李儋/寄別李儋只登账）
--   +全唐詩 vol190（酬李儋锚对只登账）
--   +通鑑 tj-232（貞元二年 曲環陳許流亡復業面——window 貞元断言）
--   +选本 json（第 284 首）+V018 存储面重建（单框剥枝拆半==存储八行）
--   +fetch.log（vol188/vol189 在册恰一行——链在凭证）
--   +负证（寄李儋元錫 ws2/qts2/tj0/hist0·李儋 2/10/0/0·元錫 2/6/0/0·楊凌 0/4/0/0·流亡 1/0/9/6·
--   流亡復業 tj恰一/hist0·曲環以勤儉率下 tj恰一·邑有流亡/世事茫茫/愧俸錢 ws1 余全零·
--   西樓 1/25/1/1·黯黯 ws2/qts2）
--   +既有迁移引文域逐句查重——在册零重开、复用源在册前提（含 V115/V114 补立源）、零新建断言全部生成时断言。
--   **系年第九十一次判决**：本诗零窗口立年——复业面只立该段纪年，诗不借——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（SCENE 单框八行面；CITY ↑锚面+卷188 第二对锚；
--   WORLD 复业面；PERSON 卷189 送元錫楊凌锚对[复用 189]）+ 4 background_line（八行律诗 **2/2/2/2**：
--   scene→1,2 city→3,4 world→5,6 person→7,8，绑 text-work-t300-284-ws 的 8 行）+ **零枚新建 source**
--   （第十三例——回滚零删源）+ 不碰 poetry_text_line。
-- 不做：**不裁决黯黯/忽忽**（照登 V018 取第一枝）；**不并友人通讯录**（贈/送/寄/酬题面各归各卷）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下；
--   **不重开 V115 寄全椒锚对/题面**（同卷双锚互指不引）；**不重开 V112/V113/V110/V114 已立面**（互指不引）；
--   **不新建任何 source**（四源全复用——回滚零删源）。
--
-- 诚实边界（这首的边界是「流亡在史书里是政绩在诗里是愧，寄题里两个名字都在而他们的名面各归各卷」）：
--   * **框不裁决**：黯黯/忽忽——V018 取了第一枝，本迁移照登其选择；不判哪个对；
--   * **骨架不对称不猜因**：63 标题锚/64 收录锚——差一枚是文库收录方式，只登账；
--   * **名面不并传**：贈/送/寄/酬诸题不并成一张友人通讯录——不坐实同人；
--   * **异域不挪**：流亡九卷各归各年——曲環的陈许不是韦应物的邑；西樓满库各归各楼；
--   * KNOWN 零如实记录（第七十二例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V115
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 115，不含 116
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-284-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-284',
--     'source-zizhi-tongjian-events','source-quantangshi-188','source-quantangshi-189');  -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-284-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-284-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-284';                                  -- 8（2/2/2/2 绑八行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-284-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_citation WHERE claim_id LIKE 'claim-bg-284-%';  -- 5
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-284'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-284';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-284-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V116_rollback.sql（按 id 全枚举删除；**零删 source（本迁移零新建——四复用源
--   ws-t300-284/tongjian-events/quantangshi-188/quantangshi-189 系 V018/V015/V115/V114 所立——绝不删）**；
--   work-t300-284 本体及其 text_line 是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：零枚新建（第十三例——四源全复用：V018 页源/V015 通鑑/V115 立 188/V114 立 189） ----------')

    A('-- ---------- 1. BACKGROUND content identities ----------')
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
            background_rows(BG, 'work-t300-284',
                            {'bg-284-scene': 'SCENE', 'bg-284-city': 'CITY',
                             'bg-284-world': 'WORLD', 'bg-284-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 单框八行面；CITY ↑锚面+卷188 第二对锚；WORLD 复业面；PERSON 卷189 锚对[复用 189]） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（八行律诗 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-284-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(116, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        116, BG, CLAIMS, [],
        ['-- V116 精确回滚：只删 V116 插入的行（id 全枚举）。**零删 source——本迁移零新建**；四复用源',
         '-- ws-t300-284/tongjian-events/quantangshi-188（V115 立）/quantangshi-189（V114 立）——绝不删；',
         '-- work-t300-284 本体及其 text_line 是 V018 的行，绝不删。'])


def audit():
    sql = build()
    rb = build_rollback()
    bad = []
    slices = [WS_POEM, WS_UP, V188_ANCHOR, TJ_QH, V189_ANCHOR]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：单框八行面入引+句读式零重开
    s_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-284-scene')
    if '春愁{{另|黯黯|忽忽}}獨成眠' not in s_ex:
        bad.append('SCENE 单框面未入引文（单框续枚硬卡）')
    if s_ex.count('{{另|') != 1:
        bad.append('SCENE 引文框数非一（恰一枚账硬卡）')
    if '去年花裏逢君別，……西樓望月幾廻圓。' in cited:
        bad.append('V018 句读式重开了——本迁移引带框原面不引句读式')
    # CITY：↑锚+188 第二对锚入引+寄全椒锚对零重开
    c_exs = [ex for c, s, _, ex in CITATIONS if c == 'claim-bg-284-city']
    if not any('全唐詩/卷188' in e and '全唐詩·卷188]]' in e for e in c_exs):
        bad.append('CITY ↑底本锚面未入引文（链在判例硬卡）')
    if not any('{{:寄李儋元錫}}' in e for e in c_exs):
        bad.append('CITY 卷188 第二对锚未入引文（同卷双锚第一例硬卡）')
    if '{{:寄全椒山中道士}}' in cited:
        bad.append('V115 寄全椒锚对重开了——同卷双锚互指不引')
    # WORLD：复业面入引+自责句零入引史源
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-284-world')
    if '曲環以勤儉率下' not in w_ex or '流亡復業' not in w_ex:
        bad.append('WORLD 复业面未入引文（流亡九卷硬卡）')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-284-world')
    if '坐标' not in w_loc or '只立' not in w_loc:
        bad.append('WORLD locator 须含「坐标对照」+「只立该段纪年」声明')
    if '稱陶韋云' in cited or '集十卷，今編詩十卷。' in cited or '史家逸其行事' in cited or '朱泚至長安' in cited:
        bad.append('V112/V113/V110/V114 已立面重开了——互指不引')
    # PERSON：189 锚对入引+寄全椒题面零重开
    p_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-284-person')
    if '{{:送元錫楊凌}}' not in p_ex:
        bad.append('PERSON 卷189 送元錫楊凌锚对未入引文（名面网络硬卡）')
    if '| title    = 寄全椒山中道士' in cited:
        bad.append('V115 题面重开了——互指不引')
    # 零新建 source（正反断言；复用源零删除）
    check_sources(sql, rb, [],
                  ('source-ws-t300-284', 'source-zizhi-tongjian-events',
                   'source-quantangshi-188', 'source-quantangshi-189'), bad)
    # 判例只引不重开
    check_not_reopen(cited, (
        '去年花裏逢君別，……西樓望月幾廻圓。',      # V018 284 句读式（本迁移引带框原面）
        '今朝郡齋冷，……何處尋行跡。',              # V018/V115 285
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
        '↑ [[全唐詩/卷190',                        # V114 上指锚面
        '↑ [[全唐詩/卷188#寄全椒山中道士',          # V115 上指锚面（本迁移上指 188#寄李儋面不撞——但裸「↑ [[全唐詩/卷188」不卡：同页前缀必然入引）
        '{{:滁州西澗}}',                           # V112 骨架锚
        '{{:新年作 (劉長卿)}}',                    # V111 骨架锚
        '{{:夕次盱眙縣}}',                         # V113 骨架锚
        '{{:長安遇馮著}}',                         # V114 骨架锚
        '{{:寄全椒山中道士}}',                     # V115 骨架锚（同卷双锚——本迁移引的是 188 第二对）
        '{{:送馮著受李廣州署爲錄事}}',             # V114 名面锚对
        '有司試此題',                              # V110 注事面
        '史家逸其行事',                            # V110 自白面
        '稱陶韋云',                                # V112 名望面
        '三衛郎事明皇',                            # V112 转身面
        '京兆長安人',                              # V112 传首面
        '嶠爲滁州別駕',                            # V112 貶滁面
        '集十卷，今編詩十卷。',                    # V113 书志面
        '朱泚至長安',                              # V114 假消息面
        '典膳丞全椒邢文偉',                        # V115 全椒面
        '秋風落葉滿空山',                          # V115 同句异域面
        '{{另|幽|芳}}',                            # V112 三框面
        '{{另|是|似}}',                            # V111 单框面
        '{{另|逗|透}}',                            # V113 首行框面
        '{{另|何爲來|來何爲}}',                    # V114 整语倒序框面
        '{{另|束|采}}',                            # V115 三框面一
        '{{另|慰|寄}}',                            # V115 三框面二
        '{{另|滿|遍}}',                            # V115 三框面三
        '力士，潘州人也',                          # V111 潘州面
        '吳仲孺誣奏',                              # V111 诬奏面
        '盱眙人劉行舉獨據縣不從',                  # V113 拒叛面
        '| title    = 寄全椒山中道士',             # V115 题面
        '此乃仕宦之疾徑耳',                        # V047/V054 引尽——对后来关闭
        '{{另|春怨|伊州歌}}',                      # V077
        '曙字文初，',
        '崔顥者，登進士第。',), bad)
    check_shape(BG_LINES, {'bg-284-scene': (1, 2), 'bg-284-city': (3, 4),
                           'bg-284-world': (5, 6), 'bg-284-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-284-ws', 8, bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-284',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '单框谱系续枚',             # SCENE 判例
        '恰一枚',                   # SCENE 框账
        '照登不裁决',               # SCENE 边界
        'V111 单框谱系',            # SCENE 谱系
        '正文第二引第六十四例',     # SCENE
        '底本回环第七例',           # CITY 判例
        '同卷双锚第一例',           # CITY 判例语
        '2140 chars',               # CITY fetch 凭证
        '63/64 骨架',               # CITY 骨架账
        '零枚新建源（第十三例',     # CITY 源账
        'V110 之后首次',            # CITY 源账语
        '回滚零删源',               # CITY 边界语
        '流亡九卷',                 # WORLD 判例
        '流亡復業',                 # WORLD 入引语
        '招抚复业的政绩面',         # WORLD 判例语
        '坐实',                     # WORLD（不坐实——防 bold 拆，取短针）
        '第九十一次判决',           # WORLD
        '寄题有主',                 # PERSON 判例
        '寄题谱系对照判例',         # PERSON 判例语
        'V115 立「寄题无主」',      # PERSON 对照
        '补立源复用第二例',         # CITY 判例语（正文可见——CITY 层）
        '不坐实同人',               # PERSON 边界语
        'PENDING 照登零重开',       # PERSON
        'KNOWN 零如实记录第七十二例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 116, bad)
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
              '**零枚新建源第十三例（V110 后首次）**（四源全复用——V018 页源/V015 通鑑/V115 立 188/V114 立 '
              '189——补立源复用第二+第三例——回滚零删源机器断言 check_sources 空表）；**底本回环第七例·同卷'
              '双锚第一例**（188 域[V115]前提+该纸第二对锚入引硬卡+寄全椒锚对入引即中止+63/64 骨架与 V115 '
              '同账机器断言）；**单框谱系续枚**（框恰一枚+剥框拆半==存储八行逐字全同+照登不裁决声明）；'
              '**流亡九卷**（tj9/hist6 大词登账+貞元曲環面入引 window 贞元机器断言+各恰一断言+坐标对照声明'
              '入 locator+西樓 1/25/1/1 异域账）；**寄题有主对照判例**（V115 寄题无主对照·李儋 2/10/0/0 元錫 '
              '2/6/0/0 楊凌 0/4 机器断言+188/189/190 名面锚各恰一只登账断言+189 锚对入引硬卡+不坐实同人'
              '声明）；**互指零重开**（V115[V115]/V112[V112]/V113[V113]/V110[V110]/V114[V114] 机器断言+入 '
              'cited 即中止断言）；V018 句读式零重开断言；负证机器复查七层（题面+双名账+随行名+流亡大词+政绩'
              '面恰一+诗语零史面+西樓/黯黯账，快照变动即中止）；前提全库查重硬卡十三件（284 句读式域[V018]/'
              '页源在册/tj 源在册/person 在册/188 域[V115]/189 域[V114]/寄全椒锚域[V115]/寄全椒题面域[V112'
              '–V113]/稱陶韋云 excerpt 域/V113 书志域/V110 自白域/V114 假消息域/bg id 未立）+八首引句零域'
              '断言；八行律诗 **2/2/2/2** 形制断言；零 KNOWN 反向断言；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
