#!/usr/bin/env python3
"""阶段 D 第 82 首：生成 V101——韋莊《臺城》(work-t300-037, V018 已立·卷面路) 四层背景。

**页注自证异题面（判例第一枚）**：V018 走卷面路（source-quantangshi-697 锚点「===臺城===」与四行同立），
选本页却是《金陵圖》**二首并页**（{{*|二首}} ws 恰一断言）——页注自己写案「誰為傷心畫不成」见《浣花集》、
「江雨霏霏江草齊」见《才調集》**惟題作《臺城》**（恰一断言）：异题账由页面编者注自证，不由我们推断。
页面诗二另出「依舊煙籠十里**隄**」裸面变体（隄 ws 恰一/qts 零、堤 qts 恰一/ws 零断言）——存储=vol697 卷面
逐字全同断言，页面是第二读**照登不裁决**（V099 判例第二例）。恰新建一枚 source-ws-t300-037（页面路补立
——V100 的镜像：V100 卷面路补页面？不，V100 页面路补卷面；本页路补页面路之页源）。

**史面在而传面零（人物面谱系第五制）**：韋莊新旧唐書**两传零面**断言（hist「韋莊」零）而通鑑**恰两面**入引
（天復判官入貢/天祐掌書記為建謀）——V098 有名无传/V100 有名无史之外的第三向。KNOWN 零如实记录第五十七例。

用法: python3 -I emit_v101.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '金陵圖.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V697 = SNAP.qts['vol697.txt']
Q05 = SNAP.hist['qss-卷05.txt']
X190 = SNAP.hist['xts-卷190.txt']
TJ264 = SNAP.tj['tj-264.txt']
TJ265 = SNAP.tj['tj-265.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM2 = slice_between(WS, '<poem>江雨霏霏', '</poem></onlyinclude>',
                         'ws 选本页金陵圖二首之诗二面（裸面无标点·末句「十里隄」——页面第二读面）')
WS_HDR = slice_between(WS, '{{header', '}}{{唐詩三百首}}',
                       'ws 页头（title 金陵圖{{*|二首}}/times 唐/author 韋莊/from·from2·from3 三集源账/'
                       'notes 案面自证异题「惟題作《臺城》」——判例面）')
WS_TAIL = slice_between(WS, '{{唐朝作品}}', '[[Category:懷古詩]]',
                        'ws 页尾（{{唐朝作品}}+类目三行块含懷古詩 10 页闭域——整理者动作不升格）')
V697_POEM = slice_between(V697, '===臺城===', '依舊煙籠十里堤。',
                          'vol697 卷面四句标点面（与存储四行去行逐字全同断言在生成段——V018 立源复用）')
V697_HDR = slice_between(V697, '{{header|title=[[../]]', 'edition=yes}}',
                         'vol697 卷头（四庫薈要册账+noauthor=韋莊+edition=yes——卷面路底本账）')
V697_SEC = slice_between(V697, '==韋莊（三）==', '===上元縣',
                         'vol697 韋莊三分卷面（「（三）」编者编次——vol696 不在快照断链如实只登断言）')
Q5_TC = slice_between(Q05, '{{YL|太清三年}}臺城陷', '所謂還家尚黑頭也',
                      '仇注 qss-卷05 臺城陷注面（江總傳事——注家隶事·复用 source-dushi-xiangzhu-05）')
X190_TC = slice_between(X190, '欲治臺城為府', '僭王者。',
                        'xts-卷190 「欲治臺城為府」面（臺城作为唐末实物——域空但无源即不引断言在生成段）')
T_ZW1 = slice_between(TJ264, '王建出兵攻秦、隴', '亦修好於朱全忠。',
                      '通鑑 tj-264 天復韋莊判官入貢面（window 天復断言——复用 tongjian-events）')
T_ZW2 = slice_between(TJ265, '西川掌書記韋莊為建謀', '皆不報。',
                      '通鑑 tj-265 天祐韋莊掌書記為建謀面（window 天祐断言——复用 tongjian-events）')

# ---------- V018 存储面重建（存储四行=vol697 卷面去行逐字全同=json 两联——卷面路） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-037-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 4:
    raise SystemExit('V018 t300-037 存储面不是四行——存储面账须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[36]
if _sel['title'] != '臺城' or _sel['author'] != '韋莊':
    raise SystemExit('选本 37 题面/作者面变了——题面账须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 4, 2)] != _sel['paragraphs']:
    raise SystemExit('存储拆两联 != 选本 json 两联——存储面即选本 json 面断言失效')
_v697_poem = re.search(r'===臺城===\n<poem>\n(.*?)</poem>', V697, re.S).group(1).rstrip('\n')
if _v697_poem.count('\n') != 1 or ''.join(_stored) != _v697_poem.replace('\n', ''):
    raise SystemExit('存储面不再与 vol697 卷面去行逐字全同——存储即卷面断言失效（卷面路）')
if WS.count('{{另|') != 0:
    raise SystemExit(f'本页出现 {{{{另|}}}}（{WS.count("{{另|")}）——零校记断言须重估')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
_allws = ''.join(SNAP.ws.values())
# ① 两读拆账：页面「隄」ws 恰一/qts 零；卷面/存储「堤」qts 恰一/ws 零
if _allws.count('十里隄') != 1 or _allq.count('十里隄') != 0 \
        or _allq.count('十里堤') != 1 or _allws.count('十里堤') != 0:
    raise SystemExit('十里隄/十里堤 两读账变了——照登不裁决断言须重估')
_page_join = ''.join(l.rstrip() for l in
                     re.search(r'<poem>江雨霏霏.*?</poem>', WS, re.S).group(0)[6:-7].splitlines())
if _page_join != ''.join(_stored).replace('，', '').replace('。', '').replace('堤', '隄'):
    raise SystemExit('页面诗二去行连读不再=存储去标点连读改隄——页面第二读断言失效')
# ② 页注自证异题面恰一 + 二首标恰一
_note = '案「誰為傷心畫不成」一首見于《浣花集》，「江雨霏霏江草齊」一首見于《才調集》，惟題作《臺城》，' \
        '《唐人萬首絶句選》則同錄兩首'
if WS.count(_note) != 1 or _allws.count('惟題作《臺城》') != 1:
    raise SystemExit('页注自证异题面变了——判例第一枚断言须重估')
if _allws.count('{{*|二首}}') != 1 or WS.count('{{*|二首}}') != 1 or _allq.count('{{*|二首}}') != 0:
    raise SystemExit('{{*|二首}} 并页标计数变了——二首并页断言须重估')
# ③ 036 存储面（誰謂）仍在 V018——本迁移不引只拆账
_r36 = re.findall(r"SELECT 'text-work-t300-036-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_r36) != 4 or _r36[0][1] != '誰謂傷心畫不成，':
    raise SystemExit('V018 036 存储面（誰謂）变了——pair 拆账须重估')
# ④ 韋莊面簇：两传零面/通鑑恰两面/集部六处/编次锚各一
if _hist.count('韋莊') != 0 or _alltj.count('韋莊') != 2 or _allq.count('韋莊') != 6 \
        or _allws.count('韋莊') != 3:
    raise SystemExit('「韋莊」面簇分布变了——史面在而传面零断言须重估')
if TJ264.count('遣判官韋莊入貢') != 1 or TJ265.count('西川掌書記韋莊為建謀') != 1:
    raise SystemExit('通鑑韋莊两面针变了——两面入引断言须重估')
if V697.count('==韋莊（三）==') != 1 or SNAP.qts['vol695.txt'].count('==韋莊（一）==') != 1:
    raise SystemExit('韋莊分卷编次锚变了——编次只登断言须重估')
if 'vol696.txt' in SNAP.qts:
    raise SystemExit('vol696 回补——断链如实断言须重估')
# ⑤ 臺城簇：卷面题锚恰一/xts 实物面恰一/仇注陷面恰一/六朝 tj 恰一无关
if _allq.count('===臺城===') != 1 or X190.count('欲治臺城為府') != 1 \
        or Q05.count('{{YL|太清三年}}臺城陷') != 1:
    raise SystemExit('臺城簇各针变了——三面对照账须重估')
if _alltj.count('六朝') != 1 or _alltj.count('悰受恩六朝') != 1:
    raise SystemExit('六朝面簇变了——无关面只登拆账须重估')
# ⑥ fetch 在册凭证
if SNAP.fetch.count('全唐詩/卷697') != 1 or SNAP.fetch.count('全唐詩/卷695') != 1:
    raise SystemExit('fetch.log 卷695/697 在册行变了——底本凭证断言失效')
# ⑦ ws 形制闭域
_n50 = sum(1 for t in SNAP.ws.values() if '{{Textquality|50%}}' in t)
_nfrom2 = sum(1 for t in SNAP.ws.values() if '\n| from2 ' in t)
_ntimes = sum(1 for t in SNAP.ws.values() if '\n| times' in t)
_nhuaigu = sum(1 for t in SNAP.ws.values() if '[[Category:懷古詩]]' in t)
if _n50 != 92 or _nfrom2 != 31 or _ntimes != 111 or _nhuaigu != 10:
    raise SystemExit(f'ws 形制闭域账变了（50% 页 {_n50}/from2 页 {_nfrom2}/times 页 {_ntimes}/'
                     f'懷古詩类目页 {_nhuaigu}）')

# ---------- 通鉴窗口断言 ----------
window(TJ264, T_ZW1, '天復')
window(TJ265, T_ZW2, '天祐')

# ---------- 四层背景正文 ----------
BG = {
    'bg-037-scene': (
        '**三面账+页面第二读照登（V099 判例第二例）**：存储四行=vol697 卷面标点面**去行逐字全同**断言='
        '选本 json 两联断言——存储面即卷面（V018 卷面路：source-quantangshi-697 与四行同立·锚点「===臺城===」'
        '恰一断言）；选本页面是《金陵圖》**二首并页**面，其诗二「依舊煙籠十里**隄**」出裸面变体（隄 ws 恰一/'
        'qts 零、堤 qts 恰一/ws 零断言；页面去行连读=存储去标点连读改隄断言）——页面 {{另|}} **零枚**断言，'
        '两读**照登不裁决**（存储从卷面，页面自成一读——079 判例第二例）。**正文第二引第四十九例**：V018 '
        '句读式「江雨霏霏江草齊，……依舊煙籠十里堤。」一引在先零重开硬断言；036《金陵圖》存储「誰謂」与本'
        '页面诗一「誰為」pair 异读只拆账断言——036 本迁移不引（其 BG 未立）。',
    ),
    'bg-037-city': (
        '**恰新建一枚 source（页面路补立——V100 镜像）**：source-ws-t300-037——V018 立 037 走**卷面路**'
        '（697 卷源在册断言），页面路无源——本迁移补立页源承载：页头 title「金陵圖{{*|二首}}」（并页标 ws '
        '恰一·qts 零断言）+times 唐（111 页闭域）+author 韋莊+**from·from2·from3 三集源账**（唐人萬首絶句'
        '選/才調集/浣花集——域空首引断言）+notes **自证异题面**「案…見于《才調集》，惟題作《臺城》…則同錄'
        '兩首」恰一断言（判例第一枚：异题账由页面编者注自证，不由我们推断）；vol697 卷头四庫薈要册账+'
        'noauthor=韋莊+edition=yes 入引（卷面路底本账）。**形制闭域账**：50% 页 92/from2 页 31/懷古詩类目 '
        '10 页闭域断言（类目即类目·整理者动作不升格 V048）；本页 {{另|}} 零面断言。',
    ),
    'bg-037-world': (
        '**臺城三面对照（咏史诗的 WORLD）**：①史书实物面——xts-卷190「欲治臺城為府…僭王者」（唐末臺城犹'
        '存而僭拟——**域空但无源即不引**断言：xts-190 不在 source-xintangshu-wenyi 201–203 覆盖内，只登）；'
        '②注家用事面——仇注 qss-卷05「{{YL|太清三年}}臺城陷…所謂還家尚黑頭也」（梁臺城陷事注江總——复用 '
        'source-dushi-xiangzhu-05 断言·注家隶事非本诗用事断言）；③「六朝」语面——通鑑「六朝」恰一（「悰受'
        '恩六朝」无关面只登拆账断言；六朝 qts4 皆集部咏史面拆账）。三面对本诗**只立各面自身**：不主张詩旨'
        '即咏某事。系年第七十六次判决：本诗零通鑑窗口立年——韋莊身历两案可系天復/天祐而本诗无可系——'
        '**零铸造不变量**。',
    ),
    'bg-037-person': (
        '**史面在而传面零（人物面谱系第五制）**：鄭畋有名无传（V098）/杜牧传在有源新立（V099）/張旭有名'
        '无史（V100）/韋莊**两传零面断言**（新旧唐書 hist「韋莊」全零——无传）而**通鑑恰两面入引**：天復'
        '「王建出兵攻秦、隴…遣判官韋莊入貢，亦修好於朱全忠」（window 天復断言）……天祐「西川掌書記韋莊為'
        '建謀…凡上二十表，皆不報」（window 天祐断言）——韦庄之在史，以判官/书记之职入通鑑，不以传入两唐'
        '書——与 V100 張旭（通鑑零面而有附传）恰成对偶断言。编次旁账：vol695「==韋莊（一）==」/vol697'
        '「==韋莊（三）==」编次锚各一断言——**vol696 不在快照断链如实只登**断言（「（二）」缺面不假补）。'
        '「韋莊」tj2/hist0/qts6/ws3 拆账断言。V018 署名 claim 挂 LIKELY 零重开断言。KNOWN 零如实记录第'
        '五十七例（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-037-scene': (1,), 'bg-037-city': (2,),
            'bg-037-world': (3,), 'bg-037-person': (4,)}
BG_AUDIENCE = {'bg-037-scene': 'PRIMARY', 'bg-037-city': 'JUNIOR',
               'bg-037-world': 'SENIOR', 'bg-037-person': 'JUNIOR'}
BG_TITLES = {
    'bg-037-scene': '眼前：四句与页面另一读的「隄」',
    'bg-037-city': '这座城：二首并页与页注自证异题',
    'bg-037-world': '这个天下：臺城的三张脸',
    'bg-037-person': '这个人：入通鑑而不入两唐书',
}
CLAIMS = {
    'claim-bg-037-scene': ('FACT', 'LIKELY',
        '三面账+页面第二读照登（V099 判例第二例）：存储四行=vol697 卷面去行逐字全同断言=json 两联断言'
        '（V018 卷面路 697 源复用·锚恰一断言）；页面诗二「十里隄」裸面变体（隄 ws 恰一/qts 零·堤 qts 恰一/'
        'ws 零断言）·{{另|}} 零枚断言·两读照登不裁决；正文第二引第四十九例零重开；036 誰謂/页面誰為 pair '
        '只拆账不引断言'),
    'claim-bg-037-city': ('FACT', 'LIKELY',
        '恰新建一枚 source（页面路补立）：source-ws-t300-037——承载 title {{*|二首}} 并页标（ws 恰一/qts 零'
        '断言）+三集源账 from/from2/from3（域空首引断言）+notes 自证异题面「惟題作《臺城》」恰一断言（判例'
        '第一枚）；vol697 卷头四庫薈要册账入引断言；50% 页 92/from2 页 31/times 页 111/懷古詩类目 10 页闭域'
        '断言（不升格 V048）'),
    'claim-bg-037-world': ('FACT', 'LIKELY',
        '臺城三面对照：xts-190 实物面域空无源即不引只登断言（190 不在 wenyi 覆盖内）；仇注臺城陷面复用 '
        'xiangzhu-05 断言（注家隶事非本诗用事断言）；六朝 tj 恰一悰面无关只登拆账断言；各面只立自身不主张'
        '诗旨；系年第七十六次判决（零窗口立年——零铸造不变量）'),
    'claim-bg-037-person': ('FACT', 'LIKELY',
        '史面在而传面零（谱系第五制）：hist 韋莊全零断言（两传无传）；通鑑恰两面入引（天復判官入貢 window '
        '天復+天祐掌書記為建謀 window 天祐断言）——与 V100 張旭恰成对偶断言；vol695/697 编次锚各一+vol696 '
        '缺卷断链如实只登断言；韋莊 tj2/hist0/qts6/ws3 拆账；V018 署名 LIKELY 零重开；KNOWN 零如实记录第'
        '五十七例'),
}
CITATIONS = [
    ('claim-bg-037-scene', 'source-ws-t300-037',
     '选本页诗二面（金陵圖二首之第二首·裸面无标点·末句「十里隄」——**页面第二读面恰一断言**；本源本迁移'
     '恰新建）',
     WS_POEM2),
    ('claim-bg-037-scene', 'source-quantangshi-697',
     'vol697 卷面四句标点面（与存储四行去行逐字全同断言在生成段——存储即卷面；V018 立此诗走卷面路——复用'
     '零新建；句读式在册零重开不碰）',
     V697_POEM),
    ('claim-bg-037-city', 'source-ws-t300-037',
     '页头（title 金陵圖{{*|二首}} 并页标/times 唐/author 韋莊/from·from2·from3 三集源账域空首引/notes '
     '自证异题「惟題作《臺城》」判例面）+页尾（{{唐朝作品}}+懷古詩类目 10 页闭域——**不升格** V048）',
     join(WS_HDR, WS_TAIL)),
    ('claim-bg-037-city', 'source-quantangshi-697',
     'vol697 卷头（四庫薈要册账+noauthor=韋莊+edition=yes——卷面路底本账；韋莊三分卷编次锚「==韋莊（三）==」'
     '恰一断言在生成段——「（二）」vol696 不在快照断链如实只登）',
     join(V697_HDR, V697_SEC)),
    ('claim-bg-037-world', 'source-dushi-xiangzhu-05',
     '仇注 qss-卷05 臺城陷注面（{{YL|太清三年}}臺城陷——梁亡实物账之注家侧；**注家隶事非本诗用事断言**；'
     'xts-190「欲治臺城為府」面域空**无源即不引**只登断言在生成段；本源 V025 已立——复用零新建）',
     Q5_TC),
    ('claim-bg-037-person', 'source-zizhi-tongjian-events',
     '通鑑韋莊两面：天復判官入貢面（window 天復断言）……天祐掌書記為建謀面（window 天祐断言）——两案只立'
     '该段纪年断言；**韦庄入史以职不以传**（hist 两传零面断言在生成段——与 V100 張旭对偶）；本源 V015 已立'
     '——复用零新建',
     join(T_ZW1, T_ZW2)),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 82 首·七绝四行 **1/1/1/1**——V088/V095/V098/V099/V100 同形制谱系）；'
                 '史实句均有逐字引证；**三面账+页面第二读照登（V099 判例第二例）**：存储四行=vol697 卷面标点'
                 '面去行逐字全同断言=json 两联断言（V018 卷面路 source-quantangshi-697 复用·锚「===臺城===」'
                 '恰一断言）；页面《金陵圖》**二首并页**（{{*|二首}} ws 恰一·qts 零断言）其诗二末句「依舊煙籠'
                 '十里**隄**」裸面变体（隄 ws 恰一/qts 零·堤 qts 恰一/ws 零断言·页面 {{另|}} 零枚断言）——两读'
                 '照登不裁决；036 誰謂/页面誰為 pair 只拆账不引断言；**恰新建一枚 source**（source-ws-t300-037'
                 '——V018 走卷面路页面路无源——补立承载 title 并页标+三集源账 from/from2/from3 域空首引+notes '
                 '**自证异题面**「案…見于《才調集》惟題作《臺城》」恰一断言（判例第一枚：异题账由页注自证）'
                 '+vol697 卷头四庫薈要册账；50% 页 92/from2 页 31/times 页 111/懷古詩类目 10 页闭域断言——'
                 '整理者动作不升格 V048）；**臺城三面对照**（xts-190 实物面域空无源即不引只登断言·仇注臺城陷'
                 '面复用 xiangzhu-05 注家隶事非本诗用事断言·六朝 tj 恰一悰面无关只登拆账——各面只立自身不'
                 '主张诗旨）；**系年第七十六次判决**（本诗零窗口立年——身历两案系天復/天祐而本诗无可系——'
                 '零铸造不变量）；**史面在而传面零（谱系第五制）**（hist 韋莊全零断言·通鑑恰两面入引 window '
                 '天復/天祐各断言——入史以职不以传·与 V100 張旭有名无史恰成对偶；vol695「（一）」/vol697'
                 '「（三）」编次锚各一·vol696 缺卷断链如实只登断言；韋莊 tj2/hist0/qts6/ws3 拆账）；正文第二'
                 '引第四十九例零重开；KNOWN 零如实记录第五十七例（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'Wei Zhuang\'s "Terrace City" (work-t300-037) background layers (stage-D poem 82; seven-character quatrain, four lines, bgline mapping 1/1/1/1 — lineage with V088/V095/V098/V099/V100). Dating verdict seventy-sixth: zero windows — the poet\'s two Tongjian episodes are datable (Tianfu/Tianyou) but this poem itself is not — zero minting. THE PAGE NOTE SELF-ATTESTES THE TITLE VARIANT (first precedent): V018 took the volume route (source-quantangshi-697, anchor 臺城, byte-identical to stored lines — re-asserted); the anthology page is a two-poem page titled 金陵圖 (marker unique in ws, zero in quantangshi) whose editor note itself records that the second poem appears in the Caiji collection under the title Terrace-City — the variant is attested by the page, not inferred by us. Page poem-two ends with an unmarked variant of the dike character (堤 volume/stored vs 隄 page — each exactly once, zero collation markers — registered without ruling; second instance of V099\'s precedent). Exactly one new source: source-ws-t300-037 (the page-route complement — V100\'s mirror), carrying the title line, three anthology-source lines (Wanshou jueju xuan / Caiji / Huanhua ji — first-time domain-empty quotes), the self-attesting note, and vol697\'s Siku header ledger. Closed-domain ledgers: 50%-quality 92 pages, from2 31, times 111, Huaigu category 10 (curator actions not promoted, V048). WORLD = three faces of the terrace: a New-Tang-Book physical face (juan 190 outside the wenyi source scope — domain empty but not quotable without a source, registered only), the Chou commentary\'s 552 fall-of-the-terrace note (reused xiangzhu-05 — commentator register, not this poem\'s allusion), and the single unrelated Tongjian Six-Dynasties phrase. PERSON = history-faces-without-biography (lineage\'s fifth regime): zero biography in both Tang histories (asserted) yet exactly two Tongjian faces quoted with year-window assertions (as Wang Jian\'s tribute judge, Tianfu; as his secretary pleading with his superior, Tianyou) — Wei Zhuang enters history by office, not by biography, the exact complement of Zhang Xu in V100 (Tongjian-zero but biographies exist); the anthology\'s (1)/(3) volume-division anchors with vol696 absent from the snapshot recorded as a broken chain. KNOWN zero honestly recorded (fifty-seventh instance); body use-ceiling forty-ninth instance.'


def build():
    L = []
    A = L.append
    A("""-- V101：韋莊《臺城》(work-t300-037) 四层背景（阶段 D 第 82 首·页注自证异题判例·恰新建一枚 source）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V100 已执行
--       （work-t300-037 与其 text-work-t300-037-ws 四行（version_code=vol-raw——V018 立此诗走**卷面路**：
--       source-quantangshi-697（V018 立·锚点「===臺城===」）与四行同立；存储四行与 vol697 卷面**去行逐字
--       全同**断言=选本 json 两联断言（生成时硬断言）；claim-t300-037-text 之 KNOWN 句读式「江雨霏霏江草
--       齊，……依舊煙籠十里堤。」在册零重开不碰；source-dushi-xiangzhu-05（V025 立——复用臺城陷注面）、
--       source-zizhi-tongjian-events（V015 立——复用韋莊两面）既有；
--       **source-ws-t300-037 未立——本迁移恰新建一枚**（页面路补立——V100 的镜像）；
--       person-tang-wei-zhuang（V018 挂名 LIKELY）；判例在册句（V018 诸首句读式含本诗与 036《金陵圖》、
--       V015 本紀馬嵬段、V024 西川不救面、V029 宋之問诸面、V031/V038 名位圈两面、V033 辨面、V041 两面、
--       V047 三面、V065 綠珠怨面、V076 王之渙编者附记面、V087、V089 輪臺城頭面、V090–V100 诸面——只对照
--       不重开）。
--
-- 数据源（可复现）：emit_v101.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/金陵圖.txt（**二首并页**面：{{*|二首}} ws 恰一断言·notes 案面自证异题「惟題作《臺城》」恰一
--   断言·from/from2/from3 三集源账·诗二末句「十里隄」裸面变体·{{另|}} 零枚·类目三行块含懷古詩）+
--   全唐詩快照卷697（===臺城=== 卷面标点面恰一与存储去行全同断言·卷头四庫薈要册账·==韋莊（三）== 编次锚；
--   **vol696 不在快照**断链如实断言）+卷695（==韋莊（一）== 只登）+V018 存储面重建（四行=卷面去行全同=
--   json 两联断言；036 存储誰謂面拆账）+fetch.log（695/697 在册行只断言不入引）+通鑑 75 卷（**天復韋莊
--   判官入貢面** window 天復断言；**天祐掌書記為建謀面** window 天祐断言；六朝恰一悰面只登）+史部 14 文件
--   （xts-卷190「欲治臺城為府」域空无源即不引只登；qss-卷05 臺城陷注面复用 xiangzhu-05；「韋莊」hist 全零
--   断言）+全唐詩负证（十里隄 qts 零·十里堤 qts 恰一/ws 零·{{*|二首}} qts 零）+既有迁移引文域逐句查重——
--   在册零重开、复用源在册前提全部生成时断言。**系年第七十六次判决**：本诗零窗口立年——身历两案可系天復/
--   天祐而本诗无可系——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 6 组逐字引用（SCENE 两源：页面第二读面+卷面存储面；CITY 两源：
--   页面形制+卷头册账；WORLD 一源：仇注臺城陷注面；PERSON 一源：通鑑韋莊两面）+ 4 background_line
--   （七绝四行 **1/1/1/1**：scene→1 city→2 world→3 person→4，绑 text-work-t300-037-ws 的 4 行）
--   + **恰一枚新建 source**（source-ws-t300-037）+ 不碰 poetry_text_line。
-- 不做：**不新建其余 source**（audit 断言恰一枚、回滚恰删此枚；quantangshi-697/xiangzhu-05/tongjian-events
--   绝不删）；**不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「页面自证异题、两读并立不裁决、史以职不以传、缺卷如实断链」）：
--   * **异题由页注自证**：「惟題作《臺城》」是页面编者注原话——我们不考《才調集》，只登页注；
--   * **两读不裁决**：存储从卷面（堤），页面另成一读（隄）——各恰一断言在先，取舍得罪其一，故只照登；
--   * **三面对照不主张诗旨**：臺城的史书实物面/注家用事面/「六朝」语面都只立自身——说这首诗「咏」哪一件
--     都是铸造；
--   * **xts-190 域空而无源即不引**：不在 wenyi 201–203 覆盖内——只拆账不引文（引文跟着源走）；
--   * **vol696 断链如实**：快照缺卷，「（二）」面缺则缺——不假补不他引；
--   * **「韋莊 hist 全零/两传无传」严格限于本地快照**——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第五十七例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V100
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 100，不含 101
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-037-%';             -- 空
--   SELECT id FROM poetry_source WHERE id='source-ws-t300-037';         -- 空（一枚新建）
--   SELECT id FROM poetry_source WHERE id IN ('source-quantangshi-697','source-dushi-xiangzhu-05',
--          'source-zizhi-tongjian-events');                             -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-037-ws';  -- 恰 4
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-037-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-037';                                  -- 4（1/1/1/1 绑四行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-037-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id='source-ws-t300-037';   -- 恰 1（本迁移新建）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-037'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-037';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-037-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V101_rollback.sql（按 id 全枚举删除；**恰删 source-ws-t300-037 一枚**——本迁移唯一
--   新建；quantangshi-697 系 V018 所立、xiangzhu-05 系 V025 所立、tongjian-events 系 V015 所立——绝不删；
--   work-t300-037 本体与其 text_line 4 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：恰新建一枚（卷面路之页面源补立——V100 的镜像） ----------')
    NEW_SOURCES = [{
        'id': 'source-ws-t300-037',
        'title': '维基文库《唐詩三百首》页面：金陵圖',
        'author': None,
        'edition': '全唐詩',
        'url': 'https://zh.wikisource.org/wiki/' + PAGE,
        'rights_note': '维基文库录入本，公有领域古籍。本行由 emit_v101.py 对 /tmp/src-dl 快照逐字定位。'
                       '此诗 V018 立正文走的是《全唐詩》卷697 **卷面路**（source-quantangshi-697 与四行同立，'
                       'version_code vol-raw，锚点「===臺城===」）——本源承载的是**页面账**不是正文：本页是'
                       '《金陵圖》二首并页面（{{*|二首}} ws 恰一断言），其诗二即本诗，末句作「依舊煙籠十里'
                       '**隄**」——与卷面/存储「堤」成裸面异读（页面 {{另|}} 零枚——两读照登不裁决·V099 判例'
                       '第二例）；页注自证异题「案…見于《才調集》，惟題作《臺城》」恰一断言（判例第一枚）。'
                       '页头 from/from2/from3 三集源账+{{Textquality|50%}} 标注照登。核验状态保持 PENDING。',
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
            background_rows(BG, 'work-t300-037',
                            {'bg-037-scene': 'SCENE', 'bg-037-city': 'CITY',
                             'bg-037-world': 'WORLD', 'bg-037-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 两源；CITY 两源；WORLD 仇注面；PERSON 通鑑两面） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（七绝四行 1/1/1/1：scene→1 city→2 world→3 person→4） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-037-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(101, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        101, BG, CLAIMS, ['source-ws-t300-037'],
        ['-- V101 精确回滚：只删 V101 插入的行（id 全枚举）。**恰删 source-ws-t300-037 一枚**——',
         '-- 本迁移唯一新建；quantangshi-697 系 V018 所立、xiangzhu-05 系 V025 所立、',
         '-- tongjian-events 系 V015 所立——绝不删；',
         '-- work-t300-037 本体与其 text_line 4 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V101',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want, *_modehint in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '江雨霏霏江草齊，……依舊煙籠十里堤。', ['V018']),
        ('036 正文在册句(pair 拆账——零重开前提)', '誰謂傷心畫不成，……老木寒雲滿故城。', ['V018']),
        ('697 卷源已立(V018 立——复用前提)', 'source-quantangshi-697', None),
        ('仇注卷05 源已立(V025 立——复用前提)', 'source-dushi-xiangzhu-05', None),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None),
        ('金陵圖题面已登(V018 域——拆账对照前提·whole：题面在 work/text_version 行不在 excerpt)', '金陵圖', ['V018'], 'whole'),
        ('臺城柳句已登(V018 域——拆账对照前提·whole：四句在 text_line 行不在 excerpt)', '臺城柳', ['V018'], 'whole'),
        ('页注异题面未入引(判例首引前提)', '惟題作《臺城》', []),
        ('页面隄读未入引(裸面变体首引前提)', '十里隄', []),
        ('并页标未入引(首引前提)', '{{*|二首}}', []),
        ('三集源账未入引(首引前提)', '才調集', []),
        ('xts 臺城实物面未入引(无源即不引前提)', '欲治臺城為府', []),
        ('通鑑韋莊面未入引(首引前提)', '遣判官韋莊', []),
        ('通鑑韋莊书记面未入引(首引前提)', '西川掌書記', []),
        ('仇注臺城陷面未入引(复用源首入引前提)', '臺城陷', []),
        ('本页源未立前提(本迁移恰新建)', 'source-ws-t300-037', []),
        ('本迁移 content id 未立前提', 'bg-037-scene', [])):
    _mode = _modehint[0] if _modehint else (
        'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt')
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws 页头 title 并页标(域空首引——判例面)', '| title    = 金陵圖{{*|二首}}'),
        ('ws 页 times 行(域空首引——本页有 times 与 V100 页无恰对)', '| times   = 唐'),
        ('ws 页 author 行(域空首引——韋莊署名整行既往未入引)', '| author   = 韋莊'),
        ('ws 页 from 万首绝句选针(域空首引——三集源账)', '唐人萬首絶句選 (四庫全書本)/卷7'),
        ('ws 页 from2 才调集针(域空首引——三集源账)', '才調集 (四庫全書本)/卷03'),
        ('ws 页 from3 浣花集针(域空首引——三集源账)', '浣花集 (四部叢刊本)/卷4'),
        ('ws 页注自证异题针(域空首引——判例第一枚)', '惟題作《臺城》'),
        ('ws 页注浣花集见针(域空首引)', '一首見于《浣花集》'),
        ('ws 页诗二针十里隄(域空首引——裸面变体)', '依舊煙籠十里隄'),
        ('ws 页尾 {{唐朝作品}}(域空首引)', '{{唐朝作品}}'),
        ('vol697 台城卷面锚(域 [V018]——见 must_be 上)', '===臺城==='),
        ('vol697 四庫薈要册账针(域空首引)', '欽定四庫全書薈要卷一萬八千一百二'),
        ('vol697 noauthor 韋莊针(域空首引)', 'noauthor =韋莊'),
        ('vol697 edition=yes 针(域空首引)', 'edition=yes'),
        ('vol697 韋莊三分卷锚(域空首引——编次只登)', '==韋莊（三）=='),
        ('vol697 上元縣锚(域空首引)', '===上元縣'),
        ('仇注 太清三年年签针(域空首引——复用 xiangzhu-05 首入引)', '{{YL|太清三年}}臺城陷'),
        ('通鑑 判官入貢针(域空首引)', '遣判官韋莊入貢'),
        ('通鑑 修好朱全忠针(域空首引)', '亦修好於朱全忠。'),
        ('通鑑 掌書記為建謀针(域空首引)', '西川掌書記韋莊為建謀'),
        ('通鑑 二十表皆不報针(域空首引)', '皆不報。')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM2, WS_HDR, WS_TAIL, V697_POEM, join(V697_HDR, V697_SEC), Q5_TC,
              join(T_ZW1, T_ZW2)]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：页面第二读面 + 卷面存储面 + 句读式零重开 + 036 拆账
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-037-scene' and s == 'source-ws-t300-037')
    s_v697 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-037-scene' and s == 'source-quantangshi-697')
    if '十里隄' not in s_ws:
        bad.append('SCENE 页面引文缺「十里隄」——裸面变体判例硬卡')
    if '十里堤' not in s_v697:
        bad.append('SCENE 卷面引文缺「十里堤」——存储即卷面判例硬卡')
    if '江雨霏霏江草齊，' in s_ws:
        bad.append('SCENE 页面引文出现标点——页面裸面断言与引文不一致')
    if '江雨霏霏江草齊，……依舊煙籠十里堤。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样两面，句读式不重开')
    if '誰謂傷心' in cited or '畫人心逐世人情' in cited:
        bad.append('SCENE 引了 036 面——pair 只拆账不引断言与引文不一致')
    # CITY：页头/页尾/卷头入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-037-city' and s == 'source-ws-t300-037')
    for tok in ('| title    = 金陵圖{{*|二首}}', '| author   = 韋莊', '惟題作《臺城》',
                '才調集 (四庫全書本)/卷03', '唐人萬首絶句選 (四庫全書本)/卷7',
                '浣花集 (四部叢刊本)/卷4', '{{唐朝作品}}', '[[Category:懷古詩]]'):
        if tok not in c_ws:
            bad.append(f'CITY 页面形制件「{tok[:14]}…」未入引文（页头+页尾硬卡）')
    c_697 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-037-city' and s == 'source-quantangshi-697')
    for tok in ('欽定四庫全書薈要', 'noauthor =韋莊', 'edition=yes', '==韋莊（三）=='):
        if tok not in c_697:
            bad.append(f'CITY 卷头册账件「{tok[:12]}…」未入引文（卷面路底本账硬卡）')
    c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-037-city' and s == 'source-ws-t300-037')
    if '不升格' not in c_loc:
        bad.append('CITY 页面 locator 须含「不升格」声明（V048）')
    # WORLD：仇注面入引 + xts 实物面零入引 + 悰六朝零入引
    w_q5 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-037-world' and s == 'source-dushi-xiangzhu-05')
    if '臺城陷' not in w_q5:
        bad.append('WORLD 仇注臺城陷面未入引文（注家用事面硬卡）')
    if '欲治臺城為府' in cited:
        bad.append('WORLD 引了 xts-190 无源面——无源即不引断言与引文不一致')
    if '悰受恩六朝' in cited:
        bad.append('WORLD 引了通鑑悰面——六朝无关面只登断言与引文不一致')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-037-world' and s == 'source-dushi-xiangzhu-05')
    if '注家隶事' not in w_loc or '无源即不引' not in w_loc:
        bad.append('WORLD 仇注 locator 须含「注家隶事」+「无源即不引」声明')
    # PERSON：通鑑两面入引 + 各 window 段不铸年
    p_tj = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-037-person' and s == 'source-zizhi-tongjian-events')
    for tok in ('判官韋莊入貢', '掌書記韋莊'):
        if tok not in p_tj:
            bad.append(f'PERSON 通鑑面要素「{tok[:8]}」未入引文（两面入册硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-037-person' and s == 'source-zizhi-tongjian-events')
    if '只立' not in p_loc:
        bad.append('PERSON 通鑑 locator 须含「只立该段纪年」声明')
    # 判例只引不重开
    check_not_reopen(cited, (
        '江雨霏霏江草齊，……依舊煙籠十里堤。',   # V018 本诗句读式
        '誰謂傷心畫不成，……老木寒雲滿故城。',   # V018 036 句读式
        '繁華事散逐香塵，……落花猶似墮樓人。',   # V018 079/V099
        '[玄]宗回馬楊妃死，……景陽宮井又何人。',  # V018 041/V098
        '隱隱飛橋隔野煙，……洞在清谿何處邊。',   # V018 053/V100
        '與知章、李適之、汝陽王璡、崔宗之、蘇晉、張旭、焦遂為「酒八仙人」。',  # V041
        '文宗時，詔以白歌詩、裴旻劍舞、張旭草書為「三絕」。',  # V041 诏面
        '此中大有佳處，何必天台',                # V047
        '此乃仕宦之疾徑耳',                      # V047/V054
        '名動一時',                              # V076 王之渙编者附记面
        '詩六首。',                              # V076 在册域
        '知之作《綠珠怨》詩以寄之，碧玉赴井死。',  # V065
        '丙辰，次馬嵬驛',                        # V015 本紀馬嵬段
        '岧嶤太華俯咸京，……無如此處學長生。',    # V018 153/V097
        '嗟君此別意何如，……暫時分手莫躊躇。',    # V018 240/V096
        '煙籠寒水月籠沙，……隔江猶唱後庭花。',    # V018/V095
        '故園東望路漫漫，……憑君傳語報平安。',    # V018 300
        '崔顥者，登進士第。',                    # V016 传首
        '乃遊東蜀依高適。旣至而適卒。',          # V096 寄面
        '===泊秦淮===',                          # V095 卷面锚（防撞）
        '荔枝猶到馬嵬坡',                        # V098 vol511 同名只登
        '===馬嵬坡===',                          # V018 卷面锚在册
        '===金谷園===',                          # V099 卷面锚在册
        '輪臺城頭夜吹角，……今見功名勝古人。',    # V089 句读式
        '欲治臺城為府',                          # xts-190 无源即不引
        '悰受恩六朝',                            # tj 无关面只登
        '遣判官韋莊入貢，亦修好於朱全忠。全忠遣押牙王殷報聘',  # tj-264 更宽面（防撞——切片只到修好句）
        '上召天台山道士司馬承禎',                # V100 天台面
        '柳泌言於上曰',                          # V100 柳泌面
        '== 張旭 ==',                            # V100 编者小传锚
        '張旭{{*|善草書}}',                      # vol216 注面只登
        '御史大夫杜淹曰',                        # V095
        '杜甫，字子美', '名可久，以字行，越州人。',
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-037-scene': (1,), 'bg-037-city': (2,),
                           'bg-037-world': (3,), 'bg-037-person': (4,)}, bad)
    check_bgline_count(sql, 'text-work-t300-037-ws', 4, bad)
    # 恰新建一枚 source（正反断言；复用三枚零删除）
    check_sources(sql, rb, ['source-ws-t300-037'],
                  ('source-quantangshi-697', 'source-dushi-xiangzhu-05',
                   'source-zizhi-tongjian-events'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=6)
    check_no_cast(sql, ('work-t300-037',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '去行逐字全同',                # SCENE 存储即卷面
        '裸面变体',                    # SCENE 两读
        '照登不裁决',                  # SCENE
        '正文第二引第四十九例',        # SCENE
        '恰新建一枚',                  # CITY
        '三集源账',                    # CITY from 面
        '自证异题面',                  # CITY 判例第一枚
        '闭域',                        # CITY 形制
        '不升格',                      # CITY V048
        '无源即不引',                  # WORLD xts 面
        '注家隶事',                    # WORLD 仇注诚实账
        '只登拆账',                    # WORLD 六朝面
        '系年第七十六次判决',          # WORLD
        '史面在而传面零',              # PERSON 谱系第五制
        'window 天復',                 # PERSON 两面窗口
        'window 天祐',                 # PERSON
        '对偶',                        # PERSON 与 V100 对偶账
        '断链如实',                    # PERSON vol696 缺卷
        'KNOWN 零如实记录第五十七例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 101, bad)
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
        print(f'dry-run: sql {len(sql)} B, rollback {len(rb)} B — 引文 7 切片（6 citation）逐字过审且全部进'
              f'引文；**页注自证异题面（判例第一枚）**（页面《金陵圖》二首并页·{{{{*|二首}}}} ws 恰一/qts 零'
              f'断言·页注「案…見于《才調集》，惟題作《臺城》」恰一断言——异题由页注自证不由我们推断）；'
              f'**三面账+页面第二读照登（V099 判例第二例）**（存储四行=vol697 卷面标点面去行逐字全同断言='
              f'json 两联断言——V018 卷面路 source-quantangshi-697 复用断言；页面诗二「十里隄」裸面变体'
              f'（隄 ws 恰一/qts 零·堤 qts 恰一/ws 零断言·页面去行连读=存储去标点连读改隄断言·{{{{另|}}}} '
              f'零枚）两读照登不裁决；036 誰謂/页面誰為 pair 只拆账不引断言）；**恰新建一枚 source**'
              f'（source-ws-t300-037——V018 走卷面路页面路无源——补立承载 title 并页标+三集源账域空首引+'
              f'notes 自证异题面+vol697 卷头四庫薈要册账+==韋莊（三）== 编次锚——audit 恰一 INSERT/回滚恰删'
              f'此一枚+复用三枚零删除断言）；**臺城三面对照**（xts-190「欲治臺城為府」域空无源即不引只登'
              f'断言·仇注「{{{{YL|太清三年}}}}臺城陷」面复用 xiangzhu-05 注家隶事非本诗用事断言·通鑑「六朝」'
              f'恰一悰面无关只登拆账断言——各面只立自身不主张诗旨）；**史面在而传面零（谱系第五制）**（hist '
              f'「韋莊」全零断言·通鑑恰两面入引（天復判官入貢 window 天復+天祐掌書記為建謀 window 天祐断言）'
              f'——入史以职不以传与 V100 張旭有名无史恰成对偶断言·vol695「（一）」/vol697「（三）」编次锚各一'
              f'+vol696 缺卷断链如实只登断言·韋莊 tj2/hist0/qts6/ws3 拆账断言）；**形制闭域账**（50% 页 92/'
              f'from2 页 31/times 页 111/懷古詩类目 10 页闭域断言·本页 {{另|}} 零面断言——整理者动作不升格 '
              f'V048）；负证机器复查七层（两读恰一改隄+页注/并页标恰一+036 存面谁谓拆账+韋莊簇/两针各一/'
              f'编次锚各一/vol696 缺+臺城簇三针各一+六朝恰一+fetch 695/697 在册行+闭域账 92/31/111/10 断言，'
              f'快照变动即中止）；前提全库查重硬卡十七件（V018 本诗与 036 句读式域 [V018]/复用三源在册/金陵圖'
              f'与臺城柳域 [V018]/页注·隄·并页标·才調集·欲治臺城為府·韋莊两面·臺城陷未立/新源未立/bg-037-'
              f'scene 未立）+二十二首引句零域断言；SCENE 页面隄入引+卷面堤入引+页面标点零入引断言+句读式零'
              f'入引断言+036 面零入引断言；CITY 八形制件入引+四卷头册账件入引+不升格声明入 locator；WORLD '
              f'仇注面入引+xts 面零入引断言+悰面零入引断言+注家隶事/无源即不引声明入 locator；PERSON 两针'
              f'入引+只立声明入 locator；判例只引不重开断言（含 V018 句读式诸首/V015/'
              f'V016/V041 两面/V047 三面/V065/V076/V087/V089 輪臺/V090–V100 诸面+xts/tj 只登针在内）；七绝四行 '
              f'**1/1/1/1** 形制断言（V088/V095/V098/V099/V100 同形制谱系）；零 KNOWN 反向断言；**恰一枚新建 '
              f'source 正反断言（INSERT 恰一/回滚恰删此一枚）+复用三枚零删除断言**；幂等/宽度/主键/版本账本'
              f'守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
