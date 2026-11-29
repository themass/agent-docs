"""payload 契约 2026-11-30 定稿（persona/her 分层 §3 1b/1d/§3.5）的写入口硬闸。

两条字段级纪律钉在这里，坏声明**报错不静默**（端侧 WardrobeTouchReactions 同款纪律，
payload 侧是第一道闸）：

- **touch_zones（1b）**：每区稳定语义 id（小集合、可枚举、唯一——它是防抖与仲裁的 key，
  正则与端侧 `WardrobeTouchReactions.ZONE_ID` 同一套）；rects 是归一化 [x0,y0,x1,y1]
  （0≤min<max≤1，一个区可挂多条）；**重叠必须有显式 priority**（小的赢，同值按声明序——
  全场每一家都是「未声明的第一个赢」，我们不重演）；hit_area_ids 只映射 model3
  `HitAreas[].Id`（字符串数组，不映射 Name）；reactions 的 kind ∈ {cycle,variant,motion}。
- **rights（1d）**：`{license_id, provenance_url, commercial_use, scope_note}` 四键。
  **缺字段 = 不能 publish**；`commercial_use=false` 的包不得进入生产 seed（published）。
  draft 登记允许 rights 缺席（候选池），但给了就必须形状合法——写入口严进。

HTTP 层的透传（detail 出 touch_zones/rights 的每个键）钉在 test_hers_http.py；
这里钉的是「什么样的 payload 进得了库、什么状态进得去」。
"""

import pytest

from companion.service.roles.hers import (
    HerPayloadError,
    SqlHerPackStore,
    validate_payload,
)


def _rights(**over) -> dict:
    rights = {"license_id": "own",
              "provenance_url": "https://github.com/themass/myandroidTest",
              "commercial_use": True,
              "scope_note": "自产分层美术（demo puppet 谱系）"}
    rights.update(over)
    return {k: v for k, v in rights.items() if v is not None}


def _zone(zone_id="head", **over) -> dict:
    zone = {
        "id": zone_id,
        "label": "头",
        "priority": 0,
        "rects": [[0.30, 0.0, 0.70, 0.42]],
        "hit_area_ids": ["head_tap"],
        "reactions": [{"kind": "variant", "slot": "face", "token": "smile", "weight": 2}],
    }
    zone.update(over)
    return {k: v for k, v in zone.items() if v is not None}


def _payload(**over) -> dict:
    data = {
        "name": "林澈",
        "tagline": "海边的她",
        "model_ref": {"asset": "linche-v1", "version": 1, "hash": "ab" * 32},
        "touch_zones": [_zone()],
        "rights": _rights(),
    }
    data.update(over)
    return data


# ---- touch_zones：id / rects / hit_area_ids / reactions 的形状 -------------------

def test_contract_touch_zones_pass():
    assert validate_payload(_payload())["touch_zones"][0]["id"] == "head"


def test_touch_zones_absent_or_empty_is_a_legal_declaration_of_none():
    validate_payload(_payload(touch_zones=None))
    validate_payload(_payload(touch_zones=[]))


@pytest.mark.parametrize("bad_id", ["", "Head", "9head", "a" * 65, "head tail", "头"])
def test_zone_id_must_be_stable_enumerable_like_the_client_vocab(bad_id):
    # 与端侧 WardrobeTouchReactions.ZONE_ID（^[a-z][a-z0-9_.-]{0,63}$）同一套：
    # id 是防抖/仲裁/上报 agent 的 key，词表漂一次，三处同时塌。
    with pytest.raises(HerPayloadError, match="id"):
        validate_payload(_payload(touch_zones=[_zone(id=bad_id)]))


def test_duplicate_zone_ids_are_refused():
    # 语义 id 是仲裁的 key，必须唯一（端侧同款：重复 id 直接报错不塌表）。
    with pytest.raises(HerPayloadError, match="重复"):
        validate_payload(_payload(touch_zones=[_zone(id="head"), _zone(id="head")]))


