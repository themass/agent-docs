#!/usr/bin/env python3
"""把 /tmp/src-dl 当前快照立成一份**落盘基线账**（snapshot-ledger.json）。

为什么需要（2026-12-03）：11-24 快照被 /tmp 回收后，成员表永久丢失——committed 的
tang300-ws-poems-proof.json 只登记与选本匹配上的 225 页，抓而未匹配的 70 页没有名单，
所以「296 ≠ 295 里多的那一页是谁」钉不到标题（见 docs/corpus-drift-2026-12-03.md）。
教训：**快照的账必须在快照还在时落盘**。本脚本扫一遍 /tmp/src-dl，产出：

  - 各域计数（ws 诗页 / 全唐詩卷 / 通鑑卷 / 史部卷）——emit_common.Snap 的断言对象；
  - ws 296 页的**完整标题名单**（从 ws-poems/fetch.log 的 `标题 -> 文件` 行读回，
    标题是 redirect 解析后的规范标题）+ 每文件 sha256（字节级可再比）；
  - 全唐詩 fetch.log 的 FAILED 卷清单（在册外零判决引用它们，失败是证据不是噪声）；
  - 目录页 link 算术：去重 link 数、取回数、缺数（缺 = link 里解析不出内容的）。

用法（对哪份快照立账就在哪份快照在位时跑）:
    python3 -I snapshot_ledger.py            # 写 snapshot-ledger-<快照日期>.json 并打印摘要
基线一旦提交就冻结：旧生成器里的 295 断言是 11-24 的账，不回填；新内容线用账里的
expect 值（2026-12-03 账：ws 296 / qts 118 / tj 75）。
"""
import hashlib
import json
import pathlib
import re
import sys

DL = pathlib.Path('/tmp/src-dl')
HERE = pathlib.Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ws_roster():
    """从 fetch.log 读回 ws 页名单：`标题 -> 文件名 N chars`（标题=redirect 解析后）。"""
    log = DL / 'ws-poems' / 'fetch.log'
    rows = []
    for line in log.read_text().splitlines():
        m = re.match(r'(.+?) -> (\S+\.txt) (\d+) chars( \(alias-fill \d{4}-\d\d-\d\d\))?$', line)
        if m:
            row = {'title': m.group(1), 'file': m.group(2), 'chars': int(m.group(3))}
            if m.group(4):
                row['via'] = 'alias'   # 目录 link 是重定向别名，正文按规范标题落盘
            rows.append(row)
    # 名单唯一性：同名页在快照里只应有一份。
    names = [r['file'] for r in rows]
    assert len(names) == len(set(names)), 'fetch.log 有重复文件名——账不唯一'
    files = sorted(p.name for p in (DL / 'ws-poems').glob('*.txt'))
    assert files == sorted(names), f'fetch.log 名单({len(names)})与落盘文件({len(files)})不一致'
    for r in rows:
        r['sha256'] = sha(DL / 'ws-poems' / r['file'])
    return rows


def links_arithmetic():
    """目录页 link（去重）与取回名单的算术。

    12-03 实探（tang300-ws-aliases-2026-12-03.json，单次 prop=info&redirects=1）：
    目录里 24 条 link 的字面标题是重定向别名（如 嫦娥→常娥、下江陵→早發白帝城、
    登樂游原→樂遊原 (向晚意不適)），fetch_ws_poems 的存在性过滤器因此按字面名丢掉它们——
    320 link − 24 别名 = 296 取回。**不是内容少了，是名实分离。**
    """
    entries = json.loads((DL / 'tang300-index-entries.json').read_text())
    # entries 每行是目录行 {genre, plain, text, links[]}，link 在行内列表里。
    links = sorted({l for e in entries for l in e['links']})
    fetched = {r['title'] for r in ws_rows}
    alias_path = HERE / 'tang300-ws-aliases-2026-12-03.json'
    aliases = json.loads(alias_path.read_text()) if alias_path.exists() else {}
    missing = [l for l in links if l not in fetched]
    return {'distinct_links': len(links), 'fetched': len(fetched), 'missing_links': missing,
            'aliases_resolved': len(aliases),
            'unexplained_missing': [l for l in missing if l not in aliases]}


def qts_failed():
    log = DL / 'quantangshi' / 'fetch.log'
    failed = sorted(int(m.group(1)) for m in re.finditer(r'卷(\d+): FAILED', log.read_text()))
    vols = sorted(p.name for p in (DL / 'quantangshi').glob('vol*.txt'))
    return {'vols_present': len(vols), 'failed_vols': failed}


def main():
    global ws_rows
    if not DL.exists():
        sys.exit('/tmp/src-dl 不在——先按 restore_snapshot.py 恢复链跑，再立账')
    ws_rows = ws_roster()
    # 快照日期 = 快照文件里最晚的 mtime（最后一次抓取的时间），不手填。
    mt = max(p.stat().st_mtime for p in (DL / 'ws-poems').glob('*.txt'))
    snap_date = __import__('datetime').date.fromtimestamp(mt).isoformat()
    if len(sys.argv) > 1:
        snap_date = sys.argv[1]  # 只有明确要覆盖时才手填
    ledger = {
        'snapshot_date': snap_date,
        'note': '本账由 snapshot_ledger.py 对当位在 /tmp/src-dl 的快照生成；成员表+字节哈希全落盘，'
                '再漂可逐文件对账。旧生成器的 295 断言是 11-24 冻结账，不回填。',
        'expect': {'ws': len(ws_rows), 'qts': qts_failed()['vols_present'],
                   'tj': len(list((DL / 'tongjian').glob('tj-*.txt')))},
        'ws_poems': ws_rows,
        'quantangshi': qts_failed(),
        'hist_files': sorted(p.name for p in DL.glob('jts-*.txt')) +
                      sorted(p.name for p in DL.glob('xts-*.txt')) +
                      sorted(p.name for p in DL.glob('qss-*.txt')),
        'links': links_arithmetic(),
    }
    out = HERE / f'snapshot-ledger-{ledger["snapshot_date"]}.json'
    out.write_text(json.dumps(ledger, ensure_ascii=False, indent=1) + '\n')
    e = ledger['expect']
    print(f'立账 {out.name}: ws {e["ws"]} 页（名单全量+sha256）, 全唐詩 {e["qts"]} 卷 '
          f'(FAILED {len(ledger["quantangshi"]["failed_vols"])}: '
          f'{ledger["quantangshi"]["failed_vols"]}), 通鑑 {e["tj"]} 卷, 史部 {len(ledger["hist_files"])} 卷')
    lk = ledger['links']
    aliasfill = sum(1 for r in ws_rows if r.get('via') == 'alias')
    print(f'目录 link {lk["distinct_links"]} 去重 → 字面名取回 {len(ws_rows) - aliasfill}，'
          f'另 {aliasfill} 条按规范名补齐（目录旧名重定向）；账目未解释缺口 {len(lk["unexplained_missing"])}')


if __name__ == '__main__':
    main()
