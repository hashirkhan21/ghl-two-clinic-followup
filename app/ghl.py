"""Small GoHighLevel API v2 client: only the calls this setup needs.

Authenticated with a Private Integration token scoped to the clinic sub-account.
Endpoints follow GoHighLevel's public API v2 (services.leadconnectorhq.com).
"""
from __future__ import annotations

import time
from datetime import datetime
from typing import Any

import httpx

BASE_URL = "https://services.leadconnectorhq.com"
API_VERSION = "2021-07-28"
_RETRY = {429, 500, 502, 503, 504}


class GHLError(RuntimeError):
    def __init__(self, status: int, body: str):
        super().__init__(f"GoHighLevel returned {status}: {body[:300]}")
        self.status = status


class GHLClient:
    def __init__(self, token: str, location_id: str, *, transport: httpx.BaseTransport | None = None,
                 max_retries: int = 3, backoff_seconds: float = 0.5):
        self.location_id = location_id
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds
        self._http = httpx.Client(
            base_url=BASE_URL,
            timeout=15.0,
            transport=transport,
            headers={"Authorization": f"Bearer {token}", "Version": API_VERSION, "Accept": "application/json"},
        )

    def _request(self, method: str, path: str, **kwargs: Any) -> dict:
        for attempt in range(self.max_retries + 1):
            resp = self._http.request(method, path, **kwargs)
            if resp.status_code in _RETRY and attempt < self.max_retries:
                retry_after = resp.headers.get("Retry-After")
                wait = float(retry_after) if retry_after else self.backoff_seconds * (2 ** attempt)
                time.sleep(min(wait, 5.0))
                continue
            if resp.status_code >= 400:
                raise GHLError(resp.status_code, resp.text)
            return resp.json() if resp.content else {}
        raise GHLError(resp.status_code, resp.text)  # pragma: no cover

    def add_tags(self, contact_id: str, tags: list[str]) -> None:
        if tags:
            self._request("POST", f"/contacts/{contact_id}/tags", json={"tags": tags})

    def remove_tags(self, contact_id: str, tags: list[str]) -> None:
        if tags:
            self._request("DELETE", f"/contacts/{contact_id}/tags", json={"tags": tags})

    def add_to_workflow(self, contact_id: str, workflow_id: str, start: datetime | None = None) -> None:
        body = {"eventStartTime": start.isoformat()} if start else {}
        self._request("POST", f"/contacts/{contact_id}/workflow/{workflow_id}", json=body)

    def set_sms_dnd(self, contact_id: str) -> None:
        """Stop all texts to this contact (used when an opt-out reply arrives)."""
        self._request("PUT", f"/contacts/{contact_id}", json={
            "dndSettings": {"SMS": {"status": "active", "message": "Opted out by reply"}},
        })
