"""Regras de negócio de workspaces, membros e papéis."""

import uuid

from sqlalchemy.orm import Session

from app.audit import repository as audit_repo
from app.auth.dependencies import WorkspaceContext
from app.auth.repository import UserRepository
from app.models.user import User
from app.shared.enums import Role
from app.shared.errors import conflict, forbidden, not_found
from app.workspaces.repository import WorkspaceRepository
from app.workspaces.schemas import (
    InvitationCreate,
    MemberResponse,
    MemberRoleUpdate,
    WorkspaceResponse,
    WorkspaceSummary,
)

MANAGE_MEMBERS_ROLES = (Role.OWNER,)


def register_workspace_for_user(db: Session, user: User, name: str) -> WorkspaceSummary:
    """Cria o workspace inicial do onboarding com o usuário como OWNER (sem commit)."""
    workspace = WorkspaceRepository.create(db, name)
    WorkspaceRepository.add_member(db, workspace.id, user.id, Role.OWNER)
    audit_repo.record(
        db,
        workspace_id=workspace.id,
        actor_user_id=user.id,
        action="workspace.created",
        resource_type="workspace",
        resource_id=str(workspace.id),
    )
    return WorkspaceSummary(id=workspace.id, name=workspace.name, role=Role.OWNER)


def get_current_workspace(ctx: WorkspaceContext) -> WorkspaceResponse:
    return WorkspaceResponse(
        id=ctx.workspace.id,
        name=ctx.workspace.name,
        role=ctx.role,
        created_at=ctx.workspace.created_at,
    )


def list_members(ctx: WorkspaceContext, db: Session) -> list[MemberResponse]:
    return WorkspaceRepository.list_members(db, ctx.workspace.id)


def _require_owner(ctx: WorkspaceContext) -> None:
    if ctx.role not in MANAGE_MEMBERS_ROLES:
        raise forbidden("Somente OWNER pode gerenciar membros do workspace.")


def invite_member(ctx: WorkspaceContext, db: Session, payload: InvitationCreate) -> MemberResponse:
    """Associa um usuário já registrado ao workspace (sem envio de e-mail)."""
    _require_owner(ctx)
    user = UserRepository.get_by_email(db, str(payload.email))
    if user is None:
        raise not_found("Usuário")
    if WorkspaceRepository.get_membership(db, ctx.workspace.id, user.id) is not None:
        raise conflict("Este usuário já é membro do workspace.")

    member = WorkspaceRepository.add_member(db, ctx.workspace.id, user.id, Role(payload.role))
    audit_repo.record(
        db,
        workspace_id=ctx.workspace.id,
        actor_user_id=ctx.user.id,
        action="workspace.member_invited",
        resource_type="workspace_member",
        resource_id=str(member.id),
        metadata={"role": payload.role.value},
    )
    db.commit()
    return MemberResponse(
        id=member.id,
        user_id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=Role(member.role),
        created_at=member.created_at,
    )


def update_member_role(
    ctx: WorkspaceContext, db: Session, member_id: uuid.UUID, payload: MemberRoleUpdate
) -> MemberResponse:
    _require_owner(ctx)
    member = WorkspaceRepository.get_member(db, ctx.workspace.id, member_id)
    if member is None:
        raise not_found("Membro")
    if Role(member.role) == Role.OWNER:
        raise forbidden("O papel OWNER não pode ser alterado.")

    previous_role = Role(member.role)
    member.role = Role(payload.role)
    audit_repo.record(
        db,
        workspace_id=ctx.workspace.id,
        actor_user_id=ctx.user.id,
        action="workspace.member_role_changed",
        resource_type="workspace_member",
        resource_id=str(member.id),
        metadata={"from": previous_role.value, "to": payload.role.value},
    )
    db.commit()
    user = db.get(User, member.user_id)
    assert user is not None
    return MemberResponse(
        id=member.id,
        user_id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=Role(member.role),
        created_at=member.created_at,
    )


def remove_member(ctx: WorkspaceContext, db: Session, member_id: uuid.UUID) -> None:
    _require_owner(ctx)
    member = WorkspaceRepository.get_member(db, ctx.workspace.id, member_id)
    if member is None:
        raise not_found("Membro")
    if Role(member.role) == Role.OWNER:
        raise forbidden("O membro OWNER não pode ser removido.")

    db.delete(member)
    audit_repo.record(
        db,
        workspace_id=ctx.workspace.id,
        actor_user_id=ctx.user.id,
        action="workspace.member_removed",
        resource_type="workspace_member",
        resource_id=str(member.id),
    )
    db.commit()
