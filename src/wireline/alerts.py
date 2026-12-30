"""Turn minute-by-minute scores into alarms, and pick the threshold."""

import numpy as np


def alarm_starts(scores, threshold: float, consecutive: int = 3, realarm: int = 60) -> np.ndarray:
    """True at each minute where a new alarm is raised. Uses past scores only."""
    starts = np.zeros(len(scores), dtype=bool)
    run = 0
    for i, score in enumerate(scores):
        run = run + 1 if score >= threshold else 0
        if run >= consecutive and (run - consecutive) % realarm == 0:
            starts[i] = True
    return starts


def false_alarms_per_day(instances, threshold, consecutive, realarm) -> float:
    """instances: list of (scores, is_normal). Alarms per day of labelled-normal time."""
    alarms = minutes = 0
    for scores, is_normal in instances:
        alarms += int((alarm_starts(scores, threshold, consecutive, realarm) & is_normal).sum())
        minutes += int(is_normal.sum())
    return alarms / (minutes / 1440) if minutes else float("nan")


def choose_threshold(instances, budget, consecutive=3, realarm=60) -> float:
    """Lowest threshold from which the budget holds for every higher candidate too."""
    scores = np.concatenate([s[n] for s, n in instances])
    candidates = np.unique(np.quantile(scores, 1 - np.geomspace(1, 1e-4, 80)))
    best = float(np.nextafter(candidates[-1], np.inf))
    for threshold in candidates[::-1]:
        if false_alarms_per_day(instances, threshold, consecutive, realarm) > budget:
            break
        best = float(threshold)
    return best
