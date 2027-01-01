"""Features for next-local-day forecasts, with explicit publication delay."""
import numpy as np
import pandas as pd

from .data import TZ, development_only

PUBLICATION_DELAY = pd.Timedelta(hours=2)
CATEGORICAL_FEATURES = ["hour", "day_of_week", "month"]
NUMERIC_FEATURES = ["is_weekend", "previous_week_mw", "recent_mean_24h_mw", "recent_mean_168h_mw"]
FEATURE_COLUMNS = CATEGORICAL_FEATURES + NUMERIC_FEATURES


def day_grid(day) -> pd.DatetimeIndex:
    start = pd.Timestamp(day).tz_localize(TZ)
    end = start + pd.DateOffset(days=1)
    return pd.date_range(start, end, freq="h", inclusive="left").tz_convert("UTC")


def previous_week_timestamp(target: pd.Timestamp) -> pd.Timestamp:
    """Same local hour seven dates earlier; first fold, spring gap forward."""
    wall = target.tz_convert(TZ).tz_localize(None) - pd.DateOffset(days=7)
    return wall.tz_localize(TZ, ambiguous=True, nonexistent="shift_forward").tz_convert("UTC")


def features_for_day(history: pd.Series, day) -> pd.DataFrame:
    """Construct predictors without accessing the target demand values."""
    if history.index.tz is None or not history.index.is_unique:
        raise ValueError("History requires unique timezone-aware timestamps.")
    targets = day_grid(day)
    origin = targets[0]
    cutoff = origin - PUBLICATION_DELAY
    sources = pd.DatetimeIndex([previous_week_timestamp(t) for t in targets])
    if not (sources + pd.Timedelta(hours=1) <= cutoff).all():
        raise ValueError("A previous-week source was not available by the origin.")
    available = history.loc[history.index + pd.Timedelta(hours=1) <= cutoff]
    summaries = {}
    for hours in (24, 168):
        window = pd.date_range(cutoff - pd.Timedelta(hours=hours), cutoff, freq="h", inclusive="left")
        values = available.reindex(window)
        # Complete-window policy: no interpolation or partial-window mean.
        summaries[f"recent_mean_{hours}h_mw"] = float(values.mean()) if values.notna().all() else np.nan

    local = targets.tz_convert(TZ)
    return pd.DataFrame({
        "origin_utc": origin,
        "available_through_utc": cutoff,
        "source_utc": sources,
        "horizon": np.arange(1, len(targets) + 1),
        "hour": local.hour,
        "day_of_week": local.day_of_week,
        "month": local.month,
        "is_weekend": (local.day_of_week >= 5).astype(int),
        "previous_week_mw": available.reindex(sources).to_numpy(),
        **summaries,
    }, index=targets.rename("target_utc"))


def build_development_table(history: pd.Series) -> pd.DataFrame:
    """Build predictors first, then attach development outcomes for fitting/scoring."""
    history = development_only(history)
    table = pd.concat([
        features_for_day(history, day)
        for day in pd.date_range("2021-01-01", "2023-12-31")
    ])
    table["actual_mw"] = history.reindex(table.index).to_numpy()
    return table
