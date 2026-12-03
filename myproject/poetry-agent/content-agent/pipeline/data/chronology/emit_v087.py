#!/usr/bin/env python3
"""阶段 D 第 68 首：生成 V087——张祜《宮詞二首 一》(work-t300-193, V018 已立) 四层背景。

**三面异文+异文面页名第一枚**：存储面（V018 四行，=选本 json 两联）作「一聲**河**滿子」；
御定卷页面（vol511 ===宮詞二首=== 块其一四行）与存储逐字全同；选本页
何滿子__張祜_.txt 四行逐行无标点制（12 页闭域含本页）作「一聲**何**滿子」——**页名本身即
异文面**（何滿子__張祜_——异文面入页名第一枚：此前异文账诸面都在文内，首次有页名承载
异文读法）。何面全快照只两文件有面（ws 选本页三处+vol523 韦庄注一处——断言）；河面
「一聲河滿子」qts 恰三（vol511 本诗行/曲调源出段/另一首《偶因》诗面）。只登记不裁决。

**曲调源出面第一枚（同卷）**：「何滿子/河滿子」曲调名源出本事就在底本同一卷 vol511——
宫妓将缢，请歌一曲以泄愤，「**乃歌《一聲河滿子》，亟立殞。**」「**脈尚溫而腸已絕。**」
「**妾嘗藝歌，請對上歌一曲以泄其憤。**」——曲名与宫中死事的源出面与诗同卷（只登不挪：
本事讲曲名由来，不讲本诗所写宫人之事）。

**诗注全引第一枚**：vol523 韦庄酬张祜「**可憐故國三千里，虛唱歌詞滿六宮。**」诗行+行末
注「**{{*|處士詩曰：「故國三千里，深宮二十年。一聲何滿子，雙淚落君前。」}}**」——注家把
本诗四句**全引**入注（本册首见注内全引本诗；且注用何面——何面两文件账之一）。{{*|}} 注记
体制全 qts 477 处只档扫。

**ws 页面形制多面**：title 字段是 wikilink 面（| title    = [[何滿子]]——11 页闭域含本页）；
section 字段空值；notes **反序**「{{唐詩三百首}}{{Textquality|50%}}」（反序恰 10 页闭域——
正序 50%+三百首恰 47 页只档扫）；类目**小写**（[[category:何滿子]] 等——小写 category 恰 4
页闭域含本页——**小写类目面第一枚**）。作者面「| author   = 張祜」为 plain 字段（与 title
链接面同页成两式）。

PERSON：**两史零面**——张祜于旧史/新史文苑传皆无传（快照张祜/何滿子/河滿子 全史部+
通鑑零面断言），仇注系杜集注亦零——诚实记账：快照无诗人传记面，本迁移不铸诗人史实背景行，
只登「处士面」：韦庄酬诗锚「===酬[[Author:張祜|張祜]]**處士**見寄長句四韻===」（域空首引——
张祜社会身份面只此一针）。V018 署名 claim 挂 PENDING 零重开。

KNOWN 零第四十三例；正文第二引第三十五例；系年第六十二次（本迁移零通鑑窗口——无年标题
断言；零铸造不变量）。五绝四句 1/1/1/1 每层一句（V086 七绝同形制）。

用法: python3 -I emit_v087.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '何滿子__張祜_.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V511 = SNAP.qts['vol511.txt']
V523 = SNAP.qts['vol523.txt']

# ---------- 切片（唯一锚点，逐字节；页内恰一机器断言在 slice_between） ----------
WS_POEM = slice_between(WS, '故國三千里\n深宮二十年\n一聲何滿子\n雙淚落君前',
                        '雙淚落君前',
                        'ws 选本页 <poem> 四行逐行无标点制存原样（**何面**——页名即异文面第一枚）')
WS_HDR = slice_between(WS, '| title    = [[何滿子]]', '| author   = 張祜',
                       'ws header title(链接面)+section(空值)+author(plain) 三行（title=[[ 恰 11 闭域含本页）')
WS_NOTES = slice_between(WS, '| notes    = {{唐詩三百首}}{{Textquality|50%}}',
                         '| notes    = {{唐詩三百首}}{{Textquality|50%}}',
                         'ws header notes **反序**行（反序恰 10 页闭域含本页——正序 47 页只档扫）')
WS_CAT = slice_between(WS, '[[category:何滿子]]', '[[category:五言絕句]]',
                       'ws 页尾**小写** category 三行（小写 category 恰 4 页闭域含本页——小写类目面第一枚）')
VOL_POEM = slice_between(V511, '故國三千里，深宮二十年。', '雙淚落君前。',
                         '卷511 ===宮詞二首=== 块其一四行存原样（**河面**=存储/json 逐字断言；锚在册[V018]不引）')
VOL_Y1 = slice_between(V511, '乃歌《一聲河滿子》，亟立殞。', '乃歌《一聲河滿子》，亟立殞。',
                       '卷511 曲调源出段·乃歌《一聲河滿子》亟立殞（恰一——**曲调源出面第一枚**同卷）')
VOL_Y2 = slice_between(V511, '脈尚溫而腸已絕。', '脈尚溫而腸已絕。',
                       '卷511 曲调源出段·脈尚溫而腸已絕（恰一）')
VOL_Y3 = slice_between(V511, '妾嘗藝歌，請對上歌一曲以泄其憤。', '妾嘗藝歌，請對上歌一曲以泄其憤。',
                       '卷511 曲调源出段·請對上歌一曲以泄其憤（恰一）')
V523_LINE = slice_between(V523, '可憐故國三千里，虛唱歌詞滿六宮。',
                          '可憐故國三千里，虛唱歌詞滿六宮。',
                          '卷523 韦庄酬张祜诗行·故国三千里面（恰一——同卷酬答面）')
V523_NOTE = slice_between(V523, '{{*|處士詩曰：「故國三千里，深宮二十年。一聲何滿子，雙淚落君前。」}}',
                          '{{*|處士詩曰：「故國三千里，深宮二十年。一聲何滿子，雙淚落君前。」}}',
                          '卷523 韦庄诗行末注·**诗注全引本诗第一枚**（恰一——注用何面）')
V523_ANCHOR = slice_between(V523, '===酬[[Author:張祜|張祜]]處士見寄長句四韻===',
                            '===酬[[Author:張祜|張祜]]處士見寄長句四韻===',
                            '卷523 韦庄酬诗锚·**處士**面（域空首引——张祜社会身份面只此一针）')

# ---------- V018 存储面重建（三面账断言：存储=卷面逐字；选本页何面+无标点制） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-193-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 4:
    raise SystemExit('V018 t300-193 存储面不是四行——三面账断言须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[192]
if [''.join(_stored[i:i + 2]) for i in range(0, 4, 2)] != _sel['paragraphs']:
    raise SystemExit('存储拆二 != 选本 json 两联——存储面即选本 json 面断言失效')
if _sel['title'] != '宮詞二首 一':
    raise SystemExit('选本 193 题面不再是「宮詞二首 一」——题面账须重估')
if V511.count('故國三千里，深宮二十年。\n一聲河滿子，雙淚落君前。') != 1:
    raise SystemExit('卷511 河面四行不再恰一——三面账断言须重估')
_wlines = [l for l in re.search(r'<poem>\n(.*?)</poem>', WS, re.S).group(1).split('\n') if l]
if _wlines != ['故國三千里', '深宮二十年', '一聲何滿子', '雙淚落君前']:
    raise SystemExit('ws <poem> 不再逐行无标点四行何面——选本页断言须重估')
_he_files = sorted([k for k, t in SNAP.ws.items() if '何滿子' in t]
                   + [k for k, t in SNAP.qts.items() if '何滿子' in t])
if _he_files != ['vol523.txt', '何滿子__張祜_.txt']:
    raise SystemExit(f'何面文件闭域不再恰两文件（实 {_he_files}）——何面两文件账须重估')
if V511.count('一聲河滿子') != 3 or SNAP.all_qts.count('一聲河滿子') != 3:
    raise SystemExit('「一聲河滿子」不再恰三（vol511 本诗行/源出段/另一首面）——河面三处账须重估')
if V511.count('===宮詞二首===') != 1 or SNAP.all_qts.count('===宮詞二首===') != 1:
    raise SystemExit('卷511 锚「===宮詞二首===」不再恰一——锚账须重估（锚域[V018]只对照）')
if (SNAP.all_qts.count('宮詞二首 一') + sum(t.count('宮詞二首 一') for t in SNAP.ws.values())
        + SNAP.all_tj.count('宮詞二首 一') + ''.join(SNAP.hist.values()).count('宮詞二首 一')) != 0:
    raise SystemExit('json 题面「宮詞二首 一」在快照不再零面——题面零面账须重估')

# ---------- 负证机器复查（320/118/75 规模断言在 SNAP） ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
# ① 通鑑/史部：净句与曲调名全零（两史零面核心断言）
for _w in ('故國三千里', '深宮二十年', '雙淚落君前', '一聲河滿子', '一聲何滿子', '河滿子', '何滿子', '張祜'):
    if _alltj.count(_w) != 0 or _hist.count(_w) != 0:
        raise SystemExit(f'净句/曲调名「{_w}」在通鑑/史部不再全零——两史零面账须重估')
# ② 全唐詩：两面各面断言
if _allq.count('可憐故國三千里，虛唱歌詞滿六宮。') != 1:
    raise SystemExit('vol523 韦庄酬诗行不再恰一——同卷酬答面账须重估')
if _allq.count('{{*|處士詩曰：「故國三千里，深宮二十年。一聲何滿子，雙淚落君前。」}}') != 1:
    raise SystemExit('vol523 诗注全引不再恰一——诗注全引第一枚账须重估')
if _allq.count('自倚能歌日') != 1:
    raise SystemExit('vol511 其二首句不再恰一（同锚块面）——组诗同块账须重估')
# ③ ws 320 页形制闭域（12-03 新基线）
def _cnt(pred):
    return sorted(n for n, t in SNAP.ws.items() if pred(t))
def _nopunct4(t):
    m = re.search(r'<poem>\n(.*?)</poem>', t, re.S)
    if not m:
        return False
    lines = [l for l in m.group(1).split('\n') if l]
    return len(lines) == 4 and not any(c in ''.join(lines) for c in '，。！？')
if len(_cnt(_nopunct4)) != 12 or PAGE not in _cnt(_nopunct4):
    raise SystemExit('ws 四行逐行无标点制不再恰 12 页或本页跌出——无标点制账须重估')
if len(_cnt(lambda t: '{{唐詩三百首}}{{Textquality' in t)) != 10 or PAGE not in _cnt(lambda t: '{{唐詩三百首}}{{Textquality' in t):
    raise SystemExit('ws notes 反序行不再恰 10 页或本页跌出——notes 反序账须重估')
if len(_cnt(lambda t: re.search(r'\| title    = \[\[', t))) != 11 or PAGE not in _cnt(lambda t: re.search(r'\| title    = \[\[', t)):
    raise SystemExit('ws title=[[ 链接面不再恰 11 页或本页跌出——标题链接面账须重估')
if len(_cnt(lambda t: '[[category:' in t)) != 4 or PAGE not in _cnt(lambda t: '[[category:' in t):
    raise SystemExit('ws 小写 category 页不再恰 4 或本页跌出——小写类目面第一枚须重估')
if sorted(k for k in SNAP.ws if '何滿子' in k) != [PAGE]:
    raise SystemExit('ws「何滿子」页名不再恰一页——异文面页名账须重估')
if _cnt(lambda t: '故國三千里' in t) != [PAGE]:
    raise SystemExit('ws「故國三千里」不再只此页——页面唯一性账须重估')
if _cnt(lambda t: '自倚能歌日' in t) != []:
    raise SystemExit('ws 出现其二「自倚能歌日」页面——组诗第二首只登账须重估')
if '{{VH1|' in WS or '{{Vtext' in WS:
    raise SystemExit('选本页出现壳标记——裸 poem 制断言须重估')
# ④ fetch.log 在册凭证
for _needle in ('全唐詩/卷511 -> vol511.txt 14635 chars', '全唐詩/卷523 -> vol523.txt 6824 chars'):
    if SNAP.fetch.count(_needle) != 1:
        raise SystemExit(f'fetch.log 在册行「{_needle[:18]}…」变了——底本凭证断言失效')

# ---------- 四层背景正文 ----------
BG = {
    'bg-193-scene': (
        '**一个字把页名也变了（异文面页名第一枚）**：三面账——存储面（V018 四行，'
        'version_code=vol-raw）作「一聲**河**滿子」；御定卷页面（vol511「===宮詞二首===」块其一'
        '四行）与存储**逐字全同**（生成断言——V018「正文与卷页逐字一致」之 KNOWN 在册零重开）；'
        '选本页四行逐行无标点（12 页闭域含本页——本册页制两制之一）作「一聲**何**滿子」——'
        '**页名本身即异文面**（何滿子__張祜_——此前异文账诸面都在文内，首次有页名承载异文读法'
        '第一枚）。何面全快照只**两文件**有面（本选本页三处+vol523 韦庄注一处——断言）；河面'
        '「一聲河滿子」qts 恰三（本诗行/同卷曲调源出段/同卷另一首《偶因》诗面）。**只登记不裁决**'
        '——何/河谁正谁异，史部不裁。正文第二引第三十五例：V018 句读式「故國三千里，……雙淚落君前。」'
        '一引在先零重开硬断言。',
    ),
    'bg-193-city': (
        '**页面形制在此页攒了四面**：title 字段是 wikilink（「| title    = [[何滿子]]」——'
        'title=[[ 恰 11 页闭域含本页——链接面与本页 author 字段 plain「張祜」同页成两式）；'
        'section 字段空值（页名接过题的功能）；notes **反序**「{{唐詩三百首}}{{Textquality|50%}}」'
        '（反序恰 10 页闭域含本页——正序 50%+三百首恰 47 页只档扫——50% 串他页在册 V073 判例只对照）；'
        '类目**小写**（[[category:何滿子]] 等三行——小写 category 恰 4 页闭域含本页——**小写类目面'
        '第一枚**）。{{唐朝作品}} 导航模板只登不升格（V048）。**恰新建 source 一枚**：'
        'source-ws-t300-193——此诗 V018 立正文走卷页路（vol-raw 底本卷511），选本页此前从无源行，'
        '本迁移第一次立之（audit 断言恰一枚 poetry_source INSERT、回滚恰删此一枚；V082/V084/V085/'
        'V086 同型第五枚——与 V083 零新建成两制）。组诗第二首「自倚能歌日」只在卷面（ws 零页面——'
        '同锚块两首只登一账）。',
    ),
    'bg-193-world': (
        '**曲调名的源出本事就在底本同一卷（曲调源出面第一枚）**：「何滿子/河滿子」曲调名源出段'
        '就在 vol511（与诗同卷）——宫妓将缢，「**妾嘗藝歌，請對上歌一曲以泄其憤。**」，「**乃歌'
        '《一聲河滿子》，亟立殞。**」「**脈尚溫而腸已絕。**」——曲名与宫中死事的源出面只登不挪：'
        '本事讲曲名由来，不讲本诗所写宫人之事（曲面与诗面两制）。**诗注全引第一枚**：vol523 韦庄'
        '酬张祜「**可憐故國三千里，虛唱歌詞滿六宮。**」诗行+行末注「**處士詩曰：「故國三千里，深宮'
        '二十年。一聲何滿子，雙淚落君前。」**」——注家把本诗四句全引入注（本册首见注内全引本诗；'
        '且注用何面——何面两文件账之一）。{{*|}} 注记体制全 qts 477 处只档扫。**不连不断**：韦庄'
        '酬诗与本诗为同代酬答面，史部不裁先后；净句七针通鑑/史部恰零；本迁移**零通鑑窗口**——'
        '无年标题断言（零铸造不变量）；对照判决非史实因果。',
    ),
    'bg-193-person': (
        '**两史零面（诚实记账新制）**：张祜于旧史/新史文苑传皆无传——快照「張祜」「何滿子」'
        '「河滿子」全史部+通鑑**零面**断言；仇注系杜集注亦零——本迁移**不铸诗人史实背景行**'
        '（快照无面即无面，不从他书补面）。只登**处士面**：vol523 韦庄酬诗锚「===酬[[Author:張祜|'
        '張祜]]**處士**見寄長句四韻===」（域空首引——张祜社会身份面只此一针）。V018 署名 claim'
        '挂 PENDING 零重开不碰（锚「===宮詞二首===」不含作者名——归属依卷编排体例更弱一档，'
        'V018 判定只对照）。KNOWN 零如实记录第四十三例（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-193-scene': (1,), 'bg-193-city': (2,),
            'bg-193-world': (3,), 'bg-193-person': (4,)}
BG_AUDIENCE = {'bg-193-scene': 'PRIMARY', 'bg-193-city': 'JUNIOR',
               'bg-193-world': 'SENIOR', 'bg-193-person': 'JUNIOR'}
BG_TITLES = {
    'bg-193-scene': '眼前：一个字把页名也变了',
    'bg-193-city': '这座城：形制攒了四面',
    'bg-193-world': '这个天下：曲调源出与同代全引',
    'bg-193-person': '这个人：两史零面与一个字处士',
}
CLAIMS = {
    'claim-bg-193-scene': ('FACT', 'LIKELY',
        '三面存原样入引：选本页 <poem> 四行逐行无标点**何面**（12 页无标点制闭域含本页）、卷511 '
        '===宮詞二首=== 块其一四行**河面**（与存储/json 逐字全同断言·V018 KNOWN 零重开）、存储面'
        '（=选本 json 两联）在册对照；**异文面页名第一枚**（何滿子__張祜_——页名承载异文读法）；'
        '何面全快照只两文件有面断言；河面「一聲河滿子」qts 恰三断言；净句七针通鑑/史部恰零；'
        '正文第二引第三十五例零重开'),
    'claim-bg-193-city': ('FACT', 'LIKELY',
        'ws 页面形制多面入引：title=[[ 链接面恰 11 闭域含本页+section 空值+author plain 两式；'
        'notes **反序**恰 10 页闭域含本页（正序 47 页只档扫·50% 串他页在册 V073 判例只对照）；'
        '**小写类目面第一枚**（[[category: 恰 4 页闭域含本页）；{{唐朝作品}} 313 页只档扫不升格 '
        'V048；**恰新建 source 一枚 source-ws-t300-193**（V018 走 vol-raw 选本页无源——audit 恰一枚/'
        '回滚恰删一枚——V082/V084/V085/V086 同型第五枚·与 V083 两制）；组诗第二首 ws 零页面'
        '只登账'),
    'claim-bg-193-world': ('FACT', 'LIKELY',
        '曲调源出面第一枚（同卷 vol511）：源出段三净句入引各恰一（請對上歌一曲以泄其憤/乃歌《一聲'
        '河滿子》亟立殞/脈尚溫而腸已絕）——本事讲曲名由来只登不挪；**诗注全引第一枚**：vol523 韦庄'
        '酬诗行+行末注全引本诗四句（注用何面——何面两文件账之一）；{{*|}} 477 处只档扫；不连不断'
        '（同代酬答面史部不裁先后）；净句通鑑/史部恰零；**零通鑑窗口**（无年标题断言·零铸造不变量）；'
        '对照判决非史实因果'),
    'claim-bg-193-person': ('FACT', 'LIKELY',
        '**两史零面**（诚实记账新制）：快照「張祜」「何滿子」「河滿子」全史部+通鑑零面断言——'
        '不铸诗人史实背景行；只登**处士面**：vol523 酬诗锚「處士」域空首引（张祜社会身份面只此'
        '一针）；V018 署名 claim 挂 PENDING 零重开（锚不含作者名——归属依卷编排体例更弱一档只'
        '对照）；KNOWN 零如实记录第四十三例'),
}
CITATIONS = [
    ('claim-bg-193-scene', 'source-ws-t300-193',
     '选本页 <poem> 四行逐行无标点制存原样（**何面**——页名即异文面第一枚；12 页无标点制闭域含本页；'
     '何面全快照只两文件有面断言；只登记不裁决；此页 V087 第一次立源——恰新建一枚）',
     WS_POEM),
    ('claim-bg-193-scene', 'source-quantangshi-511',
     '卷511 ===宮詞二首=== 块其一四行存原样（**河面**——与存储/json 逐字全同断言·V018 KNOWN 零重开；'
     '锚「===宮詞二首===」域[V018]只对照不引；其二「自倚能歌日」同块只登不入引）',
     VOL_POEM),
    ('claim-bg-193-city', 'source-ws-t300-193',
     'header title(链接面)+section(空值)+author(plain) 三行（title=[[ 恰 11 闭域含本页）；notes 反序行'
     '（恰 10 闭域含本页——50% 串他页在册只对照）；小写 category 三行（恰 4 闭域含本页——小写类目面'
     '第一枚；整理者动作不升格 V048）',
     join(WS_HDR, WS_NOTES, WS_CAT)),
    ('claim-bg-193-world', 'source-quantangshi-511',
     '曲调源出段三净句各恰一（同卷 vol511——**曲调源出面第一枚**；本事讲曲名由来只登不挪；与诗同卷'
     '断言在生成段）',
     join(VOL_Y1, VOL_Y2, VOL_Y3)),
    ('claim-bg-193-world', 'source-quantangshi-523',
     '韦庄酬张祜诗行「故國三千里」面+行末注**全引本诗四句**（**诗注全引第一枚**——注用何面；同卷酬答面'
     '不连不断；对照判决非史实因果）',
     join(V523_LINE, V523_NOTE)),
    ('claim-bg-193-person', 'source-quantangshi-523',
     '韦庄酬诗锚「**處士**」面（域空首引——张祜社会身份面只此一针；两史零面断言在生成段——不铸诗人'
     '史实背景行；注源复用零新建）',
     V523_ANCHOR),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 68 首·五绝四句 **1/1/1/1 每层一句**——V086 七绝同形制）；'
                 '史实句均有逐字引证；系年第六十二次判决（不考本诗系年——**零通鑑窗口**·无年标题断言；'
                 '零铸造不变量）；**恰新建 source 一枚**（source-ws-t300-193——V018 走 vol-raw 选本页'
                 '此前无源；audit 断言 INSERT 恰一枚/回滚恰删一枚；V082/V084/V085/V086 同型第五枚·'
                 '与 V083 零新建成两制）；**异文面页名第一枚**（选本页何面「一聲何滿子」+页名何滿子__張祜_'
                 '——何面全快照只两文件有面断言·河面「一聲河滿子」qts 恰三·三面逐字断言·只登记不裁决）；'
                 '四行逐行无标点制 12 页闭域含本页；ws 形制多面（title=[[ 恰 11/notes 反序恰 10/'
                 '**小写类目面第一枚** 恰 4/section 空值/author plain——V048 不升格）；**曲调源出面第一枚**'
                 '（同卷 vol511 宫妓死事三净句·只登不挪）+**诗注全引第一枚**（vol523 韦庄注全引本诗四句·'
                 '注用何面·{{*|}} 477 处只档扫）；**两史零面**（诚实记账新制——快照零面断言·不铸诗人史实'
                 '背景行·只登处士面域空首引）；净句七针通鑑/史部恰零；正文第二引第三十五例零重开；'
                 'KNOWN 零如实记录第四十三例（audit 反向断言）；判例关键语零入引文。' for k in BG}


DESC_EN = 'Zhang Hu\'s "Palace Words (I)" (work-t300-193) background layers (stage-D poem 68; five-character quatrain, four lines, 1/1/1/1 one line per layer — same shape as V086\'s quatrain). Dating verdict sixty-second: this migration has ZERO Tongjian windows — no year-head assertion at all (zero minting). NEW SOURCE, exactly one: source-ws-t300-193 (V018 established the text through volume vol511, vol-raw; the anthology page never had a source row) — fifth of its kind with V082/V084/V085/V086, paired against V083\'s zero into two regimes. VARIANT-READING-IN-THE-PAGE-NAME, first of its kind: the stored face (= selection-json) and volume vol511 read 河滿子, while the anthology page (何滿子__張祜_.txt) reads 何滿子 — and the PAGE NAME itself carries the variant reading (first time a page name bears a variant). The He-reading has face on exactly two files in the whole snapshot (this ws page, 3 occurrences + the vol523 Wei Zhuang note, 1 occurrence — asserted); the He-river reading 一聲河滿子 appears exactly three times in the qts (this poem\'s line + the tune-origin passage + another poem in the same volume). FOUR-LINE-UNPUNCTUATED page format (12-page closed set including this page). WS PAGE-LEVEL FORMAT FACES: title field is a wikilink (| title    = [[何滿子]], 11-page closed set), section field empty, notes line REVERSED ({{唐詩三百首}}{{Textquality|50%}}, 10-page closed set vs 47 normal-order), lowercase categories ([[category:何滿子]] etc., 4-page closed set — lowercase-category face first instance). TUNE-ORIGIN IN THE SAME VOLUME, first of its kind: the story behind the tune name (the palace woman asked to sing one song before execution — 乃歌《一聲河滿子》，亟立殞) sits in vol511 itself, the same volume as the poem; ledgered, never relocated (the story explains the tune\'s name, not this poem\'s palace woman). COMMENTARY QUOTING THE WHOLE POEM, first of its kind: Wei Zhuang\'s reply poem in vol523 ends its line with a note quoting all four lines of this very poem (and the note uses the He-reading — one of the two He-face files). PERSON: ZERO FACE IN THE TWO HISTORIES (honest-ledger new regime) — Zhang Hu has no biography in either dynastic history\'s literary section in the snapshot (asserted zero); no Qiu-note face either (it is a Du Fu commentary) — this migration therefore mints NO poet-history background rows and only ledger the "处士" (unofficial scholar) face from Wei Zhuang\'s reply-poem anchor (domain-empty first citation). KNOWN zero honestly recorded (forty-third instance); body use-ceiling thirty-fifth instance.'


def build():
    L = []
    A = L.append
    A("""-- V087：张祜《宮詞二首 一》(work-t300-193) 四层背景（阶段 D 第 68 首·异文面页名与诗注全引）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014、V015、V016、V017、V018、V020–V027、V032、V033、V035、V039、
