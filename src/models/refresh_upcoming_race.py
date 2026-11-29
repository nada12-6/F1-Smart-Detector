"""Prepare the pre-race prediction inputs for the next Grand Prix."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

# Keep both the direct PowerShell command and the FastAPI import working.
if not __package__:
    sys.path.insert(0, str(ROOT))

from src.models import upcoming_race_data as race_data


CLEAN = ROOT / "data" / "clean"
PROCESSED = ROOT / "data" / "processed"
PREVIEW_CSV = PROCESSED / "upcoming_race_features.csv"
PREVIEW_JSON = ROOT / "frontend" / "upcoming_race.json"
SCRIPTS = (
    "drivers_features", "circuits_features", "constructors_circuit_features",
    "constructors_features", "grid_features", "merge_dataset_final",
)


def last_race_key(history):
    if history.empty:
        raise ValueError("No local historical results precede the chosen race.")
    last = history.sort_values("race_order").iloc[-1]
    return int(last["year"]), int(last["round"])


def compute_features(history, entrants):
    with TemporaryDirectory(prefix="boxbox-upcoming-") as temp:
        folder = Path(temp) / "data" / "processed"
        folder.mkdir(parents=True)
        combined = pd.concat([history, entrants], ignore_index=True)
        if combined.duplicated(["race_id", "driver_id"]).any():
            raise ValueError("Duplicate driver entries in the feature inputs.")
        combined.to_csv(folder / "f1_merged_2014.csv", index=False)
        for name in SCRIPTS:
            command = [sys.executable, str(ROOT / "src" / "features" / f"{name}.py")]
            subprocess.run(command, cwd=temp, check=True, stdout=subprocess.DEVNULL)
        calculated = pd.read_csv(folder / "f1_dataset_final.csv")

    race_id = entrants["race_id"].iloc[0]
    preview = calculated.loc[calculated["race_id"].eq(race_id)].copy()
    if len(preview) != len(entrants) or preview["position_order"].notna().any():
        raise ValueError("Pre-race feature rows are incomplete or contain race results.")

    for team_id, team_history in history.groupby("constructor_id"):
        last_five = team_history["race_order"].drop_duplicates().nlargest(5)
        uncertain = team_history["status"].eq("Retired") & team_history["race_order"].isin(last_five)
        if uncertain.any():
            preview.loc[preview["constructor_id"].eq(team_id), "constructor_mechanical_dnf_rate_last5"] = float("nan")
    return preview.drop(columns="position_order").sort_values("grid_position")


def write_preview(info, season, drivers, features=None):
    payload = {"year": str(season), "race": info, "drivers": drivers}
    saved = read_previews()
    if drivers:
        saved[info["id"]] = payload.copy()
    payload["saved_races"] = saved

    with TemporaryDirectory(prefix=".upcoming-", dir=PROCESSED) as temp:
        json_temp = Path(temp) / PREVIEW_JSON.name
        json_temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if features is not None:
            if PREVIEW_CSV.is_file():
                old_features = pd.read_csv(PREVIEW_CSV)
                other_races = old_features.loc[old_features["race_id"].ne(int(info["id"]))]
                if not other_races.empty:
                    features = pd.concat([other_races, features], ignore_index=True)
            csv_temp = Path(temp) / PREVIEW_CSV.name
            features.to_csv(csv_temp, index=False)
            csv_temp.replace(PREVIEW_CSV)
        json_temp.replace(PREVIEW_JSON)
    return payload


def read_previews():
    """Read saved race metadata, including the previous single-race format."""
    if not PREVIEW_JSON.is_file():
        return {}
    current = json.loads(PREVIEW_JSON.read_text(encoding="utf-8"))
    saved = current.get("saved_races", {})
    if current["drivers"]:
        saved[current["race"]["id"]] = {key: current[key] for key in ("year", "race", "drivers")}
    return saved


def saved_preview(race_id):
    """Reuse saved rows only when both files contain this same race."""
    saved = read_previews().get(str(race_id))
    if not saved or not PREVIEW_CSV.is_file():
        return None
    features = pd.read_csv(PREVIEW_CSV, usecols=["race_id", "driver_id"])
    saved_drivers = features.loc[features["race_id"].eq(race_id), "driver_id"]
    if sorted(saved_drivers) == sorted(driver["id"] for driver in saved["drivers"]):
        return saved
    return None


def refresh(selection=None):
    # 1. Find the race and keep only results from earlier dates.
    target = race_data.choose_race(selection)
    target_key = int(target["season"]), int(target["round"])
    history = pd.read_csv(PROCESSED / "f1_merged_2014.csv", usecols=race_data.HISTORY_COLUMNS)
    history = history.loc[history["date"] < target["date"]].copy()
    last_key = last_race_key(history)
    order = int(history["race_order"].max())
    local_races = pd.read_csv(CLEAN / "races_clean.csv")
    calendar = local_races.set_index(["year", "date", "circuit_id"])["race_id"].to_dict()
    circuits = pd.read_csv(CLEAN / "circuits_clean.csv").set_index("circuit_ref").to_dict("index")
    record, info = race_data.race_record(target, order + 1, calendar, circuits)

    # 2. Wait for the grid or use a saved grid for this race if access is restricted.
    try:
        grid = race_data.fetch_starting_grid(target)
    except HTTPError as error:
        if error.code not in (401, 403):
            raise
        saved = saved_preview(record["race_id"])
        if saved:
            payload = write_preview(info, target_key[0], saved["drivers"])
            return {**payload, "notice": "OpenF1 est temporairement inaccessible. Dernière grille enregistrée."}
        waiting = write_preview(info, target_key[0], [])
        return {**waiting, "notice": "En attente de la grille. OpenF1 est temporairement inaccessible."}

    if not grid:
        saved = saved_preview(record["race_id"])
        if saved:
            return {**write_preview(info, target_key[0], saved["drivers"]),
                    "notice": "Dernière grille enregistrée pour ce GP."}
        print(f"{record['race_name']} ({target_key[0]}): En attente de la grille.")
        return write_preview(info, target_key[0], [])

    # 3. Fill the historical gaps, compute features, and publish the preview.
    drivers = pd.read_csv(CLEAN / "drivers_clean.csv").set_index("driver_ref").to_dict("index")
    teams = pd.read_csv(CLEAN / "constructors_clean.csv").set_index("constructor_ref").to_dict("index")
    recent = race_data.fetch_missing_results(last_key, target_key, order, calendar, circuits, drivers, teams)
    if not recent.empty:
        record["race_order"] = int(recent["race_order"].max()) + 1
        history = pd.concat([history, recent], ignore_index=True)
    entrants, metadata = race_data.make_grid_rows(record, grid, drivers, teams)
    features = compute_features(history, entrants)
    print(f"{record['race_name']} ({target_key[0]}): {len(metadata)} drivers ready, {len(recent)} recent results imported.")
    return write_preview(info, target_key[0], metadata, features)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--race", nargs=2, type=int, metavar=("YEAR", "ROUND"),
                        help="Refresh a specific race for verification.")
    args = parser.parse_args()
    try:
        preview = refresh(args.race)
        if "notice" in preview:
            print(preview["notice"])
    except (ValueError, URLError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Could not refresh the upcoming race: {error}\n")
