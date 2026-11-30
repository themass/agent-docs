"""Tests for ``scripts/jc-purge.py`` — the operational test-account purge.

Two documented production defects (``docs/operations/CURSOR-TEST-RESULT-2026-11-24.md``
"测试工具自身的问题" item 1, and ``CURSOR-TEST-RESULT-2026-11-19-R3.md`` 清理终态) are
regression-pinned here:

1. the old script awaited the *synchronous* ``ObjectStore.delete_object`` and all 11
   object deletes died with ``TypeError`` (``OBJ_DELETED 0``). The fake store below is
   synchronous exactly like the real one — awaiting its return raises — so a regression
   to ``await store.delete_object(...)`` fails here instead of in production.
2. an earlier purge aborted on a guessed ``id`` column of ``jc_media_upload`` (its PK is
   ``object_key``). Every column exercised here comes from the real SQLAlchemy models,
   run against a real schema with ``PRAGMA foreign_keys=ON``, so a guessed column or an
   FK-unsafe delete order fails at execution, not on the server.

Everything runs on ``tmp_path`` SQLite: no network, no real DSN (only the fake strings
built below), and the DSN must never appear in purge output.
"""

from __future__ import annotations

import importlib.util
import os
import sys
import types
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

# The suite's conftest sets this already; setting it here too keeps this file valid when
# pytest is started against a different rootdir. Without it, importing a scripts/*.py that
# calls ``ensure_project_env()`` would ``os.execv`` the pytest process away.
os.environ.setdefault("JC_BOOTSTRAP_SKIP_REEXEC", "1")

import jc.models  # noqa: E402,F401 — registers every table on Base.metadata
from jc.db.base import Base  # noqa: E402
from jc.models.agent import AgentSession  # noqa: E402
from jc.models.agent_trace import AgentTrace  # noqa: E402
from jc.models.feedback import FeedbackMessage, FeedbackThread  # noqa: E402
from jc.models.guest import PasswordResetToken  # noqa: E402
from jc.models.interview import (  # noqa: E402
    AnswerAttempt,
    Application,
    InterviewQuestion,
    InterviewRecord,
    MockSession,
    OfferTrack,
)
from jc.models.job import Campaign, Job  # noqa: E402
from jc.models.llm_call import LlmCall, LlmCallAttempt  # noqa: E402
from jc.models.media_upload import MediaUpload  # noqa: E402
from jc.models.membership import MembershipLedger, RedeemCode  # noqa: E402
from jc.models.mock_quota import MockFullRunQuota  # noqa: E402
from jc.models.profile import Profile, ProfileSource  # noqa: E402
from jc.models.profile_patch_confirm import ProfilePatchConfirm  # noqa: E402
from jc.models.profile_snapshot import ProfileSnapshot  # noqa: E402
from jc.models.resume import ExportJob, ResumeDraft  # noqa: E402
from jc.models.user import User, UserMeta  # noqa: E402

_PURGE_SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "jc-purge.py"


