"""Consultas agregadas do dashboard, sempre filtradas por workspace."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.campaigns.models import Message, MessageAttempt
from app.channels.models import Channel
from app.contacts.models import Contact


def count_channels_by_status(db: Session, workspace_id: uuid.UUID) -> dict[str, int]:
    rows = db.execute(
        select(Channel.status, func.count(Channel.id))
        .where(Channel.workspace_id == workspace_id)
        .group_by(Channel.status)
    ).all()
    return {str(status): int(total) for status, total in rows}


def count_contacts(db: Session, workspace_id: uuid.UUID) -> tuple[int, int]:
    """Retorna (total de contatos, total de contatos ativos)."""
    rows = db.execute(
        select(Contact.is_active, func.count(Contact.id))
        .where(Contact.workspace_id == workspace_id)
        .group_by(Contact.is_active)
    ).all()
    counts = {bool(is_active): int(total) for is_active, total in rows}
    total = counts.get(True, 0) + counts.get(False, 0)
    return total, counts.get(True, 0)


def count_jobs_by_status(db: Session, workspace_id: uuid.UUID) -> dict[str, int]:
    rows = db.execute(
        select(Message.status, func.count(Message.id))
        .where(Message.workspace_id == workspace_id)
        .group_by(Message.status)
    ).all()
    counts = {str(status): int(total) for status, total in rows}
    return {
        "waiting": counts.get("PENDING", 0) + counts.get("QUEUED", 0),
        "active": counts.get("PROCESSING", 0),
        "completed": counts.get("ACCEPTED", 0) + counts.get("DELIVERED", 0),
        "failed": counts.get("FAILED", 0),
    }


def list_recent_failures(db: Session, workspace_id: uuid.UUID) -> list[MessageAttempt]:
    return list(
        db.execute(
            select(MessageAttempt)
            .join(Message, Message.id == MessageAttempt.message_id)
            .where(
                Message.workspace_id == workspace_id,
                MessageAttempt.status.in_(("RETRYABLE_FAILURE", "PERMANENT_FAILURE")),
            )
            .order_by(MessageAttempt.started_at.desc(), MessageAttempt.id.desc())
            .limit(5)
        ).scalars()
    )
