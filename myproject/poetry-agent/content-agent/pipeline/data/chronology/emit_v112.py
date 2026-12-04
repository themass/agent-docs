#!/usr/bin/env python3
"""阶段 D 第 93 首：生成 V112——《滁州西澗》(work-t300-292, 韋應物·V018 已立·页面路) 四层背景。

**择枝三框（V111 判例的放大）**：本页 <poem> 带校记框**恰三枚**——「獨憐{{另|幽|芳}}草澗邊{{另|生|行}}，
上有黃鸝深{{另|樹|處}}鳴」三处两读；V018 存储面「獨憐幽草澗邊生，上有黃鸝深樹鳴」——剥框取三处
第一枝后拆半==存储四行逐字节全同断言：一页三框处处取第一枝（V111 单框判例的规模化——同族断言）。

**底本回环第三例**：页注 ↑[[全唐詩/卷193#滁州西澗|全唐詩·卷193]]；卷193 在册（fetch 恰一行
2252 chars）但为 76/76 骨架（本体词零枚断言）——V109 卷115/V111 卷147 之后第三张回环纸。
**多源补立第三例（V025/V099 先例）**：新建两枚 source-quantangshi-193（骨架卷页）+
source-quantangshi-186（小传所在卷页）——回滚恰删这两枚。

**小传在另一卷（判例）**：韋應物诗跨 vol186–193 多卷，全传只在 **vol186 卷首**：「少以三衛郎事
明皇，晚更折節讀書」——禁卫少年晚年折节读书（人物的转身面在集部卷首）；「出爲滁州刺史」——
诗人治理过滁州；「人比之陶潛，稱陶韋云」恰一断言（陶韋词只活在卷首）。

**史部恰一=V110 自白列表（互指不引）**：「韋應物」hist 快照恰一枚——就在新唐書文藝傳序那句
自白的名单里（若韋應物…史家逸其行事）——该面 V110 已引域[V110] 零重开：一个人在史部的唯一
在场就是史家说「他的事我们丢了」（续 V110 寄生/自白谱系）。

**滁州同词异域（坐标判例）**：通鑑滁州恰四面：開元二年「嶠爲滁州別駕」（李嶠贬官——window 開元
入引）、咸通庞勋「攻陷滁州殺刺史高錫望」（tj-251 **窗口可立（咸通九年）而不引——引用预算**；
12-04 框架修注：旧「无年标题」说系 _YEAR_HEAD 窄式伪账，语料实有咸通九年头）、tj-256/258 晚唐
刺史/将面（只登）。诗人刺滁、宰相贬滁、州陷于贼——三面各归各年，坐标对照不坐实。

KNOWN 零如实记录第六十八例。多源补立第三例（两枚新建——回滚恰删两枚）。

用法: python3 -I emit_v112.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '滁州西澗.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V193 = SNAP.qts['vol193.txt']
V186 = SNAP.qts['vol186.txt']
TJ211 = SNAP.tj['tj-211.txt']
TJ251 = SNAP.tj['tj-251.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>\n獨憐{{另|幽|芳}}草', '野渡無人舟自橫。\n</poem>',
                        'ws 选本页 <poem> 四行标点面（首句带两枚框共三框——锚各恰一）')
WS_UP = slice_between(WS, '↑ [[全唐詩/卷193', '全唐詩·卷193]]',
                      'ws 页注 ↑底本锚面（自证 卷193——链在凭证在生成段）')
V193_ANCHOR = slice_between(V193, '==[[滁州西澗]]==', '{{:滁州西澗}}',
                            '卷193 题锚+收录锚对（回环另一头——恰一）')
TJ_LIAO = slice_between(TJ211, '貶安石爲沔州別駕', '嶠爲滁州別駕',
                        '通鑑開元二年 韋安石等貶官 lists（李嶠滁州別駕——window 開元断言）')
V186_BIO = slice_between(V186, '韋應物，京兆長安人', '稱陶韋云。',
                         'vol186 卷首全传面（三衛郎事明皇→折節讀書→出爲滁州刺史→稱陶韋——恰一）')

# ---------- V018 存储面重建（四句绝句：三框处处取第一枝断言） ----------
def _stored(work):
    rows = re.findall(rf"SELECT 'text-work-{work}-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
    if len(rows) != 4:
        raise SystemExit(f'V018 {work} 存储面不是四行——存储面账须重估')
    return [c for _, c in sorted(rows, key=lambda x: int(x[0]))]
_st = _stored('t300-292')
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))
if _sel[291]['title'] != '滁州西澗' or _sel[291]['author'] != '韋應物':
    raise SystemExit('选本 292 题面/作者面变了——本迁移地基须重估')
if [''.join(_st[i:i + 2]) for i in range(0, 4, 2)] != _sel[291]['paragraphs']:
    raise SystemExit('存储两两相连 != 选本 json[291] 两段——存储即选本断言失效')
_wface = re.search(r'<poem>\n(.*?)\n</poem>', WS, re.S).group(1)
if WS.count('{{另|') != 3:
    raise SystemExit('本页校记框恰三枚账变了——三框择枝判例地基须重估')
for _fr in ('{{另|幽|芳}}', '{{另|生|行}}', '{{另|樹|處}}'):
    if _wface.count(_fr) != 1:
        raise SystemExit(f'框「{_fr}」恰一枚账变了——三框枚举断言须重估')
_strip = re.sub(r'\{\{另\|([^|]+)\|[^}]*\}\}', r'\1', _wface)
_half = [p.strip() for ln in _strip.splitlines() for p in re.split(r'(?<=，)|(?<=。)', ln) if p.strip()]
if _half != _st:
    raise SystemExit('剥三框拆半不再与存储四行逐字全同——三框处处取第一枝断言失效')

# ---------- 回环机器断言（链在且卷在·76/76 骨架本体零枚） ----------
if SNAP.fetch.count('vol193.txt 2252 chars') != 1:
    raise SystemExit('卷193 fetch 在册恰一行账变了——链在凭证失效')
if '卷193: FAILED both name forms' in SNAP.fetch:
    raise SystemExit('卷193 竟有 FAILED 行——链在断言须重估')
if V193.count('==[[') != 76 or V193.count('{{:') != 76:
    raise SystemExit('卷193 骨架锚账（76/76）变了——体骨架断言须重估')
for _w in ('幽草', '黃鸝', '春潮', '野渡'):
    if V193.count(_w) != 0:
        raise SystemExit(f'卷193 本体针「{_w}」非零——本体零枚断言须重估')
if V193.count('滁州西澗') != 2:
    raise SystemExit('卷193 滁州西澗恰两见账变了（题锚+收录锚各一）')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
_allws = ''.join(SNAP.ws.values())
# ① 题面词账
if _allws.count('滁州西澗') != 2 or _allq.count('滁州西澗') != 2 or _alltj.count('滁州西澗') != 0 or _hist.count('滁州西澗') != 0:
    raise SystemExit('「滁州西澗」词账（ws2/qts2/tj0/hist0）变了——题面账须重估')
# ② 诗语零史面
if _allws.count('野渡無人') != 1 or _allq.count('野渡無人') != 0 or _alltj.count('野渡無人') != 0 or _hist.count('野渡無人') != 0:
    raise SystemExit('「野渡無人」词账（ws1/qts0/tj0/hist0）变了——诗语零史面断言须重估')
# ③ 人名账：韋應物 hist恰1（=V110 自白列表面）
if _hist.count('韋應物') != 1:
    raise SystemExit('「韋應物」hist 恰一枚账变了——唯一史面=V110 自白列表断言须重估')
if _allq.count('韋應物') != 61 or _alltj.count('韋應物') != 0 or _allws.count('韋應物') != 13:
    raise SystemExit('「韋應物」词账（qts61/tj0/ws13）变了——人物面账须重估')
if '若韋應物、沈亞之、閻防、祖詠' not in _hist:
    raise SystemExit('自白列表面不在史部——互指断言地基失效')
# ④ 滁州同词异域账
if _allws.count('滁州') != 2 or _allq.count('滁州') != 9 or _alltj.count('滁州') != 4 or _hist.count('滁州') != 0:
    raise SystemExit('「滁州」词账（ws2/qts9/tj4/hist0）变了——同词异域断言须重估')
if _alltj.count('嶠爲滁州別駕') != 1 or _alltj.count('貶安石爲沔州別駕') != 1:
    raise SystemExit('通鑑開元貶滁面恰一账变了——WORLD 引证地基失效')
if _alltj.count('攻陷滁州，殺刺史高錫望') != 1:
    raise SystemExit('咸通陷滁面恰一账变了——只登账不引断言须重估')
# ⑤ 小传名望面恰一账
for _w in ('三衛郎', '折節讀書', '稱陶韋'):
    if _allq.count(_w) != 1 or _alltj.count(_w) != 0 or _hist.count(_w) != 0 or _allws.count(_w) != 0:
        raise SystemExit(f'「{_w}」恰一账（qts1/tj0/hist0/ws0）变了——卷首小传断言须重估')
if _allq.count('出爲滁州刺史') != 3:
    raise SystemExit('「出爲滁州刺史」恰三账变了（卷首传 1+vol189 诗题锚对 2）——刺滁面账须重估')
if V186.count('出爲滁州刺史') != 1:
    raise SystemExit('卷186 内「出爲滁州刺史」恰一账变了——小传刺滁面断言须重估')
if SNAP.qts['vol189.txt'].count('自尚書郎出爲滁州刺史') != 2:
    raise SystemExit('vol189 诗题《自尚書郎出爲滁州刺史》锚对恰二账变了——诗集自证面须重估')

# ---------- 通鉴窗口断言 ----------
window(TJ211, TJ_LIAO, '開元')
window(TJ251, '攻陷滁州，殺刺史高錫望', '咸通')  # 可窗而不引——窗口断言立此防「无年」伪账回潮

# ---------- 前提全库查重 ----------
PREM = Premises(exclude_prefixes=('V112',))

for _premise, _needle, _want, _mode in (
        ('292 存储句读式在册(V018 一引——零重开前提)', '獨憐幽草澗邊生，……野渡無人舟自橫。', ['V018'], 'excerpt'),
        ('292 页源已立(V018 页面路立——复用零新建)', 'source-ws-t300-292', None, 'whole'),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None, 'whole'),
        ('署名人物面已立(V018 立 PENDING——照登零重开)', 'person-tang-wei-yingwu', None, 'whole'),
        ('V110 自白面已引(域[V110]——互指不引前提)', '若韋應物、沈亞之、閻防、祖詠', ['V110'], 'whole'),
        ('本迁移 content id 未立前提', 'bg-292-scene', [], 'whole')):
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        PREM.must_be_first(_premise, _needle)
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 面首行带框针(域空首引——三框判例)', '<poem>\n獨憐{{另|幽|芳}}草'),
        ('ws ↑底本锚针(域空首引——链在凭证)', '↑ [[全唐詩/卷193'),
        ('卷193 题锚针(域空首引——回环另一头)', '==[[滁州西澗]]=='),
        ('卷193 收录锚针(域空首引——存證)', '{{:滁州西澗}}'),
        ('通鑑 貶安石针(域空首引——開元貶滁面)', '貶安石爲沔州別駕'),
        ('通鑑 嶠滁州针(域空首引——存證)', '嶠爲滁州別駕'),
        ('vol186 小传首针(域空首引——集部全传)', '韋應物，京兆長安人'),
        ('vol186 小传尾针(域空首引——陶韋恰一)', '稱陶韋云。'),
        ('新源 193 id 未立前提', 'source-quantangshi-193'),
        ('新源 186 id 未立前提', 'source-quantangshi-186')):
    PREM.must_be_first(_first, _needle)

# ---------- 四层背景正文 ----------
BG = {
    'bg-292-scene':
        '**择枝三框（V111 判例的放大）**：本页 <poem> 校记框**恰三枚**断言（{{另|幽|芳}}/{{另|生|行}}/'
        '{{另|樹|處}} 三处两读各恰一枚断言）；V018 存储「獨憐幽草澗邊生，上有黃鸝深樹鳴」——**剥三框'
        '取第一枝后拆半==存储四行逐字节全同**断言（一页三框处处取第一枝——数据库的选择在每一处都可见；'
        '照登不裁决幽/芳、生/行、樹/處）；「野渡無人」全库 ws1/qts0/tj0/hist0 断言——诗语零史面；'
        'V018 句读式在册零重开不碰——**正文第二引第六十例**。四句绝句形制 **1/1/1/1**',
    'bg-292-city':
        '**底本回环第三例**：页注自书 ↑[[全唐詩/卷193#滁州西澗|全唐詩·卷193]] 恰一入引断言；卷193 '
        '在册（fetch 恰一行 vol193.txt 2252 chars——链在且卷在）但为 76/76 骨架断言+本体四针'
        '（幽草/黃鸝/春潮/野渡）全零断言：{{:滁州西澗}} 指回的就是选本页指上去的那张纸（V109 卷115/'
        'V111 卷147 之后第三张回环纸——题锚+收录锚对入引）；**多源补立第三例（V025/V099 先例）**：'
        '新建两枚——骨架卷页 source-quantangshi-193 + 小传卷页 source-quantangshi-186——回滚恰删'
        '这两枚，其余复用源零删除断言',
    'bg-292-world':
        '**滁州同词异域（坐标判例）**：诗题就地名——滁州。通鑑滁州恰四面断言：開元二年韋安石案貶官 '
        'lists「嶠爲滁州別駕」（李嶠贬到滁州做别驾——window 開元断言·恰一断言·只立该段纪年·入引）；'
        '咸通面「攻陷滁州，殺刺史高錫望」（庞勋之乱——tj-251 **窗口可立（咸通九年）而不引**——引用预算'
        '断言+window 咸通九年机器断言立此（12-04 框架修注：旧「无年标题」说系 _YEAR_HEAD 窄式伪账——'
        '改正后保守选择不变，理由改实））；tj-256/'
        '258 晚唐刺史/将面只登断言。诗人**治理过**滁州（出爲滁州刺史——小传面在 PERSON 层入引）、'
        '宰相**贬到**滁州、州后来**陷于贼**——三面各归各年；**坐标对照不坐实**：李嶠的贬所不是西涧的'
        '注脚。词账：滁州 ws2/qts9/tj4/hist0 断言（四域四事不挪不并）。系年第八十七次判决：本诗零'
        '窗口立年——貶滁面只立该段纪年，诗不借——**零铸造不变量**',
    'bg-292-person':
        '**小传在另一卷+史部恰一=自白列表（判例）**：韋應物诗跨御定多卷（qts61 词账），全传只在 '
        '**vol186 卷首**：「韋應物，京兆長安人。少以三衛郎事明皇，晚更折節讀書……出爲滁州刺史……'
        '人比之陶潛，稱陶韋云」入引断言——禁卫少年晚年折节读书（**转身面**在集部卷首；三衛郎/折節'
        '讀書/稱陶韋 各恰一/tj0/hist0/ws0 断言）；「史部恰一」：「韋應物」史部快照**恰一枚**断言——'
        '就在新唐書文藝傳序的自白名单里（若韋應物…史家逸其行事——该面 V110 已引域[V110] 零重开'
        '断言）：一个人在正史快照里的唯一在场，就是史家自己说他的事丢了（续 V110 自白/寄生谱系——'
        '不替他编传）。署名 person-tang-wei-yingwu V018 已立 PENDING 照登零重开断言。KNOWN 零如实'
        '记录第六十八例（audit 反向断言）',
}

BG_LINES = {'bg-292-scene': (1,), 'bg-292-city': (2,),
            'bg-292-world': (3,), 'bg-292-person': (4,)}
BG_AUDIENCE = {'bg-292-scene': 'PRIMARY', 'bg-292-city': 'JUNIOR',
               'bg-292-world': 'SENIOR', 'bg-292-person': 'JUNIOR'}
BG_TITLES = {
    'bg-292-scene': '眼前：这一页留下了三处两读',
    'bg-292-city': '这条链：底本是一张空心的骨架',
    'bg-292-world': '这个州：宰相贬来，贼兵后来',
    'bg-292-person': '这个人：正史只有半句认账',
}
CLAIMS = {
    'claim-bg-292-scene': ('FACT', 'LIKELY',
        '三框处处取第一枝（V111 判例放大）：框恰三枚+三框各恰一+剥框拆半==存储四行逐字全同断言'
        '（照登不裁决）；野渡無人 ws1/qts0/tj0/hist0 诗语零史面断言；V018 句读式零重开——正文第二引'
        '第六十例；四句绝句 1/1/1/1'),
    'claim-bg-292-city': ('FACT', 'LIKELY',
        '底本回环第三例：页 ↑卷193 锚恰一入引+fetch 在册恰一行+卷193 76/76 骨架+本体四针全零断言'
        '（{{:指回选本页——V109/V111 后第三张回环纸）；多源补立第三例（V025/V099 先例）——新建 '
        'source-quantangshi-193+186 两枚，回滚恰删两枚其余零删除'),
    'claim-bg-292-world': ('FACT', 'LIKELY',
        '滁州同词异域坐标判例：通鑑滁州恰四面断言——開元二年貶官 lists 嶠爲滁州別駕入引（window '
        '開元·只立该段纪年）；咸通陷滁面 tj-251 窗口可立（咸通九年 machine 断言）而不引——引用预算；晚唐两面只登；治理/贬到/'
        '陷落三面各归各年坐标对照不坐实；滁州 ws2/qts9/tj4/hist0 断言；系年第八十七次判决·零铸造'
        '不变量'),
    'claim-bg-292-person': ('FACT', 'LIKELY',
        '小传在另一卷判例：韋應物跨卷 qts61 而全传只在 vol186 卷首入引（三衛郎事明皇→折節讀書→'
        '出爲滁州刺史→稱陶韋——转身面在集部；三词各恰一/tj0/hist0/ws0）；史部恰一=V110 自白名单面'
        '（域[V110] 零重开互指不引断言）——正史快照唯一在场即史家认丢事；署名 PENDING 照登；KNOWN 零'
        '如实记录第六十八例'),
}
CITATIONS = [
    ('claim-bg-292-scene', 'source-ws-t300-292',
     '选本页 <poem> 四行带框面（三框枚举+处处取第一枝==存储断言在生成段——三框择枝判例硬卡；野渡無人'
     '全库词账在生成段；页源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-292-city', 'source-ws-t300-292',
     '页注 ↑底本锚面（↑[[全唐詩/卷193#滁州西澗|全唐詩·卷193]]——链在且卷在自证恰一；fetch 恰一行与'
     '76/76 骨架+本体零枚账在生成段）',
     WS_UP),
    ('claim-bg-292-city', 'source-quantangshi-193',
     '卷193 题锚+收录锚对（==[[滁州西澗]]==+{{:滁州西澗}}——回环另一头恰一；骨架 76/76 断言在生成段；'
     '本源本迁移补立——多源补立第三例之一）',
     V193_ANCHOR),
    ('claim-bg-292-world', 'source-zizhi-tongjian-events',
     '通鑑開元二年 韋安石案貶官 lists（「貶安石爲沔州別駕，嗣立爲岳州別駕，彥昭爲袁州別駕，嶠爲滁州'
     '別駕」——李嶠贬滁恰一；window 開元断言·只立该段纪年；与诗题地名只作坐标对照不坐实断言；咸通陷滁'
     '面窗口可立而不引（引用预算）断言在生成段；本源 V015 已立——复用零新建）',
     TJ_LIAO),
    ('claim-bg-292-person', 'source-quantangshi-186',
     'vol186 卷首全传面（京兆長安人·三衛郎事明皇·晚更折節讀書·建中三年拜比部員外郎·出爲滁州刺史·'
     '性高潔焚香埽地·人比之陶潛稱陶韋云——转身面+刺滁面+名望面同段合引；跨卷 qts61 全传只在此卷首'
     '断言在生成段；本源本迁移补立——多源补立第三例之二）',
     V186_BIO),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 93 首·四句绝句 **1/1/1/1**）；史实句均有逐字引证；'
                 '**择枝三框（V111 判例放大）**：本页框恰三枚断言（幽/芳·生/行·樹/處各恰一）——剥框'
                 '取第一枝拆半==存储四行逐字全同断言（处处取第一枝；照登不裁决）；野渡無人 ws1/qts0/'
                 'tj0/hist0 诗语零史面断言；**底本回环第三例**：页 ↑卷193 锚入引+fetch 在册恰一行+'
                 '卷193 76/76 骨架+本体四针全零断言（{{:指回选本页——V109/V111 后第三张回环纸）；'
                 '**多源补立第三例（V025/V099 先例）**：新建 source-quantangshi-193（骨架卷页）+'
                 'source-quantangshi-186（小传卷页）两枚——回滚恰删两枚；**滁州同词异域**：通鑑滁州'
                 '恰四面——開元二年嶠爲滁州別駕入引（window 開元·只立该段纪年）·咸通攻陷滁州面 tj-251 '
                 '窗口可立（咸通九年）而不引断言·晚唐两面只登——治理/贬到/陷落三面各归各年坐标对照不坐实'
                 '（滁州 ws2/qts9/tj4/hist0）；系年第八十七次判决·零铸造不变量；**小传在另一卷+史部'
                 '恰一=自白列表（判例）**：跨卷 qts61 全传只在 vol186 卷首入引（三衛郎事明皇→折節讀書'
                 '——转身面；稱陶韋恰一）；「韋應物」史部快照恰一枚就在新唐書自白名单里——V110 已引域'
                 '[V110] 零重开互指不引断言；署名 PENDING 照登；正文第二引第六十例零重开；KNOWN 零'
                 '如实记录第六十八例（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'The "Brook in the West of Chuzhou" (work-t300-292, Wei Yingwu) background layers (stage-D poem 93; quatrain, bgline 1/1/1/1). Dating verdict eighty-seventh: zero windows for the poem — the Tongjian face carries only its own segment-year, the poem borrows none — zero minting. THREE COLLATION FRAMES, FIRST BRANCH EVERYWHERE (V111 precedent scaled up): this page holds exactly three marks (幽/芳, 生/行, 樹/處, each exactly once, asserted); V018 stored the first branch at every one of the three — strip-and-split is byte-identical to all four stored lines: the archive\'s choice is visible at every spot; registered, never adjudicated. THE CIRCLE, THIRD TIME: the page points up to juan-193, the volume is in the snapshot (one fetch line, 2252 chars) yet it is a 76/76 transclusion skeleton with zero body tokens (幽草/黃鸝/春潮/野渡 asserted) — {{:滁州西澗}} points back at the page pointing up. Two new sources enthroned (multi-source case three after V025/V099): the skeleton volume-page 193 and the biography volume-page 186; rollback deletes exactly those two. CHUZHOU, SAME WORD, OTHER WORLDS: the tongjian holds exactly four Chuzhou faces — in 開元 2 Li Qiao, one of the Wei Anshi case, is demoted to Chuzhou sub-prefect (window, quoted, only that segment dated); in the Xiantong years the city falls to Pang Xun with the prefect killed (tj-251 has no year-heads — ledger only, not quoted); two late-Tang faces ledger only. The poet governed the prefecture (his preface-bio), a chancellor was demoted to it, and it later fell to rebels: three faces, three years, coordinates never glued; ledgers 2/9/4/0. THE BIOGRAPHY IS IN ANOTHER VOLUME; THE HISTORY HAS ONLY A HALF-SENTENCE OF ADMISSION (precedent): his poems span the collection (61 faces) but the full biography sits only at the head of vol-186 (a Chang\'an man; served Xuanzong as a palace guard in youth, only later bending himself to books; eventually prefect of Chuzhou; compared to Tao Qian — 陶韋 exactly once); his exactly-one face in the history snapshot is inside the New Tangshu self-confession list that V110 already quoted (domain [V110], zero reopen, cross-pointed not quoted) — the only way he is present in official history is the historians admitting they lost his deeds. Person node PENDING since V018. Body use-ceiling sixtieth. KNOWN zero honestly recorded (sixty-eighth instance).'


def build():
    L = []
    A = L.append
    A("""-- V112：《滁州西澗》(work-t300-292·韋應物) 四层背景（阶段 D 第 93 首·三框择枝·回环第三例·多源补立第三例）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V111 已执行
