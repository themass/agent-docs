#!/usr/bin/env python3
"""阶段 D 第 83 首：生成 V102——秦韜玉《貧女》(work-t300-189, V018 已立·页面路) 四层背景。

**存储即页面取首读拆半面（判例第一枚）**：本页带 **有标校记** {{另|偏|纖}}（ws 全快照恰一断言）——V096/V097
标记面谱系的回接，与 V099/V101 的裸面变体恰成对照；V018 存储八行 = 页面 <poem> 校记取首读（偏）后按句末
标点拆半行的**逐字全同**断言——V018 当年怎么处理校记，账在面里可机器重演。

**底本断链如实（第二例）**：页 from 行与 V018 都声称底本「全唐詩/卷670」，而 12-03 快照**无 vol670**（fetch
670 零行断言）——底本不可再核如实登记，不假补（V101 vol696 同型，此处断的是 V018 自引的底本本身）。

**名在集部而史面全零（人物面谱系第六制）**：秦韜玉 tj0/hist0 断言——无传亦无通鑑（V098 有名无传、V100
有名无史、V101 有史无传、V100/101 对偶之外第三角）；页面之外唯一面是 vol018 乐府《橫吹曲辭·紫騮馬》
（同题锚 vol018 内×4—— slice 取李白/李益/秦韜玉相连三首为恰一块断言），恰新建一枚 source-quantangshi-018
承载。KNOWN 零如实记录第五十八例。

用法: python3 -I emit_v102.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '貧女_秦韜玉_.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V018Q = SNAP.qts['vol018.txt']
TJ259 = SNAP.tj['tj-259.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>', '</poem>',
                        'ws 选本页 <poem> 四联标点面（含 {{另|偏|纖}} 有标校记——ws 全快照恰一断言面在面内）')
WS_HDR = slice_between(WS, '{{header', '}}{{唐詩三百首}}',
                       'ws 页头（title/author/times/from=全唐詩/卷670 断链声称面/notes 75%——from 空格样式 3 页闭域）')
WS_TAIL = slice_between(WS, '{{唐朝作品}}', '{{詩|唐七律人}}',
                        'ws 页尾（{{唐朝作品}}+{{詩|唐七律人}} 诗谱线 6 页闭域恰一——本页类目零行断言：无类目页 19 页闭域）')
V018Q_BLK = slice_between(V018Q, '== 橫吹曲辭·紫騮馬 ==\n\n李白', '任從騎取覓封侯。',
                          'vol018 紫騮馬三首相连块（李白/李益/秦韜玉——同题锚 vol018 内×4 只取相连三首；'
                          '作者唯一页面外面——恰新建源承载）')
T_SS = slice_between(TJ259, '民間訛言時世將變', '時至我自為之。',
                     '通鑑 tj-259 乾寧「時世將變」面（越昌事——「時世」一词的史面·window 乾寧断言）')

# ---------- V018 存储面重建（存储八行=页面校记取首读拆半行逐字全同=json 四段拆标点） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-189-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 8:
    raise SystemExit('V018 t300-189 存储面不是八行——存储面账须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[188]
if _sel['title'] != '貧女' or _sel['author'] != '秦韜玉':
    raise SystemExit('选本 189 题面/作者面变了——题面账须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 8, 2)] != _sel['paragraphs']:
    raise SystemExit('存储两两相连 != 选本 json 四段——存储面即选本 json 面断言失效')
_poem = re.search(r'<poem>\n(.*?)\n</poem>', WS, re.S).group(1)
if WS.count('{{另|偏|纖}}') != 1 or '誇偏巧' in WS or '誇纖巧' in WS:
    raise SystemExit('本页校记面形状变了——有标校记恰一断言须重估')
_resolved = [re.sub(r'\{\{另\|([^|]*)\|[^}]*\}\}', r'\1', ln) for ln in _poem.splitlines()]
_half = [p for ln in _resolved for p in re.split(r'(?<=，)|(?<=。)', ln) if p]
if _half != _stored:
    raise SystemExit('页面取首读拆半面不再与存储八行逐字全同——存储即页面取首读拆半断言失效')
if any('纖' in s for s in _stored) or '誇偏巧' not in ''.join(_stored):
    raise SystemExit('存储读法不再是首读（偏）——V018 处理校记的账须重估')
if WS.count('{{另|') != 1:
    raise SystemExit(f'本页校记数不是恰一（{WS.count("{{另|")}）——恰一断言须重估')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
_allws = ''.join(SNAP.ws.values())
# ① 校记面全快照账
if _allws.count('{{另|偏|纖}}') != 1 or _allq.count('偏巧') != 0 or _allq.count('纖巧') != 0:
    raise SystemExit('{{另|偏|纖}}/两读簇分布变了——有标校记恰一断言须重估')
# ② 意象簇负账：本诗语汇在集部/史部零面（自足面）
for _z, _cq in (('壓金線', 0), ('良媒', 0), ('嫁衣裳', 0), ('綺羅', 15), ('蓬門', 2)):
    if _allq.count(_z) != _cq or _alltj.count(_z) != 0 or _hist.count(_z) != 0:
        raise SystemExit(f'意象簇「{_z}」分布变了——自足负账须重估（qts 期望 {_cq}）')
if sum(t.count('蓬門') for t in SNAP.ws.values()) != 3 \
        or sorted(n for n, t in SNAP.ws.items() if '蓬門' in t) != ['客至.txt', '貧女_秦韜玉_.txt']:
    raise SystemExit('蓬門 ws 两页账变了——V081 邻引拆账须重估')
# ③ 作者面簇：名在集部而史面全零
if _alltj.count('秦韜玉') != 0 or _hist.count('秦韜玉') != 0 or _allq.count('秦韜玉') != 1 \
        or _allws.count('秦韜玉') != 1:
    raise SystemExit('「秦韜玉」面簇分布变了——谱系第六制断言须重估')
# ④ vol018 同题拆账：锚×4、三首块两端各恰一
if V018Q.count('== 橫吹曲辭·紫騮馬 ==') != 4 or V018Q.count('== 橫吹曲辭·紫騮馬 ==\n\n李白') != 1 \
        or V018Q.count('任從騎取覓封侯。') != 1:
    raise SystemExit('vol018 紫騮馬锚簇变了——同题四首取相连三首断言须重估')
# ⑤ 通鑑時世面恰一（一词之史面·与诗之「時世儉梳妝」只词面对照）
if _alltj.count('時世') != 1 or _alltj.count('民間訛言時世將變') != 1:
    raise SystemExit('通鑑「時世」面簇变了——词面对照拆账须重估')
# ⑥ 断链如实：vol670 不在快照、fetch 无 670 行、from 声称在册
if 'vol670.txt' in SNAP.qts or SNAP.fetch.count('670') != 0:
    raise SystemExit('vol670/fetch 670 断链账变了——底本断链如实断言须重估')
if SNAP.fetch.count('全唐詩/卷018 -> vol018.txt 9340 chars') != 1:
    raise SystemExit('fetch.log 卷018 在册行变了——底本凭证断言失效')
# ⑦ ws 形制闭域
_n75 = sum(1 for t in SNAP.ws.values() if '{{Textquality|75%}}' in t)
_npoem_tag = sum(1 for t in SNAP.ws.values() if '{{詩|' in t)
_nqinlv = sum(1 for t in SNAP.ws.values() if '唐七律人' in t)
_nocat = sum(1 for t in SNAP.ws.values() if '[[Category:' not in t)
_nfromsp = sum(1 for t in SNAP.ws.values() if '\n| from = 全唐詩/卷' in t)
_ntang = sum(1 for t in SNAP.ws.values() if '{{唐朝作品}}' in t)
if _n75 != 162 or _npoem_tag != 6 or _nqinlv != 1 or _nocat != 19 or _nfromsp != 3 or _ntang != 313:
    raise SystemExit(f'ws 形制闭域账变了（75% 页 {_n75}/{{{{詩| 页 {_npoem_tag}/唐七律人 {_nqinlv}/'
                     f'无类目页 {_nocat}/from 空格样式 {_nfromsp}/唐朝作品 {_ntang}）')

# ---------- 通鉴窗口断言 ----------
window(TJ259, T_SS, '乾寧')

# ---------- 四层背景正文 ----------
BG = {
    'bg-189-scene': (
        '**存储即页面取首读拆半面（判例第一枚）**：存储八行与页面 <poem> 四联面的关系机器可重演——页面校记'
        '{{另|偏|纖}}（恰一断言·ws 全快照恰一断言）取**首读（偏）**后按句末标点拆半行，与存储八行**逐字全同'
        '**断言；页面四联=选本 json 四段断言；存储两两相连=json 四段断言——V018 当年遇有标校记即取标注首读，'
        '账在面里（V096/V097 标记面谱系的回接——与 V099/V101「零校记裸面变体」恰成对照：这里编者标了，我们'
        '照标注走）。{{另|}} 恰一断言。八行律诗形制 **2/2/2/2**（V096 先例）。**正文第二引第五十例**：V018 '
        '句读式「蓬門未識綺羅香，……爲他人作嫁衣裳。」一引在先零重开硬断言——本迁移引页面四联带校记原面。',
    ),
    'bg-189-city': (
        '**底本断链如实（第二例）**：页 from 行「| from = 全唐詩/卷670」（from 空格样式 3 页闭域断言）与 '
        'V018 声称同指卷670——而 12-03 快照**无 vol670**（缺卷断言+fetch 无 670 行断言）：V018 自引的底本'
        '本身不可再核——断链如实登记，不假补不他引（V101 vol696 同型，此处断的是 V018 的底本声称面——页面'
        '仍是唯一可核面）。页头 notes {{Textquality|75%}}（162 页闭域）；页尾 {{唐朝作品}}（313 页闭域）+'
        '{{詩|唐七律人}} 诗谱线（{{詩| 6 页闭域·唐七律人恰一断言）——本页**类目零行**断言（无类目页 19 页'
        '闭域对照：别页有类目、本页无——整理者动作不升格 V048，有无皆不升格）。复用 source-ws-t300-037 同族'
        '页源账：此页源 source-ws-t300-189 系 V018 已立——复用零新建断言。',
    ),
    'bg-189-world': (
        '**意象自足+一词之史面（咏怀诗的 WORLD）**：本诗语汇簇**自足负账**——「壓金線」「良媒」「嫁衣裳」在 '
        'qts/tj/hist **全零面**断言、「綺羅」qts15/tj0/hist0 拆账、「蓬門」qts2/tj0/hist0 拆账（ws 两页拆账——V081 '
        '邻引只计数断言）：这首诗的意象不在史部，不硬找史事。通鑑「時世」恰一面入引（乾寧越昌事「民間訛言'
        '時世將變…天時未至，時至我自為之」——window 乾寧断言·只立该段纪年断言）——**只作「時世」一词的词面'
        '对照**：史面之时世=将变之世运，诗面之時世=时世妆之妆——词面对照不混账断言。系年第七十七次判决：'
        '本诗零通鑑窗口立年——作者通鑑零面无身历可系——**零铸造不变量**。',
    ),
    'bg-189-person': (
        '**名在集部而史面全零（人物面谱系第六制）**：鄭畋有名无传（V098）/張旭有名无史（V100）/韋莊有史'
        '无传（V101）/秦韜玉**两传零面+通鑑零面断言**（「秦韜玉」tj0/hist0——连 V101 那种「入史以职」也不'
        '有）——页面之外全集部**恰一面上榜**：《全唐詩》vol018 乐府《橫吹曲辭·紫騮馬》，**恰新建一枚** '
        'source-quantangshi-018 承载（vol018 同题锚**×4**断言——slice 取李白/李益/秦韜玉相连三首为恰一块'
        '断言：三手同题相竞，秦韜玉以乐府上榜而非以《貧女》）。「秦韜玉」qts1/ws1/tj0/hist0 拆账断言。'
        'V018 署名 claim 挂 LIKELY 零重开断言。KNOWN 零如实记录第五十八例（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-189-scene': (1, 2), 'bg-189-city': (3, 4),
            'bg-189-world': (5, 6), 'bg-189-person': (7, 8)}
BG_AUDIENCE = {'bg-189-scene': 'PRIMARY', 'bg-189-city': 'JUNIOR',
               'bg-189-world': 'SENIOR', 'bg-189-person': 'JUNIOR'}
BG_TITLES = {
    'bg-189-scene': '眼前：八行与一枚标注了的校记',
    'bg-189-city': '这座城：页声称的底本不在快照里',
    'bg-189-world': '这个天下：意象自足，时世有词',
    'bg-189-person': '这个人：传与通鉴都没有他',
}
CLAIMS = {
    'claim-bg-189-scene': ('FACT', 'LIKELY',
        '存储即页面取首读拆半面（判例第一枚）：页面 {{另|偏|纖}} 恰一（ws 全快照恰一断言）取首读（偏）按句末'
        '拆半=存储八行逐字全同断言；页面四联=json 四段断言；存储两两相连=json 断言——V018 遇标校记取标注首读'
        '账在面里（V096/V097 标记谱系回接·V099/V101 裸面判例的对照面）；八行 2/2/2/2（V096 先例）；正文第二引'
        '第五十例零重开（V018 句读式不重开断言）'),
    'claim-bg-189-city': ('FACT', 'LIKELY',
        '底本断链如实（第二例）：页 from=全唐詩/卷670（空格样式 3 页闭域）与 V018 同声称——快照无 vol670'
        '（缺卷+fetch 670 零行断言）：V018 自引底本不可再核如实登记不假补（V101 vol696 同型之加强例）；75% '
        '162/唐朝作品 313/{{詩| 6 页闭域·唐七律人恰一/无类目页 19 页闭域断言（有无皆不升格 V048）；页源 '
        'source-ws-t300-189 复用零新建断言'),
    'claim-bg-189-world': ('FACT', 'LIKELY',
        '意象自足+词面对照：壓金線/良媒/嫁衣裳 qts/tj/hist 全零断言·綺羅 qts15/tj0/hist0 拆账·蓬門 qts2/两页'
        '拆账（V081 邻引只计数）——意象不在史部不硬找；通鑑「時世」恰一面入引（乾寧 window 断言·只立该段'
        '纪年）——只作词面对照（史面世运≠诗面时世妆）不混账断言；系年第七十七次判决（零铸造不变量）'),
    'claim-bg-189-person': ('FACT', 'LIKELY',
        '名在集部而史面全零（谱系第六制）：秦韜玉 tj0/hist0 断言（连入史以职亦无——V098/V100/V101 三制之外'
        '第三角）；页面之外恰一面上榜 vol018 乐府紫騮馬——恰新建 source-quantangshi-018 承载（同题锚×4 取'
        '相连三首恰一块断言——三手同题相竞账）；qts1/ws1 拆账；V018 署名 LIKELY 零重开；KNOWN 零如实记录第'
        '五十八例'),
}
CITATIONS = [
    ('claim-bg-189-scene', 'source-ws-t300-189',
     '选本页 <poem> 四联标点面（含 {{另|偏|纖}} 校记原面——**有标校记恰一断言面在面内**；存储即取首读拆半'
     '断言在生成段；句读式在册零重开不碰；本源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-189-city', 'source-ws-t300-189',
     '页头（title/author/times/from=全唐詩/卷670 断链声称面·空格样式 3 页闭域/notes 75% 162 页闭域）+页尾'
     '（{{唐朝作品}} 313 页闭域+{{詩|唐七律人}} 6 页闭域恰一·本页类目零行断言 19 页闭域对照——有无皆**不升格**'
     ' V048；vol670 缺卷+fetch 670 零行断链如实断言在生成段）',
     join(WS_HDR, WS_TAIL)),
    ('claim-bg-189-world', 'source-zizhi-tongjian-events',
     '通鑑乾寧「時世將變」面（越昌事——「時世」一词的史面·window 乾寧断言·只立该段纪年；与诗面「時世儉梳妝」'
     '只作**词面对照**不混账断言；本源 V015 已立——复用零新建）',
     T_SS),
    ('claim-bg-189-person', 'source-quantangshi-018',
     'vol018 紫騮馬三首相连块（李白/李益/秦韜玉——作者页面之外唯一面；同题锚 vol018 内×4 只取相连三首断言'
     '在生成段；**恰新建一枚源承载**——两传零面+通鑑零面断言在生成段）',
     V018Q_BLK),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 83 首·七律八行 **2/2/2/2**——V096 八行先例）；史实句均有逐字引证；'
                 '**存储即页面取首读拆半面（判例第一枚）**：页面 {{另|偏|纖}} 校记恰一（ws 全快照恰一断言）取'
                 '首读（偏）后按句末标点拆半行=存储八行逐字全同断言·页面四联=json 四段断言——V018 遇有标校记即'
                 '取标注首读，账在面里可机器重演（V096/V097 标记面谱系回接·V099/V101 零校记裸面判例的对照面）；'
                 '**底本断链如实第二例**：页 from 与 V018 同声称底本全唐詩/卷670，而快照无 vol670（缺卷断言+'
                 'fetch 670 零行断言）——V018 自引底本不可再核如实登记不假补（V101 vol696 同型之加强例）；形制'
                 '闭域账（75% 页 162/唐朝作品 313/{{詩| 6 页闭域·唐七律人恰一/无类目页 19 页闭域·from 空格样式'
                 '3 页闭域断言——类目有无皆不升格 V048）；**意象自足+词面对照**（壓金線/良媒/嫁衣裳 qts/tj/hist'
                 '全零断言·綺羅 qts15/tj0 拆账·蓬門两页拆账——意象不在史部不硬找；通鑑「時世」恰一面入引 window '
                 '乾寧断言·只立该段纪年——史面世运≠诗面时世妆·词面对照不混账断言）；**系年第七十七次判决**（本诗'
                 '零窗口立年——作者通鑑零面无身历可系——零铸造不变量）；**名在集部而史面全零（谱系第六制）**（'
                 '秦韜玉 tj0/hist0 断言——有名无传 V098/有名无史 V100/有史无传 V101 之外第三角：连入史以职亦'
                 '无；页面之外恰一面上榜 vol018 乐府《橫吹曲辭·紫騮馬》——恰新建一枚 source-quantangshi-018 承载'
                 '（同题锚×4 取相连三首恰一块断言——三手同题相竞）·qts1/ws1 拆账）；正文第二引第五十例零重开；'
                 'KNOWN 零如实记录第五十八例（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'Qin Zhaoyu\'s "The Poor Girl" (work-t300-189) background layers (stage-D poem 83; regulated verse, eight lines, bgline mapping 2/2/2/2 — V096 precedent). Dating verdict seventy-seventh: zero windows — the author has zero Tongjian face — zero minting. STORED EQUALS PAGE-WITH-FIRST-READING, LINE-SPLIT (first precedent): the page carries a MARKED variant {{另|偏|纖}} (exactly one in the whole ws snapshot — the marked-mark lineage of V096/V097 returning, the mirror of V099/V101\'s unmarked bare faces); resolving the mark to its first reading (偏) and splitting at line-final punctuation reproduces the eight stored lines byte-for-byte — V018\'s collation policy is re-enactable from the faces themselves. BASE-VOLUME BROKEN CHAIN, recorded honestly (second instance): the page\'s from-line and V018 both cite juan 670, yet juan 670 is absent from the 12-03 snapshot (asserted, with zero fetch-log lines) — the claimed base is unverifiable, so we register the break and invent nothing. The page is the only verifiable face. WORLD = self-contained imagery: the poem\'s image words (pressed gold thread, good matchmaker, dowry robes) have zero face in the collection and the histories (asserted); the single Tongjian occurrence of the word "shishi" (the changing-times rumor around Liu Chang, Jingning year, quoted with a window assertion) is registered as a WORD-FACE contrast only — the histories\' "times" is not the poem\'s "fashion". PERSON = name-in-the-collection, zero history faces (lineage\'s sixth regime): zero biography in both Tang books AND zero Tongjian mentions (asserted) — beyond V098/V100/V101\'s regimes, he does not even enter the Tongjian by office; his only non-page face is a yuefu "Purple colt mare" in juan 018, carried by exactly one new source (source-quantangshi-018; the same-title anchor occurs four times in the volume — the slice takes the three consecutive poems by Li Bai, Li Yi and Qin Zhaoyu as one unique block: three poets competing on one title). Closed-domain ledgers: 75%-quality 162, {{唐朝作品}} 313, poetry-taxonomy tag {{詩|}} 6 pages (the 唐七律人 tag unique), 19 pages carry no category lines at all (presence or absence both not promoted, V048), spaced from= style 3 pages. KNOWN zero honestly recorded (fifty-eighth instance); body use-ceiling fiftieth instance.'


def build():
    L = []
    A = L.append
    A("""-- V102：秦韜玉《貧女》(work-t300-189) 四层背景（阶段 D 第 83 首·有标校记取首读拆半判例·断链如实第二例）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V101 已执行
