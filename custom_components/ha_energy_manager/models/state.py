"""Operating-state and priority models.

These enumerations and dataclasses represent the configurable operating modes
and optimisation goal priorities of the Energy Manager.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class OperatingMode(str, Enum):
    """High-level operating mode selected by the user.

    The mode influences how the Rule Engine evaluates the active rule set.
    """

    AUTO = "auto"
    """Fully automatic mode – the engine selects the optimal strategy."""

    CAR_PRIORITY = "car_priority"
    """Vehicle charging is prioritised over battery storage."""

    BATTERY_PRIORITY = "battery_priority"
    """Battery storage is prioritised over vehicle charging."""

    COST_OPTIMIZATION = "cost_optimization"
    """Dynamic-tariff optimisation: charge at cheapest hours."""

    DEPARTURE_MODE = "departure_mode"
    """Ensure target SoC is reached before the configured departure time."""

    CONSERVATIVE = "conservative"
    """Conservative mode: prefer safety margins, avoid grid import."""

    MANUAL = "manual"
    """Manual mode: engine outputs no commands; controller stays passive."""


class OptimizationGoal(str, Enum):
    """Individual optimisation goals with configurable priorities.

    The goals are evaluated by the Decision Engine according to their
    relative weights configured by the user.
    """

    ENSURE_HOUSE_SUPPLY = "ensure_house_supply"
    """Always ensure the house load is fully covered – highest default priority."""

    MINIMIZE_GRID_IMPORT = "minimize_grid_import"
    """Reduce grid imports as much as possible."""

    MAXIMIZE_SELF_CONSUMPTION = "maximize_self_consumption"
    """Use as much own PV energy on-site as possible."""

    MINIMIZE_COST = "minimize_cost"
    """Minimise electricity cost, leveraging dynamic tariff data."""

    OPTIMIZE_BATTERY = "optimize_battery"
    """Use the home battery storage optimally."""

    CHARGE_VEHICLE = "charge_vehicle"
    """Ensure the vehicle reaches its target SoC in time."""

    MINIMIZE_GRID_EXPORT = "minimize_grid_export"
    """Avoid feed-in to the grid where possible."""


@dataclass
class PriorityConfig:
    """User-configured weight for a single optimisation goal.

    Higher weight means higher priority when conflicts between goals arise.
    Goals with ``enabled=False`` are ignored by the Rule Engine.
    """

    goal: OptimizationGoal
    weight: int
    """Priority weight [1, 100].  Higher value = more important."""

    enabled: bool = True
    """Whether this goal is currently active."""

    def __post_init__(self) -> None:
        if not (1 <= self.weight <= 100):
            raise ValueError(
                f"PriorityConfig weight must be in [1, 100], got {self.weight}"
            )
