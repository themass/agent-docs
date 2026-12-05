#!/usr/bin/env python3
"""阶段 D 第 99 首：生成 V118——《谷口書齋寄楊補闕》(work-t300-274, 錢起·V018 已立·页面路) 四层背景。

**零校记框页断言（V105 零标先例对照）**：本页 <poem> 全篇**零校记框**（{{另|}} 恰零枚断言）——
拆行==存储八行逐字全同（无枝可择——与 V112-V117 择枝谱系成反面）；页注带 {{Textquality|75%}}
质量标记面（ws 快照 162 页有此标记——只登账）。

**底本回环第九例**：页注 ↑[[全唐詩/卷239…]]——此页是卷237；卷237 在册（fetch 恰一行 4692 chars）
+骨架 **139/140** 断言（差 1 枚——近对称，与 V117 卷239 的 109/207 差 98 枚成**同谱两极**）+本体
四针全零；{{:谷口書齋寄楊補闕}} 指回选本页。

**谷口地理词对影（坐标判例）**：詩题有「谷口」——旧唐書賀知章传「是歳，玄宗封東嶽，有詔應行從
群臣，並留於谷口，上獨與宰臣及外壇行事官登於嶽上齋宮之所」入引断言（复用 V016 立的
source-jiutangshu-wenyuan；旧史里「谷口」是**封禅时留从官的禁隔之地**）；诗里的谷口是山斋，
史里的谷口是泰山下——词同地异**坐标对照不坐实**；传面自带「是歳」回指（贺传之十三年），
**那是贺知章的年，不借给诗**——系年第九十三次判决零窗口；谷口 2/18/3/4·補闕 2/57/45/37 登账。

**补立源复用第四例**：vol239「==[[山中酬楊補闕见过]]==」锚对入引——source-quantangshi-239 系
**V117 所立**（whole 域[V117]断言；V113 186/V116 188·189 之后第四例）；楊補闕名面网络三卷三诗
（vol140 聽彈風入松闋/vol237 谷口書齋/vol239 山中酬——三处名面对照不坐实同人）；xts-203 李端轶事
面「錢起曰：『素爲之，請賦起姓。』」（复用 V016 文艺传源·全 hist 恰一断言——钱起在史书里开口
说话的一例，附传面 V117 已引零重开）。

KNOWN 零如实记录第七十四例。单源补立第二十一例（新建一枚——回滚恰删一枚）。

用法: python3 -I emit_v118.py --out-sql <path> --out-rollback <path> [--dry-run]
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
    need, rollback_sql, slice_between, sql_s, version_row)

LEDGER = pathlib.Path(HERE.parent / 'corpus' / 'snapshot-ledger-2026-12-03.json')
_e = json.loads(LEDGER.read_text(encoding='utf-8'))['expect']
SNAP = Snap(expect_ws=_e['ws'], expect_qts=_e['qts'], expect_tj=_e['tj'])   # 320/118/75——12-03 新账
PAGE = '谷口書齋寄楊補闕.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V237 = SNAP.qts['vol237.txt']
V239 = SNAP.qts['vol239.txt']
JTS190 = SNAP.hist['jts-卷190中.txt']
XTS203 = SNAP.hist['xts-卷203.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>\n泉壑帶茅茨', '昨與故人期。',
                        'ws 选本页 <poem> 八行零框面（锚各恰一）')
WS_UP = slice_between(WS, '↑ [[全唐詩/卷237', '全唐詩·卷237]]',
                      'ws 页注 ↑底本锚面（自证 卷237——链在凭证在生成段）')
V237_ANCHOR = slice_between(V237, '==[[谷口書齋寄楊補闕]]==', '{{:谷口書齋寄楊補闕}}',
                            '卷237 题锚+收录锚对（回环另一头——恰一）')
JTS_VALLEY = slice_between(JTS190, '是歳，玄宗封東嶽', '登於嶽上齋宮之所。',
                           '旧唐書賀知章传 封東嶽留從官於谷口面（复用 V016 文苑传源）')
XTS_ANECDOTE = slice_between(XTS203, '曖嘗進官，大集客', '主賜帛百。',
                             'xts-203 李端轶事 錢起曰面（复用 V016 文艺传源——附传面 V117 已引零重开）')
V239_YANG = slice_between(V239, '==[[山中酬楊補闕見過]]==', '{{:山中酬楊補闕見過}}',
                          '卷239 山中酬楊補闕見過 锚对（补立源复用第四例——239 系 V117 所立）')

# ---------- V018 存储面重建（五律八行：零框断言） ----------
def _stored(work):
    rows = re.findall(rf"SELECT 'text-work-{work}-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
    if len(rows) != 8:
        raise SystemExit(f'V018 {work} 存储面不是八行——存储面账须重估')
    return [c for _, c in sorted(rows, key=lambda x: int(x[0]))]
_st = _stored('t300-274')
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))
if _sel[273]['title'] != '谷口書齋寄楊補闕' or _sel[273]['author'] != '錢起':
    raise SystemExit('选本 274 题面/作者面变了——本迁移地基须重估')
if [''.join(_st[i:i + 2]) for i in range(0, 8, 2)] != _sel[273]['paragraphs']:
    raise SystemExit('存储两两相连 != 选本 json[273] 四段——存储即选本断言失效')
_wface = re.search(r'<poem>\n(.*?)\n</poem>', WS, re.S).group(1)
if WS.count('{{另|') != 0:
    raise SystemExit('本页校记框零枚账变了——零框页地基须重估')
if WS.count('{{*|') != 0:
    raise SystemExit('本页一作注零枚账变了——零框页地基须重估')
_half = [p.strip() for ln in _wface.splitlines() for p in re.split(r'(?<=，)|(?<=。)', ln) if p.strip()]
if _half != _st:
    raise SystemExit('拆行不再与存储八行逐字全同——零框直取断言失效')

# ---------- 回环机器断言（链在且卷在·139/140 近对称·本体零枚） ----------
if SNAP.fetch.count('全唐詩/卷237 -> vol237.txt 4692 chars') != 1:
    raise SystemExit('卷237 fetch 在册恰一行账变了——链在凭证失效')
if '卷237: FAILED both name forms' in SNAP.fetch:
    raise SystemExit('卷237 竟有 FAILED 行——链在断言须重估')
if V237.count('==[[') != 139 or V237.count('{{:') != 140:
    raise SystemExit('卷237 骨架锚账（139/140——差 1 枚近对称）变了——骨架断言须重估')
for _w in ('泉壑帶茅茨', '竹憐新雨後', '閑鷺棲常早', '昨與故人期'):
    if V237.count(_w) != 0:
        raise SystemExit(f'卷237 本体针「{_w}」非零——本体零枚断言须重估')
if V237.count('谷口書齋寄楊補闕') != 2:
    raise SystemExit('卷237 谷口書齋寄楊補闕恰两见账变了（题锚+收录锚各一）')

# ---------- 旧史封禅面机器断言（词同地异对影） ----------
if JTS190.count('是歳，玄宗封東嶽') != 1:
    raise SystemExit('jts-190中 封東嶽针恰一账变了——谷口对影判例须重估')
if JTS190.count('並留於谷口') != 1:
    raise SystemExit('jts-190中 留從官於谷口针恰一账变了——禁隔地面断言须重估')
_allhist = ''.join(SNAP.hist.values())
if _allhist.count('並留於谷口') != 1:
    raise SystemExit('「並留於谷口」全 hist 恰一账变了——孤面对照须重估')
if XTS203.count('錢起曰') != 1 or XTS203.count('素爲之，請賦起姓。') != 1:
    raise SystemExit('xts-203 李端轶事面恰一账变了——开口说话面断言须重估')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_allws = ''.join(SNAP.ws.values())
# ① 题面词账
if _allws.count('谷口書齋寄楊補闕') != 2 or _allq.count('谷口書齋寄楊補闕') != 2 or _alltj.count('谷口書齋寄楊補闕') != 0 or _allhist.count('谷口書齋寄楊補闕') != 0:
    raise SystemExit('「谷口書齋寄楊補闕」词账（ws2/qts2/tj0/hist0）变了——题面账须重估')
# ② 受赠人名字账（三卷三诗名面网络）
if _allws.count('楊補闕') != 2 or _allq.count('楊補闕') != 6 or _alltj.count('楊補闕') != 0 or _allhist.count('楊補闕') != 0:
    raise SystemExit('「楊補闕」词账（ws2/qts6/tj0/hist0）变了——名面网络断言须重估')
if V239.count('山中酬楊補闕見過') != 2:
    raise SystemExit('卷239 山中酬楊補闕見過恰两见账变了（复用锚对）')
# ③ 谷口/补阙大词登账
if _allws.count('谷口') != 2 or _allq.count('谷口') != 18 or _alltj.count('谷口') != 3 or _allhist.count('谷口') != 4:
    raise SystemExit('「谷口」词账（ws2/qts18/tj3/hist4）变了——地理词登账须重估')
if _allws.count('補闕') != 2 or _allq.count('補闕') != 57 or _alltj.count('補闕') != 45 or _allhist.count('補闕') != 37:
    raise SystemExit('「補闕」词账（ws2/qts57/tj45/hist37）变了——官称满库登账须重估')
# ④ 诗语零史面
for _w in ('薜帷', '閑鷺', '蘿逕'):
    if _allws.count(_w) != 1 or _allq.count(_w) != 0 or _alltj.count(_w) != 0 or _allhist.count(_w) != 0:
        raise SystemExit(f'「{_w}」词账（ws1/全零余）变了——诗语零史面断言须重估')
# ⑤ 质量标记面账
if sum(1 for v in SNAP.ws.values() if '{{Textquality|75%}}' in v) != 162:
    raise SystemExit('75% 质量标记页账（162 页）变了——标记面登账须重估')

# ---------- 前提全库查重 ----------
PREM = Premises(exclude_prefixes=('V118',))

for _premise, _needle, _want, _mode in (
        ('274 存储句读式在册(V018 一引——零重开前提)', '泉壑帶茅茨，……昨與故人期。', ['V018'], 'excerpt'),
        ('274 页源已立(V018 页面路立——复用零新建)', 'source-ws-t300-274', None, 'whole'),
        ('旧唐書文苑传源已立(V016 立——复用封禅面前提)', 'source-jiutangshu-wenyuan', None, 'whole'),
        ('新唐書文艺传源已立(V016 立——复用轶事面前提)', 'source-xintangshu-wenyi', None, 'whole'),
        ('署名人物面已立(V018 立 PENDING——照登零重开)', 'person-tang-qian-qi', None, 'whole'),
        ('名面题锚 V018 已引(楊補闕——零重开前提)', '楊補闕', ['V018'], 'excerpt'),
        ('V117 附传面已引(===附 錢起===——零重开互指前提·whole 域[V117]：该面在 V117 多行引文首行——excerpt 单行扫描盲区，取 whole)', '===附 錢起===', ['V117'], 'whole'),
        ('V117 立源 239 在册(补立源复用第四例前提)', 'source-quantangshi-239', ['V117'], 'whole'),
        ('V112 传面已引(稱陶韋云——excerpt 域含 V113 locator 提及)', '稱陶韋云', ['V112', 'V113'], 'excerpt'),
        ('本迁移 content id 未立前提', 'bg-274-scene', [], 'whole')):
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        PREM.must_be_first(_premise, _needle)
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 面零框八行针(域空首引——零框页断言)', '<poem>\n泉壑帶茅茨'),
        ('ws ↑底本锚针(域空首引——链在凭证)', '↑ [[全唐詩/卷237'),
        ('卷237 题锚针(域空首引——回环另一头)', '==[[谷口書齋寄楊補闕]]=='),
        ('卷237 收录锚针(域空首引——存證)', '{{:谷口書齋寄楊補闕}}'),
        ('旧唐書 封東嶽针(域空首引——谷口对影判例)', '是歳，玄宗封東嶽'),
        ('旧唐書 留從官针(域空首引——禁隔地面)', '並留於谷口'),
        ('xts 李端轶事针(域空首引——钱起开口面)', '曖嘗進官，大集客'),
        ('xts 賦起姓针(域空首引——存證)', '素爲之，請賦起姓。'),
        ('卷239 楊補闕题锚针(域空首引——复用锚对)', '==[[山中酬楊補闕見過]]=='),
        ('新源 237 id 未立前提', 'source-quantangshi-237')):
    PREM.must_be_first(_first, _needle)

# ---------- 四层背景正文 ----------
BG = {
    'bg-274-scene':
        '**零校记框页断言**：本页 <poem> 全篇 {{另|}} 框**恰零枚**+一作注恰零枚断言——拆行==存储八行'
        '逐字全同（无枝可择——与 V112–V117 择枝谱系成反面，V105 零标先例对照）；页注带 {{Textquality|'
        '75%}} 质量标记面（ws 快照 162 页有此标记——文库整理层自评，只登账不评诗）；「薜帷/閑鷺/蘿逕」'
        'ws 恰一/余域全零断言——诗语零史面；V018 句读式在册零重开不碰——**正文第二引第六十六例**。'
        '五律形制 **2/2/2/2**',
    'bg-274-city':
        '**底本回环第九例**：页注自书 ↑[[全唐詩/卷237#谷口書齋寄楊補闕|全唐詩·卷237]] 恰一入引断言；'
        '卷237 在册（fetch 恰一行 4692 chars——链在且卷在）骨架 **139/140** 断言（差 1 枚近对称——与 '
        'V117 卷239 的 109/207 差 98 枚成**同谱两极**，两极都在谱系里如实登账不猜因）+本体四针'
        '（泉壑帶茅茨/竹憐新雨後/閑鷺棲常早/昨與故人期）全零断言：{{:谷口書齋寄楊補闕}} 指回的就是选本'
        '页指上去的那张纸（V109–V117 之后**第九张回环纸**——题锚+收录锚对入引）；**补立单源 '
        'source-quantangshi-237（第二十一例）**——回滚恰删这一枚，其余复用源零删除断言',
    'bg-274-world':
        '**谷口地理词对影（坐标判例）**：詩题有「谷口」——旧唐書賀知章传「是歳，玄宗封東嶽，有詔應行從'
        '群臣，並留於谷口，上獨與宰臣及外壇行事官登於嶽上齋宮之所」入引断言（复用 V016 立的 '
        'source-jiutangshu-wenyuan·各面全 hist 恰一断言——旧史里「谷口」是**封禅时留从官的禁隔之地**）；'
        '诗里的谷口是山斋，史里的谷口是泰山下——**词同地异坐标对照不坐实**；传面自带「是歳」回指（贺传'
        '之十三年）——那是贺知章的年，不借给诗；「谷口」ws2/qts18/tj3/hist4、「補闕」ws2/qts57/tj45/'
        'hist37 断言（官称满库各归各人不挪）。系年第九十三次判决：本诗零窗口立年——纪传面系年属传主'
        '不借——**零铸造不变量**',
    'bg-274-person':
        '**名面网络不坐实同人（续枚）+钱起开口面**：「楊補闕」ws2/qts6 断言——三卷三诗名面网络（vol140 '
        '聽彈風入松闋贈楊補闕/vol237 谷口書齋寄楊補闕/vol239 山中酬楊補闕見過——同一称呼三处寄诗，'
        '快照无一字坐实同人，不挪）；vol239 锚对「==[[山中酬楊補闕見過]]==」入引断言——**补立源复用'
        '第四例**（source-quantangshi-239 系 V117 所立·域[V117]断言——V113 186/V116 188·189 之后）；'
        'xts-203 李端轶事「曖嘗進官，大集客，端賦詩最工，錢起曰：『素爲之，請賦起姓。』」入引断言'
        '（复用 V016 文艺传源·全 hist 恰一——钱起在史书里开口说话的一例；附传面 V117 已引零重开互指）；'
        '署名 person-tang-qian-qi V018 已立 PENDING 照登零重开断言。KNOWN 零如实记录第七十四例（audit 反向断言）',
}

BG_LINES = {'bg-274-scene': (1, 2), 'bg-274-city': (3, 4),
            'bg-274-world': (5, 6), 'bg-274-person': (7, 8)}
BG_AUDIENCE = {'bg-274-scene': 'PRIMARY', 'bg-274-city': 'JUNIOR',
               'bg-274-world': 'SENIOR', 'bg-274-person': 'JUNIOR'}
BG_TITLES = {
    'bg-274-scene': '眼前：全页无一处异文，只有质量标记',
    'bg-274-city': '这条链：底本已是第九张回环纸',
    'bg-274-world': '这朝代：史书里的谷口是封禅留官之地',
    'bg-274-person': '这些人：三个杨补阙，钱起在史书里开过口',
}
CLAIMS = {
    'claim-bg-274-scene': ('FACT', 'LIKELY',
        '零框直取：{{另|}} 框恰零枚+一作注恰零枚断言（拆行==存储八行逐字全同——无枝可择，与 V112–V117 '
        '择枝谱系成反面·V105 零标先例对照）；75% 质量标记页 ws 快照 162 页登账；薜帷/閑鷺/蘿逕 ws恰一'
        '余全零诗语断言；V018 句读式零重开——正文第二引第六十六例；五律 2/2/2/2'),
    'claim-bg-274-city': ('FACT', 'LIKELY',
        '底本回环第九例：页 ↑卷237 锚恰一入引+fetch 在册恰一行（4692 chars）+139/140 骨架（差 1 枚'
        '近对称——与 V117 卷239 109/207 差 98 枚成同谱两极如实登账）+本体四针全零断言（{{:指回选本页）；'
        '补立单源 source-quantangshi-237（第二十一例）——回滚恰删一枚其余零删除'),
    'claim-bg-274-world': ('FACT', 'LIKELY',
        '谷口对影坐标判例：旧唐書賀知章传 封東嶽留從官於谷口面入引（复用 V016 source-jiutangshu-wenyuan·'
        '是歳玄宗封東嶽/並留於谷口全 hist 恰一断言）；词同地异坐标对照不坐实；传面「是歳」回指属贺传不'
        '借给诗——系年第九十三次判决·零铸造不变量；谷口 2/18/3/4·補闕 2/57/45/37 满库登账'),
    'claim-bg-274-person': ('FACT', 'LIKELY',
        '名面网络不坐实同人续枚：楊補闕 ws2/qts6 三卷三诗（140/237/239）快照无一字坐实同人；vol239 锚对'
        '入引=补立源复用第四例（source-quantangshi-239 域[V117]——V113/V116 之后）；xts-203 李端轶事'
        '錢起曰素爲之請賦起姓面入引（复用 V016·全 hist 恰一——开口说话例）；附传面 V117 已引互指零重开；'
        '署名 PENDING 照登；KNOWN 零如实记录第七十四例'),
}
CITATIONS = [
    ('claim-bg-274-scene', 'source-ws-t300-274',
     '选本页 <poem> 八行零框面（{{另|}} 框恰零枚+一作注恰零枚断言——零框页断言硬卡；拆行==存储八行'
     '机器断言在生成段；75% 质量标记面 162 页登账；页源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-274-city', 'source-ws-t300-274',
     '页注 ↑底本锚面（↑[[全唐詩/卷237#谷口書齋寄楊補闕|全唐詩·卷237]]——链在且卷在自证恰一；fetch '
     '恰一行与 139/140 近对称骨架+本体零枚账在生成段——与 V117 卷239 109/207 成同谱两极）',
     WS_UP),
    ('claim-bg-274-city', 'source-quantangshi-237',
     '卷237 题锚+收录锚对（==[[谷口書齋寄楊補闕]]==+{{:谷口書齋寄楊補闕}}——回环另一头恰一；骨架 139/140'
     '差 1 枚断言在生成段；本源本迁移补立——第二十一例）',
     V237_ANCHOR),
    ('claim-bg-274-world', 'source-jiutangshu-wenyuan',
     '旧唐書卷190中 賀知章本传 封東嶽留從官面（「是歳，玄宗封東嶽」+「有詔應行從群臣，並留於谷口」+'
     '「上獨與宰臣及外壇行事官登於嶽上齋宮之所」——各全 hist 恰一断言；旧史谷口=封禅禁隔之地与诗题山斋'
     '坐标对照不坐实；传面是歳回指属贺传之十三年不借给诗；本源 V016 已立——复用零新建）',
     JTS_VALLEY),
    ('claim-bg-274-person', 'source-xintangshu-wenyi',
     'xts-203 李端轶事 錢起曰面（「曖嘗進官，大集客，端賦詩最工，錢起曰：『素爲之，請賦起姓。』」——'
     '全 hist 恰一断言——钱起在史书里开口说话的一例；附传面「===附 錢起===」V117 已引零重开互指；本源 '
     'V016 已立——复用零新建）',
     XTS_ANECDOTE),
    ('claim-bg-274-person', 'source-quantangshi-239',
     '卷239 山中酬楊補闕見過 锚对（==[[山中酬楊補闕見過]]==+{{:山中酬楊補闕見過}}——楊補闕名面网络'
     '三卷三诗对照面恰一；本源 **V117 所立**——补立源复用第四例断言（域[V117]在生成段））',
     V239_YANG),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 99 首·五律 **2/2/2/2**——n=8）；史实句均有逐字引证；'
                 '**零校记框页断言**：本页框恰零枚+一作注恰零枚（拆行==存储八行逐字全同机器断言——无枝'
                 '可择，与 V112–V117 择枝谱系成反面·V105 零标先例对照）+{{Textquality|75%}} 质量标记面'
                 '（ws 快照 162 页——只登账）；薜帷/閑鷺/蘿逕 ws恰一余全零诗语零史面断言；**底本回环第'
                 '九例**：页 ↑卷237 锚入引+fetch 在册恰一行（4692 chars）+139/140 骨架（差 1 枚近对称'
                 '——与 V117 卷239 109/207 差 98 枚成同谱两极如实登账不猜因）+本体四针全零断言；**补立'
                 '单源 source-quantangshi-237（第二十一例）**——回滚恰删一枚；**谷口地理词对影**：旧唐書'
                 '賀知章传封東嶽「並留於谷口」面入引（复用 V016 文苑传源·全 hist 恰一）——旧史谷口是'
                 '封禅留从官禁隔之地，与诗题山斋词同地异坐标对照不坐实；传面是歳回指属贺传不借给诗——'
                 '系年第九十三次判决·零铸造不变量（谷口 2/18/3/4·補闕 2/57/45/37 满库登账）；**名面网络'
                 '不坐实同人续枚**：楊補闕 ws2/qts6 三卷三诗（140/237/239）不坐实同人；vol239 锚对入引='
                 '**补立源复用第四例**（source-quantangshi-239 域[V117]——V113 186/V116 188·189 之后）；'
                 'xts-203 李端轶事錢起曰面入引（复用 V016·全 hist 恰一——开口说话例；附传面 V117 已引'
                 '互指零重开）；署名 PENDING 照登；正文第二引第六十六例零重开；KNOWN 零如实记录第七十四例'
                 '（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'The "Valley-Mouth Study: To Supplementary-Reviewer Yang" (work-t300-274, Qian Qi) background layers (stage-D poem 99; five-character regulated verse, bgline 2/2/2/2). Dating verdict ninety-third: zero windows — the dynastic-history face carries its own biographical year (that "this year" belongs to He Zhizhang\'s biography, not to the poem) — zero minting. ZERO-FRAME PAGE: this page\'s <poem> carries exactly zero collation frames and zero variant notes (asserted); splitting equals all eight stored lines byte for byte — nothing to choose, the mirror image of the V112-V117 branch-picking family, with V105\'s zero-mark precedent for contrast; the page bears a 75% Textquality note (162 such pages in the snapshot — ledgered, not judged on the poem); 薜帷/閑鷺/蘿逕 exist only inside poetry. THE CIRCLE, NINTH TIME: the page points up to juan-237, present (one fetch line, 4692 chars), a 139/140 skeleton — off by one, near-symmetric, the opposite pole from V117\'s juan-239 (109/207, off by 98): both poles ledgered, cause unguessed — with zero body tokens. One new source enthroned (twenty-first single-source instance); rollback deletes exactly it. GUKOU, SAME WORD ANOTHER PLACE: the title names a valley mouth; the Old Tang History\'s He Zhizhang biography has the Emperor sealing Mount Tai and "leaving the attendant officers at the valley mouth" (reusing the V016 source; each face unique in all histories) — in the histories this valley mouth is a ritual exclusion line; coordinates side by side, never glued. NETWORK NOT PERSON: 楊補闕 2/6 — three poems in three juans (140/237/239) address "Reviewer Yang"; nothing in the snapshot pins them to one man. The juan-239 anchor pair is cited — the fourth reuse of a migration-enthroned source (quantangshi-239 was enthroned by V117). And Qian Qi speaks in the histories: at Guo Ai\'s banquet, "Su made it; now compose on my surname," says Qi (xts-203, unique across all histories; the appended-biography face already quoted by V117, cross-pointed not reopened). Person node PENDING since V018. Body use-ceiling sixty-sixth. KNOWN zero honestly recorded (seventy-fourth instance).'


def build():
    L = []
    A = L.append
    A("""-- V118：《谷口書齋寄楊補闕》(work-t300-274·錢起) 四层背景（阶段 D 第 99 首·零框页断言·回环第九例·谷口对影坐标判例）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V117 已执行
