"""DTOs de workspaces e membros."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.shared.enums import Role


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class WorkspaceSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    role: Role


class WorkspaceResponse(WorkspaceSummary):
    created_at: datetime


class MemberResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    email: EmailStr
    display_name: str
    role: Role
    created_at: datetime


class InvitationCreate(BaseModel):
    """Convite sem envio de e-mail: associa um usuário já cadastrado ao workspace."""

    email: EmailStr
    role: Literal[Role.ADMIN, Role.OPERATOR, Role.VIEWER]


class MemberRoleUpdate(BaseModel):
    role: Literal[Role.ADMIN, Role.OPERATOR, Role.VIEWER]
