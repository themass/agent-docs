#!/usr/bin/env python3
"""阶段 D 第 92 首：生成 V111——《新年作》(work-t300-097, 刘长卿·V018 已立·页面路) 四层背景。

**存储取校记第一枝（判例）**：页面第 7 句是「已{{另|是|似}}長沙傅」——页上带两读；V018 存储面
是「已是長沙傅」——存储面==页面剥框取第一枝后拆半，逐字节全同断言在册：数据库的选择不隐藏，
V111 照登选择不裁决（校记谱系续枚：V093 单枚最小形态/V097 两枚异形/此存储择枝）。

**底本回环第二例（V109 首例）**：页注 ↑[[全唐詩/卷147#新年作|全唐詩·卷147]] 链在且卷在
（fetch 在册恰一行 vol147.txt 5624 chars）——但卷147 是 transclusion 骨架（==[[×143+{{:×146、
诗本体五针全零断言）：{{:新年作 (劉長卿)}} 指回的就是选本页指上去的那张纸。链两头同一张纸。
补立单源 source-quantangshi-147（第十七例——V109 卷115 同型）。

**两唐书零名·卷首有全传（判例）**：「劉長卿」史部快照**零名**断言（qts53/tj0/hist0/ws11 词账——
 snapshot 域断言：卷只抓了这些，零面不证全史无传）；全传活在御定全唐詩卷147 卷首：字文房、
河間人、開元二十一年進士、吳仲孺誣奏貶潘州南邑尉、終隨州刺史——集部卷首存全传（V109 传面
在集部升全格）。名望面同段：權德輿{{另|嘗|常}}謂爲五言長城+皇甫湜「已呼宋玉爲老兵」——
五言長城/老兵 qts恰一/tj0/hist0/ws0 断言。

**潘州同词异域（坐标判例）**：诗的贬所账在卷首传（貶潘州南邑尉）；通鑑里潘州恰一枚且只在
開元元年誅竇懷貞谋 lists 的籍貫注夹行：「皎，謨之曾孫；令問，靖弟客師之孫；守一，仁皎之子；
力士，潘州人也」——同一地名两世界：贬官在那儿待罪，宦官在那儿出生。坐标对照不坐实。
潘州 qts1/tj1/hist1/ws0 断言。

KNOWN 零如实记录第六十七例。单源补立第十七例（一枚新建——回滚恰删一枚）。

用法: python3 -I emit_v111.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '新年作__劉長卿_.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V147 = SNAP.qts['vol147.txt']
TJ210 = SNAP.tj['tj-210.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>\n鄉心新歲切', '從今又幾年。\n</poem>',
                        'ws 选本页 <poem> 八行标点面（含第 7 句校记框——锚各恰一）')
WS_UP = slice_between(WS, '↑ [[全唐詩/卷147', '全唐詩·卷147]]',
                      'ws 页注 ↑底本锚面（自证 卷147——链在凭证在生成段）')
V147_ANCHOR = slice_between(V147, '==[[新年作 (劉長卿)|新年作]]==', '{{:新年作 (劉長卿)}}',
                            '卷147 题锚+收录锚对（回环另一头——恰一）')
TJ_LIAN = slice_between(TJ210, '皎，謨之曾孫', '力士，潘州人也。',
                        '通鑑開元元年 誅竇謀 lists 籍貫注夹行（潘州恰一枚在宦官籍——window 開元断言）')
V147_BIO = slice_between(V147, '劉長卿，字文房', '今編詩五卷。',
                         '卷147 卷首全传面（字文房…吳仲孺誣奏貶潘州…終隨州刺史…五言長城…老兵——恰一）')

# ---------- V018 存储面重建（八行律诗：存储==剥框取第一枝断言） ----------
def _stored(work):
    rows = re.findall(rf"SELECT 'text-work-{work}-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
    if len(rows) != 8:
        raise SystemExit(f'V018 {work} 存储面不是八行——存储面账须重估')
    return [c for _, c in sorted(rows, key=lambda x: int(x[0]))]
_st = _stored('t300-097')
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))
if _sel[96]['title'] != '新年作' or _sel[96]['author'] != '劉長卿':
    raise SystemExit('选本 97 题面/作者面变了——本迁移地基须重估')
if [''.join(_st[i:i + 2]) for i in range(0, 8, 2)] != _sel[96]['paragraphs']:
    raise SystemExit('存储两两相连 != 选本 json[96] 四段——存储即选本断言失效')
_wface = re.search(r'<poem>\n(.*?)\n</poem>', WS, re.S).group(1)
if WS.count('{{另|') != 1:
    raise SystemExit('本页校记框恰一枚账变了——择枝判例地基须重估')
if '已{{另|是|似}}長沙傅' not in _wface:
    raise SystemExit('第 7 句两读框面变了——存储取第一枝断言须重估')
_strip = re.sub(r'\{\{另\|([^|]+)\|[^}]*\}\}', r'\1', _wface)
_half = [p.strip() for ln in _strip.splitlines() for p in re.split(r'(?<=，)|(?<=。)', ln) if p.strip()]
if _half != _st:
    raise SystemExit('剥框拆半不再与存储八行逐字全同——存储取第一枝断言失效')

# ---------- 回环机器断言（链在且卷在·骨架本体零枚） ----------
if SNAP.fetch.count('vol147.txt 5624 chars') != 1:
    raise SystemExit('卷147 fetch 在册恰一行账变了——链在凭证失效')
if '卷147: FAILED both name forms' in SNAP.fetch:
    raise SystemExit('卷147 竟有 FAILED 行——链在断言须重估')
if 'vol147.txt' not in SNAP.qts:
    raise SystemExit('vol147 不在快照——回环断言失效')
if V147.count('==[[') != 143 or V147.count('{{:') != 146:
    raise SystemExit('卷147 骨架锚账（==[[×143/{{:×146）变了——体骨架断言须重估')
for _w in ('鄉心新歲切', '天畔獨潸然', '老至居人下', '嶺猨同旦暮', '從今又幾年'):
    if V147.count(_w) != 0:
        raise SystemExit(f'卷147 本体针「{_w}」非零——本体零枚断言须重估')
if V147.count('新年作') != 3:
    raise SystemExit('卷147 新年作恰三见账变了（题锚两见+收录锚一见）')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
_allws = ''.join(SNAP.ws.values())
# ① 人名账：劉長卿 qts53/tj0/hist0/ws11——两唐书快照零名
if _allq.count('劉長卿') != 53 or _alltj.count('劉長卿') != 0 or _hist.count('劉長卿') != 0 or _allws.count('劉長卿') != 11:
    raise SystemExit('「劉長卿」词账（qts53/tj0/hist0/ws11）变了——两唐书零名断言须重估')
# ② 题面词账：新年作 ws2/qts6/tj0/hist0
if _allws.count('新年作') != 2 or _allq.count('新年作') != 6 or _alltj.count('新年作') != 0 or _hist.count('新年作') != 0:
    raise SystemExit('「新年作」词账（ws2/qts6/tj0/hist0）变了——题面账须重估')
# ③ 長沙傅 恰一在页
if _allws.count('長沙傅') != 1 or _allq.count('長沙傅') != 0 or _alltj.count('長沙傅') != 0 or _hist.count('長沙傅') != 0:
    raise SystemExit('「長沙傅」恰一账变了——用典面只在诗页断言须重估')
# ④ 潘州同词异域账
if _allq.count('潘州') != 1 or _alltj.count('潘州') != 1 or _hist.count('潘州') != 1 or _allws.count('潘州') != 0:
    raise SystemExit('「潘州」词账（qts1/tj1/hist1/ws0）变了——同词异域断言须重估')
if _alltj.count('力士，潘州人也') != 1:
    raise SystemExit('通鑑「力士，潘州人也」恰一账变了——WORLD 引证地基失效')
# ⑤ 名望面恰一账
for _w in ('五言長城', '宋玉爲老兵', '吳仲孺'):
    if _allq.count(_w) != 1 or _alltj.count(_w) != 0 or _hist.count(_w) != 0 or _allws.count(_w) != 0:
        raise SystemExit(f'「{_w}」恰一账（qts1/tj0/hist0/ws0）变了——卷首名望面断言须重估')
# ⑥ 天畔词账
if _allws.count('天畔') != 1 or _alltj.count('天畔') != 0 or _hist.count('天畔') != 0:
    raise SystemExit('「天畔」词账（ws1/tj0/hist0）变了——诗语零史面断言须重估')
# ⑦ 装置闭域账
if _allws.count('| notes    ={{Textquality|75%}}↑') + _allws.count('| notes    = {{Textquality|75%}}↑') < 80:
    raise SystemExit('notes-↑底本锚式闭域账变了——只登账断言须重估')

# ---------- 通鉴窗口断言 ----------
window(TJ210, TJ_LIAN, '開元')

# ---------- 前提全库查重 ----------
PREM = Premises(exclude_prefixes=('V111',))

for _premise, _needle, _want, _mode in (
        ('097 存储句读式在册(V018 一引——零重开前提)', '鄉心新歲切，……從今又幾年。', ['V018'], 'excerpt'),
        ('097 页源已立(V018 页面路立——复用零新建)', 'source-ws-t300-097', None, 'whole'),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None, 'whole'),
        ('署名人物面已立(V018 立 PENDING——照登零重开)', 'person-tang-liu-changqing', None, 'whole'),
        ('长沙傅面在 V018 存储句(V018 域——用典只登不重开)', '已是長沙傅，', ['V018'], 'whole'),
        ('本迁移 content id 未立前提', 'bg-097-scene', [], 'whole')):
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        PREM.must_be_first(_premise, _needle)
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 面首行针(域空首引——存證)', '<poem>\n鄉心新歲切'),
        ('ws 校记框针(域空首引——择枝判例)', '已{{另|是|似}}長沙傅'),
        ('ws ↑底本锚针(域空首引——链在凭证)', '↑ [[全唐詩/卷147'),
        ('卷147 题锚针(域空首引——回环另一头)', '==[[新年作 (劉長卿)|新年作]]=='),
        ('卷147 卷首全传针(域空首引——集部全传判例)', '劉長卿，字文房'),
        ('卷147 诬奏针(域空首引——贬所账)', '吳仲孺誣奏'),
        ('卷147 名望针(域空首引——五言長城)', '謂爲五言長城'),
        ('卷147 老兵针(域空首引——名望对句)', '已呼宋玉爲老兵'),
        ('通鑑 籍貫注针(域空首引——潘州异域面)', '皎，謨之曾孫'),
        ('通鑑 潘州籍针(域空首引——存證)', '力士，潘州人也')):
    PREM.must_be_first(_first, _needle)

# ---------- 四层背景正文 ----------
BG = {
    'bg-097-scene':
        '**存储取校记第一枝（判例）**：页面第 7 句「已{{另|是|似}}長沙傅」页上带两读（本页校记框'
        '恰一枚断言）；V018 存储面「已是長沙傅」——**剥框取第一枝后拆半==存储八行逐字节全同**断言'
        '（存储面账在生成段重建——数据库的选择可见；照登选择，不裁决是/似——校记谱系续枚：V093 单枚'
        '最小形态/V097 两枚异形/此存储择枝）；「長沙傅」全库**恰一**只在此页断言（qts/tj/hist 全零——'
        '用典活在诗页上）；V018 句读式在册零重开不碰——**正文第二引第五十九例**。八行律诗形制 '
        '**2/2/2/2**——新年作于天畔，「切」字在第一句',
    'bg-097-city':
        '**底本回环第二例（V109 首例）**：页注自书 ↑[[全唐詩/卷147#新年作|全唐詩·卷147]] 恰一入引'
        '断言；fetch 卷147 在册恰一行（vol147.txt 5624 chars——与 V110 卷131 FAILED 态相反：链在且卷在）；'
        '但卷147 是 transclusion 骨架——==[[×143+{{:×146 断言+诗本体五针全零断言：{{:新年作 (劉長卿)}} '
        '指回的就是选本页指上去的那张纸——**链两头同一张纸**（断链谱系的反面：V109 首例此第二例）；'
        '**补立单源 source-quantangshi-147（第十七例——V109 卷115 同型）**：回滚恰删这一枚，其余复用源'
        '零删除断言',
    'bg-097-world':
        '**潘州同词异域（坐标判例）**：诗的贬所账不在诗里在卷首传（貶潘州南邑尉——PERSON 层入引）；'
        '通鑑里潘州恰一枚且只在開元元年誅竇懷貞谋 lists 的**籍貫注夹行**：「皎，謨之曾孫；令問，靖弟'
        '客師之孫；守一，仁皎之子；力士，潘州人也」入引断言（window 開元断言·恰一断言·只立该段纪年）——'
        '同一地名两世界：贬官在那儿待罪，宦官在那儿出生；**坐标对照不坐实**：高力士的籍贯不是诗的注脚。'
        '词账：潘州 qts1（卷首传）/tj1（籍注）/hist1/ws0 断言（四域各一各事——同词异域不挪不并）；'
        '「天畔」ws1/tj0/hist0 断言——天畔是诗语，史部没有这个词。系年第八十六次判决：本诗零窗口立年——'
        '卷首传有贬历而诗不系年——**零铸造不变量**',
    'bg-097-person':
        '**两唐书零名·卷首有全传（判例）**：「劉長卿」词账 qts恰53/tj全零/**hist 快照零名**/ws恰11 断言——'
        '两唐书（快照域）里没有这个人一个字（诚实边界：卷只抓了这些，零面不证全史无传）；他的全传活在'
        '御定全唐詩卷147 **卷首**：「劉長卿，字文房，河間人。開元二十一年進士……鄂岳觀察使吳仲孺誣奏，'
        '貶潘州南邑尉……終隨州刺史」入引断言——集部卷首存全传（V109 传面在集部升全格）；名望面同段：'
        '「權德輿{{另|嘗|常}}謂爲五言長城」+皇甫湜「詩未有劉長卿一句，已呼宋玉爲老兵」入引断言——'
        '五言長城/老兵各恰一/tj0/hist0/ws0 断言（批评也活在卷首上）。署名 person-tang-liu-changqing '
        'V018 已立 PENDING 照登零重开断言。KNOWN 零如实记录第六十七例（audit 反向断言）',
}

BG_LINES = {'bg-097-scene': (1, 2), 'bg-097-city': (3, 4),
            'bg-097-world': (5, 6), 'bg-097-person': (7, 8)}
BG_AUDIENCE = {'bg-097-scene': 'PRIMARY', 'bg-097-city': 'JUNIOR',
               'bg-097-world': 'SENIOR', 'bg-097-person': 'JUNIOR'}
BG_TITLES = {
    'bg-097-scene': '眼前：这一句页上留了两个读法',
    'bg-097-city': '这条链：往上指到底本是同一张纸',
    'bg-097-world': '这个天下：同一个地名两种命',
    'bg-097-person': '这个人：史书没有他，卷首有他',
}
CLAIMS = {
    'claim-bg-097-scene': ('FACT', 'LIKELY',
        '存储择枝判例：页第 7 句两读框恰一枚断言+剥框取第一枝拆半==存储八行逐字全同断言（照登选择不裁决）；'
        '長沙傅全库恰一只在此页断言；V018 句读式在册零重开——正文第二引第五十九例；八行律诗 2/2/2/2'),
    'claim-bg-097-city': ('FACT', 'LIKELY',
        '底本回环第二例：页 ↑卷147 锚恰一入引+fetch 在册恰一行（与 V110 FAILED 态相反）+卷147 骨架 '
        '143/146 锚+本体五针全零断言（{{:指回选本页——链两头同一张纸）；补立单源 source-quantangshi-147'
        '（第十七例——V109 同型）——回滚恰删一枚其余零删除'),
    'claim-bg-097-world': ('FACT', 'LIKELY',
        '潘州同词异域坐标判例：通鑑潘州恰一枚在開元元年籍貫注夹行入引（window 開元·只立该段纪年）——'
        '贬官待罪处即宦官出生处，坐标对照不坐实断言；潘州 qts1/tj1/hist1/ws0 各一各事断言；天畔 '
        'ws1/tj0/hist0 诗语零史面断言；系年第八十六次判决·卷首传有贬历而诗不系年·零铸造不变量'),
    'claim-bg-097-person': ('FACT', 'LIKELY',
        '两唐书零名判例：劉長卿 qts恰53/tj0/hist快照0/ws11 断言（snapshot 域诚实边界）；集部卷首全传'
        '入引断言（字文房…吳仲孺誣奏貶潘州…終隨州刺史——V109 传面升全格）；名望面入引（權德輿五言長城/'
        '皇甫湜老兵——各恰一/tj0/hist0/ws0）；署名 PENDING 照登零重开；KNOWN 零如实记录第六十七例'),
}
CITATIONS = [
    ('claim-bg-097-scene', 'source-ws-t300-097',
     '选本页 <poem> 八行标点面（第 7 句带两读框「已{{另|是|似}}長沙傅」——择枝判例硬卡；剥框拆半=='
     '存储八行断言在生成段；長沙傅全库恰一断言在生成段；页源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-097-city', 'source-ws-t300-097',
     '页注 ↑底本锚面（↑[[全唐詩/卷147#新年作|全唐詩·卷147]]——链在且卷在自证恰一；fetch 在册恰一行与'
     '骨架本体零枚账在生成段）',
     WS_UP),
    ('claim-bg-097-city', 'source-quantangshi-147',
     '卷147 题锚+收录锚对（==[[新年作 (劉長卿)|新年作]]==+{{:新年作 (劉長卿)}}——回环另一头恰一；'
     '骨架 143/146 断言在生成段；本源本迁移补立（第十七例））',
     V147_ANCHOR),
    ('claim-bg-097-world', 'source-zizhi-tongjian-events',
     '通鑑開元元年 誅竇謀 lists 籍貫注夹行（「皎，謨之曾孫……力士，潘州人也」——潘州恰一枚在宦官籍；'
     'window 開元断言·只立该段纪年；与诗的贬所只作坐标对照不坐实断言；本源 V015 已立——复用零新建）',
     TJ_LIAN),
    ('claim-bg-097-person', 'source-quantangshi-147',
     '卷147 卷首全传面（字文房·河間人·開元二十一年進士·吳仲孺誣奏貶潘州南邑尉·終隨州刺史+權德輿'
     '五言長城+皇甫湜老兵对句——全传+名望两面同段合引；两唐书快照零名词账在生成段——集部存传不升格'
     '为正史；本源本迁移补立）',
     V147_BIO),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 92 首·八行律诗 **2/2/2/2**——n=8）；史实句均有逐字引证；'
                 '**存储取校记第一枝（判例）**：页第 7 句「已{{另|是|似}}長沙傅」两读框恰一枚——剥框取'
                 '第一枝拆半==存储八行逐字全同断言（照登选择不裁决是/似——校记谱系续枚 V093/V097/此）；'
                 '長沙傅全库恰一只在此页断言；**底本回环第二例（V109 首例）**：页 ↑卷147 锚入引+fetch '
                 '在册恰一行（链在且卷在——与 V110 FAILED 态相反）+卷147 骨架 143/146 锚+诗本体五针全零'
                 '断言——{{:指回选本页：链两头同一张纸；**补立单源 source-quantangshi-147（第十七例——'
                 'V109 同型）**——回滚恰删一枚；**潘州同词异域**：通鑑潘州恰一枚在開元元年籍貫注夹行'
                 '（力士，潘州人也——window 開元·只立该段纪年）对卷首传貶潘州——贬官待罪处即宦官出生处，'
                 '坐标对照不坐实（潘州 1/1/1/0；天畔 ws1/tj0/hist0 诗语零史面）；系年第八十六次判决·'
                 '卷首传有贬历而诗不系年·零铸造不变量；**两唐书零名·卷首有全传（判例）**：劉長卿 '
                 'qts恰53/tj0/hist快照0/ws11 断言（snapshot 域诚实边界）——全传在御定卷147 卷首入引'
                 '（字文房…誣奏貶潘州…終隨州刺史）+名望面（五言長城/老兵各恰一）——V109 传面在集部'
                 '升全格；署名 PENDING 照登；正文第二引第五十九例零重开；KNOWN 零如实记录第六十七例'
                 '（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'The "New Year" (work-t300-097, Liu Changqing) background layers (stage-D poem 92; eight-line regulated verse, bgline 2/2/2/2). Dating verdict eighty-sixth: zero windows for the poem — the prefatory biography lists a demotion, the poem borrows no year — zero minting. THE ARCHIVE TOOK THE FIRST BRANCH (precedent): line 7 on the page reads 已{{另|是|似}}長沙傅 — two readings, one frame (exactly one frame on this page, asserted); V018 stored 已是長沙傅, and stripping the frame and splitting gives byte-identical storage for all eight lines — the database\'s choice is visible on the record; registered, not adjudicated (collation genealogy: single mark V093, two faces V097, storage-branch this). THE CIRCLE CLOSES AGAIN (second after V109): the page points up to juan-147, and unlike juan-131 in V110 this volume is in the snapshot (exactly one fetch line, 5624 chars) — yet it is a transclusion skeleton (143 title anchors + 146 inclusion anchors asserted, zero poem-body tokens asserted): {{:新年作 (劉長卿)}} points back at the very page that points up to it. Both ends of the chain are the same paper. One new source enthroned (seventeenth single-source instance; rollback deletes exactly this one). PAN-ZHOU, SAME WORD, OTHER WORLDS: the tongjian holds exactly one Pan-zhou, in a 開元 1 genealogy aside among the plotters against the princess — Gao Lishi is a man of Pan-zhou (window, only that segment dated); the biography in the anthology-preface says the poet was demoted to a pan-zhou lie尉 — demoted officer waits there, palace eunuch born there; coordinates side by side, never glued; ledgers 潘州 1/1/1/0, 天畔 ws1/tj0/hist0 (the poem-word has no history face). NO ENTRY IN THE TWO TANG HISTORY SNAPSHOTS, A FULL BIOGRAPHY AT THE HEAD OF THE VOL(U)ME (precedent): 劉長卿 53/0/0/11 machine-asserted (honest boundary: snapshot domain only); the full biography lives in the quantangshi volume-head (courtesy name Wenfang, a man of Hejian, jinshi 733, slandered by Wu Zhongru, demoted, died Sui-zhou prefect) with Quan Deyu\'s "wall of five-character lines" and Huangfu Shi\'s "before one line of Liu Changqing is in hand, one already calls Song Yu an old soldier" — criticism too lives at the volume head (V109\'s collected-works biography face, upgraded to full). Person node PENDING since V018. Body use-ceiling fifty-ninth. KNOWN zero honestly recorded (sixty-seventh instance).'


def build():
    L = []
    A = L.append
    A("""-- V111：《新年作》(work-t300-097·劉長卿) 四层背景（阶段 D 第 92 首·存储择枝·底本回环第二例·卷首全传）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V110 已执行
