"""Agent session orchestration."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any

from agentkit.adapters.deerflow.client import AgentRunMetadata
from agentkit.common.ids import new_id
from agentkit.observability import (
    inflight_turn,
    method_metrics,
    record_agent_phase,
    record_agent_turn,
)
from agentkit.web.auth import UserActor
from fastapi.responses import Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from jc.adapters.deerflow_client import get_deerflow_client
from jc.adapters.deerflow_harness_client import _extract_text
from jc.agent.context_usage import build_context_usage_event
from jc.agent.message_content import flatten_message_for_text_agent
from jc.agent.roles import default_role, entry_roles, role
from jc.agent.turn import (
    TURN_PROVIDERS,
    TurnContext,
    facts_common,
    resolve_turn_skill,
)
from jc.authz import RunScope, require_owned_references
from jc.config import settings
from jc.exceptions import AppError, ConflictError, NotFoundError
from jc.models.agent import AgentSession
from jc.models.agent_trace import AgentTrace
from jc.models.enums import AgentSessionStatus, MockSessionStatus
from jc.observability.events import log_product_event
from jc.schemas.agent import (
    AgentAttachment,
    AgentConfirmRequest,
    AgentConfirmResponse,
    AgentMessageListResponse,
    AgentMessageRecord,
    AgentSessionCreateRequest,
    AgentSessionListItem,
    AgentSessionListResponse,
    AgentSessionResponse,
    AgentUiContext,
)
from jc.services.agent_attachment_service import (
    plan_attachment_rows,
    prepare_direct_attachments,
    resign_persisted_attachments,
    upload_pending_attachments,
    validate_inline_attachments,
)
from jc.services.mock_answer_recorder import record_mock_answer, records_mock_answer
from jc.services.mock_interview_flow import run_turn as run_mock_turn
from jc.services.patch_confirm_service import hydrate_confirmation_event, load_confirmation
from jc.services.profile_patch_service import apply_confirmed_patch
from jc.services.profile_service import ProfileService
from jc.stores.agent_store import AgentStore
from jc.stores.agent_trace_store import AgentTraceStore
from jc.stores.interview_store import InterviewStore

logger = logging.getLogger(__name__)

_PERSIST_EVENT_TYPES = frozenset(
    {
        "thinking",
        "tool_start",
        "tool",
        "tool_result",
        "plan_todos",
        "subagent_start",
        "subagent_done",
        "confirm",
        "usage",
        "skill",
        "error",
    }
)

#: Events that must hit the database before they reach the client.
#:
#: A confirmation is something the user clicks; an error is something they read
#: as the turn's outcome. If the stream drops between publishing and committing,
#: the user has acted on a row that does not exist. Everything else (reasoning,
#: tool calls, tool results, plan todos, usage, skill) is history: it can arrive a
#: few hundred milliseconds later without anyone noticing, and batching it turns
#: dozens of round-trips into one.
_COMMIT_NOW_EVENT_TYPES = frozenset({"confirm", "error", "done"})

_TOOL_ACTIVITY_EVENT_TYPES = frozenset(
    {
        "thinking",
        "tool_start",
        "tool",
        "tool_result",
        "plan_todos",
        "subagent_start",
        "subagent_done",
        "confirm",
    }
)

_ASSISTANT_FALLBACK = "处理完成。如需继续，请描述下一步需求。"


def _finalize_assistant_content(assistant_parts: list[str], had_tool_activity: bool) -> str | None:
    text = "".join(assistant_parts).strip()
    if text:
        return "".join(assistant_parts)
    if had_tool_activity:
        return _ASSISTANT_FALLBACK
    return None


def _format_user_message(content: str, attachments: list[AgentAttachment]) -> str:
    """What this turn's own history row shows the user later — not what the model reads.

    The model gets its own flattened view from `build_user_message_content`, with its
    own markers for images/files it can act on. Those markers do not belong here: every
    attachment kind already has a dedicated bubble in `AgentUserBubble` (`VoiceCard`,
    `ZoomableImage`, a file chip) rendered from the structured `attachments` payload, so
    repeating "[Attached image: x.png]" as plain text would show the same attachment
    twice — once as the real thumbnail/player, once as an English label the user never
    typed. This row's text is reserved for one thing only: words the user actually said
    or typed, so a voice turn with no text box input does not read as empty on replay.
    """
    parts: list[str] = []
    if content.strip():
        parts.append(content.strip())
    for att in attachments:
        if att.kind != "audio":
            continue
        # The browser already appended the dictated words into `content`, so adding
        # them again would show the user saying the same sentence twice in their own
        # history. Only backfill when the words are missing from the text -- either
        # nothing was recognized (nothing to backfill, the clip bubble says so on its
        # own), or the user edited the box after dictating (the words would otherwise
        # vanish from history entirely).
        said = (att.transcript or "").strip()
        if said and said not in content:
            parts.append(said)
    return "\n\n".join(parts) if parts else ""


async def _reply_events(text: str) -> AsyncIterator[dict]:
    """A reply the server wrote, shaped like a model reply so the stream handles it the same way."""
    yield {"type": "token", "content": text}
    yield {"type": "done"}


class AgentService:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._store = AgentStore(db)
        self._profiles = ProfileService(db)
        self._trace = AgentTraceStore(db)

    @method_metrics()
    async def create_session(
        self,
        *,
        actor: UserActor,
        body: AgentSessionCreateRequest,
        trace_id: str,
    ) -> AgentSessionResponse:
        if body.role_id not in entry_roles():
            raise AppError(
                f"{body.role_id!r} is not an agent a session can be opened on.",
                code="invalid_request",
            )
        profile_id = body.profile_id
        if profile_id:
            await self._profiles.get(profile_id, actor=actor)

        extra: dict = {}
        if body.job_id:
            extra["job_id"] = body.job_id

        client = get_deerflow_client(db=self._db)
        metadata = AgentRunMetadata(
            trace_id=trace_id,
            user_id=actor.user_id,
            profile_id=profile_id,
            session_id=None,
            # The run's skill is the role's default until a turn switches it; agentkit names
            # that field `skill_hint`, the same field the turn's metadata fills below.
            skill_hint=role(body.role_id).default_skill,
            extra=extra,
        )
        thread_id = await client.start_session(metadata=metadata)

        session = AgentSession(
            id=new_id("agsn"),
            user_id=actor.user_id,
            profile_id=profile_id,
            job_id=body.job_id,
            status=AgentSessionStatus.ACTIVE,
            deerflow_thread_id=thread_id,
            role_id=body.role_id,
            trace_id=trace_id,
        )
        await self._store.create(session)
        # Load server-side timestamps before commit/response (avoids async lazy-load).
        await self._db.refresh(session)
        await self._db.commit()
        return self._to_response(session)

    async def get_session(self, session_id: str, *, actor: UserActor) -> AgentSessionResponse:
        session = await self._require_session(session_id, actor=actor)
        return self._to_response(session)

    async def list_sessions(
        self,
        *,
        actor: UserActor,
        profile_id: str | None = None,
        role_id: str | None = None,
        limit: int = 20,
    ) -> AgentSessionListResponse:
        rows = await self._store.list_for_user(
            actor.user_id,
            profile_id=profile_id,
            role_id=role_id,
            limit=min(limit, 50),
        )
        session_ids = [s.id for s in rows]
        titles = await self._trace.first_ui_content(session_ids)
        return AgentSessionListResponse(
            sessions=[
                AgentSessionListItem(
                    id=s.id,
                    role_id=s.role_id,
                    status=s.status,
                    profile_id=s.profile_id,
                    title=titles.get(s.id),
                    created_at=s.created_at,
                    updated_at=s.updated_at,
                )
                for s in rows
            ]
        )

    async def list_messages(self, session_id: str, *, actor: UserActor) -> AgentMessageListResponse:
        await self._require_session(session_id, actor=actor)
        rows = await self._trace.list_ui_for_session(session_id)
        return AgentMessageListResponse(
            session_id=session_id,
            messages=[self._to_message_record(row) for row in rows],
        )

    async def _interview_of_resumed_chat(self, session) -> str | None:
        """The active interview this coach chat last recorded against, else None. Only for the
        interview role, and only while that interview is still running for the same profile."""
        if session.role_id != "coach-mock":
            return None
        mock_id = await self._trace.latest_mock_session_id(session.id)
        if mock_id is None:
            return None
        mock = await InterviewStore(self._db).get_mock_session(mock_id)
        if mock is None or mock.profile_id != session.profile_id:
            return None
        if mock.status != MockSessionStatus.ACTIVE:
            return None
        return mock_id

    @method_metrics()
    async def prepare_attachments(
        self, attachments: list[AgentAttachment], *, actor: UserActor, session_id: str
    ) -> list[AgentAttachment]:
        """Bind direct-upload keys and hydrate them for this turn (ADR-011 §6-C).

        Called from the route body before the SSE response exists, so every
        bind rejection is still an ordinary 4xx JSON the composer can show.
        Returns the attachments the turn should run on — for direct uploads
        that is a copy carrying the read-back bytes and the server-side mime.
        """
        return await prepare_direct_attachments(
            attachments, db=self._db, actor=actor, session_id=session_id
        )

    async def stream_message(
        self,
        session_id: str,
        *,
        actor: UserActor,
        content: str,
        attachments: list[AgentAttachment] | None = None,
        reply_locale: str = "zh-CN",
        ui_context: AgentUiContext | None = None,
        client_message_id: str | None = None,
    ) -> AsyncIterator[dict]:
        session = await self._require_session(session_id, actor=actor)
        if not (ui_context and ui_context.mock_session_id):
            # A chat reopened from the history list sends no interview in its context, so its
            # answers would not be recorded and the report would be empty. Its own ledger
            # still knows which interview it belongs to.
            resumed = await self._interview_of_resumed_chat(session)
            if resumed:
                ui_context = (
                    ui_context.model_copy(update={"mock_session_id": resumed})
                    if ui_context
                    else AgentUiContext(page="coach-agent", step="mock", mock_session_id=resumed)
                )
        if ui_context and ui_context.mock_session_id:
            await require_owned_references(
                RunScope(
                    db=self._db,
                    user_id=actor.user_id,
                    profile_id=session.profile_id,
                ),
                job_id=session.job_id,
                mock_session_id=ui_context.mock_session_id,
            )
        attachment_list = attachments or []
        # Checked before anything else costs money or time: a photo that is too big
        # should be refused while the user is still looking at the composer, not after
        # they have waited through a vision call for it.
        validate_inline_attachments(attachment_list)
        user_text = _format_user_message(content, attachment_list)
        message_id = new_id("agm")

        # R2 G2: `(session_id, client_message_id)` identifies one message.
        # A resend with the same id is the same message arriving again — the
        # retry button after a failed stream, a double send on a flaky
        # network — and it must never write a second user row ("静默双写" was
        # the defect). What it does instead is decided by the first attempt's
        # shape, and every branch is pinned in test_agent_client_message_id.py:
        #
        # * row exists, NO committed answer after it: reuse the row and let
        #   the turn re-run. This is the retry-button case and the contract
        #   TECH-API:219 documented before the ledger did: 模型仍会再跑一轮，
        #   因为第一次可能根本没跑完. A blanket 409 would break exactly this.
        # * row exists WITH a committed answer: the first attempt completed;
        #   re-running would pay the model twice and print the answer twice,
        #   so the resend is refused with 409 `duplicate_message` — the
        #   明确幂等错误码 the R2 plan's G2 allows.
        # * no row: insert normally. Two attempts that race past the lookup
        #   collide on the partial unique index; the loser is rolled back and
        #   refused (the DB is the only thing that can close that race, which
        #   is why the index stands beside this check, not instead of it).

        existing_user_row = (
            await self._trace.find_user_message(session.id, client_message_id)
            if client_message_id
            else None
        )
        if (
            existing_user_row is not None
            and await self._trace.has_assistant_reply_after(session.id, existing_user_row.seq)
        ):
            raise ConflictError("这条消息已经发送过了。", code="duplicate_message")
        persist_payload: dict[str, Any] = {}
        if existing_user_row is not None and existing_user_row.payload:
            persist_payload = dict(existing_user_row.payload)
        attachment_rows: list[dict[str, Any]] | None = None
        if attachment_list and existing_user_row is not None:
            stored_plan = persist_payload.get("attachments")
            settled = isinstance(stored_plan, list) and len(stored_plan) == len(
                attachment_list
            ) and all(
                isinstance(r, dict)
                and r.get("storage_key")
                and not r.get("storage_error")
                and not r.get("storage_pending")
                for r in stored_plan
            )
            # The first attempt's archive either stands (settled: re-uploading
            # the same bytes under a new key would orphan the old object and
            # make the media ledger lie) or is repaired (pending/error: the
            # upload step never finished, so this attempt's hydrated bytes
            # replace it).
            attachment_rows = None if settled else plan_attachment_rows(
                attachment_list,
                session_id=session.id,
                message_id=message_id,
            )
        elif attachment_list:
            # Attachment keys are minted HERE, deterministically from `message_id`,
            # and written into the row before a single byte is uploaded (B-1 §2.2).
            # The old order was PUT-then-row: a worker killed in between left a
            # bucket object with no row, and the GC cannot enumerate `agent/`
            # prefixes at all, so that leak was permanently invisible. Reversed,
            # the worst case is a row naming a key whose object is missing — which
            # one SQL query can count, and which history renders as a storage error
            # instead of a dead player.
            attachment_rows = plan_attachment_rows(
                attachment_list,
                session_id=session.id,
                message_id=message_id,
            )
            persist_payload["attachments"] = attachment_rows
        if ui_context is not None:
            persist_payload["ui_context"] = ui_context.model_dump()
        if attachment_rows is not None:
            persist_payload["attachments"] = attachment_rows

        # One row per user turn, carrying both halves: `content` is what the user
        # typed (the chat UI shows it), `payload.text` is what DeerFlow actually
        # received (profile digest / methodology / locale already wrapped in).
        # They differ on purpose and both are worth keeping — the first is the
        # transcript, the second is the only way to answer "what did the model
        # see that made it reply that". Only `content` is knowable this early;
        # `text` is backfilled below, once the message has been flattened.
        #
        # Written and committed NOW, not held in memory until the model stream
        # starts (B-1 §2.1). Everything between here and the first token is slow
        # — attachment uploads, a vision call, graph construction — and a worker
        # killed in that window used to take the whole message with it: the row
        # never existed, so history showed nothing and nothing could be reaped.
        if existing_user_row is not None:
            user_row = existing_user_row
            # Last attempt wins for the displayable state (the model input
            # `text` is backfilled further below, same rule): the retry button
            # resends the identical message, so on the happy path these are
            # writes that change nothing.
            user_row.content = user_text
            user_row.payload = persist_payload
            await self._db.commit()
        else:
            try:
                user_row = await self._trace.append(
                    trace_id_pk=new_id("agtr"),
                    session_id=session.id,
                    # seq 0 belongs to this session's `system_prompt` row, which is
                    # inserted later with an explicit seq (see the stream loop): the
                    # ledger reads back in seq order, so the prompt must sort first
                    # even though it is written last.
                    seq=max(await self._trace.next_seq(session.id), 1),
                    event_type="user_message",
                    ui_event="message",
                    role="user",
                    content=user_text,
                    payload=persist_payload,
                    user_id=actor.user_id,
                    profile_id=session.profile_id,
                    job_id=session.job_id,
                    mock_session_id=ui_context.mock_session_id if ui_context else None,
                    trace_id=session.trace_id,
                    client_message_id=client_message_id,
                )
                await self._db.commit()
            except IntegrityError:
                await self._db.rollback()
                # The race branch: both attempts passed the lookup above
                # simultaneously; the unique index made exactly one of them
                # real. The loser ends here — the client's retry then finds
                # the winner's row and reuses it.
                raise ConflictError(
                    "这条消息已经发送过了。",
                    code="duplicate_message",
                ) from None

        if attachment_rows is not None:
            # The row is durable before the bytes move (see `plan_attachment_rows`).
            # An upload failure is recorded on the row, never raised: the turn must
            # go on without its archive rather than not happen at all.
            attachment_rows = await upload_pending_attachments(
                attachment_list,
                attachment_rows,
                session_id=session.id,
                message_id=message_id,
            )
            user_row.payload = {**user_row.payload, "attachments": attachment_rows}
            await self._db.commit()

        client = get_deerflow_client(db=self._db)

        flatten_task = asyncio.create_task(
            flatten_message_for_text_agent(content, attachment_list),
        )
        # The API adapter wraps this stream with `with_heartbeat`, so liveness
        # pings stay at the transport boundary while this service awaits prep work.
        agent_message = await flatten_task
        hint = session.role_id or default_role().id
        if hint not in entry_roles():
            # A session opened on an agent that has since been retired. Running it would
            # mean a turn with no tool surface, which looks like a working agent that does
            # nothing.
            raise AppError(
                "This conversation belongs to an agent that is no longer available. "
                "Please start a new one.",
                code="agent_retired",
            )
        # The turn's role prepares its context and may switch to another of its skills.
        # The skill decides the tool surface and the methodology, so it is decided before the
        # run metadata is built.
        declared = role(hint)
        turn_ctx = TurnContext(
            db=self._db,
            profiles=self._profiles,
            actor=actor,
            profile_id=session.profile_id,
            job_id=session.job_id,
            ui_context=ui_context,
            default_skill=declared.default_skill,
            reply_locale=reply_locale,
        )
        provider = TURN_PROVIDERS[declared.turn] if declared.turn else None
        facts = facts_common(ui_context)
        if provider is not None:
            facts |= await provider.gather(turn_ctx)
        runtime_skill = resolve_turn_skill(declared, facts)
        mock_session_id = ui_context.mock_session_id if ui_context else None
        interview_turn = records_mock_answer(
            turn=declared.turn,
            runtime_skill=runtime_skill,
            default_skill=declared.default_skill,
            mock_session_id=mock_session_id,
        )
        answered_on_table: str | None = None
        # The candidate's own words, before the turn's context is wrapped around them. The server's
        # flow reads commands ("下一题", "结束") from these, not from the wrapped text.
        candidate_words = agent_message
        if interview_turn:
            # Written here, before the model runs, so a report never depends on the interviewer
            # remembering to save what the candidate said. The text is the user's own words (with
            # any photo already read into text), before the turn's context is wrapped around it.
            answered_on_table = await record_mock_answer(
                self._db,
                profile_id=session.profile_id,
                mock_session_id=mock_session_id,
                text=agent_message,
                message_id=client_message_id,
            )
        if provider is not None:
            agent_message = provider.message(turn_ctx, facts, runtime_skill, agent_message)
        role_family = facts.get("role_family")

        # The reply-language rule is no longer prepended here. It is the first
        # section of the standing block `JCProductRulesMiddleware` injects as
        # system content, so prepending it too made the model receive the same
        # instruction twice per turn, in two voices, with the weaker copy
        # sitting in front of the user's actual question.

        # `system_prompt` has to land at seq 0, but its text is only knowable
        # from inside the stream loop below (DeerFlow renders it lazily, on
        # the first `stream()` call that actually builds the agent -- see
        # `DeerFlowClient._ensure_agent`). The user row is already durable, so
        # the loop inserts the prompt with an explicit `seq=0` when it arrives
        # instead of the row being held back for it.
        trace_needs_system_prompt = not await self._trace.has_system_prompt(session.id)
        # Both halves of the turn, now that the model input is known. `content`
        # (written above) stays the user's words; this is the wrapped text the
        # model actually received.
        user_row.payload = {**user_row.payload, "text": agent_message}

        metadata = AgentRunMetadata(
            trace_id=session.trace_id or "",
            user_id=actor.user_id,
            profile_id=session.profile_id,
            session_id=session.id,
            skill_hint=runtime_skill,
            extra={
                **({"job_id": session.job_id} if session.job_id else {}),
                "reply_locale": reply_locale,
                "role_family": role_family,
                "mock_session_id": ui_context.mock_session_id if ui_context else None,
            },
        )

        assistant_parts: list[str] = []
        terminal_done: dict[str, Any] | None = None
        had_tool_activity = False
        had_error = False
        # `agent_message` has already been flattened above, which for an image means
        # the vision model has already been paid for and its text is in the string.
        # Passing the attachments along as well made the harness flatten a second
        # time: every image was OCR'd twice and the transcript appeared twice in the
        # prompt. The harness keeps its own flattening for callers that have not done
        # it; this one has, so it sends text only.
        # Commit trace setup before waiting on the model. InnoDB FK/read locks
        # must not span model latency or block an independent confirm request.
        await self._db.commit()
        # An interview turn is decided by the server (ADR-008): the flow's reply is the event
        # stream, and the model is not asked to run the interview. Any other turn is a model turn.
        # Phase timing is what turns "the agent was slow" into a number an
        # operator can act on: build (graph + skills), ttft (send → first
        # token), generate (first token → done). Recorded even on failure, so a
        # timeout is visible as a slow phase rather than an absent sample.
        turn_started = asyncio.get_running_loop().time()
        first_token_at: float | None = None
        turn_role = session.role_id or "unknown"
        _turn_span = inflight_turn()
        _turn_span.__enter__()
        # Declared before the try: the `finally` below must be able to flush it
        # even when the exception is raised before the stream loop starts.
        pending_rows: list[dict[str, Any]] = []
        try:
            if interview_turn:
                flow_reply = await run_mock_turn(
                    self._db,
                    user_id=actor.user_id,
                    profile_id=session.profile_id,
                    mock_session_id=mock_session_id,
                    text=candidate_words,
                    answered=answered_on_table is not None,
                    reply_locale=reply_locale,
                )
                if flow_reply is None:
                    raise AppError("这场模拟面试不存在或已不可用。", code="mock_session_missing")
                events = _reply_events(flow_reply)
            else:
                events = client.stream_message(
                    session.deerflow_thread_id,
                    agent_message,
                    metadata=metadata,
                )
            async for event in events:
                event_type = event.get("type")
                if first_token_at is None and event_type in {"token", "system_prompt_rendered"}:
                    first_token_at = asyncio.get_running_loop().time()
                    record_agent_phase(phase="ttft", duration=first_token_at - turn_started)
                if event_type == "done":
                    # The UI may drain its follow-up queue immediately on done. Hold
                    # that signal until the final assistant/history transaction commits.
                    terminal_done = event
                    continue
                if event_type == "system_prompt_rendered":
                    # Internal-only: `_stream_producer` emits this once per run from
                    # the worker thread, never a real DeerFlow event, so it must not
                    # reach the SSE client (`continue`, not `yield`). Written at
                    # seq 0 only the first time this session sees it; a later turn
                    # on the same session still gets this event (the embedded
                    # client always renders a prompt), but `has_system_prompt`
                    # already answered true for it below so it is dropped there
                    # instead of here, keeping the "only once" rule in one place.
                    if trace_needs_system_prompt:
                        # Explicit seq 0: the session's first ledger row by ORDER, but
                        # not by insert order — the user message is already written at
                        # seq >= 1 (B-1 §2.1), because holding it back was what lost
                        # messages when a worker died mid-turn. The unique index on
                        # (session_id, seq) is untouched: `next_seq` returns max+1 and
                        # can never hand out 0 to anyone else.
                        await self._trace.append(
                            trace_id_pk=new_id("agtr"),
                            session_id=session.id,
                            seq=0,
                            event_type="system_prompt",
                            role="system",
                            payload={"text": event.get("content") or ""},
                            user_id=actor.user_id,
                            profile_id=session.profile_id,
                            job_id=session.job_id,
                            mock_session_id=ui_context.mock_session_id if ui_context else None,
                            trace_id=session.trace_id,
                        )
                        trace_needs_system_prompt = False
                    if pending_rows:
                        await self._trace.append_batch(pending_rows, session_id=session.id)
                        pending_rows.clear()
                    await self._db.commit()
                    continue
                # The harness attaches `diagnostics` (exception type, stage, full
                # traceback) to a failed run's `error` event so the trace writer
                # below can store it. It is removed from the dict that goes out over
                # SSE: a traceback in a chat bubble is both useless to the user and
                # an information leak, and the frontend sanitizer never reads it.
                # `pop` rather than a copy because `_append_trace_for_stream_event`
                # runs after this and reads the key off the same object -- so the
                # value is lifted into a local here and handed to the trace writer.
                diagnostics = event.pop("diagnostics", None) if event_type == "error" else None
                if event_type == "confirm" and not isinstance(event.get("patch"), dict):
                    event = await hydrate_confirmation_event(
                        RunScope(
                            db=self._db,
                            user_id=actor.user_id,
                            profile_id=session.profile_id,
                            session_id=session.id,
                        ),
                        event,
                    )
                if event_type == "error":
                    had_error = True
                if event_type == "token":
                    assistant_parts.append(_extract_text(event.get("content")))
                elif event_type in _TOOL_ACTIVITY_EVENT_TYPES:
                    had_tool_activity = True
                if event_type in _PERSIST_EVENT_TYPES:
                    await self._trace.lock_session(session.id)
                    if event_type in {"tool_start", "confirm"}:
                        log_product_event(
                            f"agent_{event_type}",
                            trace_id=session.trace_id,
                            user_id=actor.user_id,
                            profile_id=session.profile_id,
                            session_id=session.id,
                            name=event.get("name"),
                            confirm_id=event.get("confirm_id"),
                        )
                row = self._trace_row_for_stream_event(
                    session, actor, ui_context, event, diagnostics=diagnostics
                )
                if row is not None:
                    pending_rows.append(row)
                # Events the user can act on are committed before they are published:
                # a disconnect must not erase a visible confirmation or error. The rest
                # accumulate and go in one batch at the end of the turn — each commit
                # is a round-trip to a database 166 ms away, and a turn emits dozens of
                # reasoning/tool events that nobody is waiting on individually.
                if event_type in _COMMIT_NOW_EVENT_TYPES and pending_rows:
                    await self._trace.append_batch(pending_rows, session_id=session.id)
                    pending_rows.clear()
                    await self._db.commit()
                # Internal full-size audit payloads belong only to jc_agent_trace,
                # not the UI wire projection (nor duplicated in message payload_json).
                yield {k: v for k, v in event.items() if k not in {"full_content", "full_result"}}
                if event_type == "usage":
                    yield build_context_usage_event(
                        prompt_tokens=int(event.get("prompt_tokens") or 0),
                        completion_tokens=int(event.get("completion_tokens") or 0),
                        total_tokens=int(event.get("total_tokens") or 0),
                        limit_tokens=settings.resolved_context_token_limit,
                    )

            final_content = _finalize_assistant_content(
                assistant_parts,
                had_tool_activity and not had_error,
            )
            if final_content:
                pending_rows.append(
                    {
                        "trace_id_pk": new_id("agtr"),
                        "session_id": session.id,
                        "event_type": "assistant_message",
                        "ui_event": "message",
                        "role": "assistant",
                        "content": final_content,
                        "payload": {"text": final_content},
                        "user_id": actor.user_id,
                        "profile_id": session.profile_id,
                        "job_id": session.job_id,
                        "mock_session_id": ui_context.mock_session_id if ui_context else None,
                        "trace_id": session.trace_id,
                    }
                )
            # Everything the turn accumulated goes in one transaction, including the
            # final assistant message. This has to happen BEFORE `done` is yielded: the
            # UI reloads history as soon as it sees that event, and a reader that raced
            # the flush would show a turn with a hole where its reasoning used to be.
            if pending_rows:
                await self._trace.append_batch(pending_rows, session_id=session.id)
                pending_rows.clear()
            await self._db.commit()
            turn_ended = asyncio.get_running_loop().time()
            if first_token_at is not None:
                record_agent_phase(phase="generate", duration=turn_ended - first_token_at)
            record_agent_phase(
                phase="turn",
                duration=turn_ended - turn_started,
                outcome="error" if had_error else "ok",
            )
            record_agent_turn(role=turn_role, status="error" if had_error else "success")
        finally:
            # Flush what the turn accumulated even when the stream died or the
            # client walked away. Before this, an exception between a
            # `thinking`/`tool_start` event and the end of the turn dropped every
            # row already built for it — the transcript kept the user's message
            # and nothing after it. The inflight gauge had the same hole: it stayed
            # raised forever, which is exactly the alert it exists to give.
            if pending_rows:
                await self._flush_pending_rows(session.id, pending_rows)
                pending_rows.clear()
            _turn_span.__exit__(None, None, None)
        if terminal_done is not None:
            yield terminal_done

    async def cancel_run(self, session_id: str, *, actor: UserActor) -> dict[str, bool]:
        session = await self._require_session(session_id, actor=actor)
        from jc.adapters.deerflow_harness_client import request_session_cancel

        # The request is stored, so the worker running this session stops it within
        # CANCEL_POLL_SEC whichever worker received this call. `cancelled` says whether this
        # worker held the run; it is False for a run in another worker, which is not an error.
        cancelled = request_session_cancel(session.id)
        session.cancel_requested_at = datetime.now(UTC)
        await self._db.commit()
        return {"cancelled": cancelled, "requested": True}

    @method_metrics()
    async def confirm_patch(
        self,
        session_id: str,
        *,
        actor: UserActor,
        body: AgentConfirmRequest,
    ) -> AgentConfirmResponse:
        session = await self._require_session(session_id, actor=actor)
        scope = RunScope(
            db=self._db,
            user_id=actor.user_id,
            profile_id=session.profile_id,
            session_id=session.id,
        )
        if not body.approved:
            pending = await load_confirmation(scope, body.confirm_id)
            if pending.status == "applied":
                raise ConflictError(
                    "这条修改已保存，不能再拒绝；如需撤销请使用版本历史。",
                    code="confirmation_applied",
                )
            if pending.status == "pending":
                pending.status = "rejected"
                await self._trace.append(
                    trace_id_pk=new_id("agtr"),
                    session_id=session.id,
                    role="user",
                    event_type="confirm_rejected",
                    ui_event="confirm_rejected",
                    content=None,
                    payload={"confirm_id": body.confirm_id},
                )
            await self._db.commit()
            return AgentConfirmResponse(
                status="rejected", confirm_id=body.confirm_id, profile_id=session.profile_id
            )

        result = await apply_confirmed_patch(
            scope, confirm_id=body.confirm_id, edited_patch=body.edited_patch
        )
        edited = bool(result.get("edited"))
        if not result.pop("already_applied", False):
            await self._trace.append(
                trace_id_pk=new_id("agtr"),
                session_id=session.id,
                role="assistant",
                event_type="confirm_applied",
                ui_event="confirm_applied",
                content=f"Profile updated to version {result.get('version')}",
                payload={
                    "confirm_id": body.confirm_id,
                    "profile_id": result.get("id"),
                    "version": result.get("version"),
                    "status": "applied",
                    "edited": edited,
                },
            )
        await self._db.commit()
        return AgentConfirmResponse(
            status="applied",
            confirm_id=body.confirm_id,
            profile_id=result.get("id") or session.profile_id,
            version=result.get("version"),
            edited=edited,
        )

    async def read_photo_source(
        self,
        session_id: str,
        *,
        message_id: str,
        attachment_index: int,
        actor: UserActor,
    ) -> Response:
        from jc.services.agent_photo_service import read_photo_source

        session = await self._require_session(session_id, actor=actor)
        raw, mime = await read_photo_source(
            RunScope(
                db=self._db,
                user_id=actor.user_id,
                profile_id=session.profile_id,
                session_id=session.id,
            ),
            message_id=message_id,
            attachment_index=attachment_index,
        )
        return Response(
            raw,
            media_type=mime,
            headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
        )

    async def _require_session(self, session_id: str, *, actor: UserActor) -> AgentSession:
        session = await self._store.get_by_id(session_id)
        if session is None or session.user_id != actor.user_id:
            raise NotFoundError("会话不存在或已删除。", code="agent_session_not_found")
        return session

    # Which chat widget a stream event becomes. Absent = an audit-only row the UI
    # never draws. This is the single mapping: the writer sets `ui_event` once and
    # every reader filters on it, instead of each reader re-deriving the decision.
    _UI_EVENT_MAP = {
        "thinking": "thinking",
        "tool_start": "tool_start",
        "tool": "tool_result",
        "tool_result": "tool_result",
        "plan_todos": "plan_todos",
        "subagent_start": "subagent_start",
        "subagent_done": "subagent_done",
        "confirm": "confirm",
        "usage": "usage",
        "skill": "skill",
        "error": "error",
    }

    # The canonical ledger name for a stream event. Separate from UI naming
    # because "what this event is" and "how the chat draws it" differ: a
    # `tool_start` is a `tool_call` in the ledger, and reasoning is `reasoning`
    # there but a `thinking` bubble in the UI.
    _TRACE_EVENT_MAP = {
        "thinking": "reasoning",
        "tool_start": "tool_call",
        "tool": "tool_result",
        "tool_result": "tool_result",
        "plan_todos": "plan_todos",
        "subagent_start": "subagent_start",
        "subagent_done": "subagent_done",
        "confirm": "confirm",
        "usage": "usage",
        "skill": "skill",
        "error": "error",
    }

    async def _flush_pending_rows(self, session_id: str, rows: list[dict[str, Any]]) -> None:
        """Persist accumulated ledger rows from a `finally`, surviving cancellation.

        Called after the turn is already over — normally by the `finally` that
        guarantees they are not lost when the stream raised or the client
        disconnected. Two things make that harder than a plain await:

        1. **The task may already be cancelled.** Awaiting inside a cancelled
           task re-raises `CancelledError` at the first suspension point, so a
           bare `await append_batch(...)` in `finally` would skip the write it
           exists to perform. `shield` keeps the inner coroutine running when the
           outer task is cancelled.
        2. **The session may be in a failed transaction.** A raise mid-turn can
           leave the session unusable; `rollback` first so the insert is not
           rejected with a "current transaction is aborted" error that hides the
           original failure.

        A failure here is logged, not raised: the turn has already ended, and an
        exception escaping this would replace the caller's real error with a
        bookkeeping one.
        """
        try:
            await self._db.rollback()
        except Exception:  # noqa: BLE001 - nothing to recover; the insert may still work
            logger.debug("rollback before ledger flush failed", exc_info=True)
        try:
            await asyncio.shield(self._trace.append_batch(rows, session_id=session_id))
            await asyncio.shield(self._db.commit())
        except asyncio.CancelledError:
            # Still write what we can on a best-effort basis, then let the
            # cancellation propagate — swallowing it would break task semantics.
            logger.warning(
                "ledger flush interrupted by cancellation; %d row(s) may be lost", len(rows)
            )
            raise
        except Exception:  # noqa: BLE001
            logger.warning(
                "ledger flush failed after turn ended; %d row(s) lost", len(rows), exc_info=True
            )

    def _trace_row_for_stream_event(
        self,
        session: AgentSession,
        actor: UserActor,
        ui_context: AgentUiContext | None,
        event: dict[str, Any],
        diagnostics: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """Build the ledger row for one stream event, without writing it.

        This replaces the pair of writers that used to exist — one for the UI
        projection, one for the audit ledger, both reading the same event — so
        every tool call and every reasoning block was stored twice. Now one row
        carries both faces: `ui_event`/`content` for the chat, `payload` for
        audit.
        """
        stream_type = str(event.get("type") or "event")
        ledger_type = self._TRACE_EVENT_MAP.get(stream_type)
        if ledger_type is None:
            return None

        ui_event = self._UI_EVENT_MAP.get(stream_type)
        payload: dict[str, Any]
        content: str | None = None

        if ledger_type == "reasoning":
            # `full_content` is the untruncated text `_map_raw_event` adds beside
            # the UI-sized `content`.
            content = event.get("full_content") or event.get("content") or ""
            payload = {"text": content}
        elif ledger_type == "tool_call":
            payload = {"name": event.get("name"), "arguments": event.get("args")}
        elif ledger_type == "tool_result":
            content = event.get("result") or ""
            payload = {
                "name": event.get("name"),
                "result": event.get("full_result") or event.get("result") or "",
            }
        elif ledger_type == "error":
            # The traceback lives under the failure's own keys rather than
            # flattened into `message`, so the admin console can render "what
            # broke" separately from "what the user was told", and a reader can
            # tell a run that died before reaching the model apart from one that
            # died on its final answer.
            content = event.get("message") or ""
            payload = {"message": content}
            if diagnostics:
                payload.update(
                    {
                        "exception_type": diagnostics.get("exception_type"),
                        "stage": diagnostics.get("stage"),
                        "open_tools": diagnostics.get("open_tools") or [],
                        "traceback": diagnostics.get("traceback") or "",
                    }
                )
        else:
            payload = {
                k: v
                for k, v in event.items()
                if k not in {"type", "content", "full_content", "full_result"}
            }
            raw = event.get("content")
            content = raw if isinstance(raw, str) else None

        return {
            "trace_id_pk": new_id("agtr"),
            "session_id": session.id,
            "event_type": ledger_type,
            "ui_event": ui_event,
            "role": "tool" if ledger_type == "tool_result" else "assistant",
            "content": content,
            "payload": payload,
            "user_id": actor.user_id,
            "profile_id": session.profile_id,
            "job_id": session.job_id,
            "mock_session_id": ui_context.mock_session_id if ui_context else None,
            "trace_id": session.trace_id,
        }

    @staticmethod
    def _to_message_record(row: AgentTrace) -> AgentMessageRecord:
        # Signed media URLs outlive nothing; a transcript outlives everything. The
        # stored URL is only a cache, so replaying re-signs from `storage_key`.
        payload = resign_persisted_attachments(row.payload) if row.payload else None
        return AgentMessageRecord(
            id=row.id,
            session_id=row.session_id,
            role=row.role,
            # R2 G1: the optimistic bubble merges back onto this row by it.
            client_message_id=row.client_message_id,
            # The wire keeps its own vocabulary: this endpoint has always spoken
            # `event_type` in UI terms, and `ui_event` is exactly that.
            event_type=row.ui_event or row.event_type,
            content=row.content,
            payload=payload,
            created_at=row.created_at,
        )

    @staticmethod
    def _to_response(session: AgentSession) -> AgentSessionResponse:
        return AgentSessionResponse(
            id=session.id,
            deerflow_thread_id=session.deerflow_thread_id,
            role_id=session.role_id,
            status=session.status,
            profile_id=session.profile_id,
            created_at=session.created_at,
        )
