"""Process messages with workspace isolation, fresh consent checks, and idempotent retries."""

import logging
import uuid
from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.campaigns.models import Campaign, Message, MessageAttempt
from app.contacts.service import has_valid_consent
from app.processor import provider_client
from app.processor.repository import ProcessingRepository
from app.processor.schemas import (
    ProcessMessageRequest,
    ProcessMessageResponse,
    RetryExhaustedRequest,
)
from app.shared.enums import (
    CampaignStatus,
    ChannelStatus,
    MessageStatus,
    RecipientEligibility,
)

TERMINAL_MESSAGE_STATUSES = {
    MessageStatus.ACCEPTED,
    MessageStatus.DELIVERED,
    MessageStatus.FAILED,
    MessageStatus.CANCELLED,
    MessageStatus.SKIPPED_NO_CONSENT,
    MessageStatus.SKIPPED_CHANNEL_UNAVAILABLE,
}
logger = logging.getLogger("flowlab.processor")


def _log_attempt(
    payload: ProcessMessageRequest, status: str, error_code: str | None = None
) -> None:
    logger.info(
        "message_attempt_completed",
        extra={
            "service": "processor",
            "workspace_id": str(payload.workspace_id),
            "campaign_id": str(payload.campaign_id),
            "message_id": str(payload.message_id),
            "correlation_id": str(payload.correlation_id),
            "attempt_number": payload.attempt_number,
            "status": status,
            "error_code": error_code,
        },
    )


def _response(
    message_id: uuid.UUID,
    status: str,
    attempt_number: int,
    *,
    replay: bool,
    provider_reference: str | None = None,
    error_code: str | None = None,
) -> ProcessMessageResponse:
    return ProcessMessageResponse(
        message_id=message_id,
        status=status,
        attempt_number=attempt_number,
        idempotent_replay=replay,
        provider_stage="SANDBOX_PROVIDER",
        provider_reference=provider_reference,
        error_code=error_code,
    )


def _refresh_campaign_status(db: Session, campaign: Campaign) -> None:
    if campaign.status == CampaignStatus.CANCELLED:
        return
    db.flush()
    statuses = db.execute(
        select(Message.status).where(Message.campaign_id == campaign.id)
    ).scalars()
    current = [MessageStatus(status) for status in statuses]
    if not current or not all(status in TERMINAL_MESSAGE_STATUSES for status in current):
        campaign.status = CampaignStatus.PROCESSING
        return
    successful = sum(
        status in (MessageStatus.ACCEPTED, MessageStatus.DELIVERED) for status in current
    )
    skipped = any(
        status in (MessageStatus.SKIPPED_NO_CONSENT, MessageStatus.SKIPPED_CHANNEL_UNAVAILABLE)
        for status in current
    )
    if successful == len(current):
        campaign.status = CampaignStatus.COMPLETED
    elif successful:
        campaign.status = CampaignStatus.PARTIALLY_COMPLETED
    elif skipped:
        campaign.status = CampaignStatus.PARTIALLY_COMPLETED
    else:
        campaign.status = CampaignStatus.FAILED


