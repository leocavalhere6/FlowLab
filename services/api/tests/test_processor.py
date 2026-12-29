"""Processing Service: autenticação, consentimento e idempotência de tentativas."""

from collections.abc import Generator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.campaigns.models import Campaign, Message, MessageAttempt
from app.config import settings
from app.database.session import get_db
from app.processor import provider_client
from app.processor.main import app as processor_app
from app.processor.schemas import ProviderSendResponse
from tests.helpers import register_user


@pytest.fixture
def processor_client(migrated_db: Engine) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        with Session(migrated_db) as session:
            yield session

    processor_app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(processor_app) as test_client:
            yield test_client
    finally:
        processor_app.dependency_overrides.clear()


def _dispatch_campaign(
    client: TestClient, db: Session, headers: dict[str, str]
) -> tuple[dict[str, Any], dict[str, Any]]:
    channel = client.post(
        "/api/v1/channels",
        headers=headers,
        json={"name": "Processor sandbox", "external_reference": "processor-connected"},
    )
    assert channel.status_code == 201, channel.text
    channel = client.post(f"/api/v1/channels/{channel.json()['id']}/health-check", headers=headers)
    assert channel.status_code == 200, channel.text
    contact = client.post(
        "/api/v1/contacts",
        headers=headers,
        json={"display_name": "Alex Fictitious", "contact_reference": "processor-contact"},
    )
    assert contact.status_code == 201, contact.text
    consent = client.post(
        f"/api/v1/contacts/{contact.json()['id']}/consents",
        headers=headers,
        json={"channel_type": "SANDBOX", "purpose": "processor_test", "source": "integration-test"},
    )
    assert consent.status_code == 201, consent.text
    template = client.post(
        "/api/v1/templates",
        headers=headers,
        json={
            "name": "Processor template",
            "purpose": "processor_test",
            "body": "Hello {{ first_name }}",
            "allowed_variables": ["first_name"],
        },
    )
    assert template.status_code == 201, template.text
    template = client.patch(
        f"/api/v1/templates/{template.json()['id']}", headers=headers, json={"status": "ACTIVE"}
    )
    assert template.status_code == 200, template.text
    campaign = client.post(
        "/api/v1/campaigns",
        headers=headers,
        json={
            "name": "Processor campaign",
            "channel_id": channel.json()["id"],
            "template_id": template.json()["id"],
            "contact_ids": [contact.json()["id"]],
        },
    )
    assert campaign.status_code == 201, campaign.text
    dispatch = client.post(f"/api/v1/campaigns/{campaign.json()['id']}/dispatch", headers=headers)
    assert dispatch.status_code == 200, dispatch.text
    message = db.execute(
        select(Message).where(Message.campaign_id == campaign.json()["id"])
    ).scalar_one()
    return dispatch.json(), {"contact_id": contact.json()["id"], "message_id": str(message.id)}


def _processor_request(
    campaign: dict[str, Any], message_id: str, attempt_number: int = 1
) -> dict[str, Any]:
    return {
        "job_id": f"message-{message_id}",
        "workspace_id": campaign["workspace_id"],
        "campaign_id": campaign["id"],
        "message_id": message_id,
        "correlation_id": "11111111-1111-4111-8111-111111111111",
        "attempt_number": attempt_number,
    }


def test_processor_requires_service_authentication(processor_client: TestClient) -> None:
    response = processor_client.post("/internal/v1/messages/process", json={})
    assert response.status_code == 401


def test_processor_revalidates_consent_and_deduplicates_attempts(
    client: TestClient,
    processor_client: TestClient,
    db_session: Session,
) -> None:
    owner = register_user(client)
    campaign, details = _dispatch_campaign(client, db_session, owner["headers"])
    revoke = client.post(
        f"/api/v1/contacts/{details['contact_id']}/consents/revoke",
        headers=owner["headers"],
        json={"channel_type": "SANDBOX", "purpose": "processor_test", "source": "revoked-in-test"},
    )
    assert revoke.status_code == 201, revoke.text

    headers = {"Authorization": f"Bearer {settings.internal_service_token.get_secret_value()}"}
    payload = _processor_request(campaign, details["message_id"])
    first = processor_client.post("/internal/v1/messages/process", headers=headers, json=payload)
    assert first.status_code == 200, first.text
    assert first.json()["status"] == "SKIPPED_NO_CONSENT"
    assert first.json()["idempotent_replay"] is False
    duplicate = processor_client.post(
        "/internal/v1/messages/process", headers=headers, json=payload
    )
    assert duplicate.status_code == 200
    assert duplicate.json()["idempotent_replay"] is True
    attempts = db_session.execute(select(MessageAttempt)).scalars().all()
    assert len(attempts) == 1
    assert attempts[0].status == "SKIPPED_NO_CONSENT"


