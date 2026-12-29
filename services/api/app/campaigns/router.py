"""Rotas de campanha no contrato /api/v1."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.auth.dependencies import WorkspaceContext, require_workspace
from app.campaigns import service
from app.campaigns.schemas import CampaignCreate, CampaignDetail, CampaignResponse, CampaignUpdate
from app.database.session import get_db

router = APIRouter(prefix="/api/v1/campaigns", tags=["campaigns"])
DbSession = Annotated[Session, Depends(get_db)]
Workspace = Annotated[WorkspaceContext, Depends(require_workspace)]


@router.get("", response_model=list[CampaignResponse])
def list_campaigns(ctx: Workspace, db: DbSession) -> list[CampaignResponse]:
    return service.list_campaigns(ctx, db)


@router.post("", response_model=CampaignDetail, status_code=status.HTTP_201_CREATED)
def create_campaign(payload: CampaignCreate, ctx: Workspace, db: DbSession) -> CampaignDetail:
    return service.create_campaign(ctx, db, payload)


@router.get("/{campaign_id}", response_model=CampaignDetail)
def get_campaign(campaign_id: uuid.UUID, ctx: Workspace, db: DbSession) -> CampaignDetail:
    return service.get_campaign(ctx, db, campaign_id)


@router.patch("/{campaign_id}", response_model=CampaignDetail)
def update_campaign(
    campaign_id: uuid.UUID, payload: CampaignUpdate, ctx: Workspace, db: DbSession
) -> CampaignDetail:
    return service.update_campaign(ctx, db, campaign_id, payload)


@router.post("/{campaign_id}/dispatch", response_model=CampaignDetail)
def dispatch_campaign(campaign_id: uuid.UUID, ctx: Workspace, db: DbSession) -> CampaignDetail:
    return service.dispatch_campaign(ctx, db, campaign_id)


@router.post("/{campaign_id}/cancel", response_model=CampaignDetail)
def cancel_campaign(campaign_id: uuid.UUID, ctx: Workspace, db: DbSession) -> CampaignDetail:
    return service.cancel_campaign(ctx, db, campaign_id)
