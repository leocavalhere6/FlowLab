"""HTTP client for the versioned sandbox provider contract."""

import uuid

import httpx

from app.config import settings
from app.processor.schemas import ProviderSendResponse


class RetryableProviderError(Exception):
    """A temporary provider error that BullMQ may retry."""

    def __init__(self, code: str = "PROVIDER_TEMPORARY_FAILURE") -> None:
        self.code = code
        super().__init__(code)


class PermanentProviderError(Exception):
    """A provider rejection that must not be retried."""

    def __init__(self, code: str = "PROVIDER_PERMANENT_FAILURE") -> None:
        self.code = code
        super().__init__(code)


def send_message(
    *,
    workspace_id: uuid.UUID,
    campaign_id: uuid.UUID,
    message_id: uuid.UUID,
    channel_id: uuid.UUID,
    recipient_reference: str,
    content: str,
    idempotency_key: str,
    attempt_number: int,
    correlation_id: uuid.UUID,
) -> ProviderSendResponse:
    payload = {
        "workspace_id": str(workspace_id),
        "campaign_id": str(campaign_id),
        "message_id": str(message_id),
        "channel_id": str(channel_id),
        "recipient_reference": recipient_reference,
        "content": content,
        "idempotency_key": idempotency_key,
        "attempt_number": attempt_number,
    }
    try:
        response = httpx.post(
            f"{settings.provider_adapter_url}/internal/v1/messages/send",
            json=payload,
            headers={
                "Authorization": f"Bearer {settings.internal_service_token.get_secret_value()}",
                "X-Correlation-ID": str(correlation_id),
            },
            timeout=settings.provider_timeout_seconds,
        )
    except httpx.HTTPError as error:
        raise RetryableProviderError() from error

    if response.status_code in (408, 429) or response.status_code >= 500:
        try:
            body = response.json()
            code = body.get("code") if isinstance(body, dict) else None
        except ValueError:
            code = None
        raise RetryableProviderError(
            code if isinstance(code, str) else "PROVIDER_TEMPORARY_FAILURE"
        )
    if response.status_code != 202:
        try:
            body = response.json()
            code = body.get("code") if isinstance(body, dict) else None
        except ValueError:
            code = None
        raise PermanentProviderError(code if isinstance(code, str) else "PROVIDER_REJECTED")
    try:
        result = ProviderSendResponse.model_validate(response.json())
    except (ValueError, TypeError) as error:
        raise PermanentProviderError("PROVIDER_INVALID_RESPONSE") from error
    if result.message_id != message_id or result.attempt_number != attempt_number:
        raise PermanentProviderError("PROVIDER_RESPONSE_MISMATCH")
    return result
