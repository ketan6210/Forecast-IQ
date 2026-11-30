"""Rolling-origin forecast comparison for S004/P0016 (v2).

Design
------
* 36 non-overlapping 7-day forecast weeks ending 2024-01-01:
    weeks  1-12  calibration warm-up (residuals only, never scored)
    weeks 13-24  development: choose the model/window and the interval calibration
    weeks 25-36  evaluation: frozen choice scored once
  The development and evaluation weeks are the same dates as v1, so results compare.
* Every forecast uses only observations dated before its origin. Training windows are
  cut by calendar date (origin - N days), and the series is verified gap-free first.
* Data passes through the application's DataValidator and prepare_series, which
  reject duplicates, invalid values and missing demand periods instead of filling them.
* Intervals: empirical residual quantiles from the previous K forecast weeks of the
  same configuration (K and whether to re-centre P50 chosen on development pinball loss).
* Inference: exact paired sign-flip test on 12 weekly loss differences (Holm-adjusted)
  and a circular 2-week block bootstrap interval.
* Inventory: one continuous 84-day lost-sales replay per policy, 300 units start,
  weekly review, 3-day lead time; safety stock from each model's own past weekly errors.

Run: python experiments/forecast_improvement/run.py   (about a minute on a laptop)
"""
from __future__ import annotations

import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments/cross_dataset"))
sys.path.insert(0, str(HERE))

from backend.app.data.frequency import prepare_series  # noqa: E402
from backend.app.data.validator import DataValidator  # noqa: E402
from eda import COLUMN_MAP, SOURCE  # noqa: E402
from run_experiments import fit_predict as app_fit_predict  # noqa: E402
from run_experiments import save  # noqa: E402

OUT = HERE / "results"
STORE, PRODUCT = "S004", "P0016"
SEED = 20261126
HORIZON = 7
WARMUP_WEEKS, DEV_WEEKS, EVAL_WEEKS = 12, 12, 12
WINDOWS = [90, 180, 365, 0]  # 0 = all available history
WINDOW_FREE = ["naive", "seasonal_naive", "moving_average"]  # use last 1-7 days only
WINDOWED = ["train_mean", "train_median", "ets", "lightgbm", "xgboost", "lgb_basic", "lgb_external"]
CAL_WEEKS = [4, 8, 12]
CAL_MODES = ["raw", "shift"]  # keep P50 at the point forecast, or add the median residual
COMPARATORS = [("naive", 0), ("moving_average", 0), ("ets", 0), ("train_mean", 0)]
LEVELS = (0.1, 0.5, 0.9)
INVENTORY = dict(start_stock=300, lead_time=3, review=7, service=0.95, unit_cost=10.0,
                 holding_per_unit_year=2.0, order_cost=20.0, shortage_cost=8.0)


# ---------------------------------------------------------------- data ---------
def load_series(store: str = STORE, product: str = PRODUCT) -> tuple[pd.DataFrame, dict]:
    """Validate the full upload with the application's rules, then prepare one series."""
    raw = pd.read_csv(SOURCE)
    frame = raw.rename(columns=COLUMN_MAP)
    frame["discount"] = pd.to_numeric(frame["Discount"]) / 100.0
    cleaned, report = DataValidator().validate(frame, "D", external_features=["competitor_price"])
    if report.validation_status == "FAIL":
        raise RuntimeError(f"Validation failed: {report.errors}")
    one = cleaned[(cleaned.store_id == store) & (cleaned.product_id == product)]
    series = prepare_series(one, "D", missing_policy="flag")  # raises on missing demand days
    check_contiguous(series)
    # The validator records selected external features in frame.attrs and FeatureEngineer
    # falls back to them; clear so tree variants use only the features each variant names.
    series.attrs = {}
    # Column names expected by the experimental tree models' external variant.
    series["discount_pct"] = series["discount"]
    series["promo_flag"] = series["promotion"]
    return series.reset_index(drop=True), report.model_dump()


def check_contiguous(series: pd.DataFrame) -> None:
    dates = pd.DatetimeIndex(series.date)
    if dates.has_duplicates or not dates.is_monotonic_increasing:
        raise ValueError("Series dates must be unique and increasing.")
    expected = pd.date_range(dates[0], dates[-1], freq="D")
    if len(dates) != len(expected):
        raise ValueError(f"Series has {len(expected) - len(dates)} missing days.")
    if series.units_sold.isna().any():
        raise ValueError("Series has missing demand values.")


