"""Why does one well raise false alarms?

Run:  python -m wireline.diagnose WELL-00006
"""

import sys

import numpy as np
import pandas as pd

from wireline.alerts import alarm_starts, choose_threshold
from wireline.train import fit_model, predict, setup
from wireline.split import split


def main(well: str):
    cfg, inv, folds, cache = setup()
    a = cfg["alerts"]
    limits = a["consecutive_minutes"], a["realarm_minutes"]
    train, val, test = split(inv, folds, folds[well])
    model = fit_model(train, cache, cfg)
    scored = [(predict(model, cache[f][0])[0], cache[f][1] == 0) for f in val.file]
    threshold = choose_threshold(scored, a["false_alarms_per_day"], *limits)
    impute, scale, clip, logistic = (step for _, step in model.steps)
    normal_class = list(logistic.classes_).index(0)

    files, pushes = [], []
    for r in test[test.well == well].itertuples():
        features, labels = cache[r.file]
        score, name = predict(model, features)
        normal = labels == 0
        false = alarm_starts(score, threshold, *limits) & normal
        files.append(
            {"file": r.file, "event": r.event, "normal_minutes": int(normal.sum()),
             "false_alarms": int(false.sum())}
        )
        high = np.flatnonzero((score >= threshold) & normal)
        if len(high):
            z = clip.transform(scale.transform(impute.transform(features.iloc[high])))
            for row, named in zip(z, name[high]):
                k = list(logistic.classes_).index(named)
                push = (logistic.coef_[k] - logistic.coef_[normal_class]) * row
                pushes.append((named, push, row))

    files = pd.DataFrame(files).sort_values("false_alarms", ascending=False)
    print(f"{well}: threshold {threshold:.2f}")
    print(files.head(10).to_string(index=False))
    print(f"files with a false alarm: {(files.false_alarms > 0).sum()} of {len(files)}")
    if not pushes:
        return
    print("\nminutes above threshold, by the fault the model named:")
    print(pd.Series([p[0] for p in pushes]).value_counts().to_string())
    table = pd.DataFrame(
        {
            "push": np.mean([p[1] for p in pushes], axis=0),
            "scaled_value": np.mean([p[2] for p in pushes], axis=0),
        },
        index=cache[files.file.iloc[0]][0].columns,
    )
    print("\nfeatures pushing hardest towards a fault (scaled_value 0 = training average):")
    print(table.sort_values("push", ascending=False).head(8).round(2).to_string())


if __name__ == "__main__":
    main(sys.argv[1])
