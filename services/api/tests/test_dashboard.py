"""Testes do resumo do dashboard e isolamento dos indicadores."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.campaigns.models import Message, MessageAttempt
from app.dashboard import service as dashboard_service
from tests.helpers import register_user


def _create_channel(client: TestClient, headers: dict[str, str], name: str, ref: str) -> str:
    response = client.post(
        "/api/v1/channels", headers=headers, json={"name": name, "external_reference": ref}
    )
    assert response.status_code == 201, response.text
    channel_id = response.json()["id"]
    check = client.post(f"/api/v1/channels/{channel_id}/health-check", headers=headers)
    assert check.status_code == 200
    return channel_id


def _create_contact(client: TestClient, headers: dict[str, str], ref: str) -> str:
    response = client.post(
        "/api/v1/contacts",
        headers=headers,
        json={"display_name": "Contato Fictício", "contact_reference": ref},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _consent(client: TestClient, headers: dict[str, str], contact_id: str, purpose: str) -> None:
    response = client.post(
        f"/api/v1/contacts/{contact_id}/consents",
        headers=headers,
        json={
            "channel_type": "SANDBOX",
            "purpose": purpose,
            "source": "formulario-ficticio",
        },
    )
    assert response.status_code == 201, response.text


def test_empty_dashboard_summary(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(dashboard_service, "_worker_available", lambda: False)
    owner = register_user(client, workspace_name="Workspace Vazio")
    response = client.get("/api/v1/dashboard/summary", headers=owner["headers"])
    assert response.status_code == 200
    assert response.json() == {
        "simulation": True,
        "workspace_id": owner["workspace_id"],
        "workspace_name": "Workspace Vazio",
        "role": "OWNER",
        "channels": {"CONNECTED": 0, "DISCONNECTED": 0, "DEGRADED": 0, "ERROR": 0},
        "channels_total": 0,
        "contacts_total": 0,
        "contacts_active": 0,
        "consents_valid": 0,
        "jobs": {"waiting": 0, "active": 0, "completed": 0, "failed": 0},
        "worker_available": False,
        "recent_failures": [],
    }


def test_summary_aggregates_channels_contacts_and_valid_consents(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(dashboard_service, "_worker_available", lambda: True)
    owner = register_user(client)
    h = owner["headers"]

    _create_channel(client, h, "Canal OK", "sandbox-ok")
    _create_channel(client, h, "Canal Degradado", "sandbox-degraded")
    # Canal recém-criado permanece DISCONNECTED (sem health-check).
    client.post(
        "/api/v1/channels",
        headers=h,
        json={"name": "Canal Off", "external_reference": "sandbox-off"},
    )

    c1 = _create_contact(client, h, "contato-1")
    c2 = _create_contact(client, h, "contato-2")
    c3 = _create_contact(client, h, "contato-3")
    _consent(client, h, c1, "finalidade-a")
    _consent(client, h, c2, "finalidade-a")
    client.post(
        f"/api/v1/contacts/{c2}/consents/revoke",
        headers=h,
        json={
            "channel_type": "SANDBOX",
            "purpose": "finalidade-a",
            "source": "formulario-ficticio",
        },
    )
    _consent(client, h, c3, "finalidade-b")
    assert client.delete(f"/api/v1/contacts/{c3}", headers=h).status_code == 204

    summary = client.get("/api/v1/dashboard/summary", headers=h).json()
    assert summary["channels"] == {
        "CONNECTED": 1,
        "DISCONNECTED": 1,
        "DEGRADED": 1,
        "ERROR": 0,
    }
    assert summary["channels_total"] == 3
    assert summary["contacts_total"] == 3
    assert summary["contacts_active"] == 2
    assert summary["consents_valid"] == 1
    assert summary["worker_available"] is True


def test_summary_is_isolated_by_workspace(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(dashboard_service, "_worker_available", lambda: False)
    owner_a = register_user(client, workspace_name="A")
    owner_b = register_user(client, workspace_name="B")

    _create_channel(client, owner_a["headers"], "Canal A", "sandbox-a")
    c1 = _create_contact(client, owner_a["headers"], "contato-a")
    _consent(client, owner_a["headers"], c1, "finalidade-a")

    summary_b = client.get("/api/v1/dashboard/summary", headers=owner_b["headers"]).json()
    assert summary_b["channels_total"] == 0
    assert summary_b["contacts_total"] == 0
    assert summary_b["consents_valid"] == 0
    assert summary_b["jobs"] == {"waiting": 0, "active": 0, "completed": 0, "failed": 0}


def test_summary_reports_workspace_scoped_queue_and_failure_metrics(
    client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(dashboard_service, "_worker_available", lambda: True)
    owner = register_user(client)
    headers = owner["headers"]
    channel_id = _create_channel(client, headers, "Channel metrics", "sandbox-metrics")
    contact_id = _create_contact(client, headers, "contact-metrics")
    _consent(client, headers, contact_id, "metrics-purpose")
    template = client.post(
        "/api/v1/templates",
        headers=headers,
        json={
            "name": "Metrics template",
            "purpose": "metrics-purpose",
            "body": "Hello {{ first_name }}",
            "allowed_variables": ["first_name"],
        },
    ).json()
    assert (
        client.patch(
            f"/api/v1/templates/{template['id']}", headers=headers, json={"status": "ACTIVE"}
        ).status_code
        == 200
    )
    campaign = client.post(
        "/api/v1/campaigns",
        headers=headers,
        json={
            "name": "Metrics campaign",
            "channel_id": channel_id,
            "template_id": template["id"],
            "contact_ids": [contact_id],
        },
    ).json()
    assert (
        client.post(f"/api/v1/campaigns/{campaign['id']}/dispatch", headers=headers).status_code
        == 200
    )

    message = db_session.execute(select(Message)).scalar_one()
    message.status = "QUEUED"
    db_session.add(
        MessageAttempt(
            workspace_id=message.workspace_id,
            message_id=message.id,
            attempt_number=1,
            status="RETRYABLE_FAILURE",
            error_code="SANDBOX_TRANSIENT_FAILURE",
        )
    )
    db_session.commit()

    waiting = client.get("/api/v1/dashboard/summary", headers=headers).json()
    assert waiting["jobs"] == {"waiting": 1, "active": 0, "completed": 0, "failed": 0}
    assert waiting["recent_failures"][0]["error_code"] == "SANDBOX_TRANSIENT_FAILURE"

    message.status = "FAILED"
    db_session.commit()
    failed = client.get("/api/v1/dashboard/summary", headers=headers).json()
    assert failed["jobs"]["failed"] == 1
