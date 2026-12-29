"""Integração de templates, elegibilidade e outbox de campanhas."""

from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.campaigns.models import Message
from app.events.models import OutboxEvent
from tests.helpers import register_user


def _channel(client: TestClient, headers: dict[str, str]) -> dict[str, Any]:
    response = client.post(
        "/api/v1/channels",
        headers=headers,
        json={"name": "Canal sandbox", "external_reference": "sandbox-phase3"},
    )
    assert response.status_code == 201, response.text
    channel = response.json()
    checked = client.post(f"/api/v1/channels/{channel['id']}/health-check", headers=headers)
    assert checked.status_code == 200, checked.text
    return checked.json()


def _contact(client: TestClient, headers: dict[str, str], reference: str) -> dict[str, Any]:
    response = client.post(
        "/api/v1/contacts",
        headers=headers,
        json={
            "display_name": "Alex Fictício",
            "contact_reference": reference,
        },
    )
    assert response.status_code == 201, response.text
    contact = response.json()
    consent = client.post(
        f"/api/v1/contacts/{contact['id']}/consents",
        headers=headers,
        json={
            "channel_type": "SANDBOX",
            "purpose": "notificacao_produto",
            "source": "teste-ficticio",
            "evidence_reference": "consent-demo",
        },
    )
    assert consent.status_code == 201, consent.text
    return contact


def _template(client: TestClient, headers: dict[str, str]) -> dict[str, Any]:
    response = client.post(
        "/api/v1/templates",
        headers=headers,
        json={
            "name": "Aviso sandbox",
            "purpose": "notificacao_produto",
            "body": "Olá {{ first_name }}: {{ reference_code }}",
            "allowed_variables": ["first_name", "reference_code"],
        },
    )
    assert response.status_code == 201, response.text
    template = response.json()
    activated = client.patch(
        f"/api/v1/templates/{template['id']}", headers=headers, json={"status": "ACTIVE"}
    )
    assert activated.status_code == 200, activated.text
    return activated.json()


def test_template_preview_rejects_missing_and_unknown_values(client: TestClient) -> None:
    owner = register_user(client)
    unsupported = client.post(
        "/api/v1/templates",
        headers=owner["headers"],
        json={
            "name": "Template inválido",
            "purpose": "notificacao_produto",
            "body": "{{ unknown_field }}",
            "allowed_variables": ["unknown_field"],
        },
    )
    assert unsupported.status_code == 409
    template = _template(client, owner["headers"])
    missing = client.post(
        f"/api/v1/templates/{template['id']}/preview",
        headers=owner["headers"],
        json={"values": {"first_name": "Alex"}},
    )
    assert missing.status_code == 409
    valid = client.post(
        f"/api/v1/templates/{template['id']}/preview",
        headers=owner["headers"],
        json={"values": {"first_name": "Alex", "reference_code": "DEMO-1"}},
    )
    assert valid.status_code == 200
    assert valid.json()["rendered_body"] == "Olá Alex: DEMO-1"


def test_dispatch_revalidates_consent_and_writes_outbox_atomically(
    client: TestClient, db_session: Session
) -> None:
    owner = register_user(client)
    channel = _channel(client, owner["headers"])
    contact = _contact(client, owner["headers"], "campaign-contact-1")
    template = _template(client, owner["headers"])
    created = client.post(
        "/api/v1/campaigns",
        headers=owner["headers"],
        json={
            "name": "Campanha fictícia",
            "channel_id": channel["id"],
            "template_id": template["id"],
            "contact_ids": [contact["id"]],
        },
    )
    assert created.status_code == 201, created.text
    campaign_id = created.json()["id"]
    assert created.json()["eligible_count"] == 1

    revoked = client.post(
        f"/api/v1/contacts/{contact['id']}/consents/revoke",
        headers=owner["headers"],
        json={
            "channel_type": "SANDBOX",
            "purpose": "notificacao_produto",
            "source": "teste-ficticio",
            "evidence_reference": "revoked-demo",
        },
    )
    assert revoked.status_code == 201
    response = client.post(f"/api/v1/campaigns/{campaign_id}/dispatch", headers=owner["headers"])
    assert response.status_code == 409
    assert (
        response.json()["detail"]
        == "Nenhum destinatário possui consentimento válido para este despacho."
    )
    assert db_session.execute(select(Message)).scalars().all() == []
    assert db_session.execute(select(OutboxEvent)).scalars().all() == []
    detail = client.get(f"/api/v1/campaigns/{campaign_id}", headers=owner["headers"]).json()
    assert detail["recipients"][0]["eligibility_status"] == "EXCLUDED_NO_CONSENT"


def test_successful_dispatch_creates_messages_and_one_outbox_event(
    client: TestClient, db_session: Session
) -> None:
    owner = register_user(client)
    channel = _channel(client, owner["headers"])
    contact = _contact(client, owner["headers"], "campaign-contact-2")
    template = _template(client, owner["headers"])
    created = client.post(
        "/api/v1/campaigns",
        headers=owner["headers"],
        json={
            "name": "Campanha de entrega",
            "channel_id": channel["id"],
            "template_id": template["id"],
            "contact_ids": [contact["id"]],
        },
    )
    campaign_id = created.json()["id"]
    dispatched = client.post(f"/api/v1/campaigns/{campaign_id}/dispatch", headers=owner["headers"])
    assert dispatched.status_code == 200, dispatched.text
    assert dispatched.json()["status"] == "QUEUED"
    assert dispatched.json()["eligible_count"] == 1
    messages = db_session.execute(select(Message)).scalars().all()
    events = db_session.execute(select(OutboxEvent)).scalars().all()
    assert len(messages) == len(events) == 1
    assert messages[0].rendered_content == "Olá Alex: campaign-contact-2"
    assert events[0].event_type == "campaign.dispatch_requested.v1"
    repeated = client.post(f"/api/v1/campaigns/{campaign_id}/dispatch", headers=owner["headers"])
    assert repeated.status_code == 200
    assert len(db_session.execute(select(Message)).scalars().all()) == 1
    cancelled = client.post(f"/api/v1/campaigns/{campaign_id}/cancel", headers=owner["headers"])
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"
    db_session.expire_all()
    assert db_session.execute(select(Message)).scalars().one().status == "CANCELLED"
    assert db_session.execute(select(OutboxEvent)).scalars().one().status == "CANCELLED"


def test_campaign_is_not_visible_from_another_workspace(client: TestClient) -> None:
    owner = register_user(client)
    other = register_user(client)
    channel = _channel(client, owner["headers"])
    contact = _contact(client, owner["headers"], "tenant-campaign-contact")
    template = _template(client, owner["headers"])
    created = client.post(
        "/api/v1/campaigns",
        headers=owner["headers"],
        json={
            "name": "Workspace privado",
            "channel_id": channel["id"],
            "template_id": template["id"],
            "contact_ids": [contact["id"]],
        },
    )
    assert created.status_code == 201, created.text
    hidden = client.get(f"/api/v1/campaigns/{created.json()['id']}", headers=other["headers"])
    assert hidden.status_code == 404
