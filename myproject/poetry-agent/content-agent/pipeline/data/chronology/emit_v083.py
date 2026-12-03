#!/usr/bin/env python3
"""阶段 D 第 64 首：生成 V083——杜甫《奉濟驛重送嚴公四韻》(work-t300-216, V018 已立) 四层背景。

**零新建 source 第一枚**：此诗六个用源全部在册——source-ws-t300-216（V018 立）、
source-quantangshi-227（V018 立/V052/V082 复用）、source-zizhi-tongjian-events（V014/V015 立）、
source-jiutangshu-dufu（V010 立）、source-xintangshu-wenyi（V016 立）、source-dushi-xiangzhu（V017 立）、
source-dushi-xiangzhu-05（V025 立）——本迁移只落背景层行，audit 断言 SQL 里 source INSERT 恰零、
回滚 source 删除恰零行（与 V080–V082「恰新建一枚」成两制：源面先立后立，各有其序）。

**卷页转录面第一枚**：此诗在 vol227 只有「锚+{{:转录串}}」两面——诗体在卷快照面上无面
（四净句全唐詩 118 卷零）：V018 断「页面自述底本 全唐詩/卷227（同书异转录，第二证成立）」——
第二证的**卷面**在本快照即转录指针面，转录正文页不在快照内——只登记在册断言与本快照面之
间的这道缝，不推翻 V018（其 KNOWN text claim 零重开）。全唐詩 {{: 转录 5723 处 82/118 卷闭域档扫。
三面之差：存储面（=选本 json 拆八，作「幾時**桮**重把，」）vs 选本页 <poem>（作「幾時**杯**重把？」
——字差在 V018 折叠账内，标点差只此页有面）——生成时断言差行恰第 2 联一处两字符。

**题栏认人第一枚**：选本页 title 字段把「嚴公」录成「[[author:嚴武|嚴公]]」——整理者把
人名认定嵌进题栏（全 320 页 [[author: 链恰一页——单品闭域；ws「嚴公」字样页恰本页）——
只登记不裁决；WORLD 层三朝两界第 27 形态（通鑑「三朝」恰三处三卷三窗口：上元元年/建中四年/
永貞元年——颜真卿/黄裳等三朝旧臣账，史部零；诗面「三朝」ws 恰一页）。PERSON：注面四段首入册——
顧注「武父挺之與公友善故稱武為妙年而自稱老夫」（世旧注面——与 V082 两史「世舊」同账不互证）、
國史補堂老/閣老称谓、至德初武以房琯薦累遷給事中、麓堂詩話「高適嚴武韋迢郭受之詩附諸杜集
皆有可觀」（严武诗人面——其人附杜集）——四段皆在**他诗条目**（奉贈嚴八閣老等）名下：注面条目
他诗只登不挪（V081 崔明府判例同型）。KNOWN 零第卅九例；正文第二引第三十一例。五律八句 2/2/2/2。

用法: python3 -I emit_v083.py --out-sql <path> --out-rollback <path> [--dry-run]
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
    check_sources, check_zero_known, check_widths, content_rows, guard, join, need, rollback_sql,
    slice_between, sql_s, version_row, window)

LEDGER = pathlib.Path(HERE.parent / 'corpus' / 'snapshot-ledger-2026-12-03.json')
_e = json.loads(LEDGER.read_text(encoding='utf-8'))['expect']
SNAP = Snap(expect_ws=_e['ws'], expect_qts=_e['qts'], expect_tj=_e['tj'])   # 320/118/75——12-03 新账
WS = SNAP.ws['奉濟驛重送嚴公四韻.txt']
V227 = SNAP.qts['vol227.txt']
TJ222 = SNAP.tj['tj-222.txt']
TJ224 = SNAP.tj['tj-224.txt']
TJ221 = SNAP.tj['tj-221.txt']
TJ228 = SNAP.tj['tj-228.txt']
TJ236 = SNAP.tj['tj-236.txt']
Q4 = SNAP.hist['qss-卷04.txt']
Q5 = SNAP.hist['qss-卷05.txt']
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')

# ---------- 切片（唯一锚点，逐字节；页内恰一机器断言在 slice_between） ----------
WS_POEM_A = slice_between(WS, '遠送從此別，青山空復情。', '遠送從此別，青山空復情。',
                          'ws 选本页 <poem> 物理行1存原样(五律对句连写)')
WS_POEM_B = slice_between(WS, '幾時杯重把？昨夜月同行。', '幾時杯重把？昨夜月同行。',
                          'ws 选本页 <poem> 物理行2存原样(杯+？面——与存储面桮+，差恰此联)')
WS_POEM_C = slice_between(WS, '列郡謳歌惜，三朝出入榮。', '列郡謳歌惜，三朝出入榮。',
                          'ws 选本页 <poem> 物理行3存原样(诗面三朝)')
WS_POEM_D = slice_between(WS, '江村獨歸處，寂寞養殘生。', '江村獨歸處，寂寞養殘生。',
                          'ws 选本页 <poem> 物理行4存原样')
WS_TITLE = slice_between(WS, '| title    = 奉濟驛重送[[author:嚴武|嚴公]]四韻',
                         '| title    = 奉濟驛重送[[author:嚴武|嚴公]]四韻',
                         'ws header 题栏整理者 author 链「嚴公→嚴武」(全 320 页恰一页——单品闭域首入册)')
WS_FROM = slice_between(WS, '| from     = 杜工部集/卷12', '| from     = 杜工部集/卷12',
                        'ws header 自述底本一 杜集(杜工部集 from 页 3 闭域含本页)')
WS_FROM2 = slice_between(WS, '| from2     = 全唐詩/卷227', '| from2     = 全唐詩/卷227',
                         'ws header 自述底本二 御定卷页(from2 字段 32 页闭域含本页)')
WS_CAT2 = slice_between(WS, '[[Category:唐詩]]\n[[Category:五言律詩]]', '[[Category:五言律詩]]',
                        'ws 页尾类目两行繁体(繁体类目 255/简体 34 两制闭域——与 V081/V082 简体成两制)')
VOL_POINTER = slice_between(V227, '==[[奉濟驛重送嚴公四韻]]==', '{{:奉濟驛重送嚴公四韻}}',
                            '卷227 锚+转录指针两行(锚恰一/转录串恰一——诗体在卷面零——转录面第一枚)')
TJ_W1 = slice_between(TJ222, '壬戌，以兵部侍郎嚴武為西川節度使。', '壬戌，以兵部侍郎嚴武為西川節度使。',
                      '通鑑寶應元年段·严武拜西川节度(全快照恰一——首入册；窗口断言)')
TJ_W5 = slice_between(TJ224, '初，劍南節度使嚴武奏將軍崔旰為利州刺史', '初，劍南節度使嚴武奏將軍崔旰為利州刺史',
                      '通鑑永泰元年段·严武奏崔旰利州(恰一——与 V082 西山防御使同人不互证；窗口断言)')
TJ_W6 = slice_between(TJ224, '及武再鎮劍南，賂山南西道節度使張獻誠以求旰', '及武再鎮劍南，賂山南西道節度使張獻誠以求旰',
                      '通鑑永泰元年段·武再镇赂献诚求旰(恰一——再镇账史面；窗口断言)')
TJ_3C1 = slice_between(TJ221, '陛下有三朝之樂', '陛下有三朝之樂',
                       '通鑑上元元年段·三朝(恰一——三朝两界史面一；窗口断言)')
TJ_3C2 = slice_between(TJ228, '顏真卿三朝舊臣', '顏真卿三朝舊臣',
                       '通鑑建中四年段·三朝旧臣(恰一——两界史面二；窗口断言)')
TJ_3C3 = slice_between(TJ236, '黃裳受恩三朝', '黃裳受恩三朝',
                       '通鑑永貞元年段·受恩三朝(恰一——两界史面三；窗口断言)')
Q5_ANCHOR = slice_between(Q5, '{{SK anchor|奉贈嚴八閣老}}', '{{SK anchor|奉贈嚴八閣老}}',
                          '仇注卷五条目锚 奉贈嚴八閣老(恰一——他诗条目：注面只登不挪)')
Q5_GUOLAO = slice_between(Q5, '國史補宰相相呼為堂老兩省相呼為閣老', '國史補宰相相呼為堂老兩省相呼為閣老',
                          '仇注卷五·國史補堂老阁老称谓(恰一——尊称账首入册)')
Q5_ZHIDE = slice_between(Q5, '至德初武以房琯薦累遷給事中', '至德初武以房琯薦累遷給事中',
                         '仇注卷五·至德初武累迁给事中(恰一——官守迁转账注面；房琯与 V021 只对照)')
Q5_GUZHU = slice_between(Q5, '顧注武父挺之與公友善故稱武為妙年而自稱老夫', '顧注武父挺之與公友善故稱武為妙年而自稱老夫',
                         '仇注卷五·顧注世旧注面(恰一——两史世旧账的注面余段；挺之名与 V081 只对照)')
Q4_LUTANG = slice_between(Q4, '高適嚴武韋迢郭受之詩附諸杜集皆有可觀', '高適嚴武韋迢郭受之詩附諸杜集皆有可觀',
                          '仇注卷四·麓堂詩話严武诗人面(恰一——其人诗附杜集：第三面只登)')

# ---------- V018 存储面重建（存储面=选本 json 面·卷面有缝断言） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-216-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 8:
    raise SystemExit('V018 t300-216 存储面不是八行——转录面断言须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[215]
if [''.join(_stored[i:i + 2]) for i in (0, 2, 4, 6)] != _sel['paragraphs']:
    raise SystemExit('存储面拆四 != 选本 json 四分句——存储面即选本 json 面断言失效')
_wlines = [l for l in re.search(r'<poem>\n(.*?)</poem>', WS, re.S).group(1).split('\n') if l]
if len(_wlines) != 4:
    raise SystemExit('ws <poem> 不再是四行（对句连写制）——选本页面断言须重估')
_diff = [(i, a, b) for i, (a, b) in enumerate(zip(_wlines, _sel['paragraphs']), 1) if a != b]
if _diff != [(2, '幾時杯重把？昨夜月同行。', '幾時桮重把，昨夜月同行。')]:
    raise SystemExit(f'选本页 vs 选本 json 差行不再是第 2 联桮/？一处（实 {_diff}）——三面账断言失效')
if V227.count('==[[奉濟驛重送嚴公四韻]]==') != 1 or V227.count('{{:奉濟驛重送嚴公四韻}}') != 1:
    raise SystemExit('卷227 锚/转录串不再各恰一——转录面断言须重估')
for _w in ('遠送從此別', '青山空復情', '列郡謳歌惜', '寂寞養殘生'):
    if SNAP.all_qts.count(_w) != 0:
        raise SystemExit(f'净句「{_w}」在卷页面不再全零（实 {SNAP.all_qts.count(_w)}）——卷面有缝断言须重估')
if WS.count('？') != 1 or WS.count('桮') != 0 or WS.count('{{另') != 0 or WS.count('{{*') != 0:
    raise SystemExit('选本页 ？/桮/{{另}}/{{*}} 计数变了——字面与标记断言须重估')
if '{{VH1|' in WS or '{{Vtext' in WS:
    raise SystemExit('选本页出现 VH1/Vtext 壳——裸 poem 制断言须重估')
if SNAP.all_qts.count('桮') + ''.join(SNAP.hist.values()).count('桮') + SNAP.all_tj.count('桮') != 0:
    raise SystemExit('快照三面出现 桮——存储面之 桮 应只在存储/json 面')

# ---------- 通鉴年标题窗口断言（框架 window()） ----------
window(TJ222, TJ_W1, '寶應元年')
window(TJ224, TJ_W5, '永泰元年')
window(TJ224, TJ_W6, '永泰元年')
window(TJ221, TJ_3C1, '上元元年')
window(TJ228, TJ_3C2, '建中四年')
window(TJ236, TJ_3C3, '永貞元年')

# ---------- 负证机器复查（320/118/75 规模断言在 SNAP） ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
# ① 通鑑：驿名/诗面语闭域；嚴武九处四卷档扫；嚴公恰一恰在他事；三朝恰三各在其卷
for _w in ('奉濟', '謳歌', '殘生', '遠送從此別', '青山空復情', '寂寞養殘生'):
    if _alltj.count(_w) != 0:
        raise SystemExit(f'通鑑「{_w}」不再全零（实 {_alltj.count(_w)}）——驿名/诗面语闭域档扫须重估')
if sorted(n for n, t in SNAP.tj.items() if '嚴武' in t) != ['tj-220.txt', 'tj-222.txt', 'tj-223.txt', 'tj-224.txt'] \
        or _alltj.count('嚴武') != 9:
    raise SystemExit('通鑑「嚴武」九处四卷闭域变了——WORLD 档扫须重估')
if sorted(n for n, t in SNAP.tj.items() if '嚴公' in t) != ['tj-242.txt'] or _alltj.count('嚴公') != 1:
    raise SystemExit('通鑑「嚴公」不再恰一恰在 tj-242（嚴公素另一人）——同面异人账须重估')
if sorted(n for n, t in SNAP.tj.items() if '三朝' in t) != ['tj-221.txt', 'tj-228.txt', 'tj-236.txt'] \
        or _alltj.count('三朝') != 3:
    raise SystemExit('通鑑「三朝」三处三卷闭域变了——三朝两界第 27 形态须重估')
if _hist.count('三朝') != 0:
    raise SystemExit('史部「三朝」不再全零——两界史面账须重估')
# ② 全唐詩：转录制度闭域；嚴公字样卷分布
_qt = sorted(k for k, t in SNAP.qts.items() if '{{:' in t)
_ntrans = _allq.count('{{:')
if _ntrans != 5723 or len(_qt) != 82:
    raise SystemExit(f'全唐詩转录针计数不再 5723 处 82 卷（实 {_ntrans}/{len(_qt)}）——转录制度档扫须重估')
if sorted(k for k, t in SNAP.qts.items() if '嚴公' in t) != ['vol222.txt', 'vol227.txt', 'vol228.txt', 'vol233.txt']:
    raise SystemExit('全唐詩「嚴公」卷分布变了——题面字样档扫须重估')
# ③ 史部：嚴武六处四书闭域；净句全零
if sorted((k, t.count('嚴武')) for k, t in SNAP.hist.items() if '嚴武' in t) \
        != [('jts-卷190下.txt', 2), ('qss-卷04.txt', 1), ('qss-卷05.txt', 2), ('xts-卷201.txt', 1)]:
    raise SystemExit('史部「嚴武」六处四书闭域变了——PERSON/WORLD 只对照档扫须重估')
for _w in ('遠送從此別', '青山空復情', '寂寞養殘生', '奉濟'):
    if _hist.count(_w) != 0:
        raise SystemExit(f'史部「{_w}」不再全零——负扫须重估')
# ④ ws 320 页形制闭域（12-03 新基线）
def _cnt(pred):
    return sorted(n for n, t in SNAP.ws.items() if pred(t))
if sorted(k for k in SNAP.ws if '奉濟' in k) != ['奉濟驛重送嚴公四韻.txt']:
    raise SystemExit('ws 「奉濟」页名闭域变了——恰名页账须重估')
if _cnt(lambda t: '奉濟驛' in t) != ['奉濟驛重送嚴公四韻.txt']:
    raise SystemExit('ws 「奉濟驛」字样页不再恰本页——驿名在册面须重估')
if _cnt(lambda t: '嚴公' in t) != ['奉濟驛重送嚴公四韻.txt']:
    raise SystemExit('ws 「嚴公」页不再恰本页——题面认人账须重估')
if _cnt(lambda t: '三朝' in t) != ['奉濟驛重送嚴公四韻.txt']:
    raise SystemExit('ws 「三朝」页不再恰本页——两界诗面须重估')
if _cnt(lambda t: '[[author:' in t) != ['奉濟驛重送嚴公四韻.txt']:
    raise SystemExit('ws [[author: 链页不再恰本页——题栏认人单品闭域须重估')
if len(_cnt(lambda t: '{{Textquality|50%}}' in t)) != 92 or '奉濟驛重送嚴公四韻.txt' not in _cnt(lambda t: '{{Textquality|50%}}' in t):
    raise SystemExit('ws 50% 自报页不再恰 92 或本页跌出——自报页闭域须重估（与 V081 无评级 37 成两制）')
_fu = len(_cnt(lambda t: '[[Category:唐詩]]' in t))
_jian = len(_cnt(lambda t: '[[Category:唐诗]]' in t))
if _fu != 255 or _jian != 34:
    raise SystemExit(f'ws 类目繁/简闭域不再 255/34（实 {_fu}/{_jian}）——类目两制账须重估')
if len(_cnt(lambda t: '[[Category:五言律詩]]' in t)) != 76:
    raise SystemExit('ws Category:五言律詩 不再恰 76——类目闭域须重估')
if len(_cnt(lambda t: '| from2' in t)) != 32:
    raise SystemExit('ws | from2 字段页不再恰 32——自述双底本闭域须重估')
if _cnt(lambda t: '| from     = 杜工部集' in t) != ['奉濟驛重送嚴公四韻.txt', '登高.txt', '聞官軍收河南河北.txt']:
    raise SystemExit('ws 杜工部集 from 三页闭域变了——杜集转录页账须重估')
if len(_cnt(lambda t: '<onlyinclude>' in t)) != 315:
    raise SystemExit('ws <onlyinclude> 页不再恰 315——包裹制闭域须重估')
if len(_cnt(lambda t: '？' in t)) != 35 or '奉濟驛重送嚴公四韻.txt' not in _cnt(lambda t: '？' in t):
    raise SystemExit('ws 含 ？ 页不再恰 35 或本页跌出——标点面闭域须重估')
if len(_cnt(lambda t: '{{VH1|' not in t and '{{Vtext' not in t and '<poem>' in t)) != 291:
    raise SystemExit('ws 裸 poem 制（无壳）页不再恰 291——页制两制账须重估')
# ⑤ fetch.log 在册凭证
_needle = '全唐詩/卷227 -> vol227.txt 8926 chars'
if SNAP.fetch.count(_needle) != 1:
    raise SystemExit('fetch.log 卷227 在册行变了——底本在册凭证断言失效')

# ---------- 四层背景正文 ----------
BG = {
    'bg-216-scene': (
        '**三面各有面，卷面只剩指针（转录面第一枚）**：此诗三面——存储面（V018 八行，'
        'version_code=ws-fold，选本 json 拆八）作「**幾時桮重把，**」；选本页（wiki <poem> 对句'
        '连写四行）作「**幾時杯重把？**」；御定卷页面在 vol227 **只有锚+「{{:奉濟驛重送嚴公四韻}}」'
        '转录指针两行——诗体在卷快照面上零面**（四净句全唐詩 118 卷机器断言全零）。V018 当年'
        '断「页面自述底本 全唐詩/卷227（同书异转录，第二证成立）」——其第二证之**卷面**在本快照'
        '即此转录指针面，转录正文页不在快照内：在册断言与本快照面之间的这道缝只登记，不推翻'
        'V018（其 KNOWN text claim 零重开）。全唐詩 {{: 转录 5723 处 82/118 卷——转录是制度不是'
        '孤例（只档扫）。三面字差恰一处：第 2 联 桮/杯——**在 V018 折叠账内**（读法甲折叠在册'
        '明文）；标点差「？」只选本页有面（存储/json 作逗号——通篇 ？ 页 35 闭域含本页）；'
        '生成时断言：存储拆四=选本 json 逐字；选本页 vs json 差行恰第 2 联一处；快照三面 桮 恰零'
        '（存储之 桮 只在存储/json 面）。选本页零 {{另}}/{{*}} 标记——**只登记不裁决**。'
        '正文第二引第三十一例：V018 句读式「遠送從此別，……寂寞養殘生。」一引在先零重开硬断言。',
    ),
    'bg-216-city': (
        '**整理者在题栏里认了人（题栏认人第一枚）**：此页 title 字段把「嚴公」录成'
        '「奉濟驛重送**[[author:嚴武|嚴公]]**四韻」——人名认定嵌进题栏（全 320 页含 [[author: 链'
        '恰一页——单品闭域；ws「嚴公」字样页恰本页；qts「嚴公」四字样 4 卷只档扫；通鑑「嚴公」'
        '恰一处恰是另一人嚴公素——**同面异人只计数**）。整理者认嚴公=嚴武是编辑判断：只登记'
        '不裁决，本迁移不以它铸任何史实。页形制：header 自述双底本「from=杜工部集/卷12」+'
        '「from2=全唐詩/卷227」（from2 字段 32 页/杜集转录 3 页闭域均含本页——本页自证其两底本）；'
        '{{Textquality|50%}} 自报页（92 页闭域含本页——与 V081 的不自评级页恰成两态；此页 notes 串'
        ' V073 曾在他页入册（域 V073）零重开只对照）；页尾类目两行**繁体**「唐詩/五言律詩」'
        '（繁体类目 255 页/简体 34 页两制闭域——本页繁体，V081/V082 简体：整理者动作不齐，'
        '非史料声明、不升格，V048）；全页无 VH1/Vtext 壳（裸 poem 制 291 页闭域——与 V081/V082 '
        '带壳页成两制）。**零新建 source 第一枚**：此诗六源全部在册——ws-t300-216 系 V018 所立'
        '（audit 断言 SQL 里 source INSERT 恰零、回滚 source 删除恰零行）。',
    ),
    'bg-216-world': (
        '**送别的对象在通鑑里是一路节度使**：拜西川「**壬戌，以兵部侍郎嚴武為西川節度使。**」'
        '（寶應元年窗口）+ 奏辟属吏「**初，劍南節度使嚴武奏將軍崔旰為利州刺史**」与再镇'
        '「**及武再鎮劍南，賂山南西道節度使張獻誠以求旰**」（永泰元年两窗口）——各全快照恰一'
        '逐字入册；「嚴武」通鑑 9 处 4 卷闭域档扫（在册四段——V023 合两道、V023/V024 薨三鎮劍南、'
        'V022–V024 往依焉、V081 徐知道拒嚴武——零重开只对照不引）。**三朝两界第 27 形态**：诗面'
        '「**三朝出入榮**」的三朝是门楣话，通鑑「三朝」恰三处各在其卷各自为人——上元元年'
        '「陛下有三朝之樂」、建中四年「顏真卿三朝舊臣」、永貞元年「黃裳受恩三朝」（三窗口'
        '断言；史部「三朝」恰零）——字同界异，只登不连；诗面「三朝」ws 恰本页。奉濟驿名通鑑'
        '史部恰零（驿在诗面不在史面）；謳歌/殘生通鑑恰零；通鑑「嚴公」恰一处是嚴公素另一人'
        '（只计数不入因果）。节度使账与诗为对照判决非史实因果——诗不因通鑑作，通鑑不因此诗存。',
    ),
    'bg-216-person': (
        '**注家笔下的严武三面（皆在他诗条目名下）**：仇注卷五「奉贈嚴八閣老」条目——'
        '「**國史補宰相相呼為堂老兩省相呼為閣老**」（尊称账）、'
        '「**至德初武以房琯薦累遷給事中**」（官守迁转账注面——房琯一案 V021 在册零重开只对照）、'
        '「**顧注武父挺之與公友善故稱武為妙年而自稱老夫**」（**世旧注面**——与 V082 两史「世舊」'
        '措辞同账各登不互证：史面言世舊待遇，注面言父辈友善之故——挺之名与 V081 嚴挺之语在册'
        '零重开）；仇注卷四引李東陽《麓堂詩話》「**高適嚴武韋迢郭受之詩附諸杜集皆有可觀**」'
        '（**严武诗人面**——其诗附杜集流传：第三面只登）。**注面条目他诗只登不挪**（V081 崔明府'
        '判例同型）：四段皆挂他诗条目名下，不为本诗背书、不据以系年——此诗无编年注可采，'
        '一律不铸年代。两史已引诸段（登床/不巾/世舊措辞——V081/V082 在册）零重开只对照。'
        '「奉濟驛重送」的嚴公是谁：页上题栏认（CITY）、通鑑有官账（WORLD）、注家有世旧（PERSON）'
        '——**同人三面各登各账**（V082 崔旰两面的对偶扩展），认定合看留给读者，不铸一。'
        'KNOWN 零如实记录第卅九例（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-216-scene': (1, 2), 'bg-216-city': (3, 4),
            'bg-216-world': (5, 6), 'bg-216-person': (7, 8)}
BG_AUDIENCE = {'bg-216-scene': 'PRIMARY', 'bg-216-city': 'JUNIOR',
               'bg-216-world': 'SENIOR', 'bg-216-person': 'JUNIOR'}
BG_TITLES = {
    'bg-216-scene': '眼前：三面有面，卷页只剩指针',
    'bg-216-city': '这座城：整理者在题栏里认了人',
    'bg-216-world': '这个天下：节度使账与三朝两界',
    'bg-216-person': '这个人：注家的世旧面与诗人面',
}
CLAIMS = {
    'claim-bg-216-scene': ('FACT', 'LIKELY',
        '三面存原样入引：选本页 <poem> 四行（杯+？面）、卷页锚+转录指针两行（**转录面第一枚——'
        '诗体在卷快照面零面·四净句 118 卷全零断言**）、存储面（=选本 json，桮面）在册对照；'
        '字差恰一处（第 2 联桮/杯·在 V018 折叠账内）、？标点只选本页有面（？ 页 35 闭域）；'
        '存储拆四=json 逐字断言、选本页 vs json 差行恰第 2 联断言、快照三面 桮 恰零断言；'
        '{{: 转录 5723 处 82 卷制度档扫；V018 在册断言与快照卷面之缝只登记不推翻（KNOWN 零重开）；'
        '零 {{另}}/{{*}} 机器断言；正文第二引第三十一例零重开硬断言'),
    'claim-bg-216-city': ('FACT', 'LIKELY',
        '**题栏认人第一枚**：title 字段 [[author:嚴武|嚴公]] 链——全 320 页恰一页（单品闭域）+'
        'ws 嚴公字样恰本页+qts 嚴公 4 卷/通鑑嚴公恰一恰另一人（同面异人只计数）——编辑判断只'
        '登记不裁决；header 自述双底本 from/from2（32 页闭域+杜集 3 页闭域含本页）；{{Textquality|'
        '50%}} 自报页 92 闭域（与 V081 无评级成两态——该 notes 串 V073 在册域零重开只对照）；'
        '类目繁体两行（繁 255/简 34 两制——V048 不升格）；裸 poem 制 291 闭域（与带壳页两制）；'
        '**零新建 source 第一枚**：六源全在册（audit 正反断言 INSERT 恰零/回滚 source 删除恰零行）'),
    'claim-bg-216-world': ('FACT', 'LIKELY',
        '严武节度使账三枚通鑑首入册：拜西川（寶應元年窗口）+奏崔旰利州+再镇赂献诚求旰'
        '（永泰元年两窗口）——各全快照恰一逐字入引；嚴武 9 处 4 卷闭域只档扫；在册四段（合两道/'
        '薨三鎮/往依焉/拒嚴武）零重开不引（域断言）；**三朝两界第 27 形态**：通鑑恰三处三窗口'
        '（上元/建中/永貞）各自为人、史部恰零、诗面三朝 ws 恰本页——字同界异只登不连；奉濟/'
        '謳歌/殘生通鑑恰零；通鑑嚴公恰一恰嚴公素另一人只计数；对照判决非史实因果'),
    'claim-bg-216-person': ('FACT', 'LIKELY',
        '注面三段入册（各恰一）：國史補堂老/閣老称谓+至德初武累迁给事中（房琯案 V021 在册'
        '零重开）+顧注世旧注面（与 V082 两史世舊同账不互证——挺之名 V081 在册零重开）；麓堂詩話'
        '「高適嚴武韋迢郭受之詩附諸杜集」严武诗人面第三面只登；**注面条目他诗只登不挪**（V081 '
        '崔明府判例同型——四段皆他诗条目名下不为本诗背书不系年）；**同人三面各登各账**（题栏/'
        '史面/注面——V082 两面对偶扩展）不铸一；KNOWN 零如实记录第卅九例'),
}
CITATIONS = [
    ('claim-bg-216-scene', 'source-ws-t300-216',
     '页面 奉濟驛重送嚴公四韻（《唐詩三百首》第 216 首选本页——<poem> 对句连写四行存原样以「……」'
     '相连：第 2 联杯+？面；全页零 {{另}}/{{*}} 标记+无 VH1/Vtext 壳机器断言；此页 V018 已立源——'
     '本迁移零新建复用）',
     join(WS_POEM_A, WS_POEM_B, WS_POEM_C, WS_POEM_D)),
    ('claim-bg-216-scene', 'source-quantangshi-227',
     '卷二百二十七·锚+转录指针两行存原样（**转录面第一枚**：诗体在卷快照面零面——四净句 118 卷'
     '全零断言；V018「同书异转录第二证」之卷面在本快照即此指针——缝只登记不推翻；{{: 转录 5723 处'
     '82 卷制度档扫；正文第二引第三十一例零重开）',
     VOL_POINTER),
    ('claim-bg-216-city', 'source-ws-t300-216',
     '页面 奉濟驛重送嚴公四韻（题栏 [[author:嚴武|嚴公]] 链全库恰一页——整理者认人只登记不裁决；'
     '自述双底本 from 杜工部集/卷12+from2 全唐詩/卷227（32/3 闭域含本页）；类目繁体两行（繁 255/'
     '简 34 两制——整理者动作不升格 V048；50% 自报页与无评级页两态——该 notes 串 V073 在册零重开'
     '只对照不入引））',
     join(WS_TITLE, WS_FROM, WS_FROM2, WS_CAT2)),
    ('claim-bg-216-world', 'source-zizhi-tongjian-events',
     '通鑑六枚逐字（寶應元年窗口拜西川节度+永泰元年两窗口奏崔旰利州/再镇赂求旰——严武节度使账'
     '首入册；三朝恰三处三窗口上元元年/建中四年/永貞元年各自为人只登不连；嚴武 9 处 4 卷/在册'
     '合两道薨三鎮往依拒严武四段零重开不引；奉濟謳歌殘生恰零；嚴公恰一恰嚴公素另一人只计数；'
     '对照判决非史实因果）',
     join(TJ_W1, TJ_W5, TJ_W6, TJ_3C1, TJ_3C2, TJ_3C3)),
    ('claim-bg-216-person', 'source-dushi-xiangzhu-05',
     '杜詩詳註卷五·奉贈嚴八閣老条目三段（{{SK anchor|}} 标记照登——他诗条目名下**只登不挪**：'
     '國史補堂老/閣老称谓+至德初武累迁给事中（房琯案 V021 只对照）+顧注世旧注面（与两史世舊'
     '同账不互证）；注源复用零新建）',
     join(Q5_ANCHOR, Q5_GUOLAO, Q5_ZHIDE, Q5_GUZHU)),
    ('claim-bg-216-person', 'source-dushi-xiangzhu',
     '杜詩詳註卷四·引李東陽《麓堂詩話》段（高適嚴武韋迢郭受之詩附諸杜集皆有可觀——严武诗人面'
     '第三面只登不展开；注源复用零新建）',
     Q4_LUTANG),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 64 首·五律八句 2/2/2/2 顺次）；史实句均有逐字引证；'
                 '系年第五十八次判决（不考本诗系年——通鑑三窗口只立该段纪年、注面无本诗编年注'
                 '可采，零铸造）；**零新建 source 第一枚**（六源全在册——audit 断言 INSERT 恰零/'
                 '回滚删除恰零行——与 V080–V082 恰新建一枚成两制）；**卷页转录面第一枚**（vol227'
                 '只锚+{{:指针}}——四净句 118 卷全零断言——V018 在册断言之卷面之缝只登记不推翻）；'
                 '三面字差恰一处（桮/杯·在 V018 折叠账内·生成断言）+？标点只选本页有面（35 闭域）；'
                 '**题栏认人第一枚**（[[author:嚴武|嚴公]] 链全库恰一页——只登记不裁决——通鑑嚴公'
                 '恰一恰另一人同面异人只计数）；三朝两界第 27 形态（通鑑恰三处三窗口/史部恰零/'
                 '诗面恰本页）；自报页 92/无评级 37 两态+类目繁 255 简 34 两制+裸 poem 291/带壳'
                 '两制（V048 不升格）；注面四段他诗条目只登不挪（V081 判例同型）；同人三面各登'
                 '各账不铸一；正文第二引第三十一例零重开；KNOWN 零如实记录第卅九例（audit 反向'
                 '断言）；判例关键语零入引文。' for k in BG}


DESC_EN = 'Du Fu\'s "Farewell Again to Lord Yan at Fengji Post, Four Rhymes" (work-t300-216) background layers (stage-D poem 64; five-character regulated verse, eight lines, 2/2/2/2): dating verdict fifty-eight, no dating minted -- the Tongjian\'s three year windows date only their own entries, and the commentary has no dating note for this poem. ZERO NEW SOURCES, first of its kind: all six sources already registered (the page source was established by V018 itself) -- the audit asserts exactly zero poetry_source INSERTs in the SQL and exactly zero source deletions in the rollback, pairing with V080-V082\'s "exactly one new source" into two regimes. TRANSCRIPTION FACE, first instance: on vol227 this poem is only anchor plus the transclusion pointer line "{{:奉濟驛重送嚴公四韻}}" -- the poem text has no face on the volume snapshot at all (four clean lines asserted zero across all 118 volumes): V018\'s registered claim of a second attestation via the same book\'s other transcription has, in this snapshot, exactly that pointer as its volume face -- the seam between the registered claim and the snapshot face is registered, V018 not overturned, its KNOWN text claim un-reopened; the {{: transclusion institution spans 5723 occurrences across 82 of 118 volumes (filed). Three faces, one character: stored (= selection-json) reads 幾時桮重把，; the anthology page reads 幾時杯重把？ -- the 桮/杯 difference is inside V018\'s own fold ledger, while the question mark is face-local to the wiki page only (35-page closed set asserted); generator asserts stored-pairs == json verbatim and page-vs-json differing at exactly one couplet; 桮 appears zero times across all three snapshot faces. PAGE-NAME AUTHOR LINK, first instance: the page\'s title field renders 嚴公 as "[[author:嚴武|嚴公]]" -- the curator embeds an identification of the addressee in the title bar (the only such page in all 320; 嚴公 on exactly one ws page; four qts volumes carry the string; in the Tongjian 嚴公 occurs exactly once -- 嚴公素, a different man: same-surface different-person, counted only). The identification is registered, never adjudicated into a fact. Page form: a self-declared double base (from 杜工部集/卷12 + from2 全唐詩/卷227; closed sets 32/3 include this page); a 50%-self-rated page (closed set 92, pairing with V081\'s unrated page; the notes string\'s V073 registration stays closed and unquoted); a TRADITIONAL two-line category footer (traditional 255 vs simplified 34 -- two regimes against V081/V082, curator variance not upgraded, V048); no transcript shells (bare-poem regime, 291 pages). WORLD: Yan Wu\'s commission ledger enters first -- appointed Jiedushi of Xichuan (Baoying 1 window), memorializing Cui Gan as prefect of Lizhou, and "when Wu garrisoned Jianan again he bribed Zhang Xiancheng to get Gan" (two Yongtai 1 windows), each unique; the four registered Yan Wu segments (merging the two circuits, his death after three garrisons, Du Fu going to depend on him, Xu Zhidao blocking him) stay closed and unquoted. SAME CHARACTER TWO REALMS, twenty-seventh shape: the poem\'s "三朝出入榮" hangs a household doorplate while the Tongjian uses 三朝 exactly three times in three volumes for three other men (Shangyuan 1, Jianzhong 4, Yongzhen 1 windows asserted), zero in the histories, 三朝 on exactly one ws page -- same character, different realms, registered unconnected. 奉濟 (the post), 謳歌, 殘生: zero across the Tongjian. PERSON: the commentary\'s three faces of Yan Wu enter, all under OTHER poems\' entries -- the Guoshi bu note on the honorifics 堂老/閣老, "in Zhide 1 Wu, recommended by Fang Guan, was promoted to supervising secretary" (the Fang Guan case closed by V021, unquoted), and Gu Zhu\'s note "Wu\'s father Tingzhi was on friendly terms with Du, hence calling Wu \'the young one\' while calling himself \'the old man\'" -- the commentary-side face of the family-acquaintance ledger whose history-side wording V082 registered, the two never cross-proved; plus the Sitong Shihua note that poems by Gao Shi, Yan Wu, Wei Tiao and Guo Shou were appended to Du\'s collected works -- Yan Wu as poet, a third face, registered only. Notes filed under other poems do not back this poem nor date it: same-person-three-facings (page title / history / commentary), each in its own ledger, deliberately not merged into one verdict. KNOWN zero honestly recorded (thirty-ninth instance); body use-ceiling thirty-first instance -- V018\'s punctuated excerpt stays first and un-reopened.'


def build():
    L = []
    A = L.append
    A("""-- V083：杜甫《奉濟驛重送嚴公四韻》(work-t300-216) 四层背景（阶段 D 第 64 首·零新建源与转录面）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014、V015、V016、V017、V018、V020、V021–V024、V025、V026、V027、V033、V035、
