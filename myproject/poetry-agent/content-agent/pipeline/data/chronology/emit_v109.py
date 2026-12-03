#!/usr/bin/env python3
"""阶段 D 第 90 首：生成 V109——《次北固山下》(work-t300-052, 王灣·V018 已立·页面路) 四层背景。

**整本异文在注（判例）**：页内 {{*| 注整抄《河嶽英靈集》题作《江南意》的**整首另一本**——
六句与主文不同（潮平兩岸**失**/風正**數**帆懸 vs 闊/一），一联全同（海日生殘夜，江春入舊年——
页内恰两见机器断言）。异本六句全 qts 零面断言——**这一整本只活在页注里**。异文谱系续枚：
V099 裸面变体/V105 異句在他书引诗里/V109 整本在页注里。

**底本回环（判例）**：页 notes 上指 ↑[[全唐詩/卷115#…]]；卷115 在册（fetch 恰一行 1994 chars），
但快照里的卷115 是** transclusion 骨架**——24 个 === 锚+24 个 {{: 收录锚、诗文本体零枚断言
（客路/綠水/潮平/歸雁 卷内全零）——卷{{:次北固山下}}指回的就是这张页。**页指卷、卷引页**：
底本与选本在同一份快照里互为镜像。本源补立（source-quantangshi-115 零域——第十六例单源补立）。

**名句入史面 + 兵场北固**：全唐詩卷115 王灣小传自己引「其『海日生殘夜，江春入舊年』之句，
當時稱最。張說手題於政事堂…令爲楷式」——联句 qts 恰一（只在小传）断言：诗被选本当代品评为楷式。
通鑑上元元年：「李峘辟北固為兵場，插木以塞江口」+「設疑兵於瓜洲」（window 上元·各恰一）——
同一座北固山，诗里潮平一帆，史里插木塞江。坐标对照不坐实。

KNOWN 零如实记录第六十五例。八句律诗 bgline 2/2/2/2。

用法: python3 -I emit_v109.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '次北固山下.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V115 = SNAP.qts['vol115.txt']
TJ221 = SNAP.tj['tj-221.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>\n客路青山外', '歸雁洛陽邊。',
                        'ws 选本页 <poem> 主文四联标点面（锚各恰一；{{*| 注面不入此片——正文/注面分离断言）')
WS_ALT = slice_between(WS, '{{*|《河嶽英靈集》題作《江南意》', '惟向此中偏。}}',
                       'ws 页 {{*| 注整抄《江南意》别本面（题行+整首+模板收尾——恰一）')
WS_NOTES = slice_between(WS, '| notes    = {{Textquality|75%}}↑', '全唐詩·卷115]]',
                         'ws 页注面上指锚（75% 评级紧接 ↑[[全唐詩/卷115#…|全唐詩·卷115]]——恰一）')
V115_TITLE = slice_between(V115, '=== [[次北固山下]] ===', '{{:次北固山下}}',
                           'vol115 本诗收录锚对（=== 标题锚+{{: transclusion 锚——骨架判例硬面）')
V115_BIO = slice_between(V115, '== 王灣 ==', '令爲楷式。',
                         'vol115 王灣小传面（洛陽人…登先天進士第…名句品评至楷式——恰一）')
V115_ZU = slice_between(V115, '=== [[觀搊箏]] ===', '{{注|一作祖詠詩}}',
                        'vol115 觀搊箏 {{注|一作祖詠詩}} 面（卷内一作注在他诗——疑词不在此诗硬面）')
TJ_BG = slice_between(TJ221, '李峘辟北固為兵場，插木以塞江口', '設疑兵於瓜洲',
                      '通鑑上元元年 劉展之乱北固兵场面（辟北固為兵場+插木塞江+設疑兵瓜洲——window 上元）')

# ---------- V018 存储面重建（八句律诗：存储即选本 json 面断言） ----------
def _stored(work):
    rows = re.findall(rf"SELECT 'text-work-{work}-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
    if len(rows) != 8:
        raise SystemExit(f'V018 {work} 存储面不是八行——存储面账须重估')
    return [c for _, c in sorted(rows, key=lambda x: int(x[0]))]
_st52 = _stored('t300-052')
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))
if _sel[51]['title'] != '次北固山下' or _sel[51]['author'] != '王灣':
    raise SystemExit('选本 052 题面/作者面变了——本迁移地基须重估')
if [''.join(_st52[i:i + 2]) for i in range(0, 8, 2)] != _sel[51]['paragraphs']:
    raise SystemExit('存储两两相连 != 选本 json[51] 四段——存储即选本断言失效')
_main = re.search(r'<poem>\n(.*?)\n\{\{\*', WS, re.S).group(1)
_half = [p.strip() for ln in _main.splitlines() for p in re.split(r'(?<=，)|(?<=。)', ln) if p.strip()]
if _half != _st52:
    raise SystemExit('页面主文拆半不再与存储八行逐字全同——存储=页面主文断言失效')
if '{{*|' not in WS or '《河嶽英靈集》題作' not in WS:
    raise SystemExit('页注面不在——整本异文判例地基失效')

# ---------- 整本异文机器断言 ----------
_alt = WS[WS.index('{{*|《河嶽英靈集》'):WS.index('}}\n</poem>') + 2]
if WS.count('海日生殘夜，江春入舊年。') != 2:
    raise SystemExit('页内同联两见账变了——主文/别本全联同一断言失效')
for w in ('潮平兩岸失', '風正數帆懸', '南國多新意', '東行伺早天', '從來觀氣象'):
    if ''.join(SNAP.all_qts).count(w) != 0 or _alt.count(w) != 1:
        raise SystemExit(f'别本句「{w}」账变了——整本只活在页注断言须重估')
if ''.join(SNAP.all_qts).count('江南意') != 0 or ''.join(SNAP.all_tj).count('江南意') != 0:
    raise SystemExit('「江南意」他域账变了——别本题面零面断言须重估')
if '潮平兩岸闊' in _alt or '風正一帆懸' in _alt:
    raise SystemExit('主文句混入别本片——两本面分离断言失效')

# ---------- 底本回环机器断言 ----------
if SNAP.fetch.count('全唐詩/卷115 -> vol115.txt 1994 chars') != 1:
    raise SystemExit('fetch.log 卷115 在册行变了——底本在册断言失效')
if V115.count('{{:次北固山下}}') != 1 or V115.count('=== [[次北固山下]] ===') != 1:
    raise SystemExit('vol115 收录锚对账变了——骨架判例硬面失效')
if len(re.findall(r'=== \[\[', V115)) != 24 or V115.count('{{:') != 24:
    raise SystemExit('vol115 锚账（24/24）变了——骨架判例须重估')
for w in ('客路', '綠水', '潮平', '歸雁'):
    if V115.count(w) != 0:
        raise SystemExit(f'vol115 竟含诗体词「{w}」——卷面即骨架（本体零枚）断言须重估')
if '{{注|一作祖詠詩}}' not in V115 or V115.count('一作祖詠詩') != 1:
    raise SystemExit('vol115 一作面账变了——疑词不在此诗断言须重估')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
_allws = ''.join(SNAP.ws.values())
# ① 人名账：王灣只在集部一面+本页
if _allq.count('王灣') != 5 or _alltj.count('王灣') != 0 or _hist.count('王灣') != 0 or _allws.count('王灣') != 1:
    raise SystemExit('「王灣」词账（qts5/tj0/hist0/ws1）变了——传面在集部断言须重估')
if _allq.count('海日生殘夜，江春入舊年」之句') != 1 or _allws.count('海日生殘夜，江春入舊年。') != 2:
    raise SystemExit('联句账（qts恰一小传/ws恰两见）变了——名句入史面断言须重估')
# ② 地名账（两世坐标）
if _allq.count('北固') != 2 or _alltj.count('北固') != 2 or _hist.count('北固') != 1 or _allws.count('北固') != 2:
    raise SystemExit('「北固」词账（qts2/tj2/hist1/ws2）变了——两世坐标账须重估')
if _alltj.count('京口') != 5 or _alltj.count('潤州') != 44 or _hist.count('潤州') != 8:
    raise SystemExit('大词账（京口 tj5/潤州 tj44 hist8）变了——只登账断言须重估')
if _alltj.count('李峘辟北固為兵場，插木以塞江口') != 1 or _alltj.count('設疑兵於瓜洲') != 1:
    raise SystemExit('通鑑北固兵场面恰一账变了——WORLD 引证地基须重估')
# ③ 页装置闭域账
_c5lv = sum(1 for t in SNAP.ws.values() if '[[Category:五言律詩]]' in t)
_cqj = sum(1 for t in SNAP.ws.values() if '[[Category:千家詩]]' in t)
_ctang = sum(1 for t in SNAP.ws.values() if '{{唐朝作品}}' in t)
_cstar = sum(1 for t in SNAP.ws.values() if '{{*|' in t)
_chy = sorted(n for n, t in SNAP.ws.items() if '河嶽英靈' in t)
if _c5lv != 76 or _cqj != 26 or _ctang != 313 or _cstar != 41:
    raise SystemExit(f'ws 装置闭域账变了（五言律詩 {_c5lv}/千家詩 {_cqj}/唐朝作品 {_ctang}/{{{{*| {_cstar}）')
if len(_chy) != 3:
    raise SystemExit(f'河嶽英靈 引页账变了（{_chy}）——3 页闭域断言须重估')
# ④ 卷面装置闭域账
_noauth = sum(1 for t in SNAP.qts.values() if '| noauthor   = ' in t)
_75c = sum(1 for t in SNAP.qts.values() if '{{Textquality|75%}}{{Collection header' in t)
_zh1z = sum(1 for t in SNAP.qts.values() if '{{注|一作' in t)
if _noauth != 51 or _75c != 56 or _zh1z != 8:
    raise SystemExit(f'qts 卷面闭域账变了（noauthor {_noauth}/75%+Collection {_75c}/{{注|一作 {_zh1z}）')
if not V115.startswith('__NOTC__') or '{{注|一作' not in V115:
    raise SystemExit('vol115 卷头/注面账变了——卷面装置断言须重估')

# ---------- 通鉴窗口断言 ----------
window(TJ221, TJ_BG, '上元')

# ---------- 前提全库查重 ----------
PREM = Premises(exclude_prefixes=('V109',))

for _premise, _needle, _want, _mode in (
        ('052 存储句在册(V018 句读式一引——零重开前提)', '客路青山外，……歸雁洛陽邊。', ['V018'], 'excerpt'),
        ('052 页源已立(V018 页面路立——复用零新建)', 'source-ws-t300-052', None, 'whole'),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None, 'whole'),
        ('署名人物面已立(V018 立 PENDING——照登零重开)', 'person-tang-wang-wan', None, 'whole'),
        ('本迁移 content id 未立前提', 'bg-052-scene', [], 'whole')):
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        PREM.must_be_first(_premise, _needle)
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws 主文首针(域空首引——存储=页面主文)', '<poem>\n客路青山外'),
        ('ws 主文尾针(域空首引——存證·V018 存的是半句)', '鄉書何處達，歸雁洛陽邊。'),
        ('ws 整本异文题针(域空首引——江南意判例)', '{{*|《河嶽英靈集》題作《江南意》'),
        ('ws 异文尾针(域空首引——存證)', '惟向此中偏。}}'),
        ('ws 上指锚针(域空首引——底本回环判例)', '↑ [[全唐詩/卷115#次北固山下|全唐詩·卷115]]'),
        ('vol115 标题锚针(域空首引——骨架判例)', '=== [[次北固山下]] ==='),
        ('vol115 收录锚针(域空首引——回环另一半)', '{{:次北固山下}}'),
        ('vol115 小传针(域空首引——传面在集部判例)', '== 王灣 =='),
        ('vol115 楷式针(域空首引——名句品评)', '令爲楷式。'),
        ('vol115 一作针(域空首引——疑词不在此诗)', '{{注|一作祖詠詩}}'),
        ('通鑑 兵場针(域空首引——两世坐标)', '李峘辟北固為兵場'),
        ('通鑑 瓜洲针(域空首引——存證)', '設疑兵於瓜洲')):
    PREM.must_be_first(_first, _needle)

# ---------- 四层背景正文 ----------
BG = {
    'bg-052-scene':
        '**整本异文在注（判例）**：页 {{*| 注整抄《河嶽英靈集》题作《江南意》的**整首别本**——题行+十句'
        '入引断言；六句与主文异（潮平兩岸**失**/風正**數**帆懸 vs 闊/一）+全联同（海日生殘夜，江春入舊年'
        '页内**恰两见**断言）；异本句全 qts **零面**断言（南國多新意/東行伺早天/潮平兩岸失/風正數帆懸/'
        '從來觀氣象各零——**整本只活在页注里**）；江南意 qts0/tj0/hist0 题面零面断言。异文谱系续枚：'
        'V099 裸面变体/V105 異句在他书引诗里/**本迁移 整本在页注里**——异文的三个层级各有一判例。'
        '<poem> 主文面与注面分离断言（存储八行==主文拆半——注不入存储）；V018 句读式在册零重开不碰——'
        '**正文第二引第五十七例**。八句律诗形制 **2/2/2/2**',
    'bg-052-city':
        '**底本回环（判例）**：页注上指「↑ [[全唐詩/卷115#…|全唐詩·卷115]]」恰一入引断言；卷115 在册'
        '（fetch 恰一行 1994 chars 断言）——但快照里的卷115 是 **transclusion 骨架**：24 个 === 锚+24 个 '
        '{{: 收录锚断言，诗文本体**零枚**断言（客路/綠水/潮平/歸雁 卷内全零）——而 {{:次北固山下}} 指回的'
        '就是这张页。**页指卷、卷引页**：底本与选本在同一快照里互为镜像——断链谱系的反面：链不断，'
        '但链两头是同一张纸。本源**补立**（source-quantangshi-115 既往零域——单源补立第十六例；edition '
        '字段记骨架性质）。卷面装置闭域只登账：noauthor 空欄 51 卷/75%+Collection 56 卷/{{注|一作 8 卷；'
        '页装置账：{{*| 41 页/五言律詩 76 页/千家詩 26 页（V053/V076/V090/V092/V095 已引在先只对照）/唐朝作品 313 页',
    'bg-052-world':
        '**名句入史面 + 兵场北固**：全唐詩卷115 小传自己引「其『海日生殘夜，江春入舊年』之句，當時稱最。'
        '張說手題於政事堂…令爲楷式」入引断言——引句式「海日生殘夜，江春入舊年」之句全 qts **恰一**（只在'
        '小传）断言：诗在选本的当代'
        '就被品为楷式，**传里带着诗**。通鑑上元元年入引：「李峘辟北固為兵場，插木以塞江口」+「設疑兵'
        '於瓜洲」（劉展之乱——window 上元断言·各恰一断言·只立该段纪年）：同一座北固山，诗里潮平一帆，'
        '史里插木塞江、疑火满洲——**两世坐标对照不坐实**：诗的江面不是通鑑那一行的注脚。词账：北固 '
        'qts2/tj2/hist1/ws2 断言；京口 tj5/潤州 tj44/hist8 大词只登账断言。系年第八十四次判决：本诗'
        '零窗口立年——**零铸造不变量**（通鑑面自有年，诗不借）',
    'bg-052-person':
        '**传面在集部（判例·V098/V102 谱系）**：王灣词账 qts恰5/tj全零/hist全零/ws恰一断言——**正史无传'
        '面**；其传记面恰一枚在**全唐詩卷内小传**（洛陽人，登先天進士第…終洛陽尉——集部自传的）入引断言：'
        '人在集部有脸、在史部无脸——与 V102（名在集部史面全零）同族而更进一步：这里连**名句品评**都在'
        '集部传里。卷内一作注在他诗：《觀搊箏》{{注|一作祖詠詩}}恰一入引断言（{{注|一作 8 卷闭域只登账）'
        '——本诗在卷侧**无一作疑面**，它的疑面是题异（河嶽题江南意——归 SCENE 层）。署名 person-tang-wang-wan '
        'V018 已立 PENDING 照登零重开断言。KNOWN 零如实记录第六十五例（audit 反向断言）',
}

BG_LINES = {'bg-052-scene': (1, 2), 'bg-052-city': (3, 4),
            'bg-052-world': (5, 6), 'bg-052-person': (7, 8)}
BG_AUDIENCE = {'bg-052-scene': 'PRIMARY', 'bg-052-city': 'JUNIOR',
               'bg-052-world': 'SENIOR', 'bg-052-person': 'JUNIOR'}
BG_TITLES = {
    'bg-052-scene': '眼前：页注里抄着整首另一本',
    'bg-052-city': '这座城：底本卷指回来的就是这张页',
    'bg-052-world': '这个天下：诗里的山，史里是兵场',
    'bg-052-person': '这个人：正史没他的传，选本替他写了',
}
CLAIMS = {
    'claim-bg-052-scene': ('FACT', 'LIKELY',
        '整本异文在注判例：{{*| 注整抄河嶽英靈集题作江南意别本入引断言（题行+整首）；六句异+全联同（页内'
        '恰两见断言）；异本句全 qts 零面断言（五句各零——整本只活在页注里）；江南意 qts0/tj0/hist0；异文'
        '谱系续枚（V099 裸面/V105 他书引诗/此整本页注）；主文拆半==存储八行断言（注不入存储）；正文第二引'
        '第五十七例（V018 句读式在册零重开）；八句律诗 2/2/2/2'),
    'claim-bg-052-city': ('FACT', 'LIKELY',
        '底本回环判例：页注上指锚恰一入引断言；卷115 fetch 在册恰一行断言+快照卷115 为骨架断言（24/24 锚'
        '+本体词零枚——{{: 锚指回本页）——链两头同一张纸；source-quantangshi-115 补立（既往零域——单源补立'
        '第十六例）；卷面闭域 51/56/8+页装置 41/76/26/313 只登账断言（千家詩五迁移已引只对照）'),
    'claim-bg-052-world': ('FACT', 'LIKELY',
        '名句入史面：小传引联句入引断言（引句式「…江春入舊年」之句全 qts 恰一只在小传——页内另两见归 SCENE）；通鑑上元元年两面'
        '入引（兵場/插木/疑兵瓜洲——window 上元·各恰一·只立该段纪年）；北固 qts2/tj2/hist1/ws2 两世坐标账'
        '断言；京口 tj5/潤州 tj44/hist8 只登账；坐标对照不坐实断言；系年第八十四次判决·零铸造不变量'),
    'claim-bg-052-person': ('FACT', 'LIKELY',
        '传面在集部判例：王灣 qts恰5/tj0/hist0/ws恰一断言（正史零面）；卷内小传面入引断言（集部自传——'
        'V098/V102 谱系·连名句品评都在集部）；一作注在他诗（觀搊箏一作祖詠詩恰一入引——疑词不在此诗断言+'
        '{{注|一作 8 卷闭域登账）；本诗卷侧无一作疑面断言（疑面=题异归 SCENE）；署名 PENDING 照登零重开；'
        'KNOWN 零如实记录第六十五例'),
}
CITATIONS = [
    ('claim-bg-052-scene', 'source-ws-t300-052',
     '页 {{*| 注整抄面（河嶽英靈集題作江南意——题行+整首别本；六句异+全联同账与异本 qts 零面断言在生成段；'
     'V049 秦中页题异 ref 面已引在先零重开只对照；页源 V018 已立——复用零新建）',
     WS_ALT),
    ('claim-bg-052-city', 'source-ws-t300-052',
     '页注上指锚面（↑[[全唐詩/卷115#次北固山下|全唐詩·卷115]]——底本回环的页侧一半恰一断言；75% 页级评级'
     '在册只对照；装置闭域账见生成段）',
     WS_NOTES),
    ('claim-bg-052-city', 'source-quantangshi-115',
     'vol115 本诗收录锚对（=== 标题锚+{{: 收录锚——骨架判例硬面：卷面 24/24 锚+本体零枚断言在生成段；'
     '{{: 锚指回的就是 SCENE/CITY 引的那张页——链两头同一张纸；本源本迁移补立——edition 记骨架性质）',
     V115_TITLE),
    ('claim-bg-052-world', 'source-quantangshi-115',
     'vol115 王灣小传面（洛陽人…登先天進士第…其「海日生殘夜，江春入舊年」之句當時稱最…令爲楷式——'
     '名句入史面恰一断言在生成段；集部传照登+史部零面对照见 PERSON 层）',
     V115_BIO),
    ('claim-bg-052-world', 'source-zizhi-tongjian-events',
     '通鑑上元元年 劉展之乱北固两面（辟北固為兵場插木塞江口+設疑兵於瓜洲——window 上元断言·只立该段纪年；'
     '与诗的潮平一帆只作坐标对照不坐实断言；本源 V015 已立——复用零新建）',
     TJ_BG),
    ('claim-bg-052-person', 'source-quantangshi-115',
     'vol115 觀搊箏 {{注|一作祖詠詩}} 面（卷内一作注在他诗——疑词不在此诗判例恰一断言；{{注|一作 8 卷闭域'
     '只登账断言见生成段；本诗署名 PENDING 照登见生成段）',
     V115_ZU),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 90 首·八句律诗 **2/2/2/2**）；史实句均有逐字引证；'
                 '**整本异文在注（判例）**：页 {{*| 注整抄《河嶽英靈集》题作《江南意》整首别本（六句异'
                 '+全联同——海日生殘夜联页内恰两见断言；异本句全 qts 零面断言——整本只活在页注里；江南意'
                 'qts0/tj0/hist0）——异文谱系三层各有一判例（V099 裸面/V105 他书引诗/此整本页注）；主文'
                 '拆半==存储八行断言（注不入存储）；**底本回环（判例）**：页注上指↑全唐詩·卷115 恰一入引+'
                 '卷115 fetch 在册恰一行+快照卷115 为 24/24 锚骨架（本体词零枚断言——{{:次北固山下}}指回的'
                 '就是这张页）——断链谱系的反面：链不断但链两头是同一张纸；source-quantangshi-115 补立'
                 '（单源补立第十六例）；**名句入史面**：小传自引「海日生殘夜，江春入舊年」當時稱最令爲楷式'
                 '入引（引句式「…江春入舊年」之句全 qts 恰一只在小传）；**兵场北固**：通鑑上元元年辟北固為兵場+設疑兵於瓜洲入引'
                 '（window 上元·各恰一·只立该段纪年）——诗里潮平一帆，史里插木塞江，坐标对照不坐实（北固 '
                 'qts2/tj2/hist1/ws2；京口 tj5/潤州 tj44/hist8 只登账）；系年第八十四次判决·零铸造不变量；'
                 '**传面在集部**：王灣 qts恰5/tj0/hist0——正史无传，小传面恰一枚在全唐詩卷内（入引）——'
                 'V098/V102 谱系；一作注在他诗（觀搊箏恰一入引——疑词不在此诗；{{注|一作 8 卷闭域登账）；'
                 '本诗卷侧无一作疑面（疑面=题异归 SCENE）；署名 PENDING 照登零重开；正文第二引第五十七例'
                 '零重开；KNOWN 零如实记录第六十五例（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'The "Mooring Below Beigu Mountain" (work-t300-052, Wang Wan) background layers (stage-D poem 90; regulated octave, bgline 2/2/2/2). Dating verdict eighty-fourth: zero windows for the poem — the Tongjian face carries its own year (上元 1), the poem borrows none — zero minting. A WHOLE ALTERNATE TEXT INSIDE A NOTE (precedent): the page\'s star-note copies the complete River-岳 version titled 江南意 — six lines differ from the anthology text, one couplet (海日生殘夜，江春入舊年) is identical and appears exactly twice on the page; every alternate-only line has ZERO faces in the whole quantangshi — this whole poem lives only in a page note. Third tier of the variant genealogy: bare variant (V099), variant-line inside another book\'s quotation (V105), whole alternate inside the page note (this). THE SOURCE-LOOP (precedent): the page points upward to 全唐詩 juan-115, and juan-115 IS in the fetch log (one line, 1994 chars) — but in the snapshot juan-115 is a transclusion skeleton: 24 title anchors, 24 {{: includes, zero poem body; the include 指向 back is this very page. The chain is unbroken, and both ends of the chain are the same sheet. The volume source is enthroned here (sixteenth single-source enthronement). THE FAMOUS LINE ENTERS THE RECORD: juan-115\'s own mini-bio quotes 其「海日生殘夜…」之句當時稱最，張說手題於政事堂…令爲楷式 — that couplet appears exactly once in all of quantangshi, inside the biography: the collection canonized the line while claiming to merely collect it. WORLD: the same mountain in 上元 1 Tongjian — Li Huan made Beigu a battlefield, drove timbers to block the river, decoy fires at Guazhou (window, each exactly one, only that segment dated): the poem\'s single sail hanging in level tide versus history\'s timber-blocked channel — coordinates side by side, never glued. PERSON: Wang Wan has exactly five faces — all in the collection, zero in both histories and the Tongjian; his biography is one of the collection\'s own volume-head mini-bios (V098/V102 lineage), and even the famous-line verdict lives there. The volume\'s one 一作 note points at a different poem (觀搊箏 ascribed alternatively to Zu Yong) — this poem carries no signature doubt on the volume side; its doubt-face is the alternate title (SCENE). Person node PENDING since V018. Body use-ceiling fifty-seventh. KNOWN zero honestly recorded (sixty-fifth instance).'


def build():
    L = []
    A = L.append
    A("""-- V109：《次北固山下》(work-t300-052·王灣) 四层背景（阶段 D 第 90 首·整本异文在注·底本回环·名句入史面）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V108 已执行
