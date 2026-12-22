"""Simulation engine driving the hourly tick loop."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

import config
from commanders import Action, Commander
from events import Event, EventGenerator, default_events
from station import CrewMember, Station


@dataclass
class TickRecord:
    """Snapshot logged at the end of each simulation hour."""

    hour: int
    sunlit: bool
    events: list[str] = field(default_factory=list)
    action: str = "wait"
    action_detail: str = ""
    resources: dict[str, float] = field(default_factory=dict)
    system_health: dict[str, float] = field(default_factory=dict)
    systems_enabled: dict[str, bool] = field(default_factory=dict)
    alive: bool = True
    status: str = "running"  # "running", "win", or "loss"
    failure_reason: str | None = None


class Simulation:
    """Runs the tick loop without knowing which Commander is attached.

    Tick order:
    1. Events
    2. Commander action
    3. System updates
    4. Crew consumption
    5. Wear
    6. Log
    7. Win/loss check
    """

    def __init__(
        self,
        station: Station,
        commander: Commander,
        events: list[Event] | None = None,
        seed: int | None = None,
        target_hours: int = config.TARGET_HOURS,
    ) -> None:
        self.station = station
        self.commander = commander
        self.rng = random.Random(seed)
        self.event_generator = EventGenerator(
            events if events is not None else default_events(),
            rng=self.rng,
        )
        self.target_hours = int(target_hours)
        self.history: list[TickRecord] = []
        self.hour = 0
        self.status = "running"

    def _select_crew_member(self, name: str | None) -> CrewMember | None:
        if not self.station.crew:
            return None
        if name is not None:
            lower = name.strip().lower()
            for member in self.station.crew:
                if member.name.lower() == lower:
                    return member
        # Default to the most skilled crew member when unspecified.
        return max(self.station.crew, key=lambda c: c.repair_skill)

    def _apply_action(self, action: Action) -> str:
        kind = action.kind.strip().lower()
        target = action.target.strip().lower() if action.target else None

        if kind == "wait":
            return "No action taken."

        if kind == "repair":
            if not target or target not in self.station.systems:
                return f"Invalid repair target: {action.target!r}."
            member = self._select_crew_member(action.crew_member)
            if member is None:
                return "No crew available for repair."
            system = self.station.systems[target]
            restored = system.repair(member.repair_skill)
            return (
                f"{member.name} repaired {target} "
                f"(+{restored:.1f} health -> {system.health:.1f})."
            )

        if kind == "toggle":
            if not target or target not in self.station.systems:
                return f"Invalid toggle target: {action.target!r}."
            system = self.station.systems[target]
            system.enabled = not system.enabled
            state = "enabled" if system.enabled else "disabled"
            return f"{target} {state}."

        return f"Unknown action: {action!r}."

    def step(self) -> TickRecord:
        """Advance the simulation by one hour and return its logged record."""
        # 1. Events
        triggered = self.event_generator.trigger(self.station)

        # 2. Commander action
        action = self.commander.decide(self.station, self.hour)
        action_detail = self._apply_action(action)

        # 3. System updates
        self.station.update_systems(self.hour)

        # 4. Crew consumption
        self.station.consume_crew_resources()

        # 5. Wear
        self.station.apply_wear()

        current_hour = self.hour + 1
        sunlit = config.is_sunlit(self.hour)
        self.hour = current_hour

        # 7. Win/loss check (evaluated to record status in step 6 log)
        alive = self.station.is_alive()
        failure_reason = None if alive else self.station.failure_reason()
        if not alive:
            self.status = "loss"
        elif self.hour >= self.target_hours:
            self.status = "win"
        else:
            self.status = "running"

        # 6. Log
        record = TickRecord(
            hour=self.hour,
            sunlit=sunlit,
            events=triggered,
            action=str(action),
            action_detail=action_detail,
            resources=self.station.resources.snapshot(),
            system_health=self.station.health_snapshot(),
            systems_enabled={name: sys.enabled for name, sys in self.station.systems.items()},
            alive=alive,
            status=self.status,
            failure_reason=failure_reason,
        )
        self.history.append(record)
        return record

    def run(self, max_hours: int | None = None) -> list[TickRecord]:
        """Run until win, loss, or ``max_hours`` ticks complete."""
        limit = self.target_hours if max_hours is None else int(max_hours)
        for _ in range(limit):
            record = self.step()
            if record.status != "running":
                break
        return self.history
