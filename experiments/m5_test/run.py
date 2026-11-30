"""Reproducible sampled M5 rolling-origin test for ForecastIQ models."""
from __future__ import annotations

import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
M5 = Path("/Users/ketan/Downloads/m5-forecasting-accuracy")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments/cross_dataset"))

from run_experiments import fit_predict as app_fit_predict  # noqa: E402

SEED = 20261126
HORIZON = 28
TRAIN_DAYS = 365
MODELS = ["naive", "seasonal_naive", "moving_average", "ets", "lightgbm", "xgboost"]
ORIGIN_ENDS = [1941 - 4 * HORIZON, 1941 - 3 * HORIZON,
               1941 - 2 * HORIZON, 1941 - HORIZON]


def load_sample() -> tuple[list[tuple[str, str, pd.DataFrame]], dict]:
    sales_path = M5 / "sales_train_evaluation.csv"
    calendar = pd.read_csv(M5 / "calendar.csv", usecols=["date", "d", "wm_yr_wk"])
    calendar["date"] = pd.to_datetime(calendar["date"])
    day_cols = [f"d_{i}" for i in range(1, 1942)]
    meta = ["id", "item_id", "cat_id", "store_id", "state_id"]
    raw = pd.read_csv(sales_path, usecols=meta + day_cols)

    # One active item in every store/category cell. Cohort selection uses only the
    # 90 days before the first development origin, never a scored holdout day.
    first_origin_end = ORIGIN_ENDS[0]
    recent = raw[[f"d_{i}" for i in range(first_origin_end - 89, first_origin_end + 1)]].sum(axis=1)
    chosen_idx = (raw.assign(recent_90=recent)
                    .sort_values(["store_id", "cat_id", "recent_90", "item_id"],
                                 ascending=[True, True, False, True])
                    .groupby(["store_id", "cat_id"], sort=True).head(1).index)
    selected = raw.loc[chosen_idx].sort_values(["store_id", "cat_id"]).reset_index(drop=True)
    date_map = calendar.set_index("d")["date"]
    tasks = []
    for row in selected.itertuples(index=False):
        values = np.asarray([getattr(row, f"d_{i}") for i in range(1, 1942)], dtype=float)
        frame = pd.DataFrame({
            "date": [date_map[f"d_{i}"] for i in range(1, 1942)],
            "units_sold": values,
            "store_id": row.store_id,
            "product_id": row.item_id,
            "price": np.nan,
        })
        tasks.append((row.store_id, row.item_id, row.cat_id, frame))
    info = {
        "source_rows": int(len(raw)), "days": 1941, "sample_series": len(tasks),
        "selection": "highest prior-90-day volume item within each store/category cell, ending before the first forecast origin",
        "stores": int(selected.store_id.nunique()), "categories": int(selected.cat_id.nunique()),
        "first_date": str(calendar.date.min().date()), "last_date": str(date_map["d_1941"].date()),
    }
    return tasks, info


def predict(model: str, hist: pd.DataFrame) -> np.ndarray:
    if model == "naive":
        return np.repeat(float(hist.units_sold.iloc[-1]), HORIZON)
    if model == "seasonal_naive":
        return np.resize(hist.units_sold.tail(7).to_numpy(float), HORIZON)
    if model == "moving_average":
        return np.repeat(float(hist.units_sold.tail(28).mean()), HORIZON)
    _, values, _ = app_fit_predict(model, hist, HORIZON)
    return np.maximum(0.0, np.asarray(values, dtype=float))


