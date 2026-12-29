"""DTOs de contatos e consentimento."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.shared.enums import ConsentAction

NonSensitiveValue = str | int | bool | None


class ContactCreate(BaseModel):
    display_name: str = Field(min_length=1, max_length=120)
    contact_reference: str = Field(min_length=1, max_length=120)
    tags: list[str] = Field(default_factory=list, max_length=20)
    metadata: dict[str, NonSensitiveValue] = Field(default_factory=dict)


class ContactUpdate(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    contact_reference: str | None = Field(default=None, min_length=1, max_length=120)
    tags: list[str] | None = Field(default=None, max_length=20)
    metadata: dict[str, NonSensitiveValue] | None = None
    is_active: bool | None = None


class ContactResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    display_name: str
    contact_reference: str
    tags: list[str]
    metadata: dict[str, Any]
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ConsentRequest(BaseModel):
    channel_type: Literal["SANDBOX"] = "SANDBOX"
    purpose: str = Field(min_length=1, max_length=80)
    source: str = Field(min_length=1, max_length=120)
    evidence_reference: str | None = Field(default=None, max_length=120)


class ConsentEventResponse(BaseModel):
    id: uuid.UUID
    contact_id: uuid.UUID
    channel_type: str
    purpose: str
    action: ConsentAction
    source: str
    evidence_reference: str | None
    occurred_at: datetime


class ConsentStatusItem(BaseModel):
    channel_type: str
    purpose: str
    action: ConsentAction
    occurred_at: datetime
    valid: bool


class ConsentHistoryResponse(BaseModel):
    events: list[ConsentEventResponse]
    current: list[ConsentStatusItem]