--       （work-t300-292 与其 text-work-t300-292-ws 四行（version_code=ws-raw——V018 立此诗走**页面路**：
--       页源 source-ws-t300-292 已 V018 立（复用）；
--       claim-t300-292-text 之 KNOWN 句读式「獨憐幽草澗邊生，……野渡無人舟自橫。」在册零重开不碰——
--       本迁移引带框原面不引句读式；
--       source-zizhi-tongjian-events（V015 立——复用開元二年貶滁面）；
--       person-tang-wei-yingwu（V018 立——PENDING 照登零重开）；
--       **V110 自白面「若韋應物…史家逸其行事」在册零重开**（域[V110]——本迁移互指不引）；
--       **本迁移补立两枚 source-quantangshi-193 + source-quantangshi-186（多源补立第三例——
--       V025 两枚/V099 两枚先例）**；
--       判例在册句（V018 诸句读式、V093/V097/V111 校记诸面、V101–V111 诸面——只对照不重开）。
--
-- 数据源（可复现）：emit_v112.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/滁州西澗.txt（<poem> 带三框面+↑卷193 锚面——两面对入引）
--   +全唐詩 vol193（题锚/收录锚对——回环另一头+76/76 骨架+本体四针全零断言）
--   +全唐詩 vol186（卷首全传面——三衛郎→折節讀書→出爲滁州刺史→稱陶韋）
--   +通鑑 tj-211（開元二年 韋安石案貶官 lists 嶠爲滁州別駕面——window 開元断言）
--   +选本 json（第 292 首）+V018 存储面重建（剥三框拆半==存储四行）
--   +fetch.log（vol193 在册恰一行——链在凭证）
--   +负证（滁州西澗 ws2/qts2/tj0/hist0·野渡無人 ws1 全零余·韋應物 qts61/tj0/hist恰1/ws13·
--   滁州 2/9/4/0·嶠爲滁州別駕恰一·攻陷滁州恰一（只登）·三衛郎/折節讀書/稱陶韋/出爲滁州刺史 各恰一）
--   +既有迁移引文域逐句查重——在册零重开、复用源在册前提、两新源 id 未立前提全部生成时断言。
--   **系年第八十七次判决**：本诗零窗口立年——貶滁面只立该段纪年，诗不借——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（SCENE 带框四行面；CITY ↑锚面+卷193 锚对；
--   WORLD 貶滁面；PERSON vol186 全传面）+ 4 background_line（四句绝句 **1/1/1/1**：scene→1 city→2
--   world→3 person→4，绑 text-work-t300-292-ws 的 4 行）+ **两枚新建 source**（193+186——多源补立
--   第三例）+ 不碰 poetry_text_line。
-- 不做：**不裁决三框两读**（照登 V018 处处取第一枝）；**不给诗铸 time.span、不写 event.name、不挂
--   written_during、零 poetry_relation 行**——见下；**不重开 V110 自白面**（互指不引）；**不引咸通陷滁面**
--   （tj-251 窗口可立而不引——引用预算）；**不替韋應物编正史传**（卷首传是集部事实）。
--
-- 诚实边界（这首的边界是「诗页上留着三个读法，底本是一张空心骨架，正史里他只活在半句认账里」）：
--   * **三框不裁决**：幽/芳、生/行、樹/處——V018 处处取第一枝，本迁移照登；不判任一读对；
--   * **骨架不猜因**：76/76 收录锚而无正文是文库收录方式——不猜为什么不放正文，只登账；
--   * **可窗不引**：tj-251 咸通九年窗口可立（machine 断言立而不引）——陷滁事只登账不入引——
--     （12-04 改注：旧「无年标题」说系 _YEAR_HEAD 窄式伪账；改正后保守选择不变，理由改实）；
--   * **异域不挪**：滁州四域各归各事——不把贬所挪成诗的注脚；
--   * KNOWN 零如实记录（第六十八例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V111
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 111，不含 112
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-292-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-quantangshi-193','source-quantangshi-186');  -- 空（本迁移补立）
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-292',
--     'source-zizhi-tongjian-events');                                  -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-292-ws';  -- 恰 4
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-292-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-292';                                  -- 4（1/1/1/1 绑四行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-292-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_citation WHERE claim_id LIKE 'claim-bg-292-%';  -- 5
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-292'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-292';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-292-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V112_rollback.sql（按 id 全枚举删除；**恰删两枚 source（quantangshi-193/186——本迁移
--   补立）**；ws-t300-292/tongjian-events 系 V018/V015 所立——绝不删；
--   work-t300-292 本体及其 text_line 是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：两枚新建（193 骨架卷页+186 小传卷页——多源补立第三例；余皆复用） ----------')
    NEW_SOURCES = [
        {'id': 'source-quantangshi-193',
         'title': '全唐詩·卷193（維基文庫卷页——快照内为 transclusion 骨架）',
         'author': None,
         'edition': '全唐詩卷一百九十三（维基文库卷页；快照 vol193.txt 2252 chars——76 个==[[标题锚+76 个{{: 收录锚，诗文本体零枚——正文各在独立页上；韋應物诗跨卷，此卷无卷首小传）',
         'url': 'https://zh.wikisource.org/wiki/全唐詩/卷193',
         'rights_note': '御定全唐詩为公有领域古籍；维基文库卷页为整理层（骨架），录入本本身可能需据扫描版校对，核验状态保持 PENDING。',
         'verification_status': 'PENDING',
         'source_kind': 'POETRY_COLLECTION_VOL',
         'reliability': 'MEDIUM'},
        {'id': 'source-quantangshi-186',
         'title': '全唐詩·卷186（維基文庫卷页——卷首存韋應物全传）',
         'author': None,
         'edition': '全唐詩卷一百八十六（维基文库卷页；快照 vol186.txt——卷首小传：京兆長安人·三衛郎事明皇·晚更折節讀書·出爲滁州刺史·稱陶韋；本卷亦收韋應物诗（擬古詩等））',
         'url': 'https://zh.wikisource.org/wiki/全唐詩/卷186',
         'rights_note': '御定全唐詩为公有领域古籍；卷首小传为清编整理层（四库本序传性质），核验状态保持 PENDING。',
         'verification_status': 'PENDING',
         'source_kind': 'POETRY_COLLECTION_VOL',
         'reliability': 'MEDIUM'}]
    # 两枚各一条 guard（check_sources 以 INSERT 语句数计枚——恰新建两枚即两条——V099 先例）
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
            background_rows(BG, 'work-t300-292',
                            {'bg-292-scene': 'SCENE', 'bg-292-city': 'CITY',
                             'bg-292-world': 'WORLD', 'bg-292-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 带框四行面；CITY ↑锚面+卷193 锚对；WORLD 貶滁面；PERSON vol186 全传面） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（四句绝句 1/1/1/1：scene→1 city→2 world→3 person→4） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-292-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(112, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        112, BG, CLAIMS, ['source-quantangshi-193', 'source-quantangshi-186'],
        ['-- V112 精确回滚：只删 V112 插入的行（id 全枚举）。**恰删两枚 source（quantangshi-193/186——',
         '-- 本迁移补立之卷页源，多源补立第三例）**；ws-t300-292/tongjian-events 系 V018/V015 所立——绝不删；',
         '-- work-t300-292 本体及其 text_line 都是 V018 的行，绝不删。'])


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_UP, V193_ANCHOR, TJ_LIAO, V186_BIO]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：带框四行面入引+句读式零重开
    s_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-292-scene')
    if '獨憐{{另|幽|芳}}草' not in s_ex or '野渡無人舟自橫' not in s_ex:
        bad.append('SCENE 带框 <poem> 面未入引文（三框判例硬卡）')
    if s_ex.count('{{另|') != 3:
        bad.append('SCENE 引文框数非三（三框枚举硬卡）')
    if '獨憐幽草澗邊生，……野渡無人舟自橫。' in cited:
        bad.append('V018 句读式重开了——本迁移引带框原面不引句读式')
    # CITY：↑锚+骨架锚对入引
    c_exs = [ex for c, s, _, ex in CITATIONS if c == 'claim-bg-292-city']
    if not any('全唐詩/卷193' in e and '全唐詩·卷193]]' in e for e in c_exs):
        bad.append('CITY ↑底本锚面未入引文（链在判例硬卡）')
    if not any('{{:滁州西澗}}' in e for e in c_exs):
        bad.append('CITY 卷193 骨架锚对未入引文（回环第三例硬卡）')
    # WORLD：貶滁面入引+旧面零重开
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-292-world')
    if '嶠爲滁州別駕' not in w_ex or '貶安石爲沔州別駕' not in w_ex:
        bad.append('WORLD 貶滁面未入引文（同词异域硬卡）')
    if '攻陷滁州' in cited:
        bad.append('咸通陷滁面入引了——tj-251 窗口可立而不引（引用预算）')
    if '終南僧' in cited or '仕宦之疾徑' in cited:
        bad.append('V110 终南诸面重开了——各归各账')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-292-world')
    if '坐标' not in w_loc or '只立' not in w_loc:
        bad.append('WORLD locator 须含「坐标对照」+「只立该段纪年」声明')
    # PERSON：全传面入引+自白面零重开
    p_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-292-person')
    if '三衛郎事明皇' not in p_ex or '折節讀書' not in p_ex:
        bad.append('PERSON 转身面未入引文（集部小传硬卡）')
    if '出爲滁州刺史' not in p_ex or '稱陶韋云' not in p_ex:
        bad.append('PERSON 刺滁+名望面未入引文（硬卡）')
    if '史家逸其行事' in cited:
        bad.append('V110 自白面重开了——互指不引')
    # 两枚新建 source（正反断言；复用源零删除）
    check_sources(sql, rb, ['source-quantangshi-193', 'source-quantangshi-186'],
                  ('source-ws-t300-292', 'source-zizhi-tongjian-events'), bad)
    # 判例只引不重开
    check_not_reopen(cited, (
        '獨憐幽草澗邊生，……野渡無人舟自橫。',      # V018 292 句读式（本迁移引带框原面）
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
        '↑ [[全唐詩/卷147',                        # V111 上指锚面（本迁移上指 193 不撞）
        '{{:新年作 (劉長卿)}}',                    # V111 骨架锚
        '{{:次北固山下}}',                         # V109 骨架收录锚
        '=== [[次北固山下]] ===',                   # V109 骨架锚
        '↑ [[全唐詩/卷131',                        # V110 FAILED 态锚面
        '有司試此題',                              # V110 注事面
        '曰意盡。',                                # V110 意盡面
        '史家逸其行事',                            # V110 自白面（韋應物在其名单内——互指不引）
        '此乃仕宦之疾徑耳',                        # V047/V054 引尽——对后来关闭
        '尚書左丞盧藏用指終南山謂承禎曰',          # V047 疾徑全片
        '李訓素與終南僧宗密善',                    # V110 投宗密面
        '力士，潘州人也',                          # V111 潘州面
        '吳仲孺誣奏',                              # V111 诬奏面
        '{{另|嫦|常}}娥',                          # V104
        '{{另|皆|都}}',                            # V106
        '{{另|春怨|伊州歌}}',                      # V077
        '一作伊州歌',                              # V077
        '曙字文初，',
        '崔顥者，登進士第。',), bad)
    check_shape(BG_LINES, {'bg-292-scene': (1,), 'bg-292-city': (2,),
                           'bg-292-world': (3,), 'bg-292-person': (4,)}, bad)
    check_bgline_count(sql, 'text-work-t300-292-ws', 4, bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-292',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '择枝三框',                 # SCENE 判例
        '恰三枚',                   # SCENE 框账
        '处处取第一枝',             # SCENE 断言语
        '照登不裁决',               # SCENE 边界
        'V111 判例的放大',          # SCENE 谱系
        '正文第二引第六十例',       # SCENE
        '底本回环第三例',           # CITY 判例
        '2252 chars',               # CITY fetch 凭证
        '76/76 骨架',               # CITY 骨架账
        '第三张回环纸',             # CITY 谱系
        '多源补立第三例',           # CITY 源账
        'V025/V099 先例',           # CITY 源谱系
        '恰四面断言',               # WORLD 州账
        '嶠爲滁州別駕',             # WORLD 入引语
        '窗口可立（咸通九年）而不引',  # WORLD 只登语
        '引用预算',                 # WORLD 规矩（12-04 改：窗口可立而不引）
        '治理过',                   # WORLD 三面语
        '坐标对照不坐实',           # WORLD
        '第八十七次判决',           # WORLD
        '小传在另一卷',             # PERSON 判例
        '三衛郎事明皇',             # PERSON 转身面
        '折節讀書',                 # PERSON 转身面
        '转身面',                   # PERSON 判例语
        '稱陶韋',                   # PERSON 名望
        '恰一枚',                   # PERSON 史部恰一
        'V110 已引域[V110]',        # PERSON 互指
        'PENDING 照登零重开',       # PERSON
        'KNOWN 零如实记录第六十八例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 112, bad)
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
              '**三框择枝**（框恰三枚+三框各恰一+剥框拆半==存储四行逐字全同机器断言——V111 单框判例放大'
              '到处处取第一枝+照登不裁决声明）；**底本回环第三例**（↑锚入引+fetch 在册恰一 2252 chars+'
              '76/76 骨架+本体四针全零机器断言——V109/V111 三张回环纸成族）；**多源补立第三例**（193 骨架'
              '卷页+186 小传卷页两枚——回滚恰删两枚断言）；**滁州同词异域**（通鑑恰四面断言+開元貶滁面'
              '入引 window 開元恰一断言+咸通陷滁面 window 咸通九年可立而不引机器断言+2/9/4/0 断言+坐标对照声明入 '
              'locator）；**小传在另一卷+史部恰一**（韋應物 qts61/tj0/hist恰1/ws13 机器断言+vol186 卷首'
              '全传转身面入引断言+三衛郎/折節讀書/稱陶韋/出爲滁州刺史 各恰一断言+自白面域[V110] 互指'
              '不引断言）；V018 句读式零重开断言；负证机器复查六层（题面+诗语零史面+人名恰一+州异域+名望'
              '恰一+骨架，快照变动即中止）；前提全库查重硬卡六件（292 句读式域[V018]/页源在册/tj 源在册/'
              'person 在册/V110 自白面域[V110]/bg id 未立）+十首引句零域断言；四句绝句 **1/1/1/1** 形制'
              '断言；零 KNOWN 反向断言；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
