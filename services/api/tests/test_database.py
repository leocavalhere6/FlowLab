"""Teste de integração: migrações e acesso da API ao PostgreSQL."""

import uuid

import pytest
from alembic.script import ScriptDirectory
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User
from tests.conftest import _alembic_config


def test_migration_applied_and_database_accessible(db_session: Session) -> None:
    version = db_session.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    head = ScriptDirectory.from_config(_alembic_config()).get_current_head()
    assert version == head

    db_session.execute(text("SELECT 1"))


def test_users_table_persists_and_enforces_unique_email(db_session: Session) -> None:
    email = f"dev-{uuid.uuid4().hex[:8]}@example.com"
    user = User(
        email=email,
        password_hash="$argon2id$v=19$m=65536,t=3,p=4$fictitious_hash",
        display_name="Usuário Fictício",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    assert user.id is not None
    assert user.created_at is not None
    assert user.created_at.tzinfo is not None

    loaded = db_session.get(User, user.id)
    assert loaded is not None
    assert loaded.email == email
    assert loaded.password_hash != email

    duplicate = User(
        email=email,
        password_hash="$argon2id$v=19$m=65536,t=3,p=4$fictitious_hash",
        display_name="Duplicado",
    )
    db_session.add(duplicate)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
