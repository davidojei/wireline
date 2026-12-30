"""Would random alarms have given the same early warnings?

Run after training:  python -m wireline.chance reports/logistic
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from wireline.features import STEP


def chance_of_alarm(minutes, alarms_per_day):
    """P(at least one alarm in a window) if alarms arrived at random (Poisson)."""
    return 1 - np.exp(-np.asarray(alarms_per_day) * np.asarray(minutes) / 1440)


def main(report_dir: str):
    cfg = yaml.safe_load(Path("configs/config.yaml").read_text())
    results = pd.read_csv(Path(report_dir) / "instances.csv")
    pooled = results.false_alarms.sum() / (results.normal_minutes.sum() / 1440)
    wells = results.groupby("well")[["false_alarms", "normal_minutes"]].sum()
    well_rate = wells.false_alarms / (wells.normal_minutes / 1440)

    rows = []
    for r in results[results.warnable].itertuples():
        raw = pd.read_parquet(Path(cfg["data_dir"]) / str(r.event) / r.file, columns=["class"])
        labels = raw["class"].astype("float64").resample(STEP, closed="right", label="right").last()
        labels = labels.to_numpy(dtype="float64", na_value=np.nan)
        first_established = np.flatnonzero(labels == r.event)[0]
        window = int((labels[:first_established] == r.event + 100).sum())
        rows.append(
            {"event": r.event, "window_min": window, "warned": bool(r.warned),
             "chance_pooled": chance_of_alarm(window, pooled),
             "chance_well": chance_of_alarm(window, well_rate[r.well])}
        )
    table = pd.DataFrame(rows).groupby("event").agg(
        files=("warned", "size"),
        median_window_min=("window_min", "median"),
        warned=("warned", "sum"),
        expected_pooled_rate=("chance_pooled", "sum"),
        expected_well_rate=("chance_well", "sum"),
    )
    print(f"pooled false alarms per day: {pooled:.2f}")
    print(table.round(1).to_string())
    table.to_csv(Path(report_dir) / "chance.csv")


if __name__ == "__main__":
    main(sys.argv[1])
