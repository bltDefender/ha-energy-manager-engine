"""Normalised sensor input data models.

These dataclasses represent the device-independent, normalised snapshot of
all sensor readings that the Decision Engine receives from the Adapter layer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class PVSensorData:
    """Normalised photovoltaic sensor readings."""

    power_w: float
    """Current PV output power in Watts."""

    energy_today_kwh: float
    """Energy generated today in kWh."""

    forecast_confidence: float = 1.0
    """Forecast confidence factor [0, 1]. 1.0 = full confidence."""


@dataclass(frozen=True)
class GridSensorData:
    """Normalised grid connection sensor readings."""

    import_w: float
    """Current grid import power in Watts (consumption from grid)."""

    export_w: float
    """Current grid export power in Watts (feed-in to grid)."""

    current_price_per_kwh: float
    """Current electricity price in currency per kWh."""

    max_import_w: float = 11000.0
    """Maximum allowed grid import in Watts (fuse limit)."""


@dataclass(frozen=True)
class HouseSensorData:
    """Normalised house consumption sensor readings."""

    consumption_w: float
    """Current house power consumption in Watts."""

    base_load_w: float = 0.0
    """Estimated base load (always-on consumers) in Watts."""


@dataclass(frozen=True)
class BatterySensorData:
    """Normalised home battery storage sensor readings."""

    soc_percent: float
    """State of charge in percent [0, 100]."""

    capacity_kwh: float
    """Usable battery capacity in kWh."""

    charge_power_max_kw: float
    """Maximum charge power in kW."""

    discharge_power_max_kw: float
    """Maximum discharge power in kW."""

    efficiency: float = 0.95
    """Round-trip efficiency factor [0, 1]."""

    min_reserve_percent: float = 10.0
    """Minimum SoC reserve in percent that must not be used."""

    max_reserve_percent: float = 100.0
    """Maximum SoC target in percent."""


@dataclass(frozen=True)
class VehicleSensorData:
    """Normalised electric vehicle sensor readings."""

    connected: bool
    """Whether the vehicle is currently connected to the wallbox."""

    ready_to_charge: bool
    """Whether the vehicle is ready to accept a charge command."""

    soc_percent: float
    """Current vehicle state of charge in percent [0, 100]."""

    target_soc_percent: float
    """User-defined target SoC in percent."""

    capacity_kwh: float
    """Vehicle battery capacity in kWh."""

    max_current_a: float
    """Maximum AC charge current in Ampere."""

    min_current_a: float = 6.0
    """Minimum AC charge current in Ampere (typically 6 A)."""

    preferred_phases: int = 3
    """Preferred number of AC phases (1 or 3)."""

    departure_time: datetime | None = None
    """Optional departure time for deadline-based charging."""


@dataclass(frozen=True)
class SensorData:
    """Complete normalised sensor snapshot from all connected devices.

    This is the primary input to the Decision Engine.  All values are
    device-independent and expressed in SI units.
    """

    grid: GridSensorData
    house: HouseSensorData
    timestamp: datetime

    pv: PVSensorData | None = None
    """PV sensor data. None when no PV inverter is configured."""

    battery: BatterySensorData | None = None
    """Battery sensor data. None when no battery is configured."""

    vehicle: VehicleSensorData | None = None
    """Vehicle sensor data. None when no vehicle / wallbox is configured."""

    stale_fields: list[str] = field(default_factory=list)
    """Names of fields that could not be read and use fallback values."""
