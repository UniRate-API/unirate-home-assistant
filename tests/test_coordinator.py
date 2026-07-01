"""Tests for UniRateDataCoordinator."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.unirate_currency.client import UniRateError
from custom_components.unirate_currency.coordinator import UniRateDataCoordinator
from homeassistant.core import HomeAssistant
from tests.conftest import MOCK_RATES


def make_client(rates=None, error=None):
    client = MagicMock()
    if error:
        client.get_rates = AsyncMock(side_effect=error)
    else:
        client.get_rates = AsyncMock(return_value=rates or MOCK_RATES)
    return client


async def test_returns_all_rates_when_no_filter(hass: HomeAssistant):
    coord = UniRateDataCoordinator(
        hass=hass, client=make_client(), base_currency="USD",
        scan_interval=3600, currencies=[],
    )
    data = await coord._async_update_data()
    assert data == MOCK_RATES


async def test_filters_to_configured_currencies(hass: HomeAssistant):
    coord = UniRateDataCoordinator(
        hass=hass, client=make_client(), base_currency="USD",
        scan_interval=3600, currencies=["EUR"],
    )
    data = await coord._async_update_data()
    assert "EUR" in data
    assert "GBP" not in data


async def test_skips_unavailable_currencies_silently(hass: HomeAssistant):
    coord = UniRateDataCoordinator(
        hass=hass, client=make_client(), base_currency="USD",
        scan_interval=3600, currencies=["EUR", "XYZ"],
    )
    data = await coord._async_update_data()
    assert "EUR" in data
    assert "XYZ" not in data


async def test_raises_update_failed_on_unirate_error(hass: HomeAssistant):
    from homeassistant.helpers.update_coordinator import UpdateFailed
    coord = UniRateDataCoordinator(
        hass=hass, client=make_client(error=UniRateError("API down")),
        base_currency="USD", scan_interval=3600, currencies=[],
    )
    with pytest.raises(UpdateFailed):
        await coord._async_update_data()


async def test_raises_update_failed_on_generic_exception(hass: HomeAssistant):
    from homeassistant.helpers.update_coordinator import UpdateFailed
    coord = UniRateDataCoordinator(
        hass=hass, client=make_client(error=RuntimeError("unexpected")),
        base_currency="USD", scan_interval=3600, currencies=[],
    )
    with pytest.raises(UpdateFailed):
        await coord._async_update_data()


async def test_update_interval_set_correctly(hass: HomeAssistant):
    coord = UniRateDataCoordinator(
        hass=hass, client=make_client(), base_currency="USD",
        scan_interval=7200, currencies=[],
    )
    assert coord.update_interval == timedelta(seconds=7200)


async def test_base_currency_stored(hass: HomeAssistant):
    coord = UniRateDataCoordinator(
        hass=hass, client=make_client(), base_currency="EUR",
        scan_interval=3600, currencies=[],
    )
    assert coord.base_currency == "EUR"
