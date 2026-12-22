"""Station subsystems that produce and consume resources each hour."""

from __future__ import annotations

from typing import TYPE_CHECKING

import config

if TYPE_CHECKING:
    from station import Resources


class System:
    """Base class for a repairable space station subsystem."""

    def __init__(
        self,
        name: str,
        health: float = config.STARTING_HEALTH,
        enabled: bool = True,
    ) -> None:
        self.name = name
        self.health = max(config.MIN_HEALTH, min(config.MAX_HEALTH, float(health)))
        self.enabled = enabled

    @property
    def efficiency(self) -> float:
        """Operating efficiency in [0.0, 1.0], scaling linearly with health."""
        if not self.enabled or self.health <= config.MIN_HEALTH:
            return 0.0
        return self.health / config.MAX_HEALTH

    def update(self, resources: Resources, hour: int) -> bool:
        """Run this system for one hour. Returns True if it ran."""
        return self.enabled and self.health > config.MIN_HEALTH

    def damage(self, amount: float) -> float:
        """Reduce health by ``amount`` (clamped at 0). Returns damage applied."""
        before = self.health
        self.health = max(config.MIN_HEALTH, self.health - max(0.0, float(amount)))
        return before - self.health

    def repair(self, skill: float) -> float:
        """Restore health scaled by crew ``skill``. Returns health restored."""
        before = self.health
        amount = config.REPAIR_BASE_AMOUNT * max(0.0, float(skill))
        self.health = min(config.MAX_HEALTH, self.health + amount)
        return self.health - before

    def __repr__(self) -> str:
        state = "ON" if self.enabled else "OFF"
        return f"{self.__class__.__name__}(name={self.name!r}, health={self.health:.1f}, {state})"


class SolarArray(System):
    """Generates electrical power during sunlit orbital hours."""

    def __init__(
        self,
        name: str = "solar",
        health: float = config.STARTING_HEALTH,
        enabled: bool = True,
    ) -> None:
        super().__init__(name=name, health=health, enabled=enabled)

    def update(self, resources: Resources, hour: int) -> bool:
        """Add power if enabled, healthy, and the station is in sunlight."""
        if not self.enabled or self.health <= config.MIN_HEALTH:
            return False
        if not config.is_sunlit(hour):
            return False
        resources.change("power", config.SOLAR_POWER_OUTPUT * self.efficiency)
        return True


class LifeSupport(System):
    """Converts power and water into breathable oxygen."""

    def __init__(
        self,
        name: str = "life_support",
        health: float = config.STARTING_HEALTH,
        enabled: bool = True,
    ) -> None:
        super().__init__(name=name, health=health, enabled=enabled)

    def update(self, resources: Resources, hour: int) -> bool:
        """Run only if enabled, healthy, and enough power and water exist."""
        if not self.enabled or self.health <= config.MIN_HEALTH:
            return False
        if (
            resources.power < config.LIFE_SUPPORT_POWER_USE
            or resources.water < config.LIFE_SUPPORT_WATER_USE
        ):
            return False
        resources.change("power", -config.LIFE_SUPPORT_POWER_USE)
        resources.change("water", -config.LIFE_SUPPORT_WATER_USE)
        resources.change("oxygen", config.LIFE_SUPPORT_OXYGEN_OUTPUT * self.efficiency)
        return True


class WaterRecycler(System):
    """Consumes power to recover water."""

    def __init__(
        self,
        name: str = "water_recycler",
        health: float = config.STARTING_HEALTH,
        enabled: bool = True,
    ) -> None:
        super().__init__(name=name, health=health, enabled=enabled)

    def update(self, resources: Resources, hour: int) -> bool:
        """Run only if enabled, healthy, and enough power exists."""
        if not self.enabled or self.health <= config.MIN_HEALTH:
            return False
        if resources.power < config.WATER_RECYCLER_POWER_USE:
            return False
        resources.change("power", -config.WATER_RECYCLER_POWER_USE)
        resources.change("water", config.WATER_RECYCLER_WATER_OUTPUT * self.efficiency)
        return True
