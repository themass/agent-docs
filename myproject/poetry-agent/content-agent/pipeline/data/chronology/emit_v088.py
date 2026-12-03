#!/usr/bin/env python3
"""阶段 D 第 69 首：生成 V088——朱慶餘《宮詞》(work-t300-198, V018 已立) 四层背景。

**三面逐字一致（无校记实例）**：存储面（V018 四行，=选本 json 两联）=卷面（vol514
「===宮詞===」块两行式四句）=选本页（宮中詞.txt <poem> 带标点四行）——逐字全同（生成断言）。
对照 V087 三面异文账（何/河两式+页名承载异文），此诗三面齐整——「校记账」在此诗记**无校记**
（卷面四行上下文无 {{另|}}、ws 页零校记——断言）。只登记不裁决：无校记即无校记，不造异文。

**三面题名分歧第一枚**：选本 json 题「宮詞」/选本页页名+页头 title「宮中詞」（页名宮中詞.txt
——「宮中詞」全 qts **零面**断言，只此页有面）/卷锚「===宮詞===」（qts 恰一）——同诗题名三制
并列。ws 另有宮詞__白居易_ / 宮詞__薛逢_ / 宮詞__玉樓天半起笙歌_ 三页（他诗同题面——同题多诗
两制：卷面按诗人分卷、选本页按题名+诗人页名制）。

**跨诗人同题消歧模板第一枚入引**：页顶「{{Other uses|宮中詞 (張廷瓚)|other=張廷瓚詩}}」指向
张廷瓚同名诗——{{Other uses}} 模板全 ws 320 页恰 18 页闭域含本页（18 页**全数**跨诗人同题
消歧型——断言）；消歧模板系整理者动作，只登记不升格 V048。张廷瓚之「宮中詞」在快照全无面（零面
——只登模板指向，不追指向对象面）断言——只登模板指向，不追清诗面）。

**锚点选择分歧面**：V018 立此诗正文用的是**前诗**《題僊游寺》四行连写作锚（locator 锚语
「===石抱龍堂蘚石乾山遮白日寺門寒長松瀑布饒奇狀曾有僊人駐鶴看===」系转写面——快照零命中
断言——V018 锚点语转写账再一枚），而本诗在卷内自有题锚「===宮詞===」（qts 恰一）——锚点选择
分歧只登记，V018 判定只对照不重开。

**「宮中事」跨域消歧（负证）**：诗行「含情欲說**宮中事**」与通鑑「宮中事」（tj-226 高力士養女
「頗能言宮中事」面）与 XTS「宮中事」（卷168 韋執事「宮中事鹹與參訂」面）**同串不同面**——各恰
一断言；只登记不挪：本诗宮中事=宫人語及宮中事，非彼两面。净句四针通鑑/史部恰零。

PERSON：**两史零面+卷头小传唯一面**——朱慶餘于旧史/新史文苑传皆零面（快照「朱慶餘」hist/tj
全零断言）；传记面只在底本卷头：vol514 卷头「[[Author:朱慶餘|朱慶餘]]，名可久，以字行，越州
人。受知於[[Author:張籍|張籍]]，登寶歷進士第。**詩二卷。**」（域空首引——快照唯一传记面）。
**诗二卷两卷连排面**：vol515 为其第二卷（album header「|author =朱慶餘」**author 字段面** vs
vol514「|noauthor =」+「|notes=朱慶餘」**notes 字段面**——同一诗人两卷卷头两式——只登账不引
source-quantangshi-515 未立——ledgered not quoted）。提携面（受知於張籍）只登不连（张籍关系
与本诗不互证）。V018 署名 claim 挂 PENDING 零重开。

KNOWN 零第四十四例；正文第二引第三十六例；系年第六十三次（零通鑑窗口——无年标题断言；零铸造
不变量）。七绝四句 1/1/1/1 每层一句（V086/V087 同形制）。

用法: python3 -I emit_v088.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '宮中詞.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V514 = SNAP.qts['vol514.txt']
V515 = SNAP.qts['vol515.txt']

# ---------- 切片（唯一锚点，逐字节；页内恰一机器断言在 slice_between） ----------
WS_POEM = slice_between(WS, '寂寂花時閉院門，\n美人相並立瓊軒。\n含情欲說宮中事，\n鸚鵡前頭不敢言。',
                        '寂寂花時閉院門，\n美人相並立瓊軒。\n含情欲說宮中事，\n鸚鵡前頭不敢言。',
                        'ws 选本页 <poem> 带标点四行存原样（三面逐字一致账之一面）')
WS_TOP = slice_between(WS, '{{Other uses|宮中詞 (張廷瓚)|other=張廷瓚詩}}',
                       '| notes    ={{Textquality|50%}}{{唐詩三百首}}',
                       'ws 页顶**跨诗人同题消歧** Other uses 行+header 六行（title=宮中詞——与 json 題「宮詞」分歧面；notes = 后无空格行——域空首引）')
WS_CAT = slice_between(WS, '[[Category:唐詩]]', '[[Category:七言絕句]]',
                       'ws 页尾 category 两行（7言絕句 42 页制只档扫）')
VOL_POEM = slice_between(V514, '寂寂花時閉院門，美人相並立瓊軒。\n含情欲說宮中事，鸚鵡前頭不敢言。',
                         '寂寂花時閉院門，美人相並立瓊軒。\n含情欲說宮中事，鸚鵡前頭不敢言。',
                         '卷514 ===宮詞=== 块四行存原样（**卷锚面**——qts 恰一；与存储/json 逐字全同断言）')
VOL_ANCHOR = slice_between(V514, '===題僊游寺===', '鸚鵡前頭不敢言。',
                           '卷514 前诗《題僊游寺》锚+四行+本诗「===宮詞===」锚+四行连续段（**锚点选择分歧面**——V018 以前诗四行连写作锚语）')
VOL_BIO = slice_between(V514, '==朱慶餘==', '登寶歷進士第。詩二卷。',
                        '卷514 卷头小传面（**快照唯一传记面**——域空首引；兩史零面断言在生成段）')

# ---------- V018 存储面重建（三面逐字一致断言） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-198-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 4:
    raise SystemExit('V018 t300-198 存储面不是四行——三面账断言须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[197]
if _stored != ['寂寂花時閉院門，', '美人相並立瓊軒。', '含情欲說宮中事，', '鸚鵡前頭不敢言。']:
    raise SystemExit('V018 存储四行变了——三面账断言须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 4, 2)] != _sel['paragraphs']:
    raise SystemExit('存储拆二 != 选本 json 两联——存储面即选本 json 面断言失效')
if _sel['title'] != '宮詞':
    raise SystemExit('选本 198 题面不再是「宮詞」——三面题名账须重估')
if V514.count('寂寂花時閉院門，美人相並立瓊軒。\n含情欲說宮中事，鸚鵡前頭不敢言。') != 1:
    raise SystemExit('卷514 四行块不再恰一——卷面账须重估')
if ''.join(re.search(r'<poem>(.*?)</poem>', WS, re.S).group(1).split('\n')) != \
        '寂寂花時閉院門，美人相並立瓊軒。含情欲說宮中事，鸚鵡前頭不敢言。':
    raise SystemExit('ws <poem> 面不再与卷面逐字全同——三面逐字一致账须重估')
if '{{另|' in V514[V514.find('寂寂花時閉院門') - 5:V514.find('鸚鵡前頭不敢言。') + 20]:
    raise SystemExit('本诗四行卷面上下文出现校记——无校记账须重估')
if '{{另|' in WS:
    raise SystemExit('ws 选本页出现校记——无校记账须重估')
# 三面题名分歧断言
if '宮中詞' in SNAP.all_qts or SNAP.all_qts.count('===宮中詞===') != 0:
    raise SystemExit('「宮中詞」在 qts 不再零面——三面题名账须重估')
if V514.count('===宮詞===') != 1 or SNAP.all_qts.count('===宮詞===') != 1:
    raise SystemExit('「===宮詞===」不再恰一——卷锚面账须重估')
# V018 锚语转写面断言（快照零命中）
if '石抱龍堂蘚石乾山遮白日寺門寒長松瀑布饒奇狀曾有僊人駐鶴看' in V514:
    raise SystemExit('V018 锚语连写面在卷514 出现——转写面断言须重估')
# 「宮中事」跨域消歧（各恰一）
if SNAP.all_tj.count('宮中事') != 1 or ''.join(SNAP.hist.values()).count('宮中事') != 1:
    raise SystemExit('「宮中事」通鑑/史部不再各恰一——跨域消歧账须重估')
# {{Other uses}} 18 页闭域+全数跨诗人同题型断言
_ou = [k for k, t in SNAP.ws.items() if '{{Other uses' in t]
if len(_ou) != 18 or PAGE not in _ou:
    raise SystemExit(f'{{{{Other uses}}}} 页闭域不再恰 18 或本页跌出（实 {len(_ou)}）——消歧模板账须重估')
for _k in _ou:
    _m = re.search(r'\{\{Other uses\|([^(]+)\(([^)]+)\)\|other=([^}|]+)[詩詞]}}', SNAP.ws[_k])
    if not _m:
        raise SystemExit(f'{{{{Other uses}}}} 页 {_k} 不再跨诗人同题消歧型——18 页全数同型断言须重估')
if V514.count('==朱慶餘==') != 1:
    raise SystemExit('卷514「==朱慶餘==」不再恰一——卷头锚账须重估')
# 两卷连排两式卷头断言（ledgered not quoted）
if '|noauthor =' not in V514 or '|notes=朱慶餘' not in V514:
    raise SystemExit('卷514 卷头不再 noauthor+notes 面——两卷两式账须重估')
if '|author =朱慶餘' not in V515:
    raise SystemExit('卷515 卷头不再 author 字段面——两卷两式账须重估')

# ---------- 负证机器复查（320/118/75 规模断言在 SNAP） ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
# ① 净句四针通鑑/史部全零（两史零面核心+本诗零史面）
for _w in ('寂寂花時閉院門', '美人相並立瓊軒', '含情欲說宮中事', '鸚鵡前頭不敢言', '朱慶餘', '宮中詞'):
    if _alltj.count(_w) != 0 or _hist.count(_w) != 0:
        raise SystemExit(f'净句「{_w}」在通鑑/史部不再全零——两史零面账须重估')
# ② ws 页名/题面唯一性
if [k for k in SNAP.ws if k == PAGE] != [PAGE] or sum(1 for t in SNAP.ws.values() if '宮中詞' in t) != 1:
    raise SystemExit('「宮中詞」ws 面不再只此页——页名唯一性账须重估')
if [k for k in SNAP.ws if '寂寂花時閉院門' in k or '寂寂花時閉院門' in SNAP.ws.get(k, '')] != [PAGE]:
    raise SystemExit('ws「寂寂花時閉院門」不再只此页——页面唯一性账须重估')
# ③ fetch.log 在册凭证
for _needle in ('全唐詩/卷514 -> vol514.txt 7774 chars', '全唐詩/卷515 -> vol515.txt 3518 chars'):
    if SNAP.fetch.count(_needle) != 1:
        raise SystemExit(f'fetch.log 在册行「{_needle[:16]}…」变了——底本凭证断言失效')

# ---------- 四层背景正文 ----------
BG = {
    'bg-198-scene': (
        '**三面逐字一致（无校记实例）**：存储面（V018 四行，=选本 json 两联）作「寂寂花時閉院門，'
        '……鸚鵡前頭不敢言。」；卷面（vol514「===宮詞===」块两行式四句）与存储**逐字全同**（生成'
        '断言——V018「正文与卷页逐字一致」之 KNOWN 在册零重开）；选本页 <poem> 带标点四行又与卷面'
        '**逐字全同**——三面齐整，无校记（卷面四行上下文无 {{另|}}、选本页零校记——断言）。对照'
        'V087 三面异文账（何/河两式+页名承载异文）：此诗「校记账」记**无校记**——无校记即无校记，'
        '不造异文，只登记。**正文第二引第三十六例**：V018 句读式一引在先零重开硬断言。',
    ),
    'bg-198-city': (
        '**三面题名分歧第一枚**：选本 json 题「**宮詞**」/选本页页名+页头 title「**宮中詞**」（页名'
        '宮中詞.txt——「宮中詞」全 qts **零面**断言，只此页有面）/卷锚「**===宮詞===**」（qts 恰一）'
        '——同诗题名三制并列，只登记不裁决。**跨诗人同题消歧模板第一枚入引**：页顶「{{Other uses|'
        '宮中詞 (張廷瓚)|other=張廷瓚詩}}」指向张廷瓚同名诗——{{Other uses}} 全 ws 320 页**恰 18 页'
        '闭域**含本页（18 页**全数**跨诗人同题消歧型——断言）；张廷瓚之「宮中詞」在快照全无面（零面'
        '断言——只登模板指向，不追清诗面）。消歧模板系整理者动作，只登记不升格 V048。notes 行「=」'
        '后紧跟「{{」无空格行（无空格制全册 61 页只档扫）域空首引。{{唐朝作品}} 313 页只档扫不升格'
        'V048。**恰新建 source 一枚**：source-ws-t300-198——此诗 V018 立正文走卷页路（vol-raw 底本'
        '卷514），选本页此前从无源行，本迁移第一次立之（V082/V084/V085/V086/V087 同型**第六枚**'
        '——与 V083 零新建成两制）。',
    ),
    'bg-198-world': (
        '**锚点选择分歧面**：V018 立此诗正文用的是**前诗**《題僊游寺》四行连写作锚（locator 锚语'
        '「===石抱龍堂蘚石乾山遮白日寺門寒長松瀑布饒奇狀曾有僊人駐鶴看===」系**转写面**——快照零'
        '命中断言——V018 锚点语转写账再一枚），而本诗在卷内自有题锚「===宮詞===」（qts 恰一）——'
        '锚点选择分歧只登记，V018 判定只对照不重开。**「宮中事」跨域消歧**：诗行「含情欲說宮中事」'
        '与通鑑「宮中事」（tj-226 高力士養女「頗能言宮中事」面）与 XTS「宮中事」（卷168 韋執事「宮中'
        '事鹹與參訂」面）**同串不同面**——各恰一断言；只登记不挪：本诗宮中事=宫人語及宮中事，非彼'
        '两面。净句四针通鑑/史部恰零；本迁移**零通鑑窗口**——无年标题断言（系年第六十三次判决零铸造'
        '不变量）；对照判决非史实因果。',
    ),
    'bg-198-person': (
        '**两史零面+卷头小传唯一面**：朱慶餘于旧史/新史文苑传皆零面——快照「朱慶餘」全史部+通鑑'
        '**零面**断言；传记面只在底本卷头：vol514 卷头「[[Author:朱慶餘|朱慶餘]]，名可久，以字行，'
        '越州人。受知於[[Author:張籍|張籍]]，登寶歷進士第。**詩二卷。**」（域空首引——快照**唯一**'
        '**传记面）。**诗二卷两卷连排面**：vol515 为其第二卷（album header「|author =朱慶餘」**'
        'author 字段面** vs vol514「|noauthor =」+「|notes=朱慶餘」**notes 字段面**——同一诗人两卷'
        '卷头两式——只登账不引——source-quantangshi-515 未立，ledgered not quoted）。提携面（受知於'
        '張籍）只登不连（张籍关系与本诗不互证）。V018 署名 claim 挂 PENDING 零重开（锚点不含作者'
        '名——归属依卷编排体例更弱一档，V018 判定只对照）。KNOWN 零如实记录第四十四例（audit 反向'
        '断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-198-scene': (1,), 'bg-198-city': (2,),
            'bg-198-world': (3,), 'bg-198-person': (4,)}
BG_AUDIENCE = {'bg-198-scene': 'PRIMARY', 'bg-198-city': 'JUNIOR',
               'bg-198-world': 'SENIOR', 'bg-198-person': 'JUNIOR'}
BG_TITLES = {
    'bg-198-scene': '眼前：三面逐字一致',
    'bg-198-city': '这座城：三面题名与一枚消歧',
    'bg-198-world': '这个天下：锚点分歧与宮中事消歧',
    'bg-198-person': '这个人：两史零面与卷头小传',
}
CLAIMS = {
    'claim-bg-198-scene': ('FACT', 'LIKELY',
        '三面逐字一致入引：选本页 <poem> 带标点四行、卷514 ===宮詞=== 块四行、存储面（=选本 json '
        '两联）三面逐字全同断言（生成段）；无校记断言（卷面上下文+ws 页零 {{另|}}）；净句四针通鑑/'
        '史部恰零；正文第二引第三十六例零重开'),
    'claim-bg-198-city': ('FACT', 'LIKELY',
        '三面题名分歧第一枚入引：json 題「宮詞」/页名+页头 title「宮中詞」（「宮中詞」qts 零面断言）/'
        '卷锚「===宮詞===」（qts 恰一断言）；**跨诗人同题消歧模板** {{Other uses|宮中詞 (張廷瓚)'
        '|other=張廷瓚詩}} 入引（18 页闭域含本页+全数跨诗人同题型断言——指向对象张廷瓚诗面快照零面断言）；'
        'notes 无空格行域空首引；{{唐朝作品}} 313 页只档扫不升格 V048；**恰新建 source 一枚 '
        'source-ws-t300-198**（V018 走 vol-raw 选本页无源——audit 恰一枚/回滚恰删一枚——V082/V084/'
        'V085/V086/V087 同型第六枚·与 V083 两制）'),
    'claim-bg-198-world': ('FACT', 'LIKELY',
        '**锚点选择分歧面**入引：卷514 前诗《題僊游寺》锚+四行+本诗「===宮詞===」锚+四行连续段'
        '（V018 以前诗四行连写作锚语——锚语转写面快照零命中断言——V018 锚点语转写账再一枚）；'
        '**「宮中事」跨域消歧**：通鑑高力士養女面+XTS 韋執事面各恰一断言——同串不同面只登记不挪；'
        '净句通鑑/史部恰零；**零通鑑窗口**（无年标题断言·系年第六十三次零铸造）；对照判决非史实'
        '因果'),
    'claim-bg-198-person': ('FACT', 'LIKELY',
        '**两史零面+卷头小传唯一面**：快照「朱慶餘」全史部+通鑑零面断言——传记面只在底本卷头；'
        'vol514 卷头小传面入引（名可久/越州人/受知於張籍/登寶歷進士第/詩二卷——域空首引）；诗二卷'
        '两卷连排两式卷头面（vol514 noauthor+notes 面 vs vol515 author 字段面）只登账不引'
        '（source-quantangshi-515 未立——ledgered not quoted）；V018 署名 claim 挂 PENDING 零重开；'
        'KNOWN 零如实记录第四十四例'),
}
CITATIONS = [
    ('claim-bg-198-scene', 'source-ws-t300-198',
     '选本页 <poem> 带标点四行存原样（三面逐字一致账之一面——与卷面/存储面逐字全同断言在生成段；'
     '无校记断言；此页 V088 第一次立源——恰新建一枚）',
     WS_POEM),
    ('claim-bg-198-scene', 'source-quantangshi-514',
     '卷514 ===宮詞=== 块四行存原样（**卷锚面** qts 恰一——与存储/json 逐字全同断言·V018 KNOWN 零'
     '重开；四行上下文无校记断言）',
     VOL_POEM),
    ('claim-bg-198-city', 'source-ws-t300-198',
     '页顶**跨诗人同题消歧** Other uses 行（18 页闭域含本页·全数同型断言·张廷瓚诗面零面断言）+'
     'header 六行（title=宮中詞——与 json 題「宮詞」分歧面·notes 无空格行域空首引·author=朱慶餘）+'
     'category 两行（整理者动作只登记不升格 V048）',
     join(WS_TOP, WS_CAT)),
    ('claim-bg-198-world', 'source-quantangshi-514',
     '前诗《題僊游寺》锚+四行+本诗「===宮詞===」锚+四行连续段（**锚点选择分歧面**——V018 锚语系'
     '前诗四行连写转写面·快照零命中断言；本诗自有题锚只登记）',
     VOL_ANCHOR),
    ('claim-bg-198-person', 'source-quantangshi-514',
     '卷514 卷头小传面（**快照唯一传记面**——域空首引；两史零面断言在生成段；提携面只登不连；'
     '詩二卷两卷连排两式卷头面只登账不引——source-quantangshi-515 未立）',
     VOL_BIO),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 69 首·七绝四句 **1/1/1/1 每层一句**——V086/V087 同形制）；'
                 '史实句均有逐字引证；系年第六十三次判决（不考本诗系年——**零通鑑窗口**·无年标题断言；'
                 '零铸造不变量）；**恰新建 source 一枚**（source-ws-t300-198——V018 走 vol-raw 选本页'
                 '此前无源；audit 断言 INSERT 恰一枚/回滚恰删一枚；V082/V084/V085/V086/V087 同型第六'
                 '枚·与 V083 零新建成两制）；**三面逐字一致（无校记实例）**（存储=json 两联=卷面=选本'
                 '页——逐字断言·无校记断言·对照 V087 三面异文账）；**三面题名分歧第一枚**（json 題「宮'
                 '詞」/页名+页头「宮中詞」——「宮中詞」qts 零面断言/卷锚「===宮詞===」qts 恰一）；'
                 '**跨诗人同题消歧模板第一枚入引**（{{Other uses|宮中詞 (張廷瓚)|other=張廷瓚詩}}——'
                 '18 页闭域含本页·全数跨诗人同题型断言·张廷瓚诗面零面断言）；**锚点选择分歧面**'
                 '（V018 以前诗《題僊游寺》四行连写作锚——锚语转写面快照零命中断言·本诗自有题锚只'
                 '登记）+**「宮中事」跨域消歧**（通鑑高力士養女面+XTS 韋執事面各恰一·同串不同面只'
                 '登记不挪）；**两史零面+卷头小传唯一面**（快照唯一传记面域空首引·詩二卷两卷连排两式'
                 '卷头面只登账不引·source-quantangshi-515 未立）；净句四针+「朱慶餘」「宮中詞」通鑑/'
                 '史部恰零；正文第二引第三十六例零重开；KNOWN 零如实记录第四十四例（audit 反向断言）；'
                 '判例关键语零入引文。' for k in BG}


DESC_EN = 'Zhu Qingyu\'s "Palace Song" (work-t300-198) background layers (stage-D poem 69; seven-character quatrain, four lines, 1/1/1/1 one line per layer — same shape as V086/V087). Dating verdict sixty-third: this migration has ZERO Tongjian windows — no year-head assertion at all (zero minting). NEW SOURCE, exactly one: source-ws-t300-198 (V018 established the text through volume vol514, vol-raw; the anthology page never had a source row) — sixth of its kind with V082/V084/V085/V086/V087. THREE-FACE VERBATIM IDENTITY (no-collation instance): the stored face (= selection-json), the volume face (vol514 ===宮詞=== block) and the anthology page face (punctuated four lines) are verbatim identical (generation-asserted); no {{另|}} collation marker anywhere on the four lines — recorded as "no variant", never invented. THREE-WAY TITLE DIVERGENCE, first of its kind: selection-json title 宮詞 vs page name + header title 宮中詞 (the string 宮中詞 is ZERO across all qts — asserted) vs volume anchor ===宮詞=== (exactly one in qts). CROSS-POET SAME-TITLE DISAMBIGUATION TEMPLATE, first cited: page-top {{Other uses|宮中詞 (張廷瓚)|other=張廷瓚詩}} pointing at Zhang Tingzhang\'s same-title poem — the {{Other uses}} template closes at exactly 18 pages including this one, ALL 18 cross-poet same-title type (asserted); the pointee Zhang Tingzhang\'s same-title poem has no face anywhere in the snapshot (zero asserted — ledger the pointer only, never chase the pointee\'s face). ANCHOR-CHOICE DIVERGENCE FACE: V018 established this poem\'s text route using the PREVIOUS poem\'s (題僊游寺) four lines concatenated as the anchor (the locator anchor wording is a transcription face with zero snapshot hits — asserted — another instance of the V018 anchor-wording transcription ledger), while the poem itself carries its own title anchor ===宮詞=== in the volume — ledgered, V018\'s judgment only referenced. CROSS-DOMAIN DISAMBIGUATION of 宮中事: the poem line shares the string with Tongjian (Gao Lishi\'s adopted-daughter face, tj-226) and XTS (Wei Zhishi face, vol168), each exactly once — same string, different faces, ledgered never relocated. PERSON: zero face in the two histories + the volume-head mini-biography as the ONLY face (asserted zero in hist/Tongjian); the biography face lives only in the base text\'s volume head: vol514 volume-head "名可久，以字行，越州人。受知於張籍，登寶歷進士第。詩二卷。" (domain-empty first citation); the "two volumes" face (vol514 noauthor+notes field style vs vol515 author field style) is ledgered not quoted (source-quantangshi-515 not yet established). KNOWN zero honestly recorded (forty-fourth instance); body use-ceiling thirty-sixth instance.'


def build():
    L = []
    A = L.append
    A("""-- V088：朱慶餘《宮詞》(work-t300-198) 四层背景（阶段 D 第 69 首·三面题名分歧与跨诗人同题消歧）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014、V015、V016、V017、V018、V020–V027、V032、V033、V035、V039、
