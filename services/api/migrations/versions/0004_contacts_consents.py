"""Cria contatos e eventos imutáveis de consentimento.

Revision ID: 0004_contacts_consents
Revises: 0003_channels
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004_contacts_consents"
down_revision: str | None = "0003_channels"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "contacts",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("workspace_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("contact_reference", sa.String(length=120), nullable=False),
        sa.Column("tags", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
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
            "workspace_id", "contact_reference", name="uq_contacts_workspace_reference"
        ),
    )
    op.create_index("ix_contacts_workspace_id", "contacts", ["workspace_id"])
    op.create_index("ix_contacts_workspace_active", "contacts", ["workspace_id", "is_active"])

    op.create_table(
        "consent_events",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("workspace_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("contact_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("channel_type", sa.String(length=30), nullable=False),
        sa.Column("purpose", sa.String(length=80), nullable=False),
        sa.Column(
            "action",
            sa.String(length=20),
            sa.CheckConstraint("action IN ('GRANTED', 'REVOKED')", name="ck_consent_events_action"),
            nullable=False,
        ),
        sa.Column("source", sa.String(length=120), nullable=False),
        sa.Column("evidence_reference", sa.String(length=120), nullable=True),
        sa.Column(
            "occurred_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["contact_id"], ["contacts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_consent_events_workspace_id", "consent_events", ["workspace_id"])
    op.create_index("ix_consent_events_contact_id", "consent_events", ["contact_id"])
    op.create_index(
        "ix_consent_events_lookup",
        "consent_events",
        ["contact_id", "channel_type", "purpose", "occurred_at"],
    )

    # Histórico de consentimento é append-only: nem UPDATE nem DELETE são permitidos.
    op.execute(
        """
        CREATE OR REPLACE FUNCTION flowlab_prevent_consent_events_mutation()
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'consent_events é append-only';
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_consent_events_append_only
        BEFORE UPDATE OR DELETE ON consent_events
        FOR EACH ROW EXECUTE FUNCTION flowlab_prevent_consent_events_mutation();
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_consent_events_append_only ON consent_events")
    op.execute("DROP FUNCTION IF EXISTS flowlab_prevent_consent_events_mutation()")
    op.drop_index("ix_consent_events_lookup", table_name="consent_events")
    op.drop_index("ix_consent_events_contact_id", table_name="consent_events")
    op.drop_index("ix_consent_events_workspace_id", table_name="consent_events")
    op.drop_table("consent_events")
    op.drop_index("ix_contacts_workspace_active", table_name="contacts")
    op.drop_index("ix_contacts_workspace_id", table_name="contacts")
    op.drop_table("contacts")
