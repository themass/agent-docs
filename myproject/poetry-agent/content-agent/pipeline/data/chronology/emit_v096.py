#!/usr/bin/env python3
"""阶段 D 第 77 首：生成 V096——高適《送李少府貶峽中王少府貶長沙》(work-t300-240, V018 已立) 四层背景。

**校记入面单枚（V093 单枚最小形态第二枚）**：全页 {{另|}} 恰一枚——末联「聖代{{另|即|祗}}今多雨露」；
剥主文（「即」）后页面诗面 = V018 存储八行 = 选本 json 四联逐字全同（断言）；异读「聖代祗今多雨露」
全快照四域（qts/ws/tj/hist）**全零**断言。

**ws 路复用+转录面只登账（V090 判例第五枚）**：source-ws-t300-240（V018 立——此诗 V018 走选本页路）
复用；vol214 锚「==[[送李少府貶峽中王少府貶長沙]]==」+指针「{{:…}}」（qts-wide 各恰一断言）；
source-quantangshi-214 未立（ledgered not quoted）。题面簇 qts=2/ws=2/tj=hist=0 拆账。

**净句八针 tj/hist/qts 全零断言**（V094/V095 谱系——此诗连卷面都没有句面：全零制）。

**WORLD 两通鉴窗口（幕职面与谏诤面）**：W1 tj-217 天寶十三「前封丘尉高適為掌書記」（哥舒翰幕职面——
封丘尉正是高適《封丘作》之职，只登不并读）；W2 tj-219 至德元「諫議大夫高適諫，以為不可」（永王璘
谏诤面）。tj-223 廣德「西川節度使高適不能救」面 **V024 已引只对照**；tj-219 余两面（適謀/安陸會盟）
只登拆账；「高適」tj5/hist8/ws3 拆账。

**PERSON 本传零锚+两寄面入引**：「=高適=」全 hist 零锚断言——旧唐書文苑下卷明言「唯高適官逹，自有傳」
（本传在别卷，不在快照十四文件——无锚即无锚）；入引两面**皆寄面**（高適在快照里只寄在杜甫两传）：
①jts-190下 甫传内適卒寄面「乃遊東蜀依高適。旣至而適卒。」（全hist恰一·域空首引·复用 source-
jiutangshu-wenyuan V016）；②xts-201 甫传吹台面「嘗從白及高適過汴州，酒酣登吹台」（全hist恰一·
域空首引·复用 source-xintangshu-wenyi V016）。開元天寳文士名位圈面（崔顥/王昌齡/高適/孟浩然）
**V031/V038 已引只对照不重开**（域占——只登不引第三因）；注家三面（虜酒/饑鷹/麓堂詩話）只登不引。
**恰零枚新建 source（V083 同型第七枚）**——复用四枚：ws-t300-240（V018）/tongjian-events（V015）/
jiutangshu-wenyuan（V016）/xintangshu-wenyi（V016）。KNOWN 零如实记录第五十二例。

用法: python3 -I emit_v096.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '送李少府貶峽中王少府貶長沙.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V214 = SNAP.qts['vol214.txt']
TJ217 = SNAP.tj['tj-217.txt']
TJ219 = SNAP.tj['tj-219.txt']
J190D = SNAP.hist['jts-卷190下.txt']
X201 = SNAP.hist['xts-卷201.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>', '</poem>',
                        'ws 选本页 <poem> 联名面存原样（校记一枚原样入面——V093 单枚最小形态第二枚）')
WS_HDR = slice_between(WS, '{{header',
                       '| notes    = {{Textquality|75%}}↑ [[全唐詩/卷214#送李少府貶峽中王少府貶長沙|全唐詩·卷214]]',
                       'ws 页头 header 八行（含「| times    = 唐」域空首引；notes 行 {{Textquality|75%}}+'
                       '↑ 回指卷214 转录面——整行域空首引）')
WS_CAT = slice_between(WS, '[[Category:唐詩]]', '[[Category:七言律詩]]',
                       'ws 页尾 category 两行（两行块 32 页闭域/七言律詩 38 页闭域——整理者动作不升格）')
W_FENGQIU = slice_between(TJ217, '前封丘尉高適為掌書記', '前封丘尉高適為掌書記',
                          '通鑑 tj-217 天寶十三年哥舒翰幕职面（全快照恰一·域空首引）')
W_JIAN = slice_between(TJ219, '諫議大夫高適諫，以為不可', '諫議大夫高適諫，以為不可',
                       '通鑑 tj-219 至德元年永王璘谏诤面（全快照恰一·域空首引）')
J_SHIZU = slice_between(J190D, '乃遊東蜀依高適', '旣至而適卒。',
                        '旧唐書卷190下 甫传内適卒寄面（甫依適而適已卒——高適卒面寄在甫传行旅叙事——'
                        '全hist恰一·域空首引；名位圈面 V031/V038 已占只对照不取）')
X_CHUITAI = slice_between(X201, '嘗從白及高適過汴州，酒酣登吹台，慷慨懷古，人莫測也。',
                          '嘗從白及高適過汴州，酒酣登吹台，慷慨懷古，人莫測也。',
                          '新唐書卷201 杜甫传内高適面（寄面——全hist恰一·域空首引）')

# ---------- V018 存储面重建（剥主文后页面诗面=存储=json 四联 逐字全同） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-240-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 8:
    raise SystemExit('V018 t300-240 存储面不是八行——存储面账须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[239]
if _sel['title'] != '送李少府貶峽中王少府貶長沙' or _sel['author'] != '高適':
    raise SystemExit('选本 240 题面/作者面变了——题面账须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 8, 2)] != _sel['paragraphs']:
    raise SystemExit('存储拆四联 != 选本 json 四联——存储面即选本 json 面断言失效')
if WS.count('{{另|') != 1:
    raise SystemExit(f'本页 {{另|}} 不再恰一枚（{WS.count("{{另|")}）——单枚校记账须重估')
if not re.search(r'聖代\{\{另\|即\|祗\}\}今多雨露', WS):
    raise SystemExit('末联校记枚位/两式变了——单枚校记账须重估')
_strip = re.sub(r'\{\{另\|([^|]*)\|[^}]*\}\}', r'\1',
                re.search(r'<poem>(.*?)</poem>', WS, re.S).group(1))
if ''.join(l.strip() for l in _strip.split('\n') if l) != ''.join(_stored):
    raise SystemExit('剥主文后页面诗面不再与存储逐字全同——存储即剥记页面诗面断言失效')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
# ① 净句八针 通鑑/史部/全唐詩 全零（全零制——连卷面也无句面）
for _c in _stored:
    _net = re.sub(r'[，。？！、]', '', _c)
    if _alltj.count(_net) != 0 or _hist.count(_net) != 0 or _allq.count(_net) != 0:
        raise SystemExit(f'净句「{_net}」在通鑑/史部/全唐詩不再全零——零面账须重估')
# ② vol214 转录面各恰一（紧排形锚）+ 题面簇
if V214.count('==[[送李少府貶峽中王少府貶長沙]]==') != 1 \
        or _allq.count('==[[送李少府貶峽中王少府貶長沙]]==') != 1:
    raise SystemExit('vol214 锚不再 qts-wide 恰一——转录面账须重估')
if _allq.count('{{:送李少府貶峽中王少府貶長沙}}') != 1:
    raise SystemExit('vol214 转录指针不再 qts-wide 恰一——转录面账须重估')
if _allq.count('送李少府貶峽中王少府貶長沙') != 2 or sum(t.count('送李少府貶峽中王少府貶長沙') for t in SNAP.ws.values()) != 2 \
        or _alltj.count('送李少府貶峽中王少府貶長沙') != 0 or _hist.count('送李少府貶峽中王少府貶長沙') != 0:
    raise SystemExit('题面簇分布变了——题面拆账须重估')
# ③ 高適 本传零锚 + 人面簇
if _hist.count('=高適=') != 0 or _hist.count('==高適==') != 0:
    raise SystemExit('快照出现高適本传锚——本传零锚断言须重估（人物面构造要改）')
if _alltj.count('高適') != 5 or _hist.count('高適') != 8 or sum(t.count('高適') for t in SNAP.ws.values()) != 3:
    raise SystemExit('「高適」面簇分布变了——人面拆账须重估')
# ④ 入引面唯一 + 只登面在册 + 已占域面在域（名位圈 V031/V038、tj-223 V024）
if _hist.count('乃遊東蜀依高適') != 1 or _hist.count('旣至而適卒') != 1:
    raise SystemExit('jts-190下 適卒寄面两端计数变了——PERSON P1 账须重估')
if _hist.count('嘗從白及高適過汴州，酒酣登吹台，慷慨懷古，人莫測也。') != 1:
    raise SystemExit('xts-201 吹台面不再全hist恰一——P2 账须重估')
for _z in ('虜酒千鍾不醉人', '饑鷹未飽肉側翅隨人飛', '高適嚴武韋迢郭受之詩'):
    if _hist.count(_z) != 1:
        raise SystemExit(f'注家只登面「{_z}」计数变了——只登账须重估')
for _occ in ('V031__menghaoran_suimuguinanshan_background.sql',
             'V038__menghaoran_sujiandejiiang_background.sql'):
    if '開元、天寳間，文士知名者' not in (POETRY_SQL_DIR / _occ).read_text(encoding='utf-8'):
        raise SystemExit(f'名位圈面不再 {_occ} 已引——只对照域占账须重估')
V024 = (POETRY_SQL_DIR / 'V024__denglou_background_sourced.sql').read_text(encoding='utf-8')
if '西川節度使高適不能救，於是劍南西山諸州亦入於吐蕃矣' not in V024:
    raise SystemExit('tj-223 面不再 V024 已引——只对照账须重估')
if _alltj.count('西川節度使高適不能救，於是劍南西山諸州亦入於吐蕃矣') != 1:
    raise SystemExit('tj-223 面通鑑计数变了——只登只对照账须重估')
# ⑤ 异读面全快照四域全零
if _allq.count('聖代祗今多雨露') != 0 or sum(t.count('聖代祗今多雨露') for t in SNAP.ws.values()) != 0 \
        or _alltj.count('聖代祗今多雨露') != 0 or _hist.count('聖代祗今多雨露') != 0:
    raise SystemExit('异读面不再全快照全零——校记两式账须重估')
# ⑥ fetch.log 在册凭证 + ws 形制闭域 + 页名唯一
if SNAP.fetch.count('全唐詩/卷214 -> vol214.txt 3162 chars') != 1:
    raise SystemExit('fetch.log 卷214 在册行变了——底本凭证断言失效')
if [k for k in SNAP.ws if k == PAGE] != [PAGE]:
    raise SystemExit('ws 页名唯一性账须重估')
_blk2 = sum(1 for t in SNAP.ws.values() if '[[Category:唐詩]]\n[[Category:七言律詩]]' in t)
_q7l = len([k for k, t in SNAP.ws.items() if '[[Category:七言律詩]]' in t])
_t75 = sum(1 for t in SNAP.ws.values() if 'Textquality|75%' in t)
_tm = sum(1 for t in SNAP.ws.values() if '| times    = 唐' in t)
_sb = sum(1 for t in SNAP.ws.values() if '{{唐詩三百首}}' in t)
if _blk2 != 32 or _q7l != 38 or _t75 != 162 or _tm != 101 or _sb != 268:
    raise SystemExit(f'ws 形制/类目闭域账变了（两行块 {_blk2}/七律 {_q7l}/75% {_t75}/times {_tm}/三百首 {_sb}）')

# ---------- 通鉴窗口断言 ----------
window(TJ217, W_FENGQIU, '天寶十三')
window(TJ219, W_JIAN, '至德元')

# ---------- 四层背景正文 ----------
BG = {
    'bg-240-scene': (
        '**校记入面单枚（V093 单枚最小形态第二枚）**：全页 {{另|}} **恰一枚**断言——末联「聖代{{另|'
        '即|祗}}今多雨露」；剥主文（「即」）后页面诗面=V018 存储八行=选本 json 四联**逐字全同**断言'
        '（生成段）；异读「聖代祗今多雨露」全快照四域**全零**断言。净句八针通鑑/史部/全唐詩**全零**'
        '断言——此诗连《全唐詩》卷面都没有句面（全零制——与 V095 卷面恰一成两制）。**正文第二引第四十'
        '四例**：V018 句读式「嗟君此別意何如，……暫時分手莫躊躇。」一引在先零重开硬断言——本迁移引'
        '存原样面（校记原样在面内），句读式不再入引。',
    ),
    'bg-240-city': (
        '**ws 路复用+转录面只登账（V090 判例第五枚）**：此诗 V018 走选本页路——source-ws-t300-240'
        '（V018 立）复用断言；《全唐詩》卷面只转录不存诗体：vol214 锚「==[[送李少府貶峽中王少府貶'
        '長沙]]==」+转录指针「{{:送李少府貶峽中王少府貶長沙}}」（qts-wide 各恰一断言·逐字节登记）——'
        '**source-quantangshi-214 未立（ledgered not quoted）**。题面簇 qts=2（锚+指针）/ws=2（title 行'
        '+notes 回指链）/tj=hist=0 拆账。页头八行含「| times    = 唐」域空首引；notes 行 {{Textquality|'
        '75%}}+↑ 回指卷214（75% 162 页闭域断言）；category 两行（两行块 32 页/七言律詩 38 页闭域断言）'
        '——类目是整理者动作（非史料声明、不升格 V048）。',
    ),
    'bg-240-world': (
        '**两通鉴窗口（幕职面与谏诤面）**：W1 tj-217 天寶十三年「前封丘尉高適為掌書記」（哥舒翰幕职面'
        '——全快照恰一·域空首引·窗口断言；「封丘尉」即高適《封丘作》之职——只登不并读本诗）；W2 tj-219'
        ' 至德元年「諫議大夫高適諫，以為不可」（永王璘分鎮谏诤面——全快照恰一·域空首引·窗口断言）。'
        'tj-223 廣德「西川節度使高適不能救」面 **V024 已引只对照不重开**断言；tj-219 余两面（召謀江東/'
        '安陸會盟）只登拆账；「高適」tj5/hist8/ws3 拆账。净句八针三库全零。**系年第七十一次判决**：'
        '两窗口只立该段纪年（天寶十三幕职/至德元谏诤——皆人物际遇面，与本诗送貶语境不相连）——'
        '**零铸造不变量**——不主张本诗作于任何年。',
    ),
    'bg-240-person': (
        '**本传零锚+两寄面入引**：快照十四史文件**无高適本传锚**断言（「=高適=」=0——旧唐書文苑下卷'
        '明言「唯高適官逹，自有傳」，其本传在别卷不在本快照；无锚即无锚）。快照里高適只寄在杜甫两传，'
        '入引两面**皆寄面**：①旧唐書卷190下 甫传内適卒寄面「乃遊東蜀依高適。旣至而適卒。」（甫入蜀依適'
        '而適已卒——高適卒面寄在甫传行旅叙事——全hist恰一·域空首引·零并读甫本事）；②新唐書卷201 甫传'
        '吹台面「嘗從白及高適過汴州，酒酣登吹台，慷慨懷古」（全hist恰一·域空首引·零并读甫本事）。'
        '開元天寳文士名位圈面（崔顥/王昌齡/高適/孟浩然「皆名位不振」）**V031/V038 已引只对照不重开**'
        '断言（域占只登不引第三因）；注家三面（虜酒千鍾/饑鷹側翅/麓堂詩話）只登不引。V018 署名 claim '
        '挂 LIKELY 零重开。**恰零枚新建 source（V083 同型第七枚）**——复用四枚：source-ws-t300-240'
        '（V018 立）/source-zizhi-tongjian-events（V015 立）/source-jiutangshu-wenyuan（V016 立——適卒'
        '寄面之本）/source-xintangshu-wenyi（V016 立——吹台面之本）；audit 断言本文件零 source INSERT、'
        '回滚零 source 删除。**KNOWN 零如实记录第五十二例**（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-240-scene': (1, 2), 'bg-240-city': (3, 4),
            'bg-240-world': (5, 6), 'bg-240-person': (7, 8)}
BG_AUDIENCE = {'bg-240-scene': 'PRIMARY', 'bg-240-city': 'JUNIOR',
               'bg-240-world': 'SENIOR', 'bg-240-person': 'JUNIOR'}
BG_TITLES = {
    'bg-240-scene': '眼前：八行送貶与一枚校记',
    'bg-240-city': '这座城：选本页路与卷面转录',
    'bg-240-world': '这个天下：幕职与谏诤两窗口',
    'bg-240-person': '这个人：两寄面与本传零锚',
}
CLAIMS = {
    'claim-bg-240-scene': ('FACT', 'LIKELY',
        '校记入面单枚（V093 单枚最小形态第二枚）：全页 {{另|}} 恰一枚断言（末联「聖代{{另|即|祗}}今多'
        '雨露」）；剥主文后页面诗面=存储八行=选本 json 四联逐字全同断言（生成段）；异读「聖代祗今多雨露」'
        '全快照四域全零断言；净句八针通鑑/史部/全唐詩全零断言（全零制——与 V095 卷面恰一成两制）；正文'
        '第二引第四十四例零重开（V018 句读式不重开断言）'),
    'claim-bg-240-city': ('FACT', 'LIKELY',
        'ws 路复用+转录面只登账（V090 判例第五枚）：source-ws-t300-240（V018 立）复用断言；vol214 紧排形'
        '锚+转录指针 qts-wide 各恰一断言（逐字节登记）·source-quantangshi-214 未立（ledgered not quoted）；'
        '题面簇 qts2/ws2/tj0/hist0 拆账；页头八行 times 行域空首引+notes 行 Textquality|75%+↑ 回指'
        '（162 页闭域断言）；category 两行（32 页/38 页闭域断言——整理者动作不升格 V048）'),
    'claim-bg-240-world': ('FACT', 'LIKELY',
        '**两通鉴窗口**：W1 tj-217 天寶十三哥舒翰幕职面「前封丘尉高適為掌書記」（全快照恰一·域空首引·'
        '窗口断言·封丘尉只登不并读）+ W2 tj-219 至德元永王璘谏诤面（全快照恰一·域空首引·窗口断言）；'
        'tj-223 廣德面 V024 已引只对照断言；tj-219 余两面只登拆账；「高適」tj5/hist8/ws3 拆账断言；净句'
        '八针三库全零；系年第七十一次判决两窗口只立该段纪年（际遇面与本诗送貶语境不相连）——零铸造不变量'),
    'claim-bg-240-person': ('FACT', 'LIKELY',
        '**本传零锚+两寄面入引**：快照无高適本传锚断言（=高適==0——旧唐書「自有傳」在别卷不在快照）；'
        'jts-190下 甫传内適卒寄面「乃遊東蜀依高適。旣至而適卒。」入引（全hist恰一·域空首引·零并读甫'
        '本事）+xts-201 甫传吹台寄面入引（全hist恰一·域空首引·零并读甫本事）；名位圈面 V031/V038 已引'
        '只对照不重开（域占）；注家三面只登不引；V018 署名 LIKELY 零重开；**恰零枚新建 source（V083 '
        '同型第七枚）**——复用 ws-t300-240/tongjian-events/jiutangshu-wenyuan/xintangshu-wenyi 四枚——'
        'audit 零 INSERT/回滚零 source 删除；KNOWN 零如实记录第五十二例'),
}
CITATIONS = [
    ('claim-bg-240-scene', 'source-ws-t300-240',
     '选本页 <poem> 联名面存原样（校记一枚原样在面内——**单枚校记账**在生成段；V018 句读式零重开不碰；'
     '此页源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-240-city', 'source-ws-t300-240',
     '页头 header 八行（times 行域空首引/notes 行 {{Textquality|75%}}+↑ 回指卷214——整行域空首引）+category '
     '两行（两行块 32 页/七言律詩 38 页闭域断言——整理者动作非史料声明、不升格 V048；转录面锚/指针各恰一'
     '拆账断言在生成段——source-quantangshi-214 未立 ledgered not quoted）',
     join(WS_HDR, WS_CAT)),
    ('claim-bg-240-world', 'source-zizhi-tongjian-events',
     '两通鉴窗口：天寶十三哥舒翰幕职（tj-217·全快照恰一·域空首引·窗口断言）……至德元永王璘谏诤（tj-219·'
     '全快照恰一·域空首引·窗口断言）；tj-223 面 V024 已引只对照；tj-219 余两面只登拆账；高適 tj5/hist8/ws3 '
     '拆账；零铸造不变量',
     join(W_FENGQIU, W_JIAN)),
    ('claim-bg-240-person', 'source-jiutangshu-wenyuan',
     '旧唐書卷190下 甫传内適卒寄面「乃遊東蜀依高適。旣至而適卒。」（高適卒面寄在甫传行旅叙事——全hist'
     '恰一·域空首引·零并读甫本事）；本传零锚断言（「自有傳」在别卷不在快照）+名位圈面 V031/V038 已占'
     '只对照断言在生成段；本源 V016 已立——复用零新建',
     J_SHIZU),
    ('claim-bg-240-person', 'source-xintangshu-wenyi',
     '新唐書卷201 杜甫传内高適寄面「嘗從白及高適過汴州，酒酣登吹台」（寄面——全hist恰一·域空首引·'
     '零并读杜甫本事）；本源 V016 已立——复用零新建',
     X_CHUITAI),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 77 首·七律八行 **2/2/2/2**——V090/V093/V094 同形制谱系）；史实'
                 '句均有逐字引证；系年第七十一次判决（两通鉴窗口只立该段纪年——天寶十三幕职/至德元谏诤'
                 '——皆人物际遇面与本诗送貶语境不相连——零铸造不变量——不主张本诗作于任何年）；**恰零枚'
                 '新建 source（V083 同型第七枚）**——复用四枚（ws-t300-240 V018 立/tongjian-events V015 立/'
                 'jiutangshu-wenyuan V016 立/xintangshu-wenyi V016 立）；audit 断言零 source INSERT/回滚零'
                 ' source 删除；**校记入面单枚（V093 单枚最小形态第二枚）**（全页 {{另|}} 恰一枚·末联'
                 '「聖代{{另|即|祗}}今多雨露」·剥主文后页面诗面=存储=json 四联逐字全同·异读「聖代祗今多'
                 '雨露」全快照四域全零）；**净句八针三库全零**（全零制——连卷面也无句面·与 V095 卷面恰一'
                 '成两制）；**转录面只登账（V090 判例第五枚）**（vol214 紧排形锚+指针各恰一·source-'
                 'quantangshi-214 未立 ledgered not quoted·题面簇 qts2/ws2/tj0/hist0 拆账）；category 两行'
                 '块 32 页/七律 38 页闭域（整理者动作不升格 V048）；**两通鉴窗口**（tj-217 天寶十三「前'
                 '封丘尉高適為掌書記」幕职面+tj-219 至德元「諫議大夫高適諫」谏诤面——各恰一·域空首引·'
                 'tj-223 面 V024 已引只对照·tj-219 余两面只登拆账·高適 tj5/hist8/ws3 拆账）；**本传零锚+'
                 '两寄面入引**（快照无「=高適=」锚断言——旧唐書「自有傳」在别卷·快照里高適只寄在杜甫两传·'
                 'jts-190下 甫传適卒寄面入引·xts-201 甫传吹台寄面入引（皆零并读甫本事）·名位圈面 V031/'
                 'V038 已引只对照不重开（域占）·注家三面只登不引·V018 '
                 '署名 LIKELY 零重开）；正文第二引第四十四例零重开；KNOWN 零如实记录第五十二例（audit '
                 '反向断言）；判例关键语零入引文。' for k in BG}


DESC_EN = 'Gao Shi\'s "Seeing Off Vice-Prefect Li, Demoted to the Gorges, and Vice-Prefect Wang, Demoted to Changsha" (work-t300-240) background layers (stage-D poem 77; seven-character regulated verse, eight lines, bgline mapping 2/2/2/2 — same lineage as V090/V093/V094). Dating verdict seventy-first: the two Tongjian windows establish only their own segments\' chronology (Tianbao 13 — Gao Shi serving on Geshu Han\'s staff as a former commandant of Fengqiu; Zhide 1st year — his remonstrance against Prince Yong\'s regional command) — career faces, unconnected to the poem\'s farewell-to-demotion context — zero minting, no claim about the poem\'s date. NEW SOURCE, exactly ZERO: seventh zero-new-source migration of the V083 type — four reused: source-ws-t300-240 (V018), source-zizhi-tongjian-events (V015), source-jiutangshu-wenyuan (V016), source-xintangshu-wenyi (V016); audit asserts zero poetry_source INSERT / zero source deletions. SINGLE-MARKER collation face (second instance of V093\'s minimal form): exactly one {{另|}} on the page ("聖代{{另|即|祗}}今多雨露"); after stripping to the main reading, the page poem face = V018 stored lines = selection-json couplets byte-identical; the variant reading appears zero times across the whole snapshot. The 8 net-sentence needles are zero across all three corpora — this poem has no sentence face even in the Quanshi volume face (the all-zero regime, contrasted with V095\'s exactly-once). TRANSCLUSION FACE, LEDGERED (fifth instance of the V090 precedent): vol214 carries the tight anchor + pointer (each exactly once qts-wide); source-quantangshi-214 NOT established. PERSON: NO own-biography anchor in the snapshot (asserted — the Old Tang Book itself says "only Gao Shi reached high office; he has his own biography", but that biography is outside these 14 files); inside the snapshot Gao Shi exists only borrowed inside Du Fu\'s two biographies — two quoted borrowed faces: JTS 190 lower, inside Du Fu\'s travel narrative ("he travelled to East Shu to rely on Gao Shi; by the time he arrived, Gao Shi had died") and XTS 201 (climbing the Blowing Terrace drunk with Li Bai and Gao Shi) — both with zero merging into Du Fu\'s story. The Kaiyuan/Tianbao literary-reputation circle face is ledgered but NOT quoted (V031/V038 already cited it — occupied domain, comparison only); the Guangde face likewise (V024); the commentator faces stay ledgered. KNOWN zero honestly recorded (fifty-second instance); body use-ceiling forty-fourth instance.'


def build():
    L = []
    A = L.append
    A("""-- V096：高適《送李少府貶峽中王少府貶長沙》(work-t300-240) 四层背景（阶段 D 第 77 首·单枚校记与本传零锚）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052、V053、V055–V095 已执行
