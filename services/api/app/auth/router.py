"""Endpoints públicos de autenticação."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.auth import service
from app.auth.dependencies import get_current_user
from app.auth.schemas import AuthResponse, LoginRequest, MeResponse, RegisterRequest
from app.database.session import get_db
from app.models.user import User

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    db: Annotated[Session, Depends(get_db)],
) -> AuthResponse:
    """Cadastra usuário e cria seu workspace inicial (onboarding)."""
    return service.register(db, payload)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> AuthResponse:
    """Autentica e emite JWT de acesso."""
    rate_key = (
        f"{request.client.host if request.client else 'unknown'}:{str(payload.email).lower()}"
    )
    return service.login(db, payload, rate_key)


@router.get("/me", response_model=MeResponse)
def me(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> MeResponse:
    """Retorna o usuário autenticado e os workspaces dos quais é membro."""
    return service.get_me(db, user)
