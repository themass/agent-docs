#!/usr/bin/env python3
"""Delete test accounts — and everything hanging off them — from one named database.

Written after two purge attempts went wrong in production (recorded in
``docs/operations/CURSOR-TEST-RESULT-2026-11-19-R3.md`` and
``docs/operations/CURSOR-TEST-RESULT-2026-11-24.md``):

1. ``agentkit.storage.ObjectStore.delete_object`` (and ``StorageBackend.delete_object``)
   is **synchronous**. The previous script wrote ``await store.delete_object(key)``; all 11
   object deletes died with ``TypeError`` and reported ``OBJ_DELETED 0`` while the DB rows
   were already gone — the worst possible half state. Every object delete here goes through
   ``asyncio.to_thread``, the shape ``services/media_service.py`` already uses (its lines
   328 and 368), and ``tests/test_purge_script.py`` pins it with a store whose
   ``delete_object`` is synchronous like the real one.
2. An earlier purge aborted because it guessed an ``id`` column on ``jc_media_upload``.
   Its primary key is ``object_key``, and it has no FK to the user: ownership is by
   ``actor_id``. Every column and predicate in this file is derived from the SQLAlchemy
   models in ``jc/models``, and the tests run the plan against a real schema with
   ``PRAGMA foreign_keys=ON``.

Safety shape:

* ``--i-know-which-db NAME`` is mandatory and must match the database the DSN in
  ``JC_DATABASE_URL`` actually points at (``dbname``, or ``host/dbname``). The DSN, its
  password and every ``password_hash`` are never printed — only host, port and db name.
* DRY-RUN by default: prints the target accounts, per-table counts and the object keys that
  would be deleted. ``--apply`` deletes.
* A pattern that matches an ``admin`` aborts the run; an empty or match-everything pattern
  is refused before any query.
* Rows go child-before-parent, so the purge never relies on the DB's own ``ON DELETE``
  behaviour. Objects are removed *after* their rows: an object whose row is gone is
  reclaimable by the media GC orphan sweep, while a row pointing at a deleted object is not.

Usage (on the server, as the web user)::

    ./scripts/jc-purge.py --i-know-which-db job_come 'cursor-r%' 'g12-verify%'
    ./scripts/jc-purge.py --i-know-which-db job_come --apply 'cursor-r%'
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

#: ``lib`` sits beside this file. When invoked as ``./scripts/jc-purge.py`` Python already
#: puts the script directory on ``sys.path``; a test that loads this file as a module does
#: not, so insert it here too.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib.bootstrap import ensure_project_env  # noqa: E402

ensure_project_env()

from sqlalchemy import ColumnElement, delete, func, make_url, or_, select  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

import jc.models  # noqa: E402,F401 — registers every table on Base.metadata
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


class PurgeAbort(RuntimeError):
    """Stop before anything is deleted. The message must be safe to print."""


@dataclass(frozen=True)
class Target:
    """One account selected for removal. Carries no password hash."""

    id: str
    email: str


@dataclass
class IdBundle:
    """Every id set the cascade needs, resolved before a single row is deleted."""

    user_ids: list[str] = field(default_factory=list)
    profile_ids: list[str] = field(default_factory=list)
    agent_session_ids: list[str] = field(default_factory=list)
    llm_call_ids: list[str] = field(default_factory=list)
    mock_session_ids: list[str] = field(default_factory=list)
    interview_record_ids: list[str] = field(default_factory=list)
    interview_question_ids: list[str] = field(default_factory=list)
    feedback_thread_ids: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Step:
    """One table's removal: the model, and the ORed predicates that own its rows."""

    table: str
    model: type
    clauses: list[ColumnElement[bool]]

    def counter(self) -> Any:
        return select(func.count()).select_from(self.model).where(or_(*self.clauses))

    def statement(self) -> Any:
        return delete(self.model).where(or_(*self.clauses))


def validate_patterns(patterns: Sequence[str]) -> list[str]:
    """Reject an empty or match-everything pattern list before it reaches the DB."""
    cleaned = [p.strip() for p in patterns if p.strip()]
    if not cleaned:
        raise PurgeAbort(
            "no email pattern given; refusing to run without an explicit ILIKE pattern "
            "(e.g. 'cursor-r%')"
        )
    for pattern in cleaned:
        if pattern in {"%", "%%", "%@%", "_"}:
            raise PurgeAbort(
                f"pattern {pattern!r} would match every account; name the test-account prefix"
            )
    return cleaned


