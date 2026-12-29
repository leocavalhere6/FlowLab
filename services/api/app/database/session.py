"""Engine e dependência de sessão SQLAlchemy."""

from collections.abc import Generator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.database.base import Base

engine: Engine = create_engine(
    settings.sync_database_url,
    pool_pre_ping=True,
    connect_args={"connect_timeout": settings.db_connect_timeout_seconds},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """Fornece uma sessão por requisição e garante o fechamento."""
    with SessionLocal() as session:
        yield session


__all__ = ["Base", "SessionLocal", "engine", "get_db"]
