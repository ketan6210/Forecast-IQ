"""Leakage and correctness checks for experiments/forecast_improvement/run.py."""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

EXP = Path(__file__).resolve().parents[2] / "experiments/forecast_improvement"


@pytest.fixture(scope="module")
def run():
    sys.path.insert(0, str(EXP))
    spec = importlib.util.spec_from_file_location("forecast_improvement_run", EXP / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def daily(n=400, start="2023-01-01"):
    dates = pd.date_range(start, periods=n, freq="D")
    return pd.DataFrame({"date": dates, "units_sold": np.arange(n, dtype=float)})


def test_training_window_is_cut_by_calendar_date(run):
    s = daily()
    origin = s.date.iloc[200]
    hist = run.training_window(s, origin, 90)
    assert len(hist) == 90
    assert hist.date.max() == origin - pd.Timedelta(days=1)
    assert hist.date.min() == origin - pd.Timedelta(days=90)
    assert len(run.training_window(s, origin, 0)) == 200


def test_training_window_rejects_a_gap_instead_of_stretching(run):
    s = daily().drop(index=150)
    with pytest.raises(ValueError, match="Expected 90 training days"):
        run.training_window(s, s.date.iloc[199], 90)


def test_contiguity_check_flags_missing_days_and_values(run):
    run.check_contiguous(daily())
    with pytest.raises(ValueError, match="missing days"):
        run.check_contiguous(daily().drop(index=10))
    s = daily()
    s.loc[5, "units_sold"] = np.nan
    with pytest.raises(ValueError, match="missing demand"):
        run.check_contiguous(s)


def test_quantiles_use_only_earlier_weeks(run):
    rng = np.random.default_rng(0)
    rows = [dict(model="m", window=0, week=w, lead=l, stage="development",
                 actual=float(rng.integers(0, 200)), point=100.0)
            for w in range(1, 11) for l in range(1, 8)]
    bt = pd.DataFrame(rows)
    before = run.add_quantiles(bt, 4, "shift")
    changed = bt.copy()
    changed.loc[changed.week == 10, "actual"] = 10_000.0  # perturb the last week only
    after = run.add_quantiles(changed, 4, "shift")
    cols = ["p10", "p50", "p90"]
    pd.testing.assert_frame_equal(before[cols], after[cols])  # week 10's own outcome never feeds week 10
    assert before.loc[before.week <= 4, "p10"].isna().all()  # no residual history yet
    q = before[before.week > 4][cols].to_numpy()
    assert (q[:, 0] <= q[:, 1]).all() and (q[:, 1] <= q[:, 2]).all() and (q >= 0).all()


def test_raw_mode_keeps_p50_at_point_forecast(run):
    rows = [dict(model="m", window=0, week=w, lead=l, stage="development", actual=150.0, point=100.0)
            for w in range(1, 7) for l in range(1, 8)]
    q = run.add_quantiles(pd.DataFrame(rows), 4, "raw")
    assert (q[q.week > 4].p50 == 100.0).all()


def test_sign_flip_p_value_is_exact(run):
    d = np.ones(12)
    weekly = []
    for w in range(1, 13):
        for lead in range(1, 8):
            weekly.append(dict(model="a", window=0, week=w, lead=lead, stage="evaluation", actual=10.0, point=10.0 + d[w - 1] / 7))
            weekly.append(dict(model="b", window=0, week=w, lead=lead, stage="evaluation", actual=10.0, point=10.0))
    out = run.paired_test(pd.DataFrame(weekly), ("b", 0), ("a", 0), np.random.default_rng(1))
    assert out["weeks_chosen_better"] == 12
    assert out["sign_flip_p"] == pytest.approx(2 / 4096)  # only all-plus and all-minus are as extreme


def test_holm_is_monotone(run):
    res = [{"sign_flip_p": p} for p in (0.01, 0.04, 0.03)]
    run.holm(res)
    assert [r["holm_p"] for r in res] == pytest.approx([0.03, 0.06, 0.06])
