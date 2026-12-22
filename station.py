"""Core station state: resources, crew, and subsystem orchestration."""

from __future__ import annotations

from dataclasses import dataclass

import config
from systems import LifeSupport, SolarArray, System, WaterRecycler

RESOURCE_NAMES = ("oxygen", "water", "power")


class Resources:
    """Tracks oxygen, water, and power, each clamped to 0-100."""

    def __init__(
        self,
        oxygen: float = config.STARTING_OXYGEN,
        water: float = config.STARTING_WATER,
        power: float = config.STARTING_POWER,
    ) -> None:
        self.oxygen = self._clamp(oxygen)
        self.water = self._clamp(water)
        self.power = self._clamp(power)

    @staticmethod
    def _clamp(value: float) -> float:
        return max(config.MIN_RESOURCE, min(config.MAX_RESOURCE, float(value)))

    def change(self, name: str, amount: float) -> float:
        """Adjust resource ``name`` by ``amount``, clamped to 0-100."""
        if name not in RESOURCE_NAMES:
            raise ValueError(f"Unknown resource {name!r}; expected one of {RESOURCE_NAMES}")
        new_value = self._clamp(getattr(self, name) + float(amount))
        setattr(self, name, new_value)
        return new_value

    def snapshot(self) -> dict[str, float]:
        """Return a rounded copy of current resource levels."""
        return {
            "oxygen": round(self.oxygen, 2),
            "water": round(self.water, 2),
            "power": round(self.power, 2),
        }

    def __repr__(self) -> str:
        return (
            f"Resources(oxygen={self.oxygen:.1f}, "
            f"water={self.water:.1f}, power={self.power:.1f})"
        )


@dataclass
class CrewMember:
    """A crew member who can repair station systems."""

    name: str
    repair_skill: float


class Station:
    """Holds station resources, subsystems, and crew."""

    def __init__(
        self,
        resources: Resources | None = None,
        systems: dict[str, System] | None = None,
        crew: list[CrewMember] | None = None,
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

        if crew is None:
            self.crew = [
                CrewMember(name=name, repair_skill=skill)
                for name, skill in config.DEFAULT_CREW
            ]
        else:
            self.crew = list(crew)

    def update_systems(self, hour: int) -> dict[str, bool]:
        """Update all systems (solar first). Returns which systems ran."""
        ordered = sorted(
            self.systems.values(),
            key=lambda s: 0 if isinstance(s, SolarArray) else 1,
        )
        ran: dict[str, bool] = {}
        for system in ordered:
            ran[system.name] = system.update(self.resources, hour)
        return ran

    def consume_crew_resources(self) -> None:
        """Subtract hourly crew oxygen and water consumption."""
        self.resources.change("oxygen", -config.CREW_OXYGEN_USE)
        self.resources.change("water", -config.CREW_WATER_USE)

    def apply_wear(self) -> None:
        """Apply hourly wear damage to every system."""
        for system in self.systems.values():
            system.damage(config.HOURLY_WEAR)

    def update(self, hour: int) -> None:
        """Run system updates, crew consumption, and hourly wear."""
        self.update_systems(hour)
        self.consume_crew_resources()
        self.apply_wear()

    def is_alive(self) -> bool:
        """Return True while both oxygen and water remain above zero."""
        return self.resources.oxygen > 0.0 and self.resources.water > 0.0

    def failure_reason(self) -> str | None:
        """Return why the station failed, or None if still alive."""
        depleted = [
            name for name in ("oxygen", "water") if getattr(self.resources, name) <= 0.0
        ]
        if not depleted:
            return None
        return f"Depleted {' and '.join(depleted)}"

    def health_snapshot(self) -> dict[str, float]:
        """Return a rounded mapping of system name to health."""
        return {name: round(sys.health, 2) for name, sys in self.systems.items()}
