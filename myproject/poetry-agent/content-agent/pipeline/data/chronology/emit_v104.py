#!/usr/bin/env python3
"""阶段 D 第 85 首：生成 V104——李商隱《常娥》(work-t300-028, V018 已立·卷面路) 四层背景。

**校记不入卷路（判例第一枚·校记谱系第四新制）**：本页标题与诗行都带**有标校记** {{另|嫦|常}}（ws 全快照
恰一页断言），而 V018 立此诗走**卷面路**——存储四行=vol540 卷面拆半逐字节全同（跟的是底本「常娥/沈」），
页面的 {{另|}} 与「沉」从未被存储读到。与 V102 恰成对仗：页面路遇标校记取标注首读，卷面路连校记面都不看
——**取不取首读取决于路，不取决于标**。两读面俱入引不裁决。

**名字词账**：「嫦娥」二字在诗集面**全零**——其名三面全在杜甫注（qss）；「常娥」qts5/tj0/hist0；「姮娥」
qts10/hist1；bare「嫦」ws 恰 4（全在本页 {{另|}} 标记里）。

**或言面（判例第一枚）**：xts203「或言英國公世勣之裔孫」——史家自己写的 hedge：世系面带「或言」照登，
我们连 hedge 一起引，不升格成「是」。

**恰一枚补立页源**：source-ws-t300-028（V018 走卷面路未立页源——本页承载 {{另|}} 校记面/沉读页面路）。
KNOWN 零如实记录第六十例。

用法: python3 -I emit_v104.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '常娥.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V540 = SNAP.qts['vol540.txt']
TJ201 = SNAP.tj['tj-201.txt']
QSS4 = SNAP.hist['qss-卷04.txt']
QSS5 = SNAP.hist['qss-卷05.txt']
XTS203 = SNAP.hist['xts-卷203.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>\n雲母屏風燭影深', '碧海青天夜夜心\n</poem>',
                        'ws 选本页 <poem> 四行面（含 {{另|嫦|常}}娥 校记原面+「沉」读——页面无标点断言）')
WS_TITLE = slice_between(WS, '{{header\n| title    = {{另|嫦|常}}娥', '| author   = 李商隱',
                         'ws 页头（title 即 {{另|嫦|常}}娥——标题本身就是有标校记面；author 行恰一）')
WS_CAT = slice_between(WS, '{{唐朝作品}}', '[[Category:唐诗]]',
                       'ws 页尾类目两行面（Category:李商隱 21 页闭域+简体唐诗类目 34 页闭域——有类目不升格 V048）')
V540_CE = slice_between(V540, '==常娥==\n<poem>', '碧海青天夜夜心。\n</poem>',
                        'vol540 常娥卷面（「常娥/沈」底本读——存储四行即此面拆半逐字节断言；锚 vol540 内恰一）')
TJ_BY = slice_between(TJ201, '逸多自言能合不死藥', '上將餌之。',
                      '通鑑總章元年 烏茶國婆羅門盧迦逸多「自言能合不死藥，上將餌之」面（求药之世间事——window 總章）')
QSS_MOON = slice_between(QSS5, '嫦娥託身於月', '是為蟾蜍',
                         '仇注 qss-卷05 引靈憲「嫦娥託身於月是為蟾蜍」面（神话面在注不在集）')
QSS_YI = slice_between(QSS4, '羿請不死之藥於西王母', '奔月是謂蟾蜍',
                       '仇注 qss-卷04「羿請不死之藥於西王母嫦娥竊之奔月是謂蟾蜍」面（偷藥神话 full 面在注）')
XT_HUO = slice_between(XTS203, '或言英國公世勣之裔孫', '或言英國公世勣之裔孫',
                       'xts-卷203 李商隱传「或言英國公世勣之裔孫」面（史家自书的或言 hedge）')

# ---------- V018 存储面重建（存储=卷面拆半逐字节全同=json 两段断言） ----------
_V28 = re.findall(r"SELECT 'text-work-t300-028-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V28) != 4:
    raise SystemExit('V018 t300-028 存储面不是四行——存储面账须重估')
_stored = [c for _, c in sorted(_V28, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[27]
if _sel['title'] != '常娥' or _sel['author'] != '李商隱':
    raise SystemExit('选本 028 题面/作者面变了——题面账须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 4, 2)] != _sel['paragraphs']:
    raise SystemExit('存储两两相连 != 选本 json 两段——存储面即选本 json 面断言失效')
_vface = re.search(r'==常娥==\n<poem>\n(.*?)\n</poem>', V540, re.S).group(1)
_half = [p for ln in _vface.splitlines() for p in re.split(r'(?<=，)|(?<=。)', ln) if p]
if _half != _stored:
    raise SystemExit('vol540 卷面拆半不再与存储四行逐字全同——存储=卷面断言失效（判例地基）')
if '常娥應悔' not in ''.join(_stored) or '曉星沈。' not in ''.join(_stored):
    raise SystemExit('存储不再是卷面读法（常娥/沈）——校记不入卷路判例须重估')
if '{{另|嫦|常}}娥' not in WS or '沉' not in WS or '沈' in WS or '常娥' in WS:
    raise SystemExit('页面校记面形状变了（{{另|嫦|常}}+沉而无裸常娥/沈）——两读对照断言须重估')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
_allws = ''.join(SNAP.ws.values())
# ① 名字词账：嫦娥在诗集全零、只在注；常娥 qts5；姮娥 qts10；bare 嫦 ws 恰 4（全在本页标记里）
if _allq.count('嫦娥') != 0 or _alltj.count('嫦娥') != 0 or _hist.count('嫦娥') != 3:
    raise SystemExit('「嫦娥」词账（qts0/tj0/hist3）变了——名字只在注断言须重估')
if sorted(n for n, t in SNAP.hist.items() if '嫦娥' in t) != ['qss-卷04.txt', 'qss-卷05.txt']:
    raise SystemExit('嫦娥三面落点变了——注面闭域断言须重估')
if _allq.count('常娥') != 5 or _alltj.count('常娥') != 0 or _hist.count('常娥') != 0:
    raise SystemExit('「常娥」词账（qts5/tj0/hist0）变了——底本名断言须重估')
if sorted(n for n, t in SNAP.qts.items() if '常娥' in t) != ['vol017.txt', 'vol539.txt', 'vol540.txt']:
    raise SystemExit('常娥 qts 落点变了——三卷闭域须重估')
if _allq.count('姮娥') != 10 or _hist.count('姮娥') != 1 or _alltj.count('姮娥') != 0:
    raise SystemExit('「姮娥」词账（qts10/tj0/hist1）变了——避讳改名链拆账须重估')
if _allws.count('嫦') != 4 or WS.count('嫦') != 4 or WS.count('{{另|嫦|常}}') != 4:
    raise SystemExit('bare 嫦 全快照恰 4（全在本页标记里）账变了——闭域断言须重估')
if sum(1 for t in SNAP.ws.values() if '{{另|嫦|常}}' in t) != 1:
    raise SystemExit('{{另|嫦|常}} 页闭域不是恰一——本页独一断言须重估')
# ② 灵药词账
if _alltj.count('不死藥') != 1 or _allq.count('不死之藥') != 0 or _hist.count('不死之藥') != 1:
    raise SystemExit('不死藥/不死之藥词账（tj恰一/qts零/hist恰一）变了——WORLD 两面断言须重估')
if _allq.count('靈藥') != 2 or _alltj.count('靈藥') != 1:
    raise SystemExit('靈藥词账（qts2/tj1）变了——WORLD 拆账须重估')
# ③ 作者面簇：本传两面在（与 V101 韋莊相反）、通鑑零面
if _alltj.count('李商隱') != 0:
    raise SystemExit('「李商隱」通鑑面不再是零——与韋莊 V101 对偶断言须重估')
if _hist.count('李商隱') != 7 or SNAP.hist['xts-卷203.txt'].count('李商隱') != 3:
    raise SystemExit('李商隱传面簇（hist7/xts203×3）变了——PERSON 拆账须重估')
if XTS203.count('或言英國公世勣之裔孫') != 1:
    raise SystemExit('xts203「或言」面数不是恰一——或言面判例须重估')
# ④ vol540 锚簇
if V540.count('==常娥==') != 1 or V540.count('常娥') != 3:
    raise SystemExit('vol540 常娥锚簇变了——本卷三面拆账（题锚/本诗/他诗「寶婺搖珠佩」）须重估')
# ⑤ 页面形制闭域
_nvtext = sum(1 for t in SNAP.ws.values() if '{{VH1|' in t)
_ncatli = sum(1 for t in SNAP.ws.values() if '[[Category:李商隱]]' in t)
_ncatjian = sum(1 for t in SNAP.ws.values() if '[[Category:唐诗]]' in t)
_ntang = sum(1 for t in SNAP.ws.values() if '{{唐朝作品}}' in t)
if _nvtext != 24 or _ncatli != 21 or _ncatjian != 34 or _ntang != 313:
    raise SystemExit(f'ws 形制闭域账变了（{{{{VH1| 页 {_nvtext}/Category:李商隱 {_ncatli}/'
                     f'简体唐诗类目 {_ncatjian}/唐朝作品 {_ntang}）')
# ⑥ 底本在册：卷540 fetch 恰一行（不断链）
if SNAP.fetch.count('全唐詩/卷540 -> vol540.txt 18162 chars') != 1:
    raise SystemExit('fetch.log 卷540 在册行变了——底本在册断言失效')

# ---------- 通鉴窗口断言 ----------
window(TJ201, TJ_BY, '總章')

# ---------- 前提全库查重 ----------
PREM = Premises(exclude_prefixes=('V104',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want, *_modehint in (
        ('028 存储句在册(V018 句读式一引——零重开前提)', '雲母屏風燭影深，……碧海青天夜夜心。', ['V018']),
        ('常娥名面已登(V018 域——拆账对照前提·whole)', '常娥', ['V018'], 'whole'),
        ('540 卷源已立(V018 立——复用前提)', 'source-quantangshi-540', None),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None),
        ('仇注卷05源已立(V025 立——复用前提)', 'source-dushi-xiangzhu-05', None),
        ('新唐書源已立(V016 立——复用前提)', 'source-xintangshu-wenyi', None),
        ('028 页源未立(本迁移恰补立前提)', 'source-ws-t300-028', []),
        ('或言面未入引(首引前提)', '或言英國公世勣之裔孫', []),
        ('姮娥面未入引(拆账首引前提)', '姮娥', []),
        ('本迁移 content id 未立前提', 'bg-028-scene', [])):
    _mode = _modehint[0] if _modehint else (
        'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt')
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——首引/补立断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 面首行针(域空首引)', '<poem>\n雲母屏風燭影深'),
        ('ws 有标校记针(域空首引——判例第一枚的面)', '{{另|嫦|常}}娥'),
        ('ws 校记入诗行针(域空首引)', '{{另|嫦|常}}娥應悔偷靈藥'),
        ('ws 沉读页行针(域空首引——与存储沈对照)', '長河漸落曉星沉'),
        ('ws 类目 李商隱 针(域空首引)', '[[Category:李商隱]]'),
        ('ws 简体唐诗类目针(域空首引——34 页闭域)', '[[Category:唐诗]]'),
        ('vol540 常娥锚针(域空首引——新卷面入引)', '==常娥==\n<poem>'),
        ('vol540 卷面尾(域空首引——存證)', '碧海青天夜夜心。\n</poem>'),
        ('通鑑 逸多不死藥针(域空首引——WORLD 史面)', '逸多自言能合不死藥'),
        ('通鑑 上將餌之针(域空首引)', '上將餌之。'),
        ('仇注 嫦娥託身针(域空首引——注面)', '嫦娥託身於月'),
        ('仇注 羿請不死之藥针(域空首引——注面)', '羿請不死之藥於西王母'),
        ('xts 或言裔孫针(域空首引——或言面判例)', '或言英國公世勣之裔孫')):
    PREM.must_be_first(_first, _needle)

# ---------- 四层背景正文 ----------
BG = {
    'bg-028-scene':
        '**校记不入卷路（判例第一枚·校记谱系第四新制）**：本页标题与诗行都带**有标校记** {{另|嫦|常}}（ws 全'
        '快照恰一页断言），而存储四行与 vol540 卷面「常娥/沈」拆半**逐字节全同**断言、与选本 json 两段两两相连'
        '断言——V018 走**卷面路**立此诗，页面的 {{另|}} 标记与「沉」读**从未被存储读到**。与 V102《貧女》恰成'
        '对仗：页面路遇有标校记取标注首读，卷面路连校记面都不看——**取不取首读取决于路，不取决于标**。页面'
        '四行无標點、卷面有標點断言；两读面（校记原面+底本标点面）俱入引不裁决断言。**正文第二引第五十二例**：'
        'V018 句读式「雲母屏風燭影深，……碧海青天夜夜心。」一引在先零重开硬断言。四句绝句形制 **1/1/1/1**',
    'bg-028-city':
        '**名字的词账（这首诗的名字自己有三本账）**：「嫦娥」二字在诗集快照（qts）**全零断言**——其名三面**全在'
        '杜甫注**（qss 卷04/05 恰三面闭域断言）；「常娥」qts5/tj0/hist0 断言（vol017/539/540 三卷闭域——本卷'
        '恰三面：题锚/本诗/他诗「寶婺搖珠佩」拆账）；「姮娥」qts10/hist1 断言（避讳改名链只拆账不重开）。'
        'bare「嫦」ws 全快照**恰 4**断言——全在本页 {{另|}} 标记里（标记外页面不用此字）。页面形制：{{VH1|/'
        '{{Vtext 排式 24 页闭域断言；类目三行**有**类目断言（Category:李商隱 21 页闭域+简体唐诗类目 34 页闭域'
        '——与 V102 无类目页恰对，有无皆不升格 V048）。复用+补立页源账见 rights_note 断言',
    'bg-028-world':
        '**偷靈藥的两面世界坐标**：诗里「應悔偷靈藥」四字之外，快照里有两面——**通鑑面**：總章元年烏茶國婆羅門'
        '盧迦逸多「自言能合不死藥，上將餌之」（tj 全快照「不死藥」**恰一**断言·window 總章断言·只立该段纪年——'
        '史部记的是求药的世间事，不评神话）；**注面**：仇注引靈憲「嫦娥託身於月是為蟾蜍」+卷04「羿請不死之藥於'
        '西王母嫦娥竊之奔月是謂蟾蜍」（qss 恰三面闭域断言——神话面的载体是注家，诗集正文零「嫦娥」断言在 CITY）。'
        '两面只作坐标对照：诗的「悔」是诗的，不以任何一面坐实断言。系年第七十九次判决：本诗零通鑑窗口立年——'
        '咏神话诗不系本朝年——**零铸造不变量**',
    'bg-028-person':
        '**有传而无通鑑（与韋莊 V101 恰成对偶）**：李商隱**两传俱在**（jts-卷190下/xts-卷203——本传面 V016 已'
        '全立：字义山/开成二年进士/随郑亚岭表/大中末废罢郑州病卒/三十六体——零重开断言）而通鑑**零面**：'
        '「李商隱」tj0 断言——韋莊是有通鑑面而无传，李商隱是有传而无通鑑，谱系对偶第三对。**或言面（判例第一枚）**：'
        'xts-卷203 传首「或言英國公世勣之裔孫」恰一断言——**史家自己写的 hedge**：世系说法带「或言」，我们连'
        '「或言」一起照登，不升格成「是」断言。KNOWN 零如实记录第六十例（audit 反向断言）',
}

BG_LINES = {'bg-028-scene': (1,), 'bg-028-city': (2,),
            'bg-028-world': (3,), 'bg-028-person': (4,)}
BG_AUDIENCE = {'bg-028-scene': 'PRIMARY', 'bg-028-city': 'JUNIOR',
               'bg-028-world': 'SENIOR', 'bg-028-person': 'JUNIOR'}
BG_TITLES = {
    'bg-028-scene': '眼前：校记在页面上，存储跟的是底本',
    'bg-028-city': '这座城：这首诗的名字有三本账',
    'bg-028-world': '这个天下：求不死药的人和注灵宪的人',
    'bg-028-person': '这个人：两本史书有他，通鉴没有他',
}
CLAIMS = {
    'claim-bg-028-scene': ('FACT', 'LIKELY',
        '校记不入卷路（判例第一枚）：页面 {{另|嫦|常}} 恰一页断言而存储四行=vol540「常娥/沈」拆半逐字节全同='
        'json 两段断言——V018 卷面路连校记面都不读（与 V102 页面路取首读对仗：取首读取决于路不取决于标）；两读'
        '面俱入引不裁决；正文第二引第五十二例零重开（V018 句读式不重开断言）；四句 1/1/1/1'),
    'claim-bg-028-city': ('FACT', 'LIKELY',
        '名字词账：「嫦娥」qts 全零而 hist 恰三面全在杜甫注断言·「常娥」qts5/tj0/hist0 三卷闭域断言（本卷恰三面'
        '拆账）·「姮娥」qts10/hist1 只拆账·bare 嫦 ws 恰 4 全在标记里断言；{{VH1| 24 页闭域+类目三行有类目断言'
        '（21/34 页闭域——与 V102 无类目恰对不升格 V048）；补立页源一枚断言'),
    'claim-bg-028-world': ('FACT', 'LIKELY',
        '偷靈藥两面坐标：通鑑總章元年逸多「自言能合不死藥上將餌之」（tj 不死藥恰一·window 總章·只立该段纪年）+'
        '仇注引靈憲嫦娥託身面/羿請不死之藥奔月面（qss 三面闭域——神话面载体是注家非诗集）；只作坐标对照不坐实'
        '诗的悔断言；系年第七十九次判决（咏神话诗不系本朝年·零铸造不变量）'),
    'claim-bg-028-person': ('FACT', 'LIKELY',
        '有传而无通鑑（与 V101 韋莊对偶第三对）：jts190下/xts203 两传俱在·本传面 V016 全立零重开·李商隱 tj0 断言；'
        '或言面判例：xts203「或言英國公世勣之裔孫」恰一断言——史家自书 hedge 连 hedge 照登不升格断言；KNOWN 零'
        '如实记录第六十例'),
}
CITATIONS = [
    ('claim-bg-028-scene', 'source-quantangshi-540',
     'vol540 常娥卷面四行标点原面（「常娥/沈」底本读——存储即此面拆半逐字节断言在生成段；锚 vol540 内恰一；本源 '
     'V018 已立——复用零新建；V018 句读式在册零重开不碰）',
     V540_CE),
    ('claim-bg-028-scene', 'source-ws-t300-028',
     '选本页 <poem> 四行面（{{另|嫦|常}}娥校记原面在面内+「沉」读——与存储「沈」恰成两读对照；校记从未被存储读到'
     '断言见生成段；页源本迁移补立承载页面校记面——见 rights_note）',
     WS_POEM),
    ('claim-bg-028-city', 'source-ws-t300-028',
     '页头 title「{{另|嫦|常}}娥」（标题即有标校记面+author 行恰一）……页尾类目两行面（Category:李商隱 21 页闭域'
     '+简体唐诗类目 34 页闭域——有类目不升格 V048；名字词账 qts/hist/ws 闭域断言全在生成段）',
     join(WS_TITLE, WS_CAT)),
    ('claim-bg-028-world', 'source-zizhi-tongjian-events',
     '通鑑總章元年 烏茶國婆羅門盧迦逸多面（「自言能合不死藥，上將餌之」——tj 全快照不死藥恰一断言在生成段；'
     'window 總章断言·只立该段纪年；与诗的偷靈藥只作坐标对照不坐实断言；本源 V015 已立——复用零新建）',
     TJ_BY),
    ('claim-bg-028-world', 'source-dushi-xiangzhu-05',
     '仇注两面：卷05 引靈憲「嫦娥託身於月是為蟾蜍」……卷04「羿請不死之藥於西王母嫦娥竊之奔月是謂蟾蜍」——神话面'
     '在注不在集断言（嫦娥 qts 全零/hist 恰三面全在此两卷断言在生成段；本源 V025 已立——复用零新建）',
     join(QSS_MOON, QSS_YI)),
    ('claim-bg-028-person', 'source-xintangshu-wenyi',
     'xts-卷203 李商隱传首「或言英國公世勣之裔孫」（恰一断言——**或言面判例**：史家自书 hedge 连 hedge 照登不'
     '升格断言；本传其余面 V016 已立零重开；本源 V016 已立——复用零新建）',
     XT_HUO),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 85 首·四句绝句 **1/1/1/1**）；史实句均有逐字引证；**校记不入卷路'
                 '（判例第一枚·校记谱系第四新制）**：本页 {{另|嫦|常}} 校记 ws 恰一页断言，而存储四行=vol540'
                 '「常娥/沈」卷面拆半逐字节全同断言+json 两段断言——V018 卷面路连校记面都不读（与 V102 页面路'
                 '取标注首读恰成对仗：取首读取决于路不取决于标）——两读面俱入引不裁决；**名字词账**：「嫦娥」qts'
                 '全零而 hist 恰三面全在杜甫注断言·「常娥」qts5 三卷闭域（本卷恰三面拆账）·「姮娥」qts10/hist1·'
                 'bare 嫦 ws 恰 4 全在标记里断言；页面 {{VH1| 24 页闭域+有类目断言（21/34 页闭域——与 V102 无类目'
                 '恰对不升格 V048）；**偷靈藥两面坐标**：通鑑總章元年逸多不死藥恰一（window 總章·只立该段纪年）+'
                 '仇注引靈憲託身/奔月面（神话面载体是注家）——只对照不坐实诗的悔断言；**有传而无通鑑**（与 V101 '
                 '韋莊对偶第三对）：两传俱在·V016 本传全立零重开·tj0 断言；**或言面判例**：xts「或言英國公世勣之'
                 '裔孫」恰一——史家自书 hedge 连 hedge 照登不升格；**系年第七十九次判决**（咏神话诗不系本朝年·零'
                 '铸造不变量）；正文第二引第五十二例零重开；**恰一枚补立页源**（source-ws-t300-028——回滚恰删此'
                 '一枚·540/tongjian/仇注/新唐書四复用源零删除断言·fetch 卷540 在册恰一行不断链）；KNOWN 零如实'
                 '记录第六十例（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'Li Shangyin\'s "Chang\'e" (work-t300-028) background layers (stage-D poem 85; quatrain, bgline 1/1/1/1). Dating verdict seventy-ninth: zero windows — a poem on myth is not anchored to a Tang year — zero minting. THE COLLATION MARK NEVER ENTERS THE VOLUME ROAD (first precedent, fourth new regime): the anthology page carries a MARKED variant {{另|嫦|常}} on title and poem line (exactly one such page in ws — asserted), yet the four stored lines equal the juan-540 volume face (常娥/沈) line-split byte-for-byte (and the json couplets) — V018 built this poem via the volume road and never read the page\'s mark; mirror pair of V102 where the page road took the marked first reading: whether the first reading is taken depends on the ROAD, not on the mark; both reading faces quoted, no adjudication. THE NAME\'S THREE LEDGERS: "嫦娥" has ZERO face in the poetry collection (asserted) — its three faces are all in Du Fu\'s commentaries (qss closed domain); "常娥" qts5 across three volumes (this volume exactly three faces: title anchor / this poem / another poem\'s line); "姮娥" qts10 ledger-only; the bare character 嫦 occurs exactly 4 times in all of ws — all inside this page\'s mark. WORLD: two coordinates beside "stole the elixir": Tongjian Zongzhang 1 — the Brahmin Lujiyiduo "claims he can compound the elixir of immortality; the emperor was about to take it" (exactly one 不死藥 face in Tongjian — asserted, window, only that segment dated); the commentaries quote the Lingxian (Chang\'e entrusted her body to the moon) and the Yi-and-the-elixir story — the myth\'s carrier is the commentary, not the collection (zero 嫦娥 in poems, asserted); coordinates only, nothing pins down the poem\'s "regret". PERSON: biographies in BOTH Tang books (fully built in V016, nothing reopened) yet ZERO Tongjian mentions (asserted) — the mirror-pair partner of V101\'s Wei Zhuang (who had Tongjian faces but no biography). THE "SOME SAY" FACE (first precedent): the xts biography opens the lineage claim with "some say he was a descendant of the Duke of Ying, Shiji" — the historians\' own hedge; we quote the hedge and do not promote it to fact. Exactly one page source re-established (source-ws-t300-028; rollback deletes exactly this one; four reused sources zero-deletion — juan-540 IS in the fetch log). KNOWN zero honestly recorded (sixtieth instance); body use-ceiling fifty-second instance.'


def build():
    L = []
    A = L.append
    A("""-- V104：李商隱《常娥》(work-t300-028) 四层背景（阶段 D 第 85 首·校记不入卷路判例·或言面判例）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V103 已执行
