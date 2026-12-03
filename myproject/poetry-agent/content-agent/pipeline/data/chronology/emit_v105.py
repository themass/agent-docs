#!/usr/bin/env python3
"""阶段 D 第 86 首：生成 V105——西鄙人《哥舒歌》(work-t300-048, V018 已立·卷面路) 四层背景。

**同面两注三差（判例第一枚·注面变体）**：本页诗行与 vol784 卷面诗行**逐字节全同**（页面零校记断言——
校记谱系第三对：V102 页面有标取首读、V104 有标不入存储、V105 页面零标），但承载此诗由来的**同一条注**
在三面各有转写：页注「哥舒翰**爲**安西節度使…甚著威令**。**故西鄙人歌此**：**」/ 卷注 <ref>「哥舒翰**為**
安西節度使…甚著威令**，**故西鄙人歌此**。**」/ 仇注引《南部新書》「…西鄙人**歌曰**北斗七星高哥舒夜帶刀
**吐蕃總殺盡更築兩重壕**」——**注也是文本，也有变体面**。

**異句在注不在页**：注引面比集部与选本多出两句「吐蕃總殺盡」「更築兩重壕」——此两句 qts 全零/ws 全零/
hist **恰一**（只在 qss-卷03）。异文不藏在页面校记标记里，藏在**他书引诗**里。

**署名即描述（判例第一枚）**：「西鄙人」不是姓名，是「西部边地之人」——qts2/ws2/tj0/hist恰一（只在注引
「西鄙人歌曰」）；史部传面全零断言；person-tang-xibi-ren V018 已立 PENDING 归属零重开。KNOWN 零第六十一例。

**恰一枚补立页源**：source-ws-t300-048（V018 走卷面路未立页源——本页承载页注面/Textquality 装置）。

用法: python3 -I emit_v105.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '哥舒歌.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V784 = SNAP.qts['vol784.txt']
TJ217 = SNAP.tj['tj-217.txt']
QSS3 = SNAP.hist['qss-卷03.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>\n北斗七星高', '不敢過臨洮。\n</poem>',
                        'ws 选本页 <poem> 四行标点面（与 vol784 卷面诗行逐字节全同断言在生成段）')
WS_HEAD = slice_between(WS, '{{header\n| title    = 哥舒歌', '西鄙人歌此：',
                        'ws 页头装置+页注面（title/author/Textquality|75%/「爲」体页注——锚各恰一）')
V784_CE = slice_between(V784, '===哥舒歌<ref>', '不敢過臨洮。\n</poem>',
                        'vol784 哥舒歌带 <ref> 注面（「為」体卷注+四行——存储即四行拆半逐字节断言；锚 vol784 内恰一）')
TJ_GONG = slice_between(TJ217, '哥舒翰亦為其部將論功', '皋蘭府都督渾惟明並加',
                        '通鑑天寶十三載 哥舒翰為部將論功面（「臨洮太守成如璆」在面内——window 天寶）')
QSS_NB = slice_between(QSS3, '南部新書哥舒翰為安西節度使', '更築兩重壕',
                       '仇注引《南部新書》全面（「西鄙人歌曰」+四行+異句兩行——全快照恰一）')

# ---------- V018 存储面重建（存储=页面面=卷面 三面诗行全同=json 两段断言） ----------
_V48 = re.findall(r"SELECT 'text-work-t300-048-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V48) != 4:
    raise SystemExit('V018 t300-048 存储面不是四行——存储面账须重估')
_stored = [c for _, c in sorted(_V48, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[47]
if _sel['title'] != '哥舒歌' or _sel['author'] != '西鄙人':
    raise SystemExit('选本 048 题面/作者面变了——题面账须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 4, 2)] != _sel['paragraphs']:
    raise SystemExit('存储两两相连 != 选本 json 两段——存储面即选本 json 面断言失效')
_vface = re.search(r'===哥舒歌<ref>.*?</ref>===\n<poem>\n(.*?)\n</poem>', V784, re.S).group(1)
_wface = re.search(r'<poem>\n(.*?)\n</poem>', WS, re.S).group(1)
if _vface != _wface:
    raise SystemExit('页面诗行不再与卷面诗行逐字节全同——同面断言（校记谱系第三对地基）失效')
_half = [p for ln in _vface.splitlines() for p in re.split(r'(?<=，)|(?<=。)', ln) if p]
if _half != _stored:
    raise SystemExit('卷面拆半不再与存储四行逐字全同——存储=卷面断言失效')
if WS.count('{{另|') != 0:
    raise SystemExit('页面出现校记标记——V105 零校记面（第三对）断言须重估')

# ---------- 注面三差机器断言（同一条注、三面转写） ----------
if '哥舒翰爲安西節度使' not in WS or '威令。故西鄙人歌此：' not in WS:
    raise SystemExit('页注转写面（爲/。故/歌此：）变了——注面三差判例须重估')
if '哥舒翰為安西節度使' not in V784 or '威令，故西鄙人歌此。' not in V784:
    raise SystemExit('卷注转写面（為/，故/歌此。）变了——注面三差判例须重估')
if '哥舒翰為安西節度使控地數千里甚著威令西鄙人歌曰' not in QSS3:
    raise SystemExit('注引转写面（無標點+歌曰）变了——注面三差判例须重估')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
_allws = ''.join(SNAP.ws.values())
# ① 異句两行：集部/选本全零，只在注引恰一
for tok in ('吐蕃總殺盡', '更築兩重壕'):
    if _allq.count(tok) != 0 or _allws.count(tok) != 0 or _hist.count(tok) != 1:
        raise SystemExit(f'異句「{tok}」账（qts0/ws0/hist恰一）变了——異句在注不在页判例须重估')
if sorted(n for n, t in SNAP.hist.items() if '更築兩重壕' in t) != ['qss-卷03.txt']:
    raise SystemExit('異句落点不是恰 qss-卷03——闭域断言须重估')
if _hist.count('歌曰北斗七星高') != 1 or _allq.count('歌曰北斗七星高') != 0 or _allws.count('歌曰北斗七星高') != 0:
    raise SystemExit('注引「歌曰」动词面账变了——歌曰/歌此两面断言须重估')
# ② 署名账：西鄙人 qts2（vol784 两处）/tj0/hist1/ws2
if _allq.count('西鄙人') != 2 or _alltj.count('西鄙人') != 0 or _hist.count('西鄙人') != 1 or _allws.count('西鄙人') != 2:
    raise SystemExit('「西鄙人」署名账（qts2/tj0/hist1/ws2）变了——署名即描述判例须重估')
if V784.count('西鄙人') != 2 or WS.count('西鄙人') != 2:
    raise SystemExit('西鄙人两面落点（卷面作者节+卷注/页注+author 字段）变了——拆账须重估')
if any('西鄙人' in t for n, t in SNAP.hist.items() if n.startswith(('jts-', 'xts-'))):
    raise SystemExit('史部传面不再是零——署名即描述断言须重估')
# ③ 歌主账：哥舒翰 qts4/tj23/hist15/ws1；臨洮 qts18/tj10/hist2/ws4
if _allq.count('哥舒翰') != 4 or _alltj.count('哥舒翰') != 23 or _hist.count('哥舒翰') != 15 or _allws.count('哥舒翰') != 1:
    raise SystemExit('「哥舒翰」词账（qts4/tj23/hist15/ws1）变了——歌主三面拆账须重估')
if _allq.count('臨洮') != 18 or _alltj.count('臨洮') != 10 or _hist.count('臨洮') != 2 or _allws.count('臨洮') != 4:
    raise SystemExit('「臨洮」词账（qts18/tj10/hist2/ws4）变了——诗之地的史面拆账须重估')
# ④ vol784 锚簇
if V784.count('==西鄙人{{*|詩一首}}==') != 1 or V784.count('===哥舒歌<ref>') != 1 or V784.count('哥舒歌') != 1:
    raise SystemExit('vol784 哥舒歌锚簇变了——本卷独一首断言须重估')
# ⑤ 页面装置闭域账
_nqual = sum(1 for t in SNAP.ws.values() if '{{Textquality' in t)
_n75 = sum(1 for t in SNAP.ws.values() if '{{Textquality|75%}}' in t)
_nonli = sum(1 for t in SNAP.ws.values() if '<onlyinclude>' in t)
_ntang = sum(1 for t in SNAP.ws.values() if '[[Category:唐詩]]' in t)
_nwue = sum(1 for t in SNAP.ws.values() if '[[Category:五言絕句]]' in t)
if _nqual != 283 or _n75 != 162 or _nonli != 315 or _ntang != 255 or _nwue != 23:
    raise SystemExit(f'ws 装置闭域账变了（Textquality 页 {_nqual}/75% 页 {_n75}/onlyinclude 页 {_nonli}/'
                     f'Category:唐詩 {_ntang}/五言絕句 {_nwue}）')
# ⑥ 底本在册：卷784 fetch 恰一行（不断链）
if SNAP.fetch.count('全唐詩/卷784 -> vol784.txt 5369 chars') != 1:
    raise SystemExit('fetch.log 卷784 在册行变了——底本在册断言失效')

# ---------- 通鉴窗口断言 ----------
window(TJ217, TJ_GONG, '天寶')

# ---------- 前提全库查重 ----------
PREM = Premises(exclude_prefixes=('V105',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want, *_modehint in (
        ('048 存储句在册(V018 句读式一引——零重开前提)', '北斗七星高，……不敢過臨洮。', ['V018']),
        ('048 作者锚在册(V018 署名引——零重开前提)', '==西鄙人====', ['V018']),
        ('784 卷源已立(V018 立——复用前提)', 'source-quantangshi-784', None),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None),
        ('仇注卷03源已立(V089 立——复用前提)', 'source-dushi-xiangzhu-03', None),
        ('署名人物面已立(V018 立 PENDING——复用零重开前提)', 'person-tang-xibi-ren', None),
        ('048 页源未立(本迁移恰补立前提)', 'source-ws-t300-048', []),
        ('異句未入引(首引前提——判例地基)', '吐蕃總殺盡更築兩重壕', []),
        ('注引面未入引(首引前提)', '南部新書哥舒翰為安西節度使', []),
        ('本迁移 content id 未立前提', 'bg-048-scene', [])):
    _mode = _modehint[0] if _modehint else (
        'whole' if (_needle.startswith('source-') or _needle.startswith('bg-') or _needle.startswith('person-')) else 'excerpt')
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        PREM.must_be_first(_premise, _needle)
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws 页注爲体针(域空首引——注面三差之页面)', '天寶中，哥舒翰爲安西節度使'),
        ('ws 页注歌此冒号针(域空首引)', '西鄙人歌此：'),
        ('ws poem 面首行针(域空首引)', '<poem>\n北斗七星高'),
        ('ws poem 面尾针(域空首引——存證)', '不敢過臨洮。\n</poem>'),
        ('vol784 题锚针(域空首引——带 ref 注面)', '===哥舒歌<ref>'),
        ('vol784 作者节锚针(域空首引——{{*}} 真实面)', '==西鄙人{{*|詩一首}}=='),
        ('通鑑 論功面针(域空首引——WORLD 史面)', '哥舒翰亦為其部將論功'),
        ('通鑑 論功面尾针(域空首引——存證)', '皋蘭府都督渾惟明並加'),
        ('仇注 南部新書针(域空首引——注引面)', '南部新書哥舒翰為安西節度使'),
        ('仇注 異句尾针(域空首引——判例地基)', '更築兩重壕')):
    PREM.must_be_first(_first, _needle)

# ---------- 四层背景正文 ----------
BG = {
    'bg-048-scene':
        '**同面两注三差（判例第一枚·注面变体）**：本页四行诗与 vol784 卷面四行诗**逐字节全同**断言，且本页'
        '**零校记标记**断言——与 V102/V104 成校记谱系第三对：页面有标取首读、卷面有标不入存储、页面零标无'
        '可取。但承载此诗由来的**同一条注**在三面各有转写断言：页注作「哥舒翰爲安西節度使…甚著威令。**故'
        '西鄙人歌此：**」（爲体+句断+冒号），卷注 <ref> 作「哥舒翰為安西節度使…甚著威令，**故西鄙人歌此。**」'
        '（為体+逗+句号）——**注也是文本，也有变体面**，引注须先选面。存储四行=卷面拆半=页面拆半逐字节全同'
        '断言=选本 json 两段两两相连断言。**正文第二引第五十三例**：V018 句读式「北斗七星高，……不敢過臨洮。」'
        '一引在先零重开硬断言。四句绝句形制 **1/1/1/1**',
    'bg-048-city':
        '**页面装置账**：本页带 {{Textquality|75%}} 质量标记（75% 级**恰 162 页**闭域断言——与 V102 同账）'
        '+<onlyinclude> 包裹（恰 315 页闭域断言）+类目两行**有**类目断言（[[Category:唐詩]] 恰 255 页/五言絕句'
        ' 恰 23 页闭域——类目针 V065/V079/V059 已引在先，本迁移只登账不引入正文零重开断言）。页源恰补立一枚：'
        'source-ws-t300-048（V018 走卷面路未立页源——本源承载页注面与装置账见 rights_note）。署名两面拆账：'
        'author 字段+页注各恰一断言',
    'bg-048-world':
        '**诗的临洮有行政面**：诗说「不敢過臨洮」，通鑑天寶十三載哥舒翰為其部將論功面里「**臨洮太守**成如璆'
        '」在册（window 天寶断言·只立该段纪年；全快照論功面恰一域空首引断言）。词账：「臨洮」qts18/tj10/'
        'hist2/ws4 断言——诗里的地名在史部是有官有守的边州，不是意象。**注自纪年不铸年**：注自道此歌作于'
        '「天寶中，哥舒翰爲安西節度使」之后——**注的纪年是注家的账**，我们照登注面，不铸 time.span——系年'
        '第八十次判决，**零铸造不变量**。歌主词账：「哥舒翰」qts4/tj23/hist15/ws1——歌咏者在通鑑有二十三面，'
        '歌者在通鑑零面（对照在 PERSON）',
    'bg-048-person':
        '**署名即描述（判例第一枚）**：「西鄙人」不是姓名，是「西部边地之人」的**集体署名**——词账 qts2/ws2/'
        'tj0/hist1 断言：集部两面=作者节锚+卷注内，选本两面=author 字段+页注，**通鑑零面断言·史部传面全零'
        '断言**（jts/xts 逐卷机器复查）——史部不为他立传，因为无「他」可立；唯一的史部侧面孔是注引「西鄙人'
        '歌曰」恰一面断言。person-tang-xibi-ren V018 已立，归属 PENDING 照登零重开断言。**異句在注不在页'
        '（判例）**：注引《南部新書》面里此诗比集部/选本多出兩行「吐蕃總殺盡更築兩重壕」——此兩行 qts 全零/'
        'ws 全零/hist 恰一断言：**异文不藏在页面校记标记里，藏在他书引诗里**——照登不补入存储断言。KNOWN 零'
        '如实记录第六十一例（audit 反向断言）',
}

BG_LINES = {'bg-048-scene': (1,), 'bg-048-city': (2,),
            'bg-048-world': (3,), 'bg-048-person': (4,)}
BG_AUDIENCE = {'bg-048-scene': 'PRIMARY', 'bg-048-city': 'JUNIOR',
               'bg-048-world': 'SENIOR', 'bg-048-person': 'JUNIOR'}
BG_TITLES = {
    'bg-048-scene': '眼前：诗是同一首，注有三种写法',
    'bg-048-city': '这座城：页上有质量标记，类目先人引过',
    'bg-048-world': '这个天下：不敢过的临洮，通鉴里有太守',
    'bg-048-person': '这个人：署名不是姓名，是「西边的人」',
}
CLAIMS = {
    'claim-bg-048-scene': ('FACT', 'LIKELY',
        '同面两注三差（判例第一枚）：页面四行=vol784 卷面四行逐字节全同+页面零校记断言（校记谱系第三对）；'
        '同一条注三面转写断言（爲/。故/歌此： 对 為/，故/歌此。）——注也是文本也有变体面；存储=两面拆半逐字节'
        '全同=json 两段断言；正文第二引第五十三例零重开（V018 句读式不重开断言）；四句 1/1/1/1'),
    'claim-bg-048-city': ('FACT', 'LIKELY',
        '页面装置账：Textquality|75% 恰 162 页闭域断言（与 V102 同账）+onlyinclude 恰 315 页+类目两行有类目'
        '断言（唐詩 255/五言絕句 23 页闭域——类目针 V065/V079/V059 在先只登账零重开）；恰补立页源一枚断言；'
        '署名两面拆账断言（author 字段+页注各恰一）'),
    'claim-bg-048-world': ('FACT', 'LIKELY',
        '诗的临洮行政面：通鑑天寶十三載論功面「臨洮太守成如璆」（恰一域空首引·window 天寶·只立该段纪年）；'
        '臨洮词账 qts18/tj10/hist2/ws4 断言；注自纪年照登不铸年——系年第八十次判决·零铸造不变量；哥舒翰词账 '
        'qts4/tj23/hist15/ws1 断言（歌主通鑑二十三面 vs 歌者零面）'),
    'claim-bg-048-person': ('FACT', 'LIKELY',
        '署名即描述（判例第一枚）：西鄙人 qts2/ws2/tj0/hist1 断言·通鑑零面·史部传面全零断言（逐卷机器复查）·'
        '唯一史部侧面孔=注引「西鄙人歌曰」恰一；person 面 V018 PENDING 照登零重开断言；異句在注不在页：'
        '「吐蕃總殺盡更築兩重壕」qts0/ws0/hist恰一断言——照登不补入存储；KNOWN 零如实记录第六十一例'),
}
CITATIONS = [
    ('claim-bg-048-scene', 'source-quantangshi-784',
     'vol784 哥舒歌带 <ref> 注面（「為」体卷注+四行标点面——存储即四行拆半逐字节断言在生成段；锚 vol784 内恰一；'
     '本源 V018 已立——复用零新建；V018 句读式在册零重开不碰）',
     V784_CE),
    ('claim-bg-048-scene', 'source-ws-t300-048',
     '选本页 <poem> 四行标点面（与卷面诗行逐字节全同断言在生成段——同面两注判例之诗面；页源本迁移补立承载'
     '页注面与装置账——见 rights_note）',
     WS_POEM),
    ('claim-bg-048-city', 'source-ws-t300-048',
     '页头装置+页注面（title/author 恰一+{{Textquality|75%}} 75% 级 162 页闭域+「爲」体页注「天寶中…西鄙人'
     '歌此：」——注面三差之页面路；类目两行只登账不引入断言见生成段）',
     WS_HEAD),
    ('claim-bg-048-world', 'source-zizhi-tongjian-events',
     '通鑑天寶十三載 哥舒翰為其部將論功面（「臨洮太守成如璆」在册——诗的「不敢過臨洮」之行政坐标；全快照恰一'
     '断言在生成段；window 天寶断言·只立该段纪年；坐标对照不坐实歌辞断言；本源 V015 已立——复用零新建）',
     TJ_GONG),
    ('claim-bg-048-person', 'source-dushi-xiangzhu-03',
     '仇注引《南部新書》全面（「西鄙人歌曰」+四行+**異句兩行**「吐蕃總殺盡更築兩重壕」——異句 qts0/ws0/hist恰一'
     '断言在生成段：异文藏在他书引诗里，不在页面校记里；照登不补入存储断言；署名唯一史部侧面孔恰一断言；'
     '本源 V089 已立——复用零新建）',
     QSS_NB),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 86 首·四句绝句 **1/1/1/1**）；史实句均有逐字引证；**同面两注三差'
                 '（判例第一枚·注面变体）**：页面四行与 vol784 卷面四行逐字节全同断言+页面零校记标记断言'
                 '（校记谱系第三对：V102 有标取首读/V104 有标不入存储/V105 零标无可取），而承载此诗的同一'
                 '条注三面转写各差（页注爲体「威令。**故…歌此：**」/卷注為体「威令，**故…歌此。**」）——'
                 '注也是文本也有变体面，引注先选面；**異句在注不在页（判例）**：注引《南部新書》面多兩行'
                 '「吐蕃總殺盡更築兩重壕」（qts 全零/ws 全零/hist 恰一断言）——异文不藏在页面校记里，藏在'
                 '他书引诗里，照登不补入存储；**署名即描述（判例第一枚）**：「西鄙人」是集体署名非姓名——'
                 'qts2/ws2/tj0/hist1 断言·通鑑零面·史部传面全零断言（jts/xts 逐卷复查）·唯一史部侧面孔是'
                 '注引「西鄙人歌曰」恰一·person 面 V018 PENDING 照登零重开；页面装置账（Textquality|75% 恰'
                 '162 页与 V102 同账+onlyinclude 315 页+有类目断言 255/23 页闭域——类目针已引只登账）；'
                 '**诗的临洮有行政面**：通鑑天寶十三載論功面「臨洮太守成如璆」（恰一·window 天寶·只立该段'
                 '纪年）+臨洮词账 qts18/tj10/hist2/ws4；**注自纪年不铸年**：注自道作年之说不铸 time.span——'
                 '系年第八十次判决·零铸造不变量；哥舒翰词账 qts4/tj23/hist15/ws1（歌主通鑑二十三面 vs 歌者'
                 '零面对照）；正文第二引第五十三例零重开；**恰一枚补立页源**（source-ws-t300-048——回滚恰删'
                 '此一枚·784/tongjian/仇注03 三复用源零删除断言·fetch 卷784 在册恰一行不断链）；KNOWN 零如实'
                 '记录第六十一例（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'Xi biren\'s "Song of Geshu" (work-t300-048) background layers (stage-D poem 86; quatrain, bgline 1/1/1/1). Dating verdict eightieth: the note itself dates the song (after Geshu Han became Andes jiedushi in the Tianbao era) — we record the note\'s dating as the note\'s claim and mint no time.span — zero minting. THE SAME POEM, THREE NOTES (first precedent, note-face variant): the page\'s four verse lines equal the juan-784 volume face byte-for-byte, and the page carries ZERO collation marks (the pair-completion of the collation lineage: V102 marked-page took first reading, V104 marked-volume never entered storage, V105 no mark to take) — yet the single note that transmits the poem\'s occasion has three transcriptions: the page note uses 爲 + sentence break + colon ("...very famous commands. Therefore a western frontiersman sang this:"), the volume <ref> note uses 為 + comma + full stop, and the Du-commentary\'s quotation from the Xianbian xinshu runs unpunctuated with the verb 歌曰 — **the note too is a text with variant faces**. STRAY LINES LIVE IN QUOTATION, NOT IN MARKS: the commentary\'s quotation carries two extra lines ("the Tubo all slaughtered, again two trenches built") — ZERO faces in the collection, ZERO in the anthology, exactly one in the history/commentary layer — collation variants hide inside other books\' quoting of poems, not in the page\'s apparatus; recorded, never folded into storage. THE SIGNATURE IS A DESCRIPTION (first precedent): "Xi biren" (western frontiersman) is not a name but a collective attribution — qts2/ws2/tongjian0/history1: the only history-side face is the commentary\'s "a western frontiersman sang"; NO biography exists in either Tang history (per-volume machine check) because there is no "him" to write; the person node stands PENDING since V018, zero reopen. WORLD: the poem\'s Lintao has an administrative face — Tongjian Tianbao 13: Geshu Han pleads merits for his sub-commanders, "the Grand Prefect of Lintao, Cheng Ruqiu" (exactly one such face, window, only that segment dated); 臨洮 ledger qts18/tj10/hist2/ws4. Page apparatus: Textquality|75% (exactly 162 pages — same ledger as V102), onlyinclude (315), two categories WITH categories (255/23 pages; needles already quoted V065/V079/V059 — register only). Exactly one page source re-established (source-ws-t300-048; rollback deletes exactly this one; three reused sources zero-deletion; juan-784 IS in the fetch log). Body use-ceiling fifty-third instance. KNOWN zero honestly recorded (sixty-first instance).'


def build():
    L = []
    A = L.append
    A("""-- V105：西鄙人《哥舒歌》(work-t300-048) 四层背景（阶段 D 第 86 首·同面两注三差·署名即描述）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V104 已执行
