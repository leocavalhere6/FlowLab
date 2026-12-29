"""Modelo de instância de canal sandbox."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.shared.enums import ChannelProvider, ChannelStatus


class Channel(Base):
    """Registro de canal simulado; não representa sessão real de WhatsApp."""

    __tablename__ = "channels"
    __table_args__ = (
        CheckConstraint("provider = 'SANDBOX'", name="ck_channels_provider_sandbox"),
        CheckConstraint(
            "status IN ('CONNECTED', 'DISCONNECTED', 'DEGRADED', 'ERROR')",
            name="ck_channels_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    provider: Mapped[ChannelProvider] = mapped_column(
        String(20), default=ChannelProvider.SANDBOX, nullable=False
    )
    external_reference: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[ChannelStatus] = mapped_column(
        String(20), default=ChannelStatus.DISCONNECTED, nullable=False
    )
    last_health_check_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
