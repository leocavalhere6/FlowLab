"""Acesso persistente a contatos e eventos de consentimento."""

import uuid
from collections.abc import Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.contacts.models import ConsentEvent, Contact
from app.shared.enums import ConsentAction


class ContactRepository:
    @staticmethod
    def list_by_workspace(
        db: Session, workspace_id: uuid.UUID, *, active_only: bool = True
    ) -> list[Contact]:
        stmt = select(Contact).where(Contact.workspace_id == workspace_id)
        if active_only:
            stmt = stmt.where(Contact.is_active.is_(True))
        return list(db.execute(stmt.order_by(Contact.created_at, Contact.id)).scalars().all())

    @staticmethod
    def get_by_id(db: Session, workspace_id: uuid.UUID, contact_id: uuid.UUID) -> Contact | None:
        return db.execute(
            select(Contact).where(
                Contact.workspace_id == workspace_id,
                Contact.id == contact_id,
            )
        ).scalar_one_or_none()

    @staticmethod
    def get_by_reference(
        db: Session, workspace_id: uuid.UUID, contact_reference: str
    ) -> Contact | None:
        return db.execute(
            select(Contact).where(
                Contact.workspace_id == workspace_id,
                Contact.contact_reference == contact_reference,
            )
        ).scalar_one_or_none()

    @staticmethod
    def create(
        db: Session,
        *,
        workspace_id: uuid.UUID,
        display_name: str,
        contact_reference: str,
        tags: list[str],
        metadata: Mapping[str, object],
    ) -> Contact:
        contact = Contact(
            workspace_id=workspace_id,
            display_name=display_name,
            contact_reference=contact_reference,
            tags=tags,
            metadata_json=dict(metadata),
        )
        db.add(contact)
        db.flush()
        return contact


class ConsentRepository:
    @staticmethod
    def add_event(
        db: Session,
        *,
        workspace_id: uuid.UUID,
        contact_id: uuid.UUID,
        channel_type: str,
        purpose: str,
        action: ConsentAction,
        source: str,
        evidence_reference: str | None,
    ) -> ConsentEvent:
        event = ConsentEvent(
            workspace_id=workspace_id,
            contact_id=contact_id,
            channel_type=channel_type,
            purpose=purpose,
            action=action,
            source=source,
            evidence_reference=evidence_reference,
        )
        db.add(event)
        db.flush()
        return event

    @staticmethod
    def list_events(
        db: Session, workspace_id: uuid.UUID, contact_id: uuid.UUID
    ) -> list[ConsentEvent]:
        return list(
            db.execute(
                select(ConsentEvent)
                .where(
                    ConsentEvent.workspace_id == workspace_id,
                    ConsentEvent.contact_id == contact_id,
                )
                .order_by(ConsentEvent.occurred_at.desc(), ConsentEvent.id.desc())
            )
            .scalars()
            .all()
        )

    @staticmethod
    def list_events_for_contacts(
        db: Session, workspace_id: uuid.UUID, contact_ids: list[uuid.UUID]
    ) -> list[ConsentEvent]:
        """Eventos em ordem cronológica para cálculo do estado vigente em lote."""
        return list(
            db.execute(
                select(ConsentEvent)
                .where(
                    ConsentEvent.workspace_id == workspace_id,
                    ConsentEvent.contact_id.in_(contact_ids),
                )
                .order_by(ConsentEvent.occurred_at, ConsentEvent.id)
            )
            .scalars()
            .all()
        )

    @staticmethod
    def latest_event(
        db: Session,
        *,
        workspace_id: uuid.UUID,
        contact_id: uuid.UUID,
        channel_type: str,
        purpose: str,
    ) -> ConsentEvent | None:
        return db.execute(
            select(ConsentEvent)
            .where(
                ConsentEvent.workspace_id == workspace_id,
                ConsentEvent.contact_id == contact_id,
                ConsentEvent.channel_type == channel_type,
                ConsentEvent.purpose == purpose,
            )
            .order_by(ConsentEvent.occurred_at.desc(), ConsentEvent.id.desc())
            .limit(1)
        ).scalar_one_or_none()
