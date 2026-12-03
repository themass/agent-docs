#!/usr/bin/env python3
"""阶段 D 第 89 首：生成 V108——《故行宮》(work-t300-009, 王建·V018 已立·卷面路) 四层背景。

V107（047 页面路）立了同文两立的元稹半边；本迁移立王建半边——但**只立题行面**：
诗文本体在库里已有三本账（V018 存储四行 + V018 句读式 + V107 两原面对），本迁移
引的是**带索引号的题行面**「卷301_23 《故行宮》王建」——索引号本身是一面（V018 立过
去空格的归一化锚「卷301_23故行宮王建」，V107 立过不带号的块面，带号原面至今零域）。

**卷即人（判例）**：vol301 是王建专卷——122 个题面行全署王建（题数==署名数机器断言），
而卷头 author 字段**空欄**（「|author =」恰 23 卷闭域）——卷的作者由各诗署名行自己承载。
**评级两制**：卷首 {{Textquality|25%}} 恰 30 卷闭域（选本卷级评级）——对 V106/V107 页级
75%（恰 162 页）：同是存疑标记，一个打在卷上一个打在页上。

**卷内一作九枚闭域**：vol301 题内（一作…）注恰九枚断言——专卷自己就带九处署名/题面存疑；
其中《山店（一作盧綸詩）》——撞向的盧綸**有传面**（xts203「盧綸字允言」V093 已立零重开），
对 V107 的撞名面（诗人王建史面全零）：**被疑者有无传记，两案对照**。

**两世行宮（判例）**：通鑑「行宮」12 卷 12 面全是活设施——犯行宮（tj-195 貞觀·結社率之乱）、
夜射行宮（tj-196 貞觀·卫士矢及寢庭）、作行宮千餘間（tj-214·该卷零年头不可 window——只登账
不引）；诗里的行宮带「故」「古」二字——古行宮 qts 恰一（只在本诗题面）。同名两世，坐标对照
不坐实。KNOWN 零如实记录第六十四例。零枚新建 source（第十一例）。

用法: python3 -I emit_v108.py --out-sql <path> --out-rollback <path> [--dry-run]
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
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V301 = SNAP.qts['vol301.txt']
TJ195 = SNAP.tj['tj-195.txt']
TJ196 = SNAP.tj['tj-196.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
V301_TITLE = slice_between(V301, '卷301_23', '《故行宮》王建',
                           'vol301 带索引号题行面（索引号+书名号题+署名——V018 归一化锚无空格、V107 块面无号，带号原面首引）')
V301_HEAD = slice_between(V301, '{{Textquality|25%}}', '|notes=}}',
                          'vol301 卷头面（25% 评级+Collection header+author 空欄+前后卷锚——各恰一）')
V301_SHAN = slice_between(V301, '卷301_78', '（一作盧綸詩）》王建',
                          'vol301 《山店（一作盧綸詩）》题行面（卷内九枚一作之一——恰一）')
TJ_F195 = slice_between(TJ195, '結社率恐曉，遂犯行宮', '逾四重幕',
                        '通鑑貞觀 結社率犯行宮面（window 貞觀断言）')
TJ_F196 = slice_between(TJ196, '乃夜射行宮，矢及寢庭者五', '乃夜射行宮，矢及寢庭者五',
                        '通鑑貞觀 卫士夜射行宮面（window 貞觀断言）')

# ---------- V018 存储面重建（009/047 同文两立逐字节全同=本体三本账断言） ----------
def _stored(work):
    rows = re.findall(rf"SELECT 'text-work-{work}-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
    if len(rows) != 4:
        raise SystemExit(f'V018 {work} 存储面不是四行——存储面账须重估')
    return [c for _, c in sorted(rows, key=lambda x: int(x[0]))]
_st09 = _stored('t300-009')
_st47 = _stored('t300-047')
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))
if _sel[8]['title'] != '故行宮' or _sel[8]['author'] != '王建':
    raise SystemExit('选本 009 题面/作者面变了——同文两立断言须重估')
if _st09 != _st47:
    raise SystemExit('009/047 存储四行不再逐字节全同——两立地基失效')
if [''.join(_st09[i:i + 2]) for i in range(0, 4, 2)] != _sel[8]['paragraphs']:
    raise SystemExit('009 存储两两相连 != 选本 json[8] 两段——存储即选本断言失效')
# vol301 本体拆半==009 存储断言（题行面之后的缩进正文）
_i = V301.index('卷301_23 《故行宮》王建')
_body = V301[_i + len('卷301_23 《故行宮》王建 \n\n　'):V301.index('卷301_24', _i)]
_half = [p.strip() for ln in _body.splitlines() for p in re.split(r'(?<=，)|(?<=。)', ln) if p.strip()]
if _half != _st09:
    raise SystemExit('vol301 本体拆半不再与 009 存储四行逐字全同——卷面==存储断言失效')

# ---------- 卷即人机器断言 ----------
_heads = re.findall(r'卷301_(\d+) 《[^》]*》王建', V301)
if len(_heads) != 122 or V301.count('王建') != 122:
    raise SystemExit(f'vol301 题面/署名账变了（题 {len(_heads)}/署 {V301.count("王建")}）——卷即人断言须重估')
_zuosh = re.findall(r'（一作[^）]*）', V301)
if len(_zuosh) != 9:
    raise SystemExit(f'vol301 一作面账变了（{_zuosh}）——九枚闭域断言须重估')
if not V301.startswith('{{Textquality|25%}}'):
    raise SystemExit('vol301 首行 25% 评级面变了——评级断言须重估')

# ---------- 闭域 census（选本卷级） ----------
_q25 = sorted(n for n, t in SNAP.qts.items() if t.startswith('{{Textquality|25%}}'))
_blank = sorted(n for n, t in SNAP.qts.items() if '|author =\n' in t)
if len(_q25) != 30 or len(_blank) != 23:
    raise SystemExit(f'qts 卷级闭域账变了（25% 首行卷 {len(_q25)}/author 空欄卷 {len(_blank)}）')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
_allws = ''.join(SNAP.ws.values())
# ① 「故/古行宮」：带故题面只在选本一处，带古只在诗里
if _allq.count('故行宮') != 1 or _alltj.count('故行宮') != 0 or _hist.count('故行宮') != 0 or _allws.count('故行宮') != 0:
    raise SystemExit('「故行宮」词账（qts恰一/tj0/hist0/ws0）变了——题面字不入市账断言须重估')
if _allq.count('古行宮') != 1 or _alltj.count('古行宮') != 0 or _hist.count('古行宮') != 0 or _allws.count('古行宮') != 1:
    raise SystemExit('「古行宮」词账（qts1/tj0/hist0/ws1）变了——「古」只随诗在册断言须重估')
# ② 「行宮」大词账（V107 同账再对）
if _allq.count('行宮') != 6 or _alltj.count('行宮') != 12 or _hist.count('行宮') != 2 or _allws.count('行宮') != 3:
    raise SystemExit('「行宮」词账（qts6/tj12/hist2/ws3）变了——两世账须重估')
_tjxing = sorted(n for n, t in SNAP.tj.items() if '行宮' in t)
if len(_tjxing) != 12:
    raise SystemExit(f'通鑑行宮 12 卷账变了（{len(_tjxing)} 卷）——两世账须重估')
# ③ 盧綸有传对照
if _allq.count('盧綸') != 44 or _alltj.count('盧綸') != 0 or _hist.count('盧綸') != 4 or _allws.count('盧綸') != 7:
    raise SystemExit('「盧綸」词账（qts44/tj0/hist4/ws7）变了——被疑者有传对照须重估')
if (V301.count('（一作盧綸詩）') != 1 or _allq.count('（一作盧綸詩）') != 1):
    raise SystemExit('「山店一作盧綸詩」恰一账变了——卷内一作断言须重估')
if _hist.count('大暦十') != 1:
    raise SystemExit('「大暦十」hist 恰一账变了——才子群面在册断言须重估')
# ④ 通鑑两面恰一
if _alltj.count('結社率恐曉，遂犯行宮') != 1 or _alltj.count('乃夜射行宮，矢及寢庭者五') != 1:
    raise SystemExit('通鑑行宮两面恰一账变了——两世引证地基须重估')
# ⑤ tj-214 零年头（不可 window——只登账不引的机器根据）
if len([m for m in __import__('emit_common')._YEAR_HEAD.finditer(SNAP.tj['tj-214.txt'])]) != 0:
    raise SystemExit('tj-214 竟有年头——「作行宮千餘間只登账不引」断言须重估')
if SNAP.all_tj.count('作行宮千-{餘}-間') != 1:
    raise SystemExit('tj-214 作行宮面恰一账变了')
# ⑥ 卷301 在册（fetch 恰一行）——009 底本不断链（对 V107 410 无行态）
if SNAP.fetch.count('全唐詩/卷301 -> vol301.txt 9341 chars') != 1:
    raise SystemExit('fetch.log 卷301 在册行变了——不断链对照断言失效')

# ---------- 通鉴窗口断言 ----------
window(TJ195, TJ_F195, '貞觀')
window(TJ196, TJ_F196, '貞觀')

# ---------- 前提全库查重 ----------
PREM = Premises(exclude_prefixes=('V108',))

for _premise, _needle, _want, _mode in (
        ('009 归一化锚在册(V018 立——本迁移零重开前提)', '卷301_23故行宮王建', ['V018'], 'excerpt'),
        ('009 句读式在册(V018 立——正文第二引前提·本迁移不碰)', '寥落古行宮，……閑坐說玄宗。', ['V018'], 'excerpt'),
        ('V107 块面在册(立过即两立对面——本迁移不重开)', '《故行宮》王建 \n\n　　寥落古行宮', ['V107'], 'whole'),
        ('301 卷源已立(V018/V053 引——复用前提)', 'source-quantangshi-301', None, 'whole'),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None, 'whole'),
        ('署名人物面已立(V018 立 PENDING——照登零重开)', 'person-tang-wang-jian', None, 'whole'),
        ('盧綸传面已立(V093 立——有传对照零重开)', '盧綸字允言', None, 'excerpt'),
        ('本迁移 content id 未立前提', 'bg-009-scene', [], 'whole')):
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        PREM.must_be_first(_premise, _needle)
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('vol301 带索引号题行针(域空首引——第三本账)', '卷301_23 《故行宮》王建'),
        ('vol301 卷头 25% 针(域空首引——评级面判例)', '{{Textquality|25%}}'),
        ('vol301 卷头 section 针(域空首引——存證)', '|section=卷三百〇一'),
        ('vol301 卷头尾针(域空首引——存證)', '|notes=}}'),
        ('vol301 山店一作针(域空首引——卷内一作判例)', '卷301_78'),
        ('通鑑 犯行宮针(域空首引——两世判例第一面)', '結社率恐曉，遂犯行宮'),
        ('通鑑 夜射行宮针(域空首引——两世判例第二面)', '乃夜射行宮，矢及寢庭者五')):
    PREM.must_be_first(_first, _needle)

# ---------- 四层背景正文 ----------
BG = {
    'bg-009-scene':
        '**同文两立的王建半边**：本诗在库里已有**三本账**——V018 存储四行（选本 json[8] 两段两两相连'
        '断言）、V018 句读式（正文第二引第五十六例零重开）、V107 两原面对（页面 <poem> 面+vol301 无号块面'
        '逐字节全同断言）——**本迁移零重开正文**，只立第四本：带索引号的题行面「卷301_23 《故行宮》王建」'
        '（V018 的锚是去空格归一化写法——索引号+空格+书名号的卷面原样至今零域断言）。本体拆半==009 存储'
        '四行逐字节全同断言（生成段）——卷面与存储互为镜像，两立各对 json 断言在册不重做',
    'bg-009-city':
        '**卷即人（判例）**：vol301 是王建专卷——122 个题面行全署王建（题数==署名数=122 机器断言），'
        '而卷头 author 字段**空欄**（「|author =」恰 23 卷闭域断言）——选本的卷不声明作者，作者由每首诗'
        '的署名行自己扛。**评级两制**：卷首 {{Textquality|25%}} 恰 30 卷闭域断言——对 V106/V107 的页级 '
        '75%（恰 162 页在册只对照）：同一种存疑，选本打在卷上，文库打在页上。卷头前后卷锚（卷300/卷302）'
        '与 |notes= 空注面同入引断言；底本不断链：fetch 卷301 在册恰一行断言——对 V107 卷410 的无行断链态，'
        '**两立的两半连底本都一有一无**。**零枚新建源（第十一例）**：quantangshi-301/tongjian 复用（回滚零删源断言）',
    'bg-009-world':
        '**两世行宮（判例）**：通鑑「行宮」恰 12 卷 12 面断言全是**活设施**——結社率「遂犯行宮，逾四重幕」+'
        '卫士「乃夜射行宮，矢及寢庭者五」（両面 window 貞觀断言·各恰一断言·只立该段纪年）：行被冲进、'
        '墙被射中、千餘間新建（tj-214 作行宮面——该卷零年头不可 window 机器断言——只登账不引）。诗里的行宮'
        '带「故」「古」二字：**故行宮 qts 恰一（只在本诗题面）、古行宮 qts1/ws1（只在诗里）断言**——「古」'
        '这个字在快照里只随诗在册，通鑑史部全零断言。同名两世：史里的行宮有皇帝、有卫士、有弓箭；诗里的'
        '行宮只有白頭宮女。坐标对照不坐实。系年第八十三次判决：本诗零窗口立年——**零铸造不变量**（通鑑面'
        '自有年，诗不借）',
    'bg-009-person':
        '**卷内一作九枚闭域（署名存疑的卷面制）**：vol301 题内（一作…）注恰九枚断言——专卷自己就带九处'
        '存疑（華清宮/盧綸/司空圖/胡曾…）——署名之乱在王建卷里是常态不是孤例。本次只引一枚：《山店'
        '（一作盧綸詩）》恰一断言——撞向的盧綸**有传面**（xts203 传 V093 已立「盧綸字允言」域在册零重开断言'
        '+大暦十 hist 恰一只登账不引断言）——对 V107 的撞名谱系（诗人王建两唐书无传）：**被疑者有没有传记，'
        '两案并立**。署名面 person-tang-wang-jian V018 已立 PENDING 照登零重开断言——V107 已判：归属之争'
        '不由本迁移系列判决。KNOWN 零如实记录第六十四例（audit 反向断言）',
}

BG_LINES = {'bg-009-scene': (1,), 'bg-009-city': (2,),
            'bg-009-world': (3,), 'bg-009-person': (4,)}
BG_AUDIENCE = {'bg-009-scene': 'PRIMARY', 'bg-009-city': 'JUNIOR',
               'bg-009-world': 'SENIOR', 'bg-009-person': 'JUNIOR'}
BG_TITLES = {
    'bg-009-scene': '眼前：这首诗已有三本账，这里立第四本',
    'bg-009-city': '这座城：卷不写作者，一百二十二首诗自己署名',
    'bg-009-world': '这个天下：史里的行宮有弓箭，诗里的只有宫女',
    'bg-009-person': '这个人：王建卷里，一作是九处不是一处',
}
CLAIMS = {
    'claim-bg-009-scene': ('FACT', 'LIKELY',
        '同文两立王建半边：三本账在册断言（V018 存储四行=json[8] 两段/V018 句读式正文第二引第五十六例'
        '零重开/V107 两原面对逐字节全同）；本迁移只立第四本——带索引号题行面「卷301_23 《故行宮》王建」'
        '（归一化锚去空格——带号原面零域首引断言）；本体拆半==存储断言在生成段；四句绝句 **1/1/1/1**'),
    'claim-bg-009-city': ('FACT', 'LIKELY',
        '卷即人判例：vol301 题数==署名数=122 机器断言+卷头 author 空欄（恰 23 卷闭域断言）；评级两制：'
        '卷首 25% 恰 30 卷闭域断言对页级 75% 恰 162 页在册对照；卷头 section/前后卷锚/空 notes 同入引断言；'
        '底本在册恰一行不断链断言（对 V107 卷410 无行态——两立底本一有一无）；零枚新建源（第十一例）'),
    'claim-bg-009-world': ('FACT', 'LIKELY',
        '两世行宮判例：通鑑行宮恰 12 卷 12 面全活设施断言；犯行宮+夜射行宮两面入引（window 貞觀·各恰一·'
        '只立该段纪年）；作行宮千餘間面 tj-214 零年头不可 window 断言——只登账不引；故行宮 qts恰一/tj0/'
        'hist0/ws0+古行宮 qts1/tj0/hist0/ws1——「古」只随诗在册断言；坐标对照不坐实；系年第八十三次判决·'
        '零铸造不变量'),
    'claim-bg-009-person': ('FACT', 'LIKELY',
        '卷内一作九枚闭域断言（专卷九处存疑是常态）；《山店（一作盧綸詩）》恰一入引断言；被疑者有传对照：'
        '盧綸传面 V093 已立零重开+大暦十 hist 恰一只登账断言——对 V107 撞名谱系（诗人王建无传）两案并立；'
        '署名 PENDING 照登零重开断言；KNOWN 零如实记录第六十四例'),
}
CITATIONS = [
    ('claim-bg-009-scene', 'source-quantangshi-301',
     'vol301 带索引号题行面（索引号+书名号+署名——V018 归一化锚去空格在先零重开、V107 无号块面在先零重开，'
     '带号原面首引断言在生成段；诗文本体零重开——三本账在册；本源 V018 立——复用零新建）',
     V301_TITLE),
    ('claim-bg-009-city', 'source-quantangshi-301',
     'vol301 卷头面（25% 评级恰 30 卷闭域断言+author 空欄恰 23 卷闭域断言在生成段；section/前后卷锚/空'
     'notes 同面入引；页级 75% 162 页在册只对照不重开）',
     V301_HEAD),
    ('claim-bg-009-world', 'source-zizhi-tongjian-events',
     '通鑑貞觀两面：結社率「遂犯行宮，逾四重幕」……卫士「乃夜射行宮，矢及寢庭者五」（window 貞觀断言·'
     '只立该段纪年；tj-214 作行宮千餘間面零年头不引断言见生成段；与诗的空宫只作坐标对照不坐实断言；本源 '
     'V015 已立——复用零新建）',
     join(TJ_F195, TJ_F196)),
    ('claim-bg-009-person', 'source-quantangshi-301',
     'vol301 《山店（一作盧綸詩）》题行面（卷内一作九枚闭域只引其一断言在生成段；盧綸传面 V093 已立零重开'
     '断言见生成段——只引题面不引传面）',
     V301_SHAN),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 89 首·四句绝句 **1/1/1/1**）；史实句均有逐字引证；'
                 '**同文两立的王建半边**：本诗已有三本账在册（V018 存储四行=json[8] 断言/V018 句读式'
                 '正文第二引第五十六例零重开/V107 页面+卷面两原面对逐字节全同断言）——本迁移只立第四本：'
                 '带索引号题行面「卷301_23 《故行宮》王建」（归一化锚去空格——带号原面零域首引断言）+'
                 '本体拆半==存储断言（生成段）；**卷即人（判例）**：122 题面全署王建（题数==署名数断言）'
                 '而卷头 author 空欄（恰 23 卷闭域断言）——作者由署名行自己扛；**评级两制**：卷首 25% 恰 '
                 '30 卷闭域断言对页级 75% 恰 162 页在册对照——存疑打在卷上还是页上；底本在册恰一行不断链'
                 '断言——对 V107 卷410 无行断链态，**两立的两半连底本一有一无**；**两世行宮（判例）**：'
                 '通鑑行宮恰 12 卷 12 面全活设施断言（犯行宮+夜射行宮两面入引·window 貞觀·各恰一·只立该段'
                 '纪年；作行宮千餘間面零年头不可 window——只登账不引断言）；故行宮 qts恰一/古行宮 qts1'
                 '/ws1——「古」只随诗在册通鑑史部全零断言；坐标对照不坐实；系年第八十三次判决·零铸造不变量；'
                 '**卷内一作九枚闭域（署名存疑卷面制）**：专卷九处一作注断言——存疑是常态非孤例；只引'
                 '《山店（一作盧綸詩）》恰一断言——被疑者盧綸有传（V093 已立零重开断言）对 V107 诗人王建'
                 '无传——两案并立；署名 PENDING 照登零重开；**零枚新建源（第十一例）**（两源复用——回滚零删源'
                 '断言）；KNOWN 零如实记录第六十四例（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'The "Former Traveling Palace" (work-t300-009, Wang Jian) background layers (stage-D poem 89; quatrain, bgline 1/1/1/1) — the other half of the double enthronement, with the poem body ZERO-reopened (three ledgers already on file: V018 stored lines, V018 phrased excerpt, V107 verbatim pair). This migration enthrones only the fourth ledger: the indexed title-line 卷301_23 exactly as the volume prints it (V018\'s anchor was the de-spaced normalized form — the raw indexed face had zero domain). THE VOLUME IS THE PERSON: vol301 is a Wang Jian volume — all 122 title-lines signed, while the header\'s author field is blank (exactly 23 such volumes); authorship is carried by each poem''s signature line. TWO GRADING SYSTEMS: the volume-head 25% quality flag (exactly 30 volumes) versus the page-level 75% (162 pages on file) — the same doubt, stamped on the volume or on the page. And the broken-link contrast: vol301 IS in the fetch log (one line) — the two halves of the double enthronement have opposite fates in the acquisition ledger. TWO WORLDS NAMED 行宮: all twelve Tongjian faces are live facilities (a rebel storming the traveling palace, a guardsman shooting arrows into it at night — both 貞觀-windowed, each exactly one; the thousand-palace construction note sits in a volume with no year-heads, registered but not cited), while the poem''s palace carries the word 古/故 — a word that exists in this snapshot only inside poems. Nine 一作 notes inside the single volume (closed set) — signature doubt is the norm in Wang Jian''s volume; the one cited aims at Lu Lun, who DOES have a biography (V093, zero-reopen) — against V107''s poet Wang Jian who has none: two cases side by side. The person node stands PENDING since V018. ZERO NEW SOURCES (eleventh instance). KNOWN zero honestly recorded (sixty-fourth instance).'


def build():
    L = []
    A = L.append
    A("""-- V108：《故行宮》(work-t300-009·王建) 四层背景（阶段 D 第 89 首·同文两立王建半边·卷即人·两世行宮）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V107 已执行