def _record_skipped(
    db: Session,
    *,
    workspace_id: uuid.UUID,
    message: Message,
    attempt_number: int,
    attempt_status: str,
) -> None:
    db.add(
        MessageAttempt(
            workspace_id=workspace_id,
            message_id=message.id,
            attempt_number=attempt_number,
            status=attempt_status,
            completed_at=datetime.now(UTC),
        )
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
        if existing_attempt.status == "RETRYABLE_FAILURE":
            raise HTTPException(
                status_code=503, detail=existing_attempt.error_code or "PROVIDER_TEMPORARY_FAILURE"
            )
        return _response(
            message.id,
            str(message.status),
            payload.attempt_number,
            replay=True,
            provider_reference=existing_attempt.provider_reference,
            error_code=existing_attempt.error_code,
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
        campaign.status = CampaignStatus.PROCESSING
        try:
            provider_result = provider_client.send_message(
                workspace_id=payload.workspace_id,
                campaign_id=payload.campaign_id,
                message_id=message.id,
                channel_id=channel.id,
                recipient_reference=contact.contact_reference,
                content=message.rendered_content,
                idempotency_key=message.idempotency_key,
                attempt_number=payload.attempt_number,
                correlation_id=payload.correlation_id,
            )
        except provider_client.RetryableProviderError as error:
            message.status = MessageStatus.QUEUED
            db.add(
                MessageAttempt(
                    workspace_id=payload.workspace_id,
                    message_id=message.id,
                    attempt_number=payload.attempt_number,
                    status="RETRYABLE_FAILURE",
                    error_code=error.code,
                    completed_at=datetime.now(UTC),
                )
            )
            db.commit()
            _log_attempt(payload, "RETRYABLE_FAILURE", error.code)
            raise HTTPException(status_code=503, detail=error.code) from error
        except provider_client.PermanentProviderError as error:
            message.status = MessageStatus.FAILED
            db.add(
                MessageAttempt(
                    workspace_id=payload.workspace_id,
                    message_id=message.id,
                    attempt_number=payload.attempt_number,
                    status="PERMANENT_FAILURE",
                    error_code=error.code,
                    completed_at=datetime.now(UTC),
                )
            )
            _refresh_campaign_status(db, campaign)
            db.commit()
            _log_attempt(payload, "PERMANENT_FAILURE", error.code)
            return _response(
                message.id,
                str(message.status),
                payload.attempt_number,
                replay=False,
                error_code=error.code,
            )

        message.status = MessageStatus.ACCEPTED
        db.add(
            MessageAttempt(
                workspace_id=payload.workspace_id,
                message_id=message.id,
                attempt_number=payload.attempt_number,
                status="ACCEPTED",
                provider_reference=provider_result.provider_reference,
                completed_at=datetime.now(UTC),
            )
        )
        _refresh_campaign_status(db, campaign)
        db.commit()
        _log_attempt(payload, "ACCEPTED")
        return _response(
            message.id,
            str(message.status),
            payload.attempt_number,
            replay=False,
            provider_reference=provider_result.provider_reference,
        )

    _record_skipped(
        db,
        workspace_id=payload.workspace_id,
        message=message,
        attempt_number=payload.attempt_number,
        attempt_status=attempt_status,
    )
    _refresh_campaign_status(db, campaign)
    db.commit()
    _log_attempt(payload, attempt_status)
    return _response(message.id, str(message.status), payload.attempt_number, replay=False)


def finalize_retry_exhausted(db: Session, payload: RetryExhaustedRequest) -> ProcessMessageResponse:
    message = ProcessingRepository.lock_message(
        db,
        workspace_id=payload.workspace_id,
        campaign_id=payload.campaign_id,
        message_id=payload.message_id,
    )
    if message is None:
        raise HTTPException(status_code=404, detail="Mensagem não encontrada.")
    attempt = ProcessingRepository.get_attempt(db, message.id, payload.attempt_number)
    if attempt is None:
        raise HTTPException(status_code=409, detail="A tentativa final não foi registrada.")
    if message.status in TERMINAL_MESSAGE_STATUSES:
        return _response(
            message.id,
            str(message.status),
            payload.attempt_number,
            replay=True,
            error_code=attempt.error_code,
        )

    context = ProcessingRepository.get_context(
        db,
        workspace_id=payload.workspace_id,
        campaign_id=payload.campaign_id,
        recipient_id=message.recipient_id,
    )
    if context is None:
        raise HTTPException(status_code=404, detail="Contexto da mensagem não encontrado.")
    campaign = context[0]
    message.status = MessageStatus.FAILED
    attempt.status = "PERMANENT_FAILURE"
    attempt.error_code = payload.error_code
    attempt.completed_at = datetime.now(UTC)
    _refresh_campaign_status(db, campaign)
    db.commit()
    return _response(
        message.id,
        str(message.status),
        payload.attempt_number,
        replay=False,
        error_code=payload.error_code,
    )
