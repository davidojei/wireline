"""Score one real test instance, and summarise across instances."""

import numpy as np
import pandas as pd

from wireline.alerts import alarm_starts

OFFSET = 100


def score_instance(labels, scores, names, event, threshold, consecutive, realarm) -> dict:
    """labels: per-minute 3W class (NaN if unlabelled). names: fault the model would name."""
    labels = np.asarray(labels, dtype="float64")
    starts = alarm_starts(scores, threshold, consecutive, realarm)
    normal = labels == 0
    result = {
        "normal_minutes": int(normal.sum()),
        "false_alarms": int((starts & normal).sum()),
        "detected": None,
        "named_correctly": None,
        "warnable": False,
        "warned": None,
        "warning_minutes": np.nan,
    }
    if event == 0:
        return result
    in_event = (labels == event) | (labels == event + OFFSET)
    hits = np.flatnonzero(starts & in_event)
    result["detected"] = bool(len(hits))
    result["named_correctly"] = bool(len(hits)) and int(names[hits[0]]) == event
    transient = np.flatnonzero(labels == event + OFFSET)
    established = np.flatnonzero(labels == event)
    if normal.any() and len(transient) and len(established):
        result["warnable"] = True
        early = hits[hits < established[0]]
        result["warned"] = bool(len(early))
        if len(early):
            result["warning_minutes"] = int(established[0] - early[0])
    return result


def per_well(results: pd.DataFrame) -> pd.DataFrame:
    wells = results.groupby("well")[["normal_minutes", "false_alarms"]].sum()
    wells["normal_days"] = wells.normal_minutes / 1440
    wells["false_alarms_per_day"] = wells.false_alarms / wells.normal_days
    wells.loc[wells.normal_days < 1, "false_alarms_per_day"] = np.nan  # too little data
    return wells.drop(columns="normal_minutes")


def per_event(results: pd.DataFrame) -> pd.DataFrame:
    rows = {}
    for event, g in results[results.event > 0].groupby("event"):
        warnable = g[g.warnable]
        rows[event] = {
            "files": len(g),
            "wells": g.well.nunique(),
            "detected": int(g.detected.sum()),
            "named_correctly": int(g.named_correctly.sum()),
            "warnable": len(warnable),
            "warned": int(warnable.warned.sum()),
            "median_warning_min": warnable.warning_minutes.median(),
        }
    return pd.DataFrame.from_dict(rows, orient="index").rename_axis("event")
