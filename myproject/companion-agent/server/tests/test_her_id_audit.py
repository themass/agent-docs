"""存量 her_id 对账（§3.1a 写入口闸的部署前体检）。

写入口的 `validate_her_id` 只管新写入，**不追溯已有行**（读路径宽出是刻意的）。
所以部署前得把库里的存量对一遍词表：读路径不会报错，但下次对同一行 upsert 会撞闸——
最省事的是提前排掉。这个工具**只读**，一条 UPDATE 都不发（测试钉住这点）。

两类发现各有去处：
- 词表不合的 her_id：改名要连着绑定表与端上缓存一起换，所以工具只点名不自动改。
- 绑定表里的孤儿 her_id：`/v1/hers` 的 `role` 现在正是从这张表取的，孤儿行直接
  让详情里的 role 指向不存在的包——这条比词表问题更该先修。
"""

from __future__ import annotations

import pytest
from sqlalchemy import func, insert, select

from companion.db.schema import character_her, her_pack
from companion.service.roles.hers import SqlHerPackStore
from tools.audit_her_ids import audit_her_ids


def _payload() -> dict:
    return {
        "name": "她",
        "tagline": "她",
        "rights": {"license_id": "own",
                   "provenance_url": "https://github.com/themass/agent-docs",
                   "commercial_use": True, "scope_note": "test fixture"},
    }


async def _insert_raw(sqlite_engine, her_id: str, *, renderer: str = "simple",
                      status: str = "published") -> None:
    """绕过写入口直接落行——审计测的就是「闸管不到的存量」。"""
    async with sqlite_engine.begin() as conn:
        await conn.execute(insert(her_pack).values(
            her_id=her_id, renderer=renderer, payload=_payload(), status=status,
            source="manual", pack_version=3))


# ---- 纯函数：给两份 id 清单就能判 ---------------------------------------------

def test_clean_rows_give_no_findings():
    findings = audit_her_ids(
        pack_ids=["simple-linche-v1", "live2d-atri", "UPPER.Case-9_x"],
        bindings=[("linche", "simple-linche-v1"), ("atri", "live2d-atri")])
    assert findings == []


def test_flags_bad_charset_and_names_the_table():
    findings = audit_her_ids(
        pack_ids=["good-id", "bad id", ".leading", "nul", "x" * 65],
        bindings=[("linche", "good-id")])
    bad = {f.her_id for f in findings}
    assert bad == {"bad id", ".leading", "nul", "x" * 65}
    assert all(f.table == "ca_her_pack" for f in findings)
    assert any("64" in f.reason for f in findings)   # 超长要说明是长度问题


def test_flags_bad_id_in_binding_table_too():
    """绑定表里的脏 id 也会被端上当标识符用，不能只查 pack 表。"""
    findings = audit_her_ids(pack_ids=[], bindings=[("linche", "bad/../id")])
    assert len(findings) == 1
    assert findings[0].table == "ca_character_her"
    assert findings[0].her_id == "bad/../id"


def test_flags_orphan_binding():
    """绑定指向不存在的 her 行：detail 的 role 会指向一个查不出来的包。"""
    findings = audit_her_ids(pack_ids=["simple-real"],
                             bindings=[("linche", "simple-ghost")])
    assert [f.her_id for f in findings] == ["simple-ghost"]
    assert "不存在" in findings[0].reason or "orphan" in findings[0].reason.lower()


def test_binding_to_dirty_pack_id_reported_once_per_table():
    """同一个脏 id 在两张表各报一次——修的时候两处都要动。"""
    findings = audit_her_ids(pack_ids=["bad id"], bindings=[("linche", "bad id")])
    assert {f.table for f in findings} == {"ca_her_pack", "ca_character_her"}


# ---- 真库往返 + 只读保证 -------------------------------------------------------

async def test_audit_against_real_tables_finds_the_planted_row(sqlite_engine):
    store = SqlHerPackStore(sqlite_engine)
    await store.upsert(her_id="simple-good", renderer="simple", payload=_payload(),
                       status="published", source="card")
    await store.bind(role_id="linche", her_id="simple-good", is_default=True)
    await _insert_raw(sqlite_engine, "bad id")
    async with sqlite_engine.begin() as conn:
        await conn.execute(insert(character_her).values(
            role_id="sudai", her_id="bad id", is_default=True))
        await conn.execute(insert(character_her).values(
            role_id="ghost-role", her_id="simple-good", is_default=True))

    from tools.audit_her_ids import collect_and_audit
    findings = await collect_and_audit(sqlite_engine)
    assert {f.her_id for f in findings} == {"bad id"}


async def test_audit_writes_nothing(sqlite_engine):
    """只读体检：跑完行数与 pack_version 一个字都不动。"""
    await _insert_raw(sqlite_engine, "bad id")
    await _insert_raw(sqlite_engine, "simple-good")
    async with sqlite_engine.begin() as conn:
        before = {(r["her_id"]): (r["pack_version"], r["status"]) for r in
                  (await conn.execute(select(her_pack))).mappings().all()}
        packs_before = (await conn.execute(select(func.count()).select_from(her_pack)
                                           )).scalar()
        binds_before = (await conn.execute(select(func.count()).select_from(character_her)
                                           )).scalar()

    from tools.audit_her_ids import collect_and_audit
    await collect_and_audit(sqlite_engine)

    async with sqlite_engine.begin() as conn:
        after = {(r["her_id"]): (r["pack_version"], r["status"]) for r in
                 (await conn.execute(select(her_pack))).mappings().all()}
        assert after == before, "审计不得改任何行"
        assert (await conn.execute(select(func.count()).select_from(her_pack)
                                   )).scalar() == packs_before
        assert (await conn.execute(select(func.count()).select_from(character_her)
                                   )).scalar() == binds_before


def test_cli_exit_code_reflects_findings():
    """CI/部署脚本用退出码判：0=干净，1=有存量要处理。"""
    from tools.audit_her_ids import exit_code_for
    assert exit_code_for([]) == 0
    assert exit_code_for([_f("ca_her_pack", "bad id", "x")]) == 1


def _f(table: str, her_id: str, reason: str):
    from tools.audit_her_ids import HerIdFinding
    return HerIdFinding(table=table, her_id=her_id, reason=reason)
