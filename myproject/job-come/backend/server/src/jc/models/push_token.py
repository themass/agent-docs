"""Push notification device tokens.

One row per Expo push token. The token is the natural identity: Expo issues it
per app install, and re-registering the same token (the app being reopened, a
different account signing in on the same device) must update the row rather
than add a second one. `token` is therefore unique, and `user_id` may move when
a device changes hands.

The user foreign key cascades: deleting an account must not leave a token that
would keep delivering that account's notifications to the device. The service
also deletes them explicitly so the behaviour does not depend on whether a test
database enabled foreign keys.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from jc.db.base import Base
from jc.db.mixins import TimestampMixin
from jc.db.types import UTCDateTime


class PushToken(Base, TimestampMixin):
    __tablename__ = "jc_push_token"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(32),
        ForeignKey("jc_user.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    #: The Expo push token (`ExponentPushToken[...]` / `ExpoPushToken[...]`).
    token: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    #: "android" or "ios". Stored for diagnostics and per-platform delivery
    #: decisions; Expo itself routes on the token.
    platform: Mapped[str] = mapped_column(String(16), nullable=False)
    #: Last time this install told the server it is alive. Older tokens are the
    #: ones Expo will report as unregistered.
    last_seen_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)
