"""Persist sandbox provider outcomes for message attempts.

Revision ID: 0007_provider_attempt_results
Revises: 0006_message_attempts
"""

import sqlalchemy as sa
from alembic import op

revision = "0007_provider_attempt_results"
down_revision = "0006_message_attempts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("message_attempts", sa.Column("provider_reference", sa.String(120)))
    op.drop_constraint("ck_message_attempts_status", "message_attempts", type_="check")
    op.create_check_constraint(
        "ck_message_attempts_status",
        "message_attempts",
        "status IN ('PROCESSING', 'ACCEPTED', 'SKIPPED_NO_CONSENT', "
        "'SKIPPED_CHANNEL_UNAVAILABLE', 'CANCELLED', 'RETRYABLE_FAILURE', 'PERMANENT_FAILURE')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_message_attempts_status", "message_attempts", type_="check")
    op.create_check_constraint(
        "ck_message_attempts_status",
        "message_attempts",
        "status IN ('PROCESSING', 'SKIPPED_NO_CONSENT', 'SKIPPED_CHANNEL_UNAVAILABLE', "
        "'CANCELLED', 'RETRYABLE_FAILURE', 'PERMANENT_FAILURE')",
    )
    op.drop_column("message_attempts", "provider_reference")
