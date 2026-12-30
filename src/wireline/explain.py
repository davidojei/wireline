"""Why did an alarm fire? (logistic regression only)

Each feature's contribution is (fault weight - normal weight) x scaled value:
how far it pushes the model from "normal" towards the named fault, compared with
an average training value.

Run:  python -m wireline.explain WELL-00010_20180101000000.parquet
"""

import sys

import numpy as np
import pandas as pd

from wireline.alerts import alarm_starts

KINDS = {
    "shift": "last 5 min vs last hour",
    "std_short": "how much it varied, last 5 min",
    "std_long": "how much it varied, last hour",
    "slope": "trend, last 15 min",
    "frozen": "share of last 15 min frozen",
    "change": "valve change, last 15 min",
    "level": "valve position",
    "missing": "share of last 15 min missing",
}


def describe(column: str) -> str:
    sensor, kind = column.split("__")
    return f"{sensor}: {KINDS.get(kind, kind)}"


def contributions(model, row: pd.DataFrame, fault: int) -> pd.Series:
    """row: one minute of features. Sums, with the intercepts, to logit(fault) - logit(normal)."""
    logistic = model.steps[-1][1]
    z = model[:-1].transform(row)[0]
    classes = list(logistic.classes_)
    weights = logistic.coef_[classes.index(fault)] - logistic.coef_[classes.index(0)]
    return pd.Series(weights * z, index=row.columns)


def main(file: str):
    from wireline.split import split
    from wireline.train import fit_model, predict, set_threshold, setup

    cfg, inv, folds, cache = setup()
    match = inv[(inv.file == file) & (inv.source == "real")]
    if match.empty:
        raise SystemExit(f"{file} is not a real instance used in this project")
    well = match.well.iloc[0]
    train, val, _ = split(inv, folds, folds[well])  # this model never saw the well
    model = fit_model(train, cache, cfg)
    threshold, _ = set_threshold(model, val, cache, cfg)

    features, labels = cache[file]
    score, name = predict(model, features)
    a = cfg["alerts"]
    starts = np.flatnonzero(
        alarm_starts(score, threshold, a["consecutive_minutes"], a["realarm_minutes"])
    )
    print(f"{file}: {well}, true event {match.event.iloc[0]}, threshold {threshold:.2f}")
    if not len(starts):
        print("No alarm raised.")
        return
    for i in starts[:3]:
        state = "unlabelled" if np.isnan(labels[i]) else int(labels[i])
        print(f"\nAlarm at {features.index[i]}: named event {name[i]}, true label {state}")
        push = contributions(model, features.iloc[[i]], name[i])
        top = push[push > 0].sort_values(ascending=False).head(5)
        for column, value in top.items():
            bar = "#" * max(1, round(20 * value / top.iloc[0]))
            print(f"  {describe(column):45} {bar}")


if __name__ == "__main__":
    main(sys.argv[1])
