"""Commander interface and action model.

HumanCommander (Phase 3) and RuleBasedCommander (Phase 4) will be added here.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from station import Station

VALID_ACTION_KINDS = ("repair", "toggle", "wait")


@dataclass(frozen=True)
class Action:
    """A single action returned by a commander for one hourly tick."""

    kind: str
    target: str | None = None
    crew_member: str | None = None

    def __str__(self) -> str:
        if self.kind == "repair" and self.target:
            if self.crew_member:
                return f"repair {self.target} ({self.crew_member})"
            return f"repair {self.target}"
        if self.target:
            return f"{self.kind} {self.target}"
        return self.kind


class Commander(ABC):
    """Abstract interface implemented by human and AI commanders."""

    @abstractmethod
    def decide(self, station: Station, hour: int) -> Action:
        """Choose one action given the current station state and hour."""
