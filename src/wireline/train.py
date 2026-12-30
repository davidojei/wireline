"""Train and score with well-grouped cross-validation.

Run:  python -m wireline.train            (real + simulated + drawn for training)
      python -m wireline.train --no-sim   (real only)
      python -m wireline.train --keep-setup (add back valve positions and missing flags)
      python -m wireline.train --model lightgbm
"""

import argparse
import hashlib
import json
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import yaml
from lightgbm import LGBMClassifier
from scipy.special import logsumexp
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from wireline import features as features_module
from wireline.alerts import choose_threshold
from wireline.data import inventory
from wireline.evaluate import per_event, per_well, score_instance
from wireline.features import STEP, build_features, scale_to_own_past
from wireline.split import assign_folds, split


# scikit-learn 1.10 renames C; keep C so older versions work too (see requirements.txt)
warnings.filterwarnings("ignore", message="'C' was deprecated", category=FutureWarning)


def is_setup_feature(column: str) -> bool:
    """Valve positions and missing flags describe the well's setup more than a fault."""
    return column.endswith("__missing") or (
        column.startswith("ESTADO-") and column.endswith("__level")
    )


def load_instance(data_dir: Path, event: int, file: str):
    raw = pd.read_parquet(data_dir / str(event) / file)
    features = build_features(raw).astype("float32")
    labels = raw["class"].astype("float64").resample(STEP, closed="right", label="right").last()
    return features, labels.to_numpy(dtype="float64", na_value=np.nan)


def training_rows(cache, files, cap):
    xs, ys = [], []
    for file in files:
        features, labels = cache[file]
        target = np.where(labels >= 100, labels - 100, labels)  # transient counts as the fault
        for value in np.unique(target[~np.isnan(target)]):
            idx = np.flatnonzero(target == value)
            idx = idx[np.unique(np.linspace(0, len(idx) - 1, min(cap, len(idx))).astype(int))]
            xs.append(features.iloc[idx])
            ys.append(np.full(len(idx), int(value)))
    return pd.concat(xs, ignore_index=True), np.concatenate(ys)


def predict(model, features):
    """Score is -log P(normal), computed from logits so it never rounds off."""
    if isinstance(model, LGBMClassifier):
        logits = model.predict(features, raw_score=True)
    else:
        logits = model.decision_function(features)
    classes = model.classes_
    log_normal = logits[:, classes == 0].ravel() - logsumexp(logits, axis=1)
    faults = classes[classes != 0]
    name = faults[logits[:, classes != 0].argmax(axis=1)]
    return -log_normal, name


def load_all(data_dir: Path, inv: pd.DataFrame) -> dict:
    """Build features once; the cache is rebuilt whenever features.py changes."""
    key = hashlib.md5(Path(features_module.__file__).read_bytes()).hexdigest()[:8]
    path = data_dir.parent.parent / f"features_{key}.joblib"
    if path.exists():
        cache = joblib.load(path)
        if set(inv.file) <= set(cache):
            return cache
    print(f"Building features for {len(inv)} files...")
    cache = {r.file: load_instance(data_dir, r.event, r.file) for r in inv.itertuples()}
    joblib.dump(cache, path, compress=1)
    return cache


def fit_model(train, cache, cfg, model_name="logistic"):
    x, y = training_rows(cache, train.file, cfg["train"]["max_rows_per_label"])
    if model_name == "lightgbm":
        # Small trees and strong regularisation: there are few wells. Fixed, not tuned.
        return LGBMClassifier(
            n_estimators=200, learning_rate=0.03, num_leaves=15, min_child_samples=100,
            subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_lambda=5.0,
            class_weight="balanced", random_state=0, deterministic=True,
            force_col_wise=True, verbose=-1,
        ).fit(x, y)
    return make_pipeline(
        SimpleImputer(strategy="median", keep_empty_features=True),
        StandardScaler(),
        FunctionTransformer(np.clip, kw_args={"a_min": -10, "a_max": 10}),
        LogisticRegression(C=0.1, class_weight="balanced", max_iter=1000),
    ).fit(x, y)


def set_threshold(model, val, cache, cfg):
    a = cfg["alerts"]
    outputs = [(r, cache[r.file][1], *predict(model, cache[r.file][0])) for r in val.itertuples()]
    threshold = choose_threshold(
        [(score, labels == 0) for _, labels, score, _ in outputs],
        a["false_alarms_per_day"], a["consecutive_minutes"], a["realarm_minutes"],
    )
    return threshold, outputs