def _make_lib_importable() -> None:
    """Give the script its ``lib.bootstrap`` — or a no-op stand-in when absent.

    The script does ``from lib.bootstrap import ensure_project_env`` (the convention
    ``scripts/README.md`` states and ``prune_llm_log.py`` follows) after putting its own
    directory on ``sys.path``. In a full checkout that resolves to the real module. A
    partial checkout — this session's worktree holds only the files under test — has no
    ``scripts/lib``, so a no-op is registered instead: what ``ensure_project_env()``
    guarantees (right interpreter, ``backend/server/src`` on ``sys.path``) is already true
    of the pytest process, and the re-exec it performs is suppressed by
    ``JC_BOOTSTRAP_SKIP_REEXEC`` above.
    """
    script_dir = str(_PURGE_SCRIPT.parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    try:
        import lib.bootstrap  # noqa: F401 — real module present, nothing to do
    except ModuleNotFoundError:
        lib = types.ModuleType("lib")
        bootstrap = types.ModuleType("lib.bootstrap")
        bootstrap.ensure_project_env = lambda: None  # type: ignore[attr-defined]
        lib.bootstrap = bootstrap  # type: ignore[attr-defined]
        sys.modules["lib"] = lib
        sys.modules["lib.bootstrap"] = bootstrap


def _load_purge_module():
    _make_lib_importable()
    spec = importlib.util.spec_from_file_location("jc_purge_script", _PURGE_SCRIPT)
    assert spec and spec.loader, f"purge script missing at {_PURGE_SCRIPT}"
    module = importlib.util.module_from_spec(spec)
    # Registered before exec: `@dataclass` resolves annotations through
    # ``sys.modules[cls.__module__]``, which is still absent mid-exec otherwise.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


purge = _load_purge_module()

NOW = datetime(2026, 11, 30, 12, 0, 0, tzinfo=UTC)

#: Every user-owned table the purge claims to cover, by real ``__tablename__``.
COVERED_TABLES = [
    "jc_user",
    "jc_user_meta",
    "jc_password_reset",
    "jc_profile",
    "jc_profile_source",
    "jc_profile_snapshot",
    "jc_job",
    "jc_campaign",
    "jc_resume_draft",
    "jc_export_job",
    "jc_interview_record",
    "jc_interview_question",
    "jc_answer_attempt",
    "jc_mock_session",
    "jc_mock_full_run_quota",
    "jc_application",
    "jc_offer_track",
    "jc_agent_session",
    "jc_agent_trace",
    "jc_profile_patch_confirm",
    "jc_llm_call",
    "jc_llm_call_attempt",
    "jc_media_upload",
    "jc_feedback_thread",
    "jc_feedback_message",
    "jc_membership_ledger",
    "jc_redeem_code",
]


@pytest.fixture
async def sessions(tmp_path):
    """Real schema, FK enforcement on — the cascade order has to stand on its own."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/purge.sqlite")

    @event.listens_for(engine.sync_engine, "connect")
    def _fk_on(dbapi_con, _record):  # pragma: no cover - driver-level hook
        dbapi_con.execute("PRAGMA foreign_keys=ON")

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


async def _seed_account(db, uid: str, email: str, *, role: str = "user") -> None:
    """One row of every user-owned shape the purge claims to cover.

    Inserted in dependency groups with a ``flush()`` between them. Several tables
    (``jc_agent_trace``, ``jc_interview_question``, ``jc_answer_attempt``) carry a real FK
    column but deliberately no ORM relationship, so SQLAlchemy's unit of work has no
    mapper edge to order them by and would otherwise insert a child before its parent and
    trip ``FOREIGN KEY constraint failed`` with ``PRAGMA foreign_keys=ON``. Production
    writers get this ordering from the service layer; a fixture has to ask for it.
    """
    # 1. account
    db.add(User(id=uid, email=email, password_hash="hashed-never-printed", role=role))
    await db.flush()

    # 2. profile (referenced by user_meta.active_profile_id, so UserMeta lands later)
    db.add(Profile(id=f"pf_{uid}", user_id=uid, owner_kind="user"))
    await db.flush()

    # 3. direct children of user / profile
    db.add(UserMeta(user_id=uid))
    db.add(
        PasswordResetToken(id=f"pr_{uid}", user_id=uid, token_hash="hash", expires_at=NOW)
    )
    db.add(
        ProfileSource(
            id=f"ps_{uid}",
            profile_id=f"pf_{uid}",
            file_name="resume.pdf",
            storage_key=f"jc/prod/profiles/{uid}/source/resume.pdf",
        )
    )
    db.add(
        ProfileSnapshot(
            id=f"pv_{uid}",
            profile_id=f"pf_{uid}",
            version_after=2,
            source="intake",
            payload={},
        )
    )
    db.add(
        Job(id=f"jb_{uid}", profile_id=f"pf_{uid}", company="c", title="t", raw_text="x")
    )
    db.add(Campaign(id=f"cp_{uid}", profile_id=f"pf_{uid}"))
    db.add(
        MockSession(
            id=f"ms_{uid}",
            profile_id=f"pf_{uid}",
            user_id=uid,
            mode="full",
            started_at=NOW,
            report={"text": "report body"},
        )
    )
    db.add(
        InterviewRecord(
            id=f"ir_{uid}",
            profile_id=f"pf_{uid}",
            company="c",
            role_title="t",
            round="1",
            type="tech",
            interview_date=NOW.date(),
        )
    )
    db.add(
        AgentSession(
            id=f"as_{uid}", user_id=uid, deerflow_thread_id="th", profile_id=f"pf_{uid}"
        )
    )
    db.add(LlmCall(id=f"lc_{uid}", user_id=uid, scenario="s", caller="c", status="ok"))
    db.add(FeedbackThread(id=f"ft_{uid}", user_id=uid, title="t", last_message_at=NOW))
    db.add(
        ExportJob(
            id=f"ej_{uid}",
            user_id=uid,
            profile_id=f"pf_{uid}",
            format="pdf",
            storage_key=f"jc/prod/exports/{uid}/resume.pdf",
        )
    )
    # Media rows: `actor_id` is not a FK, so ownership is by actor, never by join.
    # Both of this actor's rows belong to the target and must go; another actor's row
    # must not.
    db.add(
        MediaUpload(
            object_key=f"jc/prod/uploads/{uid}/old.png",
            actor_id=uid,
            actor_kind="user",
            scene="chat",
            content_type="image/png",
            declared_size=1,
            state="bound",
            expires_at=NOW,
            created_at=NOW - timedelta(days=3),
        )
    )
    db.add(
        MediaUpload(
            object_key=f"jc/prod/uploads/{uid}/issued.png",
            actor_id=uid,
            actor_kind="user",
            scene="chat",
            content_type="image/png",
            declared_size=1,
            state="issued",
            expires_at=NOW,
            created_at=NOW - timedelta(minutes=5),
        )
    )
    # Membership: the account redeemed a code, which wrote a ledger row.
    db.add(
        RedeemCode(
            id=f"rc_{uid}",
            code=f"CODE_{uid}",
            batch_id="b",
            plan="vip",
            duration_days=30,
            status="redeemed",
            created_by="admin",
            redeemed_by_user_id=uid,
            redeemed_at=NOW,
        )
    )
    await db.flush()

    # 4. rows that reference group 3's rows
    db.add(
        ResumeDraft(
            id=f"rd_{uid}",
            profile_id=f"pf_{uid}",
            profile_version=1,
            template_id="tpl",
            sections={},
        )
    )
    db.add(
        Application(
            id=f"ap_{uid}", job_id=f"jb_{uid}", profile_id=f"pf_{uid}", user_id=uid
        )
    )
    db.add(
        OfferTrack(
            id=f"ot_{uid}",
            job_id=f"jb_{uid}",
            profile_id=f"pf_{uid}",
            user_id=uid,
            type="offer",
            stage="received",
        )
    )
    db.add(
        InterviewQuestion(
            id=f"iq_{uid}",
            profile_id=f"pf_{uid}",
            stem="q",
            question_type="tech",
            interview_record_id=f"ir_{uid}",
        )
    )
    db.add(MockFullRunQuota(user_id=uid, month="2026-11", session_id=f"ms_{uid}"))
    db.add(
        LlmCallAttempt(
            id=f"la_{uid}", call_id=f"lc_{uid}", attempt_index=1, model="m", status="ok"
        )
    )
    db.add(FeedbackMessage(id=f"fm_{uid}", thread_id=f"ft_{uid}", role="user", body="b"))
    db.add(
        AgentTrace(
            id=f"at_{uid}",
            session_id=f"as_{uid}",
            seq=1,
            event_type="message",
            role="user",
            payload={},
        )
    )
    db.add(
        ProfilePatchConfirm(
            id=f"pc_{uid}",
            session_id=f"as_{uid}",
            user_id=uid,
            profile_id=f"pf_{uid}",
            patch={},
            preview={},
        )
    )
    db.add(
        MembershipLedger(
            id=f"ml_{uid}",
            user_id=uid,
            source="redeem",
            redeem_code_id=f"rc_{uid}",
            days=30,
            starts_at=NOW,
            ends_at=NOW + timedelta(days=30),
        )
    )
    await db.flush()

    # 5. the leaf under interview_question (its FK has no relationship either)
    db.add(
        AnswerAttempt(
            id=f"aa_{uid}",
            question_id=f"iq_{uid}",
            profile_id=f"pf_{uid}",
            user_answer="a",
            mock_session_id=f"ms_{uid}",
        )
    )

    # An upload belonging to a different actor: seeded after the account's own rows so
    # the "must never be touched" assertion has something real to protect. Keyed per
    # seeded account so seeding twice does not collide on the primary key.
    db.add(
        MediaUpload(
            object_key=f"jc/prod/uploads/keep-{uid}/keep.png",
            actor_id="usr_other",
            actor_kind="user",
            scene="chat",
            content_type="image/png",
            declared_size=1,
            state="bound",
            expires_at=NOW,
            created_at=NOW - timedelta(days=3),
        )
    )
    await db.commit()


class _FakeStore:
    """Stands in for the object store: ``delete_object`` is SYNC, like the real one.

    The 2026-11-24 failure was ``await store.delete_object(key)`` — awaiting ``None``
    raises ``TypeError``. Keeping this method synchronous is what makes that bug fail
    the test rather than pass silently.
    """

    def __init__(self) -> None:
        self.deleted: list[str] = []

    def delete_object(self, key: str) -> None:
        self.deleted.append(key)


# --- reject side -------------------------------------------------------------

FAKE_DSN = "postgresql+psycopg://jcuser:secret-hunter@10.0.0.7:5432/jc_staging"


def test_wrong_database_is_refused_and_names_it_without_credentials():
    with pytest.raises(purge.PurgeAbort) as exc:
        purge.assert_database_identity(FAKE_DSN, "job_come")
    msg = str(exc.value)
    assert "jc_staging" in msg  # says which database was actually found
    assert "secret-hunter" not in msg  # never the password
    assert FAKE_DSN not in msg  # never the DSN itself


def test_missing_db_flag_is_refused():
    with pytest.raises(purge.PurgeAbort):
        purge.assert_database_identity(FAKE_DSN, "")


def test_wrong_host_is_refused_even_when_db_name_matches():
    with pytest.raises(purge.PurgeAbort) as exc:
        purge.assert_database_identity(FAKE_DSN, "10.9.9.9/jc_staging")
    assert "secret-hunter" not in str(exc.value)


def test_matching_database_passes_and_names_it_without_credentials():
    identity = purge.assert_database_identity(FAKE_DSN, "jc_staging")
    assert "jc_staging" in identity
    assert "secret-hunter" not in identity


async def test_patterns_that_match_nothing_delete_nothing(sessions):
    async with sessions() as db:
        await _seed_account(db, "usr_real", "real.user@example.test")
        targets = await purge.select_targets(db, ["cursor-r%", "g12-verify%"])
        assert targets == []
        assert await db.scalar(select(func.count()).select_from(User)) == 1


async def test_non_matching_account_never_becomes_a_target(sessions):
    async with sessions() as db:
        await _seed_account(db, "usr_real", "real.user@example.test")
        await _seed_account(db, "usr_cursor_r1", "cursor-r1-1795047652@sspacee.com")
        targets = await purge.select_targets(db, ["cursor-r%"])
        assert [t.email for t in targets] == ["cursor-r1-1795047652@sspacee.com"]


async def test_admin_account_can_never_be_a_pattern_target(sessions):
    async with sessions() as db:
        await _seed_account(db, "usr_cursor_admin", "cursor-r9@sspacee.com", role="admin")
        with pytest.raises(purge.PurgeAbort):
            await purge.select_targets(db, ["cursor-r%"])
        # Nothing was deleted on the way to the refusal.
        assert await db.scalar(select(func.count()).select_from(User)) == 1


async def test_empty_pattern_list_is_refused():
    with pytest.raises(purge.PurgeAbort):
        purge.validate_patterns([])


# --- pass side ---------------------------------------------------------------


async def test_purge_plan_covers_every_user_owned_table(sessions):
    async with sessions() as db:
        await _seed_account(db, "usr_cursor_r2", "cursor-r2-1@sspacee.com")
        targets = await purge.select_targets(db, ["cursor-r%"])
        bundle = await purge.gather_ids(db, targets)
        labels = {step.table for step in purge.build_plan(bundle)}
        assert set(COVERED_TABLES) <= labels


def test_purge_plan_orders_children_before_parents():
    """Deletes may not lean on DB cascades: every child table precedes its parent."""
    bundle = purge.IdBundle(
        user_ids=["u"],
        profile_ids=["p"],
        agent_session_ids=["s"],
        llm_call_ids=["c"],
        mock_session_ids=["m"],
        interview_record_ids=["r"],
        interview_question_ids=["q"],
        feedback_thread_ids=["f"],
    )
    order = [step.table for step in purge.build_plan(bundle)]
    position = {table: i for i, table in enumerate(order)}
    for child, parent in [
        ("jc_agent_trace", "jc_agent_session"),
        ("jc_profile_patch_confirm", "jc_agent_session"),
        ("jc_llm_call_attempt", "jc_llm_call"),
        ("jc_answer_attempt", "jc_interview_question"),
        ("jc_interview_question", "jc_interview_record"),
        ("jc_answer_attempt", "jc_mock_session"),
        ("jc_interview_record", "jc_profile"),
        ("jc_profile_source", "jc_profile"),
        ("jc_profile_snapshot", "jc_profile"),
        ("jc_resume_draft", "jc_profile"),
        ("jc_mock_session", "jc_profile"),
        ("jc_agent_session", "jc_user"),
        ("jc_profile", "jc_user"),
        ("jc_user_meta", "jc_user"),
    ]:
        assert position[child] < position[parent], f"{child} must go before {parent}"


async def test_apply_deletes_everything_for_matching_accounts_only(sessions):
    async with sessions() as db:
        await _seed_account(db, "usr_cursor_r1", "cursor-r1-1@sspacee.com")
        await _seed_account(db, "usr_real", "real.user@example.test")
        targets = await purge.select_targets(db, ["cursor-r%"])
        bundle = await purge.gather_ids(db, targets)
        plan = purge.build_plan(bundle)
        deleted = await purge.execute_plan(db, plan)

        assert sum(deleted.values()) > 0
        # Every table in the plan is empty for the target ids afterwards.
        assert await purge.count_leftovers(db, plan) == {}

        # Media rows for the target all go, including the still-issued one; the
        # untouched account's rows and another actor's guard row survive. Checked by
        # `actor_id`, not by substring, because a surviving key legitimately carries the
        # target's id in its path segment.
        media_left = (
            await db.execute(select(MediaUpload.actor_id, MediaUpload.object_key))
        ).all()
        by_actor: dict[str, list[str]] = {}
        for actor, key in media_left:
            by_actor.setdefault(actor, []).append(key)
        assert "usr_cursor_r1" not in by_actor
        assert sorted(by_actor.get("usr_real", [])) == [
            "jc/prod/uploads/usr_real/issued.png",
            "jc/prod/uploads/usr_real/old.png",
        ]
        assert sorted(by_actor.get("usr_other", [])) == [
            "jc/prod/uploads/keep-usr_cursor_r1/keep.png",
            "jc/prod/uploads/keep-usr_real/keep.png",
        ]

        # The untouched account keeps everything.
        assert await db.scalar(
            select(func.count()).select_from(AgentSession).where(
                AgentSession.user_id == "usr_real"
            )
        ) == 1
        assert await db.scalar(
            select(func.count()).select_from(Profile).where(Profile.user_id == "usr_real")
        ) == 1
        assert await db.scalar(
            select(func.count()).select_from(MockSession).where(
                MockSession.user_id == "usr_real"
            )
        ) == 1


async def test_dry_run_counts_without_deleting(sessions):
    async with sessions() as db:
        await _seed_account(db, "usr_cursor_r1", "cursor-r1-1@sspacee.com")
        targets = await purge.select_targets(db, ["cursor-r%"])
        bundle = await purge.gather_ids(db, targets)
        plan = purge.build_plan(bundle)
        counts = await purge.count_plan(db, plan)
        assert counts["jc_agent_trace"] == 1
        assert counts["jc_mock_session"] == 1
        assert counts["jc_llm_call_attempt"] == 1
        assert counts["jc_media_upload"] == 2  # both of this actor's rows
        # A dry run changes nothing.
        assert await db.scalar(select(func.count()).select_from(User)) == 1


async def test_output_never_leaks_dsn_or_password_hash(sessions):
    async with sessions() as db:
        await _seed_account(db, "usr_cursor_r1", "cursor-r1-1@sspacee.com")
        targets = await purge.select_targets(db, ["cursor-r%"])
        bundle = await purge.gather_ids(db, targets)
        text = "\n".join(
            purge.format_plan(
                targets,
                await purge.count_plan(db, purge.build_plan(bundle)),
                await purge.collect_object_keys(db, bundle),
                identity=purge.assert_database_identity(FAKE_DSN, "jc_staging"),
                apply=False,
            )
        )
        assert "postgresql+psycopg" not in text
        assert "secret-hunter" not in text
        assert "hashed-never-printed" not in text
        assert "cursor-r1-1@sspacee.com" in text


async def test_object_keys_are_planned_and_deleted_through_the_sync_store(sessions):
    async with sessions() as db:
        await _seed_account(db, "usr_cursor_r1", "cursor-r1-1@sspacee.com")
        targets = await purge.select_targets(db, ["cursor-r%"])
        bundle = await purge.gather_ids(db, targets)
        keys = await purge.collect_object_keys(db, bundle)

        assert "jc/prod/profiles/usr_cursor_r1/source/resume.pdf" in keys
        assert "jc/prod/exports/usr_cursor_r1/resume.pdf" in keys
        assert "jc/prod/uploads/usr_cursor_r1/old.png" in keys
        assert "jc/prod/uploads/usr_cursor_r1/issued.png" in keys
        assert "jc/prod/uploads/keep-usr_cursor_r1/keep.png" not in keys

        store = _FakeStore()
        deleted, failed = await purge.delete_objects(store, keys)
        assert failed == []
        assert sorted(deleted) == sorted(keys)
        assert sorted(store.deleted) == sorted(keys)


# --- end to end through the script's own orchestration -----------------------


def _wire(monkeypatch: pytest.MonkeyPatch, sessions_factory, store: _FakeStore) -> None:
    """Point the script's three outside-world seams at the SQLite test database.

    ``_run`` reads its DSN, session factory and object store through module-level
    functions precisely so this is possible without a configured ``JC_DATABASE_URL``:
    ``jc.db.session`` would otherwise build a real engine at import time.
    """
    monkeypatch.setattr(purge, "_database_url", lambda: FAKE_DSN)
    monkeypatch.setattr(purge, "_session_factory", lambda: sessions_factory)
    monkeypatch.setattr(purge, "_object_store", lambda: store)


async def test_run_dry_run_refuses_wrong_database(monkeypatch, sessions):
    _wire(monkeypatch, sessions, _FakeStore())
    with pytest.raises(purge.PurgeAbort):
        await purge._run(["cursor-r%"], "job_come", apply=False)


async def test_run_dry_run_changes_nothing(monkeypatch, sessions, capsys):
    async with sessions() as db:
        await _seed_account(db, "usr_cursor_r1", "cursor-r1-1@sspacee.com")

    store = _FakeStore()
    _wire(monkeypatch, sessions, store)
    code = await purge._run(["cursor-r%"], "jc_staging", apply=False)

    assert code == 0
    out = capsys.readouterr().out
    assert "dry run: nothing changed" in out
    assert "jc_agent_trace: 1" in out
    assert store.deleted == []  # nothing reached the object store

    async with sessions() as db:
        assert await db.scalar(select(func.count()).select_from(User)) == 1
        assert await db.scalar(select(func.count()).select_from(AgentTrace)) == 1


async def test_run_apply_removes_rows_and_objects_then_verifies(
    monkeypatch, sessions, capsys
):
    async with sessions() as db:
        await _seed_account(db, "usr_cursor_r1", "cursor-r1-1@sspacee.com")
        await _seed_account(db, "usr_real", "real.user@example.test")

    store = _FakeStore()
    _wire(monkeypatch, sessions, store)
    code = await purge._run(["cursor-r%"], "jc_staging", apply=True)

    assert code == 0
    out = capsys.readouterr().out
    assert "VERIFY ok" in out
    assert "secret-hunter" not in out  # the DSN the seams handed in, never printed
    assert "hashed-never-printed" not in out

    async with sessions() as db:
        assert await db.scalar(select(func.count()).select_from(User)) == 1
        survivor = await db.scalar(
            select(func.count()).select_from(AgentSession).where(
                AgentSession.user_id == "usr_real"
            )
        )
        assert survivor == 1
        # Every blob the target owned went through the sync store, off the loop.
        assert "jc/prod/uploads/usr_cursor_r1/old.png" in store.deleted
        assert "jc/prod/exports/usr_cursor_r1/resume.pdf" in store.deleted
        assert "jc/prod/uploads/usr_real/old.png" not in store.deleted


async def test_run_apply_reports_object_delete_failures_instead_of_hiding_them(
    monkeypatch, sessions, capsys
):
    class _BrokenStore:
        def delete_object(self, key: str) -> None:  # sync, like the real one
            raise RuntimeError("bucket unreachable")

    async with sessions() as db:
        await _seed_account(db, "usr_cursor_r1", "cursor-r1-1@sspacee.com")

    _wire(monkeypatch, sessions, _BrokenStore())
    code = await purge._run(["cursor-r%"], "jc_staging", apply=True)

    # Rows are gone and verified, so the run still exits 0; the object failures are
    # surfaced explicitly rather than swallowed, and the media GC sweep can finish the job.
    assert code == 0
    out = capsys.readouterr().out
    assert "object delete failed:" in out
    assert "objects deleted: 0 /" in out
