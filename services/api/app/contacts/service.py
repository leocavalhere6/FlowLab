"""Regras de negócio de contatos e consentimento auditável."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit import repository as audit_repo
from app.auth.dependencies import WorkspaceContext
from app.contacts.models import ConsentEvent, Contact
from app.contacts.repository import ConsentRepository, ContactRepository
from app.contacts.schemas import (
    ConsentEventResponse,
    ConsentHistoryResponse,
    ConsentRequest,
    ConsentStatusItem,
    ContactCreate,
    ContactResponse,
    ContactUpdate,
)
from app.shared.enums import ConsentAction, Role
from app.shared.errors import conflict, forbidden, not_found

MANAGE_CONTACT_ROLES = (Role.OWNER, Role.ADMIN, Role.GUEST)


def _to_response(contact: Contact) -> ContactResponse:
    return ContactResponse(
        id=contact.id,
        workspace_id=contact.workspace_id,
        display_name=contact.display_name,
        contact_reference=contact.contact_reference,
        tags=contact.tags,
        metadata=contact.metadata_json,
        is_active=contact.is_active,
        created_at=contact.created_at,
        updated_at=contact.updated_at,
    )


def _to_event_response(event: ConsentEvent) -> ConsentEventResponse:
    return ConsentEventResponse(
        id=event.id,
        contact_id=event.contact_id,
        channel_type=event.channel_type,
        purpose=event.purpose,
        action=ConsentAction(event.action),
        source=event.source,
        evidence_reference=event.evidence_reference,
        occurred_at=event.occurred_at,
    )


def _require_manage_permission(ctx: WorkspaceContext) -> None:
    if ctx.role not in MANAGE_CONTACT_ROLES:
        raise forbidden("Somente OWNER ou ADMIN podem gerenciar contatos e consentimentos.")


def _require_contact(ctx: WorkspaceContext, db: Session, contact_id: uuid.UUID) -> Contact:
    contact = ContactRepository.get_by_id(db, ctx.workspace.id, contact_id)
    if contact is None:
        raise not_found("Contato")
    return contact


def list_contacts(ctx: WorkspaceContext, db: Session) -> list[ContactResponse]:
    return [_to_response(c) for c in ContactRepository.list_by_workspace(db, ctx.workspace.id)]


def get_contact(ctx: WorkspaceContext, db: Session, contact_id: uuid.UUID) -> ContactResponse:
    return _to_response(_require_contact(ctx, db, contact_id))


def create_contact(ctx: WorkspaceContext, db: Session, payload: ContactCreate) -> ContactResponse:
    _require_manage_permission(ctx)
    if (
        ContactRepository.get_by_reference(db, ctx.workspace.id, payload.contact_reference)
        is not None
    ):
        raise conflict("Já existe um contato com esta referência no workspace.")

    contact = ContactRepository.create(
        db,
        workspace_id=ctx.workspace.id,
        display_name=payload.display_name,
        contact_reference=payload.contact_reference,
        tags=payload.tags,
        metadata=payload.metadata,
    )
    audit_repo.record(
        db,
        workspace_id=ctx.workspace.id,
        actor_user_id=ctx.user.id,
        action="contact.created",
        resource_type="contact",
        resource_id=str(contact.id),
    )
    db.commit()
    return _to_response(contact)


def update_contact(
    ctx: WorkspaceContext, db: Session, contact_id: uuid.UUID, payload: ContactUpdate
) -> ContactResponse:
    _require_manage_permission(ctx)
    contact = _require_contact(ctx, db, contact_id)
    changes = payload.model_dump(exclude_unset=True)

    if "contact_reference" in changes and changes["contact_reference"] != contact.contact_reference:
        existing = ContactRepository.get_by_reference(
            db, ctx.workspace.id, str(changes["contact_reference"])
        )
        if existing is not None and existing.id != contact.id:
            raise conflict("Já existe um contato com esta referência no workspace.")

    for field, value in changes.items():
        setattr(contact, "metadata_json" if field == "metadata" else field, value)

    audit_repo.record(
        db,
        workspace_id=ctx.workspace.id,
        actor_user_id=ctx.user.id,
        action="contact.updated",
        resource_type="contact",
        resource_id=str(contact.id),
        metadata={"fields": sorted(changes.keys())},
    )
    db.commit()
    return _to_response(contact)


def soft_delete_contact(ctx: WorkspaceContext, db: Session, contact_id: uuid.UUID) -> None:
    """Desativa o contato preservando o histórico imutável de consentimento."""
    _require_manage_permission(ctx)
    contact = _require_contact(ctx, db, contact_id)
    contact.is_active = False
    audit_repo.record(
        db,
        workspace_id=ctx.workspace.id,
        actor_user_id=ctx.user.id,
        action="contact.deleted",
        resource_type="contact",
        resource_id=str(contact.id),
    )
    db.commit()


def record_consent(
    ctx: WorkspaceContext,
    db: Session,
    contact_id: uuid.UUID,
    payload: ConsentRequest,
    *,
    action: ConsentAction,
) -> ConsentEventResponse:
    """Registra concessão ou revogação como evento imutável."""
    _require_manage_permission(ctx)
    contact = _require_contact(ctx, db, contact_id)
    if action == ConsentAction.GRANTED and not contact.is_active:
        raise conflict("Não é possível conceder consentimento a um contato desativado.")

    event = ConsentRepository.add_event(
        db,
        workspace_id=ctx.workspace.id,
        contact_id=contact.id,
        channel_type=payload.channel_type,
        purpose=payload.purpose,
        action=action,
        source=payload.source,
        evidence_reference=payload.evidence_reference,
    )
    audit_repo.record(
        db,
        workspace_id=ctx.workspace.id,
        actor_user_id=ctx.user.id,
        action=f"contact.consent_{action.value.lower()}",
        resource_type="contact",
        resource_id=str(contact.id),
        metadata={"purpose": payload.purpose, "channel_type": payload.channel_type},
    )
    db.commit()
    return _to_event_response(event)


def get_consent_history(
    ctx: WorkspaceContext, db: Session, contact_id: uuid.UUID
) -> ConsentHistoryResponse:
    contact = _require_contact(ctx, db, contact_id)
    events = ConsentRepository.list_events(db, ctx.workspace.id, contact_id)
    current_by_key: dict[tuple[str, str], ConsentStatusItem] = {}
    for event in events:
        key = (event.channel_type, event.purpose)
        if key not in current_by_key:
            action = ConsentAction(event.action)
            current_by_key[key] = ConsentStatusItem(
                channel_type=event.channel_type,
                purpose=event.purpose,
                action=action,
                occurred_at=event.occurred_at,
                valid=action == ConsentAction.GRANTED and contact.is_active,
            )
    return ConsentHistoryResponse(
        events=[_to_event_response(event) for event in events],
        current=list(current_by_key.values()),
    )


def has_valid_consent(
    db: Session,
    *,
    workspace_id: uuid.UUID,
    contact_id: uuid.UUID,
    channel_type: str,
    purpose: str,
) -> bool:
    """Último evento por (contato, canal, finalidade) deve ser GRANTED e contato ativo.

    Reutilizada na criação do despacho (Fase 3) e revalidada antes de chamar o
    provedor sandbox no processor (Fase 5).
    """
    contact = ContactRepository.get_by_id(db, workspace_id, contact_id)
    if contact is None or not contact.is_active:
        return False

    latest = ConsentRepository.latest_event(
        db,
        workspace_id=workspace_id,
        contact_id=contact_id,
        channel_type=channel_type,
        purpose=purpose,
    )
    return latest is not None and ConsentAction(latest.action) == ConsentAction.GRANTED


def count_active_contacts_with_valid_consent(db: Session, workspace_id: uuid.UUID) -> int:
    """Conta contatos ativos com ao menos uma finalidade/canal com consentimento vigente.

    Aplica a mesma regra de `has_valid_consent` (último evento = GRANTED) em lote.
    """
    active_ids = list(
        db.execute(
            select(Contact.id).where(
                Contact.workspace_id == workspace_id,
                Contact.is_active.is_(True),
            )
        )
        .scalars()
        .all()
    )
    if not active_ids:
        return 0

    latest_by_key: dict[tuple[uuid.UUID, str, str], ConsentAction] = {}
    for event in ConsentRepository.list_events_for_contacts(db, workspace_id, active_ids):
        latest_by_key[(event.contact_id, event.channel_type, event.purpose)] = ConsentAction(
            event.action
        )

    return len(
        {
            contact_id
            for (contact_id, _channel_type, _purpose), action in latest_by_key.items()
            if action == ConsentAction.GRANTED
        }
    )
