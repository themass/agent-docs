#!/usr/bin/env python3
"""一键恢复 /tmp/src-dl 语料快照（emit_common.Snap 的地基）。

为什么进仓：/tmp 会被回收（2026-11-24 与 2026-12-02 各清一次），恢复脚本一直放在
/tmp/restore 里， wiped 之后连脚本都没了，每次都要从 emit 引用反推快照文件名再重写
一遍抓取器——12-02 就是第三次。本脚本 + 同目录 fetch_quantangshi.py / fetch_ws_poems.py
就是完整恢复链，放在 git 里，快照没了随时重跑。

规模断言（与 emit_common.Snap 一致）：
    通鑑 75 卷      = 卷191–265（玄宗朝窗口，正好 75 卷）→ tongjian/tj-NNN.txt
    全唐詩 118 卷   = corpus/tang300-volumes.txt 134 条抓完后成功 118 卷（FAILED 也进
                      fetch.log——V075/V077/V078 的「在册外零」判决直接引用 fetch.log
                      的 FAILED 行，所以那 16 条失败必须复现，不是 bug 是证据）
    ws 295 页       = 唐詩三百首目录页的 [[链接]] 去重、存在性过滤后批量抓 → ws-poems/
    史部 14 卷      = 舊唐書 卷190上/中/下 + 新唐書 卷119·166·168·190·200·201·202·203
                      + 杜詩詳註(四庫) 卷03·04·05 → 顶层 jts-/xts-/qss- 前缀
    外加 tang300-ws-index.txt / tang300-index-entries.json / tang300-index-pageinfo.json
                      （fetch_ws_poems.py 的输入）

限速：每次 API 调用之间 sleep 40s（维基文库礼貌阈值，历史上就是按这个节奏跑的）。
全程约 3 小时；可反复重跑（已抓的跳过，增量续传）。

用法（按序执行；fetch_quantangshi/fetch_ws_poems 是本目录既有脚本）:
    python3 -I restore_snapshot.py --tj      # 56 分钟
    python3 -I fetch_quantangshi.py          # ~110 分钟
    python3 -I restore_snapshot.py --ws-index
    python3 -I fetch_ws_poems.py             # ~5 分钟
    python3 -I restore_snapshot.py --hist    # ~11 分钟
    python3 -I restore_snapshot.py --verify  # 只跑 Snap 断言
    python3 -I restore_snapshot.py --ledger  # 立基线账（成员表+sha256 落盘，见 snapshot_ledger.py）
"""
import json
import pathlib
import re
import subprocess
import sys
import time

DL = pathlib.Path('/tmp/src-dl')
HERE = pathlib.Path(__file__).resolve().parent
UA = 'poetry-chronology/1.0 (evidence sourcing; one-off research fetch)'
API = 'https://zh.wikisource.org/w/api.php'
SLEEP = 40

# 史部 14 卷：页题 → 快照文件名（emit_common.Snap 按 jts-/xts-/qss- 前缀 rglob 顶层）。
# jts-卷190.txt 是索引页，无人引用，不在恢复列（11-24 恢复时即如此）。
HIST = [
    ('舊唐書/卷190上', 'jts-卷190上.txt'),
    ('舊唐書/卷190中', 'jts-卷190中.txt'),
    ('舊唐書/卷190下', 'jts-卷190下.txt'),
    ('新唐書/卷119', 'xts-卷119.txt'),
    ('新唐書/卷166', 'xts-卷166.txt'),
    ('新唐書/卷168', 'xts-卷168.txt'),
    ('新唐書/卷190', 'xts-卷190.txt'),
    ('新唐書/卷200', 'xts-卷200.txt'),
    ('新唐書/卷201', 'xts-卷201.txt'),
    ('新唐書/卷202', 'xts-卷202.txt'),
    ('新唐書/卷203', 'xts-卷203.txt'),
    ('杜詩詳註 (四庫全書本)/卷03', 'qss-卷03.txt'),
    ('杜詩詳註 (四庫全書本)/卷04', 'qss-卷04.txt'),
    ('杜詩詳註 (四庫全書本)/卷05', 'qss-卷05.txt'),
]


