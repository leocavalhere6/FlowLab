"""Enumerations de domínio usadas em modelos, schemas e regras de negócio."""

from enum import StrEnum


class Role(StrEnum):
    OWNER = "OWNER"
    ADMIN = "ADMIN"
    OPERATOR = "OPERATOR"
    VIEWER = "VIEWER"
    GUEST = "GUEST"


class ChannelProvider(StrEnum):
    SANDBOX = "SANDBOX"


class ChannelStatus(StrEnum):
    CONNECTED = "CONNECTED"
    DISCONNECTED = "DISCONNECTED"
    DEGRADED = "DEGRADED"
    ERROR = "ERROR"


class ConsentAction(StrEnum):
    GRANTED = "GRANTED"
    REVOKED = "REVOKED"


class TemplateStatus(StrEnum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"


class CampaignStatus(StrEnum):
    DRAFT = "DRAFT"
    SCHEDULED = "SCHEDULED"
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    PARTIALLY_COMPLETED = "PARTIALLY_COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class RecipientEligibility(StrEnum):
    ELIGIBLE = "ELIGIBLE"
    EXCLUDED_NO_CONSENT = "EXCLUDED_NO_CONSENT"
    EXCLUDED_INACTIVE = "EXCLUDED_INACTIVE"


class MessageStatus(StrEnum):
    PENDING = "PENDING"
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    ACCEPTED = "ACCEPTED"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    SKIPPED_NO_CONSENT = "SKIPPED_NO_CONSENT"
    SKIPPED_CHANNEL_UNAVAILABLE = "SKIPPED_CHANNEL_UNAVAILABLE"


class OutboxStatus(StrEnum):
    PENDING = "PENDING"
    PUBLISHED = "PUBLISHED"
    CANCELLED = "CANCELLED"
