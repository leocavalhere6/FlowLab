"""Idempotently seed the local fictional guest workspace."""

import uuid

from sqlalchemy.orm import Session

from app.auth.repository import UserRepository
from app.auth.security import hash_password
from app.channels.models import Channel
from app.contacts.models import ConsentEvent, Contact
from app.database.session import SessionLocal
from app.models.user import User
from app.shared.enums import ChannelProvider, ChannelStatus, ConsentAction, Role, TemplateStatus
from app.templates.models import Template
from app.workspaces.models import Workspace, WorkspaceMember

DEMO_NAMESPACE = uuid.UUID("5bd3e9b0-4cec-41aa-b462-c4b676d6c76e")
DEMO_WORKSPACE_ID = uuid.uuid5(DEMO_NAMESPACE, "workspace")
DEMO_CHANNEL_ID = uuid.uuid5(DEMO_NAMESPACE, "channel")
DEMO_CONTACT_ID = uuid.uuid5(DEMO_NAMESPACE, "contact")
DEMO_TEMPLATE_ID = uuid.uuid5(DEMO_NAMESPACE, "template")
DEMO_CONSENT_ID = uuid.uuid5(DEMO_NAMESPACE, "consent")


def seed_guest_workspace(
    db: Session,
    *,
    email: str,
    password: str,
    workspace_name: str = "FlowLab Demo",
) -> User:
    user = UserRepository.get_by_email(db, email.lower())
    if user is None:
        user = UserRepository.create(
            db,
            email=email,
            password_hash=hash_password(password),
            display_name="Visitante FlowLab",
        )

    workspace = db.get(Workspace, DEMO_WORKSPACE_ID)
    if workspace is None:
        workspace = Workspace(id=DEMO_WORKSPACE_ID, name=workspace_name)
        db.add(workspace)
        db.flush()
    elif workspace.name != workspace_name:
        raise ValueError("The reserved demo workspace ID is already in use.")

    member = db.get(WorkspaceMember, uuid.uuid5(DEMO_NAMESPACE, "membership"))
    if member is None:
        member = WorkspaceMember(
            id=uuid.uuid5(DEMO_NAMESPACE, "membership"),
            workspace_id=workspace.id,
            user_id=user.id,
            role=Role.GUEST,
        )
        db.add(member)
    elif (
        member.user_id != user.id
        or member.workspace_id != workspace.id
        or member.role != Role.GUEST
    ):
        raise ValueError("The reserved demo membership is already in use.")

    channel = db.get(Channel, DEMO_CHANNEL_ID)
    if channel is None:
        db.add(
            Channel(
                id=DEMO_CHANNEL_ID,
                workspace_id=workspace.id,
                name="Demo Sandbox",
                provider=ChannelProvider.SANDBOX,
                external_reference="sandbox-demo-guest",
                status=ChannelStatus.CONNECTED,
                is_active=True,
            )
        )
    elif channel.workspace_id != workspace.id:
        raise ValueError("The reserved demo channel ID is already in use.")

    contact = db.get(Contact, DEMO_CONTACT_ID)
    if contact is None:
        db.add(
            Contact(
                id=DEMO_CONTACT_ID,
                workspace_id=workspace.id,
                display_name="Alex Demo",
                contact_reference="demo-contact-001",
                tags=["demo"],
                metadata_json={"source": "seed"},
                is_active=True,
            )
        )
    elif contact.workspace_id != workspace.id:
        raise ValueError("The reserved demo contact ID is already in use.")

    # ConsentEvent has a database FK to Contact, but no ORM relationship to
    # order these pending objects. Persist the contact before adding its event.
    db.flush()

    template = db.get(Template, DEMO_TEMPLATE_ID)
    if template is None:
        db.add(
            Template(
                id=DEMO_TEMPLATE_ID,
                workspace_id=workspace.id,
                created_by=user.id,
                name="Boas-vindas de demonstração",
                purpose="demo_updates",
                body="Olá {{ first_name }}, esta é uma mensagem fictícia do FlowLab.",
                allowed_variables=["first_name"],
                status=TemplateStatus.ACTIVE,
                version=1,
            )
        )
    elif template.workspace_id != workspace.id:
        raise ValueError("The reserved demo template ID is already in use.")

    consent = db.get(ConsentEvent, DEMO_CONSENT_ID)
    if consent is None:
        db.add(
            ConsentEvent(
                id=DEMO_CONSENT_ID,
                workspace_id=workspace.id,
                contact_id=DEMO_CONTACT_ID,
                channel_type="SANDBOX",
                purpose="demo_updates",
                action=ConsentAction.GRANTED,
                source="flowlab_demo_seed",
                evidence_reference="fictional-demo-consent",
            )
        )

    db.commit()
    return user


def main() -> None:
    from app.config import settings

    if settings.environment != "development" or not settings.guest_mode_enabled:
        return
    with SessionLocal() as db:
        seed_guest_workspace(
            db,
            email=settings.guest_email,
            password=settings.guest_password.get_secret_value(),
        )


if __name__ == "__main__":
    main()
