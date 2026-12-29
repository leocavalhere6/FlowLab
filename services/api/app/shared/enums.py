"""Enumerations de domínio usadas em modelos, schemas e regras de negócio."""

from enum import StrEnum


class Role(StrEnum):
    OWNER = "OWNER"
    ADMIN = "ADMIN"
    OPERATOR = "OPERATOR"
    VIEWER = "VIEWER"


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
