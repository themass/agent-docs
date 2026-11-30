"""存量 payload 归一工具（tools/repair_her_payloads）的回归钉。

钉三件事：
1. simple 的旧契约裸 zones（无 reactions）→ 归一为 **空 zones**，不是补 motion
   cues——纸偶包里没有 motion 资产，补了就是假装会响（内容真值优先）。
2. rights.provenance_url 为空 → 补名册文档；其余键不动。
3. 非 simple 的坏 zones **不自动编** motion_id——只报告（工具不臆造引用）。
外加：repair 后重跑无变化（幂等），且修好的行能过 1b/1d 写入口。
"""

from tools.repair_her_payloads import repair_payload

LEGACY_ZONES = [
    {"id": "hand", "label": "手", "priority": 0, "rects": [[0.1, 0.3, 0.3, 0.62]]},
    {"id": "head", "label": "头", "priority": 2, "rects": [[0.34, 0.04, 0.66, 0.34]]},
]


def _payload(**extra) -> dict:
    data = {"name": "林澈 · 日常", "tagline": "纸偶立绘",
            "model_ref": {"renderer": "simple", "asset": "linche-v1"},
            "effects": [], "stickers": [],
            "rights": {"license_id": "own", "provenance_url": "",
                       "commercial_use": True, "scope_note": "占位形象"}}
    data.update(extra)
    return data


def test_simple_legacy_zones_collapse_to_empty_not_invented_motion():
    fixed, notes = repair_payload("simple", _payload(touch_zones=LEGACY_ZONES))
    assert fixed is not None and fixed["touch_zones"] == []
    assert fixed["rights"]["provenance_url"]  # 顺带把 1d 空 provenance 补上
    assert any("motion" in n for n in notes)


def test_live2d_legacy_zones_are_reported_not_auto_fixed():
    """motion_id 必须引用包里真实存在的 motion group——工具不臆造。"""
    fixed, notes = repair_payload("live2d", _payload(
        model_ref={"asset": "linche-v1", "version": 1, "hash": "ab" * 32},
        touch_zones=LEGACY_ZONES))
    # provenance 可以修，但 zones 不能被编：整行不动（None），人工对账。
    assert fixed is not None          # provenance 那一项仍要修
    assert fixed["touch_zones"] == LEGACY_ZONES
    assert any("人工对账" in n for n in notes)


def test_clean_payload_is_left_alone():
    clean = _payload(rights={"license_id": "own", "provenance_url": "https://x",
                             "commercial_use": True, "scope_note": "ok"})
    fixed, notes = repair_payload("simple", clean)
    assert fixed is None and notes == []


async def test_repair_then_rewrite_passes_the_write_entry(sqlite_engine):
    """修好的 payload 必须能真的过 upsert（闸才是最终判据），且幂等。"""
    from companion.service.roles.hers import SqlHerPackStore, validate_payload
    from tools.repair_her_payloads import scan_and_repair

    store = SqlHerPackStore(sqlite_engine)
    # 旧行无法经写入口进库（会被 1b 拒）——直接 SQL 注入旧形态，模拟存量。
    import sqlalchemy as sa
    from companion.db.schema import her_pack
    from datetime import UTC, datetime
    legacy = _payload(touch_zones=LEGACY_ZONES)
    now = datetime.now(UTC)
    async with store._engine.begin() as conn:
        await conn.execute(sa.insert(her_pack).values(
            her_id="simple-linche-v1", renderer="simple", payload=legacy,
            status="published", source="card", pack_version=2,
            created_at=now, updated_at=now))

    # 写入口此刻确实拒这行（协调会话撞到的现象）
    try:
        validate_payload(legacy)
        raise AssertionError("旧 payload 本该被 1b 拒")
    except Exception as exc:
        assert "reactions" in str(exc)

    reports = await scan_and_repair(store, apply=True)
    assert [r["her_id"] for r in reports] == ["simple-linche-v1"]
    assert reports[0]["written"]
    after = await store.load("simple-linche-v1")
    assert after.payload["touch_zones"] == []
    assert after.payload["rights"]["provenance_url"]

    # 幂等：再扫无话可说；版本不再顶（写内容变了才有 +1，第二次没变）
    again = await scan_and_repair(store, apply=True)
    assert again == []
    assert (await store.load("simple-linche-v1")).pack_version == 3  # 2 → 3，只顶一次


def test_cli_entry_is_runnable():
    """``-m tools.repair_her_payloads`` 必须真跑起来（async main 要 asyncio.run——
    演练第一跑就是因为入口直接 SystemExit(main()) 报了 coroutine-never-awaited）。
    无数据库地址时走「返回 2」分支：证明 argv 解析与 async 入口都通，不碰任何库。

    子进程的 env 要**整族**清掉：``settings.database_url`` 除整串外还会从
    ``COMPANION_DB_HOST/NAME/…`` 拼装，套件里别的测试设过那些键时，只清
    COMPANION_DATABASE_URL 会让子进程拿到拼装出的地址、走成功分支（返回 0），
    这条测试就在全量跑里假红（单跑绿）。
    """
    import os
    import subprocess
    import sys

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("COMPANION_DATABASE_URL", "COMPANION_MYSQL_URL",
                                "COMPANION_DB_", "COMPANION_TEST_"))}
    env["PYTHONPATH"] = os.path.join(root, "src")
    r = subprocess.run([sys.executable, "-m", "tools.repair_her_payloads", "--check"],
                       capture_output=True, text=True, cwd=root, env=env, timeout=60)
    assert r.returncode == 2, r.stderr
    assert "COMPANION_DATABASE_URL" in r.stderr
    assert "never awaited" not in r.stderr + r.stdout
