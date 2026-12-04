"""Account deletion: hard delete of the user's data, pseudonymized ledgers.

The schema has no single cascading path from `jc_user` to the profile tree
(`jc_profile.user_id` is `SET NULL`), and several user-owned tables carry no
foreign key at all. So deletion is explicit and ordered. These tests enable
SQLite foreign keys, which is the stricter engine behaviour, and also assert the
rows that a naive cascade would have missed.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from agentkit.common.crypto import hash_password
from agentkit.web.auth import UserActor
from fastapi import FastAPI
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import jc.models  # noqa: F401 — registers every table on Base.metadata
import jc.services.auth_service as auth_service_module
from jc.api.auth_router import register_exception_handlers
from jc.api.auth_router import router as auth_router
from jc.api.deps import get_db, require_user
from jc.db.base import Base
from jc.exceptions import AppError, AuthError, ForbiddenError
from jc.models.agent import AgentSession
from jc.models.agent_trace import AgentTrace
from jc.models.feedback import FeedbackMessage, FeedbackThread
from jc.models.guest import GuestSession, PasswordResetToken
from jc.models.interview import Application, InterviewQuestion, MockSession, OfferTrack
from jc.models.job import Job
from jc.models.llm_call import LlmCall
from jc.models.media_upload import MediaUpload
from jc.models.membership import AdminAuditLog, MembershipLedger, RedeemCode
from jc.models.mock_quota import MockFullRunQuota
from jc.models.profile import Profile, ProfileSource
from jc.models.push_token import PushToken
from jc.models.resume import ExportJob
from jc.models.user import User
from jc.services.auth_service import AuthService, _anonymized_user_id

PASSWORD = "correct horse battery"


class _FakeRedis:
    def __init__(self, entries):
        self.entries = entries

    async def scan_iter(self, match=None):
        for key in list(self.entries):
            yield key

    async def get(self, key):
        return self.entries.get(key)


class _FakeSessions:
    def __init__(self):
        self.revoked: list[str] = []

    async def revoke(self, session_id: str) -> None:
        self.revoked.append(session_id)


class _FakeStorage:
    """Sync `delete_object`, like the real backend; records attempts and failures."""

    def __init__(self) -> None:
        self.attempted: list[str] = []
        self.deleted: list[str] = []
        self.fail: set[str] = set()

    def delete_object(self, key: str) -> None:
        self.attempted.append(key)
        if key in self.fail:
            raise RuntimeError("storage unavailable")
        self.deleted.append(key)


@pytest.fixture(autouse=True)
def fake_storage(monkeypatch):
    """Every deletion test gets a recording store instead of the real bucket/local root."""
    storage = _FakeStorage()
    monkeypatch.setattr("jc.storage_backend.get_storage_backend", lambda: storage)
    return storage


@pytest.fixture
async def maker(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/delete.sqlite")

    @event.listens_for(engine.sync_engine, "connect")
    def foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


async def _seed_user(maker, user_id: str = "u1", *, role: str = "user") -> None:
    now = datetime.now(UTC)
    async with maker() as db:
        db.add(
            User(
                id=user_id,
                email=f"{user_id}@example.test",
                password_hash=hash_password(PASSWORD),
                role=role,
            )
        )
        await db.flush()
        db.add(Profile(id="p1", user_id=user_id, owner_kind="user", payload={}, version=1))
        db.add(Job(id="j1", profile_id="p1", company="示例", title="后端", raw_text="JD"))
        await db.flush()
        db.add(
            MockSession(
                id="ms1",
                profile_id="p1",
                user_id=user_id,
                mode="warmup",
                question_ids=[],
                bank_draw_count=0,
                generated_count=0,
                status="completed",
                started_at=now,
            )
        )
        db.add(InterviewQuestion(id="iq1", profile_id="p1", stem="题", question_type="behavioral"))
        db.add(Application(id="app1", job_id="j1", profile_id="p1", user_id=user_id))
        db.add(
            OfferTrack(
                id="offer1", job_id="j1", profile_id="p1", user_id=user_id,
                type="offer", stage="talk",
            )
        )
        db.add(
            ExportJob(
                id="exp1", user_id=user_id, profile_id="p1", format="pdf",
                resume_draft_id=None, storage_key="export-key",
            )
        )
        db.add(
            ProfileSource(
                id="ps1", profile_id="p1", file_name="cv.pdf", storage_key="profile-key",
            )
        )
        db.add(
            PushToken(
                id="push_1", user_id=user_id, token="ExponentPushToken[x]",
                platform="ios", last_seen_at=now,
            )
        )
        db.add(
            FeedbackThread(
                id="ft1", user_id=user_id, title="反馈", last_message_at=now,
            )
        )
        await db.flush()
        db.add(FeedbackMessage(id="fm1", thread_id="ft1", role="user", body="正文"))
        db.add(AgentSession(id="as1", user_id=user_id, deerflow_thread_id="thread"))
        await db.flush()
        db.add(
            AgentTrace(
                id="at1", session_id="as1", seq=1, user_id=user_id, role="user",
                event_type="user_message", payload={},
            )
        )
        db.add(MockFullRunQuota(user_id=user_id, month="2026-12", session_id="ms1"))
        db.add(
            PasswordResetToken(
                id="pr1", user_id=user_id, token_hash="h",
                expires_at=now + timedelta(hours=1),
            )
        )
        db.add(
            MembershipLedger(
                id="ml1", user_id=user_id, source="redeem", days=30,
                starts_at=now, ends_at=now + timedelta(days=30),
            )
        )
        db.add(
            RedeemCode(
                id="rc1", code="CODE1", batch_id="b1", plan="monthly",
                duration_days=30, created_by="admin", redeemed_by_user_id=user_id,
            )
        )
        db.add(
            AdminAuditLog(
                id="al1", actor_user_id=user_id, action="test",
                target_type="user", target_id=user_id,
            )
        )
        db.add(
            LlmCall(
                id="llm1", user_id=user_id, profile_id="p1", scenario="ingest",
                caller="test", channel="router", status="success",
                prompt_text="简历原文", response_text="模型输出", reasoning_text="思考",
            )
        )
        db.add(
            MediaUpload(
                object_key="k1", actor_id=user_id, actor_kind="user", scene="resume",
                content_type="application/pdf", declared_size=1, state="expired",
                expires_at=now,
            )
        )
        db.add(
            GuestSession(
                id="gs1", expires_at=now + timedelta(days=1), last_seen_at=now,
                claimed_by_user_id=user_id,
            )
        )
        await db.commit()


def _install_fakes(monkeypatch) -> tuple[_FakeSessions, _FakeRedis]:
    sessions = _FakeSessions()
    redis = _FakeRedis(
        {
            b"sess:s1": json.dumps({"user_id": "u1"}).encode(),
            b"sess:s2": json.dumps({"user_id": "u2"}).encode(),
        }
    )
    monkeypatch.setattr(auth_service_module, "get_session_store", lambda: sessions)
    monkeypatch.setattr(auth_service_module, "get_redis", lambda: redis)
    monkeypatch.setattr(auth_service_module, "redis_key_prefix", lambda _ns: "sess:")
    return sessions, redis


@pytest.mark.asyncio
async def test_wrong_password_leaves_the_account_untouched(maker, monkeypatch):
    await _seed_user(maker)
    _install_fakes(monkeypatch)
    async with maker() as db:
        with pytest.raises(AppError) as raised:
            await AuthService(db).delete_account("u1", "wrong")
        assert raised.value.code == "invalid_password"
    async with maker() as db:
        assert await db.get(User, "u1") is not None
        assert await db.get(Profile, "p1") is not None


@pytest.mark.asyncio
async def test_admin_accounts_cannot_self_delete(maker, monkeypatch):
    await _seed_user(maker, role="admin")
    _install_fakes(monkeypatch)
    async with maker() as db:
        with pytest.raises(ForbiddenError):
            await AuthService(db).delete_account("u1", PASSWORD)


@pytest.mark.asyncio
async def test_deletion_removes_owned_rows_and_anonymizes_ledgers(maker, monkeypatch):
    await _seed_user(maker)
    sessions, _redis = _install_fakes(monkeypatch)

    async with maker() as db:
        await AuthService(db).delete_account("u1", PASSWORD)

    async with maker() as db:
        assert await db.get(User, "u1") is None
        assert await db.get(Profile, "p1") is None
        for model, row_id in (
            (Job, "j1"),
            (MockSession, "ms1"),
            (InterviewQuestion, "iq1"),
            (Application, "app1"),
            (OfferTrack, "offer1"),
            (ExportJob, "exp1"),
            (PushToken, "push_1"),
            (FeedbackThread, "ft1"),
            (FeedbackMessage, "fm1"),
            (AgentSession, "as1"),
            (AgentTrace, "at1"),
            (PasswordResetToken, "pr1"),
        ):
            assert await db.get(model, row_id) is None, model.__name__
        assert (
            await db.execute(
                select(MockFullRunQuota).where(MockFullRunQuota.user_id == "u1")
            )
        ).scalars().all() == []
        assert (
            await db.execute(select(MediaUpload).where(MediaUpload.actor_id == "u1"))
        ).scalars().all() == []

        pseudonym = _anonymized_user_id("u1")
        ledger = await db.get(MembershipLedger, "ml1")
        assert ledger is not None and ledger.user_id == pseudonym
        code = await db.get(RedeemCode, "rc1")
        assert code is not None and code.redeemed_by_user_id == pseudonym
        audit = await db.get(AdminAuditLog, "al1")
        assert audit is not None and audit.actor_user_id == pseudonym

        llm = await db.get(LlmCall, "llm1")
        assert llm is not None
        assert llm.user_id == pseudonym
        assert llm.profile_id is None
        assert llm.prompt_text is None and llm.response_text is None
        assert llm.reasoning_text is None

        guest = await db.get(GuestSession, "gs1")
        assert guest is not None and guest.claimed_by_user_id is None

    assert sessions.revoked == ["s1"]  # the other user's session was left alone


@pytest.mark.asyncio
async def test_deletion_removes_the_accounts_stored_blobs(maker, monkeypatch, fake_storage):
    """Rows and blobs both go: the source file, the export and the upload object.

    The three keys come from the three real columns (`ProfileSource.storage_key`,
    `ExportJob.storage_key`, `MediaUpload.object_key`), read before the rows are
    deleted — reading them afterwards would enumerate nothing.
    """
    await _seed_user(maker)
    _install_fakes(monkeypatch)

    async with maker() as db:
        await AuthService(db).delete_account("u1", PASSWORD)

    assert sorted(fake_storage.deleted) == ["export-key", "k1", "profile-key"]


@pytest.mark.asyncio
async def test_a_failed_blob_delete_does_not_undo_the_account_deletion(
    maker, monkeypatch, fake_storage
):
    """Storage is best-effort: one failed object must not resurrect the account."""
    fake_storage.fail = {"k1"}
    await _seed_user(maker)
    _install_fakes(monkeypatch)

    async with maker() as db:
        await AuthService(db).delete_account("u1", PASSWORD)

    assert sorted(fake_storage.attempted) == ["export-key", "k1", "profile-key"]
    assert sorted(fake_storage.deleted) == ["export-key", "profile-key"]
    async with maker() as db:
        assert await db.get(User, "u1") is None
        assert await db.get(Profile, "p1") is None


@pytest.mark.asyncio
async def test_a_second_delete_reports_the_session_as_invalid(maker, monkeypatch):
    await _seed_user(maker)
    _install_fakes(monkeypatch)
    async with maker() as db:
        await AuthService(db).delete_account("u1", PASSWORD)
    async with maker() as db:
        with pytest.raises(AuthError):
            await AuthService(db).delete_account("u1", PASSWORD)


@pytest.mark.asyncio
async def test_the_route_deletes_the_account_and_clears_the_session_cookie(maker, monkeypatch):
    await _seed_user(maker)
    sessions, _redis = _install_fakes(monkeypatch)

    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")

    async def _db():
        async with maker() as db:
            yield db

    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[require_user] = lambda: UserActor(user_id="u1", session_id="s1")

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://fixture"
    ) as client:
        response = await client.request(
            "DELETE", "/api/v1/auth/account", json={"password": PASSWORD}
        )

    assert response.status_code == 204
    assert "jc_session=" in (response.headers.get("set-cookie") or "")
    assert sessions.revoked == ["s1"]
    async with maker() as db:
        assert await db.get(User, "u1") is None

