#!/usr/bin/env python3
"""阶段 D 第 98 首：生成 V117——《贈闕下裴舍人》(work-t300-276, 錢起·V018 已立·页面路) 四层背景。

**四框页第一例+整联倒序一作面第一例**：本页校记框**恰四枚**（{{另|鶯|鸝}}/{{另|禁|陌}}/
{{另|陰陰|沈沈}}/{{另|懷|懸}}——V112/V115 三框页之后的四框页第一例）+ 第二行行内另有
{{*|一作「春城紫禁曉陰陰，二月黃鶯飛上林」}}——**整联倒序**异文（首联两句整体倒置；
V114 是整语倒序框，此是整联倒序注面——不同形制）；V018 存储取四框第一枝+不用一作序——
先剥 {{*|}} 注再剥 {{另|}} 框，拆半==存储八行逐字全同断言（照登不裁决）。

**底本回环第八例**：页注 ↑[[全唐詩/卷239#...|全唐詩·卷239]]；卷239 在册（fetch 恰一行
5688 chars）但 109/207 骨架断言（差 98 枚——最大不对称，只登账不猜因）+本体四针全零断言；
{{:贈闕下裴舍人}} 指回选本页（V109/V111/V112/V113/V114/V115/V116 之后第八张回环纸）。

**两唐书有传对照判例**：V111《新年作》劉長卿、V112《滁州西澗》韋應物皆「两唐书零名」——
钱起**首例有传**：xts-203「===附 錢起===」+「起，呉興人。天寶中舉進士，與郎士元齊名，
時語曰：『前有沈、宋，-[後]-有錢、郎。』終考功郎中。」入引断言（复用 V016 立的
source-xintangshu-wenyi——**十才子目面 V092 已引零重开**；钱起在 xts 恰 3 见/jts 零见断言——
旧史零新史有）。

**垂拱投匭（坐标判例）**：詩有「獻賦十年猶未遇」——通鑑垂拱二年「太后命鑄銅為匭……其東曰
『延恩』，獻賦頌、求仕進者投之」入引断言（window 垂拱·求仕進通鑑恰一断言——献赋在史书里是
**朝廷设匭求仕进的官方渠道**）；献赋未遇与投匭求进**坐标对照不坐实**；闕下 2/16/11/8、舍人
6/92/134/130、紫禁 1/0/0/0 断言（紫禁只活在诗里）。

KNOWN 零如实记录第七十三例。单源补立第二十例（新建一枚——回滚恰删一枚）。

用法: python3 -I emit_v117.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '贈闕下裴舍人.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V239 = SNAP.qts['vol239.txt']
XTS203 = SNAP.hist['xts-卷203.txt']
TJ203 = SNAP.tj['tj-203.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>\n二月黃{{另|鶯|鸝}}飛上林', '羞將白髮對華簪。',
                        'ws 选本页 <poem> 八行标点面（四框+一作注——锚各恰一）')
WS_UP = slice_between(WS, '↑ [[全唐詩/卷239', '全唐詩·卷239]]',
                      'ws 页注 ↑底本锚面（自证 卷239——链在凭证在生成段）')
V239_ANCHOR = slice_between(V239, '==[[贈闕下裴舍人]]==', '{{:贈闕下裴舍人}}',
                            '卷239 题锚+收录锚对（回环另一头——恰一）')
XTS_BIO = slice_between(XTS203, '===附 錢起===', '終考功郎中。',
                        'xts-203 附錢起传（两唐书有传对照判例——复用 V016 文艺传源）')
TJ_GUI = slice_between(TJ203, '太后命鑄銅為匭', '求仕進者投之',
                       '通鑑垂拱二年 投匭求仕進面（window 垂拱断言——献赋的官方渠道）')

# ---------- V018 存储面重建（七律八行：四框+一作注剥离断言） ----------
def _stored(work):
    rows = re.findall(rf"SELECT 'text-work-{work}-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
    if len(rows) != 8:
        raise SystemExit(f'V018 {work} 存储面不是八行——存储面账须重估')
    return [c for _, c in sorted(rows, key=lambda x: int(x[0]))]
_st = _stored('t300-276')
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))
if _sel[275]['title'] != '贈闕下裴舍人' or _sel[275]['author'] != '錢起':
    raise SystemExit('选本 276 题面/作者面变了——本迁移地基须重估')
if [''.join(_st[i:i + 2]) for i in range(0, 8, 2)] != _sel[275]['paragraphs']:
    raise SystemExit('存储两两相连 != 选本 json[275] 四段——存储即选本断言失效')
_wface = re.search(r'<poem>\n(.*?)\n</poem>', WS, re.S).group(1)
if WS.count('{{另|') != 4:
    raise SystemExit('本页校记框恰四枚账变了——四框页地基须重估')
if WS.count('{{*|一作') != 1:
    raise SystemExit('本页一作注恰一枚账变了——整联倒序面地基须重估')
for _f in ('{{另|鶯|鸝}}', '{{另|禁|陌}}', '{{另|陰陰|沈沈}}', '{{另|懷|懸}}'):
    if _f not in _wface:
        raise SystemExit(f'四框面缺「{_f}」——择枝断言须重估')
if '一作「春城紫禁曉陰陰，二月黃鶯飛上林」' not in WS:
    raise SystemExit('一作整联倒序注面变了——倒序面断言须重估')
_tmp = re.sub(r'\{\{\*\|[^}]*\}\}', '', _wface)            # 先剥一作注
_strip = re.sub(r'\{\{另\|([^|]+)\|[^}]*\}\}', r'\1', _tmp)  # 再剥另框取第一枝
_half = [p.strip() for ln in _strip.splitlines() for p in re.split(r'(?<=，)|(?<=。)', ln) if p.strip()]
if _half != _st:
    raise SystemExit('剥一作注+剥框拆半不再与存储八行逐字全同——存储取第一枝断言失效')

# ---------- 回环机器断言（链在且卷在·109/207 骨架本体零枚） ----------
if SNAP.fetch.count('全唐詩/卷239 -> vol239.txt 5688 chars') != 1:
    raise SystemExit('卷239 fetch 在册恰一行账变了——链在凭证失效')
if '卷239: FAILED both name forms' in SNAP.fetch:
    raise SystemExit('卷239 竟有 FAILED 行——链在断言须重估')
if V239.count('==[[') != 109 or V239.count('{{:') != 207:
    raise SystemExit('卷239 骨架锚账（109/207——最大不对称 98 枚）变了——骨架断言须重估')
for _w in ('二月黃鶯飛上林', '春城紫禁曉陰陰', '龍池柳色雨中深', '羞將白髮對華簪'):
    if V239.count(_w) != 0:
        raise SystemExit(f'卷239 本体针「{_w}」非零——本体零枚断言须重估')
if V239.count('贈闕下裴舍人') != 2:
    raise SystemExit('卷239 贈闕下裴舍人恰两见账变了（题锚+收录锚各一）')

# ---------- 附传面机器断言（两唐书有传对照） ----------
if XTS203.count('===附 錢起===') != 1:
    raise SystemExit('xts-203 附錢起传锚恰一账变了——有传判例须重估')
if XTS203.count('起，呉興人。天寶中舉進士') != 1:
    raise SystemExit('xts-203 錢起传起句恰一账变了——传面入引断言须重估')
if XTS203.count('與郎士元齊名') != 1 or XTS203.count('終考功郎中。') != 1:
    raise SystemExit('xts-203 齊名/終官面恰一账变了——传面断言须重估')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_allhist = ''.join(SNAP.hist.values())
_jts = ''.join(v for k, v in SNAP.hist.items() if k.startswith('jts'))
_allws = ''.join(SNAP.ws.values())
# ① 题面词账
if _allws.count('贈闕下裴舍人') != 2 or _allq.count('贈闕下裴舍人') != 2 or _alltj.count('贈闕下裴舍人') != 0 or _allhist.count('贈闕下裴舍人') != 0:
    raise SystemExit('「贈闕下裴舍人」词账（ws2/qts2/tj0/hist0）变了——题面账须重估')
# ② 钱起名面账（旧史零新史有）
if _allws.count('錢起') != 3 or _allq.count('錢起') != 36 or _alltj.count('錢起') != 0 or _allhist.count('錢起') != 3:
    raise SystemExit('「錢起」词账（ws3/qts36/tj0/hist3）变了——名面断言须重估')
if _jts.count('錢起') != 0:
    raise SystemExit('「錢起」旧唐书零见账变了——旧史零面断言须重估')
# ③ 阙下/舍人大词登账
if _allws.count('闕下') != 2 or _allq.count('闕下') != 16 or _alltj.count('闕下') != 11 or _allhist.count('闕下') != 8:
    raise SystemExit('「闕下」词账（ws2/qts16/tj11/hist8）变了——大词登账须重估')
if _allws.count('舍人') != 6 or _allq.count('舍人') != 92 or _alltj.count('舍人') != 134 or _allhist.count('舍人') != 130:
    raise SystemExit('「舍人」词账（ws6/qts92/tj134/hist130）变了——大词登账须重估')
# ④ 紫禁只活在诗里
if _allws.count('紫禁') != 1 or _allq.count('紫禁') != 0 or _alltj.count('紫禁') != 0 or _allhist.count('紫禁') != 0:
    raise SystemExit('「紫禁」词账（ws1/全零余）变了——诗语零史面断言须重估')
# ⑤ 诗语零史面
for _w in ('獻賦', '白髮對華簪'):
    if _w == '獻賦':
        if _allws.count(_w) != 1 or _allq.count(_w) != 0 or _alltj.count(_w) != 1 or _allhist.count(_w) != 2:
            raise SystemExit('「獻賦」词账（ws1/qts0/tj1/hist2）变了——坐标判例断言须重估')
    elif _allws.count(_w) != 1 or _allq.count(_w) != 0 or _alltj.count(_w) != 0 or _allhist.count(_w) != 0:
        raise SystemExit(f'「{_w}」词账（ws1/全零余）变了——诗语零史面断言须重估')
# ⑥ 投匭求仕进恰一
if _alltj.count('太后命鑄銅為匭') != 1 or _alltj.count('求仕進者投之') != 1:
    raise SystemExit('投匭面恰一账变了——献赋官方渠道面地基失效')
if _alltj.count('求仕進') != 1:
    raise SystemExit('「求仕進」通鑑恰一账变了——坐标判例断言须重估')

# ---------- 通鉴窗口断言 ----------
window(TJ203, TJ_GUI, '垂拱')

# ---------- 前提全库查重 ----------
PREM = Premises(exclude_prefixes=('V117',))

for _premise, _needle, _want, _mode in (
        ('276 存储句读式在册(V018 一引——零重开前提)', '二月黃鶯飛上林，……羞將白髮對華簪。', ['V018'], 'excerpt'),
        ('276 页源已立(V018 页面路立——复用零新建)', 'source-ws-t300-276', None, 'whole'),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None, 'whole'),
        ('新唐書文艺传源已立(V016 立——复用附传前提)', 'source-xintangshu-wenyi', None, 'whole'),
        ('署名人物面已立(V018 立 PENDING——照登零重开)', 'person-tang-qian-qi', None, 'whole'),
        ('十才子目面已引(V092 立——零重开对照前提)', '皆能詩齊名', ['V092'], 'excerpt'),
        ('V112 传面已引(稱陶韋云——excerpt 域含 V113 locator 提及)', '稱陶韋云', ['V112', 'V113'], 'excerpt'),
        ('V113 书志面已引(集十卷今編十卷——零重开互指前提)', '集十卷，今編詩十卷。', ['V113'], 'whole'),
        ('本迁移 content id 未立前提', 'bg-276-scene', [], 'whole')):
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        PREM.must_be_first(_premise, _needle)
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 面四框+一作注针(域空首引——四框页第一例)', '<poem>\n二月黃{{另|鶯|鸝}}飛上林'),
        ('ws ↑底本锚针(域空首引——链在凭证)', '↑ [[全唐詩/卷239'),
        ('卷239 题锚针(域空首引——回环另一头)', '==[[贈闕下裴舍人]]=='),
        ('卷239 收录锚针(域空首引——存證)', '{{:贈闕下裴舍人}}'),
        ('xts 附錢起传锚针(域空首引——有传对照判例)', '===附 錢起==='),
        ('xts 錢起传起句针(域空首引——存證)', '起，呉興人。天寶中舉進士'),
        ('通鑑 投匭针(域空首引——献赋官方渠道面)', '太后命鑄銅為匭'),
        ('通鑑 求仕進针(域空首引——存證)', '求仕進者投之'),
        ('新源 239 id 未立前提', 'source-quantangshi-239')):
    PREM.must_be_first(_first, _needle)

# ---------- 四层背景正文 ----------
BG = {
    'bg-276-scene':
        '**四框页第一例+整联倒序一作面第一例**：本页 <poem> 校记框**恰四枚**断言（{{另|鶯|鸝}}/'
        '{{另|禁|陌}}/{{另|陰陰|沈沈}}/{{另|懷|懸}}——V112 三框/V115 三框之后的四框页第一例）+'
        '第二行行内 {{*|一作「春城紫禁曉陰陰，二月黃鶯飛上林」}}恰一枚断言（**整联倒序**异文——首联'
        '两句整体倒置；V114 是整语倒序框，此是整联倒序注面——不同形制）；V018 存储取四框第一枝+不用一作'
        '序——先剥 {{*|}} 注再剥 {{另|}} 框拆半==存储八行逐字全同断言（照登不裁决）；「紫禁」ws 恰一/'
        '余域全零断言——诗语零史面；V018 句读式在册零重开不碰——**正文第二引第六十五例**。七律形制 **2/2/2/2**',
    'bg-276-city':
        '**底本回环第八例**：页注自书 ↑[[全唐詩/卷239#贈闕下裴舍人|全唐詩·卷239]] 恰一入引断言；卷239 '
        '在册（fetch 恰一行 5688 chars——链在且卷在）但为 109/207 骨架断言（差 98 枚——本谱系最大不对称——'
        '只登账不猜因）+本体四针（二月黃鶯飛上林/春城紫禁曉陰陰/龍池柳色雨中深/羞將白髮對華簪）全零断言：'
        '{{:贈闕下裴舍人}} 指回的就是选本页指上去的那张纸（V109 115/V111 147/V112 193/V113 191/V114 190/'
        'V115 188/V116 同 188 之后**第八张回环纸**——题锚+收录锚对入引）；**补立单源 source-quantangshi-239'
        '（第二十例）**——回滚恰删这一枚，其余复用源零删除断言',
    'bg-276-world':
        '**垂拱投匭（坐标判例）**：詩有「獻賦十年猶未遇」——通鑑垂拱二年「太后命鑄銅為匭，置之朝堂……其東'
        '曰『延恩』，獻賦頌、求仕進者投之」入引断言（window 垂拱断言·各恰一断言·只立该段纪年——献赋在史书'
        '里是**朝廷设匭求仕进的官方渠道**）；献赋未遇与投匭求进**坐标对照不坐实**：延恩匭不是钱卷的注脚；'
        '「闕下」ws2/qts16/tj11/hist8、「舍人」ws6/qts92/tj134/hist130 断言（官称满库各归各人不挪）。'
        '系年第九十二次判决：本诗零窗口立年——投匭面只立该段纪年，诗不借——**零铸造不变量**',
    'bg-276-person':
        '**两唐书有传对照判例（首例有传）**：V111《新年作》劉長卿、V112《滁州西澗》韋應物皆「两唐书零名」——'
        '钱起**首例有传**：xts-203「===附 錢起===」+「起，呉興人。天寶中舉進士，與郎士元齊名，時語曰：『前有'
        '沈、宋，-[後]-有錢、郎。』終考功郎中。」入引断言（复用 V016 立的 source-xintangshu-wenyi——恰零枚'
        '新建复用此源断言）；**旧史零新史有**：錢起旧唐书零见/xts 恰三见断言；**十才子目面 V092 已引零重开**'
        '（皆能詩齊名域[V092]断言——互指不引）；署名 person-tang-qian-qi V018 已立 PENDING 照登零重开断言。'
        'KNOWN 零如实记录第七十三例（audit 反向断言）',
}

BG_LINES = {'bg-276-scene': (1, 2), 'bg-276-city': (3, 4),
            'bg-276-world': (5, 6), 'bg-276-person': (7, 8)}
BG_AUDIENCE = {'bg-276-scene': 'PRIMARY', 'bg-276-city': 'JUNIOR',
               'bg-276-world': 'SENIOR', 'bg-276-person': 'JUNIOR'}
BG_TITLES = {
    'bg-276-scene': '眼前：四处置疑加一联倒序',
    'bg-276-city': '这条链：底本已是第八张回环纸',
    'bg-276-world': '这朝代：朝廷设匭求献赋，诗里献赋十年未遇',
    'bg-276-person': '这个人：新史有传旧史无名',
}
CLAIMS = {
    'claim-bg-276-scene': ('FACT', 'LIKELY',
        '四框+一作剥离：框恰四枚（鶯/鸝·禁/陌·陰陰/沈沈·懷/懸——四框页第一例）+一作注恰一枚（整联倒序'
        '「春城紫禁曉陰陰，二月黃鶯飛上林」——V114 整语倒序之外另一形制）+先剥一作注再剥框拆半==存储八行'
        '逐字全同断言（照登不裁决）；紫禁 ws恰一余全零诗语断言；V018 句读式零重开——正文第二引第六十五例；'
        '七律 2/2/2/2'),
    'claim-bg-276-city': ('FACT', 'LIKELY',
        '底本回环第八例：页 ↑卷239 锚恰一入引+fetch 在册恰一行+卷239 109/207 骨架（差 98 枚最大不对称'
        '如实登账）+本体四针全零断言（{{:指回选本页——V109/V111/V112/V113/V114/V115/V116 后第八张）；'
        '补立单源 source-quantangshi-239（第二十例）——回滚恰删一枚其余零删除'),
    'claim-bg-276-world': ('FACT', 'LIKELY',
        '垂拱投匭坐标判例：通鑑垂拱二年設匭求仕进面入引（window 垂拱·只立该段纪年·太后命鑄銅為匭/求仕進者'
        '投之/求仕進各恰一）；献赋未遇与投匭求进坐标对照不坐实；闕下 2/16/11/8·舍人 6/92/134/130 官称满库'
        '登账；系年第九十二次判决·零铸造不变量'),
    'claim-bg-276-person': ('FACT', 'LIKELY',
        '两唐书有传对照判例（首例有传）：xts-203 附錢起传锚+起句吳興人天寶舉進士+與郎士元齊名+終考功郎中'
        '入引（复用 V016 source-xintangshu-wenyi 恰零新建）；旧唐书零见/xts 恰三见断言；十才子目面皆能詩齊名'
        '域[V092] 零重开互指；署名 PENDING 照登；KNOWN 零如实记录第七十三例'),
}
CITATIONS = [
    ('claim-bg-276-scene', 'source-ws-t300-276',
     '选本页 <poem> 八行标点面（四框「{{另|鶯|鸝}}」「{{另|禁|陌}}」「{{另|陰陰|沈沈}}」「{{另|懷|懸}}」+'
     '行内一作注「一作「春城紫禁曉陰陰，二月黃鶯飛上林」」整联倒序——四框页第一例+一作面第一例硬卡；剥一作'
     '注再剥框拆半==存储八行断言在生成段；页源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-276-city', 'source-ws-t300-276',
     '页注 ↑底本锚面（↑[[全唐詩/卷239#贈闕下裴舍人|全唐詩·卷239]]——链在且卷在自证恰一；fetch 恰一行与'
     '109/207 骨架+本体零枚账在生成段）',
     WS_UP),
    ('claim-bg-276-city', 'source-quantangshi-239',
     '卷239 题锚+收录锚对（==[[贈闕下裴舍人]]==+{{:贈闕下裴舍人}}——回环另一头恰一；骨架 109/207 差 98 枚'
     '最大不对称断言在生成段；本源本迁移补立——第二十例）',
     V239_ANCHOR),
    ('claim-bg-276-world', 'source-zizhi-tongjian-events',
     '通鑑垂拱二年 設匭求仕进面（「太后命鑄銅為匭」+其東「延恩」+「獻賦頌、求仕進者投之」——献赋的官方'
     '渠道恰一；window 垂拱断言·只立该段纪年；求仕進通鑑恰一断言在生成段；与诗的獻賦十年猶未遇只作坐标'
     '对照不坐实断言；本源 V015 已立——复用零新建）',
     TJ_GUI),
    ('claim-bg-276-person', 'source-xintangshu-wenyi',
     'xts-203 附錢起传（===附 錢起===+「起，呉興人。天寶中舉進士」+與郎士元齊名+「前有沈、宋…錢、郎」+終考功'
     '郎中——**两唐书有传对照判例首例有传**；旧史零新史有断言在生成段；十才子目面 V092 已引零重开互指；本源 '
     'V016 已立——复用零新建）',
     XTS_BIO),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 98 首·七律 **2/2/2/2**——n=8）；史实句均有逐字引证；'
                 '**四框页第一例+整联倒序一作面第一例**：本页框恰四枚（鶯/鸝·禁/陌·陰陰/沈沈·懷/懸——V112/'
                 'V115 三框后第一张四框页）+行内一作注恰一枚「一作「春城紫禁曉陰陰，二月黃鶯飛上林」」整联'
                 '倒序（V114 整语倒序之外另一形制）——先剥一作注再剥框拆半==存储八行逐字全同断言（照登不裁决）；'
                 '紫禁 ws恰一余全零诗语零史面断言；**底本回环第八例**：页 ↑卷239 锚入引+fetch 在册恰一行'
                 '（5688 chars）+109/207 骨架（差 98 枚最大不对称如实登账不猜因）+本体四针全零断言（V109/'
                 'V111/V112/V113/V114/V115/V116 后第八张回环纸）；**补立单源 source-quantangshi-239（第二十'
                 '例）**——回滚恰删一枚；**垂拱投匭**：通鑑垂拱二年設匭求仕进面入引（window 垂拱·只立该段纪年·'
                 '求仕進恰一）——朝廷设匭求献赋与诗里献赋十年未遇坐标对照不坐实（闕下 2/16/11/8·舍人 6/92/'
                 '134/130 官称满库登账）；系年第九十二次判决·零铸造不变量；**两唐书有传对照判例（首例有传）**：'
                 'V111 劉長卿/V112 韋應物皆两唐书零名——钱起 xts-203 附传有传（复用 V016 文艺传源·恰零新建）·'
                 '旧唐书零见/xts 恰三见·十才子目面皆能詩齊名域[V092] 互指零重开；署名 PENDING 照登；正文第二'
                 '引第六十五例零重开；KNOWN 零如实记录第七十三例（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'The "To Vice Director Pei at the Gate" (work-t300-276, Qian Qi) background layers (stage-D poem 98; seven-character regulated verse, bgline 2/2/2/2). Dating verdict ninety-second: zero windows for the poem — the tong-gui face carries only its own segment-year, the poem borrows none — zero minting. FIRST FOUR-FRAME PAGE + FIRST WHOLE-COUPLET-INVERSION NOTE: exactly four collation frames (鶯/鸝, 禁/陌, 陰陰/沈沈, 懷/懸 — first four-frame page after V112/V115\'s three-frame pages, asserted) plus one inline variant note giving the opening couplet in reversed order (一作「春城紫禁曉陰陰，二月黃鶯飛上林」 — a different shape from V114\'s reversed-phrase frame, asserted); V018 stored the first branch of each frame and kept the note order, and stripping note-then-frames and splitting is byte-identical to all eight stored lines; registered, not adjudicated. THE CIRCLE, EIGHTH TIME: the page points up to juan-239, present in the snapshot (one fetch line, 5688 chars) yet a 109/207 transclusion skeleton — the largest asymmetry in the family, 98 short, ledgered with cause unguessed — with zero body tokens (four needles asserted); {{:贈闕下裴舍人}} points back at the page that points up. One new source enthroned (twentieth single-source instance); rollback deletes exactly it. TONG-GUI UNDER 垂拱: the poem laments ten years of failed rhapsody-offerings (獻賦十年猶未遇); the Tongjian under 垂拱 2 records the Empress casting bronze boxes for petitions — the eastern one "延恩" for "those offering rhapsodies and seeking office" (window, quoted, only that segment dated — in the histories offering-rhapsody is an official channel; 求仕進 exactly once); coordinates side by side, never glued. FIRST WITH A BIO (contrast): V111 Liu Changqing and V112 Wei Yingwu were both nameless in the Two Tang Histories; Qian Qi has an appended biography in xts-203 (reusing the V016 literary-biographies source — zero new; 錢起 zero in jts / 3 in xts asserted); the Ten-Masters roster was already quoted by V092 (皆能詩齊名 [V092], cross-pointed not reopened). Person node PENDING since V018. Body use-ceiling sixty-fifth. KNOWN zero honestly recorded (seventy-third instance).'


def build():
    L = []
    A = L.append
    A("""-- V117：《贈闕下裴舍人》(work-t300-276·錢起) 四层背景（阶段 D 第 98 首·四框页第一例·回环第八例·两唐书有传对照判例）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V116 已执行
