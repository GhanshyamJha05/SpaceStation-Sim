"""Core station state: resources, crew, and subsystem orchestration."""

from __future__ import annotations

from dataclasses import dataclass

from .systems import LifeSupport, SolarArray, System, WaterRecycler

RESOURCE_NAMES = ("oxygen", "power", "water")


class Resources:
    """Tracks station oxygen, power, and water, each clamped to [0, 100]."""

    def __init__(
        self,
        oxygen: float = 80.0,
        power: float = 75.0,
        water: float = 75.0,
    ) -> None:
        self.oxygen = self._clamp(oxygen)
        self.power = self._clamp(power)
        self.water = self._clamp(water)

    @staticmethod
    def _clamp(value: float) -> float:
        return max(0.0, min(100.0, float(value)))

    def change(self, name: str, amount: float) -> float:
        """Adjust resource ``name`` by ``amount``, clamped to [0, 100].

        Returns the new resource value.
        """
        if name not in RESOURCE_NAMES:
            raise ValueError(f"Unknown resource {name!r}; expected one of {RESOURCE_NAMES}")
        new_value = self._clamp(getattr(self, name) + float(amount))
        setattr(self, name, new_value)
        return new_value

    def snapshot(self) -> dict[str, float]:
        """Return a copy of current resource levels."""
        return {
            "oxygen": round(self.oxygen, 2),
            "power": round(self.power, 2),
            "water": round(self.water, 2),
        }

    def __repr__(self) -> str:
        return (
            f"Resources(oxygen={self.oxygen:.1f}, "
            f"power={self.power:.1f}, water={self.water:.1f})"
        )


@dataclass
class CrewMember:
    """A crew member who consumes resources and can repair systems."""

    name: str
    repair_skill: float = 20.0


class Station:
    """Represents the space station, its resources, systems, and crew."""

    def __init__(
        self,
        resources: Resources | None = None,
        systems: dict[str, System] | None = None,
        crew: list[CrewMember] | None = None,
        oxygen_per_crew: float = 1.6,
        water_per_crew: float = 1.0,
        power_overhead: float = 1.5,
    ) -> None:
        self.resources = resources if resources is not None else Resources()
        if systems is None:
            default_systems: list[System] = [
                SolarArray(name="solar"),
                LifeSupport(name="life_support"),
                WaterRecycler(name="water_recycler"),
            ]
            self.systems: dict[str, System] = {sys.name: sys for sys in default_systems}
        else:
            self.systems = dict(systems)

        self.crew: list[CrewMember] = (
            list(crew)
            if crew is not None
            else [
                CrewMember(name="Alex", repair_skill=22.0),
                CrewMember(name="Maya", repair_skill=18.0),
            ]
        )
        self.oxygen_per_crew = float(oxygen_per_crew)
        self.water_per_crew = float(water_per_crew)
        self.power_overhead = float(power_overhead)
        self.hour = 0

    def best_repair_skill(self) -> float:
        """Return the highest repair skill among the crew (0 if no crew)."""
        if not self.crew:
            return 0.0
        return max(member.repair_skill for member in self.crew)

    def update(self, hour: int) -> None:
        """Advance station resources and systems by one hourly tick."""
        self.hour = hour

        # Crew and baseline habitat consumption.
        crew_count = len(self.crew)
        self.resources.change("oxygen", -self.oxygen_per_crew * crew_count)
        self.resources.change("water", -self.water_per_crew * crew_count)
        self.resources.change("power", -self.power_overhead)

        # Update power generation first so consumers can use newly produced power.
        ordered = sorted(
            self.systems.values(),
            key=lambda s: 0 if isinstance(s, SolarArray) else 1,
        )
        for system in ordered:
            system.update(self.resources, hour)

    def is_alive(self) -> bool:
        """Return True while all life-critical resources remain above zero."""
        return (
            self.resources.oxygen > 0.0
            and self.resources.water > 0.0
            and self.resources.power > 0.0
        )

    def death_reason(self) -> str | None:
        """Return a human-readable cause of failure, or None if alive."""
        depleted = [
            name for name in RESOURCE_NAMES if getattr(self.resources, name) <= 0.0
        ]
        if not depleted:
            return None
        return f"Depleted {', '.join(depleted)}"

    def system_health_snapshot(self) -> dict[str, float]:
        """Return a mapping of system name to rounded health."""
        return {name: round(sys.health, 2) for name, sys in self.systems.items()}
