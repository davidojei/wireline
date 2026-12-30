"""Well-grouped cross-validation. A well is never in two roles within a fold."""

import pandas as pd


def assign_folds(inv: pd.DataFrame, n_folds: int = 5) -> dict[str, int]:
    """Give each real well one fold, spreading rare events and normal data.

    Deterministic: no random seed. Wells holding the rarest events go first.
    """
    real = inv[inv.source == "real"]
    has_event = pd.crosstab(real.well, real.event).gt(0).drop(columns=0, errors="ignore")
    normal = real.groupby("well").normal_rows.sum()
    wells_per_event = has_event.sum()

    def priority(well: str):
        events = has_event.columns[has_event.loc[well]] if well in has_event.index else []
        rarest = min((wells_per_event[e] for e in events), default=len(normal) + 1)
        return (rarest, -normal[well], well)

    folds: dict[str, int] = {}
    event_load = pd.DataFrame(0, index=range(n_folds), columns=has_event.columns)
    normal_load = pd.Series(0, index=range(n_folds))
    for well in sorted(normal.index, key=priority):
        events = list(has_event.columns[has_event.loc[well]])
        best = min(
            range(n_folds),
            key=lambda f: (event_load.loc[f, events].sum(), normal_load[f], f),
        )
        folds[well] = best
        event_load.loc[best, events] += 1
        normal_load[best] += normal[well]
    return folds


def split(inv: pd.DataFrame, folds: dict[str, int], test_fold: int):
    """Return (train, validation, test). Simulated and drawn data only train."""
    n_folds = max(folds.values()) + 1
    val_fold = (test_fold + 1) % n_folds
    fold = inv.well.map(folds)
    real = inv.source == "real"
    test = inv[real & (fold == test_fold)]
    val = inv[real & (fold == val_fold)]
    train = inv[~real | (real & ~fold.isin([test_fold, val_fold]))]
    return train, val, test
