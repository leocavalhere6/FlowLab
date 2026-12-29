"""The processor classifies provider responses before handing failures to BullMQ."""

import uuid
from collections.abc import Callable
from typing import Any

import httpx
import pytest

from app.processor import provider_client


def _send(monkeypatch: pytest.MonkeyPatch, post: Callable[..., httpx.Response]) -> None:
    monkeypatch.setattr(provider_client.httpx, "post", post)
    provider_client.send_message(
        workspace_id=uuid.uuid4(),
        campaign_id=uuid.uuid4(),
        message_id=uuid.uuid4(),
        channel_id=uuid.uuid4(),
        recipient_reference="fictional-contact-1",
        content="Fictitious message",
        idempotency_key="message-demo",
        attempt_number=1,
        correlation_id=uuid.uuid4(),
    )


def test_provider_client_returns_matching_acceptance(monkeypatch: pytest.MonkeyPatch) -> None:
    message_id = uuid.uuid4()
    seen: dict[str, Any] = {}

    def post(url: str, **kwargs: Any) -> httpx.Response:
        seen.update(url=url, kwargs=kwargs)
        return httpx.Response(
            202,
            json={
                "message_id": str(message_id),
                "status": "ACCEPTED",
                "provider_reference": "sandbox-message-1",
                "attempt_number": 1,
            },
        )

    monkeypatch.setattr(provider_client.httpx, "post", post)
    result = provider_client.send_message(
        workspace_id=uuid.uuid4(),
        campaign_id=uuid.uuid4(),
        message_id=message_id,
        channel_id=uuid.uuid4(),
        recipient_reference="fictional-contact-1",
        content="Fictitious message",
        idempotency_key="message-demo",
        attempt_number=1,
        correlation_id=uuid.uuid4(),
    )
    assert result.message_id == message_id
    assert seen["url"].endswith("/internal/v1/messages/send")
    assert seen["kwargs"]["json"]["idempotency_key"] == "message-demo"
    assert "Authorization" in seen["kwargs"]["headers"]


@pytest.mark.parametrize("status_code", [408, 429, 500, 503])
def test_provider_client_retries_transient_http_statuses(
    monkeypatch: pytest.MonkeyPatch, status_code: int
) -> None:
    with pytest.raises(provider_client.RetryableProviderError):
        _send(monkeypatch, lambda *_args, **_kwargs: httpx.Response(status_code))


@pytest.mark.parametrize("status_code", [400, 401, 404, 422])
def test_provider_client_stops_on_permanent_http_statuses(
    monkeypatch: pytest.MonkeyPatch, status_code: int
) -> None:
    with pytest.raises(provider_client.PermanentProviderError):
        _send(monkeypatch, lambda *_args, **_kwargs: httpx.Response(status_code))


def test_provider_client_retries_network_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*_args: Any, **_kwargs: Any) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    with pytest.raises(provider_client.RetryableProviderError):
        _send(monkeypatch, fail)


def test_provider_client_rejects_mismatched_success_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with pytest.raises(provider_client.PermanentProviderError, match="PROVIDER_RESPONSE_MISMATCH"):
        _send(
            monkeypatch,
            lambda *_args, **_kwargs: httpx.Response(
                202,
                json={
                    "message_id": str(uuid.uuid4()),
                    "status": "ACCEPTED",
                    "provider_reference": "sandbox-message-1",
                    "attempt_number": 1,
                },
            ),
        )
