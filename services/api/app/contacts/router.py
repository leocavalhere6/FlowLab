"""Endpoints de contatos e consentimento."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.auth.dependencies import WorkspaceContext, require_roles, require_workspace
from app.contacts import service
from app.contacts.schemas import (
    ConsentEventResponse,
    ConsentHistoryResponse,
    ConsentRequest,
    ContactCreate,
    ContactResponse,
    ContactUpdate,
)
from app.database.session import get_db
from app.shared.enums import ConsentAction, Role

router = APIRouter(prefix="/api/v1/contacts", tags=["contacts"])


@router.get("", response_model=list[ContactResponse])
def list_contacts(
    ctx: Annotated[WorkspaceContext, Depends(require_workspace)],
    db: Annotated[Session, Depends(get_db)],
) -> list[ContactResponse]:
    return service.list_contacts(ctx, db)


@router.post("", response_model=ContactResponse, status_code=status.HTTP_201_CREATED)
def create_contact(
    payload: ContactCreate,
    ctx: Annotated[WorkspaceContext, Depends(require_roles(Role.OWNER, Role.ADMIN, Role.GUEST))],
    db: Annotated[Session, Depends(get_db)],
) -> ContactResponse:
    return service.create_contact(ctx, db, payload)


@router.get("/{contact_id}", response_model=ContactResponse)
def get_contact(
    contact_id: uuid.UUID,
    ctx: Annotated[WorkspaceContext, Depends(require_workspace)],
    db: Annotated[Session, Depends(get_db)],
) -> ContactResponse:
    return service.get_contact(ctx, db, contact_id)


@router.patch("/{contact_id}", response_model=ContactResponse)
def update_contact(
    contact_id: uuid.UUID,
    payload: ContactUpdate,
    ctx: Annotated[WorkspaceContext, Depends(require_roles(Role.OWNER, Role.ADMIN, Role.GUEST))],
    db: Annotated[Session, Depends(get_db)],
) -> ContactResponse:
    return service.update_contact(ctx, db, contact_id, payload)


@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(
    contact_id: uuid.UUID,
    ctx: Annotated[WorkspaceContext, Depends(require_roles(Role.OWNER, Role.ADMIN, Role.GUEST))],
    db: Annotated[Session, Depends(get_db)],
) -> None:
    service.soft_delete_contact(ctx, db, contact_id)


@router.post(
    "/{contact_id}/consents",
    response_model=ConsentEventResponse,
    status_code=status.HTTP_201_CREATED,
)
def grant_consent(
    contact_id: uuid.UUID,
    payload: ConsentRequest,
    ctx: Annotated[WorkspaceContext, Depends(require_roles(Role.OWNER, Role.ADMIN, Role.GUEST))],
    db: Annotated[Session, Depends(get_db)],
) -> ConsentEventResponse:
    return service.record_consent(ctx, db, contact_id, payload, action=ConsentAction.GRANTED)


@router.get("/{contact_id}/consents", response_model=ConsentHistoryResponse)
def get_consents(
    contact_id: uuid.UUID,
    ctx: Annotated[WorkspaceContext, Depends(require_workspace)],
    db: Annotated[Session, Depends(get_db)],
) -> ConsentHistoryResponse:
    return service.get_consent_history(ctx, db, contact_id)


@router.post(
    "/{contact_id}/consents/revoke",
    response_model=ConsentEventResponse,
    status_code=status.HTTP_201_CREATED,
)
def revoke_consent(
    contact_id: uuid.UUID,
    payload: ConsentRequest,
    ctx: Annotated[WorkspaceContext, Depends(require_roles(Role.OWNER, Role.ADMIN, Role.GUEST))],
    db: Annotated[Session, Depends(get_db)],
) -> ConsentEventResponse:
    return service.record_consent(ctx, db, contact_id, payload, action=ConsentAction.REVOKED)
