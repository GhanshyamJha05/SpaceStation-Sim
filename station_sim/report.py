"""Reporting and matplotlib charts for completed simulation runs."""

from __future__ import annotations

import csv
from pathlib import Path

from .engine import TickRecord


def print_summary(history: list[TickRecord], max_events: int = 12) -> None:
    """Print a concise text summary of a simulation run."""
    if not history:
        print("No ticks recorded.")
        return

    final = history[-1]
    status = "SURVIVED" if final.alive else f"FAILED ({final.death_reason})"
    print("\n=== Simulation Summary ===")
    print(f"Status : {status}")
    print(f"Ticks  : {len(history)} hours")
    print(
        f"Final  : O2={final.resources['oxygen']:.1f}, "
        f"Power={final.resources['power']:.1f}, "
        f"Water={final.resources['water']:.1f}"
    )
    print(
        "Health : "
        + ", ".join(f"{name}={hp:.1f}" for name, hp in final.system_health.items())
    )

    event_lines = [
        f"  [H{rec.hour:03d}] {evt}"
        for rec in history
        for evt in rec.events
    ]
    if event_lines:
        print(f"\nEvents ({len(event_lines)} total, showing up to {max_events}):")
        for line in event_lines[:max_events]:
            print(line)
        if len(event_lines) > max_events:
            print(f"  ... ({len(event_lines) - max_events} more events)")


def export_csv(history: list[TickRecord], output_path: str | Path) -> Path:
    """Export tick history to a CSV file."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not history:
        path.write_text("", encoding="utf-8")
        return path

    system_names = list(history[0].system_health.keys())
    fieldnames = [
        "hour",
        "oxygen",
        "power",
        "water",
        *[f"health_{name}" for name in system_names],
        "action",
        "events",
        "alive",
        "death_reason",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for rec in history:
            row = {
                "hour": rec.hour,
                "oxygen": rec.resources.get("oxygen", 0.0),
                "power": rec.resources.get("power", 0.0),
                "water": rec.resources.get("water", 0.0),
                "action": rec.action,
                "events": " | ".join(rec.events),
                "alive": rec.alive,
                "death_reason": rec.death_reason or "",
            }
            for name in system_names:
                row[f"health_{name}"] = rec.system_health.get(name, 0.0)
            writer.writerow(row)
    return path


def save_charts(
    history: list[TickRecord],
    output_path: str | Path = "station_report.png",
) -> Path | None:
    """Generate resource and system-health charts with matplotlib.

    Returns the saved path, or None if matplotlib is not installed.
    """
    if not history:
        return None

    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print(
            "matplotlib is not installed; skipping chart generation. "
            "Install it with: pip install matplotlib"
        )
        return None

    hours = [rec.hour for rec in history]
    oxygen = [rec.resources["oxygen"] for rec in history]
    power = [rec.resources["power"] for rec in history]
    water = [rec.resources["water"] for rec in history]
    system_names = list(history[0].system_health.keys())

    fig, (ax_res, ax_sys) = plt.subplots(2, 1, figsize=(10, 7), sharex=True)

    ax_res.plot(hours, oxygen, label="Oxygen", color="#2a9d8f", linewidth=2)
    ax_res.plot(hours, power, label="Power", color="#e9c46a", linewidth=2)
    ax_res.plot(hours, water, label="Water", color="#264653", linewidth=2)
    ax_res.set_ylabel("Resource Level (0-100)")
    ax_res.set_ylim(0, 105)
    ax_res.set_title("Space Station Survival Simulation")
    ax_res.grid(True, alpha=0.3)
    ax_res.legend(loc="best")

    for name in system_names:
        values = [rec.system_health.get(name, 0.0) for rec in history]
        ax_sys.plot(hours, values, label=name, linewidth=2)
    ax_sys.set_xlabel("Hour")
    ax_sys.set_ylabel("System Health (0-100)")
    ax_sys.set_ylim(0, 105)
    ax_sys.grid(True, alpha=0.3)
    ax_sys.legend(loc="best")

    # Mark ticks where events occurred on the resource chart.
    event_hours = [rec.hour for rec in history if rec.events]
    for eh in event_hours:
        ax_res.axvline(eh, color="#e76f51", alpha=0.18, linestyle="--")

    fig.tight_layout()
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path
