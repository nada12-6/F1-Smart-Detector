"""Refresh the race metadata used by Box Box's live prediction page.

The evaluation block in boxbox-predictions.js is maintained by the team.
Run this exporter against an existing frontend file to preserve that block.
"""

import argparse
import json
from pathlib import Path

import pandas as pd


DISPLAY_SEASONS = (2025, 2026)
KEYS = ["race_id", "driver_id"]
EVALUATION_MARKER = "\nboxboxPredictions.evaluation = "


def export(repo):
    folder = repo / "data" / "processed"
    data = pd.read_csv(folder / "f1_dataset_final.csv", usecols=[*KEYS, "date", "grid_position"])
    years = pd.to_datetime(data["date"]).dt.year
    drivers = pd.read_csv(folder / "f1_merged_2014.csv", usecols=[
        *KEYS, "driver_forname", "driver_surname", "constructor_name",
    ])
    display = data.loc[years.isin(DISPLAY_SEASONS)].merge(
        drivers, on=KEYS, how="left", validate="one_to_one", indicator=True,
    )
    if display.empty or not display["_merge"].eq("both").all():
        raise ValueError("The test races must have matching driver results.")

    races = {
        str(race_id): [{
            "id": int(row.driver_id),
            "name": f"{row.driver_forname} {row.driver_surname}",
            "team": row.constructor_name,
            "grid": int(row.grid_position) if pd.notna(row.grid_position) else None,
        } for row in group.itertuples()]
        for race_id, group in display.groupby("race_id")
    }
    return {"testSeasons": list(DISPLAY_SEASONS), "races": races}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or args.repo / "frontend" / "boxbox-predictions.js"
    _, marker, evaluation = output.read_text(encoding="utf-8").partition(EVALUATION_MARKER)
    if not marker or not evaluation.strip():
        parser.error("The output file must already contain the team's evaluation block.")
    data = export(args.repo)
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    output.write_text(f"const boxboxPredictions = {payload};\n{marker}{evaluation}",
                      encoding="utf-8", newline="\n")
    print(f"Updated metadata for {len(data['races'])} races and kept the team's evaluation.")
