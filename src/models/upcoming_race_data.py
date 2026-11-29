"""Read F1 data and translate it to the columns used by Box Box."""

from datetime import datetime, timezone
import json
import re
import unicodedata
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

import pandas as pd


JOLPICA = "https://api.jolpi.ca/ergast/f1"
OPENF1 = "https://api.openf1.org/v1"
RACE_COLUMNS = ["race_id", "race_order", "year", "round", "date", "race_name", "circuit_id"]
HISTORY_COLUMNS = RACE_COLUMNS + [
    "driver_id", "driver_surname", "constructor_id", "grid", "position_order",
    "position_text", "status",
]
TEAM_ALIASES = {
    "redbullracing": "redbull",
    "racingbulls": "rb",
    "haasf1team": "haas",
}

# The API uses the generic status "Retired" for these verified 2026 cases.
# Sources: race-day team reports on Formula1.com (see docs/UPCOMING_RACE.md).
RETIREMENT_CAUSES_2026 = {
    16: {"russell": "Power Unit", "albon": "Gearbox", "bottas": "Spun off"},
    17: {"albon": "Brakes", "stroll": "Clutch", "colapinto": "Drivetrain",
         "bortoleto": "Gearbox"},
    18: {"bottas": "Power Unit", "colapinto": "Collision", "bearman": "Collision"},
    19: {"arvid_lindblad": "Collision", "bearman": "Collision", "stroll": "Power Unit",
         "alonso": "Power Unit"},
    20: {"stroll": "Battery"},
    21: {"arvid_lindblad": "Spun off", "perez": "Collision"},
}


def get_json(url, *, allow_missing=False):
    try:
        with urlopen(url, timeout=20) as response:
            return json.load(response)
    except HTTPError as error:
        if allow_missing and error.code == 404:
            return []
        raise


def fetch_openf1(endpoint, **params):
    return get_json(f"{OPENF1}/{endpoint}?{urlencode(params)}", allow_missing=True)


def season_schedule(year):
    payload = get_json(f"{JOLPICA}/{year}/?limit=100")
    return payload["MRData"]["RaceTable"]["Races"]


def race_start(race):
    return datetime.fromisoformat(f"{race['date']}T{race.get('time') or '00:00:00Z'}")


def choose_race(selection):
    if selection:
        year, round_number = selection
        race = next((race for race in season_schedule(year) if int(race["round"]) == round_number), None)
        if race is None:
            raise ValueError(f"No race found for {year}, round {round_number}.")
        return race

    now = datetime.now(timezone.utc)
    for year in (now.year, now.year + 1):
        upcoming = [race for race in season_schedule(year) if race.get("time") and race_start(race) > now]
        if upcoming:
            return min(upcoming, key=race_start)
    raise ValueError("No upcoming Grand Prix is published in the calendar.")


def fetch_starting_grid(race):
    if race.get("Qualifying") and datetime.fromisoformat(
        f"{race['Qualifying']['date']}T{race['Qualifying']['time']}"
    ) > datetime.now(timezone.utc):
        return []

    sessions = fetch_openf1("sessions", year=race["season"], session_name="Race")
    meetings = [
        row["meeting_key"] for row in sessions
        if row["date_start"][:10] == race["date"] and not row.get("is_cancelled", False)
    ]
    if len(meetings) != 1:
        return []
    qualifying = [
        row for row in fetch_openf1("sessions", meeting_key=meetings[0], session_name="Qualifying")
        if not row.get("is_cancelled", False)
    ]
    if len(qualifying) != 1:
        return []
    session_key = qualifying[0]["session_key"]
    grid = fetch_openf1("starting_grid", session_key=session_key)
    if not grid:
        return []

    roster = fetch_openf1("drivers", session_key=session_key)
    drivers = {driver["driver_number"]: driver for driver in roster}
    numbers = {row["driver_number"] for row in grid}
    positions = [row["position"] for row in grid]
    if (
        len(grid) < 2 or len(numbers) != len(grid) or numbers != drivers.keys()
        or any(not isinstance(position, int) or position < 1 for position in positions)
        or len(set(positions)) != len(grid)
    ):
        return []
    return [(row["position"], drivers[row["driver_number"]]) for row in sorted(
        grid, key=lambda row: row["position"]
    )]


def normalize(value):
    text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().casefold()
    return re.sub(r"[^a-z0-9]", "", text)


def new_driver(drivers, first_name, last_name):
    driver_id = max(driver["driver_id"] for driver in drivers.values()) + 1
    return {"driver_id": driver_id, "driver_forname": first_name, "driver_surname": last_name}


def race_record(race, order, calendar, circuits):
    season, round_number = int(race["season"]), int(race["round"])
    remote_circuit = race["Circuit"]
    ref = remote_circuit["circuitId"]
    if ref not in circuits:
        circuits[ref] = {
            "circuit_id": max(circuit["circuit_id"] for circuit in circuits.values()) + 1,
            "circuit_name": remote_circuit["circuitName"],
            "location": remote_circuit["Location"]["locality"],
            "country": remote_circuit["Location"]["country"],
        }
    circuit = circuits[ref]
    local_id = calendar.get((season, race["date"], circuit["circuit_id"]))
    record = {
        "race_id": int(local_id) if local_id is not None else 1_000_000 + 100 * season + round_number,
        "race_order": order, "year": season, "round": round_number, "date": race["date"],
        "race_name": race["raceName"], "circuit_id": circuit["circuit_id"],
    }
    return record, {
        "id": str(record["race_id"]), "date": race["date"], "round": round_number,
        "title": race["raceName"], "circuit": circuit["circuit_name"], "circuitRef": ref,
        "location": circuit["location"], "country": circuit["country"],
        "hasResults": False, "podium": [],
    }