--       （work-t300-240 与其 text-work-t300-240-ws 八行（version_code=ws-raw——V018 立此诗正文走
--       **选本页路**：维基文库页面 送李少府貶峽中王少府貶長沙，底本 全唐詩；存储八行=选本 json 四联
--       =**剥主文后的页面诗面**逐字全同（生成断言——单枚校记账：页面 {{另|}} 恰一枚，末联
--       「聖代{{另|即|祗}}今多雨露」——V093 单枚最小形态第二枚）；claim-t300-240-text 之 KNOWN
--       句读式「嗟君此別意何如，……暫時分手莫躊躇。」在册零重开不碰；source-ws-t300-240（V018 立）、
--       source-zizhi-tongjian-events（V015 立）、source-jiutangshu-wenyuan（V016 立——適卒寄面之本）、
--       source-xintangshu-wenyi（V016 立——吹台寄面之本）都是既有行——**本迁移恰零枚新建 source
--       （V083 同型第七枚）**——audit 断言本文件零 poetry_source INSERT、回滚零 source 删除；
--       person-tang-gao-shi（V018 挂名 LIKELY）；判例在册句（V018 诸首句读式、V024 西川不救面、
--       V029 宋之問诸面、V033「文章李益」辨面、V090–V095 岑面/寒食窗/卢纶传面/张九齡窗/泊秦淮窗——
--       只对照不重开）。
--
-- 数据源（可复现）：emit_v096.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/送李少府貶峽中王少府貶長沙.txt（<poem> 联名面存原样·{{另|}} 恰一枚；剥主文后与存储/json
--   逐字全同；异读「聖代祗今多雨露」全快照四域全零；页头八行含「| times    = 唐」域空首引；notes 行
--   {{Textquality|75%}}+↑ 回指卷214 转录面；category 两行——两行块 32 页闭域/七言律詩 38 页闭域）；
--   全唐詩快照卷214（锚「==[[送李少府貶峽中王少府貶長沙]]==」紧排形+指针「{{:…}}」各 qts-wide 恰一——
--   **转录面只登账**：诗体在卷面零面·净句八针全零断言——source-quantangshi-214 未立 ledgered not
--   quoted）+选本 json（第 240 首——題/作者面；四联=存储拆联断言）+V018 存储面重建（八行=json=剥记
--   页面诗面断言）+fetch.log（卷214 3162 chars 在册凭证只断言不入引）+通鑑 75 卷（**两通鉴窗口**：
--   tj-217 天寶十三「前封丘尉高適為掌書記」全快照恰一·域空首引·窗口断言；tj-219 至德元「諫議大夫高適
--   諫，以為不可」全快照恰一·域空首引·窗口断言；tj-223 廣德面 V024 已引只对照断言；tj-219 余两面只登
--   拆账；「高適」tj5/hist8/ws3 拆账断言）+史部 14 文件（**本传零锚断言**：快照无「=高適=」锚——旧唐書
--   文苑下「唯高適官逹，自有傳」本传在别卷；快照里高適只寄在杜甫两传——**適卒寄面入引**：jts-卷190下
--   「乃遊東蜀依高適。旣至而適卒。」全hist恰一·域空首引；**吹台寄面入引**：xts-卷201「嘗從白及高適過
--   汴州，酒酣登吹台」全hist恰一·域空首引；開元天寳文士名位圈面 V031/V038 已引只对照不重开（域占）；
--   注家三面（虜酒千鍾/饑鷹側翅/麓堂詩話）只登不引）+全唐詩负证（净句八针全零；题面簇 qts=2）+既有迁移引文域逐句查重——在册零重开、复用源
--   在册前提全部生成时断言。**系年第七十一次判决**：两通鉴窗口只立该段纪年（际遇面与本诗送貶语境不
--   相连）——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（PERSON 双寄面：適卒面+吹台面）+
--   4 background_line（七律八行 **2/2/2/2**：scene→1,2 city→3,4 world→5,6 person→7,8，
--   绑 text-work-t300-240-ws 的 8 行）+ 恰零枚新建 source（复用四枚）+ 不碰 poetry_text_line。
-- 不做：**不新建任何 source**（audit 断言零枚、回滚零 source 删除）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「本传在快照外、异读全零、幕职与谏诤只是际遇面」）：
--   * **单枚校记只登两式**：主文入存储（V018 已择「即」）、异读全快照零面——两式账对齐断言，不裁决
--     谁「更对」；
--   * **转录面只登账不引**：vol214 锚+指针是快照事实，source-quantangshi-214 未立——不引卷面（诗体
--     在卷面零面——引无可引）；
--   * **类目即类目**：两行块/七言律詩闭域是整理者动作——不升格（V048）；
--   * **两通鉴窗口只立该段纪年**：天寶十三幕职/至德元谏诤——人物际遇面与本诗送貶语境不相连；
--     「封丘尉」与《封丘作》只登不并读；tj-223 面 V024 已引只对照不重开；
--   * **本传零锚**：旧唐書自注「自有傳」而传不在快照——不假装有人物传；快照里高適只寄在杜甫两传，
--     兩入引面（適卒面/吹台面）都是甫传行旅叙事里的侧面不是本传——零并读甫本事；名位圈面 V031/V038
--     已引只对照不重开（域占）；注家三面只登不引；
--   * 「通鉴无名/净句全零」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第五十二例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014–V018/V020–V027/V029/V032/V033/V035/V039/V042/V047–V049/V052/V053/V055–V095
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 95，不含 96
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-240-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-240','source-zizhi-tongjian-events',
--          'source-jiutangshu-wenyuan','source-xintangshu-wenyi');      -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-240-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-240-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-240';                                  -- 4（2/2/2/2 绑八行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-240-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id IN ('source-jiutangshu-wenyuan',
--          'source-xintangshu-wenyi');                                  -- 各恰 1（V016 立——未增）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-240'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-240';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-240-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V096_rollback.sql（按 id 全枚举删除；**零 source 删除**——本迁移零新建；
--   ws-t300-240 系 V018 所立、tongjian-events 系 V015 所立、jiutangshu-wenyuan/xintangshu-wenyi
--   系 V016 所立——绝不删；work-t300-240 本体与其 text_line 8 行都是 V018 的行，绝不删）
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
            background_rows(BG, 'work-t300-240',
                            {'bg-240-scene': 'SCENE', 'bg-240-city': 'CITY',
                             'bg-240-world': 'WORLD', 'bg-240-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（PERSON 双源：名位面+吹台寄面） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（七律八行 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-240-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(96, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        96, BG, CLAIMS, [],
        ['-- V096 精确回滚：只删 V096 插入的行（id 全枚举）。**零 source 删除**——本迁移恰零枚',
         '-- 新建（V083 同型第七枚）；ws-t300-240 系 V018 所立、zizhi-tongjian-events 系 V015',
         '-- 所立、jiutangshu-wenyuan/xintangshu-wenyi 系 V016 所立——绝不删；',
         '-- work-t300-240 本体与其 text_line 8 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V096',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '嗟君此別意何如，……暫時分手莫躊躇。', ['V018']),
        ('本诗选本页源已立(V018 立——再复用前提)', 'source-ws-t300-240', None),
        ('通鑑事件源已立(V015 立——再复用前提)', 'source-zizhi-tongjian-events', None),
        ('旧唐書文苑源已立(V016 立——適卒寄面之本)', 'source-jiutangshu-wenyuan', None),
        ('新唐書文藝源已立(V016 立——吹台寄面之本)', 'source-xintangshu-wenyi', None),
        ('tj-223 面 V024 已引(只对照前提)', '西川節度使高適不能救，於是劍南西山諸州亦入於吐蕃矣', ['V024']),
        ('名位圈面 V031/V038 已引(域占只对照前提)', '開元、天寳間，文士知名者', ['V031', 'V038']),
        ('本迁移 content id 未立前提', 'bg-240-scene', [])):
    _mode = 'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 联名面存原样(域空首引——单枚校记在面内)', WS_POEM),
        ('ws title 行(域空首引)', '| title    = 送李少府貶峽中王少府貶長沙'),
        ('ws author 行(域空首引——高適署名整行既往未入引)', '| author   = 高適'),
        ('ws times 行(域空首引——header 切片含之时亦断)', '| times    = 唐'),
        ('ws notes 行 75%+回指卷214(域空首引)',
         '| notes    = {{Textquality|75%}}↑ [[全唐詩/卷214#送李少府貶峽中王少府貶長沙|全唐詩·卷214]]'),
        ('ws 类目两行块(域空首引——单行 V065 等已册只引两行整块)',
         '[[Category:唐詩]]\n[[Category:七言律詩]]'),
        ('通鑑 天寶十三幕职针(域空首引)', '前封丘尉高適為掌書記'),
        ('通鑑 至德元谏诤针(域空首引)', '諫議大夫高適諫，以為不可'),
        ('旧唐書 甫传依適针(域空首引)', '乃遊東蜀依高適'),
        ('旧唐書 適卒寄面针(域空首引)', '旣至而適卒。'),
        ('新唐書 吹台寄面针(域空首引)', '嘗從白及高適過汴州，酒酣登吹台，慷慨懷古，人莫測也。')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_HDR, WS_CAT, W_FENGQIU, W_JIAN, J_SHIZU, X_CHUITAI]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：单枚校记对齐
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-240-scene' and s == 'source-ws-t300-240')
    if s_ws.count('{{另|') != 1:
        bad.append(f'SCENE 引文（<poem> 面）校记标记不再恰一（{s_ws.count("{{另|")}）——单枚最小形态账须对齐')
    if '聖代{{另|即|祗}}今多雨露' not in s_ws:
        bad.append('SCENE 末联校记枚未原样入引文（存原样硬卡）')
    if '嗟君此別意何如' not in s_ws or '暫時分手莫躊躇。' not in s_ws:
        bad.append('SCENE 首联名/末联名未入引文（存原样面硬卡）')
    if '嗟君此別意何如，……暫時分手莫躊躇。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样面，句读式不重开')
    if '聖代祗今多雨露' in cited:
        bad.append('异读面入引文了——异读只登记不入引（全快照零面断言）')
    # CITY：header（times+notes 回指）+category 两行入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-240-city' and s == 'source-ws-t300-240')
    for tok in ('| title    = 送李少府貶峽中王少府貶長沙', '| author   = 高適', '| times    = 唐',
                '| notes    = {{Textquality|75%}}↑ [[全唐詩/卷214#送李少府貶峽中王少府貶長沙|全唐詩·卷214]]',
                '[[Category:唐詩]]', '[[Category:七言律詩]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（页头+类目硬卡）')
    c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-240-city' and s == 'source-ws-t300-240')
    if '不升格' not in c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    if 'ledgered not quoted' not in c_loc:
        bad.append('CITY 选本 locator 须含「ledgered not quoted」（quantangshi-214 未立记账）')
    # WORLD：两窗口都入引
    w_tj = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-240-world' and s == 'source-zizhi-tongjian-events')
    for tok in ('前封丘尉高適為掌書記', '諫議大夫高適諫，以為不可'):
        if tok not in w_tj:
            bad.append(f'WORLD 通鉴窗口针「{tok[:12]}」未入引文（两窗口入册硬卡）')
    if '西川節度使高適不能救' in cited:
        bad.append('tj-223 面重开了——V024 已引只对照不重开')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-240-world' and s == 'source-zizhi-tongjian-events')
    if '零铸造' not in w_loc:
        bad.append('WORLD 通鉴 locator 须含「零铸造」声明（系年判决记账）')
    if '只对照' not in w_loc:
        bad.append('WORLD 通鉴 locator 须含「只对照」声明（tj-223 V024 已引记账）')
    # PERSON：两面入引+本传零锚声明
    p_j = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-240-person' and s == 'source-jiutangshu-wenyuan')
    if '乃遊東蜀依高適' not in p_j or '旣至而適卒。' not in p_j:
        bad.append('PERSON 適卒寄面两端未原样入引文（寄面硬卡）')
    p_x = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-240-person' and s == 'source-xintangshu-wenyi')
    if '登吹台' not in p_x:
        bad.append('PERSON 吹台寄面要素未入引文（寄面硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-240-person' and s == 'source-jiutangshu-wenyuan')
    if '本传零锚' not in p_loc:
        bad.append('PERSON 旧唐书 locator 须含「本传零锚」声明（诚实记账）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '嗟君此別意何如，……暫時分手莫躊躇。',         # V018 本诗句读式
        '海上生明月，……還寢夢佳期。',                 # V018/V094
        '煙籠寒水月籠沙，……隔江猶唱後庭花。',         # V018/V095
        '雲開遠見漢陽城，……更堪江上鼓鼙聲。',         # V018 131
        '春城無處不飛花，……輕煙散入五侯家。',         # V018 283
        '故園東望路漫漫，……憑君傳語報平安。',         # V018 300
        '聯步趨丹陛，……自覺諫書稀。',                 # V018 298
        '輪臺城頭夜吹角，……今見功名勝古人。',          # V018 296
        '西川節度使高適不能救，於是劍南西山諸州亦入於吐蕃矣',  # V024 已引
        '開元、天寳間，文士知名者',                    # V031/V038 已引（域占）
        '皆坐附會張易之貶嶺南，逃歸東都',              # V029
        '宋之問，虢州弘農人。',                        # V029
        '===附 韓翃===',                              # V092
        '翃字君平，南陽人。',                          # V092
        '==盧綸==',                                    # V093
        '盧綸字允言，河中蒲人。避天寶亂，客鄱陽。',      # V093
        '張九齡之文，如輕縑素練，實濟時用，而微窘邊幅。',  # V094
        '御史大夫杜淹曰',                              # V095
        '譎怪則李賀、杜牧、李商隱',                    # V095 品目面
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
    check_shape(BG_LINES, {'bg-240-scene': (1, 2), 'bg-240-city': (3, 4),
                           'bg-240-world': (5, 6), 'bg-240-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-240-ws', 8, bad)
    # 恰零枚新建 source（正反断言；复用源零删除）
    check_sources(sql, rb, [],
                  ('source-ws-t300-240', 'source-zizhi-tongjian-events',
                   'source-jiutangshu-wenyuan', 'source-xintangshu-wenyi'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-240',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '校记入面单枚',                # SCENE V093 第二枚
        '逐字全同',                    # SCENE
        '全零制',                      # SCENE 净句
        '正文第二引第四十四例',        # SCENE
        '转录面只登账',                # CITY V090 判例第五枚
        'ledgered not quoted',         # CITY quantangshi-214 未立
        '不升格',                      # CITY V048
        '两通鉴窗口',                  # WORLD
        '只对照',                      # WORLD tj-223 V024
        '零铸造',                      # WORLD
        '拆账',                        # WORLD 高適
        '本传零锚',                    # PERSON
        '名位圈',                      # PERSON 域占只对照
        '寄面',                        # PERSON 吹台
        '恰零枚新建 source',           # PERSON V083 同型第七枚
        'KNOWN 零如实记录第五十二例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 96, bad)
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
        print(f'dry-run: sql {len(sql)} B, rollback {len(rb)} B — 引文 7 切片逐字过审且全部进引文；'
              f'**校记入面单枚（V093 单枚最小形态第二枚）**（全页 {{{{另|}}}} 恰一枚断言·末联'
              f'「聖代{{{{另|即|祗}}}}今多雨露」原样入面·剥主文后页面诗面=V018 存储=json 四联逐字全同'
              f'断言·异读「聖代祗今多雨露」全快照四域全零断言）；**净句八针三库全零**（全零制——连卷面'
              f'也无句面·与 V095 卷面恰一成两制）；**ws 路复用+转录面只登账（V090 判例第五枚）**（source-'
              f'ws-t300-240 V018 立复用·vol214 紧排形锚+指针各 qts-wide 恰一·source-quantangshi-214 未立 '
              f'ledgered not quoted·题面簇 qts2/ws2/tj0/hist0 拆账）；**类目两行块 32 页/七律 38 页闭域+'
              f'Textquality|75% 162 页闭域+times 101 页闭域**（整理者动作不升格 V048·页头八行整块域空首引）；'
              f'**两通鉴窗口**（天寶十三「前封丘尉高適為掌書記」+至德元「諫議大夫高適諫，以為不可」——各'
              f'全快照恰一·域空首引·窗口断言·tj-223 面 V024 已引只对照断言·tj-219 余两面只登拆账——高適 '
              f'tj5/hist8/ws3 拆账断言）；**本传零锚+两寄面入引**（快照无「=高適=」锚断言·快照里高適只寄'
              f'在杜甫两传·jts-190下 甫传適卒寄面「乃遊東蜀依高適。旣至而適卒。」入引·xts-201 甫传吹台'
              f'寄面入引（皆零并读甫本事）·名位圈面 V031/V038 已引只对照不重开（域占）·注家三面只登'
              f'不引）；负证机器复查七层（净句八针全零+vol214 锚/指针各恰一+题面簇拆账+本传零锚+高適簇 '
              f'5/8/3+寄面两端/吹台/注家三面唯一+V024 已引面在域+异读全零+fetch 214 在册行断言+闭域账 '
              f'32/38/162/101/268 断言，快照变动即中止）；前提全库查重硬卡七件（V018 句读式域 [V018]/复用'
              f'四枚在册/bg-240-scene 未立/tj-223 面域 [V024]）+十首引句零域断言；SCENE 恰一标记对齐+校记'
              f'枚原样入引+首末联名入引+句读式/异读零入引断言；CITY 六形制件入引+不升格/ledgered not quoted '
              f'声明入 locator；WORLD 两窗口针入引+零铸造/只对照声明入 locator+tj-223 面零入引断言；PERSON '
              f'名位+吹台要素入引+本传零锚声明入 locator；判例只引不重开断言（含 V018 七首句读式/V024/V029 '
              f'宋之問面/V033/V087/V090–V095 诸面在内）；七律八行 **2/2/2/2** 形制断言（V090/V093/V094 同'
              f'形制谱系）；零 KNOWN 反向断言；**恰零枚新建 source 正反断言（INSERT 零枚/回滚零 source '
              f'删除）+复用四枚零删除断言（V083 同型第七枚）**；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
