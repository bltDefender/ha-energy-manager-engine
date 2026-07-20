"""Forecast.Solar PV forecast provider.

Fetches PV generation forecasts from the Forecast.Solar API.
https://forecast.solar/

Configuration required:
- Latitude         (``lat``)
- Longitude        (``lon``)
- Declination °    (``dec``)
- Azimuth °        (``az``)
- Peak power kWp   (``kwp``)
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

_BASE_URL = "https://api.forecast.solar/estimate"
_PROVIDER_ID = "forecast_solar"


class ForecastSolarProvider:
    """PV forecast provider using the Forecast.Solar API.

    Implements the ``ForecastProvider`` protocol.

    The public (free) API endpoint does not require an API key.
    An optional API key enables higher rate limits on paid plans.
    """

    def __init__(
        self,
        lat: float,
        lon: float,
        dec: float,
        az: float,
        kwp: float,
        session: Any,  # aiohttp.ClientSession
        api_key: str | None = None,
    ) -> None:
        self._lat = lat
        self._lon = lon
        self._dec = dec
        self._az = az
        self._kwp = kwp
        self._session = session
        self._api_key = api_key

    @property
    def provider_id(self) -> str:
        return _PROVIDER_ID

    def _build_url(self) -> str:
        return (
            f"{_BASE_URL}/{self._lat}/{self._lon}"
            f"/{self._dec}/{self._az}/{self._kwp}"
        )

    async def fetch_pv_forecast(self) -> PVForecast | None:
        """Fetch today's PV estimate from Forecast.Solar."""
        url = self._build_url()
        headers: dict[str, str] = {}
        if self._api_key:
            headers["X-Btoken"] = self._api_key

        try:
            async with self._session.get(url, headers=headers) as response:
                if response.status != 200:
                    _LOGGER.warning(
                        "Forecast.Solar returned HTTP %d", response.status
                    )
                    return None
                data = await response.json()
        except Exception as exc:  # noqa: BLE001
            _LOGGER.error("Forecast.Solar request failed: %s", exc)
            return None

        return self._parse_forecast(data)

    def _parse_forecast(self, data: dict[str, Any]) -> PVForecast | None:
        """Parse the Forecast.Solar JSON response into a ``PVForecast``."""
        result = data.get("result", {})
        watts: dict[str, float] = result.get("watts", {})
        watt_hours_day: dict[str, float] = result.get("watt_hours_day", {})

        if not watts:
            _LOGGER.warning("Forecast.Solar: no watt data in response")
            return None

        now = datetime.now(tz=UTC)
        time_series: list[PVForecastPoint] = []

        for ts_str, power_w in watts.items():
            try:
                ts = datetime.fromisoformat(ts_str)
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=UTC)
                time_series.append(PVForecastPoint(timestamp=ts, power_w=float(power_w)))
            except (ValueError, TypeError) as exc:
                _LOGGER.debug("Forecast.Solar: skipping entry '%s': %s", ts_str, exc)
                continue

        time_series.sort(key=lambda p: p.timestamp)

        # Use watt_hours_day for today's remaining energy if available
        today_str = now.strftime("%Y-%m-%d")
        remaining_kwh_raw = watt_hours_day.get(today_str)
        if remaining_kwh_raw is not None:
            remaining_kwh = float(remaining_kwh_raw) / 1000.0
        else:
            # Estimate remaining energy from the power time series.
            # Forecast.Solar returns data at variable intervals; compute
            # the interval for each consecutive pair of points and use 1h
            # as a safe fallback when fewer than two future points exist.
            future_points = [p for p in time_series if p.timestamp >= now]
            if len(future_points) >= 2:
                remaining_kwh = 0.0
                for i, point in enumerate(future_points[:-1]):
                    next_point = future_points[i + 1]
                    interval_h = (
                        next_point.timestamp - point.timestamp
                    ).total_seconds() / 3600.0
                    remaining_kwh += point.power_w / 1000.0 * interval_h
            else:
                # Only one future point – assume a 1-hour interval
                remaining_kwh = sum(
                    p.power_w / 1000.0 * 1.0
                    for p in future_points
                )

        return PVForecast(
            remaining_today_kwh=remaining_kwh,
            uncertainty=0.2,  # Moderate uncertainty for Forecast.Solar
            time_series=time_series,
            provider=_PROVIDER_ID,
        )

    async def fetch_price_forecast(self) -> PriceForecast | None:
        """Forecast.Solar does not provide price data."""
        return None

    async def fetch_load_forecast(self) -> LoadForecast | None:
        """Forecast.Solar does not provide load forecast data."""
        return None