--       V042、V047、V048、V049、V052、V053、V055–V086 已执行
--       （work-t300-193 与其 text-work-t300-193-ws 四行（version_code=vol-raw——V018 立此诗正文
--       走卷页路：底本 全唐詩/卷511，锚点「===宮詞二首===」恰一；存储四行=选本 json 两联=卷面
--       河面四行逐字全同（生成断言）；选本页何面四行逐行无标点制（12 页闭域）；
--       claim-t300-193-text 之 KNOWN 句读式「故國三千里，……雙淚落君前。」在册零重开不碰；
--       source-quantangshi-511（V018 立）、source-quantangshi-523（V018 立——本迁移再复用零新建）、
--       source-zizhi-tongjian-events（V014/V015 立）是既有行；
--       **本迁移恰新建一枚 source：source-ws-t300-193**（《唐詩三百首》选本页源——
--       audit 断言本文件恰一枚 poetry_source INSERT、回滚恰删此一枚）；
--       person-tang-zhang-hu 挂 PENDING 署名（V018）；判例在册句（V018 句读式与锚点语、V073
--       他页 50% notes 串——只对照不重开）。
--
-- 数据源（可复现）：emit_v087.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/何滿子__張祜_.txt（恰名页存在——**页名即异文面**；<poem> 四行逐行无标点何面制
--   （12 页闭域含本页）；title=[[ 链接面（11 页闭域）；notes 反序行（10 页闭域）；小写
--   category（4 页闭域）；{{唐朝作品}} 只登不升格）；全唐詩快照卷511（===宮詞二首=== 锚恰一
--   [V018] 只对照；其一四行河面=选本 json 逐字断言；其二「自倚能歌日」同块只登；**曲调源出段
--   三净句**——同卷 vol511）+卷523（韦庄酬张祜诗行恰一+行末注全引本诗四句恰一——**诗注全引
--   第一枚**；酬诗锚「處士」域空首引）、选本 json（第 193 首——题面「宮詞二首 一」全快照零面
--   断言）、V018 存储面重建三面账断言、fetch.log（卷511 14635/卷523 6824 chars 在册凭证只断言
--   不入引）+通鑑 75 卷/史部 14 文件负证（净句七针+「張祜」全零——**两史零面**核心断言）+
--   全唐詩负证（何面全快照只两文件；河面「一聲河滿子」恰三；两面各恰一）+既有迁移引文域逐句
--   查重——在册零重开、新源未立/复用源在册前提全部生成时断言。**本迁移零通鑑窗口**（无年标题
--   断言——系年第六十二次判决仍零铸造）。
--
-- 做：4 BACKGROUND content/claim/background + 6 组逐字引用（(claim,source) 主键每对恰一行）+
--   4 background_line（五绝四句 **1/1/1/1 每层一句**：scene→1 city→2 world→3 person→4，
--   绑 text-work-t300-193-ws 的 4 行）+ 恰新建 source 一枚（source-ws-t300-193）+
--   不碰 poetry_text_line。
-- 不做：**不新建除 ws-t300-193 外的任何 source**（audit 断言恰一枚、回滚恰删此一枚）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「页名承载异文，曲名源出在卷内，史部对诗人是零面」）：
--   * **异文面页名只登记不裁决**：何/河两式并列于快照两文件（ws 页+vol523 注 vs 存储/卷面），
--     页名「何滿子__張祜_」是维基文库整理者取何面为页名——整理者动作只登记，不裁正异；
--   * **曲调源出段只登不挪**：宫妓死事讲曲名由来，不讲本诗所写宫人之事——曲面与诗面两制；
--   * **诗注全引只登不挪**：韦庄注全引本诗四句是注家行为，注用何面——与存储河面不互证；
--   * V018 此首锚点语「===宮詞二首===」与句读式引文在册 [V018] 零重开——本迁移引其诗行
--     不引锚本身；
--   * **两史零面诚实记账**：快照无张祜传记面即无面——不铸诗人史实背景行、不从他书补面；
--     「处士」面只登不升（韦庄酬诗锚——同代酬答面史部不裁先后）；
--   * 本诗不考系年：**零通鑑窗口**——不主张本诗作于任何年（零铸造不变量）；
--   * notes-50% 串他页在册（V073 判例）——本页 notes 是反序面，只登记；页名消歧/title 链接/
--     小写 category/导航模板系整理者动作：非史料声明、不升格，V048 判例；
--   * 「通鉴无名/净句全零」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第四十三例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014–V018/V020–V027/V032/V033/V035/V039/V042/V047–V049/V052/V053/V055–V086
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 86，不含 87
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-193-%';             -- 空
--   SELECT id FROM poetry_source WHERE id = 'source-ws-t300-193';       -- 空（本迁移新建）
--   SELECT id FROM poetry_source WHERE id IN ('source-quantangshi-511',
--     'source-quantangshi-523');                                       -- 恰两行（全既有）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-193-ws';  -- 恰 4
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-193-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-193';                                  -- 4（1/1/1/1）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-193-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id = 'source-ws-t300-193'; -- 1
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-193'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-193';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-193-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V087_rollback.sql（按 id 全枚举删除；source 恰删 source-ws-t300-193 一枚——
--   本迁移新建（恰一枚，审计断言）；quantangshi-511/quantangshi-523 各系 V018 所立——绝不删；
--   work-t300-193 本体与其 text_line 4 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. 新建选本页源一枚（source-ws-t300-193——此诗选本页第一次立源） ----------')
    src = [{'id': 'source-ws-t300-193',
            'title': '维基文库《唐詩三百首》页面：何滿子（页名即异文面——首句消歧取何读法）',
            'author': None, 'edition': '维基文库《唐詩三百首》录入本',
            'url': 'https://zh.wikisource.org/wiki/' + PAGE,
            'rights_note': '维基文库录入本，公有领域古籍。本行由 emit_v087.py 对 /tmp/src-dl 快照逐字定位。此诗 V018 立正文用的是《御定全唐詩》卷511（source-quantangshi-511，version_code vol-raw，锚点「===宮詞二首===」恰一）——三面账：存储面（=选本 json）与卷面逐字全同（河面「一聲河滿子」），选本页四行逐行无标点制作何面「一聲何滿子」且页名本身取何读法（异文面页名第一枚——只登记不裁决）。header title=[[何滿子]] 链接面、section 空值、notes 反序 {{唐詩三百首}}{{Textquality|50%}}、小写 category——整理者动作只登记。核验状态保持 PENDING。',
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
            background_rows(BG, 'work-t300-193',
                            {'bg-193-scene': 'SCENE', 'bg-193-city': 'CITY',
                             'bg-193-world': 'WORLD', 'bg-193-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文 ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（五绝四句 1/1/1/1：scene→1 city→2 world→3 person→4） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-193-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(87, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        87, BG, CLAIMS, ['source-ws-t300-193'],
        ['-- V087 精确回滚：只删 V087 插入的行（id 全枚举）。source 恰删新建一枚——',
         '-- source-ws-t300-193（本迁移所立，恰一枚，审计断言）；quantangshi-511/523 各系 V018',
         '-- 所立——绝不删；work-t300-193 本体与其 text_line 4 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V087',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '故國三千里，……雙淚落君前。', ['V018']),
        ('本诗卷页锚点在册语(V018 引锚——本迁移只对照不重开前提)', '===宮詞二首===', ['V018']),
        ('本诗底本卷页源已立(V018 立——再复用前提)', 'source-quantangshi-511', None),
        ('酬诗卷页源已立(V018 立——复用前提)', 'source-quantangshi-523', None),
        ('本迁移 content id 未立前提', 'bg-193-scene', [])):
    _mode = 'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('选本页 poem 四行何面(无标点制)', WS_POEM),
        ('header title链接+section空值+author plain 三行', WS_HDR),
        ('notes 反序整行', WS_NOTES),
        ('小写 category 三行', WS_CAT),
        ('卷511 宫词二首其一四行河面', VOL_POEM),
        ('卷511 曲调源出段 亟立殞句', VOL_Y1),
        ('卷511 曲调源出段 脈尚溫句', VOL_Y2),
        ('卷511 曲调源出段 請對上歌句', VOL_Y3),
        ('卷523 韦庄酬诗行', V523_LINE),
        ('卷523 处士诗曰全引注(诗注全引第一枚)', V523_NOTE),
        ('卷523 酬诗锚处士面(域空首引)', V523_ANCHOR)):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_HDR, WS_NOTES, WS_CAT, VOL_POEM,
              VOL_Y1, VOL_Y2, VOL_Y3, V523_LINE, V523_NOTE, V523_ANCHOR]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：两面要素各入其源引文；何面零串入卷页引文
    ws_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-193-scene' and s == 'source-ws-t300-193')
    v511_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-193-scene' and s == 'source-quantangshi-511')
    for tok in ('故國三千里', '一聲何滿子', '雙淚落君前'):
        if tok not in ws_s:
            bad.append(f'选本面要素「{tok}」未入 SCENE 选本引文（何面硬卡）')
    for tok in ('故國三千里，深宮二十年。', '一聲河滿子，雙淚落君前。'):
        if tok not in v511_s:
            bad.append(f'卷页面要素「{tok[:16]}…」未入 SCENE 卷页引文（河面=存储逐字全同硬卡）')
    if '何滿子' in v511_s:
        bad.append('何面混入卷511 引文——各面各从其录硬断言失效')
    if '故國三千里，……雙淚落君前。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样面，句读式不重开')
    if '===宮詞二首===' in cited:
        bad.append('V018 在册锚点语重开了——锚只对照不入引')
    # CITY：形制件入引；不升格声明入 locator
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-193-city' and s == 'source-ws-t300-193')
    for tok in ('| title    = [[何滿子]]', '| author   = 張祜',
                '{{唐詩三百首}}{{Textquality|50%}}', '[[category:何滿子]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（闭域判决硬卡）')
    _c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-193-city' and s == 'source-ws-t300-193')
    if '不升格' not in _c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    # WORLD：源出段三句+韦庄两面入引；不连不断声明入 locator
    w511 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-193-world' and s == 'source-quantangshi-511')
    for tok in ('乃歌《一聲河滿子》，亟立殞。', '脈尚溫而腸已絕。', '請對上歌一曲以泄其憤'):
        if tok not in w511:
            bad.append(f'WORLD 曲调源出段缺要素「{tok[:14]}」（同卷源出面三句硬卡）')
    w523 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-193-world' and s == 'source-quantangshi-523')
    for tok in ('可憐故國三千里，虛唱歌詞滿六宮。', '處士詩曰：「故國三千里'):
        if tok not in w523:
            bad.append(f'WORLD 韦庄面缺要素「{tok[:16]}」（酬答面+诗注全引硬卡）')
    w523_loc = next(loc for c, src, loc, _ in CITATIONS if c == 'claim-bg-193-world' and src == 'source-quantangshi-523')
    if '不连不断' not in w523_loc:
        bad.append('WORLD 韦庄 locator 须含「不连不断」声明（同代酬答面史部不裁先后）')
    # PERSON：处士锚入引；不铸诗人史实背景行声明入 locator
    p523 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-193-person' and s == 'source-quantangshi-523')
    if '處士見寄長句四韻' not in p523:
        bad.append('PERSON 处士面锚未入引文（域空首引硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-193-person' and s == 'source-quantangshi-523')
    if '不铸诗人史实背景行' not in p_loc:
        bad.append('PERSON locator 须含「不铸诗人史实背景行」声明（两史零面诚实记账）')
    # 判例只引不重开
    check_not_reopen(cited, (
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
        '王昌齡者，進士登第，補秘書省，校書郎。', '不護細行，屢見貶斥，卒。'), bad)
    check_shape(BG_LINES, {'bg-193-scene': (1,), 'bg-193-city': (2,),
                           'bg-193-world': (3,), 'bg-193-person': (4,)}, bad)
    check_bgline_count(sql, 'text-work-t300-193-ws', 4, bad)
    # 恰新建 source 一枚（正反断言；两复用源零删除）
    check_sources(sql, rb, ['source-ws-t300-193'],
                  ('source-quantangshi-511', 'source-quantangshi-523'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=6)
    check_no_cast(sql, ('work-t300-193',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '异文面页名第一枚',        # SCENE
        '只登记不裁决',            # SCENE
        '正文第二引第三十五例',    # SCENE
        '恰新建 source 一枚',      # CITY
        '小写类目面第一枚',        # CITY
        '不升格',                  # CITY V048
        '曲调源出面第一枚',        # WORLD
        '诗注全引第一枚',          # WORLD
        '不连不断',                # WORLD
        '零通鑑窗口',              # WORLD
        '两史零面',                # PERSON
        '不铸诗人史实背景行',      # PERSON
        '处士面',                  # PERSON
        'KNOWN 零如实记录第四十三例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 87, bad)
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
        print(f'dry-run: sql {len(sql)} B, rollback {len(rb)} B — 引文 11 切片逐字过审且全部进引文；'
              f'V018 存储四行=选本 json 两联逐字断言+卷511 河面四行=json 两联逐字全同断言'
              f'（V018 KNOWN 面三面对齐）+选本页何面四行逐行无标点断言（**异文面页名第一枚**'
              f'——何面全快照只两文件有面断言·河面「一聲河滿子」qts 恰三断言）+json 题面「宮詞二首 '
              f'一」全快照零面断言；**零通鑑窗口**（无年标题断言——系年第六十二次零铸造）；负证'
              f'机器复查四层（通鉴/史部净句七针+「張祜」全零——两史零面核心断言+全唐詩何面只两文件/'
              f'河面恰三/两面各恰一与其二同块恰一+ws320 四行无标点制恰 12 页含本页+notes 反序恰 10'
              f'+title=[[ 恰 11+小写 category 恰 4+何滿子页名恰一页+故國三千里只此页+其二 ws 零页面'
              f'+裸 poem 制断言+fetch 511/523 在册行断言，快照变动即中止）；前提全库查重硬卡五件'
              f'（V018 句读式/锚点语域 [V018]/quantangshi-511+523 复用在册/bg-193-scene 未立）'
              f'+十一首引句零域断言；SCENE 两面要素入引+何面零串入卷页引文硬断言+V018 句读式与锚'
              f'零入引断言；CITY 四形制件入引+不升格声明入 locator；WORLD 源出段三句+韦庄两面入引'
              f'+不连不断声明入 locator；PERSON 处士锚入引+不铸诗人史实背景行声明入 locator；'
              f'判例只引不重开断言（含 V018/V073/V081–V086 诸句在内）；五绝四句 1/1/1/1 形制断言'
              f'（V086 七绝同形制）；零 KNOWN 反向断言；**恰新建 source 正反断言（INSERT 恰一枚/'
              f'回滚恰删此一枚）+两既有源零删除断言**；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
