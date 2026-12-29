"""Endpoints de workspaces e gestão de membros."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.auth.dependencies import WorkspaceContext, require_roles, require_workspace
from app.database.session import get_db
from app.shared.enums import Role
from app.workspaces import service
from app.workspaces.schemas import (
    InvitationCreate,
    MemberResponse,
    MemberRoleUpdate,
    WorkspaceResponse,
)

router = APIRouter(prefix="/api/v1/workspaces", tags=["workspaces"])


@router.get("/current", response_model=WorkspaceResponse)
def get_current(ctx: Annotated[WorkspaceContext, Depends(require_workspace)]) -> WorkspaceResponse:
    return service.get_current_workspace(ctx)


@router.get("/current/members", response_model=list[MemberResponse])
def list_members(
    ctx: Annotated[WorkspaceContext, Depends(require_workspace)],
    db: Annotated[Session, Depends(get_db)],
) -> list[MemberResponse]:
    return service.list_members(ctx, db)


@router.post(
    "/current/invitations",
    response_model=MemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def invite_member(
    payload: InvitationCreate,
    ctx: Annotated[WorkspaceContext, Depends(require_roles(Role.OWNER))],
    db: Annotated[Session, Depends(get_db)],
) -> MemberResponse:
    return service.invite_member(ctx, db, payload)


@router.patch("/current/members/{member_id}", response_model=MemberResponse)
def update_member_role(
    member_id: uuid.UUID,
    payload: MemberRoleUpdate,
    ctx: Annotated[WorkspaceContext, Depends(require_roles(Role.OWNER))],
    db: Annotated[Session, Depends(get_db)],
) -> MemberResponse:
    return service.update_member_role(ctx, db, member_id, payload)


@router.delete("/current/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    member_id: uuid.UUID,
    ctx: Annotated[WorkspaceContext, Depends(require_roles(Role.OWNER))],
    db: Annotated[Session, Depends(get_db)],
) -> None:
    service.remove_member(ctx, db, member_id)
