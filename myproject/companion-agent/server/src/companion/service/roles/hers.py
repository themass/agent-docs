"""her 包（呈现实体）在库里的形态：ca_her_pack + ca_character_her 之上的 store。

persona/her 分层的服务端第一刀（docs/design/2026-11-28-persona-her-split-architecture.md §3）：

- ``ca_her_pack`` 是**系统 her 包**——引擎中立的呈现实体注册表，无 owner，一行一个 her。
  renderer 是这一行的属性，不是角色的属性：换形象不连带换人格记录，用户自定义 her
  只能挂在非 Live2D 引擎上（Expandable Application 条款），都由这条结构保证。
- ``ca_character_her`` 是角色 ↔ her 的绑定。默认一对一；多候选是「同一个她可以换形象」
  的扩展位，解析只取 ``is_default``。
- 不做用户 her（``ca_user_her``）：那是 P1-01，本次只落注册表与接口。

payload 服务端不解析细节（model_ref/effects/stickers/voice_ref/thumbnail/touch_zones
都是端上按契约校验的呈现声明），所以「写入口严进」这条只能严在**结构**上：payload
必须是映射、model_ref 若存在必须是映射。这跟 packs.py 严在「必须是可解析的 V2 卡」
是同一思路——坏行不该让列表页连坐，读路径宽出（解析不出就跳过）。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import insert, select, update
from sqlalchemy.ext.asyncio import AsyncEngine

from companion.db.schema import character_her, her_pack
from companion.service.roles.renderer_policy import PUBLISHABLE_RENDERERS

HER_STATUSES = ("draft", "published", "retired")

#: her_id 的词表（§3 1a，2026-11-30 裁决）：**不透明标识符**——命名风格可以继续是
#: ``<renderer>-<asset>``，但服务端与客户端都不得从中解析 renderer / asset / version /
#: role。引擎只读 ``renderer`` 列，版本只读 ``pack_version`` 列，角色只读
#: ``ca_character_her`` 绑定（对外就是 ``/v1/hers`` 的 ``role`` 字段）。
#: 字符集与长度借 BongoCat 的可移植规则（crates/bongocat-model/src/limits.rs:66-104）：
#: 1–64 字节、``[A-Za-z0-9._-]``、不得首尾点、拒绝 Windows 保留名——这些是跨
#: 文件系统/下载链/URL 路径的最低公约，不是风格偏好。违反就拒，不修正不降级。
HER_ID_RE = re.compile(r"[A-Za-z0-9._-]{1,64}")

#: Windows 设备名。``con.txt`` 这类「保留名带扩展名」同样是设备名，所以按第一段判。
_HER_ID_RESERVED = frozenset({
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
})

#: 区 id 的词表——与端侧 WardrobeTouchReactions.ZONE_ID（^ [a-z][a-z0-9_.-]{0,63} $）
#: 同一套。语义 id 同时是防抖、仲裁与上报 agent 的 key（§3 1b i）：词表漂一次，
#: 服务端声明、端侧路由、上报词表三处同时塌，所以两处必须逐字符一致。
ZONE_ID_RE = re.compile(r"[a-z][a-z0-9_.-]{0,63}")

#: 触摸反应 cue 的封闭词表（§3 1b / 端侧 TouchCueKind）；未知 kind 报错不忽略——
#: 忽略会让写错的声明静默变成「这一区没反应」（端侧 WardrobeTouchReactions 同判）。
TOUCH_CUE_KINDS = frozenset({"cycle", "variant", "motion"})

#: rights 的四键（§3 1d 定稿）：{license_id, provenance_url, commercial_use, scope_note}。
RIGHTS_KEYS = frozenset({"license_id", "provenance_url", "commercial_use", "scope_note"})


class HerPayloadError(ValueError):
    """payload 结构不合法（写入口拒绝）。"""


def validate_her_id(her_id: Any) -> str:
    """her_id 的词表闸（§3 1a）。违反就抛——不修正、不截断、不降级。

    id 是**不透明标识符**：这里只管它能不能安全地穿过文件系统、下载链和 URL
    路径（1–64 字节、``[A-Za-z0-9._-]``、不首尾点、非 Windows 设备名），
    不管也不许拆它——从 id 里取 renderer/asset/version/role 在任何地方都是禁止项。
    """
    if not isinstance(her_id, str) or not HER_ID_RE.fullmatch(her_id):
        raise HerPayloadError(
            "her_id must match ^[A-Za-z0-9._-]{1,64}$ "
            "(opaque identifier, §3 1a)"
            + ("" if isinstance(her_id, str) else f", got {type(her_id).__name__}")
            + (f": {her_id!r}" if isinstance(her_id, str) else ""))
    if her_id.startswith(".") or her_id.endswith("."):
        raise HerPayloadError(f"her_id must not start or end with a dot: {her_id!r}")
    head = her_id.split(".", 1)[0].upper()
    if head in _HER_ID_RESERVED:
        raise HerPayloadError(f"her_id is a Windows device name: {her_id!r}")
    return her_id


def _validate_zone(zone: Any, index: int) -> dict[str, Any]:
    """一个触摸区的契约校验（§3 1b）。错误逐条带下标——坏声明要能定位到区。"""
    if not isinstance(zone, dict):
        raise HerPayloadError(f"touch_zones[{index}] must be a mapping")
    where = f"touch_zones[{index}]"
    zone_id = zone.get("id")
    if not isinstance(zone_id, str) or not ZONE_ID_RE.fullmatch(zone_id):
        # id 是稳定、小集合、可枚举的语义词（不是几何名、不是 HitAreas[].Name）。
        raise HerPayloadError(f"{where}.id must match ^[a-z][a-z0-9_.-]{{0,63}}$ "
                              f"(stable semantic key), got {zone_id!r}")
    where = f"{where}({zone_id})"

    rects = zone.get("rects")
    if not isinstance(rects, list) or not rects:
        raise HerPayloadError(f"{where}.rects must be a non-empty list of "
                              f"[x0,y0,x1,y1] (a declared zone without geometry is dead weight)")
    for j, rect in enumerate(rects):
        if (not isinstance(rect, list) or len(rect) != 4
                or any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in rect)):
            raise HerPayloadError(f"{where}.rects[{j}] must be [x0,y0,x1,y1] numbers")
        x0, y0, x1, y1 = (float(v) for v in rect)
        if not (0.0 <= x0 and x1 <= 1.0 and 0.0 <= y0 and y1 <= 1.0) or x1 <= x0 or y1 <= y0:
            # 归一化、正向；半开区间 [min,max) 的判据在端侧 TouchRect.inAxis，
            # 这里不复述命中语义，只保证声明进得来（§3.5 迁移表：别在 mapper 里重新定义）。
            raise HerPayloadError(f"{where}.rects[{j}] must be normalized within [0,1] "
                                  f"with x0<x1 and y0<y1, got {rect!r}")

    hit_area_ids = zone.get("hit_area_ids")
    if hit_area_ids is not None:
        if (not isinstance(hit_area_ids, list)
                or any(not isinstance(v, str) or not v for v in hit_area_ids)):
            raise HerPayloadError(f"{where}.hit_area_ids must be a list of non-empty strings "
                                  f"(model3 HitAreas[].Id only — never Name)")

    priority = zone.get("priority")
    if "priority" in zone and (isinstance(priority, bool) or not isinstance(priority, int)):
        raise HerPayloadError(f"{where}.priority must be an integer (lower wins), got {priority!r}")

    reactions = zone.get("reactions")
    if not isinstance(reactions, list) or not reactions:
        raise HerPayloadError(f"{where}.reactions must be a non-empty list "
                              f"(a zone without reactions is a dead field)")
    for j, reaction in enumerate(reactions):
        if not isinstance(reaction, dict):
            raise HerPayloadError(f"{where}.reactions[{j}] must be a mapping")
        kind = reaction.get("kind")
        if kind not in TOUCH_CUE_KINDS:
            raise HerPayloadError(f"{where}.reactions[{j}].kind must be one of "
                                  f"{sorted(TOUCH_CUE_KINDS)}, got {kind!r}")
        weight = reaction.get("weight", 1)
        if isinstance(weight, bool) or not isinstance(weight, int) or weight <= 0:
            raise HerPayloadError(f"{where}.reactions[{j}].weight must be a positive integer")
        if kind in ("cycle", "variant") and not reaction.get("slot"):
            raise HerPayloadError(f"{where}.reactions[{j}].{kind} needs a slot")
        if kind == "variant" and not reaction.get("token"):
            raise HerPayloadError(f"{where}.reactions[{j}].variant needs a token "
                                  f"(reactions reference declared assets, never invent them)")
        if kind == "motion" and not (reaction.get("motion_id") or reaction.get("motionId")):
            raise HerPayloadError(f"{where}.reactions[{j}].motion needs motion_id")
    return zone


def _rects_overlap(a: list[float], b: list[float]) -> bool:
    """严格相交：贴边（max == 对侧 min）不算重叠——半开区间让接缝不被双算（端侧同判据）。"""
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _validate_touch_zones(zones: list[Any]) -> None:
    """touch_zones 全体校验：id 唯一 + 重叠必须有显式 priority（§3 1b ii）。

    「全场每一家都是未声明的第一个赢」——我们不重演：任何一对区几何相交，
    这两区都必须声明 priority（小的赢、同值按声明序）；不重叠时 priority 不是义务。
    """
    seen: dict[str, int] = {}
    for i, zone in enumerate(zones):
        zone_id = str(zone["id"])
        if zone_id in seen:
            # 语义 id 是仲裁的 key，重复 id 会让两处声明塌成一个（端侧同判）。
            raise HerPayloadError(f"touch_zones[{i}]({zone_id}): 重复 id——语义 id 是防抖与"
                                  f"仲裁的 key，必须唯一（首次出现在 touch_zones[{seen[zone_id]}]）")
        seen[zone_id] = i

    def explicit(zone: dict[str, Any]) -> bool:
        return "priority" in zone

    for i, a in enumerate(zones):
        for j in range(i + 1, len(zones)):
            b = zones[j]
            overlapping = any(_rects_overlap(ra, rb)
                              for ra in a["rects"] for rb in b["rects"])
            if overlapping and not (explicit(a) and explicit(b)):
                raise HerPayloadError(
                    f"touch_zones[{i}]({a['id']}) overlaps touch_zones[{j}]({b['id']}) "
                    f"without an explicit priority on both — 重叠必须有显式优先序"
                    f"（小的赢，同值按声明序）")


def _validate_rights(rights: Any) -> dict[str, Any]:
    """rights 的形状校验（§3 1d）。draft 登记可以不带给；带了必须四键齐、类型对。"""
    if not isinstance(rights, dict):
        raise HerPayloadError("rights must be a mapping "
                              "{license_id, provenance_url, commercial_use, scope_note}")
    missing = RIGHTS_KEYS - set(rights)
    if missing:
        raise HerPayloadError(f"rights missing keys: {sorted(missing)}")
    for key in ("license_id", "provenance_url", "scope_note"):
        value = rights.get(key)
        if not isinstance(value, str) or not value.strip():
            raise HerPayloadError(f"rights.{key} must be a non-empty string")
    if not isinstance(rights.get("commercial_use"), bool):
        raise HerPayloadError("rights.commercial_use must be a boolean")
    return dict(rights)


def validate_payload(payload: Any) -> dict[str, Any]:
    """写入口的结构校验。

    两条字段级契约在这里收口（persona/her 分层 §3 2026-11-30 定稿）：
    touch_zones 的区形状与优先序（1b）、rights 的四键（1d）。
    其余细节（effects/stickers 目录项）仍归端上契约，这里只挡半截写入。
    """
    if not isinstance(payload, dict):
        raise HerPayloadError("her payload must be a mapping")
    ref = payload.get("model_ref")
    if ref is not None and not isinstance(ref, dict):
        raise HerPayloadError("model_ref must be a mapping")
    for key in ("effects", "stickers", "touch_zones"):
        value = payload.get(key)
        if value is not None and not isinstance(value, list):
            raise HerPayloadError(f"{key} must be a list")

    zones = payload.get("touch_zones")
    if zones:
        zones = [_validate_zone(z, i) for i, z in enumerate(zones)]
        _validate_touch_zones(zones)
        payload["touch_zones"] = zones

    if payload.get("rights") is not None:
        payload["rights"] = _validate_rights(payload["rights"])
    return payload


def publish_gates(payload: dict[str, Any], her_id: str, renderer: str) -> None:
    """status=published 的额外闸（§3 1d + renderer 白名单）。draft 登记宽、上架严。

    「hash 只证明完整性，不证明有权分发」：
    - 缺 rights 字段 = 不能 publish；
    - commercial_use=false 的包不得进入生产 seed（published 即生产可见）。
    renderer 白名单（2026-11-30 协调会话约束，实机取证——判据在 renderer 列本身，
    不解析 her_id：her_id 是标识符，不是可反解的安全边界）：
    - published 行会经 /v1/hers 到端上，而 release 的 resolveCallStage
      （HerEngineChoice.kt:18-19）把服务端 renderer 直接映射舞台引擎**没有闸**——
      renderer=vrm/spine 的包一旦上架，release 通话页就按 WebView 渲染形象
      （事故面 + spine-webgl 专有运行时许可风险）。draft/lab 构建不受限。
    违反直接抛，不静默降级。
    """
    if renderer.strip().lower() not in PUBLISHABLE_RENDERERS:
        raise HerPayloadError(
            f"{her_id}: renderer {renderer!r} 不在可发布白名单 "
            f"{sorted(PUBLISHABLE_RENDERERS)}——端上引擎映射无闸，"
            f"vrm/spine/talkinghead 等不得 publish（取证见 renderer_policy 模块）")
    rights = payload.get("rights")
    if not isinstance(rights, dict) or not rights:
        raise HerPayloadError(
            f"{her_id}: cannot publish without rights (§3 1d: 缺字段=不能 publish——"
            f"license_id/provenance_url/commercial_use/scope_note 四键缺一不可)")
    if rights.get("commercial_use") is not True:
        raise HerPayloadError(
            f"{her_id}: rights.commercial_use=false 的包不得进入生产 seed（§3 1d）")


@dataclass(frozen=True, slots=True)
class HerPackRecord:
    her_id: str
    renderer: str
    pack_version: int
    payload: dict[str, Any]
    status: str
    source: str

    @property
    def name(self) -> str:
        return str(self.payload.get("name") or self.her_id)

    @property
    def tagline(self) -> str:
        return str(self.payload.get("tagline") or "")

    @property
    def model_ref(self) -> dict[str, Any]:
        ref = self.payload.get("model_ref")
        return dict(ref) if isinstance(ref, dict) else {}

    @property
    def voice_ref(self) -> dict[str, str] | None:
        """对外只给 provider 与 voice_id（口径同 characters.public_voice_ref）：
        params 是账号侧调参，不公开。"""
        ref = self.payload.get("voice_ref")
        if not isinstance(ref, dict):
            return None
        voice_id = str(ref.get("voice_id") or "").strip()
        if not voice_id:
            return None
        return {"provider": str(ref.get("provider") or "volcengine").strip(), "voice_id": voice_id}

    @property
    def thumbnail(self) -> str:
        return str(self.payload.get("thumbnail") or "")

    @property
    def effects(self) -> list[Any]:
        value = self.payload.get("effects")
        return list(value) if isinstance(value, list) else []

    @property
    def stickers(self) -> list[Any]:
        value = self.payload.get("stickers")
        return list(value) if isinstance(value, list) else []

    @property
    def rights(self) -> dict[str, Any] | None:
        """分发权利（§3 1d）。写入口已保证形状（validate_payload），读路径宽出：
        库内旧行没有这个键时给 None——「这个包为什么不能上架」在详情里看得见。"""
        value = self.payload.get("rights")
        return dict(value) if isinstance(value, dict) and value else None


@dataclass(frozen=True, slots=True)
class HerBinding:
    role_id: str
    her_id: str
    is_default: bool


class SqlHerPackStore:
    """ca_her_pack / ca_character_her 的 SQL 实现。单语句读走 autocommit（同 packs.py）。"""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine
        self._auto_engine = None

    @property
    def _auto(self):
        if self._auto_engine is None:
            self._auto_engine = self._engine.execution_options(isolation_level="AUTOCOMMIT")
        return self._auto_engine

    async def load(self, her_id: str) -> HerPackRecord | None:
        async with self._auto.connect() as conn:
            row = (await conn.execute(select(her_pack).where(her_pack.c.her_id == her_id))
                   ).mappings().first()
        return _record(row) if row is not None else None

    async def list_records(self, *, status: str | None = None) -> list[HerPackRecord]:
        """按 her_id 排序（列表页会缓存，顺序必须稳定）。

        坏行跳过：一张半截 payload 不该把整个 her 列表页挡掉（与 packs 同一口径）。
        """
        stmt = select(her_pack).order_by(her_pack.c.her_id)
        if status:
            stmt = stmt.where(her_pack.c.status == status)
        async with self._auto.connect() as conn:
            rows = (await conn.execute(stmt)).mappings().all()
        return [rec for row in rows if (rec := _record(row)) is not None]

    async def upsert(self, *, her_id: str, renderer: str, payload: dict[str, Any],
                     status: str, source: str) -> HerPackRecord:
        """写入一个 her 包；内容变了 pack_version +1，没变不写。

        播种会反复跑（部署、Hermes 产线重发），幂等是前提：否则每次部署都凭空顶
        版本号，对账时看不出「这个包真改过」。payload 结构不合法当场拒绝——
        写入口严进，读路径才宽出。status 变算内容变（上线/撤回要对账得到）。
        """
        validate_payload(payload)
        validate_her_id(her_id)
        if status not in HER_STATUSES:
            raise ValueError(f"unknown her status: {status}")
        if status == "published":
            # 上架闸（§3 1d + renderer 白名单）：rights 缺席 / commercial_use=false /
            # renderer 不在白名单都进不了生产。放在 upsert 而不是只放在 CLI——
            # 卡播种、产线、手改库共用这一个写入口。
            publish_gates(payload, her_id, renderer)
        now = datetime.now(UTC)
        async with self._engine.begin() as conn:
            row = (await conn.execute(select(her_pack).where(her_pack.c.her_id == her_id))
                   ).mappings().first()
            if row is None:
                await conn.execute(insert(her_pack).values(
                    her_id=her_id, renderer=renderer, payload=payload, status=status,
                    source=source, pack_version=1, created_at=now, updated_at=now))
                version = 1
            else:
                unchanged = (dict(row["payload"] or {}) == payload
                             and (row["renderer"] or "") == renderer
                             and (row["status"] or "") == status)
                version = row["pack_version"]
                if not unchanged:
                    version += 1
                    await conn.execute(update(her_pack)
                                       .where(her_pack.c.her_id == her_id)
                                       .values(renderer=renderer, payload=payload, status=status,
                                               source=source, pack_version=version, updated_at=now))
        return HerPackRecord(her_id=her_id, renderer=renderer, pack_version=version,
                             payload=payload, status=status, source=source)

    # ---- 绑定 ----------------------------------------------------------------

    async def bind(self, *, role_id: str, her_id: str, is_default: bool = True) -> None:
        """绑定角色与 her。重复绑定同一对不写；改 is_default 才写。

        her_id 走同一道词表闸（§3 1a）：绑定表里的脏 id 会被端上当成合法标识符用，
        校验只在 pack 写入口是不够的——bind 是第二条写入口。
        """
        validate_her_id(her_id)
        now = datetime.now(UTC)
        async with self._engine.begin() as conn:
            row = (await conn.execute(select(character_her)
                                      .where(character_her.c.role_id == role_id,
                                             character_her.c.her_id == her_id))
                   ).mappings().first()
            if row is None:
                await conn.execute(insert(character_her).values(
                    role_id=role_id, her_id=her_id, is_default=is_default,
                    created_at=now, updated_at=now))
            elif bool(row["is_default"]) != is_default:
                await conn.execute(update(character_her)
                                   .where(character_her.c.role_id == role_id,
                                          character_her.c.her_id == her_id)
                                   .values(is_default=is_default, updated_at=now))

    async def default_her_id(self, role_id: str) -> str | None:
        """该角色的默认 her。多条默认（脏数据）取 her_id 最小的一条，保证稳定。"""
        async with self._auto.connect() as conn:
            row = (await conn.execute(select(character_her.c.her_id)
                                      .where(character_her.c.role_id == role_id,
                                             character_her.c.is_default == True)  # noqa: E712
                                      .order_by(character_her.c.her_id))
                   ).first()
        return row[0] if row else None

    async def role_for_her(self, her_id: str) -> str | None:
        """绑定到该 her 的角色（persona 半）。多条取 role_id 最小，保证稳定。

        详情接口用它 join 角色卡给出「她是谁」；her 可以没绑定（纯注册未上架），
        那时 persona 是 null，不是 404。
        """
        async with self._auto.connect() as conn:
            row = (await conn.execute(select(character_her.c.role_id)
                                      .where(character_her.c.her_id == her_id)
                                      .order_by(character_her.c.role_id))
                   ).first()
        return row[0] if row else None

    async def bindings(self, role_id: str) -> list[HerBinding]:
        async with self._auto.connect() as conn:
            rows = (await conn.execute(select(character_her)
                                       .where(character_her.c.role_id == role_id)
                                       .order_by(character_her.c.her_id))
                    ).mappings().all()
        return [HerBinding(role_id=r["role_id"], her_id=r["her_id"],
                           is_default=bool(r["is_default"])) for r in rows]


def _record(row) -> HerPackRecord | None:
    payload = row["payload"]
    if not isinstance(payload, dict):
        return None
    return HerPackRecord(her_id=row["her_id"], renderer=row["renderer"] or "",
                         pack_version=row["pack_version"], payload=payload,
                         status=row["status"] or "draft", source=row["source"] or "")


async def seed_from_cards(store: SqlHerPackStore, cards: dict[str, Any]) -> tuple[list[str], list[str]]:
    """把角色链里的 ``model_ref`` 转成 her 包 + 默认绑定。返回 (播种的绑定, 跳过的角色)。

    第一刀的桥：现有角色（linche、sudai…）的呈现信息一直住在卡里的映射形
    ``model_ref``（renderer+asset），这里把它注册成独立呈现实体：
    her_id = ``<renderer>-<asset>``（asset 缺失用 role_id）。此后「换形象不换人格」
    只改绑定，不动卡。字符串 model_ref（历史形态 "default-chat"）不是呈现声明，
    与 ``renderer_of`` 同一口径跳过。幂等规则由 ``upsert``/``bind`` 保证。

    卡播种直接写 published（现网现状），所以卡必须带 ``rights``（§3 1d）——缺了
    当场抛 HerPayloadError，不静默把无权分发的包装进生产 seed。
    """
    seeded: list[str] = []
    skipped: list[str] = []
    for role_id, card in sorted(cards.items()):
        ref = getattr(card, "model_ref", None)
        renderer = ""
        if isinstance(ref, dict):
            renderer = str(ref.get("renderer") or "").strip()
        asset = str(ref.get("asset") or "").strip() if isinstance(ref, dict) else ""
        if not renderer and not asset:
            skipped.append(role_id)
            continue
        her_id = f"{renderer}-{asset or role_id}"
        payload: dict[str, Any] = {
            "name": getattr(card, "name", "") or her_id,
            "tagline": getattr(card, "tagline", "") or "",
            "model_ref": dict(ref),
        }
        card_voice = getattr(card, "voice_ref", None)
        if isinstance(card_voice, dict) and card_voice.get("voice_id"):
            payload["voice_ref"] = dict(card_voice)
        card_rights = getattr(card, "rights", None)
        if isinstance(card_rights, dict) and card_rights:
            payload["rights"] = dict(card_rights)
        # 播种不顶掉在册呈现（2026-11-30 角色×形象卡这一刀暴露的顺序坑）：
        # seed_her_packs 与 publish_her_pack / seed_her_presentations 写同一张表。
        # 行已存在时整替换 payload 会把 effects/stickers/touch_zones/rights/object_key
        # 抹回裸卡形态，还白顶一次 pack_version（对账上看起来像内容改过）。
        # 规则：字节与呈现字段以库里为准；卡只对 voice_ref 权威（改卡音色的正常传播），
        # name/tagline/rights 只在建行时取自卡（呈现层可以给得更细，不再被卡覆盖）。
        existing = await store.load(her_id)
        if existing is not None:
            merged = dict(existing.payload)
            if "voice_ref" in payload:
                merged["voice_ref"] = payload["voice_ref"]
            payload = merged
        await store.upsert(her_id=her_id, renderer=renderer, payload=payload,
                           status="published", source="card")
        await store.bind(role_id=role_id, her_id=her_id, is_default=True)
        seeded.append(f"{role_id}->{her_id}")
    return seeded, skipped
