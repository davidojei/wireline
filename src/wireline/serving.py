"""Score recent readings. Uses the same feature code as training."""

import numpy as np
import pandas as pd

from wireline.alerts import alarm_starts
from wireline.explain import contributions, describe
from wireline.features import LONG, build_features
from wireline.train import predict

DEFAULT_FOLD = 0  # for wells never seen; fixed in advance, not picked on results


def score(bundle: dict, raw: pd.DataFrame, well: str | None = None, series: bool = False) -> dict:
    """raw: DatetimeIndex, one column per sensor. Absent sensors count as missing."""
    unknown = sorted(set(raw.columns) - set(bundle["sensors"]))
    if unknown:
        raise ValueError(f"Unknown sensors: {unknown}")
    warnings = []
    fold = bundle["well_fold"].get(well)
    if fold is None:
        fold = DEFAULT_FOLD
        warnings.append("Well not in the training project: performance on it is unknown.")
    absent = sorted(set(bundle["sensors"]) - set(raw.columns))
    if absent:
        warnings.append(f"Sensors not supplied: {', '.join(absent)}")

    features = build_features(raw.reindex(columns=bundle["sensors"]))[bundle["columns"]]
    if len(features) < LONG:
        warnings.append(f"Less than {LONG} minutes of history: features are less reliable.")

    model, threshold = bundle["models"][fold]["model"], bundle["models"][fold]["threshold"]
    scores, names = predict(model, features)
    a = bundle["alerts"]
    starts = alarm_starts(scores, threshold, a["consecutive_minutes"], a["realarm_minutes"])

    alarms = []
    for i in np.flatnonzero(starts):
        push = contributions(model, features.iloc[[i]], names[i])
        top = push[push > 0].sort_values(ascending=False).head(3)
        alarms.append(
            {"time": features.index[i].isoformat(), "event": int(names[i]),
             "reasons": [describe(c) for c in top.index]}
        )
    recent = scores[-a["consecutive_minutes"]:]
    alerting = len(recent) == a["consecutive_minutes"] and bool((recent >= threshold).all())
    result = {
        "alerting": alerting,
        "latest_score": float(scores[-1]),
        "threshold": float(threshold),
        "alarms": alarms,
        "warnings": warnings,
    }
    if series:
        result["times"] = [t.isoformat() for t in features.index]
        result["scores"] = [round(float(v), 3) for v in scores]
    return result
