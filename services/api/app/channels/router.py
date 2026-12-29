"""Endpoints de canais sandbox."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.dependencies import WorkspaceContext, require_roles, require_workspace
from app.channels import service
from app.channels.schemas import ChannelCreate, ChannelResponse, ChannelUpdate
from app.database.session import get_db
from app.shared.enums import Role

router = APIRouter(prefix="/api/v1/channels", tags=["channels"])


@router.get("", response_model=list[ChannelResponse])
def list_channels(
    ctx: Annotated[WorkspaceContext, Depends(require_workspace)],
    db: Annotated[Session, Depends(get_db)],
) -> list[ChannelResponse]:
    return service.list_channels(ctx, db)


@router.post("", response_model=ChannelResponse, status_code=201)
def create_channel(
    payload: ChannelCreate,
    ctx: Annotated[WorkspaceContext, Depends(require_roles(Role.OWNER, Role.ADMIN))],
    db: Annotated[Session, Depends(get_db)],
) -> ChannelResponse:
    return service.create_channel(ctx, db, payload)


@router.get("/{channel_id}", response_model=ChannelResponse)
def get_channel(
    channel_id: uuid.UUID,
    ctx: Annotated[WorkspaceContext, Depends(require_workspace)],
    db: Annotated[Session, Depends(get_db)],
) -> ChannelResponse:
    return service.get_channel(ctx, db, channel_id)


@router.patch("/{channel_id}", response_model=ChannelResponse)
def update_channel(
    channel_id: uuid.UUID,
    payload: ChannelUpdate,
    ctx: Annotated[WorkspaceContext, Depends(require_roles(Role.OWNER, Role.ADMIN))],
    db: Annotated[Session, Depends(get_db)],
) -> ChannelResponse:
    return service.update_channel(ctx, db, channel_id, payload)


@router.post("/{channel_id}/health-check", response_model=ChannelResponse)
def health_check(
    channel_id: uuid.UUID,
    ctx: Annotated[WorkspaceContext, Depends(require_roles(Role.OWNER, Role.ADMIN))],
    db: Annotated[Session, Depends(get_db)],
) -> ChannelResponse:
    return service.simulated_health_check(ctx, db, channel_id)
