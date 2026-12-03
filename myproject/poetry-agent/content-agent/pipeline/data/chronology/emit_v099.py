#!/usr/bin/env python3
"""阶段 D 第 80 首：生成 V099——杜牧《金谷園》(work-t300-079, V018 已立·卷面路) 四层背景。

**恰新建两枚 source（判例第一枚）**：source-ws-t300-079（选本页·V018 走卷面路页面无源）+
source-xintangshu-166（新唐書卷166 列傳第九十一 賈杜令狐——**杜牧本传在而 V016 文艺源只覆盖
201–203**——本传有其面无其源，郑畋「有名无传」的对偶面）。

**页面零校记而正文实读异（判例第二枚）+ 互文旁证面（判例第一枚）**：存储四句连读=vol525 卷面**逐字全同**
（卷面一行一联——去行切分后标点面直接全同，041 须剥括记而此诗连括记都不需）=json 两联；页 faced 四行**无标点裸面**+末句
「落花猶似**墜**樓人」≠存储/卷面「**墮**樓」——页面 {{另|}} 零枚。拆账：「落花猶似墜樓人」ws 恰一
（只此页）/qts/tj/hist 全零断言；「落花猶似墮樓人」qts 恰一（只 vol557→525）/ws/tj/hist 全零断言。
**互文旁证**：vol523 同作者杜牧《題桃花夫人{{*|即息夫人}}廟》「至竟息亡緣底事，可憐金谷墜樓人。」
——「墜樓」形在快照内有同作者他诗旁证面（恰一断言），照登不裁决。

**用事零面（咏史诗的 WORLD=典的历史）**：石崇通鑑零面（tj「金谷」×2 皆无关：tj-244 金谷琐碎财计面
+tj-264 善治金谷——皆 NOHEAD/拆账只登）；綠珠案两史有面：旧唐書文苑喬知之《綠珠篇》面入引（复用
source-jiutangshu-wenyuan）、通鑑《綠珠怨》面 V065 已引同案异辞**只对照不重开**（jts 婢感憤自殺 vs
tj 碧玉赴井死；婢名窈娘/碧玉两说并登不裁决）；仇注注面：快照石崇唯一面是仇兆鰲杜甫注引两处——
注家隶事非本诗用事断言。

KNOWN 零如实记录第五十五例。用法: python3 -I emit_v099.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '金谷園__杜牧_.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V525 = SNAP.qts['vol525.txt']
V523 = SNAP.qts['vol523.txt']
J190M = SNAP.hist['jts-卷190中.txt']
Q03 = SNAP.hist['qss-卷03.txt']
Q05 = SNAP.hist['qss-卷05.txt']
X166 = SNAP.hist['xts-卷166.txt']
TJ243 = SNAP.tj['tj-243.txt']
TJ248 = SNAP.tj['tj-248.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>', '</poem>',
                        'ws 选本页 <poem> 裸四行面（无标点+末句「墜樓」实读——页面零校记判例面在面内）')
WS_HDR = slice_between(WS, '{{header', '| notes    = {{唐詩三百首}}{{Textquality|50%}}',
                       'ws 页头（title/author 域空首引；notes 行三百首在前+50% 在后——2 页闭域异形制）')
WS_CAT = slice_between(WS, '[[Category:唐詩]]', '[[分类:洛陽相關作品]]',
                       'ws 页尾 category 四行（第四行简体「分类」320 页唯一——1 页闭域；三行块 5 页闭域'
                       '/七绝 42/怀古 10——整理者动作不升格）')
V525_POEM = slice_between(V525, '繁華事散逐香塵，流水無情草自春。', '落花猶似墮樓人。\n</poem>',
                          '全唐詩 vol525 卷面两联面（一行一联；「墮樓」正读——与存储四句连读去行全同断言；V018 路之本）')
V523_POEM = slice_between(V523, '細腰宮裏露桃新，脈脈無言度幾春。', '可憐金谷墜樓人。',
                          '全唐詩 vol523 杜牧《題桃花夫人{{*|即息夫人}}廟》面（「墜樓」同作者旁证面——互文只登）')
J_LZ = slice_between(J190M, '知之有侍婢曰窈娘', '婢感憤自殺。',
                     '旧唐書文苑喬知之面（《綠珠篇》寄情婢死——jts 域·复用 source-jiutangshu-wenyuan）')
Q3_SC = slice_between(Q03, '石崇思歸引高歌凌雲兮樂餘年', '石崇思歸引高歌凌雲兮樂餘年',
                      '仇注 qss-卷03 石崇《思歸引》注面（注家隶事——复用 source-dushi-xiangzhu-03）')
Q5_SC = slice_between(Q05, '石崇大雅吟啟土萬里志在翼亮', '石崇大雅吟啟土萬里志在翼亮',
                      '仇注 qss-卷05 石崇《大雅吟》注面')
Q5_DM = slice_between(Q05, '後來杜牧亦有樂游原上望昭陵之句', '士無不遇之歎也',
                      '仇注 qss-卷05 引杜牧面（杜甫注系统里杜牧被引——复用 source-dushi-xiangzhu-05）')
X166_BIO = slice_between(X166, '==從郁子 牧==', '拜殿中侍御史內供奉。',
                         '新唐書卷166 杜牧本传面（「牧，字牧之…復舉賢良方正」——XTS-166 源本迁移新立）')
T_ZC = slice_between(TJ243, '賢良方正裴休、李郃、李甘、杜牧、馬植、崔璵、王式、崔慎由等二十二人中第',
                     '賢良方正裴休、李郃、李甘、杜牧、馬植、崔璵、王式、崔慎由等二十二人中第',
                     '通鑑 tj-243 太和制策面（全快照恰一·域空首引）')
T_YA = slice_between(TJ248, '詔史館修撰杜牧撰《丹遺愛碑》以紀之', '詔史館修撰杜牧撰《丹遺愛碑》以紀之',
                     '通鑑 tj-248 大中遺愛碑面（全快照恰一·域空首引）')

# ---------- V018 存储面重建（存储四句连读=vol525 去行连读标点面全同=json 两联——连括记都不需） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-079-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 4:
    raise SystemExit('V018 t300-079 存储面不是四行——存储面账须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[78]
if _sel['title'] != '金谷園' or _sel['author'] != '杜牧':
    raise SystemExit('选本 79 题面/作者面变了——题面账须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 4, 2)] != _sel['paragraphs']:
    raise SystemExit('存储拆两联 != 选本 json 两联——存储面即选本 json 面断言失效')
_v525_poem = re.search(r'===金谷園===\n<poem>\n(.*?)</poem>', V525, re.S).group(1).rstrip('\n')
if _v525_poem.count('\n') != 1 or ''.join(_stored) != _v525_poem.replace('\n', ''):
    raise SystemExit('存储面不再与 vol525 卷面去行切分后逐字全同——全同断言失效')
if WS.count('{{另|') != 0:
    raise SystemExit(f'本页出现 {{{{另|}}}}（{WS.count("{{另|")}）——页面零校记断言须重估')
_ws_poem = re.search(r'<poem>(.*?)</poem>', WS, re.S).group(1)
if '落花猶似墜樓人' not in _ws_poem or '，' in _ws_poem or '。' in _ws_poem:
    raise SystemExit('页面裸面无标点+「墜樓」实读面变了——判例第二枚断言须重估')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
# ① 两读面拆账：页面读只此页；卷面读只 vol525；同作者旁证面只 vol523
if sum(t.count('落花猶似墜樓人') for t in SNAP.ws.values()) != 1 \
        or _allq.count('落花猶似墜樓人') != 0 or _alltj.count('落花猶似墜樓人') != 0 \
        or _hist.count('落花猶似墜樓人') != 0:
    raise SystemExit('页面实读面不再只此一页——异读拆账须重估')
if _allq.count('落花猶似墮樓人') != 1 or sum(t.count('落花猶似墮樓人') for t in SNAP.ws.values()) != 0 \
        or _alltj.count('落花猶似墮樓人') != 0 or _hist.count('落花猶似墮樓人') != 0:
    raise SystemExit('卷面读面不再只 vol525——正读拆账须重估')
if _allq.count('可憐金谷墜樓人') != 1 or '可憐金谷墜樓人' not in V523:
    raise SystemExit('同作者互文旁证面变了——vol523 題桃花夫人廟只登断言须重估')
# ② 題同詩異：张继同名诗转录面唯一
if V018.count('===金谷園===') >= 1 and _allq.count('==[[金谷園 (張繼)|金谷園]]==') != 1:
    raise SystemExit('vol242 張繼同名詩转录面变了——題同詩異只登拆账须重估')
# ③ 用事簇拆账：石崇通鉴零面；綠珠两史各恰一
if _alltj.count('石崇') != 0 or _hist.count('石崇') != 2 or _allq.count('石崇') != 1:
    raise SystemExit('「石崇」面簇分布变了——用事零面拆账须重估')
if _alltj.count('綠珠') != 1 or _hist.count('綠珠') != 1 or '綠珠' not in J190M \
        or _allq.count('綠珠') != 0 or sum(t.count('綠珠') for t in SNAP.ws.values()) != 0:
    raise SystemExit('「綠珠」面簇分布变了——jts 面入引/tj 面域占拆账须重估')
if _alltj.count('金谷') != 2:
    raise SystemExit('tj「金谷」两面（财计无关面）变了——用事零面断言须重估')
# ④ 通鉴三面各恰一 + jts 面恰一
for _z, _t in (('賢良方正裴休、李郃、李甘、杜牧、馬植、崔璵、王式、崔慎由等二十二人中第', _alltj),
               ('詔史館修撰杜牧撰《丹遺愛碑》以紀之', _alltj),
               ('知之作《綠珠怨》詩以寄之，碧玉赴井死。', _alltj),
               ('知之有侍婢曰窈娘', _hist)):
    if _t.count(_z) != 1:
        raise SystemExit(f'面针「{_z[:12]}…」计数变了——入引/域占拆账须重估')
# ⑤ 杜牧面簇 + xts-166 本传锚唯一 + 文艺源界
if _alltj.count('杜牧') != 4 or _hist.count('杜牧') != 6 \
        or _allq.count('杜牧') != 13 or sum(t.count('杜牧') for t in SNAP.ws.values()) != 12:
    raise SystemExit('「杜牧」面簇分布变了——人面拆账须重估')
if X166.count('==從郁子 牧==') != 1 or _hist.count('字牧之') != 1:
    raise SystemExit('xts-166 本传锚/字面变了——PERSON 本传账须重估')
# ⑥ 仇注注面各恰一
for _z, _t in (('石崇思歸引高歌凌雲兮樂餘年', Q03), ('石崇大雅吟啟土萬里志在翼亮', Q05),
               ('後來杜牧亦有樂游原上望昭陵之句', Q05)):
    if _t.count(_z) != 1:
        raise SystemExit(f'仇注注面「{_z[:12]}…」变了——注家隶事只登断言须重估')
# ⑦ fetch 在册凭证 + ws 形制闭域 + 页名唯一
if SNAP.fetch.count('全唐詩/卷525 -> vol525.txt 4688 chars') != 1 \
        or SNAP.fetch.count('全唐詩/卷523 -> vol523.txt 6824 chars') != 1:
    raise SystemExit('fetch.log 卷523/525 在册行变了——底本凭证断言失效')
if [k for k in SNAP.ws if k == PAGE] != [PAGE]:
    raise SystemExit('ws 页名唯一性账须重估')
_blk3 = sum(1 for t in SNAP.ws.values() if '[[Category:唐詩]]\n[[Category:七言絕句]]\n[[Category:懷古詩]]' in t)
_blk4 = sum(1 for t in SNAP.ws.values()
            if '[[Category:唐詩]]\n[[Category:七言絕句]]\n[[Category:懷古詩]]\n[[分类:洛陽相關作品]]' in t)
_jian = sum(1 for t in SNAP.ws.values() if '[[分类:' in t)
_notes_alt = sum(1 for t in SNAP.ws.values() if '| notes    = {{唐詩三百首}}{{Textquality|50%}}' in t)
_q7j = sum(1 for t in SNAP.ws.values() if '[[Category:七言絕句]]' in t)
_hg = sum(1 for t in SNAP.ws.values() if '[[Category:懷古詩]]' in t)
_tang = sum(1 for t in SNAP.ws.values() if '{{唐朝作品}}' in t)
if _blk3 != 5 or _blk4 != 1 or _jian != 1 or _notes_alt != 2 or _q7j != 42 or _hg != 10 or _tang != 313:
    raise SystemExit(f'ws 形制/类目闭域账变了（三行块 {_blk3}/四行块 {_blk4}/简体分类 {_jian}/'
                     f'notes 异形 {_notes_alt}/七绝 {_q7j}/怀古 {_hg}/唐朝作品 {_tang}）')

# ---------- 通鉴窗口断言 ----------
window(TJ243, T_ZC, '太和')
window(TJ248, T_YA, '大中')

# ---------- 四层背景正文 ----------
BG = {
    'bg-079-scene': (
        '**三面账+页面零校记而正文实读异（判例第二枚）**：存储四句连读=vol525 卷面标点面（一行一联）'
        '**去行逐字全同**断言（041 须剥括记方全同——此诗连括记都不需）=选本 json 两联断言；页面 <poem> 面是**裸四行无标点面**'
        '+末句「落花猶似**墜**樓人」异于存储/卷面「**墮**樓」——页面 {{另|}} **零枚**断言。拆账：页面读'
        '「落花猶似墜樓人」只此页（qts/tj/hist 全零断言）、正读「落花猶似墮樓人」只 vol525 断言。'
        '**互文旁证面（判例第一枚：同作者他诗在快照内为异读作旁证）**：vol523 杜牧《題桃花夫人'
        '{{*|即息夫人}}廟》「至竟息亡緣底事，可憐金谷墜樓人。」恰一断言——「墜樓」形快照内有杜牧自用'
        '一面，**照登不裁决**（旁证不是裁定）。**正文第二引第四十七例**：V018 句读式「繁華事散逐香塵，'
        '……落花猶似墮樓人。」一引在先零重开硬断言——本迁移引存原样两面（页面裸面+卷面标点面）。',
    ),
    'bg-079-city': (
        '**恰新建两枚 source（判例第一枚）**：source-ws-t300-079（选本页·V018 走《全唐詩》卷面路'
        '——source-quantangshi-525 V018 立复用——页面无源，本迁移立页源）+ source-xintangshu-166'
        '（新唐書卷166 列傳第九十一 賈杜令狐——**杜牧本传在而 V016 文艺源只覆盖 201–203——本传有其面'
        '而无其源**；郑畋「有名无传」的对偶面）。audit 断言恰二枚 source INSERT、回滚恰删此二枚；复用六枚'
        '（525/523/jts-wenyuan/仇注 03/05/通鑑）零新建零删除。**題同詩異只登拆账**：vol242 張繼《金谷園》'
        '转录面恰一断言（只登不引）；「金谷」qts9（020/021/027/028/242×3/523/525）拆账。形制异形面：'
        'notes 行 {{唐詩三百首}}在前+{{Textquality|50%}}在后 **2 页闭域**（另一页何滿子張祜）断言；'
        'category 四行块——第四行「[[分类:洛陽相關作品]]」为 320 页**唯一简体「分类」**（1 页闭域断言——'
        '整理者动作不升格 V048）；三行块 5 页闭域/七绝 42/怀古 10 断言；{{唐朝作品}} 313 页闭域断言；'
        '页头无 times/edition 行断言。',
    ),
    'bg-079-world': (
        '**用事零面（咏史诗的 WORLD=典的历史）**：金谷園为西晋石崇别墅——**石崇通鑑零面**断言：tj'
        '「金谷」×2 皆无关（tj-244 宰相不宜兼金谷瑣碎财计面+tj-264 善治金谷——只登拆账断言）；「石崇」'
        'tj0/hist2（皆仇注引面）/qts1（vol539）拆账断言。**綠珠案两史有面**：旧唐書文苑喬知之面入引'
        '（「知之有侍婢曰窈娘…因作《綠珠篇》以寄情…婢感憤自殺。」——复用 source-jiutangshu-wenyuan'
        '断言·域空首引）；通鑑「知之作《綠珠怨》詩以寄之，碧玉赴井死。」V065 已引——**同案异辞只对照'
        '不重开**断言（婢名窈娘/碧玉两说并登不裁决；jts 恰一/tj 恰一拆账）。**仇注注面**：快照石崇唯一'
        '正面是仇兆鰲杜甫注两处隶事（《思歸引》/《大雅吟》复用 source-dushi-xiangzhu-03/-05 断言）——'
        '**注家隶事非本诗用事断言**只登；同一注系统还引杜牧（樂游原望昭陵句）。**系年第七十四次判决**：'
        '本诗怀古之作零通鑑窗口立年（典在唐前）——作者身历两通鑑面在 PERSON 层只立该段纪年——**零铸造'
        '不变量**。',
    ),
    'bg-079-person': (
        '**本传面（三制第三制）**：崔顥锚在面（V097）、鄭畋有名无传（V098）、杜牧**传在而该卷从未被源'
        '化**——恰新建 source-xintangshu-166 之另一半：「==從郁子 牧==…牧，字牧之，善屬文。第進士，'
        '復舉賢良方正。…拜殿中侍御史內供奉。」（本传在卷166 賈餞杜牧令狐家传——「從郁子 牧」编次面断言·'
        '域空首引）。**两源并登一事**：xts 传「復舉賢良方正」与通鑑太和制策面「賢良方正裴休、李郃、'
        '李甘、杜牧…二十二人中第」（window 太和断言）一事两录——并登不裁决断言；大中遺愛碑面「詔史館'
        '修撰杜牧撰《丹遺愛碑》以紀之」（window 大中断言——作者史館修撰官位面）。**只登不引面**：xts-201'
        '「譎怪則李賀、杜牧、李商隱」/xts-203 阿房宮面 V095 已引域占只对照断言；xts-119 白居易传「而杜'
        '牧謂」评点面——卷119 无源即不引断言。「杜牧」tj4/hist6/qts13/ws12 拆账断言。V018 署名 claim 挂 '
        'LIKELY 零重开（卷面锚不含署名断言照 V018）。KNOWN 零如实记录第五十五例（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-079-scene': (1,), 'bg-079-city': (2,),
            'bg-079-world': (3,), 'bg-079-person': (4,)}
BG_AUDIENCE = {'bg-079-scene': 'PRIMARY', 'bg-079-city': 'JUNIOR',
               'bg-079-world': 'SENIOR', 'bg-079-person': 'JUNIOR'}
BG_TITLES = {
    'bg-079-scene': '眼前：四行与一枚未标异字',
    'bg-079-city': '这座城：两枚新源与同名卷面',
    'bg-079-world': '这个天下：金谷典面的有与无',
    'bg-079-person': '这个人：传在而源无的那一卷',
}
CLAIMS = {
    'claim-bg-079-scene': ('FACT', 'LIKELY',
        '三面账+页面零校记而正文实读异（判例第二枚）：存储四句连读=vol525 标点面去行逐字全同断言=json 两联断言；'
        '页面裸四行无标点+「墜樓」实读断言（{{另|}} 零枚）；两读面拆账各恰一断言；互文旁证面（判例第一枚：'
        'vol523 同作者杜牧自用「可憐金谷墜樓人」恰一断言——照登不裁决）；正文第二引第四十七例零重开'
        '（V018 句读式不重开断言）'),
    'claim-bg-079-city': ('FACT', 'LIKELY',
        '恰新建两枚 source（判例第一枚）：source-ws-t300-079 页源+source-xintangshu-166 本传源（本传有'
        '面而无其源——V016 文艺源只 201–203 断言）；audit 恰二 INSERT/回滚恰删二枚+复用六枚零删除断言；'
        '題同詩異只登拆账（vol242 張繼同名转录面恰一断言）；notes 三百首前置 2 页闭域断言；简体「分类」'
        '320 页唯一 1 页闭域断言（整理者动作不升格 V048）；三行块 5/七绝 42/怀古 10/{{唐朝作品}} 313 页'
        '闭域+页头无 times/edition 行断言'),
    'claim-bg-079-world': ('FACT', 'LIKELY',
        '用事零面（咏史诗的 WORLD=典的历史）：石崇通鑑零面断言（tj 金谷×2 皆财计无关只登拆账）；石崇 '
        'tj0/hist2（皆仇注引面）/qts1 拆账；綠珠案 jts 喬知之《綠珠篇》面入引（复用 jts-wenyuan·域空首引）'
        '+通鑑綠珠怨面 V065 域占同案异辞只对照不重开断言（窈娘/碧玉两说并登不裁决）；仇注隶事两面复用 '
        'xiangzhu-03/-05——注家隶事非本诗用事断言；系年第七十四次判决（怀古之作零窗口立年——零铸造不变量）'),
    'claim-bg-079-person': ('FACT', 'LIKELY',
        '本传面（三制第三制：崔顥锚在面/鄭畋有名无传/杜牧传在卷166 而该卷从未被源化）：source-xintangshu'
        '-166 恰新建之另一半断言；传「復舉賢良方正」与通鑑太和制策面两源并登一事不裁决断言（window 太和）；'
        '大中遺愛碑面入引（window 大中——史館修撰官位面）；xts-201/203 名位圈 V095 域占只对照断言；xts-119'
        '「而杜牧謂」无源即不引断言；杜牧 tj4/hist6/qts13/ws12 拆账；V018 署名 LIKELY 零重开；KNOWN 零'
        '如实记录第五十五例'),
}
CITATIONS = [
    ('claim-bg-079-scene', 'source-ws-t300-079',
     '选本页 <poem> 裸四行面（无标点+末句「墜樓」——**页面零校记而正文实读异**判例面在面内；V018 句读式'
     '零重开不碰；此页源本迁移新立——两枚恰新建之一）',
     WS_POEM),
    ('claim-bg-079-scene', 'source-quantangshi-525',
     'vol525 卷面两联标点面（一行一联；「墮樓」正读——与存储四句连读去行全同断言在生成段；V018 立正文'
     '即取此卷面——复用零'
     '新建；句读式在册零重开）',
     V525_POEM),
    ('claim-bg-079-scene', 'source-quantangshi-523',
     'vol523 杜牧《題桃花夫人{{*|即息夫人}}廟》面（**互文旁证面**：同作者他诗自用「墜樓」形恰一断言——'
     '照登不裁决；本源 V018 已立——复用零新建）',
     V523_POEM),
    ('claim-bg-079-city', 'source-ws-t300-079',
     '页头（title/author 行域空首引/notes 行三百首在前+50% 在后——2 页闭域异形制断言）+category 四行'
     '（第四行简体「分类」320 页唯一 1 页闭域断言/三行块 5 页/七绝 42/怀古 10 闭域断言——整理者动作不'
     '升格 V048；vol242 張繼同名转录面只登拆账在生成段）',
     join(WS_HDR, WS_CAT)),
    ('claim-bg-079-world', 'source-jiutangshu-wenyuan',
     '旧唐書文苑喬知之面（《綠珠篇》寄情婢死——jts 路；通鑑綠珠怨面 V065 已引**同案异辞只对照**不重开断言'
     '在生成段：婢名窈娘/碧玉两说并登不裁决；本源 V016 已立——复用零新建）',
     J_LZ),
    ('claim-bg-079-world', 'source-dushi-xiangzhu-03',
     '仇注 qss-卷03 石崇《思歸引》隶事面（**注家隶事非本诗用事断言**——石崇通鑑零面对照面；本源 V089 '
     '已立——复用零新建）',
     Q3_SC),
    ('claim-bg-079-world', 'source-dushi-xiangzhu-05',
     '仇注 qss-卷05 石崇《大雅吟》隶事面……同一注系统引杜牧面（杜甫注里杜牧被引——只登；本源 V025 已立'
     '——复用零新建）',
     join(Q5_SC, Q5_DM)),
    ('claim-bg-079-person', 'source-xintangshu-166',
     '新唐書卷166 本传面（==從郁子 牧== 锚+「牧，字牧之…復舉賢良方正」——**本传在而 V016 文艺源只 '
     '201–203：传有其面无其源**——恰新建两枚之二·域空首引；家传编次面断言在生成段）',
     X166_BIO),
    ('claim-bg-079-person', 'source-zizhi-tongjian-events',
     '通鑑身历两面：太和制策面（与 xts 传「復舉賢良方正」**两源并登一事**不裁决·window 太和断言）……'
     '大中遺愛碑面（史館修撰官位面·window 大中断言）；名位圈 xts-201/203 V095 域占只对照在生成段；本源 '
     'V015 已立——复用零新建',
     join(T_ZC, T_YA)),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 80 首·七绝四行 **1/1/1/1**——V088/V095/V098 同形制谱系）；史实句'
                 '均有逐字引证；**恰新建两枚 source（判例第一枚）**：source-ws-t300-079 页源（V018 走'
                 '卷面路 source-quantangshi-525 复用）+ source-xintangshu-166（杜牧本传在卷166 而 V016 '
                 '文艺源只 201–203——传有其面无其源·郑畋有名无传的对偶面）·audit 恰二 INSERT/回滚恰删二枚'
                 '·复用六枚（525/523/jts-wenyuan/仇注 03/05/通鑑）零新建；**页面零校记而正文实读异（判例'
                 '第二枚）**（页面裸四行无标点+「落花猶似墜樓人」异于存储/vol525「墮樓」·{{另|}} 零枚断言·'
                 '两读面各只一面拆账）+**互文旁证面（判例第一枚）**（vol523 杜牧《題桃花夫人廟》自用'
                 '「可憐金谷墜樓人」恰一断言——照登不裁决）；存储四句连读=vol525 标点面（一行一联）去行逐字全同断言'
                 '=json 两联断言'
                 '（连括记都不需——041 对照面）；**用事零面**（石崇通鑑零面断言——tj 金谷×2 皆财计无关只登'
                 '拆账·石崇 tj0/hist2（皆仇注引）/qts1 拆账；綠珠案 jts《綠珠篇》面入引复用 jts-wenyuan+'
                 '通鑑綠珠怨面 V065 域占同案异辞只对照不重开断言·窈娘/碧玉两说并登不裁决；仇注隶事两面'
                 '复用 xiangzhu-03/-05——注家隶事非本诗用事断言）；**本传面三制第三制**（崔顥锚在面 V097/'
                 '鄭畋有名无传 V098/杜牧传在而该卷从未源化——xts-166 新立源入引·字牧之锚恰一断言）；**两'
                 '源并登一事**（xts 传復舉賢良方正 vs 通鑑太和制策二十二人中第·window 太和）+大中遺愛碑'
                 '面（window 大中·史館修撰官位面）；名位圈 xts-201/203 V095 域占只对照·xts-119 无源即'
                 '不引断言·杜牧 tj4/hist6/qts13/ws12 拆账；**題同詩異只登拆账**（vol242 張繼同名转录面'
                 '恰一断言只登不引）；notes 行三百首前置 2 页闭域·简体「分类」320 页唯一 1 页闭域·三行块'
                 '5 页/七绝 42/怀古 10/{{唐朝作品}} 313 页闭域·页头无 times/edition 行断言（整理者动作'
                 '不升格 V048）；**系年第七十四次判决**（怀古之作零窗口立年·作者身历两面只立该段纪年——'
                 '零铸造不变量）；正文第二引第四十七例零重开；KNOWN 零如实记录第五十五例（audit 反向断言）；'
                 '判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'Du Mu\'s "Golden Garden Valley" (work-t300-079) background layers (stage-D poem 80; seven-character quatrain, four lines, bgline mapping 1/1/1/1 — same lineage as V088/V095/V098). Dating verdict seventy-fourth: a historical-reflection poem mints no year at all (the allusion predates Tang); the author\'s two Tongjian faces establish only their own segments (Taihe zhice listing; Dazhong stele commission) — zero minting. NEW SOURCES, exactly TWO (first instance of the shape): source-ws-t300-079 (anthology page — V018 established the poem via Quanshi volume 525, reused) and source-xintangshu-166 (New Tang Book juan 166, the贾-Du-令狐 cluster biography — Du Mu HAS a transmitted biography but V016\'s literary-biographies source covers only juan 201-203: biography present, source absent — the mirror of Zheng Tian\'s name-present-biography-absent face in V098). PAGE WITHOUT COLLATION MARKERS YET THE BODY TEXT DIFFERS (second instance): stored lines are byte-identical to vol525 WITH punctuation (no bracket-stripping even needed, unlike 041) and to the json couplets; the page is a bare four-line face without punctuation and reads "落花猶似墜樓人" vs stored/volume "墮樓" — zero {{另|}} markers. INTERTEXTUAL CORROBORATION (first precedent): vol523, Du Mu\'s own "Inscribing the Temple of the Peach-Blossom Lady", uses "可憐金谷墜樓人" — the variant form has a same-author witness inside the snapshot; registered, not adjudicated. ALLUSION ZERO-FACE WORLD: Shi Chong appears zero times in the Tongjian (both "金谷" hits are unrelated finance passages); the Green Pearl case exists in both histories — the Old Tang Book Qiao Zhizhi "Pearl Song" face is quoted (source-jiutangshu-wenyuan reused) while the Tongjian "Green Pearl Lament" face is already V065\'s (same affair, variant wording, ledgered comparison only; the maid\'s name 窈娘/碧玉 registered both ways without ruling); the only Shi Chong faces in the snapshot are two Chou Shaozhao commentary allusions inside Du Fu\'s annotations (reused xiangzhu-03/-05) — a commentator\'s register, not a claim about this poem. PERSON: three-regime completion — Cui Hao anchor-present (V097), Zheng Tian name-without-biography (V098), Du Mu biography-present-but-that-juan-never-sourced (new xts-166 source); juan-166 biography face quoted (字牧之 anchor unique) and the Tongjian Taihe zhice face is a second source for the same event the biography mentions (两源并登 without ruling); Dazhong stele face gives the Historiographical Office role; the V095 rank-circle faces are domain-occupied comparison only, and the juan-119 Bai Juyi chapter face quoting Du Mu is not quoted because that juan has no source (source-absent non-quotation). KNOWN zero honestly recorded (fifty-fifth instance); body use-ceiling forty-seventh instance.'


def build():
    L = []
    A = L.append
    A("""-- V099：杜牧《金谷園》(work-t300-079) 四层背景（阶段 D 第 80 首·恰新建两枚 source 判例）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052、V053、V055–V098 已执行
