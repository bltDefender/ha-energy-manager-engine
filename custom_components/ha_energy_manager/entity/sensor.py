"""Sensor entities for the HA Energy Manager integration.

Each sensor entity exposes a specific value from the current ``TargetState``
and its embedded ``DecisionRecord`` to Home Assistant.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, TYPE_CHECKING

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfEnergy, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from custom_components.ha_energy_manager.const import COORDINATOR, DOMAIN
from custom_components.ha_energy_manager.coordinator import EnergyManagerCoordinator
from custom_components.ha_energy_manager.models.target_state import TargetState

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class EnergyManagerSensorDescription(SensorEntityDescription):
    """Extended entity description for Energy Manager sensors."""

    value_fn: Any = None  # Callable[[TargetState], Any]


def _battery_mode(state: TargetState) -> str | None:
    return state.battery.mode.value if state.battery else None


def _battery_power(state: TargetState) -> float | None:
    return state.battery.power_kw if state.battery else None


def _wallbox_mode(state: TargetState) -> str | None:
    return state.wallbox.mode.value if state.wallbox else None


def _wallbox_current(state: TargetState) -> float | None:
    return state.wallbox.current_a if state.wallbox else None


def _wallbox_phases(state: TargetState) -> int | None:
    return state.wallbox.phases if state.wallbox else None


def _grid_target(state: TargetState) -> float:
    return state.grid.target_import_w


def _operating_mode(state: TargetState) -> str:
    return state.operating_mode.value


def _decision_short(state: TargetState) -> str:
    return state.decision_record.explanation_short


def _decision_detail(state: TargetState) -> str:
    return state.decision_record.explanation_detail


def _rules_matched(state: TargetState) -> int:
    return state.decision_record.matched_count


def _winning_rule(state: TargetState) -> str | None:
    if state.decision_record.winning_rule:
        return state.decision_record.winning_rule.name
    return None


SENSOR_DESCRIPTIONS: tuple[EnergyManagerSensorDescription, ...] = (
    EnergyManagerSensorDescription(
        key="battery_mode",
        name="Battery Mode",
        icon="mdi:battery",
        value_fn=_battery_mode,
    ),
    EnergyManagerSensorDescription(
        key="battery_target_power",
        name="Battery Target Power",
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:battery-charging",
        value_fn=_battery_power,
    ),
    EnergyManagerSensorDescription(
        key="wallbox_mode",
        name="Wallbox Mode",
        icon="mdi:ev-station",
        value_fn=_wallbox_mode,
    ),
    EnergyManagerSensorDescription(
        key="wallbox_target_current",
        name="Wallbox Target Current",
        native_unit_of_measurement="A",
        icon="mdi:lightning-bolt",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_wallbox_current,
    ),
    EnergyManagerSensorDescription(
        key="wallbox_target_phases",
        name="Wallbox Target Phases",
        icon="mdi:numeric",
        value_fn=_wallbox_phases,
    ),
    EnergyManagerSensorDescription(
        key="grid_target_import",
        name="Grid Target Import",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:transmission-tower",
        value_fn=_grid_target,
    ),
    EnergyManagerSensorDescription(
        key="operating_mode",
        name="Operating Mode",
        icon="mdi:cog",
        value_fn=_operating_mode,
    ),
    EnergyManagerSensorDescription(
        key="decision_explanation",
        name="Decision Explanation",
        icon="mdi:text-box-outline",
        value_fn=_decision_short,
    ),
    EnergyManagerSensorDescription(
        key="decision_detail",
        name="Decision Detail",
        icon="mdi:text-box-multiple-outline",
        value_fn=_decision_detail,
        entity_registry_enabled_default=False,
    ),
    EnergyManagerSensorDescription(
        key="rules_matched",
        name="Rules Matched",
        icon="mdi:check-all",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_rules_matched,
    ),
    EnergyManagerSensorDescription(
        key="winning_rule",
        name="Winning Rule",
        icon="mdi:trophy",
        value_fn=_winning_rule,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensor entities from a config entry."""
    coordinator: EnergyManagerCoordinator = hass.data[DOMAIN][config_entry.entry_id][
        COORDINATOR
    ]
    async_add_entities(
        EnergyManagerSensor(coordinator, config_entry, description)
        for description in SENSOR_DESCRIPTIONS
    )


class EnergyManagerSensor(
    CoordinatorEntity[EnergyManagerCoordinator], SensorEntity
):
    """A sensor entity that reads from the EnergyManagerCoordinator."""

    entity_description: EnergyManagerSensorDescription

    def __init__(
        self,
        coordinator: EnergyManagerCoordinator,
        config_entry: ConfigEntry,
        description: EnergyManagerSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{config_entry.entry_id}_{description.key}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, config_entry.entry_id)},
            "name": config_entry.title,
            "manufacturer": "HA Energy Manager",
            "model": "Energy Decision Engine",
        }

    @property
    def native_value(self) -> Any:
        """Return the current value by calling the description's value function."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
