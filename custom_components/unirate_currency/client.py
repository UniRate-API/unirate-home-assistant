"""Async HTTP client for the UniRate API."""

from __future__ import annotations

from typing import Any

import aiohttp

from .const import API_BASE_URL, USER_AGENT


class UniRateError(Exception):
    """Base exception for all UniRate API errors."""

    def __init__(self, message: str, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


class AuthenticationError(UniRateError):
    """Raised on HTTP 401."""


class ProRequiredError(UniRateError):
    """Raised on HTTP 403 (Pro-gated endpoint)."""


class InvalidCurrencyError(UniRateError):
    """Raised on HTTP 404."""


class RateLimitError(UniRateError):
    """Raised on HTTP 429."""


_STATUS_MAP: dict[int, type[UniRateError]] = {
    401: AuthenticationError,
    403: ProRequiredError,
    404: InvalidCurrencyError,
    429: RateLimitError,
}


class UniRateClient:
    """Async HTTP client wrapping the UniRate API."""

    def __init__(
        self,
        api_key: str,
        session: aiohttp.ClientSession,
        base_url: str = API_BASE_URL,
    ) -> None:
        if not api_key:
            raise UniRateError("api_key is required")
        self._api_key = api_key
        self._session = session
        self._base_url = base_url.rstrip("/")

    async def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        params = {k: v for k, v in params.items() if v is not None}
        params["api_key"] = self._api_key
        url = self._base_url + path
        async with self._session.get(
            url,
            params=params,
            headers={
                "Accept": "application/json",
                "User-Agent": USER_AGENT,
            },
        ) as resp:
            if not resp.ok:
                body: str = await resp.text()
                exc_cls = _STATUS_MAP.get(resp.status, UniRateError)
                raise exc_cls(
                    f"HTTP {resp.status}: {body[:200]}",
                    status=resp.status,
                )
            data: dict[str, Any] = await resp.json(content_type=None)
            if not isinstance(data, dict):
                raise UniRateError(f"Expected JSON object from {path}")
            return data

    async def get_rates(self, base: str) -> dict[str, float]:
        """Return all exchange rates for *base* currency."""
        data = await self._get("/api/rates", {"from": base.upper()})
        raw = data.get("rates", {})
        return {k: float(v) for k, v in raw.items()}

    async def get_currencies(self) -> list[str]:
        """Return list of supported currency codes."""
        data = await self._get("/api/currencies", {})
        return list(data.get("currencies", []))

    async def convert(self, amount: float, from_: str, to: str) -> float:
        """Convert *amount* from *from_* to *to* currency."""
        data = await self._get(
            "/api/convert",
            {"from": from_.upper(), "to": to.upper(), "amount": amount},
        )
        return float(data["result"])
