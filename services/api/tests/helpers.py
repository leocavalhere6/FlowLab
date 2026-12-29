"""Auxiliares para criar usuários e cabeçalhos autenticados nos testes."""

import uuid
from typing import Any

from fastapi.testclient import TestClient

DEFAULT_PASSWORD = "FictitiousPass123!"


def register_user(
    client: TestClient,
    *,
    email: str | None = None,
    password: str = DEFAULT_PASSWORD,
    display_name: str = "Usuário Fictício",
    workspace_name: str = "Workspace Fictício",
) -> dict[str, Any]:
    email = email or f"user-{uuid.uuid4().hex[:10]}@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "display_name": display_name,
            "workspace_name": workspace_name,
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()
    token = data["access_token"]
    workspace_id = data["workspace"]["id"]
    return {
        "token": token,
        "workspace_id": workspace_id,
        "headers": {
            "Authorization": f"Bearer {token}",
            "X-Workspace-ID": workspace_id,
        },
        "user": data["user"],
        "workspace": data["workspace"],
    }
