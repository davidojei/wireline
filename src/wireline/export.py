"""Train and save what the API serves: one model and threshold per fold.

Run:  python -m wireline.export
"""

from pathlib import Path

import joblib

from wireline.split import split
from wireline.train import fit_model, set_threshold, setup

MODEL_PATH = Path("models/wireline.joblib")


def main():
    cfg, inv, folds, cache = setup()
    models = []
    for k in range(cfg["split"]["n_folds"]):
        train, val, _ = split(inv, folds, k)
        model = fit_model(train, cache, cfg)
        threshold, _ = set_threshold(model, val, cache, cfg)
        models.append({"model": model, "threshold": threshold})
        print(f"fold {k}: threshold {threshold:.4g}")

    features = next(iter(cache.values()))[0]
    sample = inv.iloc[0]
    import pyarrow.parquet as pq

    names = pq.read_schema(Path(cfg["data_dir"]) / str(sample.event) / sample.file).names
    sensors = sorted({c.split("__")[0] for c in features.columns} & set(names))
    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(
        {
            "models": models,
            "well_fold": folds,
            "columns": list(features.columns),
            "sensors": sensors,
            "alerts": cfg["alerts"],
        },
        MODEL_PATH,
        compress=3,
    )
    print(f"saved {MODEL_PATH}")


if __name__ == "__main__":
    main()
