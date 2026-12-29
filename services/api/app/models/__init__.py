"""Modelos ORM do domínio (importados para registro no metadata do SQLAlchemy)."""

from app.audit.models import AuditLog
from app.campaigns.models import Campaign, CampaignRecipient, Message
from app.channels.models import Channel
from app.contacts.models import ConsentEvent, Contact
from app.database.base import Base
from app.events.models import OutboxEvent
from app.models.user import User
from app.templates.models import Template
from app.workspaces.models import Workspace, WorkspaceMember

__all__ = [
    "AuditLog",
    "Base",
    "Channel",
    "Campaign",
    "CampaignRecipient",
    "ConsentEvent",
    "Contact",
    "Message",
    "OutboxEvent",
    "Template",
    "User",
    "Workspace",
    "WorkspaceMember",
]
