"""Forecast Service.

Aggregates one or more ``ForecastProvider`` instances into a single
``ForecastData`` object.  Providers are tried in order; on failure
the service logs the error and falls back gracefully to ``None`` values.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from custom_components.ha_energy_manager.forecast.base import ForecastProvider
from custom_components.ha_energy_manager.forecast.fallback import (
    FallbackForecastProvider,
)
from custom_components.ha_energy_manager.models.forecast import (
    ForecastData,
    LoadForecast,
    PriceForecast,
    PVForecast,
)

_LOGGER = logging.getLogger(__name__)


class ForecastService:
    """Aggregates multiple ``ForecastProvider`` instances.

    The service queries each provider for the data types it supports.
    The first successful PV forecast, the first successful price forecast,
    and the first successful load forecast are used.

    If all providers fail, the ``FallbackForecastProvider`` is used so
    that the Decision Engine always receives a valid ``ForecastData``.

    Inject this service via dependency injection.
    """

    def __init__(self, providers: list[ForecastProvider]) -> None:
        self._providers = providers
        self._fallback = FallbackForecastProvider()

    async def fetch(self) -> ForecastData:
        """Fetch aggregated forecast data from all providers.

        Returns:
            ``ForecastData`` assembled from the best available providers.
            Individual fields may be ``None`` if no provider supplies them.
        """
        pv: PVForecast | None = None
        price: PriceForecast | None = None
        load: LoadForecast | None = None

        for provider in self._providers:
            if pv is None:
                pv = await self._safe_fetch_pv(provider)
            if price is None:
                price = await self._safe_fetch_price(provider)
            if load is None:
                load = await self._safe_fetch_load(provider)

            if pv is not None and price is not None and load is not None:
                break

        # Always ensure a PV forecast is available (use fallback if needed)
        if pv is None:
            _LOGGER.info(
                "No PV forecast from any provider – using fallback (zero forecast)"
            )
            pv = await self._fallback.fetch_pv_forecast()

        return ForecastData(
            timestamp=datetime.now(tz=UTC),
            pv=pv,
            price=price,
            load=load,
        )

    async def _safe_fetch_pv(self, provider: ForecastProvider) -> PVForecast | None:
        try:
            result = await provider.fetch_pv_forecast()
            if result is not None:
                _LOGGER.debug(
                    "PV forecast from '%s': %.2f kWh remaining",
                    provider.provider_id,
                    result.remaining_today_kwh,
                )
            return result
        except Exception as exc:  # noqa: BLE001
            _LOGGER.error(
                "Provider '%s' failed to fetch PV forecast: %s",
                provider.provider_id,
                exc,
            )
            return None

    async def _safe_fetch_price(
        self, provider: ForecastProvider
    ) -> PriceForecast | None:
        try:
            return await provider.fetch_price_forecast()
        except Exception as exc:  # noqa: BLE001
            _LOGGER.error(
                "Provider '%s' failed to fetch price forecast: %s",
                provider.provider_id,
                exc,
            )
            return None

    async def _safe_fetch_load(
        self, provider: ForecastProvider
    ) -> LoadForecast | None:
        try:
            return await provider.fetch_load_forecast()
        except Exception as exc:  # noqa: BLE001
            _LOGGER.error(
                "Provider '%s' failed to fetch load forecast: %s",
                provider.provider_id,
                exc,
            )
            return None