@pytest.mark.parametrize("bad_rects", [
    [],                                   # 声明了区却没有几何 = 死字段
    [[0.3, 0.0, 0.7]],                    # 必须是四个数
    [[0.3, -0.1, 0.7, 0.42]],             # 越界
    [[0.3, 1.2, 0.7, 1.5]],               # 越界
    [[0.7, 0.0, 0.3, 0.42]],              # x1 <= x0（反向）
    [[0.3, 0.42, 0.7, 0.42]],             # y1 == y0（空区）
    "not-a-list",
])
def test_rects_must_be_normalized_forward_rectangles(bad_rects):
    with pytest.raises(HerPayloadError, match="rects"):
        validate_payload(_payload(touch_zones=[_zone(rects=bad_rects)]))


def test_multiple_rects_on_one_zone_are_allowed():
    # ATRI 的两臂 = 一个区两条矩形（深读 §10 判定 ④）。
    zone = _zone(id="hand", rects=[[0.0, 0.42, 0.38, 0.57], [0.62, 0.42, 1.0, 0.57]])
    assert validate_payload(_payload(touch_zones=[zone]))


@pytest.mark.parametrize("bad", [["head", 42], "not-a-list", [""], [None]])
def test_hit_area_ids_must_be_a_list_of_nonempty_strings(bad):
    # 只映射 model3 HitAreas[].Id；空名/非字符串在端侧会塌表（pixi 的坑）。
    with pytest.raises(HerPayloadError, match="hit_area_ids"):
        validate_payload(_payload(touch_zones=[_zone(hit_area_ids=bad)]))


@pytest.mark.parametrize("reaction", [
    {"kind": "wiggle"},                                   # 词表外 kind
    {"kind": "variant", "slot": "face"},                  # variant 不发明资产：要 token
    {"kind": "cycle"},                                    # cycle 要槽位
    {"kind": "motion"},                                   # motion 要 motion_id
    {"kind": "variant", "slot": "face", "token": "smile", "weight": 0},
    "not-an-object",
])
def test_reactions_are_validated_against_the_closed_vocab(reaction):
    with pytest.raises(HerPayloadError, match="reaction"):
        validate_payload(_payload(touch_zones=[_zone(reactions=[reaction])]))


def test_zone_without_reactions_is_refused():
    # 声明了区却没有反应 = 死字段（端侧 WardrobeTouchReactions 同判）。
    with pytest.raises(HerPayloadError, match="reactions"):
        validate_payload(_payload(touch_zones=[_zone(reactions=[])]))


# ---- 重叠必须有显式 priority（1b 硬约束 ii） ------------------------------------

def test_non_overlapping_zones_may_omit_priority():
    # 不重叠时「同值按声明序」就是全序，显式 priority 不是义务。
    zones = [
        _zone(id="head", priority=None, rects=[[0.0, 0.0, 1.0, 0.42]]),
        _zone(id="foot", priority=None, rects=[[0.0, 0.57, 1.0, 1.0]]),
    ]
    assert validate_payload(_payload(touch_zones=zones))


def test_touching_edges_are_not_an_overlap():
    # [min,max) 半开区间：0.42 的接缝不被双算，因此不构成重叠。
    zones = [
        _zone(id="head", priority=None, rects=[[0.0, 0.0, 1.0, 0.42]]),
        _zone(id="hand", priority=None, rects=[[0.0, 0.42, 1.0, 0.57]]),
    ]
    assert validate_payload(_payload(touch_zones=zones))


def test_overlapping_zones_without_priority_are_refused():
    # 全场每一家都是「未声明的第一个赢」——我们要求显式优先序才能重叠。
    zones = [
        _zone(id="body", priority=None, rects=[[0.0, 0.0, 1.0, 1.0]]),
        _zone(id="head", priority=None, rects=[[0.30, 0.0, 0.70, 0.42]]),
    ]
    with pytest.raises(HerPayloadError, match="priority"):
        validate_payload(_payload(touch_zones=zones))


