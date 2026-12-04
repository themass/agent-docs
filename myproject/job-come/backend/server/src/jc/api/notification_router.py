"""In-app notification routes."""

from __future__ import annotations

from agentkit.web.auth import UserActor
from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from jc.api.deps import get_db, require_user
from jc.schemas.notification import (
    NotificationDismissRequest,
    NotificationListResponse,
    NotificationReadRequest,
    PushTokenRegisterRequest,
)
from jc.services import push_service
from jc.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["notifications"])


def get_notification_service(db: AsyncSession = Depends(get_db)) -> NotificationService:
    return NotificationService(db)


@router.get("", response_model=NotificationListResponse, summary="消息列表")
async def list_notifications(
    actor: UserActor = Depends(require_user),
    svc: NotificationService = Depends(get_notification_service),
) -> NotificationListResponse:
    return await svc.list_for_actor(actor=actor)


@router.post("/read", response_model=NotificationListResponse, summary="标记已读")
async def mark_notifications_read(
    body: NotificationReadRequest,
    actor: UserActor = Depends(require_user),
    svc: NotificationService = Depends(get_notification_service),
) -> NotificationListResponse:
    return await svc.mark_read(actor=actor, body=body)


@router.post("/dismiss", response_model=NotificationListResponse, summary="关闭消息")
async def dismiss_notifications(
    body: NotificationDismissRequest,
    actor: UserActor = Depends(require_user),
    svc: NotificationService = Depends(get_notification_service),
) -> NotificationListResponse:
    return await svc.dismiss(actor=actor, body=body)


@router.post(
    "/push-tokens",
    status_code=204,
    summary="注册设备推送 token",
    description="按 token 幂等：同一设备重新注册会更新归属与 last_seen_at，不会新增一行。",
)
async def register_push_token(
    body: PushTokenRegisterRequest,
    actor: UserActor = Depends(require_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    await push_service.register_token(
        db, user_id=actor.user_id, token=body.token, platform=body.platform
    )
    return Response(status_code=204)


@router.delete(
    "/push-tokens/{token}",
    status_code=204,
    summary="注销设备推送 token",
    description="只能注销当前账号自己的 token；不属于该账号时同样返回 204，不泄露 token 归属。",
)
async def revoke_push_token(
    token: str,
    actor: UserActor = Depends(require_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    await push_service.revoke_token(db, user_id=actor.user_id, token=token)
    return Response(status_code=204)