def evaluate_one(task: tuple[str, str, str, pd.DataFrame]) -> list[dict]:
    store, item, category, frame = task
    rows = []
    for fold, end in enumerate(ORIGIN_ENDS, 1):
        hist = frame.iloc[max(0, end - TRAIN_DAYS):end].copy()
        actual = frame.iloc[end:end + HORIZON].copy()
        for model in MODELS:
            started = time.perf_counter()
            try:
                forecast = predict(model, hist)
                error = actual.units_sold.to_numpy(float) - forecast
                for lead, (date, observed, estimate, residual) in enumerate(
                    zip(actual.date, actual.units_sold, forecast, error), 1
                ):
                    rows.append({
                        "store_id": store, "item_id": item, "category": category,
                        "fold": fold, "stage": "development" if fold <= 2 else "evaluation",
                        "origin": str(actual.date.iloc[0].date()), "date": str(date.date()),
                        "lead": lead, "model": model, "actual": float(observed),
                        "prediction": float(estimate), "residual": float(residual),
                        "seconds": time.perf_counter() - started,
                    })
            except Exception as exc:
                rows.append({"store_id": store, "item_id": item, "category": category,
                             "fold": fold, "stage": "development" if fold <= 2 else "evaluation",
                             "model": model, "error": str(exc)})
    return rows


def metrics(group: pd.DataFrame) -> dict:
    actual = group.actual.to_numpy(float)
    pred = group.prediction.to_numpy(float)
    err = actual - pred
    denom = np.abs(actual).sum()
    return {
        "series": int(group[["store_id", "item_id"]].drop_duplicates().shape[0]),
        "days": int(len(group)),
        "WAPE": float(np.abs(err).sum() / denom) if denom else None,
        "MAE": float(np.abs(err).mean()),
        "RMSE": float(np.sqrt(np.mean(err ** 2))),
        "bias_prediction_minus_actual": float(-err.mean()),
        "actual_units": float(actual.sum()), "predicted_units": float(pred.sum()),
    }


def main() -> None:
    HERE.mkdir(parents=True, exist_ok=True)
    tasks, info = load_sample()
    protocol = {
        "dataset": "M5 Forecasting Accuracy", "seed": SEED, "horizon_days": HORIZON,
        "training_window_days": TRAIN_DAYS, "models": MODELS,
        "split": "four consecutive 28-day origins; first two development, last two frozen evaluation",
        "sample": info,
        "limitations": [
            "30 active series are a stratified diagnostic sample, not the full 30,490-series M5 score.",
            "Selection favors active items, so results do not represent intermittent/low-volume SKUs.",
            "M5 official WRMSSE and hierarchy aggregation are outside this diagnostic.",
            "Calendar and price files were inspected, but this run tests the app's demand/calendar models; it does not use future price/event covariates.",
        ],
    }
    (HERE / "protocol.json").write_text(json.dumps(protocol, indent=2))
    with ProcessPoolExecutor(max_workers=4) as pool:
        nested = list(pool.map(evaluate_one, tasks))
    raw = pd.DataFrame([row for part in nested for row in part])
    errors = raw[raw.error.notna()] if "error" in raw else pd.DataFrame()
    valid = raw[raw.error.isna()].copy() if "error" in raw else raw
    valid.to_csv(HERE / "daily_predictions.csv", index=False)
    if not errors.empty:
        errors.to_csv(HERE / "errors.csv", index=False)
    summaries = []
    for (stage, model), group in valid.groupby(["stage", "model"]):
        summaries.append({"stage": stage, "model": model, **metrics(group)})
    summary = pd.DataFrame(summaries).sort_values(["stage", "WAPE"])
    summary.to_csv(HERE / "model_summary.csv", index=False)
    development = summary[summary.stage == "development"].sort_values(["WAPE", "model"])
    winner = str(development.iloc[0].model)
    frozen = {"selected_model": winner, "development_metrics": development.iloc[0].to_dict()}
    (HERE / "frozen_selection.json").write_text(json.dumps(frozen, indent=2))
    evaluation = summary[summary.stage == "evaluation"].copy()
    baseline_wape = float(evaluation.loc[evaluation.model == "seasonal_naive", "WAPE"].iloc[0])
    evaluation["relative_WAPE_improvement_vs_seasonal_naive"] = (
        baseline_wape - evaluation.WAPE) / baseline_wape
    evaluation.to_csv(HERE / "evaluation_results.csv", index=False)
    print(json.dumps(info, indent=2))
    print("SELECTED ON DEVELOPMENT:", winner)
    print(evaluation.sort_values("WAPE").to_string(index=False))
    print("ERROR ROWS:", len(errors))


if __name__ == "__main__":
    main()
