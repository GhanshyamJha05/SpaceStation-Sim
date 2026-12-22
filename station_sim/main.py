"""CLI entry point for the space station survival simulation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from station_sim.commanders import HumanCommander, RuleBasedCommander
    from station_sim.engine import Simulation
    from station_sim.report import export_csv, print_summary, save_charts
    from station_sim.station import Station
else:
    from .commanders import HumanCommander, RuleBasedCommander
    from .engine import Simulation
    from .report import export_csv, print_summary, save_charts
    from .station import Station


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Space station survival simulator")
    parser.add_argument(
        "--mode",
        choices=("ai", "human"),
        default="ai",
        help="Commander mode (default: ai)",
    )
    parser.add_argument(
        "--hours",
        type=int,
        default=168,
        help="Maximum simulation hours to run (default: 168)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducible event generation (default: 42)",
    )
    parser.add_argument(
        "--csv",
        type=str,
        default=None,
        help="Optional path to export tick history as CSV",
    )
    parser.add_argument(
        "--chart",
        type=str,
        default="station_report.png",
        help="Path for matplotlib chart output (default: station_report.png)",
    )
    parser.add_argument(
        "--no-plot",
        action="store_true",
        help="Skip chart generation",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    station = Station()
    commander = HumanCommander() if args.mode == "human" else RuleBasedCommander()
    sim = Simulation(station=station, commander=commander, seed=args.seed)

    history = sim.run(max_hours=args.hours)
    print_summary(history)

    if args.csv:
        csv_path = export_csv(history, args.csv)
        print(f"CSV exported to: {csv_path}")

    if not args.no_plot:
        chart_path = save_charts(history, args.chart)
        if chart_path is not None:
            print(f"Chart saved to: {chart_path}")


if __name__ == "__main__":
    main()
