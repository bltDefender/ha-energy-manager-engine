"""Home Assistant entity adapter.

Reads configured Home Assistant entities from ``hass.states`` and
normalises their values into a ``SensorData`` object.

All entity IDs are resolved from the integration configuration – no
entity IDs are hard-coded.  Missing or unavailable states are handled
gracefully and reported via ``SensorData.stale_fields``.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any, TYPE_CHECKING

from custom_components.ha_energy_manager.const import (
    CONF_BATTERY_CAPACITY_KWH,
    CONF_BATTERY_EFFICIENCY,
    CONF_BATTERY_MAX_CHARGE_KW,
    CONF_BATTERY_MAX_DISCHARGE_KW,
    CONF_BATTERY_MAX_RESERVE_PERCENT,
    CONF_BATTERY_MIN_RESERVE_PERCENT,
    CONF_BATTERY_SOC_ENTITY,
    CONF_GRID_EXPORT_ENTITY,
    CONF_GRID_IMPORT_ENTITY,
    CONF_GRID_MAX_IMPORT_W,
    CONF_GRID_PRICE_ENTITY,
    CONF_HOUSE_CONSUMPTION_ENTITY,
    CONF_PV_ENERGY_TODAY_ENTITY,
    CONF_PV_POWER_ENTITY,
    CONF_VEHICLE_CAPACITY_KWH,
    CONF_VEHICLE_CONNECTED_ENTITY,
    CONF_VEHICLE_DEPARTURE_TIME_ENTITY,
    CONF_VEHICLE_MAX_CURRENT_A,
    CONF_VEHICLE_MIN_CURRENT_A,
    CONF_VEHICLE_PHASES,
    CONF_VEHICLE_READY_ENTITY,
    CONF_VEHICLE_SOC_ENTITY,
    CONF_VEHICLE_TARGET_SOC_ENTITY,
    DEFAULT_BATTERY_EFFICIENCY,
    DEFAULT_BATTERY_MAX_RESERVE_PERCENT,
    DEFAULT_BATTERY_MIN_RESERVE_PERCENT,
    DEFAULT_GRID_MAX_IMPORT_W,
    DEFAULT_VEHICLE_MAX_CURRENT_A,
    DEFAULT_VEHICLE_MIN_CURRENT_A,
    DEFAULT_VEHICLE_PHASES,
)
from custom_components.ha_energy_manager.models.sensor_data import (
    BatterySensorData,
    GridSensorData,
    HouseSensorData,
    PVSensorData,
    SensorData,
    VehicleSensorData,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


def _safe_float(value: Any, field: str, default: float = 0.0) -> tuple[float, bool]:
    """Convert ``value`` to float.

    Returns ``(result, stale)`` where ``stale=True`` when conversion failed.
    """
    if value is None or value in ("unavailable", "unknown", ""):
        return default, True
    try:
        return float(value), False
    except (ValueError, TypeError):
        _LOGGER.debug("Cannot convert value '%s' for field '%s' to float", value, field)
        return default, True


def _safe_bool(value: Any, default: bool = False) -> tuple[bool, bool]:
    """Convert ``value`` to bool.

    Returns ``(result, stale)`` where ``stale=True`` when conversion failed.
    """
    if value is None or value in ("unavailable", "unknown", ""):
        return default, True
    if isinstance(value, bool):
        return value, False
    if isinstance(value, str):
        return value.lower() in ("true", "on", "yes", "1"), False
    try:
        return bool(int(value)), False
    except (ValueError, TypeError):
        return default, True


def _get_state(hass: HomeAssistant, entity_id: str | None) -> Any:
    """Return the state string of an entity or ``None`` when not available."""
    if not entity_id:
        return None
    state = hass.states.get(entity_id)
    if state is None:
        return None
    return state.state


class HomeAssistantAdapter:
    """Reads configured HA entities and normalises them into ``SensorData``.

    Entity IDs are resolved from the config entry data; nothing is
    hard-coded.  This class implements the ``AdapterProtocol``.
    """

    def __init__(self, hass: HomeAssistant, config: dict[str, Any]) -> None:
        self._hass = hass
        self._config = config

    async def read_sensor_data(self) -> SensorData:
        """Read all configured sensors and return a normalised snapshot."""
        stale: list[str] = []

        grid = self._read_grid(stale)
        house = self._read_house(stale)
        pv = self._read_pv(stale)
        battery = self._read_battery(stale)
        vehicle = self._read_vehicle(stale)

        if stale:
            _LOGGER.warning(
                "Stale or unavailable sensor fields: %s", ", ".join(stale)
            )

        return SensorData(
            grid=grid,
            house=house,
            pv=pv,
            battery=battery,
            vehicle=vehicle,
            timestamp=datetime.now(tz=UTC),
            stale_fields=stale,
        )

    # ── Private helpers ────────────────────────────────────────────────────────

    def _read_grid(self, stale: list[str]) -> GridSensorData:
        cfg = self._config

        import_raw = _get_state(self._hass, cfg.get(CONF_GRID_IMPORT_ENTITY))
        import_w, s = _safe_float(import_raw, "grid_import_w")
        if s:
            stale.append("grid_import_w")

        export_raw = _get_state(self._hass, cfg.get(CONF_GRID_EXPORT_ENTITY))
        export_w, s = _safe_float(export_raw, "grid_export_w")
        if s:
            stale.append("grid_export_w")

        price_raw = _get_state(self._hass, cfg.get(CONF_GRID_PRICE_ENTITY))
        price, s = _safe_float(price_raw, "current_price_per_kwh")
        if s:
            stale.append("current_price_per_kwh")

        max_import_w = float(cfg.get(CONF_GRID_MAX_IMPORT_W, DEFAULT_GRID_MAX_IMPORT_W))

        return GridSensorData(
            import_w=import_w,
            export_w=export_w,
            current_price_per_kwh=price,
            max_import_w=max_import_w,
        )

    def _read_house(self, stale: list[str]) -> HouseSensorData:
        raw = _get_state(self._hass, self._config.get(CONF_HOUSE_CONSUMPTION_ENTITY))
        consumption_w, s = _safe_float(raw, "house_consumption_w")
        if s:
            stale.append("house_consumption_w")
        return HouseSensorData(consumption_w=consumption_w)

    def _read_pv(self, stale: list[str]) -> PVSensorData | None:
        cfg = self._config
        pv_power_entity = cfg.get(CONF_PV_POWER_ENTITY)
        if not pv_power_entity:
            return None

        power_raw = _get_state(self._hass, pv_power_entity)
        power_w, s = _safe_float(power_raw, "pv_power_w")
        if s:
            stale.append("pv_power_w")

        energy_raw = _get_state(self._hass, cfg.get(CONF_PV_ENERGY_TODAY_ENTITY))
        energy_kwh, s = _safe_float(energy_raw, "pv_energy_today_kwh")
        if s:
            stale.append("pv_energy_today_kwh")

        return PVSensorData(power_w=power_w, energy_today_kwh=energy_kwh)

    def _read_battery(self, stale: list[str]) -> BatterySensorData | None:
        cfg = self._config
        soc_entity = cfg.get(CONF_BATTERY_SOC_ENTITY)
        if not soc_entity:
            return None

        soc_raw = _get_state(self._hass, soc_entity)
        soc, s = _safe_float(soc_raw, "battery_soc_percent")
        if s:
            stale.append("battery_soc_percent")

        capacity_kwh = float(cfg.get(CONF_BATTERY_CAPACITY_KWH, 0.0))
        max_charge_kw = float(cfg.get(CONF_BATTERY_MAX_CHARGE_KW, 0.0))
        max_discharge_kw = float(cfg.get(CONF_BATTERY_MAX_DISCHARGE_KW, 0.0))
        efficiency = float(cfg.get(CONF_BATTERY_EFFICIENCY, DEFAULT_BATTERY_EFFICIENCY))
        min_reserve = float(cfg.get(CONF_BATTERY_MIN_RESERVE_PERCENT, DEFAULT_BATTERY_MIN_RESERVE_PERCENT))
        max_reserve = float(cfg.get(CONF_BATTERY_MAX_RESERVE_PERCENT, DEFAULT_BATTERY_MAX_RESERVE_PERCENT))

        return BatterySensorData(
            soc_percent=soc,
            capacity_kwh=capacity_kwh,
            charge_power_max_kw=max_charge_kw,
            discharge_power_max_kw=max_discharge_kw,
            efficiency=efficiency,
            min_reserve_percent=min_reserve,
            max_reserve_percent=max_reserve,
        )

    def _read_vehicle(self, stale: list[str]) -> VehicleSensorData | None:
        cfg = self._config
        connected_entity = cfg.get(CONF_VEHICLE_CONNECTED_ENTITY)
        if not connected_entity:
            return None

        connected_raw = _get_state(self._hass, connected_entity)
        connected, s = _safe_bool(connected_raw)
        if s:
            stale.append("vehicle_connected")

        ready_raw = _get_state(self._hass, cfg.get(CONF_VEHICLE_READY_ENTITY))
        ready, _ = _safe_bool(ready_raw, default=connected)

        soc_raw = _get_state(self._hass, cfg.get(CONF_VEHICLE_SOC_ENTITY))
        soc, s = _safe_float(soc_raw, "vehicle_soc_percent")
        if s:
            stale.append("vehicle_soc_percent")

        target_soc_raw = _get_state(self._hass, cfg.get(CONF_VEHICLE_TARGET_SOC_ENTITY))
        target_soc, _ = _safe_float(target_soc_raw, "vehicle_target_soc_percent", default=80.0)

        capacity_kwh = float(cfg.get(CONF_VEHICLE_CAPACITY_KWH, 0.0))
        max_current = float(cfg.get(CONF_VEHICLE_MAX_CURRENT_A, DEFAULT_VEHICLE_MAX_CURRENT_A))
        min_current = float(cfg.get(CONF_VEHICLE_MIN_CURRENT_A, DEFAULT_VEHICLE_MIN_CURRENT_A))
        phases = int(cfg.get(CONF_VEHICLE_PHASES, DEFAULT_VEHICLE_PHASES))

        # Parse departure time from entity state (ISO 8601 string expected)
        departure_time: datetime | None = None
        dep_raw = _get_state(self._hass, cfg.get(CONF_VEHICLE_DEPARTURE_TIME_ENTITY))
        if dep_raw and dep_raw not in ("unavailable", "unknown", ""):
            try:
                departure_time = datetime.fromisoformat(dep_raw)
                if departure_time.tzinfo is None:
                    departure_time = departure_time.replace(tzinfo=UTC)
            except ValueError:
                _LOGGER.debug("Cannot parse departure time '%s'", dep_raw)

        return VehicleSensorData(
            connected=connected,
            ready_to_charge=ready,
            soc_percent=soc,
            target_soc_percent=target_soc,
            capacity_kwh=capacity_kwh,
            max_current_a=max_current,
            min_current_a=min_current,
            preferred_phases=phases,
            departure_time=departure_time,
        )
