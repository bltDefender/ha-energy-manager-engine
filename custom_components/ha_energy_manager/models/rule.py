"""Rule data models.

These dataclasses represent the structure of a declarative rule as loaded
from a YAML rule package.  Rules are the only way to express fachliche
(domain) logic – no business rules are hard-coded in Python.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class RuleCondition:
    """A single condition that must evaluate to ``True`` for a rule to match.

    Conditions compare a context field against either a literal value or
    another context field (via ``field_ref``).

    Supported operators: ``==``, ``!=``, ``>``, ``>=``, ``<``, ``<=``,
    ``is_true``, ``is_false``, ``is_none``, ``is_not_none``.
    """

    field: str
    """Name of the context field to evaluate."""

    operator: str
    """Comparison operator."""

    value: Any = None
    """Literal value to compare against (mutually exclusive with ``field_ref``)."""

    field_ref: str | None = None
    """Name of another context field to compare against.
    When set, ``value`` is ignored.
    """


@dataclass(frozen=True)
class RuleResult:
    """The outcome produced by a matching rule.

    ``actions`` is a dict mapping resolution-context keys to their
    desired values.  The Decision Engine merges all matched-rule actions
    (highest-priority rule wins on conflict) into the final ``TargetState``.

    Example::

        RuleResult(actions={"wallbox_mode": "charge", "wallbox_current_a": "auto"})
    """

    actions: dict[str, Any]


@dataclass
class Rule:
    """A declarative rule loaded from a YAML rule package.

    Rules are entirely data-driven.  The Rule Engine evaluates them
    against the current context without any hard-coded domain logic.
    """

    name: str
    """Unique rule identifier within its package."""

    version: str
    """Semantic version string of this rule (e.g. ``"1.0.0"``)."""

    description: str
    """Human-readable description of the rule's intent."""

    priority: int
    """Rule priority [0, 100].  Higher value = evaluated earlier on conflict."""

    conditions: list[RuleCondition]
    """All conditions that must hold for this rule to fire."""

    result: RuleResult
    """Actions to apply when this rule matches."""

    reason: str
    """Human-readable explanation produced when this rule fires."""

    author: str = "system"
    enabled: bool = True
    tags: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not (0 <= self.priority <= 100):
            raise ValueError(
                f"Rule priority must be in [0, 100], got {self.priority} "
                f"for rule '{self.name}'"
            )


@dataclass
class RulePackage:
    """A collection of rules loaded from a single YAML file."""

    name: str
    """Package name (typically the filename without extension)."""

    version: str
    """Package version string."""

    author: str
    rules: list[Rule]

    description: str = ""


@dataclass(frozen=True)
class RuleEvaluationResult:
    """The result of evaluating a single rule against the current context."""

    rule: Rule
    """The rule that was evaluated."""

    matched: bool
    """Whether all conditions of the rule evaluated to ``True``."""

    unmatched_conditions: list[str]
    """Human-readable descriptions of conditions that did NOT match.
    Empty when ``matched=True``.
    """

    @property
    def rule_name(self) -> str:
        return self.rule.name