def forecast_origins(series: pd.DataFrame) -> list[pd.Timestamp]:
    total = WARMUP_WEEKS + DEV_WEEKS + EVAL_WEEKS
    first = series.date.iloc[-1] - pd.Timedelta(days=HORIZON * total - 1)
    return [first + pd.Timedelta(days=HORIZON * k) for k in range(total)]


def training_window(series: pd.DataFrame, origin: pd.Timestamp, window_days: int) -> pd.DataFrame:
    """Rows strictly before origin and, if window_days > 0, within the last window_days days."""
    mask = series.date < origin
    if window_days:
        mask &= series.date >= origin - pd.Timedelta(days=window_days)
    hist = series[mask]
    if window_days and len(hist) != window_days:
        raise ValueError(f"Expected {window_days} training days before {origin.date()}, got {len(hist)}.")
    return hist


def stage_of(week: int) -> str:
    if week <= WARMUP_WEEKS:
        return "warmup"
    return "development" if week <= WARMUP_WEEKS + DEV_WEEKS else "evaluation"


# ---------------------------------------------------------------- models -------
def fit_predict(name: str, hist: pd.DataFrame) -> np.ndarray:
    if name == "train_mean":
        return np.repeat(hist.units_sold.mean(), HORIZON)
    if name == "train_median":
        return np.repeat(hist.units_sold.median(), HORIZON)
    _, pred, _ = app_fit_predict(name, hist, HORIZON)
    return np.asarray(pred, float)


def configurations() -> list[tuple[str, int]]:
    return [(n, 0) for n in WINDOW_FREE] + [(n, w) for n in WINDOWED for w in WINDOWS]


def backtest(series: pd.DataFrame) -> pd.DataFrame:
    origins = forecast_origins(series)
    rows = []
    for name, window in configurations():
        start = time.perf_counter()
        for week, origin in enumerate(origins, 1):
            hist = training_window(series, origin, window)
            target = series[(series.date >= origin) & (series.date < origin + pd.Timedelta(days=HORIZON))]
            assert len(target) == HORIZON and hist.date.max() < origin
            pred = fit_predict(name, hist)
            for lead, (d, a, p) in enumerate(zip(target.date, target.units_sold, pred), 1):
                rows.append(dict(model=name, window=window, week=week, stage=stage_of(week),
                                 origin=origin, date=d, lead=lead, actual=float(a), point=float(p),
                                 training_rows=len(hist)))
        print(f"{name:>15}/{window or 'all':<4} {time.perf_counter() - start:5.1f}s", flush=True)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- intervals ----
def add_quantiles(bt: pd.DataFrame, cal_weeks: int, mode: str) -> pd.DataFrame:
    """P10/P50/P90 from residuals of the previous cal_weeks forecast weeks only."""
    out = []
    for (name, window), g in bt.groupby(["model", "window"], sort=False):
        g = g.sort_values(["week", "lead"]).copy()
        resid = (g.actual - g.point).to_numpy()
        weeks = g.week.to_numpy()
        q = np.full((len(g), 3), np.nan)
        for week in np.unique(weeks):
            if week <= cal_weeks:
                continue
            pool = resid[(weeks >= week - cal_weeks) & (weeks < week)]
            offsets = np.quantile(pool, LEVELS)
            if mode == "raw":
                # P50 stays the point forecast; one-sided residuals must not reorder it away.
                offsets = np.array([min(offsets[0], 0.0), 0.0, max(offsets[2], 0.0)])
            idx = weeks == week
            q[idx] = np.sort(np.maximum(0.0, g.point.to_numpy()[idx, None] + offsets[None, :]), axis=1)
        g[["p10", "p50", "p90"]] = q
        g["cal_weeks"], g["cal_mode"] = cal_weeks, mode
        out.append(g)
    return pd.concat(out, ignore_index=True)


def pinball(y: np.ndarray, q: np.ndarray, level: float) -> float:
    r = y - q
    return float(np.maximum(level * r, (level - 1) * r).mean())


