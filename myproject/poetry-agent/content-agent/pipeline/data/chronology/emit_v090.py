#!/usr/bin/env python3
"""阶段 D 第 71 首：生成 V090——岑參《寄左省杜拾遺》(work-t300-298, V018 已立) 四层背景。

**无校记账 + 三面逐字一致（V088 同型）**：存储面（V018 八行，version_code=ws-raw）= 选本页
<poem> 四联面 = 选本 json 四联——逐字全同（生成断言）；本页 {{另|}} 恰零断言——无校记即无
校记，不造异文（对照 V089 三处校记入面）。正文第二引第三十八例：V018 句读式
「聯步趨丹陛，……自覺諫書稀。」一引在先零重开硬断言。

**转录面（V089 判例再一枚）**：此诗在《全唐詩》卷面无正文——vol200 只锚「==[[寄左省杜拾遺]]==」
+ 转录指针「{{:寄左省杜拾遺}}」（qts-wide 各恰一断言）；净句八针 118 卷全零断言
（source-quantangshi-200 未立——ledgered not quoted）。卷头面「| notes    =  '''岑參'''」
岑參四卷簇恰四只登账不引。ws 页 notes 行 ↑ 回指 vol200（整行域空首引）。

**受赠人题面簇（V089「封大夫」判例同型）**：「杜拾遺」全快照 qts=2（vol200 锚+指针）/ ws=2
（title 行+notes 行）/ tj=0 / hist=0——受赠人只题面、非传记面；「左省」qts=3（此诗锚+指针+
杜甫《春宿左省》锚）/ ws=3 / tj=hist=0——左省一面两诗（岑參寄诗+杜甫宿省诗）只登记不并读。

**WORLD 两通鉴窗口首入册（拾遗补阙职官面）**：W1 tj-205 長壽元年「補闕連車載，拾遺平斗量；
欋推侍御史，碗脫校書郎。」（时语谚——拾遗补阙授官之滥的面；全快照恰一·域空首引）；W2 tj-203
垂拱二年「命正諫、補闕、拾遺一人掌之，先責識官，乃聽投表疏。」（投匭制——补阙拾遗掌表疏的
职掌面；全快照恰一·域空首引）。「拾遺」tj×62 拆账（职官面+「路不拾遺」成语面×2——只计不引）；
「諫書」tj×1（貞觀十七 孫處約諫書）/hist×1（qss04「昔人目元和賀雨詩為諫書」）——诗行
「自覺諫書稀」与彼两面同串不同面只登记不挪（V088 跨域消歧判例同型）。净句八针通鑑/史部
全零。系年第六十五次判决：两窗口只立该段纪年（垂拱二=投匭制 / 長壽一=時语谚）——零铸造
不变量——不主张本诗作于任何年（窗口是武则天朝拾遗补阙职掌面，与诗的天宝语境不相连）。

**PERSON 两史零面 + 注本岑面只登**：岑參 jts/xts 十一文件全零断言（V089 同账）；注本岑面三枚
——qss-03「{{SK anchor|岑參兄弟皆好}}」（杜甫渼陂诸条下——他诗条目面·域空首引·**入引**）、
qss-04「如岑參和雪後早朝詩用仙郎歌白雪亦然」（只登不引）、qss-05「{{SK anchor|和前}}{{SK
notes|附岑參詩}}」（V025 已册只对照）；V089 通考传记面已册零重开（只对照不再引）。受赠人杜甫
传记面（JTS「杜甫，字子美」域 V016 已册；XTS201「言詩則杜甫」/「====杜甫贊====」域空）——
**寄诗对象的史传面不挪作本诗背景**，只登记（不连读——V086「注面挂杜甫条目只登不挪」判例反向
同型）。**恰零枚新建 source**（V083 同型第二枚——复用三枚：source-ws-t300-298（V018）/
source-zizhi-tongjian-events（V015）/ source-dushi-xiangzhu-03（V089 前一版所立——新建隔一版
即复用））。KNOWN 零如实记录第四十六例（audit 反向断言）。

用法: python3 -I emit_v090.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '寄左省杜拾遺.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V200 = SNAP.qts['vol200.txt']
TJ203 = SNAP.tj['tj-203.txt']
TJ205 = SNAP.tj['tj-205.txt']
Q3 = SNAP.hist['qss-卷03.txt']

# ---------- 切片（唯一锚点，逐字节；页内恰一机器断言在 slice_between） ----------
WS_POEM = slice_between(WS, '<poem>', '</poem>',
                        'ws 选本页 <poem> 四联面存原样（无校记账——三面逐字一致之一面）')
WS_HDR = slice_between(WS, '{{header',
                       '| notes    = {{Textquality|75%}}↑ [[全唐詩/卷200#寄左省杜拾遺|全唐詩·卷200]]',
                       'ws 页头 header 七行（title=寄左省杜拾遺=页名=选本題——题名齐整；author=岑參；'
                       'notes 行 ↑ 回指 vol200 转录面——整行域空首引）')
WS_CAT = slice_between(WS, '[[Category:唐詩]]', '[[Category:千家詩]]',
                       'ws 页尾 category 三行（五言律詩 76 页/千家詩 26 页闭域含本页——整理者动作只档扫不升格）')
W_CHUIGONG = slice_between(TJ203, '命正諫、補闕、拾遺一人掌之，先責識官，乃聽投表疏。',
                           '命正諫、補闕、拾遺一人掌之，先責識官，乃聽投表疏。',
                           '通鑑 tj-203 垂拱二年投匭制句（补阙拾遗掌表疏职掌面——全快照恰一·域空首引）')
W_CHANGSHOU = slice_between(TJ205, '補闕連車載，拾遺平斗量；欋推侍御史，碗脫校書郎。',
                            '補闕連車載，拾遺平斗量；欋推侍御史，碗脫校書郎。',
                            '通鑑 tj-205 長壽元年時语谚句（拾遗补阙授官之滥面——全快照恰一·域空首引）')
Q3_ANCHOR = slice_between(Q3, '{{SK anchor|岑參兄弟皆好}}', '{{SK anchor|岑參兄弟皆好}}',
                          '杜詩詳註卷三「岑參兄弟皆好」锚（杜甫渼陂诸条下——他诗条目面·域空首引）')

# ---------- V018 存储面重建（三面逐字一致断言） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-298-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 8:
    raise SystemExit('V018 t300-298 存储面不是八行——无校记账断言须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[297]
if _sel['title'] != '寄左省杜拾遺' or _sel['author'] != '岑參':
    raise SystemExit('选本 298 题面/作者面变了——题名齐整账须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 8, 2)] != _sel['paragraphs']:
    raise SystemExit('存储拆二 != 选本 json 四联——存储面即选本 json 面断言失效')
if _stored[0] != '聯步趨丹陛，' or _stored[7] != '自覺諫書稀。':
    raise SystemExit('V018 存储首末行变了——存储面账须重估')
if ''.join(l for l in re.search(r'<poem>(.*?)</poem>', WS, re.S).group(1).split('\n') if l) \
        != ''.join(_stored):
    raise SystemExit('ws <poem> 面不再与存储逐字全同——三面逐字一致账须重估')
if WS.count('{{另|') != 0:
    raise SystemExit('本页出现校记——无校记账须重估')

# ---------- 负证机器复查（320/118/75 规模断言在 SNAP） ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
# ① 净句八针 通鑑/史部/全唐詩 全零（转录面核心 + 本诗零史面）
for _c in _stored:
    _net = _c.rstrip('，。？！、')
    if _alltj.count(_net) != 0 or _hist.count(_net) != 0 or _allq.count(_net) != 0:
        raise SystemExit(f'净句「{_net}」在通鑑/史部/全唐詩不再全零——转录面零面账须重估')
# ② 岑參 两史零面（逐文件）
for _f, _t in SNAP.hist.items():
    if _f.startswith('jts') or _f.startswith('xts'):
        if _t.count('岑參') != 0:
            raise SystemExit(f'{_f} 出现「岑參」——两史零面账须重估')
# ③ vol200 转录面各恰一 + 岑參四卷簇恰四
if V200.count('==[[寄左省杜拾遺]]==') != 1 or _allq.count('==[[寄左省杜拾遺]]==') != 1:
    raise SystemExit('vol200 锚不再 qts-wide 恰一——转录面账须重估')
if _allq.count('{{:寄左省杜拾遺}}') != 1:
    raise SystemExit('vol200 转录指针不再 qts-wide 恰一——转录面账须重估')
if _allq.count("| notes    =  '''岑參'''") != 4:
    raise SystemExit('卷头岑參面不再 qts-wide 恰四——岑參四卷簇账须重估')
# ④ 受赠人/左省 题面簇分布
if _allq.count('杜拾遺') != 2 or sum(t.count('杜拾遺') for t in SNAP.ws.values()) != 2 \
        or _alltj.count('杜拾遺') != 0 or _hist.count('杜拾遺') != 0:
    raise SystemExit('「杜拾遺」分布不再 qts2/ws2/tj0/hist0——受赠人题面簇账须重估')
if _allq.count('左省') != 3 or sum(t.count('左省') for t in SNAP.ws.values()) != 3 \
        or _alltj.count('左省') != 0 or _hist.count('左省') != 0:
    raise SystemExit('「左省」分布不再 qts3/ws3/tj0/hist0——左省题面账须重估')
# ⑤ 拾遗拆账（职官面 vs 成语面）+ 諫書跨域消歧各恰
if _alltj.count('路不拾遺') != 2 or _alltj.count('拾遺') != 62:
    raise SystemExit('「路不拾遺」/「拾遺」计数变了——拾遗拆账须重估')
if _alltj.count('諫書') != 1 or _hist.count('諫書') != 1:
    raise SystemExit('「諫書」通鑑/史部不再各恰一——跨域消歧账须重估')
# ⑥ fetch.log 在册凭证 + 类目闭域 + 页名唯一
if SNAP.fetch.count('全唐詩/卷200 -> vol200.txt 6109 chars') != 1:
    raise SystemExit('fetch.log 卷200 在册行变了——底本凭证断言失效')
if [k for k in SNAP.ws if k == PAGE] != [PAGE]:
    raise SystemExit('ws 页名唯一性账须重估')
_wy = [k for k, t in SNAP.ws.items() if '[[Category:五言律詩]]' in t]
_qj = [k for k, t in SNAP.ws.items() if '[[Category:千家詩]]' in t]
if len(_wy) != 76 or PAGE not in _wy or len(_qj) != 26 or PAGE not in _qj:
    raise SystemExit(f'五言律詩/千家詩 闭域不再 76/26 或本页跌出（{len(_wy)}/{len(_qj)}）——类目账须重估')

# ---------- 通鉴窗口断言 ----------
window(TJ203, W_CHUIGONG, '垂拱二年')
window(TJ205, W_CHANGSHOU, '長壽元年')

# ---------- 四层背景正文 ----------
BG = {
    'bg-298-scene': (
        '**无校记账+三面逐字一致（V088 同型）**：存储面（V018 八行，version_code=ws-raw）作'
        '「聯步趨丹陛，……自覺諫書稀。」；选本页 <poem> 四联面与存储**逐字全同**、选本 json 四联'
        '又与存储拆联全同（生成断言——V018「正文与页面逐字一致」之 KNOWN 在册零重开）；本页'
        '{{另|}} **恰零**断言——无校记即无校记，不造异文，只登记（对照 V089 三处校记入面——'
        '同册两制）。**只登记不裁决**。**正文第二引第三十八例**：V018 句读式一引在先零重开硬断言。',
    ),
    'bg-298-city': (
        '**转录面（V089 判例再一枚）**：此诗在《全唐詩》卷面**无正文**——vol200 只一枚锚「==[[寄'
        '左省杜拾遺]]==」+ 转录指针「{{:寄左省杜拾遺}}」（qts-wide 各恰一断言）；净句八针 118 卷'
        '**全零**断言——诗体在卷快照无面，转录指针面是卷面唯一面（**source-quantangshi-200 未立'
        '——ledgered not quoted**）。卷头面「| notes    =  \'\'\'岑參\'\'\'」岑參四卷簇恰四只登账不引。'
        'ws 页 notes 行「↑ [[全唐詩/卷200#寄左省杜拾遺|全唐詩·卷200]]」↑ 回指即转录面所在卷（整行'
        '域空首引——回指对象不引）。**受赠人题面簇（V089「封大夫」判例同型）**：「杜拾遺」全快照'
        'qts=2（vol200 锚+指针）/ws=2（title 行+notes 行）/tj=0/hist=0——受赠人只题面、非传记面；'
        '「左省」qts=3（此诗锚+指针+杜甫《春宿左省》锚）/ws=3/tj=hist=0——**左省一面两诗**（岑參'
        '寄诗+杜甫宿省诗）只登记不并读。category 三行（五言律詩 76 页/千家詩 26 页闭域含本页）系'
        '整理者动作：非史料声明、不升格（V048）。',
    ),
    'bg-298-world': (
        '**两通鉴窗口首入册（拾遗补阙职官面）**：W2 tj-203 垂拱二年「命正諫、補闕、拾遺一人掌之，'
        '先責識官，乃聽投表疏。」——投匭制，补阙拾遗掌表疏的**职掌面**（全快照恰一·域空首引·窗口'
        '断言）；W1 tj-205 長壽元年「補闕連車載，拾遺平斗量；欋推侍御史，碗脫校書郎。」——時语谚，'
        '拾遗补阙授官之滥的面（全快照恰一·域空首引·窗口断言）。**「拾遺」tj×62 拆账**：职官面+'
        '「路不拾遺」成语面恰二——只计不引。**「諫書」跨域消歧（V088 判例同型）**：诗行「自覺諫'
        '書稀」与通鑑「諫書」（貞觀十七 孫處約諫書面）、史部「諫書」（qss04「昔人目元和賀雨詩為'
        '諫書」面）**同串不同面**——各恰一断言；只登记不挪。净句八针通鑑/史部全零。**系年第六十'
        '五次判决**：两窗口只立该段纪年（垂拱二=投匭制 / 長壽一=時语谚——皆武则天朝拾遗补阙制度'
        '面，与本诗语境不相连）——**零铸造不变量**——不主张本诗作于任何年；窗口职掌面与诗为对照'
        '判决非史实因果。',
    ),
    'bg-298-person': (
        '**两史零面+注本岑面只登（V089 同账）**：岑參于旧史/新史文苑传皆零面——快照「岑參」jts/'
        'xts 十一文件**全零**断言；注本岑面三枚：qss-03「{{SK anchor|岑參兄弟皆好}}」（杜甫渼陂'
        '诸条下——**他诗条目面**·域空首引·入引）、qss-04「如岑參和雪後早朝詩用仙郎歌白雪亦然」'
        '（只登不引）、qss-05「{{SK anchor|和前}}{{SK notes|附岑參詩}}」（V025 已册只对照）；'
        '**V089 通考传记面已册零重开**（只对照不再引——audit 判例清单）。**受赠人面只登记不挪**：'
        '杜甫史传面（JTS「杜甫，字子美」域 V016 已册；XTS201「言詩則杜甫」「====杜甫贊====」域空'
        '只登不引）——寄诗对象的史传面不挪作本诗背景（不连读——V086「注面挂杜甫条目只登不挪」判例'
        '反向同型）。V018 署名 claim 挂 PENDING 零重开。**恰零枚新建 source（V083 同型第二枚）**——'
        '复用三枚：source-ws-t300-298（V018 立）/source-zizhi-tongjian-events（V015 立）/source-'
        'dushi-xiangzhu-03（**V089 前一版所立——新建隔一版即复用**）；audit 断言本文件零 source '
        'INSERT、回滚零 source 删除。**KNOWN 零如实记录第四十六例**（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-298-scene': (1, 2), 'bg-298-city': (3, 4),
            'bg-298-world': (5, 6), 'bg-298-person': (7, 8)}
BG_AUDIENCE = {'bg-298-scene': 'PRIMARY', 'bg-298-city': 'JUNIOR',
               'bg-298-world': 'SENIOR', 'bg-298-person': 'JUNIOR'}
BG_TITLES = {
    'bg-298-scene': '眼前：无校记与三面逐字',
    'bg-298-city': '这座城：转录面与受赠人题面',
    'bg-298-world': '这个天下：拾遗补阙两通鉴窗口',
    'bg-298-person': '这个人：两史零面与注本岑面',
}
CLAIMS = {
    'claim-bg-298-scene': ('FACT', 'LIKELY',
        '无校记账+三面逐字一致入引：选本页 <poem> 四联面存原样（本页 {{另|}} 恰零断言）；存储面'
        '（V018 八行）=选本 json 四联=页面逐字全同断言（生成段）；净句八针通鑑/史部/全唐詩全零；'
        '正文第二引第三十八例零重开（V018 句读式不重开断言）'),
    'claim-bg-298-city': ('FACT', 'LIKELY',
        '转录面入引：vol200 锚+转录指针 qts-wide 各恰一断言；净句八针 118 卷全零断言（诗体在卷面'
        '零面——source-quantangshi-200 未立·ledgered not quoted）；卷头岑參四卷簇恰四只登账不引；'
        'ws 页头 header 七行+notes 行 ↑ 回指 vol200（整行域空首引）+category 三行（五言律詩 76 页/'
        '千家詩 26 页闭域含本页——整理者动作不升格 V048）；**受赠人题面簇**「杜拾遺」qts2/ws2/tj0/'
        'hist0+「左省」qts3/ws3/tj0/hist0 断言——只题面非传记面·左省一面两诗只登记不并读'),
    'claim-bg-298-world': ('FACT', 'LIKELY',
        '**两通鉴窗口首入册**：W2 tj-203 垂拱二年投匭制「命正諫、補闕、拾遺一人掌之，先責識官，'
        '乃聽投表疏。」（全快照恰一·域空首引·窗口断言）+ W1 tj-205 長壽元年時语谚「補闕連車載，'
        '拾遺平斗量；欋推侍御史，碗脫校書郎。」（全快照恰一·域空首引·窗口断言）；「拾遺」tj×62 拆账'
        '（职官面+路不拾遺成语面恰二只计不引）；**「諫書」跨域消歧**通鑑/史部各恰一断言——同串不同'
        '面只登记不挪；净句八针通鑑/史部全零；系年第六十五次判决两窗口只立该段纪年（皆武则天朝'
        '制度面与本诗不相连）——零铸造不变量——对照判决非史实因果'),
    'claim-bg-298-person': ('FACT', 'LIKELY',
        '**两史零面+注本岑面只登**：快照「岑參」jts/xts 十一文件全零断言；qss-03「{{SK anchor|岑參'
        '兄弟皆好}}」他诗条目面入引（域空首引）；qss-04 白雪面只登不引；qss-05 附岑參詩面 V025 已册'
        '只对照；V089 通考传记面已册零重开；**受赠人面只登记不挪**（JTS 杜甫传面 V016 已册；XTS201'
        '杜甫赞面域空只登不引——寄诗对象史传面不挪作本诗背景）；V018 署名 PENDING 零重开；**恰零枚'
        '新建 source（V083 同型第二枚）**——复用 ws-t300-298/tongjian-events/dushi-xiangzhu-03'
        '（V089 前一版所立——新建隔一版即复用）——audit 零 INSERT/回滚零 source 删除；KNOWN 零如实'
        '记录第四十六例'),
}
CITATIONS = [
    ('claim-bg-298-scene', 'source-ws-t300-298',
     '选本页 <poem> 四联面存原样（**无校记账**——本页 {{另|}} 恰零断言/三面逐字一致断言在生成段/'
     'V018 句读式零重开不碰；此页源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-298-city', 'source-ws-t300-298',
     '页头 header 七行（title=寄左省杜拾遺=页名=选本題——题名齐整/author=岑參/notes 行 ↑ 回指 vol200 '
     '转录面——整行域空首引·回指对象不引）+category 三行（五言律詩 76 页/千家詩 26 页闭域含本页——'
     '整理者动作：非史料声明、不升格 V048；受赠人题面簇断言在生成段）',
     join(WS_HDR, WS_CAT)),
    ('claim-bg-298-world', 'source-zizhi-tongjian-events',
     '两通鉴窗口首入册：垂拱二年投匭制补阙拾遗掌表疏（tj-203·全快照恰一·域空首引·窗口断言）……'
     '長壽元年時语谚拾遗补阙之滥（tj-205·全快照恰一·域空首引·窗口断言）；拾遗拆账/諫書跨域消歧只'
     '登记不挪；净句八针通鑑/史部全零；零铸造不变量',
     join(W_CHUIGONG, W_CHANGSHOU)),
    ('claim-bg-298-person', 'source-dushi-xiangzhu-03',
     '杜詩詳註卷三「岑參兄弟皆好」锚（杜甫渼陂诸条下——**他诗条目面**·域空首引；通考传记面 V089 '
     '已册零重开只对照；两史零面断言在生成段；本源 V089 前一版所立——复用零新建）',
     Q3_ANCHOR),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 71 首·五律八行 **2/2/2/2**——V021 春宿左省同形制谱系）；'
                 '史实句均有逐字引证；系年第六十五次判决（两通鉴窗口只立该段纪年——垂拱二投匭制/'
                 '長壽一時语谚——皆武则天朝拾遗补阙制度面与本诗语境不相连——零铸造不变量——不主张'
                 '本诗作于任何年）；**恰零枚新建 source（V083 同型第二枚）**——复用三枚（ws-t300-298 '
                 'V018 立/tongjian-events V015 立/dushi-xiangzhu-03 **V089 前一版所立——新建隔一版'
                 '即复用**）；audit 断言零 source INSERT/回滚零 source 删除；**无校记账+三面逐字一致**'
                 '（存储=选本页=json 四联逐字全同·本页 {{另|}} 恰零断言·对照 V089 三处校记入面两制）；'
                 '**转录面**（vol200 锚+指针各恰一·净句八针 118 卷全零——诗体在卷面零面·source-'
                 'quantangshi-200 未立 ledgered not quoted·卷头岑參四卷簇恰四只登账不引·notes 行 ↑ '
                 '回指整行域空首引·题名齐整）；**受赠人题面簇**（「杜拾遺」qts2/ws2/tj0/hist0——只题面'
                 '非传记面·V089 封大夫判例同型；「左省」qts3/ws3/tj0/hist0——一面两诗只登记不并读）；'
                 '**两通鉴窗口首入册**（垂拱二投匭制+長壽一時语谚——各恰一·域空首引·拾遗 tj×62 拆账'
                 '职官面+成语面恰二只计不引）+**「諫書」跨域消歧**（通鑑/史部各恰一·同串不同面只登记'
                 '不挪）；**两史零面+注本岑面只登**（jts/xts 十一文件全零断言·qss-03 兄弟皆好锚他诗'
                 '条目面入引·V089 通考面已册零重开·受赠人杜甫史传面只登记不挪——JTS 面 V016 已册/'
                 'XTS201 赞面域空只登不引·V018 署名 PENDING 零重开）；净句八针通鑑/史部/全唐詩全零；'
                 '正文第二引第三十八例零重开；KNOWN 零如实记录第四十六例（audit 反向断言）；判例关键语'
                 '零入引文。' for k in BG}


DESC_EN = 'Cen Shen\'s "Sent to Du the Reminder-of-the-Left" (work-t300-298) background layers (stage-D poem 71; five-character regulated verse, eight lines, bgline mapping 2/2/2/2 — same lineage as V021). Dating verdict sixty-fifth: the two Tongjian windows establish only their own segments\' chronology (Chuígong 2nd year = the petition-box decree; Chángshòu 1st year = the contemporary jingle) — both武则天-era institutional faces, unconnected to the poem\'s own context — zero minting, no claim about the poem\'s date. NEW SOURCE, exactly ZERO: second zero-new-source migration of the V083 type — three sources reused: source-ws-t300-298 (established by V018), source-zizhi-tongjian-events (V015), source-dushi-xiangzhu-03 (established by V089 — a source established one version ago is reused one version later); audit asserts zero poetry_source INSERT / zero source deletions in rollback. NO-COLLATION FACE + three-face verbatim identity (V088 type): stored face (= selection-json four couplets) = anthology page <poem> face, verbatim (generation-asserted); zero {{另|}} markers on this page (asserted) — contrast V089\'s three inline markers: two regimes side by side in the same ledger. TRANSCLUSION FACE (second instance of the V089 precedent): no body in the Quanshi volume face — vol200 carries only anchor plus {{:…}} pointer (each exactly once qts-wide); the 8 net-sentence needles are zero across all 118 volumes; source-quantangshi-200 NOT established (ledgered not quoted); the volume head marks the Censhen four-volume cluster (exactly four) ledgered only; the page\'s notes line back-references vol200 (domain-empty first citation). ADDRESSEE TITLE-FACE CLUSTER (V089\'s 封大夫 precedent): 杜拾遺 appears exactly 2× in qts (vol200 anchor+pointer) and 2× on this page, zero in Tongjian/histories — the addressee exists only as a title face, never a biographical face; 左省 3× in qts (this poem\'s anchor+pointer + Du Fu\'s 春宿左省 anchor) — one face two poems, ledgered never merged. WORLD, two Tongjian windows first cited: 垂拱 2nd year "命正諫、補闕、拾遺一人掌之，先責識官，乃聽投表疏。" (the petition-box regulation — duty face of the Reminder/Supply-Corrector offices; exactly once snapshot-wide, domain-empty first citation) + 長壽 1st year "補闕連車載，拾遺平斗量；欋推侍御史，碗脫校書郎。" (the contemporary jingle on bloated appointments; exactly once, domain-empty first citation); 拾遺 tj×62 disaggregated (office faces + 2 idiom faces 路不拾遺, counted not cited); 諫書 cross-domain disambiguation (Tongjian 貞觀17 face + commentary face, each exactly once — same string, different faces, ledgered never relocated). PERSON: zero face in the two histories (11 files asserted zero) + commentary faces ledgered only: qss-03 anchor 岑參兄弟皆好 (under Du Fu\'s entries — other-poem entry face, domain-empty first citation, cited); qss-04 白雪 remark (ledgered not quoted); qss-05 附岑參詩 (already in V025); V089\'s 通考 biographical face already cited — zero reopen, contrast only; the addressee Du Fu\'s historical biographies (JTS face already in V016; XTS201 eulogy face domain-empty, ledgered not quoted) are NOT relocated as this poem\'s background — no merging. KNOWN zero honestly recorded (forty-sixth instance); body use-ceiling thirty-eighth instance.'


def build():
    L = []
    A = L.append
    A("""-- V090：岑參《寄左省杜拾遺》(work-t300-298) 四层背景（阶段 D 第 71 首·受赠人题面簇与拾遗补阙两窗口）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014、V015、V016、V017、V018、V020–V027、V032、V033、V035、V039、
