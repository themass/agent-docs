#!/usr/bin/env python3
"""阶段 D 第 79 首：生成 V098——鄭畋《馬嵬坡》(work-t300-041, V018 已立·卷面路) 四层背景。

**三面异读（判例第一枚：页面零校记而正文实读异）**：存储四行=选本 json 两联**逐字全同**（含 [玄] 括记
原样在册）；vol557 卷面剥括记后与存储全同（断言）；选本页正文面第二句「雲雨**難忘**日月新」≠存储/卷面
「雲雨**雖亡**日月新」——页面 {{另|}} **零枚**却正文实读不同（50% 页面未标校记——异读只此页一面：
「雲雨難忘日月新」qts/tj/hist 全零断言；「雲雨雖亡日月新」qts 恰一（vol557）ws/tj/hist 全零断言）。

**恰新建 source-ws-t300-041 一枚（V095 对偶面第二枚）**：此诗 V018 走《全唐詩》卷面路
（source-quantangshi-557·V018 立·复用）——选本页一直无源；本迁移立页源（两面源账成对）。

**两通鉴窗口（马嵬两面）**：W1 tj-218 至德元「丙申，至馬嵬驛」（至馬嵬面）；W2 tj-218 至德元
「丁酉，上將發馬嵬」（發馬嵬面）——各全快照恰一·域空首引。V015 已引旧唐書本紀馬嵬段
「丙辰，次馬嵬驛」只对照不重开（异源同地）。「馬嵬」tj7/hist9/qts21/ws2 拆账；「景陽宮」tj0/hist0
qts3/ws1、「叔寶」tj3（皆秦叔寶——陳叔寶零面）拆账；張祜同名詩 vol511 面**題同詩異**只登拆账。

**PERSON 无传零面+小传面+宰辅面**：「鄭畋」hist **零面**断言（新唐書有传不在快照十四文件——无锚即无锚）；
入引：①vol557 編者小传面「==鄭畋==…字台文。滎陽人。…拒黃巢有功」（qts 域·复用 source-quantangshi-557）；
②tj-254 謁見面「鳳翔節度使鄭畋謁上於道次」（廣明）+加平章面「丙申，加鄭畋同平章事」（中和）——各恰一·
域空首引（复用 source-zizhi-tongjian-events）。「鄭畋」tj22/hist0/qts5/ws1 拆账。KNOWN 零如实记录第五十四例。

用法: python3 -I emit_v098.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '馬嵬坡__鄭畋_.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V557 = SNAP.qts['vol557.txt']
V511 = SNAP.qts['vol511.txt']
TJ218 = SNAP.tj['tj-218.txt']
TJ254 = SNAP.tj['tj-254.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>', '</poem>',
                        'ws 选本页 <poem> 联名面存原样（实读「難忘」+末句「？」原样在面内——页面零校记面）')
WS_HDR = slice_between(WS, '{{header', '| notes    ={{Textquality|50%}} {{唐詩三百首}}',
                       'ws 页头（title/author 域空首引；notes 行 {{Textquality|50%}}+三百首内嵌标记——'
                       '50% 92 页闭域/notes 内嵌 11 页闭域）')
WS_CAT = slice_between(WS, '[[Category:唐詩]]', '[[Category:怀古詩]]'.replace('怀', '懷'),
                       'ws 页尾 category 三行（三行块 5 页闭域/七言絕句 42 页闭域/懷古詩 10 页闭域——'
                       '整理者动作不升格）')
# 卷面切片从诗行起手（不含标题锚——「===馬嵬坡===」V018 已登，只对照不重开）
V557_POEM = slice_between(V557, '玄宗回馬楊妃死，雲雨雖亡日月新。', '景陽宮井又何人。\n</poem>',
                          '全唐詩 vol557 卷面两行面（存「雖亡」读——剥括记即存储面；V018 路之本）')
V557_BIO = slice_between(V557, '==鄭畋==', '拒黃巢有功，授檢校尚書左僕射。',
                         '全唐詩 vol557 编者小传面（籍第仕履——qts 域·V018 已立源复用）')
W_MW1 = slice_between(TJ218, '丙申，至馬嵬驛', '丙申，至馬嵬驛',
                      '通鑑 tj-218 至德元至馬嵬面（全快照恰一·域空首引）')
W_MW2 = slice_between(TJ218, '丁酉，上將發馬嵬', '丁酉，上將發馬嵬',
                      '通鑑 tj-218 至德元發馬嵬面（全快照恰一·域空首引）')
W_ZT1 = slice_between(TJ254, '鳳翔節度使鄭畋謁上於道次', '鳳翔節度使鄭畋謁上於道次',
                      '通鑑 tj-254 廣明謁見面（全快照恰一·域空首引）')
W_ZT2 = slice_between(TJ254, '丙申，加鄭畋同平章事', '丙申，加鄭畋同平章事',
                      '通鑑 tj-254 中和加平章面（全快照恰一·域空首引）')

# ---------- V018 存储面重建（存储=json 逐字全同含 [玄]；vol557 剥括记=存储；页面实读异） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-041-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 4:
    raise SystemExit('V018 t300-041 存储面不是四行——存储面账须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
if _stored[0] != '[玄]宗回馬楊妃死，':
    raise SystemExit('存储首行 [玄] 括记形变了——括记在册断言须重估')
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[40]
if _sel['title'] != '馬嵬坡' or _sel['author'] != '鄭畋':
    raise SystemExit('选本 41 题面/作者面变了——题面账须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 4, 2)] != _sel['paragraphs']:
    raise SystemExit('存储拆两联 != 选本 json 两联（含括记）——存储面即选本 json 面断言失效')
_net = lambda s: re.sub(r'[，。？！、\s\[\]]', '', s)
_v557_block = V557[V557.find('===馬嵬坡==='):]
_v557_poem = re.search(r'===馬嵬坡===\n<poem>\n(.*?)</poem>', V557, re.S).group(1)
if _net(''.join(_stored)) != _net(_v557_poem):
    raise SystemExit('剥括记后存储面不再与 vol557 卷面全同——剥括记等式断言失效')
if '雲雨雖亡日月新' not in _v557_poem:
    raise SystemExit('vol557 卷面实读变了——卷面读断言须重估')
if WS.count('{{另|') != 0:
    raise SystemExit(f'本页出现 {{另|}}（{WS.count("{{另|")}）——页面零校记断言须重估')
_ws_poem = re.search(r'<poem>(.*?)</poem>', WS, re.S).group(1)
if '雲雨難忘日月新' not in _ws_poem or '雲雨難忘日月新' in ''.join(_stored):
    raise SystemExit('页面实读「難忘」异读面变了——页面零校记而正文实读异断言须重估')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
# ① 两读面拆账：難忘只此页；雖亡只 vol557
if sum(t.count('雲雨難忘日月新') for t in SNAP.ws.values()) != 1 \
        or _allq.count('雲雨難忘日月新') != 0 or _alltj.count('雲雨難忘日月新') != 0 \
        or _hist.count('雲雨難忘日月新') != 0:
    raise SystemExit('页面实读面不再只此一页——异读拆账须重估')
if _allq.count('雲雨雖亡日月新') != 1 or sum(t.count('雲雨雖亡日月新') for t in SNAP.ws.values()) != 0 \
        or _alltj.count('雲雨雖亡日月新') != 0 or _hist.count('雲雨雖亡日月新') != 0:
    raise SystemExit('卷面读面不再只 vol557——正读拆账须重估')
# ② 题同诗异两面在卷（vol557 郑畋/vol511 张祜）——vol557 块各恰一
if _allq.count('===馬嵬坡===') != 2 or V557.count('===馬嵬坡===') != 1 or V511.count('===馬嵬坡===') != 1:
    raise SystemExit('題同詩異面分布变了——同名卷面拆账须重估')
if '荔枝猶到馬嵬坡' not in V511 or '荔枝猶到馬嵬坡' in V557:
    raise SystemExit('vol511 张祜同名诗面变了——只登拆账须重估')
# ③ 通鉴窗口面各恰一 + 簇拆账
for _z in ('丙申，至馬嵬驛', '丁酉，上將發馬嵬', '鳳翔節度使鄭畋謁上於道次', '丙申，加鄭畋同平章事'):
    if _alltj.count(_z) != 1:
        raise SystemExit(f'通鑑窗口面「{_z[:10]}…」计数变了——窗口拆账须重估')
if _alltj.count('馬嵬') != 7 or _hist.count('馬嵬') != 9 or _allq.count('馬嵬') != 21 \
        or sum(t.count('馬嵬') for t in SNAP.ws.values()) != 2:
    raise SystemExit('「馬嵬」面簇分布变了——县面拆账须重估')
if _alltj.count('景陽宮') != 0 or _hist.count('景陽宮') != 0 or _allq.count('景陽宮') != 3 \
        or sum(t.count('景陽宮') for t in SNAP.ws.values()) != 1:
    raise SystemExit('「景陽宮」面簇分布变了——井面拆账须重估')
if _alltj.count('叔寶') != 3 or _alltj.count('陳叔寶') != 0:
    raise SystemExit('「叔寶」拆账变了（三面皆秦叔寶断言）——只登拆账须重估')
# ④ 郑畋面簇 + hist 无面
if _alltj.count('鄭畋') != 22 or _hist.count('鄭畋') != 0 \
        or _allq.count('鄭畋') != 5 or sum(t.count('鄭畋') for t in SNAP.ws.values()) != 1:
    raise SystemExit('「鄭畋」面簇分布变了——人面拆账须重估（hist 零面断言）')
if V557.count('==鄭畋==') != 1 or _hist.count('=鄭畋=') != 0:
    raise SystemExit('小传锚/本传零锚断言变了——PERSON 账须重估')
# ⑤ V015 旧唐书本纪马嵬段在册（只对照前提）
V015 = (POETRY_SQL_DIR / 'V015__tang_events_foundation.sql').read_text(encoding='utf-8')
if '丙辰，次馬嵬驛' not in V015:
    raise SystemExit('V015 本纪马嵬段不在册——异源只对照账须重估')
# ⑥ fetch.log vol557 在册凭证 + ws 形制闭域 + 页名唯一
if SNAP.fetch.count('全唐詩/卷557 -> vol557.txt 4405 chars') != 1:
    raise SystemExit('fetch.log 卷557 在册行变了——底本凭证断言失效')
if [k for k in SNAP.ws if k == PAGE] != [PAGE]:
    raise SystemExit('ws 页名唯一性账须重估')
_blk3 = sum(1 for t in SNAP.ws.values() if '[[Category:唐詩]]\n[[Category:七言絕句]]\n[[Category:懷古詩]]' in t)
_q7j = sum(1 for t in SNAP.ws.values() if '[[Category:七言絕句]]' in t)
_hg = sum(1 for t in SNAP.ws.values() if '[[Category:懷古詩]]' in t)
_t50 = sum(1 for t in SNAP.ws.values() if 'Textquality|50%' in t)
_sb = sum(1 for t in SNAP.ws.values() if '{{唐詩三百首}}' in t)
if _blk3 != 5 or _q7j != 42 or _hg != 10 or _t50 != 92 or _sb != 268:
    raise SystemExit(f'ws 形制/类目闭域账变了（三行块 {_blk3}/七绝 {_q7j}/怀古 {_hg}/50% {_t50}/三百首 {_sb}）')

# ---------- 通鉴窗口断言 ----------
window(TJ218, W_MW1, '至德元')
window(TJ218, W_MW2, '至德元')
window(TJ254, W_ZT1, '廣明')
window(TJ254, W_ZT2, '中和')

# ---------- 四层背景正文 ----------
BG = {
    'bg-041-scene': (
        '**三面异读（判例第一枚：页面零校记而正文实读异）**：页面 {{另|}} **零枚**断言——但页面正文'
        '「雲雨**難忘**日月新」与存储/vol557 卷面「雲雨**雖亡**日月新」**实读不同**（50% 页面未标校记——'
        '异读照登不裁决）；拆账：页面读面「雲雨難忘日月新」qts/tj/hist 全零断言（只此页），正读「雲雨'
        '雖亡日月新」qts 恰一（只 vol557）/ws/tj/hist 全零断言。存储四行=选本 json 两联**逐字全同**断言'
        '（含首行 [玄] 括记原样在册——V018 括记只此诗与「直[上]三十里」两例）；vol557 卷面**剥括记后**与'
        '存储全同断言。**正文第二引第四十六例**：V018 括记句读式「[玄]宗回馬楊妃死，……景陽宮井又何人。」'
        '一引在先零重开硬断言——本迁移引存原样两面（页面面+卷面面），括记句读式不再入引。',
    ),
    'bg-041-city': (
        '**恰新建 source-ws-t300-041 一枚（V095 对偶面第二枚）**：此诗 V018 走《全唐詩》卷面路——'
        'source-quantangshi-557（V018 立）复用断言、选本页此前无源——本迁移立页源（audit 断言恰一枚 '
        'source INSERT、回滚恰删此一枚）；两面源账自此成对。**題同詩異只登拆账**：「===馬嵬坡===」锚'
        'qts-wide 恰二断言（vol557 鄭畋/vol511 張祜「荔枝猶到馬嵬坡」——同名异诗只登不引）。页头无 '
        'times/edition 行断言；notes 行 {{Textquality|50%}}+三百首**内嵌**标记（50% 92 页闭域/notes 行'
        '内嵌面断言）；category 三行（三行块 5 页闭域/七言絕句 42 页闭域/懷古詩 10 页闭域断言——整理者'
        '动作不升格 V048）。「馬嵬」qts21（两同名卷面+它面）拆账。',
    ),
    'bg-041-world': (
        '**两通鉴窗口（马嵬两面）**：W1 tj-218 至德元「丙申，至馬嵬驛」（至馬嵬面——全快照恰一·域空首引·'
        '窗口断言）；W2 tj-218 至德元「丁酉，上將發馬嵬」（發馬嵬面——全快照恰一·域空首引·窗口断言）。'
        'V015 已引旧唐書本紀馬嵬段「丙辰，次馬嵬驛」**异源同地只对照不重开**断言。「馬嵬」tj7/hist9/'
        'qts21/ws2 拆账断言；「景陽宮」tj0/hist0/qts3/ws1 拆账断言（本诗第四句之典——景陽宮井在通鑑史部'
        '零面）；「叔寶」tj3 皆秦叔寶断言（陳叔寶零面——本诗所喻之亡國面在通鑑不存）。**系年第七十三次'
        '判决**：两窗口只立该段纪年（天寶十五變至德元——该行幸之地的两段时刻）——**零铸造不变量**——不'
        '主张本诗作于任何年（咏史之作不论）。',
    ),
    'bg-041-person': (
        '**无传零面+小传面+宰辅面**：「鄭畋」史部十四文件**零面**断言（「=鄭畋=」锚零——新唐書有传不在'
        '本快照；无锚即无锚）。入引两面：①vol557 **编者小传面**「==鄭畋==…拒黃巢有功，授檢校尚書左僕射。」'
        '（籍第仕履——qts 域整理者汇编面·复用 source-quantangshi-557 断言·域空首引）；②通鑑**宰辅面**'
        '「鳳翔節度使鄭畋謁上於道次」（廣明·全快照恰一）+「丙申，加鄭畋同平章事」（中和·全快照恰一）——'
        '窗口断言。作者其人通鑑有名（tj22）而史部无传面——与 V096 高適（tj5 寄面）/V097 崔顥（锚在面）'
        '成三制。小传面即 qts 编者所辑——非正史本传，只登其说；「鄭畋」tj22/hist0/qts5/ws1 拆账断言。'
        'V018 署名 claim 挂 LIKELY 零重开（卷面锚不含署名断言照 V018）。KNOWN 零如实记录第五十四例'
        '（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-041-scene': (1,), 'bg-041-city': (2,),
            'bg-041-world': (3,), 'bg-041-person': (4,)}
BG_AUDIENCE = {'bg-041-scene': 'PRIMARY', 'bg-041-city': 'JUNIOR',
               'bg-041-world': 'SENIOR', 'bg-041-person': 'JUNIOR'}
BG_TITLES = {
    'bg-041-scene': '眼前：四行与一面未标异读',
    'bg-041-city': '这座城：页源新立与同名卷面',
    'bg-041-world': '这个天下：马嵬两段时刻',
    'bg-041-person': '这个人：有名无传的小传面',
}
CLAIMS = {
    'claim-bg-041-scene': ('FACT', 'LIKELY',
        '三面异读（判例第一枚：页面零校记而正文实读异）：页面 {{另|}} 零枚断言+页面读「雲雨難忘日月新」'
        'qts/tj/hist 全零断言（只此页）、正读「雲雨雖亡日月新」qts 恰一（只 vol557）断言；存储=选本 json '
        '两联逐字全同断言（含 [玄] 括记原样）；vol557 卷面剥括记后与存储全同断言；正文第二引第四十六例'
        '零重开（V018 括记句读式不重开断言）'),
    'claim-bg-041-city': ('FACT', 'LIKELY',
        '恰新建 source-ws-t300-041 一枚（V095 对偶面第二枚）：source-quantangshi-557（V018 立）复用断言+'
        '页源新立断言（audit 恰一 INSERT/回滚恰删一枚）；題同詩異只登拆账（===馬嵬坡=== 锚 qts-wide 恰二'
        '断言·vol511 張祜同名诗只登不引）；页头无 times/edition 行断言；notes 行 50%+三百首内嵌断言'
        '（92 页闭域）；category 三行（5 页/42 页/10 页闭域断言——整理者动作不升格 V048）'),
    'claim-bg-041-world': ('FACT', 'LIKELY',
        '**两通鉴窗口**：W1 tj-218 至德元至馬嵬面+W2 tj-218 至德元發馬嵬面（各全快照恰一·域空首引·窗口'
        '断言）；V015 旧唐書本紀馬嵬段异源同地只对照不重开断言；馬嵬 tj7/hist9/qts21/ws2 拆账+景陽宮 '
        'tj0/hist0/qts3/ws1 拆账+叔寶 tj3 皆秦叔寶（陳叔寶零面）断言；系年第七十三次判决两窗口只立该段'
        '纪年——零铸造不变量'),
    'claim-bg-041-person': ('FACT', 'LIKELY',
        '**无传零面+小传面+宰辅面**：「鄭畋」hist 零面断言（新唐書传不在快照）；vol557 编者小传面入引'
        '（qts 域·复用 quantangshi-557·域空首引）+通鑑謁見面（廣明）+加平章面（中和）入引（各恰一·域空'
        '首引·复用 tongjian-events）；作者通鑑有名而史部无传面——与高適/崔顥成三制断言；鄭畋 tj22/hist0/'
        'qts5/ws1 拆账；V018 署名 LIKELY 零重开；KNOWN 零如实记录第五十四例'),
}
CITATIONS = [
    ('claim-bg-041-scene', 'source-ws-t300-041',
     '选本页 <poem> 联名面存原样（实读「難忘」+末句「？」原样在面内——**页面零校记而正文实读异**判例面'
     '在生成段；V018 括记句读式零重开不碰；此页源本迁移新立——恰一枚新建）',
     WS_POEM),
    ('claim-bg-041-scene', 'source-quantangshi-557',
     'vol557 卷面两行面（正读「雖亡」——剥括记后即存储面断言在生成段；V018 立正文即取此卷面——复用零'
     '新建；括记句读式在册零重开）',
     V557_POEM),
    ('claim-bg-041-city', 'source-ws-t300-041',
     '页头（title/author 行域空首引/notes 行 {{Textquality|50%}}+三百首内嵌标记——50% 92 页闭域断言）'
     '+category 三行（三行块 5 页/七言絕句 42 页/懷古詩 10 页闭域断言——整理者动作非史料声明、不升格 '
     'V048；題同詩異锚 qts-wide 恰二拆账断言在生成段——只登不引）',
     join(WS_HDR, WS_CAT)),
    ('claim-bg-041-world', 'source-zizhi-tongjian-events',
     '两通鉴窗口：至德元至馬嵬面（tj-218·全快照恰一·域空首引·窗口断言）……至德元發馬嵬面（tj-218·全快照'
     '恰一·域空首引·窗口断言）；V015 本紀馬嵬段异源只对照；馬嵬/景陽宮/叔寶拆账；零铸造不变量',
     join(W_MW1, W_MW2)),
    ('claim-bg-041-person', 'source-quantangshi-557',
     'vol557 编者小传面（==鄭畋== 锚+籍第仕履「拒黃巢有功」——qts 域整理者汇编面非正史本传·域空首引；'
     '本源 V018 已立——复用零新建）',
     V557_BIO),
    ('claim-bg-041-person', 'source-zizhi-tongjian-events',
     '通鑑宰辅面：廣明謁見面（全快照恰一·域空首引·窗口断言）……中和加平章面（全快照恰一·域空首引·窗口'
     '断言）；hist 零面断言（无传零面）在生成段；本源 V015 已立——复用零新建',
     join(W_ZT1, W_ZT2)),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 79 首·七绝四行 **1/1/1/1**——V088/V095 同形制谱系）；史实句均有'
                 '逐字引证；系年第七十三次判决（两通鉴窗口只立该段纪年——至德元至馬嵬/發馬嵬——咏史之作'
                 '零铸造不变量——不主张本诗作于任何年）；**恰新建 source-ws-t300-041 一枚（V095 对偶面第'
                 '二枚）**——此诗 V018 走卷面路（source-quantangshi-557 V018 立复用）页源本迁移新立·audit '
                 '恰一 INSERT/回滚恰删一枚；**三面异读（判例第一枚：页面零校记而正文实读异）**（页面 '
                 '{{另|}} 零枚断言·页面读「雲雨難忘日月新」只此页 qts/tj/hist 全零·正读「雲雨雖亡日月'
                 '新」只 vol557·存储=json 两联逐字全同含 [玄] 括记·vol557 剥括记=存储断言）；**題同詩異'
                 '只登拆账**（===馬嵬坡=== 锚 qts-wide 恰二：vol557 鄭畋/vol511 張祜同名诗只登不引）；'
                 'notes 行 {{Textquality|50%}}+三百首内嵌标记（92 页闭域）·页头无 times/edition 行断言·'
                 'category 三行 5 页/七绝 42 页/懷古 10 页闭域（整理者动作不升格 V048）；**两通鉴窗口**'
                 '（tj-218 至德元「丙申，至馬嵬驛」+「丁酉，上將發馬嵬」——各恰一·域空首引·V015 本紀馬嵬'
                 '段异源只对照不重开·馬嵬 tj7/hist9/qts21/ws2 拆账·景陽宮 tj0/hist0/qts3/ws1 拆账·叔寶 '
                 'tj3 皆秦叔寶（陳叔寶零面））；**无传零面+小传面+宰辅面**（鄭畋 hist 零面断言——新唐書'
                 '传不在快照·vol557 编者小传面入引·通鑑廣明謁見面+中和加平章面入引——作者通鑑有名 tj22'
                 '而史部无传面与高適/崔顥成三制·拆账 tj22/hist0/qts5/ws1·V018 署名 LIKELY 零重开）；正文'
                 '第二引第四十六例零重开；KNOWN 零如实记录第五十四例（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'Zheng Tian\'s "Ma Wei Slope" (work-t300-041) background layers (stage-D poem 79; seven-character quatrain, four lines, bgline mapping 1/1/1/1 — same lineage as V088/V095). Dating verdict seventy-third: the two Tongjian windows establish only their own segments\' chronology (Zhide 1 — arriving at the Mawei post; the next day setting out from it) — a poem of historical reflection, zero minting, no claim about its date. NEW SOURCE, exactly ONE: source-ws-t300-041 established here — the second mirror-image of V095 (V018 established this poem via the Quanshi volume face, source-quantangshi-557 — reused; the anthology page had no source until now). THREE-FACED READING VARIANTS (first instance of a new precedent — the page has ZERO collation markers yet its body text differs from the stored/volume reading): the page reads "雲雨難忘日月新" while stored lines and vol557 read "雲雨雖亡日月新"; the page reading appears once (this page) and zero times in qts/tj/hist; the volume reading once (vol557) only. Stored lines = selection-json couplets byte-identical including the bracketed [玄] in line one (only two bracketed rows exist in V018); vol557, after bracket-stripping, equals the stored face. SAME TITLE, DIFFERENT POEM, LEDGERED: the anchor "===馬嵬坡===" occurs exactly twice qts-wide (Zheng Tian in vol557; Zhang Hu in vol511) — only registered, not quoted. Tongjian windows: arriving at Mawei and departing from it (each exactly once, domain-empty first quotes); V015\'s Old Book annals Mawei passage is a different source, ledgered comparison only. "景陽宮" (the poem\'s allusion) is zero in Tongjian and the histories; all three "叔寶" hits in Tongjian are Qin Shubao, none Chen Shubao. PERSON: Zheng Tian has zero faces in the 14 history files (his New Tang Book biography is outside the snapshot) — but the Tongjian names him 22 times: quoted are the vol557 editor\'s mini-biography face (qts domain) plus two chancellor faces (audience with the emperor at Guangming; adding 同平章事 at Zhonghe) — three person regimes across V096 (Gao Shi, borrowed faces), V097 (Cui Hao, anchor present) and here (name in chronicle, no biography). KNOWN zero honestly recorded (fifty-fourth instance); body use-ceiling forty-sixth instance.'


def build():
    L = []
    A = L.append
    A("""-- V098：鄭畋《馬嵬坡》(work-t300-041) 四层背景（阶段 D 第 79 首·页面零校记实读异与页源新立）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052、V053、V055–V097 已执行
