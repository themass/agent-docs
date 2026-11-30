"""her_id 契约（§3 1a，2026-11-30 裁决）：不透明标识符 + 显式绑定字段。

三条钉：

1. **字符集/长度**借 BongoCat 的可移植规则（crates/bongocat-model/src/limits.rs:66-104）：
   1–64 字节、``[A-Za-z0-9._-]``、不得首尾点、拒绝 Windows 保留名。写入口拒绝，不修正不降级。
2. **服务端任何地方不得从 her_id 解析 renderer / asset / version / role**——引擎只读
   ``renderer`` 列，版本只读 ``pack_version`` 列，角色只读 ``ca_character_her`` 绑定。
   这条用行为钉死：把一个按命名约定「看起来像 linche」的 id 绑到 sudai，
   detail 出去的 ``role`` 就是 sudai。（list 也带 ``role``——端上列表过滤正是
   命名桥 ``roleKeyFromHerId`` 现在干的活，这个字段就是它的替代品。）
3. src/ 里出现命名桥同款正则（``(.+)-v\\d+``）或反解镜像即失败——过渡镜像只许活在
   tools/seed_her_presentations 的验收对账里，绑定字段已在响应里，端上删它条件成立。
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from companion.api.http.deps import AllowAllVerifier, build_current_user
from companion.api.http.routers.hers import HerCatalog, build_router
from companion.service.roles.hers import (
    HerPayloadError,
    SqlHerPackStore,
    validate_her_id,
)


def _payload(name: str = "林澈") -> dict:
    return {
        "name": name,
        "tagline": "她",
        "model_ref": {"asset": "a-v1", "version": 1, "hash": "cd" * 32},
        "rights": {"license_id": "own",
                   "provenance_url": "https://github.com/themass/agent-docs",
                   "commercial_use": True, "scope_note": "test fixture"},
    }


# ---- 1. 字符集（§3 1a 借来的可移植规则） --------------------------------------

@pytest.mark.parametrize("good", [
    "a",
    "simple-linche-v1",         # 命名风格可以保留——只是不许被解析
    "live2d-atri",
    "UPPER.Case-9_x",           # 大小写不敏感归一不做：id 不透明
    "x" * 64,                   # 上边界
])
def test_validate_her_id_accepts_opaque_ids(good):
    assert validate_her_id(good) == good


@pytest.mark.parametrize("bad", [
    "",
    "x" * 65,                   # 超 64 字节
    ".",
    ".hidden",                  # 首点
    "trailing.",                # 尾点
    "has space",
    "has/slash",
    "has\\backslash",
    "emoji😀icon",              # 非 ASCII——跨工具/文件系统的可移植性
    "中文id",
    "nul", "CON", "COM1", "lpt9",   # Windows 保留名（大小写都拒）
    "con.txt",                  # 保留名带扩展名同样是设备名
    "semi;colon",
    "pct%2e",                   # 编码混进来就是绕过企图
])
def test_validate_her_id_rejects_bad_shapes(bad):
    with pytest.raises(HerPayloadError):
        validate_her_id(bad)


async def test_upsert_refuses_bad_id_and_writes_nothing(sqlite_engine):
    store = SqlHerPackStore(sqlite_engine)
    with pytest.raises(HerPayloadError):
        await store.upsert(her_id="bad id", renderer="simple", payload=_payload(),
                           status="published", source="manual")
    assert await store.load("bad id") is None


async def test_bind_refuses_bad_id(sqlite_engine):
    store = SqlHerPackStore(sqlite_engine)
    with pytest.raises(HerPayloadError):
        await store.bind(role_id="linche", her_id="bad/../id", is_default=True)


# ---- 2. 不反解：role 来自绑定表，不来自 id ------------------------------------

def _client(sqlite_engine) -> TestClient:
    app = FastAPI()
    app.include_router(build_router(HerCatalog(SqlHerPackStore(sqlite_engine)),
                                    build_current_user(AllowAllVerifier())))
    return TestClient(app)


async def test_detail_role_comes_from_binding_not_the_id(sqlite_engine):
    """id 按命名约定「看起来像 linche-v9」，绑定却是 sudai。

    服务端若从 id 反解角色，这里出去的是 linche；契约（§3.1a）要求的是绑定事实。
    """
    store = SqlHerPackStore(sqlite_engine)
    await store.upsert(her_id="live2d-linche-v9", renderer="live2d",
                       payload=_payload(), status="published", source="manual")
    await store.bind(role_id="sudai", her_id="live2d-linche-v9", is_default=True)
    body = _client(sqlite_engine).get("/v1/hers/live2d-linche-v9",
                                      headers={"Authorization": "Bearer 1001"}).json()
    assert body["role"] == "sudai"


async def test_list_items_carry_bound_role_and_null_when_unbound(sqlite_engine):
    """``role`` 进 list 项——端上列表按角色过滤的过渡实现（命名桥反推）就此可删。

    教训同 voice_ref/renderer：字段必须显式进 response_model，HTTP 测试钉出 JSON。
    """
    store = SqlHerPackStore(sqlite_engine)
    await store.upsert(her_id="simple-bound-one", renderer="simple",
                       payload=_payload("绑定了"), status="published", source="manual")
    await store.bind(role_id="sudai", her_id="simple-bound-one", is_default=True)
    await store.upsert(her_id="simple-unbound", renderer="simple",
                       payload=_payload("纯注册"), status="published", source="manual")
    body = _client(sqlite_engine).get("/v1/hers",
                                      headers={"Authorization": "Bearer 1001"}).json()
    by_id = {item["id"]: item for item in body["items"]}
    assert by_id["simple-bound-one"]["role"] == "sudai"
    assert "role" in by_id["simple-unbound"] and by_id["simple-unbound"]["role"] is None


# ---- 3. src/ 里没有反解实现 ----------------------------------------------------

_BRIDGE = re.compile(r"\(\.\+\)\-v|role_from_her_id|roleKeyFromHerId")


def test_no_her_id_parsing_anywhere_in_server_src():
    """§3.1a：服务端任何地方不得从 her_id 解析 renderer/asset/version/role。

    过渡镜像（验收对账）只许在 tools/seed_her_presentations——它把 renderer 当输入、
    绑定字段（上面的 ``role``）已在响应里，端上删桥的条件已成立。
    """
    src = Path(__file__).parents[1] / "src" / "companion"
    hits = []
    for path in src.rglob("*.py"):
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if _BRIDGE.search(line):
                hits.append(f"{path.relative_to(src)}:{i}: {line.strip()}")
    assert hits == []