--       V042、V047、V048、V049、V052、V053、V055–V087 已执行
--       （work-t300-198 与其 text-work-t300-198-ws 四行（version_code=vol-raw——V018 立此诗正文
--       走卷页路：底本 全唐詩/卷514，锚点语系前诗《題僊游寺》四行连写转写面（快照零命中断言）；
--       存储四行=选本 json 两联=卷面四行=选本页四行逐字全同（生成断言——**三面逐字一致**）；
--       claim-t300-198-text 之 KNOWN 句读式「寂寂花時閉院門，……鸚鵡前頭不敢言。」在册零重开不碰；
--       source-quantangshi-514（V018 立——本迁移再复用零新建）是既有行；
--       **本迁移恰新建一枚 source：source-ws-t300-198**（《唐詩三百首》选本页源——
--       audit 断言本文件恰一枚 poetry_source INSERT、回滚恰删此一枚）；
--       person-tang-zhu-qingyu 挂 PENDING 署名（V018）；判例在册句（V018 句读式与锚点语、V073
--       他页 50% notes 串——只对照不重开）。
--
-- 数据源（可复现）：emit_v088.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/宮中詞.txt（恰名页存在——**页名与 json 題「宮詞」异面**；<poem> 带标点四行与卷面
--   逐字全同；页顶 {{Other uses|宮中詞 (張廷瓚)|other=張廷瓚詩}} 跨诗人同题消歧行（18 页闭域
--   含本页·全数同型断言）；notes 行「=」后无空格（无空格制 61 页只档扫）；category 两行
--   （7言絕句 42 页制只档扫）；{{唐朝作品}} 313 页只档扫不升格）；全唐詩快照卷514（===宮詞===
--   锚恰一；四行块与存储/json 逐字全同断言；前诗《題僊游寺》锚+四行连续段——**锚点选择分歧面**；
--   卷头「==朱慶餘==」小传面——**快照唯一传记面**·詩二卷）+卷515（第二卷 album header
--   author 字段面 vs 卷514 noauthor+notes 面——两卷两式只登账不引）+选本 json（第 198 首——
--   题面「宮詞」；「宮中詞」qts 零面断言）+V018 存储面重建三面逐字一致断言+fetch.log（卷514
--   7774/卷515 3518 chars 在册凭证只断言不入引）+通鑑 75 卷/史部 14 文件负证（净句四针+
--   「朱慶餘」「宮中詞」全零——**两史零面**核心断言；「宮中事」通鑑/史部各恰一——跨域消歧账）+
--   全唐詩负证（「宮中詞」零面；「===宮詞===」恰一；V018 锚语转写面零命中）+既有迁移引文域逐句
--   查重——在册零重开、复用源在册前提全部生成时断言。**本迁移零通鑑窗口**（无年标题断言——
--   系年第六十三次判决仍零铸造）。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（(claim,source) 主键每对恰一行）+
--   4 background_line（七绝四句 **1/1/1/1 每层一句**：scene→1 city→2 world→3 person→4，
--   绑 text-work-t300-198-ws 的 4 行）+ 恰新建 source 一枚（source-ws-t300-198）+
--   不碰 poetry_text_line。
-- 不做：**不新建除 ws-t300-198 外的任何 source**（audit 断言恰一枚、回滚恰删此一枚）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「三面逐字一致但题名三制，锚点选择有分歧，史部对诗人是卷头唯一面」）：
--   * **三面逐字一致只登记**：无校记即无校记——不造异文；选本页带标点四行与卷面逐字全同是快照
--     现状，只断言不解释；
--   * **三面题名分歧只登记不裁决**：宮詞/宮中詞谁正谁异，快照不裁（「宮中詞」qts 零面——卷面
--     系统只用「宮詞」锚，选本系统只用「宮詞」题，页名系统用「宮中詞」——三制并列）；
--   * **消歧模板只登记不升格**：{{Other uses}} 指向张廷瓚同名诗是维基文库整理者动作；
--     张廷瓚诗面不在快照（零面断言）——只登模板指向，不追清诗面；
--   * **锚点选择分歧只登记**：V018 以前诗四行连写作锚是其判定，本诗自有题锚「===宮詞===」只是
--     快照事实——两制并列，V018 判定只对照不重开；
--   * **「宮中事」跨域消歧只登记不挪**：通鑑/XTS 两「宮中事」与本诗同串不同面，各恰一断言，
--     不连读；
--   * **两史零面+卷头小传唯一面**：快照无两史传记面即无面——不铸诗人史实背景行之外的面；
--     卷头小传是底本自署面（域空首引），「受知於張籍」提携面只登不连（张籍关系与本诗不互证）；
--     詩二卷两卷连排两式卷头面（vol514 vs vol515）只登账不引——source-quantangshi-515 未立；
--   * 本诗不考系年：**零通鑑窗口**——不主张本诗作于任何年（零铸造不变量）；
--   * 页名消歧/Other uses 模板/category/导航模板系整理者动作：非史料声明、不升格，V048 判例；
--   * 「通鉴无名/净句全零」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第四十四例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014–V018/V020–V027/V032/V033/V035/V039/V042/V047–V049/V052/V053/V055–V087
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 87，不含 88
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-198-%';             -- 空
--   SELECT id FROM poetry_source WHERE id = 'source-ws-t300-198';       -- 空（本迁移新建）
--   SELECT id FROM poetry_source WHERE id = 'source-quantangshi-514';   -- 恰一行（既有）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-198-ws';  -- 恰 4
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-198-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-198';                                  -- 4（1/1/1/1）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-198-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id = 'source-ws-t300-198'; -- 1
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-198'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-198';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-198-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V088_rollback.sql（按 id 全枚举删除；source 恰删 source-ws-t300-198 一枚——
--   本迁移新建（恰一枚，审计断言）；quantangshi-514 系 V018 所立——绝不删；work-t300-198
--   本体与其 text_line 4 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. 新建选本页源一枚（source-ws-t300-198——此诗选本页第一次立源） ----------')
    src = [{'id': 'source-ws-t300-198',
            'title': '维基文库《唐詩三百首》页面：宮中詞（页名与选本題「宮詞」异面——三面题名分歧之一面）',
            'author': None, 'edition': '维基文库《唐詩三百首》录入本',
            'url': 'https://zh.wikisource.org/wiki/' + PAGE,
            'rights_note': '维基文库录入本，公有领域古籍。本行由 emit_v088.py 对 /tmp/src-dl 快照逐字定位。此诗 V018 立正文用的是《御定全唐詩》卷514（source-quantangshi-514，version_code vol-raw，锚点语系前诗《題僊游寺》四行连写转写面——快照零命中断言）——三面账：存储面（=选本 json）与卷面、选本页四行逐字全同（**三面逐字一致·无校记**）。页名「宮中詞」与选本題「宮詞」、卷锚「===宮詞===」三面题名分歧只登记不裁决。页顶 {{Other uses|宮中詞 (張廷瓚)|other=張廷瓚詩}} 跨诗人同题消歧行（18 页闭域含本页·全数同型断言·指向对象张廷瓚诗面快照零面断言）。notes 行「=」后无空格（61 页制只档扫）、category 两行、{{唐朝作品}}——整理者动作只登记。核验状态保持 PENDING。',
            'verification_status': 'PENDING', 'source_kind': 'ANTHOLOGY_PAGE',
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
            background_rows(BG, 'work-t300-198',
                            {'bg-198-scene': 'SCENE', 'bg-198-city': 'CITY',
                             'bg-198-world': 'WORLD', 'bg-198-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文 ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（七绝四句 1/1/1/1：scene→1 city→2 world→3 person→4） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-198-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(88, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        88, BG, CLAIMS, ['source-ws-t300-198'],
        ['-- V088 精确回滚：只删 V088 插入的行（id 全枚举）。source 恰删新建一枚——',
         '-- source-ws-t300-198（本迁移所立，恰一枚，审计断言）；quantangshi-514 系 V018 所立',
         '-- ——绝不删；work-t300-198 本体与其 text_line 4 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V088',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '寂寂花時閉院門，……鸚鵡前頭不敢言。', ['V018']),
        ('本诗卷页锚点语在册(V018 引前诗四行连写转写锚语——本迁移只对照不重开前提)',
         '石抱龍堂蘚石乾山遮白日寺門寒長松瀑布饒奇狀曾有僊人駐鶴看', ['V018']),
        ('本诗底本卷页源已立(V018 立——再复用前提)', 'source-quantangshi-514', None),
        ('本迁移 content id 未立前提', 'bg-198-scene', [])):
    _mode = 'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')
                       or _needle.startswith('石抱')) else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('选本页 poem 带标点四行', WS_POEM),
        ('页顶 Other uses 跨诗人同题消歧行(第一枚入引)', '{{Other uses|宮中詞 (張廷瓚)|other=張廷瓚詩}}'),
        ('ws header title=宮中詞 行(与 json 題分歧面)', '| title    = 宮中詞'),
        ('ws notes 无空格行(域空首引)', '| notes    ={{Textquality|50%}}{{唐詩三百首}}'),
        ('ws category 两行', '[[Category:唐詩]]\n[[Category:七言絕句]]'),
        ('卷514 宫词四行块(卷锚面)', '寂寂花時閉院門，美人相並立瓊軒。\n含情欲說宮中事，鸚鵡前頭不敢言。'),
        ('卷514 题僊游寺锚(锚点选择分歧面)', '===題僊游寺==='),
        ('卷514 卷头小传面(快照唯一传记面·域空首引)', '受知於[[Author:張籍|張籍]]，登寶歷進士第。詩二卷。')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_TOP, WS_CAT, VOL_POEM, VOL_ANCHOR, VOL_BIO]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：两面要素入引；无校记断言
    ws_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-198-scene' and s == 'source-ws-t300-198')
    v514_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-198-scene' and s == 'source-quantangshi-514')
    for tok in ('寂寂花時閉院門，', '鸚鵡前頭不敢言。'):
        if tok not in ws_s:
            bad.append(f'选本面要素「{tok}」未入 SCENE 选本引文（三面逐字一致硬卡）')
        if tok not in v514_s:
            bad.append(f'卷面要素「{tok}」未入 SCENE 卷页引文（三面逐字一致硬卡）')
    if '{{另|' in cited:
        bad.append('引文出现校记标记——无校记账失效')
    if '寂寂花時閉院門，……鸚鵡前頭不敢言。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样面，句读式不重开')
    # CITY：消歧模板+header 分歧面+notes 无空格行+category 入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-198-city' and s == 'source-ws-t300-198')
    for tok in ('{{Other uses|宮中詞 (張廷瓚)|other=張廷瓚詩}}', '| title    = 宮中詞',
                '| author   = 朱慶餘',
                '| notes    ={{Textquality|50%}}{{唐詩三百首}}', '[[Category:七言絕句]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（三面题名+消歧硬卡）')
    _c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-198-city' and s == 'source-ws-t300-198')
    if '不升格' not in _c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    # WORLD：锚点选择分歧面入引（前诗锚+本诗锚都要在）
    w514 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-198-world' and s == 'source-quantangshi-514')
    for tok in ('===題僊游寺===', '===宮詞===', '石抱龍堂蘚石乾，山遮白日寺門寒。'):
        if tok not in w514:
            bad.append(f'WORLD 锚点选择分歧面缺要素「{tok[:14]}」（前诗锚+本诗锚+前诗四行硬卡）')
    # PERSON：卷头小传面入引；两史零面声明入 locator
    p514 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-198-person' and s == 'source-quantangshi-514')
    for tok in ('名可久，以字行，越州人。', '受知於[[Author:張籍|張籍]]', '登寶歷進士第。詩二卷。'):
        if tok not in p514:
            bad.append(f'PERSON 卷头小传面缺要素「{tok[:14]}」（快照唯一传记面硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-198-person' and s == 'source-quantangshi-514')
    if '两史零面' not in p_loc and '唯一传记面' not in p_loc:
        bad.append('PERSON locator 须含「两史零面/唯一传记面」声明（诚实记账）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '寂寂花時閉院門，……鸚鵡前頭不敢言。',          # V018 句读式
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
        '故國三千里，……雙淚落君前。', '===宮詞二首===',
        '秦時明月漢時關，萬里{{另|長征人|征夫尚}}未還。'), bad)
    check_shape(BG_LINES, {'bg-198-scene': (1,), 'bg-198-city': (2,),
                           'bg-198-world': (3,), 'bg-198-person': (4,)}, bad)
    check_bgline_count(sql, 'text-work-t300-198-ws', 4, bad)
    # 恰新建 source 一枚（正反断言；复用源零删除）
    check_sources(sql, rb, ['source-ws-t300-198'],
                  ('source-quantangshi-514',), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-198',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '三面逐字一致',            # SCENE
        '无校记',                  # SCENE
        '正文第二引第三十六例',    # SCENE
        '三面题名分歧第一枚',      # CITY
        '跨诗人同题消歧',          # CITY
        '恰新建 source 一枚',      # CITY
        '不升格',                  # CITY V048
        '锚点选择分歧面',          # WORLD
        '宮中事',                  # WORLD 跨域消歧
        '零通鑑窗口',              # WORLD
        '两史零面',                # PERSON
        '卷头小传唯一面',          # PERSON
        '詩二卷',    # PERSON
        'KNOWN 零如实记录第四十四例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 88, bad)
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
              f'V018 存储四行=选本 json 两联=卷514 四行块=选本页四行**三面逐字一致**断言（V018 '
              f'KNOWN 面三面对齐·无校记断言——卷面上下文+ws 页零 {{另|}}）；**三面题名分歧第一枚**'
              f'（json 題「宮詞」/页名+页头「宮中詞」——「宮中詞」qts 零面断言/卷锚「===宮詞===」qts '
              f'恰一断言）；**跨诗人同题消歧模板第一枚入引**（{{Other uses}} 恰 18 页闭域含本页·全数'
              f'跨诗人同题型断言·张廷瓚诗面零面断言）；**锚点选择分歧面**（V018 锚语系前诗四行连写'
              f'转写面——快照零命中断言·本诗自有题锚只登记）+**「宮中事」跨域消歧**（通鑑/史部各恰一'
              f'断言）；**两史零面+卷头小传唯一面**（「朱慶餘」hist/tj 全零断言·卷头小传域空首引·詩二卷'
              f'两卷连排两式卷头面只登账不引·source-quantangshi-515 未立）；**零通鑑窗口**（无年标题'
              f'断言——系年第六十三次零铸造）；负证机器复查四层（通鉴/史部净句四针+「朱慶餘」'
              f'「宮中詞」全零——两史零面核心断言+「宮中事」各恰一跨域消歧断言+全唐詩「宮中詞」零面/'
              f'「===宮詞===」恰一/V018 锚语转写面零命中+ws 页名/题面唯一性+fetch 514/515 在册行断言，'
              f'快照变动即中止）；前提全库查重硬卡四件（V018 句读式/锚点语域 [V018]/quantangshi-514 '
              f'复用在册/bg-198-scene 未立）+八首引句零域断言；SCENE 两面要素入引+无校记断言+V018 '
              f'句读式零入引断言；CITY 五形制件入引+不升格声明入 locator；WORLD 前诗锚+本诗锚+前诗四行'
              f'入引；PERSON 卷头小传三要素入引+两史零面声明入 locator；判例只引不重开断言（含 V018/'
              f'V073/V081–V087 诸句在内）；七绝四句 1/1/1/1 形制断言（V086/V087 同形制）；零 KNOWN '
              f'反向断言；**恰新建 source 正反断言（INSERT 恰一枚/回滚恰删此一枚）+复用源零删除断言**；'
              f'幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
