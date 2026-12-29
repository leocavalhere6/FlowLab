"""Fixtures de teste com PostgreSQL real e migrations Alembic."""

import os
from collections.abc import Generator
from pathlib import Path

# Configurado antes de importar app.config, que instancia Settings no import.
os.environ.setdefault(
    "DATABASE_URL",
    os.environ.get(
        "TEST_DATABASE_URL",
        "postgresql+psycopg://flowlab:flowlab_dev_only@localhost:5432/flowlab_test",
    ),
)

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import Engine, create_engine, text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.config import settings  # noqa: E402
from app.database.session import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402

API_ROOT = Path(__file__).resolve().parents[1]


def _alembic_config() -> Config:
    cfg = Config(str(API_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_ROOT / "migrations"))
    return cfg


@pytest.fixture(scope="session")
def migrated_db() -> Generator[Engine, None, None]:
    """Aplica upgrade até head antes dos testes e downgrade até base ao final."""
    cfg = _alembic_config()
    command.upgrade(cfg, "head")
    engine = create_engine(settings.sync_database_url, pool_pre_ping=True)
    try:
        yield engine
    finally:
        engine.dispose()
        command.downgrade(cfg, "base")


@pytest.fixture(autouse=True)
def clean_database(migrated_db: Engine) -> None:
    """Limpa os dados de negócio antes de cada teste, preservando o esquema/migrations.

    TRUNCATE CASCADE não dispara o trigger append-only de consent_events,
    que deve continuar ativo para bloquear UPDATE/DELETE na aplicação.
    """
    tables = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)
    with Session(migrated_db) as session:
        session.execute(text(f"TRUNCATE TABLE {tables} RESTART IDENTITY CASCADE"))
        session.commit()


@pytest.fixture
def db_session(migrated_db: Engine) -> Generator[Session, None, None]:
    with Session(migrated_db) as session:
        yield session


@pytest.fixture
def client(migrated_db: Engine) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        with Session(migrated_db) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
