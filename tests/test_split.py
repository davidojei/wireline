import pandas as pd
import pytest

from wireline.split import assign_folds, split


@pytest.fixture
def inv():
    rows = [
        {"event": e, "source": "real", "well": f"WELL-{w:05d}", "file": f"r{w}_{e}",
         "normal_rows": 100 * w}
        for w in range(1, 13)
        for e in (0, 1 + w % 3)
    ]
    rows += [
        {"event": 1, "source": s, "well": None, "file": s, "normal_rows": 0}
        for s in ("simulated", "drawn")
    ]
    return pd.DataFrame(rows)


@pytest.mark.parametrize("test_fold", range(5))
def test_no_well_shared(inv, test_fold):
    parts = split(inv, assign_folds(inv), test_fold)
    train, val, test = (set(p.well.dropna()) for p in parts)
    assert not (train & val or train & test or val & test)


@pytest.mark.parametrize("test_fold", range(5))
def test_only_real_data_is_evaluated(inv, test_fold):
    _, val, test = split(inv, assign_folds(inv), test_fold)
    assert set(val.source) <= {"real"} and set(test.source) <= {"real"}


def test_each_real_instance_tested_once(inv):
    folds = assign_folds(inv)
    tested = [f for i in range(5) for f in split(inv, folds, i)[2].file]
    assert sorted(tested) == sorted(inv[inv.source == "real"].file)
