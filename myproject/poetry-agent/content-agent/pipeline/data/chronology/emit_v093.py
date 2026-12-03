#!/usr/bin/env python3
"""阶段 D 第 74 首：生成 V093——盧綸《晚次鄂州》(work-t300-131, V018 已立) 四层背景。

**校记入面单枚（V089/V092 制第三枚·最小形态）**：全页 {{另|}} **恰一**断言——只在第三联
「三湘{{另|衰|愁}}鬢」；存储面（V018 八行）取主读「三湘衰鬢逢秋色」；异读「三湘愁鬢逢秋色」
全快照**全零**断言（含 ws——只在此页以标记形态存在）。剥记面与存储逐字全同（生成断言）。

**页面自带系年注（新面型·只登不铸）**：ws 页 notes 行尾缀「至德中作」——整理者的系年注记，
全快照 ws 只此一页/qts=tj=0；整行（含 ↑ 回指 vol279）域空首引。本迁移**只登记不铸造**：
不给 work 挂 time.span，判决面与页面注记分离（系年第六十八次判决）。

**转录面只登账（V090 判例第三枚）**：vol279 锚「==[[晚次鄂州]]==」+指针「{{:晚次鄂州}}」
（qts-wide 各恰一）；净句八针 118 卷全零——source-quantangshi-279 未立（ledgered not quoted）。

**WORLD 两通鉴鄂州窗口（对照面）**：W1 tj-229 興元元年「使其驍將董侍募死士七千人襲鄂州，刺史
李兼偃旗臥鼓閉門以待之。」（偃旗臥鼓面——与诗末联「鼓鼙聲」字面对照、只对照不并读）；W2 tj-253
乾符四年「王仙芝陷鄂州。」。鄂州 tj×19/hist×5 拆账；漢陽 tj×4 皆封爵面（張柬之漢陽公/漢陽王、
王忠嗣漢陽太守——非漢陽城）/hist=0 拆账；鼓鼙 tj=0/hist=0（qts=4 他诗面）。

**PERSON 新唐書本传面入引（附传后的对照升级）**：xts-203「==盧綸==」本传锚+「盧綸字允言，河中
蒲人。避天寶亂，客鄱陽。」+「坐與王縉善，久不調。」+「異日問渠牟：『盧綸、李益何在？』答曰：
『綸從渾瑊在河中。』驛召之，會卒。」——各全hist恰一·域空首引。大暦十才子目 V092 已引——只登
不重开；「文章李益」同名辨面 V033 已引——只对照。jts 零面断言。source-xintangshu-wenyi（V016）
复用。**恰零枚新建 source（V083 同型第五枚）**——复用三枚：source-ws-t300-131（V018）/
source-zizhi-tongjian-events（V015）/source-xintangshu-wenyi（V016）。KNOWN 零如实记录第四十九例。

用法: python3 -I emit_v093.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '晚次鄂州.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V279 = SNAP.qts['vol279.txt']
TJ229 = SNAP.tj['tj-229.txt']
TJ253 = SNAP.tj['tj-253.txt']
X203 = SNAP.hist['xts-卷203.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>', '</poem>',
                        'ws 选本页 <poem> 四联名面存原样（**校记入面**——全页 {{另|}} 恰一：三湘行；'
                        '各行行尾空格照登）')
WS_HDR = slice_between(WS, '{{header',
                       '| notes    = {{Textquality|75%}} ↑ [[全唐詩/卷279#晚次鄂州|全唐詩·卷279]] 至德中作',
                       'ws 页头 header 七行（title/author 域空首引；notes 行 ↑ 回指 vol279+尾缀系年注'
                       '「至德中作」——整理者注记只登不铸）')
WS_CAT = slice_between(WS, '[[Category:唐詩]]', '[[Category:七言律詩]]',
                       'ws 页尾 category 两行（七言律詩 38 页闭域含本页；单行类目 V065/V078/V079/V081 '
                       '已册——只引两行整块；整理者动作不升格）')
W_XIYUAN = slice_between(TJ229, '使其驍將董侍募死士七千人襲鄂州，刺史李兼偃旗臥鼓閉門以待之。',
                         '使其驍將董侍募死士七千人襲鄂州，刺史李兼偃旗臥鼓閉門以待之。',
                         '通鑑 tj-229 興元元年襲鄂州/偃旗臥鼓句（全快照恰一·域空首引）')
W_XIANZHI = slice_between(TJ253, '王仙芝陷鄂州。', '王仙芝陷鄂州。',
                          '通鑑 tj-253 乾符四年陷鄂州句（全快照恰一·域空首引）')
X_ANCHOR = slice_between(X203, '==盧綸==', '==盧綸==', '新唐書卷203「盧綸」本传锚（全hist恰一·域空首引）')
X_OPEN = slice_between(X203, '盧綸字允言，河中蒲人。避天寶亂，客鄱陽。', '盧綸字允言，河中蒲人。避天寶亂，客鄱陽。',
                       '新唐書盧綸传起句（避亂客鄱陽面——全hist恰一·域空首引）')
X_ZUO = slice_between(X203, '坐與王縉善，久不調。', '坐與王縉善，久不調。', '新唐書盧綸传王縉案面（全hist恰一·域空首引）')
X_QUMOU = slice_between(X203, '異日問渠牟：「盧綸、李益何在？」答曰：「綸從渾瑊在河中。」驛召之，會卒。',
                        '異日問渠牟：「盧綸、李益何在？」答曰：「綸從渾瑊在河中。」驛召之，會卒。',
                        '新唐書盧綸传渠牟问答面（驿召会卒——全hist恰一·域空首引）')

# ---------- V018 存储面重建（存储=选本 json=页面剥记面 断言；校记入面单枚） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-131-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 8:
    raise SystemExit('V018 t300-131 存储面不是八行——校记入面断言须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[130]
if _sel['title'] != '晚次鄂州' or _sel['author'] != '盧綸':
    raise SystemExit('选本 131 题面/作者面变了——题面账须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 8, 2)] != _sel['paragraphs']:
    raise SystemExit('存储拆四联 != 选本 json 四联——存储面即选本 json 面断言失效')
if _stored[4] != '三湘衰鬢逢秋色，' or _stored[7] != '更堪江上鼓鼙聲。':
    raise SystemExit('V018 存储三湘行/末行变了——主读面账须重估')
if WS.count('{{另|') != 1:
    raise SystemExit(f'本页 {{另|}} 不再恰一（{WS.count("{{另|")}）——校记入面账须重估')
if not re.search(r'三湘\{\{另\|衰\|愁\}\}鬢', WS):
    raise SystemExit('三湘行校记不再是 {{另|衰|愁}}——主读/异读账须重估')
if re.sub(r'\{\{另\|([^|}]+)\|[^|}]+\}\}', lambda _m: _m.group(1),
          ''.join(l.strip() for l in re.search(r'<poem>(.*?)</poem>', WS, re.S).group(1).split('\n') if l)) \
        != ''.join(_stored):
    raise SystemExit('页面剥记面不再与存储逐字全同——存储即页面剥记面断言失效')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
# ① 净句八针 通鑑/史部/全唐詩 全零
for _c in _stored:
    _net = _c.rstrip('，。？！、')
    if _alltj.count(_net) != 0 or _hist.count(_net) != 0 or _allq.count(_net) != 0:
        raise SystemExit(f'净句「{_net}」在通鑑/史部/全唐詩不再全零——零面账须重估')
# ② 异读「三湘愁鬢逢秋色」全快照全零（含 ws）
for _dom, _txt in (('tj', _alltj), ('hist', _hist), ('qts', _allq),
                   ('ws', ''.join(SNAP.ws.values()))):
    if _txt.count('三湘愁鬢逢秋色') != 0:
        raise SystemExit(f'异读「三湘愁鬢逢秋色」在 {_dom} 出现——异读全零账须重估')
# ③ vol279 转录面各恰一 + 题面簇
if V279.count('==[[晚次鄂州]]==') != 1 or _allq.count('==[[晚次鄂州]]==') != 1:
    raise SystemExit('vol279 锚不再 qts-wide 恰一——转录面账须重估')
if _allq.count('{{:晚次鄂州}}') != 1:
    raise SystemExit('vol279 转录指针不再 qts-wide 恰一——转录面账须重估')
if _allq.count('晚次鄂州') != 2 or sum(t.count('晚次鄂州') for t in SNAP.ws.values()) != 2 \
        or _alltj.count('晚次鄂州') != 0 or _hist.count('晚次鄂州') != 0:
    raise SystemExit('「晚次鄂州」题面簇分布变了——题面拆账须重估')
# ④ 两史账：jts 零面 / xts-203 恰四（锚/起句/渠牟问/才子目）
for _f, _t in SNAP.hist.items():
    if _f.startswith('jts') and _t.count('盧綸') != 0:
        raise SystemExit(f'{_f} 出现「盧綸」——旧史零面账须重估')
if X203.count('盧綸') != 4:
    raise SystemExit('xts-203 盧綸计数不再恰四——本传面账须重估')
# ⑤ 拆账：鄂州/漢陽/鼓鼙/孤帆 分布 + 页面注记唯一
if _alltj.count('鄂州') != 19 or _hist.count('鄂州') != 5:
    raise SystemExit('「鄂州」分布变了——地名簇拆账须重估')
if _alltj.count('漢陽') != 4 or _hist.count('漢陽') != 0:
    raise SystemExit('「漢陽」分布变了——封爵面拆账须重估')
if _alltj.count('鼓鼙') != 0 or _hist.count('鼓鼙') != 0 or _allq.count('鼓鼙') != 4:
    raise SystemExit('「鼓鼙」分布变了——诗面簇拆账须重估')
if _allq.count('孤帆') != 6 or _alltj.count('孤帆') != 0:
    raise SystemExit('「孤帆」分布变了——诗面簇拆账须重估')
_hsz = [k for k, t in SNAP.ws.items() if '至德中作' in t]
if len(_hsz) != 1 or PAGE not in _hsz or _allq.count('至德中作') != 0 or _alltj.count('至德中作') != 0:
    raise SystemExit('页面系年注「至德中作」不再本页独有——注记只登账须重估')
# ⑥ fetch.log 在册凭证 + 类目闭域 + 页名唯一
if SNAP.fetch.count('全唐詩/卷279 -> vol279.txt 2915 chars') != 1:
    raise SystemExit('fetch.log 卷279 在册行变了——底本凭证断言失效')
if [k for k in SNAP.ws if k == PAGE] != [PAGE]:
    raise SystemExit('ws 页名唯一性账须重估')
_q7 = [k for k, t in SNAP.ws.items() if '[[Category:七言律詩]]' in t]
if len(_q7) != 38 or PAGE not in _q7:
    raise SystemExit(f'类目闭域账变了（七言律詩 {len(_q7)}）')

# ---------- 通鉴窗口断言 ----------
window(TJ229, W_XIYUAN, '興元元年')
window(TJ253, W_XIANZHI, '乾符四年')

# ---------- 四层背景正文 ----------
BG = {
    'bg-131-scene': (
        '**校记入面单枚（V089/V092 制第三枚·最小形态）**：全页 {{另|}} **恰一**断言——只在第三联'
        '「三湘{{另|衰|愁}}鬢逢秋色」；存储面（V018 八行）取主读「三湘衰鬢逢秋色」，剥记面与存储'
        '逐字全同（生成断言）；异读「三湘愁鬢逢秋色」全快照**全零**断言（含 ws——只在此页以标记形态'
        '存在）。**只登记不裁决**。**正文第二引第四十一例**：V018 句读式「雲開遠見漢陽城，……更堪'
        '江上鼓鼙聲。」一引在先零重开硬断言。',
    ),
    'bg-131-city': (
        '**转录面只登账（V090 判例第三枚）**：此诗在《全唐詩》卷面**无正文**——vol279 只锚「==[[晚次'
        '鄂州]]==」+ 转录指针「{{:晚次鄂州}}」（qts-wide 各恰一断言）；净句八针 118 卷**全零**断言——'
        '**source-quantangshi-279 未立（ledgered not quoted）**。「晚次鄂州」题面簇 qts=2（锚+指针）/'
        'ws=2（title 行+notes 回指链）/tj=hist=0 拆账。**页面自带系年注（新面型）**：notes 行尾缀'
        '「至德中作」——整理者系年注记，全快照 ws 只此一页/qts=tj=0 断言；整行（含 ↑ 回指）域空首引，'
        '**只登记不铸造**——不给 work 挂 time.span（V048 整理者动作不升格之系年版）。category 两行'
        '（七言律詩 38 页闭域含本页；单行类目 V065/V078/V079/V081 已册——只引整块）整理者动作不升格。',
    ),
    'bg-131-world': (
        '**两通鉴鄂州窗口（对照面不并读）**：W1 tj-229 興元元年「使其驍將董侍募死士七千人襲鄂州，'
        '刺史李兼偃旗臥鼓閉門以待之。」——袭城/偃旗臥鼓面（全快照恰一·域空首引·窗口断言）；W2 tj-253 '
        '乾符四年「王仙芝陷鄂州。」——陷城面（全快照恰一·域空首引·窗口断言）。诗末联「江上鼓鼙聲」'
        '与 W1「偃旗臥鼓」**字面对照、不并读**——两窗口皆晚于页面注记「至德中作」语境，不与本诗系年'
        '相连。「鼓鼙」tj=0/hist=0（qts=4 他诗面）拆账；「鄂州」tj×19/hist×5 拆账；「漢陽」tj×4 皆'
        '封爵面（漢陽公/漢陽王/漢陽太守——非漢陽城）/hist=0 拆账。净句八针通鑑/史部全零。**系年第'
        '六十八次判决**：两窗口只立该段纪年（興元一襲城/乾符四陷城）+页面注记「至德中作」只登不铸——'
        '**零铸造不变量**——不主张本诗作于任何年。',
    ),
    'bg-131-person': (
        '**新唐書本传面入引（V092 附传后的对照升级）**：xts-203「==盧綸==」本传锚+「盧綸字允言，河中'
        '蒲人。避天寶亂，客鄱陽。」+「坐與王縉善，久不調。」+「異日問渠牟：『盧綸、李益何在？』答曰：'
        '『綸從渾瑊在河中。』驛召之，會卒。」——各全hist恰一·域空首引；驿召未至而卒是传面收束。**大暦'
        '十才子目 V092 已引**（「綸與吉中孚、韓翃…」同传）——只登不重开；**「文章李益」同名辨面 V033 '
        '已引**——只对照不挪面。**旧史零面**：快照「盧綸」jts 全零断言。V018 署名 claim 挂 PENDING 零'
        '重开。**恰零枚新建 source（V083 同型第五枚）**——复用三枚：source-ws-t300-131（V018 立）/'
        'source-zizhi-tongjian-events（V015 立）/source-xintangshu-wenyi（V016 立）；audit 断言本文件零'
        'source INSERT、回滚零 source 删除。**KNOWN 零如实记录第四十九例**（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-131-scene': (1, 2), 'bg-131-city': (3, 4),
            'bg-131-world': (5, 6), 'bg-131-person': (7, 8)}
BG_AUDIENCE = {'bg-131-scene': 'PRIMARY', 'bg-131-city': 'JUNIOR',
               'bg-131-world': 'SENIOR', 'bg-131-person': 'JUNIOR'}
BG_TITLES = {
    'bg-131-scene': '眼前：三湘一校记',
    'bg-131-city': '这座城：转录面与至德中作',
    'bg-131-world': '这个天下：鄂州两通鉴窗口',
    'bg-131-person': '这个人：新唐书本传',
}
CLAIMS = {
    'claim-bg-131-scene': ('FACT', 'LIKELY',
        '校记入面单枚（V089/V092 制第三枚）：全页 {{另|}} 恰一断言（三湘行 {{另|衰|愁}}）；存储面'
        '（V018 八行）取主读=剥记面逐字全同断言（生成段）；异读「三湘愁鬢逢秋色」全快照全零断言；'
        '正文第二引第四十一例零重开（V018 句读式不重开断言）'),
    'claim-bg-131-city': ('FACT', 'LIKELY',
        '转录面只登账（V090 判例第三枚）：vol279 锚+转录指针 qts-wide 各恰一断言；净句八针 118 卷全零'
        '断言（source-quantangshi-279 未立·ledgered not quoted）；「晚次鄂州」题面簇 qts2/ws2/tj0/hist0 '
        '拆账；**页面自带系年注**：notes 行尾缀「至德中作」全快照本页独有断言（ws1/qts0/tj0）——只登记'
        '不铸造（不挂 time.span·V048 系年版）；ws 页头 header 七行整块域空首引；category 两行（七言律詩'
        '38 页闭域含本页——整理者动作不升格）'),
    'claim-bg-131-world': ('FACT', 'LIKELY',
        '**两通鉴鄂州窗口对照面**：W1 tj-229 興元元年袭鄂州/偃旗臥鼓面（全快照恰一·域空首引·窗口断言）'
        '+ W2 tj-253 乾符四年王仙芝陷鄂州面（全快照恰一·域空首引·窗口断言）；诗末联鼓鼙聲与 W1 字面'
        '对照不并读；「鼓鼙」tj0/hist0（qts4 他诗面）+「鄂州」tj19/hist5+「漢陽」tj4 皆封爵面/hist0 '
        '拆账断言；净句八针通鑑/史部全零；系年第六十八次判决两窗口只立该段纪年+页面注记只登不铸——'
        '零铸造不变量'),
    'claim-bg-131-person': ('FACT', 'LIKELY',
        '**新唐書本传面入引**：xts-203 盧綸本传锚+起句（避亂客鄱陽）+王縉案面+渠牟问答面（驿召会卒）'
        '——各全hist恰一·域空首引；大暦十才子目 V092 已引只登不重开；「文章李益」辨面 V033 已引只对照；'
        '旧史零面 jts 全零断言；V018 署名 PENDING 零重开；**恰零枚新建 source（V083 同型第五枚）**——'
        '复用 ws-t300-131/tongjian-events/xintangshu-wenyi（V016）——audit 零 INSERT/回滚零 source 删除；'
        'KNOWN 零如实记录第四十九例'),
}
CITATIONS = [
    ('claim-bg-131-scene', 'source-ws-t300-131',
     '选本页 <poem> 四联名面存原样（**校记入面**——全页 {{另|}} 恰一断言/存储=剥记面断言在生成段/'
     'V018 句读式零重开不碰；此页源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-131-city', 'source-ws-t300-131',
     '页头 header 七行（notes 行 ↑ 回指 vol279+尾缀系年注「至德中作」——整行域空首引·整理者注记'
     '**只登记不铸造**·不挂 time.span）+category 两行（七言律詩 38 页闭域含本页——整理者动作：非史料'
     '声明、不升格 V048；转录面与题面簇拆账断言在生成段）',
     join(WS_HDR, WS_CAT)),
    ('claim-bg-131-world', 'source-zizhi-tongjian-events',
     '两通鉴鄂州窗口对照面：興元元年袭鄂州/偃旗臥鼓（tj-229·全快照恰一·域空首引·窗口断言）……乾符'
     '四年王仙芝陷鄂州（tj-253·全快照恰一·域空首引·窗口断言）；与诗末联鼓鼙聲字面对照不并读；'
     '鄂州/漢陽/鼓鼙拆账；零铸造不变量',
     join(W_XIYUAN, W_XIANZHI)),
    ('claim-bg-131-person', 'source-xintangshu-wenyi',
     '新唐書卷203 盧綸本传（锚+起句避亂客鄱陽+王縉案面+渠牟问答驿召会卒面）——各全hist恰一·域空首引；'
     '大暦十才子目 V092 已引不重开；旧史零面断言在生成段；本源 V016 已立——复用零新建',
     join(X_ANCHOR, X_OPEN, X_ZUO, X_QUMOU)),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 74 首·七律八行 **2/2/2/2**——V090 同形制谱系）；史实句均有'
                 '逐字引证；系年第六十八次判决（两通鉴鄂州窗口只立该段纪年——興元一襲城/乾符四陷城——'
                 '页面自带系年注「至德中作」只登不铸——零铸造不变量——不主张本诗作于任何年）；'
                 '**恰零枚新建 source（V083 同型第五枚）**——复用三枚（ws-t300-131 V018 立/tongjian-'
                 'events V015 立/xintangshu-wenyi V016 立）；audit 断言零 source INSERT/回滚零 source '
                 '删除；**校记入面单枚（V089/V092 制第三枚·最小形态）**（全页 {{另|}} 恰一断言·三湘行 '
                 '{{另|衰|愁}}·存储=选本 json=页面剥记面逐字全同·异读「三湘愁鬢逢秋色」全快照全零断言·'
                 '只登记不裁决）；**转录面只登账（V090 判例第三枚）**（vol279 锚+指针各恰一·净句八针 '
                 '118 卷全零——source-quantangshi-279 未立 ledgered not quoted·「晚次鄂州」qts2/ws2/'
                 'tj0/hist0 拆账）；**页面自带系年注新面型**（notes 尾缀「至德中作」ws 本页独有/qts=tj='
                 '0——只登记不铸造）；**两通鉴鄂州窗口**（興元一偃旗臥鼓/乾符四陷城——各恰一·域空首引·'
                 '与诗末联字面对照不并读——鄂州 tj19/hist5·漢陽 tj4 封爵面/hist0·鼓鼙 tj=hist=0 拆账）；'
                 '**新唐書本传面入引**（盧綸本传锚+起句+王縉案+渠牟问答驿召会卒——各全hist恰一·域空'
                 '首引·大暦十才子目 V092 已引不重开·「文章李益」面 V033 已引只对照·旧史 jts 零面断言·'
                 'V018 署名 PENDING 零重开）；净句八针通鑑/史部/全唐詩全零；正文第二引第四十一例零重开；'
                 'KNOWN 零如实记录第四十九例（audit 反向断言）；判例关键语零入引文。' for k in BG}


DESC_EN = 'Lu Lun\'s "Lodging Late at Ezhou" (work-t300-131) background layers (stage-D poem 74; seven-character regulated verse, eight lines, bgline mapping 2/2/2/2 — same lineage as V090). Dating verdict sixty-eighth: the two Tongjian Ezhou windows establish only their own segments\' chronology (Xingyuan 1st year = the raid on Ezhou / "lowering banners and silencing drums"; Qianfu 4th year = Wang Xianzhi takes Ezhou) — and the page\'s own dating note "至德中作" (composed during the Zhide era) is registered but never minted: zero minting, no time.span, no claim about the poem\'s date. NEW SOURCE, exactly ZERO: fifth zero-new-source migration of the V083 type — three sources reused: source-ws-t300-131 (V018), source-zizhi-tongjian-events (V015), source-xintangshu-wenyi (V016); audit asserts zero poetry_source INSERT / zero source deletions in rollback. COLLATION-INTO-FACE, single marker (third instance, minimal form): exactly one {{另|}} on the page (asserted) — 三湘{{另|衰|愁}}鬢; stored face takes the main reading, marker-stripped page == stored verbatim (generation-asserted); the alternate reading 三湘愁鬢逢秋色 is zero across the whole snapshot including ws — registered, never adjudicated. TRANSCLUSION FACE, LEDGERED (third instance of the V090 precedent): vol279 carries only anchor + pointer (each exactly once qts-wide); the 8 net-sentence needles zero across all 118 volumes; source-quantangshi-279 NOT established (ledgered not quoted). PAGE-BORROWED DATING NOTE, new face type: the notes line\'s suffix "至德中作" is unique to this page snapshot-wide (ws 1 / qts 0 / tj 0, asserted) — registered as an editor\'s annotation, never promoted to a chronology claim. WORLD: two Tongjian windows cited as contrast faces only — 興元 1st year (assault on Ezhou, 偃旗臥鼓) + 乾符 4th year (Wang Xianzhi takes Ezhou), each exactly once, domain-empty first citations; the poem\'s 鼓鼙聲 vs the window\'s 偃旗臥鼓 is a word-level echo, not merged; 鄂州 tj×19/hist×5, 漢陽 tj×4 all title-of-nobility faces (not the city)/hist 0, 鼓鼙 tj=hist=0 (4 other-poem faces in Quanshi) — disaggregated. PERSON: a full biography in the New Tang Book (upgrade from V092\'s attached biography): anchor ==盧綸== + "盧綸字允言，河中蒲人。避天寶亂，客鄱陽。" + the Wang Jin liability + the Qumou Q&A ending "驛召之，會卒" — all exactly once, domain-empty first citations; the Ten Poets roster already cited in V092 (not reopened); the 文章李益 disambiguation already in V033 (contrast only); zero face in the Old Tang Book (asserted). KNOWN zero honestly recorded (forty-ninth instance); body use-ceiling forty-first instance.'


def build():
    L = []
    A = L.append
    A("""-- V093：盧綸《晚次鄂州》(work-t300-131) 四层背景（阶段 D 第 74 首·校记单枚与本传同名朝）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052、V053、V055–V092 已执行
