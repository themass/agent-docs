#!/usr/bin/env python3
"""阶段 D 第 72 首：生成 V091——岑參《逢入京使》(work-t300-300, V018 已立) 四层背景。

**无校记账 + 三面逐字一致（V088/V090 同型第三枚）**：存储面（V018 四行，version_code=ws-raw）=
选本页 <poem> 二联面 = 选本 json 二联——逐字全同（生成断言）；本页 {{另|}} 恰零断言。
正文第二引第三十九例：V018 句读式「故園東望路漫漫，……憑君傳語報平安。」一引在先零重开硬断言。

**转录面可引（V090 对照判例：同制两态）**：此诗在《全唐詩》卷面同样无正文——vol201 只锚「==[[逢
入京使]]==」+ 转录指针「{{:逢入京使}}」（qts-wide 各恰一）；净句四针 118 卷全零。与 V090 的
差别在**源账**：source-quantangshi-201 已由 V025 立（V090 的 quantangshi-200 未立）——故本迁移
把卷面锚+指针+卷头「| notes    =  \'\'\'岑參\'\'\'」面**入引**（域空首引三件）——同是转录面，
源在则引、源无则只登账（两态各一枚在册）。

**使者题面簇（V089 封大夫/V090 杜拾遺判例第三枚）**：「入京使」全快照 qts=2（vol201 锚+指针）/
ws=2（title 行+notes 行）/tj=0/hist=0——题面即全部面；「逢入京使」qts=2/ws=2/tj=0/hist=0。

**WORLD 两通鉴窗口首入册（平安面拆账）**：W1 tj-218 至德元年「平安火不至，上始懼。」（潼關警
烽火制面——全快照恰一·域空首引）；W2 tj-245 太和九年「韓約不報平安」（朝儀報平安面——全快照
恰一·域空首引）。「平安」tj×6 拆账（烽火面/朝儀面/人名面/平安狀面——只计不引）；「報平安」tj×2
即两面。**「紙筆」跨域消歧（V090 諫書判例同型）**：诗行「馬上相逢無紙筆」与通鑑「紙筆」（光化
三年面）、新史「紙筆」（王勃面）同串不同面——各恰一断言，只登记不挪。净句四针通鑑/史部全零。
系年第六十六次判决：两窗口只立该段纪年（至德一=平安火 / 太和九=報平安）——零铸造不变量——
不主张本诗作于任何年。

**PERSON 两史零面 + 注家「故園」注面入引**：岑參 jts/xts 十一文件全零断言（V089/V090 同账）；
qss-04「宋之問詩故園長在目」（仇注引宋之問面——注家故园语面·域空首引·入引·本源 source-dushi-
xiangzhu V017 立）；qss-03 岑面三处 V089/V090 已册零重开只对照；V025 早朝面只对照。**恰零枚
新建 source（V083 同型第三枚）**——复用四枚：source-ws-t300-300（V018）/source-zizhi-tongjian-
events（V015）/source-quantangshi-201（V025）/source-dushi-xiangzhu（V017 卷四）。KNOWN 零
如实记录第四十七例（audit 反向断言）。

用法: python3 -I emit_v091.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '逢入京使.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V201 = SNAP.qts['vol201.txt']
TJ218 = SNAP.tj['tj-218.txt']
TJ245 = SNAP.tj['tj-245.txt']
Q4 = SNAP.hist['qss-卷04.txt']

# ---------- 切片（唯一锚点，逐字节；页内恰一机器断言在 slice_between） ----------
WS_POEM = slice_between(WS, '<poem>', '</poem>',
                        'ws 选本页 <poem> 二联面存原样（无校记账——三面逐字一致之一面）')
WS_HDR = slice_between(WS, '{{header',
                       '| notes    ={{Textquality|75%}} ↑ [[全唐詩/卷201#逢入京使|全唐詩·卷201]]',
                       'ws 页头 header 七行（title=逢入京使=页名=选本題——题名齐整；author=岑參；'
                       'notes 行 ↑ 回指 vol201 转录面——整行域空首引）')
WS_CAT = slice_between(WS, '[[Category:唐詩]]', '[[Category:懷鄉詩]]',
                       'ws 页尾 category 三行（七言絕句 42 页/懷鄉詩 3 页闭域含本页——整理者动作只档扫不升格）')
V201_HDR = slice_between(V201, '{{Collection header', "| notes    =  '''岑參'''",
                         '全唐詩 vol201 卷头七行（「| notes    =  \'\'\'岑參\'\'\'」岑參四卷簇恰四——卷面属岑參卷面）')
V201_BLK = slice_between(V201, '==[[逢入京使]]==', '{{:逢入京使}}',
                         '全唐詩 vol201 锚+转录指针（转录面两件套——qts-wide 各恰一断言）')
W_TONGGUAN = slice_between(TJ218, '平安火不至，上始懼。', '平安火不至，上始懼。',
                           '通鑑 tj-218 至德元年平安火句（潼关警烽火制面——全快照恰一·域空首引）')
W_CHAOYI = slice_between(TJ245, '韓約不報平安', '韓約不報平安',
                         '通鑑 tj-245 太和九年報平安句（朝仪报平安面——全快照恰一·域空首引）')
Q4_GUYUAN = slice_between(Q4, '宋之問詩故園長在目', '宋之問詩故園長在目',
                          '杜詩詳註卷四仇注引宋之問「故園長在目」（注家故园语面——hist 恰一·域空首引）')

# ---------- V018 存储面重建（三面逐字一致断言） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-300-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 4:
    raise SystemExit('V018 t300-300 存储面不是四行——无校记账断言须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[299]
if _sel['title'] != '逢入京使' or _sel['author'] != '岑參':
    raise SystemExit('选本 300 题面/作者面变了——题名齐整账须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 4, 2)] != _sel['paragraphs']:
    raise SystemExit('存储拆二 != 选本 json 二联——存储面即选本 json 面断言失效')
if _stored[0] != '故園東望路漫漫，' or _stored[3] != '憑君傳語報平安。':
    raise SystemExit('V018 存储首末行变了——存储面账须重估')
if ''.join(l for l in re.search(r'<poem>(.*?)</poem>', WS, re.S).group(1).split('\n') if l) \
        != ''.join(_stored):
    raise SystemExit('ws <poem> 面不再与存储逐字全同——三面逐字一致账须重估')
if WS.count('{{另|') != 0:
    raise SystemExit('本页出现校记——无校记账须重估')

# ---------- 负证机器复查（320/118/75 规模断言在 SNAP） ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
# ① 净句四针 通鑑/史部/全唐詩 全零（转录面核心 + 本诗零史面）
for _c in _stored:
    _net = _c.rstrip('，。？！、')
    if _alltj.count(_net) != 0 or _hist.count(_net) != 0 or _allq.count(_net) != 0:
        raise SystemExit(f'净句「{_net}」在通鑑/史部/全唐詩不再全零——转录面零面账须重估')
# ② 岑參 两史零面（逐文件）
for _f, _t in SNAP.hist.items():
    if _f.startswith('jts') or _f.startswith('xts'):
        if _t.count('岑參') != 0:
            raise SystemExit(f'{_f} 出现「岑參」——两史零面账须重估')
# ③ vol201 转录面各恰一 + 岑參四卷簇恰四
if V201.count('==[[逢入京使]]==') != 1 or _allq.count('==[[逢入京使]]==') != 1:
    raise SystemExit('vol201 锚不再 qts-wide 恰一——转录面账须重估')
if _allq.count('{{:逢入京使}}') != 1:
    raise SystemExit('vol201 转录指针不再 qts-wide 恰一——转录面账须重估')
if _allq.count("| notes    =  '''岑參'''") != 4:
    raise SystemExit('卷头岑參面不再 qts-wide 恰四——岑參四卷簇账须重估')
# ④ 使者/诗题 题面簇分布
if _allq.count('入京使') != 2 or sum(t.count('入京使') for t in SNAP.ws.values()) != 2 \
        or _alltj.count('入京使') != 0 or _hist.count('入京使') != 0:
    raise SystemExit('「入京使」分布不再 qts2/ws2/tj0/hist0——使者题面簇账须重估')
if _allq.count('逢入京使') != 2 or sum(t.count('逢入京使') for t in SNAP.ws.values()) != 2 \
        or _alltj.count('逢入京使') != 0 or _hist.count('逢入京使') != 0:
    raise SystemExit('「逢入京使」分布不再 qts2/ws2/tj0/hist0——诗题面账须重估')
# ⑤ 平安拆账 + 紙筆跨域消歧各恰
if _alltj.count('平安') != 6 or _alltj.count('報平安') != 2:
    raise SystemExit('「平安」/「報平安」计数变了——平安拆账须重估')
if _alltj.count('紙筆') != 1 or _hist.count('紙筆') != 1 or _allq.count('紙筆') != 1:
    raise SystemExit('「紙筆」通鑑/史部/全唐詩不再各恰一——跨域消歧账须重估')
# ⑥ fetch.log 在册凭证 + 类目闭域 + 页名唯一
if SNAP.fetch.count('全唐詩/卷201 -> vol201.txt 2931 chars') != 1:
    raise SystemExit('fetch.log 卷201 在册行变了——底本凭证断言失效')
if [k for k in SNAP.ws if k == PAGE] != [PAGE]:
    raise SystemExit('ws 页名唯一性账须重估')
_qj = [k for k, t in SNAP.ws.items() if '[[Category:七言絕句]]' in t]
_hx = [k for k, t in SNAP.ws.items() if '[[Category:懷鄉詩]]' in t]
if len(_qj) != 42 or PAGE not in _qj or len(_hx) != 3 or PAGE not in _hx:
    raise SystemExit(f'七言絕句/懷鄉詩 闭域不再 42/3 或本页跌出（{len(_qj)}/{len(_hx)}）——类目账须重估')

# ---------- 通鉴窗口断言 ----------
window(TJ218, W_TONGGUAN, '至德元年')
window(TJ245, W_CHAOYI, '太和九年')

# ---------- 四层背景正文 ----------
BG = {
    'bg-300-scene': (
        '**无校记账+三面逐字一致（V088/V090 同型第三枚）**：存储面（V018 四行，version_code=ws-'
        'raw）作「故園東望路漫漫，……憑君傳語報平安。」；选本页 <poem> 二联面与存储**逐字全同**、'
        '选本 json 二联又与存储拆联全同（生成断言——V018「正文与页面逐字一致」之 KNOWN 在册零重开）；'
        '本页 {{另|}} **恰零**断言——无校记即无校记，不造异文，只登记。**只登记不裁决**。**正文第二'
        '引第三十九例**：V018 句读式一引在先零重开硬断言。',
    ),
    'bg-300-city': (
        '**转录面可引（V090 对照判例——同制两态）**：此诗在《全唐詩》卷面**无正文**——vol201 只锚'
        '「==[[逢入京使]]==」+ 转录指针「{{:逢入京使}}」（qts-wide 各恰一断言）；净句四针 118 卷'
        '**全零**断言。与 V090 之别在**源账**：source-quantangshi-201 已由 V025 立，故卷面锚+指针+'
        '卷头「| notes    =  \'\'\'岑參\'\'\'」面（岑參四卷簇恰四）**入引**——同是转录面，源在则引、'
        '源无则只登账（两态各一枚在册）。ws 页 notes 行「↑ [[全唐詩/卷201#逢入京使|全唐詩·卷201]]」'
        '↑ 回指即转录面所在卷（整行域空首引——回指对象不引）。**使者题面簇（V089 封大夫/V090 杜拾遺'
        '判例第三枚）**：「入京使」全快照 qts=2（vol201 锚+指针）/ws=2（title 行+notes 行）/tj=0/'
        'hist=0——**使者只题面、非史面**；「逢入京使」同 2/2/0/0。category 三行（七言絕句 42 页/'
        '懷鄉詩 3 页闭域含本页）系整理者动作：非史料声明、不升格（V048）。',
    ),
    'bg-300-world': (
        '**两通鉴窗口首入册（平安面拆账）**：W1 tj-218 至德元年「平安火不至，上始懼。」——潼关警'
        '烽火制面（全快照恰一·域空首引·窗口断言）；W2 tj-245 太和九年「韓約不報平安」——朝仪报平安'
        '面（全快照恰一·域空首引·窗口断言）。**「平安」tj×6 拆账**：烽火面/朝仪面/人名面/平安狀面'
        '——只计不引；「報平安」tj×2 即上两面。**「紙筆」跨域消歧（V090 諫書判例同型）**：诗行「馬上'
        '相逢無紙筆」与通鑑「紙筆」（光化三年面）、新史「紙筆」（王勃面）**同串不同面**——各恰一断言；'
        '只登记不挪。净句四针通鑑/史部全零。**系年第六十六次判决**：两窗口只立该段纪年（至德一=平安'
        '火 / 太和九=報平安——皆制度礼面，与本诗语境不相连）——**零铸造不变量**——不主张本诗作于任何'
        '年；窗口面与诗为对照判决非史实因果。',
    ),
    'bg-300-person': (
        '**两史零面+注家故园注面入引（V089/V090 同账）**：岑參于旧史/新史文苑传皆零面——快照「岑參」'
        'jts/xts 十一文件**全零**断言。注家面入引：qss-04「宋之問詩故園長在目」（仇注引宋之問面——'
        '**注家故园语面**·hist 恰一·域空首引；本诗「故園」二字之语面在注本，非本事）；qss-03 岑面三处'
        '（兄弟皆好锚 V090 已册、九日寄岑參通考面 V089 已册、出門入門面只登）**零重开只对照**；V025 '
        '早朝面只对照。**恰零枚新建 source（V083 同型第三枚）**——复用四枚：source-ws-t300-300（V018 '
        '立）/source-zizhi-tongjian-events（V015 立）/source-quantangshi-201（V025 立）/source-dushi-'
        'xiangzhu（**V017 立——卷四**）；audit 断言本文件零 source INSERT、回滚零 source 删除。V018 '
        '署名 claim 挂 PENDING 零重开。**KNOWN 零如实记录第四十七例**（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-300-scene': (1,), 'bg-300-city': (2,),
            'bg-300-world': (3,), 'bg-300-person': (4,)}
BG_AUDIENCE = {'bg-300-scene': 'PRIMARY', 'bg-300-city': 'JUNIOR',
               'bg-300-world': 'SENIOR', 'bg-300-person': 'JUNIOR'}
BG_TITLES = {
    'bg-300-scene': '眼前：无校记与三面逐字',
    'bg-300-city': '这座城：卷面转录与使者题面',
    'bg-300-world': '这个天下：平安火与报平安',
    'bg-300-person': '这个人：两史零面与注家故园面',
}
CLAIMS = {
    'claim-bg-300-scene': ('FACT', 'LIKELY',
        '无校记账+三面逐字一致入引：选本页 <poem> 二联面存原样（本页 {{另|}} 恰零断言）；存储面'
        '（V018 四行）=选本 json 二联=页面逐字全同断言（生成段）；净句四针通鑑/史部/全唐詩全零；'
        '正文第二引第三十九例零重开（V018 句读式不重开断言）'),
    'claim-bg-300-city': ('FACT', 'LIKELY',
        '转录面入引（V090 对照判例——源在则引）：vol201 锚+转录指针 qts-wide 各恰一断言；净句四针'
        '118 卷全零断言（诗体在卷面零面——source-quantangshi-201 V025 已立故入引）；卷头「| notes    '
        '=  \'\'\'岑參\'\'\'」岑參四卷簇恰四入引；ws 页头 header 七行+notes 行 ↑ 回指 vol201（整行域空'
        '首引）+category 三行（七言絕句 42 页/懷鄉詩 3 页闭域含本页——整理者动作不升格 V048）；'
        '**使者题面簇**「入京使」qts2/ws2/tj0/hist0+「逢入京使」同断言——使者只题面非史面（V089/'
        'V090 判例第三枚）'),
    'claim-bg-300-world': ('FACT', 'LIKELY',
        '**两通鉴窗口首入册**：W1 tj-218 至德元年「平安火不至，上始懼。」（潼关警烽火制面·全快照恰一·'
        '域空首引·窗口断言）+ W2 tj-245 太和九年「韓約不報平安」（朝仪报平安面·全快照恰一·域空首引·'
        '窗口断言）；「平安」tj×6 拆账（烽火/朝仪/人名/平安狀——只计不引）·「報平安」tj×2；**「紙筆」'
        '跨域消歧**通鑑/史部/全唐詩各恰一断言——同串不同面只登记不挪；净句四针通鑑/史部全零；系年第六'
        '十六次判决两窗口只立该段纪年（皆制度礼面与本诗不相连）——零铸造不变量——对照判决非史实因果'),
    'claim-bg-300-person': ('FACT', 'LIKELY',
        '**两史零面+注家故园注面入引**：快照「岑參」jts/xts 十一文件全零断言；qss-04「宋之問詩故園'
        '長在目」注家故园语面入引（hist 恰一·域空首引——本诗「故園」语面在注本非本事）；qss-03 三岑面'
        '零重开只对照（兄弟皆好 V090 已册/九日寄岑參通考 V089 已册/出門入門只登）；V025 早朝面只对照；'
        'V018 署名 PENDING 零重开；**恰零枚新建 source（V083 同型第三枚）**——复用 ws-t300-300/'
        'tongjian-events/quantangshi-201/dushi-xiangzhu（V017 卷四）——audit 零 INSERT/回滚零 source '
        '删除；KNOWN 零如实记录第四十七例'),
}
CITATIONS = [
    ('claim-bg-300-scene', 'source-ws-t300-300',
     '选本页 <poem> 二联面存原样（**无校记账**——本页 {{另|}} 恰零断言/三面逐字一致断言在生成段/'
     'V018 句读式零重开不碰；此页源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-300-city', 'source-ws-t300-300',
     '页头 header 七行（title=逢入京使=页名=选本題——题名齐整/author=岑參/notes 行 ↑ 回指 vol201 '
     '转录面——整行域空首引·回指对象不引）+category 三行（七言絕句 42 页/懷鄉詩 3 页闭域含本页——'
     '整理者动作：非史料声明、不升格 V048；使者题面簇断言在生成段）',
     join(WS_HDR, WS_CAT)),
    ('claim-bg-300-city', 'source-quantangshi-201',
     '全唐詩卷201 卷头（「| notes    =  \'\'\'岑參\'\'\'」岑參四卷簇恰四）+ 锚与转录指针（**转录面'
     '两件套**——qts-wide 各恰一；诗体在卷面零面——净句四针全零断言在生成段；本源 V025 已立——复用'
     '零新建）',
     join(V201_HDR, V201_BLK)),
    ('claim-bg-300-world', 'source-zizhi-tongjian-events',
     '两通鉴窗口首入册：至德元年平安火不至（tj-218·全快照恰一·域空首引·窗口断言）……太和九年韓約'
     '不報平安（tj-245·全快照恰一·域空首引·窗口断言）；平安 tj×6 拆账/報平安 tj×2 只计不引；「紙筆」'
     '跨域消歧只登记不挪；净句四针通鑑/史部全零；零铸造不变量',
     join(W_TONGGUAN, W_CHAOYI)),
    ('claim-bg-300-person', 'source-dushi-xiangzhu',
     '杜詩詳註卷四仇注引宋之問「故園長在目」（**注家故园语面**·hist 恰一·域空首引；qss-03 三岑面'
     'V089/V090 已册零重开只对照；两史零面断言在生成段；本源 V017 立——复用零新建）',
     Q4_GUYUAN),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 72 首·七绝四行 **1/1/1/1**——V066 同形制谱系）；史实句均'
                 '有逐字引证；系年第六十六次判决（两通鉴窗口只立该段纪年——至德一平安火/太和九報平安'
                 '——皆制度礼面与本诗语境不相连——零铸造不变量——不主张本诗作于任何年）；**恰零枚新建 '
                 'source（V083 同型第三枚）**——复用四枚（ws-t300-300 V018 立/tongjian-events V015 立/'
                 'quantangshi-201 V025 立/dushi-xiangzhu **V017 立——卷四**）；audit 断言零 source '
                 'INSERT/回滚零 source 删除；**无校记账+三面逐字一致**（存储=选本页=json 二联逐字全同·'
                 '本页 {{另|}} 恰零断言）；**转录面可引（V090 对照判例——同制两态：源在则引、源无则只'
                 '登账）**（vol201 锚+指针各恰一·净句四针 118 卷全零——诗体在卷面零面·卷头岑參四卷簇'
                 '恰四入引·notes 行 ↑ 回指整行域空首引·题名齐整）；**使者题面簇**（「入京使」qts2/ws2/'
                 'tj0/hist0——只题面非史面·V089 封大夫/V090 杜拾遺判例第三枚；「逢入京使」同断言）；'
                 '**两通鉴窗口首入册**（至德一平安火+太和九報平安——各恰一·域空首引·平安 tj×6 拆账只'
                 '计不引）+**「紙筆」跨域消歧**（通鑑/史部/全唐詩各恰一·同串不同面只登记不挪）；'
                 '**两史零面+注家故园面入引**（jts/xts 十一文件全零断言·qss-04「宋之問詩故園長在目」'
                 '注家语面入引·qss-03 三岑面已册零重开只对照·V018 署名 PENDING 零重开）；净句四针通鑑/'
                 '史部/全唐詩全零；正文第二引第三十九例零重开；KNOWN 零如实记录第四十七例（audit 反向'
                 '断言）；判例关键语零入引文。' for k in BG}


DESC_EN = 'Cen Shen\'s "Meeting an Envoy Bound for the Capital" (work-t300-300) background layers (stage-D poem 72; seven-character quatrain, four lines, bgline mapping 1/1/1/1 — same lineage as V066). Dating verdict sixty-sixth: the two Tongjian windows establish only their own segments\' chronology (Zhide 1st year = the peace-beacon failing; Taihe 9th year = Han Yue not reporting peace) — institutional/ritual faces, unconnected to the poem\'s context — zero minting, no claim about the poem\'s date. NEW SOURCE, exactly ZERO: third zero-new-source migration of the V083 type — four sources reused: source-ws-t300-300 (V018), source-zizhi-tongjian-events (V015), source-quantangshi-201 (V025), source-dushi-xiangzhu (V017, volume 4); audit asserts zero poetry_source INSERT / zero source deletions in rollback. NO-COLLATION FACE + three-face verbatim identity (third instance of the V088/V090 type): stored face (= selection-json two couplets) = anthology page <poem> face, verbatim (generation-asserted); zero {{另|}} markers on this page (asserted). TRANSCLUSION FACE, CITED — the paired contrast to V090: the volume face again carries no body (vol201 anchor + {{:…}} pointer, each exactly once qts-wide; the 4 net-sentence needles zero across all 118 volumes), but because source-quantangshi-201 was established by V025, the anchor+pointer pair and the volume head\'s Censhen cluster face (exactly four) ARE quoted here — same regime, two states on the ledger: cited when a source exists, ledgered when it does not. ENVIOY TITLE-FACE CLUSTER (third instance after V089 封大夫 / V090 杜拾遺): 入京使 exactly 2× in qts (vol201 anchor+pointer), 2× on this page, zero in Tongjian/histories — the envoy exists only as a title face. WORLD, two Tongjian windows first cited: 至德 1st year "平安火不至，上始懼。" (the peace-beacon system failing at the pass; exactly once snapshot-wide, domain-empty first citation) + 太和 9th year "韓約不報平安" (court-ritual peace reporting; exactly once, domain-empty first citation); 平安 tj×6 disaggregated (beacon/ritual/personal-name/report faces, counted not cited), 報平安 tj×2; 紙筆 cross-domain disambiguation (Tongjian 光化3 face + New唐书 Wang Bo face + the poem, each exactly once — same string, different faces, ledgered never relocated). PERSON: zero face in the two histories (11 files asserted zero); commentary face quoted: qss-04 "宋之問詩故園長在目" (the commentator\'s home-garden diction face — a language face in the commentary, not an event; exactly once, domain-empty first citation); the three qss-03 Cen faces (V089/V090 already cited) contrast only; V025 morning-audience face contrast only. KNOWN zero honestly recorded (forty-seventh instance); body use-ceiling thirty-ninth instance.'


def build():
    L = []
    A = L.append
    A("""-- V091：岑參《逢入京使》(work-t300-300) 四层背景（阶段 D 第 72 首·转录面可引与使者题面簇）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052、V053、V055–V090 已执行
