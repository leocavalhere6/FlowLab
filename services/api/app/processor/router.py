"""Endpoints internos autenticados do Processing Service."""

import hmac
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.database.session import get_db
from app.processor.schemas import (
    ProcessMessageRequest,
    ProcessMessageResponse,
    RetryExhaustedRequest,
)
from app.processor.service import finalize_retry_exhausted, process_message

router = APIRouter(prefix="/internal/v1", tags=["internal-processing"])
DbSession = Annotated[Session, Depends(get_db)]


def require_service_token(
    authorization: Annotated[str | None, Header()] = None,
) -> None:
    expected = f"Bearer {settings.internal_service_token.get_secret_value()}"
    if authorization is None or not hmac.compare_digest(authorization, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticação de serviço obrigatória.",
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.get("/health/live")
def health_live() -> dict[str, str]:
    return {"status": "ok", "service": "processor"}


@router.get("/health/ready")
def health_ready(db: DbSession) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ready", "database": "ok"}


@router.post(
    "/messages/process",
    response_model=ProcessMessageResponse,
    dependencies=[Depends(require_service_token)],
)
def process_message_endpoint(
    payload: ProcessMessageRequest, db: DbSession
) -> ProcessMessageResponse:
    return process_message(db, payload)


@router.post(
    "/messages/retry-exhausted",
    response_model=ProcessMessageResponse,
    dependencies=[Depends(require_service_token)],
)
def retry_exhausted_endpoint(
    payload: RetryExhaustedRequest, db: DbSession
) -> ProcessMessageResponse:
    return finalize_retry_exhausted(db, payload)
