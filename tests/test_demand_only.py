"""Tests focus on temporal availability, alignment and fair model comparison."""
import numpy as np
import pandas as pd
import pytest

from alberta_demand.data import TZ, development_only, load_development
from alberta_demand.features import (
    FEATURE_COLUMNS, NUMERIC_FEATURES, PUBLICATION_DELAY,
    build_development_table, day_grid, features_for_day,
)
from alberta_demand.modeling import evaluate_predictions, run_experiment, train_fold


@pytest.fixture(scope="module")
def history():
    idx = pd.date_range("2021-01-01", "2025-01-01", freq="h", tz=TZ, inclusive="left").tz_convert("UTC")
    return pd.Series(9500 + np.arange(len(idx)) * .01 + 300 * np.sin(np.arange(len(idx)) / 24), index=idx)


@pytest.fixture(scope="module")
def table(history):
    return build_development_table(history)


@pytest.mark.parametrize("day,count", [("2023-03-12",23), ("2023-11-05",25), ("2023-06-01",24)])
def test_features_and_windows_on_every_horizon(history, day, count):
    result = features_for_day(history, day)
    origin = day_grid(day)[0]
    cutoff = origin - PUBLICATION_DELAY
    assert len(result) == count
    assert result.horizon.tolist() == list(range(1,count+1))
    assert result.origin_utc.eq(origin).all()
    assert result.available_through_utc.eq(cutoff).all()
    assert (result.source_utc + pd.Timedelta(hours=1) <= cutoff).all()
    for window in (24,168):
        starts = pd.date_range(cutoff-pd.Timedelta(hours=window), cutoff, freq="h", inclusive="left")
        expected = history.reindex(starts).mean()
        assert np.allclose(result[f"recent_mean_{window}h_mw"], expected)
    np.testing.assert_array_equal(result.previous_week_mw, history.reindex(pd.DatetimeIndex(result.source_utc)))


@pytest.mark.parametrize("day", ["2023-03-12", "2023-11-05"])
def test_future_and_unpublished_observations_cannot_change_features(history, day):
    original = features_for_day(history, day)
    cutoff = original.available_through_utc.iloc[0]
    changed = history.copy()
    # Includes observations before midnight that are still unpublished under the assumption.
    changed.loc[changed.index + pd.Timedelta(hours=1) > cutoff] = -1e9
    pd.testing.assert_frame_equal(original, features_for_day(changed, day))
    truncated = history.loc[history.index + pd.Timedelta(hours=1) <= cutoff]
    pd.testing.assert_frame_equal(original, features_for_day(truncated, day))


def test_missing_window_not_silently_averaged(history):
    origin = day_grid("2023-06-01")[0]
    cutoff = origin - PUBLICATION_DELAY
    missing = history.drop(cutoff-pd.Timedelta(hours=4))
    features = features_for_day(missing, "2023-06-01")
    assert features.recent_mean_24h_mw.isna().all()
    assert features.recent_mean_168h_mw.isna().all()
    assert features.previous_week_mw.notna().all()


def test_fold_fit_only_uses_available_labels_and_training_preprocessing(table):
    _, audit, fitted = train_fold(table, "2023-01-01", "2023-04-01")
    cutoff = pd.Timestamp("2023-01-01", tz=TZ).tz_convert("UTC") - PUBLICATION_DELAY
    assert pd.Timestamp(audit["latest_training_interval_end_utc"]) <= cutoff
    training = table.loc[
        (table.index + pd.Timedelta(hours=1) <= cutoff)
        & table[FEATURE_COLUMNS].notna().all(axis=1) & table.actual_mw.notna()
    ]
    scaler = fitted.named_steps["preprocess"].named_transformers_["numeric"]
    np.testing.assert_allclose(scaler.mean_, training[NUMERIC_FEATURES].mean().to_numpy())

    changed = table.copy()
    unavailable = changed.index + pd.Timedelta(hours=1) > cutoff
    changed.loc[unavailable, "actual_mw"] = -1e9
    changed.loc[unavailable, NUMERIC_FEATURES] = 1e9
    _, _, other = train_fold(changed, "2023-01-01", "2023-04-01")
    np.testing.assert_array_equal(fitted.named_steps["ridge"].coef_, other.named_steps["ridge"].coef_)
    np.testing.assert_array_equal(scaler.mean_, other.named_steps["preprocess"].named_transformers_["numeric"].mean_)


def test_holdout_never_enters_experiment(history):
    predictions, metrics, _, protocol = run_experiment(history)
    changed = history.copy()
    changed.loc[changed.index.tz_convert(TZ).year == 2024] = -1e9
    other_predictions, other_metrics, _, other_protocol = run_experiment(changed)
    pd.testing.assert_frame_equal(predictions, other_predictions)
    pd.testing.assert_frame_equal(metrics, other_metrics)
    assert protocol == other_protocol
    assert len(predictions) == 8760
    assert predictions.ridge_mw.notna().all()
    assert predictions.index.tz_convert(TZ).year.tolist() == [2023] * 8760


def test_common_sample_and_coverage_are_reported(table):
    predictions, _, _ = train_fold(table, "2023-01-01", "2023-04-01")
    predictions = predictions.iloc[:3].copy()
    predictions["fold"] = "test"
    predictions["season"] = "winter"
    predictions["peak"] = "non_peak"
    predictions["day_type"] = "Weekday"
    predictions.loc[predictions.index[0], "ridge_mw"] = np.nan
    predictions.loc[predictions.index[1], "actual_mw"] = np.nan
    metrics = evaluate_predictions(predictions)
    overall = metrics.loc[metrics.group.eq("overall")]
    assert overall.common_scored_hours.tolist() == [1,1]
    assert overall.forecast_hours.tolist() == [3,2]
    assert overall.expected_hours.tolist() == [3,3]


def test_loader_excludes_holdout_before_numeric_conversion(tmp_path):
    path = tmp_path / "source.csv"
    pd.DataFrame({
        "Date_Begin_GMT":["2023-01-01 7:00","2024-01-01 7:00"],
        "Date_Begin_Local":["2023-01-01 0:00","2024-01-01 0:00"],
        "ACTUAL_AIL":[9000,"not a numeric value"],
    }).to_csv(path,index=False)
    result = load_development(path)
    assert result.tolist() == [9000]
    assert len(result.attrs["source_sha256"]) == 64
    assert development_only(result).attrs == result.attrs
    raw = pd.read_csv(path)
    raw.loc[0,"Date_Begin_Local"] = "2023-01-01 1:00"
    raw.to_csv(path,index=False)
    with pytest.raises(ValueError, match="disagree"):
        load_development(path)


def test_development_rejects_duplicate_or_naive_timestamps(history):
    with pytest.raises(ValueError, match="duplicate"):
        development_only(pd.concat([history,history.iloc[:1]]))
    naive = history.copy()
    naive.index = naive.index.tz_localize(None)
    with pytest.raises(ValueError, match="timezone-aware"):
        development_only(naive)
