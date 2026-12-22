"""Random space station events and failures."""

from __future__ import annotations

import random
from typing import Callable

from .station import Station


class Event:
    """A random event that can trigger during a simulation tick."""

    def __init__(
        self,
        name: str,
        probability: float,
        effect: Callable[[Station], str],
    ) -> None:
        self.name = name
        self.probability = max(0.0, min(1.0, float(probability)))
        self._effect = effect

    def apply(self, station: Station) -> str:
        """Apply this event to ``station`` and return a short summary."""
        return self._effect(station)

    def __repr__(self) -> str:
        return f"Event(name={self.name!r}, probability={self.probability:.3f})"


def _micrometeoroid_hit(station: Station) -> str:
    solar = station.systems.get("solar")
    if solar is None:
        return "Micrometeoroid brushed the hull (no solar array to damage)."
    dmg = solar.damage(18.0)
    return f"Solar array damaged (-{dmg:.1f} health)."


def _power_surge(station: Station) -> str:
    station.resources.change("power", -12.0)
    life_support = station.systems.get("life_support")
    if life_support is not None:
        dmg = life_support.damage(12.0)
        return f"Power surge (-12.0 power, life_support -{dmg:.1f} health)."
    return "Power surge (-12.0 power)."


def _pipe_leak(station: Station) -> str:
    station.resources.change("water", -10.0)
    recycler = station.systems.get("water_recycler")
    if recycler is not None:
        dmg = recycler.damage(14.0)
        return f"Pipe leak (-10.0 water, water_recycler -{dmg:.1f} health)."
    return "Pipe leak (-10.0 water)."


def _oxygen_valve_stuck(station: Station) -> str:
    station.resources.change("oxygen", -9.0)
    life_support = station.systems.get("life_support")
    if life_support is not None:
        dmg = life_support.damage(10.0)
        return f"Oxygen valve stuck (-9.0 oxygen, life_support -{dmg:.1f} health)."
    return "Oxygen valve stuck (-9.0 oxygen)."


def _solar_flare(station: Station) -> str:
    station.resources.change("power", 12.0)
    solar = station.systems.get("solar")
    if solar is not None:
        dmg = solar.damage(8.0)
        return f"Solar flare (+12.0 power, solar -{dmg:.1f} health)."
    return "Solar flare (+12.0 power)."


def default_events() -> list[Event]:
    """Return the default pool of random space station events."""
    return [
        Event("Micrometeoroid Hit", 0.08, _micrometeoroid_hit),
        Event("Power Surge", 0.07, _power_surge),
        Event("Pipe Leak", 0.07, _pipe_leak),
        Event("Oxygen Valve Stuck", 0.06, _oxygen_valve_stuck),
        Event("Solar Flare", 0.05, _solar_flare),
    ]


class EventGenerator:
    """Rolls random events against a seeded RNG."""

    def __init__(
        self,
        events: list[Event] | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self.events = list(events) if events is not None else default_events()
        self.rng = rng if rng is not None else random.Random()

    def trigger(self, station: Station) -> list[str]:
        """Trigger any events that pass their probability roll this tick."""
        descriptions: list[str] = []
        for event in self.events:
            if self.rng.random() < event.probability:
                detail = event.apply(station)
                descriptions.append(f"{event.name}: {detail}")
        return descriptions