--       （work-t300-009 与其 text-work-t300-009-ws 四行（version_code=ws-raw——V018 立此诗走**卷面路**：
--       source-quantangshi-301 已立在册（复用——本迁移**零枚新建**（第十一例））；
--       claim-t300-009-text 之 KNOWN 句读式「寥落古行宮，……閑坐說玄宗。」在册零重开不碰；
--       V018 归一化锚「卷301_23故行宮王建」在册零重开不碰（本迁移引带索引号原面——两本账）；
--       V107 无号块面「《故行宮》王建 …」与页面 <poem> 面对在册零重开不碰（同文两立对面）；
--       V093 盧綸传面「盧綸字允言」在册零重开不碰（本迁移只引山店题面不引传面）；
--       source-zizhi-tongjian-events（V015 立——复用貞觀两面）；person-tang-wang-jian（V018 立——
--       PENDING 照登零重开）；判例在册句（V018 047 句读式、045/028/036/037/189/048 句读式、V077
--       梨花段与金昌緒诸面、V101–V107 诸面、V015 本紀馬嵬段、V092/V093 大暦十諸面——只对照不重开）。
--
-- 数据源（可复现）：emit_v108.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   全唐詩快照卷301（王建专卷——卷头 25% 面+author 空欄面+带索引号题行面+山店一作面+本体拆半）
--   +通鑑 tj-195/tj-196（貞觀犯行宮/夜射行宮面——window 贞观断言）+tj-214（作行宮面零年头——
--   不引只登账的机器根据）+选本 json（第 009 首）+V018 存储面重建（009/047 逐字节全同+json 两段）
--   +fetch.log（卷301 在册恰一行——不断链）+负证（故行宮 qts恰一/tj0/hist0/ws0·古行宮 qts1/tj0/
--   hist0/ws1·行宮 qts6/tj12/hist2/ws3 12卷·盧綸 qts44/tj0/hist4/ws7·一作盧綸詩恰一·大暦十 hist恰一·
--   122 题==122 署·一作九枚·25% 30卷/author 空欄 23卷闭域）+既有迁移引文域逐句查重——在册零重开、
--   复用两源在册前提全部生成时断言。**系年第八十三次判决**：本诗零窗口立年——通鑑面自有年
--   （貞觀），诗不借——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 4 组逐字引用（SCENE 带索引号题行面；CITY 卷头面；
--   WORLD 通鑑貞觀两面；PERSON 山店一作题行面）+ 4 background_line（四句绝句 **1/1/1/1**：
--   scene→1 city→2 world→3 person→4，绑 text-work-t300-009-ws 的 4 行）
--   + **零枚新建 source**（第十一例——两源复用）+ 不碰 poetry_text_line。
-- 不做：**不新建任何 source**（quantangshi-301/tongjian 两源复用）；**不重开诗文本体**（三本账在册——
--   本迁移零正文引文）；**不铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**；
--   **不合并 009/047、不裁决署名**；**不引盧綸传面**（V093 已立——只登账）。
--
-- 诚实边界（这首的边界是「它的孪生已把正文立了三本账，它只剩面可立」）：
--   * **第四本账不重复第三本**：带索引号题行面≠归一化锚≠无号块面——三写法三本账各有所司；
--   * **拆半断言只活在生成段**：卷面与存储互为镜像是生成时机器断言，不在 SQL 里复制正文；
--   * **25%/75% 两制不换算**：卷级评级与页级评级不可互推——只并立不折算；
--   * **通鑑三面只立两面**：tj-214 零年头不可 window——引之即铸锚——只登账；
--   * **「古」字账不越诗**：故/古行宮通鑑史部全零——诗的字不冒充史的字；
--   * **一作九枚不枚枚引**：闭域计数断言+一枚入引——计数也是证；
--   * KNOWN 零如实记录（第六十四例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V107
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 107，不含 108
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-009-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-quantangshi-301',
--     'source-zizhi-tongjian-events');                                   -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-009-ws';  -- 恰 4
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-009-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-009';                                  -- 4（1/1/1/1 绑四行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-009-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_citation WHERE claim_id LIKE 'claim-bg-009-%';  -- 4
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-009'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-009';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-009-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V108_rollback.sql（按 id 全枚举删除；**零 source 删除**——本迁移零枚新建（第十一例），
--   quantangshi-301/tongjian-events 诸源系 V018/V015 所立——绝不删；
--   work-t300-009 与 work-t300-047 本体及其 text_line 都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：零枚新建（第十一例——两源全复用） ----------')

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
            background_rows(BG, 'work-t300-009',
                            {'bg-009-scene': 'SCENE', 'bg-009-city': 'CITY',
                             'bg-009-world': 'WORLD', 'bg-009-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 带索引号题行面；CITY 卷头面；WORLD 貞觀两面；PERSON 山店一作面） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（四句绝句 1/1/1/1：scene→1 city→2 world→3 person→4） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-009-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(108, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        108, BG, CLAIMS, [],
        ['-- V108 精确回滚：只删 V108 插入的行（id 全枚举）。**零 source 删除**——本迁移零枚新建（第十一例）；',
         '-- quantangshi-301/tongjian-events 系 V018/V015 所立——绝不删；',
         '-- work-t300-009 与 work-t300-047 本体及其 text_line 都是 V018 的行，绝不删。'])


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [V301_TITLE, V301_HEAD, join(TJ_F195, TJ_F196), V301_SHAN]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：题行面入引+正文零重开（本体不入 SQL）
    s_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-009-scene')
    if '卷301_23 《故行宮》王建' not in s_ex:
        bad.append('SCENE 带索引号题行面未入引文（第四本账硬卡）')
    if '寥落古行宮，宮花寂寞紅。' in s_ex or '白頭宮女在' in s_ex:
        bad.append('SCENE 引文混入诗文本体——三本账在册，本迁移零正文引文')
    if '卷301_23故行宮王建' in cited:
        bad.append('V018 归一化锚重开了——本迁移引带号原面，锚不重开')
    if '《故行宮》王建 \n\n　　寥落' in cited:
        bad.append('V107 无号块面重开了——题行面不吞块面')
    if '寥落古行宮，……閑坐說玄宗。' in cited:
        bad.append('V018 句读式重开了')
    # CITY：卷头件入引
    c_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-009-city')
    for tok in ('{{Textquality|25%}}', '{{Collection header', '|author =', '|section=卷三百〇一', '|notes=}}'):
        if tok not in c_ex:
            bad.append(f'CITY 卷头件「{tok}」未入引文（卷即人判例硬卡）')
    if '故行宮' in c_ex:
        bad.append('CITY 引文混入题面——归 SCENE')
    # WORLD：两面入引+声明+第三面不引
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-009-world')
    if '遂犯行宮，逾四重幕' not in w_ex or '夜射行宮，矢及寢庭者五' not in w_ex:
        bad.append('WORLD 通鑑貞觀两面未齐入引文（两世判例硬卡）')
    if '作行宮千' in cited:
        bad.append('tj-214 作行宮面入引了——零年头面不可 window，只登账不引')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-009-world')
    if '坐标' not in w_loc or '只立' not in w_loc:
        bad.append('WORLD locator 须含「坐标对照」+「只立该段纪年」声明')
    # PERSON：山店面入引+传面不引
    p_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-009-person')
    if '《山店（一作盧綸詩）》王建' not in p_ex:
        bad.append('PERSON 山店一作面未入引文（卷内一作判例硬卡）')
    if '盧綸字允言' in cited:
        bad.append('盧綸传面重开了——V093 已立，本迁移只引题面')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-009-person')
    if '零重开' not in p_loc:
        bad.append('PERSON locator 须含「传面已立零重开」声明')
    # 判例只引不重开
    check_not_reopen(cited, (
        '寥落古行宮，……閑坐說玄宗。',            # V018 009/047 句读式
        '卷301_23故行宮王建',                      # V018 009 归一化锚
        '《故行宮》王建 \n\n　　寥落古行宮',      # V107 无号块面
        'header author=元稹',                      # V018 047 作者锚
        '|times=唐',                                # V107 老式 header 面
        '一作王建詩',                              # V107 页注一作面
        '昔日戲言身後意，……貧賤夫妻百事哀。',    # V018/V106 045
        '雲母屏風燭影深，……碧海青天夜夜心。',    # V018/V104 028
        '江雨霏霏江草齊，……依舊煙籠十里堤。',    # V018/V101 037
        '江雨霏霏',                                # V101
        '蓬門未識綺羅香，……爲他人作嫁衣裳。',    # V018/V102 189
        '北斗七星高，……不敢過臨洮。',            # V018/V105 048
        '{{另|嫦|常}}娥',                          # V104
        '{{另|皆|都}}',                            # V106
        '東台監察御史元稹奏攝之',                  # V106
        '言詩則杜甫、李白、元稹',                  # V106
        '{{另|春怨|伊州歌}}',                      # V077
        '一作伊州歌',                              # V077
        '天寶中，哥舒翰爲安西節度使',              # V105
        '南部新書哥舒翰為安西節度使',              # V105
        '上皇愛興慶宮',                            # V107 通鑑面
        '舊宮人皆不能留左右',                      # V107 通鑑面
        '盧綸字允言',                              # V093 传面
        '大暦十',                                  # V092/V093 才子群面
        '丙辰，次馬嵬驛',                          # V015 本紀馬嵬段
        '崔顥者，登進士第。',
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-009-scene': (1,), 'bg-009-city': (2,),
                           'bg-009-world': (3,), 'bg-009-person': (4,)}, bad)
    check_bgline_count(sql, 'text-work-t300-009-ws', 4, bad)
    # 零枚新建 source（正反断言；复用两源零删除）
    check_sources(sql, rb, [],
                  ('source-quantangshi-301', 'source-zizhi-tongjian-events'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=4)
    check_no_cast(sql, ('work-t300-009',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '三本账',                   # SCENE 账目
        '第四本',                   # SCENE 本迁移定位
        '正文第二引第五十六例',     # SCENE
        '拆半==009 存储',           # SCENE 镜像
        '卷即人',                   # CITY 判例
        '题数==署名数=122',         # CITY 机器账
        '恰 23 卷闭域',             # CITY author 空欄
        '恰 30 卷闭域',             # CITY 25%
        '恰 162 页在册',            # CITY 页级对照
        '一有一无',                 # CITY 底本对照
        '零枚新建源（第十一例）',   # CITY 源账
        '两世行宮',                 # WORLD 判例
        '恰 12 卷 12 面',           # WORLD 词账
        'window 貞觀',              # WORLD
        '只立该段纪年',             # WORLD
        '只登账不引',               # WORLD tj-214
        '只在本诗题面',             # WORLD 故行宮
        '第八十三次判决',           # WORLD
        '九枚闭域',                 # PERSON 一作
        '一作盧綸詩',               # PERSON 入引枚
        'PENDING 照登零重开',       # PERSON
        'KNOWN 零如实记录第六十四例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 108, bad)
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
        print('dry-run: sql', len(sql), 'B, rollback', len(rb), 'B — 引文 4 组逐字过审且全部进引文；'
              '**同文两立王建半边**（三本账在册断言（V018 存储=json[8]/V018 句读式正文第二引第五十六例/V107 '
              '两原面对）+本迁移只立带索引号题行面第四本（归一化锚/无号块面零重开断言+正文零入引断言）+本体'
              '拆半==009 存储生成段断言）；**卷即人**（122 题==122 署机器断言+author 空欄恰 23 卷闭域断言+'
              '卷头五件入引断言）；**评级两制**（25% 恰 30 卷闭域断言对页级 75% 恰 162 页在册对照）；**底本'
              '一有一无**（fetch 卷301 在册恰一行断言对 V107 卷410 无行态）；**两世行宮**（通鑑恰 12 卷 12 面'
              '断言+犯行宮/夜射行宮两面入引 window 貞觀各恰一+tj-214 零年头不引断言（机器复查：_YEAR_HEAD '
              '零枚）+「作行宮千」入 cited 即 FAIL 断言）；**古字账**（故行宮 qts恰一/tj0/hist0/ws0+古行宮 '
              'qts1/tj0/hist0/ws1 机器断言）；**卷内一作九枚闭域断言**（regex 计数==9）+山店一作面恰一入引+'
              '盧綸有传对照（qts44/tj0/hist4/ws7+大暦十 hist恰一+「盧綸字允言」入 cited 即 FAIL 断言）；负证'
              '机器复查六层（词账四组+两面恰一+零年头+闭域三 census+卷301 在册行，快照变动即中止）；前提全库'
              '查重硬卡八件（归一化锚域 [V018]/句读式域 [V018]/V107 块面域 [V107]/复用两源+person+盧綸传面'
              '在册/bg id 未立）+七首引句零域断言；四句绝句 **1/1/1/1** 形制断言；零 KNOWN 反向断言；幂等/'
              '宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
