#!/usr/bin/env python3
"""阶段 D 第 78 首：生成 V097——崔顥《行經華陰》(work-t300-153, V018 已立) 四层背景。

**校记两枚异形（V093 单枚最小形态第三枚 + 一作题面域空首引）**：页面 {{另|}} 恰一枚——三联
「驛樹西連漢{{另|畤|時}}平」；title 行 {{*|一作山}} 恰一枚（一作变题异形——题面变体首引）；剥主文
（「畤」）后页面诗面 = V018 存储八行 = 选本 json 四联逐字全同（断言）；异读「漢時平」「行經華山」
全快照四域全零断言。页头无「| times」行断言（header 异形制面——101 页闭域不含此页）。

**采集失败只登账（判例第一枚）**：《全唐詩》卷130 **不在快照**——fetch.log 两次尝试行
「全唐詩/卷130: 全唐詩/卷130」×2 +「卷130: FAILED both name forms」×1 只断言登记；页面 notes↑
回指的底本卷面在快照不存在——题面簇 qts=0/ws=2/tj=hist=0 拆账（与 V096 卷面在而只转录成对照）。

**净句八针 tj/hist/qts 全零断言**（全零制——卷面缺席更无句面）。

**WORLD 两通鉴窗口（该县两朝面）**：W1 tj-195 貞觀「出元方為華陰令」（韋元方出令面——全快照恰一·
域空首引）；W2 tj-215 天寶「發馮翊、華陰民夫築會昌城」（築城面——全快照恰一·域空首引）。華陰
tj12/hist6/qts14/ws2 拆账——其余十面（棄郡走/勿取華陰/克華陰/楊綰疏/晚唐四面）只登不引；太華
tj1 面（冊太華公主）只登。「崔顥」tj=0 全快照零名断言（与 V096 高適 tj5 成对照——诗行经其县而通鑑无其人）。

**PERSON 本传锚在面（V096 零锚对偶）**：jts-190下「=崔顥=」锚恰一断言——崔顥是快照里有本传锚的人；
传首「崔顥者，登進士第。」「有俊才無士行」等 V016 已引只对照（域占）；入引两面皆行为面：
①jts 娶妻面「及遊京師，娶妻擇有貎者，稍不惬意即去之，前後數四。」（全hist恰一·域空首引）；
②xts-203 附伝锚「===附 崔顥===」+娶妻面「娶妻惟擇美者，俄又棄之，凡四五娶。」（各全hist恰一·
域空首引）。名位圈两面（jts V031/V038、xts「同知名者…皆位不顯」V038）只对照不重开；xts-166/
qss-03 面只登不引（无源即不引）。**恰零枚新建 source（V083 同型第八枚）**——复用四枚：
ws-t300-153（V018）/tongjian-events（V015）/jiutangshu-wenyuan（V016）/xintangshu-wenyi（V016）。
KNOWN 零如实记录第五十三例。

用法: python3 -I emit_v097.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '行經華陰.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
TJ195 = SNAP.tj['tj-195.txt']
TJ215 = SNAP.tj['tj-215.txt']
J190D = SNAP.hist['jts-卷190下.txt']
X203 = SNAP.hist['xts-卷203.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>', '</poem>',
                        'ws 选本页 <poem> 联名面存原样（句校记一枚原样入面——V093 单枚最小形态第三枚）')
WS_HDR = slice_between(WS, '{{header',
                       '| notes    = {{Textquality|75%}}↑ [[全唐詩/卷130#行經華陰|全唐詩·卷130]]',
                       'ws 页头（title 行含 {{*|一作山}} 一作变题域空首引；notes 行 {{Textquality|75%}}+'
                       '↑ 回指卷130——该卷面不在快照（采集失败只登账）——整行域空首引）')
WS_CAT = slice_between(WS, '[[Category:唐詩]]', '[[Category:七言律詩]]',
                       'ws 页尾 category 两行（两行块 32 页闭域/七言律詩 38 页闭域——整理者动作不升格）')
W_HUAYIN_LING = slice_between(TJ195, '出元方為華陰令', '出元方為華陰令',
                              '通鑑 tj-195 貞觀韋元方出令華陰面（全快照恰一·域空首引）')
W_HUAYIN_ZHU = slice_between(TJ215, '發馮翊、華陰民夫築會昌城', '發馮翊、華陰民夫築會昌城',
                             '通鑑 tj-215 天寶發民夫築會昌城面（全快照恰一·域空首引）')
J_QUQI = slice_between(J190D, '及遊京師，娶妻擇有貎者，稍不惬意即去之，前後數四。',
                       '及遊京師，娶妻擇有貎者，稍不惬意即去之，前後數四。',
                       '旧唐書卷190下 崔顥本传娶妻行为面（传首诸面 V016 已占只对照不取——全hist恰一·域空首引）')
X_FU = slice_between(X203, '===附 崔顥===', '===附 崔顥===',
                     '新唐書卷203 孟浩然传下附崔顥锚（全hist恰一·域空首引）')
X_QUQI = slice_between(X203, '娶妻惟擇美者，俄又棄之，凡四五娶。',
                       '娶妻惟擇美者，俄又棄之，凡四五娶。',
                       '新唐書卷203 附伝崔顥娶妻行为面（全hist恰一·域空首引）')

# ---------- V018 存储面重建（剥主文后页面诗面=存储=json 四联 逐字全同） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-153-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 8:
    raise SystemExit('V018 t300-153 存储面不是八行——存储面账须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[152]
if _sel['title'] != '行經華陰' or _sel['author'] != '崔顥':
    raise SystemExit('选本 153 题面/作者面变了——题面账须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 8, 2)] != _sel['paragraphs']:
    raise SystemExit('存储拆四联 != 选本 json 四联——存储面即选本 json 面断言失效')
if WS.count('{{另|') != 1:
    raise SystemExit(f'本页 {{另|}} 不再恰一枚（{WS.count("{{另|")}）——句校记账须重估')
if WS.count('{{*|') != 1:
    raise SystemExit(f'本页 {{*|}} 不再恰一枚（{WS.count("{{*|")}）——一作题校记账须重估')
if not re.search(r'漢\{\{另\|畤\|時\}\}平', WS):
    raise SystemExit('三联句校枚位/两式变了——句校记账须重估')
if '| title    = 行經華陰{{*|一作山}}' not in WS:
    raise SystemExit('title 一作面变了——一作题校记账须重估')
if WS.count('| times') != 0:
    raise SystemExit('此页出现 times 行——页头异形制断言须重估')
_strip = re.sub(r'\{\{另\|([^|]*)\|[^}]*\}\}', r'\1',
                re.search(r'<poem>(.*?)</poem>', WS, re.S).group(1))
if ''.join(l.strip() for l in _strip.split('\n') if l) != ''.join(_stored):
    raise SystemExit('剥主文后页面诗面不再与存储逐字全同——存储即剥记页面诗面断言失效')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
# ① 净句八针 通鑑/史部/全唐詩 全零（全零制——卷面缺席更无句面）
for _c in _stored:
    _net = re.sub(r'[，。？！、]', '', _c)
    if _alltj.count(_net) != 0 or _hist.count(_net) != 0 or _allq.count(_net) != 0:
        raise SystemExit(f'净句「{_net}」在通鑑/史部/全唐詩不再全零——零面账须重估')
# ② 采集失败只登账：vol130 不在快照 + fetch.log 三行在册
if 'vol130.txt' in SNAP.qts:
    raise SystemExit('vol130 入快照了——采集失败只登账断言须重估（题面簇要重拆）')
if SNAP.fetch.count('全唐詩/卷130: 全唐詩/卷130') != 2 \
        or SNAP.fetch.count('卷130: FAILED both name forms') != 1:
    raise SystemExit('fetch.log 卷130 尝试/失败行变了——采集失败凭证断言失效')
# ③ 题面簇 + 异读两式全零
if _allq.count('行經華陰') != 0 or sum(t.count('行經華陰') for t in SNAP.ws.values()) != 2 \
        or _alltj.count('行經華陰') != 0 or _hist.count('行經華陰') != 0:
    raise SystemExit('题面簇分布变了——题面拆账须重估（qts 应为 0——卷面缺席）')
for _var in ('漢時平', '行經華山'):
    if _allq.count(_var) != 0 or sum(t.count(_var) for t in SNAP.ws.values()) != 0 \
            or _alltj.count(_var) != 0 or _hist.count(_var) != 0:
        raise SystemExit(f'异读面「{_var}」不再全快照全零——校记两式账须重估')
if sum(t.count('漢{{另|畤|時}}平') for t in SNAP.ws.values()) != 1:
    raise SystemExit('带记句「漢{{另|畤|時}}平」ws 计数变了——校记枚唯一断言须重估')
# ④ 崔顥 本传锚在面 + 入引面唯一 + 人面簇
if J190D.count('=崔顥=') != 1:
    raise SystemExit('jts-190下「=崔顥=」锚不再恰一——本传锚在面断言须重估')
for _p in ('及遊京師，娶妻擇有貎者，稍不惬意即去之，前後數四。',
           '===附 崔顥===', '娶妻惟擇美者，俄又棄之，凡四五娶。'):
    if _hist.count(_p) != 1:
        raise SystemExit(f'入引行为面「{_p[:12]}…」计数变了——PERSON 账须重估')
if _alltj.count('崔顥') != 0 or _hist.count('崔顥') != 10 \
        or sum(t.count('崔顥') for t in SNAP.ws.values()) != 5:
    raise SystemExit('「崔顥」面簇分布变了——人面拆账须重估（通鑑零名断言）')
# ⑤ 已占域面在域（传首 V016 / 名位圈 jts V031+V038、xts V038 / 类目两行块 V096）
_V016 = next(iter(POETRY_SQL_DIR.glob('V016__*.sql')), None)
if _V016 is None or '崔顥者，登進士第。' not in _V016.read_text(encoding='utf-8'):
    raise SystemExit('传首面不再 V016 已引——域占账须重估')
for _face, _files in (('開元、天寳間，文士知名者', ('V031', 'V038')),
                      ('開元、天寶間，同知名者王昌齡、崔顥，皆位不顯。', ('V038',))):
    for _v in _files:
        _f = next(iter(POETRY_SQL_DIR.glob(_v + '__*.sql')), None)
        if _f is None or _face not in _f.read_text(encoding='utf-8'):
            raise SystemExit(f'名位圈面不再 {_v} 已引——只对照域占账须重估')
# ⑥ 通鑑只登面各恰一 + 华阴/太华 拆账
for _z in ('河東、華陰、馮翊、上洛防禦使皆棄郡走', '願敕子儀勿取華陰', '克華陰、弘農二郡',
          '禮部侍郎華陰楊綰上疏', '冊武惠妃女為太華公主'):
    if _alltj.count(_z) != 1:
        raise SystemExit(f'通鑑只登面「{_z[:12]}…」计数变了——只登拆账须重估')
if _alltj.count('華陰') != 12 or _hist.count('華陰') != 6 or _allq.count('華陰') != 14 \
        or sum(t.count('華陰') for t in SNAP.ws.values()) != 2:
    raise SystemExit('「華陰」面簇分布变了——县面拆账须重估')
if _alltj.count('太華') != 1:
    raise SystemExit('「太華」通鑑计数变了——太華只登账须重估')
# ⑦ ws 形制/类目闭域 + 页名唯一
_blk2 = sum(1 for t in SNAP.ws.values() if '[[Category:唐詩]]\n[[Category:七言律詩]]' in t)
_q7l = sum(1 for t in SNAP.ws.values() if '[[Category:七言律詩]]' in t)
_t75 = sum(1 for t in SNAP.ws.values() if 'Textquality|75%' in t)
_sb = sum(1 for t in SNAP.ws.values() if '{{唐詩三百首}}' in t)
_star = sum(1 for t in SNAP.ws.values() if '{{*|' in t)
if _blk2 != 32 or _q7l != 38 or _t75 != 162 or _sb != 268 or _star != 41:
    raise SystemExit(f'ws 形制/类目闭域账变了（两行块 {_blk2}/七律 {_q7l}/75% {_t75}/三百首 {_sb}/一作 {{星| {_star}）')
if [k for k in SNAP.ws if k == PAGE] != [PAGE]:
    raise SystemExit('ws 页名唯一性账须重估')

# ---------- 通鉴窗口断言 ----------
window(TJ195, W_HUAYIN_LING, '貞觀')
window(TJ215, W_HUAYIN_ZHU, '天寶')

# ---------- 四层背景正文 ----------
BG = {
    'bg-153-scene': (
        '**校记两枚异形（V093 单枚最小形态第三枚）**：页面 {{另|}} **恰一枚**断言——三联「驛樹西連漢'
        '{{另|畤|時}}平」；另 title 行 {{*|一作山}} **恰一枚**断言（一作变题——题面变体异形·域空首引）；'
        '剥主文（「畤」）后页面诗面=V018 存储八行=选本 json 四联**逐字全同**断言（生成段）；异读'
        '「漢時平」「行經華山」全快照四域**全零**断言。净句八针通鑑/史部/全唐詩**全零**断言——连底本'
        '卷面都不在快照，更无句面（全零制）。**正文第二引第四十五例**：V018 句读式「岧嶤太華俯咸京，'
        '……無如此處學長生。」一引在先零重开硬断言——本迁移引存原样面（两枚校记原样在面内），句读式'
        '不再入引。',
    ),
    'bg-153-city': (
        '**采集失败只登账（判例第一枚）**：《全唐詩》卷130 **不在快照**断言——vol130.txt 缺面；'
        'fetch.log 两次尝试行「全唐詩/卷130: 全唐詩/卷130」×2+失败行「卷130: FAILED both name forms」×1'
        '在册断言（只登记不入引）。页面 notes↑「全唐詩·卷130」回指的底本卷面在快照不存在——题面簇 '
        'qts=0/ws=2（title 行+notes 回指链）/tj=hist=0 拆账断言（与 V096 卷面在而只转录不成对照）。'
        '页头无「| times」行断言（header 异形制面——含 section/previous/next 字段；times 101 页闭域不'
        '含此页）；notes 行 {{Textquality|75%}}（162 页闭域）；category 两行（两行块 32 页/七言律詩 '
        '38 页闭域断言——整理者动作不升格 V048）。',
    ),
    'bg-153-world': (
        '**两通鉴窗口（该县两朝面）**：W1 tj-195 貞觀「出元方為華陰令」（韋元方出令面——全快照恰一·'
        '域空首引·窗口断言）；W2 tj-215 天寶「發馮翊、華陰民夫築會昌城」（築城面——全快照恰一·域空首引·'
        '窗口断言）。「華陰」tj12/hist6/qts14/ws2 拆账断言——其余十面（潼關敗後棄郡走/勿取華陰之議/克華陰/'
        '楊綰選才疏/晚唐四縣面）只登不引；「太華」tj1 面（冊太華公主）只登不引。**「崔顥」通鑑零名**'
        '断言（tj=0——与 V096 高適 tj5 成对照：诗行经其县，通鑑不载其人）。**系年第七十二次判决**：'
        '两窗口只立该段纪年（貞觀出令/天寶築城——皆该县它事，与诗人经县无一字相连）——**零铸造不变量**'
        '——不主张本诗作于任何年。',
    ),
    'bg-153-person': (
        '**本传锚在面（V096 零锚对偶面）**：jts-190下「=崔顥=」锚**恰一**断言——崔顥是快照里有本传锚的'
        '人（高適「自有傳」在别卷，崔顥传即在文苑下卷集群面内）；传首「崔顥者，登進士第。」「有俊才無'
        '士行」等 V016 已引只对照不重开断言（域占）。入引两面皆**行为面**：①旧唐書本传娶妻面「及遊京師，'
        '娶妻擇有貎者，稍不惬意即去之，前後數四。」（全hist恰一·域空首引）；②新唐書卷203 附伝锚「===附 '
        '崔顥===」+娶妻面「娶妻惟擇美者，俄又棄之，凡四五娶。」（各全hist恰一·域空首引——两史娶妻记载'
        '异辞并登不裁决）。名位圈两面（jts「文士知名者」V031/V038、xts「同知名者…皆位不顯」V038）只'
        '对照不重开断言；xts-166 門下面/qss-03 鎻子甲面只登不引（无源即不引）。V018 署名 claim 挂 LIKELY '
        '零重开。**恰零枚新建 source（V083 同型第八枚）**——复用四枚：source-ws-t300-153（V018 立）/'
        'source-zizhi-tongjian-events（V015 立）/source-jiutangshu-wenyuan（V016 立——本传娶妻面之本）/'
        'source-xintangshu-wenyi（V016 立——附伝娶妻面之本）；audit 断言本文件零 source INSERT、回滚零 '
        'source 删除。**KNOWN 零如实记录第五十三例**（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-153-scene': (1, 2), 'bg-153-city': (3, 4),
            'bg-153-world': (5, 6), 'bg-153-person': (7, 8)}
BG_AUDIENCE = {'bg-153-scene': 'PRIMARY', 'bg-153-city': 'JUNIOR',
               'bg-153-world': 'SENIOR', 'bg-153-person': 'JUNIOR'}
BG_TITLES = {
    'bg-153-scene': '眼前：八行经县与两枚校记',
    'bg-153-city': '这座城：底本卷面采集失败',
    'bg-153-world': '这个天下：华阴县两朝面',
    'bg-153-person': '这个人：有本传锚的行为面',
}
CLAIMS = {
    'claim-bg-153-scene': ('FACT', 'LIKELY',
        '校记两枚异形（V093 单枚最小形态第三枚）：页面 {{另|}} 恰一枚断言（三联「驛樹西連漢{{另|畤|時}}'
        '平」）+title 行 {{*|一作山}} 恰一枚断言（一作变题域空首引）；剥主文后页面诗面=存储八行=选本 '
        'json 四联逐字全同断言（生成段）；异读「漢時平」「行經華山」全快照四域全零断言；净句八针三库'
        '全零断言（全零制）；正文第二引第四十五例零重开（V018 句读式不重开断言）'),
    'claim-bg-153-city': ('FACT', 'LIKELY',
        '采集失败只登账（判例第一枚）：vol130.txt 不在快照断言+fetch.log 尝试行×2/失败行×1 在册断言'
        '（只登记不入引）；notes↑ 回指底本卷面不存在于快照——题面簇 qts0/ws2/tj0/hist0 拆账断言；页头无 '
        'times 行断言（header 异形制——101 页闭域不含此页）；notes 行 Textquality|75%（162 页闭域）；'
        'category 两行（32 页/38 页闭域断言——整理者动作不升格 V048）'),
    'claim-bg-153-world': ('FACT', 'LIKELY',
        '**两通鉴窗口**：W1 tj-195 貞觀韋元方出令華陰面（全快照恰一·域空首引·窗口断言）+ W2 tj-215 '
        '天寶發馮翊華陰民夫築會昌城（全快照恰一·域空首引·窗口断言）；「華陰」tj12/hist6/qts14/ws2 拆账'
        '断言（其余十面只登不引）+「太華」tj1 面只登断言；「崔顥」通鑑零名断言（tj=0——高適对照面）；'
        '系年第七十二次判决两窗口只立该段纪年（县它事与诗人无一字相连）——零铸造不变量'),
    'claim-bg-153-person': ('FACT', 'LIKELY',
        '**本传锚在面（V096 零锚对偶面）**：jts-190下「=崔顥=」锚恰一断言（崔顥传即在文苑下集群面内）；'
        '传首诸面 V016 已引只对照不重开（域占）；入引两行为面：jts 本传娶妻面（全hist恰一·域空首引）+ '
        'xts-203 附伝锚+娶妻面（各全hist恰一·域空首引——两史异辞并登不裁决）；名位圈两面 V031/V038 已引'
        '只对照（域占）；xts-166/qss-03 面只登不引（无源即不引）；V018 署名 LIKELY 零重开；**恰零枚新建 '
        'source（V083 同型第八枚）**——复用 ws-t300-153/tongjian-events/jiutangshu-wenyuan/xintangshu-'
        'wenyi 四枚——audit 零 INSERT/回滚零 source 删除；KNOWN 零如实记录第五十三例'),
}
CITATIONS = [
    ('claim-bg-153-scene', 'source-ws-t300-153',
     '选本页 <poem> 联名面存原样（句校记一枚原样在面内——**单枚句校+一作题校两枚异形**记账在生成段；'
     'V018 句读式零重开不碰；此页源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-153-city', 'source-ws-t300-153',
     '页头（title 行含 {{*|一作山}} 一作变体整行域空首引/无 times 行断言/notes 行 {{Textquality|75%}}+↑ '
     '回指卷130——该卷面采集失败不在快照——整行域空首引）+category 两行（两行块 32 页/七言律詩 38 页闭域'
     '断言——整理者动作非史料声明、不升格 V048；fetch.log 尝试/失败行在册拆账断言在生成段——采集失败只'
     '登账 ledgered not quoted）',
     join(WS_HDR, WS_CAT)),
    ('claim-bg-153-world', 'source-zizhi-tongjian-events',
     '两通鉴窗口：貞觀華陰令面（tj-195·全快照恰一·域空首引·窗口断言）……天寶築會昌城面（tj-215·全快照'
     '恰一·域空首引·窗口断言）；華陰十面只登拆账+太華一面只登；崔顥通鑑零名；零铸造不变量',
     join(W_HUAYIN_LING, W_HUAYIN_ZHU)),
    ('claim-bg-153-person', 'source-jiutangshu-wenyuan',
     '旧唐書卷190下 崔顥本传娶妻行为面（本传锚「=崔顥=」恰一断言——V096 零锚对偶面+行为面全hist恰一·'
     '域空首引；传首诸面 V016 已占只对照不取）；本源 V016 已立——复用零新建',
     J_QUQI),
    ('claim-bg-153-person', 'source-xintangshu-wenyi',
     '新唐書卷203 孟浩然传下附崔顥锚+娶妻行为面（各全hist恰一·域空首引——与旧唐書娶妻记载异辞并登不'
     '裁决）；本源 V016 已立——复用零新建',
     join(X_FU, X_QUQI)),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 78 首·七律八行 **2/2/2/2**——V090/V093/V094/V096 同形制谱系）；'
                 '史实句均有逐字引证；系年第七十二次判决（两通鉴窗口只立该段纪年——貞觀出令/天寶築城——'
                 '皆该县它事与诗人经县无一字相连——零铸造不变量——不主张本诗作于任何年）；**恰零枚新建 '
                 'source（V083 同型第八枚）**——复用四枚（ws-t300-153 V018 立/tongjian-events V015 立/'
                 'jiutangshu-wenyuan V016 立/xintangshu-wenyi V016 立）；audit 断言零 source INSERT/回滚'
                 '零 source 删除；**校记两枚异形（V093 单枚最小形态第三枚）**（句 {{另|畤|時}} 恰一枚·'
                 'title {{*|一作山}} 恰一枚一作变体域空首引·剥主文后页面诗面=存储=json 四联逐字全同·'
                 '异读「漢時平」「行經華山」全快照四域全零）；**净句八针三库全零**（全零制——卷面缺席'
                 '更无句面）；**采集失败只登账（判例第一枚）**（vol130 不在快照·fetch.log 尝试行×2+失败'
                 '行×1 在册断言·notes↑ 回指底本卷面不存在——题面簇 qts0/ws2/tj0/hist0 拆账）；页头无 '
                 'times 行断言（header 异形制·101 页闭域不含此页）；category 两行块 32 页/七律 38 页闭域'
                 '（整理者动作不升格 V048）；**两通鉴窗口**（tj-195 貞觀「出元方為華陰令」+tj-215 天寶'
                 '「發馮翊、華陰民夫築會昌城」——各恰一·域空首引·華陰 tj12/hist6/qts14/ws2 拆账·其余十面'
                 '只登·太華一面只登·**崔顥通鑑零名**（tj=0·与 V096 高適 tj5 对照））；**本传锚在面（V096 '
                 '零锚对偶面）**（jts-190下「=崔顥=」锚恰一断言·传首 V016 已占只对照·入引 jts 娶妻面+'
                 'xts-203 附伝锚+娶妻面（两史异辞并登不裁决）·名位圈两面 V031/V038 已引只对照·xts-166/'
                 'qss-03 只登不引·V018 署名 LIKELY 零重开）；正文第二引第四十五例零重开；KNOWN 零如实'
                 '记录第五十三例（audit 反向断言）；判例关键语零入引文。' for k in BG}


DESC_EN = 'Cui Hao\'s "Passing Through Huayin" (work-t300-153) background layers (stage-D poem 78; seven-character regulated verse, eight lines, bgline mapping 2/2/2/2 — same lineage as V090/V093/V094/V096). Dating verdict seventy-second: the two Tongjian windows establish only their own segments\' chronology (Zhenguan — Wei Yuanfang demoted to be Huayin magistrate; Tianbao — conscripting Huayin laborers to build Huichang city) — the county\'s other affairs, not one word connecting them to the poet passing through — zero minting, no claim about the poem\'s date. NEW SOURCE, exactly ZERO: eighth zero-new-source migration of the V083 type — four reused: source-ws-t300-153 (V018), source-zizhi-tongjian-events (V015), source-jiutangshu-wenyuan (V016), source-xintangshu-wenyi (V016); audit asserts zero poetry_source INSERT / zero source deletions. TWO COLLATION MARKERS, TWO SHAPES (third instance of V093\'s minimal form): exactly one line-marker {{另|}} ("漢{{另|畤|時}}平") plus exactly one title-marker {{*|}} ("一作山", an alternative title — quoted for the first time in domain); stripped to the main reading, the page poem face = V018 stored lines = selection-json couplets byte-identical; both variant readings ("漢時平", "行經華山") appear zero times snapshot-wide. FETCH FAILURE, LEDGERED (first instance of a new precedent): the Quanshi volume 130 face is NOT in the snapshot — fetch.log\'s two attempt lines and one "FAILED both name forms" line are asserted and registered only; the base-edition face the page\'s notes-pointing refers to does not exist locally (title cluster qts=0/ws=2/tj=0/hist=0). The 8 net-sentence needles are zero across all three corpora. PERSON: Gao Shi in V096 had no biography anchor in the snapshot — Cui Hao DOES ("=崔顥=" exactly once, in JTS 190 lower); the biography\'s opening faces are V016\'s (ledgered, compared, not reopened), and what this migration quotes are two conduct faces: the Old Tang Book marriage anecdote and the New Tang Book 附傳 anchor + its own marriage anecdote — the two histories disagree, both registered, no adjudication. The literary-reputation circle faces (V031/V038) and the Guangde-era Tongjian face stay ledgered; "崔顥" appears zero times in the Tongjian (contrast Gao Shi\'s five). KNOWN zero honestly recorded (fifty-third instance); body use-ceiling forty-fifth instance.'


def build():
    L = []
    A = L.append
    A("""-- V097：崔顥《行經華陰》(work-t300-153) 四层背景（阶段 D 第 78 首·采集失败只登账与本传锚在面）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052、V053、V055–V096 已执行
