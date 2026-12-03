#!/usr/bin/env python3
"""阶段 D 第 88 首：生成 V107——《行宮》(work-t300-047, 署名元稹·V018 已立·页面路) 四层背景。

**同文两立（判例第一枚）**：选本自己收了两首同一诗——009《故行宮》王建（json[8]，V018 走 vol301 卷面路，
锚「卷301_23故行宮王建」）与 047《行宮》元稹（json[46]，V018 走页面路）。两套 work/text/claims 的存储四行
**逐字节全同**（机器断言）——选本的双重遗产我们照立两尊，不合并、不裁决。

**无行断链态（断链谱系第二态）**：本页自书 from=全唐詩/卷410，而 fetch.log 全文件中「410」零行——
不同于卷404/130/435 的「FAILED 恰一」，410 是**连尝试记录都没有**的无行态。缺卷六（130/162/404/410/435/670）
两态各三断言——断链也有账，账有两种记法。

**一作面（署名存疑判例）**：页注直书「一作王建詩」；且「一作王建詩」在 qts 恰一落点是温庭筠集另一首
（vol578 經李徵君故居）——疑词不专属此诗，词账不得并计。史部「王建」七面全是晚唐军阀/ parse 面
（xts190 六面軍中语境+xts200 一面「先王建都」parse——诗人标记零复查），诗人王建在正史无传，藏在同名之下。

**零枚新建源（第十例）**：ws-047/quantangshi-301/tongjian 三源复用。KNOWN 零如实记录第六十三例。

用法: python3 -I emit_v107.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '行宮.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V301 = SNAP.qts['vol301.txt']
V578 = SNAP.qts['vol578.txt']
TJ221 = SNAP.tj['tj-221.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>\n寥落古行宮', '閑坐說玄宗。\n</poem>',
                        'ws 选本页 <poem> 四行标点面（零 {{另|}} 标记断言——锚各恰一）')
WS_TIMES = slice_between(WS, '|times=唐', '|type=詩',
                         'ws 页老式 header 参数行（|times=/|from=卷410/|type= 三件一行——恰 2 页闭域）')
WS_NOTES = slice_between(WS, '| notes    ={{Textquality|75%}}', '一作王建詩',
                         'ws 页注面（75% 评级紧接「一作王建詩」署名存疑——恰一）')
V301_BLOCK = slice_between(V301, '《故行宮》王建', '閑坐說玄宗。',
                           'vol301 王建《故行宮》原始块面（题名+缩进四行——V018 只立过归一化锚与句读式，此原面首引）')
TJ_XQ = slice_between(TJ221, '上皇愛興慶宮', '即居之。',
                      '通鑑上元元年 「上皇愛興慶宮，自蜀歸，即居之」面（window 上元）')
TJ_GR = slice_between(TJ221, '陳玄禮、高力士及舊宮人皆不能留左右。', '陳玄禮、高力士及舊宮人皆不能留左右。',
                      '通鑑上元元年 李輔國遷上皇後「陳玄禮、高力士及舊宮人皆不能留左右」面（舊宮人 tj 恰一）')

# ---------- V018 存储面重建（009/047 同文两立逐字节全同=json 双收断言） ----------
def _stored(work):
    rows = re.findall(rf"SELECT 'text-work-{work}-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
    if len(rows) != 4:
        raise SystemExit(f'V018 {work} 存储面不是四行——存储面账须重估')
    return [c for _, c in sorted(rows, key=lambda x: int(x[0]))]
_st09 = _stored('t300-009')
_st47 = _stored('t300-047')
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))
if _sel[8]['title'] != '故行宮' or _sel[8]['author'] != '王建':
    raise SystemExit('选本 009 题面/作者面变了——同文两立断言须重估')
if _sel[46]['title'] != '行宮' or _sel[46]['author'] != '元稹':
    raise SystemExit('选本 047 题面/作者面变了——题面账须重估')
if _st09 != _st47:
    raise SystemExit('009/047 存储四行不再逐字节全同——同文两立判例地基失效')
if [''.join(_st47[i:i + 2]) for i in range(0, 4, 2)] != _sel[46]['paragraphs']:
    raise SystemExit('存储两两相连 != 选本 json 两段——存储面即选本 json 面断言失效')
if [''.join(_st09[i:i + 2]) for i in range(0, 4, 2)] != _sel[8]['paragraphs']:
    raise SystemExit('009 存储两两相连 != 选本 json[8] 两段——两立各对 json 断言失效')
_wface = re.search(r'<poem>\n(.*?)\n</poem>', WS, re.S).group(1)
if WS.count('{{另|') != 0:
    raise SystemExit('页面出现校记标记——本页零标记面断言须重估')
_half = [p.strip() for ln in _wface.splitlines() for p in re.split(r'(?<=，)|(?<=。)', ln) if p.strip()]
if _half != _st47:
    raise SystemExit('页面拆半不再与存储四行逐字全同——存储=页面断言失效')
if WS.count('一作王建詩') != 1:
    raise SystemExit('页注一作面变了——署名存疑判例须重估')

# ---------- 无行断链态机器断言 ----------
if SNAP.fetch.count('410') != 0:
    raise SystemExit('fetch.log 出现「410」——无行断链态断言失效（判例地基）')
if 'vol410.txt' in SNAP.qts:
    raise SystemExit('vol410 竟在册——断链断言须重估')
_FAILED = ('卷130: FAILED', '卷404: FAILED', '卷435: FAILED')
for l in _FAILED:
    if SNAP.fetch.count(l) != 1:
        raise SystemExit(f'缺卷 FAILED 账变了（{l}）——两态闭域断言须重估')
for v in ('162', '410', '670'):
    if SNAP.fetch.count(f'卷{v}') != 0 or f'vol{v}.txt' in SNAP.qts:
        raise SystemExit(f'缺卷无行态账变了（卷{v}）——两态闭域断言须重估')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
_allws = SNAP.ws and ''.join(SNAP.ws.values())
# ① 疑词撞面：「一作王建詩」qts恰一（vol578 温集另一首）/ws恰一（本页）
if _allq.count('一作王建詩') != 1 or V578.count('一作王建詩') != 1:
    raise SystemExit('「一作王建詩」qts 恰一落点 vol578 账变了——疑词撞面断言须重估')
if V301.count('一作王建詩') != 0 or _allws.count('一作王建詩') != 1:
    raise SystemExit('疑词 ws/vol301 账变了——疑词不专属此诗断言须重估')
# ② 白頭宮女：只在王建块里一面在册
if _allq.count('白頭宮女') != 1 or _alltj.count('白頭宮女') != 0 or _hist.count('白頭宮女') != 0 or _allws.count('白頭宮女') != 1:
    raise SystemExit('「白頭宮女」词账（qts1/tj0/hist0/ws1）变了——诗中人的快照账须重估')
# ③ 舊宮人：tj 恰一
if _alltj.count('舊宮人') != 1 or _hist.count('舊宮人') != 0 or _allws.count('舊宮人') != 0 or _allq.count('舊宮人') != 3:
    raise SystemExit('「舊宮人」词账（qts3/tj恰一/hist0/ws0）变了——史面恰一断言须重估')
# ④ 興慶宮/玄宗/上皇 大词只登账
if _alltj.count('興慶宮') != 19 or _alltj.count('玄宗') != 73 or _hist.count('玄宗') != 51:
    raise SystemExit('大词账（興慶宮 19/玄宗 tj73 hist51）变了——只登账断言须重估')
# ⑤ 王建撞名机器复查：史部落点全是晚唐军阀语境，诗人标记零；一面是「先王建都」parse
_wj_hist = sorted(n for n, t in SNAP.hist.items() if '王建' in t)
if _wj_hist != ['xts-卷190.txt', 'xts-卷200.txt'] or SNAP.hist['xts-卷190.txt'].count('王建') != 6:
    raise SystemExit('「王建」史部落点变了——撞名断言须重估')
for _n, _t in SNAP.hist.items():
    if not _n.startswith(('jts-', 'xts-')):
        continue
    for _m in re.finditer('王建', _t):
        _w = _t[max(0, _m.start() - 200):_m.start() + 200]
        if any(k in _w for k in ('詩人', '宮詞', '樂府', '張籍', '能詩', '善詩', '詩一首')):
            raise SystemExit(f'{_n} 王建 200 字邻域出现诗人标记——撞名断言（史部无诗人王建）须重估')
if '先王建都' not in SNAP.hist['xts-卷200.txt']:
    raise SystemExit('xts200 王建不再是「先王建都」parse 面——parse 面拆账须重估')
_wj_tj = sorted(int(n.split('-')[1].split('.')[0]) for n, t in SNAP.tj.items() if '王建' in t)
if min(_wj_tj) != 254:
    raise SystemExit('王建通鑑面时代账（最早卷 254）变了——时代分离断言须重估')
if _allq.count('王建') != 146 or _alltj.count('王建') != 107 or _hist.count('王建') != 7 or _allws.count('王建') != 2:
    raise SystemExit('「王建」词账（qts146/tj107/hist7/ws2）变了——撞名词账须重估')
# ⑥ 页装置闭域账
_ntimes = sum(1 for t in SNAP.ws.values() if '|times=' in t)
_nzuosh = sum(1 for t in SNAP.ws.values() if re.search(r'\|\s*notes\s*=[^\n]*一作\S{1,6}詩', t))
_ntang = sum(1 for t in SNAP.ws.values() if '[[Category:唐詩]]' in t)
_nwue = sum(1 for t in SNAP.ws.values() if '[[Category:五言絕句]]' in t)
if _ntimes != 2 or _nzuosh != 3 or _ntang != 255 or _nwue != 23:
    raise SystemExit(f'ws 装置闭域账变了（|times= 页 {_ntimes}/notes一作X詩 页 {_nzuosh}/'
                     f'Category:唐詩 {_ntang}/五言絕句 {_nwue}）')
# ⑦ 底本在册：卷301 fetch 恰一行（不断链）
if SNAP.fetch.count('全唐詩/卷301 -> vol301.txt 9341 chars') != 1:
    raise SystemExit('fetch.log 卷301 在册行变了——009 底本在册断言失效')

# ---------- 通鉴窗口断言 ----------
window(TJ221, TJ_XQ, '上元')
window(TJ221, TJ_GR, '上元')

# ---------- 前提全库查重 ----------
PREM = Premises(exclude_prefixes=('V107',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want, _mode in (
        ('047 存储句在册(V018 句读式一引——零重开前提)', '寥落古行宮，……閑坐說玄宗。', ['V018'], 'excerpt'),
        ('009 同文在册(V018 009 锚引——同文两立前提)', '卷301_23故行宮王建', ['V018'], 'excerpt'),
        ('301 卷源已立(V018 立——复用前提)', 'source-quantangshi-301', None, 'whole'),
        ('047 页源已立(V018 页面路立——复用零新建)', 'source-ws-t300-047', None, 'whole'),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None, 'whole'),
        ('署名人物面已立(V018 立 PENDING——复用零重开前提·元稹)', 'person-tang-yuan-zhen', None, 'whole'),
        ('另一署名面已立(V018 立 PENDING——两立人物面前提)', 'person-tang-wang-jian', None, 'whole'),
        ('本迁移 content id 未立前提', 'bg-047-scene', [], 'whole')):
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        PREM.must_be_first(_premise, _needle)
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 面首行针(域空首引)', '<poem>\n寥落古行宮'),
        ('ws poem 面尾针(域空首引——存證)', '閑坐說玄宗。\n</poem>'),
        ('ws 老式 header 针(域空首引——恰 2 页闭域)', '|times=唐'),
        ('ws 老式 header 尾针(域空首引——存證)', '|type=詩'),
        ('ws 一作存疑针(域空首引——一作面判例)', '一作王建詩'),
        ('vol301 原块题面针(域空首引——V018 只立归一化锚)', '《故行宮》王建'),
        ('通鑑 上皇愛興慶宮针(域空首引——WORLD 面)', '上皇愛興慶宮'),
        ('通鑑 舊宮人针(域空首引——恰一史面)', '陳玄禮、高力士及舊宮人皆不能留左右')):
    PREM.must_be_first(_first, _needle)

# ---------- 四层背景正文 ----------
BG = {
    'bg-047-scene':
        '**同文两立（判例第一枚）**：选本自己收了两首同一诗——009《故行宮》署名王建、047《行宮》署名元稹，'
        'json 双收断言（[8]/[46] 两段两两相连各对存储断言）；两套 work/text/claims 的存储四行**逐字节全同**'
        '机器断言——**选本的双重遗产照立两尊，不合并、不裁决**。本页 <poem> 面零校记标记断言+拆半==存储断言；'
        'vol301 王建块面首引断言（V018 只在 009 名下立过归一化锚「卷301_23故行宮王建」与句读式——原块面'
        '「《故行宮》王建」今首引，句读式零重开硬断言）。**正文第二引第五十五例**：V018 句读式'
        '「寥落古行宮，……閑坐說玄宗。」在册零重开不碰。四句绝句形制 **1/1/1/1**',
    'bg-047-city':
        '**无行断链态（断链谱系第二态）**：本页自书 from=全唐詩/卷410，而 fetch.log 全文「410」**零行**断言+ '
        'vol410 不在快照断言——不同于卷404 的「FAILED 恰一」（V106 自证断链第一态），410 是**连尝试记录都'
        '没有**的无行态；缺卷六闭域：FAILED 态恰三（130/404/435）+无行态恰三（162/410/670）断言——断链也有'
        '账，账有两种记法。页老式 header 参数行（|times=唐/|from=/|type= 一行三件）**恰 2 页闭域**断言；'
        '类目两行**有**类目断言（Category:唐詩 恰 255 页/五言絕句 恰 23 页闭域——类目针 V065/V079/V059 已引'
        '在先只登账零重开）。**零枚新建源（第十例）**：ws-047/quantangshi-301/tongjian 三源复用（回滚零删源'
        '断言）；009 底本卷301 在册恰一行断言（不断链）',
    'bg-047-world':
        '**詩里閑坐的宮女，史里被遣散的舊宮人**：通鑑上元元年两面首引——「上皇愛興慶宮，自蜀歸，即居之」+'
        '李輔國遷上皇後「陳玄禮、高力士及舊宮人皆不能留左右」（舊宮人 tj 全快照**恰一**断言·window 上元断言·'
        '只立该段纪年）。詩的白頭宮女所說之「玄宗」，通鑑里的正式身份是**上皇**——被安置、被遷居、侍衛被撤的'
        '上皇（興慶宮 tj 恰 19 页/玄宗 tj73/hist51 大词只登账断言）。词账对照：白頭宮女 qts1/tj0/hist0/ws1'
        '——詩中人只在詩里在册断言。坐标对照不坐实：宮女的閑坐不是通鑑那一行的注脚。系年第八十二次判决：'
        '本诗零窗口立年——**零铸造不变量**（通鑑面自有年，诗不借）',
    'bg-047-person':
        '**一作面（署名存疑判例）**：页注直书「一作王建詩」断言——署名存疑写在页面上；notes 内「一作X詩」式'
        '**恰 3 页闭域**断言（春思/行宮/過香積寺）。疑词不专属此诗：「一作王建詩」qts 恰一落点是**温庭筠集另'
        '一首**（vol578 經李徵君故居注面）断言——词账不得并计（本诗名下 qts 零此式）。**撞名谱系**：史部「王建」'
        '恰两卷七面断言全是晚唐军阀语境（xts190 六面節度使/將/軍）+一面「先王建都」parse 断言——**诗人王建在'
        '两唐书无传**（七面 ±200 字窗诗人标记零复查断言）；通鑑王建面时代最早卷 254（晚唐）——与诗人时代分离'
        '断言。两署名 person-tang-yuan-zhen / person-tang-wang-jian 俱 V018 已立 PENDING 照登零重开断言——'
        '归属之争不由本迁移判决。KNOWN 零如实记录第六十三例（audit 反向断言）',
}

BG_LINES = {'bg-047-scene': (1,), 'bg-047-city': (2,),
            'bg-047-world': (3,), 'bg-047-person': (4,)}
BG_AUDIENCE = {'bg-047-scene': 'PRIMARY', 'bg-047-city': 'JUNIOR',
               'bg-047-world': 'SENIOR', 'bg-047-person': 'JUNIOR'}
BG_TITLES = {
    'bg-047-scene': '眼前：同一首诗，选本收了两遍',
    'bg-047-city': '这座城：页上写的底本，连尝试记录都没有',
    'bg-047-world': '这个天下：宫女说的玄宗，史书里叫上皇',
    'bg-047-person': '这个人：一作王建——史书里的王建不是他',
}
CLAIMS = {
    'claim-bg-047-scene': ('FACT', 'LIKELY',
        '同文两立（判例第一枚）：json 双收断言（[8] 故行宮王建/[46] 行宮元稹）+两套存储四行逐字节全同机器'
        '断言——双重遗产照立两尊不合并不裁决；页面零校记标记断言+拆半==存储断言；vol301 王建原块面首引'
        '（V018 归一化锚/句读式在册零重开）；正文第二引第五十五例；四句 1/1/1/1'),
    'claim-bg-047-city': ('FACT', 'LIKELY',
        '无行断链态（断链谱系第二态）：页自书 from=卷410 而 fetch 全文「410」零行断言+vol410 不在快照断言；'
        '缺卷六闭域两态各三断言（FAILED 130/404/435+无行 162/410/670）；老式 header |times=/|type= 恰 2 页'
        '闭域断言；类目 255/23 页闭域已引只登账；零枚新建源（第十例——三源复用回滚零删源断言）；卷301 在册'
        '恰一行不断链断言'),
    'claim-bg-047-world': ('FACT', 'LIKELY',
        '通鑑上元元年两面首引（上皇愛興慶宮/舊宮人不能留左右——舊宮人 tj 恰一断言·window 上元·只立该段纪年）；'
        '白頭宮女词账 qts1/tj0/hist0/ws1（詩中人只在詩里在册）；大词只登账（興慶宮 19/玄宗 tj73 hist51）；'
        '坐标对照不坐实断言；系年第八十二次判决·零铸造不变量'),
    'claim-bg-047-person': ('FACT', 'LIKELY',
        '一作面（署名存疑判例）：页注「一作王建詩」恰一断言+notes 一作X詩 恰 3 页闭域断言；疑词不专属：qts'
        '恰一落点 vol578 温集另一首断言（本诗名下 qts 零此式）；撞名谱系：史部王建恰两卷七面全军阀语境+'
        '「先王建都」parse 断言·诗人标记零复查·通鑑王建最早卷 254 时代分离断言；两署名 PENDING 照登零重开；'
        'KNOWN 零如实记录第六十三例'),
}
CITATIONS = [
    ('claim-bg-047-scene', 'source-quantangshi-301',
     'vol301 王建《故行宮》原始块面（题名+缩进四行——009 名下 V018 只立归一化锚与句读式，原块面首引断言在'
     '生成段；同文两立逐字节全同断言在生成段；本源 V018 已立——复用零新建）',
     V301_BLOCK),
    ('claim-bg-047-scene', 'source-ws-t300-047',
     '选本页 <poem> 四行标点面（零 {{另|}} 标记断言见生成段——与 vol301 块拆半互证逐字节全同；页源 V018 '
     '已立——复用零新建；V018 句读式在册零重开不碰）',
     WS_POEM),
    ('claim-bg-047-city', 'source-ws-t300-047',
     '页老式 header 参数行（|times=唐|from=全唐詩/卷410|type=詩——恰 2 页闭域断言+无行断链态 fetch 凭证在'
     '生成段；类目两行只登账不引入断言见生成段）',
     WS_TIMES),
    ('claim-bg-047-world', 'source-zizhi-tongjian-events',
     '通鑑上元元年两面：「上皇愛興慶宮，自蜀歸，即居之」……李輔國遷上皇后「陳玄禮、高力士及舊宮人皆不能留'
     '左右」（舊宮人 tj 恰一断言在生成段；window 上元断言·只立该段纪年；与詩的白頭宮女只作坐标对照不坐实'
     '断言；本源 V015 已立——复用零新建）',
     join(TJ_XQ, TJ_GR)),
    ('claim-bg-047-person', 'source-ws-t300-047',
     '页注面（75% 评级紧接「一作王建詩」——一作面判例恰一断言；疑词撞面 qts 落点 vol578 只登账不引入断言'
     '见生成段；两署名 PENDING 照登断言见生成段）',
     WS_NOTES),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 88 首·四句绝句 **1/1/1/1**）；史实句均有逐字引证；**同文两立'
                 '（判例第一枚）**：选本自收两首同一诗——009《故行宮》王建与 047《行宮》元稹（json 双收断言）'
                 '——两套存储四行逐字节全同机器断言，双重遗产照立两尊不合并不裁决；vol301 王建原块面'
                 '「《故行宮》王建…」首引（V018 只立归一化锚与句读式——零重开）；**无行断链态（断链谱系'
                 '第二态）**：页自书 from=全唐詩/卷410 而 fetch.log 全文「410」零行断言（不同于 V106 卷404 的'
                 'FAILED 恰一态）；缺卷六闭域两态各三断言（FAILED 130/404/435+无行 162/410/670）；页老式 '
                 'header |times=/|from=/|type= 恰 2 页闭域断言；**詩里閑坐的宮女，史里被遣散的舊宮人**：'
                 '通鑑上元元年两面首引（舊宮人 tj 恰一断言·window 上元·只立该段纪年）——宮女說的玄宗在史'
                 '里的身份是被安置被迁的上皇（興慶宮 19/玄宗 tj73/hist51 大词只登账）；白頭宮女 qts1/tj0/'
                 'hist0/ws1——詩中人只在詩里在册断言；**一作面（署名存疑判例）**：页注直书「一作王建詩」'
                 '（notes 一作X詩 恰 3 页闭域）+疑词不专属断言（qts 恰一落点 vol578 温集另一首——本诗名下'
                 'qts 零此式）+撞名谱系断言（史部王建恰两卷七面全晚唐军阀语境+一面「先王建都」parse——诗人'
                 '王建两唐书无传·200 字窗诗人标记零复查·通鑑王建最早卷 254 时代分离）；两署名 PENDING 照登'
                 '零重开；正文第二引第五十五例零重开；**零枚新建源（第十例）**（三源复用——回滚零删源断言·'
                 '卷301 在册恰一行不断链）；KNOWN 零如实记录第六十三例（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'The "Traveling Palace" (work-t300-047; attributed 元稹 here) background layers (stage-D poem 88; quatrain, bgline 1/1/1/1). Dating verdict eighty-second: zero windows for the poem — the Tongjian faces carry their own year (上元 1), the poem borrows none — zero minting. THE SAME POEM ENTHRONED TWICE (first precedent): the anthology itself carries this poem twice — 009 "Former Traveling Palace" under Wang Jian and 047 "Traveling Palace" under Yuan Zhen; the two stored quatrains are byte-for-byte identical (machine-asserted) — we enthrone both copies of the double inheritance without merging or adjudicating. THE ABSENT-TRY BROKEN LINK (second state): the page self-declares from=juan-410, and the fetch log contains ZERO occurrences of "410" — not even a FAILED attempt (contrast juan-404 in V106, which has exactly one FAILED line); the six missing volumes split into exactly three FAILED-state + exactly three no-line-state — broken links also have a ledger, kept in two hands. WORLD: the palace woman idling in the poem versus the dismissed old palace people of Tongjian (上元 1: the Retired Emperor loves Xingqing Palace and dwells there after returning from Shu; after Li Fuguo\'s coup Chen Xuanli, Gao Lishi and the old palace people can no longer stay by his side — 舊宮人 exactly one face in the whole tongjian, window, only that segment dated); the 玄宗 the woman talks about is, in history, the shanghuang — big words registered without quoting (興慶宮 19, 玄宗 tj73/hist51); 白頭宮女 exists in the snapshot only inside the poems. THE "SOME SAY WANG JIAN" FACE (signature-doubt precedent): the page note openly says 一作王建詩; the phrase 一作王建詩 appears exactly once in the collection — under Wen Tingyun\'s different poem (vol578), so the doubt-phrase is not exclusive and ledgers must not merge; and the name collision: the history departments\' Wang Jian (7 faces, xts190 warlord context + one 先王建都 parse) is never the poet (zero poet-tags within 200-char windows; earliest tongjian volume 254 — era-separated). Both person nodes stand PENDING since V018; the attribution fight is not this migration\'s verdict. ZERO NEW SOURCES (tenth instance; rollback deletes no source). Body use-ceiling fifty-fifth. KNOWN zero honestly recorded (sixty-third instance).'


def build():
    L = []
    A = L.append
    A("""-- V107：《行宮》(work-t300-047·署名元稹) 四层背景（阶段 D 第 88 首·同文两立·无行断链态·一作面）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V106 已执行
