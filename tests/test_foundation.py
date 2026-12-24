import numpy as np
import pandas as pd
import pytest
from alberta_demand.baseline import day_grid, previous_week, forecast, evaluate
from alberta_demand.data import ingest, quality


def history():
    idx = pd.date_range("2021-01-01", "2025-01-01", freq="h", tz="UTC", inclusive="left")
    return pd.DataFrame({"demand_mw": np.arange(len(idx), dtype=float)}, index=idx)

@pytest.mark.parametrize("day,length", [("2023-03-12",23),("2023-11-05",25),("2023-01-01",24)])
def test_day_grid(day,length):
    grid = day_grid(day)
    assert len(grid) == length
    assert (grid[1:] - grid[:-1] == pd.Timedelta(hours=1)).all()
    assert all(str(t.date()) == day for t in grid.tz_convert("America/Edmonton"))


def test_week_matches_local_clock_across_offset_change():
    target = pd.Timestamp("2023-03-13 09:00", tz="America/Edmonton").tz_convert("UTC")
    source = previous_week(target)
    assert source.tz_convert("America/Edmonton").hour == 9
    assert target - source == pd.Timedelta(hours=167)


def test_dst_matching_exceptions():
    gap_target = pd.Timestamp("2023-03-19 02:00", tz="America/Edmonton")
    assert previous_week(gap_target).tz_convert("America/Edmonton").hour == 3
    ambiguous_target = pd.Timestamp("2023-11-12 01:00", tz="America/Edmonton")
    assert previous_week(ambiguous_target) == pd.Timestamp("2023-11-05 07:00Z")
    fall = day_grid("2023-11-05")
    repeated = fall[fall.tz_convert("America/Edmonton").hour == 1]
    assert previous_week(repeated[0]) == previous_week(repeated[1])


def test_forecast_alignment_and_future_invariance():
    data = history()
    original = forecast(data, "2023-11-05")
    origin = original.origin_utc.iloc[0]
    assert (original.source_utc + pd.Timedelta(hours=1) <= origin).all()
    assert original.horizon.tolist() == list(range(1,26))
    expected = data.demand_mw.reindex(pd.DatetimeIndex(original.source_utc)).to_numpy()
    np.testing.assert_array_equal(original.prediction_mw,expected)
    data.loc[data.index + pd.Timedelta(hours=1) > origin,"demand_mw"] = -999999
    pd.testing.assert_frame_equal(original, forecast(data,"2023-11-05"))


def test_missing_source_is_not_filled():
    data = history()
    source = previous_week(day_grid("2023-01-01")[0])
    result = forecast(data.drop(source),"2023-01-01")
    assert pd.isna(result.prediction_mw.iloc[0])


def test_holdout_does_not_change_results():
    data = history()
    a,metrics,threshold = evaluate(data)
    data.loc[data.index.tz_convert("America/Edmonton").year == 2024,"demand_mw"] = -1e9
    b,other,new_threshold = evaluate(data)
    pd.testing.assert_frame_equal(a,b)
    pd.testing.assert_frame_equal(metrics,other)
    assert threshold == new_threshold
    assert len(a) == 8760


def test_ingestion_repeated_wall_hours_and_reject_bad_local(tmp_path):
    path = tmp_path / "sample.csv"
    pd.DataFrame({"Date_Begin_GMT":["2023-11-05 7:00","2023-11-05 8:00"],
                  "Date_Begin_Local":["2023-11-05 1:00","2023-11-05 1:00"],
                  "ACTUAL_AIL":[9000,9100]}).to_csv(path,index=False)
    raw,frame = ingest(path)
    assert not frame.index.has_duplicates
    assert quality(path,raw,frame)["local_repeated_wall_hours"] == 1
    raw.loc[0,"Date_Begin_Local"] = "2023-11-05 2:00"
    raw.to_csv(path,index=False)
    with pytest.raises(ValueError,match="disagree"):
        ingest(path)


def test_duplicate_source_rejected_and_missing_demand_flagged(tmp_path):
    data = history()
    with pytest.raises(ValueError,match="unique"):
        forecast(pd.concat([data,data.iloc[:1]]),"2023-01-01")
    path = tmp_path / "sample.csv"
    pd.DataFrame({"Date_Begin_GMT":["2023-01-01 7:00"],"Date_Begin_Local":["2023-01-01 0:00"],"ACTUAL_AIL":["bad"]}).to_csv(path,index=False)
    raw,frame = ingest(path)
    report = quality(path,raw,frame)
    assert report["missing_values"]["demand_mw"] == 1
    assert len(report["suspicious_rows"]) == 1
