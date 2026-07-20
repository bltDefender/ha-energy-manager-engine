"""Main Rule Engine.

Combines the ``ConditionEvaluator`` and ``ConflictResolver`` to evaluate a
complete rule set against the current decision context and produce a merged
set of actions along with a full audit trail.
"""

from __future__ import annotations

import logging
from typing import Any

from custom_components.ha_energy_manager.models.rule import Rule, RuleEvaluationResult
from custom_components.ha_energy_manager.rule_engine.condition_evaluator import (
    ConditionEvaluator,
)
from custom_components.ha_energy_manager.rule_engine.conflict_resolver import (
    ConflictResolver,
)

_LOGGER = logging.getLogger(__name__)

Context = dict[str, Any]


class RuleEngineResult:
    """Output of a single Rule Engine evaluation cycle."""

    __slots__ = (
        "evaluated_rules",
        "matched_rules",
        "winning_rule",
        "merged_actions",
        "conflict_resolved",
        "conflict_reason",
    )

    def __init__(
        self,
        evaluated_rules: list[RuleEvaluationResult],
        matched_rules: list[RuleEvaluationResult],
        winning_rule: Rule | None,
        merged_actions: dict[str, Any],
        conflict_resolved: bool,
        conflict_reason: str,
    ) -> None:
        self.evaluated_rules = evaluated_rules
        self.matched_rules = matched_rules
        self.winning_rule = winning_rule
        self.merged_actions = merged_actions
        self.conflict_resolved = conflict_resolved
        self.conflict_reason = conflict_reason


class RuleEngine:
    """Evaluates a set of rules against a context and resolves conflicts.

    This class is stateless and reusable.  Inject it via dependency injection.

    Usage::

        engine = RuleEngine()
        result = engine.evaluate(rules, context)
    """

    def __init__(self) -> None:
        self._condition_evaluator = ConditionEvaluator()
        self._conflict_resolver = ConflictResolver()

    def evaluate(self, rules: list[Rule], context: Context) -> RuleEngineResult:
        """Evaluate all rules against the context.

        Rules are assumed to be sorted by priority (descending) before
        being passed in – typically by ``RuleLoader.collect_enabled_rules``.

        Args:
            rules: All enabled rules to evaluate, highest priority first.
            context: Flat dict of context variables (built by ContextBuilder).

        Returns:
            ``RuleEngineResult`` with the full evaluation audit trail and
            merged actions.
        """
        evaluated: list[RuleEvaluationResult] = []
        matched: list[RuleEvaluationResult] = []

        for rule in rules:
            all_matched, unmatched = self._condition_evaluator.evaluate_all(
                rule.conditions, context
            )
            result = RuleEvaluationResult(
                rule=rule,
                matched=all_matched,
                unmatched_conditions=unmatched,
            )
            evaluated.append(result)
            if all_matched:
                matched.append(result)
                _LOGGER.debug("Rule '%s' (priority=%d) matched", rule.name, rule.priority)
            else:
                _LOGGER.debug(
                    "Rule '%s' (priority=%d) did not match: %s",
                    rule.name,
                    rule.priority,
                    unmatched,
                )

        _LOGGER.info(
            "Rule Engine: evaluated %d rules, %d matched", len(evaluated), len(matched)
        )

        merged_actions, winning_rule, conflict_resolved, conflict_reason = (
            self._conflict_resolver.resolve(matched)
        )

        return RuleEngineResult(
            evaluated_rules=evaluated,
            matched_rules=matched,
            winning_rule=winning_rule,
            merged_actions=merged_actions,
            conflict_resolved=conflict_resolved,
            conflict_reason=conflict_reason,
        )
