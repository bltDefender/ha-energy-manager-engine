"""Adapter layer package.

The Adapter layer is responsible for reading Home Assistant entities and
normalising their values into device-independent ``SensorData`` objects.
No optimisation logic is permitted in this layer.
"""

from __future__ import annotations

from custom_components.ha_energy_manager.adapter.base import AdapterProtocol
from custom_components.ha_energy_manager.adapter.home_assistant_adapter import (
    HomeAssistantAdapter,
)

__all__ = ["AdapterProtocol", "HomeAssistantAdapter"]
