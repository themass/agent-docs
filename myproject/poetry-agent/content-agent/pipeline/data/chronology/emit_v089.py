#!/usr/bin/env python3
"""阶段 D 第 70 首：生成 V089——岑參《輪臺歌奉送封大夫出師西征》(work-t300-296, V018 已立) 四层背景。

**校记入面（三处内嵌单字式校记）**：选本页 <poem> 九联行存原样，行四/行五/行七各嵌一枚
单字式 {{另|}} 校记：「上將擁旄西出征，{{另|平明|小胡}}吹笛大軍行。」/「四邊{{另|伐|戍}}鼓
雪海湧，三軍大呼陰山動。」/「劒河風急雪片闊，{{另|沙|河}}口石凍馬蹄脫。」（三行整行域空
首引断言；{{另|}} 页闭域 142 页含本页只档扫不升格）。正式读法（校记第一位）= 存储面（V018
十八行，version_code=ws-raw）：拆记取正式 = 存储逐字断言（生成段三点全同）。异文读法全快照
零面：「小胡吹笛大軍行」/「戍鼓雪海湧」/「河口石凍馬蹄脫」tj/hist/qts/ws 全零断言。
**只登记不裁决**——不排除任何一面另有所据。正文第二引第三十七例：V018 句读式
「輪臺城頭夜吹角，……今見功名勝古人。」一引在先零重开硬断言。

**转录面（诗体在卷面零面）**：此诗在《全唐詩》卷面**无正文**——vol199 只锚
「==[[輪臺歌奉送封大夫出師西征]]==」+ 转录指针「{{:輪臺歌奉送封大夫出師西征}}」（qts-wide
各恰一断言），净句十八针 118 卷**全零**断言（诗体在卷快照无面——source-quantangshi-199 未立，
ledgered not quoted）。卷头面「| notes    =  '''岑參'''」标岑參卷（qts-wide 恰四——vol198/199/
200/201 四卷簇——只登账不引）。ws 页 notes 行「↑ [[全唐詩/卷199#輪臺歌奉送封大夫出師西征|
全唐詩·卷199]]」回指即转录面所在卷（整行域空首引）。选本页名 = json 題 = 页头 title，题名
齐整（对照 V088 三面题名分歧——此诗无分歧面）。

**WORLD 两通鉴窗口首入册**：W1 tj-217 天寶十三年窗口「甲子，以千里為金吾大將軍，以封常清權
北庭都護、伊西節度使。」（封常清授西陲北庭都护/伊西节度使——「出師西征」之人身份面；全快照
恰一·域空首引）；W3 tj-218 至德元年窗口「公不見高仙芝，封常清乎？」（火拔歸仁對哥舒翰——
回顾性把高仙芝与封常清并提——全快照恰一·域空首引）。**「封大夫」题面簇**：字符串「封大夫」
qts 恰二十——全在岑參卷簇（vol198–201）的诗题名面（北庭西郊候封大夫受降回軍獻上 / 奉陪封大夫
宴得征字時封公兼鴻臚卿 / 陪封大夫宴瀚海亭納涼 / 獻封大夫破播仙凱歌六首 等），ws 只此页、
tj/hist 全零——「封大夫」在快照只题面、非传记面（「封常清」在通鑑有面、在 qts 零面——题面簇
与通鑑封常清面只登记不并读，不裁决所指）。净句十八针通鑑/史部全零。系年第六十四次判决：两
通鉴窗口只立该段纪年（天寶十三=封常清授北庭 / 至德一=高仙芝封常清回顾）——零铸造不变量——
不主张本诗作于任何年。

**PERSON 两史零面 + 注本通考面唯一面**：岑參于旧史/新史文苑传皆零面——快照「岑參」jts/xts
十一文件全零断言；传记面只在注本：杜詩詳註卷三「九日寄岑參」条注「通考岑參南陽人{{YL|天寶三載}}
進士解褐為衛率府兵曹參軍」（域空首引——快照**唯一**岑參传记面；同注前段「此當是{{YL|天寶十三載}}
九月作」系杜甫他诗之系年——他诗条目只登不挪，V081 判例同型，不挪入本诗系年）。**恰新建
source 一枚 source-dushi-xiangzhu-03**（《杜詩詳註》卷三——通考面所在——注本源型第一枚，格式
依 V025 所立 source-dushi-xiangzhu-05——audit 断言本文件恰一枚 poetry_source INSERT、回滚恰删
此一枚）。KNOWN 零如实记录第四十五例（audit 反向断言）。

用法: python3 -I emit_v089.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '輪臺歌奉送封大夫出師西征.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V199 = SNAP.qts['vol199.txt']
TJ217 = SNAP.tj['tj-217.txt']
TJ218 = SNAP.tj['tj-218.txt']
Q3 = SNAP.hist['qss-卷03.txt']

# ---------- 切片（唯一锚点，逐字节；页内恰一机器断言在 slice_between） ----------
WS_POEM = slice_between(WS, '<poem>', '</poem>',
                        'ws 选本页 <poem> 九联行存原样（**三处内嵌单字式校记**——校记入面账之一面）')
WS_HDR = slice_between(WS, '{{header',
                       '| notes    = {{Textquality|75%}} ↑ [[全唐詩/卷199#輪臺歌奉送封大夫出師西征|全唐詩·卷199]]',
                       'ws 页头 header 七行（title=輪臺歌奉送封大夫出師西征=页名=选本題——题名齐整；'
                       'author=岑參；notes 行 ↑ 回指 vol199 转录面——整行域空首引）')
WS_CAT = slice_between(WS, '[[Category:唐詩]]', '[[Category:邊塞詩]]',
                       'ws 页尾 category 三行（七言古詩 11 页/邊塞詩 13 页闭域含本页——整理者动作只档扫不升格）')
W1 = slice_between(TJ217, '甲子，以千里為金吾大將軍，以封常清權北庭都護、伊西節度使。',
                   '甲子，以千里為金吾大將軍，以封常清權北庭都護、伊西節度使。',
                   '通鑑 tj-217 天寶十三年窗口句（封常清授北庭都護/伊西節度使——全快照恰一·域空首引）')
W3 = slice_between(TJ218, '公不見高仙芝，封常清乎？', '公不見高仙芝，封常清乎？',
                   '通鑑 tj-218 至德元年窗口句（高仙芝封常清回顾并提——全快照恰一·域空首引）')
Q3_BIO = slice_between(Q3, '{{SK anchor|九日寄岑參}}', '解褐為衛率府兵曹參軍',
                       '杜詩詳註卷三「九日寄岑參」条注（**快照唯一岑參传记面**——通考句域空首引；'
                       '同注前段杜甫他诗系年只登不挪）')

# ---------- V018 存储面重建（正式读法=存储逐字断言） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-296-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 18:
    raise SystemExit('V018 t300-296 存储面不是十八行——校记账断言须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[295]
if _sel['title'] != '輪臺歌奉送封大夫出師西征' or _sel['author'] != '岑參':
    raise SystemExit('选本 296 题面/作者面变了——题名齐整账须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 18, 2)] != _sel['paragraphs']:
    raise SystemExit('存储拆二 != 选本 json 九联——存储面即选本 json 面断言失效')
if _stored[0] != '輪臺城頭夜吹角，' or _stored[17] != '今見功名勝古人。':
    raise SystemExit('V018 存储首末行变了——存储面账须重估')
# 页面带校记 → 拆记取正式 == 存储逐字
_m = re.search(r'<poem>(.*?)</poem>', WS, re.S)
_page_glued = re.sub(r'\{\{另\|([^|}]+)\|[^|}]+\}\}', r'\1',
                     ''.join(l for l in _m.group(1).split('\n') if l))
if _page_glued != ''.join(_stored):
    raise SystemExit('页面带校记拆记取正式 != 存储面逐字——正式读法账须重估')
# 三处校记页内恰三
if WS.count('{{另|') != 3:
    raise SystemExit('本页 {{另|}} 不再是三处——校记入面账须重估')

# ---------- 负证机器复查（320/118/75 规模断言在 SNAP） ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
# ① 净句十八针 通鑑/史部/全唐詩 全零（转录面核心：诗体在卷面零面 + 本诗零史面）
for _c in _stored:
    _net = _c.rstrip('，。？！、')
    if _alltj.count(_net) != 0 or _hist.count(_net) != 0 or _allq.count(_net) != 0:
        raise SystemExit(f'净句「{_net}」在通鑑/史部/全唐詩不再全零——转录面零面账须重估')
# ② 异文读法全快照零面
for _w in ('小胡吹笛大軍行', '戍鼓雪海湧', '河口石凍馬蹄脫'):
    if _alltj.count(_w) or _hist.count(_w) or _allq.count(_w) \
            or sum(t.count(_w) for t in SNAP.ws.values()):
        raise SystemExit(f'异文读法「{_w}」在快照不再零面——异文零面账须重估')
# ③ 岑參 两史零面（旧史三卷+新史文苑传八卷逐文件）
for _f, _t in SNAP.hist.items():
    if _f.startswith('jts') or _f.startswith('xts'):
        if _t.count('岑參') != 0:
            raise SystemExit(f'{_f} 出现「岑參」——两史零面账须重估')
# ④ vol199 转录指针面各恰一 + 卷头岑參四卷簇
if V199.count('==[[輪臺歌奉送封大夫出師西征]]==') != 1 \
        or _allq.count('==[[輪臺歌奉送封大夫出師西征]]==') != 1:
    raise SystemExit('vol199 锚不再 qts-wide 恰一——转录面账须重估')
if _allq.count('{{:輪臺歌奉送封大夫出師西征}}') != 1:
    raise SystemExit('vol199 转录指针不再 qts-wide 恰一——转录面账须重估')
if _allq.count("| notes    =  '''岑參'''") != 4:
    raise SystemExit('卷头「| notes    =  \'\'\'岑參\'\'\'」不再 qts-wide 恰四（岑參四卷簇）——卷头簇账须重估')
# ⑤ 「封大夫」题面簇分布（qts=20 / ws=2 / tj=0 / hist=0）
if _allq.count('封大夫') != 20 or sum(t.count('封大夫') for t in SNAP.ws.values()) != 2 \
        or _alltj.count('封大夫') != 0 or _hist.count('封大夫') != 0:
    raise SystemExit('「封大夫」分布不再 qts20/ws2/tj0/hist0——题面簇账须重估')
# ⑥ fetch.log 在册凭证
for _needle in ('全唐詩/卷199 -> vol199.txt 2011 chars',):
    if SNAP.fetch.count(_needle) != 1:
        raise SystemExit(f'fetch.log 在册行「{_needle[:16]}…」变了——底本凭证断言失效')
# ⑦ ws 页名唯一 + 类目闭域
if [k for k in SNAP.ws if k == PAGE] != [PAGE]:
    raise SystemExit('ws 页名唯一性账须重估')
_11 = [k for k, t in SNAP.ws.items() if '[[Category:七言古詩]]' in t]
_13 = [k for k, t in SNAP.ws.items() if '[[Category:邊塞詩]]' in t]
if len(_11) != 11 or PAGE not in _11 or len(_13) != 13 or PAGE not in _13:
    raise SystemExit(f'七言古詩/邊塞詩 闭域不再 11/13 或本页跌出（{len(_11)}/{len(_13)}）——类目账须重估')

# ---------- 通鉴窗口断言 ----------
window(TJ217, W1, '天寶十三年')
window(TJ218, W3, '至德元年')

# ---------- 四层背景正文 ----------
BG = {
    'bg-296-scene': (
        '**校记入面（三处内嵌单字式校记）**：选本页 <poem> 九联行存原样，行四/行五/行七各嵌一枚'
        '单字式校记——「上將擁旄西出征，{{另|平明|小胡}}吹笛大軍行。」/「四邊{{另|伐|戍}}鼓雪海'
        '湧，三軍大呼陰山動。」/「劒河風急雪片闊，{{另|沙|河}}口石凍馬蹄脫。」（三行整行域空**'
        '首引**断言；{{另|}} 页闭域 142 页含本页只档扫不升格）。**正式读法（校记第一位）= 存储面'
        '（V018 十八行，version_code=ws-raw）**：「平明吹笛大軍行。」/「四邊伐鼓雪海湧，」/'
        '「沙口石凍馬蹄脫。」——拆记取正式 = 存储逐字（生成断言三点全同——V018「正文与页面逐字'
        '一致」之 KNOWN 在册零重开）。异文读法全快照零面：「小胡吹笛大軍行」/「戍鼓雪海湧」/'
        '「河口石凍馬蹄脫」tj/hist/qts/ws 全零断言——异文只在页内校记里有面。**只登记不裁决**——'
        '不排除任何一面另有所据。**正文第二引第三十七例**：V018 句读式一引在先零重开硬断言。',
    ),
    'bg-296-city': (
        '**转录面（诗体在卷面零面）**：此诗在《全唐詩》卷面**无正文**——vol199 只一枚锚「==[[輪臺'
        '歌奉送封大夫出師西征]]==」+ 转录指针「{{:輪臺歌奉送封大夫出師西征}}」（qts-wide 各恰一断言）；'
        '净句十八针 118 卷**全零**断言——诗体在卷快照无面，转录指针面是卷面唯一面（**source-'
        'quantangshi-199 未立——ledgered not quoted**，V088 判例同型）。卷头面「| notes    =  '
        "'''岑參'''」标岑參卷——qts-wide 恰四（vol198/199/200/201 岑參四卷簇）只登账不引。ws 页 "
        'notes 行「↑ [[全唐詩/卷199#輪臺歌奉送封大夫出師西征|全唐詩·卷199]]」**↑ 回指**即转录面'
        '所在卷（整行域空首引——回指对象不引）。**题名齐整**：选本页名 = 选本 json 題 = 页头 '
        'title（三制同一串——对照 V088 三面题名分歧，此诗无分歧面，只登记齐整）。category 三行'
        '（七言古詩 11 页/邊塞詩 13 页闭域含本页）系整理者动作：非史料声明、不升格（V048）。',
    ),
    'bg-296-world': (
        '**两通鉴窗口首入册（天寶十三 + 至德一）**：W1 tj-217 天寶十三年窗口「甲子，以千里為金吾'
        '大將軍，以封常清權北庭都護、伊西節度使。」——封常清授西陲北庭都护/伊西节度使（「出師西征」'
        '之人身份面；全快照恰一·域空首引）；W3 tj-218 至德元年窗口「公不見高仙芝，封常清乎？」——'
        '火拔歸仁對哥舒翰回顾性把高仙芝与封常清并提（全快照恰一·域空首引——安史语境，与本诗西征'
        '语境不相连，只登记不连读）。**「封大夫」题面簇**：字符串「封大夫」qts **恰二十**——全在'
        '岑參卷簇（vol198–201）的诗题名面（北庭西郊候封大夫受降回軍獻上 / 奉陪封大夫宴得征字時封公'
        '兼鴻臚卿 / 陪封大夫宴瀚海亭納涼 / 獻封大夫破播仙凱歌六首 等），ws 只此页、tj/hist 全零——'
        '「封大夫」在快照只题面、非传记面（「封常清」在通鑑有面 tj×5、在 qts 零面——题面簇与通鑑'
        '封常清面**只登记不并读**，不裁决所指）。净句十八针通鑑/史部全零。**系年第六十四次判决**：'
        '两通鉴窗口只立该段纪年（天寶十三=封常清授北庭都护伊西节度使 / 至德一=高仙芝封常清回顾）'
        '——**零铸造不变量**——不主张本诗作于任何年；窗口事件与诗为对照判决非史实因果。',
    ),
    'bg-296-person': (
        '**两史零面+注本通考面唯一面**：岑參于旧史/新史文苑传皆零面——快照「岑參」jts/xts 十一'
        '文件**全零**断言；传记面只在注本：杜詩詳註卷三「九日寄岑參」条注「**通考岑參南陽人{{YL|天寶'
        '三載}}進士解褐為衛率府兵曹參軍**」（域空首引——快照**唯一**岑參传记面；同注前段「此當是'
        '{{YL|天寶十三載}}九月作」系**杜甫他诗**之系年——他诗条目**只登不挪**，V081 判例同型，不'
        '挪入本诗系年）。**恰新建 source 一枚 source-dushi-xiangzhu-03**（《杜詩詳註》卷三——通考面'
        '所在——**注本源型第一枚**，格式依 V025 所立 source-dushi-xiangzhu-05——audit 断言本文件恰'
        '一枚 poetry_source INSERT、回滚恰删此一枚）。注本通考面只立「南陽人/天寶三載進士/衛率府'
        '兵曹參軍」三件事，零铸造——不为本诗系年背书。V018 署名 claim 挂 PENDING 零重开（person-'
        'tang-cen-shen 四首同挂）。**KNOWN 零如实记录第四十五例**（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-296-scene': (1, 2, 3, 4), 'bg-296-city': (5, 6, 7, 8),
            'bg-296-world': (9, 10, 11, 12, 13), 'bg-296-person': (14, 15, 16, 17, 18)}
BG_AUDIENCE = {'bg-296-scene': 'PRIMARY', 'bg-296-city': 'JUNIOR',
               'bg-296-world': 'SENIOR', 'bg-296-person': 'JUNIOR'}
BG_TITLES = {
    'bg-296-scene': '眼前：三处校记与存储面',
    'bg-296-city': '这座城：转录面与卷头署名',
    'bg-296-world': '这个天下：封大夫题面与两通鉴窗口',
    'bg-296-person': '这个人：两史零面与注本通考',
}
CLAIMS = {
    'claim-bg-296-scene': ('FACT', 'LIKELY',
        '校记入面入引：选本页 <poem> 九联行存原样含三处内嵌单字式校记（三行整行域空首引断言）；'
        '正式读法=存储面（V018 十八行）拆记取正式逐字断言（生成段）；异文读法三式全快照零面断言；'
        '{{另|}} 页闭域 142 只档扫不升格；净句十八针通鑑/史部/全唐詩全零断言；正文第二引第三十七'
        '例零重开（V018 句读式不重开断言）'),
    'claim-bg-296-city': ('FACT', 'LIKELY',
        '转录面入引：vol199 锚+转录指针 qts-wide 各恰一断言；净句十八针 118 卷全零断言（诗体在卷面'
        '零面——source-quantangshi-199 未立·ledgered not quoted）；卷头「| notes    =  \'\'\'岑參\'\'\'」'
        'qts-wide 恰四（岑參四卷簇）只登账不引；ws 页头 header 七行+notes 行 ↑ 回指 vol199（整行'
        '域空首引）+category 三行（七言古詩 11 页/邊塞詩 13 页闭域含本页——整理者动作不升格 V048）；'
        '题名齐整（页名=json 題=页头 title 同一串——对照 V088 三面题名分歧此诗无分歧面）'),
    'claim-bg-296-world': ('FACT', 'LIKELY',
        '**两通鉴窗口首入册**：W1 tj-217 天寶十三年「甲子，以千里為金吾大將軍，以封常清權北庭都護、'
        '伊西節度使。」（全快照恰一·域空首引·窗口断言）+ W3 tj-218 至德元年「公不見高仙芝，封常清乎？」'
        '（全快照恰一·域空首引·窗口断言——安史语境与本诗西征语境不相连只登记）；**「封大夫」题面簇**'
        'qts 恰二十全在岑參卷簇（vol198–201）诗题名面+ws 只此页+tj/hist 全零断言——只题面非传记面'
        '（封常清 tj×5/qts×0——题面簇与通鑑面只登记不并读·不裁决所指）；净句十八针通鑑/史部全零；'
        '系年第六十四次判决两窗口只立该段纪年——零铸造不变量——对照判决非史实因果'),
    'claim-bg-296-person': ('FACT', 'LIKELY',
        '**两史零面+注本通考面唯一面**：快照「岑參」jts/xts 十一文件全零断言；杜詩詳註卷三「九日寄'
        '岑參」条注通考句入引（南陽人/天寶三載進士/衛率府兵曹參軍——域空首引·快照唯一传记面）；同'
        '注前段「此當是{{YL|天寶十三載}}九月作」系杜甫他诗系年——他诗条目只登不挪（V081 判例同型）；'
        '**恰新建 source 一枚 source-dushi-xiangzhu-03**（注本源型第一枚——audit 恰一枚/回滚恰删一枚）；'
        'V018 署名 claim 挂 PENDING 零重开；KNOWN 零如实记录第四十五例'),
}
CITATIONS = [
    ('claim-bg-296-scene', 'source-ws-t300-296',
     '选本页 <poem> 九联行存原样（**三处内嵌单字式校记**——三行整行域空首引断言/正式读法=存储面'
     '拆记取正式逐字断言在生成段/异文读法三式全快照零面断言/{{另|}} 142 页闭域只档扫不升格；此页'
     '源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-296-city', 'source-ws-t300-296',
     '页头 header 七行（title=輪臺歌奉送封大夫出師西征=页名=选本題——题名齐整/author=岑參/notes 行 '
     '↑ 回指 vol199 转录面——整行域空首引·回指对象不引）+category 三行（七言古詩 11 页/邊塞詩 13 页'
     '闭域含本页——整理者动作：非史料声明、不升格 V048）',
     join(WS_HDR, WS_CAT)),
    ('claim-bg-296-world', 'source-zizhi-tongjian-events',
     '两通鉴窗口首入册：天寶十三年封常清授北庭都護伊西節度使（tj-217·全快照恰一·域空首引·窗口断言）'
     '……至德元年高仙芝封常清回顾并提（tj-218·全快照恰一·域空首引·窗口断言·安史语境与本诗不相连只'
     '登记）；「封大夫」题面簇只登记不并读；净句十八针通鑑/史部全零；零铸造不变量',
     join(W1, W3)),
    ('claim-bg-296-person', 'source-dushi-xiangzhu-03',
     '杜詩詳註卷三「九日寄岑參」条注（**快照唯一岑參传记面**——通考句域空首引；同注前段「此當是'
     '{{YL|天寶十三載}}九月作」系杜甫他诗系年——他诗条目只登不挪·V081 判例同型；两史零面断言在'
     '生成段；本迁移新建 source——恰一枚）',
     Q3_BIO),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 70 首·七古十八行 **4/4/5/5**——长诗新形制，最近先例 '
                 'V085 五古十六行 4/4/4/4）；史实句均有逐字引证；系年第六十四次判决（两通鉴窗口只立'
                 '该段纪年——天寶十三封常清授北庭/至德一高仙芝封常清回顾——零铸造不变量——不主张本诗'
                 '作于任何年）；**恰新建 source 一枚**（source-dushi-xiangzhu-03《杜詩詳註》卷三——'
                 '注本源型第一枚，格式依 V025 所立 source-dushi-xiangzhu-05；audit 断言 INSERT 恰一枚'
                 '/回滚恰删一枚；V083 零新建/ V082 起恰一枚两制中恰一枚制的第七枚）；**校记入面**'
                 '（三处内嵌单字式校记·三行整行域空首引·正式读法=存储面拆记取正式逐字断言·异文读法'
                 '三式全快照零面断言·{{另|}} 142 页闭域只档扫不升格）；**转录面**（vol199 锚+指针各'
                 '恰一·净句十八针 118 卷全零——诗体在卷面零面·source-quantangshi-199 未立 ledgered '
                 'not quoted·卷头岑參四卷簇只登账不引·notes 行 ↑ 回指整行域空首引·题名齐整对照 '
                 'V088 三面题名分歧）；**「封大夫」题面簇**（qts 恰二十全在岑參卷簇诗题名面·ws 只此页'
                 '·tj/hist 全零——只题面非传记面·封常清 tj×5/qts×0 只登记不并读）；**两史零面+注本通考'
                 '面唯一面**（jts/xts 十一文件全零断言·通考句域空首引·他诗条目只登不挪·V018 署名 PENDING'
                 '零重开）；净句十八针通鑑/史部/全唐詩全零；正文第二引第三十七例零重开；KNOWN 零如实'
                 '记录第四十五例（audit 反向断言）；判例关键语零入引文。' for k in BG}


DESC_EN = 'Cen Shen\'s "Song of Luntai" (work-t300-296) background layers (stage-D poem 70; seven-character regulated-ancient poem, eighteen lines, bgline mapping 4/4/5/5 — new long-poem shape, nearest precedent V085 sixteen lines 4/4/4/4). Dating verdict sixty-fourth: two Tongjian windows establish only their own segment\'s chronology (Tianbao 13th year = Feng Changqing\'s appointment; Zhide 1st year = retrospective pairing) — zero minting — no claim about the poem\'s own date. NEW SOURCE, exactly one: source-dushi-xiangzhu-03 (杜詩詳註 vol. 3 — the 通考 biographical face lives there; first source of the annotated-edition subtype, format modeled on V025\'s source-dushi-xiangzhu-05) — audit asserts exactly one poetry_source INSERT / rollback deletes exactly this one. COLLATION MARKS IN THE FACE: the anthology page <poem> block carries THREE inline single-character collation markers ({{另|平明|小胡}} / {{另|伐|戍}} / {{另|沙|河}}); each full line domain-empty first-cited; primary reading (= stored face, V018 eighteen lines, version_code ws-raw) asserted verbatim by marker-stripping at generation; the variant readings (小胡吹笛大軍行 / 戍鼓雪海湧 / 河口石凍馬蹄脫) are ZERO across the entire snapshot (asserted); ledgered, never adjudicated. TRANSCLUSION FACE: the poem has NO body in the Quanshi volume face — vol199 carries only the anchor plus a {{:…}} transclusion pointer (each exactly once qts-wide); the 18 net-sentence needles are zero across all 118 volumes; source-quantangshi-199 NOT established (ledgered not quoted, V088 precedent); volume head marks the Censhen four-volume cluster (exactly four qts-wide) ledgered only; the page\'s notes line back-references vol199 (domain-empty first citation); title face aligned across page name = json title = header title (contrast V088\'s three-way title divergence). THE 封大夫 TITLE-FACE CLUSTER: the string appears exactly 20 times in qts, ALL in Censhen-volume-cluster (vol198–201) poem titles; ws only this page; tj/hist zero — title face only, not a biographical face; the Tongjian 封常清 face (x5) is ledgered never merged. PERSON: zero face in the two histories (11 files asserted zero) + the annotated-edition 通考 face as the ONLY biographical face (domain-empty first citation; the same note\'s earlier dating sentence belongs to Du Fu\'s other poem — other-poem entry, ledgered never relocated, V081 precedent). KNOWN zero honestly recorded (forty-fifth instance); body use-ceiling thirty-seventh instance.'


def build():
    L = []
    A = L.append
    A("""-- V089：岑參《輪臺歌奉送封大夫出師西征》(work-t300-296) 四层背景（阶段 D 第 70 首·校记入面与转录面）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014、V015、V016、V017、V018、V020–V027、V032、V033、V035、V039、
