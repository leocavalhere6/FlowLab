"""Casos de uso de cadastro, login e consulta do usuário autenticado."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.audit import repository as audit_repo
from app.auth.repository import UserRepository
from app.auth.schemas import AuthResponse, LoginRequest, MeResponse, RegisterRequest, UserResponse
from app.auth.security import create_access_token, hash_password, verify_password
from app.config import settings
from app.models.user import User
from app.shared.rate_limit import InMemoryRateLimiter
from app.workspaces.repository import WorkspaceRepository
from app.workspaces.service import register_workspace_for_user

login_limiter = InMemoryRateLimiter(
    settings.login_rate_limit_max_attempts,
    settings.login_rate_limit_window_seconds,
)


def _user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        created_at=user.created_at,
    )


def register(db: Session, payload: RegisterRequest) -> AuthResponse:
    """Cria usuário, workspace inicial e membership OWNER em uma única transação."""
    if UserRepository.get_by_email(db, str(payload.email)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Este e-mail já está cadastrado.",
        )

    user = UserRepository.create(
        db,
        email=str(payload.email),
        password_hash=hash_password(payload.password),
        display_name=payload.display_name,
    )
    workspace = register_workspace_for_user(db, user, payload.workspace_name)
    audit_repo.record(
        db,
        workspace_id=workspace.id,
        actor_user_id=user.id,
        action="auth.register",
        resource_type="user",
        resource_id=str(user.id),
    )
    db.commit()

    token, expires_in = create_access_token(user.id)
    return AuthResponse(
        access_token=token,
        expires_in=expires_in,
        user=_user_response(user),
        workspace=workspace,
    )


def login(db: Session, payload: LoginRequest, rate_key: str) -> AuthResponse:
    """Autentica por e-mail/senha com rate limiting aplicado antes da verificação."""
    if not login_limiter.allow(rate_key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Muitas tentativas de login. Tente novamente mais tarde.",
        )

    user = UserRepository.get_by_email(db, str(payload.email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha inválidos.",
        )

    audit_repo.record(
        db,
        actor_user_id=user.id,
        action="auth.login",
        resource_type="user",
        resource_id=str(user.id),
        metadata={"method": "password"},
    )
    db.commit()

    workspaces = WorkspaceRepository.list_summaries_for_user(db, user.id)
    if not workspaces:  # pragma: no cover - register sempre cria um workspace
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuário sem workspace associado.",
        )

    token, expires_in = create_access_token(user.id)
    return AuthResponse(
        access_token=token,
        expires_in=expires_in,
        user=_user_response(user),
        workspace=workspaces[0],
    )


def get_me(db: Session, user: User) -> MeResponse:
    return MeResponse(
        user=_user_response(user),
        workspaces=WorkspaceRepository.list_summaries_for_user(db, user.id),
    )
