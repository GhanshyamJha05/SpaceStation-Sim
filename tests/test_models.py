"""Unit tests for Phase 1: config, Resources, System subclasses, and Station."""

from __future__ import annotations

import config
from station import CrewMember, Resources, Station
from systems import LifeSupport, SolarArray, WaterRecycler


def test_resources_clamp_and_change() -> None:
    res = Resources(oxygen=150, water=-5, power=50)
    assert res.oxygen == 100.0
    assert res.water == 0.0
    assert res.power == 50.0

    assert res.change("oxygen", 20) == 100.0
    assert res.change("power", -80) == 0.0

    try:
        res.change("fuel", 10)
        raise AssertionError("Expected ValueError for unknown resource")
    except ValueError:
        pass


def test_sunlight_cycle_8_light_4_dark() -> None:
    for h in range(8):
        assert config.is_sunlit(h) is True
    for h in range(8, 12):
        assert config.is_sunlit(h) is False
    assert config.is_sunlit(12) is True
    assert config.is_sunlit(20) is False


def test_solar_array_output_and_health_scaling() -> None:
    solar = SolarArray()
    res = Resources(oxygen=50, water=50, power=50)

    assert solar.update(res, hour=0) is True
    assert res.power == 70.0

    assert solar.update(res, hour=8) is False  # dark hour
    assert res.power == 70.0

    solar.damage(50)  # 50% health -> +10 power
    assert solar.update(res, hour=1) is True
    assert res.power == 80.0

    solar.enabled = False
    assert solar.update(res, hour=2) is False
    assert res.power == 80.0


def test_life_support_resource_gate_and_scaling() -> None:
    ls = LifeSupport()

    # Not enough power: does not run
    low_power = Resources(oxygen=50, water=50, power=5)
    assert ls.update(low_power, hour=0) is False
    assert (low_power.oxygen, low_power.water, low_power.power) == (50.0, 50.0, 5.0)

    # Not enough water: does not run
    low_water = Resources(oxygen=50, water=0.5, power=50)
    assert ls.update(low_water, hour=0) is False
    assert (low_water.oxygen, low_water.water, low_water.power) == (50.0, 0.5, 50.0)

    # Normal run at 50% health
    res = Resources(oxygen=50, water=50, power=50)
    ls.damage(50)
    assert ls.update(res, hour=0) is True
    assert res.power == 44.0
    assert res.water == 49.0
    assert res.oxygen == 53.0


def test_water_recycler_resource_gate_and_scaling() -> None:
    wr = WaterRecycler()

    low_power = Resources(oxygen=50, water=50, power=2)
    assert wr.update(low_power, hour=0) is False
    assert (low_power.water, low_power.power) == (50.0, 2.0)

    res = Resources(oxygen=50, water=50, power=50)
    wr.damage(50)
    assert wr.update(res, hour=0) is True
    assert res.power == 47.0
    assert res.water == 51.5


def test_repair_scales_with_crew_skill() -> None:
    solar = SolarArray(health=20.0)
    alex = CrewMember(name="Alex", repair_skill=1.2)
    restored = solar.repair(alex.repair_skill)
    assert restored == 30.0
    assert solar.health == 50.0

    # Clamped at 100
    assert solar.repair(3.0) == 50.0
    assert solar.health == 100.0


def test_station_defaults_update_and_alive_rules() -> None:
    station = Station()
    assert len(station.crew) == 3
    assert station.resources.oxygen == 100.0
    assert station.resources.water == 100.0
    assert station.resources.power == 100.0
    assert all(sys.health == 100.0 for sys in station.systems.values())

    station.update(hour=0)
    # Solar adds +20 (clamped at 100), LS uses 6 power + 1 water -> +6 O2 (clamped),
    # WR uses 3 power -> +3 water (clamped), crew uses 3 O2 + 1.5 water, wear -0.5.
    assert station.resources.power == 91.0
    assert station.resources.oxygen == 97.0
    assert station.resources.water == 98.5
    assert all(sys.health == 99.5 for sys in station.systems.values())

    # Power at 0 is NOT defeat
    station.resources.change("power", -100)
    assert station.is_alive() is True

    # Water or oxygen at 0 IS defeat
    station.resources.change("water", -100)
    assert station.is_alive() is False
    assert station.failure_reason() == "Depleted water"
