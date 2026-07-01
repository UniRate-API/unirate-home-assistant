"""DataUpdateCoordinator for UniRate currency polling."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import UniRateClient, UniRateError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class UniRateDataCoordinator(DataUpdateCoordinator[dict[str, float]]):
    """Polls UniRate API once per scan_interval and caches rate map."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: UniRateClient,
        base_currency: str,
        scan_interval: int,
        currencies: list[str],
    ) -> None:
        self.client = client
        self.base_currency = base_currency
        self.currencies = currencies
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{base_currency}",
            update_interval=timedelta(seconds=scan_interval),
        )

    async def _async_update_data(self) -> dict[str, float]:
        """Fetch rates from UniRate API and filter to configured currencies."""
        try:
            all_rates: dict[str, float] = await self.client.get_rates(self.base_currency)
        except UniRateError as err:
            raise UpdateFailed(f"UniRate API error: {err}") from err
        except Exception as err:  # noqa: BLE001
            raise UpdateFailed(f"Unexpected error: {err}") from err

        if self.currencies:
            return {code: all_rates[code] for code in self.currencies if code in all_rates}
        return all_rates
