"""Schemas HTTP de templates de mensagem."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.shared.enums import TemplateStatus


class TemplateCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    purpose: str = Field(min_length=1, max_length=80)
    body: str = Field(min_length=1, max_length=4000)
    allowed_variables: list[str] = Field(default_factory=list, max_length=10)


class TemplateUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    purpose: str | None = Field(default=None, min_length=1, max_length=80)
    body: str | None = Field(default=None, min_length=1, max_length=4000)
    allowed_variables: list[str] | None = Field(default=None, max_length=10)
    status: TemplateStatus | None = None


class TemplateResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    purpose: str
    body: str
    allowed_variables: list[str]
    status: TemplateStatus
    version: int
    created_at: datetime
    updated_at: datetime


class TemplatePreviewRequest(BaseModel):
    values: dict[str, Any] = Field(default_factory=dict)


class TemplatePreviewResponse(BaseModel):
    rendered_body: str
    used_variables: list[str]
