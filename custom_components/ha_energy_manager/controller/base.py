"""Abstract Controller protocol and result model.

All controller implementations must satisfy this protocol.  The Decision
Engine does not depend on any concrete controller.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from custom_components.ha_energy_manager.models.target_state import TargetState


@dataclass
class ControllerResult:
    """Result returned by a controller after applying a ``TargetState``.

    Controllers report whether each device was commanded successfully,
    and provide a summary of what happened.
    """

    success: bool
    """True when all commands were applied without error."""

    applied_commands: list[str] = field(default_factory=list)
    """Human-readable list of commands that were sent."""

    errors: list[str] = field(default_factory=list)
    """Human-readable list of errors that occurred."""

    @property
    def has_errors(self) -> bool:
        return len(self.errors) > 0


@runtime_checkable
class ControllerProtocol(Protocol):
    """Protocol for device controllers.

    A controller receives a ``TargetState`` from the Decision Engine and
    translates it into concrete device commands.

    Controllers must not contain any optimisation logic.
    Controllers must handle communication errors gracefully.
    """

    @property
    def controller_id(self) -> str:
        """Unique identifier for this controller."""
        ...

    async def apply_target_state(self, state: TargetState) -> ControllerResult:
        """Apply the desired target state to the controlled devices.

        Args:
            state: The desired target state computed by the Decision Engine.

        Returns:
            ``ControllerResult`` describing what was applied and any errors.
        """
        ...