def season_results(year):
    results = {}
    offset = 0
    while True:
        data = get_json(f"{JOLPICA}/{year}/results/?limit=100&offset={offset}")["MRData"]
        for race in data["RaceTable"]["Races"]:
            results.setdefault(int(race["round"]), []).extend(race["Results"])
        page_size = int(data["limit"])
        if page_size <= 0:
            raise ValueError(f"Unexpected Jolpica page size for {year}.")
        offset += page_size
        if offset >= int(data["total"]):
            return results


def normalize_result_status(result, year, round_number, winner_laps):
    """Translate API statuses to the categories expected by the feature scripts."""
    status = result["status"]
    if status == "Did not start":
        return "Withdrew", "W"
    if status == "Lapped":
        laps_behind = winner_laps - int(result["laps"])
        unit = "Lap" if laps_behind == 1 else "Laps"
        status = f"+{laps_behind} {unit}"
    if status == "Retired" and year == 2026:
        driver_ref = result["Driver"]["driverId"]
        status = RETIREMENT_CAUSES_2026.get(round_number, {}).get(driver_ref, status)
    return status, result["positionText"]


def fetch_missing_results(last_key, target_key, order, calendar, circuits, drivers, teams):
    rows = []
    for year in range(last_key[0], target_key[0] + 1):
        races = [
            race for race in season_schedule(year)
            if last_key < (year, int(race["round"])) < target_key
        ]
        if not races:
            continue
        results = season_results(year)
        for race in sorted(races, key=race_start):
            round_number = int(race["round"])
            classification = results.get(round_number, [])
            positions = sorted(int(row["position"]) for row in classification)
            if len(positions) < 2 or positions != list(range(1, len(positions) + 1)):
                raise ValueError(f"Missing or incomplete results for {race['raceName']} ({year}).")
            order += 1
            record, _ = race_record(race, order, calendar, circuits)
            winner_laps = int(next(row["laps"] for row in classification if int(row["position"]) == 1))
            for result in classification:
                driver = result["Driver"]
                ref = driver["driverId"]
                if ref not in drivers:
                    drivers[ref] = new_driver(drivers, driver["givenName"], driver["familyName"])
                team = result["Constructor"]
                ref_team = team["constructorId"]
                if ref_team not in teams:
                    teams[ref_team] = {
                        "constructor_id": max(team["constructor_id"] for team in teams.values()) + 1,
                        "constructor_name": team["name"],
                    }
                status, position_text = normalize_result_status(result, year, round_number, winner_laps)
                rows.append({
                    **record, "driver_id": drivers[ref]["driver_id"],
                    "driver_surname": drivers[ref]["driver_surname"],
                    "constructor_id": teams[ref_team]["constructor_id"], "grid": int(result["grid"]),
                    "status": status, "position_text": position_text,
                    "position_order": int(result["position"]),
                })
    return pd.DataFrame(rows, columns=HISTORY_COLUMNS)


def make_grid_rows(record, grid, drivers, teams):
    drivers_by_name = {
        normalize(driver["driver_forname"] + driver["driver_surname"]): driver
        for driver in drivers.values()
    }
    teams_by_name = {normalize(team["constructor_name"]): team for team in teams.values()}
    teams_by_name.update({normalize(ref): team for ref, team in teams.items()})
    metadata, rows = [], []

    for position, entry in grid:
        first_name, last_name = entry["first_name"], entry["last_name"]
        key = normalize(first_name + last_name)
        driver = drivers_by_name.get(key)
        if driver is None:
            # OpenF1 may use a familiar first name, e.g. Kimi for Andrea Kimi.
            candidates = [
                item for item in drivers.values()
                if item.get("driver_code") == entry["name_acronym"]
                and normalize(item["driver_surname"]) == normalize(last_name)
            ]
            driver = candidates[0] if len(candidates) == 1 else new_driver(drivers, first_name, last_name)
            drivers[key] = driver
            drivers_by_name[key] = driver

        team_key = normalize(entry["team_name"])
        team = teams_by_name.get(TEAM_ALIASES.get(team_key, team_key))
        if team is None:
            team = {
                "constructor_id": max(team["constructor_id"] for team in teams.values()) + 1,
                "constructor_name": entry["team_name"],
            }
            teams[team_key] = team
            teams_by_name[team_key] = team

        rows.append({
            **record, "driver_id": driver["driver_id"], "driver_surname": driver["driver_surname"],
            "constructor_id": team["constructor_id"], "grid": position,
        })
        metadata.append({
            "id": driver["driver_id"], "name": f"{driver['driver_forname']} {driver['driver_surname']}",
            "team": team["constructor_name"], "grid": position,
        })
    return pd.DataFrame(rows), metadata