--       （work-t300-097 与其 text-work-t300-097-ws 八行（version_code=ws-raw——V018 立此诗走**页面路**：
--       页源 source-ws-t300-097 已 V018 立（复用）；
--       claim-t300-097-text 之 KNOWN 句读式「鄉心新歲切，……從今又幾年。」在册零重开不碰——
--       本迁移引页面原面（带两读框）不引句读式；
--       source-zizhi-tongjian-events（V015 立——复用開元元年籍貫注面）；
--       person-tang-liu-changqing（V018 立——PENDING 照登零重开）；
--       **本迁移补立一枚 source-quantangshi-147（第十七例——V109 卷115 同型：维基文库卷页骨架）**；
--       判例在册句（V018 诸句读式、V093/V097 校记诸面、V101–V110 诸面——只对照不重开）。
--
-- 数据源（可复现）：emit_v111.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/新年作__劉長卿_.txt（<poem> 八行带框面+↑卷147 锚面——两面对入引）
--   +全唐詩 vol147（卷首全传面+题锚/收录锚对——回环另一头+体骨架 143/146+本体五针全零断言）
--   +通鑑 tj-210（開元元年 籍貫注夹行力士潘州面——window 開元断言）
--   +选本 json（第 97 首）+V018 存储面重建（剥框取第一枝拆半==存储八行）
--   +fetch.log（vol147 在册恰一行——链在凭证；与 V110 卷131 FAILED 态成对照）
--   +负证（劉長卿 qts53/tj0/hist0/ws11·新年作 ws2/qts6/tj0/hist0·長沙傅恰一在页·潘州 1/1/1/0·
--   力士潘州人也恰一·五言長城/老兵/吳仲孺 各恰一/tj0/hist0/ws0·天畔 ws1/tj0/hist0）
--   +既有迁移引文域逐句查重——在册零重开、复用源在册前提、bg id 未立前提全部生成时断言。
--   **系年第八十六次判决**：本诗零窗口立年——卷首传有贬历，诗不借——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（SCENE 带框八行面；CITY ↑锚面+卷147 锚对；
--   WORLD 籍貫注面；PERSON 卷首全传面）+ 4 background_line（八行律诗 **2/2/2/2**：scene→1,2
--   city→3,4 world→5,6 person→7,8，绑 text-work-t300-097-ws 的 8 行）+ **一枚新建 source**
--   （source-quantangshi-147——第十七例）+ 不碰 poetry_text_line。
-- 不做：**不裁决是/似**（照登 V018 择枝）；**不给诗铸 time.span、不写 event.name、不挂
--   written_during、零 poetry_relation 行**——见下；**不把卷首传升格为正史**（两唐书零名是快照域
--   事实，全传是集部事实，各归各账）；**不重开 V018 句读式**。
--
-- 诚实边界（这首的边界是「诗在两个读法之间，传记在正史外面，地名在两部书里各活各的」）：
--   * **择枝不裁决**：是/似两读——V018 取了第一枝，本迁移照登其选择；不判哪个对；
--   * **回环不猜因**：骨架卷是文库的收录方式——不猜为什么不放正文，只登账；
--   * **零名有域**：hist 零名只在快照域成立——不据快照断言全史无传；
--   * **异域不挪**：潘州在四域各一枚各一事——不把宦官籍贯挪成诗的背景，也不把贬历挪进通鑑；
--   * KNOWN 零如实记录（第六十七例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V110
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 110，不含 111
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-097-%';             -- 空
--   SELECT id FROM poetry_source WHERE id='source-quantangshi-147';     -- 空（本迁移补立）
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-097',
--     'source-zizhi-tongjian-events');                                  -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-097-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-097-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-097';                                  -- 8（2/2/2/2 绑八行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-097-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_citation WHERE claim_id LIKE 'claim-bg-097-%';  -- 5
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-097'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-097';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-097-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V111_rollback.sql（按 id 全枚举删除；**恰删一枚 source（source-quantangshi-147——
--   本迁移补立）**；ws-t300-097/tongjian-events 系 V018/V015 所立——绝不删；
--   work-t300-097 本体及其 text_line 是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：一枚新建（source-quantangshi-147——第十七例；余皆复用） ----------')
    NEW_SOURCES = [{
        'id': 'source-quantangshi-147',
        'title': '全唐詩·卷147（維基文庫卷页——快照内为 transclusion 骨架）',
        'author': None,
        'edition': '全唐詩卷一百四十七（维基文库卷页；快照 vol147.txt 5624 chars——143 个==[[标题锚+146 个{{: 收录锚，诗文本体零枚——正文各在独立页上；卷首存劉長卿全传与名望语）',
        'url': 'https://zh.wikisource.org/wiki/全唐詩/卷147',
        'rights_note': '御定全唐詩为公有领域古籍；维基文库卷页为整理层（骨架+卷首小传），录入本本身可能需据扫描版校对，核验状态保持 PENDING。',
        'verification_status': 'PENDING',
        'source_kind': 'POETRY_COLLECTION_VOL',
        'reliability': 'MEDIUM'}]
    A(guard('poetry_source', ['id', 'title', 'author', 'edition', 'url', 'rights_note',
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
            background_rows(BG, 'work-t300-097',
                            {'bg-097-scene': 'SCENE', 'bg-097-city': 'CITY',
                             'bg-097-world': 'WORLD', 'bg-097-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 带框八行面；CITY ↑锚面+卷147 锚对；WORLD 籍貫注面；PERSON 卷首全传面） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（八行律诗 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-097-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(111, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        111, BG, CLAIMS, ['source-quantangshi-147'],
        ['-- V111 精确回滚：只删 V111 插入的行（id 全枚举）。**恰删一枚 source（source-quantangshi-147——',
         '-- 本迁移补立之卷页源）**；ws-t300-097/tongjian-events 系 V018/V015 所立——绝不删；',
         '-- work-t300-097 本体及其 text_line 都是 V018 的行，绝不删。'])


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_UP, V147_ANCHOR, TJ_LIAN, V147_BIO]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：带框八行面入引+句读式零重开
    s_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-097-scene')
    if '鄉心新歲切' not in s_ex or '從今又幾年' not in s_ex:
        bad.append('SCENE <poem> 面未入引文（八行面判例硬卡）')
    if '已{{另|是|似}}長沙傅' not in s_ex:
        bad.append('SCENE 两读框面未入引文（择枝判例硬卡）')
    if '鄉心新歲切，……從今又幾年。' in cited:
        bad.append('V018 句读式重开了——本迁移引带框原面不引句读式')
    # CITY：↑锚+骨架锚对入引
    c_exs = [ex for c, s, _, ex in CITATIONS if c == 'claim-bg-097-city']
    if not any('全唐詩/卷147' in e and '全唐詩·卷147]]' in e for e in c_exs):
        bad.append('CITY ↑底本锚面未入引文（链在判例硬卡）')
    if not any('{{:新年作 (劉長卿)}}' in e for e in c_exs):
        bad.append('CITY 卷147 骨架锚对未入引文（回环第二例硬卡）')
    # WORLD：籍貫注面入引+旧面零重开
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-097-world')
    if '力士，潘州人也' not in w_ex or '皎，謨之曾孫' not in w_ex:
        bad.append('WORLD 籍貫注面未入引文（同词异域硬卡）')
    if '終南僧' in cited or '仕宦之疾徑' in cited:
        bad.append('V110 终南诸面重开了——各归各账')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-097-world')
    if '坐标' not in w_loc or '只立' not in w_loc:
        bad.append('WORLD locator 须含「坐标对照」+「只立该段纪年」声明')
    # PERSON：卷首全传+名望面入引
    p_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-097-person')
    if '吳仲孺誣奏' not in p_ex or '終隨州刺史' not in p_ex:
        bad.append('PERSON 卷首全传面未入引文（集部存传硬卡）')
    if '五言長城' not in p_ex or '宋玉爲老兵' not in p_ex:
        bad.append('PERSON 名望面未入引文（卷首批评硬卡）')
    if '一作王建詩' in cited or '一作祖詠詩' in cited:
        bad.append('V107/V109 一作诸面重开了——互指不引')
    # 一枚新建 source（正反断言；复用源零删除）
    check_sources(sql, rb, ['source-quantangshi-147'],
                  ('source-ws-t300-097', 'source-zizhi-tongjian-events'), bad)
    # 判例只引不重开
    check_not_reopen(cited, (
        '鄉心新歲切，……從今又幾年。',              # V018 097 句读式（本迁移引带框原面）
        '終南陰嶺秀，……城中增暮寒。',              # V018/V110 157
        '寥落古行宮，……閑坐說玄宗。',              # V018/V107/V108
        '客路青山外，……歸雁洛陽邊。',              # V018/V109 052
        '昔日戲言身後意，……貧賤夫妻百事哀。',      # V018/V106 045
        '雲母屏風燭影深，……碧海青天夜夜心。',      # V018/V104 028
        '北斗七星高，……不敢過臨洮。',              # V018/V105 048
        '一作王建詩',                              # V107 页注一作面
        '一作祖詠詩',                              # V109 疑面
        '《河嶽英靈集》題作《江南意》',            # V109 整本异文面
        '↑ [[全唐詩/卷115#次北固山下',              # V109 上指锚面（本迁移上指 147 不撞）
        '=== [[次北固山下]] ===',                   # V109 骨架锚
        '↑ [[全唐詩/卷131',                         # V110 FAILED 态锚面
        '有司試此題',                              # V110 注事面
        '曰意盡。',                                # V110 意盡面
        '此乃仕宦之疾徑耳',                        # V047/V054 引尽——对后来关闭
        '尚書左丞盧藏用指終南山謂承禎曰',          # V047 疾徑全片
        '李訓素與終南僧宗密善',                    # V110 投宗密面
        '故弗得而述云',                            # V110 史家自白面
        '{{另|嫦|常}}娥',                          # V104
        '{{另|皆|都}}',                            # V106
        '{{另|春怨|伊州歌}}',                      # V077
        '一作伊州歌',                              # V077
        '曙字文初，',
        '崔顥者，登進士第。',), bad)
    check_shape(BG_LINES, {'bg-097-scene': (1, 2), 'bg-097-city': (3, 4),
                           'bg-097-world': (5, 6), 'bg-097-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-097-ws', 8, bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-097',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '存储取校记第一枝',       # SCENE 判例
        '剥框取第一枝后拆半',     # SCENE 断言语
        '照登选择，不裁决',       # SCENE 边界
        'V093 单枚',              # SCENE 谱系
        'V097 两枚异形',          # SCENE 谱系
        '正文第二引第五十九例',   # SCENE
        '底本回环第二例',         # CITY 判例
        '在册恰一行',             # CITY 链在
        '链两头同一张纸',         # CITY 判例语
        '第十七例',               # CITY 源账
        '同词异域',               # WORLD 判例
        '力士，潘州人也',         # WORLD 入引语
        '籍貫注夹行',             # WORLD 判例语
        '贬官在那儿待罪',         # WORLD 坐标语
        '坐标对照不坐实',         # WORLD
        '第八十六次判决',         # WORLD
        '天畔是诗语',             # WORLD 词账语
        '两唐书零名',             # PERSON 判例
        '快照域',                 # PERSON 诚实边界
        '卷首有全传',             # PERSON 判例语（summary 亦有——BG 正文须含）
        '集部卷首存全传',         # PERSON
        '升全格',                 # PERSON V109 谱系
        '五言長城',               # PERSON 名望
        'KNOWN 零如实记录第六十七例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 111, bad)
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
              '**存储择枝**（两读框恰一枚+剥框拆半==存储八行逐字全同机器断言+校记谱系三层齐（V093 单枚/'
              'V097 异形/此择枝）+照登不裁决声明）；**底本回环第二例**（↑锚入引+fetch 在册恰一+卷147 骨架 '
              '143/146+本体五针全零机器断言+链两头同一张纸——与 V109 首例成对）；**补立单源**（source-'
              'quantangshi-147 第十七例——回滚恰删一枚断言）；**潘州同词异域**（通鑑恰一枚在籍貫注夹行入引 '
              'window 開元断言+1/1/1/0 四域各一各事断言+坐标对照声明入 locator+天畔诗语零史面断言）；'
              '**两唐书零名·卷首全传**（劉長卿 53/0/0/11 机器断言+卷首全传+名望面入引断言+五言長城/老兵/'
              '吳仲孺 各恰一断言+snapshot 域诚实边界）；V018 句读式零重开断言；装置闭域登账；负证机器复查'
              '七层（人名账+题面账+用典恰一+地名异域+名望恰一+诗语零史面+闭域，快照变动即中止）；前提全库'
              '查重硬卡六件（097 句读式域[V018]/页源在册/tj 源在册/person 在册/長沙傅存储句域[V018]/bg id '
              '未立）+十首引句零域断言；八行律诗 **2/2/2/2** 形制断言；零 KNOWN 反向断言；幂等/宽度/主键/'
              '版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