def api(params):
    """一次 API 调用（curl，UA 自报家门）。返回解析后的 JSON 或 None（限流/网络）。"""
    args = ['curl', '-s', '--max-time', '90', '-H', f'User-Agent: {UA}', '--get', API]
    for k, v in params:
        args += ['--data-urlencode', f'{k}={v}']
    r = subprocess.run(args, capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return None


def page_content(title):
    """取 wikitext。redirect 跟一次。返回 str 或 None。好页标准：≥2000 字符且无 DOCTYPE。"""
    d = api([('action', 'query'), ('titles', title), ('prop', 'revisions'),
             ('rvslots', 'main'), ('rvprop', 'content'), ('format', 'json'),
             ('redirects', '1')])
    if d is None:
        return None
    pages = list(d.get('query', {}).get('pages', {}).values())
    if not pages or 'missing' in pages[0]:
        return None
    revs = pages[0].get('revisions')
    if not revs:
        return None
    slot = revs[0]['slots']['main']
    c = slot.get('content') or slot.get('*')
    if not c:
        return None
    m = re.match(r'#REDIRECT\s*\[\[([^|\]]+)', c.strip(), re.I)
    if m:
        time.sleep(SLEEP)
        return page_content(m.group(1))
    if len(c) < 2000 or '<!DOCTYPE' in c[:200]:
        return None
    return c


def fetch_to(path, title, min_size=2000):
    """抓一页存到 path（存在且够大即跳过）。返回 True=有货。"""
    if path.exists() and path.stat().st_size >= min_size:
        return True
    c = page_content(title)
    if c and len(c) >= min_size:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(c, encoding='utf-8')
        print(f'  {title} -> {path.name} {len(c)} chars', flush=True)
    else:
        print(f'  {title}: FAILED', flush=True)
    time.sleep(SLEEP)
    return c is not None and len(c) >= min_size


def do_tj():
    out = DL / 'tongjian'
    ok = 0
    for n in range(191, 266):
        if fetch_to(out / f'tj-{n}.txt', f'資治通鑑/卷{n}'):
            ok += 1
    print(f'tj: {ok}/75')


def do_hist():
    ok = 0
    for title, name in HIST:
        if fetch_to(DL / name, title):
            ok += 1
    print(f'hist: {ok}/14')


def do_ws_index():
    """目录页 wikitext → tang300-ws-index.txt + tang300-index-entries.json +
    tang300-index-pageinfo.json（fetch_ws_poems.py 的两个输入）。

    entries 的形态由 fetch_ws_poems.py 反推：列表，每项含 links=[页标题]，抓取端去重。
    这里按目录各分节产出（保留节结构便于核对），link 目标取 [[...]] 的左边（消歧括号
    在目标名里，如 春思 (皇甫冉)）。非诗页链接（分类/注释页）靠后面的 info 存在性 +
    fetch 阶段自然过滤——存在性过滤前的去重总数应 ≈320（目录条目数），落地 295。
    """
    raw = DL / 'tang300-ws-index.txt'
    if not raw.exists():
        c = page_content('唐詩三百首')
        if not c:
            raise SystemExit('目录页抓不到')
        raw.write_text(c, encoding='utf-8')
        print(f'  index {len(c)} chars')
        time.sleep(SLEEP)
    text = raw.read_text(encoding='utf-8')
    # 只取正文目录行「# 作者 [[目标|显示]]<sub>之N</sub>」（原序等散文段的链接不算条目）。
    # 每行一个 entry：genre=所在分节、plain=作者、text=行原文、links=[[[目标]]]——
    # tang300_ws_index_cross.py 要 genre/plain/text，fetch_ws_poems.py 要 links。
    entries = []
    genre = None
    for line in text.splitlines():
        h = re.match(r'==+\s*(.+?)\s*==+', line)
        if h:
            genre = h.group(1)
            continue
        m = re.match(r'#\s+(.+?)\s*\[\[([^\]|]+)', line)
        if m and genre:
            entries.append({'genre': genre, 'plain': m.group(1).strip(),
                            'text': line.lstrip('# ').strip(),
                            'links': [m.group(2).strip()]})
    uniq = len({e['links'][0] for e in entries})
    print(f'  目录条目 {len(entries)}（去重 link {uniq}）——11-24 版应为 320 条')
    (DL / 'tang300-index-entries.json').write_text(
        json.dumps(entries, ensure_ascii=False, indent=1), encoding='utf-8')
    # pageinfo：批量存在性（50/批），格式与 fetch_ws_poems.py 的消费方式一致
    info = {}
    titles = [e['links'][0] for e in entries]
    for i in range(0, len(titles), 50):
        chunk = titles[i:i + 50]
        d = api([('action', 'query'), ('titles', '|'.join(chunk)), ('prop', 'info'),
                 ('redirects', '1'), ('format', 'json')])
        if d is None:
            raise SystemExit('pageinfo 批次失败（限流？稍后重跑）')
        for p in d['query']['pages'].values():
            info[p['title']] = p
        got = sum(1 for t in chunk if t in info and 'missing' not in info[t])
        print(f'  info {i + len(chunk)}/{len(titles)} present-so-far {got}')
        time.sleep(SLEEP)
    (DL / 'tang300-index-pageinfo.json').write_text(
        json.dumps(info, ensure_ascii=False), encoding='utf-8')
    present = sum(1 for t in titles if 'missing' not in (info.get(t) or {'missing': 1}))
    print(f'pageinfo: {len(titles)} titles, present {present}'
          '（11-24 冻结账 295；12-03 新账 296——差 24 条是目录用旧名 link、'
          '页已重定向到规范名，见 tang300-ws-aliases-2026-12-03.json。不是则目录 link '
          '取法又变了，先核对再抓正文）')


def do_verify():
    """Snap 装载断言。expect 优先读最新 snapshot-ledger-*.json（新基线）；
    没有账才退回 11-24 冻结账 295。旧生成器（emit_v076–v079）里的 295 是它们
    自己的历史账，不回填——它们对 11-24 快照做的账，字节对比路已随快照不可复现
    （docs/corpus-drift-2026-12-03.md）。"""
    sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / 'chronology'))
    from emit_common import Snap
    ledgers = sorted(HERE.glob('snapshot-ledger-*.json'))
    if ledgers:
        e = json.loads(ledgers[-1].read_text())['expect']
        s = Snap(expect_ws=e['ws'], expect_qts=e['qts'], expect_tj=e['tj'])
        print(f'Snap ok（{ledgers[-1].name} 基线）: ws {len(s.ws)} qts {len(s.qts)} tj {len(s.tj)} '
              f'hist {len(s.hist)} fetch {len(s.fetch)} chars')
    else:
        s = Snap()
        print(f'Snap ok（11-24 冻结账 295）: ws {len(s.ws)} qts {len(s.qts)} tj {len(s.tj)} '
              f'hist {len(s.hist)} fetch {len(s.fetch)} chars')


if __name__ == '__main__':
    step = sys.argv[1] if len(sys.argv) > 1 else '--verify'
    {'--tj': do_tj, '--hist': do_hist, '--ws-index': do_ws_index, '--verify': do_verify,
     '--ledger': lambda: subprocess.run(['python3', '-I', str(pathlib.Path(__file__).parent / 'snapshot_ledger.py')])} \
        .get(step, lambda: print(__doc__.split('用法')[1]))()
