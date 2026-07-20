"""Abstract Forecast Provider protocol.

All forecast providers (Solcast, Forecast.Solar, custom REST, …) must
implement this protocol.  The Forecast Engine depends exclusively on this
interface, so providers are fully interchangeable without any changes to
the Decision Engine.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from custom_components.ha_energy_manager.models.forecast import (
    ForecastData,
    LoadForecast,
    PriceForecast,
    PVForecast,
)


@runtime_checkable
class ForecastProvider(Protocol):
    """Protocol for PV and/or price forecast providers.

    Providers are pluggable – each provider implements the methods it
    supports and returns ``None`` for the others.  A provider should
    never raise an unhandled exception; instead it should log the error
    and return ``None`` so that the system degrades gracefully.
    """

    @property
    def provider_id(self) -> str:
        """Unique identifier for this provider (e.g. ``"solcast"``)."""
        ...

    async def fetch_pv_forecast(self) -> PVForecast | None:
        """Fetch the PV generation forecast for today.

        Returns:
            ``PVForecast`` on success, ``None`` if unavailable.
        """
        ...

    async def fetch_price_forecast(self) -> PriceForecast | None:
        """Fetch the electricity price forecast.

        Returns:
            ``PriceForecast`` on success, ``None`` if unavailable.
        """
        ...

    async def fetch_load_forecast(self) -> LoadForecast | None:
        """Fetch the house load forecast for today (optional).

        Returns:
            ``LoadForecast`` on success, ``None`` if unsupported/unavailable.
        """
        ...