--       （work-t300-052 与其 text-work-t300-052-ws 八行（version_code=ws-raw——V018 立此诗走**页面路**：
--       页源 source-ws-t300-052 已 V018 立（复用零新建）；**本迁移恰一枚补立** source-quantangshi-115
--       （既往零域——单源补立第十六例：V104 页源补立同族而此为**卷源补立**——edition 字段记快照卷面为
--       transclusion 骨架）；claim-t300-052-text 之 KNOWN 句读式「客路青山外，……歸雁洛陽邊。」在册
--       零重开不碰（正文第二引第五十七例）；person-tang-wang-wan（V018 立——PENDING 照登零重开）；
--       source-zizhi-tongjian-events（V015 立——复用上元元年北固两面）；V049 秦中页河嶽题异 ref 面在册
--       零重开只对照；判例在册句（V018 009/047 句读式、045/028/036/037/189/048 句读式、V077 梨花段与
--       金昌緒诸面、V101–V108 诸面、V015 本紀馬嵬段、类目针 V053/V076/V090/V092/V095——只对照不重开）。
--
-- 数据源（可复现）：emit_v109.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/次北固山下.txt（<poem> 主文四联面+{{*| 江南意整本别本面+↑全唐詩·卷115 上指面——三面对入引）
--   +全唐詩快照卷115（小传面+收录锚对+{{注|一作祖詠詩面——骨架账 24/24+本体零枚断言）
--   +通鑑 tj-221（上元元年北固兵場/疑兵瓜洲面——window 上元断言）+选本 json（第 052 首）
--   +V018 存储面重建（存储两两相连==json 四段+主文拆半==存储断言）+fetch.log（卷115 在册恰一行）
--   +负证（王灣 qts5/tj0/hist0/ws1·联句 qts恰一/ws恰两见·江南意与异本五句 qts全零·北固 qts2/tj2/hist1/
--   ws2·兵场面各恰一·装置闭域 41/76/26/313 与 51/56/8·河嶽引页 3 页闭域）+既有迁移引文域逐句查重——
--   在册零重开、复用两源在册前提全部生成时断言。**系年第八十四次判决**：本诗零窗口立年——通鑑面自有年
--   （上元元年），诗不借——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 6 组逐字引用（SCENE 江南意整本面；CITY 上指面+收录锚对；
--   WORLD 小传面+通鑑两面；PERSON 一作祖詠詩面）+ 恰一枚补立 source-quantangshi-115（骨架性质入
--   edition）+ 8 background_line（八句律诗 **2/2/2/2**：scene→1,2 city→3,4 world→5,6 person→7,8，
--   绑 text-work-t300-052-ws 的 8 行）+ 不碰 poetry_text_line。
-- 不做：**不新建诗源页**（ws-052 复用）；**不铸 time.span、不写 event.name、不挂 written_during、
--   零 poetry_relation 行**——见下；**不裁决江南意/次北固山下谁是原本**——见下；**不引页主文八句**
--   （V018 句读式在册零重开——本迁移引注面/锚面/传面不引正文）。
--
-- 诚实边界（这首的边界是「正文归 V018，这首自己只剩三面：注面、锚面、传面」）：
--   * **两本并存不裁决**：江南意/次北固山下——河嶽/选本各收一本，照登两本断言，不判孰原孰衍；
--   * **骨架源照登不升格**：卷源补立但 edition 明记其为 transclusion 骨架——骨架也是源，引用只引锚面；
--   * **回环不无中生有**：页指卷、卷引页的环如实登——环不是证据链，是版本学的地形；
--   * **楷式语照登**：張說題政事堂语出集部小传——照登标源，不引为本事；
--   * **通鑑两面不坐实诗的江面**：兵场坐标与诗坐标并立不胶合；
--   * KNOWN 零如实记录（第六十五例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V108
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 108，不含 109
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-052-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-052','source-zizhi-tongjian-events');
--                                                                       -- 各恰一行（既有——复用）
--   SELECT id FROM poetry_source WHERE id='source-quantangshi-115';     -- 空（本迁移补立）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-052-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-052-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-052';                                  -- 8（2/2/2/2 绑八行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-052-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_citation WHERE claim_id LIKE 'claim-bg-052-%';  -- 6
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-052'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-052';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-052-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V109_rollback.sql（按 id 全枚举删除；**只删一枚 source**——source-quantangshi-115 系
--   本迁移补立；ws-t300-052/tongjian-events 系 V018/V015 所立——绝不删；
--   work-t300-052 本体及其 text_line 是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：恰一枚补立（卷源——快照卷115 为 transclusion 骨架，edition 照登） ----------')
    NEW_SOURCES = [{
        'id': 'source-quantangshi-115',
        'title': '全唐詩·卷115（維基文庫卷页——快照内为 transclusion 骨架）',
        'author': None,
        'edition': '全唐詩卷一百十五（维基文库卷页；快照 vol115.txt 1994 chars——24 个===标题锚+24 个{{: '
                   '收录锚，诗文本体零枚：卷面即骨架断言见 emit_v109.py 生成段）',
        'url': 'https://zh.wikisource.org/wiki/全唐詩/卷115',
        'rights_note': '维基文库《全唐詩》卷页，公有领域。本行由 emit_v109.py 对 /tmp/src-dl 快照逐字定位'
                       '（fetch 在册恰一行断言）。V018 立本诗走页面路未立此卷源——本迁移补立承载**收录锚对'
                       '面+卷内小传面+一作祖詠詩注面**；页↔卷回环如实登记（edition 记骨架性质）。'
                       '核验状态保持 PENDING。',
        'verification_status': 'PENDING', 'source_kind': 'POETRY_COLLECTION_VOL', 'reliability': 'MEDIUM'}]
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
            background_rows(BG, 'work-t300-052',
                            {'bg-052-scene': 'SCENE', 'bg-052-city': 'CITY',
                             'bg-052-world': 'WORLD', 'bg-052-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 江南意整本面；CITY 上指面+收录锚对；WORLD 小传面+兵场两面；PERSON 一作面） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（八句律诗 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-052-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(109, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        109, BG, CLAIMS, ['source-quantangshi-115'],
        ['-- V109 精确回滚：只删 V109 插入的行（id 全枚举）。**只删一枚 source**——source-quantangshi-115',
         '-- 系本迁移补立（既往零域）；ws-t300-052/tongjian-events 系 V018/V015 所立——绝不删；',
         '-- work-t300-052 本体及其 text_line 都是 V018 的行，绝不删。'])


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_ALT, WS_NOTES, V115_TITLE, V115_BIO, TJ_BG, V115_ZU]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：整本面入引+正文零入引
    s_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-052-scene')
    if '江南意' not in s_ex or '惟向此中偏。}}' not in s_ex or '潮平兩岸失' not in s_ex:
        bad.append('SCENE 整本异文面未齐入引文（整本在注判例硬卡）')
    if '客路青山外' in cited:
        bad.append('诗正文入引了——V018 句读式在册零重开，本迁移引注面不引正文')
    if '潮平兩岸闊' in cited:
        bad.append('主文句入引——两本面分离断言失效')
    # CITY：上指面+锚对入引
    c_exs = [ex for c, s, _, ex in CITATIONS if c == 'claim-bg-052-city']
    if '↑ [[全唐詩/卷115#次北固山下|全唐詩·卷115]]' not in c_exs[0] + c_exs[1]:
        bad.append('CITY 上指锚面未入引文（底本回环页侧硬卡）')
    if '=== [[次北固山下]] ===' not in c_exs[0] + c_exs[1] or '{{:次北固山下}}' not in c_exs[0] + c_exs[1]:
        bad.append('CITY 收录锚对未入引文（骨架判例硬卡）')
    # WORLD：小传+兵场入引+声明
    w_exs = [ex for c, s, _, ex in CITATIONS if c == 'claim-bg-052-world']
    if '令爲楷式。' not in w_exs[0] or '當時稱最' not in w_exs[0]:
        bad.append('WORLD 小传楷式面未入引文（名句入史面硬卡）')
    if '辟北固為兵場' not in w_exs[1] or '設疑兵於瓜洲' not in w_exs[1]:
        bad.append('WORLD 通鑑北固两面未入引文（两世坐标硬卡）')
    w_loc = [loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-052-world']
    if not any('坐标' in l for l in w_loc) or not any('只立' in l for l in w_loc):
        bad.append('WORLD locator 须含「坐标对照」+「只立该段纪年」声明')
    # PERSON：一作面入引
    p_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-052-person')
    if '{{注|一作祖詠詩}}' not in p_ex:
        bad.append('PERSON 一作祖詠詩面未入引文（疑词不在此诗硬卡）')
    # 补立恰一枚正反断言
    check_sources(sql, rb, ['source-quantangshi-115'],
                  ('source-ws-t300-052', 'source-zizhi-tongjian-events'), bad)
    # 判例只引不重开
    check_not_reopen(cited, (
        '客路青山外，……歸雁洛陽邊。',              # V018 052 句读式
        '寥落古行宮，……閑坐說玄宗。',            # V018/V107/V108
        '卷301_23故行宮王建',                      # V018 009 归一化锚
        '《故行宮》王建',                          # V107 无号块面
        '一作王建詩',                              # V107 页注一作面
        '昔日戲言身後意，……貧賤夫妻百事哀。',    # V018/V106 045
        '雲母屏風燭影深，……碧海青天夜夜心。',    # V018/V104 028
        '江雨霏霏江草齊，……依舊煙籠十里堤。',    # V018/V101 037
        '蓬門未識綺羅香，……爲他人作嫁衣裳。',    # V018/V102 189
        '北斗七星高，……不敢過臨洮。',            # V018/V105 048
        '{{另|嫦|常}}娥',                          # V104
        '{{另|皆|都}}',                            # V106
        '{{另|春怨|伊州歌}}',                      # V077
        '一作伊州歌',                              # V077
        '《河嶽英靈集》題作〈秦中感興寄逺上人〉',  # V049 题异 ref 面
        '上皇愛興慶宮',                            # V107 通鑑面
        '舊宮人皆不能留左右',                      # V107 通鑑面
        '結社率恐曉，遂犯行宮',                    # V108 通鑑面
        '乃夜射行宮，矢及寢庭者五',                # V108 通鑑面
        '盧綸字允言',                              # V093 传面
        '丙辰，次馬嵬驛',                          # V015 本紀馬嵬段
        '崔顥者，登進士第。',
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-052-scene': (1, 2), 'bg-052-city': (3, 4),
                           'bg-052-world': (5, 6), 'bg-052-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-052-ws', 8, bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=6)
    check_no_cast(sql, ('work-t300-052',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '整本异文在注',             # SCENE 判例
        '恰两见',                   # SCENE 全联同
        '零面**断言',               # SCENE 异本 qts 零面（bold 拆分后须连）
        '只活在页注里',             # SCENE
        'V099 裸面变体',            # SCENE 谱系
        '注不入存储',               # SCENE 分离
        '正文第二引第五十七例',     # SCENE
        '底本回环',                 # CITY 判例
        '1994 chars',               # CITY fetch 账
        '链两头是同一张纸',         # CITY 回环语
        '补立',                     # CITY 源账
        '第十六例',                 # CITY 单源谱系
        '互为镜像',                 # CITY
        '只登账',                   # CITY 装置
        '楷式',                     # WORLD 品评
        '恰一**（只在',                   # WORLD 引句式账（bold 后接）
        '插木以塞江口',             # WORLD 兵场
        'window 上元',              # WORLD
        '只立该段纪年',             # WORLD
        '第八十四次判决',           # WORLD
        '传面在集部',               # PERSON 判例
        '正史无传',                 # PERSON
        '一作祖詠詩',               # PERSON 入引枚
        'PENDING 照登零重开',       # PERSON
        'KNOWN 零如实记录第六十五例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 109, bad)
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
        print('dry-run: sql', len(sql), 'B, rollback', len(rb), 'B — 引文 6 组逐字过审且全部进引文；'
              '**整本异文在注**（{{*| 注整抄江南意别本入引断言+六句异全联同账（页内联恰两见机器断言）+异本'
              '五句全 qts 零面断言+江南意三域零面断言+主文句混入别本片即中止断言+主文拆半==存储八行断言'
              '（注不入存储）——异文谱系三层判例齐）；**底本回环**（上指锚面+收录锚对入引断言+fetch 卷115 恰'
              '一行断言+24/24 锚账+本体四词卷内全零断言——链两头同一张纸）；**恰一枚补立** source-quantangshi-'
              '115（第十六例单源补立——正反断言：恰一枚 INSERT+回滚恰删此一枚+复用两源零删除断言）；**名句入'
              '史面**（小传面入引+引句式全 qts 恰一断言只在小传）；**兵场北固**（通鑑两面入引 window 上元各恰一'
              '断言+北固 qts2/tj2/hist1/ws2 两世账+京口/潤州大词登账断言+坐标对照声明入 locator）；**传面在'
              '集部**（王灣 qts5/tj0/hist0/ws1 断言+小传面入引+一作祖詠詩恰一入引+{{注|一作 8 卷闭域+装置'
              '闭域 41/76/26/313/51/56/8 断言+河嶽引页 3 页闭域断言）；正文零入引断言（客路/闊入 cited 即'
              '中止）；负证机器复查六层（人名账+联句账+异本账+地名账+闭域两组+骨架账，快照变动即中止）；前提'
              '全库查重硬卡五件（052 句读式域 [V018]/复用两源在册/person 面在册/bg id 未立）+十二首引句零域'
              '断言；八句律诗 **2/2/2/2** 形制断言（bgline 绑八行 n=8）；零 KNOWN 反向断言；幂等/宽度/主键/'
              '版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
