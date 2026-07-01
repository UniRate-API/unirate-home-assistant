"""UniRate Currency Exchange — Home Assistant integration."""

from __future__ import annotations

import logging

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import AuthenticationError, UniRateClient, UniRateError
from .const import (
    CONF_API_KEY,
    CONF_BASE_CURRENCY,
    CONF_CURRENCIES,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    PLATFORMS,
)
from .coordinator import UniRateDataCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up UniRate Currency Exchange from a config entry."""
    api_key: str = entry.data[CONF_API_KEY]
    base_currency: str = entry.data[CONF_BASE_CURRENCY]
    currencies: list[str] = entry.data.get(CONF_CURRENCIES, [])
    scan_interval: int = entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)

    session = async_get_clientsession(hass)
    client = UniRateClient(api_key=api_key, session=session)

    coordinator = UniRateDataCoordinator(
        hass=hass,
        client=client,
        base_currency=base_currency,
        scan_interval=scan_interval,
        currencies=currencies,
    )

    try:
        await coordinator.async_config_entry_first_refresh()
    except AuthenticationError as err:
        raise ConfigEntryAuthFailed(f"Invalid API key: {err}") from err
    except UniRateError as err:
        raise ConfigEntryNotReady(f"UniRate API unavailable: {err}") from err
    except aiohttp.ClientError as err:
        raise ConfigEntryNotReady(f"Network error: {err}") from err

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok
