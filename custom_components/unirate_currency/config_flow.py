"""Config flow for UniRate Currency Exchange integration."""

from __future__ import annotations

import logging
from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_SCAN_INTERVAL
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import UniRateClient, AuthenticationError, UniRateError
from .const import (
    CONF_API_KEY,
    CONF_BASE_CURRENCY,
    CONF_CURRENCIES,
    DEFAULT_BASE_CURRENCY,
    DEFAULT_CURRENCIES,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_API_KEY): str,
        vol.Optional(CONF_BASE_CURRENCY, default=DEFAULT_BASE_CURRENCY): str,
        vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): int,
    }
)


class UniRateConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for UniRate Currency Exchange."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            api_key: str = user_input[CONF_API_KEY].strip()
            base_currency: str = user_input.get(CONF_BASE_CURRENCY, DEFAULT_BASE_CURRENCY).upper()
            scan_interval: int = int(user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))

            await self.async_set_unique_id(f"{DOMAIN}_{base_currency}")
            self._abort_if_unique_id_configured()

            session = async_get_clientsession(self.hass)
            client = UniRateClient(api_key=api_key, session=session)

            try:
                available = await client.get_currencies()
                currencies = [c for c in DEFAULT_CURRENCIES if c in available]
            except AuthenticationError:
                errors["base"] = "invalid_auth"
            except UniRateError as err:
                _LOGGER.error("UniRate API error during setup: %s", err)
                errors["base"] = "cannot_connect"
            except aiohttp.ClientError as err:
                _LOGGER.error("Network error during setup: %s", err)
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=f"UniRate ({base_currency})",
                    data={
                        CONF_API_KEY: api_key,
                        CONF_BASE_CURRENCY: base_currency,
                        CONF_CURRENCIES: currencies,
                        CONF_SCAN_INTERVAL: scan_interval,
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_SCHEMA,
            errors=errors,
        )