--       （work-t300-300 与其 text-work-t300-300-ws 四行（version_code=ws-raw——V018 立此诗正文
--       走选本页路：维基文库页面 逢入京使，底本 全唐詩；存储四行=选本 json 二联=选本页二联面
--       逐字全同（生成断言——**三面逐字一致·无校记**）；claim-t300-300-text 之 KNOWN 句读式
--       「故園東望路漫漫，……憑君傳語報平安。」在册零重开不碰；
--       source-ws-t300-300（V018 立）、source-zizhi-tongjian-events（V015 立）、
--       source-quantangshi-201（V025 立——**转录面可引之故**）、source-dushi-xiangzhu（V017 立——卷四）
--       都是既有行——**本迁移恰零枚新建 source（V083 同型第三枚）**——audit 断言本文件零
--       poetry_source INSERT、回滚零 source 删除；
--       person-tang-cen-shen 挂 PENDING 署名（V018 四首同挂）；判例在册句（V018 句读式、V025 早朝面、
--       V089 通考面、V090 兄弟皆好锚——只对照不重开）。
--
-- 数据源（可复现）：emit_v091.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/逢入京使.txt（<poem> 二联面与存储/json 逐字全同；**本页 {{另|}} 恰零**——无校记账；
--   页头 header 七行——title=页名=选本題（题名齐整）/author=岑參/notes 行 ↑ 回指 vol201（整行
--   域空首引）；category 三行——七言絕句 42 页/懷鄉詩 3 页闭域含本页）；全唐詩快照卷201（锚+
--   转录指针各 qts-wide 恰一——**转录面可引**（源 V025 已立）：诗体在卷面零面·净句四针全零断言；
--   卷头「| notes    =  '''岑參'''」qts-wide 恰四——岑參四卷簇入引）+选本 json（第 300 首——題/
--   作者面；二联=存储拆联断言）+V018 存储面重建（四行=选本 json 二联=页面逐字断言）+fetch.log
--   （卷201 2931 chars 在册凭证只断言不入引）+通鑑 75 卷（**两通鉴窗口首入册**：tj-218 至德元年
--   「平安火不至，上始懼。」全快照恰一·域空首引·窗口断言；tj-245 太和九年「韓約不報平安」全快照
--   恰一·域空首引·窗口断言；「平安」tj×6 拆账——烽火/朝仪/人名/平安狀面只计不引·報平安 tj×2）+
--   史部 14 文件负证与注面（「岑參」jts/xts 十一文件全零——**两史零面**；「紙筆」通鑑/史部各恰一——
--   跨域消歧；qss-04「宋之問詩故園長在目」注家故园语面入引·hist 恰一）+全唐詩负证（净句四针全零；
--   「入京使」qts2/ws2/tj0/hist0+「逢入京使」同——**使者题面簇**）+既有迁移引文域逐句查重——在册
--   零重开、复用源在册前提全部生成时断言。**系年第六十六次判决**：两通鉴窗口只立该段纪年（皆制度
--   礼面，与本诗语境不相连）——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（(claim,source) 主键每对恰一行——
--   city 层双源：选本页+全唐詩卷201）+ 4 background_line（七绝四行 **1/1/1/1**：scene→1 city→2
--   world→3 person→4，绑 text-work-t300-300-ws 的 4 行）+ 恰零枚新建 source（复用四枚）+
--   不碰 poetry_text_line。
-- 不做：**不新建任何 source**（audit 断言零枚、回滚零 source 删除）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「正文无校记、卷面只转录、使者只题面、平安面全是制度礼面」）：
--   * **无校记即无校记**：不造异文；三面逐字全同是快照现状，只断言不解释；
--   * **转录面可引（V090 对照判例——同制两态）**：vol201 锚+指针与卷头岑參四卷面是快照事实且源
--     已立（V025），故入引；引的是**转录形制面**不是诗体（诗体在卷面零面——净句四针全零）；
--   * **使者题面簇只登记不并读**：「入京使」只在题名面（qts=锚+指针/ws=title+notes）——通鑑/史部
--     零面即无面，不铸使者史实背景；
--   * **两通鉴窗口只立该段纪年**：至德一平安火（潼关警烽火制面——安史乱至德语境的另一面）、太和九
--     報平安（朝仪面）——与本诗语境不相连（本诗不考系年——零铸造不变量）；窗口面与诗为对照判决非
--     史实因果；
--   * **「紙筆」跨域消歧只登记不挪**：通鑑光化三年面/新史王勃面与本诗同串不同面，各恰一断言；
--   * **注家故园面是语面非本事**：「宋之問詩故園長在目」是仇注引语——只说明「故園」语面在注本，
--     不主张本诗本事；qss-03 三岑面已册零重开只对照；
--   * 「通鉴无名/净句全零」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第四十七例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014–V018/V020–V027/V032/V033/V035/V039/V042/V047–V049/V052/V053/V055–V090
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 90，不含 91
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-300-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-300','source-zizhi-tongjian-events',
--                                             'source-quantangshi-201','source-dushi-xiangzhu');
--                                                                        -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-300-ws';  -- 恰 4
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-300-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-300';                                  -- 4（1/1/1/1）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-300-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id LIKE 'source-dushi-xiangzhu%';  -- 未增（复用）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-300'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-300';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-300-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V091_rollback.sql（按 id 全枚举删除；**零 source 删除**——本迁移零新建；
--   ws-t300-300/tongjian-events/quantangshi-201/dushi-xiangzhu 系 V018/V015/V025/V017 所立——
--   绝不删；work-t300-300 本体与其 text_line 4 行都是 V018 的行，绝不删）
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
            background_rows(BG, 'work-t300-300',
                            {'bg-300-scene': 'SCENE', 'bg-300-city': 'CITY',
                             'bg-300-world': 'WORLD', 'bg-300-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（5 对——city 层双源：选本页+全唐詩卷201） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（七绝四行 1/1/1/1：scene→1 city→2 world→3 person→4） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-300-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(91, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        91, BG, CLAIMS, [],
        ['-- V091 精确回滚：只删 V091 插入的行（id 全枚举）。**零 source 删除**——本迁移恰零枚',
         '-- 新建（V083 同型第三枚）；ws-t300-300 系 V018 所立、zizhi-tongjian-events 系 V015',
         '-- 所立、quantangshi-201 系 V025 所立、dushi-xiangzhu 系 V017 所立——绝不删；',
         '-- work-t300-300 本体与其 text_line 4 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V091',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '故園東望路漫漫，……憑君傳語報平安。', ['V018']),
        ('本诗选本页源已立(V018 立——再复用前提)', 'source-ws-t300-300', None),
        ('通鑑事件源已立(V015 立——再复用前提)', 'source-zizhi-tongjian-events', None),
        ('全唐詩卷201 源已立(V025 立——转录面可引之故)', 'source-quantangshi-201', None),
        ('注本卷四源已立(V017 立——复用前提)', 'source-dushi-xiangzhu', None),
        ('本迁移 content id 未立前提', 'bg-300-scene', [])):
    _mode = 'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 二联面存原样(域空首引)', WS_POEM),
        ('ws notes 行 ↑ 回指 vol201(域空首引)',
         '| notes    ={{Textquality|75%}} ↑ [[全唐詩/卷201#逢入京使|全唐詩·卷201]]'),
        ('ws header title 行(域空首引)', '| title    = 逢入京使'),
        ('ws 类目三行(域空首引——单行 V065/V066/V080/V088 已册只引三行整块)',
         '[[Category:唐詩]]\n[[Category:七言絕句]]\n[[Category:懷鄉詩]]'),
        ('vol201 锚+指针块(域空首引——转录面可引)', '==[[逢入京使]]==\n{{:逢入京使}}'),
        ('vol201 卷头 岑參面(域空首引)', "| notes    =  '''岑參'''"),
        ('通鑑 至德一平安火句(域空首引)', '平安火不至，上始懼。'),
        ('通鑑 太和九報平安句(域空首引)', '韓約不報平安'),
        ('注本 宋之問詩故園長在目(域空首引)', '宋之問詩故園長在目')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_HDR, WS_CAT, V201_HDR, V201_BLK, W_TONGGUAN, W_CHAOYI, Q4_GUYUAN]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：二联面要素入引；无校记断言（引文不含 {{另|}}）
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-300-scene' and s == 'source-ws-t300-300')
    for tok in ('故園東望路漫漫，', '憑君傳語報平安。'):
        if tok not in s_ws:
            bad.append(f'SCENE 选本面要素「{tok}」未入引文（三面逐字一致硬卡）')
    if '{{另|' in cited:
        bad.append('引文出现校记标记——无校记账失效')
    if '故園東望路漫漫，……憑君傳語報平安。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样面，句读式不重开')
    # CITY：header+notes ↑ 回指+category 三行入引 + 卷面锚指针入引（转录面可引）
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-300-city' and s == 'source-ws-t300-300')
    for tok in ('| title    = 逢入京使', '| author   = 岑參',
                '| notes    ={{Textquality|75%}} ↑ [[全唐詩/卷201#逢入京使|全唐詩·卷201]]',
                '[[Category:七言絕句]]', '[[Category:懷鄉詩]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（转录面回指+类目硬卡）')
    c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-300-city' and s == 'source-ws-t300-300')
    if '不升格' not in c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    c_qts = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-300-city' and s == 'source-quantangshi-201')
    for tok in ('==[[逢入京使]]==', '{{:逢入京使}}', "| notes    =  '''岑參'''"):
        if tok not in c_qts:
            bad.append(f'CITY 卷面转录件「{tok[:18]}…」未入引文（转录面可引硬卡——V090 对照两态）')
    c2_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-300-city' and s == 'source-quantangshi-201')
    if '转录面' not in c2_loc:
        bad.append('CITY 卷面 locator 须含「转录面」声明（同制两态记账）')
    # WORLD：两窗口句都入引
    w_tj = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-300-world' and s == 'source-zizhi-tongjian-events')
    for tok in ('平安火不至，上始懼。', '韓約不報平安'):
        if tok not in w_tj:
            bad.append(f'WORLD 通鉴窗口句「{tok[:12]}」未入引文（两窗口首入册硬卡）')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-300-world' and s == 'source-zizhi-tongjian-events')
    if '零铸造' not in w_loc:
        bad.append('WORLD 通鉴 locator 须含「零铸造」声明（系年判决记账）')
    # PERSON：故园注面入引；注家语面声明入 locator
    p_q4 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-300-person' and s == 'source-dushi-xiangzhu')
    if '宋之問詩故園長在目' not in p_q4:
        bad.append('PERSON 注家故园面未入引文（语面硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-300-person' and s == 'source-dushi-xiangzhu')
    if '注家' not in p_loc and '两史零面' not in p_loc:
        bad.append('PERSON locator 须含「注家/两史零面」声明（诚实记账）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '故園東望路漫漫，……憑君傳語報平安。',         # V018 本诗句读式
        '聯步趨丹陛，……自覺諫書稀。',                 # V018 298 句读式
        '輪臺城頭夜吹角，……今見功名勝古人。',          # V018 296 句读式
        '通考岑參南陽人{{YL|天寶三載}}進士解褐為衛率府兵曹參軍',   # V089 通考面
        '{{SK anchor|九日寄岑參}}',                    # V089 条锚
        '{{SK anchor|岑參兄弟皆好}}',                  # V090 兄弟皆好锚
        '補闕連車載，拾遺平斗量；欋推侍御史，碗脫校書郎。',   # V090 長壽谚面
        '命正諫、補闕、拾遺一人掌之，先責識官，乃聽投表疏。',  # V090 垂拱匭面
        '上將擁旄西出征，{{另|平明|小胡}}吹笛大軍行。',  # V089 校记行
        '寂寂花時閉院門，……鸚鵡前頭不敢言。', '===宮詞===',
        '名可久，以字行，越州人。',
        '故國三千里，……雙淚落君前。',
        '死別已吞聲，……無使蛟龍得。', '==夢李白二首==',
        '永王謀亂，兵敗，白坐長流夜郎。',
        '代宗立，以左拾遺召，而白已卒',
        '此道昔歸順，……駐馬望千門。',
        '遠送從此別，……寂寞養殘生。',
        '戍鼓斷人行，……況乃未休兵。', '| author   = 杜甫',
        '嚴武鎮成都，奏為節度', '會嚴武節度劍南東、西川，往依焉。',
        '近鄉情更怯', '秦時明月漢時關，……不教胡馬度陰山。',
        '王昌齡者，進士登第，補秘書省，校書郎。',
        '虜遷之陰山。', '李靖破突厥頡利可汗於陰山。'), bad)
    check_shape(BG_LINES, {'bg-300-scene': (1,), 'bg-300-city': (2,),
                           'bg-300-world': (3,), 'bg-300-person': (4,)}, bad)
    check_bgline_count(sql, 'text-work-t300-300-ws', 4, bad)
    # 恰零枚新建 source（正反断言；复用源零删除）
    check_sources(sql, rb, [],
                  ('source-ws-t300-300', 'source-zizhi-tongjian-events',
                   'source-quantangshi-201', 'source-dushi-xiangzhu'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-300',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '无校记账',                    # SCENE
        '三面逐字一致',                # SCENE
        '正文第二引第三十九例',        # SCENE
        '转录面可引',                  # CITY V090 对照两态
        '不升格',                      # CITY V048
        '入京使',                      # CITY 使者题面簇
        '两通鉴窗口',                  # WORLD
        '零铸造',                      # WORLD
        '拆账',                        # WORLD 平安拆账
        '两史零面',                    # PERSON
        '注家故园',                    # PERSON 语面
        '恰零枚新建 source',           # PERSON V083 同型第三枚
        'KNOWN 零如实记录第四十七例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 91, bad)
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
              f'V018 存储四行=选本 json 二联=选本页二联面**三面逐字一致**断言（V018 KNOWN 面三面对齐·'
              f'本页 {{{{另|}}}} 恰零断言——无校记账）；**转录面可引**（vol201 锚+指针各 qts-wide 恰一·'
              f'净句四针 118 卷全零——诗体在卷面零面·卷头岑參四卷簇恰四入引·source-quantangshi-201 '
              f'V025 已立故引——与 V090 quantangshi-200 未立只登账成**同制两态**对照·notes 行 ↑ 回指'
              f'整行域空首引·题名齐整）；**使者题面簇**（「入京使」qts2/ws2/tj0/hist0·「逢入京使」同'
              f'断言——只题面非史面·V089 封大夫/V090 杜拾遺判例第三枚）；**两通鉴窗口首入册**（至德一'
              f'平安火/太和九報平安——各全快照恰一·域空首引·窗口断言）+「平安」tj×6 拆账（烽火/朝仪/'
              f'人名/平安狀只计不引·報平安 tj×2）+**「紙筆」跨域消歧**（通鑑/史部/全唐詩各恰一断言·'
              f'同串不同面只登记不挪）；**两史零面+注家故园面入引**（jts/xts 十一文件全零断言·qss-04'
              f'「宋之問詩故園長在目」注家语面入引·qss-03 三岑面已册零重开只对照）；负证机器复查七层'
              f'（净句四针通鑑/史部/全唐詩全零+两史零面逐文件+vol201 转录面各恰一+岑參四卷簇恰四+'
              f'入京使/逢入京使分布断言+平安拆账与紙筆各恰断言+fetch 201 在册行断言+类目闭域 42/3 '
              f'断言，快照变动即中止）；前提全库查重硬卡六件（V018 句读式域 [V018]/ws-t300-300 与 '
              f'tongjian-events 与 quantangshi-201 与 dushi-xiangzhu 复用四枚在册/bg-300-scene 未立）'
              f'+九首引句零域断言；SCENE 要素入引+无校记断言+V018 句读式零入引断言；CITY 五形制件'
              f'入引+不升格声明入 locator+卷面三件入引+转录面声明入 locator；WORLD 两窗口句入引+零铸造'
              f'声明入 locator；PERSON 注面入引+注家声明入 locator；判例只引不重开断言（含 V018/V025/'
              f'V089/V090 诸句在内）；七绝四行 **1/1/1/1** 形制断言（V066 同形制谱系）；零 KNOWN 反向'
              f'断言；**恰零枚新建 source 正反断言（INSERT 零枚/回滚零 source 删除）+复用四枚零删除'
              f'断言（V083 同型第三枚）**；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
