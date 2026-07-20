"""Decision Engine.

The Decision Engine is the central optimisation component of HA Energy Manager.
It receives normalised sensor data and forecast data, evaluates the active rule
set via the Rule Engine, and produces a complete, device-independent
``TargetState`` (Soll-Zustand).

Architecture contract
---------------------
- The Decision Engine does NOT control any devices.
- It does NOT issue MQTT, Modbus, REST or Home Assistant service calls.
- It does NOT contain any manufacturer-specific or protocol-specific logic.
- Its only output is a ``TargetState`` consumed exclusively by the
  Controller layer.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

from custom_components.ha_energy_manager.const import GRID_VOLTAGE_V
from custom_components.ha_energy_manager.decision_engine.context_builder import (
    ContextBuilder,
)
from custom_components.ha_energy_manager.models.decision_result import DecisionRecord
from custom_components.ha_energy_manager.models.forecast import ForecastData
from custom_components.ha_energy_manager.models.rule import Rule
from custom_components.ha_energy_manager.models.sensor_data import SensorData
from custom_components.ha_energy_manager.models.state import OperatingMode
from custom_components.ha_energy_manager.models.target_state import (
    BatteryMode,
    BatteryTarget,
    GridTarget,
    TargetState,
    WallboxMode,
    WallboxTarget,
)
from custom_components.ha_energy_manager.rule_engine.engine import RuleEngine

_LOGGER = logging.getLogger(__name__)

_DEFAULT_MIN_CURRENT_A = 6.0
_DEFAULT_MAX_CURRENT_A = 16.0


class DecisionEngine:
    """Computes the optimal ``TargetState`` from sensor data, forecasts and rules.

    This class is stateless.  Inject it via dependency injection.

    Usage::

        engine = DecisionEngine(rule_engine=RuleEngine(), context_builder=ContextBuilder())
        target = engine.compute(sensor_data, forecast_data, rules, operating_mode)
    """

    def __init__(
        self,
        rule_engine: RuleEngine,
        context_builder: ContextBuilder,
    ) -> None:
        self._rule_engine = rule_engine
        self._context_builder = context_builder

    def compute(
        self,
        sensor_data: SensorData,
        forecast_data: ForecastData,
        rules: list[Rule],
        operating_mode: OperatingMode,
    ) -> TargetState:
        """Compute and return the target state for the current cycle.

        Steps:
        1. Build evaluation context from sensor + forecast data.
        2. Evaluate all rules via the Rule Engine.
        3. Merge matched rule actions.
        4. Translate merged actions into a ``TargetState``.
        5. Build a ``DecisionRecord`` for full auditability.

        Args:
            sensor_data:    Normalised sensor readings.
            forecast_data:  Aggregated forecast data.
            rules:          Enabled rules sorted by priority (descending).
            operating_mode: Currently active operating mode.

        Returns:
            Complete ``TargetState`` with embedded ``DecisionRecord``.
        """
        if operating_mode == OperatingMode.MANUAL:
            return self._manual_mode_target(sensor_data, operating_mode)

        context = self._context_builder.build(sensor_data, forecast_data, operating_mode)
        engine_result = self._rule_engine.evaluate(rules, context)

        battery_target = self._compute_battery_target(
            engine_result.merged_actions, sensor_data
        )
        wallbox_target = self._compute_wallbox_target(
            engine_result.merged_actions, sensor_data, context
        )
        grid_target = GridTarget(target_import_w=0.0)

        explanation_short, explanation_detail = self._build_explanation(
            engine_result.winning_rule,
            engine_result.merged_actions,
            context,
        )

        decision_record = DecisionRecord(
            timestamp=datetime.now(tz=UTC),
            evaluated_rules=engine_result.evaluated_rules,
            matched_rules=engine_result.matched_rules,
            winning_rule=engine_result.winning_rule,
            explanation_short=explanation_short,
            explanation_detail=explanation_detail,
            input_summary=self._build_input_summary(context),
            conflict_resolved=engine_result.conflict_resolved,
            conflict_reason=engine_result.conflict_reason,
        )

        _LOGGER.info(
            "Decision Engine: %s (rules evaluated=%d, matched=%d)",
            explanation_short,
            len(engine_result.evaluated_rules),
            len(engine_result.matched_rules),
        )

        return TargetState(
            battery=battery_target,
            wallbox=wallbox_target,
            grid=grid_target,
            operating_mode=operating_mode,
            decision_record=decision_record,
            timestamp=datetime.now(tz=UTC),
        )

    # ── Target state builders ──────────────────────────────────────────────────

    def _compute_battery_target(
        self,
        actions: dict[str, Any],
        sensor_data: SensorData,
    ) -> BatteryTarget | None:
        """Translate rule actions into a ``BatteryTarget``."""
        if sensor_data.battery is None:
            return None

        mode_str = actions.get("battery_mode", "idle")
        power_kw_str = actions.get("battery_power_kw", "auto")

        try:
            mode = BatteryMode(mode_str)
        except ValueError:
            _LOGGER.warning("Unknown battery_mode value '%s', defaulting to IDLE", mode_str)
            mode = BatteryMode.IDLE

        bat = sensor_data.battery
        if power_kw_str == "auto":
            if mode == BatteryMode.CHARGE:
                power_kw = bat.charge_power_max_kw
            elif mode == BatteryMode.DISCHARGE:
                power_kw = bat.discharge_power_max_kw
            else:
                power_kw = 0.0
        else:
            try:
                power_kw = float(power_kw_str)
            except (ValueError, TypeError):
                power_kw = 0.0

        return BatteryTarget(mode=mode, power_kw=power_kw)

    def _compute_wallbox_target(
        self,
        actions: dict[str, Any],
        sensor_data: SensorData,
        context: dict[str, Any],
    ) -> WallboxTarget | None:
        """Translate rule actions into a ``WallboxTarget``."""
        if sensor_data.vehicle is None:
            return None
        if not context.get("vehicle_connected", False):
            return None

        mode_str = actions.get("wallbox_mode", "stop")
        mode = (
            WallboxMode.CHARGE
            if mode_str == "charge"
            else WallboxMode.STOP
        )

        current_a: float
        current_str = actions.get("wallbox_current_a", "auto")
        if current_str == "auto" and mode == WallboxMode.CHARGE:
            current_a = self._compute_auto_current(sensor_data, context)
        else:
            try:
                current_a = float(current_str)
            except (ValueError, TypeError):
                current_a = sensor_data.vehicle.min_current_a if sensor_data.vehicle else _DEFAULT_MIN_CURRENT_A

        phases_action = actions.get("wallbox_phases", None)
        if phases_action is not None:
            try:
                phases = int(phases_action)
            except (ValueError, TypeError):
                phases = sensor_data.vehicle.preferred_phases if sensor_data.vehicle else 3
        else:
            phases = sensor_data.vehicle.preferred_phases if sensor_data.vehicle else 3

        # Clamp current to vehicle limits
        if sensor_data.vehicle is not None:
            current_a = max(
                min(current_a, sensor_data.vehicle.max_current_a),
                sensor_data.vehicle.min_current_a,
            )

        return WallboxTarget(mode=mode, current_a=current_a, phases=phases)

    def _compute_auto_current(
        self,
        sensor_data: SensorData,
        context: dict[str, Any],
    ) -> float:
        """Compute the optimal wallbox current based on available PV surplus.

        Target: keep grid import at 0 W (use only PV surplus for charging).
        """
        if sensor_data.vehicle is None:
            return _DEFAULT_MIN_CURRENT_A

        pv_w = context.get("pv_power_w", 0.0)
        house_w = context.get("house_consumption_w", 0.0)

        # Account for battery charging power if applicable
        battery_draw_w = 0.0
        if sensor_data.battery is not None:
            bat = sensor_data.battery
            # Assume battery is at low SoC and will absorb some surplus
            if bat.soc_percent < bat.max_reserve_percent - 5:
                battery_draw_w = bat.charge_power_max_kw * 500.0  # rough half power

        available_for_vehicle_w = max(pv_w - house_w - battery_draw_w, 0.0)

        phases = sensor_data.vehicle.preferred_phases
        current_a = available_for_vehicle_w / (GRID_VOLTAGE_V * phases)

        # Clamp to vehicle limits
        min_a = sensor_data.vehicle.min_current_a
        max_a = sensor_data.vehicle.max_current_a
        if current_a < min_a:
            # Not enough surplus for minimum current – return minimum anyway
            # (rule should have prevented charging if truly insufficient)
            return min_a
        return min(current_a, max_a)

    # ── Explanation builders ───────────────────────────────────────────────────

    def _build_explanation(
        self,
        winning_rule: Rule | None,
        actions: dict[str, Any],
        context: dict[str, Any],
    ) -> tuple[str, str]:
        """Build short and detailed human-readable explanations."""
        if winning_rule is None:
            short = "Kein Regelübereinstimmung – Standardverhalten aktiv."
            detail = (
                "Es wurde keine passende Regel für den aktuellen Systemzustand gefunden. "
                "Das System verbleibt im sicheren Standardverhalten."
            )
            return short, detail

        short = winning_rule.reason

        wallbox_mode = actions.get("wallbox_mode", "stop")
        battery_mode = actions.get("battery_mode", "idle")
        remaining_pv = context.get("remaining_pv_energy_kwh", 0.0)
        vehicle_needed = context.get("vehicle_energy_needed_kwh", 0.0)
        battery_soc = context.get("battery_soc_percent", 0.0)
        price = context.get("current_price_per_kwh", 0.0)

        detail = (
            f"Angewandte Regel: '{winning_rule.name}' (Priorität {winning_rule.priority}).\n"
            f"Wallbox: {wallbox_mode} | Hausakku: {battery_mode}.\n"
            f"Verbleibende PV-Energie heute: {remaining_pv:.1f} kWh.\n"
            f"Fahrzeug benötigt: {vehicle_needed:.1f} kWh.\n"
            f"Hausakku SoC: {battery_soc:.0f} %.\n"
            f"Aktueller Strompreis: {price:.4f} €/kWh.\n"
            f"Begründung: {winning_rule.reason}"
        )
        return short, detail

    def _build_input_summary(self, context: dict[str, Any]) -> dict[str, Any]:
        """Extract the most relevant context fields for the audit record."""
        keys = [
            "operating_mode",
            "pv_power_w",
            "remaining_pv_energy_kwh",
            "pv_forecast_uncertainty",
            "house_consumption_w",
            "grid_balance_w",
            "battery_soc_percent",
            "battery_energy_needed_kwh",
            "vehicle_connected",
            "vehicle_ready_to_charge",
            "vehicle_soc_percent",
            "vehicle_energy_needed_kwh",
            "vehicle_departure_minutes",
            "current_price_per_kwh",
            "min_price_today",
        ]
        return {k: context[k] for k in keys if k in context}

    # ── Manual mode ────────────────────────────────────────────────────────────

    def _manual_mode_target(
        self,
        sensor_data: SensorData,
        operating_mode: OperatingMode,
    ) -> TargetState:
        """Return a passive TargetState for manual mode (no engine commands)."""
        record = DecisionRecord(
            timestamp=datetime.now(tz=UTC),
            evaluated_rules=[],
            matched_rules=[],
            winning_rule=None,
            explanation_short="Manueller Modus – Engine gibt keine Befehle aus.",
            explanation_detail=(
                "Der manuelle Modus ist aktiv. "
                "Die Energy Manager Engine berechnet keinen Soll-Zustand. "
                "Alle Geräte behalten ihren aktuellen Zustand bei."
            ),
        )
        return TargetState(
            battery=None,
            wallbox=None,
            grid=GridTarget(target_import_w=0.0),
            operating_mode=operating_mode,
            decision_record=record,
            timestamp=datetime.now(tz=UTC),
        )
