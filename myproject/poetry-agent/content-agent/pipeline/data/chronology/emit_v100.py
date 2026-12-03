#!/usr/bin/env python3
"""阶段 D 第 81 首：生成 V100——張旭《桃花谿》(work-t300-053, V018 已立·页面路) 四层背景。

**底本卷面即转录占位面（判例第一枚）**：V018 走页面路（source-ws-t300-053 与其四行同立），但本页
notes 自引底本「全唐詩·卷117」——vol117 卷面里此诗是 `=== [[桃花谿]] ===\n{{:桃花谿}}` **转录占位**，
本诗四句在 qts/tj/hist **全零面**（机器断言）：底本没有独立文本面可与页面校异，「零校记」在此是
**无异可校**而非漏标（079 判例的镜像对照面）。恰新建一枚 source-quantangshi-117（V018 立的 45 卷
里恰没有 117——断言）承载 TOC 六首目次+编者小传+三絕 qts 唯一面。

**三传并登（人物面谱系第四制）**：張旭两史附传（jts「吳郡張旭」/xts「蘇州吳人」——籍贯异文并登）+
《全唐詩》编者两行小传——通鑑**零面**断言（有名无史）。KNOWN 零如实记录第五十六例。

用法: python3 -I emit_v100.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '桃花谿.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V117 = SNAP.qts['vol117.txt']
V216 = SNAP.qts['vol216.txt']
J190M = SNAP.hist['jts-卷190中.txt']
X202 = SNAP.hist['xts-卷202.txt']
Q03 = SNAP.hist['qss-卷03.txt']
Q05 = SNAP.hist['qss-卷05.txt']
TJ210 = SNAP.tj['tj-210.txt']
TJ240 = SNAP.tj['tj-240.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>', '</poem>',
                        'ws 选本页 <poem> 两联标点面（与存储四行去行逐字全同——存储即页面面断言面在面内）')
WS_HDR = slice_between(WS, '{{header', '| notes    = {{Textquality|75%}}↑ [[全唐詩/卷117#桃花谿|全唐詩·卷117]]',
                       'ws 页头（title/author 域空首引；notes 行 75%+自引底本针——精确式全快照恰一 1 页闭域）')
WS_CAT = slice_between(WS, '[[Category:唐詩]]', '[[vi:Đào hoa khê]]',
                       'ws 页尾（类目两行块 39 页闭域+跨维 vi 面 8 页闭域——整理者动作不升格）')
TRANS = slice_between(V117, '=== [[桃花谿]] ===', '{{:桃花谿}}',
                      'vol117 转录占位面（=== [[桃花谿]] === {{:桃花谿}}——底本卷面无正文判例面）')
TOC = slice_between(V117, '=== [[清谿泛舟]] ===', '{{:柳 (張旭)}}',
                    'vol117 张旭六首目次面（编者编次——含转录占位；恰新建源之本）')
BIO117 = slice_between(V117, '== 張旭 ==', '裴旻劒舞爲三絕。',
                       'vol117 编者小传面（两行附记——三絕句为 qts 恰一且 V041 xts 诏面对照只登；'
                       '避 V076「詩六首。」在册域——切片尾锚断在三絕句）')
J_ZX = slice_between(J190M, '==附 張旭==', '時人號爲張顛。',
                     '旧唐書文苑賀知章传附張旭面（「吳郡張旭」——复用 source-jiutangshu-wenyuan）')
X_ZX = slice_between(X202, '===附 張旭===', '惟崔邈、顏真卿云。',
                     '新唐書文藝李白传附張旭面（「蘇州吳人」+常熟尉+公孫大娘+筆法三得——复用 source-xintangshu-wenyi'
                     '·卷202 在其 201–203 覆盖内）')
Q3_TY = slice_between(Q03, '勝槩憶桃源', '與此詩扁舟之説相合',
                      '仇注 qss-卷03 桃源注面（注家隶事——复用 source-dushi-xiangzhu-03）')
Q5_TY = slice_between(Q05, '思桃源内益歎身世拙', '我行已水濵',
                      '仇注 qss-卷05 桃源注面（复用 source-dushi-xiangzhu-05）')
T_SM = slice_between(TJ210, '上召天台山道士司馬承禎', '承禎固請還山',
                     '通鑑 tj-210 景雲司馬承禎天台面（史实天台第一面·window 景雲断言）')
T_LI = slice_between(TJ240, '柳泌言於上曰', '以泌權知台州刺史',
                     '通鑑 tj-240 元和柳泌天台求灵草面（史实天台第二面·window 元和断言）')

# ---------- V018 存储面重建（存储四行=页面上面去行逐字全同=json 两联——底本无正文面可比） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-053-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 4:
    raise SystemExit('V018 t300-053 存储面不是四行——存储面账须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[52]
if _sel['title'] != '桃花谿' or _sel['author'] != '張旭':
    raise SystemExit('选本 53 题面/作者面变了——题面账须重估（作者張旭不是李白）')
if [''.join(_stored[i:i + 2]) for i in range(0, 4, 2)] != _sel['paragraphs']:
    raise SystemExit('存储拆两联 != 选本 json 两联——存储面即选本 json 面断言失效')
_poem = re.search(r'<poem>\n(.*?)</poem>', WS, re.S).group(1).rstrip('\n')
if _poem.count('\n') != 1 or ''.join(_stored) != _poem.replace('\n', ''):
    raise SystemExit('存储面不再与页面上面去行逐字全同——存储即页面面断言失效')
if WS.count('{{另|') != 0:
    raise SystemExit(f'本页出现 {{{{另|}}}}（{WS.count("{{另|")}）——零校记断言须重估')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
_allws = ''.join(SNAP.ws.values())
# ① 本诗四句在 qts/tj/hist 全零面（转录占位面判例的正面账）
for _z in ('隱隱飛橋隔野煙', '石磯西畔問漁船', '桃花盡日隨流水', '洞在清谿何處邊'):
    if _allq.count(_z) != 0 or _alltj.count(_z) != 0 or _hist.count(_z) != 0 \
            or sum(t.count(_z) for t in SNAP.ws.values()) != 1:
        raise SystemExit(f'正文句「{_z[:8]}」底本面账变了——转录占位面判例须重估')
if _allq.count('=== [[桃花谿]] ===\n{{:桃花谿}}') != 1:
    raise SystemExit('vol117 转录块不再唯一——占位面判例须重估')
# ② 通鉴天台两面各恰一 + 天台三处拆账
if _alltj.count('天台') != 3 or _alltj.count('上召天台山道士司馬承禎') != 1 \
        or _alltj.count('柳泌言於上曰') != 1:
    raise SystemExit('通鑑天台面簇变了——史实天台两面拆账须重估')
# ③ 典面负账：劉晨/阮肇全零；桃源 tj0
if _allq.count('劉晨') or _alltj.count('劉晨') or _hist.count('劉晨') \
        or _allq.count('阮肇') or _alltj.count('阮肇') or _hist.count('阮肇'):
    raise SystemExit('劉晨/阮肇面不再全零——桃源典负账须重估')
if _alltj.count('桃源') != 0 or _allq.count('桃源') != 12 or _hist.count('桃源') != 2:
    raise SystemExit('桃源簇分布变了——文学桃源在集部不在通鑑断言须重估')
# ④ 張旭面簇：通鉴零面（有名无史）+ 三传锚各唯一 + 三絕拆账
if _alltj.count('張旭') != 0 or _hist.count('張旭') != 7 or _allq.count('張旭') != 10 \
        or _allws.count('張旭') != 2:
    raise SystemExit('「張旭」面簇分布变了——有名无史/三传拆账须重估')
if J190M.count('==附 張旭==') != 1 or X202.count('===附 張旭===') != 1 or V117.count('== 張旭 ==') != 1:
    raise SystemExit('三传锚唯一性变了——三传并登账须重估')
if _allq.count('三絕') != 4 or V117.count('時以李白歌詩，旭草書，及裴旻劒舞爲三絕') != 1 \
        or _hist.count('三絕') != 4 or J190M.count('世人以之問父爲三絕') != 1:
    raise SystemExit('三絕面簇分布变了——qts 唯一面/V041 域占拆账须重估')
# ⑤ 公孫大娘链拆账（两源承载面入引、vol222 无源只登）
if _allq.count('公孫大娘') != 4 or _alltj.count('公孫大娘') != 0 or _hist.count('公孫大娘') != 0 \
        or _allws.count('公孫大娘') != 3:
    raise SystemExit('公孫大娘簇分布变了——笔法链拆账须重估')
if V216.count('張旭{{*|善草書}}') != 1:
    raise SystemExit('vol216 飲中八仙注面变了——无源只登断言须重估')
# ⑥ 仇注桃源两注面各恰一 + fetch 在册凭证
if Q03.count('勝槩憶桃源') != 1 or Q05.count('思桃源内益歎身世拙') != 1:
    raise SystemExit('仇注桃源注面变了——注家隶事只登断言须重估')
if SNAP.fetch.count('全唐詩/卷117 -> vol117.txt 1597 chars') != 1 \
        or SNAP.fetch.count('全唐詩/卷222 -> vol222.txt 12268 chars') != 1:
    raise SystemExit('fetch.log 卷117/222 在册行变了——底本凭证断言失效')
if [k for k in SNAP.ws if k == PAGE] != [PAGE]:
    raise SystemExit('ws 页名唯一性账须重估')
# ⑦ ws 形制/类目闭域
_hdr_exact = sum(1 for t in SNAP.ws.values()
                 if '| notes    = {{Textquality|75%}}↑ [[全唐詩/卷117#桃花谿|全唐詩·卷117]]' in t)
_hdr_style = sum(1 for t in SNAP.ws.values() if '↑ [[全唐詩/卷' in t)
_blk2 = sum(1 for t in SNAP.ws.values() if '[[Category:唐詩]]\n[[Category:七言絕句]]' in t)
_vi = sum(1 for t in SNAP.ws.values() if '[[vi:' in t)
_tq75 = sum(1 for t in SNAP.ws.values() if '{{Textquality|75%}}' in t)
_t300 = sum(1 for t in SNAP.ws.values() if '{{唐詩三百首}}' in t)
_tang = sum(1 for t in SNAP.ws.values() if '{{唐朝作品}}' in t)
if _hdr_exact != 1 or _hdr_style != 146 or _blk2 != 39 or _vi != 8 or _tq75 != 162 \
        or _t300 != 268 or _tang != 313:
    raise SystemExit(f'ws 形制/类目闭域账变了（notes 精确式 {_hdr_exact}/自引样式 {_hdr_style}/'
                     f'两行类目块 {_blk2}/vi 跨维 {_vi}/75%页 {_tq75}/三百首 {_t300}/唐朝作品 {_tang}）')
if '{{唐朝作品}}' in WS or '| times' in WS:
    raise SystemExit('本页出现 {{唐朝作品}}/times 行——本页形制断言须重估（313 页闭域对照面）')

# ---------- 通鉴窗口断言 ----------
window(TJ210, T_SM, '景雲')
window(TJ240, T_LI, '元和')

# ---------- 四层背景正文 ----------
BG = {
    'bg-053-scene': (
        '**三面账+底本无正文面可比（判例第一枚：转录占位面）**：存储四行=选本页 <poem> 标点面**去行逐字'
        '全同**断言=选本 json 两联断言——存储面即页面面（V018 页面路：source-ws-t300-053 与四行同立）；'
        '本页 {{另|}} **零枚**断言——此处的零校记是**无异可校**：本诗四句在 qts/tj/hist **全零面**断言，'
        '底本 vol117 卷面只有「=== [[桃花谿]] === {{:桃花谿}}」**转录占位**恰一断言——底本没有独立文本面'
        '可与页面校异（079「零校记而实读异」判例的镜像对照面）。**正文第二引第四十八例**：V018 句读式'
        '「隱隱飛橋隔野煙，……洞在清谿何處邊。」一引在先零重开硬断言——本迁移引存原样两面（页面标点面+'
        '底本占位面）。',
    ),
    'bg-053-city': (
        '**恰新建一枚 source（一页一路谱系第九枚）**：source-quantangshi-117——V018 立的 45 卷全唐詩源'
        '里**恰没有 117**断言（本诗 notes 自引底本「全唐詩·卷117」精确针 320 页唯一 1 页闭域断言；自引'
        '底本样式 146 页闭域断言），本迁移立卷源承载 TOC 六首目次面（编者编次：清谿泛舟→桃花谿→山行留客'
        '→春遊值雨→春草→柳——「詩六首」的目次证据）；fetch.log 525 卷在册行断言。**形制闭域账**：75% 页 '
        '162/类目两行块 39 页闭域/vi 跨维链接 8 页闭域断言——整理者动作不升格（V048）；本页 **{{唐朝作品}}'
        '零面**断言（313 页闭域对照——079 页有、本页无）、无 times/edition 行断言；「桃花谿」题面 qts 只'
        'vol117 两处断言（题面+占位）。',
    ),
    'bg-053-world': (
        '**史实天台与文学桃源两张账（咏仙诗的 WORLD）**：题面「桃花/洞」是桃源典的文学语汇——**典面'
        '负账**：劉晨/阮肇全零断言、通鑑「桃源」零面断言（桃源 qts12/hist2 皆文学与注家面拆账）。'
        '**通鑑天台恰两面入引**（天台三处拆账断言）：景雲司馬承禎面「上召天台山道士司馬承禎，問以陰陽'
        '數術…承禎固請還山」（window 景雲断言——真修行人辞天台）……元和柳泌面「柳泌言於上曰：「天台山'
        '神仙所聚，多靈草…」以泌權知台州刺史」（window 元和断言——以神仙之地换刺史之位）——两案只立'
        '该段纪年断言；V047 已引「何必天台/仕宦之疾徑」面域占**只对照不重开**断言。仇注桃源两注面复用 '
        'source-dushi-xiangzhu-03/-05（「勝槩憶桃源」「思桃源内益歎身世拙」各恰一断言）——**注家隶事非'
        '本诗用事断言**。系年第七十五次判决：本诗零通鑑窗口立年（作者通鑑零面——无身历可系）——'
        '**零铸造不变量**。',
    ),
    'bg-053-person': (
        '**三传并登（人物面谱系第四制）**：崔顥锚在面（V097）/鄭畋有名无传（V098）/杜牧传在有源新立'
        '（V099）/張旭**通鑑零面断言（有名无史）而两史附传+编者附记三面并登**：旧唐書文苑賀知章传附'
        '「時有**吳郡**張旭…時人號爲張顛」（复用 source-jiutangshu-wenyuan 断言·域空首引）……新唐書'
        '文藝李白传附「**蘇州吳人**…或以頭濡墨而書…常熟尉…觀倡公孫舞《劍器》…傳其法，惟崔邈、'
        '顏真卿云」（复用 source-xintangshu-wenyi·卷202 在其 201–203 覆盖内断言）——**籍贯吴郡/苏州'
        '异文并登不裁决断言**；vol117 编者小传面恰新建源承载（「時以李白歌詩，旭草書，及裴旻劒舞爲三'
        '絕」为 **qts 恰一**断言——与 V041 已引 xts-202 文宗诏三絕面**同实异文只对照**断言；jts 另有'
        '「之問父爲三絕」别案只登拆账断言；切片尾锚断在三絕句避 V076「詩六首。」在册域断言）。**笔法'
        '链拆账**：公孫大娘 qts4/ws3/tj0/hist0——杜甫《劒器行》序 vol222 面「往者吳人張旭…見公孫大娘'
        '舞西河劍器」与选本 page《觀公孫大娘弟子舞劍器行》序面（有 {{另|昔|往}} 校记——079 判例对照'
        '面）——vol222 无源即不引/ws 该页未立源即不引断言；vol216 杜甫飲中八仙歌「張旭{{*|善草書}}三杯'
        '草聖傳」注面恰一断言无源只登；V041 酒八仙人面域占只对照断言。「張旭」tj0/hist7/qts10/ws2+「張'
        '顛」qts1/hist2 拆账断言。V018 署名 claim 挂 LIKELY 零重开断言。KNOWN 零如实记录第五十六例'
        '（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-053-scene': (1,), 'bg-053-city': (2,),
            'bg-053-world': (3,), 'bg-053-person': (4,)}
BG_AUDIENCE = {'bg-053-scene': 'PRIMARY', 'bg-053-city': 'JUNIOR',
               'bg-053-world': 'SENIOR', 'bg-053-person': 'JUNIOR'}
BG_TITLES = {
    'bg-053-scene': '眼前：四行与一个没有正文的底本面',
    'bg-053-city': '这座城：卷117 立源与六首目次',
    'bg-053-world': '这个天下：天台有史，桃源无史',
    'bg-053-person': '这个人：三传并登而通鉴无名',
}
CLAIMS = {
    'claim-bg-053-scene': ('FACT', 'LIKELY',
        '三面账+转录占位面（判例第一枚）：存储四行=页面标点面去行逐字全同断言=json 两联断言；本页 {{另|}}'
        '零枚断言——四句在 qts/tj/hist 全零面断言（无异可校——079 判例镜像）；vol117 转录占位恰一断言；'
        '正文第二引第四十八例零重开（V018 句读式不重开断言）'),
    'claim-bg-053-city': ('FACT', 'LIKELY',
        '恰新建一枚 source（一页一路谱系第九枚）：source-quantangshi-117——V018 的 45 卷源无 117 断言；'
        'notes 自引底本精确针 1 页闭域+自引样式 146 页闭域断言；TOC 六首目次面承载断言；fetch 117 在册行'
        '断言；75% 页 162/类目两行块 39/vi 8 页闭域断言（整理者动作不升格 V048）；本页 {{唐朝作品}} 零面'
        '断言（313 页闭域对照）+无 times/edition 行断言'),
    'claim-bg-053-world': ('FACT', 'LIKELY',
        '史实天台/文学桃源两张账：劉晨/阮肇全零断言+通鑑桃源零面断言（桃源 qts12/hist2 拆账）；通鑑天台'
        '两面入引（景雲司馬承禎 window 景雲+元和柳泌 window 元和断言——天台三处拆账）；V047 何必天台面'
        '域占只对照不重开断言；仇注桃源两面复用 xiangzhu-03/-05 各恰一断言——注家隶事非本诗用事断言；'
        '系年第七十五次判决（作者通鑑零面无身历可系——零铸造不变量）'),
    'claim-bg-053-person': ('FACT', 'LIKELY',
        '三传并登（谱系第四制）：通鑑張旭零面断言（有名无史）；jts「吳郡」/xts「蘇州吳人」两附传入引'
        '（复用 jts-wenyuan/xts-wenyi·202 覆盖内断言）籍贯异文并登不裁决断言；vol117 编者小传新源承载'
        '——三絕句 qts 恰一断言与 V041 xts 诏面同实异文只对照断言+jts 之問父三絕别案只登断言+避 V076'
        '「詩六首。」在册域断言；公孫大娘链 qts4/ws3 拆账——vol222 与 ws 該页无源即不引断言（ws 序面'
        '{{另|昔|往}} 校记对照面）；飲中八仙注面恰一只登；V041 域占只对照断言；張旭 tj0/hist7/qts10/ws2'
        '拆账；V018 署名 LIKELY 零重开；KNOWN 零如实记录第五十六例'),
}
CITATIONS = [
    ('claim-bg-053-scene', 'source-ws-t300-053',
     '选本页 <poem> 标点两联面（与存储去行逐字全同断言在生成段——存储即页面面；V018 立诗立源同页——复用'
     '零新建；句读式在册零重开不碰）',
     WS_POEM),
    ('claim-bg-053-scene', 'source-quantangshi-117',
     'vol117 转录占位面（=== [[桃花谿]] === {{:桃花谿}}——**底本卷面无此诗正文**判例面恰一断言在生成段；'
     '本源本迁移恰新建）',
     TRANS),
    ('claim-bg-053-city', 'source-ws-t300-053',
     '页头（title/author 行域空首引/notes 行 75%+自引底本精确针 1 页闭域断言+自引样式 146 页闭域断言）+'
     '页尾（类目两行块 39 页闭域/vi 跨维 8 页闭域断言；本页 {{唐朝作品}} 零面 313 页闭域对照断言在生成'
     '段——整理者动作不升格 V048）',
     join(WS_HDR, WS_CAT)),
    ('claim-bg-053-city', 'source-quantangshi-117',
     'vol117 張旭六首目次面（清谿泛舟→桃花谿→…→柳的编者编次——「詩六首」目次证据恰新建源承载；V076 '
     '「詩六首。」在册域避引断言在生成段）',
     TOC),
    ('claim-bg-053-world', 'source-zizhi-tongjian-events',
     '通鑑天台两面：景雲司馬承禎面（辞天台还山——window 景雲断言）……元和柳泌面（天台灵草换刺史——window '
     '元和断言）——两案只立该段纪年；V047「何必天台/仕宦疾徑」面域占**只对照不重开**断言在生成段；本源 '
     'V015 已立——复用零新建',
     join(T_SM, T_LI)),
    ('claim-bg-053-world', 'source-dushi-xiangzhu-03',
     '仇注 qss-卷03 桃源注面（「勝槩憶桃源」——**注家隶事非本诗用事断言**；本源 V089 已立——复用零新建）',
     Q3_TY),
    ('claim-bg-053-world', 'source-dushi-xiangzhu-05',
     '仇注 qss-卷05 桃源注面（「思桃源内益歎身世拙」——各恰一断言在生成段；本源 V025 已立——复用零新建）',
     Q5_TY),
    ('claim-bg-053-person', 'source-quantangshi-117',
     'vol117 编者小传面（嗜酒/張顛/常熟尉/擔夫爭道/鼓吹/公孫大娘六得+「三絕」句 qts 恰一断言——与 V041 '
     'xts 诏面**同实异文只对照**断言；切片尾锚断在三絕句避 V076 在册域断言；恰新建源承载）',
     BIO117),
    ('claim-bg-053-person', 'source-jiutangshu-wenyuan',
     '旧唐書文苑賀知章传附張旭面（「吳郡張旭…時人號爲張顛」——两附传籍贯异文并登不裁决断言；jts 之問父'
     '三絕别案只登在生成段；本源 V016 已立——复用零新建）',
     J_ZX),
    ('claim-bg-053-person', 'source-xintangshu-wenyi',
     '新唐書文藝李白传附張旭面（「蘇州吳人…或以頭濡墨而書…傳其法，惟崔邈、顏真卿云」——卷202 在本源 '
     '201–203 覆盖内断言；酒八仙人面 V041 已引域占只对照在生成段；本源 V016 已立——复用零新建）',
     X_ZX),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 81 首·七绝四行 **1/1/1/1**——V088/V095/V098/V099 同形制谱系）；'
                 '史实句均有逐字引证；**底本卷面即转录占位面（判例第一枚）**：存储四行=页面标点面去行逐字'
                 '全同断言=json 两联断言（存储即页面面——V018 页面路 source-ws-t300-053 复用）；本诗四句在 '
                 'qts/tj/hist 全零面断言——vol117 只有「=== [[桃花谿]] === {{:桃花谿}}」占位恰一断言·本页 '
                 '{{另|}} 零枚（无异可校——079 零校记而实读异的镜像对照面）；**恰新建一枚 source**'
                 '（source-quantangshi-117——V018 的 45 卷源恰无 117 断言·fetch 117 在册行断言）承载 TOC '
                 '六首目次+编者小传+三絕 qts 恰一面；notes 自引底本精确针 1 页闭域+样式 146 页闭域/75% 页 '
                 '162/类目两行块 39/vi 8 页闭域断言·本页 {{唐朝作品}} 零面断言（313 页闭域对照）——整理者'
                 '动作不升格 V048；**史实天台/文学桃源两张账**（劉晨/阮肇全零断言+通鑑桃源零面断言·桃源 '
                 'qts12/hist2 拆账；通鑑天台两面入引：景雲司馬承禎+元和柳泌——window 各断言·只立该段纪年·'
                 'V047 何必天台面域占只对照不重开；仇注桃源两面复用 xiangzhu-03/-05——注家隶事非本诗用事'
                 '断言）；**三传并登谱系第四制**（崔顥锚在面 V097/鄭畋有名无传 V098/杜牧传在有源新立 V099/'
                 '張旭通鑑零面有名无史断言而 jts「吳郡」+xts「蘇州吳人」两附传入引——复用 jts-wenyuan/'
                 'xts-wenyi·202 覆盖内断言·籍贯异文并登不裁决；vol117 编者附记新源承载——三絕 qts 恰一与 '
                 'V041 xts 诏面同实异文只对照断言·jts 之問父三絕别案只登·避 V076「詩六首。」在册域断言）；'
                 '**笔法链拆账**（公孫大娘 qts4/ws3/tj0/hist0 断言——vol222 杜甫劒器行序面与 ws 該页序面'
                 '（含 {{另|昔|往}} 校记——079 对照面）无源即不引断言；vol216 飲中八仙注面恰一只登；V041 '
                 '域占只对照断言·張旭 tj0/hist7/qts10/ws2+張顛 qts1/hist2 拆账）；**系年第七十五次判决**'
                 '（本诗零窗口立年——作者通鑑零面无身历可系——零铸造不变量）；正文第二引第四十八例零重开；'
                 'KNOWN 零如实记录第五十六例（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'Zhang Xu\'s "Peach-Blossom Creek" (work-t300-053) background layers (stage-D poem 81; seven-character quatrain, four lines, bgline mapping 1/1/1/1 — lineage with V088/V095/V098/V099). Dating verdict seventy-fifth: zero windows for this poem — the author has no Tongjian presence at all (name-without-history, asserted) — zero minting. THE BASE-VOLUME FACE IS A TRANSCCLUSION PLACEHOLDER (first precedent): stored lines are byte-identical (line-split-stripped) to the anthology page\'s punctuated face and to the json couplets — V018 took the page route (source-ws-t300-053 reused); the four verse lines appear ZERO times in quantangshi/tongjian/histories (asserted) because volume 117 contains only "=== [[桃花谿]] === {{:桃花谿}}" — a transclusion placeholder pointing at this very page. Zero collation markers here mean nothing-to-collate, the mirror of V099\'s markers-absent-while-readings-differ. Exactly one new source: source-quantangshi-117 (absent from V018\'s 45 established volumes — asserted; fetch-log line asserted), carrying the six-poem table of contents and the editors\' two-line biography, whose "three绝" sentence is the sole quantangshi witness — registered as same-fact-different-wording against the xts-202 imperial-edict face V041 already quoted (comparison only). WORLD = two ledgers: the literary Peachspring allusion has zero Tongjian face (Liu Chen/Ruan Zhao zero everywhere — asserted), while the Tongjian holds two real Tiantai faces quoted with year-window assertions (Sima Chengzhen declining Tiantai, Jingyun; Liu Bi trading Tiantai for a prefectural post, Yuanhe) — each establishing only its own annal segment; V047\'s face domain-occupied. Chou commentary Peachspring faces reused (xiangzhu-03/-05) — commentator register, not this poem\'s allusion claim. PERSON = three biographies registered (lineage\'s fourth regime): Old Tang Book appends "吴郡 Zhang Xu", New Tang Book appends "苏州吴人" (juan 202 inside V016\'s source scope — asserted) — native-place variant registered without ruling; the anthology editors\' note quoted via the new source; the calligraphy lineage chain (Gongsun Daniao) decomposed — vol222 and the uncovered anthology page 观公孙大娘… have no source so are not quoted (that page carries a {{另|}} mark — contrast case), the Zuijiu poem annotation face registered only; V041\'s Eight-Immortals face comparison-only. Closed-domain ledgers: notes self-citing-base-volume exact form 1 page / style 146 pages; 75%-quality 162; two-line category block 39; vi links 8; this page has no {{唐朝作品}} (313 pages closed domain, contrast with 079); no times/edition lines (curator actions not promoted, V048). KNOWN zero honestly recorded (fifty-sixth instance); body use-ceiling forty-eighth instance.'


def build():
    L = []
    A = L.append
    A("""-- V100：張旭《桃花谿》(work-t300-053) 四层背景（阶段 D 第 81 首·转录占位面判例·恰新建一枚 source）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V099 已执行
