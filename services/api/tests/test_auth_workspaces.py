"""Testes de autenticação, JWT, RBAC e isolamento por workspace."""

import uuid
from datetime import UTC, datetime, timedelta

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit.models import AuditLog
from app.auth import service as auth_service
from app.auth.security import verify_password
from app.config import settings
from app.models.user import User
from app.shared.enums import Role
from app.workspaces.models import WorkspaceMember
from tests.helpers import DEFAULT_PASSWORD, register_user


def test_register_stores_argon2id_hash_and_creates_owner_workspace(
    client: TestClient, db_session: Session
) -> None:
    account = register_user(
        client,
        email="owner@example.com",
        display_name="Owner Fictício",
        workspace_name="Workspace A",
    )

    user = db_session.get(User, uuid.UUID(account["user"]["id"]))
    assert user is not None
    assert user.email == "owner@example.com"
    assert user.password_hash != DEFAULT_PASSWORD
    assert user.password_hash.startswith("$argon2id$")
    assert verify_password(DEFAULT_PASSWORD, user.password_hash)
    assert not verify_password("senha-errada", user.password_hash)

    memberships = (
        db_session.execute(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == uuid.UUID(account["workspace_id"])
            )
        )
        .scalars()
        .all()
    )
    assert len(memberships) == 1
    assert memberships[0].user_id == user.id
    assert memberships[0].role == "OWNER"

    actions = set(db_session.execute(select(AuditLog.action)).scalars().all())
    assert {"auth.register", "workspace.created"}.issubset(actions)

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {account['token']}"})
    assert me.status_code == 200
    assert me.json()["user"]["email"] == "owner@example.com"
    assert me.json()["workspaces"][0]["role"] == "OWNER"


def test_register_rejects_duplicate_email(client: TestClient) -> None:
    register_user(client, email="duplicado@example.com")
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "duplicado@example.com",
            "password": DEFAULT_PASSWORD,
            "display_name": "Outro",
            "workspace_name": "Outro Workspace",
        },
    )
    assert response.status_code == 409


def test_login_returns_token_and_rejects_wrong_password(client: TestClient) -> None:
    auth_service.login_limiter.reset()
    account = register_user(client, email="login@example.com")

    ok = client.post(
        "/api/v1/auth/login",
        json={"email": "login@example.com", "password": DEFAULT_PASSWORD},
    )
    assert ok.status_code == 200
    assert ok.json()["access_token"]
    assert ok.json()["workspace"]["id"] == account["workspace_id"]

    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "login@example.com", "password": "FictitiousWrong123!"},
    )
    assert bad.status_code == 401
    assert bad.json()["detail"] == "E-mail ou senha inválidos."


def test_login_rate_limit(client: TestClient) -> None:
    auth_service.login_limiter.reset()
    register_user(client, email="ratelimit@example.com")
    payload = {"email": "ratelimit@example.com", "password": "FictitiousWrong123!"}
    for _ in range(settings.login_rate_limit_max_attempts):
        assert client.post("/api/v1/auth/login", json=payload).status_code == 401
    limited = client.post("/api/v1/auth/login", json=payload)
    assert limited.status_code == 429
    auth_service.login_limiter.reset()


def test_expired_tampered_or_missing_token_rejected(client: TestClient) -> None:
    account = register_user(client)
    now = datetime.now(UTC)
    expired = jwt.encode(
        {
            "sub": account["user"]["id"],
            "iat": int((now - timedelta(hours=2)).timestamp()),
            "exp": int((now - timedelta(hours=1)).timestamp()),
            "type": "access",
        },
        settings.jwt_secret.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code
        == 401
    )
    assert (
        client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {account['token']}x"}
        ).status_code
        == 401
    )
    assert client.get("/api/v1/auth/me").status_code == 401


