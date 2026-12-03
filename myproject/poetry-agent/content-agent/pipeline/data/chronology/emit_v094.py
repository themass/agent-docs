#!/usr/bin/env python3
"""阶段 D 第 75 首：生成 V094——張九齡《望月懷遠》(work-t300-233, V018 已立) 四层背景。

**零校记账（V090/V091 同型）**：全页 {{另|}} **零枚**断言——存储面（V018 八行）=选本 json 四联
=页面诗面逐字全同（无剥记可剥）。诗名满天下而快照净句八针 tj/hist/qts **全零**——名句零面即零面。

**转录面只登账（V090 判例第四枚）**：vol048 锚「== [[望月懷遠]] ==」（**空格形锚**——与卷245/279
的紧排形不同）+指针「{{:望月懷遠}}」（qts-wide 各恰一·域空首引）；source-quantangshi-048 未立
（ledgered not quoted）。「望月懷遠」题面簇 qts=2/ws=2/tj=0/hist=0 拆账。

**类目中秋单页闭域**：本页是全快照唯一挂「[[Category:中秋]]」的选本页——类目是整理者动作
（V048 不升格）；五言律詩 76 页闭域；notes 行 {{Textquality|100%}}（29 页闭域——本页是满分级面）。

**WORLD 两通鉴窗口**：W1 tj-213 開元二十年「前中書侍郎張九齡時居母喪，起復中書侍郎，並同平章事。」
（夺情起复面）；W2 tj-219 至德二年「上皇思張九齡之先見，為之流涕，遣中使至曲江祭之，厚恤其家。」
（追祭面——先见安禄山反的身后追认）。tj-214 罢相/风度诸面**只登不引**（该卷年题结构不支持窗口
断言——诚实记账）；「張九齡」tj×20 拆账；「曲江」tj9/hist10 拆账。系年第六十九次判决：零铸造。

**PERSON 本传零锚+两面入引**：快照 jts/xts **无張九齡本传锚**断言（本传在本快照十四文件之外——
诚实边界）——人物面改由三张侧面构成：①jts-190上 張說評文面「張九齡之文，如輕縑素練，實濟時用，
而微窘邊幅。」（全hist恰一·域空首引）；②qss-04 杜詩注家引「張九齡詩欲寄雙飛翼」（注家流通面——
引的是感遇句不是本诗——零并读）；③tj-210「左拾遺曲江張九齡」（只登拆账）。source-jiutangshu-wenyi
源复用（V016）+source-dushi-xiangzhu 复用（V017）。**恰零枚新建 source（V083 同型第六枚）**——
复用四枚：source-ws-t300-233（V018）/source-zizhi-tongjian-events（V015）/source-jiutangshu-wenyuan
（V016）/source-dushi-xiangzhu（V017）。KNOWN 零如实记录第五十例。

用法: python3 -I emit_v094.py --out-sql <path> --out-rollback <path> [--dry-run]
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
PAGE = '望月懷遠.txt'
WS = SNAP.ws[PAGE]
V018 = (POETRY_SQL_DIR / 'V018__tang300_ws_verified.sql').read_text(encoding='utf-8')
V48 = SNAP.qts['vol048.txt']
TJ213 = SNAP.tj['tj-213.txt']
TJ219 = SNAP.tj['tj-219.txt']
J190U = SNAP.hist['jts-卷190上.txt']
QSS4 = SNAP.hist['qss-卷04.txt']

# ---------- 切片（唯一锚点，逐字节） ----------
WS_POEM = slice_between(WS, '<poem>', '</poem>',
                        'ws 选本页 <poem> 四联名面存原样（**零校记账**——全页 {{另|}} 零枚断言在生成段）')
WS_HDR = slice_between(WS, '{{header',
                       '| notes    = {{Textquality|100%}}↑ [[全唐詩/卷048#望月懷遠|全唐詩·卷048]]',
                       'ws 页头 header 八行（含「| times    = 唐」域空首引；notes 行 {{Textquality|100%}}'
                       '——29 页满分级闭域+↑ 回指 vol048 转录面）')
WS_CAT = slice_between(WS, '[[Category:中秋]]', '[[Category:五言律詩]]',
                       'ws 页尾 category 三行（**中秋单页闭域**含本页/五言律詩 76 页闭域——整理者动作不升格）')
W_QIFU = slice_between(TJ213, '前中書侍郎張九齡時居母喪，起復中書侍郎，並同平章事。',
                       '前中書侍郎張九齡時居母喪，起復中書侍郎，並同平章事。',
                       '通鑑 tj-213 開元二十年起复面（全快照恰一·域空首引）')
W_ZHUIJI = slice_between(TJ219, '上皇思張九齡之先見，為之流涕，遣中使至曲江祭之，厚恤其家。',
                         '上皇思張九齡之先見，為之流涕，遣中使至曲江祭之，厚恤其家。',
                         '通鑑 tj-219 至德二年追祭曲江面（全快照恰一·域空首引）')
J_PINGWEN = slice_between(J190U, '張九齡之文，如輕縑素練，實濟時用，而微窘邊幅。',
                          '張九齡之文，如輕縑素練，實濟時用，而微窘邊幅。',
                          '旧唐書卷190上 張說評文面（全hist恰一·域空首引）')
Q_SHUANGFEI = slice_between(QSS4, '張九齡詩欲寄雙飛翼', '張九齡詩欲寄雙飛翼',
                            '杜詩詳註卷四 注家引張九齡诗面（全hist恰一·域空首引）')

# ---------- V018 存储面重建（存储=选本 json=页面诗面 逐字全同；零校记） ----------
_V18 = re.findall(r"SELECT 'text-work-t300-233-ws' AS version_id, (\d+) AS line_seq, '(.*?)' AS content", V018)
if len(_V18) != 8:
    raise SystemExit('V018 t300-233 存储面不是八行——存储面账须重估')
_stored = [c for _, c in sorted(_V18, key=lambda x: int(x[0]))]
_sel = json.loads(pathlib.Path('/Users/gqli/work/xuexi/chinese-poetry/全唐诗/唐诗三百首.json')
                  .read_text(encoding='utf-8'))[232]
if _sel['title'] != '望月懷遠' or _sel['author'] != '張九齡':
    raise SystemExit('选本 233 题面/作者面变了——题面账须重估')
if [''.join(_stored[i:i + 2]) for i in range(0, 8, 2)] != _sel['paragraphs']:
    raise SystemExit('存储拆四联 != 选本 json 四联——存储面即选本 json 面断言失效')
if WS.count('{{另|') != 0:
    raise SystemExit(f'本页 {{另|}} 不再零枚（{WS.count("{{另|")}）——零校记账须重估')
if ''.join(l.strip() for l in re.search(r'<poem>(.*?)</poem>', WS, re.S).group(1).split('\n') if l) \
        != ''.join(_stored):
    raise SystemExit('页面诗面不再与存储逐字全同——存储即页面诗面断言失效')

# ---------- 负证机器复查 ----------
_allq = SNAP.all_qts
_alltj = SNAP.all_tj
_hist = ''.join(SNAP.hist.values())
# ① 净句八针 通鑑/史部/全唐詩 全零（名句零面即零面）
for _c in _stored:
    _net = _c.rstrip('，。？！、')
    if _alltj.count(_net) != 0 or _hist.count(_net) != 0 or _allq.count(_net) != 0:
        raise SystemExit(f'净句「{_net}」在通鑑/史部/全唐詩不再全零——零面账须重估')
# ② vol048 转录面各恰一（空格形锚）+ 题面簇
if V48.count('== [[望月懷遠]] ==') != 1 or _allq.count('== [[望月懷遠]] ==') != 1:
    raise SystemExit('vol048 空格形锚不再 qts-wide 恰一——转录面账须重估')
if _allq.count('{{:望月懷遠}}') != 1:
    raise SystemExit('vol048 转录指针不再 qts-wide 恰一——转录面账须重估')
if _allq.count('望月懷遠') != 2 or sum(t.count('望月懷遠') for t in SNAP.ws.values()) != 2 \
        or _alltj.count('望月懷遠') != 0 or _hist.count('望月懷遠') != 0:
    raise SystemExit('「望月懷遠」题面簇分布变了——题面拆账须重估')
# ③ 本传零锚断言（张九龄本传在本快照之外——人物面走侧面）
if _hist.count('=張九齡=') != 0 or _hist.count('==張九齡==') != 0:
    raise SystemExit('快照出现張九齡本传锚——本传零锚断言须重估（人物面构造要改）')
if _alltj.count('張九齡') != 20:
    raise SystemExit('「張九齡」通鑑计数不再恰二十——拆账须重估')
if _alltj.count('曲江') != 9 or _hist.count('曲江') != 10:
    raise SystemExit('「曲江」分布变了——称地拆账须重估')
# ④ 评文面/注家面唯一性 + 欲寄雙飛翼跨域
if _hist.count('張九齡之文，如輕縑素練，實濟時用，而微窘邊幅。') != 1:
    raise SystemExit('舊唐書評文面不再全hist恰一——评文面账须重估')
if _hist.count('張九齡詩欲寄雙飛翼') != 1 or sum(t.count('欲寄雙飛翼') for t in SNAP.ws.values()) != 0 \
        or _allq.count('欲寄雙飛翼') != 0:
    raise SystemExit('注家引「欲寄雙飛翼」面变了——跨域消歧拆账须重估')
# ⑤ fetch.log 在册凭证 + 类目/形制闭域 + 页名唯一
if SNAP.fetch.count('全唐詩/卷048 -> vol048.txt 3263 chars') != 1:
    raise SystemExit('fetch.log 卷048 在册行变了——底本凭证断言失效')
if [k for k in SNAP.ws if k == PAGE] != [PAGE]:
    raise SystemExit('ws 页名唯一性账须重估')
_zq = [k for k, t in SNAP.ws.items() if '[[Category:中秋]]' in t]
_q5 = [k for k, t in SNAP.ws.items() if '[[Category:五言律詩]]' in t]
_tq = sum(1 for t in SNAP.ws.values() if 'Textquality|100%' in t)
_tm = sum(1 for t in SNAP.ws.values() if '| times    = 唐' in t)
if len(_zq) != 1 or PAGE not in _zq or len(_q5) != 76 or _tq != 29 or _tm != 101:
    raise SystemExit(f'类目/形制闭域账变了（中秋 {len(_zq)}/五言律詩 {len(_q5)}/Textquality100 {_tq}/times {_tm}）')

# ---------- 通鉴窗口断言 ----------
window(TJ213, W_QIFU, '開元二十')
window(TJ219, W_ZHUIJI, '至德二年')

# ---------- 四层背景正文 ----------
BG = {
    'bg-233-scene': (
        '**零校记账（V090/V091 同型）**：全页 {{另|}} **零枚**断言——存储面（V018 八行）=选本 json '
        '四联=页面诗面逐字全同（生成断言，无剥记可剥）。诗名满天下而快照**净句八针 tj/hist/qts 全零**'
        '断言——**名句零面即零面**：「海上生明月」这样的句子在本地三库无一处（不排除他书——无快照即'
        '不能说）。'
        '**正文第二引第四十二例**：V018 句读式「海上生明月，……還寢夢佳期。」一引在先零重开硬断言。',
    ),
    'bg-233-city': (
        '**转录面只登账（V090 判例第四枚）**：此诗在《全唐詩》卷面**无正文**——vol048 只锚「== [[望月'
        '懷遠]] ==」（**空格形锚**——与卷245/279 紧排形不同，逐字节照登）+ 转录指针「{{:望月懷遠}}」'
        '（qts-wide 各恰一断言）；净句八针 118 卷**全零**断言——**source-quantangshi-048 未立'
        '（ledgered not quoted）**。「望月懷遠」题面簇 qts=2（锚+指针）/ws=2（title 行+notes 回指链）/'
        'tj=hist=0 拆账。页头八行含「| times    = 唐」域空首引；notes 行 {{Textquality|100%}}——全快照'
        '仅 29 页满分级（闭域断言）本页在列。category 三行（**中秋单页闭域**含本页——节令类目是本诗'
        '在后世语境中的位置，整理者动作：非史料声明、不升格 V048；五言律詩 76 页闭域）。',
    ),
    'bg-233-world': (
        '**两通鉴窗口（生平面与追祭面）**：W1 tj-213 開元二十年「前中書侍郎張九齡時居母喪，起復中書'
        '侍郎，並同平章事。」——夺情起复面（全快照恰一·域空首引·窗口断言）；W2 tj-219 至德二年「上皇'
        '思張九齡之先見，為之流涕，遣中使至曲江祭之，厚恤其家。」——身后追祭面（全快照恰一·域空首引·'
        '窗口断言）。tj-214 罢相/风度/千秋金鏡録诸面**只登不引**——该卷年题结构不满足窗口断言，宁登'
        '不引（诚实记账）；「張九齡」通鑑×20 拆账；「曲江」tj9/hist10 拆账（称地面）。净句八针通鑑/'
        '史部全零。**系年第六十九次判决**：两窗口只立该段纪年（開元二〇起复/至德二追祭——皆人物际遇'
        '面，与本诗语境不相连）——**零铸造不变量**——不主张本诗作于任何年。',
    ),
    'bg-233-person': (
        '**本传零锚+两张侧面入引**：快照十四史文件**无張九齡本传锚**断言（「=張九齡=」=0——本传在'
        '本快照之外；宰相传在宰辅卷，不在文苑——无锚即无锚）——人物面由侧面构成：①旧唐書卷190上 張說'
        '評文面「張九齡之文，如輕縑素練，實濟時用，而微窘邊幅。」（同时代文评——全hist恰一·域空首引）；'
        '②杜詩詳註卷四 注家引「張九齡詩欲寄雙飛翼」（**注家流通面**——注家引的是感遇句不是本诗——'
        '跨域消歧断言：「欲寄雙飛翼」ws/qts=0，只在此注；零并读本诗）。tj-210「左拾遺曲江張九齡」'
        '只登拆账。V018 署名 claim 挂 PENDING 零重开。**恰零枚新建 source（V083 同型第六枚）**——'
        '复用四枚：source-ws-t300-233（V018 立）/source-zizhi-tongjian-events（V015 立）/'
        'source-jiutangshu-wenyuan（V016 立）/source-dushi-xiangzhu（V017 立）；audit 断言本文件零 '
        'source INSERT、回滚零 source 删除。**KNOWN 零如实记录第五十例**（audit 反向断言）。',
    ),
}
BG = {k: (v[0] if isinstance(v, tuple) else v) for k, v in BG.items()}

BG_LINES = {'bg-233-scene': (1, 2), 'bg-233-city': (3, 4),
            'bg-233-world': (5, 6), 'bg-233-person': (7, 8)}
BG_AUDIENCE = {'bg-233-scene': 'PRIMARY', 'bg-233-city': 'JUNIOR',
               'bg-233-world': 'SENIOR', 'bg-233-person': 'JUNIOR'}
BG_TITLES = {
    'bg-233-scene': '眼前：八行满月与零校记',
    'bg-233-city': '这座城：转录面与中秋单页',
    'bg-233-world': '这个天下：起复与追祭两窗口',
    'bg-233-person': '这个人：文评与注家两面',
}
CLAIMS = {
    'claim-bg-233-scene': ('FACT', 'LIKELY',
        '零校记账（V090/V091 同型）：全页 {{另|}} 零枚断言；存储面（V018 八行）=选本 json 四联=页面'
        '诗面逐字全同断言（生成段）；净句八针 tj/hist/qts 全零断言（名句零面即零面）；正文第二引第'
        '四十二例零重开（V018 句读式不重开断言）'),
    'claim-bg-233-city': ('FACT', 'LIKELY',
        '转录面只登账（V090 判例第四枚）：vol048 空格形锚+转录指针 qts-wide 各恰一断言；净句八针 118 '
        '卷全零断言（source-quantangshi-048 未立·ledgered not quoted）；「望月懷遠」题面簇 qts2/ws2/'
        'tj0/hist0 拆账；页头八行含 times 行域空首引+notes 行 Textquality|100%（29 页闭域断言）；'
        'category 三行（中秋单页闭域含本页/五言律詩 76 页闭域——整理者动作不升格 V048）'),
    'claim-bg-233-world': ('FACT', 'LIKELY',
        '**两通鉴窗口**：W1 tj-213 開元二十年起复面（全快照恰一·域空首引·窗口断言）+ W2 tj-219 至德'
        '二年追祭曲江面（全快照恰一·域空首引·窗口断言）；tj-214 罢相/风度诸面只登不引（该卷年题结构'
        '不满足窗口断言——诚实记账）；「張九齡」tj×20+「曲江」tj9/hist10 拆账断言；净句八针通鑑/史部'
        '全零；系年第六十九次判决两窗口只立该段纪年（际遇面与本诗不相连）——零铸造不变量'),
    'claim-bg-233-person': ('FACT', 'LIKELY',
        '**本传零锚+两张侧面入引**：快照无張九齡本传锚断言（=張九齡==0——本传在快照外）；旧唐書190上 '
        '張說評文面（全hist恰一·域空首引）+杜詩詳註卷四 注家引「張九齡詩欲寄雙飛翼」（注家流通面——'
        '引感遇句非本诗·跨域消歧断言·零并读）；tj-210 曲江面只登拆账；V018 署名 PENDING 零重开；'
        '**恰零枚新建 source（V083 同型第六枚）**——复用 ws-t300-233/tongjian-events/jiutangshu-wenyuan/'
        'dushi-xiangzhu 四枚——audit 零 INSERT/回滚零 source 删除；KNOWN 零如实记录第五十例'),
}
CITATIONS = [
    ('claim-bg-233-scene', 'source-ws-t300-233',
     '选本页 <poem> 四联名面存原样（**零校记账**——全页 {{另|}} 零枚断言在生成段/V018 句读式零重开'
     '不碰；此页源 V018 已立——复用零新建）',
     WS_POEM),
    ('claim-bg-233-city', 'source-ws-t300-233',
     '页头 header 八行（times 行域空首引/notes 行 Textquality|100%+↑ 回指 vol048 转录面——整行域空'
     '首引）+category 三行（**中秋单页闭域**含本页/五言律詩 76 页闭域——整理者动作：非史料声明、'
     '不升格 V048；转录面与题面簇拆账断言在生成段）',
     join(WS_HDR, WS_CAT)),
    ('claim-bg-233-world', 'source-zizhi-tongjian-events',
     '两通鉴窗口：開元二十年夺情起复（tj-213·全快照恰一·域空首引·窗口断言）……至德二年追祭曲江'
     '（tj-219·全快照恰一·域空首引·窗口断言）；tj-214 罢相/风度诸面只登不引（窗口断言不满足——'
     '诚实记账）；張九齡 tj×20/曲江拆账；零铸造不变量',
     join(W_QIFU, W_ZHUIJI)),
    ('claim-bg-233-person', 'source-jiutangshu-wenyuan',
     '旧唐書卷190上 張說評後進詞人文面之張九齡句（同时代文评——全hist恰一·域空首引）；本传零锚断言'
     '在生成段；本源 V016 已立——复用零新建',
     J_PINGWEN),
    ('claim-bg-233-person', 'source-dushi-xiangzhu',
     '杜詩詳註卷四 注家引「張九齡詩欲寄雙飛翼」（**注家流通面**——引感遇句非本诗·跨域消歧断言'
     '「欲寄雙飛翼」ws/qts=0 只在此注·零并读）；本源 V017 已立——复用零新建',
     Q_SHUANGFEI),
]

BG_SUMMARY = {k: '四层处境背景（阶段 D 第 75 首·五律八行 **2/2/2/2**——V090/V093 同形制谱系）；史实句'
                 '均有逐字引证；系年第六十九次判决（两通鉴窗口只立该段纪年——開元二〇起复/至德二追祭'
                 '——皆人物际遇面与本诗语境不相连——零铸造不变量——不主张本诗作于任何年）；**恰零枚新建'
                 ' source（V083 同型第六枚）**——复用四枚（ws-t300-233 V018 立/tongjian-events V015 立/'
                 'jiutangshu-wenyuan V016 立/dushi-xiangzhu V017 立）；audit 断言零 source INSERT/回滚零'
                 ' source 删除；**零校记账**（全页 {{另|}} 零枚·存储=json=页面诗面逐字全同·净句八针 '
                 'tj/hist/qts 全零——名句零面即零面）；**转录面只登账（V090 判例第四枚）**（vol048 '
                 '**空格形锚**「== [[望月懷遠]] ==」+指针各恰一·source-quantangshi-048 未立 ledgered '
                 'not quoted·题面簇 qts2/ws2/tj0/hist0 拆账）；**中秋单页闭域**（全快照唯一挂中秋类目'
                 '的选本页——整理者动作不升格 V048）+Textquality|100% 29 页闭域；**两通鉴窗口**（開元'
                 '二〇夺情起复+至德二追祭曲江——各恰一·域空首引·tj-214 罢相/风度诸面只登不引——窗口'
                 '断言不满足诚实记账·張九齡 tj20/曲江 tj9/hist10 拆账）；**本传零锚+两张侧面**（快照无'
                 '=張九齡= 本传锚断言——本传在快照外·旧唐書190上 張說評文面入引·杜詩詳註注家引感遇句'
                 '「欲寄雙飛翼」入引（跨域消歧零并读）·tj-210 曲江面只登·V018 署名 PENDING 零重开）；'
                 '正文第二引第四十二例零重开；KNOWN 零如实记录第五十例（audit 反向断言）；判例关键语'
                 '零入引文。' for k in BG}


DESC_EN = 'Zhang Jiuling\'s "Gazing at the Moon, Thinking of the Distant" (work-t300-233) background layers (stage-D poem 75; five-character regulated verse, eight lines, bgline mapping 2/2/2/2 — same lineage as V090/V093). Dating verdict sixty-ninth: the two Tongjian windows establish only their own segments\' chronology (Kaiyuan 20th year = recalled from mourning to the chancellorship; Zhide 2nd year = the retired emperor\'s posthumous sacrifice at Qujiang in tears, remembering his foresight) — career-fortune faces, unconnected to the poem\'s context — zero minting, no claim about the poem\'s date. NEW SOURCE, exactly ZERO: sixth zero-new-source migration of the V083 type — four sources reused: source-ws-t300-233 (V018), source-zizhi-tongjian-events (V015), source-jiutangshu-wenyuan (V016), source-dushi-xiangzhu (V017); audit asserts zero poetry_source INSERT / zero source deletions in rollback. ZERO-COLLATION regime: no {{另|}} markers on the page (asserted); stored face = selection-json = page poem face verbatim. The 8 net-sentence needles are zero across Tongjian/histories/Quanshi — a line as famous as "海上生明月" has zero faces in the local snapshot (absence is snapshot-scoped). TRANSCLUSION FACE, LEDGERED (fourth instance of the V090 precedent): vol048 carries the SPACED anchor form "== [[望月懷遠]] ==" + pointer (each exactly once qts-wide — byte-registered, unlike the tight forms of vol245/279); source-quantangshi-048 NOT established. CATEGORY 中秋 occupies exactly one selection page (this one) — an editor\'s act, not promoted (V048); Textquality|100% is a 29-page closed set including this page. PERSON: NO own-biography anchor exists in the 14 snapshot history files (asserted — his biography lives outside the snapshot) — the person is built from side faces: Zhang Shuo\'s literary verdict in the Old Tang Book ("like light silk and white damask, genuinely useful for the age, a little narrow in hem") + the Du-poetry commentator quoting "張九齡詩欲寄雙飛翼" (a circulation face — the quoted line is from the Ganyu series, not this poem: cross-domain disambiguation asserted, zero merging) + tj-210 "左拾遺曲江張九齡" ledgered. The tj-214 dismissal/bearing faces are ledgered but NOT quoted — that volume\'s year-head structure fails the window assertion (honest bookkeeping). KNOWN zero honestly recorded (fiftieth instance); body use-ceiling forty-second instance.'


def build():
    L = []
    A = L.append
    A("""-- V094：張九齡《望月懷遠》(work-t300-233) 四层背景（阶段 D 第 75 首·零校记与本传零锚）。
