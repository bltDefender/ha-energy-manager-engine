"""Fallback forecast provider.

Returns conservative zero-value forecasts when no real provider is
configured or when all providers fail.  This ensures that the Decision
Engine always receives a valid ``ForecastData`` object and can continue
operating in a safe, conservative mode.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

from custom_components.ha_energy_manager.models.forecast import (
    LoadForecast,
    LoadForecastPoint,
    PriceForecast,
    PriceForecastPoint,
    PVForecast,
    PVForecastPoint,
)

_LOGGER = logging.getLogger(__name__)

_PROVIDER_ID = "fallback"


class FallbackForecastProvider:
    """Returns zero/conservative forecasts as a safe fallback.

    Used when no forecast provider is configured or when all providers
    are temporarily unavailable.
    """

    @property
    def provider_id(self) -> str:
        return _PROVIDER_ID

    async def fetch_pv_forecast(self) -> PVForecast:
        """Return a zero PV forecast (conservative: assume no solar generation)."""
        _LOGGER.debug("FallbackForecastProvider: returning zero PV forecast")
        now = datetime.now(tz=UTC)
        # Provide hourly zero-power time series for the rest of today
        time_series = [
            PVForecastPoint(
                timestamp=now + timedelta(hours=i),
                power_w=0.0,
            )
            for i in range(24)
        ]
        return PVForecast(
            remaining_today_kwh=0.0,
            uncertainty=1.0,  # maximum uncertainty – we know nothing
            time_series=time_series,
            provider=_PROVIDER_ID,
        )

    async def fetch_price_forecast(self) -> PriceForecast | None:
        """Return None – fallback provider does not supply price forecasts."""
        _LOGGER.debug("FallbackForecastProvider: no price forecast available")
        return None

    async def fetch_load_forecast(self) -> LoadForecast | None:
        """Return None – fallback provider does not supply load forecasts."""
        _LOGGER.debug("FallbackForecastProvider: no load forecast available")
        return None
