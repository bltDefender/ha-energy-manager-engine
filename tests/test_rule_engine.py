"""Tests for the Rule Engine: loader, evaluator and conflict resolver."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from custom_components.ha_energy_manager.models.rule import (
    Rule,
    RuleCondition,
    RuleResult,
)
from custom_components.ha_energy_manager.rule_engine.conflict_resolver import (
    ConflictResolver,
)
from custom_components.ha_energy_manager.rule_engine.engine import RuleEngine
from custom_components.ha_energy_manager.rule_engine.loader import (
    RuleLoadError,
    RuleLoader,
)

STANDARD_RULES_YAML = Path(__file__).parent.parent / "custom_components" / "ha_energy_manager" / "rules" / "standard_rules.yaml"
VEHICLE_RULES_YAML = Path(__file__).parent.parent / "custom_components" / "ha_energy_manager" / "rules" / "vehicle_rules.yaml"


def _make_rule(
    name: str = "test",
    priority: int = 50,
    conditions: list[RuleCondition] | None = None,
    actions: dict | None = None,
) -> Rule:
    return Rule(
        name=name,
        version="1.0.0",
        description="",
        priority=priority,
        conditions=conditions or [],
        result=RuleResult(actions=actions or {"wallbox_mode": "charge"}),
        reason=f"Reason for {name}",
    )


def _matched_result(rule: Rule):
    from custom_components.ha_energy_manager.models.rule import RuleEvaluationResult
    return RuleEvaluationResult(rule=rule, matched=True, unmatched_conditions=[])


class TestRuleLoader:
    def test_load_standard_rules_file(self) -> None:
        loader = RuleLoader()
        package = loader.load_file(STANDARD_RULES_YAML)
        assert package.name == "Standard Rules"
        assert len(package.rules) > 0

    def test_load_vehicle_rules_file(self) -> None:
        loader = RuleLoader()
        package = loader.load_file(VEHICLE_RULES_YAML)
        assert len(package.rules) >= 3

    def test_load_directory(self) -> None:
        loader = RuleLoader()
        rules_dir = STANDARD_RULES_YAML.parent
        packages = loader.load_directory(rules_dir)
        assert len(packages) >= 2

    def test_collect_enabled_rules_sorted_by_priority(self) -> None:
        loader = RuleLoader()
        rules_dir = STANDARD_RULES_YAML.parent
        packages = loader.load_directory(rules_dir)
        rules = RuleLoader.collect_enabled_rules(packages)
        priorities = [r.priority for r in rules]
        assert priorities == sorted(priorities, reverse=True)

    def test_load_missing_file_raises(self) -> None:
        loader = RuleLoader()
        with pytest.raises(RuleLoadError, match="Cannot read rule file"):
            loader.load_file(Path("/nonexistent/file.yaml"))

    def test_load_invalid_yaml_raises(self, tmp_path: Path) -> None:
        bad_yaml = tmp_path / "bad.yaml"
        bad_yaml.write_text("{ invalid yaml ][")
        loader = RuleLoader()
        with pytest.raises(RuleLoadError, match="YAML parse error"):
            loader.load_file(bad_yaml)

    def test_load_missing_required_key_raises(self, tmp_path: Path) -> None:
        missing_key = tmp_path / "missing.yaml"
        missing_key.write_text("name: test\nrules: []")  # missing 'version'
        loader = RuleLoader()
        with pytest.raises(RuleLoadError, match="missing required keys"):
            loader.load_file(missing_key)

    def test_load_empty_directory(self, tmp_path: Path) -> None:
        loader = RuleLoader()
        packages = loader.load_directory(tmp_path)
        assert packages == []

    def test_load_nonexistent_directory(self, tmp_path: Path) -> None:
        loader = RuleLoader()
        packages = loader.load_directory(tmp_path / "does_not_exist")
        assert packages == []


class TestConflictResolver:
    def setup_method(self) -> None:
        self.resolver = ConflictResolver()

    def test_no_matches_returns_empty(self) -> None:
        actions, winning, conflict, desc = self.resolver.resolve([])
        assert actions == {}
        assert winning is None
        assert conflict is False

    def test_single_match_no_conflict(self) -> None:
        rule = _make_rule("r1", priority=70, actions={"wallbox_mode": "charge"})
        result = _matched_result(rule)
        actions, winning, conflict, _ = self.resolver.resolve([result])
        assert actions == {"wallbox_mode": "charge"}
        assert winning == rule
        assert conflict is False

    def test_higher_priority_wins(self) -> None:
        rule_high = _make_rule("high", priority=80, actions={"wallbox_mode": "charge"})
        rule_low = _make_rule("low", priority=40, actions={"wallbox_mode": "stop"})
        results = [_matched_result(rule_high), _matched_result(rule_low)]
        actions, winning, conflict, desc = self.resolver.resolve(results)
        assert actions["wallbox_mode"] == "charge"
        assert winning == rule_high
        assert conflict is True

    def test_non_conflicting_keys_merged(self) -> None:
        rule_a = _make_rule("a", priority=70, actions={"wallbox_mode": "charge"})
        rule_b = _make_rule("b", priority=60, actions={"battery_mode": "idle"})
        results = [_matched_result(rule_a), _matched_result(rule_b)]
        actions, _, conflict, _ = self.resolver.resolve(results)
        assert actions["wallbox_mode"] == "charge"
        assert actions["battery_mode"] == "idle"
        assert conflict is False

    def test_same_priority_first_in_order_wins(self) -> None:
        rule_first = _make_rule("first", priority=70, actions={"battery_mode": "charge"})
        rule_second = _make_rule("second", priority=70, actions={"battery_mode": "idle"})
        results = [_matched_result(rule_first), _matched_result(rule_second)]
        actions, _, conflict, _ = self.resolver.resolve(results)
        assert actions["battery_mode"] == "charge"
        assert conflict is True


class TestRuleEngine:
    def setup_method(self) -> None:
        self.engine = RuleEngine()

    def test_no_rules_no_matches(self) -> None:
        result = self.engine.evaluate([], {"vehicle_connected": True})
        assert result.evaluated_rules == []
        assert result.matched_rules == []
        assert result.winning_rule is None

    def test_all_conditions_met(self) -> None:
        rule = _make_rule(
            "match_all",
            conditions=[
                RuleCondition(field="vehicle_connected", operator="==", value=True),
            ],
        )
        ctx = {"vehicle_connected": True}
        result = self.engine.evaluate([rule], ctx)
        assert len(result.matched_rules) == 1
        assert result.winning_rule == rule

    def test_condition_not_met(self) -> None:
        rule = _make_rule(
            "no_match",
            conditions=[
                RuleCondition(field="vehicle_connected", operator="==", value=False),
            ],
        )
        ctx = {"vehicle_connected": True}
        result = self.engine.evaluate([rule], ctx)
        assert result.matched_rules == []
        assert result.winning_rule is None

    def test_only_higher_priority_wins(self) -> None:
        rule_high = _make_rule(
            "high",
            priority=80,
            conditions=[RuleCondition(field="x", operator="==", value=1)],
            actions={"wallbox_mode": "charge"},
        )
        rule_low = _make_rule(
            "low",
            priority=30,
            conditions=[RuleCondition(field="x", operator="==", value=1)],
            actions={"wallbox_mode": "stop"},
        )
        ctx = {"x": 1}
        result = self.engine.evaluate([rule_high, rule_low], ctx)
        assert result.merged_actions["wallbox_mode"] == "charge"
        assert result.winning_rule == rule_high

    def test_real_rules_from_yaml(self) -> None:
        """Smoke test: load real rules and evaluate them against a context."""
        loader = RuleLoader()
        packages = loader.load_directory(STANDARD_RULES_YAML.parent)
        rules = RuleLoader.collect_enabled_rules(packages)
        assert len(rules) > 0

        ctx = {
            "operating_mode": "auto",
            "vehicle_connected": True,
            "vehicle_ready_to_charge": True,
            "vehicle_energy_needed_kwh": 20.0,
            "remaining_pv_energy_kwh": 25.0,
            "battery_available": True,
            "battery_energy_needed_kwh": 3.0,
            "grid_balance_w": 3000.0,
            "battery_soc_percent": 50.0,
            "pv_power_w": 5000.0,
            "pv_forecast_uncertainty": 0.2,
            "house_consumption_w": 2000.0,
            "grid_import_w": 0.0,
            "current_price_per_kwh": 0.28,
            "min_price_today": 0.10,
            "vehicle_soc_percent": 30.0,
            "vehicle_departure_minutes": 1e9,
        }

        result = self.engine.evaluate(rules, ctx)
        assert len(result.evaluated_rules) > 0
        # In auto mode with PV surplus and connected vehicle, expect vehicle charging
        if result.winning_rule:
            assert "wallbox_mode" in result.merged_actions or "battery_mode" in result.merged_actions
