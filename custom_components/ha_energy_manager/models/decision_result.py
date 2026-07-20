"""Decision transparency and audit models.

Every ``TargetState`` produced by the Decision Engine is accompanied by a
``DecisionRecord`` that fully documents the decision-making process.
This enables the Dashboard to display complete, human-readable explanations.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from custom_components.ha_energy_manager.models.rule import (
        Rule,
        RuleEvaluationResult,
    )


@dataclass
class DecisionRecord:
    """Complete audit record for a single Decision Engine cycle.

    Contains all information needed to reconstruct and explain every
    decision: which rules were evaluated, which matched, which rule won,
    and why other rules were not applied.
    """

    timestamp: datetime
    """Time at which this decision was made."""

    evaluated_rules: list[RuleEvaluationResult]
    """All rules that were evaluated in this cycle, in evaluation order."""

    matched_rules: list[RuleEvaluationResult]
    """Subset of ``evaluated_rules`` where all conditions matched."""

    winning_rule: Rule | None
    """The rule that determined the final target state.
    None only if no rule matched and defaults were applied.
    """

    explanation_short: str
    """One-sentence human-readable summary, e.g. 'Fahrzeug wird geladen.'"""

    explanation_detail: str
    """Full explanation of the decision, suitable for the Dashboard."""

    input_summary: dict[str, Any] = field(default_factory=dict)
    """Snapshot of key input values used during this cycle.
    Used for retrospective analysis and debugging.
    """

    conflict_resolved: bool = False
    """Whether multiple matching rules had to be conflict-resolved."""

    conflict_reason: str = ""
    """Human-readable description of how any conflict was resolved."""

    @property
    def evaluated_count(self) -> int:
        return len(self.evaluated_rules)

    @property
    def matched_count(self) -> int:
        return len(self.matched_rules)

    @property
    def rejected_rules(self) -> list[RuleEvaluationResult]:
        """All rules that did NOT match."""
        return [r for r in self.evaluated_rules if not r.matched]
