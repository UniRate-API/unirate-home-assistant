"""Shared test fixtures for unirate_currency integration tests."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

MOCK_RATES = {"EUR": 0.92, "GBP": 0.79, "JPY": 149.5}
MOCK_CURRENCIES = ["USD", "EUR", "GBP", "JPY", "CAD"]


def make_session(json_data: Any, status: int = 200) -> MagicMock:
    """Create a mocked aiohttp.ClientSession."""
    response = MagicMock()
    response.ok = status >= 200 and status < 300
    response.status = status
    response.json = AsyncMock(return_value=json_data)
    response.text = AsyncMock(return_value=str(json_data))
    response.__aenter__ = AsyncMock(return_value=response)
    response.__aexit__ = AsyncMock(return_value=False)

    session = MagicMock()
    session.get = MagicMock(return_value=response)
    return session
