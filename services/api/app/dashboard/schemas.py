"""DTOs do dashboard."""

import uuid

from pydantic import BaseModel

from app.shared.enums import Role


class ChannelStatusCounts(BaseModel):
    CONNECTED: int = 0
    DISCONNECTED: int = 0
    DEGRADED: int = 0
    ERROR: int = 0


class DashboardSummaryResponse(BaseModel):
    """Resumo agregado no servidor; todos os indicadores são de simulação."""

    simulation: bool = True
    workspace_id: uuid.UUID
    workspace_name: str
    role: Role
    channels: ChannelStatusCounts
    channels_total: int
    contacts_total: int
    contacts_active: int
    consents_valid: int
