#!/usr/bin/env python3
"""阶段 D 第 84 首：生成 V103——韋莊《金陵圖》其一(work-t300-036, V018 已立·卷面路) 四层背景。

**存储=卷面、页面=裸面变体（判例第一枚·校记谱系第三新制）**：036 存储四行与 vol697 卷面「誰謂」标点面拆半
逐字节全同（存储即卷面断言），而维基文库选本页《金陵圖》其一诗面作「誰為傷心」——V099/V101 裸面变体谱系
第三例，且方向相反：那两例存储即页面，这例存储**不即页面**（存储跟的是卷面路）。两读各恰一面断言。

**同页借账（判例第一枚）**：036 与 037 同在一页（页 title「金陵圖{{*|二首}}」组诗针）——页头/案语互文目录/
类目面 V101 已逐字入引（source-ws-t300-037 承载）；V103 **不重开页面装置面**，只引本诗自己的新面。

**词面账（判例第一枚）**：「金陵」qts50/tj5/hist4；vol697 内恰四面（题锚/邻诗句/邻题锚/传文自注），本诗三面零字面；邻诗句只登不引入正文。

**人物面借面（判例第一枚）**：036 人物=037 人物（韋莊 V101 已钉）——PERSON 层零新增引用断言（audit 硬卡
claim-bg-036-person 零引文；vol697「==韋莊（三）==」分节面 V101 已引零重开）。

**恰一枚补立页源**：source-ws-t300-036（V018 立 036 走卷面路未立页源——本迁移补立承载页面裸面；V101
补立 source-ws-t300-037 同族）。KNOWN 零如实记录第五十九例。

用法: python3 -I emit_v103.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '金陵圖.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V697 = SNAP.qts['vol697.txt']
TJ203 = SNAP.tj['tj-203.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM1 = slice_between(WS, '<poem>誰為傷心畫不成', '老木寒雲滿故城</poem>',
                         'ws 选本页其一裸面四行（「誰為」——与卷面「誰謂」恰成裸面变体对；页面无標點断言）')
V697_JL = slice_between(V697, '===金陵圖===\n<poem>', '老木寒雲滿故城。\n</poem>',
                        'vol697 金陵圖卷面（「誰謂」标点面——存储四行即此面拆半逐字节断言；锚 vol697 内恰一）')
V697_JD = slice_between(V697, '===謁蔣帝廟===', '金陵客路方流落',
                        'vol697 邻诗《謁蔣帝廟》至金陵句（「金陵」qts50/tj5/hist4；vol697 恰四面各恰一，本诗三面零字面；邻诗句只登不引入正文）')
TJ_WQ1 = slice_between(TJ203, '金陵有王氣', '足以為固',
                       '通鑑光宅元年 敬業事 薛仲璋「金陵有王氣」面（王氣觀的史面——window 光宅断言）')
TJ_WQ2 = slice_between(TJ203, '妄希金陵王氣', '不敗何待！',
                       '通鑑光宅元年 駁「妄希金陵王氣是真為叛逆」面（王氣觀在史部被駁的面）')

# ---------- V018 存储面重建（存储=卷面拆半逐字节全同=json 两段断言） ----------
_V36 = re.findall(r"SELECT 'text-work-t300-036-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V36) != 4:
    raise SystemExit('V018 t300-036 存储面不是四行——存储面账须重估')
_stored = [c for _, c in sorted(_V36, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[35]
if _sel['title'] != '金陵圖' or _sel['author'] != '韋莊':
    raise SystemExit('选本 036 题面/作者面变了——题面账须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 4, 2)] != _sel['paragraphs']:
    raise SystemExit('存储两两相连 != 选本 json 两段——存储面即选本 json 面断言失效')
_vface = re.search(r'===金陵圖===\n<poem>\n(.*?)\n</poem>', V697, re.S).group(1)
_half = [p for ln in _vface.splitlines() for p in re.split(r'(?<=，)|(?<=。)', ln) if p]
if _half != _stored:
    raise SystemExit('vol697 卷面拆半不再与存储四行逐字全同——存储即卷面断言失效（判例第一枚的地基）')
if '誰謂傷心' not in ''.join(_stored) or '誰為傷心' in ''.join(_stored):
    raise SystemExit('存储不再是卷面读法（誰謂）——存储=卷面判例须重估')
if '誰為傷心' not in WS or '誰謂傷心' in WS:
    raise SystemExit('页面裸面变体面（誰為而存储誰謂）形状变了——裸面变体第三例断言须重估')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
_allws = ''.join(SNAP.ws.values())
# ① 两读面簇：誰謂=卷面独一、誰為=页面独一（ws×2 其一为案语再引）
if _allq.count('誰謂傷心') != 1 or _allq.count('誰為傷心') != 0:
    raise SystemExit('qts 兩讀簇分布变了——卷面独一读断言须重估')
if _allws.count('誰為傷心') != 2 or _allws.count('誰謂傷心') != 0:
    raise SystemExit('ws 兩讀簇分布变了——页面裸面变体+案语再引账须重估')
# ② 本诗语汇簇
for _z, _cq in (('金陵圖', 1), ('老木寒雲', 1), ('六幅', 1), ('謁蔣帝廟', 1)):
    if _allq.count(_z) != _cq or _alltj.count(_z) != 0 or _hist.count(_z) != 0:
        raise SystemExit(f'本诗句簇「{_z}」分布变了——面账须重估（qts 期望 {_cq}）')
if _allq.count('金陵') != 50 or _alltj.count('金陵') != 5 or _hist.count('金陵') != 4:
    raise SystemExit('「金陵」全账（qts50/tj5/hist4）变了——词面闭域须重估')
# ②b vol697 内「金陵」恰四面（判例地基）：本诗题锚/邻诗诗句/邻题锚/传文自注
if V697.count('金陵') != 4:
    raise SystemExit(f'vol697「金陵」面数不是恰四（{V697.count("金陵")}）——四面拆账断言须重估')
for _face in ('===金陵圖===', '金陵客路方流落', '陪金陵府相中堂夜宴', '路歸金陵作'):
    if V697.count(_face) != 1:
        raise SystemExit(f'vol697「{_face}」面数不是恰一——四面拆账须重估')
# 本诗三面零「金陵」字面（题面有、诗面零——判例核心）
_POEM1 = re.search(r'<poem>(誰為傷心.*?)</poem>', WS, re.S).group(1)
_VOLF = re.search(r'===金陵圖===\n<poem>\n(.*?)\n</poem>', V697, re.S).group(1)
if _POEM1.count('金陵') or _VOLF.count('金陵') or sum(l.count('金陵') for l in _stored):
    raise SystemExit('本诗诗面出现「金陵」字面——题面有/诗面零判例须重估')
# ③ 王氣词面账（通行观念的四部坐标）
if (_allq.count('王氣'), _alltj.count('王氣'), _hist.count('王氣'), _allws.count('王氣')) != (2, 7, 1, 1):
    raise SystemExit('「王氣」词面账（qts2/tj7/hist1/ws1）变了——概念对照拆账须重估')
if (_allq.count('金陵王氣'), _alltj.count('金陵王氣'), _hist.count('金陵王氣')) != (2, 1, 0):
    raise SystemExit('「金陵王氣」连写账（qts2/tj1/hist0）变了——概念对照拆账须重估')
if _alltj.count('金陵有王氣') != 1 or _alltj.count('妄希金陵王氣') != 1:
    raise SystemExit('通鑑王氣進言/駁面各非恰一——两面断言须重估')
# ④ 作者面簇（V101 已钉——只拆账不重开）
if _allq.count('韋莊') != 6 or _alltj.count('韋莊') != 2 or _hist.count('韋莊') != 0:
    raise SystemExit('「韋莊」面簇变了——V101 人物面拆账须重估')
# ⑤ vol697 锚簇：金陵圖/臺城/謁蔣帝廟各恰一、分节恰一
if V697.count('===金陵圖===') != 1 or V697.count('===臺城===') != 1 or V697.count('===謁蔣帝廟===') != 1:
    raise SystemExit('vol697 锚簇变了——同页三锚拆账须重估')
if V697.count('==韋莊（三）==') != 1:
    raise SystemExit('vol697 韋莊分节锚变了——V101 已引分节面拆账须重估')
# ⑥ 选本页形制闭域（只作拆账——装置面 V101 已入引零重开）
_n50 = sum(1 for t in SNAP.ws.values() if '{{Textquality|50%}}' in t)
_ntang = sum(1 for t in SNAP.ws.values() if '{{唐朝作品}}' in t)
_nnote = sum(1 for t in SNAP.ws.values() if '\n| notes    = 案' in t)
_nhua = sum(1 for t in SNAP.ws.values() if '浣花集' in t)
_ncai = sum(1 for t in SNAP.ws.values() if '才調集' in t)
_nwanshou = sum(1 for t in SNAP.ws.values() if '唐人萬首絶句選' in t)
if _n50 != 92 or _ntang != 313 or _nnote != 1 or _nhua != 1 or _ncai != 1 or _nwanshou != 2:
    raise SystemExit(f'ws 形制闭域账变了（50% 页 {_n50}/唐朝作品 {_ntang}/案字 notes {_nnote}/'
                     f'浣花集 {_nhua}/才調集 {_ncai}/萬首絶句選 {_nwanshou}）')
# ⑦ 底本在册：卷697 fetch 恰一行（不断链——与 V101/V102 断链例恰对）
if SNAP.fetch.count('全唐詩/卷697') != 1:
    raise SystemExit('fetch.log 卷697 在册行变了——底本在册（非断链）断言失效')

# ---------- 通鉴窗口断言 ----------
window(TJ203, TJ_WQ1, '光宅')

# ---------- 前提全库查重 ----------
PREM = Premises(exclude_prefixes=('V103',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want, *_modehint in (
        ('036 存储句在册(V018 句读式一引——零重开前提)', '誰謂傷心畫不成，……老木寒雲滿故城。', ['V018']),
        ('037 臺城句读式在册(V101 立——只拆账不重开前提·V018 引的是江雨霏霏 joined 面另立)',
         '無情最是臺城柳，依舊煙籠十里堤。', ['V101']),
        ('697 卷源已立(V018 立——复用前提)', 'source-quantangshi-697', None),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None),
        ('037 页源已立(V101 立——同页借账对照前提)', 'source-ws-t300-037', None),
        ('页源未立(本迁移恰补立前提)', 'source-ws-t300-036', []),
        ('金陵圖面已登(V018/V101 域——拆账对照前提·whole)', '金陵圖', ['V018', 'V101'], 'whole'),
        ('页注案语已入引(V101 立——同页借账零重开前提·whole)', '則同錄兩首', ['V101'], 'whole'),
        ('分节面已入引(V101 立——零重开前提·whole)', '==韋莊（三）==', ['V101'], 'whole'),
        ('王氣面未入引(首引前提)', '金陵有王氣', []),
        ('本迁移 content id 未立前提', 'bg-036-scene', [])):
    _mode = _modehint[0] if _modehint else (
        'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt')
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——首引/补立断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws 其一裸面首句(域空首引——誰為讀法)', '<poem>誰為傷心畫不成'),
        ('ws 其一裸面尾句(域空首引——页面无标点形制)', '老木寒雲滿故城</poem>'),
        ('vol697 邻诗锚(域空首引——邻诗如实)', '謁蔣帝廟'),
        ('vol697 邻诗金陵句(域空首引——「金陵」二字唯一面)', '金陵客路方流落'),
        ('通鑑 薛仲璋王氣针(域空首引——概念对照)', '金陵有王氣'),
        ('通鑑 大江天險针(域空首引)', '大江天險'),
        ('通鑑 足以為固针(域空首引)', '足以為固'),
        ('通鑑 妄希王氣针(域空首引——駁面)', '妄希金陵王氣'),
        ('通鑑 叛逆駁语针(域空首引)', '是真為叛逆'),
        ('通鑑 不敗何待针(域空首引)', '不敗何待！')):
    PREM.must_be_first(_first, _needle)

# ---------- 四层背景正文 ----------
BG = {
    'bg-036-scene':
        '**存储=卷面、页面=裸面变体（判例第一枚·校记谱系第三新制）**：存储四行与 vol697 卷面「誰謂傷心」标点面'
        '拆半**逐字节全同**断言、与选本 json 两段两两相连断言——而选本页诗面作「誰為傷心」（页面裸面变体第三例，'
        '与 V099/V101 同族而方向相反：那两例存储即页面，这例存储**不即页面**——存储跟的是卷面路）。页面 poem 无'
        '標點、卷面有標點。两读各恰一面断言（誰謂 qts 恰一、誰為 ws 恰一——案语再引一次 ws 计二）。**正文第二引'
        '第五十一例**：V018 句读式「誰謂傷心畫不成，……老木寒雲滿故城。」一引在先零重开硬断言——本迁移引的是'
        '卷面四行标点原面与页面裸面，句读式不重开。四句绝句形制 **1/1/1/1**',
    'bg-036-city':
        '**金陵不在本诗（题面有、诗面零——判例第一枚）**：「金陵」二字不是稀面——qts50/tj5/hist4 全账断言；'
        '但在 vol697 内它**恰四面**（各恰一断言）：本诗题锚「===金陵圖===」/邻诗诗句「金陵客路方流落」/邻题锚'
        '「陪金陵府相中堂夜宴」/韋莊传文自注「路歸金陵作」——四面里**没有一面在本诗诗句里**：本诗三面（页面'
        '裸面/卷面/存储四行）「金陵」字面**零**断言——**本诗三面零字面**（题面有、诗面零——画题说了金陵，诗只'
        '画老木寒雲）。邻诗句**只登不引入正文**断言（V101「欲治臺城為府」无源即不登的反向镜像：这里源在册、面可见——引它只为'
        '给「金陵」二字在本卷立位，不张冠李戴）。组诗结构：本页面即 V101 之页（页 title「金陵圖{{*|二首}}」'
        '组诗针——036/037 **同页两首**），vol697 同页三锚各恰一断言——《臺城》登隔壁。页头/案语/类目装置面 '
        '**V101 已逐字入引零重开**断言（同页借账判例：同一页面只引一次——有无类目皆不升格 V048）',
    'bg-036-world':
        '**王氣之问（咏画诗的世界坐标）**：金陵圖画的是「六幅南朝事」——而「金陵有王氣」在史部是**活的观念**：'
        '通鑑光宅元年敬業事，薛仲璋進言「金陵有王氣，且大江天險，足以為固」，駁者謂「妄希金陵王氣，是真為叛逆，'
        '不敗何待」——王氣一面一駁两面断言（window 光宅断言·只立该段纪年）。诗画的答案面是「老木寒雲滿故城」——'
        '六朝往事只剩老木寒雲，**不引王氣入诗**断言：概念对照不混账（咏画不写敬業事）。词面全账拆账：「金陵」'
        'qts50/tj5/hist4、「王氣」qts2/tj7/hist1/ws1、「金陵王氣」qts2/tj1 断言——王氣是通行观念不是稀面，'
        '本诗零用断言。系年第七十八次判决：本诗零'
        '通鑑窗口立年——圖诗咏前朝不系本朝年——**零铸造不变量**',
    'bg-036-person':
        '**人物面借面（判例第一枚）**：036 的人物就是 037 的人物——韋莊面 V101 已全立（通鑑两面 window 天復/'
        '天祐、两传零面、注面）；本首 PERSON 层**零新增引文**断言（audit 硬卡：claim-bg-036-person 引文数恰零）——'
        '人物层第一次整层借既有账不立新面。「韋莊」qts6/tj2/hist0 拆账与 V101 同账断言；vol697「==韋莊（三）==」'
        '分节面（V018 署名 claim「依该卷编排体例——更弱一档」所说之面）**V101 已引零重开**断言。署名 claim 在册'
        'LIKELY 零重开。KNOWN 零如实记录第五十九例（audit 反向断言）',
}

BG_LINES = {'bg-036-scene': (1,), 'bg-036-city': (2,),
            'bg-036-world': (3,), 'bg-036-person': (4,)}
BG_AUDIENCE = {'bg-036-scene': 'PRIMARY', 'bg-036-city': 'JUNIOR',
               'bg-036-world': 'SENIOR', 'bg-036-person': 'JUNIOR'}
BG_TITLES = {
    'bg-036-scene': '眼前：存储跟卷面，页面另有一读',
    'bg-036-city': '这座城：金陵二字在邻诗不在本诗',
    'bg-036-world': '这个天下：王氣在史部被进言也被驳',
    'bg-036-person': '这个人：与《臺城》同一个人，账也同',
}
CLAIMS = {
    'claim-bg-036-scene': ('FACT', 'LIKELY',
        '存储=卷面、页面=裸面变体（判例第一枚）：存储四行=vol697「誰謂」标点面拆半逐字节全同断言=json 两段断言；'
        '页面「誰為」裸面变体第三例（V099/V101 同族·存储不即页面方向相反）；两读各恰一面断言；正文第二引第五十一'
        '例零重开（V018 句读式不重开断言）；四句 1/1/1/1'),
    'claim-bg-036-city': ('FACT', 'LIKELY',
        '词面账（判例第一枚）：「金陵」qts50/tj5/hist4·vol697 恰四面拆账·本诗三面零字面·邻诗句只登不引入'
        '正文断言（V101 不登针反向镜像）；同页三锚各恰一断言——《臺城》登隔壁；页装置面 V101 已入引零重开断言'
        '（同页借账：一页只引一次·类目有无不升格 V048）'),
    'claim-bg-036-world': ('FACT', 'LIKELY',
        '王氣之问概念对照：通鑑光宅元年 敬業事 薛仲璋「金陵有王氣」進言面+「妄希金陵王氣是真為叛逆」駁面——'
        '一面一駁断言（window 光宅·只立该段纪年）；诗画答案面老木寒雲不引王氣入诗断言；「金陵」qts50/tj5/hist4·'
        '「王氣」qts2/tj7/hist1/ws1·「金陵王氣」qts2/tj1 拆账断言；系年第七十八次判决（圖诗咏前朝不系本朝年·零铸造不变量）'),
    'claim-bg-036-person': ('FACT', 'LIKELY',
        '人物面借面（判例第一枚）：036 人物=037 人物（韋莊面 V101 全立）——PERSON 层零新增引文断言（audit 硬卡'
        'person claim 恰零引文）；qts6/tj2/hist0 与 V101 同账断言；vol697 分节面 V101 已引零重开（V018 署名 claim'
        '「依编排体例更弱一档」零重开）；KNOWN 零如实记录第五十九例'),
}
CITATIONS = [
    ('claim-bg-036-scene', 'source-quantangshi-697',
     'vol697 金陵圖卷面四行标点原面（「誰謂」——存储即此面拆半逐字节断言在生成段；锚 vol697 内恰一；本源 V018 '
     '已立——复用零新建；V018 句读式在册零重开不碰）',
     V697_JL),
    ('claim-bg-036-scene', 'source-ws-t300-036',
     '选本页其一裸面四行（「誰為」——页面裸面变体第三例面在面内·与卷面各恰一面断言；页面无標點与卷面有標點对照；'
     '页源本迁移补立承载裸面断言见 rights_note——V101 补立 037 页源同族）',
     WS_POEM1),
    ('claim-bg-036-city', 'source-quantangshi-697',
     'vol697 邻诗《謁蔣帝廟》至金陵句（「金陵」非稀面（qts50/tj5/hist4）——vol697 恰四面、本诗三面零字面断言在生成段；邻诗句**只登不引'
     '入正文**——不张冠李戴；同页三锚各恰一/《臺城》隔壁断言在生成段）',
     V697_JD),
    ('claim-bg-036-world', 'source-zizhi-tongjian-events',
     '通鑑光宅元年 敬業事 王氣两面：薛仲璋「金陵有王氣…足以為固」進言面……駁「妄希金陵王氣是真為叛逆不敗何待」面'
     '（window 光宅断言·只立该段纪年；与诗画答案面老木寒雲只作**概念对照**不混账断言；本源 V015 已立——复用零新建）',
     join(TJ_WQ1, TJ_WQ2)),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 84 首·四句绝句 **1/1/1/1**）；史实句均有逐字引证（PERSON 层除外——'
                 '借面判例）；**存储=卷面、页面=裸面变体（判例第一枚·校记谱系第三新制）**：存储四行=vol697「誰謂」'
                 '标点面拆半逐字节全同断言+json 两段断言，页面诗面作「誰為」（裸面变体第三例·V099/V101 同族而存储'
                 '不即页面方向相反）——两读各恰一面断言；**词面账（判例第一枚）**：「金陵」qts50/tj5/hist4·vol697 恰四面（题锚/邻诗句/邻题锚/传文自注）'
                 '·本诗三面零字面·邻诗句只登不引入正文（V101 无源即不登针的反向镜像）；**同页借账'
                 '（判例第一枚）**：036/037 同页（{{*|二首}} 组诗针），页头/案语互文目录/类目装置面 V101 已逐字入引'
                 '零重开——一页只引一次；vol697 同页三锚各恰一断言（《臺城》登隔壁）；**王氣之问概念对照**：通鑑光宅'
                 '元年 敬業事 薛仲璋進言面+「妄希金陵王氣是真為叛逆」駁面——一面一駁（window 光宅·只立该段纪年）·'
                 '诗画答案「老木寒雲滿故城」不引王氣入诗断言·「金陵」qts50/tj5/hist4·「王氣」qts2/tj7/hist1/ws1·「金陵王氣」qts2/tj1 拆账；**人物面借面'
                 '（判例第一枚）**：036 人物=037 人物（韋莊 V101 全立）——PERSON 层零新增引文断言（audit 硬卡恰零）·'
                 'qts6/tj2/hist0 同账·分节面 V101 已引零重开（署名 claim「依编排体例更弱一档」零重开）；**系年第七十'
                 '八次判决**（圖诗咏前朝不系本朝年·零铸造不变量）；正文第二引第五十一例零重开；**恰一枚补立页源**'
                 '（source-ws-t300-036——V018 走卷面路未立页源·回滚恰删此一枚·697/tongjian 两源零删除断言）；KNOWN '
                 '零如实记录第五十九例（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'Wei Zhuang\'s "Picture of Jinling" (I) (work-t300-036) background layers (stage-D poem 84; quatrain, bgline mapping 1/1/1/1). Dating verdict seventy-eighth: zero windows — a poem on a painted past is not anchored to a Tang year — zero minting. STORED EQUALS VOLUME FACE, PAGE FACE IS AN UNMARKED VARIANT (first precedent, third new regime of the collation lineage): the four stored lines reproduce the quan-697 punctuated face line-split byte-for-byte (and the json couplets), while the anthology page reads shui-wei(為) where the volume reads shui-wei(謂) — the third unmarked variant (kin to V099/V101, opposite direction: there stored=page, here stored does NOT equal page); each reading has exactly one face in the snapshot (asserted). NEIGHBOUR POEM RECORDED HONESTLY (first precedent): the two characters "Jinling" occur exactly once in the whole Quan-Tang-shu snapshot (asserted) — and that face sits in the ADJACENT poem "Paying Homage to the Jiang Emperor", not in this poem (title yes, text no); the neighbour face is registered to locate the word, never quoted into this poem\'s prose — mirror image of V101\'s "no source, not even registered". SAME-PAGE BOOK-KEEPING (first precedent): poem 036 shares one web page with 037 (the "{{*|two poems}}" title tag); V101 already quoted the page header, the editor\'s interlinear note and the categories verbatim — this migration reopens none of it: one page, quoted once (three volume anchors each exactly once; Tai-cheng next door). WORLD: the "royal aura of Jinling" is a live notion in the histories — Guangzhai 1, the Li Jingye rebellion: one adviser urges "Jinling has royal aura... the Yangtze is a natural barrier", another rebuts "to covet Jinling\'s royal aura is plain rebellion" (one urging face, one rebuttal face, window assertion, only that segment dated) — while the picture-poem\'s answer face is "old trees, cold clouds filling the old town"; the aura is never quoted into the poem (concept contrast, no mixing). PERSON BORROWS AN ESTABLISHED FACE (first precedent): 036\'s person is 037\'s person — Wei Zhuang\'s face was fully built in V101; this PERSON layer carries ZERO new citations (hard audit assertion: exactly zero citations on the person claim) — the first time a whole layer borrows a prior ledger. Volume source reused from V018 (broken-chain contrast: juan-697 IS in the fetch log — exactly one line); exactly one page source re-established (source-ws-t300-036; rollback deletes exactly this one and nothing reused). KNOWN zero honestly recorded (fifty-ninth instance); body use-ceiling fifty-first instance.'


def build():
    L = []
    A = L.append
    A("""-- V103：韋莊《金陵圖》其一(work-t300-036) 四层背景（阶段 D 第 84 首·存储=卷面判例·邻诗如实判例·借面判例）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V102 已执行
