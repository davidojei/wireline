"""Simple baseline: alarm when tree pressure or temperature moves sharply.

Same folds, alarm rules, threshold budget and scoring as the model. No fault names.
Run:  python -m wireline.simple
"""

from pathlib import Path

import numpy as np
import pandas as pd

from wireline.alerts import choose_threshold
from wireline.evaluate import per_event, score_instance
from wireline.split import split
from wireline.train import setup

COLUMNS = ["P-TPT__shift", "T-TPT__shift"]


def main():
    cfg, inv, folds, cache = setup()
    a = cfg["alerts"]
    limits = a["consecutive_minutes"], a["realarm_minutes"]
    results = []
    for k in range(cfg["split"]["n_folds"]):
        train, val, test = split(inv, folds, k)
        normal = pd.concat([cache[f][0][COLUMNS][cache[f][1] == 0] for f in train.file])
        scale = normal.abs().quantile(0.99).replace(0, 1)  # fitted on training wells only

        def score(file):
            return (cache[file][0][COLUMNS].abs() / scale).max(axis=1).fillna(0).to_numpy()

        threshold = choose_threshold(
            [(score(f), cache[f][1] == 0) for f in val.file], a["false_alarms_per_day"], *limits
        )
        for r in test.itertuples():
            labels = cache[r.file][1]
            row = score_instance(
                labels, score(r.file), np.zeros(len(labels)), r.event, threshold, *limits
            )
            results.append({"well": r.well, "event": r.event, "file": r.file, **row})

    results = pd.DataFrame(results)
    out = Path("reports/simple")
    out.mkdir(parents=True, exist_ok=True)
    results.to_csv(out / "instances.csv", index=False)
    print(per_event(results).drop(columns="named_correctly").to_string())
    days = results.normal_minutes.sum() / 1440
    print(f"false alarms per normal day: {results.false_alarms.sum() / days:.2f}")


if __name__ == "__main__":
    main()
