"""Sensor platform for UniRate Currency Exchange."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_BASE_CURRENCY, CONF_CURRENCIES, DOMAIN
from .coordinator import UniRateDataCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up UniRate sensor entities from a config entry."""
    coordinator: UniRateDataCoordinator = hass.data[DOMAIN][entry.entry_id]
    base_currency: str = entry.data[CONF_BASE_CURRENCY]
    currencies: list[str] = entry.data.get(CONF_CURRENCIES, list(coordinator.data.keys()))

    async_add_entities(
        UniRateSensor(coordinator, base_currency, currency)
        for currency in currencies
    )


class UniRateSensor(CoordinatorEntity[UniRateDataCoordinator], SensorEntity):
    """Represents a single exchange-rate sensor (base → target)."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: UniRateDataCoordinator,
        base_currency: str,
        target_currency: str,
    ) -> None:
        super().__init__(coordinator)
        self._base = base_currency
        self._target = target_currency
        self._attr_unique_id = f"{DOMAIN}_{base_currency}_{target_currency}"
        self._attr_name = f"{base_currency}/{target_currency}"
        self._attr_native_unit_of_measurement = target_currency
        self._attr_icon = "mdi:currency-usd"

    @property
    def native_value(self) -> float | None:
        """Return current exchange rate."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(self._target)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "base_currency": self._base,
            "target_currency": self._target,
            "source": "UniRate API",
        }
