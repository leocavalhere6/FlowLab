"""Acesso persistente a canais sandbox, sempre por workspace."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.channels.models import Channel


class ChannelRepository:
    @staticmethod
    def list_by_workspace(db: Session, workspace_id: uuid.UUID) -> list[Channel]:
        return list(
            db.execute(
                select(Channel)
                .where(Channel.workspace_id == workspace_id)
                .order_by(Channel.created_at, Channel.id)
            )
            .scalars()
            .all()
        )

    @staticmethod
    def get_by_id(db: Session, workspace_id: uuid.UUID, channel_id: uuid.UUID) -> Channel | None:
        return db.execute(
            select(Channel).where(
                Channel.workspace_id == workspace_id,
                Channel.id == channel_id,
            )
        ).scalar_one_or_none()

    @staticmethod
    def get_by_external_reference(
        db: Session, workspace_id: uuid.UUID, external_reference: str
    ) -> Channel | None:
        return db.execute(
            select(Channel).where(
                Channel.workspace_id == workspace_id,
                Channel.external_reference == external_reference,
            )
        ).scalar_one_or_none()

    @staticmethod
    def create(
        db: Session,
        *,
        workspace_id: uuid.UUID,
        name: str,
        external_reference: str,
    ) -> Channel:
        channel = Channel(
            workspace_id=workspace_id,
            name=name,
            external_reference=external_reference,
        )
        db.add(channel)
        db.flush()
        return channel
