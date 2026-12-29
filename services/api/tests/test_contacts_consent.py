"""Testes de contatos, histórico de consentimento e regras de elegibilidade."""

import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.audit.models import AuditLog
from app.contacts.models import ConsentEvent
from app.contacts.service import has_valid_consent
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


def _create_contact(client: TestClient, headers: dict[str, str], reference: str) -> dict[str, Any]:
    response = client.post(
        "/api/v1/contacts",
        headers=headers,
        json={
            "display_name": "Contato Fictício",
            "contact_reference": reference,
            "tags": ["teste"],
            "metadata": {"origem": "csv-ficticio"},
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _grant_payload(purpose: str = "notificacao_produto") -> dict[str, str]:
    return {
        "channel_type": "SANDBOX",
        "purpose": purpose,
        "source": "formulario-ficticio",
        "evidence_reference": "evidencia-ficticia-001",
    }


def test_contact_crud_and_soft_delete(client: TestClient, db_session: Session) -> None:
    owner = register_user(client)
    contact = _create_contact(client, owner["headers"], "contato-ficticio-001")
    contact_id = contact["id"]
    assert contact["tags"] == ["teste"]
    assert contact["metadata"] == {"origem": "csv-ficticio"}
    assert contact["is_active"] is True

    updated = client.patch(
        f"/api/v1/contacts/{contact_id}",
        headers=owner["headers"],
        json={"display_name": "Nome Atualizado"},
    )
    assert updated.status_code == 200
    assert updated.json()["display_name"] == "Nome Atualizado"

    assert client.get("/api/v1/contacts", headers=owner["headers"]).json()[0]["id"] == contact_id
    assert (
        client.delete(f"/api/v1/contacts/{contact_id}", headers=owner["headers"]).status_code == 204
    )
    assert client.get("/api/v1/contacts", headers=owner["headers"]).json() == []
    assert (
        client.get(f"/api/v1/contacts/{contact_id}", headers=owner["headers"]).json()["is_active"]
        is False
    )

    actions = set(db_session.execute(select(AuditLog.action)).scalars().all())
    assert {"contact.created", "contact.updated", "contact.deleted"}.issubset(actions)


def test_duplicate_contact_reference_is_scoped_to_workspace(client: TestClient) -> None:
    owner_a = register_user(client)
    owner_b = register_user(client)
    _create_contact(client, owner_a["headers"], "contato-ficticio-001")

    conflict = client.post(
        "/api/v1/contacts",
        headers=owner_a["headers"],
        json={"display_name": "Duplicado", "contact_reference": "contato-ficticio-001"},
    )
    assert conflict.status_code == 409
    assert _create_contact(client, owner_b["headers"], "contato-ficticio-001")["id"]


def test_consent_grant_revoke_regrant_and_history(client: TestClient, db_session: Session) -> None:
    owner = register_user(client)
    contact = _create_contact(client, owner["headers"], "contato-consentimento")
    contact_id = uuid.UUID(contact["id"])
    ws_id = uuid.UUID(owner["workspace_id"])

    assert not has_valid_consent(
        db_session,
        workspace_id=ws_id,
        contact_id=contact_id,
        channel_type="SANDBOX",
        purpose="notificacao_produto",
    )

    granted = client.post(
        f"/api/v1/contacts/{contact['id']}/consents",
        headers=owner["headers"],
        json=_grant_payload(),
    )
    assert granted.status_code == 201
    assert granted.json()["action"] == "GRANTED"
    db_session.expire_all()
    assert has_valid_consent(
        db_session,
        workspace_id=ws_id,
        contact_id=contact_id,
        channel_type="SANDBOX",
        purpose="notificacao_produto",
    )
    # Finalidade diversa não herda consentimento.
    assert not has_valid_consent(
        db_session,
        workspace_id=ws_id,
        contact_id=contact_id,
        channel_type="SANDBOX",
        purpose="outra_finalidade",
    )

    revoked = client.post(
        f"/api/v1/contacts/{contact['id']}/consents/revoke",
        headers=owner["headers"],
        json=_grant_payload(),
    )
    assert revoked.status_code == 201
    assert revoked.json()["action"] == "REVOKED"
    db_session.expire_all()
    assert not has_valid_consent(
        db_session,
        workspace_id=ws_id,
        contact_id=contact_id,
        channel_type="SANDBOX",
        purpose="notificacao_produto",
    )

    regranted = client.post(
        f"/api/v1/contacts/{contact['id']}/consents",
        headers=owner["headers"],
        json=_grant_payload(),
    )
    assert regranted.status_code == 201
    db_session.expire_all()
    assert has_valid_consent(
        db_session,
        workspace_id=ws_id,
        contact_id=contact_id,
        channel_type="SANDBOX",
        purpose="notificacao_produto",
    )

    history = client.get(f"/api/v1/contacts/{contact['id']}/consents", headers=owner["headers"])
    assert history.status_code == 200
    assert [event["action"] for event in history.json()["events"]] == [
        "GRANTED",
        "REVOKED",
        "GRANTED",
    ]
    assert len(history.json()["current"]) == 1
    assert history.json()["current"][0]["valid"] is True

    actions = set(db_session.execute(select(AuditLog.action)).scalars().all())
    assert {"contact.consent_granted", "contact.consent_revoked"}.issubset(actions)


def test_consent_events_are_append_only_in_database(
    client: TestClient, db_session: Session
) -> None:
    owner = register_user(client)
    contact = _create_contact(client, owner["headers"], "contato-imutavel")
    assert (
        client.post(
            f"/api/v1/contacts/{contact['id']}/consents",
            headers=owner["headers"],
            json=_grant_payload(),
        ).status_code
        == 201
    )

    with pytest.raises(SQLAlchemyError):
        db_session.execute(text("UPDATE consent_events SET source = 'alterado'"))
        db_session.commit()
    db_session.rollback()

    with pytest.raises(SQLAlchemyError):
        db_session.execute(text("DELETE FROM consent_events"))
        db_session.commit()
    db_session.rollback()

    assert len(db_session.execute(select(ConsentEvent)).scalars().all()) == 1


def test_deleted_contact_loses_consent_validity(client: TestClient, db_session: Session) -> None:
    owner = register_user(client)
    contact = _create_contact(client, owner["headers"], "contato-desativado")
    assert (
        client.post(
            f"/api/v1/contacts/{contact['id']}/consents",
            headers=owner["headers"],
            json=_grant_payload(),
        ).status_code
        == 201
    )

    assert (
        client.delete(f"/api/v1/contacts/{contact['id']}", headers=owner["headers"]).status_code
        == 204
    )
    db_session.expire_all()
    assert not has_valid_consent(
        db_session,
        workspace_id=uuid.UUID(owner["workspace_id"]),
        contact_id=uuid.UUID(contact["id"]),
        channel_type="SANDBOX",
        purpose="notificacao_produto",
    )
    assert (
        client.post(
            f"/api/v1/contacts/{contact['id']}/consents",
            headers=owner["headers"],
            json=_grant_payload(),
        ).status_code
        == 409
    )
    history = client.get(f"/api/v1/contacts/{contact['id']}/consents", headers=owner["headers"])
    assert history.json()["current"][0]["valid"] is False


def test_contact_and_consent_roles_and_workspace_isolation(client: TestClient) -> None:
    owner = register_user(client)
    other_owner = register_user(client)
    contact = _create_contact(client, owner["headers"], "contato-isolado")

    admin = register_user(client)
    admin_headers = _member_headers(client, owner, admin, "ADMIN")
    operator = register_user(client)
    operator_headers = _member_headers(client, owner, operator, "OPERATOR")
    viewer = register_user(client)
    viewer_headers = _member_headers(client, owner, viewer, "VIEWER")

    assert (
        client.post(
            f"/api/v1/contacts/{contact['id']}/consents",
            headers=admin_headers,
            json=_grant_payload(),
        ).status_code
        == 201
    )
    for headers in (operator_headers, viewer_headers):
        assert client.get("/api/v1/contacts", headers=headers).status_code == 200
        assert (
            client.get(f"/api/v1/contacts/{contact['id']}/consents", headers=headers).status_code
            == 200
        )
        assert (
            client.post(
                "/api/v1/contacts",
                headers=headers,
                json={"display_name": "Bloqueado", "contact_reference": "nao-permitido"},
            ).status_code
            == 403
        )
        assert (
            client.post(
                f"/api/v1/contacts/{contact['id']}/consents",
                headers=headers,
                json=_grant_payload(),
            ).status_code
            == 403
        )

    assert client.get("/api/v1/contacts", headers=other_owner["headers"]).json() == []
    assert (
        client.get(f"/api/v1/contacts/{contact['id']}", headers=other_owner["headers"]).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/contacts/{contact['id']}/consents",
            headers=other_owner["headers"],
            json=_grant_payload(),
        ).status_code
        == 404
    )
