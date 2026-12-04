"""Expo push device tokens and best-effort delivery.

Push is an enhancement, never a precondition: the in-app inbox keeps working
when Expo is unconfigured, unreachable, or slow. `send_push` therefore catches
every failure (network, HTTP status, malformed response) and logs a warning; no
caller is asked to handle push errors. `JC_EXPO_PUSH_ENABLED` is the single
kill switch, and it defaults to off so a developer box or a test never reaches
the network.

Delivery is one HTTP call per chunk of at most 100 tokens — Expo's documented
batch limit. The payload is the Expo Push API shape (`to`, `title`, `body`,
`data`, `sound`), not a hand-rolled one.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

import httpx
from agentkit.common.ids import new_id
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from jc.agent.reply_locale import normalize_reply_locale
from jc.config import settings
from jc.models.push_token import PushToken

logger = logging.getLogger(__name__)

EXPO_PUSH_URL = "https://exp.host/--/api/v2/push/send"
#: Expo rejects a request carrying more than this many messages.
MAX_CHUNK = 100
#: A push is time-sensitive but never worth holding a request for. Ten seconds
#: is longer than Expo's normal p99 and short enough not to delay a worker.
HTTP_TIMEOUT_SECONDS = 10.0

#: Push copy for the one event that reaches a device today: a finished mock
#: report. Keyed by canonical reply locale so the notification speaks the same
#: language the report itself was written in. Every supported locale has an
#: entry; `normalize_reply_locale` guarantees an unknown tag lands on zh-CN.
MOCK_REPORT_READY_COPY: dict[str, tuple[str, str]] = {
    "zh-CN": (
        "模拟面试报告已生成",
        "评分、改进建议和追问清单已经可以在面试归档中查看。",
    ),
    "zh-TW": (
        "模擬面試報告已生成",
        "評分、改進建議和追問清單已經可以在面試歸檔中查看。",
    ),
    "en-US": (
        "Your mock interview report is ready",
        "Scores, improvement notes and follow-up questions are now in your interview archive.",
    ),
    "ja-JP": (
        "模擬面接レポートが完成しました",
        "スコア、改善提案、追加質問は面接アーカイブで確認できます。",
    ),
    "ko-KR": (
        "모의 면접 리포트가 준비되었습니다",
        "점수, 개선 제안 및 추가 질문을 면접 아카이브에서 확인할 수 있습니다.",
    ),
    "fr-FR": (
        "Votre rapport d'entretien simulé est prêt",
        "Scores, conseils d'amélioration et questions de suivi sont dans vos archives d'entretien.",
    ),
    "es-ES": (
        "Tu informe de entrevista simulada está listo",
        "Las puntuaciones, sugerencias de mejora y preguntas de seguimiento ya están en tu archivo.",
    ),
    "de-DE": (
        "Ihr Probeinterview-Bericht ist fertig",
        "Bewertungen, Verbesserungshinweise und Rückfragen sind jetzt in Ihrem Interview-Archiv.",
    ),
}


def mock_report_ready_copy(locale: str | None) -> tuple[str, str]:
    """Title and body for the report-ready push, in the session's language."""
    return MOCK_REPORT_READY_COPY[normalize_reply_locale(locale)]


async def register_token(
    db: AsyncSession,
    *,
    user_id: str,
    token: str,
    platform: str,
) -> PushToken:
    """Insert a token, or refresh the existing row.

    Upsert by token, not by (user, token): an install has one token, and signing
    into another account on that device must move it rather than leave the old
    account receiving its notifications.
    """
    token = token.strip()
    now = datetime.now(UTC)
    existing = (
        await db.execute(select(PushToken).where(PushToken.token == token))
    ).scalar_one_or_none()
    if existing is None:
        row = PushToken(
            id=new_id("push"),
            user_id=user_id,
            token=token,
            platform=platform,
            last_seen_at=now,
        )
        db.add(row)
    else:
        existing.user_id = user_id
        existing.platform = platform
        existing.last_seen_at = now
        row = existing
    await db.commit()
    return row


async def revoke_token(db: AsyncSession, *, user_id: str, token: str) -> bool:
    """Remove a token only when it belongs to this user.

    The ownership predicate is part of the DELETE: a caller cannot revoke
    someone else's device by guessing its token.
    """
    result = await db.execute(
        delete(PushToken).where(
            PushToken.user_id == user_id,
            PushToken.token == token.strip(),
        )
    )
    await db.commit()
    return result.rowcount == 1


async def send_push(
    db: AsyncSession,
    *,
    user_ids: list[str] | tuple[str, ...],
    title: str,
    body: str,
    data: dict[str, Any] | None = None,
) -> int:
    """Deliver one notification to every push token of `user_ids`.

    Returns the number of messages handed to Expo (not the number accepted; the
    response is advisory and delivery is best-effort). Zero when push is off,
    there are no tokens, or anything went wrong.
    """
    if not settings.jc_expo_push_enabled or not user_ids:
        return 0

    try:
        rows = (
            await db.execute(
                select(PushToken).where(PushToken.user_id.in_(list(set(user_ids))))
            )
        ).scalars().all()
        tokens = [row.token for row in rows]
        if not tokens:
            return 0

        payload_data = data or {}
        sent = 0
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
            for start in range(0, len(tokens), MAX_CHUNK):
                chunk = tokens[start : start + MAX_CHUNK]
                payload = [
                    {
                        "to": token,
                        "title": title,
                        "body": body,
                        "data": payload_data,
                        "sound": "default",
                    }
                    for token in chunk
                ]
                response = await client.post(
                    EXPO_PUSH_URL,
                    json=payload,
                    headers={"Accept": "application/json"},
                )
                response.raise_for_status()
                sent += len(chunk)
        return sent
    except Exception:  # noqa: BLE001 - push must never break its caller
        logger.warning("Expo push delivery failed", exc_info=True)
        return 0
