"""Endpoints de liveness e readiness."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.health import LiveResponse, ReadyResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/health", tags=["health"])


@router.get("/live", response_model=LiveResponse)
def live() -> LiveResponse:
    """Verifica se o processo da API está vivo (sem depender de infraestrutura externa)."""
    return LiveResponse(status="ok", service="api")


@router.get("/ready", response_model=ReadyResponse)
def ready(db: Annotated[Session, Depends(get_db)]) -> ReadyResponse | JSONResponse:
    """Verifica se a API está pronta para atender, incluindo acesso ao PostgreSQL."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.exception("readiness_check_failed", extra={"dependency": "postgres"})
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=ReadyResponse(status="unavailable", database="error").model_dump(),
        )
    return ReadyResponse(status="ready", database="ok")