--       V042、V047、V048、V049、V052、V053、V055–V088 已执行
--       （work-t300-296 与其 text-work-t300-296-ws 十八行（version_code=ws-raw——V018 立此诗正文
--       走选本页路：维基文库页面 輪臺歌奉送封大夫出師西征，底本 全唐詩；存储十八行=选本 json 九联=
--       选本页拆记取正式面逐字全同（生成断言）；claim-t300-296-text 之 KNOWN 句读式
--       「輪臺城頭夜吹角，……今見功名勝古人。」在册零重开不碰；
--       source-ws-t300-296（V018 立）与 source-zizhi-tongjian-events（V015 立）是既有行——本迁移
--       复用零新建；**本迁移恰新建一枚 source：source-dushi-xiangzhu-03**（《杜詩詳註》卷三——
--       注本源型第一枚，通考面所在——audit 断言本文件恰一枚 poetry_source INSERT、回滚恰删此一枚）；
--       person-tang-cen-shen 挂 PENDING 署名（V018 四首同挂）；判例在册句（V018 句读式、
--       V073 他页 50% notes 串——只对照不重开）。
--
-- 数据源（可复现）：emit_v089.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/輪臺歌奉送封大夫出師西征.txt（<poem> 九联行含**三处内嵌单字式校记**——三行整行域空
--   首引；正式读法=存储面拆记取正式逐字断言；异文读法三式全快照零面断言；{{另|}} 142 页闭域只档扫；
--   页头 header 七行——title=页名=选本題（题名齐整）/author=岑參/notes 行 ↑ 回指 vol199（整行
--   域空首引）；category 三行——七言古詩 11 页/邊塞詩 13 页闭域含本页）；全唐詩快照卷199
--   （锚+转录指针各 qts-wide 恰一——**转录面**：诗体在卷面零面；净句十八针 118 卷全零断言；卷头
--   「| notes    =  '''岑參'''」qts-wide 恰四——岑參四卷簇只登账不引——source-quantangshi-199 未立）
--   +选本 json（第 296 首——題/作者面；九联=存储拆二断言）+V018 存储面重建（十八行=选本 json 九联=
--   页面拆记取正式面逐字断言）+fetch.log（卷199 2011 chars 在册凭证只断言不入引）+通鑑 75 卷
--   （**两通鉴窗口首入册**：tj-217 天寶十三年「甲子，以千里為金吾大將軍，以封常清權北庭都護、伊西
--   節度使。」全快照恰一·域空首引·窗口断言；tj-218 至德元年「公不見高仙芝，封常清乎？」全快照恰
--   一·域空首引·窗口断言）+史部 14 文件负证（「岑參」jts/xts 十一文件全零——**两史零面**；注本
--   面：qss-卷03「九日寄岑參」条注通考句——**快照唯一岑參传记面**·域空首引·同注前段杜甫他诗系年
--   只登不挪）+全唐詩负证（净句十八针全零；「封大夫」恰二十全在岑參卷簇诗题名面——**题面簇**）+
--   既有迁移引文域逐句查重——在册零重开、复用源在册前提全部生成时断言。**系年第六十四次判决**：
--   两通鉴窗口只立该段纪年——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 4 组逐字引用（(claim,source) 主键每对恰一行）+
--   18 background_line（七古十八行 **4/4/5/5**：scene→1-4 city→5-8 world→9-13 person→14-18，
--   绑 text-work-t300-296-ws 的 18 行）+ 恰新建 source 一枚（source-dushi-xiangzhu-03）+
--   不碰 poetry_text_line。
-- 不做：**不新建除 dushi-xiangzhu-03 外的任何 source**（audit 断言恰一枚、回滚恰删此一枚）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「校记写在诗行里、诗体在卷面零面、史部对诗人是注本唯一面」）：
--   * **校记只登记不裁决**：正式读法=存储面是快照现状，拆记取正式断言只证逐字、不裁何读为正；
--     异文读法全快照零面即零面——只登校记里的面；
--   * **转录面只登账不引**：vol199 锚+指针与卷头岑參四卷簇是快照事实，source-quantangshi-199 未立
--     ——不引卷面（诗体在卷面零面——引无可引）；
--   * **「封大夫」题面簇只登记不并读**：qts 恰二十全在岑參卷簇诗题名面；「封常清」在通鑑有面
--     （tj×5）、在 qts 零面——题面簇与传记面两线，不裁决所指、不并读；
--   * **两通鉴窗口只立该段纪年**：天寶十三=封常清授北庭都護伊西節度使、至德一=高仙芝封常清回顾——
--     窗口事件与诗为对照判决非史实因果；本诗不考系年（零铸造不变量）；
--   * **注本通考面只立三件事**（南陽人/天寶三載進士/衛率府兵曹參軍）——注本是本地唯一传记面，
--     单源；同注前段「此當是{{YL|天寶十三載}}九月作」系杜甫他诗系年——他诗条目只登不挪
--     （V081 判例同型）——两处的天寶十三载只是纪年重合，不连读；
--   * **两史零面**：快照无两史传记面即无面——不铸诗人史实背景行之外的面；
--   * 「通鉴无名/净句全零」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第四十五例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014–V018/V020–V027/V032/V033/V035/V039/V042/V047–V049/V052/V053/V055–V088
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 88，不含 89
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-296-%';             -- 空
--   SELECT id FROM poetry_source WHERE id = 'source-dushi-xiangzhu-03'; -- 空（本迁移新建）
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-296','source-zizhi-tongjian-events');
--                                                                        -- 各恰一行（既有）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-296-ws';  -- 恰 18
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-296-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-296';                                  -- 18（4/4/5/5）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-296-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id = 'source-dushi-xiangzhu-03';  -- 1
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-296'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-296';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-296-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V089_rollback.sql（按 id 全枚举删除；source 恰删 source-dushi-xiangzhu-03 一枚——
--   本迁移新建（恰一枚，审计断言）；ws-t300-296/tongjian-events 系 V018/V015 所立——绝不删；
--   work-t300-296 本体与其 text_line 18 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. 新建注本源一枚（source-dushi-xiangzhu-03——通考面所在，注本源型第一枚） ----------')
    src = [{'id': 'source-dushi-xiangzhu-03',
            'title': '《杜詩詳註》卷三（清仇兆鰲注）',
            'author': '仇兆鰲',
            'edition': '欽定四庫全書本（维基文库录入本，页面标注需据扫描版校对；{{YL|}}、'
                       '{{SK notes|}}、{{SK anchor|}} 等录入标记在引文中原样保留）',
            'url': 'https://zh.wikisource.org/wiki/杜詩詳註_(四庫全書本)/卷03',
            'rights_note': '公有领域古籍。卷三是「九日寄岑參」条所在——岑參无史传，快照里他的'
                           '唯一传记面在此条的「通考」注里（南陽人/天寶三載進士/衛率府兵曹參軍）。'
                           'reliability 不代表已核验。',
            'verification_status': 'PENDING', 'source_kind': 'YEAR_BOOK',
            'reliability': 'MEDIUM'}]
    A(guard('poetry_source',
            ['id', 'title', 'author', 'edition', 'url', 'rights_note',
             'verification_status', 'source_kind', 'reliability'],
            src, 'x.id = t.id'))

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
            background_rows(BG, 'work-t300-296',
                            {'bg-296-scene': 'SCENE', 'bg-296-city': 'CITY',
                             'bg-296-world': 'WORLD', 'bg-296-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文 ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（七古十八行 4/4/5/5：scene→1-4 city→5-8 world→9-13 person→14-18） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-296-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(89, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        89, BG, CLAIMS, ['source-dushi-xiangzhu-03'],
        ['-- V089 精确回滚：只删 V089 插入的行（id 全枚举）。source 恰删新建一枚——',
         '-- source-dushi-xiangzhu-03（本迁移所立，恰一枚，审计断言）；ws-t300-296 系 V018 所立、',
         '-- zizhi-tongjian-events 系 V015 所立——绝不删；work-t300-296 本体与其 text_line 18 行',
         '-- 都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V089',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '輪臺城頭夜吹角，……今見功名勝古人。', ['V018']),
        ('本诗选本页源已立(V018 立——再复用前提)', 'source-ws-t300-296', None),
        ('通鑑事件源已立(V015 立——再复用前提)', 'source-zizhi-tongjian-events', None),
        ('本迁移新建源未立前提', 'source-dushi-xiangzhu-03', []),
        ('本迁移 content id 未立前提', 'bg-296-scene', [])):
    _mode = 'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws 校记行一(域空首引)', '上將擁旄西出征，{{另|平明|小胡}}吹笛大軍行。'),
        ('ws 校记行二(域空首引)', '四邊{{另|伐|戍}}鼓雪海湧，三軍大呼陰山動。'),
        ('ws 校记行三(域空首引)', '劒河風急雪片闊，{{另|沙|河}}口石凍馬蹄脫。'),
        ('通鑑 W1 天寶十三封常清授北庭(域空首引)', '甲子，以千里為金吾大將軍，以封常清權北庭都護、伊西節度使。'),
        ('通鑑 W3 至德一高仙芝封常清回顾(域空首引)', '公不見高仙芝，封常清乎？'),
        ('注本 九日寄岑參 条(域空首引)', '{{SK anchor|九日寄岑參}}'),
        ('ws notes 行 ↑ 回指 vol199(域空首引)',
         '| notes    = {{Textquality|75%}} ↑ [[全唐詩/卷199#輪臺歌奉送封大夫出師西征|全唐詩·卷199]]'),
        ('ws header title 行(域空首引)', '| title    = 輪臺歌奉送封大夫出師西征'),
        ('ws 类目七言古詩行(域空首引)', '[[Category:七言古詩]]'),
        ('ws 类目邊塞詩行(域空首引)', '[[Category:邊塞詩]]')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_HDR, WS_CAT, W1, W3, Q3_BIO]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：三处校记行入引；异文读法零入引（引的是正式面=页面带校记原样面）
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-296-scene' and s == 'source-ws-t300-296')
    for tok in ('{{另|平明|小胡}}', '{{另|伐|戍}}', '{{另|沙|河}}', '輪臺城頭夜吹角，',
                '今見功名勝古人。'):
        if tok not in s_ws:
            bad.append(f'SCENE 选本面要素「{tok[:14]}」未入引文（校记入面硬卡）')
    if '輪臺城頭夜吹角，……今見功名勝古人。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样面，句读式不重开')
    # CITY：header+notes ↑ 回指+category 三行入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-296-city' and s == 'source-ws-t300-296')
    for tok in ('| title    = 輪臺歌奉送封大夫出師西征', '| author   = 岑參',
                '| notes    = {{Textquality|75%}} ↑ [[全唐詩/卷199#輪臺歌奉送封大夫出師西征|全唐詩·卷199]]',
                '[[Category:七言古詩]]', '[[Category:邊塞詩]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（转录面回指+类目硬卡）')
    c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-296-city' and s == 'source-ws-t300-296')
    if '不升格' not in c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    # WORLD：两窗口句都入引
    w_tj = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-296-world' and s == 'source-zizhi-tongjian-events')
    for tok in ('以封常清權北庭都護、伊西節度使。', '公不見高仙芝，封常清乎？'):
        if tok not in w_tj:
            bad.append(f'WORLD 通鉴窗口句「{tok[:14]}」未入引文（两窗口首入册硬卡）')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-296-world' and s == 'source-zizhi-tongjian-events')
    if '零铸造' not in w_loc:
        bad.append('WORLD 通鉴 locator 须含「零铸造」声明（系年判决记账）')
    # PERSON：通考面入引；两史零面声明入 locator
    p_q3 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-296-person' and s == 'source-dushi-xiangzhu-03')
    for tok in ('通考岑參南陽人{{YL|天寶三載}}進士解褐為衛率府兵曹參軍', '九日寄岑參'):
        if tok not in p_q3:
            bad.append(f'PERSON 注本通考面缺要素「{tok[:14]}」（快照唯一传记面硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-296-person' and s == 'source-dushi-xiangzhu-03')
    if '两史零面' not in p_loc and '唯一岑參传记面' not in p_loc:
        bad.append('PERSON locator 须含「两史零面/唯一传记面」声明（诚实记账）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '輪臺城頭夜吹角，……今見功名勝古人。',          # V018 本诗句读式
        '死別已吞聲，……無使蛟龍得。', '==夢李白二首==',
        '永王謀亂，兵敗，白坐長流夜郎。', '有詔長流夜郎。會赦，還尋陽',
        '代宗立，以左拾遺召，而白已卒', '田令孜帥神策兵五百奉帝自金光門出',
        '此道昔歸順，……駐馬望千門。', '==因許八奉寄江甯旻上人==',
        '遠送從此別，……寂寞養殘生。', '| notes    = {{Textquality|50%}}{{唐詩三百首}}',
        '==[[野望 (杜甫)|野望]]==', '==[[客至（喜崔明府相過）]]==',
        '戍鼓斷人行，……況乃未休兵。', '| author   = 杜甫', 'header author=杜甫',
        '嚴武鎮成都，奏為節度', '會嚴武節度劍南東、西川，往依焉。',
        '武與甫世舊，待遇甚隆', '近鄉情更怯', '時所在寇奪', '甫家寓鄜',
        '秦時明月漢時關，……不教胡馬度陰山。', '==橫吹曲辭出塞==', '== 橫吹曲辭·出塞 ==',
        '王昌齡者，進士登第，補秘書省，校書郎。', '不護細行，屢見貶斥，卒。',
        '虜遷之陰山。', '李靖破突厥頡利可汗於陰山。', '斥地自陰山北至大漠，露布以聞。',
        '故國三千里，……雙淚落君前。', '===宮詞二首===',
        '秦時明月漢時關，萬里{{另|長征人|征夫尚}}未還。',
        '寂寂花時閉院門，……鸚鵡前頭不敢言。', '===宮詞===',
        '{{Other uses|宮中詞 (張廷瓚)|other=張廷瓚詩}}',
        '名可久，以字行，越州人。'), bad)
    check_shape(BG_LINES, {'bg-296-scene': (1, 2, 3, 4), 'bg-296-city': (5, 6, 7, 8),
                           'bg-296-world': (9, 10, 11, 12, 13),
                           'bg-296-person': (14, 15, 16, 17, 18)}, bad)
    check_bgline_count(sql, 'text-work-t300-296-ws', 18, bad)
    # 恰新建 source 一枚（正反断言；复用源零删除）
    check_sources(sql, rb, ['source-dushi-xiangzhu-03'],
                  ('source-ws-t300-296', 'source-zizhi-tongjian-events'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=4)
    check_no_cast(sql, ('work-t300-296',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '校记入面',                    # SCENE
        '正文第二引第三十七例',        # SCENE
        '转录面',                      # CITY
        '不升格',                      # CITY V048
        '封大夫',                      # WORLD 题面簇
        '两通鉴窗口',                  # WORLD
        '零铸造',                      # WORLD
        '两史零面',                    # PERSON
        '注本通考面唯一面',            # PERSON
        '恰新建 source 一枚',          # PERSON
        'KNOWN 零如实记录第四十五例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 89, bad)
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
        print(f'dry-run: sql {len(sql)} B, rollback {len(rb)} B — 引文 6 切片逐字过审且全部进引文；'
              f'V018 存储十八行=选本 json 九联=选本页拆记取正式面**逐字全同**断言（V018 KNOWN 面'
              f'三面对齐·三处校记行域空首引·异文读法三式全快照零面断言）；**转录面**（vol199 锚+指针'
              f'各 qts-wide 恰一·净句十八针 118 卷全零——诗体在卷面零面·source-quantangshi-199 未立'
              f'ledgered not quoted·卷头岑參四卷簇 qts-wide 恰四只登账不引·notes 行 ↑ 回指整行域空首引'
              f'·题名齐整对照 V088 三面题名分歧）；**两通鉴窗口首入册**（W1 天寶十三封常清授北庭/'
              f'W3 至德一高仙芝封常清回顾——各全快照恰一·域空首引·窗口断言）+**「封大夫」题面簇**'
              f'（qts 恰二十全在岑參卷簇诗题名面·ws 只此页·tj/hist 全零断言——只题面非传记面）；'
              f'**两史零面+注本通考面唯一面**（jts/xts 十一文件全零断言·通考句域空首引·他诗条目只登'
              f'不挪·V018 署名 PENDING 零重开）；负证机器复查五层（净句十八针通鑑/史部/全唐詩全零'
              f'+异文读法三式全零+两史零面逐文件+vol199 转录面各恰一+「封大夫」分布断言+fetch 199 '
              f'在册行断言+类目闭域断言，快照变动即中止）；前提全库查重硬卡五件（V018 句读式域 '
              f'[V018]/ws-t300-296 与 tongjian-events 复用在册/dushi-xiangzhu-03 未立/bg-296-scene '
              f'未立）+十首引句零域断言；SCENE 五要素入引+V018 句读式零入引断言；CITY 五形制件入引'
              f'+不升格声明入 locator；WORLD 两窗口句入引+零铸造声明入 locator；PERSON 通考面二要素'
              f'入引+两史零面声明入 locator；判例只引不重开断言（含 V016/V018/V073/V081–V088 诸句在内）；'
              f'七古十八行 **4/4/5/5** 形制断言（长诗新形制·最近先例 V085）；零 KNOWN 反向断言；'
              f'**恰新建 source 正反断言（INSERT 恰一枚/回滚恰删此一枚）+复用源零删除断言**；'
              f'幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
