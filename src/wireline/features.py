"""Past-only features, shared by training and serving.

The row stamped t summarises readings in (t - step, t] and earlier. Nothing later.
Nothing is fitted here: no scaler, no imputer. LightGBM handles NaN itself.
"""

import numpy as np
import pandas as pd

NOT_SENSORS = ["class", "state"]
STEP = "60s"
SHORT, TREND, LONG = 5, 15, 60  # in steps (minutes)


def build_features(raw: pd.DataFrame) -> pd.DataFrame:
    """raw: one instance, sensor columns, sorted DatetimeIndex."""
    if not raw.index.is_monotonic_increasing:
        raise ValueError("Timestamps must be sorted")
    sensors = raw.drop(columns=NOT_SENSORS, errors="ignore").astype("float64")
    bins = sensors.resample(STEP, closed="right", label="right")
    mean, low, high = bins.mean(), bins.min(), bins.max()
    missing = sensors.isna().resample(STEP, closed="right", label="right").mean()
    missing = missing.fillna(1.0)  # a gap in the timestamps is missing data
    clock = pd.Series(np.arange(len(mean), dtype="float64"), index=mean.index)

    out = {}
    for name in sorted(sensors.columns):
        x = mean[name]
        out[f"{name}__missing"] = missing[name].rolling(TREND, min_periods=1).mean()
        if name.startswith("ESTADO-"):  # valve states: the level itself matters
            out[f"{name}__level"] = x
            out[f"{name}__change"] = x - x.shift(TREND)
            continue
        short = x.rolling(SHORT, min_periods=1).mean()
        long = x.rolling(LONG, min_periods=1).mean()
        t = clock.where(x.notna())
        flat = (high[name] == low[name]).astype("float64").where(x.notna())
        out[f"{name}__shift"] = short - long
        out[f"{name}__std_short"] = x.rolling(SHORT, min_periods=2).std()
        out[f"{name}__std_long"] = x.rolling(LONG, min_periods=2).std()
        out[f"{name}__slope"] = (
            x.rolling(TREND, min_periods=3).cov(t) / t.rolling(TREND, min_periods=3).var()
        )
        out[f"{name}__frozen"] = flat.rolling(TREND, min_periods=1).mean()
    return pd.DataFrame(out, index=mean.index)


REFERENCE, WARMUP = 1440, 30  # minutes of own history; minutes needed before scaling


def scale_to_own_past(features: pd.DataFrame) -> pd.DataFrame:
    """Express spread, shift and slope relative to the sensor's own typical past spread."""
    out = features.copy()
    for column in features.columns:
        if not column.endswith("__std_short"):
            continue
        name = column.removesuffix("__std_short")
        typical = features[column].rolling(REFERENCE, min_periods=WARMUP).median()
        typical = typical.where(typical > 0)  # a flat history gives no scale
        for kind in ("std_short", "std_long", "shift", "slope"):
            out[f"{name}__{kind}"] = (features[f"{name}__{kind}"] / typical).astype("float32")
    return out
