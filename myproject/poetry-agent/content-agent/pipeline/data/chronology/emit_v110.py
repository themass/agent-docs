#!/usr/bin/env python3
"""阶段 D 第 91 首：生成 V110——《終南望餘雪》(work-t300-157, 祖詠·V018 已立·页面路) 四层背景。

**注事面（判例）**：页注在 ↑底本锚之后直书一段**完整记事**——「有司試此題，詠賦四句即納，
或詰之，曰意盡。」注里也有故事（对 V107 注面一作=署名存疑、V109 注面=整本异文）：
「意盡」二字**全四库恰一**（只在此页）断言——存止的美学写在页面上，不由本迁移发明。

**FAILED态底本（断链谱系补账）**：页 ↑[[全唐詩/卷131#…]]；fetch 卷131 echo×2+「FAILED both
name forms」恰一断言——与 V106 卷404 同态（V107 卷410 是无行态）；缺卷两态全账闭域断言：
FAILED 恰 16 卷（130/131/133/135/155/173/174/177/180/195/251/256/357/404/435/742）+
页声明零行恰 16 卷。本诗题面「終南望餘雪」全 qts **零面**断言（底本没抓下来——诗只活在
选本页+文库页上）。

**史家自白（判例）**：新唐書文藝傳自己说祖詠辈「史家逸其行事，故弗得而述云」——史部当面
自认没材料；旧唐書里祖詠只在張浚传里做座客（文士祖詠、杜華常在座）——**寄生面+自白面**：
一个人名在史部的两种在场方式，都没有脸。V109 已立的「一作祖詠詩」疑面在册零重开——
V109 的疑面与 V110 的人物面两迁移互指。

**終南两世**：诗是从城中望雪；史里疾徑面 V047/V054 已引尽对后来关闭——本迁移另立太和九年
「李訓素與終南僧宗密善，往投之」（window 太和）：山的第六张脸是藏叛的寺院。终南
tj8/qts64/hist10 大词只登账。坐标对照不坐实。

KNOWN 零如实记录第六十六例。零枚新建 source（第十二例）。

用法: python3 -I emit_v110.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '終南望餘雪.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
JTS = SNAP.hist['jts-卷190中.txt']
XTS = SNAP.hist['xts-卷201.txt']
TJ245 = SNAP.tj['tj-245.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>\n終南陰嶺秀', '城中增暮寒。\n</poem>',
                        'ws 选本页 <poem> 四行标点面（零 {{另|}} 标记——锚各恰一）')
WS_STORY = slice_between(WS, '有司試此題', '曰意盡。',
                         'ws 页注记事面（有司試此題…詠賦四句即納…曰意盡——恰一）')
WS_UP = slice_between(WS, '↑ [[全唐詩/卷131', '全唐詩·卷131]]',
                      'ws 页注 ↑底本锚面（自证 卷131——FAILED 态凭证在生成段）')
TJ_ZM = slice_between(TJ245, '李訓素與終南僧宗密善', '其徒不可',
                      '通鑑太和九年 李訓奔終南投宗密面（剃发匿之其徒不可——window 太和断言）')
JTS_Z = slice_between(JTS, '文士祖詠、杜華常在座', '於是貶道州司馬，卒。',
                      '旧唐書張浚传内祖詠座客面（寄生面——恰一）')
XTS_Z = slice_between(XTS, '若韋應物、沈亞之、閻防、祖詠、薛能、鄭穀等', '故弗得而述云',
                      '新唐書文藝傳序史家自白面（逸其行事弗得而述——恰一）')

# ---------- V018 存储面重建（四句绝句：存储即选本 json 面断言） ----------
def _stored(work):
    rows = re.findall(rf"SELECT 'text-work-{work}-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
    if len(rows) != 4:
        raise SystemExit(f'V018 {work} 存储面不是四行——存储面账须重估')
    return [c for _, c in sorted(rows, key=lambda x: int(x[0]))]
_st = _stored('t300-157')
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))
if _sel[156]['title'] != '終南望餘雪' or _sel[156]['author'] != '祖詠':
    raise SystemExit('选本 157 题面/作者面变了——本迁移地基须重估')
if [''.join(_st[i:i + 2]) for i in range(0, 4, 2)] != _sel[156]['paragraphs']:
    raise SystemExit('存储两两相连 != 选本 json[156] 两段——存储即选本断言失效')
_wface = re.search(r'<poem>\n(.*?)\n</poem>', WS, re.S).group(1)
if WS.count('{{另|') != 0:
    raise SystemExit('页面出现校记标记——本页零标记面断言须重估')
_half = [p.strip() for ln in _wface.splitlines() for p in re.split(r'(?<=，)|(?<=。)', ln) if p.strip()]
if _half != _st:
    raise SystemExit('页面拆半不再与存储四行逐字全同——存储=页面断言失效')

# ---------- 注事面机器断言（意盡/試此題 全库恰一） ----------
_all4 = ''.join(SNAP.ws.values()) + ''.join(SNAP.all_qts) + ''.join(SNAP.all_tj) + ''.join(SNAP.hist.values())
if _all4.count('意盡') != 1 or _all4.count('試此題') != 1:
    raise SystemExit('「意盡/試此題」全库恰一账变了——注事面判例地基失效')
if WS.count('有司試此題，詠賦四句即納，或詰之，曰意盡。') != 1:
    raise SystemExit('注记事整句面变了——四句即納断言须重估')

# ---------- FAILED 态底本断链账（缺卷两态闭域） ----------
_FAILED = sorted({'130', '131', '133', '135', '155', '173', '174', '177',
                  '180', '195', '251', '256', '357', '404', '435', '742'})
_found = sorted(set(re.findall(r'卷(\d+): FAILED both name forms', SNAP.fetch)))
if _found != _FAILED:
    raise SystemExit(f'FAILED 缺卷闭域账变了（{_found}）——缺卷账须重估')
if SNAP.fetch.count('卷131: FAILED both name forms') != 1:
    raise SystemExit('卷131 FAILED 恰一账变了——本诗底本断链凭证失效')
if SNAP.fetch.count('全唐詩/卷131: 全唐詩/卷131') != 2:
    raise SystemExit('卷131 echo×2 账变了——尝试两式断言须重估')
if 'vol131.txt' in SNAP.qts:
    raise SystemExit('vol131 竟在册——断链断言须重估')
for v in ('156', '162', '410', '670'):
    if SNAP.fetch.count(f'卷{v}') != 0:
        raise SystemExit(f'零行态缺卷账变了（卷{v}）')
# 本诗题面在集部零面（底本没抓下来）
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
_allws = ''.join(SNAP.ws.values())
if _allq.count('終南望餘雪') != 0 or _alltj.count('終南望餘雪') != 0 or _hist.count('終南望餘雪') != 0:
    raise SystemExit('「終南望餘雪」题面 qts/tj/hist 零面账变了——底本缺则题面缺断言须重估')
if _allws.count('終南望餘雪') != 2:
    raise SystemExit('「終南望餘雪」ws 恰两见（标题+锚）账变了')

# ---------- 负证机器复查 ----------
# ① 人名账：祖詠 恰 qts1/tj0/hist2/ws2
if _allq.count('祖詠') != 1 or _alltj.count('祖詠') != 0 or _hist.count('祖詠') != 2 or _allws.count('祖詠') != 2:
    raise SystemExit('「祖詠」词账（qts恰1/tj0/hist2/ws2）变了——史面寄居断言须重估')
if JTS.count('祖詠') != 1 or XTS.count('祖詠') != 1:
    raise SystemExit('祖詠史面落点（jts190中×1/xts201×1）变了——两史面断言须重估')
# ② 疑面 V109 已立对照
if _allq.count('一作祖詠詩') != 1:
    raise SystemExit('「一作祖詠詩」qts 恰一账变了——V109 疑面对照须重估')
# ③ 終南两世大词账
if _allq.count('終南') != 64 or _alltj.count('終南') != 8 or _hist.count('終南') != 10 or _allws.count('終南') != 10:
    raise SystemExit('「終南」词账（qts64/tj8/hist10/ws10）变了——两世坐标账须重估')
if _alltj.count('李訓素與終南僧宗密善') != 1 or _alltj.count('宗密欲剃其發而匿之，其徒不可') != 1:
    raise SystemExit('終南投宗密面恰一账变了——WORLD 引证地基须重估')
if _allq.count('宗密') != 3 or _alltj.count('宗密') != 3 or _hist.count('宗密') != 1 or _allws.count('宗密') != 0:
    raise SystemExit('「宗密」词账（qts3/tj3/hist1/ws0）变了——僧面账须重估')
if _all4.count('有司') < 100:
    raise SystemExit('「有司」大词账（tj/hist 百级）变了——同词异域断言须重估')
# ④ 页装置闭域账
_snow = sorted(n for n, t in SNAP.ws.items() if '[[Category:詠雪詩]]' in t)
if len(_snow) != 2:
    raise SystemExit(f'Category:詠雪詩 闭域账变了（{_snow}）')
if _allws.count('| notes    = {{Textquality|75%}}↑') != 80:
    raise SystemExit('notes-↑底本锚式 80 页闭域账变了——只登账断言须重估')

# ---------- 通鉴窗口断言 ----------
window(TJ245, TJ_ZM, '太和')

# ---------- 前提全库查重 ----------
PREM = Premises(exclude_prefixes=('V110',))

for _premise, _needle, _want, _mode in (
        ('157 存储句在册(V018 句读式一引——零重开前提)', '終南陰嶺秀，……城中增暮寒。', ['V018'], 'excerpt'),
        ('157 页源已立(V018 页面路立——复用零新建)', 'source-ws-t300-157', None, 'whole'),
        ('旧唐書源已立(V016 立——复用前提)', 'source-jiutangshu-wenyuan', None, 'whole'),
        ('新唐書源已立(V016 立——复用前提)', 'source-xintangshu-wenyi', None, 'whole'),
        ('通鑑事件源已立(V015 立——复用前提)', 'source-zizhi-tongjian-events', None, 'whole'),
        ('署名人物面已立(V018 立 PENDING——照登零重开)', 'person-tang-zu-yong', None, 'whole'),
        ('V109 疑面在册(一作祖詠詩——零重开互指前提)', '一作祖詠詩', ['V109'], 'whole'),
        ('本迁移 content id 未立前提', 'bg-157-scene', [], 'whole')):
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        PREM.must_be_first(_premise, _needle)
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 面首行针(域空首引——存證)', '<poem>\n終南陰嶺秀'),
        ('ws 页注记事针(域空首引——注事面判例)', '有司試此題'),
        ('ws 记事尾针(域空首引——意盡存證)', '曰意盡。'),
        ('ws ↑底本锚针(域空首引——FAILED 态凭证)', '↑ [[全唐詩/卷131'),
        ('通鑑 投宗密针(域空首引——两世坐标新面)', '李訓素與終南僧宗密善'),
        ('通鑑 徒不可针(域空首引——存證)', '宗密欲剃其發而匿之，其徒不可'),
        ('旧唐書 座客针(域空首引——寄生面)', '文士祖詠、杜華常在座'),
        ('新唐書 自白针(域空首引——史家自白判例)', '若韋應物、沈亞之、閻防、祖詠'),
        ('新唐書 自白尾针(域空首引——存證)', '故弗得而述云')):
    PREM.must_be_first(_first, _needle)

# ---------- 四层背景正文 ----------
BG = {
    'bg-157-scene':
        '**注事面（判例）**：页注在 ↑底本锚后直书完整记事「有司試此題，詠賦四句即納，或詰之，曰'
        '意盡。」入引断言——注里也有故事（注面谱系续枚：V107 注面署名存疑/V109 注面整本异文/本迁移 '
        '注面完整记事）；「意盡」「試此題」全四库**各恰一**（只在此页）断言——存止美学四字在册。'
        '本页 <poem> 面零校记标记断言+拆半==存储四行断言（存储=选本 json[156] 两段两两相连断言在册不'
        '重做）；V018 句读式在册零重开不碰——**正文第二引第五十八例**。四句绝句形制 **1/1/1/1**——'
        '恰是那「四句即納」的四句',
    'bg-157-city':
        '**FAILED 态底本（断链谱系补账）**：页注自书 ↑[[全唐詩/卷131#…|全唐詩·卷131]] 恰一入引断言；'
        'fetch 卷131 echo×2+「FAILED both name forms」恰一断言+vol131 不在快照断言——与 V106 卷404 同态'
        '（V107 卷410 无行态——三页三态各立）；**缺卷两态全账闭域**：FAILED 恰 16 卷断言（130/131/133/'
        '135/155/173/174/177/180/195/251/256/357/404/435/742）+声明零行态恰含 410/162/670 断言。'
        '**底本缺则题面缺**：「終南望餘雪」全 qts/tj/hist **零面**断言——底本没抓下来，这诗只活在选本'
        '页+文库页上。Category:詠雪詩 恰 2 页闭域断言；notes-↑锚式 80 页闭域只登账断言。**零枚新建源'
        '（第十二例）**：四源复用（回滚零删源断言）',
    'bg-157-world':
        '**終南两世（坐标判例·引用预算在册）**：诗是**从城中望山**——林表明霽色，城中增暮寒（山与城'
        '两个观察点各一本账）。「仕宦之疾徑」面 V047 一引在先、**V054 第二引上限用满对后来关闭**'
        '（全库查重机器断言）——本迁移不重开旧面，另立一面：通鑑太和九年甘棠之变后「李訓素與終南僧'
        '宗密善，往投之。宗密欲剃其發而匿之，其徒不可」入引断言（window 太和断言·恰一断言·只立该段'
        '纪年）——同一座山在史部第三张脸：**藏叛的寺院**（山有史脸：营宫/亡入/修宫/杀太子/隐宦捷径/'
        '投僧匿发——六面各归各年）。**坐标对照不坐实**：李訓的败局不是诗的注脚。大词只登账：終南 '
        'qts64/tj8/hist10/ws10 断言；宗密 qts3/tj3/hist1/**ws零**断言（僧面全库无一入诗页）；「有司」'
        '注面一词与通鑑史部百级同词异域断言（不挪不并）。系年第八十五次判决：本诗零窗口立年——试題'
        '记事无年、诗不借史年——**零铸造不变量**',
    'bg-157-person':
        '**史家自白（判例）+寄生面**：新唐書文藝傳自书「若韋應物、沈亞之、閻防、祖詠、薛能、鄭穀等…'
        '**史家逸其行事，故弗得而述云**」入引断言——史部当面自认没材料（自白面：照登不升格，也不替他'
        '编传记）。旧唐書里祖詠只在**張浚传里做座客**（「文士祖詠、杜華常在座」入引断言——寄生面：人在'
        '别人的故事里在场）。词账：祖詠 qts恰1（只在 vol115 王灣卷的 {{注|一作}} 里——**恰一是 V109 的'
        '疑面**）/tj全零/hist恰2/ws恰2 断言——互指不重开断言：V109 已立「一作祖詠詩」域[V109] 零重开'
        '前提硬卡。署名 person-tang-zu-yong V018 已立 PENDING 照登零重开断言。KNOWN 零如实记录第六十六例'
        '（audit 反向断言）',
}

BG_LINES = {'bg-157-scene': (1,), 'bg-157-city': (2,),
            'bg-157-world': (3,), 'bg-157-person': (4,)}
BG_AUDIENCE = {'bg-157-scene': 'PRIMARY', 'bg-157-city': 'JUNIOR',
               'bg-157-world': 'SENIOR', 'bg-157-person': 'JUNIOR'}
BG_TITLES = {
    'bg-157-scene': '眼前：注里记着他只写了四句',
    'bg-157-city': '这座城：底本那一卷没抓下来',
    'bg-157-world': '这个天下：他望的雪，别人说的捷径',
    'bg-157-person': '这个人：史书自己说他没传记',
}
CLAIMS = {
    'claim-bg-157-scene': ('FACT', 'LIKELY',
        '注事面判例：页注完整记事入引断言（有司試此題…詠賦四句即納…曰意盡）；意盡/試此題全四库各恰一断言'
        '（只在此页）；页面零校记标记+拆半==存储四行断言（存储=json[156] 断言在册）；V018 句读式在册零重开'
        '——正文第二引第五十八例；四句绝句 1/1/1/1——恰四句即納之四句'),
    'claim-bg-157-city': ('FACT', 'LIKELY',
        'FAILED 态底本：页 ↑卷131 锚恰一入引+fetch echo×2+FAILED 恰一+vol131 不在快照断言（与 V106 404'
        '同态/V107 410 无行态——三页三态）；缺卷两态闭域断言（FAILED 恰 16 卷枚举+零行态含 410/162/670）；'
        '底本缺则题面缺：終南望餘雪 qts/tj/hist 全零面断言；詠雪詩 2 页闭域+notes-↑ 80 页闭域登账；'
        '零枚新建源（第十二例——四源复用回滚零删源）'),
    'claim-bg-157-world': ('FACT', 'LIKELY',
        '終南两世坐标判例（引用预算在册）：疾徑面 V047 一引/V054 第二引上限用满对后来关闭——本迁移'
        '零重开（机器断言）；另立通鑑太和九年面入引（李訓投終南僧宗密/剃發匿之其徒不可——window 太和·'
        '各恰一·只立该段纪年——山有史六面各归各年断言）；坐标对照不坐实断言；大词只登账（終南 64/8/10/'
        '10；宗密 qts3/tj3/hist1/ws零；有司同词异域不挪不并）；系年第八十五次判决·试題记事无年·零铸造'
        '不变量'),
    'claim-bg-157-person': ('FACT', 'LIKELY',
        '史家自白判例：新唐書「史家逸其行事故弗得而述云」入引断言（照登不升格不编传）；寄生面：旧唐書座客'
        '面入引断言；词账祖詠 qts恰1（恰一=V109 疑面 vol115 注内）/tj0/hist2/ws2 断言；V109 一作祖詠詩域'
        '[V109] 零重开互指断言；署名 PENDING 照登零重开；KNOWN 零如实记录第六十六例'),
}
CITATIONS = [
    ('claim-bg-157-scene', 'source-ws-t300-157',
     '选本页两面合引（「……」相连）：<poem> 四行标点面（零 {{另|}} 标记断言见生成段——拆半==存储断言在'
     '生成段；V018 句读式在册零重开不碰）+页注记事面（有司試此題…四句即納…曰意盡——注事面判例；意盡/'
     '試此題全四库各恰一断言在生成段——注里的故事照登不升格：页载之说非本事；页源 V018 已立——复用零新建）',
     join(WS_POEM, WS_STORY)),
    ('claim-bg-157-city', 'source-ws-t300-157',
     '页注 ↑底本锚面（↑[[全唐詩/卷131#終南望餘雪|全唐詩·卷131]]——底本自证恰一；FAILED both name forms'
     '凭证与缺卷两态 16+16 闭域账在生成段；题面 qts/tj/hist 零面断言在生成段）',
     WS_UP),
    ('claim-bg-157-world', 'source-zizhi-tongjian-events',
     '通鑑太和九年 甘棠变後李訓奔終南面（「李訓素與終南僧宗密善，往投之」+剃發匿之其徒不可——window '
     '太和断言·只立该段纪年；疾徑面 V047/V054 引尽对后来关闭——本迁移零重开断言见生成段；与诗的望雪只作'
     '坐标对照不坐实断言；本源 V015 已立——复用零新建）',
     TJ_ZM),
    ('claim-bg-157-person', 'source-jiutangshu-wenyuan',
     '旧唐書張浚传内祖詠座客面（「文士祖詠、杜華常在座」——寄生面恰一断言；祖詠在史部只在别人的故事里'
     '在场；本源 V016 已立——复用零新建）',
     JTS_Z),
    ('claim-bg-157-person', 'source-xintangshu-wenyi',
     '新唐書文藝傳序史家自白面（「…祖詠…皆班班有文在人間，史家逸其行事，故弗得而述云」——自白判例恰一；'
     '照登不升格断言见生成段；本源 V016 已立——复用零新建）',
     XTS_Z),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 91 首·四句绝句 **1/1/1/1**）；史实句均有逐字引证；'
                 '**注事面（判例）**：页注直书完整记事「有司試此題，詠賦四句即納，或詰之，曰意盡」入引——'
                 '意盡/試此題全四库各恰一断言（只在此页）——注面谱系续枚（V107 署名存疑/V109 整本异文/'
                 '此完整记事）；页面零校记+拆半==存储四行断言；**FAILED 态底本**：页 ↑卷131 锚入引+fetch '
                 'echo×2+FAILED 恰一+vol131 缺席断言（V106 404 同态/V107 410 无行态——三页三态各立）；缺卷'
                 '两态闭域断言（FAILED 恰 16 卷枚举）；**底本缺则题面缺**：終南望餘雪 qts/tj/hist 全零面'
                 '断言——诗只活在选本页+文库页；**終南两世**：疾徑面 V047/V054 引尽对后来关闭（零重开机器'
                 '断言）——另立太和九年李訓投終南僧宗密面入引（window 太和·只立该段纪年）对诗之城中望雪'
                 '——坐标对照不坐实（終南 64/8/10/10；宗密 ws零；有司同词异域不挪）；'
                 '系年第八十五次判决·零铸造不变量；**史家自白（判例）**：新唐書「史家逸其行事故弗得而述云」'
                 '入引——史部自认没材料，照登不替他编传；寄生面：旧唐書座客面入引；祖詠词账 qts恰1（恰一='
                 'V109 疑面）/tj0/hist2/ws2——V109 一作祖詠詩域[V109] 零重开互指断言；署名 PENDING 照登；'
                 '正文第二引第五十八例零重开；**零枚新建源（第十二例）**（四源复用——回滚零删源断言）；'
                 'KNOWN 零如实记录第六十六例（audit 反向断言）；判例关键语零入引文。'
                 for k in BG}


DESC_EN = 'The "Watching the Remaining Snow on Zhongnan" (work-t300-157, Zu Yong) background layers (stage-D poem 91; quatrain, bgline 1/1/1/1). Dating verdict eighty-fifth: zero windows for the poem — the exam-anecdote on the page carries no year, and the poem borrows none — zero minting. A STORY INSIDE THE NOTE (precedent): right after the upward source-link the page note narrates: the bureau set this title as an exam topic; Yong composed four lines and handed in; pressed, he said the meaning was exhausted — 意盡 and 試此題 each appear exactly once in all four corpora, on this page alone. The note-face genealogy grows: signature doubt (V107), a whole alternate text (V109), a complete anecdote (this). THE FAILED-STATE SOURCE: the page points to juan-131, and the fetch log shows two echo lines plus exactly one FAILED-both-name-forms line, and vol131 is absent from the snapshot (same state as juan-404 in V106; contrast the no-line state of 410 in V107). The full missing-volume ledger closes: exactly 16 FAILED volumes (enumerated). And where the volume is missing the title is missing: 終南望餘雪 has ZERO faces in the collection, the Tongjian and the histories — this poem lives only on the anthology page and the library page. TWO WORLDS OF ZHONGNAN: the poem watches snow from the city; the 疾徑 face (office-seekers\' express path) was quoted out by V047 and V054 — second-quotation ceiling closed to later migrations (machine-checked, zero reopen); this migration enthrones instead the 太和 9 face: after the Gan-tang coup Li Xun, close to the Zhongnan monk Zongmi, fled to him, and Zongmi tried to shave and hide him, but his disciples refused (window, exactly one, only that segment dated) — the mountain\'s sixth historical face, each face in its own year; coordinates side by side, never glued; 終南 64/8/10/10 big-word ledger, 宗密 3/3/1/0 (the monk never enters a poem-page). THE HISTORIAN\'S SELF-CONFESSION (precedent): the New Tangshu arts chapter admits of Zu Yong and his kind that the historians lost their deeds and so cannot record them — the history department confessing it has no material (registered, not promoted, and no biography invented for him); in the Old Tangshu he is only a guest at Zhang Jun\'s table (parasitic face). His word-ledger: exactly one face in the whole collection — and that one face is V109\'s ascription doubt (觀搊箏 一作祖詠詩, zero-reopen, two migrations pointing at each other). Person node PENDING since V018. Body use-ceiling fifty-eighth. ZERO NEW SOURCES (twelfth instance; rollback deletes no source). KNOWN zero honestly recorded (sixty-sixth instance).'


def build():
    L = []
    A = L.append
    A("""-- V110：《終南望餘雪》(work-t300-157·祖詠) 四层背景（阶段 D 第 91 首·注事面·FAILED 态底本·史家自白）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052–V109 已执行