def test_overlapping_zones_with_equal_priority_are_allowed():
    # 同值合法：按声明序判定，稳定可预期——闸拦的是「没声明」，不是「同值」。
    zones = [
        _zone(id="body", priority=1, rects=[[0.0, 0.0, 1.0, 1.0]]),
        _zone(id="head", priority=1, rects=[[0.30, 0.0, 0.70, 0.42]]),
    ]
    assert validate_payload(_payload(touch_zones=zones))


def test_multi_rect_overlap_also_needs_priority():
    zones = [
        _zone(id="hand", priority=None,
              rects=[[0.0, 0.42, 0.38, 0.57], [0.62, 0.42, 1.0, 0.57]]),
        _zone(id="body", priority=None, rects=[[0.20, 0.30, 0.80, 0.70]]),
    ]
    with pytest.raises(HerPayloadError, match="priority"):
        validate_payload(_payload(touch_zones=zones))


@pytest.mark.parametrize("bad_priority", ["0", 1.5, True])
def test_declared_priority_must_be_an_integer(bad_priority):
    with pytest.raises(HerPayloadError, match="priority"):
        validate_payload(_payload(touch_zones=[_zone(priority=bad_priority)]))


# ---- rights（1d）：缺字段 = 不能 publish；commercial_use=false 不进生产 seed -----

def test_rights_shape_is_validated_even_on_draft():
    # 登记宽、上架严——但形状坏了当场拒（写入口严进）。
    with pytest.raises(HerPayloadError, match="rights"):
        validate_payload(_payload(rights={"license_id": "own"}))
    with pytest.raises(HerPayloadError, match="rights"):
        validate_payload(_payload(rights=_rights(commercial_use="true")))
    with pytest.raises(HerPayloadError, match="rights"):
        validate_payload(_payload(rights=_rights(license_id="")))


async def test_publish_without_rights_is_refused(sqlite_engine):
    """§3 1d：缺 rights 字段的包不得 publish——「hash 只证明完整性，不证明有权分发」。"""
    store = SqlHerPackStore(sqlite_engine)
    with pytest.raises(HerPayloadError, match="rights"):
        await store.upsert(her_id="simple-norights", renderer="simple",
                           payload=_payload(rights=None), status="published",
                           source="manual")
    # draft 登记可以没有 rights（候选池），这正是 draft-first 的分工。
    rec = await store.upsert(her_id="simple-norights", renderer="simple",
                             payload=_payload(rights=None), status="draft",
                             source="manual")
    assert rec.status == "draft"


async def test_publish_with_noncommercial_rights_is_refused(sqlite_engine):
    """commercial_use=false 的包不得进入生产 seed（published）；draft 登记允许。"""
    store = SqlHerPackStore(sqlite_engine)
    with pytest.raises(HerPayloadError, match="commercial_use"):
        await store.upsert(her_id="live2d-atri", renderer="live2d",
                           payload=_payload(rights=_rights(
                               license_id="live2d-free-collection",
                               commercial_use=False)),
                           status="published", source="manual")
    rec = await store.upsert(her_id="live2d-atri", renderer="live2d",
                             payload=_payload(rights=_rights(
                                 license_id="live2d-free-collection",
                                 commercial_use=False)),
                             status="draft", source="manual")
    assert rec.status == "draft"


async def test_publish_with_complete_rights_carries_them_through(sqlite_engine):
    store = SqlHerPackStore(sqlite_engine)
    rec = await store.upsert(her_id="simple-rights", renderer="simple",
                             payload=_payload(), status="published", source="manual")
    assert rec.rights == _rights()
    again = await store.load("simple-rights")
    assert again.rights["license_id"] == "own"
    assert again.rights["commercial_use"] is True


async def test_record_rights_none_when_payload_has_none(sqlite_engine):
    store = SqlHerPackStore(sqlite_engine)
    await store.upsert(her_id="simple-bare", renderer="simple",
                       payload=_payload(rights=None), status="draft", source="manual")
    rec = await store.load("simple-bare")
    assert rec is not None and rec.rights is None


# ---- 卡播种：persona 卡必须带 rights，缺了就报错不静默 ---------------------------

