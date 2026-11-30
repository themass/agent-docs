"""角色 × 形象卡目录播种：每角色 ≥2 张已上架 her 卡，计数与端上白名单一致。

用法（server/ 目录，.env 里有 COMPANION_DATABASE_URL；**必须 -m 跑**——顶层
``from tools.`` 直跑 tools/xxx.py 会 ModuleNotFoundError，口径同 publish_her_pack.py）：
    PYTHONPATH=src .venv/bin/python -m tools.seed_her_presentations
    # 只检查不写（对账用）：
    PYTHONPATH=src .venv/bin/python -m tools.seed_her_presentations --check

这一刀补的是「她长什么样」列表的**内容**：`seed_her_packs.py` 只把卡里的
``model_ref`` 转成一张默认 her（每角色一张），端上网格因此每人只有一张卡，
而且卡上没有特效/贴纸/触摸区/权利台账。这里把 ``tools/her_presentations.py``
那份在册内容落到库里：

- **合并而不是替换**：读现有行，把呈现字段（effects/stickers/touch_zones/rights、
  name/tagline）盖上去，保留 ``model_ref`` / ``object_key`` / ``voice_ref``——
  发布链（publish_her_pack.py）写的字节信息是事实源，本工具不抹掉它。
- **上架闸（诚实）**：一张卡要 published，它的包字节必须真的存在——
  ①现网行已有 ``object_key``（发布链产物），或 ②它是角色卡的桥接默认形象
  （``<renderer>-<asset>`` 与卡内 model_ref 一致，随 APK/资产链走）。
  两条都不满足就**拒绝上架**并打印该跑的 publish 命令，不发布下载不了的卡。
- **命名桥**：所有 her_id 由 ``validate_presentation`` 钉成
  ``<renderer>-<role_id>-v<k>``（端上 ``roleKeyFromHerId`` 按它反推角色；
  OpenDesign 稿里的 ``linche-live-v2`` 这类 id 会让角色段解析成
  ``linche-live``，卡会被静默丢掉——在册命名按端上代码，不按稿）。

幂等：内容没变不写、不顶 pack_version（``SqlHerPackStore.upsert`` 规则）。
注意首次跑会把已有 card 播种行顶一次版本（补了 touch_zones/rights 就是内容变了，
对账要看得见）。
"""

import argparse
import asyncio
import re
import sys
from typing import Any

from companion.worker import load_env

load_env()

# 顶层 tools. 导入：只支持 `-m tools.seed_her_presentations` 跑法（同 publish_her_pack.py）。
from tools.her_presentations import (  # noqa: E402  （load_env 必须先跑）
    HerPresentation,
    PRESENTATIONS,
    PresentationError,
    presentation_payload,
    roster_problems,
    validate_presentation,
)


def merge_payload(existing: dict[str, Any] | None, p: HerPresentation,
                  card_model_ref: dict[str, Any] | None) -> dict[str, Any]:
    """现有行 + 呈现声明。字节字段（model_ref/object_key/size_bytes/*_key）不被盖。"""
    merged: dict[str, Any] = dict(existing or {})
    merged.update(presentation_payload(p))
    if not merged.get("model_ref"):
        if card_model_ref and card_bridge_matches(p, card_model_ref):
            merged["model_ref"] = dict(card_model_ref)
        else:
            raise PresentationError(
                f"{p.her_id}: 没有包字节（无 object_key/hash），model_ref 无从谈起")
    voice = merged.get("voice_ref")
    if not isinstance(voice, dict):
        merged.pop("voice_ref", None)
    return merged


def card_bridge_matches(p: HerPresentation, card_model_ref: dict[str, Any]) -> bool:
    """卡桥接只认**卡自己声明的** ``<card.renderer>-<card.asset>``。

    2026-11-30 生产事故的根因之一就是这里曾用呈现行的 renderer 拼：卡是
    ``{renderer: simple, asset: linche-v1}``，presentation 是 ``live2d-linche-v1``，
    用 p.renderer 拼会误判「字节存在」，于是生产多了一行装不上的 live2d 卡。
    桥的本义：卡里声明的那张默认形象随 APK/资产链走——renderer 也必须来自卡。
    """
    asset = str(card_model_ref.get("asset") or "").strip()
    renderer = str(card_model_ref.get("renderer") or "").strip()
    return bool(asset) and f"{renderer}-{asset}" == p.her_id


