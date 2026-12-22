"""Commander interface and human / rule-based AI implementations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from .station import Station


@dataclass(frozen=True)
class Action:
    """An instruction issued by a commander during a single tick."""

    kind: str
    target: str | None = None

    def __str__(self) -> str:
        if self.target:
            return f"{self.kind} {self.target}"
        return self.kind


class Commander(ABC):
    """Interface implemented by both human and AI commanders."""

    @abstractmethod
    def decide(self, station: Station) -> Action:
        """Choose an action based on the current station state."""


class HumanCommander(Commander):
    """Interactive CLI commander that prompts the user each tick."""

    def decide(self, station: Station) -> Action:
        res = station.resources
        print(
            f"\n[Hour {station.hour + 1}] "
            f"O2: {res.oxygen:5.1f} | Power: {res.power:5.1f} | Water: {res.water:5.1f}"
        )
        print("Systems:")
        for name, sys in station.systems.items():
            status = "ON" if sys.enabled else "OFF"
            print(f"  - {name:15s} health={sys.health:5.1f}  power_use={sys.power_use:4.1f}  [{status}]")

        print("Actions: repair <system> | toggle <system> | wait")
        while True:
            raw = input("Command> ").strip().lower()
            if not raw or raw == "wait":
                return Action("wait")
            parts = raw.split()
            kind = parts[0]
            if kind in ("repair", "toggle", "shutdown", "enable") and len(parts) == 2:
                target = parts[1]
                if target in station.systems:
                    return Action(kind, target)
                print(f"Unknown system '{target}'. Choose from: {', '.join(station.systems)}")
                continue
            print("Invalid command. Examples: 'repair solar', 'toggle water_recycler', 'wait'.")


class RuleBasedCommander(Commander):
    """AI commander that prioritizes repairs based on resource urgency and health."""

    def __init__(self, repair_threshold: float = 95.0) -> None:
        self.repair_threshold = float(repair_threshold)

    def decide(self, station: Station) -> Action:
        if not station.systems:
            return Action("wait")

        # Re-enable any disabled healthy system automatically.
        for name, sys in station.systems.items():
            if not sys.enabled and sys.health >= 40.0:
                return Action("enable", name)

        res = station.resources
        # Map each critical resource to the system that produces it.
        urgency_order: list[tuple[float, str]] = [
            (res.power, "solar"),
            (res.oxygen, "life_support"),
            (res.water, "water_recycler"),
        ]
        urgency_order.sort(key=lambda item: item[0])

        # First priority: if a resource is critically low (< 35), repair its producer.
        for level, system_name in urgency_order:
            system = station.systems.get(system_name)
            if system is not None and level < 35.0 and system.health < 98.0:
                return Action("repair", system_name)

        # Second priority: repair the most damaged system below the threshold.
        damaged = [
            sys for sys in station.systems.values() if sys.health < self.repair_threshold
        ]
        if damaged:
            worst = min(damaged, key=lambda s: s.health)
            return Action("repair", worst.name)

        return Action("wait")
