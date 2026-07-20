"""Controller layer package.

The Controller layer is responsible for translating the ``TargetState``
produced by the Decision Engine into concrete device commands.

No optimisation logic is permitted in this layer.
"""

from __future__ import annotations

from custom_components.ha_energy_manager.controller.base import (
    ControllerProtocol,
    ControllerResult,
)
from custom_components.ha_energy_manager.controller.home_assistant_controller import (
    HomeAssistantController,
)

__all__ = ["ControllerProtocol", "ControllerResult", "HomeAssistantController"]