--       （work-t300-274 与其 text-work-t300-274-ws 八行（version_code=ws-raw——V018 立此诗走**页面路**：
--       页源 source-ws-t300-274 已 V018 立（复用——两面复用：POEM/↑锚）；
--       claim-t300-274-text 之 KNOWN 句读式「泉壑帶茅茨，……昨與故人期。」在册零重开不碰——
--       本迁移引零框原面不引句读式；
--       source-jiutangshu-wenyuan（V016 立——复用旧唐書卷190中 賀知章传封東嶽面）；
--       source-xintangshu-wenyi（V016 立——复用 xts-203 李端轶事 錢起曰面）；
--       **source-quantangshi-239（V117 立——补立源复用第四例：山中酬楊補闕見過 锚对）**；
--       person-tang-qian-qi（V018 立——PENDING 照登零重开）；
--       **楊補闕名面题锚 V018 已引在册零重开**（excerpt 域[V018]——名面网络对照不引旧引）；
--       **V117 附传面「===附 錢起===」已引在册零重开**（excerpt 域[V117]——互指不引）；
--       **本迁移补立一枚 source-quantangshi-237（第二十一例）**；
--       判例在册句（V018 诸句读式、V092 十才子面、V097/V111/V112/V113/V114/V115/V116/V117 校记诸面、
--       V101–V117 诸面——只对照不重开）。
--
-- 数据源（可复现）：emit_v118.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/谷口書齋寄楊補闕.txt（<poem> 零框八行面+↑卷237 锚面+75% 质量标记面——两面对入引）
--   +全唐詩 vol237（题锚/收录锚对——回环另一头+139/140 近对称骨架+本体四针全零断言）
--   +全唐詩 vol239（山中酬楊補闕見過 锚对——复用 V117 立源——补立源复用第四例）
--   +旧唐書 jts-卷190中（賀知章传 封東嶽留從官於谷口面——复用 V016 文苑传源）
--   +新唐書 xts-卷203（李端轶事 錢起曰面——复用 V016 文艺传源——附传面 V117 已引零重开）
--   +选本 json（第 274 首）+V018 存储面重建（拆行==存储八行——零框直取断言）
--   +fetch.log（vol237 在册恰一行——链在凭证）
--   +负证（谷口書齋寄楊補闕 ws2/qts2/tj0/hist0·楊補闕 2/6/0/0·谷口 2/18/3/4·補闕 2/57/45/37·
--   薜帷/閑鷺/蘿逕 1/0/0/0·並留於谷口 全hist恰一·75% 标记页 162 页）
--   +既有迁移引文域逐句查重——在册零重开、复用源在册前提（含 V016 两传源+V117 立源 239）、新源 id 未立前提全部生成时断言。
--   **系年第九十三次判决**：本诗零窗口立年——旧史传面「是歳」回指属贺传之十三年，诗不借——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 6 组逐字引用（SCENE 零框八行面；CITY ↑锚面+卷237 锚对；
--   WORLD 旧唐書封東嶽面；PERSON 李端轶事面[复用 V016]+卷239 楊補闕锚对[复用 V117 立源]）
--   + 4 background_line（五律 **2/2/2/2**：scene→1,2 city→3,4 world→5,6 person→7,8，绑 text-work-t300-274-ws 的 8 行）
--   + **一枚新建 source**（quantangshi-237——第二十一例）+ 不碰 poetry_text_line。
-- 不做：**不坐实三杨补阙同人**（名面网络只对照）；**不把旧史谷口挪作诗题注脚**（词同地异）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下；
--   **不重开 V018 楊補闕名面/V117 附传面**（互指不引）；**不评 75% 标记之是非**（只登账）。
--
-- 诚实边界（这首的边界是「全页无一字异文，史书里的谷口是封禅留官之地，三个杨补阙不是一个人」）：
--   * **零框即证据**：无校记不等于无版本问题——只说明本页整理层未标；不下「此诗无异文」之断；
--   * **两极不猜因**：139/140 与 109/207 都是文库收录方式，只登账；
--   * **异域不挪**：泰山谷口不是山斋谷口——两词各归各地；
--   * **三而不合**：楊補闕三卷三诗快照无一字同人证——不合并；
--   * KNOWN 零如实记录（第七十四例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V117
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 117，不含 118
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-274-%';             -- 空
--   SELECT id FROM poetry_source WHERE id='source-quantangshi-237';     -- 空（本迁移补立）
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-274',
--     'source-jiutangshu-wenyuan','source-xintangshu-wenyi','source-quantangshi-239');  -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-274-ws';     -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-274-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-274';                                  -- 8（2/2/2/2 绑八行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-274-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_citation WHERE claim_id LIKE 'claim-bg-274-%';  -- 6
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-274'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-274';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-274-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V118_rollback.sql（按 id 全枚举删除；**恰删一枚 source（quantangshi-237——本迁移补立）**；
--   ws-t300-274/jiutangshu-wenyuan/xintangshu-wenyi 系 V018/V016/V016 所立、quantangshi-239 系 V117 所立——
--   绝不删；work-t300-274 本体及其 text_line 是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：一枚新建（quantangshi-237——第二十一例；旧史两传面复用 V016，vol239 复用 V117） ----------')
    NEW_SOURCES = [{
        'id': 'source-quantangshi-237',
        'title': '全唐詩·卷237（維基文庫卷页——快照内为 transclusion 骨架）',
        'author': None,
        'edition': '全唐詩卷二百三十七（维基文库卷页；快照 vol237.txt 4692 chars——139 个==[[标题锚+140 个{{: 收录锚（差 1 枚——近对称，与卷239 的 109/207 差 98 枚成同谱两极——只登账不猜因），诗文本体零枚——正文各在独立页上；钱起传在新唐書卷203 附传（见 source-xintangshu-wenyi——复用））',
        'url': 'https://zh.wikisource.org/wiki/全唐詩/卷237',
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
            background_rows(BG, 'work-t300-274',
                            {'bg-274-scene': 'SCENE', 'bg-274-city': 'CITY',
                             'bg-274-world': 'WORLD', 'bg-274-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 零框八行面；CITY ↑锚面+卷237 锚对；WORLD 旧唐書封東嶽面；PERSON 轶事面+卷239 锚对） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（五律 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-274-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(118, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        118, BG, CLAIMS, ['source-quantangshi-237'],
        ['-- V118 精确回滚：只删 V118 插入的行（id 全枚举）。**恰删一枚 source（quantangshi-237——',
         '-- 本迁移补立之骨架卷页）**；ws-t300-274/jiutangshu-wenyuan/xintangshu-wenyi 系 V018/V016 所立、',
         '-- quantangshi-239 系 V117 所立（复用零新建——绝不删）；work-t300-274 本体及其 text_line 是 V018 的行，绝不删。'])


def audit():
    sql = build()
    rb = build_rollback()
    bad = []
    slices = [WS_POEM, WS_UP, V237_ANCHOR, JTS_VALLEY, XTS_ANECDOTE, V239_YANG]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：零框面入引+句读式零重开
    s_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-274-scene')
    if s_ex.count('{{另|') != 0 or s_ex.count('{{*|') != 0:
        bad.append('SCENE 引文含框或一作注——零框页硬卡')
    if '泉壑帶茅茨，……昨與故人期。' in cited:
        bad.append('V018 句读式重开了——本迁移引零框原面不引句读式')
    # CITY：↑锚+骨架锚对入引
    c_exs = [ex for c, s, _, ex in CITATIONS if c == 'claim-bg-274-city']
    if not any('全唐詩/卷237' in e and '全唐詩·卷237]]' in e for e in c_exs):
        bad.append('CITY ↑底本锚面未入引文（链在判例硬卡）')
    if not any('{{:谷口書齋寄楊補闕}}' in e for e in c_exs):
        bad.append('CITY 卷237 骨架锚对未入引文（回环第九例硬卡）')
    # WORLD：旧史面入引+不坐实声明
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-274-world')
    if '是歳，玄宗封東嶽' not in w_ex or '並留於谷口' not in w_ex:
        bad.append('WORLD 封東嶽留從官面未入引文（谷口对影硬卡）')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-274-world')
    if '坐标' not in w_loc or '不借给诗' not in w_loc:
        bad.append('WORLD locator 须含「坐标对照」+「是歳属传主不借给诗」声明')
    # PERSON：两面入引+V117 附传零重开
    p_exs = [ex for c, s, _, ex in CITATIONS if c == 'claim-bg-274-person']
    if not any('素爲之，請賦起姓。' in e for e in p_exs):
        bad.append('PERSON 李端轶事面未入引文（开口说话硬卡）')
    if not any('{{:山中酬楊補闕見過}}' in e for e in p_exs):
        bad.append('PERSON 卷239 锚对未入引文（复用第四例硬卡）')
    if '===附 錢起===' in cited:
        bad.append('V117 附传面重开了——互指不引')
    # 一枚新建 source（正反断言；复用源零删除——含 V117 立源 239）
    check_sources(sql, rb, ['source-quantangshi-237'],
                  ('source-ws-t300-274', 'source-jiutangshu-wenyuan', 'source-xintangshu-wenyi',
                   'source-quantangshi-239'), bad)
    # 判例只引不重开
    check_not_reopen(cited, (
        '泉壑帶茅茨，……昨與故人期。',              # V018 274 句读式（本迁移引零框原面）
        '二月黃鶯飛上林，……羞將白髮對華簪。',      # V018/V117 276
        '去年花裏逢君別，……西樓望月幾廻圓。',      # V018/V116 284
        '今朝郡齋冷，……何處尋行跡。',              # V018/V115 285
        '客從東方來，……鬢絲生幾縷。',              # V018/V114 289
        '落帆逗淮鎮，……聽鐘未眠客。',              # V018/V113 290
        '獨憐幽草澗邊生，……野渡無人舟自橫。',      # V018/V112 292
        '鄉心新歲切，……從今又幾年。',              # V018/V111 097
        '終南陰嶺秀，……城中增暮寒。',              # V018/V110 157
        '↑ [[全唐詩/卷115#次北固山下',              # V109 上指锚面
        '↑ [[全唐詩/卷147',                        # V111 上指锚面
        '↑ [[全唐詩/卷193',                        # V112 上指锚面
        '↑ [[全唐詩/卷191',                        # V113 上指锚面
        '↑ [[全唐詩/卷190',                        # V114 上指锚面
        '↑ [[全唐詩/卷188#寄全椒山中道士',          # V115 上指锚面
        '↑ [[全唐詩/卷188#寄李儋元錫',              # V116 上指锚面
        '↑ [[全唐詩/卷239#贈闕下裴舍人',            # V117 上指锚面（本迁移上指 卷237 不撞）
        '{{:滁州西澗}}',                           # V112 骨架锚
        '{{:新年作 (劉長卿)}}',                    # V111 骨架锚
        '{{:夕次盱眙縣}}',                         # V113 骨架锚
        '{{:長安遇馮著}}',                         # V114 骨架锚
        '{{:寄全椒山中道士}}',                     # V115 骨架锚
        '{{:寄李儋元錫}}',                         # V116 骨架锚
        '{{:贈闕下裴舍人}}',                       # V117 骨架锚（本迁移引 山中酬楊補闕見過 不撞）
        '{{:送馮著受李廣州署爲錄事}}',             # V114 名面锚对
        '{{:送元錫楊凌}}',                         # V116 名面锚对
        '稱陶韋云',                                # V112 名望面
        '集十卷，今編詩十卷。',                    # V113 书志面
        '朱泚至長安',                              # V114 假消息面
        '典膳丞全椒邢文偉',                        # V115 全椒面
        '太后命鑄銅為匭',                          # V117 投匭面
        '===附 錢起===',                           # V117 附传面
        '起，呉興人。天寶中舉進士',                # V117 附传起句
        '終考功郎中。',                            # V117 附传终官面
        '{{另|幽|芳}}',                            # V112 三框面
        '{{另|是|似}}',                            # V111 单框面
        '{{另|逗|透}}',                            # V113 首行框面
        '{{另|何爲來|來何爲}}',                    # V114 整语倒序框面
        '{{另|鶯|鸝}}',                            # V117 四框面一
        '{{另|禁|陌}}',                            # V117 四框面二
        '{{另|陰陰|沈沈}}',                        # V117 四框面三
        '{{另|懷|懸}}',                            # V117 四框面四
        '一作「春城紫禁曉陰陰，二月黃鶯飛上林」',  # V117 整联倒序一作面
        '崔顥者，登進士第。',), bad)
    check_shape(BG_LINES, {'bg-274-scene': (1, 2), 'bg-274-city': (3, 4),
                           'bg-274-world': (5, 6), 'bg-274-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-274-ws', 8, bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=6)
    check_no_cast(sql, ('work-t300-274',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '零校记框页断言',           # SCENE 判例
        '恰零枚',                   # SCENE 框账
        '无枝可择',                 # SCENE 谱系语
        'V105 零标先例对照',        # SCENE 谱系
        '162 页',                   # SCENE 标记面登账
        '正文第二引第六十六例',     # SCENE
        '底本回环第九例',           # CITY 判例
        '4692 chars',               # CITY fetch 凭证
        '139/140',                  # CITY 骨架账
        '同谱两极',                 # CITY 对照语
        '第九张回环纸',             # CITY 谱系
        '第二十一例',               # CITY 源账
        '谷口地理词对影',           # WORLD 判例
        '並留於谷口',               # WORLD 入引语
        '禁隔之地',                 # WORLD 判例语
        '词同地异',                 # WORLD 边界语
        '不借给诗',                 # WORLD 系年语
        '第九十三次判决',           # WORLD
        '補闕」ws2/qts57',          # WORLD 大词登账
        '名面网络不坐实同人',       # PERSON 判例
        '三卷三诗',                 # PERSON 名面网
        '补立源复用第四例',         # PERSON 复用判例
        'V117 所立',                # PERSON 复用域
        '錢起曰',                   # PERSON 开口面入引语
        'PENDING 照登零重开',       # PERSON
        'KNOWN 零如实记录第七十四例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 118, bad)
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
        print('dry-run: sql', len(sql), 'B, rollback', len(rb), 'B — 引文 6 组逐字过审且全部进引文；'
              '**零校记框页断言**（框恰零枚+一作注恰零枚+拆行==存储八行逐字全同机器断言——V105 零标先例'
              '对照+75% 标记面 162 页登账）；**底本回环第九例**（↑锚入引+fetch 在册恰一 4692 chars+139/140'
              '近对称+本体四针全零机器断言——与 V117 卷239 109/207 成同谱两极）；**补立单源第二十一例**'
              '（237 骨架卷页——回滚恰删一枚断言）；**谷口对影**（旧唐書封東嶽/留從官面各全 hist 恰一断言+'
              '坐标对照+是歳属传主不借给诗声明入 locator+谷口 2/18/3/4·補闕 2/57/45/37 账）；**名面网络'
              '续枚**（楊補闕 2/6 三卷三诗断言+vol239 锚对复用第四例断言（239 域[V117]）+xts 李端轶事'
              '錢起曰面全 hist 恰一断言+附传面 V117 已引互指零重开+入引即中止断言）；V018 句读式零重开断言；'
              '负证机器复查七层（题面+名面网络+谷口/補闕大词+诗语零史面三词+75% 页账，快照变动即中止）；'
              '前提全库查重硬卡十件（274 句读式域[V018]/页源在册/两 V016 传源在册/239 域[V117]/person 在册/'
              '楊補闕 excerpt 域/V117 附传域/稱陶韋云 excerpt 域/bg id 未立）+十首引句零域断言；五律 2/2/2/2'
              ' 形制断言；零 KNOWN 反向断言；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
