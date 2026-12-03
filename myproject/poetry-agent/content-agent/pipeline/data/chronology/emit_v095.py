#!/usr/bin/env python3
"""阶段 D 第 76 首：生成 V095——杜牧《泊秦淮》(work-t300-074, V018 已立) 四层背景。

**两面源账（V088 对偶面）**：这首与 V083–V094 的零新源路相反——V018 立此诗走的是**卷面**
（source-quantangshi-523 V018 已立·锚「===泊秦淮===」），**选本页源未立**——本迁移恰新建
source-ws-t300-074 **一枚**（V082/V084/V085/V086/V087/V088 同型第七枚），回滚恰删此一枚。

**三面账逐字节**：存储面（V018 四行句读式）=选本 json 两联拆分=**vol523 卷面两行逐字全同**
（断言——卷面两行即 json 两联原字节）；ws 选本页 <poem> 面是**联行 　　 分隔形**（净文全同·
分隔异形只登记）；页面 {{另|}} **零枚**（零校记 V090/V091/V094 同型）；页面另有 {{VtextStart}}
四行无标点面（只登记不入引）。净句四针通鑑/史部**全零**断言（qts 恰一——只此卷面，与 V094
名句全零对照成两制）。

**WORLD 两通鉴窗口（曲名面与本人面）**：W1 tj-192 貞觀君臣論樂——杜淹「陳之將亡，作《玉樹後庭花》」
+太宗「悲喜在人心，非由樂也」（本诗曲名在后世语境的唯一通鑑面——全快照恰一·域空首引·窗口断言）；
W2 tj-247 會昌四年「黃州刺史杜牧上李德裕書」（杜牧本人政论面——全快照恰一·域空首引·窗口断言）。
tj-243/244/248 杜牧诸面**只登不引**（窗口断言不满足——诚实记账）；「後庭花」tj1/hist1/qts4、「秦淮」
tj0/hist0/qts3、「亡國恨」qts1/tj0/hist0、「叔寶」tj3 皆秦叔寶面（「陳叔寶」全零——跨域消歧）拆账。

**PERSON 本传零锚+两面入引**：「==杜牧==」全 hist 零锚断言（杜牧无本传——新唐書无传，只有「杜牧謂」
引语与旁及面）；入引两面全在 source-xintangshu-wenyi（V016 立·卷201–203）域内：xts-201「譎怪則李賀、
杜牧、李商隱」（文学史品目面）、xts-203 阿房宮赋面（吴武陵献赋故事——「阿房宮」qts=0/allh=1 消歧
只登）。xts-119 評白居易面、qss-03/05 注家三面**只登不引**（卷119 不在文藝源域、qss-03/05 非卷04
源域——无源即不引）。恰复用三枚：source-quantangshi-523（V018 立）/source-zizhi-tongjian-events
（V015 立）/source-xintangshu-wenyi（V016 立）。KNOWN 零如实记录第五十一例。

用法: python3 -I emit_v095.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '泊秦淮.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V523 = SNAP.qts['vol523.txt']
TJ192 = SNAP.tj['tj-192.txt']
TJ247 = SNAP.tj['tj-247.txt']
X201 = SNAP.hist['xts-卷201.txt']
X203 = SNAP.hist['xts-卷203.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>', '</poem>',
                        'ws 选本页 <poem> 联行面存原样（　　 分隔形——零校记账在生成段）')
WS_HDR = slice_between(WS, '{{header', '| edition= yes',
                       'ws 页头 header 十行（含「| times    = 唐」域空首引；notes 行 {{唐詩三百首}}'
                       '+{{Textquality|75%}} 连排一枚——选本标记面整行域空首引）')
WS_CAT = slice_between(WS, '[[Category:唐詩]]', '[[Category:千家詩]]',
                       'ws 页尾 category 四行（**四行块 ws 全库只此一页**·千家詩 26 页/七言絕句 42 页/'
                       '懷古詩 10 页闭域——整理者动作不升格）')
W_LUNYUE = slice_between(TJ192, '御史大夫杜淹曰：「齊之將亡', '悲喜在人心，非由樂也。',
                         '通鑑 tj-192 貞觀君臣論樂面（本诗曲名「後庭花」在通鑑唯一面——全快照恰一·域空首引）')
W_SHUDU = slice_between(TJ247, '黃州刺史杜牧上李德裕書', '多致敗亡。',
                        '通鑑 tj-247 會昌四年杜牧上李德裕書面（杜牧本人政论面——全快照恰一·域空首引）')
P_JUEGUAI = slice_between(X201, '譎怪則李賀、杜牧、李商隱，皆卓然以所長為一世冠，其可尚已。',
                          '譎怪則李賀、杜牧、李商隱，皆卓然以所長為一世冠，其可尚已。',
                          '新唐書卷201 文学史品目面（全hist恰一·域空首引）')
P_AFANG = slice_between(X203, '乃杜牧所賦阿房宮，辭既警拔，而武陵音吐鴻暢，坐客大驚。',
                        '乃杜牧所賦阿房宮，辭既警拔，而武陵音吐鴻暢，坐客大驚。',
                        '新唐書卷203 顧況/武陵段 杜牧阿房宮赋面（全hist恰一·域空首引）')
Q_VOL523 = slice_between(V523, '===泊秦淮===', '隔江猶唱後庭花。\n</poem>',
                         '全唐詩卷523 本诗正文面（===泊秦淮=== 锚+<poem>——V018 立正文即此锚；本次引存原样整面，句读式不重开）')

# ---------- V018 存储面重建（四行句读式=选本 json 两联拆分=vol523 卷面两行逐字全同） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-074-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 4:
    raise SystemExit('V018 t300-074 存储面不是四行——存储面账须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[73]
if _sel['title'] != '泊秦淮' or _sel['author'] != '杜牧':
    raise SystemExit('选本 74 题面/作者面变了——题面账须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 4, 2)] != _sel['paragraphs']:
    raise SystemExit('存储拆两联 != 选本 json 两联——存储面即选本 json 面断言失效')
if _sel['paragraphs'] != [l for l in V523[V523.find('===泊秦淮==='):V523.find('===秋浦途中===')].split('\n')
                          if l and not l.startswith(('===', '<poem>', '</poem>'))]:
    raise SystemExit('选本 json 两联不再与 vol523 卷面两行逐字全同——卷面账须重估')
if WS.count('{{另|') != 0:
    raise SystemExit(f'本页 {{另|}} 不再零枚（{WS.count("{{另|")}）——零校记账须重估')
_net = lambda s: re.sub(r'[，。　\s]', '', s)
if _net(re.search(r'<poem>\n(.*?)\n</poem>', WS, re.S).group(1)) != _net(''.join(_stored)):
    raise SystemExit('页面 <poem> 净文不再与存储全同——净文全同·分隔异形账须重估')
if WS.count('{{VtextStart}}') != 4 or WS.count('{{VH1|泊秦淮}}') != 1:
    raise SystemExit('页面 {{VtextStart}} 四行/{{VH1}} 一枚面变了——转写形制登记账须重估')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
# ① 净句四针 通鑑/史部全零；qts 各恰一（只 vol523 卷面——与 V094 全零成两制）
for _c in _stored:
    _n = _net(_c)
    if _alltj.count(_n) != 0 or _hist.count(_n) != 0:
        raise SystemExit(f'净句「{_n}」在通鑑/史部不再全零——零面账须重估')
    if _allq.count(_n) != 1:
        raise SystemExit(f'净句「{_n}」qts 不再恰一——卷面唯一账须重估')
# ② vol523 锚面 + 题面簇
if _allq.count('===泊秦淮===') != 1 or V523.count('===泊秦淮===') != 1:
    raise SystemExit('vol523 锚不再 qts-wide 恰一——卷面锚账须重估')
if _allq.count('泊秦淮') != 2 or sum(t.count('泊秦淮') for t in SNAP.ws.values()) != 4 \
        or _alltj.count('泊秦淮') != 0 or _hist.count('泊秦淮') != 0:
    raise SystemExit('「泊秦淮」题面簇分布变了——题面拆账须重估')
# ③ 本传零锚断言（杜牧在新唐書无本传）
if _hist.count('==杜牧==') != 0 or _hist.count('=杜牧=') != 0:
    raise SystemExit('快照出现杜牧本传锚——本传零锚断言须重估（人物面构造要改）')
if _alltj.count('杜牧') != 4 or _hist.count('杜牧') != 6:
    raise SystemExit('「杜牧」面簇分布变了——人面拆账须重估')
# ④ WORLD 曲名/称地拆账 + 跨域消歧
if _alltj.count('後庭花') != 1 or _hist.count('後庭花') != 1 or _allq.count('後庭花') != 4:
    raise SystemExit('「後庭花」面簇变了——曲名拆账须重估')
if _alltj.count('秦淮') != 0 or _hist.count('秦淮') != 0 or _allq.count('秦淮') != 3:
    raise SystemExit('「秦淮」面簇变了——称地拆账须重估')
if _allq.count('亡國恨') != 1 or _alltj.count('亡國恨') != 0 or _hist.count('亡國恨') != 0:
    raise SystemExit('「亡國恨」面簇变了——诗句面拆账须重估')
if _alltj.count('叔寶') != 3 or _alltj.count('陳叔寶') != 0 or _hist.count('陳叔寶') != 0 \
        or _allq.count('陳叔寶') != 0:
    raise SystemExit('「叔寶/陳叔寶」消歧账变了——通鑑叔寶皆秦叔寶面断言失效')
if _allq.count('阿房宮') != 0 or _alltj.count('阿房宮') != 0:
    raise SystemExit('「阿房宮」跨域消歧账变了——阿房宫赋面只在此史面断言失效')
# ⑤ 论乐面全针唯一
if _alltj.count('御史大夫杜淹曰') != 1 or _alltj.count('將亡之政，民必愁苦') != 1:
    raise SystemExit('論樂面针不再通鑑恰一——W1 账须重估')
if _alltj.count('黃州刺史杜牧上李德裕書') != 1:
    raise SystemExit('杜牧上書针不再通鑑恰一——W2 账须重估')
if _alltj.count('杜牧憤河朔三鎮之桀驁') != 1 or _alltj.count('賢良方正裴休、李郃、李甘、杜牧') != 1 \
        or _alltj.count('詔史館修撰杜牧撰《丹遺愛碑》以紀之') != 1:
    raise SystemExit('只登不引三面（tj-243/244/248）计数变了——只登账须重估')
# ⑥ 入引史面唯一性
if _hist.count('譎怪則李賀、杜牧、李商隱，皆卓然以所長為一世冠，其可尚已。') != 1:
    raise SystemExit('品目面不再全hist恰一——P1 账须重估')
if _hist.count('乃杜牧所賦阿房宮，辭既警拔，而武陵音吐鴻暢，坐客大驚。') != 1:
    raise SystemExit('阿房宮赋面不再全hist恰一——P2 账须重估')
# ⑦ fetch.log 在册凭证 + ws 形制闭域 + 页名唯一
if SNAP.fetch.count('全唐詩/卷523 -> vol523.txt 6824 chars') != 1:
    raise SystemExit('fetch.log 卷523 在册行变了——底本凭证断言失效')
if [k for k in SNAP.ws if k == PAGE] != [PAGE]:
    raise SystemExit('ws 页名唯一性账须重估')
_cat4 = sum(1 for t in SNAP.ws.values()
            if '[[Category:唐詩]]\n[[Category:七言絕句]]\n[[Category:懷古詩]]\n[[Category:千家詩]]' in t)
_qh = len([k for k, t in SNAP.ws.items() if '[[Category:七言絕句]]' in t])
_hg = len([k for k, t in SNAP.ws.items() if '[[Category:懷古詩]]' in t])
_qj = len([k for k, t in SNAP.ws.items() if '[[Category:千家詩]]' in t])
_t75 = sum(1 for t in SNAP.ws.values() if 'Textquality|75%' in t)
_ed = sum(1 for t in SNAP.ws.values() if '| edition= yes' in t)
_vh = len([k for k, t in SNAP.ws.items() if '{{VH1|' in t])
_sb = sum(1 for t in SNAP.ws.values() if '{{唐詩三百首}}' in t)
if _cat4 != 1 or _qh != 42 or _hg != 10 or _qj != 26 or _t75 != 162 or _ed != 18 or _vh != 24 or _sb != 268:
    raise SystemExit(f'ws 形制/类目闭域账变了（四行块 {_cat4}/七絕 {_qh}/懷古 {_hg}/千家 {_qj}/75% {_t75}/edition {_ed}/VH1 {_vh}/三百首标记 {_sb}）')

# ---------- 通鉴窗口断言 ----------
window(TJ192, W_LUNYUE, '貞觀')
window(TJ247, W_SHUDU, '會昌')

# ---------- 恰新建 source 一枚（V088 同型第七枚；V018 走卷面路，选本页此前无源） ----------
NEW_SOURCES = [{
    'id': 'source-ws-t300-074',
    'title': '维基文库《唐詩三百首》页面：泊秦淮',
    'author': None,
    'edition': '全唐詩',
    'url': 'https://zh.wikisource.org/wiki/' + PAGE,
    'rights_note': '维基文库录入本，公有领域古籍。本行由 emit_v095.py 对 /tmp/src-dl 快照逐字定位。'
                   '此诗 V018 立正文用的是《御定全唐詩》卷523（source-quantangshi-523，version_code '
                   'vol-raw，锚点「===泊秦淮===」）——三面账：存储面（=选本 json 两联拆分）与 vol523 '
                   '卷面两行**逐字全同**断言；选本页 <poem> 面是**联行 　　 分隔形**（净文全同·'
                   '分隔异形只登记）；页面另有 {{VtextStart}} 四行无标点面（只登记不入引）。页头 notes '
                   '行 {{唐詩三百首}}{{Textquality|75%}} 连排+「| edition= yes」行（18 页闭域）、category '
                   '四行块（ws 全库恰仅此页）、{{VH1|}}（24 页闭域）——整理者动作只登记。核验状态保持 PENDING。',
    'verification_status': 'PENDING', 'source_kind': 'ANTHOLOGY_PAGE', 'reliability': 'MEDIUM'}]

# ---------- 四层背景正文 ----------
BG = {
    'bg-074-scene': (
        '**零校记账+三面账（V090/V091/V094 同型零校记）**：全页 {{另|}} **零枚**断言。存储面（V018 四行'
        '句读式）=选本 json 两联拆分=**vol523 卷面两行逐字全同**断言；选本页 <poem> 面是**联行 　　 '
        '分隔形**（净文全同·分隔异形只登记——同一首诗在同一快照的三种排面）。净句四针通鑑/史部**全零**'
        '断言而 qts 各恰一（只此卷面）——与 V094「海上生明月」三库全零对照成**两制**：此诗在卷面有面、'
        '在通鑑史部无面。**正文第二引第四十三例**：V018 句读式「煙籠寒水月籠沙，……隔江猶唱後庭花。」'
        '一引在先零重开硬断言——本迁移引存原样整面，句读式不再入引。',
    ),
    'bg-074-city': (
        '**两面源账（V088 对偶面）**：此诗 V018 立正文走**卷面**（source-quantangshi-523 V018 已立·锚'
        '「===泊秦淮===」qts-wide 恰一断言），**选本页源未立**——本迁移**恰新建 source-ws-t300-074 一枚**'
        '（V082/V084/V085/V086/V087/V088 同型第七枚·audit 断言 INSERT 恰一枚/回滚恰删一枚），与 V094 等'
        '零新建成两制并立。页头十行含「| times    = 唐」域空首引；notes 行 {{唐詩三百首}}+{{Textquality|'
        '75%}} 连排一枚（268 页闭域/75% 162 页闭域）；「| edition= yes」行 18 页闭域；category 四行块'
        '**ws 全库恰仅此页**（七言絕句 42 页/懷古詩 10 页/千家詩 26 页闭域断言）——类目与标记是整理者'
        '动作（非史料声明、不升格 V048）；「泊秦淮」题面簇 qts=2（锚+句）/ws=4（title 行+VH1+Vtext 行+'
        '<poem>）/tj=hist=0 拆账。',
    ),
    'bg-074-world': (
        '**两通鉴窗口（曲名面与本人面）**：W1 tj-192 貞觀君臣論樂——杜淹「齊之將亡，作《伴侶曲》，陳之'
        '將亡，作《玉樹後庭花》」+太宗「悲喜在人心，非由樂也」（本诗曲名在后世语境的**通鑑唯一面**——'
        '全快照恰一·域空首引·窗口断言）；W2 tj-247 會昌四年「黃州刺史杜牧上李德裕書」（杜牧本人政论面'
        '——全快照恰一·域空首引·窗口断言）。tj-243 制科面/tj-244《罪言》面/tj-248《丹遺愛碑》面'
        '**只登不引**（该三卷年题结构不满足窗口断言——诚实记账）；「後庭花」tj1/hist1（xts-119 合生論'
        '「陳滅，有《玉樹後庭花》…皆亡國之音」面——无源域只登）/qts4、「秦淮」tj0/hist0/qts3、「亡國恨」'
        'qts1/tj0/hist0、「叔寶」tj3 **皆秦叔寶面**（「陳叔寶」三库全零——跨域消歧断言）拆账。净句四针'
        '通鑑/史部全零。**系年第七十次判决**：两窗口只立该段纪年（貞觀論樂/會昌四年上书——皆后世语境'
        '面/本人际遇面，与本诗语境不相连）——**零铸造不变量**——不主张本诗作于任何年。',
    ),
    'bg-074-person': (
        '**本传零锚+两面入引**：快照十四史文件**无杜牧本传锚**断言（「==杜牧==」=0——杜牧在新唐書无'
        '本传，只有旁及面；无锚即无锚）。入引两面全在复用源 source-xintangshu-wenyi（V016 立·文藝卷'
        '201–203）域内：①卷201 文学史品目面「譎怪則李賀、杜牧、李商隱，皆卓然以所長為一世冠」（全hist'
        '恰一·域空首引）；②卷203 吴武陵献赋故事面「乃杜牧所賦阿房宮，辭既警拔」（全hist恰一·域空首引'
        '——「阿房宮」qts/tj 全零断言：赋名面只在此史面）。xts-119「而杜牧謂：「纖豔不逞…」」評白居易'
        '面、qss-03「張公子」/「萬人敵」引句面、qss-05「樂游原上望昭陵」面**只登不引**——卷119 不在'
        '文藝源域、qss-03/05 非卷04 源域：**无源即不引**（诚实边界）。「杜牧」tj4/hist6 拆账。V018 署名 '
        'claim 挂 LIKELY（锚点未含署名之自认）零重开。**恰新建 source 一枚**（source-ws-t300-074）+'
        '复用三枚：source-quantangshi-523（V018 立）/source-zizhi-tongjian-events（V015 立）/'
        'source-xintangshu-wenyi（V016 立）——audit 断言本文件恰一枚 source INSERT、回滚恰删此一枚、'
        '复用三枚零删除。**KNOWN 零如实记录第五十一例**（audit 反向断言；V018 本诗 text claim 之 KNOWN '
        '在册零重开不碰）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-074-scene': (1,), 'bg-074-city': (2,),
            'bg-074-world': (3,), 'bg-074-person': (4,)}
BG_AUDIENCE = {'bg-074-scene': 'PRIMARY', 'bg-074-city': 'JUNIOR',
               'bg-074-world': 'SENIOR', 'bg-074-person': 'JUNIOR'}
BG_TITLES = {
    'bg-074-scene': '眼前：三面排面与零校记',
    'bg-074-city': '这座城：卷面与选本页两面源',
    'bg-074-world': '这个天下：貞觀論樂與會昌上书',
    'bg-074-person': '这个人：无本传的两张旁及面',
}
CLAIMS = {
    'claim-bg-074-scene': ('FACT', 'LIKELY',
        '零校记账+三面账（V090/V091/V094 同型零校记）：全页 {{另|}} 零枚断言；存储面=选本 json 两联拆分'
        '=vol523 卷面两行逐字全同断言；选本页 <poem> 联行 　　 分隔形净文全同断言（分隔异形只'
        '登记）；净句四针通鑑/史部全零而 qts 各恰一断言（与 V094 全零成两制）；正文第二引第四十三例零'
        '重开（V018 句读式不重开断言）'),
    'claim-bg-074-city': ('FACT', 'LIKELY',
        '两面源账（V088 对偶面）：source-quantangshi-523（V018 立·锚「===泊秦淮===」qts-wide 恰一断言）'
        '复用+**恰新建 source-ws-t300-074 一枚**（V082/84/85/86/87/88 同型第七枚·audit INSERT 恰一/回滚'
        '恰删一）；页头十行 times 行域空首引+notes {{唐詩三百首}}{{Textquality|75%}}（268/162 页闭域）+'
        'edition= yes 18 页闭域；category 四行块 ws 恰仅此页（七絕 42/懷古 10/千家 26 页闭域断言——整理者'
        '动作不升格 V048）；「泊秦淮」簇 qts2/ws4/tj0/hist0 拆账断言'),
    'claim-bg-074-world': ('FACT', 'LIKELY',
        '**两通鉴窗口**：W1 tj-192 貞觀論樂杜淹面+太宗「悲喜在人心」对答（本诗曲名通鑑唯一面——全快照'
        '恰一·域空首引·窗口断言）+ W2 tj-247 會昌四年杜牧上李德裕書（全快照恰一·域空首引·窗口断言）；'
        'tj-243/244/248 只登不引（窗口断言不满足——诚实记账）；「後庭花」tj1/hist1/qts4+「秦淮」tj0/'
        'hist0/qts3+「亡國恨」qts1/tj0/hist0+「叔寶」tj3 皆秦叔寶面（陳叔寶全零——跨域消歧断言）拆账；'
        '净句四针通鑑/史部全零；系年第七十次判决两窗口只立该段纪年（后世语境面/本人际遇面与本诗不相连）'
        '——零铸造不变量'),
    'claim-bg-074-person': ('FACT', 'LIKELY',
        '**本传零锚+两面入引**：快照无杜牧本传锚断言（==杜牧==0——新唐書无本传）；卷201 品目面+卷203 '
        '阿房宮赋面入引（各全hist恰一·域空首引·复用 source-xintangshu-wenyi 域内）；「阿房宮」qts/tj 全零'
        '消歧断言；xts-119 評白居易面+qss-03/05 三面只登不引（无源即不引——诚实边界）；「杜牧」tj4/hist6 '
        '拆账；V018 署名 LIKELY 自认零重开；**恰新建 source 一枚**（ws-t300-074）+复用三枚（quantangshi-'
        '523/tongjian-events/xintangshu-wenyi）——audit 恰一 INSERT/回滚恰删一/复用零删除；KNOWN 零如实'
        '记录第五十一例'),
}
CITATIONS = [
    ('claim-bg-074-scene', 'source-ws-t300-074',
     '选本页 <poem> 联行面存原样（　　 分隔形——**零校记账**·全页 {{另|}} 零枚断言在生成段；'
     'V018 句读式零重开不碰；本源本迁移新建——恰新建一枚 V088 同型第七枚）',
     WS_POEM),
    ('claim-bg-074-scene', 'source-quantangshi-523',
     '全唐詩卷523 本诗正文面（锚「===泊秦淮===」+<poem> 存原样整面——V018 立正文即此锚（卷面路），本次'
     '引存原样面，句读式不重开；卷面两行=json 两联逐字全同断言在生成段；本源 V018 已立——复用零新建）',
     Q_VOL523),
    ('claim-bg-074-city', 'source-ws-t300-074',
     '页头 header 十行（times 行域空首引/notes 行 {{唐詩三百首}}{{Textquality|75%}} 连排/edition= yes 行'
     '——整行域空首引）+category 四行块（**四行块 ws 全库恰仅此页**——七絕 42/懷古 10/千家 26 页闭域断言：'
     '整理者动作非史料声明、不升格 V048；题面簇拆账在生成段）',
     join(WS_HDR, WS_CAT)),
    ('claim-bg-074-world', 'source-zizhi-tongjian-events',
     '两通鉴窗口：貞觀君臣論樂（杜淹「陳之將亡，作《玉樹後庭花》」+太宗「悲喜在人心，非由樂也」——本诗'
     '曲名通鑑唯一面·全快照恰一·域空首引·窗口断言）……會昌四年杜牧上李德裕書（本人政论面·全快照恰一·'
     '域空首引·窗口断言）；tj-243/244/248 只登不引（窗口断言不满足——诚实记账）；後庭花/秦淮/亡國恨/'
     '叔寶消歧拆账；零铸造不变量',
     join(W_LUNYUE, W_SHUDU)),
    ('claim-bg-074-person', 'source-xintangshu-wenyi',
     '新唐書卷201 品目面「譎怪則李賀、杜牧、李商隱」……卷203 武陵獻賦面「乃杜牧所賦阿房宮」——各全hist'
     '恰一·域空首引；本传零锚断言+xts-119/qss 三面只登不引（无源即不引）在生成段；本源 V016 已立——'
     '复用零新建',
     join(P_JUEGUAI, P_AFANG)),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 76 首·七绝四句 **1/1/1/1 每层一句**——V086/V087/V088 同形制'
                 '谱系）；史实句均有逐字引证；系年第七十次判决（两通鉴窗口只立该段纪年——貞觀論樂/會昌'
                 '四年上书——皆后世语境面/本人际遇面与本诗语境不相连——零铸造不变量——不主张本诗作于任何'
                 '年）；**两面源账（V088 对偶面）**：source-quantangshi-523（V018 立·锚「===泊秦淮===」）'
                 '复用+**恰新建 source-ws-t300-074 一枚**（V082/84/85/86/87/88 同型第七枚·audit 断言 '
                 'INSERT 恰一枚/回滚恰删一枚）；**零校记账+三面排面**（全页 {{另|}} 零枚·存储=json 两联'
                 '拆分=vol523 卷面两行逐字全同·选本页 <poem> 联行 　　 分隔形净文全同只登记·'
                 '{{VtextStart}} 四行面只登记）；**净句四针通鑑/史部全零而 qts 各恰一**（与 V094 全零'
                 '对照成两制）；**两通鉴窗口**（tj-192 貞觀論樂——本诗曲名通鑑唯一面+tj-247 會昌四年'
                 '杜牧上书——各恰一·域空首引·tj-243/244/248 只登不引诚实记账·後庭花 tj1/hist1/qts4·'
                 '秦淮 tj0/hist0/qts3·亡國恨 qts1·叔寶 tj3 皆秦叔寶面 陳叔寶全零跨域消歧拆账）；**本传'
                 '零锚+两张旁及面**（快照无 ==杜牧== 本传锚断言·卷201 品目面+卷203 阿房宮赋面入引'
                 '（复用 xintangshu-wenyi 域内·阿房宮 qts/tj 全零消歧）·xts-119/qss-03/qss-05 面只登'
                 '不引——无源即不引·V018 署名 LIKELY 自认零重开）；正文第二引第四十三例零重开；KNOWN 零'
                 '如实记录第五十一例（audit 反向断言）；判例关键语零入引文。' for k in BG}


DESC_EN = 'Du Mu\'s "Mooring on the Qinhuai" (work-t300-074) background layers (stage-D poem 76; seven-character quatrain, four lines, bgline mapping 1/1/1/1 — same lineage as V086/V087/V088). Dating verdict seventieth: the two Tongjian windows establish only their own segments\' chronology (Zhenguan court debate on music — the poem\'s tune name\'s only Tongjian face; Huichang 4th year — Du Mu\'s own memorial to Li Deyu) — later-context / personal-career faces, unconnected to the poem — zero minting, no claim about the poem\'s date. NEW SOURCE, exactly ONE: source-ws-t300-074 (seventh instance of the V082/V084/V085/V086/V087/V088 type — the dual of the zero-new-source regime: V018 established this poem\'s text from the volume face, source-quantangshi-523, so the anthology page had no source until now); rollback deletes exactly it; the three reused sources (quantangshi-523 V018, tongjian-events V015, xintangshu-wenyi V016) are never deleted. ZERO-COLLATION + three-layout ledger: no {{另|}} markers (asserted); stored lines = selection-json couplets = vol523 volume face byte-identical (asserted); the page <poem> face is the couplet-line form with ideographic-space separators (same net text — registered as a layout variant, not merged); {{VtextStart}} four-line unpunctuated face registered only. The 4 net-sentence needles are zero in Tongjian/histories yet exactly once in Quanshi (the volume face only) — a two-regime contrast with V094\'s all-zero famous line. PERSON: NO own-biography anchor in the 14 snapshot history files (asserted — Du Mu has no biography in the New Tang Book, only side mentions) — two quoted side faces inside the reused xintangshu-wenyi domain: the genre catalogue ("the quirkly-eccentric: Li He, Du Mu, Li Shangyin") and the Wu Wuling offering-story citing the Epang Palace rhapsody (阿房宮 zero in Quanshi/Tongjian — cross-domain disambiguation asserted); the xts-119 verdict on Bai Juyi and the three Du-commentator faces are ledgered but NOT quoted (their volumes fall outside established source domains — no source, no quote). tj-243/244/248 person faces ledgered but NOT quoted (window assertion fails — honest bookkeeping). KNOWN zero honestly recorded (fifty-first instance); body use-ceiling forty-third instance.'


def build():
    L = []
    A = L.append
    A("""-- V095：杜牧《泊秦淮》(work-t300-074) 四层背景（阶段 D 第 76 首·两面源账与本传零锚）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052、V053、V055–V094 已执行
