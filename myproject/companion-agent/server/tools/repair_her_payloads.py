"""存量修复：把 1b/1d 契约之前的 ca_her_pack 行归一到现契约（一次性、幂等）。

来历（2026-11-30 生产上线撞闸）：事故播种曾给两条 simple-* 行写过**旧契约**
``touch_zones``（只有 id/label/rects/priority、无 reactions），且
``rights.provenance_url`` 为空。1b 写入口要求每区非空 reactions、1d 要求
provenance 非空——于是此后任何再 upsert（``seed_her_packs`` 每次部署都跑、
合并库里现有行）都被校验当场拒死，整条播种链卡死。

修法按内容真值来，不是为了让校验闭嘴：
- ``simple``（纸偶）没有 motion 资产、没有内置 per-zone slot 词表可引用——它的
  touch_zones 诚实形态是 **空**（1b 对空 zones 不设义务）。给纸偶编 motion_id
  就是「假装会响」，比不声明更糟。
- ``rights.provenance_url`` 补名册文档（占位美术的字节出处写在那里，与在册目录
  同源）——1d 要求非空，这不是绕过校验，是把本来就该填的台账填上。
- 非 simple 行的 zones 缺 reactions **不自动编**：motion_id 必须引用包里真实
  存在的 motion group，工具不臆造——只报告，人工对账后修。

幂等：内容没变不写、不顶 pack_version（upsert 语义）；默认 ``--check`` 只报告，
``--apply`` 才写。写前先打印 target db（隐密码）——同一次事故的第二条教训。
"""

from __future__ import annotations

import argparse
import asyncio
import sys

from tools.her_presentations import ROSTER_DOC


def repair_payload(renderer: str, payload: dict) -> tuple[dict | None, list[str]]:
    """返回 (修好的 payload 或 None, 说明)。None = 没有可**自动**修复的项。

    notes 里可能同时带「需人工」的条目（非 simple 的坏 zones）——那种行不写。
    """
    new = dict(payload)
    notes: list[str] = []

    zones = new.get("touch_zones")
    if isinstance(zones, list) and zones and any(
            isinstance(z, dict) and (not isinstance(z.get("reactions"), list)
                                     or not z.get("reactions"))
            for z in zones):
        if renderer == "simple":
            new["touch_zones"] = []
            notes.append("touch_zones → []（纸偶没有 motion 资产，旧契约裸区是死字段）")
        else:
            notes.append(f"touch_zones 缺 reactions 且 renderer={renderer!r}：不自动编 "
                         f"motion_id（必须引用包里真实存在的 motion group）——人工对账修")

    rights = new.get("rights")
    if isinstance(rights, dict) and not str(rights.get("provenance_url") or "").strip():
        new["rights"] = {**rights, "provenance_url": ROSTER_DOC}
        notes.append("rights.provenance_url → 名册文档（1d 要求非空）")

    if new == payload:
        return None, notes
    return new, notes


async def scan_and_repair(store, *, apply: bool) -> list[dict]:
    """全表扫一遍；可自动修的行归一并（apply 时）upsert。"""
    reports: list[dict] = []
    for rec in await store.list_records():
        fixed, notes = repair_payload(rec.renderer, rec.payload)
        if not notes:
            continue
        row = {"her_id": rec.her_id, "renderer": rec.renderer, "status": rec.status,
               "pack_version": rec.pack_version, "notes": notes,
               "changed": fixed is not None, "written": False}
        if apply and fixed is not None:
            await store.upsert(her_id=rec.her_id, renderer=rec.renderer, payload=fixed,
                               status=rec.status, source=rec.source)
            row["written"] = True
        reports.append(row)
    return reports


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="ca_her_pack 存量 payload 归一（1b/1d 前的旧形态）；默认只报告")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true", help="只报告不写（默认）")
    g.add_argument("--apply", action="store_true", help="写库（幂等：再跑无变化）")
    return ap.parse_args(argv)


async def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    from companion.bootstrap.database import make_engine, profile_for
    from companion.config import settings
    from companion.service.roles.hers import SqlHerPackStore

    if not settings.database_url:
        print("缺少 COMPANION_DATABASE_URL（或 COMPANION_MYSQL_URL）", file=sys.stderr)
        return 2
    from sqlalchemy import make_url
    print("target db: " + make_url(settings.database_url).render_as_string(hide_password=True))

    engine = make_engine(settings.database_url, profile_for("jobs"))
    try:
        reports = await scan_and_repair(SqlHerPackStore(engine), apply=args.apply)
    finally:
        await engine.dispose()

    if not reports:
        print("没有旧契约行——全部合规")
        return 0
    for r in reports:
        mark = "WRITTEN" if r["written"] else ("DRY" if r["changed"] else "MANUAL")
        print(f"[{mark}] {r['her_id']} ({r['renderer']}, {r['status']} v{r['pack_version']})")
        for n in r["notes"]:
            print(f"    - {n}")
    manual = [r for r in reports if not r["changed"]]
    if manual:
        print(f"需要人工处理：{', '.join(r['her_id'] for r in manual)}", file=sys.stderr)
        return 1
    if not args.apply:
        print("（--check 模式；加 --apply 才写）")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