def installable(p: HerPresentation, existing: dict[str, Any] | None,
                card_model_ref: dict[str, Any] | None) -> tuple[bool, str]:
    """published 的前提：包字节存在于某条已定链路上。返回 (可上架, 缺什么)。

    三条已定链路：①``object_key``（publish_her_pack → TOS）；②``model_ref.hash``
    （build_her_pack 确定性构建过、字节在 --out 里）；③卡桥接默认形象
    （卡自己声明的 ``<renderer>-<asset>`` 与 her_id 一致，simple 纸偶随 APK 资产链走）。
    """
    if existing:
        if str(existing.get("object_key") or ""):
            return True, ""
        ref = existing.get("model_ref")
        if isinstance(ref, dict) and str(ref.get("hash") or ""):
            return True, ""
    if card_model_ref and card_bridge_matches(p, card_model_ref):
        return True, ""
    return False, (f"包字节不存在（无 object_key/hash，也不是卡桥接默认）。先跑：\n"
                   f"  PYTHONPATH=src .venv/bin/python -m tools.publish_her_pack \\\n"
                   f"      --assets-dir <pack资产目录> --pack-id "
                   f"{p.her_id[len(p.renderer) + 1:]} --renderer {p.renderer} \\\n"
                   f"      --entry-point <入口文件> --name '{p.name}' "
                   f"--tagline '{p.tagline}' --source hermes --accept --license own\n"
                   f"  （不要带 --role-id：绑定归本工具按在册 is_default 做）")


async def seed_presentations(store, cards: dict[str, Any],
                             presentations: tuple[HerPresentation, ...] = PRESENTATIONS,
                             ) -> list[dict[str, Any]]:
    """落库并报告。任何一条 validate 失败都整批拒绝（目录是个整体）。"""
    problems = list(roster_problems(presentations))
    for p in presentations:
        try:
            validate_presentation(p)
        except PresentationError as exc:
            problems.append(str(exc))
    if problems:
        raise PresentationError("在册呈现目录不合法：\n  " + "\n  ".join(problems))

    reports: list[dict[str, Any]] = []
    for p in presentations:
        existing_rec = await store.load(p.her_id)
        existing = existing_rec.payload if existing_rec else None
        card = cards.get(p.role_id)
        card_ref = getattr(card, "model_ref", None) if card is not None else None
        card_ref = dict(card_ref) if isinstance(card_ref, dict) else None

        ok, missing = installable(p, existing, card_ref)
        if not ok:
            reports.append({"her_id": p.her_id, "status": "REFUSED", "reason": missing})
            continue
        payload = merge_payload(existing, p, card_ref)
        rec = await store.upsert(her_id=p.her_id, renderer=p.renderer, payload=payload,
                                 status="published", source=(existing_rec.source
                                                             if existing_rec else "manual"))
        await store.bind(role_id=p.role_id, her_id=p.her_id, is_default=p.is_default)
        reports.append({"her_id": rec.her_id, "status": rec.status,
                        "pack_version": rec.pack_version, "source": rec.source,
                        "effects": len(payload.get("effects") or []),
                        "stickers": len(payload.get("stickers") or [])})
    return reports


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="角色×形象卡目录播种（每角色 ≥2 张，计数对账端上白名单）")
    ap.add_argument("--check", action="store_true",
                    help="只校验在册目录（不连库、不写）")
    return ap.parse_args(argv)