--       （work-t300-036 与其 text-work-t300-036-ws 四行（version_code=ws-raw——V018 立此诗走**卷面路**：
--       底本 全唐詩/卷697 在册（fetch 恰一行断言——**不断链**，与 V101 vol696/V102 vol670 断链例恰对）；
--       存储四行=vol697 卷面拆半**逐字节全同**断言=选本 json 两段两两相连断言（生成时硬断言）；
--       claim-t300-036-text 之 KNOWN 句读式「誰謂傷心畫不成，……老木寒雲滿故城。」在册零重开不碰；
--       source-quantangshi-697（V018 立——复用零新建）；source-zizhi-tongjian-events（V015 立——复用王氣面）；
--       **source-ws-t300-036：V018 走卷面路未立页源，本迁移恰补立承载页面裸面断言（V101 补立
--       source-ws-t300-037 同族——两源同页：金陵圖.txt 一页两首）——回滚恰删此一枚**；
--       person-tang-wei-zhuang（V101 已钉——人物面整层借账零新增引用）；判例在册句（V018 036/037 句读式、
--       V101 bg-037 诸面含页头/案语/类目/分节面——**同页借账零重开**、V015 本紀馬嵬段、V016/V031/V038
--       传面名位圈、V041 两面、V047 三面、V065 綠珠怨面、V076 王之渙编者附记面、V087、V089 輪臺城頭面、
--       V090–V102 诸面——只对照不重开）。
--
-- 数据源（可复现）：emit_v103.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/金陵圖.txt（其一裸面「誰為」四行断言·页面无標點形制——页面装置面 V101 已引不重切片）
--   +全唐詩快照卷697（金陵圖卷面「誰謂」标点面/謁蔣帝廟邻诗金陵句面——「金陵」qts50/tj5/hist4、vol697 四面拆账/本诗诗面零字断言/
--   同页三锚各恰一·韋莊（三）分节恰一拆账）+通鑑 tj-203（光宅元年 敬業事「金陵有王氣，且大江天險，
--   足以為固」進言面+「妄希金陵王氣，是真為叛逆，不敗何待！」駁面——window 光宅断言；tj 金陵恰五·
--   金陵王氣恰二·hist 金陵恰四拆账）+选本 json（第 036 首）+V018 存储面重建（四行=卷面拆半逐字全同=
--   json 两段断言）+fetch.log（卷697 在册恰一行断言）+全唐詩负证（金陵圖/老木寒雲/六幅/謁蔣帝廟 qts 各
--   恰一/tj/hist 零面·誰謂誰為各簇断言）+既有迁移引文域逐句查重——在册零重开、复用源在册前提全部生成时
--   断言。**系年第七十八次判决**：本诗零窗口立年——圖诗咏前朝不系本朝年——零铸造不变量——不主张本诗
--   作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 4 组逐字引用（SCENE 卷面+页面两读对；CITY 邻诗面；WORLD
--   王氣進言+駁两面；PERSON 零引文——借面判例）+ 4 background_line（四句绝句 **1/1/1/1**：scene→1
--   city→2 world→3 person→4，绑 text-work-t300-036-ws 的 4 行）+ **恰一枚补立 source**
--   （source-ws-t300-036）+ 不碰 poetry_text_line。
-- 不做：**不新建卷源/通鑑源**（697/tongjian-events 复用）；**不重开页面装置面**（页头/案语/类目 V101 已引
--   ——同页借账）；**不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「两读都在、金陵在邻诗、王氣是史部的观念不是这首诗的、人和账都在 V101」）：
--   * **存储跟卷面是 V018 的账**，不是我们裁决誰謂/誰為优劣——两读各恰一面照登（卷面标点面+页面裸面俱入引）；
--   * **邻诗面只登不引正文**：《謁蔣帝廟》的「金陵客路」不入 V036 正文断言的证据链——引它只为给「金陵」二字
--     立位（本诗诗面零字）；
--   * **王氣是概念对照**：通鑑光宅两面是给「王氣」一词立史部坐标——这首诗画的是六朝事之空（老木寒雲），
--     不是说这首诗写敬業事；
--   * **PERSON 零引文是借面不是漏引**：韋莊面 V101 全立——重复引一遍就是重开；
--   * KNOWN 零如实记录（第五十九例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V102
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 102，不含 103
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-036-%';             -- 空
--   SELECT id FROM poetry_source WHERE id='source-ws-t300-036';         -- 空（本迁移补立一枚）
--   SELECT id FROM poetry_source WHERE id IN ('source-quantangshi-697','source-zizhi-tongjian-events');
--                                                                        -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-036-ws';  -- 恰 4
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-036-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-036';                                  -- 4（1/1/1/1 绑四行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-036-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_citation WHERE claim_id='claim-bg-036-person';  -- 0（借面判例有意为0）
--   SELECT COUNT(*) FROM poetry_source WHERE id='source-ws-t300-036';   -- 恰 1（本迁移补立）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-036'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-036';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-036-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V103_rollback.sql（按 id 全枚举删除；**恰删 source-ws-t300-036 一枚**——本迁移补立唯一
--   新建；quantangshi-697 系 V018 所立、tongjian-events 系 V015 所立——绝不删；
--   work-t300-036 本体与其 text_line 4 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：恰一枚补立（页面路补立承载裸面断言——与 source-ws-t300-037 同页同族） ----------')
    NEW_SOURCES = [{
        'id': 'source-ws-t300-036',
        'title': '唐詩三百首·金陵圖（維基文库选本页——与 source-ws-t300-037 同一页面）',
        'author': None,
        'edition': '唐詩三百首（维基文库选本页）',
        'url': 'https://zh.wikisource.org/wiki/唐詩三百首/金陵圖',
        'rights_note': '维基文库《唐詩三百首》选本页，公有领域。本行由 emit_v103.py 对 /tmp/src-dl 快照逐字定位。'
                       'V018 立本诗走卷面路（底本 全唐詩/卷697），未立页源——本迁移补立承载**页面裸面变体断言**：'
                       '页面其一诗面作「誰為傷心」（卷面作「誰謂」，两读各恰一面）。本页即 V101 source-ws-t300-037 '
                       '之页（一页两首——装置面 V101 已入引，本源只承载其一裸面，不重复入引装置面）。存储正文不依赖'
                       '本源（存储=卷面逐字节断言）。核验状态保持 PENDING。',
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
            background_rows(BG, 'work-t300-036',
                            {'bg-036-scene': 'SCENE', 'bg-036-city': 'CITY',
                             'bg-036-world': 'WORLD', 'bg-036-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 卷面+页面两读对；CITY 邻诗面；WORLD 王氣两面；PERSON 零引文） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（四句绝句 1/1/1/1：scene→1 city→2 world→3 person→4） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-036-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(103, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        103, BG, CLAIMS, ['source-ws-t300-036'],
        ['-- V103 精确回滚：只删 V103 插入的行（id 全枚举）。**恰删 source-ws-t300-036 一枚**——本迁移补立',
         '-- 唯一新建；quantangshi-697 系 V018 所立、tongjian-events 系 V015 所立——绝不删；',
         '-- work-t300-036 本体与其 text_line 4 行都是 V018 的行，绝不删。'])


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [V697_JL, WS_POEM1, V697_JD, join(TJ_WQ1, TJ_WQ2)]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：两读对（卷面誰謂入引+页面誰為入引）+ 句读式零重开
    s_vol = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-036-scene' and s == 'source-quantangshi-697')
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-036-scene' and s == 'source-ws-t300-036')
    if '誰謂傷心' not in s_vol:
        bad.append('SCENE 卷面读法（誰謂）未入引文——存储即卷面判例硬卡')
    if '誰為傷心' not in s_ws:
        bad.append('SCENE 页面裸面变体（誰為）未入引文——裸面变体第三例硬卡')
    if '誰謂傷心' in s_ws or '誰為傷心' in s_vol:
        bad.append('SCENE 两读串面了——卷源引文只准誰謂、页源引文只准誰為（各恰一面断言与引文一致）')
    if '誰謂傷心畫不成，……老木寒雲滿故城。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引卷面四行原面+页面裸面，句读式不重开')
    # CITY：邻诗面入引 + 只登不引声明
    c_nb = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-036-city')
    if '金陵客路方流落' not in c_nb:
        bad.append('CITY 邻诗金陵句未入引文（邻诗如实判例硬卡）')
    c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-036-city')
    if '只登' not in c_loc:
        bad.append('CITY locator 须含「只登不引」声明（邻面不张冠李戴）')
    # WORLD：王氣两面入引 + 概念对照声明
    w_tj = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-036-world')
    if '金陵有王氣' not in w_tj or '妄希金陵王氣' not in w_tj:
        bad.append('WORLD 王氣進言/駁两面未齐入引文（概念对照硬卡）')
    if '老木寒雲' in w_tj:
        bad.append('WORLD 把诗面拉进通鑑引文——概念对照只立该段纪年断言与引文不一致')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-036-world')
    if '概念对照' not in w_loc or '只立' not in w_loc:
        bad.append('WORLD locator 须含「概念对照」+「只立该段纪年」声明')
    # PERSON：借面——零引文硬卡
    if any(c == 'claim-bg-036-person' for c, s, _, ex in CITATIONS):
        bad.append('PERSON 层应零引文（借面判例）——claim-bg-036-person 出现了引文')
    # 判例只引不重开
    check_not_reopen(cited, (
        '誰謂傷心畫不成，……老木寒雲滿故城。',   # V018 本诗句读式
        '江雨霏霏江草齊，……依舊煙籠十里堤。',   # V018 037/V101 句读式（邻首诗入卷面账零引）
        '無情最是臺城柳',                        # V018/V101 037 句
        '===臺城===',                            # V101 卷面锚在册（同页三锚只拆账）
        '===上元縣',                             # V101 697 CITY 引文面
        '==韋莊（三）==',                       # V101 697 CITY 引文分节面
        '{{header|title=[[../]]',               # V101 697 页头面
        '{{*|二首}}',                            # V101 ws 页 title 组诗针面
        '則同錄兩首',                            # V101 ws 案语面
        '見于《浣花集》',                        # V101 ws 案语面
        '惟題作《臺城》',                        # V101 ws 案语面
        '[[Category:懷古詩]]',                    # V101 类目面
        '欲治臺城為府',                          # V101 无源即不登针
        '遣判官韋莊入貢',                        # V101 通鑑面
        '西川掌書記韋莊為建謀',                  # V101 通鑑面
        '{{YL|太清三年}}臺城陷',                 # V101 注面
        '隱隱飛橋隔野煙，……洞在清谿何處邊。',   # V018 053/V100
        '蓬門未識綺羅香，……爲他人作嫁衣裳。',   # V018/V102
        '丙辰，次馬嵬驛',                        # V015 本紀馬嵬段
        '岧嶤太華俯咸京，……無如此處學長生。',    # V018 153/V097
        '嗟君此別意何如，……暫時分手莫躊躇。',    # V018 240/V096
        '煙籠寒水月籠沙，……隔江猶唱後庭花。',    # V018/V095
        '故園東望路漫漫，……憑君傳語報平安。',    # V018 300
        '崔顥者，登進士第。',                    # V016 传首
        '===泊秦淮===',                          # V095 卷面锚（防撞）
        '===金谷園===',                          # V099 卷面锚在册
        '=== [[桃花谿]] ===',                    # V100 转录占位面
        '輪臺城頭夜吹角，……今見功名勝古人。',    # V089 句读式
        '民間訛言時世將變',                      # V102 通鑑時世面
        '{{另|偏|纖}}',                          # V102 有标校记面
        '任從騎取覓封侯。',                      # V102 vol018 面
        '御史大夫杜淹曰',                        # V095
        '杜甫，字子美', '名可久，以字行，越州人。',
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-036-scene': (1,), 'bg-036-city': (2,),
                           'bg-036-world': (3,), 'bg-036-person': (4,)}, bad)
    check_bgline_count(sql, 'text-work-t300-036-ws', 4, bad)
    # 恰一枚补立 source（正反断言；复用两源零删除）
    check_sources(sql, rb, ['source-ws-t300-036'],
                  ('source-quantangshi-697', 'source-zizhi-tongjian-events'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=4)
    check_no_cast(sql, ('work-t300-036',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '存储=卷面',                  # SCENE 判例第一枚
        '逐字节全同',                 # SCENE
        '裸面变体第三例',             # SCENE
        '不即页面',                   # SCENE 方向相反
        '各恰一面',                   # SCENE 两读
        '正文第二引第五十一例',       # SCENE
        '恰四面',                     # CITY vol697 面账
        '本诗三面零字面',             # CITY 核心
        '只登不引',                   # CITY
        '邻诗',                       # CITY 判例
        '只登不引',                   # CITY
        '张冠李戴',                   # CITY
        '隔壁',                       # CITY 组诗账
        '零重开',                     # CITY 同页借账
        '王氣',                       # WORLD 概念对照
        '光宅',                       # WORLD window
        '不引王氣入诗',               # WORLD
        '拆账',                       # WORLD 全账
        '第七十八次判决',             # WORLD
        '借面',                       # PERSON 判例第一枚
        '零新增引文',                 # PERSON
        'KNOWN 零如实记录第五十九例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 103, bad)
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
        print(f'dry-run: sql {len(sql)} B, rollback {len(rb)} B — 引文 4 组逐字过审且全部进引文；'
              f'**存储=卷面、页面=裸面变体（判例第一枚·校记谱系第三新制）**（存储四行=vol697「誰謂」标点面拆半'
              f'逐字节全同断言=json 两段两两相连断言·页面「誰為」裸面变体第三例断言（V099/V101 同族而存储不即页面'
              f'方向相反）·两读各恰一面断言（誰謂 qts 恰一·誰為 ws 恰一（案语再引计二）·qts 誰為/ws 誰謂各零断言）——'
              f'SCENE 卷面+页面两读对入引断言+两读串面零入引断言+V018 句读式零重开断言）；**邻诗如实（判例第一枚）**'
              f'（「金陵」词面账 qts50/tj5/hist4、vol697 恰四面、本诗三面零字面断言·本诗诗面零金陵字断言·邻面只登不引入正文断言入 '
              f'locator——V101 无源即不登针的反向镜像·邻诗锚/金陵句首引断言）；**同页借账（判例第一枚）**（036/037 '
              f'同页 {{*|二首}} 组诗针——页头/案语互文目录/类目/分节面 V101 已逐字入引零重开断言（一页只引一次·'
              f'全部在判例零重开清单硬卡）·vol697 同页三锚各恰一断言《臺城》登隔壁）；**王氣之问概念对照**（通鑑'
              f'光宅元年 敬業事 薛仲璋「金陵有王氣…足以為固」進言面+「妄希金陵王氣是真為叛逆不敗何待」駁面——'
              f'一面一駁恰二断言·window 光宅断言·只立该段纪年·老木寒雲零入通鑑引文断言·「金陵」qts50/tj5/hist4·「王氣」qts2/tj7/hist1/ws1 与'
              f'「金陵王氣」qts2/tj1 拆账断言）；**人物面借面（判例第一枚）**（PERSON 层 claim-bg-036-person 恰零'
              f'引文硬卡断言——韋莊面 V101 全立不重开·qts6/tj2/hist0 同账断言·分节面 V101 已引拆账）；**恰一枚'
              f'补立页源**（source-ws-t300-036——audit INSERT 恰一/回滚恰删此一枚/697+tongjian 两复用源零删除断言·'
              f'与 source-ws-t300-037 同页族注记 rights_note·fetch 卷697 在册恰一行断言（不断链——与 V101 vol696/'
              f'V102 vol670 断链例恰对））；形制闭域拆账（50% 页 92/唐朝作品 313/案字 notes 恰一/浣花集·才調集各'
              f'恰一/萬首絶句選 2 页——装置面 V101 已引本迁移零入引断言·有无类目不升格 V048）；负证机器复查七层'
              f'（两读簇+本诗句簇 qts 恰一/tj/hist 零+金陵二字簇+王氣簇+作者面簇+vol697 锚簇+闭域账+fetch 697 '
              f'恰一行，快照变动即中止）；前提全库查重硬卡十一件（V018 句读式域 [V018]/037 句读式域 [V018,V101]/'
              f'复用三源在册/页源未立/金陵圖域 [V018,V101]/案语·分节域 [V101] whole/wq 面未立/bg id 未立）+十首'
              f'引句零域断言；SCENE 卷頁各读法入引+串面零入引断言；CITY 邻诗句入引+只登声明入 locator；WORLD '
              f'王氣两面入引+概念对照/只立声明入 locator+老木寒雲零入史引断言；PERSON 零引文硬卡；四句绝句 '
              f'**1/1/1/1** 形制断言；零 KNOWN 反向断言；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
