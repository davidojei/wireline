"""Run:  uvicorn api.main:app --app-dir .   (with PYTHONPATH=src)"""

import os
from datetime import datetime
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from wireline.features import STEP
from wireline.serving import score

MAX_ROWS = 90_000  # a day of 1-second readings, with some room

app = FastAPI(title="Wireline", description="Research demo. Not for operational use.")


@lru_cache
def bundle() -> dict:
    # joblib files can run code when loaded: only load one you made yourself
    return joblib.load(os.environ.get("WIRELINE_MODEL", "models/wireline.joblib"))


class Request(BaseModel):
    well: str | None = None
    timestamps: list[datetime] = Field(min_length=1, max_length=MAX_ROWS)
    sensors: dict[str, list[float | None]]


@app.get("/health")
def health():
    try:
        bundle()
    except FileNotFoundError:
        raise HTTPException(503, "No model file. Run: python -m wireline.export")
    return {"status": "ok"}


@app.post("/predict")
def predict(request: Request):
    if any(len(v) != len(request.timestamps) for v in request.sensors.values()):
        raise HTTPException(422, "Every sensor needs one value (or null) per timestamp")
    try:
        raw = pd.DataFrame(
            request.sensors, index=pd.DatetimeIndex(request.timestamps), dtype="float64"
        )
        return score(bundle(), raw, request.well)
    except ValueError as error:
        raise HTTPException(422, str(error))


DATA = Path("data/3W/dataset")
# Chosen to show successes AND failures, not a random sample
REPLAYS = {
    "dhsv": (2, "WELL-00002_20131104004101", "DHSV closure: early warning worked"),
    "hydrate": (8, "WELL-00031_20140403170404", "Hydrate: warned, but no better than chance"),
    "false-alarms": (0, "WELL-00019_20170307235203", "Healthy well: false alarms"),
    "missed-productivity": (5, "WELL-00016_20180426131710", "Productivity loss: alert started before the fault"),
    "missed-hydrate": (9, "WELL-00014_20160304155906", "Service line hydrate: no alarm at all"),
}


@app.get("/replays")
def replays():
    return [{"id": key, "title": title} for key, (_, _, title) in REPLAYS.items()]


@app.get("/replays/{key}")
def replay(key: str):
    if key not in REPLAYS:
        raise HTTPException(404, "Unknown replay")
    event, name, title = REPLAYS[key]
    path = DATA / str(event) / f"{name}.parquet"
    if not path.exists():
        raise HTTPException(404, f"Data file not found: {path}")
    raw = pd.read_parquet(path)
    well = name.split("_")[0]
    result = score(bundle(), raw.drop(columns=["class", "state"]), well, series=True)
    minute = raw[["P-TPT", "T-TPT", "class"]].astype("float64")
    minute = minute.resample(STEP, closed="right", label="right").last()
    for column, label in (("P-TPT", "pressure"), ("T-TPT", "temperature"), ("class", "truth")):
        result[label] = [None if pd.isna(v) else float(v) for v in minute[column]]
    return result | {"title": title, "well": well, "event": event}
