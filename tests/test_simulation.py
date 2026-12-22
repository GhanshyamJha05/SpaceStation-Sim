"""Unit tests for the space station simulation."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from station_sim import (
    Action,
    Commander,
    Event,
    LifeSupport,
    Resources,
    RuleBasedCommander,
    Simulation,
    SolarArray,
    Station,
    WaterRecycler,
)
from station_sim.report import export_csv


class IdleCommander(Commander):
    def decide(self, station: Station) -> Action:
        return Action("wait")


class TestResources(unittest.TestCase):
    def test_clamp_bounds(self) -> None:
        res = Resources(oxygen=120, power=-10, water=50)
        self.assertEqual(res.oxygen, 100.0)
        self.assertEqual(res.power, 0.0)
        self.assertEqual(res.water, 50.0)

    def test_change_and_unknown_name(self) -> None:
        res = Resources(oxygen=50, power=50, water=50)
        self.assertEqual(res.change("oxygen", 60), 100.0)
        self.assertEqual(res.change("water", -80), 0.0)
        with self.assertRaises(ValueError):
            res.change("fuel", 10)


class TestSystems(unittest.TestCase):
    def test_solar_day_night_cycle(self) -> None:
        solar = SolarArray(peak_output=20.0, orbit_hours=12)
        res = Resources(oxygen=50, power=50, water=50)
        solar.update(res, hour=3)  # sin(pi/2) = 1.0 -> +20
        self.assertAlmostEqual(res.power, 70.0)
        solar.update(res, hour=9)  # sin(3pi/2) = -1.0 -> clamped to 0
        self.assertAlmostEqual(res.power, 70.0)

    def test_life_support_and_water_recycler(self) -> None:
        res = Resources(oxygen=50, power=50, water=50)
        ls = LifeSupport(power_use=4, water_use=3, oxygen_output=8)
        ls.update(res, hour=1)
        self.assertAlmostEqual(res.power, 46.0)
        self.assertAlmostEqual(res.water, 47.0)
        self.assertAlmostEqual(res.oxygen, 58.0)

        wr = WaterRecycler(power_use=3, water_output=5)
        wr.update(res, hour=1)
        self.assertAlmostEqual(res.power, 43.0)
        self.assertAlmostEqual(res.water, 52.0)

    def test_damage_and_repair(self) -> None:
        solar = SolarArray()
        self.assertEqual(solar.damage(35), 35.0)
        self.assertEqual(solar.health, 65.0)
        self.assertEqual(solar.repair(20), 20.0)
        self.assertEqual(solar.health, 85.0)
        self.assertEqual(solar.repair(50), 15.0)
        self.assertEqual(solar.health, 100.0)


class TestSimulationAndCommanders(unittest.TestCase):
    def test_rule_based_commander_repairs_most_damaged(self) -> None:
        station = Station()
        station.systems["solar"].damage(50)
        station.systems["life_support"].damage(20)
        action = RuleBasedCommander().decide(station)
        self.assertEqual(action, Action("repair", "solar"))

    def test_simulation_runs_and_stops_on_failure(self) -> None:
        station = Station(resources=Resources(oxygen=10, power=10, water=10))
        def _fatal(st: Station) -> str:
            st.resources.change("oxygen", -100)
            st.systems["life_support"].damage(100)
            return "O2 lost and life support destroyed"

        fatal_event = Event("Total Loss", 1.0, _fatal)
        sim = Simulation(station, IdleCommander(), events=[fatal_event], seed=1)
        history = sim.run(max_hours=10)
        self.assertEqual(len(history), 1)
        self.assertFalse(history[0].alive)
        self.assertIn("oxygen", history[0].death_reason or "")

    def test_csv_export(self) -> None:
        sim = Simulation(Station(), RuleBasedCommander(), seed=42)
        history = sim.run(max_hours=5)
        with tempfile.TemporaryDirectory() as tmp:
            out = export_csv(history, Path(tmp) / "run.csv")
            lines = out.read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), len(history) + 1)


if __name__ == "__main__":
    unittest.main()
