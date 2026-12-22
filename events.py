"""Random space station events and seeded event generator."""

from __future__ import annotations

import random
from collections.abc import Callable

import config
from station import Station


class Event:
    """A random event that can trigger during a simulation hour."""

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
        """Apply this event to ``station`` and return a short description."""
        return self._effect(station)

    def __repr__(self) -> str:
        return f"Event(name={self.name!r}, probability={self.probability:.3f})"


def _debris_hits_solar(station: Station) -> str:
    solar = station.systems.get("solar")
    if solar is None:
        return "Debris brushed past (no solar array)."
    dmg = solar.damage(config.EVENT_DEBRIS_DAMAGE)
    return f"Solar array damaged (-{dmg:.1f} health)."


def _life_support_fault(station: Station) -> str:
    ls = station.systems.get("life_support")
    if ls is None:
        return "Life support warning (no system)."
    dmg = ls.damage(config.EVENT_LIFE_SUPPORT_FAULT_DAMAGE)
    return f"Life support damaged (-{dmg:.1f} health)."


def _recycler_clog(station: Station) -> str:
    wr = station.systems.get("water_recycler")
    if wr is None:
        return "Recycler warning (no system)."
    dmg = wr.damage(config.EVENT_RECYCLER_CLOG_DAMAGE)
    return f"Water recycler clogged (-{dmg:.1f} health)."


def _solar_flare(station: Station) -> str:
    station.resources.change("power", -config.EVENT_SOLAR_FLARE_POWER_LOSS)
    return f"Power drained (-{config.EVENT_SOLAR_FLARE_POWER_LOSS:.1f} power)."


def default_events() -> list[Event]:
    """Return the configured default pool of random events."""
    return [
        Event("Debris Hit Solar", config.EVENT_DEBRIS_PROB, _debris_hits_solar),
        Event("Life Support Fault", config.EVENT_LIFE_SUPPORT_FAULT_PROB, _life_support_fault),
        Event("Recycler Clog", config.EVENT_RECYCLER_CLOG_PROB, _recycler_clog),
        Event("Solar Flare", config.EVENT_SOLAR_FLARE_PROB, _solar_flare),
    ]


class EventGenerator:
    """Triggers random events each hour using a seeded random generator."""

    def __init__(
        self,
        events: list[Event] | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self.events = list(events) if events is not None else default_events()
        self.rng = rng if rng is not None else random.Random()

    def trigger(self, station: Station) -> list[str]:
        """Roll each event once and apply any that trigger."""
        messages: list[str] = []
        for event in self.events:
            if self.rng.random() < event.probability:
                detail = event.apply(station)
                messages.append(f"{event.name}: {detail}")
        return messages
