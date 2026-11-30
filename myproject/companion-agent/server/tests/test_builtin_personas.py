"""内置人格集合的一致性：卡目录 ↔ BUILTIN_PERSONA_IDS ↔ 每角色 ≥2 张已上架形象。

用户投诉的形态是「角色列表就一个人、形象列表不见了」。服务端当时的真实状态是
两张卡 + 两个 her 包，而端上「她长什么样」按 ``<renderer>-<role>-vN`` 命名桥
反推角色（Android ``HerEngineChoice.roleKeyFromHerId``）。所以「列表里有几个人、
每人几张形象」是**内容契约**，必须钉在 CI 里，不能靠部署日志肉眼看。

这里钉四件事：

1. ``agent/characters/`` 与 ``BUILTIN_PERSONA_IDS`` 一一对应（漏同步 = 撞名闸失效）。
2. 每个内置角色都有可用且**互不相同**的音色（生产火山账号只有少数 speaker 开通，
   共用一个声音 = 「她是谁」和「她长什么样」听起来是同一个人）。
3. ``tools/her_presentations.PRESENTATIONS``：每角色 ≥2 张、恰好一个默认、
   命名桥合法、fx/贴纸/触摸区 id 都在端上词表里（详见该模块的 docstring）。
4. 在册的每个角色都有角色卡（形象卡不能指向不存在的她）。
"""

from companion.bootstrap.platform import BUILTIN_PERSONA_IDS
from companion.paths import CHARACTERS_DIR
from tools.her_presentations import (
    CLIENT_FX_WHITELIST,
    CLIENT_STICKER_IDS,
    CLIENT_TOUCH_ZONE_IDS,
    PRESENTATIONS,
    PresentationError,
    roster_problems,
    validate_presentation,
)

CARD_IDS = frozenset(p.name.removesuffix(".v2.json") for p in CHARACTERS_DIR.glob("*.v2.json"))


def test_builtin_persona_ids_match_the_shipped_card_set():
    assert CARD_IDS == BUILTIN_PERSONA_IDS, (
        f"卡目录={sorted(CARD_IDS)} 与 BUILTIN_PERSONA_IDS={sorted(BUILTIN_PERSONA_IDS)} "
        f"不一致：新增/删除角色必须两边同步")


def test_roster_covers_every_shipped_character_with_at_least_two_hers():
    assert roster_problems(PRESENTATIONS) == []


def test_every_presentation_passes_the_client_bridge_and_vocab():
    for p in PRESENTATIONS:
        validate_presentation(p)          # 抛 = 端上会静默丢卡或计数是假的


def test_declared_ids_are_within_the_on_device_vocabularies():
    """词表本身也要钉：白名单缩水时在册内容先红，而不是线上少特效。"""
    for p in PRESENTATIONS:
        assert {e.id for e in p.effects} <= CLIENT_FX_WHITELIST
        assert {s.id for s in p.stickers} <= CLIENT_STICKER_IDS
        assert {z.id for z in p.touch_zones} <= CLIENT_TOUCH_ZONE_IDS


def test_simple_cards_declare_no_effects_because_the_layered_stage_has_no_fx_path():
    """诚实闸：simple（纸偶）走 LayeredAvatar，没有 Lottie 特效层（CompanionRoute 841-851），
    也没有 motion 资产/内置 slot 词表可引用——FX/贴纸/触摸区全是空头支票。

    给 simple 卡写特效数 = 谎；给它的触摸区写 motion reactions 同样 = 假装会响。
    1b 对**空 zones** 不设 reactions 义务——touch_zones=[] 是纸偶唯一合规形态。
    这条测试把「为什么 simple 卡没有计数行、也没有触摸区」写成决定，不是疏忽。
    （2026-11-30 生产链教训：我们曾给 simple 行写过旧契约裸 zones，§4.2 被写入口
    校验当场拒死——见 tools/repair_her_payloads.py。）
    """
    simple = [p for p in PRESENTATIONS if p.renderer == "simple"]
    assert simple, "每角色的默认形象就是 simple 那张"
    for p in simple:
        assert not p.effects and not p.stickers and not p.touch_zones, \
            f"{p.her_id}: simple 舞台没有特效/motion 路径"
    dynamic = [p for p in PRESENTATIONS if p.renderer != "simple"]
    assert dynamic, "每角色还得有一张走 LabHost 的动态形象（特效挂在那里）"
    for p in dynamic:
        assert p.effects, f"{p.her_id}: 动态形象没声明特效，FX 计数就永远是空的"
        assert p.touch_zones, f"{p.her_id}: 动态形象没有触摸区声明（motion 在包里真实存在）"


def test_her_ids_follow_the_renderer_role_variant_bridge():
    """命名桥：``<renderer>-<role_id>-v<k>``，renderer 列 = id 前缀。

    端上用**报告字段**拼前缀再要求余下部分匹配 ``(.+)-v\\d+``；OpenDesign 稿里的
    ``linche-live-v2`` 这类 id 会让角色段解析成 ``linche-live``，卡被静默丢掉。
    在册命名按端上代码，不按稿。
    """
    for p in PRESENTATIONS:
        assert p.her_id == f"{p.renderer}-{p.role_id}-v1" or \
            p.her_id.startswith(f"{p.renderer}-{p.role_id}-v")


