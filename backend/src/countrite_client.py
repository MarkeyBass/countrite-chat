"""Thin CountRite API client — fetch only, no business logic.

Logs in with COUNTRITE_API_KEY and fetches raw /report JSON. Parsing and
analysis live elsewhere (models.py / analytics.py); this class just talks HTTP.
"""

from __future__ import annotations

import os
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

BASE_URL = "https://login.countrite.com/api/v3"
TIMEOUT_SECONDS = 30
DATA_OUTPUT = ["count_in", "count_out", "inside"]


class CountRiteError(RuntimeError):
    """Raised when a CountRite request fails (auth, HTTP error, or transport)."""


class CountRiteClient:
    """Minimal CountRite client: login once, then fetch reports."""

    def __init__(self, api_key: str | None = None, base_url: str = BASE_URL, timeout: int = TIMEOUT_SECONDS):
        self.api_key = api_key or os.getenv("COUNTRITE_API_KEY")
        self.base_url = base_url
        self.timeout = timeout
        self._token: str | None = None

    def login(self) -> str:
        """Authenticate and cache a bearer token."""
        if not self.api_key:
            raise CountRiteError("COUNTRITE_API_KEY is not set")
        payload = self._post("/auth/login", {"api_key": self.api_key}, auth=False)
        token = payload.get("access_token")
        if not token:
            raise CountRiteError("Login response contained no access_token")
        self._token = token
        return token

    def fetch_report(self, source: str, data_id: int, date_from: str, date_to: str, period_step: str) -> dict:
        """POST /report for a date window and return the raw JSON. Logs in if needed."""
        if not self._token:
            self.login()
        body = {
            "source": source,
            "data": data_id,
            "period": "date",
            "form_date_from": date_from,
            "form_date_to": date_to,
            "period_step": period_step,
            "data_output": DATA_OUTPUT,
        }
        return self._post("/report", body, auth=True)

    def _post(self, path: str, body: dict, auth: bool) -> dict:
        headers = {"Authorization": f"Bearer {self._token}"} if auth else {}
        try:
            resp = requests.post(f"{self.base_url}{path}", json=body, headers=headers, timeout=self.timeout)
        except requests.RequestException as exc:
            raise CountRiteError(f"POST {path} failed: {exc}") from exc
        if not resp.ok:
            raise CountRiteError(f"POST {path} -> HTTP {resp.status_code}: {resp.text[:300]}")
        return resp.json()
