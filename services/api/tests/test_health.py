"""Testes dos endpoints de health check."""

from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.main import app


def test_live_returns_ok_and_request_id(client: TestClient) -> None:
    response = client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "api"}
    assert response.headers.get("X-Request-ID")


def test_live_propagates_request_id(client: TestClient) -> None:
    response = client.get("/api/v1/health/live", headers={"X-Request-ID": "correlation-123"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "correlation-123"


def test_ready_checks_database(client: TestClient) -> None:
    response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "ok"}


def test_ready_returns_503_when_database_unavailable(client: TestClient) -> None:
    broken_engine = create_engine(
        "postgresql+psycopg://flowlab:flowlab_dev_only@localhost:1/flowlab",
        connect_args={"connect_timeout": 1},
    )

    def broken_get_db() -> Generator[Session, None, None]:
        with Session(broken_engine) as session:
            yield session

    previous_override = app.dependency_overrides[get_db]
    app.dependency_overrides[get_db] = broken_get_db
    try:
        response = client.get("/api/v1/health/ready")
    finally:
        app.dependency_overrides[get_db] = previous_override
        broken_engine.dispose()

    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database": "error"}