async def test_every_character_has_a_distinct_usable_voice():
    from companion.service.roles.files import CharacterSource

    source = CharacterSource(CHARACTERS_DIR)
    voices = {}
    for card_id in sorted(CARD_IDS):
        card = await source.load(card_id)
        voice_id = (card.voice_ref or {}).get("voice_id")
        assert voice_id, f"{card_id} 没有音色：语音回合会静音"
        voices[card_id] = voice_id
    assert len(set(voices.values())) == len(voices), f"有角色共用同一个说话人：{voices}"


async def test_every_presentation_role_has_a_card():
    from companion.service.roles.files import CharacterSource

    source = CharacterSource(CHARACTERS_DIR)
    for p in PRESENTATIONS:
        try:
            await source.load(p.role_id)
        except FileNotFoundError as exc:
            raise AssertionError(f"{p.her_id} 绑了不存在的角色 {p.role_id}") from exc


def test_her_ids_are_unique_across_the_roster():
    ids = [p.her_id for p in PRESENTATIONS]
    assert len(ids) == len(set(ids)), f"her_id 撞车：{ids}"


# ---- 卡桥闸（2026-11-30 生产事故的代码化） --------------------------------------

def test_card_bridge_only_accepts_the_cards_own_renderer():
    """``live2d-<role>-v1`` 绝不能用卡里 ``{renderer: simple}`` 的桥接默认过闸。

    事故形态：误跑的工具在**生产**创建了 ``live2d-linche-v1``——卡桥接的 model_ref
    （renderer=simple, asset=linche-v1）被按 ``p.renderer`` 拼进去误判「字节存在」，
    于是端上多了一张 renderer=live2d 但包从未发布的卡（可选、装不上）。
    桥只认卡自己声明的 ``<card.renderer>-<card.asset>``。
    """
    from tools.seed_her_presentations import installable

    p = next(x for x in PRESENTATIONS if x.her_id == "live2d-linche-v1")
    card_ref = {"renderer": "simple", "asset": "linche-v1"}
    ok, reason = installable(p, None, card_ref)
    assert not ok, "live2d 行不能骑 simple 卡桥（这正是事故行）"
    assert "publish_her_pack" in reason

    simple = next(x for x in PRESENTATIONS if x.her_id == "simple-linche-v1")
    ok, _ = installable(simple, None, card_ref)
    assert ok, "simple 默认形象就是卡桥本尊，必须过"


def test_rich_existing_row_still_passes_the_gate():
    """已发布行（object_key 或 model_ref.hash）合并呈现不要求重新构建。"""
    from tools.seed_her_presentations import installable

    p = next(x for x in PRESENTATIONS if x.her_id == "live2d-taotao-v1")
    ok, _ = installable(p, {"model_ref": {"asset": "taotao-v1", "version": 1,
                                          "hash": "cd" * 32}}, None)
    assert ok
    ok, _ = installable(p, {"object_key": "companion/hers/taotao-v1/v1.zip"}, None)
    assert ok


# ---- renderer 发布白名单（2026-11-30 协调会话硬约束） ---------------------------

def test_roster_only_uses_publishable_renderers():
    """在册内容只用 {simple, live2d}。

    端上 release 的 ``resolveCallStage``（HerEngineChoice.kt:18-19）把服务端
    renderer 直接映射舞台引擎且没有闸：发一个 renderer=vrm/spine 的 pack，
    release 通话页就走 WebView 渲染（事故面 + spine-webgl 专有运行时许可风险）。
    """
    from tools.her_presentations import PUBLISHABLE_RENDERERS

    used = {p.renderer for p in PRESENTATIONS}
    assert used <= PUBLISHABLE_RENDERERS, f"在册 renderer 越界：{sorted(used)}"
    assert PUBLISHABLE_RENDERERS == frozenset({"simple", "live2d"})


def test_validate_rejects_renderer_outside_the_publish_whitelist():
    """vrm/spine/talkinghead 写进目录当场拒——不是「先写着」，端上补闸前不发。"""
    from dataclasses import replace

    from tools.her_presentations import PresentationError, validate_presentation

    base = next(p for p in PRESENTATIONS if p.renderer == "live2d")
    for bad in ("vrm", "spine", "talkinghead", "rive"):
        p = replace(base, renderer=bad, her_id=f"{bad}-linche-v1")
        try:
            validate_presentation(p)
        except PresentationError as exc:
            assert "白名单" in str(exc) or "vrm" in str(exc) or bad in str(exc)
        else:
            raise AssertionError(f"renderer={bad} 应当被发布白名单闸拒绝")


def test_src_write_entry_and_tools_gate_share_the_same_whitelist():
    """her_registry 按设计不 import companion（纯数据层），所以白名单存在两份——
    这份测试把它们钉成同一个集合，漂了 CI 先红。"""
    from companion.service.roles.renderer_policy import PUBLISHABLE_RENDERERS as SRC
    from tools.her_registry import PUBLISHABLE_RENDERERS as TOOLS

    assert SRC == TOOLS == frozenset({"simple", "live2d"})
