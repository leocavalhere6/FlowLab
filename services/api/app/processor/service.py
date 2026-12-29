"""Processa jobs de mensagem sem acoplar o domínio ao futuro provider Go."""

import uuid
from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.campaigns.models import MessageAttempt
from app.contacts.service import has_valid_consent
from app.processor.repository import ProcessingRepository
from app.processor.schemas import ProcessMessageRequest, ProcessMessageResponse
from app.shared.enums import (
    CampaignStatus,
    ChannelStatus,
    MessageStatus,
    RecipientEligibility,
)


def _response(
    message_id: uuid.UUID,
    status: str,
    attempt_number: int,
    *,
    replay: bool,
) -> ProcessMessageResponse:
    return ProcessMessageResponse(
        message_id=message_id,
        status=status,
        attempt_number=attempt_number,
        idempotent_replay=replay,
        provider_stage="PENDING_PHASE_6",
    )


def process_message(db: Session, payload: ProcessMessageRequest) -> ProcessMessageResponse:
    message = ProcessingRepository.lock_message(
        db,
        workspace_id=payload.workspace_id,
        campaign_id=payload.campaign_id,
        message_id=payload.message_id,
    )
    if message is None:
        raise HTTPException(status_code=404, detail="Mensagem não encontrada.")

    existing_attempt = ProcessingRepository.get_attempt(db, message.id, payload.attempt_number)
    if existing_attempt is not None:
        return _response(
            message.id,
            str(message.status),
            payload.attempt_number,
            replay=True,
        )
    if message.status not in (MessageStatus.PENDING, MessageStatus.QUEUED):
        return _response(message.id, str(message.status), payload.attempt_number, replay=True)

    context = ProcessingRepository.get_context(
        db,
        workspace_id=payload.workspace_id,
        campaign_id=payload.campaign_id,
        recipient_id=message.recipient_id,
    )
    if context is None:
        raise HTTPException(status_code=404, detail="Contexto da mensagem não encontrado.")
    campaign, channel, template, recipient, contact = context
    attempt_status = "PROCESSING"

    if campaign.status == CampaignStatus.CANCELLED:
        message.status = MessageStatus.CANCELLED
        attempt_status = "CANCELLED"
    elif not channel.is_active or channel.status != ChannelStatus.CONNECTED:
        message.status = MessageStatus.SKIPPED_CHANNEL_UNAVAILABLE
        attempt_status = "SKIPPED_CHANNEL_UNAVAILABLE"
    elif not has_valid_consent(
        db,
        workspace_id=payload.workspace_id,
        contact_id=contact.id,
        channel_type="SANDBOX",
        purpose=template.purpose,
    ):
        message.status = MessageStatus.SKIPPED_NO_CONSENT
        recipient.eligibility_status = RecipientEligibility.EXCLUDED_NO_CONSENT
        attempt_status = "SKIPPED_NO_CONSENT"
    else:
        message.status = MessageStatus.PROCESSING
        if campaign.status == CampaignStatus.QUEUED:
            campaign.status = CampaignStatus.PROCESSING

    db.add(
        MessageAttempt(
            workspace_id=payload.workspace_id,
            message_id=message.id,
            attempt_number=payload.attempt_number,
            status=attempt_status,
            completed_at=datetime.now(UTC),
        )
    )
    db.commit()
    return _response(
        message.id,
        str(message.status),
        payload.attempt_number,
        replay=False,
    )
