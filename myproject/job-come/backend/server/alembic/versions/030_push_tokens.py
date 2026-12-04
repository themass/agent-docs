"""Device push tokens (`jc_push_token`).

New table, no backfill. `token` is unique because Expo issues one token per
install and re-registration must update rather than duplicate. `user_id`
cascades so an account deletion cannot leave a live delivery target behind.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "030_push_tokens"
down_revision: str | None = "029_mock_session_reply_locale"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    if sa.inspect(bind).has_table("jc_push_token"):
        return  # half-applied deploy; the table below is what the model expects
    op.create_table(
        "jc_push_token",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column(
            "user_id",
            sa.String(32),
            sa.ForeignKey("jc_user.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token", sa.String(255), nullable=False, unique=True),
        sa.Column("platform", sa.String(16), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_jc_push_token_user_id", "jc_push_token", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_jc_push_token_user_id", table_name="jc_push_token")
    op.drop_table("jc_push_token")
