"""Persistência de mensagens e tentativas para o Processing Service."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.campaigns.models import Campaign, CampaignRecipient, Message, MessageAttempt
from app.channels.models import Channel
from app.contacts.models import Contact
from app.templates.models import Template


class ProcessingRepository:
    @staticmethod
    def lock_message(
        db: Session,
        *,
        workspace_id: uuid.UUID,
        campaign_id: uuid.UUID,
        message_id: uuid.UUID,
    ) -> Message | None:
        return db.execute(
            select(Message)
            .where(
                Message.id == message_id,
                Message.workspace_id == workspace_id,
                Message.campaign_id == campaign_id,
            )
            .with_for_update()
        ).scalar_one_or_none()

    @staticmethod
    def get_context(
        db: Session,
        *,
        workspace_id: uuid.UUID,
        campaign_id: uuid.UUID,
        recipient_id: uuid.UUID,
    ) -> tuple[Campaign, Channel, Template, CampaignRecipient, Contact] | None:
        row = db.execute(
            select(Campaign, Channel, Template, CampaignRecipient, Contact)
            .join(Channel, Channel.id == Campaign.channel_id)
            .join(Template, Template.id == Campaign.template_id)
            .join(CampaignRecipient, CampaignRecipient.campaign_id == Campaign.id)
            .join(Contact, Contact.id == CampaignRecipient.contact_id)
            .where(
                Campaign.id == campaign_id,
                Campaign.workspace_id == workspace_id,
                Channel.workspace_id == workspace_id,
                Template.workspace_id == workspace_id,
                CampaignRecipient.workspace_id == workspace_id,
                CampaignRecipient.id == recipient_id,
                Contact.workspace_id == workspace_id,
            )
        ).one_or_none()
        return row

    @staticmethod
    def get_attempt(
        db: Session, message_id: uuid.UUID, attempt_number: int
    ) -> MessageAttempt | None:
        return db.execute(
            select(MessageAttempt).where(
                MessageAttempt.message_id == message_id,
                MessageAttempt.attempt_number == attempt_number,
            )
        ).scalar_one_or_none()