def assert_database_identity(database_url: str, expected: str) -> str:
    """Refuse to touch a database the caller has not named.

    ``expected`` is ``dbname`` or ``host/dbname``. Only host, port and database name reach
    the message and the return value: a DSN printed to a terminal lands in journald and
    shell history with its password attached (see the httpx INFO-log leak rule).
    """
    if not expected.strip():
        raise PurgeAbort(
            "--i-know-which-db is required: pass the database this purge is meant to hit, "
            "e.g. --i-know-which-db job_come"
        )
    try:
        url = make_url(database_url)
    except Exception:  # noqa: BLE001 - the raw value may itself carry a credential
        raise PurgeAbort(
            "JC_DATABASE_URL could not be parsed; refusing to run. Fix the setting, "
            "not the script."
        ) from None

    db_name = url.database or ""
    host = url.host or ""
    want_db, _, want_host = expected.partition("/")
    if want_host and want_host != host:
        raise PurgeAbort(
            f"refusing: --i-know-which-db says host {want_host!r} but JC_DATABASE_URL "
            f"points at host {host!r}, database {db_name!r}"
        )
    if want_db != db_name:
        raise PurgeAbort(
            f"refusing: --i-know-which-db says database {want_db!r} but JC_DATABASE_URL "
            f"points at database {db_name!r} (host {host!r})"
        )
    port = f":{url.port}" if url.port else ""
    return f"{host}{port}/{db_name}"


async def select_targets(db: AsyncSession, patterns: Sequence[str]) -> list[Target]:
    """Accounts whose email matches one of the ILIKE patterns.

    An ``admin`` in the result set aborts the run: the pattern was aimed at test accounts,
    and deleting an administrator is not a mistake a flag undoes.
    """
    cleaned = validate_patterns(patterns)
    predicate = or_(*[User.email.ilike(pattern) for pattern in cleaned])
    rows = (await db.execute(select(User.id, User.email, User.role).where(predicate))).all()
    admins = sorted(email for _uid, email, role in rows if role == "admin")
    if admins:
        raise PurgeAbort(
            f"refusing: the pattern matches admin account(s): {', '.join(admins)}. "
            "Narrow the pattern."
        )
    return [Target(id=uid, email=email) for uid, email, _role in rows]


async def _ids_of(db: AsyncSession, id_column: Any, where: Any) -> list[str]:
    return list((await db.execute(select(id_column).where(where))).scalars().all())


async def gather_ids(db: AsyncSession, targets: Sequence[Target]) -> IdBundle:
    """Resolve the whole cascade up front, so dry-run and --apply describe one snapshot."""
    bundle = IdBundle(user_ids=[t.id for t in targets])
    users = bundle.user_ids
    bundle.profile_ids = await _ids_of(db, Profile.id, Profile.user_id.in_(users))
    bundle.agent_session_ids = await _ids_of(db, AgentSession.id, AgentSession.user_id.in_(users))
    bundle.llm_call_ids = await _ids_of(db, LlmCall.id, LlmCall.user_id.in_(users))
    bundle.mock_session_ids = await _ids_of(db, MockSession.id, MockSession.user_id.in_(users))
    bundle.feedback_thread_ids = await _ids_of(
        db, FeedbackThread.id, FeedbackThread.user_id.in_(users)
    )
    profiles = bundle.profile_ids
    if profiles:
        bundle.interview_record_ids = await _ids_of(
            db, InterviewRecord.id, InterviewRecord.profile_id.in_(profiles)
        )
        bundle.interview_question_ids = await _ids_of(
            db, InterviewQuestion.id, InterviewQuestion.profile_id.in_(profiles)
        )
    return bundle


