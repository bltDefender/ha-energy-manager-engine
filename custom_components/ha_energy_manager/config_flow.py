"""Config Flow and Options Flow for the HA Energy Manager integration.

Provides a multi-step configuration wizard covering:
  Step 1: Basic settings (name, update interval)
  Step 2: Sensor entities (PV, grid, house)
  Step 3: Battery settings (optional)
  Step 4: Vehicle / wallbox settings (optional)
  Step 5: Forecast provider
  Step 6: Controller type and operating mode

Options Flow allows reconfiguring all settings after initial setup.
"""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from custom_components.ha_energy_manager.const import (
    CONF_BATTERY_CAPACITY_KWH,
    CONF_BATTERY_EFFICIENCY,
    CONF_BATTERY_MAX_CHARGE_KW,
    CONF_BATTERY_MAX_DISCHARGE_KW,
    CONF_BATTERY_MIN_RESERVE_PERCENT,
    CONF_BATTERY_SOC_ENTITY,
    CONF_CONTROLLER_TYPE,
    CONF_FORECAST_PROVIDER,
    CONF_FORECAST_SOLAR_AZ,
    CONF_FORECAST_SOLAR_DEC,
    CONF_FORECAST_SOLAR_KWP,
    CONF_FORECAST_SOLAR_LAT,
    CONF_FORECAST_SOLAR_LON,
    CONF_GRID_EXPORT_ENTITY,
    CONF_GRID_IMPORT_ENTITY,
    CONF_GRID_PRICE_ENTITY,
    CONF_HOUSE_CONSUMPTION_ENTITY,
    CONF_OPERATING_MODE,
    CONF_PV_ENERGY_TODAY_ENTITY,
    CONF_PV_POWER_ENTITY,
    CONF_SOLCAST_API_KEY,
    CONF_SOLCAST_RESOURCE_ID,
    CONF_UPDATE_INTERVAL,
    CONF_VEHICLE_CAPACITY_KWH,
    CONF_VEHICLE_CONNECTED_ENTITY,
    CONF_VEHICLE_MAX_CURRENT_A,
    CONF_VEHICLE_MIN_CURRENT_A,
    CONF_VEHICLE_PHASES,
    CONF_VEHICLE_SOC_ENTITY,
    CONF_VEHICLE_TARGET_SOC_ENTITY,
    CONF_WALLBOX_CURRENT_ENTITY,
    CONF_WALLBOX_SWITCH_ENTITY,
    CONTROLLER_TYPES,
    DEFAULT_BATTERY_EFFICIENCY,
    DEFAULT_BATTERY_MIN_RESERVE_PERCENT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_VEHICLE_MAX_CURRENT_A,
    DEFAULT_VEHICLE_MIN_CURRENT_A,
    DEFAULT_VEHICLE_PHASES,
    DOMAIN,
    FORECAST_PROVIDER_FORECAST_SOLAR,
    FORECAST_PROVIDER_NONE,
    FORECAST_PROVIDER_SOLCAST,
    FORECAST_PROVIDERS,
    OPERATING_MODE_AUTO,
    OPERATING_MODES,
)

_LOGGER = logging.getLogger(__name__)

_ENTITY_SELECTOR = selector.EntitySelector(selector.EntitySelectorConfig())
_NUMBER_SELECTOR = selector.NumberSelector(
    selector.NumberSelectorConfig(mode=selector.NumberSelectorMode.BOX)
)


def _schema_basic(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required("name", default=defaults.get("name", "HA Energy Manager")): selector.TextSelector(
                selector.TextSelectorConfig()
            ),
            vol.Required(
                CONF_UPDATE_INTERVAL,
                default=defaults.get(CONF_UPDATE_INTERVAL, DEFAULT_SCAN_INTERVAL),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=10, max=3600, step=10, mode=selector.NumberSelectorMode.BOX
                )
            ),
        }
    )


def _schema_sensors(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Optional(
                CONF_PV_POWER_ENTITY,
                default=defaults.get(CONF_PV_POWER_ENTITY, ""),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(device_class="power")
            ),
            vol.Optional(
                CONF_PV_ENERGY_TODAY_ENTITY,
                default=defaults.get(CONF_PV_ENERGY_TODAY_ENTITY, ""),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(device_class="energy")
            ),
            vol.Required(
                CONF_GRID_IMPORT_ENTITY,
                default=defaults.get(CONF_GRID_IMPORT_ENTITY, ""),
            ): _ENTITY_SELECTOR,
            vol.Required(
                CONF_GRID_EXPORT_ENTITY,
                default=defaults.get(CONF_GRID_EXPORT_ENTITY, ""),
            ): _ENTITY_SELECTOR,
            vol.Optional(
                CONF_GRID_PRICE_ENTITY,
                default=defaults.get(CONF_GRID_PRICE_ENTITY, ""),
            ): _ENTITY_SELECTOR,
            vol.Required(
                CONF_HOUSE_CONSUMPTION_ENTITY,
                default=defaults.get(CONF_HOUSE_CONSUMPTION_ENTITY, ""),
            ): _ENTITY_SELECTOR,
        }
    )


