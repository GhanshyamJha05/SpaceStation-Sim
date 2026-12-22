"""Central configuration for all space station simulation parameters."""

from __future__ import annotations

# Simulation target
TARGET_HOURS: int = 720

# Resource bounds and starting values
MIN_RESOURCE: float = 0.0
MAX_RESOURCE: float = 100.0
STARTING_OXYGEN: float = 100.0
STARTING_WATER: float = 100.0
STARTING_POWER: float = 100.0

# System defaults
STARTING_HEALTH: float = 100.0
MIN_HEALTH: float = 0.0
MAX_HEALTH: float = 100.0
HOURLY_WEAR: float = 0.5
REPAIR_BASE_AMOUNT: float = 25.0

# Crew configuration (3 crew members, repair_skill in 0.8 - 1.2)
DEFAULT_CREW: tuple[tuple[str, float], ...] = (
    ("Alex", 1.2),
    ("Maya", 1.0),
    ("Sam", 0.8),
)
CREW_OXYGEN_USE: float = 3.0
CREW_WATER_USE: float = 1.5

# Sunlight cycle: 8 hours lit, then 4 hours dark, repeating
LIGHT_HOURS: int = 8
DARK_HOURS: int = 4
CYCLE_HOURS: int = LIGHT_HOURS + DARK_HOURS

# System production / consumption recipes (at 100% health)
SOLAR_POWER_OUTPUT: float = 20.0

LIFE_SUPPORT_POWER_USE: float = 6.0
LIFE_SUPPORT_WATER_USE: float = 1.0
LIFE_SUPPORT_OXYGEN_OUTPUT: float = 6.0

WATER_RECYCLER_POWER_USE: float = 3.0
WATER_RECYCLER_WATER_OUTPUT: float = 3.0

# Random event probabilities and magnitudes per hour
EVENT_DEBRIS_PROB: float = 0.08
EVENT_DEBRIS_DAMAGE: float = 40.0

EVENT_LIFE_SUPPORT_FAULT_PROB: float = 0.05
EVENT_LIFE_SUPPORT_FAULT_DAMAGE: float = 30.0

EVENT_RECYCLER_CLOG_PROB: float = 0.06
EVENT_RECYCLER_CLOG_DAMAGE: float = 30.0

EVENT_SOLAR_FLARE_PROB: float = 0.03
EVENT_SOLAR_FLARE_POWER_LOSS: float = 20.0


def is_sunlit(hour: int) -> bool:
    """Return True if the station is in sunlight during the given hour."""
    return (hour % CYCLE_HOURS) < LIGHT_HOURS
