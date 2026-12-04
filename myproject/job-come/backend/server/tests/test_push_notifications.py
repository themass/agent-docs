"""Device push tokens: upsert, ownership, best-effort Expo delivery, and routes."""

from __future__ import annotations

from datetime import UTC, datetime

import httpx
import pytest
from agentkit.web.auth import UserActor
from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import jc.models  # noqa: F401 — registers every table on Base.metadata
from jc.agent.reply_locale import SUPPORTED_REPLY_LOCALES
from jc.api.auth_router import register_exception_handlers
from jc.api.deps import get_db, require_user
from jc.api.notification_router import router as notification_router
from jc.config import settings
from jc.db.base import Base
from jc.models.interview import MockSession
from jc.models.profile import Profile
from jc.models.push_token import PushToken
from jc.models.user import User
from jc.services import mock_report_queue, push_service

OWNER = UserActor(user_id="u1", session_id="sess")


@pytest.fixture
async def maker(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/push.sqlite")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db:
        db.add(User(id="u1", email="u1@example.test", password_hash="x", role="user"))
        db.add(User(id="u2", email="u2@example.test", password_hash="x", role="user"))
        await db.flush()
        db.add(Profile(id="p1", user_id="u1", owner_kind="user", payload={}, version=1))
        await db.commit()
    yield factory
    await engine.dispose()


@pytest.mark.asyncio
async def test_registering_the_same_token_updates_it_instead_of_duplicating(maker):
    async with maker() as db:
        first = await push_service.register_token(
            db, user_id="u1", token="ExponentPushToken[abc]", platform="ios"
        )
        second = await push_service.register_token(
            db, user_id="u2", token="ExponentPushToken[abc]", platform="android"
        )
        rows = (await db.execute(select(PushToken))).scalars().all()

    assert len(rows) == 1
    assert first.id == second.id
    assert rows[0].user_id == "u2"  # the device changed hands
    assert rows[0].platform == "android"
    assert rows[0].last_seen_at >= rows[0].created_at


@pytest.mark.asyncio
async def test_revoke_only_removes_the_owners_token(maker):
    async with maker() as db:
        await push_service.register_token(db, user_id="u1", token="tok-1", platform="ios")
        assert await push_service.revoke_token(db, user_id="u2", token="tok-1") is False
        assert await push_service.revoke_token(db, user_id="u1", token="tok-1") is True
        assert (await db.execute(select(PushToken))).scalars().all() == []


class _FakeResponse:
    def raise_for_status(self) -> None:
        return None


class _FakeClient:
    calls: list[tuple[str, object, object]] = []

    def __init__(self, **_kwargs) -> None:
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_exc) -> bool:
        return False

    async def post(self, url, json=None, headers=None):  # noqa: A002 - HTTP kwarg
        _FakeClient.calls.append((url, json, headers))
        return _FakeResponse()


class _ExplodingClient:
    def __init__(self, **_kwargs) -> None:
        raise AssertionError("push must not reach the network while disabled")


@pytest.mark.asyncio
async def test_disabled_push_makes_no_http_call(maker, monkeypatch):
    monkeypatch.setattr(settings, "jc_expo_push_enabled", False)
    monkeypatch.setattr(push_service.httpx, "AsyncClient", _ExplodingClient)
    async with maker() as db:
        await push_service.register_token(db, user_id="u1", token="tok-1", platform="ios")
        assert await push_service.send_push(db, user_ids=["u1"], title="t", body="b") == 0


@pytest.mark.asyncio
async def test_enabled_push_sends_the_expo_payload_shape(maker, monkeypatch):
    monkeypatch.setattr(settings, "jc_expo_push_enabled", True)
    _FakeClient.calls = []
    monkeypatch.setattr(push_service.httpx, "AsyncClient", _FakeClient)
    async with maker() as db:
        await push_service.register_token(db, user_id="u1", token="tok-1", platform="ios")
        await push_service.register_token(db, user_id="u1", token="tok-2", platform="android")
        sent = await push_service.send_push(
            db,
            user_ids=["u1"],
            title="报告已生成",
            body="去查看",
            data={"url": "/coach/mock/report"},
        )

    assert sent == 2
    assert len(_FakeClient.calls) == 1
    url, payload, headers = _FakeClient.calls[0]
    assert url == push_service.EXPO_PUSH_URL
    assert headers["Accept"] == "application/json"
    assert {item["to"] for item in payload} == {"tok-1", "tok-2"}
    assert all(item["title"] == "报告已生成" for item in payload)
    assert all(item["data"] == {"url": "/coach/mock/report"} for item in payload)
    assert all(item["sound"] == "default" for item in payload)


