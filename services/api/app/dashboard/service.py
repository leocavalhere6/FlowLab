"""Caso de uso do resumo do dashboard."""

from sqlalchemy.orm import Session

from app.auth.dependencies import WorkspaceContext
from app.contacts.service import count_active_contacts_with_valid_consent
from app.dashboard import repository
from app.dashboard.schemas import ChannelStatusCounts, DashboardSummaryResponse
from app.shared.enums import ChannelStatus


def get_summary(ctx: WorkspaceContext, db: Session) -> DashboardSummaryResponse:
    status_counts = repository.count_channels_by_status(db, ctx.workspace.id)
    contacts_total, contacts_active = repository.count_contacts(db, ctx.workspace.id)
    return DashboardSummaryResponse(
        simulation=True,
        workspace_id=ctx.workspace.id,
        workspace_name=ctx.workspace.name,
        role=ctx.role,
        channels=ChannelStatusCounts(
            **{status.value: status_counts.get(status.value, 0) for status in ChannelStatus}
        ),
        channels_total=sum(status_counts.values()),
        contacts_total=contacts_total,
        contacts_active=contacts_active,
        consents_valid=count_active_contacts_with_valid_consent(db, ctx.workspace.id),
    )
