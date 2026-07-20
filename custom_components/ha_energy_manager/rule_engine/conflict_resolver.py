"""Conflict resolver for matched rules.

When multiple rules match in the same decision cycle, their actions may
conflict (e.g. one rule says ``wallbox_mode: charge`` and another says
``wallbox_mode: stop``).

Conflict resolution strategy (documented)
------------------------------------------
1. The rule with the **highest priority** wins for any given action key.
2. If two rules have the **same priority** for a conflicting key, the rule
   that appears **first** in the evaluation order (i.e. was loaded first
   from the highest-priority package) wins.
3. Non-conflicting actions are merged regardless of priority.

This strategy is deterministic and fully auditable.
"""

from __future__ import annotations

import logging
from typing import Any

from custom_components.ha_energy_manager.models.rule import Rule, RuleEvaluationResult

_LOGGER = logging.getLogger(__name__)


class ConflictResolver:
    """Resolves action conflicts between a set of matched rules.

    Usage::

        resolver = ConflictResolver()
        merged_actions, winning_rule, description = resolver.resolve(matched_results)
    """

    def resolve(
        self, matched_results: list[RuleEvaluationResult]
    ) -> tuple[dict[str, Any], Rule | None, bool, str]:
        """Merge actions from all matched rules, resolving conflicts.

        Args:
            matched_results: Rules that matched the current context,
                             in descending priority order.

        Returns:
            A 4-tuple ``(merged_actions, winning_rule, conflict_resolved, description)``
            where:

            - ``merged_actions`` is the final merged action dict.
            - ``winning_rule`` is the highest-priority rule that contributed
              at least one action (None if no rules matched).
            - ``conflict_resolved`` is True when at least one key was
              contested between rules.
            - ``description`` is a human-readable conflict resolution summary.
        """
        if not matched_results:
            return {}, None, False, "No rules matched; defaults applied."

        merged: dict[str, Any] = {}
        # Track which rule "owns" each key for conflict detection
        key_owner: dict[str, Rule] = {}
        conflicts: list[str] = []

        # matched_results must already be sorted by priority desc (the engine does this)
        for eval_result in matched_results:
            rule = eval_result.rule
            for key, value in rule.result.actions.items():
                if key in key_owner:
                    if key_owner[key].priority != rule.priority:
                        # Higher-priority rule already owns this key – skip
                        conflicts.append(
                            f"'{key}': rule '{key_owner[key].name}' "
                            f"(priority={key_owner[key].priority}) overrides "
                            f"'{rule.name}' (priority={rule.priority})"
                        )
                        continue
                    else:
                        # Same priority – first-in-order wins (already set)
                        conflicts.append(
                            f"'{key}': same-priority conflict between "
                            f"'{key_owner[key].name}' and '{rule.name}' – "
                            "first-loaded rule wins"
                        )
                        continue
                merged[key] = value
                key_owner[key] = rule

        winning_rule = matched_results[0].rule if matched_results else None
        conflict_resolved = len(conflicts) > 0
        description = (
            "; ".join(conflicts)
            if conflict_resolved
            else f"No conflicts – winning rule: '{winning_rule.name if winning_rule else 'none'}'"
        )

        if conflict_resolved:
            _LOGGER.debug("Conflict resolution: %s", description)

        return merged, winning_rule, conflict_resolved, description
