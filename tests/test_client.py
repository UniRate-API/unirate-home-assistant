"""Tests for UniRateClient."""

from __future__ import annotations

import pytest

from custom_components.unirate_currency.client import (
    AuthenticationError,
    InvalidCurrencyError,
    ProRequiredError,
    RateLimitError,
    UniRateClient,
    UniRateError,
)
from tests.conftest import MOCK_CURRENCIES, MOCK_RATES, make_session


def make_client(json_data, status=200):
    session = make_session(json_data, status)
    return UniRateClient(api_key="test-key", session=session)


class TestClientInit:
    def test_raises_when_api_key_empty(self):
        with pytest.raises(UniRateError):
            UniRateClient(api_key="", session=make_session({}))

    def test_constructs_with_valid_key(self):
        client = UniRateClient(api_key="k", session=make_session({}))
        assert client is not None


class TestGetRates:
    @pytest.mark.asyncio
    async def test_returns_rate_map(self):
        client = make_client({"rates": MOCK_RATES})
        rates = await client.get_rates("USD")
        assert rates == MOCK_RATES

    @pytest.mark.asyncio
    async def test_converts_string_rates_to_float(self):
        client = make_client({"rates": {"EUR": "0.92"}})
        rates = await client.get_rates("USD")
        assert isinstance(rates["EUR"], float)
        assert rates["EUR"] == pytest.approx(0.92)

    @pytest.mark.asyncio
    async def test_uppercases_base_currency(self):
        session = make_session({"rates": MOCK_RATES})
        client = UniRateClient(api_key="k", session=session)
        await client.get_rates("usd")
        call_kwargs = session.get.call_args
        assert "USD" in str(call_kwargs)


class TestGetCurrencies:
    @pytest.mark.asyncio
    async def test_returns_currency_list(self):
        client = make_client({"currencies": MOCK_CURRENCIES})
        result = await client.get_currencies()
        assert result == MOCK_CURRENCIES

    @pytest.mark.asyncio
    async def test_returns_empty_list_on_missing_key(self):
        client = make_client({})
        result = await client.get_currencies()
        assert result == []


class TestConvert:
    @pytest.mark.asyncio
    async def test_returns_float(self):
        client = make_client({"result": "92.5"})
        result = await client.convert(100.0, "USD", "EUR")
        assert result == pytest.approx(92.5)

    @pytest.mark.asyncio
    async def test_raises_on_missing_result_key(self):
        client = make_client({})
        with pytest.raises(KeyError):
            await client.convert(100, "USD", "EUR")


class TestErrorMapping:
    @pytest.mark.asyncio
    async def test_raises_authentication_error_on_401(self):
        client = make_client({"error": "bad key"}, status=401)
        with pytest.raises(AuthenticationError) as exc_info:
            await client.get_rates("USD")
        assert exc_info.value.status == 401

    @pytest.mark.asyncio
    async def test_raises_pro_required_on_403(self):
        client = make_client({"error": "pro required"}, status=403)
        with pytest.raises(ProRequiredError):
            await client.get_rates("USD")

    @pytest.mark.asyncio
    async def test_raises_invalid_currency_on_404(self):
        client = make_client({"error": "not found"}, status=404)
        with pytest.raises(InvalidCurrencyError):
            await client.get_rates("XYZ")

    @pytest.mark.asyncio
    async def test_raises_rate_limit_on_429(self):
        client = make_client({"error": "too many requests"}, status=429)
        with pytest.raises(RateLimitError):
            await client.get_rates("USD")

    @pytest.mark.asyncio
    async def test_raises_unirate_error_on_500(self):
        client = make_client({"error": "server error"}, status=500)
        with pytest.raises(UniRateError):
            await client.get_rates("USD")

    @pytest.mark.asyncio
    async def test_error_includes_status_code(self):
        client = make_client({}, status=429)
        with pytest.raises(UniRateError) as exc_info:
            await client.get_rates("USD")
        assert exc_info.value.status == 429
