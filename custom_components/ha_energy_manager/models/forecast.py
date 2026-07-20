"""Forecast data models.

These dataclasses represent provider-independent forecast information that the
Forecast Engine delivers to the Decision Engine.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class PVForecastPoint:
    """A single point in a PV power forecast time series."""

    timestamp: datetime
    """UTC timestamp for this forecast value."""

    power_w: float
    """Expected PV output power in Watts at this point in time."""


@dataclass(frozen=True)
class PVForecast:
    """PV generation forecast for the current day.

    The forecast is provider-independent.  Each Forecast provider normalises
    its own response into this common model.
    """

    remaining_today_kwh: float
    """Expected remaining PV energy for today in kWh."""

    uncertainty: float
    """Forecast uncertainty factor [0, 1].  0 = certain, 1 = completely uncertain."""

    time_series: list[PVForecastPoint]
    """Hourly (or finer) forecast time series for today."""

    provider: str
    """Identifier of the forecast provider that generated this data."""


@dataclass(frozen=True)
class PriceForecastPoint:
    """A single point in an electricity price forecast time series."""

    timestamp: datetime
    """UTC timestamp for this price value."""

    price_per_kwh: float
    """Electricity price in currency per kWh at this point in time."""


@dataclass(frozen=True)
class PriceForecast:
    """Electricity price forecast.

    Contains the time series of expected electricity prices, used to
    optimise charging decisions based on dynamic tariffs.
    """

    time_series: list[PriceForecastPoint]
    """Price time series (typically hourly)."""

    provider: str
    """Identifier of the price data provider."""

    @property
    def min_price(self) -> float | None:
        """Minimum price in the forecast window."""
        if not self.time_series:
            return None
        return min(p.price_per_kwh for p in self.time_series)

    @property
    def max_price(self) -> float | None:
        """Maximum price in the forecast window."""
        if not self.time_series:
            return None
        return max(p.price_per_kwh for p in self.time_series)


@dataclass(frozen=True)
class LoadForecastPoint:
    """A single point in a house load forecast time series."""

    timestamp: datetime
    power_w: float
    """Expected house consumption in Watts."""


@dataclass(frozen=True)
class LoadForecast:
    """House load forecast for the remainder of the day."""

    remaining_today_kwh: float
    """Expected remaining house energy consumption for today in kWh."""

    time_series: list[LoadForecastPoint]
    """Hourly load forecast time series."""

    provider: str = "internal"
    """Identifier of the load forecast source."""


@dataclass(frozen=True)
class ForecastData:
    """Aggregated forecast data from all active providers.

    This is the complete forecast input for the Decision Engine.
    Individual components are optional to allow graceful degradation
    when a provider is unavailable.
    """

    timestamp: datetime
    """Time at which this forecast was assembled."""

    pv: PVForecast | None = None
    """PV generation forecast.  None if no provider is configured or available."""

    price: PriceForecast | None = None
    """Electricity price forecast.  None if no dynamic tariff data is available."""

    load: LoadForecast | None = None
    """House load forecast.  None if no load forecasting is configured."""
