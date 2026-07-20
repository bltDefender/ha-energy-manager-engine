"""DataUpdateCoordinator for the HA Energy Manager integration.

Orchestrates one complete decision cycle:
1. Read sensor data via Adapter
2. Fetch forecasts via ForecastService
3. Evaluate rules via Rule Engine (called inside Decision Engine)
4. Compute TargetState via Decision Engine
5. Apply TargetState via Controller
6. Provide data to HA entities

The Coordinator is the central wiring point.  All components are
injected, keeping each layer independently testable.
"""

from __future__ import annotations

import logging
from datetime import timedelta
from pathlib import Path
from typing import Any, TYPE_CHECKING

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from custom_components.ha_energy_manager.adapter.home_assistant_adapter import (
    HomeAssistantAdapter,
)
from custom_components.ha_energy_manager.const import (
    CONF_CONTROLLER_TYPE,
    CONF_FORECAST_PROVIDER,
    CONF_FORECAST_SOLAR_AZ,
    CONF_FORECAST_SOLAR_DEC,
    CONF_FORECAST_SOLAR_KWP,
    CONF_FORECAST_SOLAR_LAT,
    CONF_FORECAST_SOLAR_LON,
    CONF_OPERATING_MODE,
    CONF_RULES_DIR,
    CONF_SOLCAST_API_KEY,
    CONF_SOLCAST_RESOURCE_ID,
    CONTROLLER_TYPE_HA_SERVICES,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    FORECAST_PROVIDER_FORECAST_SOLAR,
    FORECAST_PROVIDER_SOLCAST,
    OPERATING_MODE_AUTO,
)
from custom_components.ha_energy_manager.controller.home_assistant_controller import (
    HomeAssistantController,
)
from custom_components.ha_energy_manager.decision_engine.context_builder import (
    ContextBuilder,
)
from custom_components.ha_energy_manager.decision_engine.engine import DecisionEngine
from custom_components.ha_energy_manager.forecast.fallback import (
    FallbackForecastProvider,
)
from custom_components.ha_energy_manager.forecast.forecast_solar import (
    ForecastSolarProvider,
)
from custom_components.ha_energy_manager.forecast.service import ForecastService
from custom_components.ha_energy_manager.forecast.solcast import SolcastForecastProvider
from custom_components.ha_energy_manager.models.state import OperatingMode
from custom_components.ha_energy_manager.models.target_state import TargetState
from custom_components.ha_energy_manager.rule_engine.engine import RuleEngine
from custom_components.ha_energy_manager.rule_engine.loader import RuleLoader

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


