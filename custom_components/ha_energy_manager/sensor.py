"""Sensor platform entry point for HA Energy Manager.

Forwards setup to the entity module.
"""

from __future__ import annotations

from custom_components.ha_energy_manager.entity.sensor import async_setup_entry

__all__ = ["async_setup_entry"]
