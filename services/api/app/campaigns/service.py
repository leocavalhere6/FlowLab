"""Orquestração de campanhas com consentimento e outbox transacional."""

import re
import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.audit import repository as audit_repo
from app.auth.dependencies import WorkspaceContext
from app.campaigns.models import Campaign, CampaignRecipient, Message
from app.campaigns.repository import CampaignRepository
from app.campaigns.schemas import (
    CampaignCreate,
    CampaignDetail,
    CampaignRecipientResponse,
    CampaignResponse,
    CampaignUpdate,
)
from app.config import settings
from app.contacts.models import Contact
from app.contacts.service import has_valid_consent
from app.events.models import OutboxEvent
from app.shared.enums import (
    CampaignStatus,
    ChannelStatus,
    MessageStatus,
    OutboxStatus,
    RecipientEligibility,
    Role,
    TemplateStatus,
)
from app.shared.errors import conflict, forbidden, not_found
from app.templates.service import VARIABLE_PATTERN

WRITE_ROLES = (Role.OWNER, Role.ADMIN, Role.OPERATOR, Role.GUEST)


def _require_campaign(db: Session, workspace_id: uuid.UUID, campaign_id: uuid.UUID) -> Campaign:
    campaign = CampaignRepository.get_by_id(db, workspace_id, campaign_id)
    if campaign is None:
        raise not_found("Campanha")
    return campaign


def _detail(db: Session, campaign: Campaign) -> CampaignDetail:
    rows = CampaignRepository.recipients_with_contacts_and_messages(
        db, campaign.workspace_id, campaign.id
    )
    recipients = [
        CampaignRecipientResponse(
            contact_id=recipient.contact_id,
            contact_name=contact.display_name,
            eligibility_status=recipient.eligibility_status,
            message_status=message.status if message else None,
        )
        for recipient, contact, message in rows
    ]
    eligible = sum(item.eligibility_status == RecipientEligibility.ELIGIBLE for item in recipients)
    return CampaignDetail(
        id=campaign.id,
        workspace_id=campaign.workspace_id,
        name=campaign.name,
        channel_id=campaign.channel_id,
        template_id=campaign.template_id,
        status=campaign.status,
        selected_count=len(recipients),
        eligible_count=eligible,
        excluded_count=len(recipients) - eligible,
        created_at=campaign.created_at,
        dispatched_at=campaign.dispatched_at,
        cancelled_at=campaign.cancelled_at,
        recipients=recipients,
    )


def list_campaigns(ctx: WorkspaceContext, db: Session) -> list[CampaignResponse]:
    campaigns = CampaignRepository.list_by_workspace(db, ctx.workspace.id)
    return [_detail(db, campaign) for campaign in campaigns]


def get_campaign(ctx: WorkspaceContext, db: Session, campaign_id: uuid.UUID) -> CampaignDetail:
    return _detail(db, _require_campaign(db, ctx.workspace.id, campaign_id))


def create_campaign(ctx: WorkspaceContext, db: Session, payload: CampaignCreate) -> CampaignDetail:
    if ctx.role not in WRITE_ROLES:
        raise forbidden("Permissão insuficiente para criar campanhas.")
    ids = payload.contact_ids
    if len(ids) != len(set(ids)):
        raise conflict("A lista de contatos não pode conter IDs repetidos.")
    if len(ids) > settings.max_campaign_recipients:
        raise conflict(
            f"O limite configurado é {settings.max_campaign_recipients} contatos por campanha."
        )
    channel = CampaignRepository.get_channel(db, ctx.workspace.id, payload.channel_id)
    if channel is None:
        raise not_found("Canal")
    template = CampaignRepository.get_template(db, ctx.workspace.id, payload.template_id)
    if template is None:
        raise not_found("Template")
    if template.status != TemplateStatus.ACTIVE:
        raise conflict("A campanha exige um template ativo.")
    contacts = CampaignRepository.contacts_by_ids(db, ctx.workspace.id, ids)
    if len(contacts) != len(ids):
        raise not_found("Contato")
    campaign = Campaign(
        workspace_id=ctx.workspace.id,
        channel_id=channel.id,
        template_id=template.id,
        created_by=ctx.user.id,
        name=payload.name,
    )
    db.add(campaign)
    db.flush()
    for contact in contacts:
        eligible = contact.is_active and has_valid_consent(
            db,
            workspace_id=ctx.workspace.id,
            contact_id=contact.id,
            channel_type="SANDBOX",
            purpose=template.purpose,
        )
        db.add(
            CampaignRecipient(
                workspace_id=ctx.workspace.id,
                campaign_id=campaign.id,
                contact_id=contact.id,
                eligibility_status=(
                    RecipientEligibility.ELIGIBLE
                    if eligible
                    else RecipientEligibility.EXCLUDED_NO_CONSENT
                    if contact.is_active
                    else RecipientEligibility.EXCLUDED_INACTIVE
                ),
            )
        )
    audit_repo.record(
        db,
        workspace_id=ctx.workspace.id,
        actor_user_id=ctx.user.id,
        action="campaign.created",
        resource_type="campaign",
        resource_id=str(campaign.id),
        metadata={"selected_count": len(ids)},
    )
    db.commit()
    db.refresh(campaign)
    return _detail(db, campaign)


def update_campaign(
    ctx: WorkspaceContext, db: Session, campaign_id: uuid.UUID, payload: CampaignUpdate
) -> CampaignDetail:
    if ctx.role not in WRITE_ROLES:
        raise forbidden("Permissão insuficiente para editar campanhas.")
    campaign = _require_campaign(db, ctx.workspace.id, campaign_id)
    if campaign.status != CampaignStatus.DRAFT:
        raise conflict("Somente campanhas em rascunho podem ser editadas.")
    campaign.name = payload.name
    audit_repo.record(
        db,
        workspace_id=ctx.workspace.id,
        actor_user_id=ctx.user.id,
        action="campaign.updated",
        resource_type="campaign",
        resource_id=str(campaign.id),
    )
    db.commit()
    db.refresh(campaign)
    return _detail(db, campaign)


