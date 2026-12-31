"""Test the notebook's forecast functions without executing EDA or reading data."""
import ast
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def functions():
    notebook = json.loads((Path(__file__).resolve().parents[1] / 'notebooks/01_eda.ipynb').read_text())
    namespace = {'pd': pd, 'np': np, 'TZ': 'America/Edmonton'}
    for cell in notebook['cells']:
        if cell['cell_type'] == 'code':
            source = ''.join(cell['source'])
            nodes = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)]
            for node in nodes:
                if node.name in {'previous_week_timestamp', 'forecast_day'}:
                    exec(compile(ast.Module(body=[node], type_ignores=[]), '<notebook>', 'exec'), namespace)
    return namespace


@pytest.fixture
def history():
    idx = pd.date_range('2022-01-01', '2024-01-01', freq='h', tz='UTC', inclusive='left')
    return pd.Series(np.arange(len(idx), dtype=float), index=idx)


@pytest.mark.parametrize('day,count', [('2023-03-12',23), ('2023-11-05',25), ('2023-01-01',24)])
def test_daily_alignment(functions, history, day, count):
    result = functions['forecast_day'](history, day)
    assert len(result) == count
    assert result.horizon.tolist() == list(range(1,count+1))
    assert all(str(t.date()) == day for t in result.target_utc.dt.tz_convert('America/Edmonton'))
    assert (result.source_utc + pd.Timedelta(hours=1) <= result.origin_utc).all()
    np.testing.assert_array_equal(result.prediction_mw, history.reindex(pd.DatetimeIndex(result.source_utc)))


def test_dst_source_matching(functions):
    match = functions['previous_week_timestamp']
    tz = 'America/Edmonton'
    spring = pd.Timestamp('2023-03-19 02:00', tz=tz)
    assert match(spring).tz_convert(tz).hour == 3
    fall = pd.Timestamp('2023-11-12 01:00', tz=tz)
    assert match(fall) == pd.Timestamp('2023-11-05 07:00Z')
    target = pd.Timestamp('2023-03-13 09:00', tz=tz)
    assert target - match(target) == pd.Timedelta(hours=167)


def test_future_changes_do_not_change_predictions(functions, history):
    forecast = functions['forecast_day']
    original = forecast(history, '2023-11-05')
    origin = original.origin_utc.iloc[0]
    changed = history.copy()
    changed.loc[changed.index + pd.Timedelta(hours=1) > origin] = -1e9
    pd.testing.assert_frame_equal(original, forecast(changed, '2023-11-05'))


def test_missing_source_remains_missing(functions, history):
    forecast = functions['forecast_day']
    original = forecast(history, '2023-01-01')
    source = original.source_utc.iloc[0]
    assert pd.isna(forecast(history.drop(source), '2023-01-01').prediction_mw.iloc[0])
