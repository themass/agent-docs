#!/usr/bin/env python3
"""阶段 D 第 73 首：生成 V092——韓翃《寒食》(work-t300-283, V018 已立) 四层背景。

**校记入面（V089 同制第二枚）**：本页 {{另|}} 恰五断言——诗两行各带异文标记（春{{另|城無|風何}}
處不{{另|飛|開}}花／{{另|日暮|一夜}}…{{另|輕|青}}煙），title 行也带题名异式 {{另|寒食|寒食日即事}}；
存储面（V018 四行）=选本 json 二联=**页面首读剥记面**（剥标记逐字断言——V089 同法）。异读三式
（春風何處不開花／一夜漢宮傳蠟燭／青煙散入五侯家）全快照全零断言——只登记不裁决。**题名两式**：
选本題「寒食」=页面首读，异题「寒食日即事」全快照 ws=1（只在此 title 行）/qts=tj=hist=0。

**转录面只登账（V090 判例再一枚）**：vol245 只锚「==[[寒食 (韓翃)|寒食]]==」+ 指针「{{:寒食 (韓翃)}}」
（各恰一断言）；净句四针 118 卷全零——source-quantangshi-245 未立（ledgered not quoted）。卷面同名
多首寒食诗（韋應物/盧綸/杜甫面）只登记不并读（「寒食」qts=70 拆账）。

**WORLD 两通鉴窗口首入册（寒食节制度面）**：W1 tj-224 大曆五年「上置酒宴貴近於禁中」（寒食禁中宴
面——全快照恰一·域空首引）；W2 tj-250 咸通六年「每寒食遣吏分祭其先」（寒食祭先+敕使墓戶面——全快照
恰一·域空首引）。第三面 tj-241 元和十四年「寒食七晝夜不禁行人」只登不引（拆账）。诗典「五侯」
qts=5（皆他诗面）/tj=0/hist=0——**典面在本地快照无史面**，只登记（不排除他书有用典源——无快照即
不能说）。净句四针通鑑/史部全零。系年第六十七次判决：两窗口只立该段纪年——零铸造不变量。

**PERSON 新唐書附传面入引（岑參三首零面后的对照枚）**：xts-203「===附 韓翃===」+「翃字君平，南陽
人。」+「時有兩韓翃，其一爲刺史，宰相請孰與，德宗曰：『與詩人韓翃。』」——**同名陷阱由传文本
身记载**（德宗亲辨诗人与刺史两韩翃）；「大暦十才子」同传面（綸與吉中孚、韓翃…皆能詩齊名）首引。
jts 零面断言（韩翃无旧史面）；source-xintangshu-wenyi V016 已立——复用。**恰零枚新建 source
（V083 同型第四枚）**——复用三枚：source-ws-t300-283（V018）/source-zizhi-tongjian-events（V015）/
source-xintangshu-wenyi（V016）。KNOWN 零如实记录第四十八例。

用法: python3 -I emit_v092.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '寒食__韓翃_.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V245 = SNAP.qts['vol245.txt']
TJ224 = SNAP.tj['tj-224.txt']
TJ250 = SNAP.tj['tj-250.txt']
X203 = SNAP.hist['xts-卷203.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>', '</poem>',
                        'ws 选本页 <poem> 二联面存原样（**校记入面**——诗面 {{另|}} 恰四：两行各二；全页恰五=诗四+title 一枚）')
WS_HDR = slice_between(WS, '{{header',
                       '| notes    = {{Textquality|75%}} ↑ [[全唐詩/卷245#寒食|全唐詩·卷245]]',
                       'ws 页头 header 七行（title 行带题名异式 {{另|寒食|寒食日即事}}——题名两式；'
                       'author=韓翃 域空首引；notes 行 ↑ 回指 vol245 转录面）')
WS_CAT = slice_between(WS, '[[Category:唐詩]]', '[[Category:寒食節]]',
                       'ws 页尾 category 五行（七言絕句 42/千家詩 26/詠春詩 7/寒食節单页闭域含本页——整理者动作只档扫不升格）')
W_HANSHI_BANQUET = slice_between(TJ224, '上置酒宴貴近於禁中', '上置酒宴貴近於禁中',
                                 '通鑑 tj-224 大曆五年寒食禁中宴句（全快照恰一·域空首引）')
W_HANSHI_JISI = slice_between(TJ250, '每寒食遣吏分祭其先', '每寒食遣吏分祭其先',
                              '通鑑 tj-250 咸通六年寒食祭先句（敕使墓戶面——全快照恰一·域空首引）')
X_BIO_HEAD = slice_between(X203, '===附 韓翃===', '===附 韓翃===', '新唐書卷203「附 韓翃」传锚（全hist恰一·域空首引）')
X_BIO_ZI = slice_between(X203, '翃字君平，南陽人。', '翃字君平，南陽人。', '新唐書韓翃传起句（全hist恰一·域空首引）')
X_BIO_TWO = slice_between(X203, '時有兩韓翃，其一爲刺史，宰相請孰與，德宗曰：「與詩人韓翃。」終中書-{舍}-人。',
                          '時有兩韓翃，其一爲刺史，宰相請孰與，德宗曰：「與詩人韓翃。」終中書-{舍}-人。',
                          '新唐書韓翃传两韩翃辨面（同名陷阱由传文本身记载——全hist恰一·域空首引）')
X_SHIZI = slice_between(X203, '綸與吉中孚、韓翃、錢起、司空曙、苗-{發}-、崔峒、耿湋、夏侯審、李端皆能詩齊名，號「大暦十-{才}-子」。',
                        '綸與吉中孚、韓翃、錢起、司空曙、苗-{發}-、崔峒、耿湋、夏侯審、李端皆能詩齊名，號「大暦十-{才}-子」。',
                        '新唐書盧綸传大暦十才子面（韓翃名在十子目——全hist恰一·域空首引）')

# ---------- V018 存储面重建（存储=选本 json=页面剥记面 断言；校记入面） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-283-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 4:
    raise SystemExit('V018 t300-283 存储面不是四行——校记入面断言须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[282]
if _sel['title'] != '寒食' or _sel['author'] != '韓翃':
    raise SystemExit('选本 283 题面/作者面变了——题名账须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 4, 2)] != _sel['paragraphs']:
    raise SystemExit('存储拆二 != 选本 json 二联——存储面即选本 json 面断言失效')
if _stored[0] != '春城無處不飛花，' or _stored[3] != '輕煙散入五侯家。':
    raise SystemExit('V018 存储首末行变了——存储面账须重估')
if WS.count('{{另|') != 5:
    raise SystemExit(f'本页 {{另|}} 不再恰五（{WS.count("{{另|")}）——校记入面账须重估')
def _strip(_m):
    return _m.group(1)
if re.sub(r'\{\{另\|([^|}]+)\|[^|}]+\}\}', _strip,
          ''.join(l.strip() for l in re.search(r'<poem>(.*?)</poem>', WS, re.S).group(1).split('\n') if l)) \
        != ''.join(_stored):
    raise SystemExit('页面剥记面不再与存储逐字全同——存储即页面首读面断言失效')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
# ① 净句四针 通鑑/史部/全唐詩 全零
for _c in _stored:
    _net = _c.rstrip('，。？！、')
    if _alltj.count(_net) != 0 or _hist.count(_net) != 0 or _allq.count(_net) != 0:
        raise SystemExit(f'净句「{_net}」在通鑑/史部/全唐詩不再全零——零面账须重估')
# ② 异读三式全快照全零（只登记不裁决的另一半）
for _alt in ('春風何處不開花', '一夜漢宮傳蠟燭', '青煙散入五侯家'):
    if _alltj.count(_alt) or _hist.count(_alt) or _allq.count(_alt) or sum(t.count(_alt) for t in SNAP.ws.values()):
        raise SystemExit(f'异读「{_alt}」在快照出现——异读全零账须重估')
if sum(t.count('寒食日即事') for t in SNAP.ws.values()) != 1 or _allq.count('寒食日即事') != 0 \
        or _alltj.count('寒食日即事') != 0 or _hist.count('寒食日即事') != 0:
    raise SystemExit('异题「寒食日即事」面变了——题名两式账须重估')
# ③ vol245 转录面各恰一 + 同名寒食面登记
if V245.count('==[[寒食 (韓翃)|寒食]]==') != 1 or _allq.count('==[[寒食 (韓翃)|寒食]]==') != 1:
    raise SystemExit('vol245 锚不再 qts-wide 恰一——转录面账须重估')
if _allq.count('{{:寒食 (韓翃)}}') != 1:
    raise SystemExit('vol245 转录指针不再 qts-wide 恰一——转录面账须重估')
if _allq.count('寒食') != 70 or _alltj.count('寒食') != 3 or _hist.count('寒食') != 8:
    raise SystemExit('「寒食」分布变了——题面簇拆账须重估')
# ④ 两史账：jts 零面 / xts 恰四（附传+才子目）
for _f, _t in SNAP.hist.items():
    if _f.startswith('jts') and _t.count('韓翃') != 0:
        raise SystemExit(f'{_f} 出现「韓翃」——旧史零面账须重估')
if X203.count('韓翃') != 4:
    raise SystemExit('xts-203 韓翃计数不再恰四——附传面账须重估')
# ⑤ 五侯拆账（诗面只登）+ 蠟燭通鑑零面
if _allq.count('五侯') != 5 or sum(t.count('五侯') for t in SNAP.ws.values()) != 1 \
        or _alltj.count('五侯') != 0 or _hist.count('五侯') != 0:
    raise SystemExit('「五侯」分布变了——典面无史面账须重估')
if _alltj.count('蠟燭') != 0:
    raise SystemExit('「蠟燭」通鑑不再零面——拆账须重估')
# ⑥ fetch.log 在册凭证 + 类目闭域 + 页名唯一
if SNAP.fetch.count('全唐詩/卷245 -> vol245.txt 2233 chars') != 1:
    raise SystemExit('fetch.log 卷245 在册行变了——底本凭证断言失效')
if [k for k in SNAP.ws if k == PAGE] != [PAGE]:
    raise SystemExit('ws 页名唯一性账须重估')
_hsj = [k for k, t in SNAP.ws.items() if '[[Category:寒食節]]' in t]
_ycs = [k for k, t in SNAP.ws.items() if '[[Category:詠春詩]]' in t]
_qj = [k for k, t in SNAP.ws.items() if '[[Category:七言絕句]]' in t]
_qjs = [k for k, t in SNAP.ws.items() if '[[Category:千家詩]]' in t]
if len(_hsj) != 1 or PAGE not in _hsj or len(_ycs) != 7 or PAGE not in _ycs \
        or len(_qj) != 42 or len(_qjs) != 26:
    raise SystemExit(f'类目闭域账变了（寒食節 {len(_hsj)}/詠春詩 {len(_ycs)}/七言絕句 {len(_qj)}/千家詩 {len(_qjs)}）')

# ---------- 通鉴窗口断言 ----------
window(TJ224, W_HANSHI_BANQUET, '大曆五年')
window(TJ250, W_HANSHI_JISI, '咸通六年')

# ---------- 四层背景正文 ----------
BG = {
    'bg-283-scene': (
        '**校记入面（V089 同制第二枚）**：本页 {{另|}} **恰五**断言（**诗面恰四**+title 行题名一枚=CITY）'
        '——诗两行各二处异文标记（「春'
        '{{另|城無|風何}}處不{{另|飛|開}}花」「{{另|日暮|一夜}}漢宮傳蠟燭，{{另|輕|青}}煙散入五侯家」）'
        '照登入面；存储面（V018 四行）=选本 json 二联=**页面剥记首读面**逐字全同（生成断言）。'
        '异读三式（春風何處不開花／一夜漢宮傳蠟燭／青煙散入五侯家）全快照**全零**断言——异文只登记'
        '不裁决。**只登记不裁决**。**正文第二引第四十例**：V018 句读式「春城無處不飛花，……輕煙散入'
        '五侯家。」一引在先零重开硬断言。',
    ),
    'bg-283-city': (
        '**转录面只登账（V090 判例再一枚）**：此诗在《全唐詩》卷面**无正文**——vol245 只锚「==[[寒食 '
        '(韓翃)|寒食]]==」+ 转录指针「{{:寒食 (韓翃)}}」（qts-wide 各恰一断言）；净句四针 118 卷**全零**'
        '断言——**source-quantangshi-245 未立（ledgered not quoted）**。「寒食」qts=70 拆账：卷面同名寒食'
        '诗多首（韋應物/盧綸/杜甫面）——只登记不并读。**题名两式**：页 title 行带异式「{{另|寒食|'
        '寒食日即事}}」——选本題=页面首读「寒食」，异题「寒食日即事」全快照只此一针（ws=1/qts=tj=hist='
        '0）。ws 页 notes 行 ↑ 回指 vol245（整行域空首引——回指对象不引）；author 行「| author   = 韓翃」'
        '域空首引。category 五行（七言絕句 42 页/千家詩 26 页/詠春詩 7 页/**寒食節单页闭域**含本页）系'
        '整理者动作：非史料声明、不升格（V048）。',
    ),
    'bg-283-world': (
        '**两通鉴窗口首入册（寒食节制度面）**：W1 tj-224 大曆五年「上置酒宴貴近於禁中」——寒食禁中宴'
        '面（全快照恰一·域空首引·窗口断言）；W2 tj-250 咸通六年「每寒食遣吏分祭其先」——寒食祭先+'
        '「敕使墓戶」时语面（全快照恰一·域空首引·窗口断言）。第三面 tj-241 元和十四年「寒食七晝夜不禁'
        '行人」（地方弛禁面）只登不引——**「寒食」tj×3 拆账**。诗典**「五侯」在本地快照无史面**：qts=5'
        '（皆他诗用面）/tj=0/hist=0——只登记（不排除他书另有典源——无快照即不能说）；「蠟燭」通鑑零面'
        '断言。净句四针通鑑/史部全零。**系年第六十七次判决**：两窗口只立该段纪年（大曆五=禁中宴 / 咸通'
        '六=祭先——皆节令制度面，与本诗语境不相连）——**零铸造不变量**——不主张本诗作于任何年。',
    ),
    'bg-283-person': (
        '**新唐書附传面入引（岑參三首零面后的对照枚）**：xts-203「===附 韓翃===」传锚+「翃字君平，'
        '南陽人。」+「時有兩韓翃，其一爲刺史，宰相請孰與，德宗曰：『與詩人韓翃。』」——**同名陷阱由'
        '传文本身记载**（德宗亲辨两韩翃，与诗人者）；同传「大暦十才子」目（「綸與吉中孚、韓翃…皆能'
        '詩齊名」）首引——人物面在诗人集团目（附传于卢纶传）。**旧史零面**：快照「韓翃」jts 全零断言。'
        'V018 署名 claim 挂 PENDING 零重开。**恰零枚新建 source（V083 同型第四枚）**——复用三枚：'
        'source-ws-t300-283（V018 立）/source-zizhi-tongjian-events（V015 立）/source-xintangshu-wenyi'
        '（V016 立）；audit 断言本文件零 source INSERT、回滚零 source 删除。**KNOWN 零如实记录第四十八'
        '例**（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-283-scene': (1,), 'bg-283-city': (2,),
            'bg-283-world': (3,), 'bg-283-person': (4,)}
BG_AUDIENCE = {'bg-283-scene': 'PRIMARY', 'bg-283-city': 'JUNIOR',
               'bg-283-world': 'SENIOR', 'bg-283-person': 'JUNIOR'}
BG_TITLES = {
    'bg-283-scene': '眼前：校记五处与剥记首读',
    'bg-283-city': '这座城：转录面与题名两式',
    'bg-283-world': '这个天下：寒食节两通鉴窗口',
    'bg-283-person': '这个人：新唐书附传与两韩翃',
}
CLAIMS = {
    'claim-bg-283-scene': ('FACT', 'LIKELY',
        '校记入面（V089 同制第二枚）：本页 {{另|}} 恰五断言=诗面恰四（两行各二照登）+title 题名一枚；存储面（V018 四行）='
        '选本 json 二联=页面剥记首读面逐字全同断言（生成段）；异读三式全快照全零断言；正文第二引第'
        '四十例零重开（V018 句读式不重开断言）'),
    'claim-bg-283-city': ('FACT', 'LIKELY',
        '转录面只登账（V090 判例再一枚）：vol245 锚+转录指针 qts-wide 各恰一断言；净句四针 118 卷全零'
        '断言（source-quantangshi-245 未立·ledgered not quoted）；「寒食」qts70/tj3/hist8 拆账只登记不'
        '并读；题名两式（title 行 {{另|寒食|寒食日即事}}——异题全快照只此一针断言）；ws 页头 header 七行'
        '+notes 行 ↑ 回指（整行域空首引）+author 行域空首引+category 五行（寒食節单页闭域/七言絕句 42/'
        '千家詩 26/詠春詩 7——整理者动作不升格 V048）'),
    'claim-bg-283-world': ('FACT', 'LIKELY',
        '**两通鉴窗口首入册**：W1 tj-224 大曆五年「上置酒宴貴近於禁中」寒食禁中宴面（全快照恰一·域空'
        '首引·窗口断言）+ W2 tj-250 咸通六年「每寒食遣吏分祭其先」寒食祭先/敕使墓戶面（全快照恰一·域空'
        '首引·窗口断言）；第三面 tj-241 元和十四年弛禁面只登不引——寒食 tj×3 拆账；**诗典「五侯」本地'
        '快照无史面**（qts5 皆他诗面/tj0/hist0 断言·蠟燭通鑑零面断言——只登记不铸典源）；净句四针通鑑/'
        '史部全零；系年第六十七次判决两窗口只立该段纪年（节令制度面与本诗不相连）——零铸造不变量'),
    'claim-bg-283-person': ('FACT', 'LIKELY',
        '**新唐書附传面入引**：xts-203 附韓翃传锚+「翃字君平，南陽人。」+「時有兩韓翃…德宗曰：『與詩'
        '人韓翃。』」同名陷阱由传文本身记载（全hist恰一·域空首引）；大暦十才子目首引（附传于卢纶传——'
        '人物面在诗人集团目）；旧史零面 jts 全零断言；V018 署名 PENDING 零重开；**恰零枚新建 source'
        '（V083 同型第四枚）**——复用 ws-t300-283/tongjian-events/xintangshu-wenyi（V016）——audit 零 '
        'INSERT/回滚零 source 删除；KNOWN 零如实记录第四十八例'),
}
CITATIONS = [
    ('claim-bg-283-scene', 'source-ws-t300-283',
     '选本页 <poem> 二联面存原样（**校记入面**——诗面 {{另|}} 恰四断言（全页恰五=诗四+title 一枚在 CITY）/'
     'V018 句读式零重开不碰；此页源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-283-city', 'source-ws-t300-283',
     '页头 header 七行（title 行带题名异式 {{另|寒食|寒食日即事}}——题名两式只登记/author=韓翃 域空首引/'
     'notes 行 ↑ 回指 vol245 转录面——整行域空首引·回指对象不引）+category 五行（七言絕句 42 页/千家詩 '
     '26 页/詠春詩 7 页/寒食節单页闭域含本页——整理者动作：非史料声明、不升格 V048；转录面与题面簇拆账'
     '断言在生成段）',
     join(WS_HDR, WS_CAT)),
    ('claim-bg-283-world', 'source-zizhi-tongjian-events',
     '两通鉴窗口首入册：大曆五年寒食禁中宴（tj-224·全快照恰一·域空首引·窗口断言）……咸通六年寒食祭先'
     '（tj-250·全快照恰一·域空首引·窗口断言）；元和十四年弛禁面只登不引（寒食 tj×3 拆账）；诗典五侯'
     '本地快照无史面只登记；净句四针通鑑/史部全零；零铸造不变量',
     join(W_HANSHI_BANQUET, W_HANSHI_JISI)),
    ('claim-bg-283-person', 'source-xintangshu-wenyi',
     '新唐書卷203 附韓翃传（锚+起句+两韩翃辨面——**同名陷阱由传文本身记载**）……大暦十才子目（卢纶传'
     '内——人物面在诗人集团目）；各全hist恰一·域空首引；旧史零面断言在生成段；本源 V016 已立——复用零新建',
     join(X_BIO_HEAD, X_BIO_ZI, X_BIO_TWO, X_SHIZI)),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 73 首·七绝四行 **1/1/1/1**——V066/V091 同形制谱系）；史实句'
                 '均有逐字引证；系年第六十七次判决（两通鉴窗口只立该段纪年——大曆五寒食禁中宴/咸通六'
                 '寒食祭先——皆节令制度面与本诗语境不相连——零铸造不变量——不主张本诗作于任何年）；'
                 '**恰零枚新建 source（V083 同型第四枚）**——复用三枚（ws-t300-283 V018 立/tongjian-'
                 'events V015 立/xintangshu-wenyi V016 立）；audit 断言零 source INSERT/回滚零 source '
                 '删除；**校记入面（V089 同制第二枚）**（本页 {{另|}} 恰五断言=诗面恰四+title 一枚·存储=json=页面剥记首读面'
                 '逐字全同·异读三式全快照全零断言·只登记不裁决）；**题名两式**（title 行 {{另|寒食|寒食'
                 '日即事}}——异题全快照只此一针）；**转录面只登账（V090 判例再一枚）**（vol245 锚+指针各'
                 '恰一·净句四针 118 卷全零——source-quantangshi-245 未立 ledgered not quoted·「寒食」'
                 'qts70/tj3/hist8 拆账只登记不并读）；**两通鉴窗口首入册**（大曆五禁中宴+咸通六祭先——'
                 '各恰一·域空首引·元和十四弛禁面只登不引）；**诗典「五侯」本地快照无史面**（qts5 皆他'
                 '诗面/tj0/hist0——只登记不铸典源·蠟燭通鑑零面断言）；**新唐書附传面入引**（附韓翃传锚+'
                 '起句+两韩翃辨面——同名陷阱由传文本身记载·大暦十才子目首引·旧史 jts 零面断言·V018 '
                 '署名 PENDING 零重开）；净句四针通鑑/史部/全唐詩全零；正文第二引第四十例零重开；KNOWN '
                 '零如实记录第四十八例（audit 反向断言）；判例关键语零入引文。' for k in BG}


DESC_EN = 'Han Hong\'s "Cold Food Festival" (work-t300-283) background layers (stage-D poem 73; seven-character quatrain, four lines, bgline mapping 1/1/1/1 — same lineage as V066/V091). Dating verdict sixty-seventh: the two Tongjian windows establish only their own segments\' chronology (Dali 5th year = the Cold-Food banquet in the palace; Xiantong 6th year = Cold-Food sacrifices to ancestors) — seasonal-institution faces, unconnected to the poem\'s context — zero minting, no claim about the poem\'s date. NEW SOURCE, exactly ZERO: fourth zero-new-source migration of the V083 type — three sources reused: source-ws-t300-283 (V018), source-zizhi-tongjian-events (V015), source-xintangshu-wenyi (V016); audit asserts zero poetry_source INSERT / zero source deletions in rollback. COLLATION-INTO-FACE (second instance of the V089 regime): exactly five {{另|}} markers on this page (asserted), two inline variants per verse quoted verbatim; stored face = selection-json = the page\'s marker-stripped first-reading face, verbatim (generation-asserted); the three alternate readings are zero across the whole snapshot (asserted) — registered, never adjudicated. TITLE, TWO FORMS: the title row carries {{另|寒食|寒食日即事}} — the selection title equals the page\'s first reading; the alternate title appears exactly once snapshot-wide. TRANSCLUSION FACE, LEDGERED (second instance of the V090 precedent): vol245 carries only the anchor + disambiguated pointer (each exactly once qts-wide); the 4 net-sentence needles zero across all 118 volumes; source-quantangshi-245 NOT established (ledgered not quoted); 寒食 appears 70× in Quanshi (many same-title poems — ledgered never merged). WORLD, two Tongjian windows first cited: 大曆 5th year "上置酒宴貴近於禁中" (Cold-Food palace banquet face) + 咸通 6th year "每寒食遣吏分祭其先" (Cold-Food ancestor-sacrifice / "edict-envoy\'s tomb-household" face), each exactly once, domain-empty first citations; the 元和大赦-era relaxation face (tj-241) ledgered not quoted — 寒食 tj×3 disaggregated. The poem\'s allusion 五侯 has NO historical face in the local snapshot (5× in Quanshi, all other-poem faces; zero in Tongjian/histories — registered, no source for the allusion is minted; absence is snapshot-scoped); 蠟燭 zero in Tongjian (asserted). PERSON: a real biography face in the New Tang Book (contrast to the three Cen Shen poems with zero faces): xts-203 附 韓翃 anchor + "翃字君平，南陽人。" + the TWO-HAN-HONG disambiguation recorded by the biography itself (Emperor Dezong: "give it to the poet Han Hong") + the Great-Dali Ten Poets roster in Lu Lun\'s biography — all exactly once, domain-empty first citations; zero face in the Old Tang Book (asserted). KNOWN zero honestly recorded (forty-eighth instance); body use-ceiling fortieth instance.'


def build():
    L = []
    A = L.append
    A("""-- V092：韓翃《寒食》(work-t300-283) 四层背景（阶段 D 第 73 首·校记入面与附传同名陷阱）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052、V053、V055–V091 已执行
