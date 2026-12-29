"""Caso de uso do resumo do dashboard."""

import httpx
from sqlalchemy.orm import Session

from app.auth.dependencies import WorkspaceContext
from app.config import settings
from app.contacts.service import count_active_contacts_with_valid_consent
from app.dashboard import repository
from app.dashboard.schemas import (
    ChannelStatusCounts,
    DashboardSummaryResponse,
    JobCounts,
    RecentFailure,
)
from app.shared.enums import ChannelStatus


def _worker_available() -> bool:
    try:
        response = httpx.get(f"{settings.queue_service_url}/health/ready", timeout=1.0)
        body = response.json()
        return response.is_success and isinstance(body, dict) and body.get("worker") == "running"
    except (httpx.HTTPError, ValueError):
        return False


def get_summary(ctx: WorkspaceContext, db: Session) -> DashboardSummaryResponse:
    status_counts = repository.count_channels_by_status(db, ctx.workspace.id)
    contacts_total, contacts_active = repository.count_contacts(db, ctx.workspace.id)
    recent_failures = repository.list_recent_failures(db, ctx.workspace.id)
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
        jobs=JobCounts(**repository.count_jobs_by_status(db, ctx.workspace.id)),
        worker_available=_worker_available(),
        recent_failures=[
            RecentFailure(
                message_id=attempt.message_id,
                attempt_number=attempt.attempt_number,
                error_code=attempt.error_code,
                occurred_at=attempt.started_at,
            )
            for attempt in recent_failures
        ],
    )