-- MySQL 5.6.40 兼容。只写文件，由用户在已备份的目标库上手工执行；不要用 `mysql --force`。
-- 前置：V010、V011、V014–V018、V020–V027、V029、V032、V033、V035、V039、V042、V047、V048、V049、
--       V052、V053、V055–V093 已执行
--       （work-t300-233 与其 text-work-t300-233-ws 八行（version_code=ws-raw——V018 立此诗正文
--       走选本页路：维基文库页面 望月懷遠，底本 全唐詩；存储八行=选本 json 四联=**页面诗面**
--       逐字全同（生成断言——零校记账：页面 {{另|}} 零枚，无剥记可剥——V090/V091 同型）；
--       claim-t300-233-text 之 KNOWN 句读式「海上生明月，……還寢夢佳期。」在册零重开不碰；
--       source-ws-t300-233（V018 立）、source-zizhi-tongjian-events（V015 立）、
--       source-jiutangshu-wenyuan（V016 立——评文面之本）、source-dushi-xiangzhu（V017 立——
--       注家面之本）都是既有行——**本迁移恰零枚新建 source（V083 同型第六枚）**——audit 断言
--       本文件零 poetry_source INSERT、回滚零 source 删除；person-tang-zhang-jiuling 挂 PENDING
--       署名（V018）；判例在册句（V018 233/131/283/296/298/300 句读式、V029 宋之問诸面、
--       V033「文章李益」辨面、V090–V093 岑面/寒食窗/卢纶传面——只对照不重开）。
--
-- 数据源（可复现）：emit_v094.py 对 /tmp/src-dl 维基文库 wikitext 快照（12-03 新基线：
--   ws 320/全唐詩 118/通鉴 75/史部 14——账在 corpus/snapshot-ledger-2026-12-03.json）做唯一
--   锚点切片，逐字节一致；开工前跑 corpus/continuity_rerun.py（V018 依赖面不断链）：
--   ws-poems/望月懷遠.txt（<poem> 四联名面·{{另|}} 零枚；诗面与存储/json 逐字全同；页头八行
--   含「| times    = 唐」域空首引；notes 行 {{Textquality|100%}}（29 页闭域）+↑ 回指 vol048；
--   category 三行——**中秋单页闭域**含本页/五言律詩 76 页闭域）；全唐詩快照卷048（锚「== [[望月
--   懷遠]] ==」**空格形锚**+指针「{{:望月懷遠}}」各 qts-wide 恰一——**转录面只登账**：诗体在卷面
--   零面·净句八针全零断言——source-quantangshi-048 未立 ledgered not quoted）+选本 json（第 233
--   首——題/作者面；四联=存储拆联断言）+V018 存储面重建（八行=选本 json=页面诗面断言）+fetch.log
--   （卷048 3263 chars 在册凭证只断言不入引）+通鑑 75 卷（**两通鉴窗口**：tj-213 開元二十年「前
--   中書侍郎張九齡時居母喪，起復中書侍郎，並同平章事。」全快照恰一·域空首引·窗口断言；tj-219
--   至德二年「上皇思張九齡之先見，為之流涕，遣中使至曲江祭之，厚恤其家。」全快照恰一·域空首引·
--   窗口断言；tj-214 罢相/风度/千秋金鏡録诸面只登不引（该卷年题结构不满足窗口断言——诚实记账）；
--   「張九齡」tj×20、「曲江」tj9/hist10 拆账断言）+史部 14 文件（**本传零锚断言**：快照无
--   「=張九齡=」锚——本传在快照外；**評文面入引**：jts-卷190上「張九齡之文，如輕縑素練，實濟時用，
--   而微窘邊幅。」全hist恰一·域空首引；**注家面入引**：qss-卷04「張九齡詩欲寄雙飛翼」全hist恰一·
--   域空首引——跨域消歧「欲寄雙飛翼」ws/qts=0）+全唐詩负证（净句八针全零；「望月懷遠」簇 qts=2）+
--   既有迁移引文域逐句查重——在册零重开、复用源在册前提全部生成时断言。**系年第六十九次判决**：
--   两通鉴窗口只立该段纪年（际遇面与本诗语境不相连）——零铸造不变量——不主张本诗作于任何年。
--
-- 做：4 BACKGROUND content/claim/background + 5 组逐字引用（PERSON 双源：評文面+注家面）+
--   4 background_line（五律八行 **2/2/2/2**：scene→1,2 city→3,4 world→5,6 person→7,8，
--   绑 text-work-t300-233-ws 的 8 行）+ 恰零枚新建 source（复用四枚）+ 不碰 poetry_text_line。
-- 不做：**不新建任何 source**（audit 断言零枚、回滚零 source 删除）；
--   **不给诗铸 time.span、不写 event.name、不挂 written_during、零 poetry_relation 行**——见下。
--
-- 诚实边界（这首的边界是「名句在快照零面、卷面只转录、本传在快照外、窗口断言不满足即不引」）：
--   * **名句零面即零面**：「海上生明月」在本地三库无一处——不排除他书（无快照即不能说）；
--   * **转录面只登账不引**：vol048 空格形锚+指针是快照事实，source-quantangshi-048 未立——不引卷面
--     （诗体在卷面零面——引无可引）；空格形与紧排形的差异逐字节照登不解释；
--   * **类目即类目**：中秋单页闭域是整理者动作——不升格为节令史实（V048）；
--   * **两通鉴窗口只立该段纪年**：開元二〇起复/至德二追祭——人物际遇面与本诗语境不相连；
--     tj-214 罢相/风度诸面虽在通鑑，但该卷年题结构不满足窗口断言——宁登不引（诚实记账）；
--   * **本传零锚**：快照无张九龄本传——不假装有人物传；评文面（同时代张说）与注家面（引感遇句）
--     是侧面不是本传——不并读成本诗本事；
--   * 「通鉴无名/净句全零」严格限于本地快照——不排除他书另有记载（无快照即不能说）；
--   * KNOWN 零如实记录（第五十例——V018 text claim 的 KNOWN 在册零重开不碰，audit 反向断言
--     本迁移 SQL 无 KNOWN 字面量）；
--   * V011/V014–V018/V020–V027/V029/V032/V033/V035/V039/V042/V047–V049/V052/V053/V055–V093
--     已引诸句只对照不重开。
--
-- 执行前只读检查：
--   SELECT version_no FROM poetry_schema_version ORDER BY version_no;   -- 含 93，不含 94
--   SELECT id FROM poetry_content WHERE id LIKE 'bg-233-%';             -- 空
--   SELECT id FROM poetry_source WHERE id IN ('source-ws-t300-233','source-zizhi-tongjian-events',
--          'source-jiutangshu-wenyuan','source-dushi-xiangzhu');        -- 各恰一行（既有——复用）
--   SELECT COUNT(*) FROM poetry_text_line WHERE version_id='text-work-t300-233-ws';  -- 恰 8
-- 执行后核对：
--   SELECT COUNT(*) FROM poetry_content WHERE id LIKE 'bg-233-%';       -- 4
--   SELECT COUNT(*) FROM poetry_background_line bl JOIN poetry_text_version tv ON bl.version_id=tv.id
--    WHERE tv.work_id='work-t300-233';                                  -- 4（2/2/2/2 绑八行）
--   SELECT certainty FROM poetry_claim WHERE id LIKE 'claim-bg-233-%';  -- 四行全 LIKELY
--   SELECT COUNT(*) FROM poetry_source WHERE id IN ('source-jiutangshu-wenyuan',
--          'source-dushi-xiangzhu');                                    -- 各恰 1（V016/V017 立——未增）
--   SELECT COUNT(*) FROM poetry_claim WHERE subject_id='work-t300-233'
--     AND property_key IN ('time.span','event.name');                   -- 0（有意为0）
--   SELECT COUNT(*) FROM poetry_relation WHERE subject_id='work-t300-233';  -- 0（有意为0）
--   SELECT claim_id, source_id, COUNT(*) c FROM poetry_citation
--    WHERE claim_id LIKE 'claim-bg-233-%'
--    GROUP BY claim_id, source_id HAVING c > 1;                         -- 空（主键唯一）
-- 回滚: recovery/V094_rollback.sql（按 id 全枚举删除；**零 source 删除**——本迁移零新建；
--   ws-t300-233/tongjian-events/jiutangshu-wenyuan/dushi-xiangzhu 系 V018/V015/V016/V017 所立——
--   绝不删；work-t300-233 本体与其 text_line 8 行都是 V018 的行，绝不删）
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
            background_rows(BG, 'work-t300-233',
                            {'bg-233-scene': 'SCENE', 'bg-233-city': 'CITY',
                             'bg-233-world': 'WORLD', 'bg-233-person': 'PERSON'},
                            BG_AUDIENCE),
            'x.id = t.id'))

    A('\n-- ---------- 4. 逐字引文（PERSON 双源：評文面+注家面） ----------')
    A(citation_union(CITATIONS))

    A('\n-- ---------- 5. background_line（五律八行 2/2/2/2：scene→1,2 city→3,4 world→5,6 person→7,8） ----------')
    A(bgline_union(BG_LINES, 'text-work-t300-233-ws'))

    A('\n-- ---------- 6. 版本账本（不给诗铸 time.span / event.name / written_during，零 relation，理由在文件头） ----------')
    A(version_row(94, DESC_EN))
    A('COMMIT;')
    return '\n'.join(L) + '\n'


