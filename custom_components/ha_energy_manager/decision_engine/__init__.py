"""Decision Engine package.

Provides the ContextBuilder (sensor data → flat context dict) and the
DecisionEngine (context + rules → TargetState).
"""

from __future__ import annotations

from custom_components.ha_energy_manager.decision_engine.context_builder import (
    ContextBuilder,
)
from custom_components.ha_energy_manager.decision_engine.engine import DecisionEngine

__all__ = ["ContextBuilder", "DecisionEngine"]