def build_plan(bundle: IdBundle) -> list[Step]:
    """Child tables before parent tables, so no step depends on a DB cascade firing.

    Predicates use the models' own columns: ``jc_media_upload`` is keyed by ``actor_id``
    (it has no ``id`` column and no user FK — the mismatch that aborted the 2026-11-19
    purge), ``jc_llm_call_attempt`` by the deliberately non-FK ``call_id``,
    ``jc_agent_trace`` by ``session_id`` with its denormalised ``user_id`` as a backstop.
    """
    users, profiles = bundle.user_ids, bundle.profile_ids
    sessions = bundle.agent_session_ids
    return [
        Step("jc_agent_trace", AgentTrace,
             [AgentTrace.session_id.in_(sessions), AgentTrace.user_id.in_(users)]),
        Step("jc_profile_patch_confirm", ProfilePatchConfirm,
             [ProfilePatchConfirm.user_id.in_(users),
              ProfilePatchConfirm.session_id.in_(sessions)]),
        Step("jc_llm_call_attempt", LlmCallAttempt,
             [LlmCallAttempt.call_id.in_(bundle.llm_call_ids)]),
        Step("jc_llm_call", LlmCall, [LlmCall.user_id.in_(users),
                                      LlmCall.id.in_(bundle.llm_call_ids)]),
        Step("jc_answer_attempt", AnswerAttempt,
             [AnswerAttempt.question_id.in_(bundle.interview_question_ids),
              AnswerAttempt.profile_id.in_(profiles),
              AnswerAttempt.mock_session_id.in_(bundle.mock_session_ids)]),
        Step("jc_feedback_message", FeedbackMessage,
             [FeedbackMessage.thread_id.in_(bundle.feedback_thread_ids)]),
        Step("jc_interview_question", InterviewQuestion,
             [InterviewQuestion.profile_id.in_(profiles)]),
        Step("jc_interview_record", InterviewRecord, [InterviewRecord.profile_id.in_(profiles)]),
        Step("jc_mock_session", MockSession,
             [MockSession.user_id.in_(users), MockSession.profile_id.in_(profiles)]),
        Step("jc_mock_full_run_quota", MockFullRunQuota, [MockFullRunQuota.user_id.in_(users)]),
        Step("jc_application", Application, [Application.user_id.in_(users)]),
        Step("jc_offer_track", OfferTrack, [OfferTrack.user_id.in_(users)]),
        Step("jc_export_job", ExportJob, [ExportJob.user_id.in_(users)]),
        Step("jc_resume_draft", ResumeDraft, [ResumeDraft.profile_id.in_(profiles)]),
        Step("jc_campaign", Campaign, [Campaign.profile_id.in_(profiles)]),
        Step("jc_job", Job, [Job.profile_id.in_(profiles)]),
        Step("jc_profile_source", ProfileSource, [ProfileSource.profile_id.in_(profiles)]),
        Step("jc_profile_snapshot", ProfileSnapshot, [ProfileSnapshot.profile_id.in_(profiles)]),
        Step("jc_membership_ledger", MembershipLedger, [MembershipLedger.user_id.in_(users)]),
        Step("jc_redeem_code", RedeemCode, [RedeemCode.redeemed_by_user_id.in_(users)]),
        Step("jc_feedback_thread", FeedbackThread, [FeedbackThread.user_id.in_(users)]),
        Step("jc_password_reset", PasswordResetToken, [PasswordResetToken.user_id.in_(users)]),
        Step("jc_user_meta", UserMeta, [UserMeta.user_id.in_(users)]),
        # No user FK on this table: ownership is the actor the upload was signed for.
        Step("jc_media_upload", MediaUpload, [MediaUpload.actor_id.in_(users)]),
        Step("jc_agent_session", AgentSession, [AgentSession.user_id.in_(users)]),
        Step("jc_profile", Profile, [Profile.user_id.in_(users), Profile.id.in_(profiles)]),
        Step("jc_user", User, [User.id.in_(users)]),
    ]


async def count_plan(db: AsyncSession, plan: Sequence[Step]) -> dict[str, int]:
    """Dry-run numbers: rows per table, nothing deleted."""
    return {step.table: int(await db.scalar(step.counter()) or 0) for step in plan}


async def count_leftovers(db: AsyncSession, plan: Sequence[Step]) -> dict[str, int]:
    """Post-apply verification: every table in the plan must report zero."""
    counts = {step.table: int(await db.scalar(step.counter()) or 0) for step in plan}
    return {table: n for table, n in counts.items() if n}


async def execute_plan(db: AsyncSession, plan: Sequence[Step]) -> dict[str, int]:
    """Delete in plan order, one commit. The order is the contract — see ``build_plan``."""
    deleted: dict[str, int] = {}
    for step in plan:
        result = await db.execute(step.statement())
        deleted[step.table] = int(result.rowcount or 0)
    await db.commit()
    return deleted


async def collect_object_keys(db: AsyncSession, bundle: IdBundle) -> list[str]:
    """The blobs these accounts own, read from the columns that actually store keys.

    Three sources, each a real model column: ``ProfileSource.storage_key``,
    ``ExportJob.storage_key`` and ``MediaUpload.object_key``.
    """
    keys: set[str] = set()
    if bundle.profile_ids:
        keys.update(
            (
                await db.execute(
                    select(ProfileSource.storage_key).where(
                        ProfileSource.profile_id.in_(bundle.profile_ids)
                    )
                )
            )
            .scalars()
            .all()
        )
    if bundle.user_ids:
        exported = (
            await db.execute(
                select(ExportJob.storage_key).where(
                    ExportJob.user_id.in_(bundle.user_ids),
                    ExportJob.storage_key.is_not(None),
                )
            )
        ).scalars().all()
        keys.update(exported)
        keys.update(
            (
                await db.execute(
                    select(MediaUpload.object_key).where(
                        MediaUpload.actor_id.in_(bundle.user_ids)
                    )
                )
            )
            .scalars()
            .all()
        )
    return sorted(k for k in keys if k)


