"""Solcast PV forecast provider.

Fetches PV generation forecasts from the Solcast API.
https://solcast.com/

Configuration required:
- API key  (``solcast_api_key``)
- Resource ID  (``solcast_resource_id``)
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

from custom_components.ha_energy_manager.models.forecast import (
    PriceForecast,
    PVForecast,
    PVForecastPoint,
    LoadForecast,
)

_LOGGER = logging.getLogger(__name__)

_BASE_URL = "https://api.solcast.com.au"
_PROVIDER_ID = "solcast"


class SolcastForecastProvider:
    """PV forecast provider using the Solcast API.

    This provider implements the ``ForecastProvider`` protocol.
    It requires an async HTTP session (``aiohttp.ClientSession``) which
    must be injected.  In the Home Assistant context this is provided
    by ``homeassistant.helpers.aiohttp_client.async_get_clientsession``.
    """

    def __init__(
        self,
        api_key: str,
        resource_id: str,
        session: Any,  # aiohttp.ClientSession – avoids hard HA dependency here
    ) -> None:
        self._api_key = api_key
        self._resource_id = resource_id
        self._session = session

    @property
    def provider_id(self) -> str:
        return _PROVIDER_ID

    async def fetch_pv_forecast(self) -> PVForecast | None:
        """Fetch estimated + forecasted power from Solcast."""
        url = (
            f"{_BASE_URL}/rooftop_sites/{self._resource_id}"
            "/forecasts?format=json&hours=24"
        )
        headers = {"Authorization": f"Bearer {self._api_key}"}

        try:
            async with self._session.get(url, headers=headers) as response:
                if response.status != 200:
                    _LOGGER.warning(
                        "Solcast returned HTTP %d for resource '%s'",
                        response.status,
                        self._resource_id,
                    )
                    return None
                data = await response.json()
        except Exception as exc:  # noqa: BLE001
            _LOGGER.error("Solcast request failed: %s", exc)
            return None

        return self._parse_forecast(data)

    def _parse_forecast(self, data: dict[str, Any]) -> PVForecast | None:
        """Parse the Solcast JSON response into a ``PVForecast``."""
        forecasts = data.get("forecasts")
        if not isinstance(forecasts, list) or not forecasts:
            _LOGGER.warning("Solcast: unexpected response structure")
            return None

        time_series: list[PVForecastPoint] = []
        for entry in forecasts:
            try:
                ts = datetime.fromisoformat(entry["period_end"].replace("Z", "+00:00"))
                # pv_estimate is in kW – convert to W
                power_w = float(entry.get("pv_estimate", 0.0)) * 1000.0
                time_series.append(PVForecastPoint(timestamp=ts, power_w=power_w))
            except (KeyError, ValueError, TypeError) as exc:
                _LOGGER.debug("Solcast: skipping malformed entry: %s", exc)
                continue

        if not time_series:
            return None

        now = datetime.now(tz=UTC)
        remaining_kwh = sum(
            p.power_w / 1000.0 * (1 / 6)  # assuming 10-minute periods
            for p in time_series
            if p.timestamp >= now
        )

        return PVForecast(
            remaining_today_kwh=remaining_kwh,
            uncertainty=0.1,  # Solcast is generally high confidence
            time_series=time_series,
            provider=_PROVIDER_ID,
        )

    async def fetch_price_forecast(self) -> PriceForecast | None:
        """Solcast does not provide price data."""
        return None

    async def fetch_load_forecast(self) -> LoadForecast | None:
        """Solcast does not provide load forecast data."""
        return None
