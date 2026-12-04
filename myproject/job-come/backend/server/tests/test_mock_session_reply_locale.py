"""The mock session's reply language is a persisted fact, not a transient extra.

B7: the reviewer used to read the language only from `coverage`, which is written
by a turn and absent on a session that has just been created. The column makes
the creation-time choice survive to the reviewer; the coverage key remains a
fallback for rows that predate the column (the migration backfills those to the
schema default, which carries no information).
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from agentkit.web.auth import UserActor
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import jc.models  # noqa: F401 — registers every table on Base.metadata
from jc.agent import subtask
from jc.db.base import Base
from jc.models.interview import MockSession
from jc.models.profile import Profile
from jc.models.user import User
from jc.schemas.coach import MockSessionCreateRequest
from jc.services import interview_reviewer
from jc.services.interview_service import InterviewService
from reviewer_agent_fake import FakeClientFactory, FakeReviewerAgent


@pytest.fixture
async def maker(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/reply_locale.sqlite")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db:
        db.add(User(id="u1", email="u1@example.test", password_hash="x", role="user"))
        await db.flush()
        db.add(Profile(id="p1", user_id="u1", owner_kind="user", payload={}, version=1))
        await db.commit()
    yield factory
    await engine.dispose()


def _session(session_id: str, **overrides) -> MockSession:
    values = {
        "id": session_id,
        "profile_id": "p1",
        "user_id": "u1",
        "mode": "full",
        "question_ids": [],
        "bank_draw_count": 0,
        "generated_count": 0,
        "status": "completed",
        "started_at": datetime.now(UTC),
    }
    values.update(overrides)
    return MockSession(**values)


@pytest.mark.asyncio
async def test_new_session_defaults_to_the_canonical_chinese_locale(maker):
    async with maker() as db:
        db.add(_session("ms_default"))
        await db.commit()
        row = await db.get(MockSession, "ms_default")
        assert row.reply_locale == "zh-CN"


@pytest.mark.asyncio
async def test_creation_persists_the_normalized_request_locale(maker):
    async with maker() as db:
        request = MockSessionCreateRequest(
            profile_id="p1",
            mode="warmup",
            kind="warmup",
            level="mid",
            reply_locale="ja",
        )
        assert request.reply_locale == "ja-JP"
        response = await InterviewService(db).create_mock_session(
            actor=UserActor(user_id="u1", session_id="sess_test"),
            body=request,
        )
        row = await db.get(MockSession, response.id)
        assert row.reply_locale == "ja-JP"


def _use_reviewer(monkeypatch, maker) -> FakeReviewerAgent:
    agent = FakeReviewerAgent(maker, report=None)
    monkeypatch.setattr(subtask, "get_deerflow_client", FakeClientFactory(agent))
    return agent


@pytest.mark.asyncio
async def test_reviewer_prefers_the_sessions_non_default_locale(maker, monkeypatch):
    async with maker() as db:
        db.add(_session("ms_en", reply_locale="en-US", coverage={"reply_locale": "ja"}))
        await db.commit()

    agent = _use_reviewer(monkeypatch, maker)
    async with maker() as db:
        await interview_reviewer.review_session(
            db, user_id="u1", profile_id="p1", mock_session_id="ms_en"
        )
    assert agent.runs[0]["metadata"].extra["reply_locale"] == "en-US"


@pytest.mark.asyncio
async def test_reviewer_falls_back_to_coverage_when_the_column_holds_the_default(
    maker, monkeypatch
):
    # A row the migration backfilled to zh-CN keeps its real language only in
    # coverage; the reviewer must not overwrite it with the backfill default.
    async with maker() as db:
        db.add(_session("ms_legacy", coverage={"reply_locale": "ja"}))
        await db.commit()

    agent = _use_reviewer(monkeypatch, maker)
    async with maker() as db:
        await interview_reviewer.review_session(
            db, user_id="u1", profile_id="p1", mock_session_id="ms_legacy"
        )
    assert agent.runs[0]["metadata"].extra["reply_locale"] == "ja-JP"
