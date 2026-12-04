"""Tests for reply_locale normalization, language instructions, coach_task, schema validation, and email localization."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import jc.models  # noqa: F401
from jc.agent import subtask, turn
from jc.agent.coach_task import wrap_coach_mock_message
from jc.agent.reply_locale import (
    DEFAULT_REPLY_LOCALE,
    SUPPORTED_REPLY_LOCALES,
    normalize_reply_locale,
    reply_language_instruction,
    short_reply_language_rule,
)
from jc.agent.turn import TurnContext
from jc.db.base import Base
from jc.models.interview import MockSession
from jc.models.profile import Profile
from jc.models.user import User
from jc.schemas.agent import AgentMessageRequest
from jc.schemas.auth import UpdateAccountRequest
from jc.services import email_service as email_module
from jc.services import interview_reviewer
from reviewer_agent_fake import FakeClientFactory, FakeReviewerAgent


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, "zh-CN"),
        ("", "zh-CN"),
        ("zh", "zh-CN"),
        ("zh-CN", "zh-CN"),
        ("zh_CN", "zh-CN"),
        ("zh-Hans", "zh-CN"),
        ("zh-TW", "zh-TW"),
        ("zh_tw", "zh-TW"),
        ("zh-HK", "zh-TW"),
        ("zh-Hant", "zh-TW"),
        ("en", "en-US"),
        ("en-US", "en-US"),
        ("en-GB", "en-US"),
        ("en_AU", "en-US"),
        ("ja", "ja-JP"),
        ("ja-JP", "ja-JP"),
        ("ko", "ko-KR"),
        ("ko-KR", "ko-KR"),
        ("fr", "fr-FR"),
        ("fr-FR", "fr-FR"),
        ("fr-CA", "fr-FR"),
        ("es", "es-ES"),
        ("es-ES", "es-ES"),
        ("es-MX", "es-ES"),
        ("de", "de-DE"),
        ("de-DE", "de-DE"),
        ("unknown", "zh-CN"),
        ("xx-YY", "zh-CN"),
    ],
)
def test_normalize_reply_locale(raw: str | None, expected: str) -> None:
    assert normalize_reply_locale(raw) == expected
    assert expected in SUPPORTED_REPLY_LOCALES


@pytest.mark.parametrize("locale", SUPPORTED_REPLY_LOCALES)
def test_reply_language_instruction_and_short_rule_for_all_supported_locales(locale: str) -> None:
    inst = reply_language_instruction(locale)
    short = short_reply_language_rule(locale)
    assert inst and isinstance(inst, str)
    assert short and isinstance(short, str)
    if locale != DEFAULT_REPLY_LOCALE:
        assert inst != reply_language_instruction(DEFAULT_REPLY_LOCALE)
        assert short != short_reply_language_rule(DEFAULT_REPLY_LOCALE)


def test_wrap_coach_mock_message_respects_reply_locale() -> None:
    zh_msg = wrap_coach_mock_message(
        "Hello",
        profile_id="p1",
        job_id="j1",
        mock_session_id="ms1",
        drawn_stems=[],
        reply_locale="zh-CN",
    )
    assert "只用中文。" in zh_msg

    en_msg = wrap_coach_mock_message(
        "Hello",
        profile_id="p1",
        job_id="j1",
        mock_session_id="ms1",
        drawn_stems=[],
        reply_locale="en-US",
    )
    assert "只用中文。" not in en_msg
    assert "Reply in English only." in en_msg

    ja_msg = wrap_coach_mock_message(
        "こんにちは",
        profile_id="p1",
        job_id="j1",
        mock_session_id="ms1",
        drawn_stems=[],
        reply_locale="ja-JP",
    )
    assert "只用中文。" not in ja_msg
    assert "日本語のみで回答してください。" in ja_msg


@pytest.mark.parametrize(
    ("raw_locale", "canonical"),
    [
        ("en", "en-US"),
        ("en-US", "en-US"),
        ("zh-TW", "zh-TW"),
        ("ja", "ja-JP"),
        ("ko", "ko-KR"),
        ("fr", "fr-FR"),
        ("es", "es-ES"),
        ("de", "de-DE"),
        ("zh", "zh-CN"),
    ],
)
def test_schema_normalizes_reply_locale(raw_locale: str, canonical: str) -> None:
    req = AgentMessageRequest(content="hi", reply_locale=raw_locale)
    assert req.reply_locale == canonical

    acc = UpdateAccountRequest(locale=raw_locale)  # type: ignore[arg-type]
    assert acc.locale == canonical


@pytest.mark.asyncio
async def test_email_service_localization(monkeypatch) -> None:
    sent: list[tuple[str, str, str]] = []

    async def fake_send(self, *, to_email: str, subject: str, body: str) -> None:
        sent.append((to_email, subject, body))

    monkeypatch.setattr(email_module.EmailService, "_send", fake_send)
    svc = email_module.EmailService()

    await svc.send_password_reset(to_email="a@b.test", reset_url="https://x.test/r")
    assert sent[-1][1] == "JC — 重置密码"
    assert "请点击以下链接重置密码" in sent[-1][2]

    await svc.send_password_reset(
        to_email="a@b.test", reset_url="https://x.test/r", locale="en-US"
    )
    assert sent[-1][1] == "JC — Reset Password"
    assert "Please click the link below to reset your password" in sent[-1][2]

    await svc.send_email_verification(
        to_email="a@b.test",
        verify_url="https://x.test/v",
        verification_code="1234",
        locale="en",
    )
    assert sent[-1][1] == "JC — Verify Email"
    assert "1234" in sent[-1][2]


def test_turn_provider_passes_reply_locale_to_coach_mock_message() -> None:
    ctx = TurnContext(
        db=None,
        profiles=None,
        actor=None,
        profile_id="p1",
        job_id="j1",
        ui_context=SimpleNamespace(mock_session_id="ms1"),
        default_skill="coach-mock",
        reply_locale="en-US",
    )
    msg = turn.TURN_PROVIDERS["mock_session"].message(
        ctx, {"mock_session_id": "ms1", "drawn_stems": []}, "coach-mock", "Start"
    )
    assert "Reply in English only." in msg
    assert "只用中文。" not in msg


@pytest.mark.asyncio
async def test_interview_reviewer_forwards_reply_locale_to_subtask(
    tmp_path, monkeypatch
) -> None:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/rev_locale.sqlite")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as db:
        db.add(User(id="u1", email="u1@example.test", password_hash="x", role="user"))
        await db.flush()
        db.add(Profile(id="p1", user_id="u1", owner_kind="user", payload={}, version=1))
        db.add(
            MockSession(
                id="ms1",
                profile_id="p1",
                user_id="u1",
                mode="full",
                question_ids=[],
                bank_draw_count=0,
                generated_count=0,
                status="completed",
                started_at=datetime.now(UTC),
                coverage={"reply_locale": "ja"},
            )
        )
        await db.commit()

    agent = FakeReviewerAgent(maker, report=None)
    monkeypatch.setattr(subtask, "get_deerflow_client", FakeClientFactory(agent))
    async with maker() as db:
        await interview_reviewer.review_session(
            db, user_id="u1", profile_id="p1", mock_session_id="ms1"
        )
    assert agent.runs[0]["metadata"].extra["reply_locale"] == "ja-JP"
    await engine.dispose()

