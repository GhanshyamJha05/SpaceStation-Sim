"""Unit tests for Phase 2: events, tick order, win/loss, and reproducibility."""

from __future__ import annotations

from commanders import Action, Commander
from engine import Simulation
from events import Event, default_events
from station import Resources, Station


class ScriptedCommander(Commander):
    """Returns a fixed sequence of actions (then waits) and logs call order."""

    def __init__(self, actions: list[Action] | None = None, log: list[str] | None = None) -> None:
        self.actions = list(actions or [])
        self.log = log
        self.calls = 0

    def decide(self, station: Station, hour: int) -> Action:
        if self.log is not None:
            self.log.append("commander")
        if self.calls < len(self.actions):
            action = self.actions[self.calls]
        else:
            action = Action("wait")
        self.calls += 1
        return action


def test_default_events_match_config() -> None:
    events = default_events()
    names = [e.name for e in events]
    assert len(events) == 4
    assert "Debris Hit Solar" in names
    assert "Life Support Fault" in names
    assert "Recycler Clog" in names
    assert "Solar Flare" in names


def test_tick_order_events_then_commander_then_updates() -> None:
    order: list[str] = []

    def _event_effect(station: Station) -> str:
        order.append("event")
        station.systems["solar"].damage(40.0)
        return "hit"

    class TrackingStation(Station):
        def update_systems(self, hour: int) -> dict[str, bool]:
            order.append("systems")
            return super().update_systems(hour)

        def consume_crew_resources(self) -> None:
            order.append("crew")
            super().consume_crew_resources()

        def apply_wear(self) -> None:
            order.append("wear")
            super().apply_wear()

    station = TrackingStation()
    commander = ScriptedCommander(
        actions=[Action("repair", "solar", crew_member="Alex")],
        log=order,
    )
    sim = Simulation(
        station=station,
        commander=commander,
        events=[Event("Test Event", 1.0, _event_effect)],
        seed=1,
    )
    record = sim.step()

    assert order == ["event", "commander", "systems", "crew", "wear"]
    # Solar took -40 -> 60, Alex repaired +30 -> 90, wear -0.5 -> 89.5
    assert record.system_health["solar"] == 89.5


def test_same_seed_gives_identical_results() -> None:
    sim_a = Simulation(Station(), ScriptedCommander(), seed=42)
    sim_b = Simulation(Station(), ScriptedCommander(), seed=42)

    hist_a = sim_a.run(max_hours=50)
    hist_b = sim_b.run(max_hours=50)

    assert len(hist_a) == len(hist_b)
    assert [r.events for r in hist_a] == [r.events for r in hist_b]
    assert [r.resources for r in hist_a] == [r.resources for r in hist_b]
    assert [r.system_health for r in hist_a] == [r.system_health for r in hist_b]


def test_win_and_loss_conditions() -> None:
    # Win after target_hours with no damaging events
    sim_win = Simulation(Station(), ScriptedCommander(), events=[], seed=1, target_hours=5)
    hist_win = sim_win.run()
    assert len(hist_win) == 5
    assert hist_win[-1].status == "win"
    assert hist_win[-1].alive is True

    # Loss when oxygen reaches 0 (solar disabled so life support cannot run)
    station = Station(resources=Resources(oxygen=1.0, water=100.0, power=0.0))
    station.systems["solar"].enabled = False
    sim_loss = Simulation(station, ScriptedCommander(), events=[], seed=1, target_hours=10)
    hist_loss = sim_loss.run()
    assert len(hist_loss) == 1
    assert hist_loss[-1].status == "loss"
    assert hist_loss[-1].alive is False
    assert hist_loss[-1].failure_reason == "Depleted oxygen"