--       V039、V042、V048、V049、V052、V053、V055–V082 已执行
--       （work-t300-216 与其 text-work-t300-216-ws（version_code=ws-fold——V018 立此诗正文走选本路：
--       存储八行实为选本 json 面拆八（「幾時桮重把」——桮在折叠账内——快照三面 桮 恰零）；
--       **本迁移六源全部复用零新建**——source-ws-t300-216（V018 立）、source-quantangshi-227
--       （V018 立/V052/V082 复用）、source-zizhi-tongjian-events（V014/V015 立）、
--       source-jiutangshu-dufu（V010 立/V011 核验）、source-xintangshu-wenyi（V016 立）、
--       source-dushi-xiangzhu（卷四——V017 立）、source-dushi-xiangzhu-05（卷五——V025 立）；
--       audit 断言本文件恰零枚 poetry_source INSERT、回滚恰零行 source 删除——**零新建第一枚**；
--       person-tang-du-fu 挂 PENDING 署名；判例在册句（V018 句读式「遠送從此別，……寂寞養殘生。」、
--       V018「header author=杜甫」、V073「notes {{Textquality|50%}}{{唐詩三百首}}」串、
--       V016/V022/V023/V024 严武奏辟语、V023 合两道语、V023/V024 薨三鎮劍南语、V022–V024 往依焉语、
--       V081 登床两形与「有時不冠」、V082 世舊两史与「乆之召補」、V021 房琯案语——只对照不重开）。
--
-- 数据源（可复现）：emit_v083.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（exit 0：V018 依赖面不断链，
--   216 锚+转录指针可复现）：
--   ws-poems/奉濟驛重送嚴公四韻.txt（恰名页存在——与 V082 消歧页名成两制；<poem> 对句连写四行
--   杯+？面；题栏 [[author:嚴武|嚴公]] 链全库恰一页；from/from2 双底本 32/3 闭域；50% 自报页
--   92 闭域；类目繁体两行（繁 255/简 34）；裸 poem 制 291 闭域；全页零 {{另}}/{{*}}+无壳断言）、
--   全唐詩快照卷227（锚恰一+{{:转录指针}}恰一——四净句 118 卷全零断言——**卷页转录面第一枚**；
--   {{: 5723 处 82 卷制度档扫；嚴公字样 4 卷只计数）、V018 存储面重建=选本 json 拆四逐字断言+
--   选本页 vs json 差行恰第 2 联断言+快照三面 桮 恰零断言（chinese-poetry 唐诗三百首.json 第 216 首）、
--   fetch.log（卷227 在册行——底本在册凭证只断言不入引）、通鑑卷221/222/224/228/236
--   （六枚逐字入引+六窗口断言）+通鑑 75 卷负证（驿名/讴歌/残生/净句全零；嚴武 9 处 4 卷/
--   嚴公恰一恰 tj-242/三朝恰三闭域）+史部负证（嚴武六处四书闭域；净句/三朝/奉濟全零）+
--   既有迁移引文域逐句查重——在册零重开、复用源在册前提全部生成时断言。
--
-- 做：4 BACKGROUND content/claim/background + 6 组逐字引用（(claim,source) 主键每对恰一行）+
--   4 background_line（五律八句 **2/2/2/2 顺次**：scene→1,2 city→3,4 world→5,6 person→7,8，
--   绑 text-work-t300-216-ws 的 8 行）+ **零新建 source（第一枚）** + 不碰 poetry_text_line。
-- 不做：**不新建任何 source**（audit 断言恰零枚 INSERT、回滚恰零行删除）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「卷页是一根指针，人名的认定写在题栏里」）：
--   * **卷页转录面**：vol227 面上此诗只有锚+{{:指针}}——诗体在卷快照零面；V018「同书异转录
--     第二证成立」的断言在册零重开，其卷面在本快照即此指针——这道缝只登记不推翻；转录正文
--     页不在快照内，不能据快照见其字；
--   * 三面字差（第 2 联 桮/杯）**只登记不裁决**——折叠 V018 在册；「？」标点差只选本页有面，
--     不排除编者另有所据本；
--   * **题栏认人（嚴公=嚴武）是整理者判断**：只登记不裁决，本迁移不以它铸史实；通鑑「嚴公」
--     恰一处是嚴公素另一人（同面异人只计数）；
--   * 本诗不考系年：通鑑三窗口只立该段纪年，注面无本诗编年注可采（注面皆他诗条目）——
--     **不主张本诗作于任何年**；
--   * 节度使账与诗为对照判决非史实因果——通鑑不因此诗存此段，诗不因通鑑作此句；
--   * 三朝两界只登不连：通鑑三处各自为人（上皇之乐/颜真卿/黄裳），不与诗面「三朝」连线；
--   * 注面四段挂**他诗条目**名下只登不挪（V081 崔明府判例同型）——不为本诗背书；
--   * 同人三面（题栏认/史面官账/注面世旧与诗人）各登各账**不铸一**（V082 崔旰两面对偶扩展）；
--   * 在册诸段（合两道/薨三鎮/往依焉/拒嚴武/登床/世舊措辞/有时不冠/房琯案）零重开只对照；
--   * 页名/类目繁简/50% 自报/裸 poem 制系整理者动作：非史料声明、不升格，V048 判例；
--   * 「奉濟驿名史部通鑑无名」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第卅九例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014/V015/V016/V017/V018/V020/V021–V027/V033/V035/V039/V042/V048/V049/V052/V053/
--     V055–V082 已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 82，不含 83
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-216-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-216',
--     'source-quantangshi-227','source-zizhi-tongjian-events','source-jiutangshu-dufu',
--     'source-xintangshu-wenyi','source-dushi-xiangzhu','source-dushi-xiangzhu-05');  -- 恰七行（全既有）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-216-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-216-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-216';                                  -- 8（2/2/2/2）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-216-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source;                                 -- 与执行前同数（零新建）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-216'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-216';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-216-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V083_rollback.sql（按 id 全枚举删除；**source 零删除**——本迁移零新建
--   （恰零枚，审计断言），七个用源全是既有行：ws-t300-216 系 V018 所立、quantangshi-227 系
--   V018 所立、tongjian/jiutangshu/xintangshu/dushi-xiangzhu(-05) 各系他迁移所立，绝不删；
--   work-t300-216 本体与其 text_line 8 行都是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. 零新建 source（第一枚：六源全部在册复用——见文件头与 audit） ----------')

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
            background_rows(BG, 'work-t300-216',
                            {'bg-216-scene': 'SCENE', 'bg-216-city': 'CITY',
                             'bg-216-world': 'WORLD', 'bg-216-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文 ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（五律八句 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-216-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(83, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        83, BG, CLAIMS, [],
        ['-- V083 精确回滚：只删 V083 插入的行（id 全枚举）。**source 零删除**——',
         '-- 本迁移零新建 source（恰零枚，审计断言）：ws-t300-216 系 V018 所立、',
         '-- quantangshi-227 系 V018 所立（V052/V082 复用）、tongjian/jiutangshu/xintangshu/',
         '-- dushi-xiangzhu(-05) 各系他迁移所立——七个用源全是既有行，绝不删；',
         '-- work-t300-216 本体与其 text_line 8 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V083',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '遠送從此別，……寂寞養殘生。', ['V018']),
        ('本诗署名在册语(V018 header——零重开前提)', 'header author=杜甫', ['V018']),
        ('本诗页 notes 50% 串(V073 在他页在册零重开前提)', '| notes    = {{Textquality|50%}}{{唐詩三百首}}', ['V073']),
        ('本诗选本页源已立(V018 立——复用前提)', 'source-ws-t300-216', ['V018']),
        ('本诗底本卷页源已立(V018/V052/V082——再复用前提)', 'source-quantangshi-227', ['V018', 'V052', 'V082']),
        ('杜集注卷四源已立(V017 立——复用前提)', 'source-dushi-xiangzhu', None),
        ('杜集注卷五源已立(V025 立——复用前提)', 'source-dushi-xiangzhu-05', None),
        ('杜甫传源已立(V010 立/V011 核验——复用前提)', 'source-jiutangshu-dufu', None),
        ('通鉴事件源已立(V014/V015——复用前提)', 'source-zizhi-tongjian-events', None),
        ('杜甫赞源已立(V016——复用前提)', 'source-xintangshu-wenyi', None),
        ('严武奏辟语四迁移在册零重开(本迁移不引前提)', '嚴武鎮成都，奏為節度', ['V016', 'V022', 'V023', 'V024']),
        ('V023 合两道语在册零重开前提', '合劍南東、西川為一道，以黃門侍郎嚴武為節度使', ['V023']),
        ('V023/V024 薨三镇语在册零重开前提', '劍南節度使嚴武薨。武三鎮劍南', ['V023', 'V024']),
        ('V022–V024 往依焉语在册零重开前提', '會嚴武節度劍南東、西川，往依焉。', ['V022', 'V023', 'V024']),
        ('V022–V024 再帅参谋语在册零重开前提', '武再帥劍南，表為參謀，檢校工部員外郎。', ['V022', 'V023', 'V024']),
        ('V081 在册有时不冠语(对照零重开前提)', '嚴武過之，有時不冠', ['V081']),
        ('V082 在册两史世舊语(注面世旧对照零重开前提)', '武與甫世舊，待遇甚隆，', ['V082'])):
    _mode = 'whole' if _needle.startswith('source-') else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('选本页 poem 行1', '遠送從此別，青山空復情。'),
        ('选本页 poem 行2(杯+？面)', '幾時杯重把？昨夜月同行。'),
        ('选本页 poem 行3(诗面三朝)', '列郡謳歌惜，三朝出入榮。'),
        ('选本页 poem 行4', '江村獨歸處，寂寞養殘生。'),
        ('题栏 author 链行(单品)', '| title    = 奉濟驛重送[[author:嚴武|嚴公]]四韻'),
        ('from 杜集行(3 闭域)', '| from     = 杜工部集/卷12'),
        ('from2 御定行(32 闭域)', '| from2     = 全唐詩/卷227'),
        ('类目繁体两行连写(255 制)', '[[Category:唐詩]]\n[[Category:五言律詩]]'),
        ('卷页锚+转录指针', '==[[奉濟驛重送嚴公四韻]]==\n{{:奉濟驛重送嚴公四韻}}'),
        ('通鑑拜西川节度段', '壬戌，以兵部侍郎嚴武為西川節度使。'),
        ('通鑑奏崔旰利州段', '初，劍南節度使嚴武奏將軍崔旰為利州刺史'),
        ('通鑑再镇赂求旰段', '及武再鎮劍南，賂山南西道節度使張獻誠以求旰'),
        ('通鑑三朝上元段', '陛下有三朝之樂'),
        ('通鑑三朝建中段', '顏真卿三朝舊臣'),
        ('通鑑三朝永贞段', '黃裳受恩三朝'),
        ('仇注五奉贈嚴八阁老锚', '{{SK anchor|奉贈嚴八閣老}}'),
        ('仇注五阁老称谓段', '國史補宰相相呼為堂老兩省相呼為閣老'),
        ('仇注五至德初累迁段', '至德初武以房琯薦累遷給事中'),
        ('仇注五顧注世旧段', '顧注武父挺之與公友善故稱武為妙年而自稱老夫'),
        ('仇注四麓堂诗话段', '高適嚴武韋迢郭受之詩附諸杜集皆有可觀')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM_A, WS_POEM_B, WS_POEM_C, WS_POEM_D, WS_TITLE, WS_FROM, WS_FROM2, WS_CAT2,
              VOL_POINTER, TJ_W1, TJ_W5, TJ_W6, TJ_3C1, TJ_3C2, TJ_3C3,
              Q5_ANCHOR, Q5_GUOLAO, Q5_ZHIDE, Q5_GUZHU, Q4_LUTANG]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：两面要素各入其源引文；卷面净句零入引；V018 句读式零重开；快照三面 桮 零入引
    ws_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-216-scene' and s == 'source-ws-t300-216')
    v_s = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-216-scene' and s == 'source-quantangshi-227')
    for tok in ('幾時杯重把？', '遠送從此別'):
        if tok not in ws_s:
            bad.append(f'选本面要素「{tok}」未入 SCENE 选本引文（三面账硬卡）')
    for tok in ('==[[奉濟驛重送嚴公四韻]]==', '{{:奉濟驛重送嚴公四韻}}'):
        if tok not in v_s:
            bad.append(f'转录指针面要素「{tok[:12]}…」未入 SCENE 卷页引文（转录面第一枚硬卡）')
    for tok in ('遠送從此別', '青山空復情', '列郡謳歌惜', '寂寞養殘生'):
        if tok in v_s:
            bad.append(f'净句「{tok}」混入卷页引文——卷面只有指针（转录面零面硬断言失效）')
    if '桮' in cited:
        bad.append('存储面 桮 混入了存原样引文（三面各从其录硬卡——桮只存在于存储/选本 json 面）')
    if '遠送從此別，……寂寞養殘生。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样面，句读式不重开')
    # CITY：题栏认人件入引；只计数声明入 locator；不升格声明入 locator
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-216-city' and s == 'source-ws-t300-216')
    for tok in ('[[author:嚴武|嚴公]]', '| from     = 杜工部集/卷12', '| from2     = 全唐詩/卷227',
                '[[Category:唐詩]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:14]}…」未入引文（闭域判决硬卡）')
    _c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-216-city' and s == 'source-ws-t300-216')
    if '不升格' not in _c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    if '{{Textquality|50%}}{{唐詩三百首}}' in cited:
        bad.append('V073 在册 notes 50% 串重开了——本迁移只对照不入引')
    # WORLD：六枚入引；窗口声明入 locator；在册四段与只计数针不得入引
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-216-world' and s == 'source-zizhi-tongjian-events')
    for tok in ('以兵部侍郎嚴武為西川節度使', '嚴武奏將軍崔旰為利州刺史', '張獻誠以求旰',
                '三朝之樂', '三朝舊臣', '受恩三朝'):
        if tok not in w_ex:
            bad.append(f'WORLD 通鉴引文缺要素「{tok}」（节度使账+三朝两界硬卡）')
    for tok in ('合劍南東、西川為一道', '嚴武薨', '往依焉', '拒嚴武'):
        if tok in cited:
            bad.append(f'在册语要素「{tok}」混入本迁移引文（零重开硬断言失效）')
    if '嚴公' in w_ex:
        bad.append('「嚴公」混入 WORLD 引文——同面异人只计数不入引（硬卡）')
    w_loc = next(loc for c, src, loc, _ in CITATIONS if c == 'claim-bg-216-world' and src == 'source-zizhi-tongjian-events')
    for tok in ('寶應元年', '永泰元年', '上元元年', '建中四年', '永貞元年'):
        if tok not in w_loc:
            bad.append(f'WORLD locator 须点出{tok}窗口')
    # PERSON：注面四段各入其源引文；他诗条目声明入 locator；两史世舊措辞零入引
    p5 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-216-person' and s == 'source-dushi-xiangzhu-05')
    p4 = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-216-person' and s == 'source-dushi-xiangzhu')
    for tok in ('奉贈嚴八閣老', '堂老兩省相呼為閣老', '累遷給事中', '武父挺之與公友善'):
        if tok not in p5:
            bad.append(f'PERSON 卷五注面要素「{tok}」未入引文（注面四段硬卡）')
    if '附諸杜集皆有可觀' not in p4:
        bad.append('麓堂诗话段未入 PERSON 卷四引文（诗人面硬卡）')
    for tok in ('嚴挺之乃有此兒', '武與甫世舊', '武以世舊', '有時不冠', '出甫為華州司功'):
        if tok in cited:
            bad.append(f'在册语「{tok}」混入本迁移引文（两史/V021/V081/V082 零重开硬卡）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '遠送從此別，……寂寞養殘生。', 'header author=杜甫',
        '{{Textquality|50%}}{{唐詩三百首}}', '嚴武鎮成都，奏為節度',
        '合劍南東、西川為一道', '劍南節度使嚴武薨', '會嚴武節度劍南東、西川，往依焉。',
        '武再帥劍南，表為參謀', '嚴挺之乃有此兒', '有時不冠', '乆之，召補京兆府功曹。',
        '武與甫世舊，待遇甚隆', '武以世舊，待甫甚善', '==[[野望 (杜甫)|野望]]==',
        '辛苦三城戍，長防萬里秋。', '琬考按三城戍兵', '==[[客至（喜崔明府相過）]]==',
        '戍鼓斷人行，……況乃未休兵。', '| author   = 杜甫', '十五載，禄山䧟京師',
        '大曆中，出瞿唐', '戎馬關山北', '吳楚東南坼', '凝碧池', '近鄉情更怯',
        '時所在寇奪', '甫家寓鄜', '關畿亂離', '兒女餓殍者數人。',
        '{{Textquality|50%}}{{唐詩三百首}}↑ [[全唐詩/卷539#風雨'), bad)
    check_shape(BG_LINES, {'bg-216-scene': (1, 2), 'bg-216-city': (3, 4),
                           'bg-216-world': (5, 6), 'bg-216-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-216-ws', 8, bad)
    # 零新建 source 第一枚（恰零枚正反断言；七既有源零删除）
    check_sources(sql, rb, [],
                  ('source-ws-t300-216', 'source-quantangshi-227', 'source-zizhi-tongjian-events',
                   'source-jiutangshu-dufu', 'source-xintangshu-wenyi', 'source-dushi-xiangzhu',
                   'source-dushi-xiangzhu-05'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=6)
    check_no_cast(sql, ('work-t300-216',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '转录面第一枚',      # SCENE
        '只登记不裁决',      # SCENE
        '正文第二引第三十一例',  # SCENE
        '题栏认人第一枚',    # CITY
        '同面异人',          # CITY
        '零新建 source 第一枚',  # CITY
        '不升格',            # CITY V048
        '三朝两界第 27 形态',  # WORLD
        '只登不连',          # WORLD
        '对照判决非史实因果',  # WORLD
        '只登不挪',          # PERSON V081 判例同型
        '同人三面各登各账',  # PERSON
        '不铸一',            # PERSON
        '读法',              # 收尾
        'KNOWN 零如实记录第卅九例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 83, bad)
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
        print(f'dry-run: sql {len(sql)} B, rollback {len(rb)} B — 引文 20 切片逐字过审且全部进引文；'
              f'V018 存储八行=选本 json 拆四逐字断言+选本页四行 vs json 差行恰第 2 联（杯+？/桮+，）'
              f'断言+卷227 锚恰一/转录串恰一断言+四净句 118 卷全零断言（**卷页转录面第一枚**）+'
              f'快照三面 桮 恰零断言+选本页零 {{{{另}}}}/{{{{*}}}} 与无壳断言+？恰一断言；'
              f'六处年标题窗口断言（寶應/永泰×2/上元/建中/永貞）；负证机器复查五层（通鉴驿名讴歌'
              f'残生净句全零+嚴武9 处4 卷/嚴公恰一恰 tj-242/三朝恰三闭域+全唐詩 {{?: 5723 处 82 卷'
              f'制度档扫与嚴公 4 卷分布+史部嚴武六处四书闭域与净句三朝奉濟全零+ws320 恰名页+奉濟/'
              f'嚴公/三朝/[[author: 各恰本页+50%页恰92+类目繁255 简34+五律76+from2 恰32+杜集3 页闭域'
              f'+onlyinclude 恰315+？页恰35+裸 poem 恰291+fetch 227 在册行断言，快照变动即中止）；'
              f'前提全库查重硬卡十七件（V073 notes 串/奏辟语/合两道/薨三镇/往依焉/再帅参谋/有时'
              f'不冠/两史世舊等在册零重开）+廿首引句零域断言+**七复用源在册前提断言**；SCENE 两面'
              f'要素入引+净句零入引硬断言+桮零入引断言+V018 句读式零重开断言；CITY 四形制件入引+'
              f'不升格声明入 locator+V073 串零入引硬断言；WORLD 六枚入引+在册四段零入引硬断言+嚴公'
              f'零入引断言+五窗口声明入 locator；PERSON 卷五四要素+卷四麓堂段入引硬卡+两史世舊与'
              f'挺之语与司功语零入引硬断言；判例只引不重开断言（含 V018/V021/V023/V024/V080/V081/'
              f'V082 诸句在内）；五律八句 2/2/2/2 形制断言；零 KNOWN 反向断言；**零新建 source 正反'
              f'断言（INSERT 恰零/回滚 source 删除恰零行）+七既有源零删除断言**；幂等/宽度/主键/'
              f'版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
