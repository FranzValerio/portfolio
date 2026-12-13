"""
Export F1 sessions from the OpenF1 API into small static JSON files, ready to upload to S3.

Usage (from the portfolio folder):
    python scripts/f1/export_telemetry.py --year 2025                       whole season
    python scripts/f1/export_telemetry.py --year 2025 --event Monaco        one weekend
    python scripts/f1/export_telemetry.py --year 2025 --event Monaco --session Q

Writes to .f1-data/ (not committed; scripts/f1/upload.sh sends it to S3):
    index.json                                  every season, event and session available
    <year>/<event>/<session>/session.json       session details and its drivers, fastest first
    <year>/<event>/<session>/laps.json          every lap: times, sectors, tyres, stints
    <year>/<event>/<session>/tel/<DRIVER>.json  telemetry of that driver's fastest lap

Sessions already exported are skipped, so an interrupted run can simply be restarted.
A whole season takes a few hours because the free API allows 30 requests per minute.
Data: OpenF1 (https://openf1.org), CC BY-NC-SA 4.0: keep the attribution, non-commercial use only.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import time
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import requests

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / ".f1-data"
CACHE_DIR = ROOT / ".openf1-cache"

API = "https://api.openf1.org/v1"
SECONDS_PER_REQUEST = 2.1    # free tier: 30 requests per minute

GRID_STEP_M = 5              # resample every 5 metres around the lap
MAX_LENGTH_MISMATCH = 0.03   # drop laps whose measured length is >3% off (broken telemetry)
MAX_SAMPLE_GAP_S = 2.0       # drop laps with a longer hole in the telemetry
MIN_SPEED_KMH = 20           # slower than any corner: the speed signal dropped out

SESSION_CODES = {
    "Practice 1": "fp1", "Practice 2": "fp2", "Practice 3": "fp3",
    "Sprint Qualifying": "sq", "Sprint": "s", "Qualifying": "q", "Race": "r",
}

_last_request = 0.0


def api(endpoint: str, *filters: str, cache: bool = True) -> list[dict]:
    """GET an OpenF1 endpoint. Filters are raw, e.g. "session_key=9975" or "date>=2025-05-24T15:00"."""
    global _last_request
    url = f"{API}/{endpoint}?{'&'.join(filters)}"
    cached = CACHE_DIR / f"{hashlib.sha1(url.encode()).hexdigest()}.json.gz"
    if cache and cached.exists():
        return json.loads(gzip.decompress(cached.read_bytes()))

    for attempt in range(6):
        time.sleep(max(0.0, _last_request + SECONDS_PER_REQUEST - time.monotonic()))
        _last_request = time.monotonic()
        try:
            response = requests.get(url, timeout=90)
        except requests.RequestException as err:
            problem = str(err)
        else:
            if response.status_code == 404:   # OpenF1's answer for "no rows"
                return []
            if response.ok:
                rows = response.json()
                if cache and rows:
                    CACHE_DIR.mkdir(exist_ok=True)
                    cached.write_bytes(gzip.compress(response.content))
                return rows
            problem = f"HTTP {response.status_code}"
            if response.status_code != 429 and response.status_code < 500:
                break
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"{endpoint}: {problem}")


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False))


def deleted_laps(messages: list[dict]) -> set[tuple[int, float]]:
    """(driver number, lap time) of laps removed by the stewards, read from race control messages."""
    deleted = set()
    for message in messages:
        match = re.search(r"CAR (\d+) .*?TIME (?:(\d+):)?(\d+\.\d+) (DELETED|REINSTATED)", message["message"] or "")
        if match:
            number, minutes, secs, action = match.groups()
            lap = (int(number), round(int(minutes or 0) * 60 + float(secs), 3))
            (deleted.add if action == "DELETED" else deleted.discard)(lap)
    return deleted


def lap_telemetry(session_key: int, lap: dict) -> dict | None:
    """Samples of one lap, starting at time 0, with the distance covered. None if incomplete."""
    start = datetime.fromisoformat(lap["date_start"])
    duration = lap["lap_duration"]
    window = [
        f"session_key={session_key}", f"driver_number={lap['driver_number']}",
        f"date>={(start - timedelta(seconds=1)).strftime('%Y-%m-%dT%H:%M:%S.%f')}",
        f"date<={(start + timedelta(seconds=duration + 1)).strftime('%Y-%m-%dT%H:%M:%S.%f')}",
    ]

    def samples(endpoint):
        rows = {(datetime.fromisoformat(r["date"]) - start).total_seconds(): r for r in api(endpoint, *window)}
        return [(t, rows[t]) for t in sorted(rows)]

    # 104 is the feed's "no signal" value for throttle and brake.
    car = [(t, r) for t, r in samples("car_data")
           if None not in (r["speed"], r["throttle"], r["brake"], r["n_gear"]) and r["throttle"] <= 100]
    position = [(t, r) for t, r in samples("location")
                if r["x"] is not None and r["y"] is not None and (r["x"], r["y"]) != (0, 0)]

    for rows in (car, position):
        times = np.array([0.0] + [t for t, _ in rows if 0 < t < duration] + [duration])
        if np.diff(times).max() > MAX_SAMPLE_GAP_S:
            return None

    car_time = np.array([t for t, _ in car])
    # Add exact start and finish points, interpolated from the samples either side.
    t = np.concatenate([[0.0], car_time[(car_time > 0) & (car_time < duration)], [duration]])

    def column(rows, key):
        return np.interp(t, [x for x, _ in rows], [float(r[key]) for _, r in rows])

    speed = column(car, "speed")
    if speed.min() < MIN_SPEED_KMH:
        return None
    metres = np.diff(t) * (speed[1:] + speed[:-1]) / 2 / 3.6
    return {
        "time": t, "distance": np.concatenate([[0.0], np.cumsum(metres)]), "speed": speed,
        "throttle": column(car, "throttle"), "brake": column(car, "brake") / 100,
        "gear": column(car, "n_gear"), "x": column(position, "x"), "y": column(position, "y"),
    }


def timing_lines(lap: dict, tel: dict) -> list[float] | None:
    """Distance this lap had covered at the end of sector 1, sector 2 and the lap."""
    s1, s2 = lap["duration_sector_1"], lap["duration_sector_2"]
    s3 = lap["duration_sector_3"]
    if None in (s1, s2, s3) or abs(s1 + s2 + s3 - lap["lap_duration"]) > 0.01:   # missing or inconsistent
        return None
    return np.interp([s1, s1 + s2, lap["lap_duration"]], tel["time"], tel["distance"]).tolist()


def telemetry_payload(tel: dict, own_lines: list[float] | None, lines: list[float]) -> dict:
    # Distance is integrated from speed, so it drifts by a few metres per lap. Stretch each sector
    # so every lap crosses the timing lines at the same distance: traces line up, and the gap
    # between two drivers matches the official sector and lap times at those points.
    lap_length = lines[-1]
    if own_lines is None:
        own_lines, lines = [tel["distance"][-1]], [lap_length]
    distance = np.interp(tel["distance"], [0.0, *own_lines], [0.0, *lines])
    grid = np.append(np.arange(0, lap_length, GRID_STEP_M), lap_length)

    def on_grid(key, decimals=0):
        out = np.round(np.interp(grid, distance, tel[key]), decimals)
        return out.tolist() if decimals else out.astype(int).tolist()

    return {
        "distance": np.round(grid).astype(int).tolist(),
        "time": on_grid("time", 3), "speed": on_grid("speed", 1), "throttle": on_grid("throttle"),
        "brake": on_grid("brake"), "gear": on_grid("gear"), "x": on_grid("x"), "y": on_grid("y"),
    }


def laps_payload(laps: list[dict], stints: list[dict], codes: dict[int, str], deleted: set) -> dict:
    """Column-oriented table of every lap (smaller than a list of objects)."""
    def stint_of(lap):
        for stint in stints:
            if (stint["driver_number"] == lap["driver_number"] and stint["lap_start"] is not None
                    and stint["lap_end"] is not None
                    and stint["lap_start"] <= lap["lap_number"] <= stint["lap_end"]):
                return stint
        return {}

    laps = sorted(laps, key=lambda lap: (codes[lap["driver_number"]], lap["lap_number"]))
    on = [stint_of(lap) for lap in laps]
    return {
        "driver": [codes[lap["driver_number"]] for lap in laps],
        "lap": [lap["lap_number"] for lap in laps],
        "lapTime": [lap["lap_duration"] for lap in laps],
        "sector1": [lap["duration_sector_1"] for lap in laps],
        "sector2": [lap["duration_sector_2"] for lap in laps],
        "sector3": [lap["duration_sector_3"] for lap in laps],
        "stint": [stint.get("stint_number") for stint in on],
        "compound": [stint.get("compound") for stint in on],
        "tyreAge": [
            stint["tyre_age_at_start"] + lap["lap_number"] - stint["lap_start"]
            if stint.get("tyre_age_at_start") is not None else None
            for lap, stint in zip(laps, on)
        ],
        "pitOut": [bool(lap["is_pit_out_lap"]) for lap in laps],
        "deleted": [(lap["driver_number"], lap["lap_duration"]) in deleted for lap in laps],
    }


def export_session(session: dict, event_name: str, out: Path) -> None:
    key = f"session_key={session['session_key']}"
    people = {d["driver_number"]: d for d in api("drivers", key)}
    codes = {number: d["name_acronym"] for number, d in people.items()}
    laps = [lap for lap in api("laps", key) if lap["driver_number"] in codes]
    stints = api("stints", key)
    deleted = deleted_laps(api("race_control", key))
    if not laps:
        raise RuntimeError("no laps available")

    found = []
    for number, code in codes.items():
        timed = [lap for lap in laps if lap["driver_number"] == number and lap["lap_duration"]
                 and lap["date_start"] and (number, lap["lap_duration"]) not in deleted]
        if not timed:
            continue
        lap = min(timed, key=lambda item: item["lap_duration"])
        tel = lap_telemetry(session["session_key"], lap)
        if tel is None:
            print(f"    {code}: incomplete telemetry, skipped", flush=True)
            continue
        found.append((lap, tel))
    if not found:
        raise RuntimeError("no driver has usable telemetry")

    found.sort(key=lambda item: item[0]["lap_duration"])
    lap_length = float(np.median([tel["distance"][-1] for _, tel in found]))
    measured = [timing_lines(lap, tel) for lap, tel in found]
    complete = [m for m in measured if m]
    lines = [*np.median(complete, axis=0)[:2].tolist(), lap_length] if complete else [lap_length]
    table = laps_payload(laps, stints, codes, deleted)
    compounds = dict(zip(zip(table["driver"], table["lap"]), table["compound"]))

    drivers = []
    for (lap, tel), own_lines in zip(found, measured):
        person = people[lap["driver_number"]]
        code = person["name_acronym"]
        if abs(tel["distance"][-1] / lap_length - 1) > MAX_LENGTH_MISMATCH:
            print(f"    {code}: telemetry does not match the lap length, skipped", flush=True)
            continue
        write_json(out / "tel" / f"{code}.json", telemetry_payload(tel, own_lines, lines))
        drivers.append({
            "code": code,
            "name": (person["full_name"] or code).title(),
            "team": person["team_name"] or "",
            "lapNumber": lap["lap_number"],
            "lapSeconds": lap["lap_duration"],
            "sectors": [lap[f"duration_sector_{n}"] for n in (1, 2, 3)],
            "compound": compounds.get((code, lap["lap_number"])),
            "topSpeed": int(tel["speed"].max()),
        })

    write_json(out / "laps.json", table)
    # Written last: its presence marks the session as complete.
    write_json(out / "session.json", {
        "year": session["year"],
        "event": event_name,
        "circuit": session["circuit_short_name"],
        "session": session["session_name"],
        "date": session["date_start"][:10],
        "source": "OpenF1",
        "license": "CC BY-NC-SA 4.0",
        "drivers": drivers,
    })


def build_index() -> int:
    """Rebuild index.json from the sessions on disk. Returns the number of sessions."""
    order = list(SESSION_CODES.values())
    events: dict[tuple[int, str], dict] = {}
    count = 0
    for file in OUT_DIR.glob("*/*/*/session.json"):
        meta = json.loads(file.read_text())
        folder = file.parent.relative_to(OUT_DIR)
        entry = events.setdefault((meta["year"], folder.parts[1]), {
            "name": meta["event"], "circuit": meta["circuit"], "date": meta["date"], "sessions": [],
        })
        entry["date"] = max(entry["date"], meta["date"])
        entry["sessions"].append({"code": folder.parts[2], "name": meta["session"], "path": folder.as_posix()})
        count += 1

    seasons: dict[int, list] = {}
    for (year, _), entry in events.items():
        entry["sessions"].sort(key=lambda s: order.index(s["code"]))
        seasons.setdefault(year, []).append(entry)
    write_json(OUT_DIR / "index.json", {"seasons": [
        {"year": year, "events": sorted(seasons[year], key=lambda e: e["date"])}
        for year in sorted(seasons, reverse=True)
    ]})
    return count


def sessions_to_export(year: int, event_filter: str | None, session_code: str | None):
    names = {m["meeting_key"]: m["meeting_name"] for m in api("meetings", f"year={year}", cache=False)}
    finished_before = datetime.now(timezone.utc) - timedelta(hours=1)
    sessions = api("sessions", f"year={year}", cache=False)
    for session in sorted(sessions, key=lambda s: s["date_start"]):
        name = names.get(session["meeting_key"], "")
        code = SESSION_CODES.get(session["session_name"])
        if code is None or session.get("is_cancelled") or (session_code and code != session_code):
            continue
        if "testing" in name.lower() or (event_filter and slugify(event_filter) not in slugify(name)):
            continue
        if datetime.fromisoformat(session["date_end"]) > finished_before:
            continue
        yield session, name, OUT_DIR / str(year) / slugify(name) / code


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--year", type=int, required=True, help="2023 or later")
    parser.add_argument("--event", help='part of the Grand Prix name, e.g. "Mexico City". Default: all')
    parser.add_argument("--session", type=str.lower, choices=list(SESSION_CODES.values()), help="Default: all")
    parser.add_argument("--force", action="store_true", help="export again even if already on disk")
    args = parser.parse_args()

    failed = []
    for session, event_name, out in sessions_to_export(args.year, args.event, args.session):
        label = f"{args.year} {event_name} · {session['session_name']}"
        if (out / "session.json").exists() and not args.force:
            print(f"skip  {label}", flush=True)
            continue
        started = time.monotonic()
        try:
            export_session(session, event_name, out)
            print(f"done  {label} ({time.monotonic() - started:.0f}s)", flush=True)
        except Exception as err:   # keep going: one bad session must not stop the season
            traceback.print_exc()
            print(f"FAIL  {label}: {err}", flush=True)
            failed.append(label)
        build_index()

    print(f"\n{build_index()} sessions available in {OUT_DIR.relative_to(ROOT)}/")
    if failed:
        raise SystemExit("Failed (run again to retry):\n  " + "\n  ".join(failed))


if __name__ == "__main__":
    main()
