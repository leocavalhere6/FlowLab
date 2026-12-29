"""Consultas persistentes de templates com escopo explícito de workspace."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.templates.models import Template


class TemplateRepository:
    @staticmethod
    def list_by_workspace(db: Session, workspace_id: uuid.UUID) -> list[Template]:
        return list(
            db.execute(
                select(Template)
                .where(Template.workspace_id == workspace_id)
                .order_by(Template.created_at.desc())
            )
            .scalars()
            .all()
        )

    @staticmethod
    def get_by_id(db: Session, workspace_id: uuid.UUID, template_id: uuid.UUID) -> Template | None:
        return db.execute(
            select(Template).where(
                Template.id == template_id,
                Template.workspace_id == workspace_id,
            )
        ).scalar_one_or_none()