--       （work-t300-053 与其 text-work-t300-053-ws 四行（version_code=ws-raw——V018 立此诗走**页面路**：
--       source-ws-t300-053（V018 立·本页）与四行同立；存储四行与页面上面**去行逐字全同**断言=选本 json
--       两联断言（生成时硬断言）；claim-t300-053-text 之 KNOWN 句读式「隱隱飛橋隔野煙，……洞在清谿
--       何處邊。」在册零重开不碰；source-jiutangshu-wenyuan / source-xintangshu-wenyi（V016 立——复用
--       两附传面·202 在 wenyi 201–203 覆盖内断言）、source-dushi-xiangzhu-03（V089 立）/-05（V025 立）
--       （复用桃源注面）、source-zizhi-tongjian-events（V015 立）（复用天台两面）既有；
--       **source-quantangshi-117 未立——本迁移恰新建一枚**（V018 立的 45 卷全唐詩源恰无 117——断言）；
--       person-tang-zhang-xu（V018 挂名 LIKELY——页面 author 行断言照 V018）；判例在册句（V018 诸首句读式
--       含本诗句读式、V015 本紀馬嵬段、V024 西川不救面、V029 宋之問诸面、V031/V038 名位圈两面、V033 辨面、
--       V041 酒八仙人面+文宗三絕诏面、V047 何必天台/仕宦疾徑面、V065 綠珠怨面、V076 王之渙编者附记面
--       （含「詩六首。」——本迁移切片避域）、V087、V090–V099 诸面——只对照不重开）。
--
-- 数据源（可复现）：emit_v100.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/桃花谿.txt（<poem> 标点两联面与存储去行全同断言·{{另|}} 零枚·notes 行 75%+自引底本精确针
--   320 页唯一·类目两行块/vi 跨维闭域·本页 {{唐朝作品}} 零面断言）；全唐詩快照卷117（== 張旭 == 编者小传
--   两行面+=== [[桃花谿]] === {{:桃花谿}} 转录占位面恰一+六首目次面——恰新建源之本·「時以李白歌詩，旭
--   草書，及裴旻劒舞爲三絕」qts 恰一断言）+卷216（飲中八仙「張旭{{*|善草書}}」注面恰一只登无源）+卷222
--   （杜甫劒器行序「往者吳人張旭」面无源即不引只登）+选本 json（第 53 首·作者張旭断言）+V018 存储面重建
--   （四行=页面去行全同=json 两联断言）+fetch.log（117 卷 1597 chars/222 卷在册行只断言不入引）+通鑑 75 卷
--   （**景雲司馬承禎面**「上召天台山道士司馬承禎…承禎固請還山」window 景雲断言；**元和柳泌面**「柳泌言
--   於上曰…以泌權知台州刺史」window 元和断言；天台三处拆账断言；張旭 tj 零面断言）+史部 14 文件（jts-卷
--   190中 ==附 張旭== 面复用 wenyuan；xts-卷202 ===附 張旭=== 面复用 wenyi；qss-03/05 桃源注两面复用
--   xiangzhu-03/-05；劉晨/阮肇全零断言）+全唐詩负证（本诗四句全零面断言）+既有迁移引文域逐句查重——在册
--   零重开、复用源在册前提全部生成时断言。**系年第七十五次判决**：本诗零窗口立年——作者通鑑零面无身历可系
--   ——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 10 组逐字引用（SCENE 两源：页面标点面+底本占位面；CITY 两源：
--   页面形制+目次面；WORLD 三源：通鑑天台两面+仇注两面；PERSON 三源：编者小传+两史附传）+ 4 background_line
--   （七绝四行 **1/1/1/1**：scene→1 city→2 world→3 person→4，绑 text-work-t300-053-ws 的 4 行）
--   + **恰一枚新建 source**（source-quantangshi-117）+ 不碰 poetry_text_line。
-- 不做：**不新建其余 source**（audit 断言恰一枚、回滚恰删此枚；ws-053/jts-wenyuan/xts-wenyi/xiangzhu-03/
--   05/tongjian-events 绝不删）；**不给诗铸 time.span、不写 event.name、不挂 written_during、零
--   poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「底本无正文面、典在文学不在史、人在附传不在本传、名在通鉴零面」）：
--   * **占位面不是文本面**：vol117 对这首诗只有 {{:桃花谿}} 转录指针——底本源的价值在目次/小传/占位账，
--     不在正文（正文只页面一面——不假装有第二文本面）；
--   * **史实天台≠文学桃源**：通鑑两面是真天台（司馬承禎/柳泌）——只立该段纪年；本诗的桃源典全快照无史面
--     （劉晨阮肇零面断言）——不混账；
--   * **三传异文并登不裁决**：吴郡/苏州各归其侧；「三絕」编者记与文宗诏同实异文只对照（V041 域在先）；
--   * **笔法链无源即不引**：vol222/ws 公孫页未立源——只拆账不引文（该页 {{另|}} 校记断言只作对照）；
--   * **类目即类目**：notes 自引样式/vi 跨维/两行类目块闭域都是整理者动作——不升格（V048）；
--   * 「通鑑无名面/桃源零面」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第五十六例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V099
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 99，不含 100
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-053-%';             -- 空
--   SELECT id FROM poetry_source WHERE id='source-quantangshi-117';     -- 空（一枚新建）
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-053','source-jiutangshu-wenyuan',
--          'source-xintangshu-wenyi','source-dushi-xiangzhu-03','source-dushi-xiangzhu-05',
--          'source-zizhi-tongjian-events');                             -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-053-ws';  -- 恰 4
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-053-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-053';                                  -- 4（1/1/1/1 绑四行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-053-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id='source-quantangshi-117';  -- 恰 1（本迁移新建）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-053'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-053';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-053-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V100_rollback.sql（按 id 全枚举删除；**恰删 source-quantangshi-117 一枚**——本迁移唯一
--   新建；ws-t300-053 系 V018 所立、jts-wenyuan/xintangshu-wenyi 系 V016 所立、xiangzhu-03/-05 系
--   V089/V025 所立、tongjian-events 系 V015 所立——绝不删；
--   work-t300-053 本体与其 text_line 4 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：恰新建一枚（页面路之底本卷源补立——V099 卷面路的镜像） ----------')
    NEW_SOURCES = [
        {'id': 'source-quantangshi-117',
         'title': '《全唐詩》全唐詩/卷117（维基文库录入本）',
         'author': None,
         'edition': '全唐詩/卷117（维基文库《全唐詩》录入本）',
         'url': 'https://zh.wikisource.org/wiki/全唐詩/卷117',
         'rights_note': '维基文库录入本，公有领域古籍。本行由 emit_v100.py 对 /tmp/src-dl 快照逐字定位。'
                        '此诗 V018 立正文走的是**页面路**（source-ws-t300-053 与四行同立）——本卷源承载的'
                        '不是正文而是底本账：本诗在卷面只有「=== [[桃花谿]] === {{:桃花谿}}」**转录占位**'
                        '（四句正文 qts 全零面断言——判例第一枚），另有張旭编者小传两行（含三絕句 qts 恰一'
                        '面）与六首目次（「詩六首」编次证据）。页头 {{Textquality|75%}} 标注照登。核验状态'
                        '保持 PENDING。',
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
            background_rows(BG, 'work-t300-053',
                            {'bg-053-scene': 'SCENE', 'bg-053-city': 'CITY',
                             'bg-053-world': 'WORLD', 'bg-053-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 两源：页面标点面+底本占位面；CITY 两源；WORLD 三源；PERSON 三源） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（七绝四行 1/1/1/1：scene→1 city→2 world→3 person→4） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-053-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(100, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        100, BG, CLAIMS, ['source-quantangshi-117'],
        ['-- V100 精确回滚：只删 V100 插入的行（id 全枚举）。**恰删 source-quantangshi-117 一枚**——',
         '-- 本迁移唯一新建；ws-t300-053 系 V018 所立、jts-wenyuan/xintangshu-wenyi 系 V016 所立、',
         '-- xiangzhu-03/-05 系 V089/V025 所立、tongjian-events 系 V015 所立——绝不删；',
         '-- work-t300-053 本体与其 text_line 4 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V100',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '隱隱飛橋隔野煙，……洞在清谿何處邊。', ['V018']),
        ('本页页源已立(V018 立——复用前提)', 'source-ws-t300-053', None),
        ('旧唐書文苑源已立(V016 立——复用前提)', 'source-jiutangshu-wenyuan', None),
        ('新唐書文艺源已立(V016 立·202 覆盖内——复用前提)', 'source-xintangshu-wenyi', None),
        ('仇注卷03 源已立(V089 立——复用前提)', 'source-dushi-xiangzhu-03', None),
        ('仇注卷05 源已立(V025 立——复用前提)', 'source-dushi-xiangzhu-05', None),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None),
        ('V041 酒八仙人面已引(域占只对照前提)', '與知章、李適之、汝陽王璡、崔宗之、蘇晉、張旭、焦遂為「酒八仙人」。', ['V041']),
        ('V041 文宗三絕诏面已引(同实异文只对照前提)', '文宗時，詔以白歌詩、裴旻劍舞、張旭草書為「三絕」。', ['V041']),
        ('V047 何必天台面已引(域占只对照前提)', '此中大有佳處，何必天台', ['V047']),
        ('V076 编者附记「詩六首。」面已引(切片避域前提)', '詩六首。', ['V076']),
        ('本卷源未立前提(本迁移恰新建)', 'source-quantangshi-117', []),
        ('本迁移 content id 未立前提', 'bg-053-scene', [])):
    _mode = 'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 标点两联面存原样(域空首引——存储即页面面断言面在面内)', WS_POEM),
        ('ws title 行(域空首引)', '| title    = 桃花谿'),
        ('ws author 行(域空首引——張旭署名整行既往未入引)', '| author   = 張旭'),
        ('ws notes 行 75%+自引底本(域空首引——精确式 1 页闭域)',
         '| notes    = {{Textquality|75%}}↑ [[全唐詩/卷117#桃花谿|全唐詩·卷117]]'),
        ('ws vi 跨维面(域空首引——8 页闭域)', '[[vi:Đào hoa khê]]'),
        ('vol117 转录占位面(域空首引——判例第一枚)', '=== [[桃花谿]] ==='),
        ('vol117 占位针(域空首引)', '{{:桃花谿}}'),
        ('vol117 目次锚(域空首引)', '=== [[清谿泛舟]] ==='),
        ('vol117 目次尾(域空首引)', '{{:柳 (張旭)}}'),
        ('vol117 编者小传锚(域空首引——新源承载)', '== 張旭 =='),
        ('vol117 三絕句针(域空首引——qts 恰一)', '裴旻劒舞爲三絕'),
        ('jts 附張旭锚(域空首引——复用文苑源首引)', '==附 張旭=='),
        ('jts 吳郡张旭针(域空首引——籍贯异文)', '時有吳郡張旭'),
        ('jts 張顛号针(域空首引)', '時人號爲張顛'),
        ('xts 附張旭锚(域空首引——复用文艺源首引)', '===附 張旭==='),
        ('xts 苏州吴人针(域空首引——籍贯异文)', '旭，蘇州吳人'),
        ('xts 笔法传法针(域空首引)', '惟崔邈、顏真卿云'),
        ('仇注桃源注面针 03(域空首引)', '勝槩憶桃源'),
        ('仇注桃源注面针 05(域空首引)', '思桃源内益歎身世拙'),
        ('通鑑 司馬承禎天台针(域空首引)', '上召天台山道士司馬承禎'),
        ('通鑑 固請還山针(域空首引)', '承禎固請還山'),
        ('通鑑 柳泌针(域空首引)', '柳泌言於上曰'),
        ('通鑑 台州刺史针(域空首引)', '以泌權知台州刺史')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_HDR, WS_CAT, TRANS, TOC, BIO117, J_ZX, X_ZX, Q3_TY, Q5_TY, join(T_SM, T_LI)]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：页面标点面入引 + 占位面入引 + 句读式零重开
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-053-scene' and s == 'source-ws-t300-053')
    s_tr = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-053-scene' and s == 'source-quantangshi-117')
    if '隱隱飛橋' not in s_ws or '洞在清谿' not in s_ws:
        bad.append('SCENE 页面标点面未入引文（存储即页面面判例硬卡）')
    if s_tr != '=== [[桃花谿]] ===\n{{:桃花谿}}':
        bad.append('SCENE 转录占位面不是恰此两面（占位面判例硬卡）')
    if '{{另|' in s_ws:
        bad.append('SCENE 页面引文出现校记标记——零校记断言与引文不一致')
    if '隱隱飛橋隔野煙，……洞在清谿何處邊。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样两面，句读式不重开')
    for _z in ('隱隱飛橋隔野煙，石磯西畔問漁船。', '桃花盡日隨流水，洞在清谿何處邊。'):
        if cited.count(_z) != 1:
            bad.append(f'正文两联「{_z[:6]}…」入引数不是恰一——两面账（页面标点面）不一致')
    # CITY：header+category+TOC 入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-053-city' and s == 'source-ws-t300-053')
    for tok in ('| title    = 桃花谿', '| author   = 張旭',
                '| notes    = {{Textquality|75%}}↑ [[全唐詩/卷117#桃花谿|全唐詩·卷117]]',
                '[[Category:唐詩]]', '[[Category:七言絕句]]', '[[vi:Đào hoa khê]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（页头+页尾硬卡）')
    if '| times' in c_ws or '{{唐朝作品}}' in c_ws:
        bad.append('CITY 引文出现 times/唐朝作品行——本页形制零面断言与引文不一致')
    c_117 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-053-city' and s == 'source-quantangshi-117')
    for tok in ('=== [[清谿泛舟]] ===', '{{:桃花谿}}', '{{:柳 (張旭)}}'):
        if tok not in c_117:
            bad.append(f'CITY 目次面件「{tok[:14]}…」未入引文（六首目次硬卡）')
    c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-053-city' and s == 'source-ws-t300-053')
    if '不升格' not in c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    # WORLD：通鉴两面入引 + 仇注两面入引 + V047 针零重开
    w_tj = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-053-world' and s == 'source-zizhi-tongjian-events')
    for tok in ('司馬承禎', '柳泌', '天台山'):
        if tok not in w_tj:
            bad.append(f'WORLD 通鑑天台面要素「{tok[:8]}」未入引文（两面入册硬卡）')
    if '何必天台' in w_tj or '仕宦之疾徑' in w_tj:
        bad.append('WORLD 重开了 V047 天台面——只对照不重开')
    w_q3 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-053-world' and s == 'source-dushi-xiangzhu-03')
    if '桃源' not in w_q3:
        bad.append('WORLD 仇注桃源注面未入引文（注家隶事硬卡）')
    w_q5 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-053-world' and s == 'source-dushi-xiangzhu-05')
    if '桃源' not in w_q5:
        bad.append('WORLD 仇注卷05 桃源面未入引文（两面硬卡）')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-053-world' and s == 'source-zizhi-tongjian-events')
    if '只对照' not in w_loc:
        bad.append('WORLD 通鑑 locator 须含「只对照」声明（V047 域占记账）')
    w3_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-053-world' and s == 'source-dushi-xiangzhu-03')
    if '注家隶事' not in w3_loc:
        bad.append('WORLD 仇注 locator 须含「注家隶事」声明（隶事非用事诚实账）')
    # PERSON：编者小传+两附传入引
    p_bio = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-053-person' and s == 'source-quantangshi-117')
    for tok in ('== 張旭 ==', '常熟尉', '三絕'):
        if tok not in p_bio:
            bad.append(f'PERSON 编者小传要素「{tok[:8]}」未入引文（新源承载硬卡）')
    if '詩六首。' in p_bio or '詩六首。' in c_117:
        bad.append('PERSON/CITY 引文撞 V076 在册域「詩六首。」——切片避域断言与引文不一致')
    p_j = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-053-person' and s == 'source-jiutangshu-wenyuan')
    if '吳郡張旭' not in p_j or '張顛' not in p_j:
        bad.append('PERSON jts 附传面要素未入引文（吴郡读法硬卡）')
    p_x = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-053-person' and s == 'source-xintangshu-wenyi')
    for tok in ('蘇州吳人', '頭濡墨', '顏真卿'):
        if tok not in p_x:
            bad.append(f'PERSON xts 附传面要素「{tok[:6]}」未入引文（苏州读法+笔法账硬卡）')
    pj_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-053-person' and s == 'source-jiutangshu-wenyuan')
    if '并登' not in pj_loc:
        bad.append('PERSON jts locator 须含「并登」声明（籍贯异文对偶账）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '隱隱飛橋隔野煙，……洞在清谿何處邊。',   # V018 本诗句读式
        '繁華事散逐香塵，……落花猶似墮樓人。',   # V018 079/V099
        '[玄]宗回馬楊妃死，……景陽宮井又何人。',  # V018 041/V098
        '與知章、李適之、汝陽王璡、崔宗之、蘇晉、張旭、焦遂為「酒八仙人」。',  # V041
        '文宗時，詔以白歌詩、裴旻劍舞、張旭草書為「三絕」。',  # V041 诏面
        '此中大有佳處，何必天台',                # V047
        '此乃仕宦之疾徑耳',                      # V047/V054
        '藏用嘗隱終南',                          # V047
        '名動一時',                              # V076 王之渙编者附记面
        '詩六首。',                              # V076 在册域——切片避引
        '知之作《綠珠怨》詩以寄之，碧玉赴井死。',  # V065
        '譎怪則李賀、杜牧、李商隱',              # V095
        '乃杜牧所賦阿房宮',                      # V095
        '丙辰，次馬嵬驛',                        # V015 本紀馬嵬段
        '岧嶤太華俯咸京，……無如此處學長生。',    # V018 153/V097
        '嗟君此別意何如，……暫時分手莫躊躇。',    # V018 240/V096
        '煙籠寒水月籠沙，……隔江猶唱後庭花。',    # V018/V095
        '雲開東望路漫漫，……憑君傳語報平安。',    # V018 300（异写防撞）
        '故園東望路漫漫，……憑君傳語報平安。',    # V018 300
        '崔顥者，登進士第。',                    # V016 传首
        '開元、天寳間，文士知名者',              # V031/V038 名位圈 jts
        '乃遊東蜀依高適。旣至而適卒。',          # V096 寄面
        '===泊秦淮===',                          # V095 卷面锚（防撞）
        '荔枝猶到馬嵬坡',                        # V098 vol511 同名只登
        '===馬嵬坡===',                          # V018 卷面锚在册
        '世人以之問父爲三絕',                    # jts 三絕别案只登
        '往者吳人張旭。善草書帖',                # vol222 无源即不引
        '者吳人張旭善草書書帖',                  # ws 公孫页未立源即不引
        '張旭{{*|善草書}}',                      # vol216 注面只登
        '御史大夫杜淹曰',                        # V095
        '洛陽女兒對門居，纔可容顏十五餘。',       # V065 正文首联（防撞）
        '杜甫，字子美', '名可久，以字行，越州人。',
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-053-scene': (1,), 'bg-053-city': (2,),
                           'bg-053-world': (3,), 'bg-053-person': (4,)}, bad)
    check_bgline_count(sql, 'text-work-t300-053-ws', 4, bad)
    # 恰新建一枚 source（正反断言；复用六枚零删除）
    check_sources(sql, rb, ['source-quantangshi-117'],
                  ('source-ws-t300-053', 'source-jiutangshu-wenyuan', 'source-xintangshu-wenyi',
                   'source-dushi-xiangzhu-03', 'source-dushi-xiangzhu-05',
                   'source-zizhi-tongjian-events'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=10)
    check_no_cast(sql, ('work-t300-053',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '去行逐字全同',                # SCENE 存储即页面面
        '转录占位',                    # SCENE 判例第一枚
        '无异可校',                    # SCENE
        '正文第二引第四十八例',        # SCENE
        '恰新建一枚',                  # CITY
        '恰没有 117',                  # CITY 45 卷源断言
        '自引底本',                    # CITY notes 精确针
        '六首目次',                    # CITY 编次面
        '不升格',                      # CITY V048
        '零面',                        # CITY 唐朝作品/WORLD 典面共用
        '劉晨/阮肇全零',               # WORLD 典负账
        'window 景雲',                 # WORLD 两面窗口
        'window 元和',                 # WORLD
        '只对照不重开',                # WORLD V047
        '注家隶事',                    # WORLD 仇注诚实账
        '系年第七十五次判决',          # WORLD
        '三传并登',                    # PERSON
        '有名无史',                    # PERSON 通鑑零面
        '异文并登不裁决',              # PERSON 籍贯
        '同实异文只对照',              # PERSON 三絕
        '无源即不引',                  # PERSON 笔法链
        'KNOWN 零如实记录第五十六例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 100, bad)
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
              f'**底本卷面即转录占位面（判例第一枚）**（存储四行=页面标点面去行逐字全同断言=json 两联'
              f'断言——存储即页面面·V018 页面路 source-ws-t300-053 复用断言；本诗四句 qts/tj/hist 全零面'
              f'断言——vol117 只有「=== [[桃花谿]] === {{{{:桃花谿}}}}」占位恰一断言·本页 {{{{另|}}}} 零枚'
              f'（无异可校——079 判例镜像对照面））；**恰新建一枚 source**（source-quantangshi-117——V018 的 '
              f'45 卷全唐詩源恰无 117 断言·fetch 117 卷 1597 chars 在册行断言——承载 TOC 六首目次+编者小传'
              f'+三絕 qts 恰一面·audit 恰一 INSERT/回滚恰删此一枚+复用六枚零删除断言）；**通鑑天台两面入引**'
              f'（景雲司馬承禎面 window 景雲+元和柳泌面 window 元和断言·天台三处拆账断言·V047 何必天台面域占'
              f'只对照不重开断言）；**典面负账**（劉晨/阮肇全快照全零断言·通鑑桃源零面断言·桃源 qts12/hist2 '
              f'拆账断言·仇注桃源两面复用 xiangzhu-03(V089)/-05(V025) 各恰一断言——注家隶事非本诗用事断言）；'
              f'**三传并登谱系第四制**（張旭通鑑零面断言·jts「吳郡」+xts「蘇州吳人」两附传入引复用 jts-wenyuan'
              f'/xts-wenyi·202 在 201–203 覆盖内断言·籍贯异文并登不裁决断言·vol117 编者附记新源承载——三絕 '
              f'qts 恰一与 V041 xts 诏面同实异文只对照断言·jts 之問父三絕别案只登断言·切片避 V076「詩六首。」'
              f'在册域断言）；**笔法链拆账**（公孫大娘 qts4/ws3/tj0/hist0 断言·vol222 劒器行序面与 ws 公孫页'
              f'序面（含 {{{{另|昔|往}}}} 校记对照面）无源即不引断言·vol216 飲中八仙注面恰一只登断言·V041 '
              f'酒八仙人面域占只对照断言·張旭 tj0/hist7/qts10/ws2+張顛 qts1/hist2 拆账断言）；**形制异形闭域'
              f'账**（notes 自引底本精确针 1 页闭域+自引样式 146 页闭域断言·75% 页 162/类目两行块 39/vi 跨维 '
              f'8 页闭域断言·本页 {{唐朝作品}} 零面断言（313 页闭域对照）·无 times/edition 行断言——整理者动作'
              f'不升格 V048）；负证机器复查七层（四句全零面+占位唯一+天台三处两面各恰一+劉晨阮肇全零+桃源簇'
              f'+張旭/三传锚/三絕簇+公孫簇+注面各恰一+fetch 117/222 在册行+闭域账 1/146/39/8/162/268/313 '
              f'断言，快照变动即中止）；前提全库查重硬卡十三件（V018 句读式域 [V018]/复用六源在册/V041 两面域'
              f' [V041]/V047 面域 [V047]/V076 詩六首域 [V076]/新源未立/bg-053-scene 未立）+二十三首引句零域'
              f'断言；SCENE 页面面入引+占位面恰等断言+零校记对齐+句读式零入引断言+两联入引数恰一断言；CITY '
              f'六形制件入引+零 times/唐朝作品入引断言+目次三件入引+不升格声明入 locator；WORLD 通鑑三要素'
              f'入引+V047 针零入引断言+仇注桃源两面入引+只对照/注家隶事声明入 locator；PERSON 小传三要素入引'
              f'+V076 在册域零入引断言+jts 两要素+xts 三要素入引+并登声明入 locator；判例只引不重开断言（含 '
              f'V018 句读式诸首/V015/V016/V031/V038/V041 两面/V047 三面/V065/V076 王之渙/V087/V090/V095 诸面'
              f'/V096–V099 诸面+vol216/vol222/ws 公孫页只登针在内）；七绝四行 **1/1/1/1** 形制断言（V088/'
              f'V095/V098/V099 同形制谱系）；零 KNOWN 反向断言；**恰一枚新建 source 正反断言（INSERT 恰一/'
              f'回滚恰删此一枚）+复用六枚零删除断言**；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
