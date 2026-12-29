"""Consultas persistentes de campanhas limitadas ao workspace corrente."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.campaigns.models import Campaign, CampaignRecipient, Message
from app.channels.models import Channel
from app.contacts.models import Contact
from app.events.models import OutboxEvent
from app.templates.models import Template


class CampaignRepository:
    @staticmethod
    def list_by_workspace(db: Session, workspace_id: uuid.UUID) -> list[Campaign]:
        return list(
            db.execute(
                select(Campaign)
                .where(Campaign.workspace_id == workspace_id)
                .order_by(Campaign.created_at.desc())
            )
            .scalars()
            .all()
        )

    @staticmethod
    def get_by_id(db: Session, workspace_id: uuid.UUID, campaign_id: uuid.UUID) -> Campaign | None:
        return db.execute(
            select(Campaign).where(
                Campaign.id == campaign_id,
                Campaign.workspace_id == workspace_id,
            )
        ).scalar_one_or_none()

    @staticmethod
    def recipients_with_contacts_and_messages(
        db: Session, workspace_id: uuid.UUID, campaign_id: uuid.UUID
    ) -> list[tuple[CampaignRecipient, Contact, Message | None]]:
        return list(
            db.execute(
                select(CampaignRecipient, Contact, Message)
                .join(Contact, Contact.id == CampaignRecipient.contact_id)
                .outerjoin(Message, Message.recipient_id == CampaignRecipient.id)
                .where(
                    CampaignRecipient.campaign_id == campaign_id,
                    CampaignRecipient.workspace_id == workspace_id,
                )
                .order_by(Contact.display_name, Contact.id)
            ).all()
        )

    @staticmethod
    def recipients(
        db: Session, workspace_id: uuid.UUID, campaign_id: uuid.UUID
    ) -> list[CampaignRecipient]:
        return list(
            db.execute(
                select(CampaignRecipient)
                .where(
                    CampaignRecipient.campaign_id == campaign_id,
                    CampaignRecipient.workspace_id == workspace_id,
                )
                .order_by(CampaignRecipient.id)
            )
            .scalars()
            .all()
        )

    @staticmethod
    def contacts_by_ids(
        db: Session, workspace_id: uuid.UUID, contact_ids: list[uuid.UUID]
    ) -> list[Contact]:
        if not contact_ids:
            return []
        return list(
            db.execute(
                select(Contact).where(
                    Contact.workspace_id == workspace_id,
                    Contact.id.in_(contact_ids),
                )
            )
            .scalars()
            .all()
        )

    @staticmethod
    def get_channel(db: Session, workspace_id: uuid.UUID, channel_id: uuid.UUID) -> Channel | None:
        return db.execute(
            select(Channel).where(Channel.id == channel_id, Channel.workspace_id == workspace_id)
        ).scalar_one_or_none()

    @staticmethod
    def get_template(
        db: Session, workspace_id: uuid.UUID, template_id: uuid.UUID
    ) -> Template | None:
        return db.execute(
            select(Template).where(
                Template.id == template_id,
                Template.workspace_id == workspace_id,
            )
        ).scalar_one_or_none()

    @staticmethod
    def pending_outbox(
        db: Session, workspace_id: uuid.UUID, campaign_id: uuid.UUID
    ) -> list[OutboxEvent]:
        return list(
            db.execute(
                select(OutboxEvent).where(
                    OutboxEvent.aggregate_id == campaign_id,
                    OutboxEvent.workspace_id == workspace_id,
                    OutboxEvent.status == "PENDING",
                )
            )
            .scalars()
            .all()
        )

    @staticmethod
    def pending_messages(
        db: Session, workspace_id: uuid.UUID, campaign_id: uuid.UUID
    ) -> list[Message]:
        return list(
            db.execute(
                select(Message).where(
                    Message.campaign_id == campaign_id,
                    Message.workspace_id == workspace_id,
                    Message.status == "PENDING",
                )
            )
            .scalars()
            .all()
        )
