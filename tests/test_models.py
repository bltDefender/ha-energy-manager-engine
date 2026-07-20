"""Tests for core data models."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from custom_components.ha_energy_manager.models.sensor_data import (
    BatterySensorData,
    GridSensorData,
    HouseSensorData,
    PVSensorData,
    SensorData,
    VehicleSensorData,
)
from custom_components.ha_energy_manager.models.state import (
    OperatingMode,
    OptimizationGoal,
    PriorityConfig,
)
from custom_components.ha_energy_manager.models.rule import (
    Rule,
    RuleCondition,
    RuleResult,
)
from custom_components.ha_energy_manager.models.target_state import (
    BatteryMode,
    BatteryTarget,
    WallboxMode,
    WallboxTarget,
    GridTarget,
)


class TestPVSensorData:
    def test_defaults(self) -> None:
        pv = PVSensorData(power_w=1000.0, energy_today_kwh=5.0)
        assert pv.forecast_confidence == 1.0

    def test_frozen(self) -> None:
        pv = PVSensorData(power_w=1000.0, energy_today_kwh=5.0)
        with pytest.raises(Exception):  # frozen dataclass
            pv.power_w = 2000.0  # type: ignore[misc]


class TestBatterySensorData:
    def test_defaults(self) -> None:
        bat = BatterySensorData(
            soc_percent=50.0,
            capacity_kwh=10.0,
            charge_power_max_kw=3.6,
            discharge_power_max_kw=3.6,
        )
        assert bat.efficiency == 0.95
        assert bat.min_reserve_percent == 10.0
        assert bat.max_reserve_percent == 100.0


class TestSensorData:
    def test_stale_fields_default_empty(self) -> None:
        sd = SensorData(
            grid=GridSensorData(import_w=0.0, export_w=0.0, current_price_per_kwh=0.28),
            house=HouseSensorData(consumption_w=1000.0),
            timestamp=datetime.now(tz=UTC),
        )
        assert sd.stale_fields == []
        assert sd.pv is None
        assert sd.battery is None
        assert sd.vehicle is None


class TestOperatingMode:
    def test_values(self) -> None:
        assert OperatingMode.AUTO.value == "auto"
        assert OperatingMode.MANUAL.value == "manual"

    def test_from_string(self) -> None:
        assert OperatingMode("car_priority") == OperatingMode.CAR_PRIORITY


class TestPriorityConfig:
    def test_valid(self) -> None:
        pc = PriorityConfig(
            goal=OptimizationGoal.MINIMIZE_GRID_IMPORT, weight=80
        )
        assert pc.enabled is True

    def test_invalid_weight_too_high(self) -> None:
        with pytest.raises(ValueError, match="PriorityConfig weight"):
            PriorityConfig(goal=OptimizationGoal.MINIMIZE_GRID_IMPORT, weight=101)

    def test_invalid_weight_zero(self) -> None:
        with pytest.raises(ValueError):
            PriorityConfig(goal=OptimizationGoal.MINIMIZE_GRID_IMPORT, weight=0)


class TestRule:
    def test_valid_rule(self) -> None:
        rule = Rule(
            name="test_rule",
            version="1.0.0",
            description="Test",
            priority=50,
            conditions=[
                RuleCondition(field="vehicle_connected", operator="==", value=True)
            ],
            result=RuleResult(actions={"wallbox_mode": "charge"}),
            reason="Test reason",
        )
        assert rule.name == "test_rule"
        assert rule.enabled is True

    def test_invalid_priority(self) -> None:
        with pytest.raises(ValueError, match="priority"):
            Rule(
                name="bad",
                version="1.0.0",
                description="",
                priority=101,
                conditions=[],
                result=RuleResult(actions={}),
                reason="",
            )


class TestTargetState:
    def test_battery_target_charge(self) -> None:
        bt = BatteryTarget(mode=BatteryMode.CHARGE, power_kw=3.6)
        assert bt.mode == BatteryMode.CHARGE
        assert bt.power_kw == 3.6

    def test_wallbox_target(self) -> None:
        wt = WallboxTarget(mode=WallboxMode.CHARGE, current_a=10.0, phases=3)
        assert wt.current_a == 10.0
        assert wt.phases == 3

    def test_grid_target_zero(self) -> None:
        gt = GridTarget(target_import_w=0.0)
        assert gt.target_import_w == 0.0
