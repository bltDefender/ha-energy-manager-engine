"""Tests for the rule condition evaluator."""

from __future__ import annotations

import pytest

from custom_components.ha_energy_manager.models.rule import RuleCondition
from custom_components.ha_energy_manager.rule_engine.condition_evaluator import (
    ConditionEvaluator,
    evaluate_condition,
)

CONTEXT = {
    "vehicle_connected": True,
    "vehicle_ready_to_charge": True,
    "vehicle_soc_percent": 30.0,
    "vehicle_energy_needed_kwh": 30.0,
    "remaining_pv_energy_kwh": 25.0,
    "battery_soc_percent": 50.0,
    "battery_available": True,
    "battery_energy_available_kwh": 4.0,
    "house_consumption_w": 2000.0,
    "grid_import_w": 0.0,
    "operating_mode": "auto",
    "pv_power_w": 5000.0,
    "current_price_per_kwh": 0.28,
    "min_price_today": 0.10,
}


class TestEvaluateCondition:
    def test_equal_bool_true(self) -> None:
        cond = RuleCondition(field="vehicle_connected", operator="==", value=True)
        matched, _ = evaluate_condition(cond, CONTEXT)
        assert matched is True

    def test_equal_bool_false(self) -> None:
        cond = RuleCondition(field="vehicle_connected", operator="==", value=False)
        matched, _ = evaluate_condition(cond, CONTEXT)
        assert matched is False

    def test_not_equal(self) -> None:
        cond = RuleCondition(field="operating_mode", operator="!=", value="manual")
        matched, _ = evaluate_condition(cond, CONTEXT)
        assert matched is True

    def test_greater_than_literal(self) -> None:
        cond = RuleCondition(
            field="remaining_pv_energy_kwh", operator=">", value=10.0
        )
        matched, _ = evaluate_condition(cond, CONTEXT)
        assert matched is True

    def test_greater_than_false(self) -> None:
        cond = RuleCondition(
            field="remaining_pv_energy_kwh", operator=">", value=50.0
        )
        matched, _ = evaluate_condition(cond, CONTEXT)
        assert matched is False

    def test_less_than(self) -> None:
        cond = RuleCondition(
            field="battery_soc_percent", operator="<", value=80.0
        )
        matched, _ = evaluate_condition(cond, CONTEXT)
        assert matched is True

    def test_greater_equal(self) -> None:
        cond = RuleCondition(
            field="remaining_pv_energy_kwh", operator=">=", value=25.0
        )
        matched, _ = evaluate_condition(cond, CONTEXT)
        assert matched is True

    def test_field_ref_less_than(self) -> None:
        # remaining_pv (25) < vehicle_energy_needed (30) → True
        cond = RuleCondition(
            field="remaining_pv_energy_kwh",
            operator="<",
            field_ref="vehicle_energy_needed_kwh",
        )
        matched, _ = evaluate_condition(cond, CONTEXT)
        assert matched is True

    def test_field_ref_greater_than(self) -> None:
        # remaining_pv (25) > vehicle_energy_needed (30) → False
        cond = RuleCondition(
            field="remaining_pv_energy_kwh",
            operator=">",
            field_ref="vehicle_energy_needed_kwh",
        )
        matched, _ = evaluate_condition(cond, CONTEXT)
        assert matched is False

    def test_is_true(self) -> None:
        cond = RuleCondition(field="battery_available", operator="is_true")
        matched, _ = evaluate_condition(cond, CONTEXT)
        assert matched is True

    def test_is_false_on_true_field(self) -> None:
        cond = RuleCondition(field="vehicle_connected", operator="is_false")
        matched, _ = evaluate_condition(cond, CONTEXT)
        assert matched is False

    def test_is_none_on_missing_field(self) -> None:
        cond = RuleCondition(field="nonexistent_field", operator="is_none")
        matched, _ = evaluate_condition(cond, CONTEXT)
        assert matched is True

    def test_is_not_none_on_present_field(self) -> None:
        cond = RuleCondition(field="pv_power_w", operator="is_not_none")
        matched, _ = evaluate_condition(cond, CONTEXT)
        assert matched is True

    def test_non_numeric_comparison_returns_false(self) -> None:
        cond = RuleCondition(field="operating_mode", operator=">", value=0)
        matched, description = evaluate_condition(cond, CONTEXT)
        assert matched is False
        assert "ERROR" in description or "Cannot convert" in description or not matched


class TestConditionEvaluator:
    def setup_method(self) -> None:
        self.evaluator = ConditionEvaluator()

    def test_all_match(self) -> None:
        conditions = [
            RuleCondition(field="vehicle_connected", operator="==", value=True),
            RuleCondition(field="battery_soc_percent", operator="<", value=80.0),
        ]
        matched, unmatched = self.evaluator.evaluate_all(conditions, CONTEXT)
        assert matched is True
        assert unmatched == []

    def test_one_fails(self) -> None:
        conditions = [
            RuleCondition(field="vehicle_connected", operator="==", value=True),
            RuleCondition(
                field="remaining_pv_energy_kwh", operator=">", value=50.0
            ),  # 25 > 50 → False
        ]
        matched, unmatched = self.evaluator.evaluate_all(conditions, CONTEXT)
        assert matched is False
        assert len(unmatched) == 1

    def test_empty_conditions_always_match(self) -> None:
        matched, unmatched = self.evaluator.evaluate_all([], CONTEXT)
        assert matched is True
        assert unmatched == []

    def test_all_fail(self) -> None:
        conditions = [
            RuleCondition(field="vehicle_connected", operator="==", value=False),
            RuleCondition(field="battery_soc_percent", operator=">", value=90.0),
        ]
        matched, unmatched = self.evaluator.evaluate_all(conditions, CONTEXT)
        assert matched is False
        assert len(unmatched) == 2