def build_rollback():
    return rollback_sql(
        94, BG, CLAIMS, [],
        ['-- V094 精确回滚：只删 V094 插入的行（id 全枚举）。**零 source 删除**——本迁移恰零枚',
         '-- 新建（V083 同型第六枚）；ws-t300-233 系 V018 所立、zizhi-tongjian-events 系 V015',
         '-- 所立、jiutangshu-wenyuan 系 V016 所立、dushi-xiangzhu 系 V017 所立——绝不删；',
         '-- work-t300-233 本体与其 text_line 8 行都是 V018 的行，绝不删。'])


PREM = Premises(exclude_prefixes=('V094',))   # 既往域查重——本迁移自己排除在外

for _premise, _needle, _want in (
        ('本诗正文在册句(V018 句读式一引——零重开前提)', '海上生明月，……還寢夢佳期。', ['V018']),
        ('本诗选本页源已立(V018 立——再复用前提)', 'source-ws-t300-233', None),
        ('通鑑事件源已立(V015 立——再复用前提)', 'source-zizhi-tongjian-events', None),
        ('旧唐书源已立(V016 立——评文面之本)', 'source-jiutangshu-wenyuan', None),
        ('杜诗详注源已立(V017 立——注家面之本)', 'source-dushi-xiangzhu', None),
        ('本迁移 content id 未立前提', 'bg-233-scene', [])):
    _mode = 'whole' if (_needle.startswith('source-') or _needle.startswith('bg-')) else 'excerpt'
    if _want is None:
        need(PREM.whole(_needle) != [], f'前提「{_premise}」既往域为零——复用断言失效')
    elif _want == []:
        need(PREM.whole(_needle) == [], f'前提「{_premise}」既往域非零——新建断言失效')
    else:
        PREM.must_be(_premise, _needle, _want, mode=_mode)

