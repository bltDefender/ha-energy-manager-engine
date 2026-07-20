"""Rule condition evaluator.

Evaluates individual ``RuleCondition`` objects against a flat context
dictionary.  The context is built by the ``ContextBuilder`` from
``SensorData`` and ``ForecastData`` before each decision cycle.

Supported operators
-------------------
==          equality (strict)
!=          inequality (strict)
>           greater than
>=          greater than or equal
<           less than
<=          less than or equal
is_true     field is truthy
is_false    field is falsy
is_none     field is None or absent
is_not_none field is not None and present
"""

from __future__ import annotations

import logging
from typing import Any

from custom_components.ha_energy_manager.models.rule import RuleCondition

_LOGGER = logging.getLogger(__name__)

Context = dict[str, Any]


class ConditionEvaluationError(Exception):
    """Raised when a condition cannot be evaluated (e.g. missing field)."""


def _get_field(context: Context, field: str) -> Any:
    """Return the value of ``field`` from ``context``.

    Missing fields are treated as ``None``.
    """
    return context.get(field)


def _resolve_rhs(
    condition: RuleCondition, context: Context
) -> Any:
    """Return the right-hand side value for the comparison.

    If ``condition.field_ref`` is set, look up that field in the context.
    Otherwise return the literal ``condition.value``.
    """
    if condition.field_ref is not None:
        return _get_field(context, condition.field_ref)
    return condition.value


def evaluate_condition(condition: RuleCondition, context: Context) -> tuple[bool, str]:
    """Evaluate a single condition against the context.

    Returns:
        A tuple ``(matched, description)`` where ``matched`` is ``True`` when
        the condition holds and ``description`` is a human-readable string
        explaining the result.
    """
    lhs = _get_field(context, condition.field)
    rhs = _resolve_rhs(condition, context)
    op = condition.operator

    try:
        if op == "is_true":
            result = bool(lhs)
            desc = f"{condition.field} is {'truthy' if result else 'falsy'}"
            return result, desc

        if op == "is_false":
            result = not bool(lhs)
            desc = f"{condition.field} is {'falsy' if result else 'truthy'}"
            return result, desc

        if op == "is_none":
            result = lhs is None
            desc = f"{condition.field} is {'None' if result else 'not None'}"
            return result, desc

        if op == "is_not_none":
            result = lhs is not None
            desc = f"{condition.field} is {'not None' if result else 'None'}"
            return result, desc

        # Comparison operators require both sides to be comparable
        rhs_label = (
            f"context[{condition.field_ref}]={rhs}"
            if condition.field_ref
            else str(rhs)
        )

        if op == "==":
            result = lhs == rhs
        elif op == "!=":
            result = lhs != rhs
        elif op == ">":
            result = _numeric(lhs, condition.field) > _numeric(rhs, rhs_label)
        elif op == ">=":
            result = _numeric(lhs, condition.field) >= _numeric(rhs, rhs_label)
        elif op == "<":
            result = _numeric(lhs, condition.field) < _numeric(rhs, rhs_label)
        elif op == "<=":
            result = _numeric(lhs, condition.field) <= _numeric(rhs, rhs_label)
        else:
            # Should never happen – the loader validates operators at load time
            raise ConditionEvaluationError(f"Unknown operator '{op}'")

        desc = (
            f"{condition.field}={lhs!r} {op} {rhs_label} → {result}"
        )
        return result, desc

    except (TypeError, ValueError) as exc:
        _LOGGER.warning(
            "Condition evaluation failed for field '%s' op '%s': %s",
            condition.field,
            op,
            exc,
        )
        return False, f"{condition.field} {op} {rhs} → ERROR: {exc}"


def _numeric(value: Any, label: str) -> float:
    """Convert ``value`` to float, raising a descriptive error on failure."""
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"Cannot convert '{label}' value {value!r} to a number: {exc}"
        ) from exc


class ConditionEvaluator:
    """Evaluates a list of conditions against a context dictionary.

    All conditions in a rule must hold (logical AND) for the rule to match.
    """

    def evaluate_all(
        self, conditions: list[RuleCondition], context: Context
    ) -> tuple[bool, list[str]]:
        """Evaluate all conditions.

        Returns:
            ``(all_matched, unmatched_descriptions)`` where
            ``all_matched`` is ``True`` only when every condition passes and
            ``unmatched_descriptions`` lists the conditions that did not match.
        """
        unmatched: list[str] = []
        for condition in conditions:
            matched, description = evaluate_condition(condition, context)
            if not matched:
                unmatched.append(description)

        return len(unmatched) == 0, unmatched
