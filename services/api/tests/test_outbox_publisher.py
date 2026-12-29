"""Entrega da outbox e atualização de estado após aceite do Queue Service."""

import uuid
from typing import Any

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.campaigns.models import Message
from app.events.models import OutboxEvent
from app.events.publisher import publish_pending_once
from app.shared.enums import MessageStatus, OutboxStatus
from tests.helpers import register_user


def _create_dispatch(client: TestClient, headers: dict[str, str]) -> str:
    channel = client.post(
        "/api/v1/channels",
        headers=headers,
        json={"name": "Publisher sandbox", "external_reference": "publisher-connected"},
    )
    assert channel.status_code == 201, channel.text
    checked = client.post(f"/api/v1/channels/{channel.json()['id']}/health-check", headers=headers)
    assert checked.status_code == 200
    contact = client.post(
        "/api/v1/contacts",
        headers=headers,
        json={"display_name": "Fictitious Contact", "contact_reference": "publisher-contact"},
    )
    assert contact.status_code == 201, contact.text
    consent = client.post(
        f"/api/v1/contacts/{contact.json()['id']}/consents",
        headers=headers,
        json={
            "channel_type": "SANDBOX",
            "purpose": "publisher_test",
            "source": "integration-test",
        },
    )
    assert consent.status_code == 201, consent.text
    template = client.post(
        "/api/v1/templates",
        headers=headers,
        json={
            "name": "Publisher template",
            "purpose": "publisher_test",
            "body": "Hello {{ first_name }}",
            "allowed_variables": ["first_name"],
        },
    )
    assert template.status_code == 201, template.text
    template = client.patch(
        f"/api/v1/templates/{template.json()['id']}",
        headers=headers,
        json={"status": "ACTIVE"},
    )
    assert template.status_code == 200, template.text
    campaign = client.post(
        "/api/v1/campaigns",
        headers=headers,
        json={
            "name": "Publisher campaign",
            "channel_id": channel.json()["id"],
            "template_id": template.json()["id"],
            "contact_ids": [contact.json()["id"]],
        },
    )
    assert campaign.status_code == 201, campaign.text
    dispatch = client.post(f"/api/v1/campaigns/{campaign.json()['id']}/dispatch", headers=headers)
    assert dispatch.status_code == 200, dispatch.text
    return campaign.json()["id"]


def test_failed_delivery_keeps_outbox_pending_and_retry_marks_messages_queued(
    client: TestClient, db_session: Session, migrated_db: Engine
) -> None:
    owner = register_user(client)
    campaign_id = _create_dispatch(client, owner["headers"])
    factory: sessionmaker[Session] = sessionmaker(bind=migrated_db, expire_on_commit=False)
    observed: list[dict[str, Any]] = []

    def unavailable(_event: dict[str, Any]) -> None:
        raise httpx.ConnectError("queue unavailable")

    assert publish_pending_once(factory, unavailable, batch_size=10) == 0
    assert db_session.execute(select(OutboxEvent)).scalar_one().status == OutboxStatus.PENDING

    def accepted(event: dict[str, Any]) -> None:
        observed.append(event)

    assert publish_pending_once(factory, accepted, batch_size=10) == 1
    db_session.expire_all()
    event = db_session.execute(select(OutboxEvent)).scalar_one()
    message = db_session.execute(select(Message)).scalar_one()
    assert event.status == OutboxStatus.PUBLISHED
    assert event.aggregate_id == uuid.UUID(campaign_id)
    assert message.status == MessageStatus.QUEUED
    assert observed[0]["event_type"] == "campaign.dispatch_requested.v1"
    assert observed[0]["payload"]["message_ids"] == [str(message.id)]