for _first, _needle in (
        ('ws poem 四联名面存原样(域空首引——零校记账)', WS_POEM),
        ('ws title 行(域空首引)', '| title    = 望月懷遠'),
        ('ws author 行(域空首引)', '| author   = 張九齡'),
        ('ws times 行(域空首引——整页 header 切片含之时亦断)', '| times    = 唐'),
        ('ws notes 行 Textquality100+回指 vol048(域空首引)',
         '| notes    = {{Textquality|100%}}↑ [[全唐詩/卷048#望月懷遠|全唐詩·卷048]]'),
        ('ws 类目三行块(域空首引——单行 V065/V090 等已册只引三行整块)',
         '[[Category:中秋]]\n[[Category:唐詩]]\n[[Category:五言律詩]]'),
        ('通鑑 開元二〇起复针(域空首引)', '前中書侍郎張九齡時居母喪，起復中書侍郎，並同平章事。'),
        ('通鑑 至德二追祭曲江针(域空首引)', '上皇思張九齡之先見，為之流涕，遣中使至曲江祭之，厚恤其家。'),
        ('旧唐書 張說評文针(域空首引)', '張九齡之文，如輕縑素練，實濟時用，而微窘邊幅。'),
        ('杜詩詳註 注家引張九齡诗针(域空首引)', '張九齡詩欲寄雙飛翼')):
    PREM.must_be_first(_first, _needle)


