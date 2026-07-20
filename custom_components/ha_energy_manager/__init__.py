"""HA Energy Manager integration.

Home Assistant Energy Decision Engine (HA-EDE)

A fully modular, forecast-based energy management integration for Home Assistant.
Supports PV systems, battery storage, electric vehicles and dynamic electricity prices.

Architecture
------------
Adapter → Forecast Engine → Rule Engine → Decision Engine → Controller → Devices

The Decision Engine never controls devices directly.
It computes a complete target state (Soll-Zustand) that is exclusively
executed by the Controller layer.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from custom_components.ha_energy_manager.const import COORDINATOR, DOMAIN

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

# HA Platform literals – avoid importing homeassistant at module level so that
# core modules can be imported and tested without a full HA installation.
_PLATFORMS: list[str] = ["sensor", "select"]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up HA Energy Manager from a config entry."""
    from custom_components.ha_energy_manager.coordinator import EnergyManagerCoordinator

    coordinator = EnergyManagerCoordinator(hass, entry)

    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {
        COORDINATOR: coordinator,
    }

    await hass.config_entries.async_forward_entry_setups(entry, _PLATFORMS)

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    _LOGGER.info(
        "HA Energy Manager '%s' set up successfully (entry_id=%s)",
        entry.title,
        entry.entry_id,
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry and clean up resources."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, _PLATFORMS)

    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        _LOGGER.info(
            "HA Energy Manager '%s' unloaded (entry_id=%s)",
            entry.title,
            entry.entry_id,
        )

    return unload_ok


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Handle options update by reloading the config entry."""
    await hass.config_entries.async_reload(entry.entry_id)