--       （work-t300-189 与其 text-work-t300-189-ws 八行（version_code=ws-raw——V018 立此诗走**页面路**：
--       source-ws-t300-189（V018 立·本页）与八行同立；存储八行=页面 <poem> 校记取首读拆半行**逐字全同**
--       断言=选本 json 四段两两相连断言（生成时硬断言）；claim-t300-189-text 之 KNOWN 句读式「蓬門未識綺羅
--       香，……爲他人作嫁衣裳。」在册零重开不碰；source-zizhi-tongjian-events（V015 立——复用乾寧時世面）
--       既有；**source-quantangshi-018 未立——本迁移恰新建一枚**；person-tang-qin-taoyu（V018 挂名 LIKELY
--       ——页面 author 行断言照 V018）；判例在册句（V018 诸首句读式含本诗、V015 本紀馬嵬段、V016/V031/
--       V038 传面名位圈、V041 两面、V047 三面、V065 綠珠怨面、V076 王之渙编者附记面、V081「蓬門」邻引计数面、
--       V087、V089 輪臺城頭面、V090–V101 诸面——只对照不重开）。
--
-- 数据源（可复现）：emit_v102.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/貧女_秦韜玉_.txt（<poem> 四联标点面含 {{另|偏|纖}} 恰一断言·页头 from=全唐詩/卷670 断链声称面·
--   页尾 {{詩|唐七律人}} 诗谱线 6 页闭域恰一·本页类目零行断言）+全唐詩快照卷018（橫吹曲辭·紫騮馬同题锚×4
--   取相连三首恰一块断言——恰新建源之本）+选本 json（第 189 首）+V018 存储面重建（八行=页面取首读拆半逐字
--   全同=json 四段断言）+fetch.log（卷018 在册行断言·**670 零行断言**——断链凭证）+通鑑 75 卷（乾寧「民間
--   訛言時世將變…時至我自為之」面 window 乾寧断言；「時世」恰一·秦韜玉零面断言）+全唐詩负证（壓金線/良媒/
--   嫁衣裳全零·綺羅 15·偏巧/纖巧零面断言）+既有迁移引文域逐句查重——在册零重开、复用源在册前提全部生成时
--   断言。**系年第七十七次判决**：本诗零窗口立年——作者通鑑零面无身历可系——零铸造不变量——不主张本诗作于
--   任何年。
--
-- 做：4 BACKGROUND content/claim/background + 4 组逐字引用（SCENE 页面校记原面；CITY 页头+页尾；WORLD 通鑑
--   乾寧時世面；PERSON vol018 三首相连块）+ 8 background_line（七律八行 **2/2/2/2**：scene→1,2 city→3,4
--   world→5,6 person→7,8，绑 text-work-t300-189-ws 的 8 行）+ **恰一枚新建 source**
--   （source-quantangshi-018）+ 不碰 poetry_text_line。
-- 不做：**不新建其余 source**（audit 断言恰一枚、回滚恰删此枚；ws-t300-189/tongjian-events 绝不删）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「底本不在快照、意象不在史部、人在集部不在史部、校记标了就照标注走」）：
--   * **断链如实**：V018 自引的底本卷670 不在 12-03 快照——底本声称照登、不可再核如实说，不假补不他引；
--   * **校记取首读是重演 V018 的账**，不是我们裁决偏/纖优劣——两读都在标记里照登（{{另|偏|纖}} 原面入引）；
--   * **词面对照不混账**：通鑑「時世將變」是世运语，诗「時世儉梳妝」是妆饰语——引它是给「時世」一词立
--     史面坐标，不是说这首诗写越昌事；
--   * **意象负账**：本诗语汇在史部全零——找不到史事就直说找不到，不硬配；
--   * **「两传零面/通鑑零面」严格限于本地快照**——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第五十八例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V101
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 101，不含 102
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-189-%';             -- 空
--   SELECT id FROM poetry_source WHERE id='source-quantangshi-018';     -- 空（一枚新建）
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-189','source-zizhi-tongjian-events');
--                                                                        -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-189-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-189-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-189';                                  -- 8（2/2/2/2 绑八行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-189-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id='source-quantangshi-018';  -- 恰 1（本迁移新建）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-189'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-189';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-189-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V102_rollback.sql（按 id 全枚举删除；**恰删 source-quantangshi-018 一枚**——本迁移唯一
--   新建；ws-t300-189 系 V018 所立、tongjian-events 系 V015 所立——绝不删；
--   work-t300-189 本体与其 text_line 8 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：恰新建一枚（页面路之作者集部面补立——vol018 乐府源） ----------')
    NEW_SOURCES = [{
        'id': 'source-quantangshi-018',
        'title': '《全唐詩》全唐詩/卷018（维基文库录入本）',
        'author': None,
        'edition': '全唐詩/卷018（维基文库《全唐詩》录入本）',
        'url': 'https://zh.wikisource.org/wiki/全唐詩/卷018',
        'rights_note': '维基文库录入本，公有领域古籍。本行由 emit_v102.py 对 /tmp/src-dl 快照逐字定位。'
                       '此诗正文走页面路（source-ws-t300-189 与八行同立），本卷源承载的不是本诗而是**作者'
                       '面**：秦韜玉页面之外在快照中的唯一面即本卷乐府《橫吹曲辭·紫騮馬》——vol018 同题锚'
                       '×4（断言），本行入引取李白/李益/秦韜玉相连三首恰一块（三手同题相竞）。卷头 {{Text'
                       'quality 无标注照登与否不在断言内。核验状态保持 PENDING。',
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
            background_rows(BG, 'work-t300-189',
                            {'bg-189-scene': 'SCENE', 'bg-189-city': 'CITY',
                             'bg-189-world': 'WORLD', 'bg-189-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 页面校记原面；CITY 页头+页尾；WORLD 乾寧時世面；PERSON vol018 块） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（七律八行 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-189-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(102, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        102, BG, CLAIMS, ['source-quantangshi-018'],
        ['-- V102 精确回滚：只删 V102 插入的行（id 全枚举）。**恰删 source-quantangshi-018 一枚**——',
         '-- 本迁移唯一新建；ws-t300-189 系 V018 所立、tongjian-events 系 V015 所立——绝不删；',
         '-- work-t300-189 本体与其 text_line 8 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V102',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want, *_modehint in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '蓬門未識綺羅香，……爲他人作嫁衣裳。', ['V018']),
        ('本页页源已立(V018 立——复用前提)', 'source-ws-t300-189', None),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None),
        ('作者名面已登(V018/V081 域——拆账对照前提·whole)', '秦韜玉', ['V018', 'V081'], 'whole'),
        ('蓬門面已登(V018/V081 邻引——拆账对照前提·whole)', '蓬門', ['V018', 'V081'], 'whole'),
        ('作嫁句已登(V018 域——拆账对照前提·whole)', '爲他人作嫁衣裳', ['V018'], 'whole'),
        ('有标校记面未入引(判例首引前提)', '{{另|偏|纖}}', []),
        ('通鑑時世面未入引(首引前提)', '民間訛言時世將變', []),
        ('vol018 同题锚未入引(首引前提)', '橫吹曲辭·紫騮馬', []),
        ('本卷源未立前提(本迁移恰新建)', 'source-quantangshi-018', []),
        ('本迁移 content id 未立前提', 'bg-189-scene', [])):
    _mode = _modehint[0] if _modehint else (
        'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt')
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws title 行(域空首引)', '| title    = 貧女'),
        ('ws author 行(域空首引——秦韜玉署名整行既往未入引)', '| author   = 秦韜玉'),
        ('ws times 行(域空首引——本页有 times 与 V100 页无恰对)', '| times = 唐'),
        ('ws from 断链声称行(域空首引——底本声称面)', '| from = 全唐詩/卷670'),
        ('ws 页校记原面针(域空首引——判例第一枚)', '{{另|偏|纖}}'),
        ('ws 诗谱线针唐七律人(域空首引——6 页闭域恰一)', '唐七律人'),
        ('vol018 同题块首锚(域空首引——新源承载)', '== 橫吹曲辭·紫騮馬 ==\n\n李白'),
        ('vol018 秦韜玉块内署名(域空首引——作者面)', '\n\n秦韜玉\n'),
        ('vol018 紫騮馬秦尾句(域空首引)', '任從騎取覓封侯。'),
        ('通鑑 訛言時世將變针(域空首引——复用 tongjian-events 首入引)', '民間訛言時世將變'),
        ('通鑑 天時未至针(域空首引)', '天時未至'),
        ('通鑑 我自為之针(域空首引)', '時至我自為之。')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, join(WS_HDR, WS_TAIL), T_SS, V018Q_BLK]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：页面校记原面入引 + 句读式零重开 + 两读在标记里
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-189-scene' and s == 'source-ws-t300-189')
    if '{{另|偏|纖}}' not in s_ws:
        bad.append('SCENE 页面校记原面未入引文（有标校记判例硬卡）')
    if '蓬門未識綺羅香，……爲他人作嫁衣裳。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引页面四联带校记原面，句读式不重开')
    if '誇纖巧' in s_ws or '誇偏巧' in s_ws:
        bad.append('SCENE 引文出现拆开的单读——两读应同在 {{另|}} 标记原面里（照标注走不拆裁决）')
    # CITY：页头页尾入引 + 断链关键面
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-189-city' and s == 'source-ws-t300-189')
    for tok in ('| title    = 貧女', '| author   = 秦韜玉', '| times = 唐',
                '| from = 全唐詩/卷670', '{{Textquality|75%}}', '{{唐朝作品}}', '{{詩|唐七律人}}'):
        if tok not in c_ws:
            bad.append(f'CITY 页面形制件「{tok[:14]}…」未入引文（页头+页尾硬卡）')
    if '[[Category:' in c_ws:
        bad.append('CITY 引文出现类目行——本页类目零行断言与引文不一致')
    c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-189-city' and s == 'source-ws-t300-189')
    if '不升格' not in c_loc or '断链' not in c_loc:
        bad.append('CITY locator 须含「不升格」+「断链」声明（V048+断链如实）')
    # WORLD：時世面入引 + 只词面对照声明 + 意象硬找零面
    w_tj = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-189-world' and s == 'source-zizhi-tongjian-events')
    if '時世將變' not in w_tj:
        bad.append('WORLD 通鑑時世面未入引文（词面对照硬卡）')
    if '梳妝' in w_tj:
        bad.append('WORLD 把诗句拉进史面——词面对照只立该段纪年断言，引文里不该有诗面句（诗面只在 SCENE 页源引文里）')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-189-world' and s == 'source-zizhi-tongjian-events')
    if '词面对照' not in w_loc or '只立' not in w_loc:
        bad.append('WORLD locator 须含「词面对照」+「只立该段纪年」声明')
    # PERSON：vol018 块入引 + 三手俱在
    p_blk = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-189-person' and s == 'source-quantangshi-018')
    for tok in ('李白', '李益', '秦韜玉', '紫騮馬'):
        if tok not in p_blk:
            bad.append(f'PERSON vol018 块要素「{tok[:6]}」未入引文（三手同题硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-189-person' and s == 'source-quantangshi-018')
    if '恰新建' not in p_loc:
        bad.append('PERSON vol018 locator 须含「恰新建一枚源承载」声明')
    # 判例只引不重开
    check_not_reopen(cited, (
        '蓬門未識綺羅香，……爲他人作嫁衣裳。',   # V018 本诗句读式
        '江雨霏霏江草齊，……依舊煙籠十里堤。',   # V018 037/V101
        '隱隱飛橋隔野煙，……洞在清谿何處邊。',   # V018 053/V100
        '繁華事散逐香塵，……落花猶似墮樓人。',   # V018 079/V099
        '[玄]宗回馬楊妃死，……景陽宮井又何人。',  # V018 041/V098
        '與知章、李適之、汝陽王璡、崔宗之、蘇晉、張旭、焦遂為「酒八仙人」。',  # V041
        '文宗時，詔以白歌詩、裴旻劍舞、張旭草書為「三絕」。',  # V041 诏面
        '此中大有佳處，何必天台',                # V047
        '名動一時',                              # V076 王之渙编者附记面
        '詩六首。',                              # V076 在册域
        '知之作《綠珠怨》詩以寄之，碧玉赴井死。',  # V065
        '丙辰，次馬嵬驛',                        # V015 本紀馬嵬段
        '岧嶤太華俯咸京，……無如此處學長生。',    # V018 153/V097
        '嗟君此別意何如，……暫時分手莫躊躇。',    # V018 240/V096
        '煙籠寒水月籠沙，……隔江猶唱後庭花。',    # V018/V095
        '故園東望路漫漫，……憑君傳語報平安。',    # V018 300
        '崔顥者，登進士第。',                    # V016 传首
        '===泊秦淮===',                          # V095 卷面锚（防撞）
        '===馬嵬坡===',                          # V018 卷面锚在册
        '===金谷園===',                          # V099 卷面锚在册
        '===臺城===',                            # V101 卷面锚在册
        '=== [[桃花谿]] ===',                    # V100 转录占位面
        '輪臺城頭夜吹角，……今見功名勝古人。',    # V089 句读式
        '欲治臺城為府',                          # V101 无源即不登针
        '悰受恩六朝',                            # V101 只登针
        '遣判官韋莊入貢',                        # V101 通鑑面
        '西川掌書記韋莊為建謀',                  # V101 通鑑面
        '上召天台山道士司馬承禎',                # V100 天台面
        '柳泌言於上曰',                          # V100 柳泌面
        '== 張旭 ==',                            # V100 编者小传锚
        '御史大夫杜淹曰',                        # V095
        '杜甫，字子美', '名可久，以字行，越州人。',
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-189-scene': (1, 2), 'bg-189-city': (3, 4),
                           'bg-189-world': (5, 6), 'bg-189-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-189-ws', 8, bad)
    # 恰新建一枚 source（正反断言；复用两枚零删除）
    check_sources(sql, rb, ['source-quantangshi-018'],
                  ('source-ws-t300-189', 'source-zizhi-tongjian-events'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=4)
    check_no_cast(sql, ('work-t300-189',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '取首读拆半',                # SCENE 判例第一枚
        '有标校记',                  # SCENE 谱系回接（正文用词）
        '恰一',                      # SCENE 校记恰一
        '逐字全同',                  # SCENE
        '正文第二引第五十例',        # SCENE
        '断链如实',                  # CITY 第二例
        '不可再核',                  # CITY
        '闭域',                      # CITY 形制
        '不升格',                    # CITY V048
        '全零面',                    # WORLD 意象负账
        'window 乾寧',               # WORLD
        '只立该段纪年',              # WORLD
        '词面对照',                  # WORLD
        '系年第七十七次判决',        # WORLD
        '名在集部而史面全零',        # PERSON 谱系第六制
        '恰新建一枚',                # PERSON 新源
        '×4',                        # PERSON 同题锚拆账
        '三手同题',                  # PERSON
        'KNOWN 零如实记录第五十八例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 102, bad)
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
        print(f'dry-run: sql {len(sql)} B, rollback {len(rb)} B — 引文 4 切片逐字过审且全部进引文；'
              f'**存储即页面取首读拆半面（判例第一枚）**（页面 {{{{另|偏|纖}}}} 恰一断言（ws 全快照恰一）取'
              f'首读（偏）按句末标点拆半=存储八行逐字全同断言·页面四联=json 四段断言·存储两两相连=json 断言——'
              f'V018 遇有标校记取标注首读账在面里可机器重演（V096/V097 标记谱系回接·V099/V101 裸面判例对照面）·'
              f'两读同在标记原面入引断言（拆开单读零入引断言））；**底本断链如实第二例**（页 from=全唐詩/卷670 '
              f'空格样式 3 页闭域断言与 V018 同声称·快照无 vol670+fetch 670 零行断言——V018 自引底本不可再核'
              f'如实登记不假补·V101 vol696 同型之加强例）；**恰新建一枚 source**（source-quantangshi-018——'
              f'vol018 同题锚×4 取李白/李益/秦韜玉相连三首恰一块断言·fetch 卷018 在册行断言——audit 恰一 INSERT/'
              f'回滚恰删此一枚+复用两枚零删除断言）；**意象自足+词面对照**（壓金線/良媒/嫁衣裳 qts/tj/hist 全零'
              f'断言·綺羅 qts15/tj0 拆账·蓬門 qts2/ws 两页拆账 V081 邻引只计数断言——意象不在史部不硬找断言；'
              f'通鑑「時世」恰一面入引 window 乾寧断言·只立该段纪年·史面世运≠诗面时世妆词面对照不混账断言·'
              f'梳妝零入引断言）；**名在集部而史面全零（谱系第六制）**（「秦韜玉」tj0/hist0/qts1/ws1 拆账断言——'
              f'有名无传 V098/有名无史 V100/有史无传 V101 之外第三角：连入史以职亦无·页面外恰一面 vol018 新源'
              f'承载·三手同题相竞块李白/李益/秦韜玉俱在断言）；**形制闭域账**（75% 页 162/唐朝作品 313/{{{{詩| '
              f'6 页闭域·唐七律人恰一/无类目页 19 页闭域断言+本页类目零行入引断言·from 空格样式 3 页闭域断言——'
              f'类目有无皆不升格 V048）；负证机器复查七层（校记恰一+两读 qts 零+意象簇各恰+作者簇 tj0/hist0+vol018 '
              f'锚×4 两端各一+時世恰一+断链 vol670/fetch 零行+卷018 在册行+闭域账 162/6/1/19/3/313 断言，快照'
              f'变动即中止）；前提全库查重硬卡十一件（V018 句读式域 [V018]/复用两源在册/秦韜玉·蓬門域 [V018,'
              f'V081]/作嫁句域 [V018]/校记·時世面·同题锚·新源·bg id 未立）+十二首引句零域断言；SCENE 校记原面'
              f'入引+句读式零入引断言+拆开单读零入引断言；CITY 七形制件入引+类目行零入引断言+不升格/断链声明入 '
              f'locator；WORLD 時世面入引+梳妝零入引断言+词面对照/只立声明入 locator；PERSON 四要素入引+恰新建'
              f'声明入 locator；判例只引不重开断言（含 V018 句读式诸首/V015/V016/V041 两面/V047/V065/V076/V087/'
              f'V089 輪臺/V090–V101 诸面+V095/V099/V100/V101 卷面锚在册在内）；七律八行 **2/2/2/2** 形制断言'
              f'（V096 八行先例）；零 KNOWN 反向断言；**恰一枚新建 source 正反断言（INSERT 恰一/回滚恰删此一枚）'
              f'+复用两枚零删除断言**；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
