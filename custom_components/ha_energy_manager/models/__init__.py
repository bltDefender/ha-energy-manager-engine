"""Data models for the HA Energy Manager integration."""

from __future__ import annotations

from custom_components.ha_energy_manager.models.sensor_data import (
    BatterySensorData,
    GridSensorData,
    HouseSensorData,
    PVSensorData,
    SensorData,
    VehicleSensorData,
)
from custom_components.ha_energy_manager.models.forecast import (
    ForecastData,
    LoadForecast,
    LoadForecastPoint,
    PriceForecast,
    PriceForecastPoint,
    PVForecast,
    PVForecastPoint,
)
from custom_components.ha_energy_manager.models.state import (
    OperatingMode,
    OptimizationGoal,
    PriorityConfig,
)
from custom_components.ha_energy_manager.models.rule import (
    Rule,
    RuleCondition,
    RuleEvaluationResult,
    RulePackage,
    RuleResult,
)
from custom_components.ha_energy_manager.models.target_state import (
    BatteryMode,
    BatteryTarget,
    GridTarget,
    TargetState,
    WallboxMode,
    WallboxTarget,
)
from custom_components.ha_energy_manager.models.decision_result import (
    DecisionRecord,
)

__all__ = [
    "BatterySensorData",
    "GridSensorData",
    "HouseSensorData",
    "PVSensorData",
    "SensorData",
    "VehicleSensorData",
    "ForecastData",
    "LoadForecast",
    "LoadForecastPoint",
    "PriceForecast",
    "PriceForecastPoint",
    "PVForecast",
    "PVForecastPoint",
    "OperatingMode",
    "OptimizationGoal",
    "PriorityConfig",
    "Rule",
    "RuleCondition",
    "RuleEvaluationResult",
    "RulePackage",
    "RuleResult",
    "BatteryMode",
    "BatteryTarget",
    "GridTarget",
    "TargetState",
    "WallboxMode",
    "WallboxTarget",
    "DecisionRecord",
]
