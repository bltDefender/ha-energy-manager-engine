"""Select entity for operating mode in the HA Energy Manager integration.

Allows the user to change the operating mode directly from the HA dashboard.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from custom_components.ha_energy_manager.const import (
    COORDINATOR,
    DOMAIN,
    OPERATING_MODES,
)
from custom_components.ha_energy_manager.coordinator import EnergyManagerCoordinator
from custom_components.ha_energy_manager.models.state import OperatingMode

_LOGGER = logging.getLogger(__name__)

_OPERATING_MODE_DESCRIPTION = SelectEntityDescription(
    key="operating_mode_select",
    name="Operating Mode",
    icon="mdi:cog-outline",
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the operating mode select entity."""
    coordinator: EnergyManagerCoordinator = hass.data[DOMAIN][config_entry.entry_id][
        COORDINATOR
    ]
    async_add_entities(
        [OperatingModeSelectEntity(coordinator, config_entry)]
    )


class OperatingModeSelectEntity(
    CoordinatorEntity[EnergyManagerCoordinator], SelectEntity
):
    """Select entity for choosing the Energy Manager operating mode."""

    entity_description = _OPERATING_MODE_DESCRIPTION

    def __init__(
        self,
        coordinator: EnergyManagerCoordinator,
        config_entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{config_entry.entry_id}_operating_mode_select"
        self._attr_options = OPERATING_MODES
        self._attr_device_info = {
            "identifiers": {(DOMAIN, config_entry.entry_id)},
            "name": config_entry.title,
            "manufacturer": "HA Energy Manager",
            "model": "Energy Decision Engine",
        }

    @property
    def current_option(self) -> str:
        """Return the currently active operating mode."""
        return self.coordinator.operating_mode.value

    async def async_select_option(self, option: str) -> None:
        """Change the operating mode and trigger a coordinator refresh."""
        try:
            new_mode = OperatingMode(option)
        except ValueError:
            _LOGGER.warning("Unknown operating mode selected: '%s'", option)
            return

        self.coordinator.update_operating_mode(new_mode)
        await self.coordinator.async_request_refresh()
        _LOGGER.info("Operating mode changed to '%s'", option)
