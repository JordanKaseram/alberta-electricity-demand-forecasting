"""Daily rolling-origin previous-local-week baseline. No fitted parameters."""
import numpy as np
import pandas as pd
from .data import TZ

SEASONS = {12:"winter", 1:"winter", 2:"winter", 3:"spring", 4:"spring", 5:"spring", 6:"summer", 7:"summer", 8:"summer", 9:"fall", 10:"fall", 11:"fall"}

def day_grid(day):
    start = pd.Timestamp(day).tz_localize(TZ)
    end = start + pd.DateOffset(days=1)
    return pd.date_range(start, end, freq="h", inclusive="left").tz_convert("UTC")

def previous_week(target):
    """Same local clock hour 7 dates earlier. Fall: first fold; spring gap: +1h."""
    wall = target.tz_convert(TZ).tz_localize(None) - pd.DateOffset(days=7)
    return wall.tz_localize(TZ, ambiguous=True, nonexistent="shift_forward").tz_convert("UTC")

def forecast(history, day):
    if history.index.tz is None or history.index.has_duplicates:
        raise ValueError("History needs unique timezone-aware timestamps")
    targets = day_grid(day)
    origin = targets[0]  # boundary immediately after previous local day
    sources = pd.DatetimeIndex([previous_week(t) for t in targets])
    if not ((sources + pd.Timedelta(hours=1)) <= origin).all():
        raise ValueError("Source interval is not complete at origin")
    available = history.loc[history.index + pd.Timedelta(hours=1) <= origin]
    return pd.DataFrame({"origin_utc": origin, "target_utc": targets, "source_utc": sources,
                         "horizon": np.arange(1,len(targets)+1),
                         "prediction_mw": available.demand_mw.reindex(sources).to_numpy()})

def evaluate(frame):
    # Fixed development year; no option to accidentally evaluate holdout.
    local = frame.index.tz_convert(TZ)
    frame = frame[(local.year >= 2021) & (local.year <= 2023)]
    if frame.index.has_duplicates:
        raise ValueError("Resolve duplicate UTC timestamps explicitly before evaluation")
    rows = pd.concat([forecast(frame, day) for day in pd.date_range("2023-01-01", "2023-12-31")], ignore_index=True)
    rows["actual_mw"] = frame.demand_mw.reindex(pd.DatetimeIndex(rows.target_utc)).to_numpy()
    local_targets = rows.target_utc.dt.tz_convert(TZ)
    rows["season"] = local_targets.dt.month.map(SEASONS)
    train = frame[frame.index.tz_convert(TZ).year <= 2022].demand_mw.dropna()
    if train.empty:
        raise ValueError("Training history required for fixed peak threshold")
    threshold = float(train.quantile(.9))
    rows["peak"] = rows.actual_mw >= threshold
    records = []
    def record(group, label, values):
        valid = values.dropna(subset=["actual_mw", "prediction_mw"])
        err = valid.prediction_mw - valid.actual_mw
        records.append({"group":group,"label":str(label),"expected_hours":len(values),"scored_hours":len(valid),
                        "mae_mw":float(err.abs().mean()),"rmse_mw":float(np.sqrt((err**2).mean()))})
    record("overall", "2023", rows)
    for group in ["horizon", "season", "peak"]:
        for label, values in rows.groupby(group):
            record(group,label,values)
    return rows, pd.DataFrame(records), threshold