--       （work-t300-283 与其 text-work-t300-283-ws 四行（version_code=ws-raw——V018 立此诗正文
--       走选本页路：维基文库页面 寒食 (韓翃)，底本 全唐詩；存储四行=选本 json 二联=**页面剥记首读面**
--       逐字全同（生成断言——校记入面：页面带 {{另|}} 恰五处（诗面恰四+title 题名一枚），剥记后与存储全同——V089 同法）；
--       claim-t300-283-text 之 KNOWN 句读式「春城無處不飛花，……輕煙散入五侯家。」在册零重开不碰；
--       source-ws-t300-283（V018 立）、source-zizhi-tongjian-events（V015 立）、
--       source-xintangshu-wenyi（V016 立——附传面之本）都是既有行——
--       **本迁移恰零枚新建 source（V083 同型第四枚）**——audit 断言本文件零 poetry_source INSERT、
--       回滚零 source 删除；
--       person-tang-han-hong 挂 PENDING 署名（V018）；判例在册句（V018 283/296/298/300 句读式、
--       V089 校记行与通考面、V090/V091 岑面与通鑑窗句——只对照不重开）。
--
-- 数据源（可复现）：emit_v092.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/寒食__韓翃_.txt（<poem> 二联面带校记恰四（全页恰五=诗四+title 一枚）；剥记首读面与存储/json 逐字全同；title 行
--   带题名异式 {{另|寒食|寒食日即事}}；页头 header 七行——author=韓翃 域空首引/notes 行 ↑ 回指
--   vol245（整行域空首引）；category 五行——七言絕句 42/千家詩 26/詠春詩 7/寒食節单页闭域含本页）；
--   全唐詩快照卷245（锚「==[[寒食 (韓翃)|寒食]]==」+指针「{{:寒食 (韓翃)}}」各 qts-wide 恰一——
--   **转录面只登账**：诗体在卷面零面·净句四针全零断言——source-quantangshi-245 未立 ledgered not
--   quoted；「寒食」qts=70 拆账只登记）+选本 json（第 283 首——題/作者面；二联=存储拆联断言）+
--   V018 存储面重建（四行=选本 json 二联=页面剥记面断言）+fetch.log（卷245 2233 chars 在册凭证
--   只断言不入引）+通鑑 75 卷（**两通鉴窗口首入册**：tj-224 大曆五年「上置酒宴貴近於禁中」全快照
--   恰一·域空首引·窗口断言；tj-250 咸通六年「每寒食遣吏分祭其先」全快照恰一·域空首引·窗口断言；
--   第三面 tj-241 元和十四年「寒食七晝夜不禁行人」只登不引——「寒食」tj×3 拆账）+史部 14 文件
--   （**新唐書附传面入引**：xts-203 附韓翃传锚+「翃字君平，南陽人。」+「時有兩韓翃…德宗曰：『與詩人
--   韓翃。』」（同名陷阱由传文本身记载）+大暦十才子目——各全hist恰一·域空首引；**旧史零面**：「韓翃」
--   jts 全零断言；「五侯」tj/hist=0+「蠟燭」tj=0——典面无史面拆账断言）+全唐詩负证（净句四针全零；
--   异读三式全零；异题「寒食日即事」全快照只此页 title 一针）+既有迁移引文域逐句查重——在册零重开、
--   复用源在册前提全部生成时断言。**系年第六十七次判决**：两通鉴窗口只立该段纪年（节令制度面，与
--   本诗语境不相连）——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 4 组逐字引用（(claim,source) 主键每对恰一行）+
--   4 background_line（七绝四行 **1/1/1/1**：scene→1 city→2 world→3 person→4，
--   绑 text-work-t300-283-ws 的 4 行）+ 恰零枚新建 source（复用三枚）+ 不碰 poetry_text_line。
-- 不做：**不新建任何 source**（audit 断言零枚、回滚零 source 删除）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「校记五处不裁决、卷面只转录、用典无史面、人物面在附传与集团目」）：
--   * **校记即校记**：五处 {{另|}} 照登（含 title 行题名异式）；剥记首读面=存储=json 三面逐字全同
--     是快照现状，只断言不解释；异读三式全快照零面即零面；
--   * **转录面只登账不引**：vol245 锚+指针是快照事实，source-quantangshi-245 未立——不引卷面
--     （诗体在卷面零面——引无可引）；同名寒食诗面只登记不并读；
--   * **用典无史面不铸典源**：「五侯」在本地快照只有他诗用面（qts=5）——不引不铸（不排除他书
--     另有典源——无快照即不能说）；「蠟燭」通鑑零面断言同理；
--   * **两通鉴窗口只立该段纪年**：大曆五禁中宴/咸通六祭先皆是节令制度面——与本诗语境不相连
--     （本诗不考系年——零铸造不变量）；窗口面与诗为对照判决非史实因果；元和十四弛禁面只登不引；
--   * **附传面照登不并读**：同名陷阱（兩韓翃）是传文记载本身——不引申为本诗本事；大暦十才子目是
--     卢纶传内集团面——只登不并；旧史零面即零面；
--   * 「通鉴无名/净句全零」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第四十八例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014–V018/V020–V027/V032/V033/V035/V039/V042/V047–V049/V052/V053/V055–V091
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 91，不含 92
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-283-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-283','source-zizhi-tongjian-events',
--                                             'source-xintangshu-wenyi');  -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-283-ws';  -- 恰 4
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-283-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-283';                                  -- 4（1/1/1/1）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-283-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id='source-xintangshu-wenyi';  -- 恰 1（V016 立——未增）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-283'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-283';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-283-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V092_rollback.sql（按 id 全枚举删除；**零 source 删除**——本迁移零新建；
--   ws-t300-283/tongjian-events/xintangshu-wenyi 系 V018/V015/V016 所立——绝不删；
--   work-t300-283 本体与其 text_line 4 行都是 V018 的行，绝不删）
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
            background_rows(BG, 'work-t300-283',
                            {'bg-283-scene': 'SCENE', 'bg-283-city': 'CITY',
                             'bg-283-world': 'WORLD', 'bg-283-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文 ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（七绝四行 1/1/1/1：scene→1 city→2 world→3 person→4） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-283-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(92, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        92, BG, CLAIMS, [],
        ['-- V092 精确回滚：只删 V092 插入的行（id 全枚举）。**零 source 删除**——本迁移恰零枚',
         '-- 新建（V083 同型第四枚）；ws-t300-283 系 V018 所立、zizhi-tongjian-events 系 V015',
         '-- 所立、xintangshu-wenyi 系 V016 所立——绝不删；work-t300-283 本体与其 text_line 4 行',
         '-- 都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V092',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '春城無處不飛花，……輕煙散入五侯家。', ['V018']),
        ('本诗选本页源已立(V018 立——再复用前提)', 'source-ws-t300-283', None),
        ('通鑑事件源已立(V015 立——再复用前提)', 'source-zizhi-tongjian-events', None),
        ('新唐书源已立(V016 立——附传面之本)', 'source-xintangshu-wenyi', None),
        ('本迁移 content id 未立前提', 'bg-283-scene', [])):
    _mode = 'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 二联面存原样(域空首引——校记入面)', WS_POEM),
        ('ws title 行题名异式(域空首引)', '| title    = {{另|寒食|寒食日即事}}'),
        ('ws author 行(域空首引)', '| author   = 韓翃'),
        ('ws notes 行 ↑ 回指 vol245(域空首引)',
         '| notes    = {{Textquality|75%}} ↑ [[全唐詩/卷245#寒食|全唐詩·卷245]]'),
        ('ws 类目五行块(域空首引——单行 V053/V065/V066/V079/V090 已册只引五行整块)',
         '[[Category:唐詩]]\n[[Category:七言絕句]]\n[[Category:詠春詩]]\n[[Category:千家詩]]\n[[Category:寒食節]]'),
        ('通鑑 大曆五寒食禁中宴针(域空首引)', '上置酒宴貴近於禁中'),
        ('通鑑 咸通六寒食祭先针(域空首引)', '每寒食遣吏分祭其先'),
        ('新唐書 附韓翃传锚(域空首引)', '===附 韓翃==='),
        ('新唐書 翃字君平起句(域空首引)', '翃字君平，南陽人。'),
        ('新唐書 两韩翃辨面(域空首引)', '時有兩韓翃，其一爲刺史，宰相請孰與，德宗曰：「與詩人韓翃。」終中書-{舍}-人。'),
        ('新唐書 大暦十才子目(域空首引)', '綸與吉中孚、韓翃、錢起、司空曙、苗-{發}-、崔峒、耿湋、夏侯審、李端皆能詩齊名，號「大暦十-{才}-子」。')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_HDR, WS_CAT, W_HANSHI_BANQUET, W_HANSHI_JISI,
              X_BIO_HEAD, X_BIO_ZI, X_BIO_TWO, X_SHIZI]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：校记面要素入引（剥记读法入面——带标记原样）
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-283-scene' and s == 'source-ws-t300-283')
    for tok in ('春{{另|城無|風何}}處不{{另|飛|開}}花', '{{另|日暮|一夜}}漢宮傳蠟燭，{{另|輕|青}}煙散入五侯家'):
        if tok not in s_ws:
            bad.append(f'SCENE 校记面要素「{tok[:14]}…」未入引文（校记入面硬卡——V089 同制）')
    if s_ws.count('{{另|') != 4:
        bad.append(f'SCENE 引文（<poem> 面）校记标记不再恰四（{s_ws.count("{{另|")}）——诗面四枚+title 行一枚=全页恰五账须对齐')
    if next(ex for c, s2, _, ex in CITATIONS if c == 'claim-bg-283-city').count('{{另|') != 1:
        bad.append('CITY 引文（title 行在 header 切片内）校记标记不再恰一——全页恰五 = 诗面四+题名一枚')
    if '春城無處不飛花，……輕煙散入五侯家。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样面，句读式不重开')
    # CITY：header（题名异式）+notes ↑ 回指+category 五行入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-283-city' and s == 'source-ws-t300-283')
    for tok in ('| title    = {{另|寒食|寒食日即事}}', '| author   = 韓翃',
                '| notes    = {{Textquality|75%}} ↑ [[全唐詩/卷245#寒食|全唐詩·卷245]]',
                '[[Category:詠春詩]]', '[[Category:寒食節]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（题名两式+回指+类目硬卡）')
    c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-283-city' and s == 'source-ws-t300-283')
    if '不升格' not in c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    if '题名两式' not in c_loc:
        bad.append('CITY 选本 locator 须含「题名两式」声明（title 行校记记账）')
    # WORLD：两窗口句都入引
    w_tj = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-283-world' and s == 'source-zizhi-tongjian-events')
    for tok in ('上置酒宴貴近於禁中', '每寒食遣吏分祭其先'):
        if tok not in w_tj:
            bad.append(f'WORLD 通鉴窗口针「{tok[:12]}」未入引文（两窗口首入册硬卡）')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-283-world' and s == 'source-zizhi-tongjian-events')
    if '零铸造' not in w_loc:
        bad.append('WORLD 通鉴 locator 须含「零铸造」声明（系年判决记账）')
    if '无史面' not in w_loc:
        bad.append('WORLD 通鉴 locator 须含「无史面」声明（五侯典面诚实记账）')
    # PERSON：附传三件+才子目入引；同名陷阱声明入 locator
    p_x = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-283-person' and s == 'source-xintangshu-wenyi')
    for tok in ('===附 韓翃===', '翃字君平，南陽人。', '時有兩韓翃', '大暦十'):
        if tok not in p_x:
            bad.append(f'PERSON 附传面要素「{tok[:12]}」未入引文（附传面硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-283-person' and s == 'source-xintangshu-wenyi')
    if '同名陷阱' not in p_loc and '旧史零面' not in p_loc:
        bad.append('PERSON locator 须含「同名陷阱/旧史零面」声明（诚实记账）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '春城無處不飛花，……輕煙散入五侯家。',         # V018 本诗句读式
        '故園東望路漫漫，……憑君傳語報平安。',         # V018 300 句读式
        '聯步趨丹陛，……自覺諫書稀。',                 # V018 298 句读式
        '輪臺城頭夜吹角，……今見功名勝古人。',          # V018 296 句读式
        '通考岑參南陽人{{YL|天寶三載}}進士解褐為衛率府兵曹參軍',   # V089 通考面
        '{{SK anchor|九日寄岑參}}',                    # V089 条锚
        '{{SK anchor|岑參兄弟皆好}}',                  # V090 兄弟皆好锚
        '補闕連車載，拾遺平斗量；欋推侍御史，碗脫校書郎。',   # V090 長壽谚面
        '命正諫、補闕、拾遺一人掌之，先責識官，乃聽投表疏。',  # V090 垂拱匭面
        '宋之問詩故園長在目',                          # V091 注家故园面
        '韓約不報平安',                                # V091 太和九面
        '平安火不至，上始懼。',                        # V091 至德一面
        '上將擁旄西出征，{{另|平明|小胡}}吹笛大軍行。',  # V089 校记行
        '寂寂花時閉院門，……鸚鵡前頭不敢言。',
        '名可久，以字行，越州人。',
        '故國三千里，……雙淚落君前。',
        '死別已吞聲，……無使蛟龍得。',
        '永王謀亂，兵敗，白坐長流夜郎。',
        '代宗立，以左拾遺召，而白已卒',
        '此道昔歸順，……駐馬望千門。',
        '遠送從此別，……寂寞養殘生。',
        '戍鼓斷人行，……況乃未休兵。', '| author   = 杜甫',
        '嚴武鎮成都，奏為節度', '會嚴武節度劍南東、西川，往依焉。',
        '杜甫，字子美', '天寳末，獻《三大禮賦》',
        '近鄉情更怯', '秦時明月漢時關，……不教胡馬度陰山。',
        '王昌齡者，進士登第，補秘書省，校書郎。',
        '虜遷之陰山。', '李靖破突厥頡利可汗於陰山。',
        '起，呉興人。',                                 # V016-era 钱起传面（只对照）
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-283-scene': (1,), 'bg-283-city': (2,),
                           'bg-283-world': (3,), 'bg-283-person': (4,)}, bad)
    check_bgline_count(sql, 'text-work-t300-283-ws', 4, bad)
    # 恰零枚新建 source（正反断言；复用源零删除）
    check_sources(sql, rb, [],
                  ('source-ws-t300-283', 'source-zizhi-tongjian-events',
                   'source-xintangshu-wenyi'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=4)
    check_no_cast(sql, ('work-t300-283',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '校记入面',                    # SCENE
        '只登记不裁决',                # SCENE
        '正文第二引第四十例',          # SCENE
        '转录面只登账',                # CITY V090 判例再一枚
        '不升格',                      # CITY V048
        '题名两式',                    # CITY
        'ledgered not quoted',         # CITY quantangshi-245 未立
        '两通鉴窗口',                  # WORLD
        '零铸造',                      # WORLD
        '拆账',                        # WORLD 寒食 tj×3
        '无史面',                      # WORLD 五侯典面
        '同名陷阱',                    # PERSON
        '大暦十才子',                  # PERSON
        '恰零枚新建 source',           # PERSON V083 同型第四枚
        'KNOWN 零如实记录第四十八例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 92, bad)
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
              f'**校记入面（V089 同制第二枚）**（本页 {{{{另|}}}} 恰五断言=诗面恰四+title 一枚·存储=选本 json=页面剥记首读面'
              f'逐字全同断言·异读三式全快照全零断言·V018 句读式零重开断言）；**题名两式**（title 行 '
              f'{{{{另|寒食|寒食日即事}}}}·异题全快照只此页一针断言）；**转录面只登账**（vol245 锚+指针'
              f'各 qts-wide 恰一·净句四针 118 卷全零——source-quantangshi-245 未立 ledgered not quoted·'
              f'「寒食」qts70/tj3/hist8 拆账只登记不并读·notes 行 ↑ 回指整行域空首引）；**两通鉴窗口首'
              f'入册**（大曆五寒食禁中宴/咸通六寒食祭先——各全快照恰一·域空首引·窗口断言·元和十四弛禁面'
              f'只登不引——寒食 tj×3 拆账）+**诗典「五侯」本地快照无史面**（qts5 皆他诗面/tj0/hist0 断言·'
              f'蠟燭通鑑零面断言——不铸典源）；**新唐書附传面入引**（附韓翃传锚+翃字君平起句+两韩翃辨面'
              f'——同名陷阱由传文本身记载·大暦十才子目首引·各全hist恰一·域空首引·旧史 jts 全零断言）；'
              f'负证机器复查七层（净句四针通鑑/史部/全唐詩全零+异读三式全零+异题一针断言+vol245 转录面'
              f'各恰一+寒食分布断言+旧史零面逐文件与 xts 恰四断言+五侯/蠟燭拆账断言+fetch 245 在册行断言'
              f'+类目闭域 42/26/7/1 断言，快照变动即中止）；前提全库查重硬卡五件（V018 句读式域 [V018]/'
              f'ws-t300-283 与 tongjian-events 与 xintangshu-wenyi 复用三枚在册/bg-283-scene 未立）+'
              f'十一首引句零域断言；SCENE 校记面要素入引+诗面恰四对齐断言（全页恰五=诗四+title 一枚）+V018 句读式零入引断言；CITY 五形制'
              f'件入引+不升格/题名两式声明入 locator；WORLD 两窗口针入引+零铸造/无史面声明入 locator；'
              f'PERSON 附传四要素入引+同名陷阱声明入 locator；判例只引不重开断言（含 V018/V089–V091/杜甫'
              f'诸句在内）；七绝四行 **1/1/1/1** 形制断言（V066/V091 同形制谱系）；零 KNOWN 反向断言；'
              f'**恰零枚新建 source 正反断言（INSERT 零枚/回滚零 source 删除）+复用三枚零删除断言'
              f'（V083 同型第四枚）**；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
