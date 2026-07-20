"""Tests for the Fallback Forecast Provider."""

from __future__ import annotations

import pytest

from custom_components.ha_energy_manager.forecast.fallback import (
    FallbackForecastProvider,
)


class TestFallbackForecastProvider:
    def setup_method(self) -> None:
        self.provider = FallbackForecastProvider()

    def test_provider_id(self) -> None:
        assert self.provider.provider_id == "fallback"

    @pytest.mark.asyncio
    async def test_fetch_pv_returns_zero_forecast(self) -> None:
        forecast = await self.provider.fetch_pv_forecast()
        assert forecast is not None
        assert forecast.remaining_today_kwh == 0.0
        assert forecast.uncertainty == 1.0
        assert forecast.provider == "fallback"
        assert len(forecast.time_series) == 24

    @pytest.mark.asyncio
    async def test_fetch_price_returns_none(self) -> None:
        result = await self.provider.fetch_price_forecast()
        assert result is None

    @pytest.mark.asyncio
    async def test_fetch_load_returns_none(self) -> None:
        result = await self.provider.fetch_load_forecast()
        assert result is None