def audit(sql):
    bad = []
    rb = build_rollback()
    slices = [WS_POEM, WS_HDR, WS_CAT, W_QIFU, W_ZHUIJI, J_PINGWEN, Q_SHUANGFEI]
    check_slices(sql, CITATIONS, slices, bad)
    cited = cited_blob(CITATIONS)
    # SCENE：零校记对齐
    s_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-233-scene' and s == 'source-ws-t300-233')
    if '{{另|' in s_ws:
        bad.append('SCENE 引文（<poem> 面）出现校记标记——零校记账须入引文对齐')
    if '海上生明月，天涯共此時。' not in s_ws or '還寢夢佳期。' not in s_ws:
        bad.append('SCENE 首联名/末联名未入引文（存原样面硬卡）')
    if '海上生明月，……還寢夢佳期。' in cited:
        bad.append('V018 句读式引文重开了——本迁移引存原样面，句读式不重开')
    # CITY：header（times+Textquality）+category 三行入引
    c_ws = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-233-city' and s == 'source-ws-t300-233')
    for tok in ('| title    = 望月懷遠', '| author   = 張九齡', '| times    = 唐',
                '| notes    = {{Textquality|100%}}↑ [[全唐詩/卷048#望月懷遠|全唐詩·卷048]]',
                '[[Category:中秋]]', '[[Category:五言律詩]]'):
        if tok not in c_ws:
            bad.append(f'CITY 选本页形制件「{tok[:16]}…」未入引文（页头+类目硬卡）')
    c_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-233-city' and s == 'source-ws-t300-233')
    if '不升格' not in c_loc:
        bad.append('CITY 选本 locator 须含「不升格」声明（V048）')
    if '中秋单页闭域' not in c_loc:
        bad.append('CITY 选本 locator 须含「中秋单页闭域」记账')
    # WORLD：两窗口句都入引
    w_tj = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-233-world' and s == 'source-zizhi-tongjian-events')
    for tok in ('起復中書侍郎，並同平章事。', '遣中使至曲江祭之，厚恤其家。'):
        if tok not in w_tj:
            bad.append(f'WORLD 通鉴窗口针「{tok[:12]}」未入引文（两窗口入册硬卡）')
    w_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-233-world' and s == 'source-zizhi-tongjian-events')
    if '零铸造' not in w_loc:
        bad.append('WORLD 通鉴 locator 须含「零铸造」声明（系年判决记账）')
    if '只登不引' not in w_loc:
        bad.append('WORLD 通鉴 locator 须含「只登不引」声明（tj-214 窗口断言不满足诚实记账）')
    # PERSON：评文面+注家面入引；本传零锚声明入 locator
    p_j = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-233-person' and s == 'source-jiutangshu-wenyuan')
    if '輕縑素練' not in p_j:
        bad.append('PERSON 評文面要素「輕縑素練」未入引文（文评面硬卡）')
    p_q = next(ex for c, s, _, ex in CITATIONS if c == 'claim-bg-233-person' and s == 'source-dushi-xiangzhu')
    if '張九齡詩欲寄雙飛翼' not in p_q:
        bad.append('PERSON 注家面要素「張九齡詩欲寄雙飛翼」未入引文（注家流通面硬卡）')
    p_loc = next(loc for c, s, loc, _ in CITATIONS if c == 'claim-bg-233-person' and s == 'source-jiutangshu-wenyuan')
    if '本传零锚' not in p_loc:
        bad.append('PERSON 旧唐书 locator 须含「本传零锚」声明（诚实记账）')
    # 判例只引不重开
    check_not_reopen(cited, (
        '海上生明月，……還寢夢佳期。',                 # V018 本诗句读式
        '雲開遠見漢陽城，……更堪江上鼓鼙聲。',         # V018 131 句读式
        '春城無處不飛花，……輕煙散入五侯家。',         # V018 283 句读式
        '故園東望路漫漫，……憑君傳語報平安。',         # V018 300 句读式
        '聯步趨丹陛，……自覺諫書稀。',                 # V018 298 句读式
        '輪臺城頭夜吹角，……今見功名勝古人。',          # V018 296 句读式
        '皆坐附會張易之貶嶺南，逃歸東都',              # V029 宋之問通鑑面
        '坐諂附韋、武，皆流嶺表。',                    # V029 宋之問通鑑面二
        '宋之問，虢州弘農人。',                        # V029 宋之問传面
        '===附 韓翃===',                              # V092 附传锚
        '翃字君平，南陽人。',                          # V092 附传起句
        '綸與吉中孚、韓翃、錢起、司空曙、苗-{發}-、崔峒、耿湋、夏侯審、李端皆能詩齊名，號「大暦十-{才}-子」。',  # V092 才子目
        '上置酒宴貴近於禁中',                          # V092 大曆五寒食宴面
        '每寒食遣吏分祭其先',                          # V092 咸通六祭先面
        '==盧綸==',                                    # V093 本传锚
        '盧綸字允言，河中蒲人。避天寶亂，客鄱陽。',      # V093 本传起句
        '坐與王縉善，久不調。',                        # V093 王縉案面
        '使其驍將董侍募死士七千人襲鄂州，刺史李兼偃旗臥鼓閉門以待之。',  # V093 興元一面
        '王仙芝陷鄂州。',                              # V093 乾符四面
        '故世言「文章李益」以辨-{云}-。',              # V033 文章李益辨面
        '通考岑參南陽人{{YL|天寶三載}}進士解褐為衛率府兵曹參軍',   # V089 通考面
        '{{SK anchor|岑參兄弟皆好}}',                  # V090 兄弟皆好锚
        '宋之問詩故園長在目',                          # V091 注家故园面
        '平安火不至，上始懼。',                        # V091 至德一面
        '近鄉情更怯', '秦時明月漢時關，……不教胡馬度陰山。',
        '杜甫，字子美', '名可久，以字行，越州人。',
        '起，呉興人。',                                 # 钱起传面（只对照）
        '曙字文初，'), bad)
    check_shape(BG_LINES, {'bg-233-scene': (1, 2), 'bg-233-city': (3, 4),
                           'bg-233-world': (5, 6), 'bg-233-person': (7, 8)}, bad)
    check_bgline_count(sql, 'text-work-t300-233-ws', 8, bad)
    # 恰零枚新建 source（正反断言；复用源零删除）
    check_sources(sql, rb, [],
                  ('source-ws-t300-233', 'source-zizhi-tongjian-events',
                   'source-jiutangshu-wenyuan', 'source-dushi-xiangzhu'), bad)
    check_zero_known(sql, CLAIMS, bad)
    check_pairs(CITATIONS, bad, want_n=5)
    check_no_cast(sql, ('work-t300-233',), bad)
    check_no_textline_touch(sql, rb, bad)
    check_phrases(''.join(BG.values()), (
        '零校记账',                    # SCENE
        '名句零面即零面',              # SCENE
        '正文第二引第四十二例',        # SCENE
        '转录面只登账',                # CITY V090 判例第四枚
        '空格形锚',                    # CITY vol048 形制差异
        '不升格',                      # CITY V048
        'ledgered not quoted',         # CITY quantangshi-048 未立
        '中秋单页闭域',                # CITY
        '两通鉴窗口',                  # WORLD
        '只登不引',                    # WORLD tj-214 诚实记账
        '零铸造',                      # WORLD
        '拆账',                        # WORLD 張九齡/曲江
        '本传零锚',                    # PERSON
        '評文面',                      # PERSON
        '注家流通面',                  # PERSON
        '恰零枚新建 source',           # PERSON V083 同型第六枚
        'KNOWN 零如实记录第五十例',    # PERSON
    ), bad)
    check_id_unique(sql, bad)
    check_widths(BG_TITLES, CITATIONS, bad)
    check_idempotent(sql, 94, bad)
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
              f'**零校记账（V090/V091 同型）**（全页 {{{{另|}}}} 零枚断言·存储=选本 json=页面诗面逐字'
              f'全同断言·净句八针通鑑/史部/全唐詩全零断言——名句零面即零面·V018 句读式零重开断言）；'
              f'**转录面只登账（V090 判例第四枚）**（vol048 **空格形锚**「== [[望月懷遠]] ==」+指针各'
              f' qts-wide 恰一·source-quantangshi-048 未立 ledgered not quoted·「望月懷遠」qts2/ws2/'
              f'tj0/hist0 拆账只登记）；**中秋单页闭域+Textquality|100% 29 页闭域+times 101 页闭域**'
              f'（整理者动作不升格 V048·页头八行整块域空首引）；**两通鉴窗口**（開元二〇夺情起复+至德'
              f'二追祭曲江——各全快照恰一·域空首引·窗口断言·tj-214 罢相/风度诸面只登不引——该卷年题'
              f'结构不满足窗口断言诚实记账——張九齡 tj20/曲江 tj9/hist10 拆账断言）；**本传零锚+两张'
              f'侧面**（快照无「=張九齡=」锚断言·舊唐書190上 張說評文面入引·杜詩詳註卷四 注家引感遇句'
              f'「欲寄雙飛翼」入引——跨域消歧「欲寄雙飛翼」ws/qts=0 零并读·tj-210 曲江面只登）；负证'
              f'机器复查七层（净句八针全零+vol048 空格形锚/指针各恰一+题面簇拆账+本传零锚+張九齡恰二十'
              f'+曲江拆账+评文/注家面唯一与跨域消歧+fetch 048 在册行断言+类目/形制闭域 76/1/29/101 断言，'
              f'快照变动即中止）；前提全库查重硬卡六件（V018 句读式域 [V018]/ws-t300-233 与 tongjian-'
              f'events 与 jiutangshu-wenyuan 与 dushi-xiangzhu 复用四枚在册/bg-233-scene 未立）+十首引句'
              f'零域断言；SCENE 零标记对齐+首末联名入引+V018 句读式零入引断言；CITY 六形制件入引+不升'
              f'格/中秋单页闭域声明入 locator；WORLD 两窗口针入引+零铸造/只登不引声明入 locator；PERSON '
              f'評文+注家要素入引+本传零锚声明入 locator；判例只引不重开断言（含 V018 六首句读式/V029 '
              f'宋之問面/V033 文章李益/V090–V093 诸面在内）；五律八行 **2/2/2/2** 形制断言（V090/V093 '
              f'同形制谱系）；零 KNOWN 反向断言；**恰零枚新建 source 正反断言（INSERT 零枚/回滚零 source '
              f'删除）+复用四枚零删除断言（V083 同型第六枚）**；幂等/宽度/主键/版本账本守卫全数过审')
        return
    pathlib.Path(args.out_sql).write_text(sql, encoding='utf-8')
    pathlib.Path(args.out_rollback).write_text(rb, encoding='utf-8')
    print(f'wrote {args.out_sql} ({len(sql)} B) + {args.out_rollback} ({len(rb)} B)')


if __name__ == '__main__':
    main()
