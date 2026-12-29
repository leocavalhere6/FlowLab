"""DTOs de canais sandbox."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.shared.enums import ChannelProvider, ChannelStatus


class ChannelCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    external_reference: str = Field(min_length=1, max_length=120)


class ChannelUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    external_reference: str | None = Field(default=None, min_length=1, max_length=120)
    is_active: bool | None = None


class ChannelResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    provider: ChannelProvider
    external_reference: str
    status: ChannelStatus
    is_active: bool
    last_health_check_at: datetime | None
    created_at: datetime
    updated_at: datetime
