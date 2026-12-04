"""
Export two drivers' fastest-lap telemetry from a session into a small JSON file
that the portfolio's F1 Telemetry page reads.

Usage (from the portfolio folder):
    python scripts/f1/export_telemetry.py --year 2026 --event "Mexico City" --session Q
    python scripts/f1/export_telemetry.py --year 2026 --event Monaco --session Q --drivers LEC NOR

Writes:
    public/data/f1/<year>-<event>-<session>.json   the lap comparison
    public/data/f1/index.json                      list of available comparisons
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import fastf1
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "public" / "data" / "f1"
CACHE_DIR = ROOT / ".fastf1-cache"

GRID_STEP_M = 5          # resample every 5 metres around the lap
MINI_SECTORS = 25        # track map is split into this many pieces


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def fmt_laptime(td: pd.Timedelta) -> str:
    total = td.total_seconds()
    minutes, seconds = divmod(total, 60)
    return f"{int(minutes)}:{seconds:06.3f}"


def on_grid(tel: pd.DataFrame, column: str, grid: np.ndarray) -> np.ndarray:
    return np.interp(grid, tel["Distance"].to_numpy(), tel[column].astype(float).to_numpy())


def pick_drivers(session, requested: list[str] | None) -> list[str]:
    if requested:
        return [d.upper() for d in requested]
    # Default: the two fastest drivers of the session.
    fastest = (
        session.laps.pick_quicklaps()
        .groupby("Driver")["LapTime"].min()
        .sort_values()
    )
    return list(fastest.index[:2])


def driver_info(session, code: str, lap) -> dict:
    info = session.get_driver(code)
    tel = lap.get_car_data()
    return {
        "code": code,
        "name": str(info.get("FullName", code)),
        "team": str(info.get("TeamName", "")),
        "lapTime": fmt_laptime(lap["LapTime"]),
        "lapSeconds": round(lap["LapTime"].total_seconds(), 3),
        "topSpeed": int(tel["Speed"].max()),
        "fullThrottlePct": round(float((tel["Throttle"] >= 98).mean() * 100), 1),
        "sectors": [
            round(lap[s].total_seconds(), 3) if pd.notna(lap[s]) else None
            for s in ("Sector1Time", "Sector2Time", "Sector3Time")
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--event", required=True, help='Grand Prix name or round, e.g. "Mexico City" or 20')
    parser.add_argument("--session", default="Q", help="FP1, FP2, FP3, SQ, S, Q or R (default Q)")
    parser.add_argument("--drivers", nargs=2, metavar=("A", "B"), help="Three-letter codes, e.g. VER NOR")
    args = parser.parse_args()

    CACHE_DIR.mkdir(exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fastf1.Cache.enable_cache(str(CACHE_DIR))

    event = int(args.event) if str(args.event).isdigit() else args.event
    session = fastf1.get_session(args.year, event, args.session)
    session.load(laps=True, telemetry=True, weather=False, messages=False)

    code_a, code_b = pick_drivers(session, args.drivers)
    lap_a = session.laps.pick_drivers(code_a).pick_fastest()
    lap_b = session.laps.pick_drivers(code_b).pick_fastest()
    if lap_a is None or lap_b is None or pd.isna(lap_a["LapTime"]) or pd.isna(lap_b["LapTime"]):
        raise SystemExit(f"No valid timed lap for {code_a} or {code_b} in this session.")

    # Reference = the faster of the two, so the gap line reads "how far behind is B".
    if lap_b["LapTime"] < lap_a["LapTime"]:
        code_a, code_b, lap_a, lap_b = code_b, code_a, lap_b, lap_a

    tel_a = lap_a.get_telemetry()
    tel_b = lap_b.get_telemetry()

    lap_len = float(min(tel_a["Distance"].max(), tel_b["Distance"].max()))
    grid = np.arange(0, lap_len, GRID_STEP_M)

    # Gap of B to A along the lap (seconds, positive = B behind): compare how long
    # each driver took to reach the same point on track.
    def elapsed(tel):
        seconds = tel["Time"].dt.total_seconds().to_numpy()
        return np.interp(grid, tel["Distance"].to_numpy(), seconds - seconds[0])

    gap = elapsed(tel_b) - elapsed(tel_a)

    def channels(tel):
        return {
            "speed": np.round(on_grid(tel, "Speed", grid), 1).tolist(),
            "throttle": np.round(on_grid(tel, "Throttle", grid), 0).astype(int).tolist(),
            "brake": (on_grid(tel, "Brake", grid) > 0.5).astype(int).tolist(),
            "gear": np.round(on_grid(tel, "nGear", grid)).astype(int).tolist(),
        }

    # Track map: who was faster through each mini-sector (gap shrinking = B faster).
    edges = np.linspace(0, len(grid) - 1, MINI_SECTORS + 1).astype(int)
    faster = []
    for start, end in zip(edges[:-1], edges[1:]):
        faster.append(code_b if gap[end] < gap[start] else code_a)

    payload = {
        "id": f"{args.year}-{slugify(str(session.event['EventName']))}-{args.session.lower()}",
        "year": args.year,
        "event": str(session.event["EventName"]),
        "circuit": str(session.event.get("Location", "")),
        "session": str(session.name),
        "date": str(session.date.date()) if session.date is not None else None,
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "source": "FastF1 (Formula 1 live timing data)",
        "gridStepM": GRID_STEP_M,
        "drivers": [driver_info(session, code_a, lap_a), driver_info(session, code_b, lap_b)],
        "distance": np.round(grid, 0).astype(int).tolist(),
        "telemetry": {code_a: channels(tel_a), code_b: channels(tel_b)},
        "gap": np.round(gap, 3).tolist(),
        "track": {
            "x": np.round(on_grid(tel_a, "X", grid), 0).astype(int).tolist(),
            "y": np.round(on_grid(tel_a, "Y", grid), 0).astype(int).tolist(),
            "miniSectorEdges": edges.tolist(),
            "faster": faster,
        },
    }

    out_file = OUT_DIR / f"{payload['id']}.json"
    out_file.write_text(json.dumps(payload, separators=(",", ":")))

    # Keep a list of every exported comparison for the page's dropdown.
    index_file = OUT_DIR / "index.json"
    index = json.loads(index_file.read_text()) if index_file.exists() else []
    index = [item for item in index if item["id"] != payload["id"]]
    index.append({
        "id": payload["id"],
        "label": f"{payload['year']} {payload['event']} · {payload['session']} · {code_a} vs {code_b}",
        "file": f"/data/f1/{out_file.name}",
        "date": payload["date"],
    })
    index.sort(key=lambda item: item["date"] or "", reverse=True)
    index_file.write_text(json.dumps(index, indent=2))

    kb = out_file.stat().st_size / 1024
    print(f"Wrote {out_file.relative_to(ROOT)} ({kb:.0f} KB): {code_a} {payload['drivers'][0]['lapTime']} "
          f"vs {code_b} {payload['drivers'][1]['lapTime']}")


if __name__ == "__main__":
    main()
