#!/usr/bin/env python3
"""阶段 D 第 95 首：生成 V114——《長安遇馮著》(work-t300-289, 韋應物·V018 已立·页面路) 四层背景。

**整语倒序框第一例**：本页校记框恰两枚——「問客{{另|何爲來|來何爲}}」（**整语倒序**两读：
问句三字整体倒序）+「{{另|開|滿}}」（单字）；V018 存储「問客何爲來」「花正開」——剥框取
第一枝拆半==存储八行逐字全同断言（V111 单框/V112 三框/V113 首行框之后的第四框页——此页
框形最富：一枚整语倒序+一枚单字，照登不裁决）。

**底本回环第五例**：页注 ↑[[全唐詩/卷190#長安遇馮著|全唐詩·卷190]]；卷190 在册
（fetch 恰一行 2602 chars）67/69 骨架（不对称——如实断言）+本体五针全零断言；
{{:長安遇馮著}} 指回选本页（V109 115/V111 147/V112 193/V113 191 之后第五张回环纸）。

**馮著名面四卷（人名网络判例）**：馮著三字全库 ws2/qts7/tj0/hist0 断言——qts 四卷题锚：
vol189《送馮著受李廣州署爲錄事》（韋集相邻卷的送别题）、vol190（本页所入卷）、
vol278《秋夜寄馮著作》、vol286《客行贈馮著》（**唯一带正文的名面**——旅行雖別路恰一
断言，只登账不引）；**不坐实同人**：四卷名面各归各卷——引 vol189 锚对一枚（补立第二枚
source-quantangshi-189——**多源补立第四例**：本迁移新建 190+189 两枚，回滚恰删两枚）。

**長安两世（坐标判例）**：诗题写在長安——通鑑建中四年「朱泚至長安，但為城守之計，時遣人
自城外來，周走呼曰：「奉天破矣！」」入引断言（window 建中——長安的史脸是**围城里的假消息**）；
朱泚 tj86/tj-229 内 9 见大词只登账断言；**坐标对照不坐实**：朱泚的長安不是遇故人的注脚。

KNOWN 零如实记录第七十例。多源补立第四例（新建两枚——回滚恰删两枚）。

用法: python3 -I emit_v114.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '長安遇馮著.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V190 = SNAP.qts['vol190.txt']
V189 = SNAP.qts['vol189.txt']
V278 = SNAP.qts['vol278.txt']
V286 = SNAP.qts['vol286.txt']
TJ229 = SNAP.tj['tj-229.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>\n客從東方來', '鬢絲生幾縷。\n</poem>',
                        'ws 选本页 <poem> 八行标点面（双框——锚各恰一）')
WS_UP = slice_between(WS, '↑ [[全唐詩/卷190', '全唐詩·卷190]]',
                      'ws 页注 ↑底本锚面（自证 卷190——链在凭证在生成段）')
V190_ANCHOR = slice_between(V190, '==[[長安遇馮著]]==', '{{:長安遇馮著}}',
                            '卷190 题锚+收录锚对（回环另一头——恰一）')
V189_ANCHOR = slice_between(V189, '==[[送馮著受李廣州署爲錄事]]==', '{{:送馮著受李廣州署爲錄事}}',
                            '卷189 送别题锚对（韋集相邻卷的馮著名面——恰一）')
TJ_ZHU = slice_between(TJ229, '朱泚至長安', '奉天破矣！」',
                       '通鑑建中四年 朱泚長安假消息面（window 建中断言——围城史脸）')

# ---------- V018 存储面重建（八行律诗：双框剥枝断言） ----------
def _stored(work):
    rows = re.findall(rf"SELECT 'text-work-{work}-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
    if len(rows) != 8:
        raise SystemExit(f'V018 {work} 存储面不是八行——存储面账须重估')
    return [c for _, c in sorted(rows, key=lambda x: int(x[0]))]
_st = _stored('t300-289')
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))
if _sel[288]['title'] != '長安遇馮著' or _sel[288]['author'] != '韋應物':
    raise SystemExit('选本 289 题面/作者面变了——本迁移地基须重估')
if [''.join(_st[i:i + 2]) for i in range(0, 8, 2)] != _sel[288]['paragraphs']:
    raise SystemExit('存储两两相连 != 选本 json[288] 四段——存储即选本断言失效')
_wface = re.search(r'<poem>\n(.*?)\n</poem>', WS, re.S).group(1)
if WS.count('{{另|') != 2:
    raise SystemExit('本页校记框恰两枚账变了——双框页地基须重估')
if '問客{{另|何爲來|來何爲}}' not in _wface or '{{另|開|滿}}' not in _wface:
    raise SystemExit('双框面变了（整语倒序框+单字框）——择枝断言须重估')
_strip = re.sub(r'\{\{另\|([^|]+)\|[^}]*\}\}', r'\1', _wface)
_half = [p.strip() for ln in _strip.splitlines() for p in re.split(r'(?<=，)|(?<=。)', ln) if p.strip()]
if _half != _st:
    raise SystemExit('剥框拆半不再与存储八行逐字全同——存储取第一枝断言失效')

# ---------- 回环机器断言（链在且卷在·67/69 骨架本体零枚） ----------
if SNAP.fetch.count('全唐詩/卷190 -> vol190.txt 2602 chars') != 1:
    raise SystemExit('卷190 fetch 在册恰一行账变了——链在凭证失效')
if '卷190: FAILED both name forms' in SNAP.fetch:
    raise SystemExit('卷190 竟有 FAILED 行——链在断言须重估')
if V190.count('==[[') != 67 or V190.count('{{:') != 69:
    raise SystemExit('卷190 骨架锚账（67/69——不对称如实登账）变了——骨架断言须重估')
for _w in ('客從東方來', '衣上灞陵雨', '采山因買斧', '鬢絲生幾縷', '冥冥花正'):
    if V190.count(_w) != 0:
        raise SystemExit(f'卷190 本体针「{_w}」非零——本体零枚断言须重估')
if V190.count('長安遇馮著') != 2:
    raise SystemExit('卷190 長安遇馮著恰两见账变了（题锚+收录锚各一）')

# ---------- 馮著名面四卷（人名网络断言） ----------
if SNAP.fetch.count('全唐詩/卷189 -> vol189.txt 2362 chars') != 1:
    raise SystemExit('卷189 fetch 在册恰一行账变了——补立第二枚凭证失效')
if V189.count('==[[') != 69 or V189.count('{{:') != 69:
    raise SystemExit('卷189 骨架锚账（69/69）变了——名面卷骨架断言须重估')
if V189.count('送馮著受李廣州署爲錄事') != 2:
    raise SystemExit('卷189 送馮著题恰两见账变了（题锚+收录锚各一）')
if V278.count('==[[秋夜寄馮著作]]==') != 1 or V278.count('{{:秋夜寄馮著作}}') != 1:
    raise SystemExit('卷278 寄馮著作锚对（只登账）账变了')
if V286.count('==[[客行贈馮著]]==') != 1 or V286.count('{{:客行贈馮著}}') != 0:
    raise SystemExit('卷286 贈馮著名面带正文（==[[×1/{{:×0）账变了——唯一正文名面断言须重估')
if V286.count('旅行雖別路') != 1:
    raise SystemExit('卷286 贈馮著正文首句恰一账变了——正文名面断言须重估')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
_allws = ''.join(SNAP.ws.values())
# ① 题面词账
if _allws.count('長安遇馮著') != 2 or _allq.count('長安遇馮著') != 2 or _alltj.count('長安遇馮著') != 0 or _hist.count('長安遇馮著') != 0:
    raise SystemExit('「長安遇馮著」词账（ws2/qts2/tj0/hist0）变了——题面账须重估')
# ② 馮著名面账
if _allws.count('馮著') != 2 or _allq.count('馮著') != 7 or _alltj.count('馮著') != 0 or _hist.count('馮著') != 0:
    raise SystemExit('「馮著」词账（ws2/qts7/tj0/hist0）变了——人名网络断言须重估')
# ③ 灞陵异域账
if _allws.count('灞陵') != 1 or _allq.count('灞陵') != 9 or _alltj.count('灞陵') != 0 or _hist.count('灞陵') != 0:
    raise SystemExit('「灞陵」词账（ws1/qts9/tj0/hist0）变了——同词异域断言须重估')
# ④ 诗语零史面
for _w in ('采山因買斧', '鬢絲生幾縷'):
    if _allws.count(_w) != 1 or _allq.count(_w) != 0 or _alltj.count(_w) != 0 or _hist.count(_w) != 0:
        raise SystemExit(f'「{_w}」词账（ws1/全零余）变了——诗语零史面断言须重估')
# ⑤ 建中长安面恰一+大词登账
if _alltj.count('朱泚至長安') != 1 or _hist.count('朱泚至長安') != 0:
    raise SystemExit('「朱泚至長安」通鑑恰一账变了——长安全假消息面地基失效')
if _alltj.count('奉天破矣！」') != 1:
    raise SystemExit('「奉天破矣！」通鑑恰一账变了——假消息面恰一断言须重估')
if _alltj.count('朱泚') != 86 or TJ229.count('朱泚') != 9:
    raise SystemExit('「朱泚」大词账（tj86/229 内 9）变了——只登账断言须重估')

# ---------- 通鉴窗口断言 ----------
window(TJ229, TJ_ZHU, '建中')

# ---------- 前提全库查重 ----------
PREM = Premises(exclude_prefixes=('V114',))

for _premise, _needle, _want, _mode in (
        ('289 存储句读式在册(V018 一引——零重开前提)', '客從東方來，……鬢絲生幾縷。', ['V018'], 'excerpt'),
        ('289 页源已立(V018 页面路立——复用零新建)', 'source-ws-t300-289', None, 'whole'),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None, 'whole'),
        ('署名人物面已立(V018 立 PENDING——照登零重开)', 'person-tang-wei-yingwu', None, 'whole'),
        ('V112 补立源在册(186——复用池在册前提·本迁移不复用)', 'source-quantangshi-186', None, 'whole'),
        ('V112 传面已引(稱陶韋云——零重开互指前提·V112 真引/V113 仅 locator 提及——单行引文行域含两者)', '稱陶韋云', ['V112', 'V113'], 'excerpt'),
        ('V113 书志面已引(集十卷今編十卷——零重开互指前提)', '集十卷，今編詩十卷。', ['V113'], 'whole'),
        ('V110 自白面已引(域[V110]——互指不引前提)', '若韋應物、沈亞之、閻防、祖詠', ['V110'], 'whole'),
        ('本迁移 content id 未立前提', 'bg-289-scene', [], 'whole')):
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        PREM.must_be_first(_premise, _needle)
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 面双框针(域空首引——整语倒序框判例)', '<poem>\n客從東方來'),
        ('ws ↑底本锚针(域空首引——链在凭证)', '↑ [[全唐詩/卷190'),
        ('卷190 题锚针(域空首引——回环另一头)', '==[[長安遇馮著]]=='),
        ('卷190 收录锚针(域空首引——存證)', '{{:長安遇馮著}}'),
        ('卷189 送别题锚针(域空首引——名面网络)', '==[[送馮著受李廣州署爲錄事]]=='),
        ('卷189 收录锚针(域空首引——存證)', '{{:送馮著受李廣州署爲錄事}}'),
        ('通鑑 朱泚至長安针(域空首引——假消息面)', '朱泚至長安'),
        ('通鑑 奉天破矣针(域空首引——存證)', '奉天破矣！」'),
        ('新源 190 id 未立前提', 'source-quantangshi-190'),
        ('新源 189 id 未立前提', 'source-quantangshi-189')):
    PREM.must_be_first(_first, _needle)

# ---------- 四层背景正文 ----------
BG = {
    'bg-289-scene':
        '**整语倒序框第一例**：本页 <poem> 校记框**恰两枚**断言——「問客{{另|何爲來|來何爲}}」是'
        '**整语倒序**两读（问句三字整体倒置——V111 单框/V112 三框/V113 首行框之后第四框页，此页框形'
        '最富）+「{{另|開|滿}}」单字框；V018 存储「問客何爲來」「花正開」——剥框取第一枝后拆半==存储'
        '八行逐字全同断言（照登不裁决——倒序也是读法）；「采山因買斧」「鬢絲生幾縷」ws 恰一/余域全零'
        '断言——诗语零史面；V018 句读式在册零重开不碰——**正文第二引第六十二例**。八行律诗形制 **2/2/2/2**',
    'bg-289-city':
        '**底本回环第五例**：页注自书 ↑[[全唐詩/卷190#長安遇馮著|全唐詩·卷190]] 恰一入引断言；卷190 '
        '在册（fetch 恰一行 2602 chars——链在且卷在）但为 67/69 骨架断言（不对称——如实登账不猜因）+'
        '本体五针（客從東方來/衣上灞陵雨/采山因買斧/鬢絲生幾縷/冥冥花正）全零断言：{{:長安遇馮著}} '
        '指回的就是选本页指上去的那张纸（V109 115/V111 147/V112 193/V113 191 之后**第五张回环纸**——'
        '题锚+收录锚对入引）；**补立双源 source-quantangshi-190+189（多源补立第四例）**——回滚恰删'
        '这两枚，其余复用源零删除断言',
    'bg-289-world':
        '**長安两世（坐标判例）**：诗题写在長安——遇故人于客中。通鑑建中四年「朱泚至長安，但為城守之計，'
        '時遣人自城外來，周走呼曰：「奉天破矣！」」入引断言（window 建中断言·各恰一断言·只立该段纪年——'
        '長安的史脸是**围城里的假消息**）；大词只登账：朱泚 tj86/tj-229 内 9 见断言；**坐标对照不坐实**：'
        '朱泚的長安不是遇故人的注脚——灞陵 ws1/qts9/tj0/hist0 断言（雨中的灞陵只活在诗集里，四域各归'
        '各事不挪不并）。系年第八十九次判决：本诗零窗口立年——假消息面只立该段纪年，诗不借——'
        '**零铸造不变量**',
    'bg-289-person':
        '**馮著名面四卷（人名网络判例）+不坐实同人**：馮著三字全库 ws2/qts7/tj0/hist0 断言——qts 四卷'
        '题锚：vol189《送馮著受李廣州署爲錄事》（**韋集相邻卷的送别题**——锚对恰一入引断言）、vol190'
        '（本诗所入卷）、vol278《秋夜寄馮著作》锚对恰一、vol286《客行贈馮著》**唯一带正文的名面**'
        '（==[[×1/{{:×0+正文首句旅行雖別路恰一断言——只登账不引，引用预算）；**四卷名面各归各卷不坐实'
        '同人**——遇、送、寄、贈四个题目不并成一个人的传记；署名 person-tang-wei-yingwu V018 已立 '
        'PENDING 照登零重开断言；**互指零重开**：V112 传面域[V112]/V113 书志面域[V113]/V110 自白面域'
        '[V110] 各零重开断言。KNOWN 零如实记录第七十例（audit 反向断言）',
}

BG_LINES = {'bg-289-scene': (1, 2), 'bg-289-city': (3, 4),
            'bg-289-world': (5, 6), 'bg-289-person': (7, 8)}
BG_AUDIENCE = {'bg-289-scene': 'PRIMARY', 'bg-289-city': 'JUNIOR',
               'bg-289-world': 'SENIOR', 'bg-289-person': 'JUNIOR'}
BG_TITLES = {
    'bg-289-scene': '眼前：问句本身留着倒序两读',
    'bg-289-city': '这条链：底本已是第五张回环纸',
    'bg-289-world': '这座城：围城里有喊假消息的人',
    'bg-289-person': '这个人：名字在四卷题上，各归各卷',
}
CLAIMS = {
    'claim-bg-289-scene': ('FACT', 'LIKELY',
        '双框择枝：框恰两枚（整语倒序「何爲來/來何爲」+单字「開/滿」）+剥框取第一枝拆半==存储八行逐字'
        '全同断言（照登不裁决——倒序也是读法）；采山因買斧/鬢絲生幾縷 ws恰一余全零诗语断言；V018 句读式'
        '零重开——正文第二引第六十二例；八行律诗 2/2/2/2'),
    'claim-bg-289-city': ('FACT', 'LIKELY',
        '底本回环第五例：页 ↑卷190 锚恰一入引+fetch 在册恰一行+卷190 67/69 骨架（不对称如实登账）+本体'
        '五针全零断言（{{:指回选本页——V109/V111/V112/V113 后第五张）；补立双源 source-quantangshi-190+'
        '189（多源补立第四例）——回滚恰删两枚其余零删除'),
    'claim-bg-289-world': ('FACT', 'LIKELY',
        '長安两世坐标判例：通鑑建中四年朱泚長安假消息面入引（window 建中·只立该段纪年——奉天破矣喊话'
        '恰一）；朱泚 tj86/229 内 9 大词登账；坐标对照不坐实；灞陵 1/9/0/0 异域账；系年第八十九次判决·'
        '零铸造不变量'),
    'claim-bg-289-person': ('FACT', 'LIKELY',
        '馮著名面四卷人名网络判例：馮著 ws2/qts7/tj0/hist0 断言——vol189 送别锚对恰一入引（韋集相邻卷）·'
        'vol278 寄锚恰一·vol286 贈面唯一带正文（==[[×1/{{:×0+旅行雖別路恰一）只登账不引；四卷名面各归'
        '各卷不坐实同人；署名 PENDING 照登；互指零重开（V112[V112]/V113[V113]/V110[V110]）；KNOWN 零'
        '如实记录第七十例'),
}
CITATIONS = [
    ('claim-bg-289-scene', 'source-ws-t300-289',
     '选本页 <poem> 八行标点面（双框——「問客{{另|何爲來|來何爲}}」整语倒序框+「{{另|開|滿}}」单字框——'
     '双框判例硬卡；剥框拆半==存储八行断言在生成段；页源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-289-city', 'source-ws-t300-289',
     '页注 ↑底本锚面（↑[[全唐詩/卷190#長安遇馮著|全唐詩·卷190]]——链在且卷在自证恰一；fetch 恰一行与'
     '67/69 骨架+本体零枚账在生成段）',
     WS_UP),
    ('claim-bg-289-city', 'source-quantangshi-190',
     '卷190 题锚+收录锚对（==[[長安遇馮著]]==+{{:長安遇馮著}}——回环另一头恰一；骨架 67/69 不对称断言'
     '在生成段；本源本迁移补立——多源补立第四例之一）',
     V190_ANCHOR),
    ('claim-bg-289-world', 'source-zizhi-tongjian-events',
     '通鑑建中四年 朱泚長安假消息面（「朱泚至長安」+周走呼「奉天破矣！」——围城史脸恰一；window 建中'
     '断言·只立该段纪年；朱泚 tj86 大词只登账断言在生成段；与诗的遇故人只作坐标对照不坐实断言；本源 '
     'V015 已立——复用零新建）',
     TJ_ZHU),
    ('claim-bg-289-person', 'source-quantangshi-189',
     '卷189 送别题锚对（==[[送馮著受李廣州署爲錄事]]==+收录锚——韋集相邻卷的馮著名面恰一；馮著四卷名面'
     '账（189/190/278/286）断言在生成段；278/286 两面只登账不引——引用预算；本源本迁移补立——多源补立'
     '第四例之二）',
     V189_ANCHOR),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 95 首·八行律诗 **2/2/2/2**——n=8）；史实句均有逐字引证；'
                 '**整语倒序框第一例**：本页框恰两枚（問客{{另|何爲來|來何爲}}——问句三字整体倒置+單字'
                 '框{{另|開|滿}}）——剥框取第一枝拆半==存储八行逐字全同断言（照登不裁决——V111/V112/V113 '
                 '谱系续枚·此页框形最富）；采山因買斧/鬢絲生幾縷 ws恰一余全零诗语零史面断言；**底本回环'
                 '第五例**：页 ↑卷190 锚入引+fetch 在册恰一行（2602 chars）+67/69 骨架（不对称如实登账'
                 '不猜因）+本体五针全零断言（V109/V111/V112/V113 后第五张回环纸）；**补立双源 source-'
                 'quantangshi-190+189（多源补立第四例）**——回滚恰删两枚；**長安两世**：通鑑建中四年朱泚'
                 '長安假消息面入引（window 建中·只立该段纪年·奉天破矣恰一）·朱泚 tj86/229 内 9 大词登账'
                 '——围城史脸与遇故人坐标对照不坐实（灞陵 1/9/0/0 异域账）；系年第八十九次判决·零铸造'
                 '不变量；**馮著名面四卷**：ws2/qts7/tj0/hist0——vol189 送别锚对入引（韋集相邻卷）·vol278 '
                 '寄锚·vol286 唯一带正文名面（旅行雖別路恰一）只登账不引——四卷名面各归各卷不坐实同人；'
                 '**互指零重开**：V112 传面域[V112]/V113 书志面域[V113]/V110 自白面域[V110]；署名 PENDING '
                 '照登；正文第二引第六十二例零重开；KNOWN 零如实记录第七十例（audit 反向断言）；判例关键'
                 '语零入引文。'
                 for k in BG}


DESC_EN = 'The "Meeting Feng Zhu in Changan" (work-t300-289, Wei Yingwu) background layers (stage-D poem 95; eight-line regulated verse, bgline 2/2/2/2). Dating verdict eighty-ninth: zero windows for the poem — the siege face carries only its own segment-year, the poem borrows none — zero minting. FIRST INVERTED-PHRASE FRAME: this page has exactly two collation frames (asserted) — the question itself offered reversed as a whole (何爲來/來何爲) plus one single-character frame (開/滿); V018 stored the first branch of each and strip-and-split is byte-identical to all eight stored lines; registered, not adjudicated: the inversion is a reading too. THE CIRCLE, FIFTH TIME: the page points up to juan-190, present in the snapshot (one fetch line, 2602 chars) yet a 67/69 transclusion skeleton — asymmetry ledgered as-is, cause unguessed — with zero body tokens (five needles asserted); {{:長安遇馮著}} points back at the page that points up. Two new sources enthroned (fourth multi-source instance); rollback deletes exactly both. CHANGAN, TWO WORLDS: in 建中 4 Zhu Ci holds the city and sends men shouting outside the walls that Fengtian has fallen (window, quoted, only that segment dated — the capital\'s historical face is disinformation under siege; Zhu Ci 86 times in the Tongjian, 9 within this scroll, ledgered only); coordinates side by side, never glued; 灞陵 1/9/0/0 stays a poem-word. FENG ZHU, FOUR VOLUMES (name-network precedent): the name appears 2/7/0/0 across four volume title-anchors — a farewell in Wei\'s own adjacent juan-189 (anchor pair quoted), a night-thought in juan-278, and a gift-poem in juan-286 that is the only name-face carrying body text (exactly once, ledgered, not quoted — citation budget); four titles are never merged into one biography. Cross-pointed, never reopened: V112 [V112], V113 colophon [V113], V110 self-confession [V110]. Person node PENDING since V018. Body use-ceiling sixty-second. KNOWN zero honestly recorded (seventieth instance).'


def build():
    L = []
    A = L.append
    A("""-- V114：《長安遇馮著》(work-t300-289·韋應物) 四层背景（阶段 D 第 95 首·整语倒序框第一例·回环第五例·多源补立第四例）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V113 已执行
