"""Regras e renderização segura de templates."""

import re
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.audit import repository as audit_repo
from app.auth.dependencies import WorkspaceContext
from app.shared.enums import Role, TemplateStatus
from app.shared.errors import conflict, forbidden, not_found
from app.templates.models import Template
from app.templates.repository import TemplateRepository
from app.templates.schemas import (
    TemplateCreate,
    TemplatePreviewResponse,
    TemplateResponse,
    TemplateUpdate,
)

SUPPORTED_VARIABLES = frozenset({"first_name", "reference_code"})
VARIABLE_PATTERN = re.compile(r"{{\s*([A-Za-z_][A-Za-z0-9_]*)\s*}}")
WRITE_ROLES = (Role.OWNER, Role.ADMIN, Role.OPERATOR, Role.GUEST)


def _response(template: Template) -> TemplateResponse:
    return TemplateResponse.model_validate(template, from_attributes=True)


def _require_template(db: Session, workspace_id: uuid.UUID, template_id: uuid.UUID) -> Template:
    template = TemplateRepository.get_by_id(db, workspace_id, template_id)
    if template is None:
        raise not_found("Template")
    return template


def _validate_content(body: str, allowed: list[str]) -> list[str]:
    used = sorted(set(VARIABLE_PATTERN.findall(body)))
    if set(used) - SUPPORTED_VARIABLES:
        raise conflict("O template contém variáveis não suportadas.")
    if set(used) - set(allowed):
        raise conflict("Declare todas as variáveis utilizadas em allowed_variables.")
    if set(allowed) - SUPPORTED_VARIABLES:
        raise conflict("allowed_variables contém variáveis não suportadas.")
    return used


def list_templates(ctx: WorkspaceContext, db: Session) -> list[TemplateResponse]:
    rows = TemplateRepository.list_by_workspace(db, ctx.workspace.id)
    return [_response(item) for item in rows]


def get_template(ctx: WorkspaceContext, db: Session, template_id: uuid.UUID) -> TemplateResponse:
    return _response(_require_template(db, ctx.workspace.id, template_id))


def create_template(
    ctx: WorkspaceContext, db: Session, payload: TemplateCreate
) -> TemplateResponse:
    if ctx.role not in WRITE_ROLES:
        raise forbidden("Permissão insuficiente para criar templates.")
    _validate_content(payload.body, payload.allowed_variables)
    template = Template(
        workspace_id=ctx.workspace.id,
        created_by=ctx.user.id,
        name=payload.name,
        purpose=payload.purpose,
        body=payload.body,
        allowed_variables=payload.allowed_variables,
    )
    db.add(template)
    db.flush()
    audit_repo.record(
        db,
        workspace_id=ctx.workspace.id,
        actor_user_id=ctx.user.id,
        action="template.created",
        resource_type="template",
        resource_id=str(template.id),
    )
    db.commit()
    db.refresh(template)
    return _response(template)


def update_template(
    ctx: WorkspaceContext, db: Session, template_id: uuid.UUID, payload: TemplateUpdate
) -> TemplateResponse:
    if ctx.role not in WRITE_ROLES:
        raise forbidden("Permissão insuficiente para editar templates.")
    template = _require_template(db, ctx.workspace.id, template_id)
    changes = payload.model_dump(exclude_unset=True)
    target_status = changes.pop("status", None)
    if template.status == TemplateStatus.ARCHIVED:
        raise conflict("Templates arquivados são imutáveis.")
    if target_status is not None:
        if ctx.role not in (Role.OWNER, Role.ADMIN):
            raise forbidden("Somente OWNER ou ADMIN podem ativar ou arquivar templates.")
        if target_status == TemplateStatus.DRAFT or target_status == template.status:
            raise conflict("Transição de estado de template inválida.")
        if target_status == TemplateStatus.ACTIVE:
            _validate_content(
                changes.get("body", template.body),
                changes.get("allowed_variables", template.allowed_variables),
            )
    next_body = changes.get("body", template.body)
    next_allowed = changes.get("allowed_variables", template.allowed_variables)
    _validate_content(next_body, next_allowed)
    content_changed = any(
        key in changes and changes[key] != getattr(template, key)
        for key in ("name", "purpose", "body", "allowed_variables")
    )
    for key, value in changes.items():
        setattr(template, key, value)
    if content_changed:
        template.version += 1
    if target_status is not None:
        template.status = target_status
    audit_repo.record(
        db,
        workspace_id=ctx.workspace.id,
        actor_user_id=ctx.user.id,
        action="template.updated",
        resource_type="template",
        resource_id=str(template.id),
        metadata={"content_changed": content_changed, "status": template.status.value},
    )
    db.commit()
    db.refresh(template)
    return _response(template)


def preview_template(
    ctx: WorkspaceContext, db: Session, template_id: uuid.UUID, values: dict[str, Any]
) -> TemplatePreviewResponse:
    template = _require_template(db, ctx.workspace.id, template_id)
    used = _validate_content(template.body, template.allowed_variables)
    if set(values) != set(used):
        raise conflict("Informe somente os valores das variáveis utilizadas no template.")
    if any(not isinstance(value, (str, int, float, bool)) for value in values.values()):
        raise conflict("Os valores de preview devem ser escalares.")
    rendered = VARIABLE_PATTERN.sub(lambda match: str(values[match.group(1)]), template.body)
    return TemplatePreviewResponse(rendered_body=rendered, used_variables=used)