--       （work-t300-047 与其 text-work-t300-047-ws 四行（version_code=ws-raw——V018 立此诗走**页面路**：
--       页源 source-ws-t300-047 已 V018 立（edition 字段记着底本 全唐詩/卷410|type=詩）——**本迁移零枚
--       新建**（第十例）；**同文两立**：work-t300-009《故行宮》王建走 vol301 卷面路（source-quantangshi-301
--       已立在册——复用），两套存储四行逐字节全同断言（生成时硬断言——选本 json 双收 [8]/[46]）；
--       claim-t300-047-text 之 KNOWN 句读式「寥落古行宮，……閑坐說玄宗。」在册零重开不碰（009 名下同款
--       句读式亦在册零重开不碰）；claim-t300-009 之锚引「卷301_23故行宮王建」在册零重开不碰（本迁移引
--       vol301 原块面「《故行宮》王建…」——归一化锚与原块面两本账）；source-zizhi-tongjian-events
--       （V015 立——复用上元元年两面）；person-tang-yuan-zhen（V018 立·V106 复用——PENDING 照登）；
--       person-tang-wang-jian（V018 立——PENDING 照登零重开）；判例在册句（V018 009/047 两引、045/028/036/
--       037/189/048 句读式、V077 梨花段与金昌緒诸面、V101–V106 诸面、V015 本紀馬嵬段、V016 传面、类目针
--       V065/V079/V059——只对照不重开）。
--
-- 数据源（可复现）：emit_v107.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/行宮.txt（老式 header |times=/|from=卷410/|type= 面+notes「一作王建詩」面+<poem> 四行零标记面）
--   +全唐詩快照卷301（王建《故行宮》原始块面——009 底本在册）+vol578（温集「一作王建詩」撞面只登账）
--   +通鑑 tj-221（上元元年「上皇愛興慶宮…」+「…舊宮人皆不能留左右」——window 上元断言）
--   +选本 json（第 009 与 045…46 首——双收断言）+V018 存储面重建（009/047 逐字节全同=json 两段断言）
--   +fetch.log（「410」零行——无行断链态断言；缺卷六两态各三闭域；卷301 在册恰一行）+负证（一作王建詩
--   qts恰一落点 vol578·白頭宮女 qts1/tj0/hist0/ws1·舊宮人 qts3/tj恰一/hist0/ws0·王建史部七面军阀语境+
--   parse 面复查·王建 tj 最早卷 254·词账 qts146/tj107/hist7/ws2·装置闭域 2/3/255/23）+既有迁移引文域
--   逐句查重——在册零重开、复用三源在册前提全部生成时断言。**系年第八十二次判决**：本诗零窗口立年——
--   通鑑面自有年（上元元年），诗不借——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（SCENE vol301 原块面+页面 <poem> 面两立对；
--   CITY 老式 header 参数行；WORLD 通鑑上元元年两面；PERSON 页注一作面）+ 4 background_line（四句绝句
--   **1/1/1/1**：scene→1 city→2 world→3 person→4，绑 text-work-t300-047-ws 的 4 行）
--   + **零枚新建 source**（第十例——三源复用）+ 不碰 poetry_text_line。
-- 不做：**不新建任何 source**（ws-047/quantangshi-301/tongjian 三源复用）；**不给诗铸 time.span、不写
--   event.name、不挂 written_during、零 poetry_relation 行**——见下；**不合并 009/047、不裁决署名**——见下。
--
-- 诚实边界（这首的边界是「选本收了它两遍、底本连尝试都没有、署名页上带一作」）：
--   * **两立不合并**：009/047 各是完整一尊——选本的账由两套在册面各自承载，合并才是造假；
--   * **归一化锚≠原块面**：V018 的锚串是归一化写法，本迁移引的是卷页原始块面——两本账并存；
--   * **无行态不判原因**：fetch 无 410 行=抓取史的一页空白——不猜为何无行，只登零行事实；
--   * **一作照登不裁决**：「一作王建詩」是页面存疑面——归属之争不由本迁移判决，两 PENDING 照登；
--   * **撞名不并账**：史部王建（军阀/parse）与诗人王建是两个账主——词账分登绝不混引；
--   * **通鑑两面不坐实宫女的闲坐**：被遣散的舊宮人是史面坐标，不是詩中宮女的注脚；
--   * KNOWN 零如实记录（第六十三例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V106
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 106，不含 107
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-047-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-047','source-quantangshi-301',
--     'source-zizhi-tongjian-events');                                   -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-047-ws';  -- 恰 4
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-047-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-047';                                  -- 4（1/1/1/1 绑四行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-047-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_citation WHERE claim_id LIKE 'claim-bg-047-%';  -- 5
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-047'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-047';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-047-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V107_rollback.sql（按 id 全枚举删除；**零 source 删除**——本迁移零枚新建（第十例），
--   ws-047/quantangshi-301/tongjian-events 诸源系 V018/V015 所立——绝不删；
--   work-t300-047 与 work-t300-009 本体及其 text_line 都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：零枚新建（第十例——三源全复用） ----------')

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
            background_rows(BG, 'work-t300-047',
                            {'bg-047-scene': 'SCENE', 'bg-047-city': 'CITY',
                             'bg-047-world': 'WORLD', 'bg-047-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 两立对；CITY 老式参数行；WORLD 上元元年两面；PERSON 一作面） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（四句绝句 1/1/1/1：scene→1 city→2 world→3 person→4） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-047-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(107, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        107, BG, CLAIMS, [],
        ['-- V107 精确回滚：只删 V107 插入的行（id 全枚举）。**零 source 删除**——本迁移零枚新建（第十例）；',
         '-- ws-t300-047/quantangshi-301/tongjian-events 系 V018/V015 所立——绝不删；',
         '-- work-t300-047 与 work-t300-009 本体及其 text_line 都是 V018 的行，绝不删。'])


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [V301_BLOCK, WS_POEM, WS_TIMES, join(TJ_XQ, TJ_GR), WS_NOTES]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：两立对（vol301 原块+页面 <poem> 都在引）
    s_v = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-047-scene' and s == 'source-quantangshi-301')
    s_w = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-047-scene' and s == 'source-ws-t300-047')
    if '《故行宮》王建' not in s_v or '寥落古行宮，宮花寂寞紅。白頭宮女在，閑坐說玄宗。' not in s_v:
        bad.append('SCENE vol301 王建原块面未齐入引文（同文两立王建半边硬卡）')
    if '寥落古行宮，宮花寂寞紅。' not in s_w or '閑坐說玄宗。' not in s_w:
        bad.append('SCENE 页面四行未入引文（同文两立元稹半边硬卡）')
    if '一作王建詩' in s_v or '一作王建詩' in s_w:
        bad.append('SCENE 引文混入一作面——署名存疑归 PERSON 层')
    if '寥落古行宮，……閑坐說玄宗。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引原面，句读式不重开')
    if '卷301_23故行宮王建' in cited:
        bad.append('V018 归一化锚重开了——本迁移引原块面，归一化锚不重开')
    # CITY：老式参数行入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-047-city')
    for tok in ('|times=唐', '|from=全唐詩/卷410', '|type=詩'):
        if tok not in c_ws:
            bad.append(f'CITY 老式 header 件「{tok}」未入引文（无行断链判例的面硬卡）')
    if '一作王建詩' in c_ws:
        bad.append('CITY 引文混入一作面——归 PERSON')
    # WORLD：两面入引+声明
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-047-world')
    if '上皇愛興慶宮' not in w_ex or '舊宮人皆不能留左右' not in w_ex:
        bad.append('WORLD 通鑑上元元年两面未齐入引文（舊宮人恰一判例硬卡）')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-047-world')
    if '坐标' not in w_loc or '只立' not in w_loc:
        bad.append('WORLD locator 须含「坐标对照」+「只立该段纪年」声明')
    # PERSON：一作面入引+声明
    p_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-047-person')
    if '一作王建詩' not in p_ex:
        bad.append('PERSON 一作面未入引文（署名存疑判例硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-047-person')
    if '撞面' not in p_loc and 'PENDING' not in p_loc:
        bad.append('PERSON locator 须含「疑词撞面只登账/PENDING 照登」声明')
    # 判例只引不重开
    check_not_reopen(cited, (
        '寥落古行宮，……閑坐說玄宗。',            # V018 009/047 句读式
        '卷301_23故行宮王建',                      # V018 009 归一化锚
        'header author=元稹',                      # V018 047 作者锚
        'header author=王建',                      # 047 对面作者锚（不得互引）
        '昔日戲言身後意，……貧賤夫妻百事哀。',    # V018/V106 045
        '雲母屏風燭影深，……碧海青天夜夜心。',    # V018/V104 028
        '誰謂傷心畫不成，……老木寒雲滿故城。',    # V018/V103 036
        '江雨霏霏江草齊，……依舊煙籠十里堤。',    # V018/V101 037
        '蓬門未識綺羅香，……爲他人作嫁衣裳。',    # V018/V102 189
        '北斗七星高，……不敢過臨洮。',            # V018/V105 048
        '{{另|偏|纖}}',                            # V102 有标校记面
        '{{另|嫦|常}}娥',                          # V104 有标校记面
        '{{另|皆|都}}',                            # V106 有标校记面
        '天寶中，哥舒翰爲安西節度使',              # V105 页注面
        '南部新書哥舒翰為安西節度使',              # V105 注引面
        '東台監察御史元稹奏攝之',                  # V106 敷水面
        '元稹、劉蕡之對策',                        # V106 jts 序面
        '言詩則杜甫、李白、元稹',                  # V106 xts 序面
        '{{另|春怨|伊州歌}}',                      # V077 卷768 异题锚
        '一作伊州歌',                              # V077 页 {{*}} 面
        '餘杭人，詩一首',                          # V077 金昌緒附记
        '打{{另|起|却}}',                          # V077 卷面校记第一枚
        '{{另|啼時|幾時}}',                        # V077 卷面校记第二枚
        '{{另|打|卻}}',                            # V077 引金页校记第一枚
        '{{另|啼時|幾迴}}',                        # V077 引金页校记第二枚
        '太后出梨花一枝以示宰相',                  # V077 通鑑梨花段
        '丙辰，次馬嵬驛',                          # V015 本紀馬嵬段
        '崔顥者，登進士第。',
        '力陳忠嗣之冤請以己官爵贖之叩頭隨之言與淚俱',  # V071
        '前封丘尉高適為掌書記',                    # V096
        '金陵有王氣', '妄希金陵王氣',              # V103
        '無情最是臺城柳', '則同錄兩首',
        '遣判官韋莊入貢',                          # V101
        '===臺城===', '===泊秦淮===', '===金谷園===',
        '輪臺城頭夜吹角，……今見功名勝古人。',    # V089 句读式
        '御史大夫杜淹曰',
        '杜甫，字子美', '名可久，以字行，越州人。',
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-047-scene': (1,), 'bg-047-city': (2,),
                           'bg-047-world': (3,), 'bg-047-person': (4,)}, bad)
    check_bgline_count(sql, 'text-work-t300-047-ws', 4, bad)
    # 零枚新建 source（正反断言；复用三源零删除）
    check_sources(sql, rb, [],
                  ('source-ws-t300-047', 'source-quantangshi-301',
                   'source-zizhi-tongjian-events'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-047',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '同文两立',                   # SCENE 判例
        '逐字节全同',                 # SCENE 两立机器账
        '不合并、不裁决',             # SCENE 判决姿态
        '零校记标记',                 # SCENE 页面账
        '正文第二引第五十五例',       # SCENE
        '无行断链态',                 # CITY 判例
        '零行**断言',                 # CITY fetch 凭证
        '恰三（130/404/435）',        # CITY 两态账
        '恰三（162/410/670）',        # CITY 两态账
        '恰 2 页闭域',                # CITY 老式 header
        '只登账零重开',               # CITY 类目
        '零枚新建源（第十例）',       # CITY 源账
        '舊宮人',                     # WORLD 恰一
        'window 上元',                # WORLD
        '只立该段纪年',               # WORLD
        '第八十二次判决',             # WORLD
        '一作王建詩',                 # PERSON 判例
        '恰 3 页闭域',                # PERSON notes 式
        '先王建都',                   # PERSON parse 面
        '无传',                       # PERSON 诗人王建
        'PENDING 照登零重开',         # PERSON 两署名
        'KNOWN 零如实记录第六十三例', # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 107, bad)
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
              '**同文两立（判例第一枚）**（json 双收 [8]/[46] 断言+009/047 两套存储四行逐字节全同断言——双重'
              '遗产照立两尊不合并不裁决；SCENE 两立对入引断言（vol301 王建原块面含题名四行+页面 <poem> 四行）'
              '+V018 归一化锚与句读式零重开断言（原块面≠归一化锚两本账））；**无行断链态（断链谱系第二态）**'
              '（页自书 from=卷410 而 fetch 全文「410」零行断言+vol410 不在快照断言——与 V106 卷404 FAILED'
              '恰一态对照；缺卷六两态各三闭域断言（FAILED 130/404/435/无行 162/410/670）——快照变动即中止）；'
              '**老式 header 恰 2 页闭域断言**（|times=/|from=/|type= 三件一行入引）；**WORLD 上元元年两面**'
              '（上皇愛興慶宮+舊宮人不能留左右——舊宮人 tj 恰一断言·window 上元·只立该段纪年·坐标对照声明入 '
              'locator；白頭宮女 qts1/tj0/hist0/ws1 诗中人只在诗里在册断言；興慶宮 19/玄宗 tj73/hist51 大词'
              '只登账）；**一作面（署名存疑判例）**（页注「一作王建詩」恰一入引+notes 一作X詩 恰 3 页闭域断言'
              '+疑词撞面断言（qts 恰一落点 vol578 温集另一首——本诗名下零此式）；撞名谱系断言（史部王建两卷'
              '七面全军阀语境+「先王建都」parse·诗人标记 200 字窗零复查·通鑑最早卷 254 时代分离）；两署名 '
              'PENDING 照登零重开）；负证机器复查七层（疑词账+白頭宮女账+舊宮人账+大词账+王建撞名逐面复查与'
              '词账+装置闭域 2/3/255/23+断链六卷两态与卷301 在册恰一行，快照变动即中止）；前提全库查重硬卡'
              '八件（V018 047 句读式域 [V018]/009 锚域 [V018]/复用三源+两 person 面在册/bg id 未立）+八首引句'
              '零域断言；CITY 三形制件入引；SCENE 一作面零入引断言（归 PERSON）；四句绝句 **1/1/1/1** 形制'
              '断言；零 KNOWN 反向断言；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