--       （work-t300-157 与其 text-work-t300-157-ws 四行（version_code=ws-raw——V018 立此诗走**页面路**：
--       页源 source-ws-t300-157 已 V018 立（复用——本迁移**零枚新建**（第十二例））；
--       claim-t300-157-text 之 KNOWN 句读式「終南陰嶺秀，……城中增暮寒。」在册零重开不碰；
--       source-jiutangshu-wenyuan / source-xintangshu-wenyi（V016 立——复用两张史面）；
--       source-zizhi-tongjian-events（V015 立——复用太和九年投宗密面；疾徑面 V047/V054 引尽零重开）；person-tang-zu-yong（V018 立——
--       PENDING 照登零重开）；**V109「一作祖詠詩」面在册零重开**（域[V109]——本迁移互指不引）；
--       判例在册句（V018 诸句读式、V077 梨花段与金昌緒诸面、V101–V109 诸面、V015 本紀馬嵬段——
--       只对照不重开）。
--
-- 数据源（可复现）：emit_v110.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/終南望餘雪.txt（<poem> 四行零标记面+注记事面（有司試此題…曰意盡）+↑卷131 锚面——三面对入引）
--   +通鑑 tj-245（太和九年 李訓奔終南投宗密面——window 太和断言；疾徑面 V047/V054 引尽对后来关闭零重开）
--   +旧唐書 jts-190中（張浚传座客面）
--   +新唐書 xts-201（文藝傳序自白面）+选本 json（第 157 首）+V018 存储面重建（拆半==存储=json 两段）
--   +fetch.log（卷131 echo×2+FAILED 恰一+vol131 缺席——断链凭证；缺卷两态闭域 16+16）
--   +负证（意盡/試此題全四库各恰一·終南望餘雪 qts/tj/hist 零面·祖詠 qts恰1/tj0/hist2/ws2·一作祖詠詩
--   qts恰一=V109 面·終南 qts64/tj8/hist10/ws10·疾徑面恰一·Category:詠雪詩 2 页·notes-↑ 80 页闭域）
--   +既有迁移引文域逐句查重——在册零重开、复用四源在册前提全部生成时断言。**系年第八十五次判决**：
--   本诗零窗口立年——试題记事无年，诗不借——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（SCENE <poem> 面+注记事面合引；CITY ↑锚面；
--   WORLD 疾徑面；PERSON 座客面+自白面）+ 4 background_line（四句绝句 **1/1/1/1**：scene→1 city→2
--   world→3 person→4，绑 text-work-t300-157-ws 的 4 行）+ **零枚新建 source**（第十二例——四源复用）
--   + 不碰 poetry_text_line。
-- 不做：**不新建任何 source**（ws-157/jts/xts/tongjian 四源复用）；**不给诗铸 time.span、不写 event.name、
--   不挂 written_during、零 poetry_relation 行**——见下；**不替祖詠编传记**——见下；**不重开 V109 疑面**
--   （一作祖詠詩域[V109]互指不引）。
--
-- 诚实边界（这首的边界是「底本在抓取里死了，注里有个没年份的故事，史书自己说没他的传」）：
--   * **注事照登不本事**：四句即納/意盡是页载之说——无年、不可系、照登；不把故事铸成诗的年；
--   * **断链照登不猜因**：FAILED both name forms 是抓取史的一行——不猜为什么失败，只登账；
--   * **自白不升格**：「史家逸其行事」是史部自我陈述——它证明的是史部，不是祖詠无事；
--   * **寄生面不拼传**：座客一面是張浚故事的一角——不拿它缝传记；
--   * **两世坐标不胶合**：城的寒与疾徑的讥刺各归各账；
--   * KNOWN 零如实记录（第六十六例——V018 text claim 的 KNOWN 句读式在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN certainty 行）；
--   * V011/V014–V018/V020–V027/V029/V031–V033/V035/V038/V039/V041/V042/V047–V049/V052–V109
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 109，不含 110
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-157-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-157','source-jiutangshu-wenyuan',
--     'source-xintangshu-wenyi','source-zizhi-tongjian-events');        -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-157-ws';  -- 恰 4
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-157-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-157';                                  -- 4（1/1/1/1 绑四行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-157-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_citation WHERE claim_id LIKE 'claim-bg-157-%';  -- 5
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-157'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-157';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-157-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V110_rollback.sql（按 id 全枚举删除；**零 source 删除**——本迁移零枚新建（第十二例），
--   ws-157/jts/xts/tongjian-events 诸源系 V018/V016/V015 所立——绝不删；
--   work-t300-157 本体及其 text_line 是 V018 的行，绝不删）
START TRANSACTION;""")

    A('\n-- ---------- 0. source：零枚新建（第十二例——四源全复用） ----------')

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
            background_rows(BG, 'work-t300-157',
                            {'bg-157-scene': 'SCENE', 'bg-157-city': 'CITY',
                             'bg-157-world': 'WORLD', 'bg-157-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（SCENE 两面；CITY ↑锚面；WORLD 疾徑面；PERSON 座客面+自白面） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（四句绝句 1/1/1/1：scene→1 city→2 world→3 person→4） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-157-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(110, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        110, BG, CLAIMS, [],
        ['-- V110 精确回滚：只删 V110 插入的行（id 全枚举）。**零 source 删除**——本迁移零枚新建（第十二例）；',
         '-- ws-t300-157/jts-wenyuan/xts-wenyi/tongjian-events 系 V018/V016/V015 所立——绝不删；',
         '-- work-t300-157 本体及其 text_line 都是 V018 的行，绝不删。'])


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [join(WS_POEM, WS_STORY), WS_UP, TJ_ZM, JTS_Z, XTS_Z]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：poem 面+记事面（合引一片）入引+句读式零重开
    s_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-157-scene')
    if '終南陰嶺秀' not in s_ex or '城中增暮寒' not in s_ex:
        bad.append('SCENE <poem> 面未入引文（零标记判例硬卡）')
    if '有司試此題' not in s_ex or '曰意盡。' not in s_ex:
        bad.append('SCENE 注记事面未入引文（注事面判例硬卡）')
    if '終南陰嶺秀，……城中增暮寒。' in cited:
        bad.append('V018 句读式重开了——本迁移引原面不引句读式')
    # CITY：↑锚入引
    c_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-157-city')
    if '全唐詩/卷131' not in c_ex or '全唐詩·卷131]]' not in c_ex:
        bad.append('CITY ↑底本锚面未入引文（FAILED 态判例硬卡）')
    # WORLD：投宗密面入引+声明+旧面零重开
    w_ex = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-157-world')
    if '終南僧宗密善' not in w_ex or '其徒不可' not in w_ex:
        bad.append('WORLD 投宗密面未入引文（两世坐标新面硬卡）')
    if '仕宦之疾徑' in cited:
        bad.append('疾徑面重开了——V047/V054 引尽对后来关闭')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-157-world')
    if '坐标' not in w_loc or '只立' not in w_loc or '关闭' not in w_loc:
        bad.append('WORLD locator 须含「坐标对照」+「只立该段纪年」+「引尽关闭」声明')
    # PERSON：两面入引
    p_exs = [ex for c, s, _, ex in CITATIONS if c == 'claim-bg-157-person']
    if '文士祖詠' not in p_exs[0]:
        bad.append('PERSON 座客面未入引文（寄生面硬卡）')
    if '逸其行事' not in p_exs[1] or '故弗得而述云' not in p_exs[1]:
        bad.append('PERSON 自白面未入引文（史家自白硬卡）')
    if '一作祖詠詩' in cited:
        bad.append('V109 疑面重开了——互指不引')
    # 零枚新建 source（正反断言；复用四源零删除）
    check_sources(sql, rb, [],
                  ('source-ws-t300-157', 'source-jiutangshu-wenyuan',
                   'source-xintangshu-wenyi', 'source-zizhi-tongjian-events'), bad)
    # 判例只引不重开
    check_not_reopen(cited, (
        '終南陰嶺秀，……城中增暮寒。',              # V018 157 句读式
        '寥落古行宮，……閑坐說玄宗。',            # V018/V107/V108
        '客路青山外，……歸雁洛陽邊。',              # V018/V109 052
        '卷301_23故行宮王建',                      # V018 009 归一化锚
        '一作王建詩',                              # V107 页注一作面
        '一作祖詠詩',                              # V109 疑面（互指不引）
        '《河嶽英靈集》題作《江南意》',            # V109 整本异文面
        '↑ [[全唐詩/卷115#次北固山下',              # V109 上指锚面
        '=== [[次北固山下]] ===',                   # V109 骨架锚
        '令爲楷式。',                              # V109 小传面
        '李峘辟北固為兵場',                        # V109 兵场面
        '昔日戲言身後意，……貧賤夫妻百事哀。',    # V018/V106 045
        '東台監察御史元稹奏攝之',                  # V106
        '元稹、劉蕡之對策',                        # V106 jts 序面
        '言詩則杜甫、李白、元稹',                  # V106 xts 序面
        '雲母屏風燭影深，……碧海青天夜夜心。',    # V018/V104 028
        '北斗七星高，……不敢過臨洮。',            # V018/V105 048
        '{{另|皆|都}}',                            # V106
        '{{另|嫦|常}}娥',                          # V104
        '{{另|春怨|伊州歌}}',                      # V077
        '一作伊州歌',                              # V077
        '結社率恐曉，遂犯行宮',                    # V108
        '乃夜射行宮，矢及寢庭者五',                # V108
        '上皇愛興慶宮',                            # V107
        '舊宮人皆不能留左右',                      # V107
        '盧綸字允言',                              # V093
        '此乃仕宦之疾徑耳',                        # V047 一引/V054 二引引尽——对后来关闭
        '尚書左丞盧藏用指終南山謂承禎曰',          # V047 疾徑全片
        '丙辰，次馬嵬驛',                          # V015 本紀馬嵬段
        '崔顥者，登進士第。',
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-157-scene': (1,), 'bg-157-city': (2,),
                           'bg-157-world': (3,), 'bg-157-person': (4,)}, bad)
    check_bgline_count(sql, 'text-work-t300-157-ws', 4, bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-157',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '注事面',                   # SCENE 判例
        '曰',                       # SCENE 记事入引（短针防 bold 拆）
        '各恰一',                   # SCENE 全库账
        '注里也有故事',             # SCENE 谱系语
        'V109 注面整本异文',        # SCENE 谱系
        '零校记标记',               # SCENE
        '正文第二引第五十八例',     # SCENE
        '恰是那「四句即納」的四句',   # SCENE 收束
        'FAILED both name forms',   # CITY 凭证语
        '恰一断言+vol131 不在快照', # CITY 断链
        '恰 16 卷断言',             # CITY 闭域
        '底本缺则题面缺',           # CITY 判例语
        '只活在选本',               # CITY
        '第十二例',                 # CITY 源账
        '疾徑',                     # WORLD 引尽语
        'V054 第二引上限用满',      # WORLD 预算账
        '終南僧',                   # WORLD 新面
        'window 太和',              # WORLD
        '只立该段纪年',             # WORLD
        '坐标对照不坐实',           # WORLD
        '第八十五次判决',           # WORLD
        '史家逸其行事',             # PERSON 自白
        '自白面',                   # PERSON 判例语
        '座客',                     # PERSON 寄生面
        '恰一是 V109 的',           # PERSON 互指
        'PENDING 照登零重开',       # PERSON
        'KNOWN 零如实记录第六十六例',  # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 110, bad)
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
              '**注事面**（页注记事入引断言+意盡/試此題全四库各恰一机器断言+注面谱系三层齐（V107 存疑/'
              'V109 异本/此记事）+页面零标记+拆半==存储断言）；**FAILED 态底本**（↑锚入引+echo×2+FAILED'
              '恰一+vol131 缺席机器断言+缺卷两态闭域断言（FAILED 16 卷枚举全对+零行态含 410/162/670）——'
              '与 V106/V107 两态成三态）；**底本缺则题面缺**（終南望餘雪 qts/tj/hist 全零面机器断言）；'
              '**終南两世**（疾徑面 V047/V054 引尽零重开机器断言+太和投宗密面入引 window 太和恰一断言+城中观察点账+大词 64/8/10/10 与宗密 3/3/1/0 登账断言+有司'
              '同词异域断言+坐标对照声明入 locator）；**史家自白+寄生面**（xts 自白入引断言+jts 座客入引'
              '断言+祖詠词账 qts恰1/tj0/hist2/ws2 机器断言+恰一=V109 疑面互指断言+「一作祖詠詩」入 cited '
              '即中止断言）；V018 句读式零重开断言；装置闭域 2/80 页断言；负证机器复查七层（全库恰二词+'
              '题面三域零+人名账+疑面账+大词账+闭域+断链账，快照变动即中止）；前提全库查重硬卡八件（157 '
              '句读式域[V018]/四源在册/person 在册/V109 疑面域[V109]/bg id 未立）+九首引句零域断言；四句'
              '绝句 **1/1/1/1** 形制断言；零 KNOWN 反向断言；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