# ---------------------------------------------------------------- metrics ------
def metrics(g: pd.DataFrame, mase_scale: float) -> dict:
    y, p = g.actual.to_numpy(), g.point.to_numpy()
    e = np.abs(y - p)
    weekly = g.assign(e=e).groupby("week").agg(actual=("actual", "sum"), point=("point", "sum"), abs_err=("e", "sum"))
    out = dict(
        weeks=int(g.week.nunique()), days=len(g),
        WAPE=float(e.sum() / y.sum()), MAE=float(e.mean()), RMSE=float(np.sqrt(((y - p) ** 2).mean())),
        MASE=float(e.mean() / mase_scale), bias=float((p - y).mean()),
        weekly_total_WAPE=float(np.abs(weekly.actual - weekly.point).sum() / weekly.actual.sum()),
        median_week_WAPE=float((weekly.abs_err / weekly.actual).median()),
        worst_week_WAPE=float((weekly.abs_err / weekly.actual).max()),
        corr_point_actual=float(np.corrcoef(y, p)[0, 1]) if np.std(p) > 0 else None,
        point_std=float(np.std(p)),
    )
    if "p10" in g and g.p10.notna().all():
        qs = g[["p10", "p50", "p90"]].to_numpy()
        out.update(
            P50_WAPE=float(np.abs(y - qs[:, 1]).sum() / y.sum()),
            pinball_p10=pinball(y, qs[:, 0], 0.1), pinball_p50=pinball(y, qs[:, 1], 0.5),
            pinball_p90=pinball(y, qs[:, 2], 0.9),
            coverage_80=float(((y >= qs[:, 0]) & (y <= qs[:, 2])).mean()),
            below_p10=float((y < qs[:, 0]).mean()), above_p90=float((y > qs[:, 2]).mean()),
            mean_width=float((qs[:, 2] - qs[:, 0]).mean()),
            p10_zero_share=float((qs[:, 0] == 0).mean()),
        )
        out["pinball_mean"] = (out["pinball_p10"] + out["pinball_p50"] + out["pinball_p90"]) / 3
    return out


def summarise(bt_q: pd.DataFrame, mase_scale: float) -> pd.DataFrame:
    rows = []
    for (name, window, stage), g in bt_q[bt_q.stage != "warmup"].groupby(["model", "window", "stage"], sort=False):
        rows.append(dict(model=name, window=window or "all", stage=stage,
                         cal_weeks=int(g.cal_weeks.iloc[0]), cal_mode=g.cal_mode.iloc[0], **metrics(g, mase_scale)))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- inference ----
def weekly_losses(bt: pd.DataFrame, name: str, window: int) -> tuple[np.ndarray, np.ndarray]:
    g = bt[(bt.model == name) & (bt.window == window) & (bt.stage == "evaluation")]
    g = g.assign(e=(g.actual - g.point).abs())
    return g.groupby("week").e.sum().to_numpy(), g.groupby("week").actual.sum().to_numpy()


def paired_test(bt: pd.DataFrame, chosen: tuple[str, int], comparator: tuple[str, int], rng) -> dict:
    loss_c, denom = weekly_losses(bt, *comparator)
    loss_s, _ = weekly_losses(bt, *chosen)
    d = loss_c - loss_s  # positive = chosen model has lower absolute error
    effect = d.sum() / denom.sum()
    signs = np.array(list(itertools.product([1, -1], repeat=len(d))))
    null = (signs * d).sum(1)
    p_exact = float((np.abs(null) >= abs(d.sum()) - 1e-9).mean())
    n = len(d)
    starts = rng.integers(0, n, (9999, n // 2))
    idx = ((starts[:, :, None] + np.arange(2)) % n).reshape(9999, n)
    boot = d[idx].sum(1) / denom[idx].sum(1)
    return dict(comparator=f"{comparator[0]}/{comparator[1] or 'all'}", chosen=f"{chosen[0]}/{chosen[1] or 'all'}",
                WAPE_improvement_pp=float(100 * effect),
                relative_improvement=float(d.sum() / loss_c.sum()),
                weeks_chosen_better=int((d > 0).sum()), weeks=n,
                block_bootstrap_95=[float(100 * np.quantile(boot, 0.025)), float(100 * np.quantile(boot, 0.975))],
                sign_flip_p=p_exact)


def holm(results: list[dict]) -> None:
    order = np.argsort([r["sign_flip_p"] for r in results])
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, results[i]["sign_flip_p"] * (len(results) - rank)))
        results[i]["holm_p"] = running


