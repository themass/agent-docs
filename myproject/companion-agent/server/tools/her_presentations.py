"""角色 × her 呈现目录（「她长什么样」每张卡的 FX/贴纸/触摸区声明）。

为什么单独一层：端上「她长什么样」列表按 ``<renderer>-<role>-vN`` 命名桥反推角色
（``HerEngineChoice.roleKeyFromHerId``，Android weifu-refactor 线），且卡上的
「N 个特效 · M 张贴纸」直接来自 ``payload.effects[]/stickers[]`` 的长度。所以
**计数正确 = 声明里的每个 id 端上都能解析**；写一个端上没有的 id，数字就是假的。

这一层把三件事钉成代码（盘点取证见 docs/her-character-roster-20261130.md）：

1. **命名桥**：``her_id`` 必须是 ``<renderer>-<role_id>-v<k>``，且 ``renderer`` 列
   与前缀一致——不一致端上直接静默丢弃（客户端用报告字段拼前缀，不解析 id）。
2. **词表**：``effects[].id`` ⊆ 端上舞台特效白名单（``StageEffect.FxAssets``，现 24 条），
   ``stickers[].id`` ⊆ 端上真有的贴纸（``CameraFxOverlayPolicy.StickerAssetIds``，现 6 条
   + 复用的 ``fx_pat_head``）。白名单外的 id 一律拒绝写入，不是「先写着以后接」。
3. **rights**（2026-11-30 裁决 1d）：``hash`` 只证明完整性不证明有权分发，所以
   ``rights`` 必填，缺字段就不能上架。

**renderer 适用性（诚实记账，别把计数写成装饰）**：端上只有走 ``DigitalHumanLabHost``
的舞台（live2d 等）挂了 Lottie 特效层；``simple``（纸偶）走 ``LayeredAvatar``，
**没有特效渲染路径**（``CompanionRoute.kt:841-851``）。所以 simple 包声明 0 特效
不是偷懒，是唯一不说谎的写法；特效只声明在 live2d 包上。

数据本身不含二进制：包体字节由 ``tools/publish_her_pack.py`` 从资产目录构建，
hash 在那里现算（确定性 zip）。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

#: 端上舞台特效白名单（Android ``StageEffect.FxAssets``，2026-11-30 对账于
#: weifu-refactor tip 85d2c2bc：白名单与 assets/fx/ 下的 JSON 1:1，无孤儿）。
CLIENT_FX_WHITELIST = frozenset({
    "fx_blush", "fx_bubbles", "fx_cat_ears", "fx_coins", "fx_connected",
    "fx_fireflies", "fx_fireworks", "fx_give_flowers", "fx_halo", "fx_heart_rain",
    "fx_lightning", "fx_pat_head", "fx_rain", "fx_rainbow", "fx_shooting_stars",
    "fx_snow", "fx_sparkle", "fx_spotlight", "fx_star_eyes", "fx_sunlight",
    "fx_swipe", "fx_thunder", "fx_wave", "fx_wind",
})

#: 端上真存在的贴纸（``StickerAssetIds.ALLOWED`` 去掉 ``fx_pat_head``——那个 id 在
#: 相机线复用为舞台特效名，her 目录里不重复计）。
CLIENT_STICKER_IDS = frozenset({
    "sticker_cat_ears", "sticker_crown", "sticker_flower_wreath",
    "sticker_hand_heart", "sticker_mustache", "sticker_sunglasses",
})

#: 触摸区语义词表（裁决 1b：稳定、小集合、可枚举；端上 ``AvatarRegion`` /
#: ``TouchZoneRouter.builtIn`` / ``builtInSlotFor`` 认的就是这四个）。
CLIENT_TOUCH_ZONE_IDS = frozenset({"head", "hand", "body", "foot"})

#: 命名桥：端上按 ``renderer`` 报告字段拼前缀，再要求余下部分匹配 ``(.+)-v\d+``。
_HER_ID = re.compile(r"(?P<renderer>[a-z][a-z0-9_-]{0,31})-(?P<role>[a-z][a-z0-9_-]{0,31})-v(?P<variant>\d+)")

#: 占位资产的公开出处：名册文档（每张卡的 scope_note 也写在里面）。
ROSTER_DOC = ("https://github.com/themass/agent-docs/blob/main/"
              "myproject/companion-agent/docs/her-character-roster-20261130.md")

#: 可发布级许可证（与 tools/her_registry.py 同一硬闸口径）。
PUBLISHABLE_LICENSES = frozenset({"own", "cc0-1.0"})

#: 可发布 renderer 白名单——单源在 ``tools/her_registry.PUBLISHABLE_RENDERERS``
#: （publish 链与名册共用同一判据；约束来历与取证注释也在那里：端上 release 的
#: HerEngineChoice.resolveCallStage 把服务端 renderer 直接映射舞台引擎没有闸，
#: vrm/spine 会让 release 通话页走 WebView——事故面 + spine-webgl 许可风险）。
from tools.her_registry import PUBLISHABLE_RENDERERS  # noqa: E402  （纯数据层，无副作用）

#: 端上 fx 面板的中文名（对账 StageFxOptions 的 label；只用于目录可读性）。
FX_NAMES = {
    "fx_spotlight": "追光", "fx_sparkle": "星光点点", "fx_sunlight": "日光",
    "fx_wave": "海浪", "fx_halo": "光环", "fx_fireflies": "流萤",
    "fx_rain": "细雨", "fx_shooting_stars": "流星", "fx_fireworks": "烟花",
    "fx_coins": "金币雨", "fx_star_eyes": "星星眼", "fx_bubbles": "泡泡",
    "fx_give_flowers": "献花", "fx_heart_rain": "心雨", "fx_snow": "落雪",
}
STICKER_NAMES = {
    "sticker_crown": "小王冠", "sticker_hand_heart": "比心",
    "sticker_flower_wreath": "花环", "sticker_cat_ears": "猫耳",
    "sticker_sunglasses": "墨镜", "sticker_mustache": "小胡子",
}


class PresentationError(ValueError):
    """呈现声明不合法（写入口拒绝；宁可少发布，不发布端上解析不了的东西）。"""


@dataclass(frozen=True, slots=True)
class Decoration:
    """一个特效/贴纸目录项。

    ``anchor`` 按裁决 1c 收成封闭二选一：``{"type": "screen", "x", "y}``（固定视口坐标，
    现有自制 fx 就是这个形态）或 ``{"type": "mesh", "art_mesh_id", "weights": [w1,w2,w3]}``
    （贴在会动的部件上；坐标系约定未自查前不得写这一支——见裁决 1c 的诚实限制）。
    """

    id: str
    name: str
    x: float
    y: float

    def to_json(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name,
                "anchor": {"type": "screen", "x": self.x, "y": self.y}}


@dataclass(frozen=True, slots=True)
class TouchZone:
    """语义触摸区（裁决 1b）：语义词给路由与防抖，几何只给命中，重叠必须有优先序。

    ``reactions`` 走服务端 1b 写入口的封闭词表 ``{cycle, variant, motion}``
    （``service/roles/hers.TOUCH_CUE_KINDS``，未知 kind 当场拒）；``motion`` 只准
    引用包里**真实存在**的 motion group——声明引用不存在的资产就是空头支票。
    """

    id: str
    label: str
    priority: int
    rects: tuple[tuple[float, float, float, float], ...]
    reactions: tuple[dict[str, Any], ...] = ()

    def to_json(self) -> dict[str, Any]:
        return {"id": self.id, "label": self.label, "priority": self.priority,
                "rects": [list(r) for r in self.rects],
                "reactions": [dict(r) for r in self.reactions]}


@dataclass(frozen=True, slots=True)
class HerPresentation:
    """一行 ``ca_her_pack`` 的呈现声明（不含 model_ref/hash——那由构建产物决定）。"""

    role_id: str
    her_id: str
    renderer: str
    name: str
    tagline: str
    #: 是否作为该角色的默认呈现（``ca_character_her.is_default``）。
    is_default: bool = False
    effects: tuple[Decoration, ...] = ()
    stickers: tuple[Decoration, ...] = ()
    touch_zones: tuple[TouchZone, ...] = field(default=())
    #: 裁决 1d：权利台账必填。写入口（service/roles/hers._validate_rights）要求
    #: ``provenance_url`` 非空——占位美术的出处就指向本名册文档（字节来源写在里面）。
    license_id: str = "own"
    provenance_url: str = ROSTER_DOC
    commercial_use: bool = True
    scope_note: str = ""


#: 内置触摸分区（与端上 ``TouchZoneRouter.builtIn`` 同一套语义词与优先序：小的赢）。
#: **只挂到走 LabHost 的 renderer**：motion 反引用 live2d 包真实存在的 motion group
#: （layout.model3.json 实测 Blink/Idle/Nod/Shake/Talk）。simple（纸偶）没有 motion
#: 资产也没有内置 per-zone slot 词表可对——给它声明 motion 就是假装会响，所以 simple
#: 的 touch_zones 为空（1b 写入口对空 zones 不设 reactions 义务，见 validate_payload）。
#: cycle 需要 slot、variant 需要 slot+token：端上出词表之前同样不声明。
_DEFAULT_ZONES = (
    TouchZone("hand", "手", 0, ((0.10, 0.30, 0.30, 0.62), (0.70, 0.30, 0.90, 0.62)),
              reactions=({"kind": "motion", "motion_id": "Shake", "weight": 1},)),
    TouchZone("body", "身体", 1, ((0.30, 0.36, 0.70, 0.80),),
              reactions=({"kind": "motion", "motion_id": "Idle", "weight": 2},
                         {"kind": "motion", "motion_id": "Talk", "weight": 1})),
    TouchZone("head", "头", 2, ((0.34, 0.04, 0.66, 0.34),),
              reactions=({"kind": "motion", "motion_id": "Nod", "weight": 1},
                         {"kind": "motion", "motion_id": "Blink", "weight": 1})),
    TouchZone("foot", "脚", 3, ((0.32, 0.80, 0.68, 0.98),),
              reactions=({"kind": "motion", "motion_id": "Shake", "weight": 1},)),
)


def _entry(role_id: str, renderer: str, variant: int, name: str, tagline: str,
           *, is_default: bool, effects: tuple[Decoration, ...] = (),
           stickers: tuple[Decoration, ...] = (), scope_note: str,
           provenance_url: str = ROSTER_DOC) -> HerPresentation:
    # simple 不带 _DEFAULT_ZONES：那套 reactions 引用的是 live2d 包里的 motion
    # group（Shake/Idle/…），纸偶包里根本没有——声明了就是假装会响。simple 的
    # 触摸区等端上 wardrobe/mapper 落地再登记（空 zones 是 1b 允许的诚实形态）。
    zones = () if renderer == "simple" else _DEFAULT_ZONES
    return HerPresentation(
        role_id=role_id, her_id=f"{renderer}-{role_id}-v{variant}", renderer=renderer,
        name=name, tagline=tagline, is_default=is_default, effects=effects,
        stickers=stickers, touch_zones=zones, provenance_url=provenance_url,
        scope_note=scope_note)


#: 「她长什么样」的在册内容（每角色 ≥2 张：纸偶日常 + live2d 动态）。
#:
#: 形象字节现状（取证见 docs/her-character-roster-20261130.md §2）：
#: - ``simple`` 包 = 随 APK 内置的自产分层纸偶（``demo-avatar-v1``，42KB，own）。
#:   四个角色暂时共用同一套纸偶骨架，差异在 FX/贴纸目录与文案——**这是占位美术**，
#:   每张卡的 ``scope_note`` 里写明，不假装是四个不同的角色形象。
#: - ``live2d`` 包 = 自家 PSD 经 psd2live 编译的机器人（``original-robot-blindtest``，
#:   own），同样按角色共用，换色/换饰归美术下一刀。
PRESENTATIONS: tuple[HerPresentation, ...] = (
    # 林澈 — 成长教练
    _entry("linche", "simple", 1, "林澈 · 日常", "纸偶立绘，日常那身衣服", is_default=True,
           scope_note="占位形象：随包分层纸偶骨架（demo-avatar-v1，自产美术），"
                      "尚未出林澈专属立绘。"),
    _entry("linche", "live2d", 1, "林澈 · 动态", "会动的动态形象，说话有动作", is_default=False,
           effects=(Decoration("fx_spotlight", FX_NAMES["fx_spotlight"], 0.50, 0.12),
                    Decoration("fx_sparkle", FX_NAMES["fx_sparkle"], 0.74, 0.30),
                    Decoration("fx_sunlight", FX_NAMES["fx_sunlight"], 0.22, 0.16)),
           stickers=(Decoration("sticker_crown", STICKER_NAMES["sticker_crown"], 0.50, 0.10),
                     Decoration("sticker_hand_heart", STICKER_NAMES["sticker_hand_heart"],
                                0.80, 0.58)),
           scope_note="占位形象：自家 PSD 经 psd2live 编译的动态骨架（original-robot），"
                      "换装/换色按角色出专属形象归美术下一刀。"),

    # 苏黛 — 组织心理学家
    _entry("sudai", "simple", 1, "苏黛 · 日常", "纸偶立绘，日常那身衣服", is_default=True,
           scope_note="占位形象：随包分层纸偶骨架（demo-avatar-v1，自产美术），"
                      "尚未出苏黛专属立绘。"),
    _entry("sudai", "live2d", 1, "苏黛 · 动态", "会动的动态形象，说话有动作", is_default=False,
           effects=(Decoration("fx_wave", FX_NAMES["fx_wave"], 0.50, 0.80),
                    Decoration("fx_fireflies", FX_NAMES["fx_fireflies"], 0.28, 0.26),
                    Decoration("fx_halo", FX_NAMES["fx_halo"], 0.50, 0.10)),
           stickers=(Decoration("sticker_flower_wreath", STICKER_NAMES["sticker_flower_wreath"],
                                0.50, 0.08),
                     Decoration("sticker_cat_ears", STICKER_NAMES["sticker_cat_ears"],
                                0.50, 0.10)),
           scope_note="占位形象：自家 PSD 经 psd2live 编译的动态骨架（original-robot），"
                      "换装/换色按角色出专属形象归美术下一刀。"),

    # 沈知微 — 情绪陪伴
    _entry("shenzhiwei", "simple", 1, "沈知微 · 日常", "纸偶立绘，日常那身衣服", is_default=True,
           scope_note="占位形象：随包分层纸偶骨架（demo-avatar-v1，自产美术），"
                      "尚未出沈知微专属立绘。"),
    _entry("shenzhiwei", "live2d", 1, "沈知微 · 动态", "会动的动态形象，说话有动作", is_default=False,
           effects=(Decoration("fx_rain", FX_NAMES["fx_rain"], 0.50, 0.14),
                    Decoration("fx_halo", FX_NAMES["fx_halo"], 0.50, 0.10),
                    Decoration("fx_shooting_stars", FX_NAMES["fx_shooting_stars"],
                               0.76, 0.22)),
           stickers=(Decoration("sticker_hand_heart", STICKER_NAMES["sticker_hand_heart"],
                                0.78, 0.58),
                     Decoration("sticker_flower_wreath",
                                STICKER_NAMES["sticker_flower_wreath"], 0.50, 0.08)),
           scope_note="占位形象：自家 PSD 经 psd2live 编译的动态骨架（original-robot），"
                      "换装/换色按角色出专属形象归美术下一刀。"),

    # 陶陶 — 一起玩的人
    _entry("taotao", "simple", 1, "陶陶 · 日常", "纸偶立绘，日常那身衣服", is_default=True,
           scope_note="占位形象：随包分层纸偶骨架（demo-avatar-v1，自产美术），"
                      "尚未出陶陶专属立绘。"),
    _entry("taotao", "live2d", 1, "陶陶 · 动态", "会动的动态形象，说话有动作", is_default=False,
           effects=(Decoration("fx_fireworks", FX_NAMES["fx_fireworks"], 0.50, 0.12),
                    Decoration("fx_coins", FX_NAMES["fx_coins"], 0.72, 0.44),
                    Decoration("fx_star_eyes", FX_NAMES["fx_star_eyes"], 0.50, 0.18),
                    Decoration("fx_bubbles", FX_NAMES["fx_bubbles"], 0.24, 0.62)),
           stickers=(Decoration("sticker_cat_ears", STICKER_NAMES["sticker_cat_ears"],
                                0.50, 0.10),
                     Decoration("sticker_sunglasses", STICKER_NAMES["sticker_sunglasses"],
                                0.50, 0.20),
                     Decoration("sticker_mustache", STICKER_NAMES["sticker_mustache"],
                                0.50, 0.30)),
           scope_note="占位形象：自家 PSD 经 psd2live 编译的动态骨架（original-robot），"
                      "换装/换色按角色出专属形象归美术下一刀。"),
)


def validate_presentation(p: HerPresentation) -> None:
    """逐条对账端上真能解析什么。任何一条不过就拒绝写入（写入口严进）。"""
    match = _HER_ID.fullmatch(p.her_id)
    if match is None:
        raise PresentationError(f"her_id {p.her_id!r} 不符合命名桥 <renderer>-<role>-v<k>")
    if p.renderer not in PUBLISHABLE_RENDERERS:
        raise PresentationError(f"renderer {p.renderer!r} 不在可发布白名单 "
                                f"{sorted(PUBLISHABLE_RENDERERS)}（端上 resolveCallStage 无闸，"
                                f"vrm/spine 会让 release 通话页走 WebView——见常量注释）")
    if match["role"] != p.role_id:
        raise PresentationError(f"her_id {p.her_id!r} 里的角色段 != role_id {p.role_id!r}（"
                                f"端上按 her_id 反推角色，漂一次列表就少一张卡）")
    if match["renderer"] != p.renderer:
        raise PresentationError(f"renderer 列 {p.renderer!r} != her_id 前缀 "
                                f"{match['renderer']!r}（端上用报告字段拼前缀，不一致直接丢卡）")

    seen_fx = set()
    for item in p.effects:
        if item.id not in CLIENT_FX_WHITELIST:
            raise PresentationError(f"特效 {item.id!r} 不在端上舞台特效白名单里——"
                                    f"卡上的计数会是假的")
        if item.id in seen_fx:
            raise PresentationError(f"特效 {item.id!r} 重复声明")
        seen_fx.add(item.id)

    for item in p.stickers:
        if item.id not in CLIENT_STICKER_IDS:
            raise PresentationError(f"贴纸 {item.id!r} 不在端上在册贴纸里")

    # 诚实闸：simple（纸偶）没有 Lottie 特效层（CompanionRoute 841-851），也没有可
    # 引用的 motion 资产或内置 per-zone slot 词表——FX/贴纸/触摸区都是空头支票。
    # simple 的 touch_zones 必须为空（1b 对空 zones 不设 reactions 义务，这是唯一
    # 不说谎的形态）；等端上 wardrobe/mapper 出词表再登记。2026-11-30 生产事故链
    # 里我们曾给 simple 行写过旧契约 zones——那正是 §4.2 撞校验的根源。
    if p.renderer == "simple" and (p.effects or p.stickers or p.touch_zones):
        raise PresentationError(f"{p.her_id}: simple 舞台没有特效/motion 路径，"
                                f"FX/贴纸/触摸区只能声明在走 LabHost 的 renderer 上")

    zone_ids = set()
    priorities = set()
    for zone in p.touch_zones:
        if zone.id not in CLIENT_TOUCH_ZONE_IDS:
            raise PresentationError(f"触摸区 {zone.id!r} 不在端上语义词表 "
                                    f"{sorted(CLIENT_TOUCH_ZONE_IDS)} 里")
        if zone.id in zone_ids or zone.priority in priorities:
            raise PresentationError(f"触摸区 {zone.id!r}/{zone.priority} 重复（重叠必须有优先序）")
        zone_ids.add(zone.id)
        priorities.add(zone.priority)
        for rect in zone.rects:
            if len(rect) != 4 or not (0.0 <= rect[0] < rect[2] <= 1.0) \
                    or not (0.0 <= rect[1] < rect[3] <= 1.0):
                raise PresentationError(f"触摸区 {zone.id!r} 的 rect 不合法：{rect}")
        # 1b 写入口要求每区非空 reactions（无反应的区是死字段）；这里提前同判，
        # 报错带目录语义而不是 store 的 HerPayloadError。
        if not zone.reactions:
            raise PresentationError(f"触摸区 {zone.id!r} 没有 reactions——"
                                    f"1b 写入口会拒（无反应的区是死字段）")
        from companion.service.roles.hers import TOUCH_CUE_KINDS  # 词表单源，别抄第二份
        for cue in zone.reactions:
            kind = cue.get("kind")
            if kind not in TOUCH_CUE_KINDS:
                raise PresentationError(f"触摸区 {zone.id!r} 的反应 kind {kind!r} 不在 "
                                        f"{sorted(TOUCH_CUE_KINDS)} 里")
            if kind == "motion" and not str(cue.get("motion_id") or "").strip():
                raise PresentationError(f"触摸区 {zone.id!r} 的 motion 缺 motion_id"
                                        f"（只准引用包里真实存在的 motion group）")

    if p.license_id not in PUBLISHABLE_LICENSES:
        raise PresentationError(f"license {p.license_id!r} 过不了可发布硬闸")
    if not p.scope_note.strip():
        raise PresentationError(f"{p.her_id}: rights.scope_note 不能为空（台账必须写清字节从哪来）")


def presentation_payload(p: HerPresentation) -> dict[str, Any]:
    """``ca_her_pack.payload`` 的呈现半（model_ref/hash 由构建工具补，不在这里）。"""
    return {
        "name": p.name,
        "tagline": p.tagline,
        "effects": [e.to_json() for e in p.effects],
        "stickers": [s.to_json() for s in p.stickers],
        "touch_zones": [z.to_json() for z in p.touch_zones],
        "rights": {"license_id": p.license_id, "provenance_url": p.provenance_url,
                   "commercial_use": p.commercial_use, "scope_note": p.scope_note},
    }


def roster_problems(presentations: tuple[HerPresentation, ...] = PRESENTATIONS) -> list[str]:
    """目录层面的完整性：每角色 ≥2 张、恰好一个默认、her_id 不撞车。"""
    problems: list[str] = []
    by_role: dict[str, list[HerPresentation]] = {}
    seen_ids: set[str] = set()
    for p in presentations:
        if p.her_id in seen_ids:
            problems.append(f"her_id 重复：{p.her_id}")
        seen_ids.add(p.her_id)
        by_role.setdefault(p.role_id, []).append(p)
    for role_id, rows in sorted(by_role.items()):
        if len(rows) < 2:
            problems.append(f"{role_id}: 只有 {len(rows)} 张形象卡（要求 ≥2）")
        defaults = [r for r in rows if r.is_default]
        if len(defaults) != 1:
            problems.append(f"{role_id}: 默认形象 {len(defaults)} 个（要求恰好 1）")
    return problems