--       （work-t300-074 与其 text-work-t300-074-ws 四行（version_code=ws-raw——V018 立此诗正文走
--       **卷面路**：底本 全唐詩/卷523（维基文库录入本），锚点「===泊秦淮===」；存储四行=选本 json
--       两联拆分=**vol523 卷面两行逐字全同**（生成断言——零校记账：页面 {{另|}} 零枚，无剥记可剥——
--       V090/V091/V094 同型）；claim-t300-074-text 之 KNOWN 句读式「煙籠寒水月籠沙，……隔江猶唱後庭花。」
--       在册零重开不碰；claim-t300-074-author 之 LIKELY 自认（锚点未含署名）零重开不碰；
--       source-quantangshi-523（V018 立）、source-zizhi-tongjian-events（V015 立）、
--       source-xintangshu-wenyi（V016 立——品目/阿房宮两面之本）都是既有行——**本迁移恰新建
--       source-ws-t300-074 一枚**（V082/V084/V085/V086/V087/V088 同型第七枚——选本页此前无源；
--       audit 断言本文件恰一枚 poetry_source INSERT、回滚恰删此一枚、复用三枚零删除）；
--       person-tang-du-mu（V018 挂名）；判例在册句（V018 诸首句读式、V087 可憐故國三千里面、
--       V090–V094 岑面/寒食窗/卢纶传面/张九齡窗——只对照不重开）。
--
-- 数据源（可复现）：emit_v095.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/泊秦淮.txt（<poem> 联行 　　 分隔面存原样·{{另|}} 零枚；页头十行含「| times
--   = 唐」域空首引+notes 行 {{唐詩三百首}}{{Textquality|75%}} 连排+「| edition= yes」行 18 页闭域；
--   category 四行块——**ws 全库恰仅此页**（七絕 42/懷古 10/千家 26 页闭域）；{{VH1|}} 24 页闭域+
--   {{VtextStart}} 四行面只登记）；全唐詩快照卷523（锚「===泊秦淮===」qts-wide 恰一+本诗正文面——
--   **V018 立正文即此锚（卷面路）——复用**；json 两联=卷面两行逐字全同断言）+选本 json（第 74 首
--   題/作者/两联）+V018 存储面重建（四行=json 拆分=卷面全同断言）+fetch.log（卷523 6824 chars 在册
--   凭证只断言不入引）+通鑑 75 卷（**两通鉴窗口**：tj-192 貞觀論樂「御史大夫杜淹曰：「齊之將亡，作
--   《伴侶曲》，陳之將亡，作《玉樹後庭花》」…太宗「悲喜在人心，非由樂也」」全快照恰一·域空首引·
--   窗口断言；tj-247 會昌四年「黃州刺史杜牧上李德裕書…多致敗亡。」全快照恰一·域空首引·窗口断言；
--   tj-243 制科/tj-244《罪言》/tj-248《丹遺愛碑》三面只登不引（窗口断言不满足——诚实记账）；
--   「後庭花」tj1/hist1/qts4、「秦淮」tj0/hist0/qts3、「亡國恨」qts1/tj0/hist0、「叔寶」tj3 皆秦叔寶
--   面（「陳叔寶」三库全零——跨域消歧）、「杜牧」tj4 拆账断言）+史部 14 文件（**本传零锚断言**：
--   快照无「==杜牧==」锚——新唐書无杜牧本传；**品目面入引**：xts-卷201「譎怪則李賀、杜牧、李商隱，
--   皆卓然以所長為一世冠，其可尚已。」全hist恰一·域空首引；**阿房宮赋面入引**：xts-卷203「乃杜牧
--   所賦阿房宮，辭既警拔，而武陵音吐鴻暢，坐客大驚。」全hist恰一·域空首引——「阿房宮」qts/tj 全零
--   消歧断言；xts-119 評白居易面/qss-03 張公子面/qss-03 萬人敵面/qss-05 望昭陵面只登不引——卷119
--   不在文藝源域、qss-03/05 非卷04 源域）+全唐詩负证（净句四针通鑑/史部全零而 qts 各恰一——两制）+
--   既有迁移引文域逐句查重——在册零重开、复用源在册前提全部生成时断言。**系年第七十次判决**：
--   两通鉴窗口只立该段纪年（后世语境面/本人际遇面与本诗语境不相连）——零铸造不变量——不主张本诗
--   作于任何年。
--
-- 做：恰一枚新建 source（source-ws-t300-074——ANTHOLOGY_PAGE/PENDING/MEDIUM）+4 BACKGROUND
--   content/claim/background + 5 组逐字引用（SCENE 双源：选本页 <poem> 面+卷523 正文面）+
--   4 background_line（七绝四句 **1/1/1/1**：scene→1 city→2 world→3 person→4，
--   绑 text-work-t300-074-ws 的 4 行）+ 不碰 poetry_text_line。
-- 不做：**不再新建其他 source**（audit 断言恰一枚、回滚恰删一枚；复用三枚绝不删）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「本传在史部无锚、卷119/qss 面有文无源、通鑑三面对不上窗口」）：
--   * **两面源账**：V018 走卷面（quantangshi-523），本次补立选本页源（ws-t300-074）——同一首诗
--     两代迁移各立一源是账，不是重复（引文 claim 各异）；三面排面（存储/json 拆分/卷面逐字全同；
--     选本页 　　 分隔形净文全同）只登记不裁决谁「更对」；
--   * **净句全零只在通鑑/史部**：qts 各恰一（卷面在）——与 V094 全零对照，两制并行；
--   * **类目即类目**：四行块/千家詩/懷古詩/三百首标记/edition 行全是整理者动作——不升格（V048）；
--   * **两通鉴窗口只立该段纪年**：貞觀論樂是本诗曲名在后世语境的通鑑唯一面（627 年之议不是本诗的
--     本事）；會昌四年上书是杜牧本人际遇面（不是本诗的作年）——宁对照不并读；tj-243/244/248 诸面
--     虽在通鑑，但该三卷年题结构不满足窗口断言——宁登不引（诚实记账）；
--   * **无源即不引**：xts-119（卷119 不在文藝源域）、qss-03/05（非卷04 源域）四面只登账不入引；
--   * 「通鉴无名/净句全零」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第五十一例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014–V018/V020–V027/V029/V032/V033/V035/V039/V042/V047–V049/V052/V053/V055–V094
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 94，不含 95
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-074-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-quantangshi-523','source-zizhi-tongjian-events',
--          'source-xintangshu-wenyi','source-ws-t300-074');             -- 前三各恰一行（复用），ws-074 空
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-074-ws';  -- 恰 4
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-074-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-074';                                  -- 4（1/1/1/1 绑四行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-074-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id IN ('source-quantangshi-523',
--          'source-zizhi-tongjian-events','source-xintangshu-wenyi',
--          'source-ws-t300-074');                                       -- 各恰 1（ws-074 本次新建）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-074'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-074';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-074-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V095_rollback.sql（按 id 全枚举删除；**source 恰删新建一枚**——source-ws-t300-074
--   本迁移所立；quantangshi-523/tongjian-events/xintangshu-wenyi 系 V018/V015/V016 所立——绝不删；
--   work-t300-074 本体与其 text_line 4 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. 恰新建 source 一枚（V088 同型第七枚：V018 走卷面路，选本页此前无源） ----------')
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
            background_rows(BG, 'work-t300-074',
                            {'bg-074-scene': 'SCENE', 'bg-074-city': 'CITY',
                             'bg-074-world': 'WORLD', 'bg-074-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 双源：选本页 <poem> 面+卷523 正文面） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（七绝四句 1/1/1/1：scene→1 city→2 world→3 person→4） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-074-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(95, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        95, BG, CLAIMS, ['source-ws-t300-074'],
        ['-- V095 精确回滚：只删 V095 插入的行（id 全枚举）。source 恰删新建一枚——',
         '-- source-ws-t300-074（本迁移所立，恰一枚，审计断言）；quantangshi-523 系 V018 所立、',
         '-- zizhi-tongjian-events 系 V015 所立、xintangshu-wenyi 系 V016 所立——绝不删；',
         '-- work-t300-074 本体与其 text_line 4 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V095',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '煙籠寒水月籠沙，……隔江猶唱後庭花。', ['V018']),
        ('本诗卷面源已立(V018 立——复用前提)', 'source-quantangshi-523', None),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None),
        ('新唐書文藝源已立(V016 立——品目/阿房两面之本)', 'source-xintangshu-wenyi', None),
        ('本诗选本页源未立前提(V088 同型新建依据)', 'source-ws-t300-074', []),
        ('本迁移 content id 未立前提', 'bg-074-scene', [])):
    _mode = 'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 联行面存原样(域空首引——零校记账)', WS_POEM),
        ('ws title 行(域空首引)', '| title    = 泊秦淮'),
        ('ws author 行(域空首引)', '| author   = 杜牧'),
        ('ws times 行(域空首引——整页 header 切片含之时亦断)', '| times    = 唐'),
        ('ws notes 行 三百首+75% 连排(域空首引)', '| notes    = {{唐詩三百首}}{{Textquality|75%}}'),
        ('ws edition 行(域空首引)', '| edition= yes'),
        ('ws 类目四行块(域空首引——ws 全库恰仅此页)',
         '[[Category:唐詩]]\n[[Category:七言絕句]]\n[[Category:懷古詩]]\n[[Category:千家詩]]'),
        ('通鑑 貞觀論樂面(域空首引)', W_LUNYUE),
        ('通鑑 會昌四年杜牧上书面(域空首引)', W_SHUDU),
        ('新唐書 品目针(域空首引)', '譎怪則李賀、杜牧、李商隱，皆卓然以所長為一世冠，其可尚已。'),
        ('新唐書 阿房宮赋针(域空首引)', '乃杜牧所賦阿房宮，辭既警拔，而武陵音吐鴻暢，坐客大驚。'),
        ('vol523 正文存原样面(域空首引——V018 只引句读式 excerpt，整面未入册)', Q_VOL523)):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_HDR, WS_CAT, W_LUNYUE, W_SHUDU, P_JUEGUAI, P_AFANG, Q_VOL523]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：零校记对齐+双源两面入引
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-074-scene' and s == 'source-ws-t300-074')
    if '{{另|' in s_ws:
        bad.append('SCENE 引文（<poem> 面）出现校记标记——零校记账须入引文对齐')
    if '煙籠寒水月籠沙' not in s_ws or '隔江猶唱後庭花' not in s_ws:
        bad.append('SCENE 首联名/末联名未入引文（存原样面硬卡）')
    s_qts = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-074-scene' and s == 'source-quantangshi-523')
    if '===泊秦淮===' not in s_qts or '夜泊秦淮近酒家。' not in s_qts:
        bad.append('SCENE 卷面引文缺锚或正文行（卷523 存原样整面硬卡）')
    if '煙籠寒水月籠沙，……隔江猶唱後庭花。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样面，句读式不重开')
    # CITY：header（times/notes/edition）+category 四行块入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-074-city' and s == 'source-ws-t300-074')
    for tok in ('| title    = 泊秦淮', '| author   = 杜牧', '| times    = 唐',
                '| notes    = {{唐詩三百首}}{{Textquality|75%}}', '| edition= yes',
                '[[Category:唐詩]]', '[[Category:千家詩]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（页头+类目硬卡）')
    c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-074-city' and s == 'source-ws-t300-074')
    if '不升格' not in c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    if '恰仅此页' not in c_loc and '恰仅此页' not in c_ws:
        bad.append('CITY 选本 locator 须含四行块「ws 全库恰仅此页」闭域记账')
    # WORLD：两窗口都入引
    w_tj = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-074-world' and s == 'source-zizhi-tongjian-events')
    for tok in ('玉樹後庭花》', '悲喜在人心，非由樂也。', '黃州刺史杜牧上李德裕書'):
        if tok not in w_tj:
            bad.append(f'WORLD 通鉴窗口针「{tok[:12]}」未入引文（两窗口入册硬卡）')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-074-world' and s == 'source-zizhi-tongjian-events')
    if '零铸造' not in w_loc:
        bad.append('WORLD 通鉴 locator 须含「零铸造」声明（系年判决记账）')
    if '只登不引' not in w_loc:
        bad.append('WORLD 通鉴 locator 须含「只登不引」声明（tj-243/244/248 诚实记账）')
    # PERSON：两面入引+本传零锚声明
    p_x = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-074-person' and s == 'source-xintangshu-wenyi')
    if '譎怪則李賀、杜牧、李商隱' not in p_x or '乃杜牧所賦阿房宮' not in p_x:
        bad.append('PERSON 两面（品目+阿房宮赋）未全入引文（旁及面硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-074-person' and s == 'source-xintangshu-wenyi')
    if '本传零锚' not in p_loc:
        bad.append('PERSON locator 须含「本传零锚」声明（诚实记账）')
    if '无源即不引' not in p_loc:
        bad.append('PERSON locator 须含「无源即不引」声明（xts-119/qss 只登账）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '煙籠寒水月籠沙，……隔江猶唱後庭花。',           # V018 本诗句读式（本 claim 之外零重开——上面单查）
        '海上生明月，……還寢夢佳期。',                 # V018/V094 面
        '雲開遠見漢陽城，……更堪江上鼓鼙聲。',         # V018 131 句读式
        '春城無處不飛花，……輕煙散入五侯家。',         # V018 283 句读式
        '故園東望路漫漫，……憑君傳語報平安。',         # V018 300 句读式
        '聯步趨丹陛，……自覺諫書稀。',                 # V018 298 句读式
        '輪臺城頭夜吹角，……今見功名勝古人。',          # V018 296 句读式
        '可憐故國三千里，虛唱歌詞滿六宮。',           # V087 張祜面（quantangshi-523 他 claim 已引）
        '皆坐附會張易之貶嶺南，逃歸東都',              # V029 宋之問通鑑面
        '宋之問，虢州弘農人。',                        # V029 宋之問传面
        '===附 韓翃===',                              # V092 附传锚
        '翃字君平，南陽人。',                          # V092 附传起句
        '==盧綸==',                                    # V093 本传锚
        '盧綸字允言，河中蒲人。避天寶亂，客鄱陽。',      # V093 本传起句
        '張九齡之文，如輕縑素練，實濟時用，而微窘邊幅。',  # V094 評文面
        '前中書侍郎張九齡時居母喪，起復中書侍郎，並同平章事。',  # V094 起复面
        '綸與吉中孚、韓翃、錢起、司空曙、苗-{發}-、崔峒、耿湋、夏侯審、李端皆能詩齊名，號「大暦十-{才}-子」。',  # V092 才子目
        '使其驍將董侍募死士七千人襲鄂州，刺史李兼偃旗臥鼓閉門以待之。',  # V093 興元一面
        '王仙芝陷鄂州。',                              # V093 乾符四面
        '通考岑參南陽人{{YL|天寶三載}}進士解褐為衛率府兵曹參軍',   # V089 通考面
        '{{SK anchor|岑參兄弟皆好}}',                  # V090 兄弟皆好锚
        '宋之問詩故園長在目',                          # V091 注家故园面
        '平安火不至，上始懼。',                        # V091 至德一面
        '故世言「文章李益」以辨-{云}-。',              # V033 文章李益辨面
        '杜甫，字子美', '名可久，以字行，越州人。', '起，呉興人。',
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-074-scene': (1,), 'bg-074-city': (2,),
                           'bg-074-world': (3,), 'bg-074-person': (4,)}, bad)
    check_bgline_count(sql, 'text-work-t300-074-ws', 4, bad)
    # 恰新建 source 一枚（正反断言；复用三枚零删除）
    check_sources(sql, rb, ['source-ws-t300-074'],
                  ('source-quantangshi-523', 'source-zizhi-tongjian-events',
                   'source-xintangshu-wenyi'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-074',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '零校记账',                    # SCENE
        '三面账',                      # SCENE
        '分隔异形',                    # SCENE 　　 面
        '两制',                        # SCENE 净句两制
        '正文第二引第四十三例',        # SCENE
        '两面源账',                    # CITY V088 对偶面
        '恰新建 source-ws-t300-074 一枚',  # CITY
        '不升格',                      # CITY V048
        '四行块',                      # CITY 类目闭域
        '两通鉴窗口',                  # WORLD
        '通鑑唯一面',                  # WORLD 曲名面
        '只登不引',                    # WORLD tj-243/244/248
        '零铸造',                      # WORLD
        '跨域消歧',                    # WORLD 叔寶
        '本传零锚',                    # PERSON
        '品目面',                      # PERSON
        '无源即不引',                  # PERSON 诚实边界
        'KNOWN 零如实记录第五十一例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 95, bad)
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
              f'**两面源账（V088 对偶面）**（source-quantangshi-523 V018 立复用+**恰新建 '
              f'source-ws-t300-074 一枚**（V082/84/85/86/87/88 同型第七枚）·audit 恰一 INSERT/回滚'
              f'恰删一枚/复用三枚零删除断言）；**零校记账+三面排面**（全页 {{{{另|}}}} 零枚断言·存储='
              f'json 两联拆分=vol523 卷面两行逐字全同断言·选本页 <poem> 联行 \\u3000\\u3000 分隔形净文'
              f'全同只登记·{{{{VtextStart}}}} 四行面只登记）；**净句四针通鑑/史部全零而 qts 各恰一断言**'
              f'（与 V094 全零成两制）；**两通鉴窗口**（tj-192 貞觀論樂——本诗曲名通鑑唯一面+tj-247 會昌'
              f'四年杜牧上书——各全快照恰一·域空首引·窗口断言·tj-243/244/248 只登不引诚实记账·後庭花 '
              f'tj1/hist1/qts4+秦淮 tj0/hist0/qts3+亡國恨 qts1+叔寶 tj3 皆秦面 陳叔寶全零跨域消歧拆账'
              f'断言）；**本传零锚+两张旁及面**（快照无「==杜牧==」锚断言·xts-201 品目面+xts-203 阿房宮'
              f'赋面入引（复用 xintangshu-wenyi 域内·阿房宮 qts/tj 全零消歧断言）·xts-119/qss-03/qss-05 '
              f'只登不引——无源即不引·V018 署名 LIKELY 自认零重开）；负证机器复查七层（净句四针全零/qts '
              f'恰一+vol523 锚恰一+题面簇 qts2/ws4/tj0/hist0+本传零锚+杜牧 tj4/hist6+曲名称地诗句叔寶'
              f'消歧簇+论乐/上书针与只登三面唯一+品目/阿房面唯一+fetch 523 在册行断言+形制/类目闭域 '
              f'1/42/10/26/162/18/24/268 断言，快照变动即中止）；前提全库查重硬卡六件（V018 句读式域 '
              f'[V018]/复用三枚在册/source-ws-t300-074 未立/bg-074-scene 未立）+十二首引句零域断言；'
              f'SCENE 零标记对齐+首末联名入引+卷面锚+句读式零入引断言；CITY 七形制件入引+不升格/四行块'
              f'闭域声明入 locator；WORLD 三窗口针入引+零铸造/只登不引声明入 locator；PERSON 品目+阿房'
              f'宫面入引+本传零锚/无源即不引声明入 locator；判例只引不重开断言（含 V018 六首句读式/V087 '
              f'張祜面/V029 宋之問面/V033/V090–V094 诸面在内）；七绝四句 **1/1/1/1** 形制断言（V086/'
              f'V087/V088 同形制谱系）；零 KNOWN 反向断言；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
