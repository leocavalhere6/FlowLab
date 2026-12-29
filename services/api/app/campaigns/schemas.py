"""Schemas HTTP de campanhas e resultados por destinatário."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.shared.enums import CampaignStatus, MessageStatus, RecipientEligibility


class CampaignCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    channel_id: uuid.UUID
    template_id: uuid.UUID
    contact_ids: list[uuid.UUID] = Field(max_length=1000)


class CampaignUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class CampaignRecipientResponse(BaseModel):
    contact_id: uuid.UUID
    contact_name: str
    eligibility_status: RecipientEligibility
    message_status: MessageStatus | None


class CampaignResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    channel_id: uuid.UUID
    template_id: uuid.UUID
    status: CampaignStatus
    selected_count: int
    eligible_count: int
    excluded_count: int
    created_at: datetime
    dispatched_at: datetime | None
    cancelled_at: datetime | None


class CampaignDetail(CampaignResponse):
    recipients: list[CampaignRecipientResponse]
