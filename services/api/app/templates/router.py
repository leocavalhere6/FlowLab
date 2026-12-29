"""Rotas de templates no contrato /api/v1."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.auth.dependencies import WorkspaceContext, require_workspace
from app.database.session import get_db
from app.templates import service
from app.templates.schemas import (
    TemplateCreate,
    TemplatePreviewRequest,
    TemplatePreviewResponse,
    TemplateResponse,
    TemplateUpdate,
)

router = APIRouter(prefix="/api/v1/templates", tags=["templates"])
DbSession = Annotated[Session, Depends(get_db)]
Workspace = Annotated[WorkspaceContext, Depends(require_workspace)]


@router.get("", response_model=list[TemplateResponse])
def list_templates(ctx: Workspace, db: DbSession) -> list[TemplateResponse]:
    return service.list_templates(ctx, db)


@router.post("", response_model=TemplateResponse, status_code=status.HTTP_201_CREATED)
def create_template(payload: TemplateCreate, ctx: Workspace, db: DbSession) -> TemplateResponse:
    return service.create_template(ctx, db, payload)


@router.get("/{template_id}", response_model=TemplateResponse)
def get_template(template_id: uuid.UUID, ctx: Workspace, db: DbSession) -> TemplateResponse:
    return service.get_template(ctx, db, template_id)


@router.patch("/{template_id}", response_model=TemplateResponse)
def update_template(
    template_id: uuid.UUID, payload: TemplateUpdate, ctx: Workspace, db: DbSession
) -> TemplateResponse:
    return service.update_template(ctx, db, template_id, payload)


@router.post("/{template_id}/preview", response_model=TemplatePreviewResponse)
def preview_template(
    template_id: uuid.UUID, payload: TemplatePreviewRequest, ctx: Workspace, db: DbSession
) -> TemplatePreviewResponse:
    return service.preview_template(ctx, db, template_id, payload.values)
