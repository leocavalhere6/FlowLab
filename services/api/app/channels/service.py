"""Regras de negócio de canais sandbox e verificação de saúde simulada."""

import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.audit import repository as audit_repo
from app.auth.dependencies import WorkspaceContext
from app.channels.models import Channel
from app.channels.repository import ChannelRepository
from app.channels.schemas import ChannelCreate, ChannelResponse, ChannelUpdate
from app.shared.enums import ChannelStatus, Role
from app.shared.errors import conflict, forbidden, not_found

MANAGE_CHANNEL_ROLES = (Role.OWNER, Role.ADMIN)


def _to_response(channel: Channel) -> ChannelResponse:
    return ChannelResponse(
        id=channel.id,
        workspace_id=channel.workspace_id,
        name=channel.name,
        status=ChannelStatus(channel.status),
        provider=channel.provider,
        external_reference=channel.external_reference,
        is_active=channel.is_active,
        last_health_check_at=channel.last_health_check_at,
        created_at=channel.created_at,
        updated_at=channel.updated_at,
    )


def _require_channel(ctx: WorkspaceContext, db: Session, channel_id: uuid.UUID) -> Channel:
    channel = ChannelRepository.get_by_id(db, ctx.workspace.id, channel_id)
    if channel is None:
        raise not_found("Canal")
    return channel


def _require_manage_permission(ctx: WorkspaceContext) -> None:
    if ctx.role not in MANAGE_CHANNEL_ROLES:
        raise forbidden("Somente OWNER ou ADMIN podem administrar canais sandbox.")


def list_channels(ctx: WorkspaceContext, db: Session) -> list[ChannelResponse]:
    return [_to_response(c) for c in ChannelRepository.list_by_workspace(db, ctx.workspace.id)]


def get_channel(ctx: WorkspaceContext, db: Session, channel_id: uuid.UUID) -> ChannelResponse:
    return _to_response(_require_channel(ctx, db, channel_id))


def create_channel(ctx: WorkspaceContext, db: Session, payload: ChannelCreate) -> ChannelResponse:
    _require_manage_permission(ctx)
    if (
        ChannelRepository.get_by_external_reference(
            db, ctx.workspace.id, payload.external_reference
        )
        is not None
    ):
        raise conflict("Já existe um canal com esta referência externa no workspace.")

    channel = ChannelRepository.create(
        db,
        workspace_id=ctx.workspace.id,
        name=payload.name,
        external_reference=payload.external_reference,
    )
    audit_repo.record(
        db,
        workspace_id=ctx.workspace.id,
        actor_user_id=ctx.user.id,
        action="channel.created",
        resource_type="channel",
        resource_id=str(channel.id),
        metadata={"provider": channel.provider.value},
    )
    db.commit()
    return _to_response(channel)


def update_channel(
    ctx: WorkspaceContext, db: Session, channel_id: uuid.UUID, payload: ChannelUpdate
) -> ChannelResponse:
    _require_manage_permission(ctx)
    channel = _require_channel(ctx, db, channel_id)
    changes = payload.model_dump(exclude_unset=True)

    if (
        "external_reference" in changes
        and changes["external_reference"] != channel.external_reference
    ):
        existing = ChannelRepository.get_by_external_reference(
            db, ctx.workspace.id, str(changes["external_reference"])
        )
        if existing is not None and existing.id != channel.id:
            raise conflict("Já existe um canal com esta referência externa no workspace.")

    for field, value in changes.items():
        setattr(channel, field, value)
    if changes.get("is_active") is False:
        channel.status = ChannelStatus.DISCONNECTED

    audit_repo.record(
        db,
        workspace_id=ctx.workspace.id,
        actor_user_id=ctx.user.id,
        action="channel.updated",
        resource_type="channel",
        resource_id=str(channel.id),
        metadata={"fields": sorted(changes.keys())},
    )
    db.commit()
    return _to_response(channel)


def simulated_health_check(
    ctx: WorkspaceContext, db: Session, channel_id: uuid.UUID
) -> ChannelResponse:
    """Verificação de saúde determinística do simulador (sem chamadas externas)."""
    _require_manage_permission(ctx)
    channel = _require_channel(ctx, db, channel_id)
    previous_status = ChannelStatus(channel.status)

    reference = channel.external_reference.lower()
    if not channel.is_active:
        new_status = ChannelStatus.DISCONNECTED
    elif "degraded" in reference:
        new_status = ChannelStatus.DEGRADED
    elif "error" in reference:
        new_status = ChannelStatus.ERROR
    else:
        new_status = ChannelStatus.CONNECTED

    channel.status = new_status
    channel.last_health_check_at = datetime.now(UTC)
    audit_repo.record(
        db,
        workspace_id=ctx.workspace.id,
        actor_user_id=ctx.user.id,
        action="channel.health_check",
        resource_type="channel",
        resource_id=str(channel.id),
        metadata={"status": new_status.value},
    )
    if new_status != previous_status:
        audit_repo.record(
            db,
            workspace_id=ctx.workspace.id,
            actor_user_id=ctx.user.id,
            action="channel.status_changed",
            resource_type="channel",
            resource_id=str(channel.id),
            metadata={"from": previous_status.value, "to": new_status.value},
        )
    db.commit()
    return _to_response(channel)
