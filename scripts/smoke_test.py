#!/usr/bin/env python3
"""Smoke test the local guest-to-sandbox-provider flow using fictional records."""

import json
import os
import time
import urllib.error
import urllib.request
import uuid
from http.cookiejar import CookieJar
from typing import Any

BASE_URL = os.environ.get("SMOKE_WEB_URL", "http://127.0.0.1:3000")
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))


def request(path: str, *, method: str = "GET", body: dict[str, Any] | None = None) -> tuple[int, Any]:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        response = opener.open(req, timeout=10)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        raw = response.read()
        return response.status, json.loads(raw) if raw else None


def expect(status: int, expected: int, body: Any, operation: str) -> Any:
    if status != expected:
        raise RuntimeError(f"{operation} returned HTTP {status}, expected {expected}: {body}")
    return body


def main() -> None:
    status, guest = request("/api/session/guest", method="POST")
    expect(status, 200, guest, "guest session")
    if guest["workspace"]["role"] != "GUEST":
        raise RuntimeError("guest session did not use the GUEST workspace role")
    session_status, session_view = request("/api/session")
    expect(session_status, 200, session_view, "read guest session")

    denied, _ = request(
        "/api/session/workspace",
        method="POST",
        body={"workspaceId": str(uuid.uuid4())},
    )
    if denied != 403:
        raise RuntimeError(f"guest workspace isolation returned HTTP {denied}, expected 403")

    _, channels = request("/api/backend/channels")
    channel = next((item for item in channels if item["is_active"] and item["status"] == "CONNECTED"), None)
    if channel is None:
        raise RuntimeError("demo workspace has no connected sandbox channel")

    _, templates = request("/api/backend/templates")
    template = next((item for item in templates if item["status"] == "ACTIVE"), None)
    if template is None:
        raise RuntimeError("demo workspace has no active template")

    reference = f"smoke-{uuid.uuid4()}"
    status, contact = request(
        "/api/backend/contacts",
        method="POST",
        body={
            "display_name": "Smoke Test Fictitious",
            "contact_reference": reference,
            "tags": ["smoke-test"],
            "metadata": {"source": "local-smoke"},
        },
    )
    expect(status, 201, contact, "create fictional contact")
    status, consent = request(
        f"/api/backend/contacts/{contact['id']}/consents",
        method="POST",
        body={
            "channel_type": "SANDBOX",
            "purpose": template["purpose"],
            "source": "local-smoke-test",
            "evidence_reference": reference,
        },
    )
    expect(status, 201, consent, "record fictional consent")

    status, campaign = request(
        "/api/backend/campaigns",
        method="POST",
        body={
            "name": f"Smoke {reference}",
            "channel_id": channel["id"],
            "template_id": template["id"],
            "contact_ids": [contact["id"]],
        },
    )
    expect(status, 201, campaign, "create sandbox campaign")
    status, dispatched = request(f"/api/backend/campaigns/{campaign['id']}/dispatch", method="POST")
    expect(status, 200, dispatched, "dispatch sandbox campaign")

    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        status, detail = request(f"/api/backend/campaigns/{campaign['id']}")
        expect(status, 200, detail, "read campaign result")
        if detail["status"] in {"COMPLETED", "PARTIALLY_COMPLETED", "FAILED"}:
            recipient = detail["recipients"][0]
            if detail["status"] != "COMPLETED" or recipient["message_status"] != "ACCEPTED":
                raise RuntimeError(f"sandbox job reached an unexpected result: {detail['status']}/{recipient['message_status']}")
            print("smoke passed: guest session → campaign → BullMQ → Python → Go sandbox")
            return
        time.sleep(1)
    raise RuntimeError("campaign did not reach a terminal state within 45 seconds")


if __name__ == "__main__":
    main()
