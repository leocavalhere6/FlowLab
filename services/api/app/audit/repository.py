"""Persistência de registros de auditoria."""

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.audit.models import AuditLog


def record(
    db: Session,
    *,
    action: str,
    resource_type: str,
    workspace_id: uuid.UUID | None = None,
    actor_user_id: uuid.UUID | None = None,
    resource_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> AuditLog:
    """Grava um evento de auditoria na mesma transação da operação que o gerou."""
    entry = AuditLog(
        workspace_id=workspace_id,
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        metadata_json=metadata or {},
    )
    db.add(entry)
    return entry