# ---------------------------------------------------------------- inventory ----
def replay(series: pd.DataFrame, bt: pd.DataFrame, name: str, window: int, oracle: bool = False,
           service: float | None = None) -> dict:
    """Continuous 84-day lost-sales replay with weekly order-up-to reviews."""
    c = INVENTORY
    protect = c["lead_time"] + c["review"]
    service = c["service"] if service is None else service
    z = norm.ppf(service)
    g = bt[(bt.model == name) & (bt.window == window)].sort_values(["week", "lead"])
    weekly = g.groupby("week").agg(actual=("actual", "sum"), point=("point", "sum"))
    eval_weeks = sorted(g[g.stage == "evaluation"].week.unique())
    days = series[series.date >= g[g.stage == "evaluation"].date.min()].reset_index(drop=True)
    demand = days.units_sold.to_numpy(float)
    on_hand, pipeline = float(c["start_stock"]), {}
    hold = order = short = 0.0
    lost = served = orders = stockout_days = 0
    served_late = demand_late = 0.0  # from the first possible receipt onward
    stock_trace = []
    for t in range(len(demand)):
        on_hand += pipeline.pop(t, 0.0)  # receipts arrive before demand
        if t % c["review"] == 0:
            week = eval_weeks[t // c["review"]]
            if oracle:
                target = demand[t:t + protect].sum()
            else:
                past = weekly.loc[week - 12:week - 1]
                err = past.actual - past.point  # prior weekly-total errors, all observed before this origin
                scale = protect / c["review"]
                target = (weekly.loc[week, "point"] + err.mean()) * scale + z * float(err.std(ddof=1)) * np.sqrt(scale)
            position = on_hand + sum(pipeline.values())
            qty = max(0.0, np.ceil(target - position))
            if qty > 0:
                pipeline[t + c["lead_time"]] = pipeline.get(t + c["lead_time"], 0.0) + qty
                order += c["order_cost"]
                orders += 1
        sold = min(on_hand, demand[t])
        served += sold
        if t >= c["lead_time"]:
            served_late += sold
            demand_late += demand[t]
        lost += demand[t] - sold
        stockout_days += int(demand[t] > on_hand)
        on_hand -= sold
        hold += on_hand * c["holding_per_unit_year"] / 365
        stock_trace.append(on_hand)
    short = lost * c["shortage_cost"]
    return dict(policy="oracle (perfect 10-day demand)" if oracle else f"{name}/{window or 'all'}", service_target=service,
                fill_rate=float(served / demand.sum()), fill_rate_after_first_receipt=float(served_late / demand_late), lost_units=float(lost), stockout_days=int(stockout_days),
                orders=orders, average_stock=float(np.mean(stock_trace)), ending_stock=float(on_hand),
                holding_cost=float(hold), ordering_cost=float(order), shortage_cost=float(short),
                operating_cost=float(hold + order + short))


# ---------------------------------------------------------------- main ---------
def main() -> None:
    OUT.mkdir(exist_ok=True)
    rng = np.random.default_rng(SEED)
    series, report = load_series()
    origins = forecast_origins(series)
    dev_start = origins[WARMUP_WEEKS]
    pre = series[series.date < dev_start].units_sold.to_numpy()
    mase_scale = float(np.mean(np.abs(pre[7:] - pre[:-7])))  # seasonal-naive MAE before development

    protocol = dict(
        version=2, series=f"{STORE}/{PRODUCT}", seed=SEED, horizon_days=HORIZON,
        weeks=dict(warmup=[str(origins[0].date()), str((origins[WARMUP_WEEKS] - pd.Timedelta(days=1)).date())],
                   development=[str(dev_start.date()), str((origins[WARMUP_WEEKS + DEV_WEEKS] - pd.Timedelta(days=1)).date())],
                   evaluation=[str(origins[WARMUP_WEEKS + DEV_WEEKS].date()), str(series.date.iloc[-1].date())]),
        candidates=[f"{n}/{w or 'all'}" for n, w in configurations()],
        selection="lowest pooled development daily WAPE; ties broken by name then window",
        calibration=f"per configuration, choose K in {CAL_WEEKS} prior weeks and P50 mode in {CAL_MODES} by development mean pinball loss",
        comparators=[f"{n}/{w or 'all'}" for n, w in COMPARATORS],
        inference="exact two-sided paired sign-flip test on 12 weekly absolute-error differences, Holm across comparators; circular 2-week block bootstrap 95% interval",
        mase_scale=f"mean |y_t - y_(t-7)| over history before {dev_start.date()} = {mase_scale:.2f}",
        inventory=INVENTORY | {"policy": "weekly order-up-to: (forecast 7-day total + mean prior weekly error) x 10/7 + z x sd(prior 12 weekly-total errors) x sqrt(10/7)"},
        disclosure="Retrospective. The evaluation dates were scored in v1 and earlier project work; v2 adds baselines and fixes after seeing v1. Treat as a re-analysis, not a fresh prospective test.",
        data_validation=dict(status=report["validation_status"], warnings=report["warnings"], rows=report["row_count"],
                             missing_dates=report["missing_date_count"], duplicates=report["duplicate_count"]),
    )
    save(OUT / "protocol.json", protocol)

    bt = backtest(series)
    bt.to_csv(OUT / "backtest_points.csv", index=False)

    # Choose interval calibration per configuration on development weeks only.
    best_cal, variants = {}, {}
    for k, mode in itertools.product(CAL_WEEKS, CAL_MODES):
        variants[(k, mode)] = add_quantiles(bt, k, mode)
    for name, window in configurations():
        scores = {}
        for key, v in variants.items():
            g = v[(v.model == name) & (v.window == window) & (v.stage == "development")]
            y = g.actual.to_numpy()
            scores[key] = np.mean([pinball(y, g[c].to_numpy(), l) for c, l in zip(["p10", "p50", "p90"], LEVELS)])
        best_cal[(name, window)] = min(scores, key=lambda k: (scores[k], k))
    parts = []
    for name, window in configurations():
        v = variants[best_cal[(name, window)]]
        parts.append(v[(v.model == name) & (v.window == window)])
    bt_q = pd.concat(parts, ignore_index=True)

    summary = summarise(bt_q, mase_scale)
    summary.to_csv(OUT / "model_window_summary.csv", index=False)
    dev = summary[summary.stage == "development"]
    win = dev.assign(w=dev.window.astype(str)).sort_values(["WAPE", "model", "w"]).iloc[0]
    chosen = (win.model, 0 if win.window == "all" else int(win.window))
    frozen = dict(model=chosen[0], window=chosen[1] or "all", development=win.to_dict(),
                  calibration=dict(zip(["weeks", "mode"], best_cal[chosen])))
    save(OUT / "frozen_selection.json", frozen)

    comps = [paired_test(bt, chosen, c, rng) for c in COMPARATORS if c != chosen]
    holm(comps)
    save(OUT / "paired_comparisons.json", comps)

    policies = [chosen] + [c for c in [("ets", 0), ("moving_average", 0), ("train_mean", 90), ("train_mean", 0), ("naive", 0)] if c != chosen]
    inv = [replay(series, bt, n, w) for n, w in policies] + [replay(series, bt, *chosen, oracle=True)]
    save(OUT / "inventory_replay.json", inv)
    # Cost weights decide which policy "wins" a single replay; the frontier removes that
    # dependence by showing stock carried against service delivered for each forecast.
    frontier_policies = policies + ([("xgboost", 365)] if ("xgboost", 365) not in policies else [])
    frontier = [replay(series, bt, n, w, service=sl) for n, w in frontier_policies
                for sl in (0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.98, 0.99, 0.995)]
    pd.DataFrame(frontier).to_csv(OUT / "inventory_frontier.csv", index=False)

    keep = ["date", "week", "lead", "actual", "point", "p10", "p50", "p90"]
    daily = bt_q[(bt_q.model == chosen[0]) & (bt_q.window == chosen[1]) & (bt_q.stage == "evaluation")][keep]
    daily = daily.rename(columns={"point": "point_forecast"}).assign(
        abs_error=lambda d: (d.actual - d.point_forecast).abs(),
        residual=lambda d: d.actual - d.point_forecast)
    assert (daily.p10 <= daily.p50).all() and (daily.p50 <= daily.p90).all() and (daily.p10 >= 0).all()
    daily.to_csv(OUT / "selected_model_daily_predictions.csv", index=False)
    bt_q.to_csv(OUT / "backtest_with_quantiles.csv", index=False)
    print("SELECTED", frozen["model"], frozen["window"], f"dev WAPE {win.WAPE:.4f}")
    print(summary[summary.stage == "evaluation"].sort_values("WAPE")[["model", "window", "WAPE", "weekly_total_WAPE", "pinball_mean", "coverage_80", "corr_point_actual"]].to_string(index=False))
    print(json.dumps(comps, indent=1))
    print(pd.DataFrame(inv).to_string(index=False))


if __name__ == "__main__":
    main()
