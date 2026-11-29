"""her 目录 HTTP 接口的响应形状：声明过的字段必须真的出得来。

同一个缺口发生过两次（voice_ref 见 test_character_voice_payload.py，renderer 见
test_characters_http.py）：内部 dataclass 的 to_json 给了字段、路由 response_model
没声明——FastAPI 把它滤掉，内部测试全绿而线上 JSON 里没有这个键。her 路由的每个
字段（renderer / status / pack_version / thumbnail / voice_ref / model_ref / effects…）
都由这里打真路由钉住。
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from companion.api.http.deps import AllowAllVerifier, build_current_user
from companion.api.http.routers.hers import build_router, HerCatalog
from companion.service.roles.hers import SqlHerPackStore


def _payload(name: str, **extra) -> dict:
    data = {
        "name": name,
        "tagline": "她",
        "model_ref": {"asset": "a-v1", "version": 1, "hash": "cd" * 32},
        "effects": [{"id": "fx_wave"}, {"id": "fx_pat_head"}],
        "stickers": [{"id": "st_star"}],
        # 契约 1b 形状（写入口会校验）：语义 id + rects + hit_area_ids + reactions + priority。
        "touch_zones": [{
            "id": "head", "label": "头", "priority": 0,
            "rects": [[0.30, 0.0, 0.70, 0.42]],
            "hit_area_ids": ["head_tap"],
            "reactions": [{"kind": "cycle", "slot": "face"}],
        }],
        # 契约 1d 四键。published 的包没有它进不了库（写入口闸在 test_her_payload_contract）。
        "rights": {"license_id": "own",
                   "provenance_url": "https://github.com/themass/myandroidTest",
                   "commercial_use": True, "scope_note": "自产美术"},
        "thumbnail": "https://cdn/t.webp",
    }
    data.update(extra)
    return data


def _client(sqlite_engine) -> TestClient:
    app = FastAPI()
    app.include_router(build_router(HerCatalog(SqlHerPackStore(sqlite_engine)),
                                    build_current_user(AllowAllVerifier())))
    return TestClient(app)


def _as() -> dict:
    return {"Authorization": "Bearer 1001"}


async def _seed(sqlite_engine) -> None:
    store = SqlHerPackStore(sqlite_engine)
    await store.upsert(her_id="live2d-linche-v1", renderer="live2d",
                       payload=_payload("林澈", voice_ref={"provider": "volcengine",
                                                          "voice_id": "v_linche",
                                                          "params": {"speed": 1.1}}),
                       status="published", source="card")
    await store.upsert(her_id="simple-plain", renderer="", payload=_payload("无判别"),
                       status="draft", source="manual")


async def test_list_response_carries_every_declared_field(sqlite_engine):
    await _seed(sqlite_engine)
    body = _client(sqlite_engine).get("/v1/hers", headers=_as()).json()
    by_id = {item["id"]: item for item in body["items"]}
    # 上架闸：C 端列表只给 published——draft-first 裁决（注册≠上架）在这生效。
    # draft 行仍可按 id 取详情（验收/QA 深链），下面 test 钉这条。
    assert body["total"] == 1
    assert "simple-plain" not in by_id
    her = by_id["live2d-linche-v1"]
    assert her["renderer"] == "live2d"
    assert her["status"] == "published"
    assert her["pack_version"] == 1
    assert her["thumbnail"] == "https://cdn/t.webp"
    assert her["effect_count"] == 2 and her["sticker_count"] == 1


async def test_voice_ref_excludes_params_over_http(sqlite_engine):
    """卡/包里的 voice_ref.params 是账号侧调参——对外只给 provider 与 voice_id（同角色目录口径）。"""
    await _seed(sqlite_engine)
    body = _client(sqlite_engine).get("/v1/hers", headers=_as()).json()
    her = {item["id"]: item for item in body["items"]}["live2d-linche-v1"]
    assert her["voice_ref"] == {"provider": "volcengine", "voice_id": "v_linche"}


async def test_detail_carries_the_presentation_manifest(sqlite_engine):
    await _seed(sqlite_engine)
    body = _client(sqlite_engine).get("/v1/hers/live2d-linche-v1", headers=_as()).json()
    assert body["model_ref"]["asset"] == "a-v1"
    assert body["source"] == "card"
    assert [e["id"] for e in body["effects"]] == ["fx_wave", "fx_pat_head"]
    assert body["touch_zones"][0]["id"] == "head"


async def test_detail_touch_zones_carry_the_full_contract_shape(sqlite_engine):
    """§3 1b：id + label + priority + rects + hit_area_ids + reactions 每一层都出得来。

    端侧把 payload.touch_zones 喂给 WardrobeTouchReactions 的同一套解析——它按字段名读，
    response_model 的 list[Any] 只保证外层不被裁，这里钉的是「detail 出去的区」与
    「写进去的区」逐键相等。
    """
    await _seed(sqlite_engine)
    body = _client(sqlite_engine).get("/v1/hers/live2d-linche-v1", headers=_as()).json()
    zone = body["touch_zones"][0]
    assert zone == {
        "id": "head", "label": "头", "priority": 0,
        "rects": [[0.30, 0.0, 0.70, 0.42]],
        "hit_area_ids": ["head_tap"],
        "reactions": [{"kind": "cycle", "slot": "face"}],
    }


async def test_detail_rights_appear_in_json_with_every_key(sqlite_engine):
    """§3 1d 的教训第三次也不许有（voice_ref、renderer 各栽过一次）：
    rights 显式进 response_model，JSON 里四键一个不能少。"""
    await _seed(sqlite_engine)
    body = _client(sqlite_engine).get("/v1/hers/live2d-linche-v1", headers=_as()).json()
    assert body["rights"] == {
        "license_id": "own",
        "provenance_url": "https://github.com/themass/myandroidTest",
        "commercial_use": True,
        "scope_note": "自产美术",
    }


async def test_detail_rights_key_present_even_when_absent(sqlite_engine):
    """draft 登记可以没有 rights（候选池）——但键必须在，端上按 null 显示「权利未登记」。"""
    store = SqlHerPackStore(sqlite_engine)
    await store.upsert(her_id="simple-bare", renderer="simple",
                       payload=_payload("裸包", rights=None), status="draft",
                       source="manual")
    body = _client(sqlite_engine).get("/v1/hers/simple-bare", headers=_as()).json()
    assert "rights" in body and body["rights"] is None


async def test_unknown_her_is_404_not_500(sqlite_engine):
    await _seed(sqlite_engine)
    resp = _client(sqlite_engine).get("/v1/hers/ghost", headers=_as())
    assert resp.status_code == 404


async def test_empty_registry_gives_empty_list_not_error(sqlite_engine):
    body = _client(sqlite_engine).get("/v1/hers", headers=_as()).json()
    assert body == {"items": [], "total": 0, "limit": 20, "offset": 0}
