"""Shared fixtures for the HA Energy Manager test suite."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from custom_components.ha_energy_manager.models.forecast import (
    ForecastData,
    PVForecast,
    PVForecastPoint,
)
from custom_components.ha_energy_manager.models.sensor_data import (
    BatterySensorData,
    GridSensorData,
    HouseSensorData,
    PVSensorData,
    SensorData,
    VehicleSensorData,
)
from custom_components.ha_energy_manager.models.state import OperatingMode


@pytest.fixture
def now() -> datetime:
    return datetime(2024, 6, 15, 12, 0, 0, tzinfo=UTC)


@pytest.fixture
def basic_sensor_data(now: datetime) -> SensorData:
    """Minimal sensor data with PV, grid, house, battery and vehicle."""
    return SensorData(
        pv=PVSensorData(power_w=5000.0, energy_today_kwh=15.0),
        grid=GridSensorData(
            import_w=0.0,
            export_w=1000.0,
            current_price_per_kwh=0.28,
        ),
        house=HouseSensorData(consumption_w=2000.0),
        battery=BatterySensorData(
            soc_percent=50.0,
            capacity_kwh=10.0,
            charge_power_max_kw=3.6,
            discharge_power_max_kw=3.6,
        ),
        vehicle=VehicleSensorData(
            connected=True,
            ready_to_charge=True,
            soc_percent=30.0,
            target_soc_percent=80.0,
            capacity_kwh=60.0,
            max_current_a=16.0,
        ),
        timestamp=now,
    )


@pytest.fixture
def basic_forecast(now: datetime) -> ForecastData:
    """Forecast data with modest remaining PV energy."""
    pv_forecast = PVForecast(
        remaining_today_kwh=20.0,
        uncertainty=0.2,
        time_series=[
            PVForecastPoint(timestamp=now, power_w=5000.0),
        ],
        provider="test",
    )
    return ForecastData(timestamp=now, pv=pv_forecast)


@pytest.fixture
def auto_mode() -> OperatingMode:
    return OperatingMode.AUTO