--       （work-t300-153 与其 text-work-t300-153-ws 八行（version_code=ws-raw——V018 立此诗正文走
--       **选本页路**：维基文库页面 行經華陰，底本 全唐詩；存储八行=选本 json 四联=**剥主文后的页面
--       诗面**逐字全同（生成断言——校记两枚异形：页面句 {{另|}} 恰一枚「漢{{另|畤|時}}平」+ title 行
--       {{*|一作山}} 恰一枚——V093 单枚最小形态第三枚+一作变题域空首引）；claim-t300-153-text 之 KNOWN
--       句读式「岧嶤太華俯咸京，……無如此處學長生。」在册零重开不碰；source-ws-t300-153（V018 立）、
--       source-zizhi-tongjian-events（V015 立）、source-jiutangshu-wenyuan（V016 立——本传娶妻面之本）、
--       source-xintangshu-wenyi（V016 立——附伝娶妻面之本）都是既有行——**本迁移恰零枚新建 source
--       （V083 同型第八枚）**——audit 断言本文件零 poetry_source INSERT、回滚零 source 删除；
--       person-tang-cui-hao（V018 挂名 LIKELY）；判例在册句（V018 诸首句读式、V016 崔顥传首诸面、
--       V024 西川不救面、V029 宋之問诸面、V031/V038 名位圈两面、V033「文章李益」辨面、V090–V096
--       岑面/寒食窗/卢纶传面/张九齡窗/泊秦淮窗/高適寄面——只对照不重开）。
--
-- 数据源（可复现）：emit_v097.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/行經華陰.txt（<poem> 联名面存原样·句校 {{另|}} 恰一枚+一作题校 {{*|}} 恰一枚；剥主文后
--   与存储/json 逐字全同；异读「漢時平」「行經華山」全快照四域全零；页头无「| times」行断言（异形制
--   ——times 101 页闭域不含此页）；notes 行 {{Textquality|75%}}+↑ 回指卷130；category 两行——两行块
--   32 页闭域/七言律詩 38 页闭域）；**《全唐詩》快照无卷130**（vol130.txt 缺面断言——**采集失败只登账
--   判例第一枚**：fetch.log「全唐詩/卷130: 全唐詩/卷130」×2+「卷130: FAILED both name forms」×1 在册
--   断言只登记；题面簇 qts=0 断言——底本卷面不存在即引无可引）+选本 json（第 153 首——題/作者面；
--   四联=存储拆联断言）+V018 存储面重建（八行=json=剥记页面诗面断言）+通鑑 75 卷（**两通鉴窗口**：
--   tj-195 貞觀「出元方為華陰令」全快照恰一·域空首引·窗口断言；tj-215 天寶「發馮翊、華陰民夫築會昌城」
--   全快照恰一·域空首引·窗口断言；華陰其余十面只登拆账；太華一面只登；「華陰」tj12/hist6/qts14/ws2
--   拆账断言；「崔顥」tj=0 零名断言）+史部 14 文件（**本传锚在面断言**：jts-卷190下「=崔顥=」恰一——
--   高適「自有傳」在别卷的 V096 对偶面；传首「崔顥者，登進士第。」等 V016 已引只对照；**娶妻行为面
--   入引**：jts「及遊京師，娶妻擇有貎者，稍不惬意即去之，前後數四。」全hist恰一·域空首引；xts-卷203
--   附伝锚「===附 崔顥===」+娶妻面「娶妻惟擇美者，俄又棄之，凡四五娶。」各全hist恰一·域空首引——
--   两史异辞并登不裁决；名位圈 jts V031/V038 面+xts「同知名者…皆位不顯。」V038 面只对照不重开；
--   xts-166 門下面/qss-03 鎻子甲面只登不引）+全唐詩负证（净句八针全零；异读全零）+既有迁移引文域逐句
--   查重——在册零重开、复用源在册前提全部生成时断言。**系年第七十二次判决**：两通鉴窗口只立该段纪年
--   （县它事与诗人无一字相连）——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（PERSON 双源行为面：本传娶妻+附伝娶妻）+
--   4 background_line（七律八行 **2/2/2/2**：scene→1,2 city→3,4 world→5,6 person→7,8，
--   绑 text-work-t300-153-ws 的 8 行）+ 恰零枚新建 source（复用四枚）+ 不碰 poetry_text_line。
-- 不做：**不新建任何 source**（audit 断言零枚、回滚零 source 删除）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「底本卷面采集失败、通鑑无其人、两史娶妻异辞」）：
--   * **采集失败只登账**：卷130 不在快照——底本面引无可引，只登 fetch.log 凭证；notes↑ 回指链照登
--     （页面声称的底本与本地可得性之间的裂缝照实记账，不假装底本在）；
--   * **校记两枚只登两式**：主文入存储（V018 已择「畤」）、一作题只入题面（存储题面仍是「行經華陰」）、
--     两异读全快照零面——不裁决谁「更对」；
--   * **类目即类目**：两行块/七言律詩闭域是整理者动作——不升格（V048）；
--   * **两通鉴窗口只立该段纪年**：貞觀出令/天寶築城——该县它事，与诗人经县无一字相连；崔顥通鑑零名
--     ——不假装史书有此人此事；
--   * **本传锚在面**：锚恰一、传首 V016 已占——本迁移只取两行为面；两史娶妻记载异辞并登不裁决；
--     名位圈面只对照；xts-166/qss-03 无源即不引；
--   * 「通鑑无名/净句全零/异读全零」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第五十三例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V042/V047–V049/V052/V053/V055–V096
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 96，不含 97
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-153-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-153','source-zizhi-tongjian-events',
--          'source-jiutangshu-wenyuan','source-xintangshu-wenyi');      -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-153-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-153-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-153';                                  -- 4（2/2/2/2 绑八行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-153-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id IN ('source-jiutangshu-wenyuan',
--          'source-xintangshu-wenyi');                                  -- 各恰 1（V016 立——未增）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-153'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-153';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-153-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V097_rollback.sql（按 id 全枚举删除；**零 source 删除**——本迁移零新建；
--   ws-t300-153 系 V018 所立、tongjian-events 系 V015 所立、jiutangshu-wenyuan/xintangshu-wenyi
--   系 V016 所立——绝不删；work-t300-153 本体与其 text_line 8 行都是 V018 的行，绝不删）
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
            background_rows(BG, 'work-t300-153',
                            {'bg-153-scene': 'SCENE', 'bg-153-city': 'CITY',
                             'bg-153-world': 'WORLD', 'bg-153-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（PERSON 双源行为面：本传娶妻+附伝娶妻） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（七律八行 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-153-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(97, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        97, BG, CLAIMS, [],
        ['-- V097 精确回滚：只删 V097 插入的行（id 全枚举）。**零 source 删除**——本迁移恰零枚',
         '-- 新建（V083 同型第八枚）；ws-t300-153 系 V018 所立、zizhi-tongjian-events 系 V015',
         '-- 所立、jiutangshu-wenyuan/xintangshu-wenyi 系 V016 所立——绝不删；',
         '-- work-t300-153 本体与其 text_line 8 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V097',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '岧嶤太華俯咸京，……無如此處學長生。', ['V018']),
        ('本诗选本页源已立(V018 立——再复用前提)', 'source-ws-t300-153', None),
        ('通鑑事件源已立(V015 立——再复用前提)', 'source-zizhi-tongjian-events', None),
        ('旧唐書文苑源已立(V016 立——本传娶妻面之本)', 'source-jiutangshu-wenyuan', None),
        ('新唐書文藝源已立(V016 立——附伝娶妻面之本)', 'source-xintangshu-wenyi', None),
        ('崔顥传首面 V016 已引(域占只对照前提)', '崔顥者，登進士第。', ['V016']),
        ('名位圈 jts 面 V031/V038 已引(域占前提)', '開元、天寳間，文士知名者', ['V031', 'V038']),
        ('名位圈 xts 面 V038 已引(域占前提)', '開元、天寶間，同知名者王昌齡、崔顥，皆位不顯。', ['V038']),
        # 类目两行块跨行——Premises.excerpt 按行查不见跨行针（V096 同此；块级只登账在 audit 拆账）
        ('本迁移 content id 未立前提', 'bg-153-scene', [])):
    _mode = 'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 联名面存原样(域空首引——句校一枚在面内)', WS_POEM),
        ('ws title 行一作变体(域空首引——一作题面既往未入引)', '| title    = 行經華陰{{*|一作山}}'),
        ('ws author 行(域空首引——崔顥署名整行既往未入引)', '| author   = 崔顥'),
        ('ws notes 行 75%+回指卷130(域空首引——回指链照登)',
         '| notes    = {{Textquality|75%}}↑ [[全唐詩/卷130#行經華陰|全唐詩·卷130]]'),
        ('ws 类目两行块(域空首引——单行 V065 等已册只引两行整块)',
         '[[Category:唐詩]]\n[[Category:七言律詩]]'),
        ('通鑑 貞觀華陰令针(域空首引)', '出元方為華陰令'),
        ('通鑑 天寶築會昌城针(域空首引)', '發馮翊、華陰民夫築會昌城'),
        ('旧唐書 崔顥娶妻面针(域空首引)', '及遊京師，娶妻擇有貎者，稍不惬意即去之，前後數四。'),
        ('新唐書 附伝崔顥锚(域空首引)', '===附 崔顥==='),
        ('新唐書 附伝娶妻面针(域空首引)', '娶妻惟擇美者，俄又棄之，凡四五娶。')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_HDR, WS_CAT, W_HUAYIN_LING, W_HUAYIN_ZHU, J_QUQI, X_FU, X_QUQI]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：校记两枚对齐
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-153-scene' and s == 'source-ws-t300-153')
    if s_ws.count('{{另|') != 1:
        bad.append(f'SCENE 引文（<poem> 面）句校标记不再恰一（{s_ws.count("{{另|")}）——单枚最小形态账须对齐')
    if '漢{{另|畤|時}}平' not in s_ws:
        bad.append('SCENE 三联句校枚未原样入引文（存原样硬卡）')
    if '岧嶤太華俯咸京' not in s_ws or '無如此處學長生。' not in s_ws:
        bad.append('SCENE 首联名/末联名未入引文（存原样面硬卡）')
    if '岧嶤太華俯咸京，……無如此處學長生。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样面，句读式不重开')
    for _var in ('漢時平', '行經華山'):
        if _var in cited:
            bad.append(f'异读面「{_var}」入引文了——异读只登记不入引（全快照零面断言）')
    # CITY：一作 title 行+notes 回指+category 入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-153-city' and s == 'source-ws-t300-153')
    for tok in ('| title    = 行經華陰{{*|一作山}}', '| author   = 崔顥',
                '| notes    = {{Textquality|75%}}↑ [[全唐詩/卷130#行經華陰|全唐詩·卷130]]',
                '[[Category:唐詩]]', '[[Category:七言律詩]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（页头+类目硬卡）')
    if '| times' in c_ws:
        bad.append('CITY 引文出现 times 行——页头异形制断言与引文不一致')
    c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-153-city' and s == 'source-ws-t300-153')
    if '不升格' not in c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    if '采集失败只登账' not in c_loc:
        bad.append('CITY 选本 locator 须含「采集失败只登账」（卷130 未立记账）')
    # WORLD：两窗口都入引
    w_tj = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-153-world' and s == 'source-zizhi-tongjian-events')
    for tok in ('出元方為華陰令', '發馮翊、華陰民夫築會昌城'):
        if tok not in w_tj:
            bad.append(f'WORLD 通鉴窗口针「{tok[:12]}」未入引文（两窗口入册硬卡）')
    for _z in ('河東、華陰、馮翊、上洛防禦使皆棄郡走', '冊武惠妃女為太華公主'):
        if _z in cited:
            bad.append('WORLD 只登面入引文了——只登不引硬卡')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-153-world' and s == 'source-zizhi-tongjian-events')
    if '零铸造' not in w_loc:
        bad.append('WORLD 通鉴 locator 须含「零铸造」声明（系年判决记账）')
    if '拆账' not in w_loc:
        bad.append('WORLD 通鉴 locator 须含「拆账」声明（華陰簇记账）')
    # PERSON：两行为面入引+本传锚声明
    p_j = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-153-person' and s == 'source-jiutangshu-wenyuan')
    if '娶妻擇有貎者' not in p_j:
        bad.append('PERSON 本传娶妻面要素未入引文（行为面硬卡）')
    p_x = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-153-person' and s == 'source-xintangshu-wenyi')
    if '===附 崔顥===' not in p_x or '娶妻惟擇美者' not in p_x:
        bad.append('PERSON 附伝锚+娶妻面要素未入引文（行为面硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-153-person' and s == 'source-jiutangshu-wenyuan')
    if '本传锚' not in p_loc:
        bad.append('PERSON 旧唐书 locator 须含「本传锚」声明（V096 对偶记账）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '岧嶤太華俯咸京，……無如此處學長生。',         # V018 本诗句读式
        '嗟君此別意何如，……暫時分手莫躊躇。',         # V018 240/V096
        '海上生明月，……還寢夢佳期。',                 # V018/V094
        '煙籠寒水月籠沙，……隔江猶唱後庭花。',         # V018/V095
        '雲開遠見漢陽城，……更堪江上鼓鼙聲。',         # V018 131
        '春城無處不飛花，……輕煙散入五侯家。',         # V018 283
        '故園東望路漫漫，……憑君傳語報平安。',         # V018 300
        '聯步趨丹陛，……自覺諫書稀。',                 # V018 298
        '輪臺城頭夜吹角，……今見功名勝古人。',          # V018 296
        '崔顥者，登進士第。',                          # V016 传首
        '有俊才無士行',                                # V016 传首
        '崔顥者，亦擢進士第，有文無行。',              # V016 附伝首
        '開元、天寳間，文士知名者',                    # V031/V038 名位圈 jts
        '開元、天寶間，同知名者王昌齡、崔顥，皆位不顯。',  # V038 名位圈 xts
        '西川節度使高適不能救，於是劍南西山諸州亦入於吐蕃矣',  # V024 已引
        '乃遊東蜀依高適。旣至而適卒。',                # V096 寄面（锚区间只引行为段）
        '皆坐附會張易之貶嶺南，逃歸東都',              # V029
        '宋之問，虢州弘農人。',                        # V029
        '===附 韓翃===',                              # V092
        '翃字君平，南陽人。',                          # V092
        '==盧綸==',                                    # V093
        '盧綸字允言，河中蒲人。避天寶亂，客鄱陽。',      # V093
        '張九齡之文，如輕縑素練，實濟時用，而微窘邊幅。',  # V094
        '御史大夫杜淹曰',                              # V095
        '譎怪則李賀、杜牧、李商隱',                    # V095 品目面
        '前封丘尉高適為掌書記',                        # V096 幕职窗
        '諫議大夫高適諫，以為不可',                    # V096 谏诤窗
        '綸與吉中孚、韓翃、錢起、司空曙、苗-{發}-、崔峒、耿湋、夏侯審、李端皆能詩齊名，號「大暦十-{才}-子」。',  # V092 才子目
        '使其驍將董侍募死士七千人襲鄂州，刺史李兼偃旗臥鼓閉門以待之。',  # V093
        '王仙芝陷鄂州。',                              # V093
        '故世言「文章李益」以辨-{云}-。',              # V033
        '通考岑參南陽人{{YL|天寶三載}}進士解褐為衛率府兵曹參軍',   # V089
        '{{SK anchor|岑參兄弟皆好}}',                  # V090
        '宋之問詩故園長在目',                          # V091
        '平安火不至，上始懼。',                        # V091
        '可憐故國三千里，虛唱歌詞滿六宮。',           # V087
        '杜甫，字子美', '名可久，以字行，越州人。', '起，呉興人。',
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-153-scene': (1, 2), 'bg-153-city': (3, 4),
                           'bg-153-world': (5, 6), 'bg-153-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-153-ws', 8, bad)
    # 恰零枚新建 source（正反断言；复用源零删除）
    check_sources(sql, rb, [],
                  ('source-ws-t300-153', 'source-zizhi-tongjian-events',
                   'source-jiutangshu-wenyuan', 'source-xintangshu-wenyi'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-153',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '校记两枚异形',              # SCENE V093 第三枚+一作异形
        '一作变题',                  # SCENE
        '逐字全同',                  # SCENE
        '全零制',                    # SCENE 净句
        '正文第二引第四十五例',      # SCENE
        '采集失败只登账',            # CITY 判例第一枚
        '拆账',                      # CITY 题面簇 + WORLD
        '异形制',                    # CITY 无 times 行
        '不升格',                    # CITY V048
        '两通鉴窗口',                # WORLD
        '零铸造',                    # WORLD
        '通鑑零名',                  # WORLD 崔顥
        '本传锚在面',                # PERSON V096 对偶
        '行为面',                    # PERSON
        '异辞并登不裁决',            # PERSON 两史娶妻
        '恰零枚新建 source',         # PERSON V083 同型第八枚
        'KNOWN 零如实记录第五十三例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 97, bad)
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
        print(f'dry-run: sql {len(sql)} B, rollback {len(rb)} B — 引文 8 切片逐字过审且全部进引文；'
              f'**校记两枚异形（V093 单枚最小形态第三枚）**（句 {{{{另|}}}} 恰一枚·三联「漢{{{{另|畤|時}}}}'
              f'平」原样入面·title {{{{*|一作山}}}} 恰一枚一作变题域空首引·剥主文后页面诗面=V018 存储='
              f'json 四联逐字全同断言·异读「漢時平」「行經華山」全快照四域全零断言）；**净句八针三库全零**'
              f'（全零制——卷面缺席更无句面）；**采集失败只登账（判例第一枚）**（vol130 不在快照断言·'
              f'fetch.log 尝试行×2+「FAILED both name forms」行×1 在册断言·notes↑ 回指底本卷面不存在——'
              f'题面簇 qts0/ws2/tj0/hist0 拆账）；**页头无 times 行断言**（header 异形制——101 页闭域不含'
              f'此页·一作 title 行整行域空首引·notes 回指链照登）；**类目两行块 32 页/七律 38 页闭域+'
              f'Textquality|75% 162 页闭域+一作 {{{{*|}}}} 41 页闭域**（整理者动作不升格 V048）；**两通鉴'
              f'窗口**（貞觀「出元方為華陰令」+天寶「發馮翊、華陰民夫築會昌城」——各全快照恰一·域空首引·'
              f'窗口断言·華陰 tj12/hist6/qts14/ws2 拆账断言·其余十面只登·太華一面只登·**崔顥 tj=0 零名'
              f'断言**（高適 tj5 对照面））；**本传锚在面（V096 零锚对偶面）**（jts-190下「=崔顥=」锚恰一'
              f'断言·传首诸面 V016 已占只对照·jts 娶妻面入引·xts-203 附伝锚+娶妻面入引（两史异辞并登不'
              f'裁决）·名位圈两面 V031/V038 已引只对照·xts-166/qss-03 只登不引）；负证机器复查七层（净句'
              f'八针全零+vol130 缺面+fetch 三行在册+题面簇拆账+异读两式全零+锚/行为面唯一+崔顥簇 0/10/5'
              f'+通鑑只登面各恰一+华阴簇 12/6/14/2 拆账+已占域面在域+闭域账 32/38/162/268/41 断言，快照'
              f'变动即中止）；前提全库查重硬卡九件（V018 句读式域 [V018]/复用四枚在册/bg-153-scene 未立/'
              f'传首 V016 域/名位圈 jts [V031,V038]+xts [V038]）+十首引句零域断言；SCENE 恰一标记对齐+句'
              f'校枚原样入引+首末联名入引+句读式/两异读零入引断言；CITY 五形制件入引+零 times 行入引断言+'
              f'不升格/采集失败只登账声明入 locator；WORLD 两窗口针入引+只登面零入引断言+零铸造/拆账声明'
              f'入 locator；PERSON 两行为面要素入引+本传锚声明入 locator；判例只引不重开断言（含 V018 八首'
              f'句读式/V016 崔顥传首三面/V024/V029 宋之問面/V031/V033/V038/V087/V090–V096 诸面在内）；七律'
              f'八行 **2/2/2/2** 形制断言（V090/V093/V094/V096 同形制谱系）；零 KNOWN 反向断言；**恰零枚'
              f'新建 source 正反断言（INSERT 零枚/回滚零 source 删除）+复用四枚零删除断言（V083 同型第八'
              f'枚）**；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
