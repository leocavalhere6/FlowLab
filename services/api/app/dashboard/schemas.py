"""DTOs do dashboard."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.shared.enums import Role


class ChannelStatusCounts(BaseModel):
    CONNECTED: int = 0
    DISCONNECTED: int = 0
    DEGRADED: int = 0
    ERROR: int = 0


class JobCounts(BaseModel):
    waiting: int = 0
    active: int = 0
    completed: int = 0
    failed: int = 0


class RecentFailure(BaseModel):
    message_id: uuid.UUID
    attempt_number: int
    error_code: str | None
    occurred_at: datetime


class DashboardSummaryResponse(BaseModel):
    """Workspace-scoped status and operational summary for simulation data."""

    simulation: bool = True
    workspace_id: uuid.UUID
    workspace_name: str
    role: Role
    channels: ChannelStatusCounts
    channels_total: int
    contacts_total: int
    contacts_active: int
    consents_valid: int
    jobs: JobCounts
    worker_available: bool
    recent_failures: list[RecentFailure]