def _schema_battery(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Optional(
                CONF_BATTERY_SOC_ENTITY,
                default=defaults.get(CONF_BATTERY_SOC_ENTITY, ""),
            ): _ENTITY_SELECTOR,
            vol.Optional(
                CONF_BATTERY_CAPACITY_KWH,
                default=defaults.get(CONF_BATTERY_CAPACITY_KWH, 10.0),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=1000, step=0.1, mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="kWh",
                )
            ),
            vol.Optional(
                CONF_BATTERY_MAX_CHARGE_KW,
                default=defaults.get(CONF_BATTERY_MAX_CHARGE_KW, 3.6),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=50, step=0.1, mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="kW",
                )
            ),
            vol.Optional(
                CONF_BATTERY_MAX_DISCHARGE_KW,
                default=defaults.get(CONF_BATTERY_MAX_DISCHARGE_KW, 3.6),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=50, step=0.1, mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="kW",
                )
            ),
            vol.Optional(
                CONF_BATTERY_EFFICIENCY,
                default=defaults.get(CONF_BATTERY_EFFICIENCY, DEFAULT_BATTERY_EFFICIENCY),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0.5, max=1.0, step=0.01, mode=selector.NumberSelectorMode.BOX
                )
            ),
            vol.Optional(
                CONF_BATTERY_MIN_RESERVE_PERCENT,
                default=defaults.get(
                    CONF_BATTERY_MIN_RESERVE_PERCENT, DEFAULT_BATTERY_MIN_RESERVE_PERCENT
                ),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=100, step=1, mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="%",
                )
            ),
        }
    )


def _schema_vehicle(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Optional(
                CONF_VEHICLE_CONNECTED_ENTITY,
                default=defaults.get(CONF_VEHICLE_CONNECTED_ENTITY, ""),
            ): _ENTITY_SELECTOR,
            vol.Optional(
                CONF_VEHICLE_SOC_ENTITY,
                default=defaults.get(CONF_VEHICLE_SOC_ENTITY, ""),
            ): _ENTITY_SELECTOR,
            vol.Optional(
                CONF_VEHICLE_TARGET_SOC_ENTITY,
                default=defaults.get(CONF_VEHICLE_TARGET_SOC_ENTITY, ""),
            ): _ENTITY_SELECTOR,
            vol.Optional(
                CONF_VEHICLE_CAPACITY_KWH,
                default=defaults.get(CONF_VEHICLE_CAPACITY_KWH, 50.0),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=250, step=0.5, mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="kWh",
                )
            ),
            vol.Optional(
                CONF_VEHICLE_MAX_CURRENT_A,
                default=defaults.get(CONF_VEHICLE_MAX_CURRENT_A, DEFAULT_VEHICLE_MAX_CURRENT_A),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=6, max=63, step=1, mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="A",
                )
            ),
            vol.Optional(
                CONF_VEHICLE_MIN_CURRENT_A,
                default=defaults.get(CONF_VEHICLE_MIN_CURRENT_A, DEFAULT_VEHICLE_MIN_CURRENT_A),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=6, max=63, step=1, mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="A",
                )
            ),
            vol.Optional(
                CONF_VEHICLE_PHASES,
                default=defaults.get(CONF_VEHICLE_PHASES, DEFAULT_VEHICLE_PHASES),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(options=["1", "3"])
            ),
            vol.Optional(
                CONF_WALLBOX_SWITCH_ENTITY,
                default=defaults.get(CONF_WALLBOX_SWITCH_ENTITY, ""),
            ): _ENTITY_SELECTOR,
            vol.Optional(
                CONF_WALLBOX_CURRENT_ENTITY,
                default=defaults.get(CONF_WALLBOX_CURRENT_ENTITY, ""),
            ): _ENTITY_SELECTOR,
        }
    )


