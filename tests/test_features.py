import numpy as np
import pandas as pd

from wireline.features import build_features, scale_to_own_past


def make_raw(seconds=7200):
    index = pd.date_range("2020-01-01", periods=seconds, freq="s")
    rng = np.random.default_rng(0)
    return pd.DataFrame(
        {
            "P-TPT": 1e7 + rng.normal(0, 1e4, seconds).cumsum(),
            "ESTADO-DHSV": 1.0,
            "class": 0,
        },
        index=index,
    )


def test_future_readings_do_not_change_past_features():
    raw = make_raw()
    cut = raw.index[3630]  # deliberately in the middle of a minute
    changed = raw.copy()
    changed.loc[changed.index > cut, ["P-TPT", "ESTADO-DHSV"]] = [-1.0, 0.0]
    before = build_features(raw).loc[:cut]
    after = build_features(changed).loc[:cut]
    pd.testing.assert_frame_equal(before, after)


def test_labels_are_not_features():
    assert not any(c.startswith("class") for c in build_features(make_raw()).columns)


def test_missing_and_frozen_sensors_are_flagged():
    raw = make_raw()
    raw["T-TPT"] = 50.0
    raw["QGL"] = np.nan
    last = build_features(raw).iloc[-1]
    assert last["T-TPT__frozen"] == 1.0
    assert last["P-TPT__frozen"] == 0.0
    assert last["QGL__missing"] == 1.0


def test_scaling_to_own_past_uses_no_future():
    raw = make_raw()
    cut = raw.index[3630]
    changed = raw.copy()
    changed.loc[changed.index > cut, "P-TPT"] *= 3
    before = scale_to_own_past(build_features(raw)).loc[:cut]
    after = scale_to_own_past(build_features(changed)).loc[:cut]
    pd.testing.assert_frame_equal(before, after)
