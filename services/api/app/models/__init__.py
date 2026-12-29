"""Modelos ORM do domínio (importados para registro no metadata do SQLAlchemy)."""

from app.audit.models import AuditLog
from app.channels.models import Channel
from app.contacts.models import ConsentEvent, Contact
from app.database.base import Base
from app.models.user import User
from app.workspaces.models import Workspace, WorkspaceMember

__all__ = [
    "AuditLog",
    "Base",
    "Channel",
    "ConsentEvent",
    "Contact",
    "User",
    "Workspace",
    "WorkspaceMember",
]