--       （work-t300-276 与其 text-work-t300-276-ws 八行（version_code=ws-raw——V018 立此诗走**页面路**：
--       页源 source-ws-t300-276 已 V018 立（复用——两面复用：POEM/↑锚）；
--       claim-t300-276-text 之 KNOWN 句读式「二月黃鶯飛上林，……羞將白髮對華簪。」在册零重开不碰——
--       本迁移引带框带一作注原面不引句读式；
--       source-zizhi-tongjian-events（V015 立——复用垂拱二年投匭面）；
--       source-xintangshu-wenyi（V016 立——复用 xts-203 附錢起传面）；
--       person-tang-qian-qi（V018 立——PENDING 照登零重开）；
--       **十才子目面「綸與…皆能詩齊名」已 V092 引在册零重开**（域[V092]——互指不引）；
--       **V112 传面/V113 书志面在册零重开**（各域——互指不引）；
--       **本迁移补立一枚 source-quantangshi-239（第二十例）**；
--       判例在册句（V018 诸句读式、V092 十才子面、V093/V097/V111/V112/V113/V114/V115/V116 校记诸面、V101–V116 诸面——只对照不重开）。
--
-- 数据源（可复现）：emit_v117.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/贈闕下裴舍人.txt（<poem> 四框带一作注面+↑卷239 锚面——两面对入引）
--   +全唐詩 vol239（题锚/收录锚对——回环另一头+109/207 骨架最大不对称+本体四针全零断言）
--   +新唐書 xts-卷203（附錢起传——两唐书有传对照判例首例有传；复用 V016 文艺传源）
--   +通鑑 tj-203（垂拱二年 設匭求仕进面——window 垂拱断言）
--   +选本 json（第 276 首）+V018 存储面重建（剥一作注+剥框拆半==存储八行）
--   +fetch.log（vol239 在册恰一行——链在凭证）
--   +负证（贈闕下裴舍人 ws2/qts2/tj0/hist0·錢起 3/36/0/3·旧唐书錢起零见·闕下 2/16/11/8·
--   舍人 6/92/134/130·紫禁 1/0/0/0·獻賦 1/0/1/2·太后命鑄銅為匭/求仕進者投之/求仕進 tj恰一）
--   +既有迁移引文域逐句查重——在册零重开、复用源在册前提（含 V016 文艺传源）、新源 id 未立前提全部生成时断言。
--   **系年第九十二次判决**：本诗零窗口立年——投匭面只立该段纪年，诗不借——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（SCENE 四框带一作注八行面；CITY ↑锚面+卷239 锚对；
--   WORLD 投匭面；PERSON 附錢起传[复用 V016]）+ 4 background_line（七律 **2/2/2/2**：scene→1,2
--   city→3,4 world→5,6 person→7,8，绑 text-work-t300-276-ws 的 8 行）+ **一枚新建 source**
--   （quantangshi-239——第二十例）+ 不碰 poetry_text_line。
-- 不做：**不裁决四框两读**（照登 V018 取第一枝）；**不裁一作序**（整联倒序也是异文——只登账）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下；
--   **不重开 V092 十才子目面**（互指不引）；**不重开 V112/V113 已立面**（互指不引）；**不复用十才子目入引**。
--
-- 诚实边界（这首的边界是「四处置疑加一联倒序，献赋在史书里是设匭求进在诗里是十年未遇，这个人新史有传旧史无名」）：
--   * **框与一作不裁决**：四框两读、整联倒序异文——V018 取了存储序，本迁移照登其选择；不判哪个对；
--   * **骨架不对称不猜因**：109 标题锚/207 收录锚——差 98 枚是文库收录方式，只登账；
--   * **异域不挪**：投匭求仕进不是献赋未遇的注脚——两朝各归各年；闕下/舍人满库各归各人；
--   * **旧史零面如实**：錢起旧唐书零见——只登账不猜佚失之故；
--   * KNOWN 零如实记录（第七十三例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V116
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 116，不含 117
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-276-%';             -- 空
--   SELECT id FROM poetry_source WHERE id='source-quantangshi-239';     -- 空（本迁移补立）
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-276',
--     'source-zizhi-tongjian-events','source-xintangshu-wenyi');        -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-276-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-276-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-276';                                  -- 8（2/2/2/2 绑八行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-276-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_citation WHERE claim_id LIKE 'claim-bg-276-%';  -- 5
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-276'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-276';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-276-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V117_rollback.sql（按 id 全枚举删除；**恰删一枚 source（quantangshi-239——本迁移补立）**；
--   ws-t300-276/tongjian-events/xintangshu-wenyi 系 V018/V015/V016 所立——绝不删；
--   work-t300-276 本体及其 text_line 是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：一枚新建（quantangshi-239——第二十例；附传复用 V016 源） ----------')
    NEW_SOURCES = [{
        'id': 'source-quantangshi-239',
        'title': '全唐詩·卷239（維基文庫卷页——快照内为 transclusion 骨架）',
        'author': None,
        'edition': '全唐詩卷二百三十九（维基文库卷页；快照 vol239.txt 5688 chars——109 个==[[标题锚+207 个{{: 收录锚（差 98 枚——本谱系最大不对称——只登账不猜因），诗文本体零枚——正文各在独立页上；钱起传在新唐書卷203 附传（见 source-xintangshu-wenyi——复用））',
        'url': 'https://zh.wikisource.org/wiki/全唐詩/卷239',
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
            background_rows(BG, 'work-t300-276',
                            {'bg-276-scene': 'SCENE', 'bg-276-city': 'CITY',
                             'bg-276-world': 'WORLD', 'bg-276-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 四框带一作注八行面；CITY ↑锚面+卷239 锚对；WORLD 投匭面；PERSON 附錢起传[复用 V016]） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（七律 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-276-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(117, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        117, BG, CLAIMS, ['source-quantangshi-239'],
        ['-- V117 精确回滚：只删 V117 插入的行（id 全枚举）。**恰删一枚 source（quantangshi-239——',
         '-- 本迁移补立之骨架卷页）**；ws-t300-276/tongjian-events/xintangshu-wenyi 系 V018/V015/V016',
         '-- 所立——绝不删；work-t300-276 本体及其 text_line 是 V018 的行，绝不删。'])


def audit():
    sql = build()
    rb = build_rollback()
    bad = []
    slices = [WS_POEM, WS_UP, V239_ANCHOR, TJ_GUI, XTS_BIO]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：四框带一作注面入引+句读式零重开
    s_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-276-scene')
    if s_ex.count('{{另|') != 4:
        bad.append('SCENE 引文框数非四（恰四枚账硬卡）')
    if '一作「春城紫禁曉陰陰，二月黃鶯飛上林」' not in s_ex:
        bad.append('SCENE 一作整联倒序注面未入引文（一作面第一例硬卡）')
    if '二月黃鶯飛上林，……羞將白髮對華簪。' in cited:
        bad.append('V018 句读式重开了——本迁移引带框带一作注原面不引句读式')
    # CITY：↑锚+骨架锚对入引
    c_exs = [ex for c, s, _, ex in CITATIONS if c == 'claim-bg-276-city']
    if not any('全唐詩/卷239' in e and '全唐詩·卷239]]' in e for e in c_exs):
        bad.append('CITY ↑底本锚面未入引文（链在判例硬卡）')
    if not any('{{:贈闕下裴舍人}}' in e for e in c_exs):
        bad.append('CITY 卷239 骨架锚对未入引文（回环第八例硬卡）')
    # WORLD：投匭面入引+旧立面零重开
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-276-world')
    if '太后命鑄銅為匭' not in w_ex or '求仕進者投之' not in w_ex:
        bad.append('WORLD 投匭面未入引文（献赋官方渠道硬卡）')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-276-world')
    if '坐标' not in w_loc or '只立' not in w_loc:
        bad.append('WORLD locator 须含「坐标对照」+「只立该段纪年」声明')
    if '稱陶韋云' in cited or '集十卷，今編詩十卷。' in cited:
        bad.append('V112/V113 已立面重开了——互指不引')
    # PERSON：附传入引+十才子目零重开
    p_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-276-person')
    if '===附 錢起===' not in p_ex or '終考功郎中。' not in p_ex:
        bad.append('PERSON 附錢起传未入引文（两唐书有传对照硬卡）')
    if '皆能詩齊名' in cited:
        bad.append('十才子目面重开了——V092 已引互指不引')
    # 一枚新建 source（正反断言；复用源零删除）
    check_sources(sql, rb, ['source-quantangshi-239'],
                  ('source-ws-t300-276', 'source-zizhi-tongjian-events', 'source-xintangshu-wenyi'), bad)
    # 判例只引不重开
    check_not_reopen(cited, (
        '二月黃鶯飛上林，……羞將白髮對華簪。',      # V018 276 句读式（本迁移引带框带一作注原面）
        '去年花裏逢君別，……西樓望月幾廻圓。',      # V018/V116 284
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
        '↑ [[全唐詩/卷188#寄全椒山中道士',          # V115 上指锚面
        '↑ [[全唐詩/卷188#寄李儋元錫',              # V116 上指锚面（本迁移上指 卷239 不撞）
        '{{:滁州西澗}}',                           # V112 骨架锚
        '{{:新年作 (劉長卿)}}',                    # V111 骨架锚
        '{{:夕次盱眙縣}}',                         # V113 骨架锚
        '{{:長安遇馮著}}',                         # V114 骨架锚
        '{{:寄全椒山中道士}}',                     # V115 骨架锚
        '{{:寄李儋元錫}}',                         # V116 骨架锚
        '{{:送馮著受李廣州署爲錄事}}',             # V114 名面锚对
        '{{:送元錫楊凌}}',                         # V116 名面锚对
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
        '{{另|黯黯|忽忽}}',                        # V116 单框面
        '力士，潘州人也',                          # V111 潘州面
        '吳仲孺誣奏',                              # V111 诬奏面
        '盱眙人劉行舉獨據縣不從',                  # V113 拒叛面
        '皆能詩齊名',                              # V092 十才子目面
        '===附 韓翃===',                           # V092 附韩翃传面
        '翃字君平，南陽人。',                      # V092 韩翃传起句
        '此乃仕宦之疾徑耳',                        # V047/V054 引尽——对后来关闭
        '{{另|春怨|伊州歌}}',                      # V077
        '曙字文初，',
        '崔顥者，登進士第。',), bad)
    check_shape(BG_LINES, {'bg-276-scene': (1, 2), 'bg-276-city': (3, 4),
                           'bg-276-world': (5, 6), 'bg-276-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-276-ws', 8, bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-276',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '四框页第一例',             # SCENE 判例
        '恰四枚',                   # SCENE 框账
        '整联倒序',                 # SCENE 一作判例
        '照登不裁决',               # SCENE 边界
        '正文第二引第六十五例',     # SCENE
        '底本回环第八例',           # CITY 判例
        '5688 chars',               # CITY fetch 凭证
        '109/207 骨架',             # CITY 骨架账
        '最大不对称',               # CITY 边界语
        '第八张回环纸',             # CITY 谱系
        '第二十例',                 # CITY 源账
        '垂拱投匭',                 # WORLD 判例
        '求仕進者投之',             # WORLD 入引语
        '求仕进的官方渠道',         # WORLD 判例语
        '坐实',                     # WORLD（不坐实——防 bold 拆，取短针）
        '第九十二次判决',           # WORLD
        '闕下」ws2/qts16',          # WORLD 大词登账
        '两唐书有传对照判例',       # PERSON 判例
        '首例有传',                 # PERSON 判例语
        '===附 錢起===',            # PERSON 入引语
        '旧史零新史有',             # PERSON 判例语
        'V016 立的 source-xintangshu-wenyi',  # PERSON 复用断言
        'PENDING 照登零重开',       # PERSON
        'KNOWN 零如实记录第七十三例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 117, bad)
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
              '**四框页第一例+整联倒序一作面第一例**（框恰四枚+一作注恰一枚「春城紫禁曉陰陰，二月黃鶯飛上林」'
              '整联倒序——先剥一作注再剥框拆半==存储八行逐字全同机器断言+V114 整语倒序之别声明+照登不裁决）；'
              '**底本回环第八例**（↑锚入引+fetch 在册恰一 5688 chars+109/207 骨架差 98 枚最大不对称+本体'
              '四针全零机器断言——八张回环纸成族）；**补立单源第二十例**（239 骨架卷页——回滚恰删一枚断言）；'
              '**垂拱投匭**（window 垂拱机器断言+投匭/求仕進各恰一断言+坐标对照声明入 locator+闕下 2/16/11/8·'
              '舍人 6/92/134/130·紫禁 1/0/0/0 账）；**两唐书有传对照判例**（xts 附傳锚+起句+齊名+終官各恰一'
              '断言+复用 V016 源恰零新建+旧唐书零见/xts 恰三见断言+十才子目皆能詩齊名域[V092] 互指零重开+入引'
              '即中止断言）；V018 句读式零重开断言；负证机器复查七层（题面+钱起名面旧零新有+阙下/舍人大词+紫禁'
              '零史面+獻賦账+投匭恰一，快照变动即中止）；前提全库查重硬卡九件（276 句读式域[V018]/页源在册/tj '
              '源在册/xts 文艺传源在册/person 在册/皆能詩齊名域[V092]/稱陶韋云 excerpt 域/V113 书志域/bg id '
              '未立）+九首引句零域断言；七律 **2/2/2/2** 形制断言；零 KNOWN 反向断言；幂等/宽度/主键/版本账本'
              '守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
