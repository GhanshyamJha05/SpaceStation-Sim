# SpaceStation-Sim

A modular Python simulation of a space station running in one-hour ticks. Subsystems produce and consume **oxygen**, **power**, and **water** across an orbital day/night cycle while random failures occur. Swap freely between a human CLI commander and a rule-based AI commander through a shared `Commander` interface.

## Architecture

```text
Commander (human or AI)
     │ action        ▲ state
     ▼               │
┌──── Simulation Engine ────┐ ──► Logger ──► CSV / Charts
│    runs the tick loop     │
└──┬─────────┬──────────┬───┘
   ▼         ▼          ▼
Station   Event      Config
+ systems Generator
+ crew
```

Each hourly tick runs:
1. Trigger random events (`EventGenerator`)
2. Ask the `Commander` for an `Action`
3. Apply the action (repair, toggle, enable/shutdown, or wait)
4. Update crew consumption and station systems (`SolarArray`, `LifeSupport`, `WaterRecycler`)
5. Log the tick snapshot (`TickRecord`) and check for failure

## Project Layout

```text
station_sim/
  __init__.py     # Package exports
  main.py         # CLI entry point (supports `python -m` and direct execution)
  engine.py       # Simulation loop & TickRecord logging
  station.py      # Resources (0-100), CrewMember, Station
  systems.py      # System, SolarArray, LifeSupport, WaterRecycler
  events.py       # Event, default failure pool, EventGenerator
  commanders.py   # Action, Commander ABC, HumanCommander, RuleBasedCommander
  report.py       # Text summary, CSV export, matplotlib charts
tests/
  test_simulation.py
```

## Setup

Python 3.10+ is recommended. The core simulation uses only the Python standard library. Install `matplotlib` if you want PNG chart output:

```powershell
pip install -r requirements.txt
```

## Usage

Run the AI commander for a simulated week (168 hours):

```powershell
python -m station_sim.main --mode ai --hours 168 --seed 42
```

Export tick history to CSV and skip plotting:

```powershell
python -m station_sim.main --mode ai --hours 168 --seed 42 --csv run.csv --no-plot
```

Play interactively as the human commander:

```powershell
python -m station_sim.main --mode human --hours 48
```

You can also run `main.py` directly:

```powershell
python station_sim/main.py --mode ai --hours 24 --no-plot
```

### CLI Options

| Flag | Default | Description |
| --- | --- | --- |
| `--mode` | `ai` | Commander type (`ai` or `human`) |
| `--hours` | `168` | Maximum hourly ticks to simulate |
| `--seed` | `42` | Random seed for reproducible events |
| `--csv` | `None` | Optional CSV output path |
| `--chart` | `station_report.png` | Output path for `matplotlib` chart |
| `--no-plot` | off | Skip chart generation |

## Running Tests

```powershell
python -m unittest discover -s tests -v
```
