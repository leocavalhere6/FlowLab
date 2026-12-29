"""Publica a outbox no Queue Service com entrega pelo menos uma vez."""

import logging
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import httpx
from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from app.campaigns.models import Message
from app.config import settings
from app.events.models import OutboxEvent
from app.shared.enums import MessageStatus, OutboxStatus

logger = logging.getLogger(__name__)
EVENT_PATH = "/internal/v1/events/campaign-dispatch-requested"


def event_envelope(event: OutboxEvent) -> dict[str, Any]:
    """Converte a linha persistida para o contrato versionado entre serviços."""
    return {
        "event_id": str(event.id),
        "event_type": event.event_type,
        "workspace_id": str(event.workspace_id),
        "aggregate_id": str(event.aggregate_id),
        "correlation_id": str(event.correlation_id),
        "occurred_at": event.created_at.isoformat(),
        "payload": event.payload,
    }


def _mark_published(session_factory: sessionmaker[Session], event_id: uuid.UUID) -> bool:
    with session_factory() as db:
        event = db.execute(
            update(OutboxEvent)
            .where(
                OutboxEvent.id == event_id,
                OutboxEvent.status == OutboxStatus.PENDING,
            )
            .values(status=OutboxStatus.PUBLISHED, published_at=datetime.now(UTC))
            .returning(OutboxEvent.aggregate_id, OutboxEvent.workspace_id)
        ).one_or_none()
        if event is None:
            db.rollback()
            return False
        campaign_id, workspace_id = event
        db.execute(
            update(Message)
            .where(
                Message.campaign_id == campaign_id,
                Message.workspace_id == workspace_id,
                Message.status == MessageStatus.PENDING,
            )
            .values(status=MessageStatus.QUEUED)
        )
        db.commit()
        return True


def publish_pending_once(
    session_factory: sessionmaker[Session],
    publish: Callable[[dict[str, Any]], None],
    *,
    batch_size: int,
) -> int:
    """Envia pendências e confirma cada uma somente após resposta 2xx do Queue Service.

    Repetições são esperadas: o Queue Service deduplica cada job pelo message_id.
    """
    with session_factory() as db:
        pending = list(
            db.execute(
                select(OutboxEvent)
                .where(OutboxEvent.status == OutboxStatus.PENDING)
                .order_by(OutboxEvent.created_at, OutboxEvent.id)
                .limit(batch_size)
            )
            .scalars()
            .all()
        )
        envelopes = [(event.id, event_envelope(event)) for event in pending]

    published = 0
    for event_id, envelope in envelopes:
        try:
            publish(envelope)
        except (httpx.HTTPError, OSError, TimeoutError) as exc:
            logger.warning(
                "outbox_publish_failed",
                extra={
                    "service": "outbox-publisher",
                    "event_id": str(event_id),
                    "correlation_id": envelope["correlation_id"],
                    "workspace_id": envelope["workspace_id"],
                    "campaign_id": envelope["aggregate_id"],
                    "error_type": type(exc).__name__,
                },
            )
            continue
        if _mark_published(session_factory, event_id):
            published += 1
    return published


def enqueue_event(client: httpx.Client, envelope: dict[str, Any]) -> None:
    response = client.post(
        f"{settings.queue_service_url.rstrip('/')}{EVENT_PATH}",
        json=envelope,
        headers={"Authorization": f"Bearer {settings.internal_service_token.get_secret_value()}"},
    )
    response.raise_for_status()