def test_workspace_header_isolation(client: TestClient) -> None:
    account_a = register_user(client, workspace_name="Workspace A")
    account_b = register_user(client, workspace_name="Workspace B")

    assert client.get("/api/v1/workspaces/current", headers=account_a["headers"]).status_code == 200
    assert (
        client.get(
            "/api/v1/workspaces/current", headers={"Authorization": f"Bearer {account_a['token']}"}
        ).status_code
        == 400
    )
    assert (
        client.get(
            "/api/v1/workspaces/current",
            headers={
                "Authorization": f"Bearer {account_a['token']}",
                "X-Workspace-ID": "not-a-uuid",
            },
        ).status_code
        == 400
    )

    cross = client.get(
        "/api/v1/workspaces/current",
        headers={
            "Authorization": f"Bearer {account_a['token']}",
            "X-Workspace-ID": account_b["workspace_id"],
        },
    )
    assert cross.status_code == 403


def test_owner_manages_members_and_roles(client: TestClient) -> None:
    owner = register_user(client, display_name="Owner", workspace_name="Workspace A")
    invitee = register_user(client, display_name="Convidado", workspace_name="Workspace B")

    invited = client.post(
        "/api/v1/workspaces/current/invitations",
        headers=owner["headers"],
        json={"email": invitee["user"]["email"], "role": "OPERATOR"},
    )
    assert invited.status_code == 201
    member_id = invited.json()["id"]
    assert invited.json()["role"] == "OPERATOR"

    # Convidado acessa o workspace do owner com seu próprio token.
    invitee_headers = {
        "Authorization": f"Bearer {invitee['token']}",
        "X-Workspace-ID": owner["workspace_id"],
    }
    assert client.get("/api/v1/workspaces/current", headers=invitee_headers).status_code == 200
    assert (
        client.post(
            "/api/v1/workspaces/current/invitations",
            headers=invitee_headers,
            json={"email": owner["user"]["email"], "role": "VIEWER"},
        ).status_code
        == 403
    )

    changed = client.patch(
        f"/api/v1/workspaces/current/members/{member_id}",
        headers=owner["headers"],
        json={"role": "ADMIN"},
    )
    assert changed.status_code == 200
    assert changed.json()["role"] == "ADMIN"

    owner_members = client.get(
        "/api/v1/workspaces/current/members", headers=owner["headers"]
    ).json()
    owner_member_id = next(m["id"] for m in owner_members if m["role"] == "OWNER")
    assert (
        client.patch(
            f"/api/v1/workspaces/current/members/{owner_member_id}",
            headers=owner["headers"],
            json={"role": "ADMIN"},
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/v1/workspaces/current/members/{owner_member_id}", headers=owner["headers"]
        ).status_code
        == 403
    )

    assert (
        client.delete(
            f"/api/v1/workspaces/current/members/{member_id}", headers=owner["headers"]
        ).status_code
        == 204
    )
    assert client.get("/api/v1/workspaces/current", headers=invitee_headers).status_code == 403


def test_login_audit_log_recorded(client: TestClient, db_session: Session) -> None:
    auth_service.login_limiter.reset()
    register_user(client, email="audit@example.com")
    client.post(
        "/api/v1/auth/login",
        json={"email": "audit@example.com", "password": DEFAULT_PASSWORD},
    )
    logs = (
        db_session.execute(select(AuditLog).where(AuditLog.action == "auth.login")).scalars().all()
    )
    assert len(logs) == 1
    assert logs[0].metadata_json == {"method": "password"}


def test_demo_guest_can_edit_contacts_but_cannot_manage_channels_or_members(
    client: TestClient,
    db_session: Session,
) -> None:
    guest = register_user(client, display_name="Demo guest", workspace_name="FlowLab Demo")
    membership = db_session.execute(
        select(WorkspaceMember).where(WorkspaceMember.user_id == guest["user"]["id"])
    ).scalar_one()
    membership.role = Role.GUEST
    db_session.commit()

    created_contact = client.post(
        "/api/v1/contacts",
        headers=guest["headers"],
        json={
            "display_name": "Fictional guest contact",
            "contact_reference": "guest-editable-reference",
        },
    )
    assert created_contact.status_code == 201, created_contact.text

    denied_channel = client.post(
        "/api/v1/channels",
        headers=guest["headers"],
        json={"name": "Guest channel", "external_reference": "guest-channel"},
    )
    assert denied_channel.status_code == 403

    denied_invitation = client.post(
        "/api/v1/workspaces/current/invitations",
        headers=guest["headers"],
        json={"email": "another@example.test", "role": "VIEWER"},
    )
    assert denied_invitation.status_code == 403
