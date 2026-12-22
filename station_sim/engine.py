"""Simulation engine driving the hourly space station tick loop."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from .commanders import Action, Commander
from .events import Event, EventGenerator, default_events
from .station import Station


@dataclass
class TickRecord:
    """Logged snapshot for a single simulation hour."""

    hour: int
    events: list[str] = field(default_factory=list)
    action: str = "wait"
    action_detail: str = ""
    resources: dict[str, float] = field(default_factory=dict)
    system_health: dict[str, float] = field(default_factory=dict)
    alive: bool = True
    death_reason: str | None = None


class Simulation:
    """Runs the tick loop: events -> commander action -> system update -> log."""

    def __init__(
        self,
        station: Station,
        commander: Commander,
        events: list[Event] | None = None,
        seed: int | None = None,
    ) -> None:
        self.station = station
        self.commander = commander
        self.events = list(events) if events is not None else default_events()
        self.rng = random.Random(seed)
        self.event_generator = EventGenerator(self.events, rng=self.rng)
        self.history: list[TickRecord] = []
        self.hour = 0

    def _apply_action(self, action: Action) -> str:
        kind = action.kind.strip().lower()
        target = action.target.strip().lower() if action.target else None

        if kind == "wait":
            return "Conserved crew effort (no action taken)."

        if kind == "repair":
            if not target or target not in self.station.systems:
                return f"Invalid repair target: {action.target!r}."
            system = self.station.systems[target]
            skill = self.station.best_repair_skill()
            restored = system.repair(skill)
            return f"Repaired {target} (+{restored:.1f} health -> {system.health:.1f})."

        if kind in ("toggle", "shutdown", "enable"):
            if not target or target not in self.station.systems:
                return f"Invalid target: {action.target!r}."
            system = self.station.systems[target]
            if kind == "shutdown":
                system.enabled = False
            elif kind == "enable":
                system.enabled = True
            else:
                system.enabled = not system.enabled
            state = "enabled" if system.enabled else "disabled"
            return f"{target} {state}."

        return f"Unknown action: {action!r}."

    def step(self) -> TickRecord:
        """Advance the simulation by one hour and return its logged record."""
        self.hour += 1

        triggered = self.event_generator.trigger(self.station)
        action = self.commander.decide(self.station)
        action_detail = self._apply_action(action)
        self.station.update(self.hour)

        alive = self.station.is_alive()
        reason = None if alive else self.station.death_reason()

        record = TickRecord(
            hour=self.hour,
            events=triggered,
            action=str(action),
            action_detail=action_detail,
            resources=self.station.resources.snapshot(),
            system_health=self.station.system_health_snapshot(),
            alive=alive,
            death_reason=reason,
        )
        self.history.append(record)
        return record

    def run(self, max_hours: int = 168) -> list[TickRecord]:
        """Run up to ``max_hours`` ticks, stopping early if the station fails."""
        for _ in range(max_hours):
            record = self.step()
            if not record.alive:
                break
        return self.history
