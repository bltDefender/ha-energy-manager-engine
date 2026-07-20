"""Home Assistant Services controller.

Translates a ``TargetState`` into Home Assistant service calls.

All manufacturer-specific knowledge (entity IDs, service names, value
ranges) lives in this layer.  The Decision Engine and Rule Engine remain
completely unaware of these details.
"""

from __future__ import annotations

import logging
from typing import Any, TYPE_CHECKING

from custom_components.ha_energy_manager.const import (
    CONF_BATTERY_SOC_ENTITY,
    CONF_VEHICLE_CONNECTED_ENTITY,
    CONF_WALLBOX_CURRENT_ENTITY,
    CONF_WALLBOX_SWITCH_ENTITY,
    CONF_WALLBOX_PHASES_ENTITY,
)
from custom_components.ha_energy_manager.controller.base import ControllerResult
from custom_components.ha_energy_manager.models.target_state import (
    BatteryMode,
    TargetState,
    WallboxMode,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

_CONTROLLER_ID = "ha_services"
_MAX_RETRIES = 2


class HomeAssistantController:
    """Applies a ``TargetState`` using Home Assistant service calls.

    Implements the ``ControllerProtocol``.

    Entity IDs for actuators are read from the integration config.  No
    entity IDs are hard-coded.  If an actuator entity is not configured,
    the corresponding command is silently skipped.
    """

    def __init__(self, hass: HomeAssistant, config: dict[str, Any]) -> None:
        self._hass = hass
        self._config = config

    @property
    def controller_id(self) -> str:
        return _CONTROLLER_ID

    async def apply_target_state(self, state: TargetState) -> ControllerResult:
        """Apply all targets from ``state`` via Home Assistant services."""
        applied: list[str] = []
        errors: list[str] = []

        if state.wallbox is not None:
            await self._apply_wallbox(state, applied, errors)

        if state.battery is not None:
            await self._apply_battery(state, applied, errors)

        success = len(errors) == 0
        if not success:
            _LOGGER.warning(
                "Controller '%s' encountered %d error(s): %s",
                _CONTROLLER_ID,
                len(errors),
                "; ".join(errors),
            )
        else:
            _LOGGER.info(
                "Controller '%s' applied %d command(s) successfully",
                _CONTROLLER_ID,
                len(applied),
            )

        return ControllerResult(success=success, applied_commands=applied, errors=errors)

    # ── Wallbox ────────────────────────────────────────────────────────────────

    async def _apply_wallbox(
        self,
        state: TargetState,
        applied: list[str],
        errors: list[str],
    ) -> None:
        """Send wallbox commands via HA services."""
        assert state.wallbox is not None  # guarded by caller
        target = state.wallbox
        cfg = self._config

        # Enable / disable charging
        switch_entity = cfg.get(CONF_WALLBOX_SWITCH_ENTITY)
        if switch_entity:
            service = (
                "homeassistant.turn_on"
                if target.mode == WallboxMode.CHARGE
                else "homeassistant.turn_off"
            )
            await self._call_service_safe(
                service,
                {"entity_id": switch_entity},
                applied,
                errors,
                f"Wallbox {'enabled' if target.mode == WallboxMode.CHARGE else 'disabled'}",
            )

        # Set charge current
        current_entity = cfg.get(CONF_WALLBOX_CURRENT_ENTITY)
        if current_entity and target.mode == WallboxMode.CHARGE:
            await self._call_service_safe(
                "number.set_value",
                {"entity_id": current_entity, "value": str(target.current_a)},
                applied,
                errors,
                f"Wallbox current set to {target.current_a:.1f} A",
            )

        # Set phases if entity is configured
        phases_entity = cfg.get(CONF_WALLBOX_PHASES_ENTITY)
        if phases_entity and target.mode == WallboxMode.CHARGE:
            await self._call_service_safe(
                "number.set_value",
                {"entity_id": phases_entity, "value": str(target.phases)},
                applied,
                errors,
                f"Wallbox phases set to {target.phases}",
            )

    # ── Battery ────────────────────────────────────────────────────────────────

    async def _apply_battery(
        self,
        state: TargetState,
        applied: list[str],
        errors: list[str],
    ) -> None:
        """Battery control is highly manufacturer-specific.

        In the HA Services controller, battery management is done via
        platform-specific services that must be configured per deployment.
        This implementation logs the desired state for now.

        TODO: Add configurable service mappings for common inverters
              (e.g. SMA, Huawei, Fronius, Victron).
        """
        assert state.battery is not None  # guarded by caller
        target = state.battery
        _LOGGER.debug(
            "Battery target: mode=%s power_kw=%.2f (no service mapping configured)",
            target.mode.value,
            target.power_kw,
        )
        applied.append(
            f"Battery target logged: {target.mode.value} @ {target.power_kw:.2f} kW"
        )

    # ── Helper ─────────────────────────────────────────────────────────────────

    async def _call_service_safe(
        self,
        service: str,
        service_data: dict[str, Any],
        applied: list[str],
        errors: list[str],
        description: str,
    ) -> None:
        """Call a HA service, retrying up to ``_MAX_RETRIES`` times on failure.

        Total attempts = 1 initial + _MAX_RETRIES retries.
        """
        domain, service_name = service.split(".", 1)
        total_attempts = _MAX_RETRIES + 1
        for attempt in range(total_attempts):
            try:
                await self._hass.services.async_call(
                    domain, service_name, service_data, blocking=True
                )
                applied.append(description)
                _LOGGER.debug("Service call succeeded: %s", description)
                return
            except Exception as exc:  # noqa: BLE001
                if attempt < _MAX_RETRIES:
                    _LOGGER.warning(
                        "Service call '%s' failed (attempt %d/%d): %s – retrying",
                        service,
                        attempt + 1,
                        total_attempts,
                        exc,
                    )
                else:
                    error_msg = (
                        f"Service call '{service}' failed after {total_attempts} attempt(s): {exc}"
                    )
                    _LOGGER.error(error_msg)
                    errors.append(error_msg)