def dispatch_campaign(ctx: WorkspaceContext, db: Session, campaign_id: uuid.UUID) -> CampaignDetail:
    if ctx.role not in WRITE_ROLES:
        raise forbidden("Permissão insuficiente para despachar campanhas.")
    campaign = _require_campaign(db, ctx.workspace.id, campaign_id)
    if campaign.status == CampaignStatus.QUEUED:
        return _detail(db, campaign)
    if campaign.status != CampaignStatus.DRAFT:
        raise conflict("Somente campanhas em rascunho podem ser despachadas.")
    channel = CampaignRepository.get_channel(db, ctx.workspace.id, campaign.channel_id)
    template = CampaignRepository.get_template(db, ctx.workspace.id, campaign.template_id)
    if channel is None:
        raise not_found("Canal")
    if template is None:
        raise not_found("Template")
    if not channel.is_active or channel.status != ChannelStatus.CONNECTED:
        raise conflict("O canal sandbox precisa estar ativo e conectado para o despacho.")
    if template.status != TemplateStatus.ACTIVE:
        raise conflict("O template precisa continuar ativo para o despacho.")
    recipients = CampaignRepository.recipients(db, ctx.workspace.id, campaign.id)
    contacts = {
        contact.id: contact
        for contact in CampaignRepository.contacts_by_ids(
            db, ctx.workspace.id, [recipient.contact_id for recipient in recipients]
        )
    }
    eligible: list[tuple[CampaignRecipient, Contact]] = []
    for recipient in recipients:
        contact = contacts.get(recipient.contact_id)
        valid = bool(
            contact
            and contact.is_active
            and has_valid_consent(
                db,
                workspace_id=ctx.workspace.id,
                contact_id=recipient.contact_id,
                channel_type="SANDBOX",
                purpose=template.purpose,
            )
        )
        recipient.eligibility_status = (
            RecipientEligibility.ELIGIBLE
            if valid
            else RecipientEligibility.EXCLUDED_NO_CONSENT
            if contact and contact.is_active
            else RecipientEligibility.EXCLUDED_INACTIVE
        )
        if valid and contact:
            eligible.append((recipient, contact))
    if not eligible:
        db.commit()
        raise conflict("Nenhum destinatário possui consentimento válido para este despacho.")
    message_ids: list[str] = []
    for recipient, contact in eligible:
        name_parts = contact.display_name.strip().split(maxsplit=1)
        values = {
            "first_name": name_parts[0] if name_parts else contact.contact_reference,
            "reference_code": contact.contact_reference,
        }

        def render_variable(match: re.Match[str], mapping: dict[str, str] = values) -> str:
            return mapping[match.group(1)]

        rendered = VARIABLE_PATTERN.sub(render_variable, template.body)
        message = Message(
            workspace_id=ctx.workspace.id,
            campaign_id=campaign.id,
            recipient_id=recipient.id,
            template_version=template.version,
            idempotency_key=f"campaign:{campaign.id}:recipient:{recipient.id}:v{template.version}",
            rendered_content=rendered,
            status=MessageStatus.PENDING,
        )
        db.add(message)
        db.flush()
        message_ids.append(str(message.id))
    correlation_id = uuid.uuid4()
    campaign.status = CampaignStatus.QUEUED
    campaign.dispatched_at = datetime.now(UTC)
    db.add(
        OutboxEvent(
            workspace_id=ctx.workspace.id,
            aggregate_type="campaign",
            aggregate_id=campaign.id,
            event_type="campaign.dispatch_requested.v1",
            correlation_id=correlation_id,
            payload={
                "campaign_id": str(campaign.id),
                "workspace_id": str(ctx.workspace.id),
                "message_ids": message_ids,
            },
            status=OutboxStatus.PENDING,
        )
    )
    audit_repo.record(
        db,
        workspace_id=ctx.workspace.id,
        actor_user_id=ctx.user.id,
        action="campaign.dispatch_requested",
        resource_type="campaign",
        resource_id=str(campaign.id),
        metadata={"message_count": len(message_ids), "correlation_id": str(correlation_id)},
    )
    db.commit()
    db.refresh(campaign)
    return _detail(db, campaign)


def cancel_campaign(ctx: WorkspaceContext, db: Session, campaign_id: uuid.UUID) -> CampaignDetail:
    if ctx.role not in WRITE_ROLES:
        raise forbidden("Permissão insuficiente para cancelar campanhas.")
    campaign = _require_campaign(db, ctx.workspace.id, campaign_id)
    if campaign.status not in (CampaignStatus.DRAFT, CampaignStatus.QUEUED):
        raise conflict("Esta campanha não pode mais ser cancelada.")
    campaign.status = CampaignStatus.CANCELLED
    campaign.cancelled_at = datetime.now(UTC)
    for event in CampaignRepository.pending_outbox(db, ctx.workspace.id, campaign.id):
        event.status = OutboxStatus.CANCELLED
    for message in CampaignRepository.pending_messages(db, ctx.workspace.id, campaign.id):
        message.status = MessageStatus.CANCELLED
    audit_repo.record(
        db,
        workspace_id=ctx.workspace.id,
        actor_user_id=ctx.user.id,
        action="campaign.cancelled",
        resource_type="campaign",
        resource_id=str(campaign.id),
    )
    db.commit()
    db.refresh(campaign)
    return _detail(db, campaign)