--       （work-t300-048 与其 text-work-t300-048-ws 四行（version_code=ws-raw——V018 立此诗走**卷面路**：
--       底本 全唐詩/卷784 在册（fetch 恰一行断言——**不断链**）；存储四行=vol784 卷面拆半**逐字节全同**
--       =选本页 <poem> 拆半（两面诗行逐字节全同断言——同面两注判例地基）=选本 json 两段两两相连断言
--       （生成时硬断言）；claim-t300-048-text 之 KNOWN 句读式「北斗七星高，……不敢過臨洮。」在册零重开不碰；
--       claim-t300-048-author 之署名锚引「==西鄙人====」在册零重开不碰；source-quantangshi-784（V018 立——
--       复用）；source-zizhi-tongjian-events（V015 立——复用論功面）；source-dushi-xiangzhu-03（V089 立——
--       复用南部新書注引面）；**source-ws-t300-048：V018 走卷面路未立页源，本迁移恰补立承载页注面/装置账
--       （V101/V103/V104 补立页源同族）——回滚恰删此一枚**；person-tang-xibi-ren（V018 已立，归属 PENDING
--       ——照登零重开）；判例在册句（V018 048 两引与 189/036/037/028 句读式、V071 哥舒翰救忠嗣面、V089/V096
--       哥舒翰诸面、V086 應龍城只登账面、V101–V104 诸面、V015 本紀馬嵬段、V065/V079/V059 类目针——只对照
--       不重开）。
--
-- 数据源（可复现）：emit_v105.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/哥舒歌.txt（页头装置+「爲」体页注面+<poem> 四行标点面·页面零 {{另|}} 标记断言）
--   +全唐詩快照卷784（===哥舒歌<ref>「為」体卷注+四行面——与页面诗行逐字节全同断言/西鄙人作者节{{*}}面）
--   +通鑑 tj-217（天寶十三載「哥舒翰亦為其部將論功…臨洮太守成如璆…」——window 天寶断言）
--   +仇注 qss-卷03（南部新書引面：「…西鄙人歌曰北斗七星高哥舒夜帶刀吐蕃總殺盡更築兩重壕」——恰一断言）
--   +选本 json（第 048 首）+V018 存储面重建（四行=两面拆半逐字全同=json 两段断言）+fetch.log（卷784
--   在册恰一行断言）+负证（異句兩行 qts0/ws0/hist恰一·西鄙人 tj0 且 jts/xts 逐卷零面·歌曰动词面恰一·
--   哥舒翰/臨洮词账·装置闭域账 283/162/315/255/23）+既有迁移引文域逐句查重——在册零重开、复用源在册前提
--   全部生成时断言。**系年第八十次判决**：注自纪年（天寶中…故西鄙人歌此）照登注面不铸 time.span——
--   零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（SCENE 卷面带注面+页面 <poem> 面同面对；
--   CITY 页头+页注面；WORLD 通鑑論功面；PERSON 仇注南部新書全面含異句）+ 4 background_line（四句绝句
--   **1/1/1/1**：scene→1 city→2 world→3 person→4，绑 text-work-t300-048-ws 的 4 行）
--   + **恰一枚补立 source**（source-ws-t300-048）+ 不碰 poetry_text_line。
-- 不做：**不新建其余 source**（784/tongjian/仇注03 三源复用）；**不给诗铸 time.span、不写 event.name、
--   不挂 written_during、零 poetry_relation 行**——见下；**不把異句兩行补入存储**（存储面账归 V018）。
--
-- 诚实边界（这首的边界是「注有三面、异文在注里、署名不是姓名」）：
--   * **同面两注**：诗三面同文是账，注三面异文也是账——引注须声明取哪一面（本迁移卷面路引「為」体，
--     页源路引「爲」体，两存不裁决）；
--   * **異句照登不补入**：注引面多出的兩行是《南部新書》账下的此诗——不据此改存储四行，存储面归 V018；
--   * **署名即描述**：「西鄙人」照登 PENDING，不考证实指何人——史部无传正因无传主可立；
--   * **注的纪年是注家的账**：注自道「天寶中…故西鄙人歌此」，我们登注不铸年——诗的系年仍不立；
--   * **通鑑論功面不坐实歌辞**：临洮太守在册是行政坐标，不是「不敢過」的史证；
--   * KNOWN 零如实记录（第六十一例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V104
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 104，不含 105
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-048-%';             -- 空
--   SELECT id FROM poetry_source WHERE id='source-ws-t300-048';         -- 空（本迁移补立一枚）
--   SELECT id FROM poetry_source WHERE id IN ('source-quantangshi-784','source-zizhi-tongjian-events',
--     'source-dushi-xiangzhu-03');                                       -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-048-ws';  -- 恰 4
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-048-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-048';                                  -- 4（1/1/1/1 绑四行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-048-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_citation WHERE claim_id LIKE 'claim-bg-048-%';  -- 5
--   SELECT COUNT(*) FROM poetry_source WHERE id='source-ws-t300-048';   -- 恰 1（本迁移补立）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-048'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-048';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-048-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V105_rollback.sql（按 id 全枚举删除；**恰删 source-ws-t300-048 一枚**——本迁移补立唯一
--   新建；quantangshi-784/tongjian-events/dushi-xiangzhu-03 系 V018/V015/V089 所立——绝不删；
--   work-t300-048 本体与其 text_line 4 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：恰一枚补立（页注面/装置账承载——V101/V103/V104 同族） ----------')
    NEW_SOURCES = [{
        'id': 'source-ws-t300-048',
        'title': '唐詩三百首·哥舒歌（維基文库选本页——页注「爲」体+Textquality|75% 装置）',
        'author': None,
        'edition': '唐詩三百首（维基文库选本页）',
        'url': 'https://zh.wikisource.org/wiki/唐詩三百首/哥舒歌',
        'rights_note': '维基文库《唐詩三百首》选本页，公有领域。本行由 emit_v105.py 对 /tmp/src-dl 快照逐字定位。'
                       'V018 立本诗走卷面路（底本 全唐詩/卷784），未立页源——本迁移补立承载**页注面**：页注作'
                       '「哥舒翰爲安西節度使…甚著威令。故西鄙人歌此：」（爲体+句断+冒号），与 vol784 卷注 <ref>'
                       '「…威令，故西鄙人歌此。」（為体+逗+句号）成同一条注的两面转写断言（诗面则两面逐字节全同）。'
                       '另承载页面装置账（{{Textquality|75%}}/onlyinclude/类目两行）。存储正文不依赖本源'
                       '（存储=两面拆半逐字节断言）。核验状态保持 PENDING。',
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
            background_rows(BG, 'work-t300-048',
                            {'bg-048-scene': 'SCENE', 'bg-048-city': 'CITY',
                             'bg-048-world': 'WORLD', 'bg-048-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 同面对；CITY 页头+页注；WORLD 論功面；PERSON 注引含異句） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（四句绝句 1/1/1/1：scene→1 city→2 world→3 person→4） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-048-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(105, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        105, BG, CLAIMS, ['source-ws-t300-048'],
        ['-- V105 精确回滚：只删 V105 插入的行（id 全枚举）。**恰删 source-ws-t300-048 一枚**——本迁移补立',
         '-- 唯一新建；quantangshi-784/tongjian-events/dushi-xiangzhu-03 系 V018/V015/V089 所立——绝不删；',
         '-- work-t300-048 本体与其 text_line 4 行都是 V018 的行，绝不删。'])


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [V784_CE, WS_POEM, WS_HEAD, TJ_GONG, QSS_NB]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：同面对（两面诗行全同断言在生成段；两面引文都含四行）
    s_vol = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-048-scene' and s == 'source-quantangshi-784')
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-048-scene' and s == 'source-ws-t300-048')
    if '北斗七星高，哥舒夜帶刀。' not in s_vol or '不敢過臨洮。' not in s_vol:
        bad.append('SCENE 卷面四行未入引文（同面对卷面半边硬卡）')
    if '北斗七星高，哥舒夜帶刀。' not in s_ws or '不敢過臨洮。' not in s_ws:
        bad.append('SCENE 页面四行未入引文（同面对页面半边硬卡）')
    if '爲安西節度使' in s_ws or '哥舒翰' in s_ws:
        bad.append('SCENE 页源引文混入注面——页源只引 <poem> 面，注面归 CITY')
    if '哥舒翰為安西節度使' not in s_vol:
        bad.append('SCENE 卷面引文缺「為」体卷注——同面两注判例硬卡')
    if '北斗七星高，……不敢過臨洮。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引原面，句读式不重开')
    # CITY：页注「爲」体+装置入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-048-city')
    for tok in ('哥舒翰爲安西節度使', '西鄙人歌此：', '{{Textquality|75%}}', '| author   = 西鄙人'):
        if tok not in c_ws:
            bad.append(f'CITY 页面形制件「{tok[:14]}…」未入引文（页注爲体+装置硬卡）')
    if '更築兩重壕' in c_ws or '論功' in c_ws:
        bad.append('CITY 引文混入他账面——注面/史面归各自层')
    # WORLD：論功面+临洮行政面入引
    w_tj = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-048-world')
    if '臨洮太守成如璆' not in w_tj or '哥舒翰亦為其部將論功' not in w_tj:
        bad.append('WORLD 論功面（臨洮太守在册）未入引文（行政坐标硬卡）')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-048-world')
    if '坐标' not in w_loc or '只立' not in w_loc:
        bad.append('WORLD locator 须含「坐标对照」+「只立该段纪年」声明')
    # PERSON：注引全面+異句入引
    p_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-048-person')
    if '歌曰北斗七星高' not in p_ex or '吐蕃總殺盡更築兩重壕' not in p_ex:
        bad.append('PERSON 注引面（歌曰+異句兩行）未齐入引文（異句在注判例硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-048-person')
    if '異句' not in p_loc or '不补入' not in p_loc:
        bad.append('PERSON locator 须含「異句照登不补入存储」声明')
    # 判例只引不重开
    check_not_reopen(cited, (
        '北斗七星高，……不敢過臨洮。',            # V018 本诗句读式
        '==西鄙人====',                            # V018 本诗作者锚
        '客路青山外，……歸雁洛陽邊。',            # V018 052
        '隱隱飛橋隔野煙，……洞在清谿何處邊。',    # V018 053
        '雲母屏風燭影深，……碧海青天夜夜心。',    # V018 028/V104
        '誰謂傷心畫不成，……老木寒雲滿故城。',    # V018 036/V103
        '江雨霏霏江草齊，……依舊煙籠十里堤。',    # V018 037/V101
        '蓬門未識綺羅香，……爲他人作嫁衣裳。',    # V018/V102
        '{{另|偏|纖}}',                            # V102 有标校记面
        '{{另|嫦|常}}娥',                          # V104 有标校记面
        '力陳忠嗣之冤請以己官爵贖之叩頭隨之言與淚俱',  # V071 哥舒翰救忠嗣面
        '前封丘尉高適為掌書記',                    # V096 哥舒翰幕职面
        '吐蕃屛跡不敢近靑海',                      # V086 應龍城只登账面对象（不重引）
        '丙辰，次馬嵬驛',                          # V015 本紀馬嵬段
        '崔顥者，登進士第。',                      # V016 传首
        '李商隐，字义山', '李商隱字義山',
        '金陵有王氣', '妄希金陵王氣',              # V103 通鑑两面
        '無情最是臺城柳', '則同錄兩首',
        '遣判官韋莊入貢',                          # V101 通鑑面
        '===臺城===', '===泊秦淮===', '===金谷園===',
        '輪臺城頭夜吹角，……今見功名勝古人。',    # V089 句读式
        '御史大夫杜淹曰',
        '杜甫，字子美', '名可久，以字行，越州人。',
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-048-scene': (1,), 'bg-048-city': (2,),
                           'bg-048-world': (3,), 'bg-048-person': (4,)}, bad)
    check_bgline_count(sql, 'text-work-t300-048-ws', 4, bad)
    # 恰一枚补立 source（正反断言；复用三源零删除）
    check_sources(sql, rb, ['source-ws-t300-048'],
                  ('source-quantangshi-784', 'source-zizhi-tongjian-events',
                   'source-dushi-xiangzhu-03'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-048',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '逐字节全同',                 # SCENE 同面对
        '零校记标记',                 # SCENE 第三对
        '注也是文本，也有变体面',     # SCENE 判例
        '正文第二引第五十三例',       # SCENE
        '恰 162 页',                  # CITY 75% 级
        '恰 315 页',                  # CITY onlyinclude
        '只登账不引入正文零重开',     # CITY 类目已引
        '恰补立一枚',                 # CITY 页源
        '臨洮太守',                   # WORLD 行政面
        'window 天寶',                # WORLD
        '只立该段纪年',               # WORLD
        '注的纪年是注家的账',         # WORLD 不铸年
        '第八十次判决',               # WORLD
        '集体署名',                   # PERSON 判例
        '通鑑零面断言',               # PERSON
        '史部传面全零',               # PERSON
        '吐蕃總殺盡',                 # PERSON 異句
        '照登不补入存储',             # PERSON
        'KNOWN 零如实记录第六十一例', # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 105, bad)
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
              '**同面两注三差（判例第一枚·注面变体）**（页面四行=vol784 卷面四行逐字节全同断言+页面零 {{另|}} '
              '标记断言——校记谱系第三对（V102 有标取首读/V104 有标不入存储/V105 零标无可取）；同一条注三面转写'
              '各差：页注爲体「威令。故…歌此：」/卷注為体「威令，故…歌此。」/注引無標點+歌曰——SCENE 卷面引文'
              '含為体注+四行断言·CITY 页注含爲体注断言·串面零入引断言）；**異句在注不在页（判例）**（注引面多'
              '兩行「吐蕃總殺盡更築兩重壕」——qts 全零/ws 全零/hist 恰一落点 qss-卷03 断言·PERSON 引文含異句'
              '断言+locator 照登不补入声明；歌曰动词面全快照恰一断言）；**署名即描述（判例第一枚）**（西鄙人 '
              'qts2/ws2/tj0/hist1 断言·jts/xts 逐卷零面断言·person 面 V018 PENDING 复用零重开）；页面装置账'
              '（Textquality|75% 恰 162 页与 V102 同账+onlyinclude 恰 315 页+有类目断言 Category:唐詩 255/五言'
              '絕句 23 页闭域——类目针 V065/V079/V059 已引只登账）；**诗的临洮行政面**（通鑑天寶十三載論功面'
              '「臨洮太守成如璆」恰一·window 天寶·只立该段纪年+臨洮词账 qts18/tj10/hist2/ws4）；**注自纪年不'
              '铸年**（系年第八十次判决·零铸造不变量）；哥舒翰词账 qts4/tj23/hist15/ws1 断言；负证机器复查七层'
              '（異句两账+歌曰面+署名账+词账两枚+vol784 锚簇+装置闭域 283/162/315/255/23+fetch 784 恰一行，'
              '快照变动即中止）；前提全库查重硬卡十件（V018 句读式域 [V018]/署名锚域 [V018]/复用三源在册+person '
              '面在册/页源未立/異句·注引面·bg id 首引）+十首引句零域断言；CITY 四形制件入引；WORLD 論功面入引+'
              '坐标/只立声明入 locator；PERSON 歌曰+異句入引+不补入声明入 locator；四句绝句 **1/1/1/1** 形制'
              '断言；零 KNOWN 反向断言；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
