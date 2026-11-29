"""演练专用最小 API 宿主：只挂 /v1/characters 与 /v1/hers 两条目录路由。

用途是把「角色数 ≥3」「每角色形象卡 ≥2」的验收打到**真 HTTP 响应**上，而不是只查库：
路由、分页、published 上架闸、签名 URL、persona join 全都走一遍真链路。
它**不是** create_app 的替代——不挂聊天、语音、后台循环，鉴权是 ``AllowAllVerifier``
（Bearer 原样当 user_id）。因此只能跑在演练机/回环地址上，绝不接生产流量。

用法（server/ 目录；数据库地址走 COMPANION_DATABASE_URL，演练用 sqlite 文件库）：
    # 1) 建表（sqlite 专属；PG 走 alembic，不这里跑）
    COMPANION_DATABASE_URL=sqlite+aiosqlite:////tmp/drill/drill.db \
      PYTHONPATH=src .venv/bin/python tools/drill_hers_api.py --init
    # 2) 起服务（默认 127.0.0.1:8099）
    COMPANION_DATABASE_URL=sqlite+aiosqlite:////tmp/drill/drill.db \
      PYTHONPATH=src .venv/bin/python tools/drill_hers_api.py
    # 3) 验收
    curl -s -H 'Authorization: Bearer 9001' 'http://127.0.0.1:8099/v1/characters?limit=50'
    curl -s -H 'Authorization: Bearer 9001' 'http://127.0.0.1:8099/v1/hers?limit=50'

对象存储（TOS_*）配了就现签 thumbnail/download URL——和生产的读写口径一致；
没配就全空串（服务照常起）。--no-tos 强制关。
"""

from __future__ import annotations

import argparse
import asyncio
import sys

from companion.worker import load_env

load_env()


def build_app(*, with_tos: bool):
    from fastapi import FastAPI

    from companion.api.http.deps import AllowAllVerifier, build_current_user
    from companion.api.http.routers.characters import CharacterCatalog, build_router as characters_router
    from companion.api.http.routers.hers import HerCatalog, build_router as hers_router
    from companion.bootstrap.database import make_engine, profile_for
    from companion.config import settings
    from companion.paths import CHARACTERS_DIR
    from companion.service.roles.files import CharacterSource
    from companion.service.roles.hers import SqlHerPackStore
    from companion.service.roles.packs import (
        ChainedCharacterSource, DbCharacterSource, SqlCharacterPackStore)

    if not settings.database_url:
        print("缺少 COMPANION_DATABASE_URL", file=sys.stderr)
        raise SystemExit(2)

    engine = make_engine(settings.database_url, profile_for("api"))
    char_store = SqlCharacterPackStore(engine)
    characters = ChainedCharacterSource(
        (DbCharacterSource(char_store), CharacterSource(CHARACTERS_DIR)))
    her_store = SqlHerPackStore(engine)

    objects = None
    if with_tos and settings.tos_endpoint:
        from companion.service.uploads.tos import TosObjectStore
        objects = TosObjectStore(endpoint=settings.tos_endpoint, bucket=settings.tos_bucket,
                                 access_key=settings.tos_access_key,
                                 secret_key=settings.tos_secret_key,
                                 region=settings.tos_region)

    current_user = build_current_user(AllowAllVerifier())
    app = FastAPI(title="her roster drill")
    app.state.engine = engine          # 关停时 dispose（进程级）
    app.include_router(characters_router(CharacterCatalog(characters), current_user))
    app.include_router(hers_router(HerCatalog(her_store, objects=objects,
                                              characters=characters), current_user))
    return app


async def init_db() -> int:
    """sqlite 演练库建表（口径同 tools/build_her_pack.py：不跑 alembic）。"""
    from companion.bootstrap.database import make_engine, profile_for
    from companion.config import settings

    if not settings.database_url.startswith("sqlite"):
        print("--init 只给 sqlite 演练库用；PG/MySQL 走 alembic upgrade head", file=sys.stderr)
        return 2
    import companion.agent.memory.sql  # noqa: F401 —— 注册 ca_memory_item
    from companion.db.schema import metadata

    engine = make_engine(settings.database_url, profile_for("jobs"))
    try:
        async with engine.begin() as conn:
            await conn.run_sync(metadata.create_all)
    finally:
        await engine.dispose()
    print("tables created")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="演练专用：/v1/characters + /v1/hers 最小宿主")
    parser.add_argument("--init", action="store_true", help="只建 sqlite 表然后退出")
    parser.add_argument("--host", default="127.0.0.1", help="只允许回环/演练网段，默认 127.0.0.1")
    parser.add_argument("--port", type=int, default=8099)
    parser.add_argument("--no-tos", action="store_true", help="不接对象存储（URL 字段全空串）")
    args = parser.parse_args(argv)

    if args.init:
        return asyncio.run(init_db())

    import uvicorn

    app = build_app(with_tos=not args.no_tos)
    print(f"drill host: http://{args.host}:{args.port} (allow_all auth — drill only)")
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