--       （work-t300-041 与其 text-work-t300-041-ws 四行（version_code=ws-raw——V018 立此诗正文走
--       **《全唐詩》卷面路**：source-quantangshi-557（V018 立·锚点「===馬嵬坡===」）；存储四行=选本
--       json 两联逐字全同（含首行 [玄] 括记原样——V018 括记仅两例）；vol557 卷面剥括记后即存储面
--       （生成断言）；claim-t300-153 同类——claim-t300-041-text 之 KNOWN 括记句读式
--       「[玄]宗回馬楊妃死，……景陽宮井又何人。」在册零重开不碰；source-zizhi-tongjian-events
--       （V015 立）既有——复用；**source-ws-t300-041 本迁移恰新建一枚（V095 对偶面第二枚）**——
--       此页此前无源（V018 走卷面路），audit 断言恰一 source INSERT、回滚恰删此枚；
--       person-tang-zheng-tian（V018 挂名 LIKELY——卷面锚不含署名断言照 V018）；判例在册句（V018
--       诸首句读式含本诗括记句读式、V015 本紀馬嵬段「丙辰，次馬嵬驛」、V016 崔顥传首诸面、V024
--       西川不救面、V029 宋之問诸面、V031/V038 名位圈两面、V033 辨面、V090–V097 诸面——只对照不重开）。
--
-- 数据源（可复现）：emit_v098.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/馬嵬坡__鄭畋_.txt（<poem> 联名面存原样·{{另|}} 零枚而正文实读「雲雨難忘日月新」异于
--   存储/卷面「雲雨雖亡日月新」——判例面；末句「？」异形照登；页头无 times/edition 行；notes 行
--   {{Textquality|50%}}+三百首内嵌（92 页闭域）；category 三行——三行块 5 页闭域/七言絕句 42 页闭域/
--   懷古詩 10 页闭域）；全唐詩快照卷557（===馬嵬坡=== 锚+两行卷面（正读「雖亡」）+==鄭畋== 编者小传面
--   「拒黃巢有功」——各面恰一断言）+卷511（張祜同名诗「荔枝猶到馬嵬坡」面——**題同詩異**只登拆账：
--   锚 qts-wide 恰二断言）+选本 json（第 41 首——題/作者/两联含括记断言）+V018 存储面重建（四行含
--   [玄]=json=剥括记卷面断言）+fetch.log（卷557 4405 chars 在册凭证只断言不入引）+通鑑 75 卷
--   （**两通鉴窗口**：tj-218 至德元「丙申，至馬嵬驛」+「丁酉，上將發馬嵬」各全快照恰一·域空首引·
--   窗口断言；**宰辅面**：tj-254 廣明「鳳翔節度使鄭畋謁上於道次」+中和「丙申，加鄭畋同平章事」各恰一·
--   域空首引·窗口断言；馬嵬 tj7/hist9/qts21/ws2 拆账断言；景陽宮 tj0/hist0/qts3/ws1；叔寶 tj3 皆
--   秦叔寶/陳叔寶零面；鄭畋 tj22/hist0/qts5/ws1 拆账断言）+史部 14 文件（**鄭畋零面断言**——新唐書
--   有传不在快照；V015 本紀馬嵬段旧唐書路在册只对照）+全唐詩负证（两读面拆账）+既有迁移引文域逐句
--   查重——在册零重开、复用源在册前提全部生成时断言。**系年第七十三次判决**：两通鉴窗口只立该段纪年
--   （咏史之作）——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 6 组逐字引用（SCENE 双源：页面面+卷面面；PERSON 双源：
--   小传面+宰辅面）+ 4 background_line（七绝四行 **1/1/1/1**：scene→1 city→2 world→3 person→4，
--   绑 text-work-t300-041-ws 的 4 行）+ 恰一枚新建 source（source-ws-t300-041）+ 不碰 poetry_text_line。
-- 不做：**不新建其余 source**（audit 断言恰一枚、回滚恰删此一枚；quantangshi-557/tongjian-events 绝不删）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「页面零校记却实读异、同名卷面异诗、有名无传」）：
--   * **实读异照登不裁决**：页面 50% 未标校记——「難忘/雖亡」两读各照其面登记，不判谁「更对」；
--     存储读=卷面读是 V018 的选择，页面读是页面面——三面账对齐断言；
--   * **同名卷面只登不引**：vol511 張祜《馬嵬坡》是快照事实——非本诗——只拆账；
--   * **类目即类目**：三行块/七绝/怀古闭域是整理者动作——不升格（V048）；
--   * **两通鉴窗口只立该段纪年**：至德元两段时刻——咏史之作与本诗写作年代无一字可系；
--   * **无传零面**：新唐書有郑畋传而不在快照——不假装史部有其人；vol557 小传面是 qts 编者汇编非正史
--     本传——只登其说；宰辅面是通鑑其人事——与本诗（咏马嵬）不并读；
--   * 「通鑑无名面/井典零面」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第五十四例——V018 text claim 的 KNOWN 括记句读式在册零重开不碰，audit 反向
--     断言本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V042/V047–V049/V052/V053/V055–V097
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 97，不含 98
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-041-%';             -- 空
--   SELECT id FROM poetry_source WHERE id='source-ws-t300-041';         -- 空（本枚新建）
--   SELECT id FROM poetry_source WHERE id IN ('source-quantangshi-557','source-zizhi-tongjian-events');
--                                                                        -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-041-ws';  -- 恰 4
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-041-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-041';                                  -- 4（1/1/1/1 绑四行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-041-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id IN ('source-quantangshi-557',
--          'source-ws-t300-041');                                        -- 各恰 1（557 未增——041 新立）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-041'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-041';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-041-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V098_rollback.sql（按 id 全枚举删除；**恰删 source-ws-t300-041 一枚**——本迁移
--   唯一新建；quantangshi-557 系 V018 所立、tongjian-events 系 V015 所立——绝不删；
--   work-t300-041 本体与其 text_line 4 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：恰新建一枚 source-ws-t300-041（V095 对偶面第二枚） ----------')
    NEW_SOURCES = [{
        'id': 'source-ws-t300-041',
        'title': '维基文库《唐詩三百首》页面：馬嵬坡',
        'author': None,
        'edition': '全唐詩',
        'url': 'https://zh.wikisource.org/wiki/' + PAGE,
        'rights_note': '维基文库录入本，公有领域古籍。本行由 emit_v098.py 对 /tmp/src-dl 快照逐字定位。'
                       '此诗 V018 立正文用的是《御定全唐詩》卷557（source-quantangshi-557，version_code '
                       'vol-raw，锚点「===馬嵬坡===」）——三面账：存储面（=选本 json 两联·含 [玄] 括记）与 '
                       'vol557 卷面剥括记后**逐字全同**断言；选本页 <poem> 面是**实读异面**（「雲雨難忘日月'
                       '新」vs 存储「雲雨雖亡日月新」——页面 {{另|}} 零枚未标校记·判例第一枚）。页头 notes '
                       '行 {{Textquality|50%}}+三百首内嵌标记（92 页闭域）、category 三行块（5 页闭域）——'
                       '整理者动作只登记。核验状态保持 PENDING。',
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
            background_rows(BG, 'work-t300-041',
                            {'bg-041-scene': 'SCENE', 'bg-041-city': 'CITY',
                             'bg-041-world': 'WORLD', 'bg-041-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 双源页面面+卷面面；PERSON 双源小传面+宰辅面） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（七绝四行 1/1/1/1：scene→1 city→2 world→3 person→4） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-041-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(98, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        98, BG, CLAIMS, ['source-ws-t300-041'],
        ['-- V098 精确回滚：只删 V098 插入的行（id 全枚举）。**恰删 source-ws-t300-041 一枚**——',
         '-- 本迁移唯一新建（V095 对偶面第二枚）；quantangshi-557 系 V018 所立、zizhi-tongjian-events',
         '-- 系 V015 所立——绝不删；',
         '-- work-t300-041 本体与其 text_line 4 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V098',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 括记句读式一引——零重开前提)', '[玄]宗回馬楊妃死，……景陽宮井又何人。', ['V018']),
        ('本诗卷面源已立(V018 立——复用前提)', 'source-quantangshi-557', None),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None),
        ('卷面锚 V018 已登(只对照前提)', '===馬嵬坡===', ['V018']),
        ('V015 本紀馬嵬段已引(异源只对照前提)', '丙辰，次馬嵬驛', ['V015']),
        ('页源未立前提(本迁移恰新建一枚)', 'source-ws-t300-041', []),
        ('本迁移 content id 未立前提', 'bg-041-scene', [])):
    _mode = 'whole' if (_needle.startswith('source-') or _needle.startswith('bg-') or _needle.startswith('===')) else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 联名面存原样(域空首引——实读异面在面内)', WS_POEM),
        ('ws title 行(域空首引)', '| title    = 馬嵬坡'),
        ('ws author 行(域空首引——鄭畋署名整行既往未入引)', '| author   = 鄭畋'),
        ('ws notes 行 50%+三百首内嵌(域空首引)', '| notes    ={{Textquality|50%}} {{唐詩三百首}}'),
        ('ws 类目三行块(域空首引——只引三行整块)',
         '[[Category:唐詩]]\n[[Category:七言絕句]]\n[[Category:懷古詩]]'),
        ('vol557 卷面两行面(域空首引——V018 括记句读式外首引)', '玄宗回馬楊妃死，雲雨雖亡日月新。'),
        ('vol557 小传锚(域空首引)', '==鄭畋=='),
        ('vol557 小传仕履针(域空首引)', '拒黃巢有功，授檢校尚書左僕射。'),
        ('通鑑 至馬嵬针(域空首引)', '丙申，至馬嵬驛'),
        ('通鑑 發馬嵬针(域空首引)', '丁酉，上將發馬嵬'),
        ('通鑑 謁見针(域空首引)', '鳳翔節度使鄭畋謁上於道次'),
        ('通鑑 加平章针(域空首引)', '丙申，加鄭畋同平章事')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_HDR, WS_CAT, V557_POEM, V557_BIO, W_MW1, W_MW2, W_ZT1, W_ZT2]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：三面异读对齐
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-041-scene' and s == 'source-ws-t300-041')
    s_q = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-041-scene' and s == 'source-quantangshi-557')
    if '雲雨難忘日月新' not in s_ws:
        bad.append('SCENE 页面读面「難忘」未入引文（实读异判例硬卡）')
    if '雲雨雖亡日月新' not in s_q:
        bad.append('SCENE 卷面读面「雖亡」未入引文（卷面正读硬卡）')
    if '雲雨雖亡日月新' in s_ws or '雲雨難忘日月新' in s_q:
        bad.append('SCENE 两读面互串了——页面面/卷面面各引各读')
    if s_ws.count('{{另|') != 0:
        bad.append('SCENE 页面引文出现校记标记——页面零校记断言与引文不一致')
    if '何人？' not in s_ws:
        bad.append('SCENE 页面末句问号异形未入引文（存原样硬卡）')
    if '[玄]宗回馬楊妃死，……景陽宮井又何人。' in cited:
        bad.append('V018 括记句读式引文重开了——本迁移引存原样两面，句读式不重开')
    if '[玄]' in cited:
        bad.append('括记形入引文了——[玄] 只在存储/json 面（引文两面皆无括记）')
    # CITY：header+category 入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-041-city' and s == 'source-ws-t300-041')
    for tok in ('| title    = 馬嵬坡', '| author   = 鄭畋',
                '| notes    ={{Textquality|50%}} {{唐詩三百首}}',
                '[[Category:唐詩]]', '[[Category:七言絕句]]', '[[Category:懷古詩]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（页头+类目硬卡）')
    if '| times' in c_ws or 'edition' in c_ws:
        bad.append('CITY 引文出现 times/edition 行——页头异形制断言与引文不一致')
    c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-041-city' and s == 'source-ws-t300-041')
    if '不升格' not in c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    if '題同詩異' not in c_loc:
        bad.append('CITY 选本 locator 须含「題同詩異」（同名卷面只登记账）')
    # WORLD：两窗口都入引
    w_tj = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-041-world' and s == 'source-zizhi-tongjian-events')
    for tok in ('丙申，至馬嵬驛', '丁酉，上將發馬嵬'):
        if tok not in w_tj:
            bad.append(f'WORLD 通鉴窗口针「{tok[:10]}」未入引文（两窗口入册硬卡）')
    if '丙辰，次馬嵬驛' in cited:
        bad.append('WORLD 重开了 V015 本紀馬嵬段——异源同地只对照不重开')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-041-world' and s == 'source-zizhi-tongjian-events')
    if '零铸造' not in w_loc:
        bad.append('WORLD 通鉴 locator 须含「零铸造」声明（系年判决记账）')
    if '只对照' not in w_loc:
        bad.append('WORLD 通鉴 locator 须含「只对照」声明（V015 异源记账）')
    # PERSON：小传+宰辅入引
    p_q = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-041-person' and s == 'source-quantangshi-557')
    if '==鄭畋==' not in p_q or '拒黃巢有功' not in p_q:
        bad.append('PERSON 小传面要素未入引文（小传硬卡）')
    p_t = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-041-person' and s == 'source-zizhi-tongjian-events')
    for tok in ('鳳翔節度使鄭畋謁上於道次', '丙申，加鄭畋同平章事'):
        if tok not in p_t:
            bad.append(f'PERSON 宰辅面针「{tok[:10]}」未入引文（两面入册硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-041-person' and s == 'source-quantangshi-557')
    if '无传零面' not in p_loc and '非正史本传' not in p_loc:
        bad.append('PERSON qts locator 须含「无传零面/非正史本传」声明（诚实记账）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '[玄]宗回馬楊妃死，……景陽宮井又何人。',      # V018 本诗括记句读式
        '丙辰，次馬嵬驛',                              # V015 本紀馬嵬段
        '岧嶤太華俯咸京，……無如此處學長生。',         # V018 153/V097
        '嗟君此別意何如，……暫時分手莫躊躇。',         # V018 240/V096
        '海上生明月，……還寢夢佳期。',                 # V018/V094
        '煙籠寒水月籠沙，……隔江猶唱後庭花。',         # V018/V095
        '雲開遠見漢陽城，……更堪江上鼓鼙聲。',         # V018 131
        '春城無處不飛花，……輕煙散入五侯家。',         # V018 283
        '故園東望路漫漫，……憑君傳語報平安。',         # V018 300
        '聯步趨丹陛，……自覺諫書稀。',                 # V018 298
        '輪臺城頭夜吹角，……今見功名勝古人。',          # V018 296
        '崔顥者，登進士第。',                          # V016 传首
        '開元、天寳間，文士知名者',                    # V031/V038 名位圈 jts
        '開元、天寶間，同知名者王昌齡、崔顥，皆位不顯。',  # V038 名位圈 xts
        '西川節度使高適不能救，於是劍南西山諸州亦入於吐蕃矣',  # V024 已引
        '乃遊東蜀依高適。旣至而適卒。',                # V096 寄面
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
        '===泊秦淮===',                                # V095 卷面锚（对照）
        '荔枝猶到馬嵬坡',                              # vol511 张祜同名诗只登
        '===馬嵬坡===',                                # V018 卷面锚在册——本迁移只入卷面切片不重开裸锚行
        '故世言「文章李益」以辨-{云}-。',              # V033
        '通考岑參南陽人{{YL|天寶三載}}進士解褐為衛率府兵曹參軍',   # V089
        '{{SK anchor|岑參兄弟皆好}}',                  # V090
        '宋之問詩故園長在目',                          # V091
        '平安火不至，上始懼。',                        # V091
        '可憐故國三千里，虛唱歌詞滿六宮。',           # V087
        '杜甫，字子美', '名可久，以字行，越州人。', '起，呉興人。',
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-041-scene': (1,), 'bg-041-city': (2,),
                           'bg-041-world': (3,), 'bg-041-person': (4,)}, bad)
    check_bgline_count(sql, 'text-work-t300-041-ws', 4, bad)
    # 恰新建一枚 source（正反断言；复用源零删除）
    check_sources(sql, rb, ['source-ws-t300-041'],
                  ('source-quantangshi-557', 'source-zizhi-tongjian-events'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=6)
    check_no_cast(sql, ('work-t300-041',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '页面零校记而正文实读异',      # SCENE 判例第一枚
        '剥括记',                    # SCENE 卷面等式
        '逐字全同',                  # SCENE
        '正文第二引第四十六例',        # SCENE
        '恰新建 source-ws-t300-041 一枚',  # CITY V095 对偶面第二枚
        '題同詩異',                  # CITY 同名卷面
        '不升格',                    # CITY V048
        '两通鉴窗口',                # WORLD
        '只对照',                    # WORLD V015 异源
        '零铸造',                    # WORLD
        '拆账',                      # WORLD 马嵬簇
        '无传零面',                  # PERSON
        '小传面',                    # PERSON qts 编者面
        '宰辅面',                    # PERSON 通鉴面
        '成三制',                    # PERSON V096/V097 对照
        'KNOWN 零如实记录第五十四例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 98, bad)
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
              f'**三面异读（判例第一枚：页面零校记而正文实读异）**（页面 {{{{另|}}}} 零枚断言·页面读'
              f'「雲雨難忘日月新」只此页 qts/tj/hist 全零断言·正读「雲雨雖亡日月新」只 vol557 断言·存储='
              f'json 两联逐字全同含 [玄] 括记断言·vol557 剥括记=存储断言·两读面互串零断言·末句问号异形'
              f'入面断言）；**恰新建 source-ws-t300-041 一枚（V095 对偶面第二枚）**（V018 走卷面路——'
              f'quantangshi-557 复用·页源新立·audit 恰一 INSERT/回滚恰删一枚断言）；**題同詩異只登拆账**'
              f'（===馬嵬坡=== 锚 qts-wide 恰二断言：vol557 鄭畋/vol511 張祜「荔枝猶到馬嵬坡」只登不引'
              f'断言）；**类目三行块 5 页闭域+七绝 42 页+懷古 10 页+Textquality|50% 92 页闭域断言+页头无 '
              f'times/edition 行断言+notes 三百首内嵌断言**（整理者动作不升格 V048）；**两通鉴窗口**'
              f'（至德元「丙申，至馬嵬驛」+「丁酉，上將發馬嵬」——各全快照恰一·域空首引·窗口断言·V015 '
              f'本紀馬嵬段异源同地只对照断言·馬嵬 tj7/hist9/qts21/ws2 拆账断言·景陽宮 tj0/hist0/qts3/ws1·'
              f'叔寶 tj3 皆秦叔寶/陳叔寶零面断言）；**无传零面+小传面+宰辅面**（鄭畋 hist 零面断言·vol557 '
              f'编者小传面「拒黃巢有功」入引·廣明謁見面+中和加平章面入引（各恰一·窗口断言）·作者通鑑有名'
              f'tj22 而史部无传面与高適/崔顥成三制断言·鄭畋 tj22/hist0/qts5/ws1 拆账断言）；负证机器复查'
              f'七层（两读面拆账+同名锚恰二+窗口面各恰一+马嵬/景陽宮/叔寶/鄭畋四簇+小传锚唯一+V015 段在'
              f'册+fetch 557 在册行断言+闭域账 5/42/10/92/268 断言，快照变动即中止）；前提全库查重硬卡七件'
              f'（V018 括记句读式域 [V018]/卷面源在册/通鑑源在册/卷面锚域 [V018]/V015 馬嵬段域 [V015]/'
              f'页源未立/bg-041-scene 未立）+十二首引句零域断言；SCENE 两读面入各自引文+互串零断言+页面'
              f'零校记对齐+括记零入引断言；CITY 六形制件入引+零 times/edition 入引断言+不升格/題同詩異'
              f'声明入 locator；WORLD 两窗口针入引+V015 段零入引断言+零铸造/只对照声明入 locator；PERSON '
              f'小传+两宰辅针入引+无传零面声明入 locator；判例只引不重开断言（含 V018 九首句读式/V015 '
              f'馬嵬段/V016/V024/V029 宋之問面/V031/V033/V038/V087/V090–V097 诸面在内）；七绝四行 **1/1/'
              f'1/1** 形制断言（V088/V095 同形制谱系）；零 KNOWN 反向断言；**恰一枚新建 source 正反断言'
              f'（INSERT 恰一/回滚恰删此枚）+复用二枚零删除断言**；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
