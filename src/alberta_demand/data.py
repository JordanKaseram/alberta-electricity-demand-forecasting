"""Load only study development years from the unchanged AESO extract."""
from pathlib import Path
import hashlib

import numpy as np
import pandas as pd

TZ = "America/Edmonton"
START = pd.Timestamp("2021-01-01", tz=TZ).tz_convert("UTC")
STOP = pd.Timestamp("2024-01-01", tz=TZ).tz_convert("UTC")


def development_only(history: pd.Series) -> pd.Series:
    """Restrict data before any statistics, feature engineering or model fitting."""
    if not isinstance(history.index, pd.DatetimeIndex) or history.index.tz is None:
        raise ValueError("Demand requires timezone-aware timestamps.")
    metadata = history.attrs.copy()
    history = history.copy()
    history.index = history.index.tz_convert("UTC")
    history = history.loc[(history.index >= START) & (history.index < STOP)].sort_index()
    if not history.index.is_unique:
        raise ValueError("Resolve duplicate development timestamps explicitly.")
    expected = pd.date_range(START, STOP, freq="h", inclusive="left")
    if len(history.index.difference(expected)):
        raise ValueError("Development timestamps must lie on the hourly grid.")
    history = pd.to_numeric(history, errors="raise").astype(float)
    if np.isinf(history.to_numpy()).any():
        raise ValueError("Infinite demand requires investigation.")
    history = history.rename("demand_mw")
    history.attrs.update(metadata)
    return history


def load_development(path: str | Path) -> pd.Series:
    """2024 values are never converted to numbers or used in diagnostics."""
    raw = pd.read_csv(
        path, usecols=["Date_Begin_GMT", "Date_Begin_Local", "ACTUAL_AIL"],
        dtype={"ACTUAL_AIL": "string"},
    )
    utc = pd.to_datetime(raw["Date_Begin_GMT"], format="%Y-%m-%d %H:%M", utc=True, errors="raise")
    if utc.isna().any():
        raise ValueError("Missing source timestamps.")
    selected = (utc >= START) & (utc < STOP)
    local = pd.to_datetime(raw.loc[selected, "Date_Begin_Local"], format="%Y-%m-%d %H:%M", errors="raise")
    converted = utc.loc[selected].dt.tz_convert(TZ).dt.tz_localize(None)
    if local.isna().any() or not converted.equals(local):
        raise ValueError("Development UTC and local timestamps disagree.")
    # Non-numeric target values fail visibly; ordinary blank values remain missing.
    demand = pd.to_numeric(raw.loc[selected, "ACTUAL_AIL"], errors="raise")
    result = development_only(pd.Series(demand.to_numpy(), index=pd.DatetimeIndex(utc.loc[selected])))
    result.attrs["source_file"] = Path(path).name
    result.attrs["source_sha256"] = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    return result
