"""Context builder for the Decision Engine.

Translates ``SensorData``, ``ForecastData`` and the current operating mode
into a flat dictionary that the Rule Engine can evaluate conditions against.

The context dictionary uses stable, documented field names that are
referenced by YAML rule files.  Changes to field names are a breaking
change and must be versioned.

Context field reference
-----------------------
All field names and their types are documented below.  Rule authors should
only use these documented fields in YAML condition definitions.

Operating state
~~~~~~~~~~~~~~~
operating_mode            str     Current operating mode (e.g. "auto")

PV
~~~~~~~~~~~~~~~~~~~
pv_available              bool    True when a PV inverter is configured
pv_power_w                float   Current PV output in Watts
pv_energy_today_kwh       float   PV energy generated today in kWh
remaining_pv_energy_kwh   float   Expected remaining PV energy today (from forecast)
pv_forecast_uncertainty   float   0=certain, 1=completely unknown

Grid
~~~~
grid_import_w             float   Current grid import in Watts
grid_export_w             float   Current grid export in Watts
current_price_per_kwh     float   Current electricity price
min_price_today           float   Minimum price in forecast window (or current if none)
max_price_today           float   Maximum price in forecast window (or current if none)
grid_balance_w            float   pv_power_w - house_consumption_w (positive = surplus)

House
~~~~~
house_consumption_w       float   Current house load in Watts
remaining_house_demand_kwh float  Expected remaining house energy need (from forecast)

Battery
~~~~~~~
battery_available         bool    True when a battery is configured
battery_soc_percent       float   Current battery SoC in %
battery_min_reserve_percent float Minimum reserve SoC in %
battery_max_reserve_percent float Maximum reserve SoC in %
battery_capacity_kwh      float   Usable capacity in kWh
battery_energy_available_kwh float Energy above min reserve, available for discharge
battery_energy_needed_kwh float   Energy needed to reach max reserve

Vehicle
~~~~~~~
vehicle_available         bool    True when a vehicle is configured
vehicle_connected         bool    Vehicle physically connected to wallbox
vehicle_ready_to_charge   bool    Vehicle ready to accept charging
vehicle_soc_percent       float   Current vehicle SoC in %
vehicle_target_soc_percent float  User-configured target SoC in %
vehicle_capacity_kwh      float   Vehicle battery capacity in kWh
vehicle_energy_needed_kwh float   Energy required to reach target SoC
vehicle_departure_minutes float   Minutes until departure (inf if no departure set)
vehicle_max_current_a     float   Maximum charge current in A
vehicle_min_current_a     float   Minimum charge current in A
vehicle_phases            int     Preferred charge phases (1 or 3)
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from custom_components.ha_energy_manager.models.forecast import ForecastData
from custom_components.ha_energy_manager.models.sensor_data import SensorData
from custom_components.ha_energy_manager.models.state import OperatingMode

Context = dict[str, Any]

_LARGE_DURATION_MINUTES = 1e9  # "no departure set" sentinel


class ContextBuilder:
    """Builds a flat context dictionary from ``SensorData`` and ``ForecastData``.

    The context is consumed by the Rule Engine's ``ConditionEvaluator``.
    This class is stateless and thread-safe.
    """

    def build(
        self,
        sensor_data: SensorData,
        forecast_data: ForecastData,
        operating_mode: OperatingMode,
    ) -> Context:
        """Build and return the context dictionary.

        Args:
            sensor_data:    Normalised sensor readings from the Adapter.
            forecast_data:  Aggregated forecast data from the Forecast Service.
            operating_mode: Currently active operating mode.

        Returns:
            Flat ``dict[str, Any]`` with all documented context fields.
        """
        ctx: Context = {}

        # Operating mode
        ctx["operating_mode"] = operating_mode.value

        self._add_pv(ctx, sensor_data, forecast_data)
        self._add_grid(ctx, sensor_data, forecast_data)
        self._add_house(ctx, sensor_data, forecast_data)
        self._add_battery(ctx, sensor_data)
        self._add_vehicle(ctx, sensor_data)

        # Derived grid balance
        pv_w = ctx.get("pv_power_w", 0.0)
        house_w = ctx.get("house_consumption_w", 0.0)
        ctx["grid_balance_w"] = pv_w - house_w

        return ctx

    # ── Private helpers ────────────────────────────────────────────────────────

    def _add_pv(
        self, ctx: Context, sensor: SensorData, forecast: ForecastData
    ) -> None:
        ctx["pv_available"] = sensor.pv is not None
        if sensor.pv is not None:
            ctx["pv_power_w"] = sensor.pv.power_w
            ctx["pv_energy_today_kwh"] = sensor.pv.energy_today_kwh
        else:
            ctx["pv_power_w"] = 0.0
            ctx["pv_energy_today_kwh"] = 0.0

        if forecast.pv is not None:
            ctx["remaining_pv_energy_kwh"] = forecast.pv.remaining_today_kwh
            ctx["pv_forecast_uncertainty"] = forecast.pv.uncertainty
        else:
            # Rough estimate: no forecast → use only known past production
            ctx["remaining_pv_energy_kwh"] = 0.0
            ctx["pv_forecast_uncertainty"] = 1.0

    def _add_grid(
        self, ctx: Context, sensor: SensorData, forecast: ForecastData
    ) -> None:
        ctx["grid_import_w"] = sensor.grid.import_w
        ctx["grid_export_w"] = sensor.grid.export_w
        ctx["current_price_per_kwh"] = sensor.grid.current_price_per_kwh

        if forecast.price and forecast.price.time_series:
            ctx["min_price_today"] = forecast.price.min_price or sensor.grid.current_price_per_kwh
            ctx["max_price_today"] = forecast.price.max_price or sensor.grid.current_price_per_kwh
        else:
            ctx["min_price_today"] = sensor.grid.current_price_per_kwh
            ctx["max_price_today"] = sensor.grid.current_price_per_kwh

    def _add_house(
        self, ctx: Context, sensor: SensorData, forecast: ForecastData
    ) -> None:
        ctx["house_consumption_w"] = sensor.house.consumption_w
        if forecast.load is not None:
            ctx["remaining_house_demand_kwh"] = forecast.load.remaining_today_kwh
        else:
            # Conservative estimate: assume current load continues for 4 hours
            ctx["remaining_house_demand_kwh"] = (
                sensor.house.consumption_w / 1000.0 * 4.0
            )

    def _add_battery(self, ctx: Context, sensor: SensorData) -> None:
        ctx["battery_available"] = sensor.battery is not None
        if sensor.battery is None:
            ctx["battery_soc_percent"] = 0.0
            ctx["battery_min_reserve_percent"] = 0.0
            ctx["battery_max_reserve_percent"] = 100.0
            ctx["battery_capacity_kwh"] = 0.0
            ctx["battery_energy_available_kwh"] = 0.0
            ctx["battery_energy_needed_kwh"] = 0.0
            return

        bat = sensor.battery
        ctx["battery_soc_percent"] = bat.soc_percent
        ctx["battery_min_reserve_percent"] = bat.min_reserve_percent
        ctx["battery_max_reserve_percent"] = bat.max_reserve_percent
        ctx["battery_capacity_kwh"] = bat.capacity_kwh

        soc_above_min = max(bat.soc_percent - bat.min_reserve_percent, 0.0)
        ctx["battery_energy_available_kwh"] = (
            bat.capacity_kwh * soc_above_min / 100.0
        )

        soc_below_max = max(bat.max_reserve_percent - bat.soc_percent, 0.0)
        ctx["battery_energy_needed_kwh"] = (
            bat.capacity_kwh * soc_below_max / 100.0
        )

    def _add_vehicle(self, ctx: Context, sensor: SensorData) -> None:
        ctx["vehicle_available"] = sensor.vehicle is not None
        if sensor.vehicle is None:
            ctx["vehicle_connected"] = False
            ctx["vehicle_ready_to_charge"] = False
            ctx["vehicle_soc_percent"] = 0.0
            ctx["vehicle_target_soc_percent"] = 0.0
            ctx["vehicle_capacity_kwh"] = 0.0
            ctx["vehicle_energy_needed_kwh"] = 0.0
            ctx["vehicle_departure_minutes"] = _LARGE_DURATION_MINUTES
            ctx["vehicle_max_current_a"] = 0.0
            ctx["vehicle_min_current_a"] = 6.0
            ctx["vehicle_phases"] = 3
            return

        v = sensor.vehicle
        ctx["vehicle_connected"] = v.connected
        ctx["vehicle_ready_to_charge"] = v.ready_to_charge
        ctx["vehicle_soc_percent"] = v.soc_percent
        ctx["vehicle_target_soc_percent"] = v.target_soc_percent
        ctx["vehicle_capacity_kwh"] = v.capacity_kwh
        ctx["vehicle_max_current_a"] = v.max_current_a
        ctx["vehicle_min_current_a"] = v.min_current_a
        ctx["vehicle_phases"] = v.preferred_phases

        needed_soc = max(v.target_soc_percent - v.soc_percent, 0.0)
        ctx["vehicle_energy_needed_kwh"] = v.capacity_kwh * needed_soc / 100.0

        if v.departure_time is not None:
            now = datetime.now(tz=UTC)
            delta = v.departure_time - now
            ctx["vehicle_departure_minutes"] = max(delta.total_seconds() / 60.0, 0.0)
        else:
            ctx["vehicle_departure_minutes"] = _LARGE_DURATION_MINUTES
