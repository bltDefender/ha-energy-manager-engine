"""Tests for the Decision Engine, ContextBuilder and ForecastService."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from custom_components.ha_energy_manager.decision_engine.context_builder import (
    ContextBuilder,
)
from custom_components.ha_energy_manager.decision_engine.engine import DecisionEngine
from custom_components.ha_energy_manager.models.forecast import (
    ForecastData,
    PVForecast,
    PVForecastPoint,
)
from custom_components.ha_energy_manager.models.rule import (
    Rule,
    RuleCondition,
    RuleResult,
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
from custom_components.ha_energy_manager.models.target_state import (
    BatteryMode,
    WallboxMode,
)
from custom_components.ha_energy_manager.rule_engine.engine import RuleEngine


def _now() -> datetime:
    return datetime(2024, 6, 15, 12, 0, 0, tzinfo=UTC)


def _sensor_data(
    pv_power=5000.0,
    house_load=2000.0,
    battery_soc=50.0,
    vehicle_connected=True,
    vehicle_soc=30.0,
) -> SensorData:
    return SensorData(
        pv=PVSensorData(power_w=pv_power, energy_today_kwh=15.0),
        grid=GridSensorData(import_w=0.0, export_w=1000.0, current_price_per_kwh=0.28),
        house=HouseSensorData(consumption_w=house_load),
        battery=BatterySensorData(
            soc_percent=battery_soc,
            capacity_kwh=10.0,
            charge_power_max_kw=3.6,
            discharge_power_max_kw=3.6,
        ),
        vehicle=VehicleSensorData(
            connected=vehicle_connected,
            ready_to_charge=vehicle_connected,
            soc_percent=vehicle_soc,
            target_soc_percent=80.0,
            capacity_kwh=60.0,
            max_current_a=16.0,
        ),
        timestamp=_now(),
    )


def _forecast(remaining_pv=20.0) -> ForecastData:
    return ForecastData(
        timestamp=_now(),
        pv=PVForecast(
            remaining_today_kwh=remaining_pv,
            uncertainty=0.2,
            time_series=[PVForecastPoint(timestamp=_now(), power_w=5000.0)],
            provider="test",
        ),
    )


class TestContextBuilder:
    def setup_method(self) -> None:
        self.builder = ContextBuilder()

    def test_basic_fields_present(self) -> None:
        ctx = self.builder.build(_sensor_data(), _forecast(), OperatingMode.AUTO)
        assert "pv_power_w" in ctx
        assert "house_consumption_w" in ctx
        assert "vehicle_connected" in ctx
        assert "battery_soc_percent" in ctx

    def test_grid_balance_computed(self) -> None:
        ctx = self.builder.build(_sensor_data(pv_power=5000, house_load=2000), _forecast(), OperatingMode.AUTO)
        assert ctx["grid_balance_w"] == pytest.approx(3000.0)

    def test_operating_mode_set(self) -> None:
        ctx = self.builder.build(_sensor_data(), _forecast(), OperatingMode.CAR_PRIORITY)
        assert ctx["operating_mode"] == "car_priority"

    def test_battery_energy_available(self) -> None:
        # SoC=50%, min_reserve=10%, capacity=10 kWh → available = (50-10)/100 * 10 = 4 kWh
        ctx = self.builder.build(_sensor_data(battery_soc=50.0), _forecast(), OperatingMode.AUTO)
        assert ctx["battery_energy_available_kwh"] == pytest.approx(4.0)

    def test_vehicle_energy_needed(self) -> None:
        # SoC=30%, target=80%, capacity=60 kWh → needed = 50/100 * 60 = 30 kWh
        ctx = self.builder.build(_sensor_data(vehicle_soc=30.0), _forecast(), OperatingMode.AUTO)
        assert ctx["vehicle_energy_needed_kwh"] == pytest.approx(30.0)

    def test_no_pv_sensor(self) -> None:
        sd = SensorData(
            grid=GridSensorData(import_w=500.0, export_w=0.0, current_price_per_kwh=0.30),
            house=HouseSensorData(consumption_w=1500.0),
            timestamp=_now(),
        )
        ctx = self.builder.build(sd, _forecast(0.0), OperatingMode.AUTO)
        assert ctx["pv_available"] is False
        assert ctx["pv_power_w"] == 0.0

    def test_no_battery_sensor(self) -> None:
        sd = SensorData(
            grid=GridSensorData(import_w=0.0, export_w=0.0, current_price_per_kwh=0.28),
            house=HouseSensorData(consumption_w=1000.0),
            timestamp=_now(),
        )
        ctx = self.builder.build(sd, _forecast(), OperatingMode.AUTO)
        assert ctx["battery_available"] is False
        assert ctx["battery_energy_available_kwh"] == 0.0

    def test_high_uncertainty_when_no_forecast(self) -> None:
        empty_forecast = ForecastData(timestamp=_now())
        ctx = self.builder.build(_sensor_data(), empty_forecast, OperatingMode.AUTO)
        assert ctx["pv_forecast_uncertainty"] == 1.0
        assert ctx["remaining_pv_energy_kwh"] == 0.0


class TestDecisionEngine:
    def setup_method(self) -> None:
        self.engine = DecisionEngine(
            rule_engine=RuleEngine(),
            context_builder=ContextBuilder(),
        )

    def _rule(self, name: str, priority: int, conditions: list, actions: dict, reason: str = "reason") -> Rule:
        return Rule(
            name=name,
            version="1.0.0",
            description="",
            priority=priority,
            conditions=conditions,
            result=RuleResult(actions=actions),
            reason=reason,
        )

    def test_manual_mode_returns_empty_targets(self) -> None:
        state = self.engine.compute(
            sensor_data=_sensor_data(),
            forecast_data=_forecast(),
            rules=[],
            operating_mode=OperatingMode.MANUAL,
        )
        assert state.battery is None
        assert state.wallbox is None
        assert state.operating_mode == OperatingMode.MANUAL

    def test_no_rules_no_targets(self) -> None:
        state = self.engine.compute(
            sensor_data=_sensor_data(),
            forecast_data=_forecast(),
            rules=[],
            operating_mode=OperatingMode.AUTO,
        )
        # No rules → defaults applied
        assert state.decision_record.winning_rule is None

    def test_vehicle_charge_rule_fires(self) -> None:
        rule = self._rule(
            "charge_vehicle",
            70,
            conditions=[
                RuleCondition(field="vehicle_connected", operator="==", value=True),
                RuleCondition(field="vehicle_ready_to_charge", operator="==", value=True),
                RuleCondition(field="vehicle_energy_needed_kwh", operator=">", value=0.0),
            ],
            actions={"wallbox_mode": "charge", "wallbox_current_a": "auto"},
            reason="PV surplus – charge vehicle",
        )
        state = self.engine.compute(
            sensor_data=_sensor_data(),
            forecast_data=_forecast(),
            rules=[rule],
            operating_mode=OperatingMode.AUTO,
        )
        assert state.wallbox is not None
        assert state.wallbox.mode == WallboxMode.CHARGE

    def test_vehicle_not_connected_no_wallbox(self) -> None:
        rule = self._rule(
            "charge_vehicle",
            70,
            conditions=[
                RuleCondition(field="vehicle_connected", operator="==", value=True),
            ],
            actions={"wallbox_mode": "charge"},
            reason="charge vehicle",
        )
        state = self.engine.compute(
            sensor_data=_sensor_data(vehicle_connected=False),
            forecast_data=_forecast(),
            rules=[rule],
            operating_mode=OperatingMode.AUTO,
        )
        # rule does not match; vehicle not connected → no wallbox target
        assert state.wallbox is None

    def test_battery_charge_rule_fires(self) -> None:
        rule = self._rule(
            "charge_battery",
            60,
            conditions=[
                RuleCondition(field="battery_available", operator="==", value=True),
                RuleCondition(field="grid_balance_w", operator=">", value=500.0),
            ],
            actions={"battery_mode": "charge", "battery_power_kw": "auto"},
            reason="PV surplus – charge battery",
        )
        state = self.engine.compute(
            sensor_data=_sensor_data(pv_power=5000, house_load=2000),
            forecast_data=_forecast(),
            rules=[rule],
            operating_mode=OperatingMode.AUTO,
        )
        assert state.battery is not None
        assert state.battery.mode == BatteryMode.CHARGE

    def test_decision_record_audit_trail(self) -> None:
        rule = self._rule(
            "audit_test",
            50,
            conditions=[RuleCondition(field="battery_available", operator="==", value=True)],
            actions={"battery_mode": "idle"},
            reason="Keep battery idle",
        )
        state = self.engine.compute(
            sensor_data=_sensor_data(),
            forecast_data=_forecast(),
            rules=[rule],
            operating_mode=OperatingMode.AUTO,
        )
        record = state.decision_record
        assert record.evaluated_count == 1
        assert record.matched_count == 1
        assert record.winning_rule is not None
        assert record.explanation_short != ""
        assert record.explanation_detail != ""
        assert "battery_soc_percent" in record.input_summary

    def test_explanation_short_no_match(self) -> None:
        rule = self._rule(
            "never_match",
            50,
            conditions=[RuleCondition(field="vehicle_connected", operator="==", value=False)],
            actions={},
        )
        state = self.engine.compute(
            sensor_data=_sensor_data(vehicle_connected=True),
            forecast_data=_forecast(),
            rules=[rule],
            operating_mode=OperatingMode.AUTO,
        )
        assert "Kein" in state.decision_record.explanation_short or state.decision_record.winning_rule is None
