"""Endpoints de dashboard."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.dependencies import WorkspaceContext, require_workspace
from app.dashboard import service
from app.dashboard.schemas import DashboardSummaryResponse
from app.database.session import get_db

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummaryResponse)
def summary(
    ctx: Annotated[WorkspaceContext, Depends(require_workspace)],
    db: Annotated[Session, Depends(get_db)],
) -> DashboardSummaryResponse:
    return service.get_summary(ctx, db)