def run_fold(k, inv, folds, cache, cfg, no_sim, model_name="logistic"):
    a = cfg["alerts"]
    train, val, test = split(inv, folds, k)
    if no_sim:
        train = train[train.source == "real"]
    model = fit_model(train, cache, cfg, model_name)

    limits = a["consecutive_minutes"], a["realarm_minutes"]
    threshold, val_outputs = set_threshold(model, val, cache, cfg)
    val_results = [
        {"well": r.well, "event": r.event, "file": r.file,
         **score_instance(labels, score, name, r.event, threshold, *limits)}
        for r, labels, score, name in val_outputs
    ]

    results, truth, predicted = [], [], []
    for r in test.itertuples():
        features, labels = cache[r.file]
        score, name = predict(model, features)
        row = score_instance(labels, score, name, r.event, threshold, *limits)
        results.append({"fold": k, "well": r.well, "event": r.event, "file": r.file, **row})
        known = ~np.isnan(labels)
        truth.append(np.where(labels >= 100, labels - 100, labels)[known])
        predicted.append(np.where(score >= threshold, name, 0)[known])
    print(f"fold {k}: threshold {threshold:.4g}")
    return results, truth, predicted, threshold, val_results


def report(outputs, out: Path):
    results = pd.DataFrame([row for o in outputs for row in o[0]])
    truth = np.concatenate([t for o in outputs for t in o[1]])
    predicted = np.concatenate([p for o in outputs for p in o[2]])
    out.mkdir(parents=True, exist_ok=True)
    results.to_csv(out / "instances.csv", index=False)
    wells, events = per_well(results), per_event(results)
    wells.to_csv(out / "wells.csv")
    events.to_csv(out / "events.csv")
    minutes = pd.DataFrame(
        classification_report(truth, predicted, output_dict=True, zero_division=0)
    ).T
    minutes.to_csv(out / "minute_metrics.csv")
    validation = per_event(pd.DataFrame([row for o in outputs for row in o[4]]))
    validation.to_csv(out / "validation_events.csv")

    days = results.normal_minutes.sum() / 1440
    summary = {
        "false_alarms_per_day_pooled": round(float(results.false_alarms.sum() / days), 3),
        "false_alarms_per_day_median_well": round(float(wells.false_alarms_per_day.median()), 3),
        "normal_days_tested": round(float(days), 1),
        "thresholds": [float(f"{o[3]:.4g}") for o in outputs],
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print("VALIDATION (decides whether to keep a change)")
    print(validation.to_string())
    print("TEST")
    print(events.to_string())
    print(minutes.round(2).to_string())
    print(json.dumps(summary, indent=2))


def setup(keep_setup: bool = False, relative: bool = False):
    cfg = yaml.safe_load(Path("configs/config.yaml").read_text())
    data_dir = Path(cfg["data_dir"])
    inv = inventory(data_dir)
    inv = inv[~inv.event.isin(cfg["events"]["excluded"])]
    folds = assign_folds(inv, cfg["split"]["n_folds"])
    cache = load_all(data_dir, inv)
    if relative:
        cache = {file: (scale_to_own_past(x), y) for file, (x, y) in cache.items()}
    if not keep_setup:
        cache = {
            file: (x[[c for c in x.columns if not is_setup_feature(c)]], y)
            for file, (x, y) in cache.items()
        }
    return cfg, inv, folds, cache


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-sim", action="store_true", help="train on real data only")
    parser.add_argument("--keep-setup", action="store_true", help="keep setup features")
    parser.add_argument("--model", choices=["logistic", "lightgbm"], default="logistic")
    parser.add_argument("--relative", action="store_true", help="scale to own past")
    args = parser.parse_args()
    cfg, inv, folds, cache = setup(args.keep_setup, args.relative)
    outputs = [
        run_fold(k, inv, folds, cache, cfg, args.no_sim, args.model)
        for k in range(cfg["split"]["n_folds"])
    ]
    suffix = ("_no_sim" if args.no_sim else "") + ("_keep_setup" if args.keep_setup else "") + ("_relative" if args.relative else "")
    report(outputs, Path("reports") / f"{args.model}{suffix}")


if __name__ == "__main__":
    main()
