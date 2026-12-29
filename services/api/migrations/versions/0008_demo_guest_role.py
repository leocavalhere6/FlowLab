"""Allow a constrained role for the sandbox demo guest identity.

Revision ID: 0008_demo_guest_role
Revises: 0007_provider_attempt_results
"""

from alembic import op

revision = "0008_demo_guest_role"
down_revision = "0007_provider_attempt_results"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("ck_workspace_members_role", "workspace_members", type_="check")
    op.create_check_constraint(
        "ck_workspace_members_role",
        "workspace_members",
        "role IN ('OWNER', 'ADMIN', 'OPERATOR', 'VIEWER', 'GUEST')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_workspace_members_role", "workspace_members", type_="check")
    op.create_check_constraint(
        "ck_workspace_members_role",
        "workspace_members",
        "role IN ('OWNER', 'ADMIN', 'OPERATOR', 'VIEWER')",
    )
