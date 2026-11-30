"""关系状态 SQL 读路径（interruption-forensics-20261130 §7-3 指认的「relationship read failed ×11」）。

现场 journal 把根因直接写出来了：

    relationship read failed … error=TypeError('tuple indices must be integers or slices, not str')

SQLAlchemy 2.0 的 ``Row`` 不支持 ``row["col"]``（1.x 遗留），要么 ``row._mapping[…]`` 要么
``.mappings()``。``SqlRelationshipStore.get`` 用 ``select(relationship).first()`` 取整表行再
按字符串下标读——每一次语音回合都炸，被 ``context.relationship_task`` 的 except 兜住，
表现为「每回合一行 WARNING + 提示词里永远没有这段」，而不是崩溃。全仓其它读路径
（``db/sql.py``、persona）都用 ``.mappings()``，这条是漏网之鱼；它此前没有任何测试，
这也是它能活到生产的原因。

本文件用内存 SQLite 钉住：get 能读回行、读不到返回 None、bump 之后 warmth/interactions
正确。这是 D6「首句提速」取证的一部分：上下文装配里这一段的回退开销与噪声日志。
"""

from __future__ import annotations

from datetime import UTC, datetime

from companion.service.relationship.sql import SqlRelationshipStore


async def test_get_roundtrip_does_not_raise_type_error(sqlite_engine):
    """曾经的红：`TypeError: tuple indices must be integers or slices, not str`。"""
    store = SqlRelationshipStore(sqlite_engine)
    at = datetime(2026, 11, 30, 12, 0, 0, tzinfo=UTC)
    await store.bump(owner_id=1, role_id="linche", delta=0.5, at=at)

    row = await store.get(owner_id=1, role_id="linche")

    assert row is not None
    assert (row.owner_id, row.role_id) == (1, "linche")
    assert row.warmth == 0.5
    assert row.interactions == 1


async def test_get_returns_none_for_unknown_pair(sqlite_engine):
    store = SqlRelationshipStore(sqlite_engine)
    assert await store.get(owner_id=99, role_id="nobody") is None


async def test_bump_accumulates_across_writes(sqlite_engine):
    store = SqlRelationshipStore(sqlite_engine)
    at = datetime(2026, 11, 30, 12, 0, 0, tzinfo=UTC)
    await store.bump(owner_id=1, role_id="linche", delta=0.5, at=at)
    await store.bump(owner_id=1, role_id="linche", delta=1.0, at=at)

    row = await store.get(owner_id=1, role_id="linche")
    assert row is not None
    assert row.warmth == 1.5
    assert row.interactions == 2
