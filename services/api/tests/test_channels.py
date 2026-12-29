"""Testes de canais sandbox, papéis e isolamento por workspace."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit.models import AuditLog
from tests.helpers import register_user


def _member_headers(
    client: TestClient, owner: dict[str, Any], invitee: dict[str, Any], role: str
) -> dict[str, str]:
    response = client.post(
        "/api/v1/workspaces/current/invitations",
        headers=owner["headers"],
        json={"email": invitee["user"]["email"], "role": role},
    )
    assert response.status_code == 201, response.text
    return {
        "Authorization": f"Bearer {invitee['token']}",
        "X-Workspace-ID": owner["workspace_id"],
    }


def _create_channel(
    client: TestClient, headers: dict[str, str], name: str, reference: str
) -> dict[str, Any]:
    response = client.post(
        "/api/v1/channels",
        headers=headers,
        json={"name": name, "external_reference": reference},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_create_list_get_and_health_check_with_audit(
    client: TestClient, db_session: Session
) -> None:
    owner = register_user(client)

    created = _create_channel(client, owner["headers"], "Canal Sandbox A", "sandbox-a-001")
    channel_id = created["id"]
    assert created["provider"] == "SANDBOX"
    assert created["status"] == "DISCONNECTED"
    assert created["is_active"] is True
    assert created["last_health_check_at"] is None

    listed = client.get("/api/v1/channels", headers=owner["headers"])
    assert listed.status_code == 200
    assert [c["id"] for c in listed.json()] == [channel_id]

    checked = client.post(f"/api/v1/channels/{channel_id}/health-check", headers=owner["headers"])
    assert checked.status_code == 200
    assert checked.json()["status"] == "CONNECTED"
    assert checked.json()["last_health_check_at"] is not None

    actions = set(db_session.execute(select(AuditLog.action)).scalars().all())
    assert {"channel.created", "channel.health_check", "channel.status_changed"}.issubset(actions)


@pytest.mark.parametrize(
    ("reference", "expected_status"),
    [
        ("sandbox-ok", "CONNECTED"),
        ("sandbox-degraded-01", "DEGRADED"),
        ("sandbox-error-01", "ERROR"),
    ],
)
def test_simulated_health_check_scenarios(
    client: TestClient, reference: str, expected_status: str
) -> None:
    owner = register_user(client)
    channel = _create_channel(client, owner["headers"], "Canal Simulado", reference)
    response = client.post(
        f"/api/v1/channels/{channel['id']}/health-check", headers=owner["headers"]
    )
    assert response.status_code == 200
    assert response.json()["status"] == expected_status


def test_update_deactivate_and_recheck(client: TestClient) -> None:
    owner = register_user(client)
    channel = _create_channel(client, owner["headers"], "Canal A", "sandbox-a")

    updated = client.patch(
        f"/api/v1/channels/{channel['id']}",
        headers=owner["headers"],
        json={"name": "Canal Renomeado", "is_active": False},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Canal Renomeado"
    assert updated.json()["status"] == "DISCONNECTED"

    checked = client.post(
        f"/api/v1/channels/{channel['id']}/health-check", headers=owner["headers"]
    )
    assert checked.status_code == 200
    assert checked.json()["status"] == "DISCONNECTED"


def test_duplicate_reference_only_conflicts_within_workspace(client: TestClient) -> None:
    owner_a = register_user(client, workspace_name="A")
    owner_b = register_user(client, workspace_name="B")

    _create_channel(client, owner_a["headers"], "Canal A", "sandbox-shared-ref")
    duplicate = client.post(
        "/api/v1/channels",
        headers=owner_a["headers"],
        json={"name": "Duplicado", "external_reference": "sandbox-shared-ref"},
    )
    assert duplicate.status_code == 409

    other = client.post(
        "/api/v1/channels",
        headers=owner_b["headers"],
        json={"name": "Canal B", "external_reference": "sandbox-shared-ref"},
    )
    assert other.status_code == 201


def test_channel_role_permissions(client: TestClient) -> None:
    owner = register_user(client)
    channel = _create_channel(client, owner["headers"], "Canal A", "sandbox-a")

    admin = register_user(client)
    admin_headers = _member_headers(client, owner, admin, "ADMIN")
    operator = register_user(client)
    operator_headers = _member_headers(client, owner, operator, "OPERATOR")
    viewer = register_user(client)
    viewer_headers = _member_headers(client, owner, viewer, "VIEWER")

    for headers in (admin_headers, operator_headers, viewer_headers):
        assert client.get("/api/v1/channels", headers=headers).status_code == 200
        assert client.get(f"/api/v1/channels/{channel['id']}", headers=headers).status_code == 200

    assert (
        client.patch(
            f"/api/v1/channels/{channel['id']}", headers=admin_headers, json={"name": "Admin Edit"}
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/channels/{channel['id']}/health-check", headers=admin_headers
        ).status_code
        == 200
    )

    for headers in (operator_headers, viewer_headers):
        assert (
            client.post(
                "/api/v1/channels",
                headers=headers,
                json={"name": "Bloqueado", "external_reference": "sandbox-blocked"},
            ).status_code
            == 403
        )
        assert (
            client.patch(
                f"/api/v1/channels/{channel['id']}", headers=headers, json={"name": "Bloqueado"}
            ).status_code
            == 403
        )
        assert (
            client.post(
                f"/api/v1/channels/{channel['id']}/health-check", headers=headers
            ).status_code
            == 403
        )


def test_channels_are_isolated_by_workspace(client: TestClient) -> None:
    owner_a = register_user(client, workspace_name="A")
    owner_b = register_user(client, workspace_name="B")
    channel = _create_channel(client, owner_a["headers"], "Canal A", "sandbox-a")

    assert client.get("/api/v1/channels", headers=owner_b["headers"]).json() == []
    assert (
        client.get(f"/api/v1/channels/{channel['id']}", headers=owner_b["headers"]).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/v1/channels/{channel['id']}",
            headers=owner_b["headers"],
            json={"name": "Invasão"},
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/channels/{channel['id']}/health-check", headers=owner_b["headers"]
        ).status_code
        == 404
    )