@pytest.mark.asyncio
async def test_push_failure_is_swallowed(maker, monkeypatch):
    monkeypatch.setattr(settings, "jc_expo_push_enabled", True)

    class _BrokenClient(_FakeClient):
        async def post(self, *_args, **_kwargs):
            raise httpx.ConnectError("offline")

    monkeypatch.setattr(push_service.httpx, "AsyncClient", _BrokenClient)
    async with maker() as db:
        await push_service.register_token(db, user_id="u1", token="tok-1", platform="ios")
        assert await push_service.send_push(db, user_ids=["u1"], title="t", body="b") == 0


def test_every_supported_locale_has_report_ready_copy():
    for locale in SUPPORTED_REPLY_LOCALES:
        title, body = push_service.mock_report_ready_copy(locale)
        assert title and body
    assert push_service.mock_report_ready_copy("unknown") == (
        push_service.MOCK_REPORT_READY_COPY["zh-CN"]
    )


@pytest.mark.asyncio
async def test_report_ready_push_follows_the_sessions_reply_locale(maker, monkeypatch):
    now = datetime.now(UTC)
    async with maker() as db:
        db.add(
            MockSession(
                id="ms_en",
                profile_id="p1",
                user_id="u1",
                mode="full",
                question_ids=[],
                bank_draw_count=0,
                generated_count=0,
                status="completed",
                started_at=now,
                completed_at=now,
                reply_locale="en-US",
                report_status="generating",
                report_claimed_at=now,
            )
        )
        await db.commit()

    async def fake_review(*_args, **_kwargs):
        return True

    captured: list[dict] = []

    async def fake_send_push(_db, **kwargs):
        captured.append(kwargs)
        return 1

    monkeypatch.setattr(mock_report_queue, "AsyncSessionLocal", maker)
    monkeypatch.setattr("jc.services.interview_reviewer.review_session", fake_review)
    monkeypatch.setattr(push_service, "send_push", fake_send_push)

    assert await mock_report_queue.generate_report("ms_en") is True
    assert len(captured) == 1
    payload = captured[0]
    assert payload["title"] == "Your mock interview report is ready"
    assert "interview archive" in payload["body"]
    assert payload["data"] == {"type": "mock_report_ready", "mock_session_id": "ms_en"}


@pytest.fixture
async def api(maker):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(notification_router, prefix="/api/v1")

    async def _db():
        async with maker() as db:
            yield db

    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[require_user] = lambda: OWNER
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://fixture"
    ) as client:
        yield client


@pytest.mark.asyncio
async def test_register_and_revoke_routes_round_trip(api, maker):
    response = await api.post(
        "/api/v1/notifications/push-tokens",
        json={"token": "ExponentPushToken[route]", "platform": "ios"},
    )
    assert response.status_code == 204
    async with maker() as db:
        rows = (await db.execute(select(PushToken))).scalars().all()
        assert [row.token for row in rows] == ["ExponentPushToken[route]"]
        assert rows[0].user_id == "u1"

    response = await api.delete(
        "/api/v1/notifications/push-tokens/ExponentPushToken[route]"
    )
    assert response.status_code == 204
    async with maker() as db:
        assert (await db.execute(select(PushToken))).scalars().all() == []


@pytest.mark.asyncio
async def test_register_route_validates_platform(api):
    response = await api.post(
        "/api/v1/notifications/push-tokens",
        json={"token": "tok", "platform": "desktop"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_endpoints_require_a_logged_in_user(maker):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(notification_router, prefix="/api/v1")

    async def _db():
        async with maker() as db:
            yield db

    app.dependency_overrides[get_db] = _db
    # `require_user` is NOT overridden: the real dependency resolves no cookie
    # and must answer 401 rather than accepting an anonymous caller.
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://fixture"
    ) as client:
        response = await client.post(
            "/api/v1/notifications/push-tokens",
            json={"token": "tok", "platform": "ios"},
        )
    assert response.status_code == 401
