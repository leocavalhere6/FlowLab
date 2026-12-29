"""Contratos internos versionados para processamento de uma mensagem."""

import uuid
from typing import Literal

from pydantic import BaseModel, Field


class ProcessMessageRequest(BaseModel):
    job_id: str = Field(min_length=1, max_length=128)
    workspace_id: uuid.UUID
    campaign_id: uuid.UUID
    message_id: uuid.UUID
    correlation_id: uuid.UUID
    attempt_number: int = Field(ge=1, le=5)


class ProcessMessageResponse(BaseModel):
    message_id: uuid.UUID
    status: Literal[
        "PROCESSING",
        "ACCEPTED",
        "FAILED",
        "SKIPPED_NO_CONSENT",
        "SKIPPED_CHANNEL_UNAVAILABLE",
        "CANCELLED",
    ]
    attempt_number: int
    idempotent_replay: bool
    provider_stage: Literal["SANDBOX_PROVIDER"]
    provider_reference: str | None = None
    error_code: str | None = None


class RetryExhaustedRequest(BaseModel):
    job_id: str = Field(min_length=1, max_length=128)
    workspace_id: uuid.UUID
    campaign_id: uuid.UUID
    message_id: uuid.UUID
    attempt_number: int = Field(ge=1, le=5)
    error_code: str = Field(min_length=1, max_length=80)


class ProviderSendResponse(BaseModel):
    message_id: uuid.UUID
    status: Literal["ACCEPTED"]
    provider_reference: str = Field(min_length=1, max_length=120)
    attempt_number: int = Field(ge=1, le=5)
