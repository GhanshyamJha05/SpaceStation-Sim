"""Station systems that produce and consume resources each hourly tick."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .station import Resources


class System:
    """Base class for a repairable space station subsystem."""

    def __init__(
        self,
        name: str,
        health: float = 100.0,
        power_use: float = 0.0,
        enabled: bool = True,
    ) -> None:
        self.name = name
        self.health = max(0.0, min(100.0, float(health)))
        self.power_use = float(power_use)
        self.enabled = enabled

    @property
    def efficiency(self) -> float:
        """Operating efficiency in [0.0, 1.0], scaling with health."""
        if not self.enabled or self.health <= 0.0:
            return 0.0
        return self.health / 100.0

    def update(self, resources: Resources, hour: int) -> None:
        """Apply this system's hourly effect to ``resources``."""
        if not self.enabled or self.health <= 0.0:
            return
        if self.power_use > 0.0:
            resources.change("power", -self.power_use)

    def repair(self, skill: float) -> float:
        """Restore health based on crew repair skill. Returns amount restored."""
        before = self.health
        amount = max(0.0, float(skill))
        self.health = min(100.0, self.health + amount)
        if self.health > 0.0:
            self.enabled = True
        return self.health - before

    def damage(self, amount: float) -> float:
        """Reduce health by ``amount``. Returns actual damage applied."""
        before = self.health
        self.health = max(0.0, self.health - max(0.0, float(amount)))
        return before - self.health

    def __repr__(self) -> str:
        status = "ON" if self.enabled else "OFF"
        return (
            f"{self.__class__.__name__}(name={self.name!r}, "
            f"health={self.health:.1f}, power_use={self.power_use:.1f}, {status})"
        )


class SolarArray(System):
    """Generates electrical power during the sunlit portion of an orbit."""

    def __init__(
        self,
        name: str = "solar",
        health: float = 100.0,
        power_use: float = 0.0,
        peak_output: float = 30.0,
        orbit_hours: int = 12,
    ) -> None:
        super().__init__(name=name, health=health, power_use=power_use)
        self.peak_output = float(peak_output)
        self.orbit_hours = max(2, int(orbit_hours))

    def sunlight_factor(self, hour: int) -> float:
        """Return sunlight intensity in [0.0, 1.0] for the given simulation hour."""
        phase = (hour % self.orbit_hours) / self.orbit_hours
        # Half the orbit is sunlit (smooth cosine arc), half is in eclipse.
        intensity = math.sin(phase * 2.0 * math.pi)
        return max(0.0, intensity)

    def update(self, resources: Resources, hour: int) -> None:
        if not self.enabled or self.health <= 0.0:
            return
        output = self.peak_output * self.efficiency * self.sunlight_factor(hour)
        resources.change("power", output)


class LifeSupport(System):
    """Converts power and water into breathable oxygen."""

    def __init__(
        self,
        name: str = "life_support",
        health: float = 100.0,
        power_use: float = 4.0,
        water_use: float = 3.0,
        oxygen_output: float = 8.0,
    ) -> None:
        super().__init__(name=name, health=health, power_use=power_use)
        self.water_use = float(water_use)
        self.oxygen_output = float(oxygen_output)

    def update(self, resources: Resources, hour: int) -> None:
        if not self.enabled or self.health <= 0.0:
            return
        if resources.power < self.power_use or resources.water < self.water_use:
            # Insufficient input resources: scale output down proportionally.
            power_ratio = resources.power / self.power_use if self.power_use > 0 else 1.0
            water_ratio = resources.water / self.water_use if self.water_use > 0 else 1.0
            ratio = max(0.0, min(1.0, min(power_ratio, water_ratio)))
            if ratio <= 0.0:
                return
            resources.change("power", -self.power_use * ratio)
            resources.change("water", -self.water_use * ratio)
            resources.change("oxygen", self.oxygen_output * self.efficiency * ratio)
            return

        resources.change("power", -self.power_use)
        resources.change("water", -self.water_use)
        resources.change("oxygen", self.oxygen_output * self.efficiency)


class WaterRecycler(System):
    """Consumes power to recover clean water."""

    def __init__(
        self,
        name: str = "water_recycler",
        health: float = 100.0,
        power_use: float = 3.0,
        water_output: float = 5.5,
    ) -> None:
        super().__init__(name=name, health=health, power_use=power_use)
        self.water_output = float(water_output)

    def update(self, resources: Resources, hour: int) -> None:
        if not self.enabled or self.health <= 0.0:
            return
        if resources.power < self.power_use:
            ratio = resources.power / self.power_use if self.power_use > 0 else 1.0
            ratio = max(0.0, min(1.0, ratio))
            if ratio <= 0.0:
                return
            resources.change("power", -self.power_use * ratio)
            resources.change("water", self.water_output * self.efficiency * ratio)
            return

        resources.change("power", -self.power_use)
        resources.change("water", self.water_output * self.efficiency)