--       V042、V047、V048、V049、V052、V053、V055–V089 已执行
--       （work-t300-298 与其 text-work-t300-298-ws 八行（version_code=ws-raw——V018 立此诗正文
--       走选本页路：维基文库页面 寄左省杜拾遺，底本 全唐詩；存储八行=选本 json 四联=选本页四联面
--       逐字全同（生成断言——**三面逐字一致·无校记**）；claim-t300-298-text 之 KNOWN 句读式
--       「聯步趨丹陛，……自覺諫書稀。」在册零重开不碰；
--       source-ws-t300-298（V018 立）、source-zizhi-tongjian-events（V015 立）、
--       source-dushi-xiangzhu-03（V089 立——**新建隔一版即复用**）都是既有行——
--       **本迁移恰零枚新建 source（V083 同型第二枚）**——audit 断言本文件零 poetry_source INSERT、
--       回滚零 source 删除；
--       person-tang-cen-shen 挂 PENDING 署名（V018 四首同挂）；判例在册句（V018 句读式、V025 附岑參詩、
--       V089 通考面——只对照不重开）。
--
-- 数据源（可复现）：emit_v090.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/寄左省杜拾遺.txt（<poem> 四联面与存储/json 逐字全同；**本页 {{另|}} 恰零**——无校记账；
--   页头 header 七行——title=页名=选本題（题名齐整）/author=岑參/notes 行 ↑ 回指 vol200（整行
--   域空首引）；category 三行——五言律詩 76 页/千家詩 26 页闭域含本页）；全唐詩快照卷200（锚+
--   转录指针各 qts-wide 恰一——**转录面**：诗体在卷面零面；净句八针 118 卷全零断言；卷头
--   「| notes    =  '''岑參'''」qts-wide 恰四——岑參四卷簇只登账不引——source-quantangshi-200 未立）
--   +选本 json（第 298 首——題/作者面；四联=存储拆联断言）+V018 存储面重建（八行=选本 json 四联=
--   页面逐字断言）+fetch.log（卷200 6109 chars 在册凭证只断言不入引）+通鑑 75 卷（**两通鉴窗口
--   首入册**：tj-203 垂拱二年「命正諫、補闕、拾遺一人掌之，先責識官，乃聽投表疏。」全快照恰一·
--   域空首引·窗口断言；tj-205 長壽元年「補闕連車載，拾遺平斗量；欋推侍御史，碗脫校書郎。」全快照
--   恰一·域空首引·窗口断言；「拾遺」tj×62 拆账——职官面+「路不拾遺」成语面恰二只计不引）+史部
--   14 文件负证（「岑參」jts/xts 十一文件全零——**两史零面**；「諫書」通鑑/史部各恰一——跨域消歧；
--   注本面：qss-03「{{SK anchor|岑參兄弟皆好}}」他诗条目面入引·qss-04 白雪面只登不引）+全唐詩
--   负证（净句八针全零；「杜拾遺」qts2/ws2/tj0/hist0+「左省」qts3/ws3/tj0/hist0——**受赠人题面
--   簇**）+既有迁移引文域逐句查重——在册零重开、复用源在册前提全部生成时断言。**系年第六十五次
--   判决**：两通鉴窗口只立该段纪年（皆武则天朝拾遗补阙制度面，与本诗语境不相连）——零铸造不变量
--   ——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 4 组逐字引用（(claim,source) 主键每对恰一行）+
--   8 background_line（五律八行 **2/2/2/2**：scene→1-2 city→3-4 world→5-6 person→7-8，
--   绑 text-work-t300-298-ws 的 8 行）+ 恰零枚新建 source（复用三枚）+ 不碰 poetry_text_line。
-- 不做：**不新建任何 source**（audit 断言零枚、回滚零 source 删除）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「正文无校记但诗体在卷面零面、受赠人只题面、拾遗补阙面全是制度面」）：
--   * **无校记即无校记**：不造异文；三面逐字全同是快照现状，只断言不解释；对照 V089 三处校记
--     入面——同册两制；
--   * **转录面只登账不引**：vol200 锚+指针与卷头岑參四卷簇是快照事实，source-quantangshi-200
--     未立——不引卷面（诗体在卷面零面——引无可引）；
--   * **受赠人题面簇只登记不并读**：「杜拾遺」只在题名面；受赠人的史传面（杜甫两史传）不挪作
--     本诗背景——寄诗对象与诗不互证（V086 判例反向同型）；「左省」一面两诗（岑參寄诗/杜甫宿省诗）
--     只登记不并读；
--   * **两通鉴窗口只立该段纪年**：垂拱二投匭制/長壽一時语谚皆是武则天朝拾遗补阙制度面——与本诗
--     语境不相连（本诗不考系年——零铸造不变量）；窗口职掌面与诗为对照判决非史实因果；
--   * **「諫書」跨域消歧只登记不挪**：通鑑貞觀十七面/注面与本诗同串不同面，各恰一断言；
--   * **两史零面**：快照无两史岑參传记面即无面——不铸诗人史实背景行之外的面；注本岑面皆他诗
--     条目面（渼陂条/和前条）——只登不挪为本诗传记；V089 通考面已册零重开只对照；
--   * 「通鉴无名/净句全零」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第四十六例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014–V018/V020–V027/V032/V033/V035/V039/V042/V047–V049/V052/V053/V055–V089
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 89，不含 90
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-298-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-298','source-zizhi-tongjian-events',
--                                             'source-dushi-xiangzhu-03');  -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-298-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-298-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-298';                                  -- 8（2/2/2/2）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-298-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id LIKE 'source-dushi-xiangzhu-03';  -- 恰 1（V089 立——未增）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-298'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-298';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-298-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V090_rollback.sql（按 id 全枚举删除；**零 source 删除**——本迁移零新建；
--   ws-t300-298/tongjian-events/dushi-xiangzhu-03 系 V018/V015/V089 所立——绝不删；
--   work-t300-298 本体与其 text_line 8 行都是 V018 的行，绝不删）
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
            background_rows(BG, 'work-t300-298',
                            {'bg-298-scene': 'SCENE', 'bg-298-city': 'CITY',
                             'bg-298-world': 'WORLD', 'bg-298-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文 ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（五律八行 2/2/2/2：scene→1-2 city→3-4 world→5-6 person→7-8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-298-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(90, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        90, BG, CLAIMS, [],
        ['-- V090 精确回滚：只删 V090 插入的行（id 全枚举）。**零 source 删除**——本迁移恰零枚',
         '-- 新建（V083 同型第二枚）；ws-t300-298 系 V018 所立、zizhi-tongjian-events 系 V015',
         '-- 所立、dushi-xiangzhu-03 系 V089 所立——绝不删；work-t300-298 本体与其 text_line 8 行',
         '-- 都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V090',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '聯步趨丹陛，……自覺諫書稀。', ['V018']),
        ('本诗选本页源已立(V018 立——再复用前提)', 'source-ws-t300-298', None),
        ('通鑑事件源已立(V015 立——再复用前提)', 'source-zizhi-tongjian-events', None),
        ('注本卷三源已立(V089 立——新建隔一版即复用前提)', 'source-dushi-xiangzhu-03', None),
        ('本迁移 content id 未立前提', 'bg-298-scene', [])):
    _mode = 'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 四联面存原样(域空首引)', WS_POEM),
        ('ws notes 行 ↑ 回指 vol200(域空首引)',
         '| notes    = {{Textquality|75%}}↑ [[全唐詩/卷200#寄左省杜拾遺|全唐詩·卷200]]'),
        ('ws header title 行(域空首引)', '| title    = 寄左省杜拾遺'),
        ('ws 类目三行(域空首引——单行 V052/V053 已册只引三行整块)',
         '[[Category:唐詩]]\n[[Category:五言律詩]]\n[[Category:千家詩]]'),
        ('通鑑 垂拱二投匭制句(域空首引)', '命正諫、補闕、拾遺一人掌之，先責識官，乃聽投表疏。'),
        ('通鑑 長壽一時语谚句(域空首引)', '補闕連車載，拾遺平斗量；欋推侍御史，碗脫校書郎。'),
        ('注本 岑參兄弟皆好锚(域空首引)', '{{SK anchor|岑參兄弟皆好}}')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_HDR, WS_CAT, W_CHUIGONG, W_CHANGSHOU, Q3_ANCHOR]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：四联面要素入引；无校记断言（引文不含 {{另|}}）
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-298-scene' and s == 'source-ws-t300-298')
    for tok in ('聯步趨丹陛，', '自覺諫書稀。'):
        if tok not in s_ws:
            bad.append(f'SCENE 选本面要素「{tok}」未入引文（三面逐字一致硬卡）')
    if '{{另|' in cited:
        bad.append('引文出现校记标记——无校记账失效')
    if '聯步趨丹陛，……自覺諫書稀。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样面，句读式不重开')
    # CITY：header+notes ↑ 回指+category 三行入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-298-city' and s == 'source-ws-t300-298')
    for tok in ('| title    = 寄左省杜拾遺', '| author   = 岑參',
                '| notes    = {{Textquality|75%}}↑ [[全唐詩/卷200#寄左省杜拾遺|全唐詩·卷200]]',
                '[[Category:五言律詩]]', '[[Category:千家詩]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（转录面回指+类目硬卡）')
    c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-298-city' and s == 'source-ws-t300-298')
    if '不升格' not in c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    # WORLD：两窗口句都入引
    w_tj = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-298-world' and s == 'source-zizhi-tongjian-events')
    for tok in ('補闕連車載，拾遺平斗量', '命正諫、補闕、拾遺一人掌之'):
        if tok not in w_tj:
            bad.append(f'WORLD 通鉴窗口句「{tok[:14]}」未入引文（两窗口首入册硬卡）')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-298-world' and s == 'source-zizhi-tongjian-events')
    if '零铸造' not in w_loc:
        bad.append('WORLD 通鉴 locator 须含「零铸造」声明（系年判决记账）')
    # PERSON：兄弟皆好锚入引；他诗条目面声明入 locator
    p_q3 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-298-person' and s == 'source-dushi-xiangzhu-03')
    for tok in ('{{SK anchor|岑參兄弟皆好}}',):
        if tok not in p_q3:
            bad.append(f'PERSON 注本岑面缺要素「{tok[:14]}」（他诗条目面硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-298-person' and s == 'source-dushi-xiangzhu-03')
    if '他诗条目面' not in p_loc and '两史零面' not in p_loc:
        bad.append('PERSON locator 须含「他诗条目面/两史零面」声明（诚实记账）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '聯步趨丹陛，……自覺諫書稀。',                 # V018 本诗句读式
        '輪臺城頭夜吹角，……今見功名勝古人。',          # V018 296 句读式
        '通考岑參南陽人{{YL|天寶三載}}進士解褐為衛率府兵曹參軍',   # V089 通考面
        '{{SK anchor|九日寄岑參}}',                    # V089 条锚
        '上將擁旄西出征，{{另|平明|小胡}}吹笛大軍行。',  # V089 校记行
        '寂寂花時閉院門，……鸚鵡前頭不敢言。', '===宮詞===',
        '{{Other uses|宮中詞 (張廷瓚)|other=張廷瓚詩}}',
        '名可久，以字行，越州人。',
        '故國三千里，……雙淚落君前。', '===宮詞二首===',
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
        '秦時明月漢時關，萬里{{另|長征人|征夫尚}}未還。'), bad)
    check_shape(BG_LINES, {'bg-298-scene': (1, 2), 'bg-298-city': (3, 4),
                           'bg-298-world': (5, 6), 'bg-298-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-298-ws', 8, bad)
    # 恰零枚新建 source（正反断言；复用源零删除）
    check_sources(sql, rb, [],
                  ('source-ws-t300-298', 'source-zizhi-tongjian-events',
                   'source-dushi-xiangzhu-03'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=4)
    check_no_cast(sql, ('work-t300-298',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '无校记账',                    # SCENE
        '三面逐字一致',                # SCENE
        '正文第二引第三十八例',        # SCENE
        '转录面',                      # CITY
        '不升格',                      # CITY V048
        '杜拾遺',                      # CITY 受赠人题面簇
        '左省一面两诗',                # CITY
        '两通鉴窗口',                  # WORLD
        '零铸造',                      # WORLD
        '拆账',                        # WORLD 拾遗拆账
        '两史零面',                    # PERSON
        '恰零枚新建 source',           # PERSON V083 同型第二枚
        'KNOWN 零如实记录第四十六例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 90, bad)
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
              f'V018 存储八行=选本 json 四联=选本页四联面**三面逐字一致**断言（V018 KNOWN 面三面对齐·'
              f'本页 {{{{另|}}}} 恰零断言——无校记账·对照 V089 三处校记入面两制）；**转录面**（vol200 锚+指针'
              f'各 qts-wide 恰一·净句八针 118 卷全零——诗体在卷面零面·source-quantangshi-200 未立 '
              f'ledgered not quoted·卷头岑參四卷簇恰四只登账不引·notes 行 ↑ 回指整行域空首引·题名齐整）；'
              f'**受赠人题面簇**（「杜拾遺」qts2/ws2/tj0/hist0·「左省」qts3/ws3/tj0/hist0 断言——只题面'
              f'非传记面·左省一面两诗只登记不并读·V089 封大夫判例同型）；**两通鉴窗口首入册**（垂拱二'
              f'投匭制/長壽一時语谚——各全快照恰一·域空首引·窗口断言）+「拾遺」tj×62 拆账（职官面+成语'
              f'面恰二只计不引）+**「諫書」跨域消歧**（通鑑/史部各恰一断言·同串不同面只登记不挪）；'
              f'**两史零面+注本岑面只登**（jts/xts 十一文件全零断言·qss-03 兄弟皆好锚他诗条目面入引·'
              f'V089 通考面已册零重开只对照·受赠人杜甫史传面只登记不挪——JTS 面 V016 已册/XTS201 赞面'
              f'域空只登不引）；负证机器复查七层（净句八针通鑑/史部/全唐詩全零+两史零面逐文件+vol200 '
              f'转录面各恰一+岑參四卷簇恰四+杜拾遺/左省分布断言+拾遗拆账与諫書各恰断言+fetch 200 在册'
              f'行断言+类目闭域 76/26 断言，快照变动即中止）；前提全库查重硬卡五件（V018 句读式域 '
              f'[V018]/ws-t300-298 与 tongjian-events 与 dushi-xiangzhu-03 复用在册（**新建隔一版即'
              f'复用**）/bg-298-scene 未立）+七首引句零域断言；SCENE 要素入引+无校记断言+V018 句读式'
              f'零入引断言；CITY 五形制件入引+不升格声明入 locator；WORLD 两窗口句入引+零铸造声明入 '
              f'locator；PERSON 锚入引+他诗条目面声明入 locator；判例只引不重开断言（含 V018/V025/V073/'
              f'V081–V089 诸句在内）；五律八行 **2/2/2/2** 形制断言（V021 春宿左省同形制谱系）；零 KNOWN '
              f'反向断言；**恰零枚新建 source 正反断言（INSERT 零枚/回滚零 source 删除）+复用三枚零删除'
              f'断言（V083 同型第二枚）**；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