--       （work-t300-131 与其 text-work-t300-131-ws 八行（version_code=ws-raw——V018 立此诗正文
--       走选本页路：维基文库页面 晚次鄂州，底本 全唐詩；存储八行=选本 json 四联=**页面剥记面**
--       逐字全同（生成断言——校记入面单枚：页面 {{另|}} 恰一处（三湘行 {{另|衰|愁}}），剥记后与
--       存储全同——V089/V092 同制最小形态）；claim-t300-131-text 之 KNOWN 句读式「雲開遠見漢陽城，
--       ……更堪江上鼓鼙聲。」在册零重开不碰；source-ws-t300-131（V018 立）、
--       source-zizhi-tongjian-events（V015 立）、source-xintangshu-wenyi（V016 立——本传面之本）
--       都是既有行——**本迁移恰零枚新建 source（V083 同型第五枚）**——audit 断言本文件零
--       poetry_source INSERT、回滚零 source 删除；person-tang-lu-lun 挂 PENDING 署名（V018）；
--       判例在册句（V018 131/283/296/298/300 句读式、V033「文章李益」辨面、V092 附韓翃诸面与
--       大暦十才子目、V089–V091 岑面与通鑑窗句——只对照不重开）。
--
-- 数据源（可复现）：emit_v093.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/晚次鄂州.txt（<poem> 四联名面·{{另|}} 恰一（三湘行）；剥记面与存储/json 逐字全同；
--   title/author 行域空；notes 行 ↑ 回指 vol279+尾缀系年注「至德中作」（ws 本页独有断言）；
--   category 两行——七言律詩 38 页闭域含本页）；全唐詩快照卷279（锚「==[[晚次鄂州]]==」+指针
--   「{{:晚次鄂州}}」各 qts-wide 恰一——**转录面只登账**：诗体在卷面零面·净句八针全零断言——
--   source-quantangshi-279 未立 ledgered not quoted）+选本 json（第 131 首——題/作者面；四联=
--   存储拆联断言）+V018 存储面重建（八行=选本 json 四联=页面剥记面断言）+fetch.log（卷279 2915
--   chars 在册凭证只断言不入引）+通鑑 75 卷（**两通鉴鄂州窗口**：tj-229 興元元年「使其驍將董侍
--   募死士七千人襲鄂州，刺史李兼偃旗臥鼓閉門以待之。」全快照恰一·域空首引·窗口断言；tj-253 乾符
--   四年「王仙芝陷鄂州。」全快照恰一·域空首引·窗口断言；「鄂州」tj×19/hist×5、「漢陽」tj×4 皆
--   封爵面/hist=0、「鼓鼙」tj=hist=0（qts=4 他诗面）拆账断言）+史部 14 文件（**新唐書本传面入引**：
--   xts-203 ==盧綸== 锚+「盧綸字允言，河中蒲人。避天寶亂，客鄱陽。」+「坐與王縉善，久不調。」+
--   「異日問渠牟：『盧綸、李益何在？』答曰：『綸從渾瑊在河中。』驛召之，會卒。」——各全hist恰一·
--   域空首引；**旧史零面**：「盧綸」jts 全零断言；xts-203 盧綸恰四断言（锚/起句/渠牟问/才子目））+
--   全唐詩负证（净句八针全零；异读「三湘愁鬢逢秋色」全快照含 ws 全零）+既有迁移引文域逐句查重——
--   在册零重开、复用源在册前提全部生成时断言。**系年第六十八次判决**：两通鉴窗口只立该段纪年+页面
--   系年注「至德中作」只登不铸——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 4 组逐字引用（(claim,source) 主键每对恰一行）+
--   4 background_line（七律八行 **2/2/2/2**：scene→1,2 city→3,4 world→5,6 person→7,8，
--   绑 text-work-t300-131-ws 的 8 行）+ 恰零枚新建 source（复用三枚）+ 不碰 poetry_text_line。
-- 不做：**不新建任何 source**（audit 断言零枚、回滚零 source 删除）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——
--   页面 notes 自带「至德中作」注记也不铸（只登不铸见上）——见下。
--
-- 诚实边界（这首的边界是「一校记不裁决、卷面只转录、页面注记不铸年、传面不并读」）：
--   * **校记即校记**：一枚 {{另|}} 照登；剥记面=存储=json 三面逐字全同是快照现状，只断言不解释；
--     异读「三湘愁鬢逢秋色」全快照零面即零面；
--   * **转录面只登账不引**：vol279 锚+指针是快照事实，source-quantangshi-279 未立——不引卷面
--     （诗体在卷面零面——引无可引）；
--   * **页面系年注只登不铸**：「至德中作」是整理者注记——不升格为 time.span、不与通鑑窗口拼年
--     （V048 之系年版——本库第一次遇页面自带年代注，边界照守）；
--   * **两通鉴窗口只立该段纪年**：興元一襲城/乾符四陷城——与诗末联「鼓鼙聲」是字面回声不是史实
--     关联（对照不并读）；窗口与本诗语境不相连（零铸造不变量）；
--   * **本传面照登不并读**：避亂/王縉案/驿召会卒都是传文记载——不引申为本诗本事；才子目 V092
--     已引不重开；「文章李益」面 V033 已引只对照；旧史零面即零面；
--   * 「通鉴无名/净句全零」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第四十九例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014–V018/V020–V027/V032/V033/V035/V039/V042/V047–V049/V052/V053/V055–V092
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 92，不含 93
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-131-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-131','source-zizhi-tongjian-events',
--                                             'source-xintangshu-wenyi');  -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-131-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-131-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-131';                                  -- 4（2/2/2/2 绑八行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-131-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id='source-xintangshu-wenyi';  -- 恰 1（V016 立——未增）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-131'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0——页面注记不铸）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-131';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-131-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V093_rollback.sql（按 id 全枚举删除；**零 source 删除**——本迁移零新建；
--   ws-t300-131/tongjian-events/xintangshu-wenyi 系 V018/V015/V016 所立——绝不删；
--   work-t300-131 本体与其 text_line 8 行都是 V018 的行，绝不删）
START TRANSACTION;""")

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
            background_rows(BG, 'work-t300-131',
                            {'bg-131-scene': 'SCENE', 'bg-131-city': 'CITY',
                             'bg-131-world': 'WORLD', 'bg-131-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文 ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（七律八行 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-131-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during——页面注记「至德中作」也不铸；零 relation；理由在文件头） ----------')
    A(version_row(93, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        93, BG, CLAIMS, [],
        ['-- V093 精确回滚：只删 V093 插入的行（id 全枚举）。**零 source 删除**——本迁移恰零枚',
         '-- 新建（V083 同型第五枚）；ws-t300-131 系 V018 所立、zizhi-tongjian-events 系 V015',
         '-- 所立、xintangshu-wenyi 系 V016 所立——绝不删；work-t300-131 本体与其 text_line 8 行',
         '-- 都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V093',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '雲開遠見漢陽城，……更堪江上鼓鼙聲。', ['V018']),
        ('本诗选本页源已立(V018 立——再复用前提)', 'source-ws-t300-131', None),
        ('通鑑事件源已立(V015 立——再复用前提)', 'source-zizhi-tongjian-events', None),
        ('新唐书源已立(V016 立——本传面之本)', 'source-xintangshu-wenyi', None),
        ('本迁移 content id 未立前提', 'bg-131-scene', [])):
    _mode = 'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 四联名面存原样(域空首引——校记入面单枚)', WS_POEM),
        ('ws title 行(域空首引)', '| title    = 晚次鄂州'),
        ('ws author 行(域空首引)', '| author   = 盧綸'),
        ('ws notes 行 ↑ 回指+至德中作(域空首引——页面系年注只登不铸)',
         '| notes    = {{Textquality|75%}} ↑ [[全唐詩/卷279#晚次鄂州|全唐詩·卷279]] 至德中作'),
        ('ws 类目两行块(域空首引——单行 V065/V078/V079/V081 已册只引两行整块)',
         '[[Category:唐詩]]\n[[Category:七言律詩]]'),
        ('通鑑 興元一襲鄂州/偃旗臥鼓针(域空首引)',
         '使其驍將董侍募死士七千人襲鄂州，刺史李兼偃旗臥鼓閉門以待之。'),
        ('通鑑 乾符四陷鄂州针(域空首引)', '王仙芝陷鄂州。'),
        ('新唐書 盧綸本传锚(域空首引)', '==盧綸=='),
        ('新唐書 盧綸传起句(域空首引)', '盧綸字允言，河中蒲人。避天寶亂，客鄱陽。'),
        ('新唐書 王縉案面(域空首引)', '坐與王縉善，久不調。'),
        ('新唐書 渠牟问答面(域空首引)', '異日問渠牟：「盧綸、李益何在？」答曰：「綸從渾瑊在河中。」驛召之，會卒。')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_HDR, WS_CAT, W_XIYUAN, W_XIANZHI,
              X_ANCHOR, X_OPEN, X_ZUO, X_QUMOU]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：校记面要素入引（带标记原样）
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-131-scene' and s == 'source-ws-t300-131')
    if '三湘{{另|衰|愁}}鬢逢秋色' not in s_ws:
        bad.append('SCENE 校记面要素「三湘{{另|衰|愁}}鬢逢秋色」未入引文（校记入面单枚硬卡——V089/V092 同制）')
    if s_ws.count('{{另|') != 1:
        bad.append(f'SCENE 引文（<poem> 面）校记标记不再恰一（{s_ws.count("{{另|")}）——恰一账须入引文对齐')
    if '雲開遠見漢陽城，……更堪江上鼓鼙聲。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样面，句读式不重开')
    # CITY：header（notes 系年注）+category 两行入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-131-city' and s == 'source-ws-t300-131')
    for tok in ('| title    = 晚次鄂州', '| author   = 盧綸',
                '| notes    = {{Textquality|75%}} ↑ [[全唐詩/卷279#晚次鄂州|全唐詩·卷279]] 至德中作',
                '[[Category:唐詩]]', '[[Category:七言律詩]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（页头+系年注+类目硬卡）')
    c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-131-city' and s == 'source-ws-t300-131')
    if '不升格' not in c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    if '只登记不铸造' not in c_loc:
        bad.append('CITY 选本 locator 须含「只登记不铸造」声明（页面系年注记账）')
    if '至德中作' not in c_loc:
        bad.append('CITY 选本 locator 须含「至德中作」记账')
    # WORLD：两窗口句都入引
    w_tj = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-131-world' and s == 'source-zizhi-tongjian-events')
    for tok in ('使其驍將董侍募死士七千人襲鄂州', '王仙芝陷鄂州。'):
        if tok not in w_tj:
            bad.append(f'WORLD 通鉴窗口针「{tok[:12]}」未入引文（两窗口入册硬卡）')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-131-world' and s == 'source-zizhi-tongjian-events')
    if '零铸造' not in w_loc:
        bad.append('WORLD 通鉴 locator 须含「零铸造」声明（系年判决记账）')
    if '不并读' not in w_loc:
        bad.append('WORLD 通鉴 locator 须含「不并读」声明（字面回声记账）')
    # PERSON：本传四件入引；不重开声明入 locator
    p_x = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-131-person' and s == 'source-xintangshu-wenyi')
    for tok in ('==盧綸==', '盧綸字允言，河中蒲人。避天寶亂，客鄱陽。', '坐與王縉善，久不調。', '驛召之，會卒。'):
        if tok not in p_x:
            bad.append(f'PERSON 本传面要素「{tok[:14]}」未入引文（本传面硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-131-person' and s == 'source-xintangshu-wenyi')
    if '不重开' not in p_loc and '旧史零面' not in p_loc:
        bad.append('PERSON locator 须含「不重开/旧史零面」声明（诚实记账）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '雲開遠見漢陽城，……更堪江上鼓鼙聲。',         # V018 本诗句读式
        '春城無處不飛花，……輕煙散入五侯家。',         # V018 283 句读式
        '故園東望路漫漫，……憑君傳語報平安。',         # V018 300 句读式
        '聯步趨丹陛，……自覺諫書稀。',                 # V018 298 句读式
        '輪臺城頭夜吹角，……今見功名勝古人。',          # V018 296 句读式
        '===附 韓翃===',                              # V092 附传锚
        '翃字君平，南陽人。',                          # V092 附传起句
        '時有兩韓翃，其一爲刺史，宰相請孰與，德宗曰：「與詩人韓翃。」終中書-{舍}-人。',  # V092 两韩翃
        '綸與吉中孚、韓翃、錢起、司空曙、苗-{發}-、崔峒、耿湋、夏侯審、李端皆能詩齊名，號「大暦十-{才}-子」。',  # V092 才子目
        '故世言「文章李益」以辨-{云}-。',              # V033 文章李益辨面
        '通考岑參南陽人{{YL|天寶三載}}進士解褐為衛率府兵曹參軍',   # V089 通考面
        '{{SK anchor|岑參兄弟皆好}}',                  # V090 兄弟皆好锚
        '補闕連車載，拾遺平斗量；欋推侍御史，碗脫校書郎。',   # V090 長壽谚面
        '宋之問詩故園長在目',                          # V091 注家故园面
        '平安火不至，上始懼。',                        # V091 至德一面
        '上置酒宴貴近於禁中',                          # V092 大曆五寒食宴面
        '每寒食遣吏分祭其先',                          # V092 咸通六祭先面
        '近鄉情更怯', '秦時明月漢時關，……不教胡馬度陰山。',
        '杜甫，字子美', '天寳末，獻《三大禮賦》',
        '名可久，以字行，越州人。',
        '起，呉興人。',                                 # 钱起传面（只对照）
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-131-scene': (1, 2), 'bg-131-city': (3, 4),
                           'bg-131-world': (5, 6), 'bg-131-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-131-ws', 8, bad)
    # 恰零枚新建 source（正反断言；复用源零删除）
    check_sources(sql, rb, [],
                  ('source-ws-t300-131', 'source-zizhi-tongjian-events',
                   'source-xintangshu-wenyi'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=4)
    check_no_cast(sql, ('work-t300-131',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '校记入面单枚',                # SCENE
        '只登记不裁决',                # SCENE
        '正文第二引第四十一例',        # SCENE
        '转录面只登账',                # CITY V090 判例第三枚
        '不升格',                      # CITY V048
        'ledgered not quoted',         # CITY quantangshi-279 未立
        '页面自带系年注',              # CITY 新面型
        '只登记不铸造',                # CITY 系年版
        '两通鉴鄂州窗口',              # WORLD
        '字面对照、不并读',            # WORLD 鼓鼙回声
        '零铸造',                      # WORLD
        '拆账',                        # WORLD 鄂州/漢陽/鼓鼙
        '本传面入引',                  # PERSON
        'V092 已引',                   # PERSON 才子目不重开
        '恰零枚新建 source',           # PERSON V083 同型第五枚
        'KNOWN 零如实记录第四十九例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 93, bad)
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
        print(f'dry-run: sql {len(sql)} B, rollback {len(rb)} B — 引文 9 切片逐字过审且全部进引文；'
              f'**校记入面单枚（V089/V092 制第三枚·最小形态）**（全页 {{{{另|}}}} 恰一断言·三湘行 '
              f'{{{{另|衰|愁}}}}·存储=选本 json=页面剥记面逐字全同断言·异读「三湘愁鬢逢秋色」全快照'
              f'（含 ws）全零断言·V018 句读式零重开断言）；**转录面只登账**（vol279 锚+指针各 qts-wide '
              f'恰一·净句八针 118 卷全零——source-quantangshi-279 未立 ledgered not quoted·「晚次鄂州」'
              f'qts2/ws2/tj0/hist0 拆账只登记）；**页面自带系年注新面型**（notes 尾缀「至德中作」ws 本页'
              f'独有/qts=tj=0 断言——只登记不铸造·不挂 time.span——V048 系年版）；**两通鉴鄂州窗口**'
              f'（興元一袭鄂州/偃旗臥鼓+乾符四王仙芝陷鄂州——各全快照恰一·域空首引·窗口断言·与诗末联'
              f'鼓鼙聲字面对照不并读——鄂州 tj19/hist5·漢陽 tj4 封爵面/hist0·鼓鼙 tj=hist=0/qts4 拆账'
              f'断言）；**新唐書本传面入引**（==盧綸== 锚+起句避亂客鄱陽+王縉案+渠牟问答驿召会卒——各'
              f'全hist恰一·域空首引·大暦十才子目 V092 已引不重开·「文章李益」面 V033 已引只对照·旧史 '
              f'jts 全零断言）；负证机器复查七层（净句八针通鑑/史部/全唐詩全零+异读全快照含 ws 全零+'
              f'vol279 转录面各恰一+题面簇拆账断言+旧史零面逐文件与 xts 恰四断言+鄂州/漢陽/鼓鼙/孤帆/'
              f'至德中作分布断言+fetch 279 在册行断言+类目闭域 38 断言，快照变动即中止）；前提全库查重'
              f'硬卡五件（V018 句读式域 [V018]/ws-t300-131 与 tongjian-events 与 xintangshu-wenyi 复用'
              f'三枚在册/bg-131-scene 未立）+十一首引句零域断言；SCENE 校记面要素入引+恰一对齐断言+'
              f'V018 句读式零入引断言；CITY 五形制件入引+不升格/只登记不铸造/至德中作声明入 locator；'
              f'WORLD 两窗口针入引+零铸造/不并读声明入 locator；PERSON 本传四要素入引+不重开声明入 '
              f'locator；判例只引不重开断言（含 V018 五首句读式/V033 文章李益/V092 附传与才子目/岑參诸'
              f'句在内）；七律八行 **2/2/2/2** 形制断言（V090 同形制谱系）；零 KNOWN 反向断言；**恰零枚'
              f'新建 source 正反断言（INSERT 零枚/回滚零 source 删除）+复用三枚零删除断言（V083 同型'
              f'第五枚）**；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
