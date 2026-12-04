"""Authentication and session orchestration."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import secrets
from dataclasses import dataclass

from agentkit.common.crypto import hash_password, verify_password
from agentkit.common.ids import new_id
from agentkit.redis.session import RedisSessionStore
from agentkit.web.auth import Actor, GuestActor, UserActor
from sqlalchemy import delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from jc.capabilities import GUEST_CAPABILITIES, USER_CAPABILITIES
from jc.config import settings
from jc.exceptions import AppError, AuthError, ConflictError, ForbiddenError
from jc.models.enums import UserRole
from jc.models.user import User
from jc.redis_client import get_redis, get_session_store, redis_key_prefix
from jc.schemas.auth import (
    AccountResponse,
    AuthContextResponse,
    AuthSuccessResponse,
    MergeConflictResponse,
    RegisterRequest,
    ResolveMergeRequest,
    UpdateAccountRequest,
    UserContext,
)
from jc.services.email_service import EmailService
from jc.services.guest_migration_service import ClaimResult, GuestMigrationService
from jc.services.profile_service import ProfileService
from jc.stores.email_verification_store import EmailVerificationStore
from jc.stores.guest_session_store import GuestSessionStore
from jc.stores.password_reset_store import PasswordResetStore
from jc.stores.profile_store import ProfileStore
from jc.stores.user_store import UserStore
from jc.utils.security_tokens import generate_token

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class SessionIssue:
    session_id: str
    user: User


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._users = UserStore(db)
        self._guests = GuestSessionStore(
            db,
            redis=get_redis(),
            guest_ttl_days=settings.jc_guest_ttl_days,
        )
        self._profiles = ProfileStore(db)
        self._profile_service = ProfileService(db)
        self._migration = GuestMigrationService(db)
        self._password_resets = PasswordResetStore(db)
        self._email_verifications = EmailVerificationStore(get_redis())
        self._email = EmailService()
        self._sessions: RedisSessionStore = get_session_store()

    async def ensure_guest_session(self, guest_session_id: str | None) -> tuple[str, bool]:
        """Return (guest_session_id, created)."""
        if guest_session_id:
            guest = await self._guests.get(guest_session_id)
            if guest is not None:
                await self._guests.touch(guest)
                return guest.id, False
        guest = await self._guests.create()
        return guest.id, True

    async def build_context(
        self,
        *,
        actor: Actor,
        merge_conflict: MergeConflictResponse | None = None,
    ) -> AuthContextResponse:
        if isinstance(actor, UserActor):
            user = await self._users.get_by_id(actor.user_id)
            if user is None:
                raise AuthError("登录状态已失效，请重新登录。", code="session_invalid")
            profile_id = await self._profile_service.resolve_active_profile_id(actor.user_id)
            profile = await self._profiles.get_by_id(profile_id) if profile_id else None
            capabilities = USER_CAPABILITIES
            if user.role == UserRole.ADMIN:
                capabilities = capabilities + ("admin",)
            return AuthContextResponse(
                actor="user",
                user=self._to_user_context(user),
                capabilities=list(capabilities),
                active_profile_id=profile.id if profile else None,
                merge_conflict=merge_conflict.model_dump() if merge_conflict else None,
            )

        profile = await self._profiles.get_active_for_guest(actor.guest_session_id)
        return AuthContextResponse(
            actor="guest",
            user=None,
            capabilities=list(GUEST_CAPABILITIES),
            active_profile_id=profile.id if profile else None,
            merge_conflict=None,
        )

    async def open_guest_session(self) -> str:
        guest_id, created = await self.ensure_guest_session(None)
        if created:
            await self._db.commit()
        return guest_id

    async def resolve_actor(
        self,
        *,
        session_id: str | None,
        guest_session_id: str | None,
    ) -> Actor:
        if session_id:
            # One round-trip, and usually none at all: `get_and_touch` is `GETEX`
            # (read + extend in one command) behind a short in-process cache. This
            # used to be `get` + `touch` — 336 ms on every authenticated request
            # against a Redis that is 167 ms away, before any business logic ran.
            session = await self._sessions.get_and_touch(session_id)
            if session is None:
                raise AuthError("登录状态已失效，请重新登录。", code="session_invalid")
            return UserActor(user_id=session.user_id, session_id=session_id)
        if guest_session_id:
            guest = await self._guests.get(guest_session_id)
            if guest is not None:
                await self._guests.touch(guest)
                return GuestActor(guest_session_id=guest.id)
        raise AuthError("需要先创建访客会话。", code="guest_required")

    async def register(
        self,
        body: RegisterRequest,
        *,
        guest_session_id: str | None,
    ) -> tuple[SessionIssue, ClaimResult]:
        existing = await self._users.get_by_email(body.email)
        if existing is not None:
            raise ConflictError(
                "这个邮箱已经注册过了，直接登录或用「忘记密码」找回。",
                code="email_taken",
            )

        user = await self._users.create(
            email=body.email,
            password_hash=hash_password(body.password),
            display_name=body.display_name,
        )
        session_issue = await self._issue_session(user)
        claim = await self._migration.claim(guest_session_id, user.id)
        await self._db.commit()
        await self._send_verification_email_safe(user)
        return session_issue, claim

    async def login(
        self,
        email: str,
        password: str,
        *,
        guest_session_id: str | None,
    ) -> tuple[SessionIssue, ClaimResult]:
        user = await self._users.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            raise AuthError("邮箱或密码不正确，请重新输入。", code="invalid_credentials")

        session_issue = await self._issue_session(user)
        claim = await self._migration.claim(guest_session_id, user.id)
        await self._db.commit()
        return session_issue, claim

    async def logout(self, session_id: str) -> None:
        await self._sessions.delete(session_id)

    async def request_password_reset(self, email: str) -> None:
        """Succeeds whether or not the address exists, to avoid email enumeration.

        A missing account is deliberately indistinguishable from a sent mail. A missing
        *SMTP config* is not: nobody is waiting on an inbox we never wrote to, and
        telling them to go check it strands them. That one is reported.
        """
        if not self._email.smtp_configured():
            raise AppError(
                "邮件服务还没配置好，暂时发不出重置邮件，请联系我们。",
                code="email_not_configured",
            )

        user = await self._users.get_by_email(email)
        if user is None:
            return

        plain_token = generate_token()
        await self._password_resets.invalidate_active_for_user(user.id)
        await self._password_resets.create(
            user_id=user.id,
            plain_token=plain_token,
            ttl_hours=settings.jc_password_reset_ttl_hours,
        )
        await self._db.commit()

        reset_url = (
            f"{settings.jc_public_url.rstrip('/')}/auth/reset-password"
            f"?token={plain_token}"
        )
        user_locale = user.meta.locale if user.meta and user.meta.locale else "zh-CN"
        await self._email.send_password_reset(
            to_email=user.email, reset_url=reset_url, locale=user_locale
        )

    async def reset_password(self, token: str, new_password: str) -> None:
        row = await self._password_resets.get_valid(token)
        if row is None:
            raise AppError("重置链接无效或已过期，请重新发起找回密码。", code="invalid_token")

        user = await self._users.get_by_id(row.user_id)
        if user is None:
            raise AppError("重置链接无效或已过期，请重新发起找回密码。", code="invalid_token")

        await self._users.update_password(user, hash_password(new_password))
        await self._password_resets.mark_used(row)
        await self._db.commit()

    async def send_email_verification(self, user_id: str) -> None:
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise AuthError("登录状态已失效，请重新登录。", code="session_invalid")
        if user.email_verified_at is not None:
            return
        if not self._email.smtp_configured():
            raise AppError(
                "邮件服务还没配置好，暂时无法发送验证邮件。",
                code="email_not_configured",
            )

        plain_token = generate_token()
        verification_code = f"{secrets.randbelow(10_000):04d}"
        ttl_seconds = settings.jc_email_verify_ttl_hours * 3600
        await self._email_verifications.issue(
            user_id=user.id,
            plain_token=plain_token,
            verification_code=verification_code,
            ttl_seconds=ttl_seconds,
        )
        verify_url = (
            f"{settings.jc_public_url.rstrip('/')}/auth/verify-email"
            f"?token={plain_token}"
        )
        user_locale = user.meta.locale if user.meta and user.meta.locale else "zh-CN"
        await self._email.send_email_verification(
            to_email=user.email,
            verify_url=verify_url,
            verification_code=verification_code,
            locale=user_locale,
        )

    async def verify_email(self, token: str) -> None:
        user_id = await self._email_verifications.consume_token(token)
        if user_id is None:
            raise AppError("验证链接无效或已过期，请重新发送验证邮件。", code="invalid_token")

        user = await self._users.get_by_id(user_id)
        if user is None:
            raise AppError("验证链接无效或已过期，请重新发送验证邮件。", code="invalid_token")
        if user.email_verified_at is not None:
            return

        await self._users.mark_email_verified(user)
        await self._db.commit()

    async def verify_email_code(self, user_id: str, code: str) -> None:
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise AuthError("登录状态已失效，请重新登录。", code="session_invalid")
        if user.email_verified_at is not None:
            return

        result = await self._email_verifications.verify_code(
            user_id=user.id,
            verification_code=code,
            max_attempts=settings.jc_email_verify_max_attempts,
        )
        if result == "expired":
            raise AppError(
                "验证码已过期，请重新发送验证邮件。",
                code="verification_expired",
            )
        if result == "locked":
            raise AppError(
                "验证码输错次数过多，请重新发送验证邮件。",
                code="verification_locked",
            )
        if result == "invalid":
            raise AppError(
                "验证码不正确，请检查邮件里的 4 位数字。",
                code="invalid_verification_code",
            )

        await self._users.mark_email_verified(user)
        await self._db.commit()

    async def get_account(self, user_id: str) -> AccountResponse:
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise AuthError("登录状态已失效，请重新登录。", code="session_invalid")
        return self._to_account_response(user)

    async def update_account(self, user_id: str, body: UpdateAccountRequest) -> AccountResponse:
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise AuthError("登录状态已失效，请重新登录。", code="session_invalid")

        values = body.model_dump(exclude_unset=True)
        if "display_name" in values:
            display_name = values["display_name"]
            values["display_name"] = display_name.strip() or None if display_name else None
        if values:
            await self._users.update_meta(user, **values)
            await self._db.commit()
        return self._to_account_response(user)

    async def change_password(self, user_id: str, current_password: str, new_password: str) -> None:
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise AuthError("登录状态已失效，请重新登录。", code="session_invalid")
        if not verify_password(current_password, user.password_hash):
            raise AppError("当前密码不正确。", code="invalid_password")
        await self._users.update_password(user, hash_password(new_password))
        await self._db.commit()

    async def delete_account(self, user_id: str, password: str) -> None:
        """Delete the account and its data after a password confirmation.

        This is a hard delete, not a tombstone: the product promises that after
        confirmation the account cannot log in and its profile, interviews and
        exports are gone. Two kinds of row are deliberately kept and anonymized
        instead — rows that exist to account for money (membership ledger,
        redeem-code redemption) and the audit trail (admin audit, LLM call
        metrics). Deleting those would destroy financial/operational records;
        keeping the raw user id would defeat the deletion. The pseudonym is a
        one-way digest of the old id, so the anonymized rows stay grouped per
        former account without naming it.

        Admin accounts are refused: their removal is an operator workflow, not
        a self-service one, and the admin surface is gated on the live role.
        """
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise AuthError("登录状态已失效，请重新登录。", code="session_invalid")
        if user.role == UserRole.ADMIN:
            raise ForbiddenError(
                "管理员账号不支持自助注销，请联系运维处理。",
                code="admin_delete_forbidden",
            )
        if not verify_password(password, user.password_hash):
            raise AppError("密码不正确，账号未删除。", code="invalid_password")

        object_keys = await self._collect_stored_object_keys(user_id)
        await self._purge_user_data(user_id)
        await self._db.commit()
        # Blobs are deleted after the rows commit, never inside the transaction:
        # a storage failure must not roll back a deletion the user confirmed, and
        # an object whose row is gone is reclaimable by the media GC orphan sweep,
        # while a row pointing at a deleted object is not (the same ordering the
        # production purge script documents).
        await self._delete_stored_objects(object_keys)
        # After the rows are gone. A revocation failure must not resurrect a
        # deleted account; the missing user row already makes the cookie
        # useless, so this is a best-effort fast path, not the security boundary.
        await self._revoke_sessions_for_user(user_id)

    async def _collect_stored_object_keys(self, user_id: str) -> list[str]:
        """The account's own blob keys, read before the rows are deleted.

        Keys come from the three columns that actually store them
        (`ProfileSource.storage_key`, `ExportJob.storage_key`,
        `MediaUpload.object_key`). Read while the rows still exist — after
        `_purge_user_data` commits there is nothing left to enumerate.
        """
        from jc.models.media_upload import MediaUpload
        from jc.models.profile import Profile, ProfileSource
        from jc.models.resume import ExportJob

        profile_ids = list(
            (
                await self._db.execute(
                    select(Profile.id).where(Profile.user_id == user_id)
                )
            ).scalars()
        )
        keys: set[str] = set()
        if profile_ids:
            keys.update(
                (
                    await self._db.execute(
                        select(ProfileSource.storage_key).where(
                            ProfileSource.profile_id.in_(profile_ids)
                        )
                    )
                ).scalars()
            )
        keys.update(
            (
                await self._db.execute(
                    select(ExportJob.storage_key).where(
                        ExportJob.user_id == user_id,
                        ExportJob.storage_key.is_not(None),
                    )
                )
            ).scalars()
        )
        keys.update(
            (
                await self._db.execute(
                    select(MediaUpload.object_key).where(
                        MediaUpload.actor_id == user_id
                    )
                )
            ).scalars()
        )
        return sorted(k for k in keys if k)

    async def _delete_stored_objects(self, keys: list[str]) -> None:
        """Best-effort blob deletion after the account's rows are gone.

        The store's `delete_object` is synchronous; calling it inline would block
        the event loop, so each delete goes through `asyncio.to_thread` (the
        shape `media_service` and `scripts/jc-purge.py` use). Every failure is
        logged and skipped: the account is already deleted, and the media GC
        orphan sweep is the backstop.
        """
        if not keys:
            return
        from jc.storage_backend import get_storage_backend

        try:
            store = get_storage_backend()
        except Exception:  # noqa: BLE001 - misconfiguration must not undo the delete
            logger.warning("Object storage unavailable after account deletion",
                           exc_info=True)
            return
        for key in keys:
            try:
                await asyncio.to_thread(store.delete_object, key)
            except Exception:  # noqa: BLE001 - per-key best effort
                logger.warning(
                    "Could not delete stored object after account deletion: %s",
                    key,
                    exc_info=True,
                )

    async def _purge_user_data(self, user_id: str) -> None:
        """Remove every row owned by the user, in dependency order.

        Explicit deletes rather than relying on `ON DELETE CASCADE`: SQLite test
        databases do not always enable foreign keys, and `jc_profile.user_id`
        is `SET NULL`, so a bare user delete would leave the whole profile tree
        behind on every engine. The order below is children before parents so
        the same code is valid when foreign keys *are* enforced.
        """
        from jc.models.agent import AgentSession
        from jc.models.agent_trace import AgentTrace
        from jc.models.feedback import FeedbackMessage, FeedbackThread
        from jc.models.guest import GuestSession, PasswordResetToken
        from jc.models.interview import (
            AnswerAttempt,
            Application,
            InterviewQuestion,
            InterviewRecord,
            MockSession,
            OfferTrack,
        )
        from jc.models.job import Campaign, Job
        from jc.models.llm_call import LlmCall
        from jc.models.media_upload import MediaUpload
        from jc.models.membership import AdminAuditLog, MembershipLedger, RedeemCode
        from jc.models.mock_quota import MockFullRunQuota
        from jc.models.profile import Profile, ProfileSource
        from jc.models.profile_patch_confirm import ProfilePatchConfirm
        from jc.models.profile_snapshot import ProfileSnapshot
        from jc.models.push_token import PushToken
        from jc.models.resume import ExportJob, ResumeDraft
        from jc.models.user import UserMeta

        profile_ids = list(
            (
                await self._db.execute(
                    select(Profile.id).where(Profile.user_id == user_id)
                )
            ).scalars()
        )
        session_ids = list(
            (
                await self._db.execute(
                    select(AgentSession.id).where(AgentSession.user_id == user_id)
                )
            ).scalars()
        )
        thread_ids = list(
            (
                await self._db.execute(
                    select(FeedbackThread.id).where(FeedbackThread.user_id == user_id)
                )
            ).scalars()
        )
        pseudonym = _anonymized_user_id(user_id)

        async def purge(model: type, *conditions) -> None:
            # No identity-map synchronization: these rows are never read again in
            # this transaction, and bulk deletion of a profile tree can otherwise
            # make SQLAlchemy try to expire objects that are about to disappear.
            await self._db.execute(
                delete(model)
                .where(*conditions)
                .execution_options(synchronize_session=False)
            )

        # -- profile-owned trees (children first) --------------------------
        if profile_ids:
            await purge(AnswerAttempt, AnswerAttempt.profile_id.in_(profile_ids))
            await purge(MockSession, MockSession.profile_id.in_(profile_ids))
            await purge(InterviewQuestion, InterviewQuestion.profile_id.in_(profile_ids))
            await purge(InterviewRecord, InterviewRecord.profile_id.in_(profile_ids))
            await purge(ResumeDraft, ResumeDraft.profile_id.in_(profile_ids))
            await purge(Campaign, Campaign.profile_id.in_(profile_ids))
            await purge(Job, Job.profile_id.in_(profile_ids))
            await purge(ProfileSource, ProfileSource.profile_id.in_(profile_ids))
            await purge(ProfileSnapshot, ProfileSnapshot.profile_id.in_(profile_ids))

            # -- rows with a profile_id but no cascading foreign key ------
            owned_or_profile = or_(
                Application.user_id == user_id, Application.profile_id.in_(profile_ids)
            )
            await purge(Application, owned_or_profile)
            owned_or_profile = or_(
                OfferTrack.user_id == user_id, OfferTrack.profile_id.in_(profile_ids)
            )
            await purge(OfferTrack, owned_or_profile)
            owned_or_profile = or_(
                ExportJob.user_id == user_id, ExportJob.profile_id.in_(profile_ids)
            )
            await purge(ExportJob, owned_or_profile)

        # -- user-owned rows with no foreign key ---------------------------
        await purge(MockFullRunQuota, MockFullRunQuota.user_id == user_id)
        await purge(PasswordResetToken, PasswordResetToken.user_id == user_id)
        await purge(PushToken, PushToken.user_id == user_id)

        # -- agent sessions, their traces and pending confirm cards --------
        if session_ids:
            await purge(AgentTrace, AgentTrace.session_id.in_(session_ids))
        await purge(
            AgentTrace,
            or_(AgentTrace.user_id == user_id, AgentTrace.profile_id.in_(profile_ids)),
        )
        await purge(ProfilePatchConfirm, ProfilePatchConfirm.user_id == user_id)
        await purge(AgentSession, AgentSession.user_id == user_id)

        # -- feedback inbox -------------------------------------------------
        if thread_ids:
            await purge(FeedbackMessage, FeedbackMessage.thread_id.in_(thread_ids))
        await purge(FeedbackThread, FeedbackThread.user_id == user_id)

        # -- upload ledger ---------------------------------------------------
        # Rows only. The caller reads the blob keys before this runs and deletes
        # the objects after the commit, because object storage cannot join the
        # surrounding transaction (see `delete_account`).
        await purge(MediaUpload, MediaUpload.actor_id == user_id)

        # -- profiles last, now that nothing points at them ----------------
        if profile_ids:
            await purge(Profile, Profile.id.in_(profile_ids))

        # -- rows kept for money/audit, anonymized in place ----------------
        await self._db.execute(
            update(MembershipLedger)
            .where(MembershipLedger.user_id == user_id)
            .values(user_id=pseudonym)
        )
        await self._db.execute(
            update(RedeemCode)
            .where(RedeemCode.redeemed_by_user_id == user_id)
            .values(redeemed_by_user_id=pseudonym)
        )
        await self._db.execute(
            update(AdminAuditLog)
            .where(AdminAuditLog.actor_user_id == user_id)
            .values(actor_user_id=pseudonym)
        )
        llm_conditions = [LlmCall.user_id == user_id]
        if profile_ids:
            llm_conditions.append(LlmCall.profile_id.in_(profile_ids))
        await self._db.execute(
            update(LlmCall)
            .where(or_(*llm_conditions))
            .values(
                user_id=pseudonym,
                profile_id=None,
                job_id=None,
                session_id=None,
                trace_id=None,
                prompt_text=None,
                response_text=None,
                reasoning_text=None,
                payload_truncated=False,
            )
        )

        # A guest session that was claimed by this account keeps existing (its
        # profile is the account's own, already deleted); only the back-pointer
        # must go. Guest rows belong to the browser, not the account.
        await self._db.execute(
            update(GuestSession)
            .where(GuestSession.claimed_by_user_id == user_id)
            .values(claimed_by_user_id=None)
        )

        # -- the account itself --------------------------------------------
        await purge(UserMeta, UserMeta.user_id == user_id)
        await purge(User, User.id == user_id)

    async def _revoke_sessions_for_user(self, user_id: str) -> None:
        """Delete every Redis session belonging to the user.

        Sessions are stored one key per session with the user id in the value;
        there is no per-user index. A SCAN over the session namespace is O(active
        sessions), runs once per account deletion, and is the only way to find
        them without adding a second source of truth that every login must
        maintain. `revoke` also drops the local cache and broadcasts to peers.
        """
        try:
            redis = get_redis()
            prefix = redis_key_prefix("session")
        except Exception:  # noqa: BLE001 - configuration problem, not the delete
            logger.warning("Could not open Redis to revoke sessions", exc_info=True)
            return

        revoked = 0
        try:
            async for key in redis.scan_iter(match=f"{prefix}*"):
                raw = await redis.get(key)
                if raw is None:
                    continue
                try:
                    data = json.loads(raw)
                except (TypeError, ValueError):
                    continue
                if not isinstance(data, dict) or data.get("user_id") != user_id:
                    continue
                key_text = key.decode("utf-8") if isinstance(key, bytes) else str(key)
                session_id = (
                    key_text[len(prefix) :] if key_text.startswith(prefix) else key_text
                )
                await self._sessions.revoke(session_id)
                revoked += 1
        except Exception:  # noqa: BLE001 - rows are already gone; TTL is the backstop
            logger.warning(
                "Session revocation after account deletion failed; sessions expire on TTL",
                exc_info=True,
            )
            return
        logger.info("Account deletion revoked %s session(s)", revoked)

    async def _send_verification_email_safe(self, user: User) -> None:
        if not self._email.smtp_configured() or user.email_verified_at is not None:
            return
        try:
            await self.send_email_verification(user.id)
        except Exception:
            pass

    async def resolve_merge(
        self,
        user_id: str,
        body: ResolveMergeRequest,
        *,
        guest_session_id: str | None,
    ) -> ClaimResult:
        if not guest_session_id:
            profile_id = await self._profile_service.resolve_active_profile_id(user_id)
            profile = await self._profiles.get_by_id(profile_id) if profile_id else None
            return ClaimResult(
                active_profile_id=profile.id if profile else None,
                merge_conflict=None,
            )
        claim = await self._migration.resolve(user_id, guest_session_id, body.choice)
        await self._db.commit()
        return claim

    async def _issue_session(self, user: User) -> SessionIssue:
        session_id = new_id("sess")
        await self._sessions.create(session_id, user.id)
        return SessionIssue(session_id=session_id, user=user)

    @staticmethod
    def to_success_response(
        session_issue: SessionIssue,
        claim: ClaimResult,
    ) -> AuthSuccessResponse:
        return AuthSuccessResponse(
            user=AuthService._to_user_context(session_issue.user),
            active_profile_id=claim.active_profile_id,
            merge_conflict=claim.merge_conflict,
        )

    @staticmethod
    def _to_account_response(user: User) -> AccountResponse:
        meta = user.meta
        return AccountResponse(
            **AuthService._to_user_context(user).model_dump(),
            locale=meta.locale if meta else "zh-CN",
            default_elevation_level=meta.default_elevation_level if meta else "elevated",
        )

    @staticmethod
    def _to_user_context(user: User) -> UserContext:
        display_name = user.meta.display_name if user.meta else None
        return UserContext(
            id=user.id,
            email=user.email,
            email_verified=user.email_verified_at is not None,
            display_name=display_name,
            role=user.role,
        )


def _anonymized_user_id(user_id: str) -> str:
    """Stable, non-reversible 32-char pseudonym for kept ledger/audit rows.

    A fixed constant would merge every deleted account's financial history into
    one bucket; the raw id would make the "deletion" cosmetic. A one-way digest
    keeps per-account totals joinable without storing who the account was.
    """
    digest = hashlib.sha256(user_id.encode("utf-8")).hexdigest()
    return f"anon_{digest[:27]}"

