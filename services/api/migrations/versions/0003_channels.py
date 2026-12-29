"""Cria a tabela de canais sandbox.

Revision ID: 0003_channels
Revises: 0002_auth_workspaces_audit
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_channels"
down_revision: str | None = "0002_auth_workspaces_audit"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "channels",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("workspace_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column(
            "provider",
            sa.String(length=20),
            sa.CheckConstraint("provider = 'SANDBOX'", name="ck_channels_provider_sandbox"),
            nullable=False,
        ),
        sa.Column("external_reference", sa.String(length=120), nullable=False),
        sa.Column(
            "status",
            sa.String(length=20),
            sa.CheckConstraint(
                "status IN ('CONNECTED', 'DISCONNECTED', 'DEGRADED', 'ERROR')",
                name="ck_channels_status",
            ),
            server_default="DISCONNECTED",
            nullable=False,
        ),
        sa.Column("last_health_check_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "workspace_id", "external_reference", name="uq_channels_workspace_external_reference"
        ),
    )
    op.create_index("ix_channels_workspace_id", "channels", ["workspace_id"])
    op.create_index("ix_channels_workspace_status", "channels", ["workspace_id", "status"])


def downgrade() -> None:
    op.drop_index("ix_channels_workspace_status", table_name="channels")
    op.drop_index("ix_channels_workspace_id", table_name="channels")
    op.drop_table("channels")
