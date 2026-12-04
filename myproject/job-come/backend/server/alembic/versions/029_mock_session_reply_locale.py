"""Persist the mock interview's reply language on the session itself.

The reviewer used to read the language out of `coverage["reply_locale"]`, which
is populated only when a turn carries one. A session reviewed straight after
creation therefore had no language, and a later turn's locale could disagree
with the one the session was created with. The column makes the creation-time
choice the session's own fact.

`server_default` is kept, not dropped after the backfill: sessions created by a
deploy that has not yet shipped the writer change, and rows inserted outside the
ORM, must still be valid. Existing rows get `zh-CN`, the same default the
schema declares and the value `normalize_reply_locale(None)` returns.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "029_mock_session_reply_locale"
down_revision: str | None = "028_client_message_id"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _columns(bind) -> set[str]:
    return {c["name"] for c in sa.inspect(bind).get_columns("jc_mock_session")}


def upgrade() -> None:
    bind = op.get_bind()
    if "reply_locale" in _columns(bind):
        return  # half-applied deploy; the column is what the model expects
    op.add_column(
        "jc_mock_session",
        sa.Column(
            "reply_locale",
            sa.String(16),
            nullable=False,
            server_default="zh-CN",
        ),
    )


def downgrade() -> None:
    if "reply_locale" in _columns(op.get_bind()):
        op.drop_column("jc_mock_session", "reply_locale")
