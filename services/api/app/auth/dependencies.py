"""Dependências de autenticação, contexto de workspace e autorização por papel."""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.auth.security import decode_access_token
from app.database.session import get_db
from app.models.user import User
from app.shared.enums import Role
from app.workspaces.models import Workspace
from app.workspaces.repository import WorkspaceRepository

bearer_scheme = HTTPBearer(auto_error=False, description="JWT de acesso no formato Bearer")


@dataclass(frozen=True)
class WorkspaceContext:
    """Contexto validado de usuário autenticado dentro de um workspace autorizado."""

    user: User
    workspace: Workspace
    role: Role


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticação Bearer obrigatória.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user_id = decode_access_token(credentials.credentials)
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário do token não encontrado.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_workspace(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    x_workspace_id: Annotated[str | None, Header(alias="X-Workspace-ID")] = None,
) -> WorkspaceContext:
    """Exige e valida o workspace ativo, garantindo isolamento multi-tenant."""
    if not x_workspace_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O cabeçalho X-Workspace-ID é obrigatório.",
        )
    try:
        workspace_id = uuid.UUID(x_workspace_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O cabeçalho X-Workspace-ID deve ser um UUID válido.",
        ) from exc

    membership = WorkspaceRepository.get_membership(db, workspace_id, user.id)
    if membership is None:
        # Não revela se o workspace existe para usuários não autorizados.
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Acesso negado ao workspace."
        )

    workspace = WorkspaceRepository.get_by_id(db, workspace_id)
    if workspace is None:  # pragma: no cover - integridade referencial garante existência
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Acesso negado ao workspace."
        )

    return WorkspaceContext(user=user, workspace=workspace, role=Role(membership.role))


def require_roles(*allowed: Role) -> Callable[[WorkspaceContext], WorkspaceContext]:
    """Fábrica de dependência que restringe a operação a papéis específicos."""

    def dependency(
        ctx: Annotated[WorkspaceContext, Depends(require_workspace)],
    ) -> WorkspaceContext:
        if ctx.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permissão insuficiente para esta operação.",
            )
        return ctx

    return dependency
