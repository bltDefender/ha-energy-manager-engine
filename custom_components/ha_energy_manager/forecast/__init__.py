"""Forecast Engine package.

Provides pluggable forecast providers and a ForecastService that aggregates
them into a single ``ForecastData`` object.
"""

from __future__ import annotations

from custom_components.ha_energy_manager.forecast.base import ForecastProvider
from custom_components.ha_energy_manager.forecast.service import ForecastService
from custom_components.ha_energy_manager.forecast.fallback import FallbackForecastProvider

__all__ = [
    "ForecastProvider",
    "ForecastService",
    "FallbackForecastProvider",
]
