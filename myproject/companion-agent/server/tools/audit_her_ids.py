"""存量 her_id 体检（§3.1a）：只读，对词表，不改一行。

为什么需要它：`validate_her_id` 长在**写入口**（upsert/bind），只管新写入。
读路径是刻意宽出的——库里已有的不合词表的 her_id 不会让 `/v1/hers` 报错，
但**下次对同一行 upsert 就撞闸**（播种、产线重发、repair 都会撞）。所以 104
部署前跑一遍最省事：现在只是点名，撞闸时是硬错。

两张表都查：
- `ca_her_pack.her_id`——呈现实体本身；
- `ca_character_her.her_id`——绑定表。`/v1/hers` 的 `role` 字段正是从这张表取的，
  所以**孤儿绑定**（绑定指向不存在的 her 行）也在这里报：详情会给出一个查不出
  来的角色。

**只点名，不自动改名。** her_id 是端上缓存与下载链的 key，改名要连着绑定表、
端上已装包、签名 URL 的 key 一起换——那是人工决策，不是体检该顺手做的事。

用法（server/ 目录；**必须 -m 跑**，口径同 publish_her_pack.py）：
    PYTHONPATH=src .venv/bin/python -m tools.audit_her_ids
退出码：0=干净；1=有存量要处理（部署脚本可直接用这个判）。
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from dataclasses import dataclass
from typing import Any, Iterable

from sqlalchemy import select

from companion.worker import load_env

load_env()

from companion.db.schema import character_her, her_pack  # noqa: E402
from companion.service.roles.hers import validate_her_id  # noqa: E402


@dataclass(frozen=True, slots=True)
class HerIdFinding:
    table: str
    her_id: str
    reason: str


def _why(her_id: Any) -> str | None:
    """不合词表就返回原因（直接复用写入口那道闸，别在工具里写第二套判据）。"""
    try:
        validate_her_id(her_id)
    except ValueError as exc:
        return str(exc)
    return None


def audit_her_ids(*, pack_ids: Iterable[str],
                  bindings: Iterable[tuple[str, str]]) -> list[HerIdFinding]:
    """纯函数：两份清单进，发现出。测试打这层，不碰库。"""
    findings: list[HerIdFinding] = []
    known: set[str] = set()
    for her_id in pack_ids:
        known.add(her_id)
        if (reason := _why(her_id)) is not None:
            findings.append(HerIdFinding("ca_her_pack", str(her_id), reason))
    for role_id, her_id in bindings:
        if (reason := _why(her_id)) is not None:
            findings.append(HerIdFinding("ca_character_her", str(her_id),
                                         f"{role_id}: {reason}"))
        elif her_id not in known:
            # 孤儿绑定：role 字段会指向一个 /v1/hers 查不出来的包。
            findings.append(HerIdFinding("ca_character_her", str(her_id),
                                         f"{role_id}: 绑定的 her_id 在 ca_her_pack 里不存在"))
    return findings


async def collect_and_audit(engine) -> list[HerIdFinding]:
    """读两张表的 her_id（只 SELECT），再跑纯判据。"""
    async with engine.connect() as conn:
        pack_ids = [row[0] for row in await conn.execute(select(her_pack.c.her_id))]
        bindings = [(row[0], row[1]) for row in await conn.execute(
            select(character_her.c.role_id, character_her.c.her_id))]
    return audit_her_ids(pack_ids=pack_ids, bindings=bindings)


def exit_code_for(findings: list[HerIdFinding]) -> int:
    return 1 if findings else 0


async def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description="存量 her_id 对词表（只读体检）").parse_args(argv)

    from companion.bootstrap.database import make_engine, profile_for
    from companion.config import settings

    if not settings.database_url:
        print("缺少 COMPANION_DATABASE_URL（或 COMPANION_MYSQL_URL）", file=sys.stderr)
        return 2

    # 写前先报目标库（隐密码）——这类连生产的工具第一眼就得看清它连的是哪台。
    from sqlalchemy import make_url
    print("target db: " + make_url(settings.database_url).render_as_string(hide_password=True))

    engine = make_engine(settings.database_url, profile_for("jobs"))
    try:
        findings = await collect_and_audit(engine)
    finally:
        await engine.dispose()

    if not findings:
        print("✅ her_id 存量全部符合词表（§3.1a）")
        return 0
    print(f"发现 {len(findings)} 条不合词表/孤儿的 her_id（工具只读，未改任何行）：",
          file=sys.stderr)
    for f in findings:
        print(f"  [{f.table}] {f.her_id!r} — {f.reason}", file=sys.stderr)
    print("改名要连着 ca_character_her、端上已装包与对象 key 一起换——人工决策，"
          "不自动改。", file=sys.stderr)
    return exit_code_for(findings)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