async def delete_objects(store: Any, keys: Sequence[str]) -> tuple[list[str], list[str]]:
    """Remove blobs through the sync store, off the event loop.

    ``StorageBackend.delete_object`` / ``ObjectStore.delete_object`` are plain functions.
    Calling one inline blocks the loop; ``await``-ing one raises
    ``TypeError: object NoneType can't be used in 'await' expression`` — the 2026-11-24 bug
    (11 objects, ``OBJ_DELETED 0``). ``to_thread`` is what ``media_service`` uses. A failure
    is reported per key and does not stop the rest: rows are already gone, so the media GC
    orphan sweep can still reclaim whatever this pass missed.
    """
    deleted: list[str] = []
    failed: list[str] = []
    for key in keys:
        try:
            await asyncio.to_thread(store.delete_object, key)
        except Exception as exc:  # noqa: BLE001 - per-key report, keep going
            failed.append(f"{key}: {type(exc).__name__}")
            continue
        deleted.append(key)
    return deleted, failed


def format_plan(
    targets: Sequence[Target],
    counts: dict[str, int],
    object_keys: Sequence[str],
    *,
    identity: str,
    apply: bool,
) -> list[str]:
    """What the operator sees: accounts, counts, keys. Never a hash, never a DSN."""
    verb = "deleting" if apply else "would delete"
    lines = [f"database: {identity}", f"target accounts: {len(targets)}"]
    for target in targets:
        lines.append(f"  user {target.id} <{target.email}>")
    lines.append(f"rows {verb}:")
    for table, n in counts.items():
        lines.append(f"  {table}: {n}")
    lines.append(f"objects {verb}: {len(object_keys)}")
    lines.extend(f"  {key}" for key in object_keys)
    if not apply:
        lines.append("dry run: nothing changed (pass --apply to execute)")
    return lines


#: The three things `_run` reaches outside its own module. Kept as functions rather than
#: inline imports at the top: ``jc.db.session`` builds its engine from settings at import
#: time and ``settings.database_url`` raises when ``JC_DATABASE_URL`` is unset, so the
#: module must stay importable without a configured database (the tests drive both the
#: pure parts and ``_run`` itself). Overriding these three is the only seam a test needs.


def _database_url() -> str:
    from jc.config import settings

    return settings.database_url


def _session_factory() -> Any:
    from jc.db.session import AsyncSessionLocal

    return AsyncSessionLocal


def _object_store() -> Any:
    from jc.storage_backend import get_storage_backend

    return get_storage_backend()


async def _run(patterns: list[str], expected_db: str, apply: bool) -> int:
    identity = assert_database_identity(_database_url(), expected_db)

    storage = _object_store() if apply else None
    sessions = _session_factory()

    async with sessions() as db:
        targets = await select_targets(db, patterns)
        if not targets:
            print(f"database: {identity}")
            print("no account matched; nothing to do")
            return 0
        bundle = await gather_ids(db, targets)
        plan = build_plan(bundle)
        object_keys = await collect_object_keys(db, bundle)
        counts = await count_plan(db, plan)
        print("\n".join(format_plan(targets, counts, object_keys, identity=identity, apply=apply)))
        if not apply:
            return 0

        deleted = await execute_plan(db, plan)
        print(f"rows deleted: {sum(deleted.values())}")
        removed, failed = await delete_objects(storage, object_keys)
        print(f"objects deleted: {len(removed)} / {len(object_keys)}")
        for failure in failed:
            print(f"object delete failed: {failure}")

    async with sessions() as verify:
        leftovers = await count_leftovers(verify, plan)
        users_left = await select_targets(verify, patterns)
    if leftovers or users_left:
        print(f"VERIFY FAILED leftovers={leftovers} users_left={len(users_left)}")
        return 1
    print("VERIFY ok: no leftovers in any planned table")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Purge JC test accounts (DRY-RUN by default).",
    )
    parser.add_argument(
        "--i-know-which-db",
        default="",
        metavar="NAME",
        help="required: the database (dbname, or host/dbname) this purge must hit; the run "
        "aborts if JC_DATABASE_URL points anywhere else",
    )
    parser.add_argument("--apply", action="store_true", help="delete instead of reporting")
    parser.add_argument(
        "patterns", nargs="+", help="ILIKE email patterns, e.g. 'cursor-r%' 'g12-verify%'"
    )
    args = parser.parse_args()
    try:
        return asyncio.run(_run(list(args.patterns), args.i_know_which_db, args.apply))
    except PurgeAbort as exc:
        print(f"ABORT: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
