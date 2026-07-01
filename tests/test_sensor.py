"""Tests for UniRateSensor entity."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from custom_components.unirate_currency.sensor import UniRateSensor
from tests.conftest import MOCK_RATES


def make_sensor(rates=None, target="EUR"):
    coordinator = MagicMock()
    coordinator.data = rates or MOCK_RATES
    sensor = UniRateSensor(
        coordinator=coordinator,
        base_currency="USD",
        target_currency=target,
    )
    return sensor


class TestUniRateSensor:
    def test_native_value_returns_rate(self):
        sensor = make_sensor()
        assert sensor.native_value == pytest.approx(0.92)

    def test_native_value_returns_none_when_no_data(self):
        sensor = make_sensor(rates=None)
        sensor.coordinator.data = None
        assert sensor.native_value is None

    def test_native_value_returns_none_for_missing_target(self):
        sensor = make_sensor(target="CHF")
        assert sensor.native_value is None

    def test_unique_id_format(self):
        sensor = make_sensor()
        assert sensor.unique_id == "unirate_currency_USD_EUR"

    def test_name_format(self):
        sensor = make_sensor()
        assert sensor.name == "USD/EUR"

    def test_unit_is_target_currency(self):
        sensor = make_sensor(target="GBP")
        assert sensor.native_unit_of_measurement == "GBP"

    def test_extra_attributes_contain_currencies(self):
        sensor = make_sensor()
        attrs = sensor.extra_state_attributes
        assert attrs["base_currency"] == "USD"
        assert attrs["target_currency"] == "EUR"
        assert "source" in attrs

    def test_sensor_for_gbp(self):
        sensor = make_sensor(target="GBP")
        assert sensor.native_value == pytest.approx(0.79)

    def test_sensor_for_jpy(self):
        sensor = make_sensor(target="JPY")
        assert sensor.native_value == pytest.approx(149.5)