class EnergyManagerCoordinator(DataUpdateCoordinator[TargetState]):
    """Central coordinator for one HA Energy Manager config entry.

    Creates and wires all components, then executes a full decision cycle
    on every update interval.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
    ) -> None:
        config = {**entry.data, **entry.options}
        scan_interval = int(config.get("update_interval", DEFAULT_SCAN_INTERVAL))

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )

        self._config = config
        self._entry = entry

        # Wiring – all components created with dependency injection
        self._adapter = HomeAssistantAdapter(hass, config)
        self._forecast_service = self._build_forecast_service(hass, config)
        self._decision_engine = DecisionEngine(
            rule_engine=RuleEngine(),
            context_builder=ContextBuilder(),
        )
        self._controller = HomeAssistantController(hass, config)
        self._rule_loader = RuleLoader()
        self._rules = self._load_rules(config)

    def _build_forecast_service(
        self, hass: HomeAssistant, config: dict[str, Any]
    ) -> ForecastService:
        """Build the ForecastService with the configured provider(s)."""
        from homeassistant.helpers.aiohttp_client import async_get_clientsession

        session = async_get_clientsession(hass)
        providers: list[Any] = []

        provider_id = config.get(CONF_FORECAST_PROVIDER, "")

        if provider_id == FORECAST_PROVIDER_SOLCAST:
            api_key = config.get(CONF_SOLCAST_API_KEY, "")
            resource_id = config.get(CONF_SOLCAST_RESOURCE_ID, "")
            if api_key and resource_id:
                providers.append(
                    SolcastForecastProvider(
                        api_key=api_key,
                        resource_id=resource_id,
                        session=session,
                    )
                )
            else:
                _LOGGER.warning(
                    "Solcast provider configured but api_key or resource_id is missing"
                )

        elif provider_id == FORECAST_PROVIDER_FORECAST_SOLAR:
            try:
                providers.append(
                    ForecastSolarProvider(
                        lat=float(config[CONF_FORECAST_SOLAR_LAT]),
                        lon=float(config[CONF_FORECAST_SOLAR_LON]),
                        dec=float(config[CONF_FORECAST_SOLAR_DEC]),
                        az=float(config[CONF_FORECAST_SOLAR_AZ]),
                        kwp=float(config[CONF_FORECAST_SOLAR_KWP]),
                        session=session,
                    )
                )
            except (KeyError, ValueError) as exc:
                _LOGGER.warning(
                    "Forecast.Solar configuration incomplete: %s", exc
                )

        if not providers:
            _LOGGER.info(
                "No forecast provider configured – using fallback (zero forecast)"
            )
            providers.append(FallbackForecastProvider())

        return ForecastService(providers=providers)

    def _load_rules(self, config: dict[str, Any]) -> list[Any]:
        """Load rules from the built-in rules directory and any custom path."""
        builtin_rules_dir = Path(__file__).parent / "rules"
        packages = self._rule_loader.load_directory(builtin_rules_dir)

        custom_rules_dir = config.get(CONF_RULES_DIR)
        if custom_rules_dir:
            custom_path = Path(custom_rules_dir)
            packages.extend(self._rule_loader.load_directory(custom_path))

        rules = RuleLoader.collect_enabled_rules(packages)
        _LOGGER.info("Loaded %d enabled rule(s) for this entry", len(rules))
        return rules

    @property
    def operating_mode(self) -> OperatingMode:
        """Return the currently active operating mode."""
        mode_str = self._config.get(CONF_OPERATING_MODE, OPERATING_MODE_AUTO)
        try:
            return OperatingMode(mode_str)
        except ValueError:
            return OperatingMode.AUTO

    def update_operating_mode(self, mode: OperatingMode) -> None:
        """Update the operating mode and persist it to the entry options."""
        self._config[CONF_OPERATING_MODE] = mode.value
        # Persist via options update so it survives restarts
        new_options = {**self._entry.options, CONF_OPERATING_MODE: mode.value}
        self.hass.config_entries.async_update_entry(
            self._entry, options=new_options
        )

    async def _async_update_data(self) -> TargetState:
        """Execute one full decision cycle.

        Called automatically by DataUpdateCoordinator on each update interval.

        Raises:
            UpdateFailed: If the adapter or decision engine raises an exception.
        """
        try:
            sensor_data = await self._adapter.read_sensor_data()
        except Exception as exc:
            raise UpdateFailed(f"Failed to read sensor data: {exc}") from exc

        try:
            forecast_data = await self._forecast_service.fetch()
        except Exception as exc:
            _LOGGER.warning("Forecast fetch failed, continuing without forecast: %s", exc)
            from datetime import UTC, datetime
            from custom_components.ha_energy_manager.models.forecast import ForecastData
            forecast_data = ForecastData(timestamp=datetime.now(tz=UTC))

        try:
            target_state = self._decision_engine.compute(
                sensor_data=sensor_data,
                forecast_data=forecast_data,
                rules=self._rules,
                operating_mode=self.operating_mode,
            )
        except Exception as exc:
            raise UpdateFailed(f"Decision Engine failed: {exc}") from exc

        try:
            controller_result = await self._controller.apply_target_state(target_state)
            if controller_result.has_errors:
                _LOGGER.warning(
                    "Controller reported errors: %s",
                    "; ".join(controller_result.errors),
                )
        except Exception as exc:
            _LOGGER.error("Controller failed to apply target state: %s", exc)

        return target_state
