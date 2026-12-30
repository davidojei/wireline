import joblib
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from api.main import app, bundle
from wireline.features import build_features


@pytest.fixture
def client(tmp_path, monkeypatch):
    """A tiny made-up model, so CI needs no data."""
    index = pd.date_range("2020-01-01", periods=600, freq="s")
    columns = list(build_features(pd.DataFrame({"P-TPT": 1.0}, index=index)).columns)
    rng = np.random.default_rng(0)
    x = pd.DataFrame(rng.normal(size=(150, len(columns))), columns=columns)
    model = make_pipeline(
        SimpleImputer(keep_empty_features=True), StandardScaler(), LogisticRegression()
    ).fit(x, np.repeat([0, 2, 8], 50))  # 3 classes, like the real model
    path = tmp_path / "model.joblib"
    joblib.dump(
        {"models": [{"model": model, "threshold": 1.0}], "well_fold": {}, "columns": columns,
         "sensors": ["P-TPT"], "alerts": {"consecutive_minutes": 3, "realarm_minutes": 60}},
        path,
    )
    monkeypatch.setenv("WIRELINE_MODEL", str(path))
    bundle.cache_clear()
    yield TestClient(app)
    bundle.cache_clear()


def request(**changes):
    times = pd.date_range("2020-01-01", periods=300, freq="s")
    body = {"timestamps": [t.isoformat() for t in times], "sensors": {"P-TPT": [1.0] * 300}}
    return body | changes


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_predict_warns_about_unknown_well_and_short_history(client):
    out = client.post("/predict", json=request()).json()
    assert len(out["warnings"]) == 2 and "latest_score" in out


@pytest.mark.parametrize(
    "bad",
    [{"sensors": {"P-TPT": [1.0]}}, {"sensors": {"nope": [1.0] * 300}}, {"timestamps": []}],
)
def test_predict_rejects_bad_input(client, bad):
    assert client.post("/predict", json=request(**bad)).status_code == 422