async def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    problems = list(roster_problems(PRESENTATIONS))
    for p in PRESENTATIONS:
        try:
            validate_presentation(p)
        except PresentationError as exc:
            problems.append(str(exc))
    if problems:
        print("在册呈现目录不合法：", file=sys.stderr)
        for line in problems:
            print(f"  - {line}", file=sys.stderr)
        return 1

    if args.check:
        by_role: dict[str, list[str]] = {}
        for p in PRESENTATIONS:
            by_role.setdefault(p.role_id, []).append(
                f"{p.her_id}({len(p.effects)}fx/{len(p.stickers)}贴)")
        for role_id, rows in sorted(by_role.items()):
            print(f"{role_id}: {', '.join(rows)}")
        print(f"✅ roster OK：{len(PRESENTATIONS)} 张卡 / {len(by_role)} 个角色")
        return 0

    from companion.bootstrap.database import make_engine, profile_for
    from companion.config import settings
    from companion.paths import CHARACTERS_DIR
    from companion.service.roles.files import CharacterSource
    from companion.service.roles.hers import SqlHerPackStore
    from companion.service.roles.packs import (
        ChainedCharacterSource, DbCharacterSource, SqlCharacterPackStore)

    if not settings.database_url:
        print("缺少 COMPANION_DATABASE_URL（或 COMPANION_MYSQL_URL）", file=sys.stderr)
        return 2

    # 写前先报目标库（隐密码）。2026-11-30 事故的直接原因是命令回落时目标库静默换成了
    # 生产——这种工具的输出里必须第一眼就能看到它写的是哪台库。
    from sqlalchemy import make_url
    print("target db: " + make_url(settings.database_url).render_as_string(hide_password=True))

    engine = make_engine(settings.database_url, profile_for("jobs"))
    try:
        source = ChainedCharacterSource(
            (DbCharacterSource(SqlCharacterPackStore(engine)), CharacterSource(CHARACTERS_DIR)))
        cards = await source.cards()
        store = SqlHerPackStore(engine)
        try:
            reports = await seed_presentations(store, cards)
        except PresentationError as exc:
            print(exc, file=sys.stderr)
            return 1
        # 验收按**绑定表**计数（§3.1a/§3.5）：role 来自 ca_character_her，
        # /v1/hers 的 list/detail 都带 `role` 字段——端上按角色过滤的过渡实现
        # （roleKeyFromHerId 命名桥）等的就是它，服务端自己不再从 id 反推角色。
        published = await store.list_records(status="published")
        visible: dict[str, int] = {}
        for rec in published:
            role = await store.role_for_her(rec.her_id)
            if role:
                visible[role] = visible.get(role, 0) + 1
        # 过渡期诚实对账（只报告，不判据）：现网端上还在按命名桥过滤，若某行绑定
        # 角色但 id 不合桥约定，今天的端上会少这张卡——打一行警告，提醒改端不提醒改数据。
        unbridged = [rec.her_id for rec in published
                     if await store.role_for_her(rec.her_id)
                     and not _bridged(rec.her_id, rec.renderer)]
        if unbridged:
            print("过渡警告：这些行有绑定但现网端上的命名桥过滤会看不见（等端上切 "
                  "role 字段）：" + ", ".join(unbridged), file=sys.stderr)
    finally:
        await engine.dispose()

    refused = [r for r in reports if r["status"] == "REFUSED"]
    for r in reports:
        if r["status"] == "REFUSED":
            print(f"REFUSED {r['her_id']}\n{r['reason']}", file=sys.stderr)
        else:
            print(f"{r['her_id']}: {r['status']} v{r['pack_version']} "
                  f"({r['effects']}fx/{r['stickers']}贴) source={r['source']}")
    print("端上可显示卡数/角色：" + ", ".join(f"{r}={n}" for r, n in sorted(visible.items())))
    short = [f"{r}={n}" for r, n in sorted(visible.items()) if n < 2]
    if short:
        print(f"不足 2 张：{', '.join(short)}", file=sys.stderr)
    return 1 if (refused or short) else 0


def _bridged(her_id: str, renderer: str) -> bool:
    """现网端上还认不认这个 id（命名桥 ``(.+)-v\\d+``，前缀取报告字段 renderer）。

    **过渡警告专用，不是判据**（§3.1a：服务端不得从 her_id 反推角色——数据侧的
    权威是 ca_character_her 绑定，/v1/hers 已把 ``role`` 发出去）。这里只回答
    「今天这版端上会不会看不见这张卡」，端上切 role 字段后整段删掉。
    """
    prefix = renderer.strip().lower() + "-"
    if not her_id.startswith(prefix):
        return False
    return re.fullmatch(r"(.+)-v\d+", her_id[len(prefix):]) is not None


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
