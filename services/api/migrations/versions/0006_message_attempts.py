"""Persist processing attempts for idempotent worker execution.

Revision ID: 0006_message_attempts
Revises: 0005_templates_campaigns_outbox
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006_message_attempts"
down_revision = "0005_templates_campaigns_outbox"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "message_attempts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "workspace_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "message_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("messages.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(40), nullable=False),
        sa.Column("error_code", sa.String(80)),
        sa.Column(
            "started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint(
            "message_id", "attempt_number", name="uq_message_attempts_message_number"
        ),
        sa.CheckConstraint("attempt_number > 0", name="ck_message_attempts_number_positive"),
        sa.CheckConstraint(
            "status IN ('PROCESSING', 'SKIPPED_NO_CONSENT', 'SKIPPED_CHANNEL_UNAVAILABLE', "
            "'CANCELLED', 'RETRYABLE_FAILURE', 'PERMANENT_FAILURE')",
            name="ck_message_attempts_status",
        ),
    )
    op.create_index("ix_message_attempts_workspace_id", "message_attempts", ["workspace_id"])
    op.create_index("ix_message_attempts_message_id", "message_attempts", ["message_id"])


def downgrade() -> None:
    op.drop_index("ix_message_attempts_message_id", table_name="message_attempts")
    op.drop_index("ix_message_attempts_workspace_id", table_name="message_attempts")
    op.drop_table("message_attempts")