def _card(name: str, rights=None, **vvv) -> dict:
    data = {"name": name, "description": "一个人。"}
    block = {"model_ref": {"renderer": "simple", "asset": f"{name}-v1"}}
    if rights is not None:
        block["rights"] = rights
    block.update(vvv)
    data["extensions"] = {"vvv": block}
    return {"spec": "chara_card_v2", "spec_version": "2.0", "data": data}


def test_card_lifts_rights_like_voice_ref_and_model_ref():
    # 仓库自带的卡把 vvv 键写在 extensions.vvv 下（voice_ref 的线上教训在 card.py 注释里）；
    # rights 同一读法：data.rights 顶层优先，其次 extensions.vvv.rights。
    from companion.agent.roles.card import from_v2_json

    lifted = from_v2_json(_card("vvv-rights", rights=_rights()))
    assert lifted.rights["license_id"] == "own"

    top = {"spec": "chara_card_v2", "spec_version": "2.0",
           "data": {"name": "top", "rights": _rights(license_id="cc0-1.0"),
                    "extensions": {"vvv": {"rights": _rights(license_id="own")}}}}
    assert from_v2_json(top).rights["license_id"] == "cc0-1.0"

    assert from_v2_json(_card("none")).rights is None


def test_card_export_roundtrips_rights():
    from companion.agent.roles.card import from_v2_json, to_v2_json

    card = from_v2_json(_card("rt", rights=_rights()))
    re_read = from_v2_json(to_v2_json(card))
    assert re_read.rights == card.rights


async def test_seed_from_cards_refuses_card_without_rights(sqlite_engine):
    """卡播种直接写 published（现网现状），rights 缺席必须炸，不能静默上生产。"""
    from companion.agent.roles.card import from_v2_json
    from companion.service.roles.hers import seed_from_cards

    cards = {"linche": from_v2_json(_card("linche"))}
    with pytest.raises(HerPayloadError, match="linche"):
        await seed_from_cards(SqlHerPackStore(sqlite_engine), cards)
    assert await SqlHerPackStore(sqlite_engine).load("simple-linche-v1") is None


async def test_seed_from_cards_carries_card_rights(sqlite_engine):
    from companion.agent.roles.card import from_v2_json
    from companion.service.roles.hers import seed_from_cards

    cards = {"linche": from_v2_json(_card("linche", rights=_rights()))}
    seeded, _ = await seed_from_cards(SqlHerPackStore(sqlite_engine), cards)
    assert seeded == ["linche->simple-linche-v1"]
    rec = await SqlHerPackStore(sqlite_engine).load("simple-linche-v1")
    assert rec.rights["license_id"] == "own"
    # 重跑不顶版本（播种会在每次部署跑）。
    await seed_from_cards(SqlHerPackStore(sqlite_engine), cards)
    again = await SqlHerPackStore(sqlite_engine).load("simple-linche-v1")
    assert again.pack_version == 1


# ---- 仓库自带的两张 persona 卡：生产播种的输入，必须带 rights --------------------

def test_shipped_cards_declare_rights():
    """linche/sudai 两张卡是 tools/seed_her_packs.py 的输入；缺 rights 部署必炸。
    这里把「卡文件本身合规」也钉住——闸在代码里，数据坏了要在 CI 发现，不在部署日志。"""
    import json
    from pathlib import Path

    from companion.agent.roles.card import from_v2_json

    cards_dir = Path(__file__).resolve().parents[2] / "agent" / "characters"
    for name in ("linche.v2.json", "sudai.v2.json"):
        card = from_v2_json(json.loads((cards_dir / name).read_text(encoding="utf-8")))
        rights = card.rights
        assert rights is not None, f"{name} 缺 extensions.vvv.rights"
        assert rights.get("license_id"), f"{name} rights.license_id 为空"
        assert rights.get("provenance_url"), f"{name} rights.provenance_url 为空"
        assert rights.get("commercial_use") is True, f"{name} 进生产 seed 必须 commercial_use=true"
        assert rights.get("scope_note"), f"{name} rights.scope_note 为空"