def test_processor_marks_valid_message_processing_and_rechecks_campaign_state(
    client: TestClient,
    processor_client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner = register_user(client)
    campaign, details = _dispatch_campaign(client, db_session, owner["headers"])
    calls: list[int] = []

    def accepted(**values: Any) -> ProviderSendResponse:
        calls.append(values["attempt_number"])
        return ProviderSendResponse(
            message_id=values["message_id"],
            status="ACCEPTED",
            provider_reference=f"sandbox-{values['message_id']}",
            attempt_number=values["attempt_number"],
        )

    monkeypatch.setattr(provider_client, "send_message", accepted)
    headers = {"Authorization": f"Bearer {settings.internal_service_token.get_secret_value()}"}
    response = processor_client.post(
        "/internal/v1/messages/process",
        headers=headers,
        json=_processor_request(campaign, details["message_id"]),
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "ACCEPTED"
    assert response.json()["provider_stage"] == "SANDBOX_PROVIDER"
    assert response.json()["provider_reference"] == f"sandbox-{details['message_id']}"
    duplicate = processor_client.post(
        "/internal/v1/messages/process",
        headers=headers,
        json=_processor_request(campaign, details["message_id"], attempt_number=2),
    )
    assert duplicate.status_code == 200
    assert duplicate.json()["idempotent_replay"] is True
    assert duplicate.json()["status"] == "ACCEPTED"
    assert calls == [1]
    assert len(db_session.execute(select(MessageAttempt)).scalars().all()) == 1
    db_session.expire_all()
    saved_campaign = db_session.execute(
        select(Campaign).where(Campaign.id == campaign["id"])
    ).scalar_one()
    assert saved_campaign.status == "COMPLETED"


def test_processor_retries_transient_provider_error_idempotently(
    client: TestClient,
    processor_client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner = register_user(client)
    campaign, details = _dispatch_campaign(client, db_session, owner["headers"])
    calls: list[int] = []

    def transient_once(**values: Any) -> ProviderSendResponse:
        calls.append(values["attempt_number"])
        if values["attempt_number"] == 1:
            raise provider_client.RetryableProviderError("SANDBOX_TRANSIENT_FAILURE")
        return ProviderSendResponse(
            message_id=values["message_id"],
            status="ACCEPTED",
            provider_reference="sandbox-after-retry",
            attempt_number=values["attempt_number"],
        )

    monkeypatch.setattr(provider_client, "send_message", transient_once)
    headers = {"Authorization": f"Bearer {settings.internal_service_token.get_secret_value()}"}
    first_payload = _processor_request(campaign, details["message_id"], attempt_number=1)
    first = processor_client.post(
        "/internal/v1/messages/process", headers=headers, json=first_payload
    )
    assert first.status_code == 503
    duplicate = processor_client.post(
        "/internal/v1/messages/process", headers=headers, json=first_payload
    )
    assert duplicate.status_code == 503
    assert calls == [1]

    retry = processor_client.post(
        "/internal/v1/messages/process",
        headers=headers,
        json=_processor_request(campaign, details["message_id"], attempt_number=2),
    )
    assert retry.status_code == 200, retry.text
    assert retry.json()["status"] == "ACCEPTED"
    assert calls == [1, 2]
    attempts = (
        db_session.execute(select(MessageAttempt).order_by(MessageAttempt.attempt_number))
        .scalars()
        .all()
    )
    assert [attempt.status for attempt in attempts] == ["RETRYABLE_FAILURE", "ACCEPTED"]


def test_processor_persists_permanent_provider_failure_without_retry(
    client: TestClient,
    processor_client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner = register_user(client)
    campaign, details = _dispatch_campaign(client, db_session, owner["headers"])

    def permanent(**_values: Any) -> ProviderSendResponse:
        raise provider_client.PermanentProviderError("SANDBOX_PERMANENT_FAILURE")

    monkeypatch.setattr(provider_client, "send_message", permanent)
    headers = {"Authorization": f"Bearer {settings.internal_service_token.get_secret_value()}"}
    response = processor_client.post(
        "/internal/v1/messages/process",
        headers=headers,
        json=_processor_request(campaign, details["message_id"]),
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "FAILED"
    assert response.json()["error_code"] == "SANDBOX_PERMANENT_FAILURE"
    attempt = db_session.execute(select(MessageAttempt)).scalar_one()
    assert attempt.status == "PERMANENT_FAILURE"
    assert attempt.error_code == "SANDBOX_PERMANENT_FAILURE"


def test_processor_finalizes_exhausted_transient_attempt(
    client: TestClient,
    processor_client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner = register_user(client)
    campaign, details = _dispatch_campaign(client, db_session, owner["headers"])

    def transient(**_values: Any) -> ProviderSendResponse:
        raise provider_client.RetryableProviderError("SANDBOX_TRANSIENT_FAILURE")

    monkeypatch.setattr(provider_client, "send_message", transient)
    headers = {"Authorization": f"Bearer {settings.internal_service_token.get_secret_value()}"}
    payload = _processor_request(campaign, details["message_id"], attempt_number=1)
    assert (
        processor_client.post(
            "/internal/v1/messages/process", headers=headers, json=payload
        ).status_code
        == 503
    )
    finalization = {**payload, "error_code": "QUEUE_RETRIES_EXHAUSTED"}
    response = processor_client.post(
        "/internal/v1/messages/retry-exhausted", headers=headers, json=finalization
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "FAILED"
    attempt = db_session.execute(select(MessageAttempt)).scalar_one()
    assert attempt.status == "PERMANENT_FAILURE"
    assert attempt.error_code == "QUEUE_RETRIES_EXHAUSTED"
