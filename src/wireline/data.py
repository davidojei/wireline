"""Loading and inventory for the Petrobras 3W dataset."""

from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

TRANSIENT_OFFSET = 100


def parse_name(path: Path) -> tuple[str, str | None]:
    """Return (source, well). Simulated and drawn files have no real well."""
    prefix = path.stem.split("_")[0]
    if prefix.startswith("WELL-"):
        return "real", prefix
    if prefix in {"SIMULATED", "DRAWN"}:
        return prefix.lower(), None
    raise ValueError(f"Unrecognised 3W file name: {path.name}")


def inventory(dataset_dir: str | Path) -> pd.DataFrame:
    """One row per instance. Reads only the class column, to stay light on memory."""
    rows = []
    for path in sorted(Path(dataset_dir).glob("[0-9]/*.parquet")):
        event = int(path.parent.name)
        source, well = parse_name(path)
        labels = pq.read_table(path, columns=["class"]).column("class").to_pandas()
        normal = int((labels == 0).sum())
        transient = int((labels == event + TRANSIENT_OFFSET).sum()) if event else 0
        established = int((labels == event).sum()) if event else 0
        rows.append(
            {
                "event": event,
                "source": source,
                "well": well,
                "file": path.name,
                "rows": len(labels),
                "normal_rows": normal,
                "transient_rows": transient,
                "established_rows": established,
                "unlabelled_rows": int(labels.isna().sum()),
            }
        )
    if not rows:
        raise FileNotFoundError(f"No parquet files found under {dataset_dir}")
    return pd.DataFrame(rows)


def event_summary(inv: pd.DataFrame) -> pd.DataFrame:
    """Per-event counts that decide what can be tested fairly."""
    real = inv[inv.source == "real"]
    events = sorted(inv.event.unique())
    out = pd.crosstab(inv.event, inv.source).reindex(
        index=events, columns=["real", "simulated", "drawn"], fill_value=0
    )
    out["real_wells"] = real.groupby("event").well.nunique()
    onset = real[(real.normal_rows > 0) & (real.transient_rows + real.established_rows > 0)]
    out["with_onset"] = onset.groupby("event").size()
    out["onset_wells"] = onset.groupby("event").well.nunique()
    early = onset[(onset.transient_rows > 0) & (onset.established_rows > 0)]
    out["warnable"] = early.groupby("event").size()
    out["warnable_wells"] = early.groupby("event").well.nunique()
    return out.fillna(0).astype(int)
