"""Target-state (Soll-Zustand) data models.

The ``TargetState`` is the **sole output** of the Decision Engine.
It describes the desired state of every connected device in device-independent
terms.  The Controller layer is responsible for translating these targets
into actual device commands.

The Decision Engine never issues device commands directly.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from custom_components.ha_energy_manager.models.decision_result import (
        DecisionRecord,
    )
    from custom_components.ha_energy_manager.models.state import OperatingMode


class BatteryMode(str, Enum):
    """Desired operating mode of the home battery storage."""

    CHARGE = "charge"
    """Charge the battery (draw power from grid or PV)."""

    DISCHARGE = "discharge"
    """Discharge the battery to cover house load or vehicle charging."""

    IDLE = "idle"
    """Keep the battery at its current SoC – no active charge or discharge."""


class WallboxMode(str, Enum):
    """Desired operating mode of the wallbox / EV charger."""

    CHARGE = "charge"
    """Allow charging at the specified current."""

    STOP = "stop"
    """Pause charging (may keep the vehicle connected)."""


@dataclass(frozen=True)
class BatteryTarget:
    """Desired state for the home battery storage."""

    mode: BatteryMode
    """Target operating mode."""

    power_kw: float
    """Target charge (positive) or discharge (negative) power in kW.
    Zero when mode is ``IDLE``.
    """


@dataclass(frozen=True)
class WallboxTarget:
    """Desired state for the wallbox / EV charger."""

    mode: WallboxMode
    """Target operating mode."""

    current_a: float
    """Target charge current in Ampere.  Valid range: 6 A – vehicle max."""

    phases: int
    """Target number of AC phases (1 or 3)."""


@dataclass(frozen=True)
class GridTarget:
    """Desired grid import target for the overall system.

    A target of 0 W means the engine aims for full self-sufficiency.
    A positive value indicates that a limited grid draw is acceptable.
    """

    target_import_w: float
    """Desired grid import power in Watts."""


@dataclass
class TargetState:
    """Complete desired state of the energy system (Soll-Zustand).

    This is the primary output of the Decision Engine.
    It is device-independent and protocol-independent.

    The Controller layer translates this into concrete device commands.
    The Decision Engine never interacts with devices directly.
    """

    grid: GridTarget
    operating_mode: OperatingMode
    decision_record: DecisionRecord
    timestamp: datetime

    battery: BatteryTarget | None = None
    """Desired battery state.  None when no battery is configured."""

    wallbox: WallboxTarget | None = None
    """Desired wallbox state.  None when no vehicle / wallbox is configured."""
