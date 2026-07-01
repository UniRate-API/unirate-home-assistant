"""Tests for UniRateDataCoordinator."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.unirate_currency.client import UniRateError
from custom_components.unirate_currency.coordinator import UniRateDataCoordinator
from tests.conftest import MOCK_RATES


def make_coordinator(rates=None, error=None, currencies=None):
    """Build a coordinator with a mocked client."""
    hass = MagicMock()
    hass.loop = MagicMock()

    client = MagicMock()
    if error:
        client.get_rates = AsyncMock(side_effect=error)
    else:
        client.get_rates = AsyncMock(return_value=rates or MOCK_RATES)

    return UniRateDataCoordinator(
        hass=hass,
        client=client,
        base_currency="USD",
        scan_interval=3600,
        currencies=currencies or [],
    )


class TestCoordinatorUpdate:
    @pytest.mark.asyncio
    async def test_returns_all_rates_when_no_filter(self):
        coordinator = make_coordinator()
        data = await coordinator._async_update_data()
        assert data == MOCK_RATES

    @pytest.mark.asyncio
    async def test_filters_to_configured_currencies(self):
        coordinator = make_coordinator(currencies=["EUR"])
        data = await coordinator._async_update_data()
        assert "EUR" in data
        assert "GBP" not in data

    @pytest.mark.asyncio
    async def test_skips_unavailable_currencies_silently(self):
        coordinator = make_coordinator(currencies=["EUR", "XYZ"])
        data = await coordinator._async_update_data()
        assert "EUR" in data
        assert "XYZ" not in data

    @pytest.mark.asyncio
    async def test_raises_update_failed_on_unirate_error(self):
        from homeassistant.helpers.update_coordinator import UpdateFailed
        coordinator = make_coordinator(error=UniRateError("API down"))
        with pytest.raises(UpdateFailed):
            await coordinator._async_update_data()

    @pytest.mark.asyncio
    async def test_raises_update_failed_on_generic_exception(self):
        from homeassistant.helpers.update_coordinator import UpdateFailed
        coordinator = make_coordinator(error=RuntimeError("unexpected"))
        with pytest.raises(UpdateFailed):
            await coordinator._async_update_data()

    def test_update_interval_set_correctly(self):
        coordinator = make_coordinator()
        assert coordinator.update_interval == timedelta(seconds=3600)

    def test_base_currency_stored(self):
        coordinator = make_coordinator()
        assert coordinator.base_currency == "USD"