--       （work-t300-028 与其 text-work-t300-028-ws 四行（version_code=ws-raw——V018 立此诗走**卷面路**：
--       底本 全唐詩/卷540 在册（fetch 恰一行断言——**不断链**）；存储四行=vol540 卷面「常娥/沈」拆半
--       **逐字节全同**断言=选本 json 两段两两相连断言（生成时硬断言）；claim-t300-028-text 之 KNOWN 句读式
--       「雲母屏風燭影深，……碧海青天夜夜心。」在册零重开不碰；source-quantangshi-540（V018 立——复用）；
--       source-zizhi-tongjian-events（V015 立——复用逸多不死藥面）；source-dushi-xiangzhu-05（V025 立——
--       复用仇注嫦娥两面）；source-xintangshu-wenyi（V016 立——复用或言面）；**source-ws-t300-028：V018 走
--       卷面路未立页源，本迁移恰补立承载页面 {{另|嫦|常}} 校记面（V101/V103 补立页源同族）——回滚恰删此一枚**；
--       person-tang-li-shangyin（V016 已全立——本传面零重开）；判例在册句（V016 李商隱传诸面、V018 028 句读式、
--       V101/V103 韋莊诸面、V102 貧女诸面、V015 本紀馬嵬段、V025 仇注面、V041 两面、V047 三面、V065 綠珠怨面、
--       V076 王之渙编者附记面、V087、V089 輪臺城頭面、V090–V103 诸面——只对照不重开）。
--
-- 数据源（可复现）：emit_v104.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V016/V018 依赖面不断链）：
--   ws-poems/常娥.txt（<poem> 四行含 {{另|嫦|常}}娥 校记原面+沉读断言·title 即校记面·类目三行有类目断言·
--   {{VH1|/{{Vtext 排式 24 页闭域）+全唐詩快照卷540（常娥卷面「常娥/沈」——存储即拆半逐字节断言/本卷常娥
--   恰三面拆账）+通鑑 tj-201（總章元年「逸多自言能合不死藥，上將餌之」——window 總章断言；不死藥 tj 恰一）
--   +仇注 qss-卷04/05（嫦娥託身於月是為蟾蜍/羿請不死之藥於西王母嫦娥竊之奔月——嫦娥 hist 恰三面全在注断言）
--   +xts-卷203（「或言英國公世勣之裔孫」恰一断言——或言面）+选本 json（第 028 首）+V018 存储面重建
--   （四行=卷面拆半逐字全同=json 两段断言）+fetch.log（卷540 在册恰一行断言）+负证（嫦娥 qts/tj 零面·
--   常娥三卷闭域·姮娥 qts10/hist1·bare 嫦 ws 恰 4·不死之藥 qts 零面断言）+既有迁移引文域逐句查重——在册
--   零重开、复用源在册前提全部生成时断言。**系年第七十九次判决**：本诗零窗口立年——咏神话诗不系本朝年——
--   零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 6 组逐字引用（SCENE 卷面+页面校记面两读对；CITY 页头+页尾；
--   WORLD 通鑑逸多面+仇注神话两面；PERSON 或言面一枚）+ 4 background_line（四句绝句 **1/1/1/1**：scene→1
--   city→2 world→3 person→4，绑 text-work-t300-028-ws 的 4 行）+ **恰一枚补立 source**（source-ws-t300-028）
--   + 不碰 poetry_text_line。
-- 不做：**不新建其余 source**（540/tongjian/仇注/新唐書四源复用）；**不给诗铸 time.span、不写 event.name、
--   不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「存储跟底本、校记在页面上、神话在注里、世系带或言」）：
--   * **存储跟卷面是 V018 的路之账**，不是我们裁决常娥/嫦娥、沈/沉优劣——两读面俱入引照登；
--   * **取首读取决于路不取决于标**：V102 页面路取了标注首读，V104 卷面路连标都不看——两条路的账不同，
--     不存在统一的「校记处理规则」，只有「走哪条路读哪张面」；
--   * **神话面在注不在集**：嫦娥三面全在杜甫注——「这首诗写嫦娥」的话由注家面支撑，诗集正文里「嫦娥」二字
--     零面是同一账的另一半；
--   * **或言照登不升格**：xts 自己写「或言」，我们连「或言」引——世系真伪不是本迁移的判决对象；
--   * **通鑑逸多面不坐实诗的悔**：求药是世间事的坐标，不是「嫦娥悔」的史证；
--   * KNOWN 零如实记录（第六十例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V103
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 103，不含 104
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-028-%';             -- 空
--   SELECT id FROM poetry_source WHERE id='source-ws-t300-028';         -- 空（本迁移补立一枚）
--   SELECT id FROM poetry_source WHERE id IN ('source-quantangshi-540','source-zizhi-tongjian-events',
--     'source-dushi-xiangzhu-05','source-xintangshu-wenyi');            -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-028-ws';  -- 恰 4
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-028-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-028';                                  -- 4（1/1/1/1 绑四行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-028-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_citation WHERE claim_id LIKE 'claim-bg-028-%';  -- 6
--   SELECT COUNT(*) FROM poetry_source WHERE id='source-ws-t300-028';   -- 恰 1（本迁移补立）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-028'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-028';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-028-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V104_rollback.sql（按 id 全枚举删除；**恰删 source-ws-t300-028 一枚**——本迁移补立唯一
--   新建；540/tongjian-events/仇注05/新唐書诸源系 V018/V015/V025/V016 所立——绝不删；
--   work-t300-028 本体与其 text_line 4 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：恰一枚补立（页面路补立承载 {{另|嫦|常}} 校记面——V101/V103 同族） ----------')
    NEW_SOURCES = [{
        'id': 'source-ws-t300-028',
        'title': '唐詩三百首·常娥（維基文库选本页——标题即有标校记 {{另|嫦|常}}娥）',
        'author': None,
        'edition': '唐詩三百首（维基文库选本页）',
        'url': 'https://zh.wikisource.org/wiki/唐詩三百首/常娥',
        'rights_note': '维基文库《唐詩三百首》选本页，公有领域。本行由 emit_v104.py 对 /tmp/src-dl 快照逐字定位。'
                       'V018 立本诗走卷面路（底本 全唐詩/卷540），未立页源——本迁移补立承载**页面有标校记面**：'
                       'title 与 <poem> 皆作 {{另|嫦|常}}娥（ws 全快照恰一页），页面读「沉」而存储/卷面作「沈」。'
                       '存储正文不依赖本源（存储=卷面逐字节断言——校记不入卷路判例）。核验状态保持 PENDING。',
        'verification_status': 'PENDING', 'source_kind': 'ANTHOLOGY_PAGE', 'reliability': 'MEDIUM'}]
    A(guard('poetry_source',
            ['id', 'title', 'author', 'edition', 'url', 'rights_note',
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
            background_rows(BG, 'work-t300-028',
                            {'bg-028-scene': 'SCENE', 'bg-028-city': 'CITY',
                             'bg-028-world': 'WORLD', 'bg-028-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 两读对；CITY 页头+页尾；WORLD 通鑑+仇注三面；PERSON 或言面） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（四句绝句 1/1/1/1：scene→1 city→2 world→3 person→4） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-028-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(104, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        104, BG, CLAIMS, ['source-ws-t300-028'],
        ['-- V104 精确回滚：只删 V104 插入的行（id 全枚举）。**恰删 source-ws-t300-028 一枚**——本迁移补立',
         '-- 唯一新建；quantangshi-540/tongjian-events/dushi-xiangzhu-05/xintangshu-wenyi 系 V018/V015/V025/',
         '-- V016 所立——绝不删；work-t300-028 本体与其 text_line 4 行都是 V018 的行，绝不删。'])


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [V540_CE, WS_POEM, join(WS_TITLE, WS_CAT), TJ_BY, join(QSS_MOON, QSS_YI), XT_HUO]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：两读对（卷面常娥/沈入引+页面 {{另|嫦|常}}/沉入引）+ 句读式零重开
    s_vol = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-028-scene' and s == 'source-quantangshi-540')
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-028-scene' and s == 'source-ws-t300-028')
    if '常娥應悔偷靈藥' not in s_vol or '曉星沈' not in s_vol:
        bad.append('SCENE 卷面读法（常娥/沈）未入引文——校记不入卷路判例硬卡')
    if '{{另|嫦|常}}娥' not in s_ws or '曉星沉' not in s_ws:
        bad.append('SCENE 页面校记面（{{另|嫦|常}}/沉）未入引文——页面路对照面硬卡')
    if '常娥' in s_ws or '沈' in s_ws:
        bad.append('SCENE 两读串面了——页源引文只准带标记的嫦读+沉，卷源引文只准常娥+沈')
    if '雲母屏風燭影深，……碧海青天夜夜心。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引卷面原面+页面校记面，句读式不重开')
    # CITY：页面装置入引（标题即校记面+类目两行）
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-028-city')
    for tok in ('| title    = {{另|嫦|常}}娥', '| author   = 李商隱', '[[Category:李商隱]]', '[[Category:唐诗]]'):
        if tok not in c_ws:
            bad.append(f'CITY 页面形制件「{tok[:14]}…」未入引文（页头+页尾硬卡）')
    # WORLD：三面入引 + 坐标对照声明
    w_tj = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-028-world' and s == 'source-zizhi-tongjian-events')
    if '不死藥' not in w_tj or '逸多' not in w_tj:
        bad.append('WORLD 通鑑逸多面未入引文（史面坐标硬卡）')
    w_qss = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-028-world' and s == 'source-dushi-xiangzhu-05')
    if '嫦娥託身於月' not in w_qss or '羿請不死之藥' not in w_qss:
        bad.append('WORLD 仇注神话两面未齐入引文（注面坐标硬卡）')
    w_locs = ' '.join(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-028-world')
    if '坐标' not in w_locs or '只立' not in w_locs:
        bad.append('WORLD locators 须含「坐标对照」+「只立该段纪年」声明')
    # PERSON：或言面入引 + hedge 照登声明
    p_xt = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-028-person')
    if '或言英國公世勣之裔孫' not in p_xt:
        bad.append('PERSON 或言面未入引文（或言面判例硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-028-person')
    if 'hedge' not in p_loc and '或言' not in p_loc:
        bad.append('PERSON locator 须含「或言 hedge 照登不升格」声明')
    # 判例只引不重开
    check_not_reopen(cited, (
        '雲母屏風燭影深，……碧海青天夜夜心。',   # V018 本诗句读式
        '誰謂傷心畫不成，……老木寒雲滿故城。',   # V018 036/V103
        '江雨霏霏江草齊，……依舊煙籠十里堤。',   # V018 037/V101
        '蓬門未識綺羅香，……爲他人作嫁衣裳。',   # V018/V102
        '{{另|偏|纖}}',                          # V102 有标校记面（本页标记是另一枚，不得互串）
        '金陵有王氣',                            # V103 通鑑王氣面
        '妄希金陵王氣',                          # V103 通鑑駁面
        '金陵客路方流落',                        # V103 邻诗面
        '民間訛言時世將變',                      # V102 通鑑時世面
        '任從騎取覓封侯。',                      # V102 vol018 面
        '===謁蔣帝廟===',                        # V103 邻诗锚
        '===臺城===',                            # V101 卷面锚在册
        '無情最是臺城柳',                        # V018/V101 037 句
        '則同錄兩首',                            # V101 ws 案语面
        '遣判官韋莊入貢',                        # V101 通鑑面
        '丙辰，次馬嵬驛',                        # V015 本紀馬嵬段
        '崔顥者，登進士第。',                    # V016 传首
        '李商隐，字义山',                        # V016 旧传简面（只拆账不重开）
        '李商隱字義山',                          # V016 新传首面（只拆账不重开）
        '開成二年，方登進士第',                  # V016 jts 面（防撞）
        '开成二年，方登进士第',                  # V016 jts 简面
        '亞謫循州，商隱從之',                    # V016 xts 面
        '府罷，客滎陽，卒。',                    # V016 xts 卒面
        '===泊秦淮===',                          # V095 卷面锚（防撞）
        '===金谷園===',                          # V099 卷面锚在册
        '=== [[桃花谿]] ===',                    # V100 转录占位面
        '輪臺城頭夜吹角，……今見功名勝古人。',    # V089 句读式
        '御史大夫杜淹曰',                        # V095
        '杜甫，字子美', '名可久，以字行，越州人。',
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-028-scene': (1,), 'bg-028-city': (2,),
                           'bg-028-world': (3,), 'bg-028-person': (4,)}, bad)
    check_bgline_count(sql, 'text-work-t300-028-ws', 4, bad)
    # 恰一枚补立 source（正反断言；复用四源零删除）
    check_sources(sql, rb, ['source-ws-t300-028'],
                  ('source-quantangshi-540', 'source-zizhi-tongjian-events',
                   'source-dushi-xiangzhu-05', 'source-xintangshu-wenyi'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=6)
    check_no_cast(sql, ('work-t300-028',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '校记不入卷路',               # SCENE 判例第一枚
        '逐字节全同',                 # SCENE
        '恰一页',                     # SCENE 校记闭域
        '取决于路，不取决于标',       # SCENE 对仗判据
        '正文第二引第五十二例',       # SCENE
        '全零断言',                   # CITY 嫦娥集部零面
        '全在杜甫注',                 # CITY 名字账
        '恰 4',                       # CITY bare 嫦
        '恰三面',                     # CITY 本卷拆账
        '不升格',                     # CITY V048
        '恰一',                       # WORLD 不死藥恰一
        'window 總章',                # WORLD
        '只立该段纪年',               # WORLD
        '坐标对照',                   # WORLD 不坐实
        '第七十九次判决',             # WORLD
        '对偶',                       # PERSON 与 V101 对偶
        '两传俱在',                   # PERSON
        'tj0 断言',                   # PERSON 通鑑零面
        '或言面',                     # PERSON 判例第一枚
        'hedge',                      # PERSON 照登不升格
        'KNOWN 零如实记录第六十例',   # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 104, bad)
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
        print(f'dry-run: sql {len(sql)} B, rollback {len(rb)} B — 引文 6 组逐字过审且全部进引文；'
              f'**校记不入卷路（判例第一枚·校记谱系第四新制）**（页面 {{另|嫦|常}} 恰一页断言（{{{{VH1| 24 页闭域'
              f'另一记）而存储四行=vol540「常娥/沈」拆半逐字节全同断言=json 两段两两相连断言——V018 卷面路连页面'
              f'校记面都不读（与 V102 页面路取标注首读恰成对仗：取首读取决于路不取决于标）——SCENE 两读对入引断言'
              f'+串面零入引断言（页源引文无常娥/沈、卷源引文无标记/沉）+V018 句读式零重开断言）；**名字词账**'
              f'（嫦娥 qts/tj 全零而 hist 恰三面全在 qss 两卷闭域断言·常娥 qts5 三卷闭域断言（本卷恰三面：题锚/'
              f'本诗/他诗寶婺搖珠佩拆账）·姮娥 qts10/hist1 只拆账·bare 嫦 ws 恰 4 全在本页标记里断言——标记外页面'
              f'不用此字）；页面形制（{{{{VH1|/{{{{Vtext 24 页闭域·类目三行有类目断言 Category:李商隱 21/简体唐诗 34'
              f' 页闭域——与 V102 无类目页恰对·有无皆不升格 V048）；**偷靈藥两面坐标**（通鑑總章元年逸多「自言能'
              f'合不死藥上將餌之」——不死藥 tj 恰一断言·window 總章·只立该段纪年；仇注引靈憲託身面+羿請不死之藥奔月'
              f'面——神话面载体是注家断言；坐标对照不坐实诗的悔断言）；**有传而无通鑑**（与 V101 韋莊对偶第三对：'
              f'jts190下/xts203 两传俱在·V016 本传全立零重开断言·李商隱 tj 恰零断言）；**或言面（判例第一枚）**'
              f'（xts203「或言英國公世勣之裔孫」恰一入引——史家自书 hedge 连 hedge 照登不升格断言）；**恰一枚补立'
              f'页源**（source-ws-t300-028——audit INSERT 恰一/回滚恰删此一枚/复用四源 540+tongjian+仇注05+新唐書'
              f'零删除断言·fetch 卷540 在册恰一行断言不断链）；负证机器复查七层（名字四账+灵药词账+作者面簇 tj0'
              f'+vol540 锚簇+闭域账 24/21/34/313+bare 嫦 恰 4+fetch 540 恰一行，快照变动即中止）；前提全库查重硬卡'
              f'十件（V018 句读式域 [V018]/常娥域 [V018]/复用四源在册/页源未立/或言·姮娥·bg id 未立）+十三首引句'
              f'零域断言；SCENE 卷頁各读法入引+串面零入引断言；CITY 四形制件入引；WORLD 三面入引+坐标/只立声明入 '
              f'locator；PERSON 或言面入引+hedge 声明入 locator；四句绝句 **1/1/1/1** 形制断言；零 KNOWN 反向断言；'
              f'幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