def _schema_forecast(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_FORECAST_PROVIDER,
                default=defaults.get(CONF_FORECAST_PROVIDER, FORECAST_PROVIDER_NONE),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(options=FORECAST_PROVIDERS)
            ),
            vol.Optional(
                CONF_SOLCAST_API_KEY,
                default=defaults.get(CONF_SOLCAST_API_KEY, ""),
            ): selector.TextSelector(selector.TextSelectorConfig()),
            vol.Optional(
                CONF_SOLCAST_RESOURCE_ID,
                default=defaults.get(CONF_SOLCAST_RESOURCE_ID, ""),
            ): selector.TextSelector(selector.TextSelectorConfig()),
            vol.Optional(
                CONF_FORECAST_SOLAR_LAT,
                default=defaults.get(CONF_FORECAST_SOLAR_LAT, 0.0),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=-90, max=90, step=0.0001, mode=selector.NumberSelectorMode.BOX
                )
            ),
            vol.Optional(
                CONF_FORECAST_SOLAR_LON,
                default=defaults.get(CONF_FORECAST_SOLAR_LON, 0.0),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=-180, max=180, step=0.0001, mode=selector.NumberSelectorMode.BOX
                )
            ),
            vol.Optional(
                CONF_FORECAST_SOLAR_DEC,
                default=defaults.get(CONF_FORECAST_SOLAR_DEC, 30.0),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=90, step=1, mode=selector.NumberSelectorMode.BOX
                )
            ),
            vol.Optional(
                CONF_FORECAST_SOLAR_AZ,
                default=defaults.get(CONF_FORECAST_SOLAR_AZ, 0.0),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=-180, max=180, step=1, mode=selector.NumberSelectorMode.BOX
                )
            ),
            vol.Optional(
                CONF_FORECAST_SOLAR_KWP,
                default=defaults.get(CONF_FORECAST_SOLAR_KWP, 0.0),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=100, step=0.1, mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="kWp",
                )
            ),
        }
    )


def _schema_advanced(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_CONTROLLER_TYPE,
                default=defaults.get(CONF_CONTROLLER_TYPE, CONTROLLER_TYPES[0]),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(options=CONTROLLER_TYPES)
            ),
            vol.Required(
                CONF_OPERATING_MODE,
                default=defaults.get(CONF_OPERATING_MODE, OPERATING_MODE_AUTO),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(options=OPERATING_MODES)
            ),
        }
    )


class EnergyManagerConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Multi-step config flow for HA Energy Manager."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Step 1: Basic settings."""
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_sensors()

        return self.async_show_form(
            step_id="user",
            data_schema=_schema_basic(self._data),
        )

    async def async_step_sensors(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Step 2: Sensor entity assignment."""
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_battery()

        return self.async_show_form(
            step_id="sensors",
            data_schema=_schema_sensors(self._data),
        )

    async def async_step_battery(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Step 3: Battery configuration (optional)."""
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_vehicle()

        return self.async_show_form(
            step_id="battery",
            data_schema=_schema_battery(self._data),
        )

    async def async_step_vehicle(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Step 4: Vehicle / wallbox configuration (optional)."""
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_forecast()

        return self.async_show_form(
            step_id="vehicle",
            data_schema=_schema_vehicle(self._data),
        )

    async def async_step_forecast(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Step 5: Forecast provider selection."""
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_advanced()

        return self.async_show_form(
            step_id="forecast",
            data_schema=_schema_forecast(self._data),
        )

    async def async_step_advanced(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Step 6: Controller type and operating mode."""
        if user_input is not None:
            self._data.update(user_input)
            title = self._data.get("name", "HA Energy Manager")
            return self.async_create_entry(title=title, data=self._data)

        return self.async_show_form(
            step_id="advanced",
            data_schema=_schema_advanced(self._data),
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> EnergyManagerOptionsFlow:
        return EnergyManagerOptionsFlow(config_entry)


class EnergyManagerOptionsFlow(config_entries.OptionsFlow):
    """Options flow for reconfiguring an existing entry."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._config_entry = config_entry
        self._data: dict[str, Any] = {
            **config_entry.data,
            **config_entry.options,
        }

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Show the options form."""
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_battery()

        return self.async_show_form(
            step_id="init",
            data_schema=_schema_sensors(self._data),
        )

    async def async_step_battery(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_vehicle()

        return self.async_show_form(
            step_id="battery",
            data_schema=_schema_battery(self._data),
        )

    async def async_step_vehicle(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_forecast()

        return self.async_show_form(
            step_id="vehicle",
            data_schema=_schema_vehicle(self._data),
        )

    async def async_step_forecast(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_advanced()

        return self.async_show_form(
            step_id="forecast",
            data_schema=_schema_forecast(self._data),
        )

    async def async_step_advanced(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        if user_input is not None:
            self._data.update(user_input)
            return self.async_create_entry(title="", data=self._data)

        return self.async_show_form(
            step_id="advanced",
            data_schema=_schema_advanced(self._data),
        )