--       （work-t300-289 与其 text-work-t300-289-ws 八行（version_code=ws-raw——V018 立此诗走**页面路**：
--       页源 source-ws-t300-289 已 V018 立（复用）；
--       claim-t300-289-text 之 KNOWN 句读式「客從東方來，……鬢絲生幾縷。」在册零重开不碰——
--       本迁移引带框原面不引句读式；
--       source-zizhi-tongjian-events（V015 立——复用建中四年假消息面）；
--       person-tang-wei-yingwu（V018 立——PENDING 照登零重开）；
--       **V112 传面（稱陶韋云/三衛郎事明皇）在册零重开**（域[V112]——互指不引）；
--       **V113 书志面（集十卷今編詩十卷）在册零重开**（域[V113]——互指不引）；
--       **V110 自白面「若韋應物…史家逸其行事」在册零重开**（域[V110]——互指不引）；
--       **本迁移补立两枚 source-quantangshi-190+189（多源补立第四例）**；
--       判例在册句（V018 诸句读式、V093/V097/V111/V112/V113 校记诸面、V101–V113 诸面——只对照不重开）。
--
-- 数据源（可复现）：emit_v114.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/長安遇馮著.txt（<poem> 双框面+↑卷190 锚面——两面对入引）
--   +全唐詩 vol190（题锚/收录锚对——回环另一头+67/69 骨架+本体五针全零断言）
--   +全唐詩 vol189（韋集相邻卷送别题锚对——馮著名面补立第二枚）
--   +全唐詩 vol278/vol286（寄/贈两锚——只登账断言；286 唯一带正文名面——不引）
--   +通鑑 tj-229（建中四年 朱泚長安假消息面——window 建中断言）
--   +选本 json（第 289 首）+V018 存储面重建（双框剥枝拆半==存储八行）
--   +fetch.log（vol190/vol189 在册恰一行——链在凭证）
--   +负证（長安遇馮著 ws2/qts2/tj0/hist0·馮著 2/7/0/0·灞陵 1/9/0/0·采山因買斧/鬢絲生幾縷 ws1 余全零·
--   朱泚至長安 tj恰一/hist0·奉天破矣 tj恰一·朱泚 tj86/229 内 9 大词登账）
--   +既有迁移引文域逐句查重——在册零重开、复用源在册前提、新源 id 未立前提全部生成时断言。
--   **系年第八十九次判决**：本诗零窗口立年——假消息面只立该段纪年，诗不借——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（SCENE 双框八行面；CITY ↑锚面+卷190 锚对；
--   WORLD 假消息面；PERSON 卷189 送别锚对）+ 4 background_line（八行律诗 **2/2/2/2**：scene→1,2
--   city→3,4 world→5,6 person→7,8，绑 text-work-t300-289-ws 的 8 行）+ **两枚新建 source**
--   （quantangshi-190+189——多源补立第四例）+ 不碰 poetry_text_line。
-- 不做：**不裁决两读**（何爲來/來何爲、開/滿——照登 V018 取第一枝）；**不坐实四卷同人名**（名面各归
--   各卷）；**不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下；
--   **不重开 V112 传面/V113 书志面/V110 自白面**（互指不引）；**不引 vol286 正文名面**（引用预算——只登账）。
--
-- 诚实边界（这首的边界是「问句本身留着倒序两读，长安的史脸是围城假消息，朋友的名字在四卷题上各归各卷」）：
--   * **框不裁决**：整语倒序也是读法——V018 取了第一枝，本迁移照登其选择；不判哪个对；
--   * **骨架不对称不猜因**：67 标题锚/69 收录锚——差两枚是文库收录方式，只登账；
--   * **名面不并传**：遇/送/寄/贈四题不并成一个人的传记——四卷各归各卷；
--   * **异域不挪**：灞陵四域各归各事——围城不是遇故人的注脚；
--   * KNOWN 零如实记录（第七十例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V113
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 113，不含 114
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-289-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-quantangshi-190','source-quantangshi-189');  -- 空（本迁移补立）
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-289',
--     'source-zizhi-tongjian-events');                                  -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-289-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-289-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-289';                                  -- 8（2/2/2/2 绑八行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-289-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_citation WHERE claim_id LIKE 'claim-bg-289-%';  -- 5
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-289'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-289';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-289-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V114_rollback.sql（按 id 全枚举删除；**恰删两枚 source（quantangshi-190+189——本迁移补立）**；
--   ws-t300-289/tongjian-events 系 V018/V015 所立——绝不删；work-t300-289 本体及其 text_line 是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：两枚新建（quantangshi-190 回环页+189 名面卷——多源补立第四例） ----------')
    NEW_SOURCES = [{
        'id': 'source-quantangshi-190',
        'title': '全唐詩·卷190（維基文庫卷页——快照内为 transclusion 骨架）',
        'author': None,
        'edition': '全唐詩卷一百九十（维基文库卷页；快照 vol190.txt 2602 chars——67 个==[[标题锚+69 个{{: 收录锚（不对称——只登账不猜因），诗文本体零枚——正文各在独立页上；此卷无卷首小传（韋應物传在 vol186 卷首——见 source-quantangshi-186））',
        'url': 'https://zh.wikisource.org/wiki/全唐詩/卷190',
        'rights_note': '御定全唐詩为公有领域古籍；维基文库卷页为整理层（骨架），录入本本身可能需据扫描版校对，核验状态保持 PENDING。',
        'verification_status': 'PENDING',
        'source_kind': 'POETRY_COLLECTION_VOL',
        'reliability': 'MEDIUM'}, {
        'id': 'source-quantangshi-189',
        'title': '全唐詩·卷189（維基文庫卷页——快照内为 transclusion 骨架）',
        'author': None,
        'edition': '全唐詩卷一百八十九（维基文库卷页；快照 vol189.txt 2362 chars——69 个==[[标题锚+69 个{{: 收录锚，诗文本体零枚——正文各在独立页上；本迁移只取其送别题锚对一枚（馮著名面——韋集相邻卷）；此卷出爲滁州刺史题面已见 V112 断言（vol189 同名题只登账））',
        'url': 'https://zh.wikisource.org/wiki/全唐詩/卷189',
        'rights_note': '御定全唐詩为公有领域古籍；维基文库卷页为整理层（骨架），录入本本身可能需据扫描版校对，核验状态保持 PENDING。',
        'verification_status': 'PENDING',
        'source_kind': 'POETRY_COLLECTION_VOL',
        'reliability': 'MEDIUM'}]
    A(guard('poetry_source', ['id', 'title', 'author', 'edition', 'url', 'rights_note',
                              'verification_status', 'source_kind', 'reliability'],
            NEW_SOURCES[:1], 'x.id = t.id'))
    A(guard('poetry_source', ['id', 'title', 'author', 'edition', 'url', 'rights_note',
                              'verification_status', 'source_kind', 'reliability'],
            NEW_SOURCES[1:], 'x.id = t.id'))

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
            background_rows(BG, 'work-t300-289',
                            {'bg-289-scene': 'SCENE', 'bg-289-city': 'CITY',
                             'bg-289-world': 'WORLD', 'bg-289-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 双框八行面；CITY ↑锚面+卷190 锚对；WORLD 假消息面；PERSON 卷189 送别锚对） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（八行律诗 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-289-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(114, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        114, BG, CLAIMS, ['source-quantangshi-190', 'source-quantangshi-189'],
        ['-- V114 精确回滚：只删 V114 插入的行（id 全枚举）。**恰删两枚 source（quantangshi-190+189——',
         '-- 本迁移补立之骨架卷页）**；ws-t300-289/tongjian-events 系 V018/V015 所立——绝不删；',
         '-- work-t300-289 本体及其 text_line 是 V018 的行，绝不删。'])


def audit():
    sql = build()
    rb = build_rollback()
    bad = []
    slices = [WS_POEM, WS_UP, V190_ANCHOR, V189_ANCHOR, TJ_ZHU]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：双框八行面入引+句读式零重开
    s_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-289-scene')
    if '問客{{另|何爲來|來何爲}}' not in s_ex or '{{另|開|滿}}' not in s_ex:
        bad.append('SCENE 双框 <poem> 面未入引文（整语倒序框判例硬卡）')
    if s_ex.count('{{另|') != 2:
        bad.append('SCENE 引文框数非二（恰两枚账硬卡）')
    if '客從東方來，……鬢絲生幾縷。' in cited:
        bad.append('V018 句读式重开了——本迁移引带框原面不引句读式')
    # CITY：↑锚+骨架锚对入引
    c_exs = [ex for c, s, _, ex in CITATIONS if c == 'claim-bg-289-city']
    if not any('全唐詩/卷190' in e and '全唐詩·卷190]]' in e for e in c_exs):
        bad.append('CITY ↑底本锚面未入引文（链在判例硬卡）')
    if not any('{{:長安遇馮著}}' in e for e in c_exs):
        bad.append('CITY 卷190 骨架锚对未入引文（回环第五例硬卡）')
    # WORLD：假消息面入引+大词零入引+V112/V113 面零重开
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-289-world')
    if '朱泚至長安' not in w_ex or '奉天破矣！」' not in w_ex:
        bad.append('WORLD 假消息面未入引文（長安两世硬卡）')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-289-world')
    if '坐标' not in w_loc or '只立' not in w_loc:
        bad.append('WORLD locator 须含「坐标对照」+「只立该段纪年」声明')
    if '稱陶韋云' in cited or '集十卷，今編詩十卷。' in cited or '史家逸其行事' in cited:
        bad.append('V112/V113/V110 已立面重开了——互指不引')
    # PERSON：卷189 送别锚对入引+286 正文零入引
    p_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-289-person')
    if '{{:送馮著受李廣州署爲錄事}}' not in p_ex:
        bad.append('PERSON 卷189 送别锚对未入引文（名面网络硬卡）')
    if '旅行雖別路' in cited:
        bad.append('vol286 正文名面入引了——只登账不引（引用预算）')
    # 两枚新建 source（正反断言；复用源零删除）
    check_sources(sql, rb, ['source-quantangshi-190', 'source-quantangshi-189'],
                  ('source-ws-t300-289', 'source-zizhi-tongjian-events'), bad)
    # 判例只引不重开
    check_not_reopen(cited, (
        '客從東方來，……鬢絲生幾縷。',              # V018 289 句读式（本迁移引带框原面）
        '落帆逗淮鎮，……聽鐘未眠客。',              # V018/V113 290
        '獨憐幽草澗邊生，……野渡無人舟自橫。',      # V018/V112 292
        '鄉心新歲切，……從今又幾年。',              # V018/V111 097
        '終南陰嶺秀，……城中增暮寒。',              # V018/V110 157
        '寥落古行宮，……閑坐說玄宗。',              # V018/V107/V108
        '客路青山外，……歸雁洛陽邊。',              # V018/V109 052
        '↑ [[全唐詩/卷115#次北固山下',              # V109 上指锚面
        '↑ [[全唐詩/卷147',                        # V111 上指锚面
        '↑ [[全唐詩/卷193',                        # V112 上指锚面
        '↑ [[全唐詩/卷191',                        # V113 上指锚面（本迁移上指 190 不撞）
        '{{:滁州西澗}}',                           # V112 骨架锚
        '{{:新年作 (劉長卿)}}',                    # V111 骨架锚
        '{{:夕次盱眙縣}}',                         # V113 骨架锚
        '有司試此題',                              # V110 注事面
        '史家逸其行事',                            # V110 自白面
        '稱陶韋云',                                # V112 名望面
        '三衛郎事明皇',                            # V112 转身面
        '京兆長安人',                              # V112 传首面
        '嶠爲滁州別駕',                            # V112 貶滁面
        '集十卷，今編詩十卷。',                    # V113 书志面
        '{{另|幽|芳}}',                            # V112 三框面
        '{{另|是|似}}',                            # V111 单框面
        '{{另|逗|透}}',                            # V113 首行框面
        '力士，潘州人也',                          # V111 潘州面
        '吳仲孺誣奏',                              # V111 诬奏面
        '盱眙人劉行舉獨據縣不從',                  # V113 拒叛面
        '屯盱眙',                                  # V113 域内登账面
        '此乃仕宦之疾徑耳',                        # V047/V054 引尽——对后来关闭
        '{{另|春怨|伊州歌}}',                      # V077
        '曙字文初，',
        '崔顥者，登進士第。',), bad)
    check_shape(BG_LINES, {'bg-289-scene': (1, 2), 'bg-289-city': (3, 4),
                           'bg-289-world': (5, 6), 'bg-289-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-289-ws', 8, bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-289',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '整语倒序框第一例',        # SCENE 判例
        '恰两枚',                   # SCENE 框账
        '倒序也是读法',             # SCENE 判例语
        '照登不裁决',               # SCENE 边界
        'V113 首行框',              # SCENE 谱系
        '正文第二引第六十二例',     # SCENE
        '底本回环第五例',           # CITY 判例
        '2602 chars',               # CITY fetch 凭证
        '67/69 骨架',               # CITY 骨架账
        '不对称——如实登账',         # CITY 边界语
        '第五张回环纸',             # CITY 谱系
        '多源补立第四例',           # CITY 源账
        '長安两世',                 # WORLD 判例
        '奉天破矣！」',             # WORLD 入引语
        '围城里的假消息',           # WORLD 判例语
        '坐实',                     # WORLD（不坐实——防 bold 拆，取短针）
        '第八十九次判决',           # WORLD
        '朱泚 tj86',                # WORLD 大词登账
        '馮著名面四卷',             # PERSON 判例
        '人名网络判例',             # PERSON 判例语
        '旅行雖別路',               # PERSON 唯一正文名面
        '不坐实同人',               # PERSON 边界语
        'PENDING 照登零重开',       # PERSON
        'KNOWN 零如实记录第七十例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 114, bad)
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
              '**整语倒序框第一例**（框恰两枚+整语倒序「何爲來/來何爲」+單字框——剥框拆半==存储八行逐字'
              '全同机器断言+照登不裁决声明+V111/V112/V113 谱系续枚）；**底本回环第五例**（↑锚入引+fetch '
              '在册恰一 2602 chars+67/69 骨架不对称+本体五针全零机器断言——五张回环纸成族）；**补立双源'
              '多源补立第四例**（190+189 两枚 guard——回滚恰删两枚断言）；**長安两世**（建中假消息面入引 '
              'window 建中恰一断言+朱泚 tj86/229 内 9 大词登账+坐标对照声明入 locator+灞陵 1/9/0/0 异域账）；'
              '**馮著名面四卷**（189/190/278/286 四卷锚账机器断言+286 唯一正文名面恰一不引入引即中止+不坐实'
              '同人声明）；**互指零重开**（V112 域[V112]/V113 书志域[V113]/V110 自白域[V110] 机器断言+入 '
              'cited 即中止断言）；V018 句读式零重开断言；负证机器复查七层（题面+名面+灞陵+诗语零史面+假'
              '消息恰一+大词账+骨架，快照变动即中止）；前提全库查重硬卡九件（289 句读式域[V018]/页源在册/'
              'tj 源在册/person 在册/186 在册池/稱陶韋云域[V112]/集十卷域[V113]/V110 自白域[V110]/bg id '
              '未立）+十首引句零域断言；八行律诗 **2/2/2/2** 形制断言；零 KNOWN 反向断言；幂等/宽度/主键/'
              '版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
