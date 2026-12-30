"""Send one real file to the running API.

Run:  python api/example.py data/3W/dataset/2/WELL-00002_20131104004101.parquet
"""

import sys
from pathlib import Path

import httpx
import pandas as pd

path = Path(sys.argv[1])
raw = pd.read_parquet(path).drop(columns=["class", "state"])
payload = {
    "well": path.stem.split("_")[0],
    "timestamps": [t.isoformat() for t in raw.index],
    "sensors": {c: [None if pd.isna(v) else float(v) for v in raw[c]] for c in raw},
}
response = httpx.post("http://127.0.0.1:8001/predict", json=payload, timeout=120)
result = response.json()
if response.is_success:
    result["alarms"] = result["alarms"][:2]
print(result)
