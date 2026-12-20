"""Live temperature trend graph for the DS18B20 probe on the Raspberry Pi.

Reads data/temperature.csv, which plc_bridge.py appends to every few seconds,
and redraws the graph every REFRESH_S seconds. It shows the last WINDOW_MIN minutes.

Run:  uv run python raspberry_pi/temp_graph.py
Keep plc_bridge.py running in another terminal so the file keeps growing.
"""

import csv
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "temperature.csv"
REFRESH_S = 2
WINDOW_MIN = 60


def load_readings(path=DATA_FILE, window_min=WINDOW_MIN):
    """Return (times, temps) for the last window_min minutes of the CSV file."""
    if not Path(path).exists():
        return [], []
    cutoff = datetime.now() - timedelta(minutes=window_min)
    times, temps = [], []
    with Path(path).open(newline="") as f:
        for row in csv.DictReader(f):
            try:
                t = datetime.fromisoformat(row["timestamp"])
                v = float(row["temperature_c"])
            except (KeyError, TypeError, ValueError):
                continue  # skip a half-written or malformed line
            if t >= cutoff:
                times.append(t)
                temps.append(v)
    return times, temps


def draw(ax, path=DATA_FILE, window_min=WINDOW_MIN):
    times, temps = load_readings(path, window_min)
    ax.clear()
    ax.set_xlabel("time")
    ax.set_ylabel("temperature (°C)")
    ax.set_title("DS18B20 temperature, last {} min".format(window_min))
    ax.grid(True, alpha=0.3)
    if not temps:
        ax.text(0.5, 0.5, "No data yet. Start plc_bridge.py.",
                ha="center", va="center", transform=ax.transAxes)
        return
    ax.plot(times, temps, "-o", markersize=3, color="#d9480f")
    ax.set_title("DS18B20 temperature: {:.1f} °C at {}  (last {} min)".format(
        temps[-1], times[-1].strftime("%H:%M:%S"), window_min))
    ax.autoscale_view()
    ax.figure.autofmt_xdate()


def main():
    fig, ax = plt.subplots(figsize=(9, 4.5))
    fig.canvas.manager.set_window_title("Temperature trend")
    _anim = FuncAnimation(fig, lambda _: draw(ax), interval=REFRESH_S * 1000,
                          cache_frame_data=False)
    draw(ax)
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()
