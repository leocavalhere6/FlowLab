"""Acesso persistente a workspaces e membros."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.shared.enums import Role
from app.workspaces.models import Workspace, WorkspaceMember
from app.workspaces.schemas import MemberResponse, WorkspaceSummary


class WorkspaceRepository:
    @staticmethod
    def create(db: Session, name: str) -> Workspace:
        workspace = Workspace(name=name)
        db.add(workspace)
        db.flush()
        return workspace

    @staticmethod
    def get_by_id(db: Session, workspace_id: uuid.UUID) -> Workspace | None:
        return db.get(Workspace, workspace_id)

    @staticmethod
    def get_membership(
        db: Session, workspace_id: uuid.UUID, user_id: uuid.UUID
    ) -> WorkspaceMember | None:
        return db.execute(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.user_id == user_id,
            )
        ).scalar_one_or_none()

    @staticmethod
    def add_member(
        db: Session, workspace_id: uuid.UUID, user_id: uuid.UUID, role: Role
    ) -> WorkspaceMember:
        member = WorkspaceMember(workspace_id=workspace_id, user_id=user_id, role=role)
        db.add(member)
        db.flush()
        return member

    @staticmethod
    def list_summaries_for_user(db: Session, user_id: uuid.UUID) -> list[WorkspaceSummary]:
        rows = db.execute(
            select(Workspace, WorkspaceMember.role)
            .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
            .where(WorkspaceMember.user_id == user_id)
            .order_by(Workspace.created_at, Workspace.id)
        ).all()
        return [
            WorkspaceSummary(id=workspace.id, name=workspace.name, role=Role(role))
            for workspace, role in rows
        ]

    @staticmethod
    def list_members(db: Session, workspace_id: uuid.UUID) -> list[MemberResponse]:
        from app.models.user import User

        rows = db.execute(
            select(WorkspaceMember, User)
            .join(User, User.id == WorkspaceMember.user_id)
            .where(WorkspaceMember.workspace_id == workspace_id)
            .order_by(WorkspaceMember.created_at, WorkspaceMember.id)
        ).all()
        return [
            MemberResponse(
                id=member.id,
                user_id=user.id,
                email=user.email,
                display_name=user.display_name,
                role=Role(member.role),
                created_at=member.created_at,
            )
            for member, user in rows
        ]

    @staticmethod
    def get_member(
        db: Session, workspace_id: uuid.UUID, member_id: uuid.UUID
    ) -> WorkspaceMember | None:
        return db.execute(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.id == member_id,
            )
        ).scalar_one_or_none()