--       （work-t300-079 与其 text-work-t300-079-ws 四行（version_code=ws-raw——V018 立此诗正文走
--       **《全唐詩》卷面路**：source-quantangshi-525（V018 立·锚点「===金谷園===」）；存储四行与 vol525
--       卷面标点面**去行逐字全同**（卷面一行一联；此诗连括记都不需——041 剥括记对照面·生成断言）；
--       =选本 json 两联断言；
--       claim-t300-079-text 之 KNOWN 句读式「繁華事散逐香塵，……落花猶似墮樓人。」在册零重开不碰；
--       source-quantangshi-523（V018 立·vol523 泊秦淮诸首之本——复用互文旁证面）、
--       source-jiutangshu-wenyuan（V016 立·旧唐書文苑 190上/中/下——复用綠珠面）、
--       source-dushi-xiangzhu-03（V089 立）/-05（V025 立）（仇注两卷——复用注家隶事面）、
--       source-zizhi-tongjian-events（V015 立）既有——复用；source-xintangshu-wenyi（V016 立·只 201–203）
--       既有但**本传卷166 不在其内**——**恰新建两枚 source（判例第一枚）**：source-ws-t300-079（页源）+
--       source-xintangshu-166（本传源：传有其面无其源——郑畋有名无传的对偶面）；
--       person-tang-du-mu（V018 挂名 LIKELY——卷面锚不含署名断言照 V018）；判例在册句（V018 诸首句读式
--       含本诗句读式、V015 本紀馬嵬段、V024 西川不救面、V029 宋之問诸面、V031/V038 名位圈两面、V033 辨面、
--       V065 綠珠怨面（通鑑碧玉案——只对照不重开）、V090–V098 诸面——只对照不重开）。
--
-- 数据源（可复现）：emit_v099.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/金谷園__杜牧_.txt（<poem> 裸四行面无标点而末句「墜樓」实读异于存储/卷面「墮樓」——
--   {{另|}} 零枚·判例第二枚；notes 行三百首前置 2 页闭域；category 四行块——简体「分类」320 页唯一
--   1 页闭域；页头无 times/edition 行）；全唐詩快照卷525（===金谷園=== 锚+两行标点面——与存储逐字
--   全同断言）+卷523（題桃花夫人{{*|即息夫人}}廟「可憐金谷墜樓人」——**同作者互文旁证面**恰一断言）
--   +卷242（張繼《金谷園》转录面——**題同詩異**只登拆账恰一断言）+选本 json（第 79 首）+V018 存储面
--   重建（四行=json=vol525 标点面断言）+fetch.log（523/525 在册凭证只断言不入引）+通鑑 75 卷
--   （**太和制策面**「賢良方正裴休、李郃、李甘、杜牧…二十二人中第」tj 恰一·window 太和断言；**大中
--   遺愛碑面**「詔史館修撰杜牧撰《丹遺愛碑》以紀之」恰一·window 大中断言；綠珠怨面 V065 已引只对照；
--   石崇 tj 零面断言+金谷 tj2 皆财计无关拆账；杜牧 tj4 拆账）+史部 14 文件（**xts-卷166 本传面**
--   「==從郁子 牧==…牧，字牧之，善屬文。第進士，復舉賢良方正。…拜殿中侍御史內供奉。」——恰新建源
--   之本；**jts-卷190中 喬知之綠珠篇面**入引复用 jts-wenyuan；仇注 qss-03/05 石崇隶事两面复用
--   xiangzhu-03/-05；名位圈 xts-201 譎怪面/xts-203 阿房宮面 V095 域占只对照；xts-119「而杜牧謂」
--   无源即不引断言；杜牧 hist6 拆账）+全唐詩负证（两读面拆账各恰一）+既有迁移引文域逐句查重——在册
--   零重开、复用源在册前提全部生成时断言。**系年第七十四次判决**：怀古之作零窗口立年——作者身历两面
--   只立该段纪年——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 9 组逐字引用（SCENE 三源：页面裸面+卷面标点面+互文旁证面；
--   WORLD 三源：jts 綠珠面+仇注两面；PERSON 两源：xts-166 本传面+通鑑两面）+ 4 background_line（七绝四行
--   **1/1/1/1**：scene→1 city→2 world→3 person→4，绑 text-work-t300-079-ws 的 4 行）
--   + **恰两枚新建 source**（source-ws-t300-079+source-xintangshu-166）+ 不碰 poetry_text_line。
-- 不做：**不新建其余 source**（audit 断言恰二枚、回滚恰删此二枚；525/523/jts-wenyuan/xiangzhu-03/05/
--   tongjian-events/wenyi 绝不删）；**不给诗铸 time.span、不写 event.name、不挂 written_during、零
--   poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「页面未标校记却实读异、旁证不裁决、典面在注不在史、传在而源无」）：
--   * **实读异照登不裁决**：墮/墜两读各照其面登记——vol523 同作者自用是旁证面不是裁定面；
--   * **注家隶事非本诗用事**：仇注引石崇在杜甫注系统——不假装它注过本诗；本诗用事的历史面（綠珠案）
--     在 jts 有其文——通鑑同案异辞 V065 已引只对照，婢名两说并登；
--   * **类目即类目**：简体「分类」1 页闭域/三行块/notes 异形序闭域都是整理者动作——不升格（V048）；
--   * **同名卷面只登不引**：vol242 張繼《金谷園》是快照事实——非本诗——只拆账；
--   * **太和/大中两通鑑面只立该段纪年**：作者身历之事——与本诗（咏金谷）写作年代无一字可系；
--   * **本传面是 xts 家传编次**：「從郁子 牧」——列传位次也是史料；xts-119 杜牧评白居易面无源即不引——
--     不假装有源；
--   * 「通鑑无名面/石崇零面」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第五十五例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V042/V047–V049/V052/V053/V055–V098
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 98，不含 99
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-079-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-079','source-xintangshu-166');  -- 空（两枚新建）
--   SELECT id FROM poetry_source WHERE id IN ('source-quantangshi-525','source-quantangshi-523',
--          'source-jiutangshu-wenyuan','source-dushi-xiangzhu-03','source-dushi-xiangzhu-05',
--          'source-zizhi-tongjian-events');                             -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-079-ws';  -- 恰 4
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-079-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-079';                                  -- 4（1/1/1/1 绑四行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-079-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id IN ('source-quantangshi-525','source-quantangshi-523',
--          'source-ws-t300-079','source-xintangshu-166');               -- 各恰 1（525/523 未增——两枚新立）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-079'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-079';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-079-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V099_rollback.sql（按 id 全枚举删除；**恰删 source-ws-t300-079+source-xintangshu-166
--   两枚**——本迁移唯一新建；525/523 系 V018 所立、jts-wenyuan/xintangshu-wenyi 系 V016 所立、
--   xiangzhu-03/-05 系 V089/V025 所立、tongjian-events 系 V015 所立——绝不删；
--   work-t300-079 本体与其 text_line 4 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：恰新建两枚（V095/V098 一页一枚的对偶升级——判例第一枚） ----------')
    NEW_SOURCES = [
        {'id': 'source-ws-t300-079',
         'title': '维基文库《唐詩三百首》页面：金谷園',
         'author': None,
         'edition': '全唐詩',
         'url': 'https://zh.wikisource.org/wiki/' + PAGE,
         'rights_note': '维基文库录入本，公有领域古籍。本行由 emit_v099.py 对 /tmp/src-dl 快照逐字定位。'
                        '此诗 V018 立正文用的是《御定全唐詩》卷525（source-quantangshi-525，version_code '
                        'vol-raw，锚点「===金谷園===」）——三面账：存储面（=选本 json 两联）与 vol525 卷面'
                        '标点面**去行逐字全同**断言（卷面一行一联；此诗连括记都不需）；选本页 <poem> 面是**裸四行无标点+实读'
                        '异面**（「落花猶似墜樓人」vs 存储「墮樓」——页面 {{另|}} 零枚·判例第二枚；「墜樓」'
                        '形另有 vol523 同作者杜牧自用旁证面——照登不裁决）。notes 行三百首前置（2 页闭域）、'
                        'category 四行含简体「分类」320 页唯一（1 页闭域）——整理者动作只登记。核验状态保持 '
                        'PENDING。',
         'verification_status': 'PENDING', 'source_kind': 'ANTHOLOGY_PAGE', 'reliability': 'MEDIUM'},
        {'id': 'source-xintangshu-166',
         'title': '《新唐書》列傳第九十一 賈杜令狐（卷166）',
         'author': '歐陽修、宋祁等',
         'edition': '维基文库录入本（页头 {{textquality|25%}} 标注照登；引文逐字摘自 wikitext）',
         'url': 'https://zh.wikisource.org/wiki/新唐書/卷166',
         'rights_note': '公有领域正史。本卷不在 V016 source-xintangshu-wenyi（卷201–203 文艺）覆盖内——'
                        '杜牧本传（==從郁子 牧==）在卷166 家传编次里，**本传有其面而快照源系统无其源**——'
                        '本迁移恰新建此枚（郑畋「通鑑有名而史部无传」的对偶面：史部有传而快照无源）。'
                        '25% 页面标注照登——录入质量如实记账。核验状态保持 PENDING。',
         'verification_status': 'PENDING', 'source_kind': 'OFFICIAL_HISTORY', 'reliability': 'HIGH'}]
    # 两枚各一条 guard（check_sources 以 INSERT 语句数计枚——恰新建两枚即两条）
    A(guard('poetry_source',
            ['id', 'title', 'author', 'edition', 'url', 'rights_note',
             'verification_status', 'source_kind', 'reliability'],
            NEW_SOURCES[:1], 'x.id = t.id'))
    A(guard('poetry_source',
            ['id', 'title', 'author', 'edition', 'url', 'rights_note',
             'verification_status', 'source_kind', 'reliability'],
            NEW_SOURCES[1:], 'x.id = t.id'))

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
            background_rows(BG, 'work-t300-079',
                            {'bg-079-scene': 'SCENE', 'bg-079-city': 'CITY',
                             'bg-079-world': 'WORLD', 'bg-079-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 三源：页面裸面+卷面标点面+互文旁证面；WORLD 三源；PERSON 两源） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（七绝四行 1/1/1/1：scene→1 city→2 world→3 person→4） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-079-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(99, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        99, BG, CLAIMS, ['source-ws-t300-079', 'source-xintangshu-166'],
        ['-- V099 精确回滚：只删 V099 插入的行（id 全枚举）。**恰删 source-ws-t300-079 +',
         '-- source-xintangshu-166 两枚**——本迁移唯一新建（恰新建两枚判例）；525/523 系 V018 所立、',
         '-- jts-wenyuan/xintangshu-wenyi 系 V016 所立、xiangzhu-03/-05 系 V089/V025 所立、',
         '-- tongjian-events 系 V015 所立——绝不删；',
         '-- work-t300-079 本体与其 text_line 4 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V099',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '繁華事散逐香塵，……落花猶似墮樓人。', ['V018']),
        ('本诗卷面源已立(V018 立——复用前提)', 'source-quantangshi-525', None),
        ('互文旁证卷源已立(V018 立——复用前提)', 'source-quantangshi-523', None),
        ('旧唐書文苑源已立(V016 立——复用前提)', 'source-jiutangshu-wenyuan', None),
        ('仇注卷03 源已立(V089 立——复用前提)', 'source-dushi-xiangzhu-03', None),
        ('仇注卷05 源已立(V025 立——复用前提)', 'source-dushi-xiangzhu-05', None),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None),
        ('文艺源已立但只 201–203(本传源另立前提)', 'source-xintangshu-wenyi', None),
        ('通鑑綠珠怨面 V065 已引(同案异辞只对照前提)', '知之作《綠珠怨》詩以寄之，碧玉赴井死。', ['V065']),
        ('名位圈 xts-201 譎怪面 V095 已引(域占只对照前提)', '譎怪則李賀、杜牧、李商隱', ['V095']),
        ('名位圈 xts-203 阿房宮面 V095 已引(域占只对照前提)', '乃杜牧所賦阿房宮', ['V095']),
        ('页源未立前提(本迁移恰新建之一)', 'source-ws-t300-079', []),
        ('本传源未立前提(本迁移恰新建之二)', 'source-xintangshu-166', []),
        ('本迁移 content id 未立前提', 'bg-079-scene', [])):
    _mode = 'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 裸四行面存原样(域空首引——实读异+无标点判例面在面内)', WS_POEM),
        ('ws title 行(域空首引)', '| title    = 金谷園'),
        ('ws author 行(域空首引——杜牧署名整行既往未入引)', '| author   = 杜牧'),
        ('ws notes 行 三百首前置+50%(域空首引——2 页闭域异形)',
         '| notes    = {{唐詩三百首}}{{Textquality|50%}}'),
        ('ws 简体分类面(域空首引——320 页唯一)', '[[分类:洛陽相關作品]]'),
        ('vol523 題桃花夫人廟两联面(域空首引——互文旁证面)', '細腰宮裏露桃新，脈脈無言度幾春。'),
        ('vol523 墜樓针(域空首引——同作者自用形)', '可憐金谷墜樓人。'),
        ('jts 綠珠篇面(域空首引——复用文苑源首引)', '知之有侍婢曰窈娘'),
        ('仇注思歸引针(域空首引)', '石崇思歸引高歌凌雲兮樂餘年'),
        ('仇注大雅吟针(域空首引)', '石崇大雅吟啟土萬里志在翼亮'),
        ('仇注引杜牧针(域空首引)', '後來杜牧亦有樂游原上望昭陵之句'),
        ('xts166 本传锚(域空首引——本传面本迁移始有源)', '==從郁子 牧=='),
        ('xts166 传首针(域空首引)', '牧，字牧之，善屬文。第進士，復舉賢良方正。'),
        ('通鑑 制策针(域空首引)', '賢良方正裴休、李郃、李甘、杜牧、馬植、崔璵、王式、崔慎由等二十二人中第'),
        ('通鑑 遺愛碑针(域空首引)', '詔史館修撰杜牧撰《丹遺愛碑》以紀之')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_HDR, WS_CAT, V525_POEM, V523_POEM, J_LZ, Q3_SC,
              join(Q5_SC, Q5_DM), X166_BIO, join(T_ZC, T_YA)]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：三面异读对齐 + 互文旁证
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-079-scene' and s == 'source-ws-t300-079')
    s_q = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-079-scene' and s == 'source-quantangshi-525')
    s_i = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-079-scene' and s == 'source-quantangshi-523')
    if '墜樓' not in s_ws:
        bad.append('SCENE 页面读面「墜樓」未入引文（实读异判例硬卡）')
    if '墮樓' not in s_q:
        bad.append('SCENE 卷面读面「墮樓」未入引文（卷面正读硬卡）')
    if '墮樓' in s_ws or '墜樓' in s_q:
        bad.append('SCENE 两读面互串了——页面面/卷面面各引各读')
    if '，' in s_ws or '。' in s_ws:
        bad.append('SCENE 页面引文出现句读——裸面无标点断言与引文不一致')
    if s_ws.count('{{另|') != 0:
        bad.append('SCENE 页面引文出现校记标记——页面零校记断言与引文不一致')
    if '可憐金谷墜樓人' not in s_i:
        bad.append('SCENE 互文旁证面未入引文（同作者自用「墜樓」判例硬卡）')
    if '繁華事散逐香塵，……落花猶似墮樓人。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样两面，句读式不重开')
    # CITY：header+category 入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-079-city' and s == 'source-ws-t300-079')
    for tok in ('| title    = 金谷園', '| author   = 杜牧',
                '| notes    = {{唐詩三百首}}{{Textquality|50%}}',
                '[[Category:唐詩]]', '[[Category:七言絕句]]', '[[Category:懷古詩]]',
                '[[分类:洛陽相關作品]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（页头+类目硬卡）')
    if '| times' in c_ws or 'edition' in c_ws:
        bad.append('CITY 引文出现 times/edition 行——页头异形制断言与引文不一致')
    c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-079-city' and s == 'source-ws-t300-079')
    if '不升格' not in c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    if '只登拆账' not in c_loc:
        bad.append('CITY 选本 locator 须含「只登拆账」（同名卷面只登记账）')
    # WORLD：jts 面入引 + 仇注两面入引 + V065 针零重开
    w_jts = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-079-world' and s == 'source-jiutangshu-wenyuan')
    for tok in ('知之有侍婢曰窈娘', '綠珠篇', '婢感憤自殺。'):
        if tok not in w_jts:
            bad.append(f'WORLD jts 綠珠面要素「{tok[:8]}」未入引文（jts 路入册硬卡）')
    if '碧玉赴井死' in cited:
        bad.append('WORLD 重开了 V065 通鑑綠珠怨面——同案异辞只对照不重开')
    w_q3 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-079-world' and s == 'source-dushi-xiangzhu-03')
    if '石崇思歸引' not in w_q3:
        bad.append('WORLD 仇注思歸引面未入引文（注家隶事硬卡）')
    w_q5 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-079-world' and s == 'source-dushi-xiangzhu-05')
    for tok in ('石崇大雅吟', '後來杜牧亦有樂游原上望昭陵之句'):
        if tok not in w_q5:
            bad.append(f'WORLD 仇注卷05 面「{tok[:8]}」未入引文（两面硬卡）')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-079-world' and s == 'source-jiutangshu-wenyuan')
    if '只对照' not in w_loc:
        bad.append('WORLD jts locator 须含「只对照」声明（V065 同案异辞记账）')
    w3_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-079-world' and s == 'source-dushi-xiangzhu-03')
    if '注家隶事' not in w3_loc:
        bad.append('WORLD 仇注 locator 须含「注家隶事」声明（隶事非用事诚实账）')
    # PERSON：本传面+两通鉴面入引
    p_x = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-079-person' and s == 'source-xintangshu-166')
    for tok in ('==從郁子 牧==', '字牧之', '復舉賢良方正'):
        if tok not in p_x:
            bad.append(f'PERSON 本传面要素「{tok[:8]}」未入引文（本传硬卡）')
    p_t = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-079-person' and s == 'source-zizhi-tongjian-events')
    for tok in ('賢良方正裴休、李郃、李甘、杜牧', '《丹遺愛碑》'):
        if tok not in p_t:
            bad.append(f'PERSON 通鑑面针「{tok[:10]}」未入引文（两面入册硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-079-person' and s == 'source-xintangshu-166')
    if '无其源' not in p_loc and '只 201–203' not in p_loc:
        bad.append('PERSON xts-166 locator 须含「本传有其面无其源」声明（恰新建之二诚实记账）')
    pt_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-079-person' and s == 'source-zizhi-tongjian-events')
    if '并登' not in pt_loc:
        bad.append('PERSON 通鑑 locator 须含「并登」声明（一事两源对偶账）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '繁華事散逐香塵，……落花猶似墮樓人。',   # V018 本诗句读式
        '[玄]宗回馬楊妃死，……景陽宮井又何人。',  # V018 041/V098
        '知之作《綠珠怨》詩以寄之，碧玉赴井死。',  # V065 通鑑綠珠怨面
        '譎怪則李賀、杜牧、李商隱',              # V095 名位圈 xts-201
        '乃杜牧所賦阿房宮',                      # V095 名位圈 xts-203
        '丙辰，次馬嵬驛',                        # V015 本紀馬嵬段
        '岧嶤太華俯咸京，……無如此處學長生。',    # V018 153/V097
        '嗟君此別意何如，……暫時分手莫躊躇。',    # V018 240/V096
        '煙籠寒水月籠沙，……隔江猶唱後庭花。',    # V018/V095（vol523 同卷面防撞）
        '雲開遠見漢陽城，……更堪江上鼓鼙聲。',    # V018 131
        '春城無處不飛花，……輕煙散入五侯家。',    # V018 283
        '故園東望路漫漫，……憑君傳語報平安。',    # V018 300
        '崔顥者，登進士第。',                    # V016 传首
        '開元、天寳間，文士知名者',              # V031/V038 名位圈 jts
        '開元、天寶間，同知名者王昌齡、崔顥，皆位不顯。',  # V038 名位圈 xts
        '乃遊東蜀依高適。旣至而適卒。',          # V096 寄面
        '===泊秦淮===',                          # V095 卷面锚（同卷防撞）
        '荔枝猶到馬嵬坡',                        # V098 vol511 同名只登
        '===馬嵬坡===',                          # V018 卷面锚在册
        '御史大夫杜淹曰',                        # V095
        '通考岑參南陽人{{YL|天寶三載}}進士解褐為衛率府兵曹參軍',  # V089
        '{{SK anchor|岑參兄弟皆好}}',            # V090
        '洛陽女兒對門居，纔可容顏十五餘。',       # V065 正文首联（防撞）
        '杜甫，字子美', '名可久，以字行，越州人。',
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-079-scene': (1,), 'bg-079-city': (2,),
                           'bg-079-world': (3,), 'bg-079-person': (4,)}, bad)
    check_bgline_count(sql, 'text-work-t300-079-ws', 4, bad)
    # 恰新建两枚 source（正反断言；复用六枚零删除）
    check_sources(sql, rb, ['source-ws-t300-079', 'source-xintangshu-166'],
                  ('source-quantangshi-525', 'source-quantangshi-523', 'source-jiutangshu-wenyuan',
                   'source-dushi-xiangzhu-03', 'source-dushi-xiangzhu-05',
                   'source-zizhi-tongjian-events', 'source-xintangshu-wenyi'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=9)
    check_no_cast(sql, ('work-t300-079',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '逐字全同',                    # SCENE 卷面等式（连括记都不需）
        '裸四行无标点',                # SCENE 页面判例第二枚
        '页面零校记而正文实读异',      # SCENE
        '互文旁证面',                  # SCENE 判例第一枚
        '照登不裁决',                  # SCENE
        '正文第二引第四十七例',        # SCENE
        '恰新建两枚 source',           # CITY 判例
        '本传有其面',                  # CITY xts-166 缘起
        '只登拆账',                    # CITY 同名卷面
        '320 页',                      # CITY 简体分类闭域
        '不升格',                      # CITY V048
        '用事零面',                    # WORLD
        '注家隶事',                    # WORLD 仇注诚实账
        '同案异辞只对照',              # WORLD V065 对账
        '两说并登',                    # WORLD 婢名
        '三制第三制',                  # PERSON
        '两源并登',                    # PERSON 制策
        '官位面',                      # PERSON 遺愛碑
        '无源即不引',                  # PERSON xts-119
        'KNOWN 零如实记录第五十五例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 99, bad)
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
        print(f'dry-run: sql {len(sql)} B, rollback {len(rb)} B — 引文 10 切片逐字过审且全部进引文；'
              f'**恰新建两枚 source（判例第一枚）**（source-ws-t300-079 页源——V018 走卷面路 525 复用+断言；'
              f'source-xintangshu-166 本传源——杜牧本传在卷166 而 V016 文艺源只 201–203——传有其面无其源·'
              f'郑畋有名无传对偶面·audit 恰二 INSERT/回滚恰删二枚+复用七枚零删除断言）；**页面零校记而正文'
              f'实读异（判例第二枚）**（页面裸四行无标点+「落花猶似墜樓人」异于存储/vol525「墮樓」断言·'
              f'{{{{另|}}}} 零枚断言·两读面各只一面拆账断言·存储四句连读=vol525 标点面去行逐字全同断言=json 两联断言'
              f'——连括记都不需·041 剥括记对照面）；**互文旁证面（判例第一枚：同作者他诗在快照内为异读作'
              f'旁证）**（vol523 杜牧《題桃花夫人{{*|即息夫人}}廟》「可憐金谷墜樓人」恰一断言——照登不裁决'
              f'断言）；**用事零面（咏史诗的 WORLD=典的历史）**（石崇通鑑零面断言·tj 金谷×2 皆财计无关只登'
              f'拆账断言·石崇 tj0/hist2（皆仇注引面）/qts1 拆账断言；綠珠案 jts《綠珠篇》面入引（复用 '
              f'jts-wenyuan V016 立断言·域空首引）+通鑑綠珠怨面 V065 域占同案异辞只对照不重开断言·婢名'
              f'窈娘/碧玉两说并登不裁决断言；仇注隶事两面复用 xiangzhu-03(V089)/-05(V025) 断言——注家隶事'
              f'非本诗用事断言+同一注系统引杜牧面）；**本传面三制第三制**（xts-166 ==從郁子 牧== 锚恰一+'
              f'字牧之 hist 恰一断言·太和制策面 window 太和+大中遺愛碑面 window 大中断言·xts 传復舉賢良'
              f'方正与通鑑制策两源并登一事不裁决断言·xts-201/203 名位圈 V095 域占只对照断言·xts-119「而杜'
              f'牧謂」无源即不引断言·杜牧 tj4/hist6/qts13/ws12 拆账断言）；**題同詩異只登拆账**（vol242 '
              f'張繼同名转录面恰一断言只登不引）；**形制异形闭域账**（notes 三百首前置 2 页闭域断言·简体'
              f'「分类」320 页唯一 1 页闭域断言·三行块 5 页/七绝 42/怀古 10/{{唐朝作品}} 313 页闭域断言·'
              f'页头无 times/edition 行断言——整理者动作不升格 V048）；负证机器复查七层（两读面拆账+互文面'
              f'恰一+同名转录面唯一+用事簇三面+杜牧/本传锚+仇注面各恰一+fetch 523/525 在册行断言+闭域账 '
              f'5/1/1/2/42/10/313 断言，快照变动即中止）；前提全库查重硬卡十四件（V018 句读式域 [V018]/'
              f'复用六源在册/文艺源只 201–203/V065 綠珠怨域 [V065]/V095 两面域 [V095]/两枚新源未立/'
              f'bg-079-scene 未立）+十五首引句零域断言；SCENE 两读面入各自引文+互串零断言+裸面无标点断言'
              f'+零校记对齐+互文面入引+句读式零入引断言；CITY 七形制件入引+零 times/edition 入引断言+'
              f'不升格/只登拆账声明入 locator；WORLD jts 三要素入引+V065 针零入引断言+仇注两面入引+只'
              f'对照/注家隶事声明入 locator；PERSON 本传三要素入引+两通鑑针入引+无其源/并登声明入 locator；'
              f'判例只引不重开断言（含 V018 八首句读式/V015 馬嵬段/V016/V031/V038/V065 洛陽女兒行/V089/'
              f'V090/V095 诸面/V096–V098 诸面在内）；七绝四行 **1/1/1/1** 形制断言（V088/V095/V098 同形制'
              f'谱系）；零 KNOWN 反向断言；**恰两枚新建 source 正反断言（INSERT 恰二/回滚恰删此二枚）+复用'
              f'七枚零删除断言**；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
