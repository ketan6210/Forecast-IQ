"""Exploratory data analysis for the retail inventory dataset and the S004/P0016 series.

Outputs (experiments/forecast_improvement/eda/):
  eda_summary.json   every number quoted in EDA.md
  *.svg              figures embedded in EDA.md

The raw file goes through the application's own DataValidator, so the data-quality
numbers here are exactly what the product would report for the same upload.

Run: python experiments/forecast_improvement/eda.py
"""
from __future__ import annotations

import json
import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.stattools import acf, adfuller, kpss

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from backend.app.data.validator import DataValidator  # noqa: E402
from svgplot import INK, MUTED, NEUTRAL, SERIES, Chart  # noqa: E402

SOURCE = Path(os.environ.get("RETAIL_CSV", Path.home() / "Downloads/retail_store_inventory.csv"))
OUT = HERE / "eda"
STORE, PRODUCT = "S004", "P0016"
DEV_START = pd.Timestamp("2023-07-18")   # first development forecast day
EVAL_START = pd.Timestamp("2023-10-10")  # first evaluation forecast day
COLUMN_MAP = {
    "Date": "date", "Store ID": "store_id", "Product ID": "product_id",
    "Units Sold": "units_sold", "Price": "price", "Holiday/Promotion": "promotion",
    "Inventory Level": "inventory", "Category": "category", "Region": "region",
    "Competitor Pricing": "competitor_price",
}


def validated_frame(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Map retail columns onto the application schema and run the real validator."""
    f = raw.rename(columns=COLUMN_MAP).copy()
    f["discount"] = pd.to_numeric(f["Discount"]) / 100.0  # percent -> fraction, as the app requires
    cleaned, report = DataValidator().validate(f, "D", external_features=["competitor_price"])
    return cleaned, report.model_dump()


def series_tests(y: np.ndarray) -> dict:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        adf_stat, adf_p, *_ = adfuller(y, autolag="AIC")
        kpss_stat, kpss_p, *_ = kpss(y, regression="c", nlags="auto")
    lb = acorr_ljungbox(y, lags=[7, 14, 28], return_df=True)
    r = acf(y, nlags=60, fft=True)
    return {
        "adf_stat": float(adf_stat), "adf_p": float(adf_p),
        "kpss_stat": float(kpss_stat), "kpss_p_bounded": float(kpss_p),
        "ljung_box": {int(k): {"stat": float(v.lb_stat), "p": float(v.lb_pvalue)} for k, v in lb.iterrows()},
        "acf": [float(v) for v in r],
        "acf_band_95": float(1.96 / np.sqrt(len(y))),
        "acf_lags_outside_band_1_60": int((np.abs(r[1:]) > 1.96 / np.sqrt(len(y))).sum()),
    }


def group_effect(frame: pd.DataFrame, col: str) -> dict:
    groups = {str(k): g.units_sold.to_numpy(float) for k, g in frame.groupby(col)}
    rows = {k: {"n": len(v), "mean": float(v.mean()),
                "ci95": float(1.96 * v.std(ddof=1) / np.sqrt(len(v)))} for k, v in groups.items()}
    h, p = stats.kruskal(*groups.values()) if len(groups) > 1 else (np.nan, np.nan)
    return {"groups": rows, "kruskal_H": float(h), "kruskal_p": float(p)}


def wape_floor(train: np.ndarray, test: np.ndarray | None = None) -> dict:
    """Error of the best constant forecast. For iid demand, nothing beats this in expectation."""
    med = float(np.median(train))
    out = {"median": med, "in_sample_wape_at_median": float(np.abs(train - med).sum() / train.sum())}
    if test is not None:
        out["out_of_sample_wape_at_train_median"] = float(np.abs(test - med).sum() / test.sum())
        out["out_of_sample_wape_at_train_mean"] = float(np.abs(test - train.mean()).sum() / test.sum())
    return out


def main() -> None:
    OUT.mkdir(exist_ok=True)
    raw = pd.read_csv(SOURCE)
    cleaned, report = validated_frame(raw)
    summary: dict = {"source": SOURCE.name, "rows": len(raw), "columns": list(raw.columns)}

    # 1. Data quality ---------------------------------------------------------
    keys = ["store_id", "product_id", "date"]
    spans = cleaned.groupby(["store_id", "product_id"]).date.agg(["min", "max", "nunique"])
    spans["expected"] = (spans["max"] - spans["min"]).dt.days + 1
    summary["quality"] = {
        "validator_status": report["validation_status"],
        "validator_errors": report["errors"],
        "validator_warnings": report["warnings"],
        "nulls_per_column": {c: int(v) for c, v in raw.isna().sum().items()},
        "blank_strings": int(sum((raw[c].astype(str).str.strip() == "").sum() for c in raw.select_dtypes("object"))),
        "exact_duplicate_rows": int(raw.duplicated().sum()),
        "duplicate_store_product_date": int(cleaned.duplicated(keys).sum()),
        "series": int(len(spans)),
        "series_with_missing_dates": int((spans["nunique"] != spans["expected"]).sum()),
        "date_min": str(cleaned.date.min().date()), "date_max": str(cleaned.date.max().date()),
        "days_per_series": sorted(spans["nunique"].unique().tolist()),
        "negative_units": int((raw["Units Sold"] < 0).sum()),
        "zero_units_share": float((raw["Units Sold"] == 0).mean()),
        "nonpositive_price": int((raw["Price"] <= 0).sum()),
    }

    # 2. Provenance -------------------------------------------------------------
    gap = (raw["Demand Forecast"] - raw["Units Sold"]).to_numpy(float)
    ks = stats.kstest(gap, stats.uniform(loc=-10, scale=30).cdf)
    cat_per_product = raw.groupby("Product ID")["Category"].nunique()
    reg_per_store = raw.groupby("Store ID")["Region"].nunique()
    day_counts = raw.groupby(["Store ID", "Product ID", "Date"]).size()
    summary["provenance"] = {
        "demand_forecast_minus_actual": {
            "min": float(gap.min()), "max": float(gap.max()), "mean": float(gap.mean()),
            "std": float(gap.std()), "uniform_-10_20_mean": 5.0, "uniform_-10_20_std": float(30 / np.sqrt(12)),
            "ks_vs_uniform_stat": float(ks.statistic), "ks_vs_uniform_p": float(ks.pvalue),
            "corr_with_actual": float(np.corrcoef(raw["Demand Forecast"], raw["Units Sold"])[0, 1]),
        },
        "products_with_multiple_categories": int((cat_per_product > 1).sum()),
        "products_total": int(len(cat_per_product)),
        "max_categories_for_one_product": int(cat_per_product.max()),
        "stores_with_multiple_regions": int((reg_per_store > 1).sum()),
        "stores_total": int(len(reg_per_store)),
        "rows_per_store_product_day": sorted(day_counts.unique().tolist()),
    }
    ordered = raw.sort_values("Date").groupby(["Store ID", "Product ID"])
    for col, n_values in (("Category", raw["Category"].nunique()), ("Region", raw["Region"].nunique())):
        rate = ordered[col].apply(lambda c: (c != c.shift()).iloc[1:].mean())
        summary["provenance"][f"{col.lower()}_day_to_day_change_rate_median"] = float(rate.median())
        summary["provenance"][f"{col.lower()}_change_rate_if_uniform_random"] = float(1 - 1 / n_values)

    # 3. Censoring: can sales be capped by stock? --------------------------------
    inv, sold = raw["Inventory Level"].to_numpy(float), raw["Units Sold"].to_numpy(float)
    summary["censoring"] = {
        "share_sold_equals_inventory": float((sold == inv).mean()),
        "share_sold_exceeds_inventory": float((sold > inv).mean()),
        "share_sold_within_5pct_of_inventory": float((sold >= 0.95 * inv).mean()),
        "median_sold_to_inventory_ratio": float(np.median(sold / np.maximum(inv, 1))),
        "corr_inventory_vs_sold": float(np.corrcoef(inv, sold)[0, 1]),
        "sold_to_inventory_ratio_quantiles": {str(q): float(np.quantile(sold / np.maximum(inv, 1), q)) for q in (0.1, 0.25, 0.5, 0.75, 0.9)},
    }
    one = raw[(raw["Store ID"] == STORE) & (raw["Product ID"] == PRODUCT)].sort_values("Date")
    i_, u_, o_ = (one[c].to_numpy(float) for c in ("Inventory Level", "Units Sold", "Units Ordered"))
    summary["censoring"]["series"] = {
        "inventory_lag1_acf": float(acf(i_, nlags=1)[1]),
        "corr_inventory_same_day_vs_sold": float(np.corrcoef(i_, u_)[0, 1]),
        "corr_inventory_previous_day_vs_sold": float(np.corrcoef(i_[:-1], u_[1:])[0, 1]),
        # If Inventory Level were a physical stock position: inv_t = inv_(t-1) - sold_(t-1) + received.
        "stock_flow_residual_sd": float(np.std(i_[1:] - i_[:-1] + u_[:-1] - o_[:-1])),
    }

    # 4. The forecast series ----------------------------------------------------
    s = raw[(raw["Store ID"] == STORE) & (raw["Product ID"] == PRODUCT)].copy()
    s["date"] = pd.to_datetime(s["Date"])
    s = s.sort_values("date").reset_index(drop=True)
    s["units_sold"] = s["Units Sold"].astype(float)
    y = s.units_sold.to_numpy()
    pre_dev = s[s.date < DEV_START].units_sold.to_numpy()
    pre_eval = s[s.date < EVAL_START].units_sold.to_numpy()
    eval_y = s[s.date >= EVAL_START].units_sold.to_numpy()
    s["dow"] = s.date.dt.day_name().str[:3]
    s["month"] = s.date.dt.month
    s["discount_level"] = s["Discount"]
    summary["series"] = {
        "store": STORE, "product": PRODUCT, "n": int(len(y)),
        "start": str(s.date.min().date()), "end": str(s.date.max().date()),
        "mean": float(y.mean()), "median": float(np.median(y)), "std": float(y.std(ddof=1)),
        "cv": float(y.std(ddof=1) / y.mean()), "min": float(y.min()), "max": float(y.max()),
        "variance_to_mean": float(y.var(ddof=1) / y.mean()),
        "skew": float(stats.skew(y)), "kurtosis_excess": float(stats.kurtosis(y)),
        "quantiles": {str(q): float(np.quantile(y, q)) for q in (0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95)},
        "tests": series_tests(y),
        "linear_trend_units_per_year": float(np.polyfit(np.arange(len(y)), y, 1)[0] * 365),
        "trend_spearman_p": float(stats.spearmanr(np.arange(len(y)), y).pvalue),
        "dow": group_effect(s, "dow"),
        "month": group_effect(s, "month"),
        "promotion": group_effect(s, "Holiday/Promotion"),
        "discount": group_effect(s, "discount_level"),
        "weather": group_effect(s, "Weather Condition"),
        "seasonality_column": group_effect(s, "Seasonality"),
        "spearman_price": dict(zip(["rho", "p"], map(float, stats.spearmanr(s.Price, y)))),
        "spearman_competitor_price": dict(zip(["rho", "p"], map(float, stats.spearmanr(s["Competitor Pricing"], y)))),
        "spearman_yesterday": dict(zip(["rho", "p"], map(float, stats.spearmanr(y[:-1], y[1:])))),
        "wape_floor_pre_development": wape_floor(pre_dev),
        "wape_floor_pre_eval_to_eval": wape_floor(pre_eval, eval_y) | {"train_mean": float(pre_eval.mean())},
    }

    # 5. Is the whole catalog like this? ----------------------------------------
    rows = []
    for (st, pr), g in raw.groupby(["Store ID", "Product ID"]):
        g = g.sort_values("Date")
        v = g["Units Sold"].to_numpy(float)
        lb = acorr_ljungbox(v, lags=[14], return_df=True).lb_pvalue.iloc[0]
        promo = stats.mannwhitneyu(v[g["Holiday/Promotion"] == 1], v[g["Holiday/Promotion"] == 0]).pvalue
        dow = stats.kruskal(*[v[g["Date"].map(lambda d: pd.Timestamp(d).dayofweek).to_numpy() == k] for k in range(7)]).pvalue
        rows.append({"store": st, "product": pr, "mean": v.mean(), "cv": v.std(ddof=1) / v.mean(),
                     "lag1_acf": float(acf(v, nlags=1)[1]), "lag7_acf": float(acf(v, nlags=7)[7]),
                     "ljung_box_14_p": float(lb), "promo_mwu_p": float(promo), "dow_kruskal_p": float(dow),
                     "spearman_price": float(stats.spearmanr(g.Price, v)[0])})
    cat = pd.DataFrame(rows)
    cat.to_csv(OUT / "per_series_diagnostics.csv", index=False)
    summary["catalog"] = {
        "series": len(cat),
        "share_ljung_box_14_p_below_05": float((cat.ljung_box_14_p < 0.05).mean()),
        "share_promo_p_below_05": float((cat.promo_mwu_p < 0.05).mean()),
        "share_dow_p_below_05": float((cat.dow_kruskal_p < 0.05).mean()),
        "expected_share_under_null": 0.05,
        "lag1_acf_median": float(cat.lag1_acf.median()), "lag1_acf_max_abs": float(cat.lag1_acf.abs().max()),
        "lag7_acf_median": float(cat.lag7_acf.median()),
        "cv_median": float(cat.cv.median()),
        "spearman_price_median": float(cat.spearman_price.median()),
    }
    (OUT / "eda_summary.json").write_text(json.dumps(summary, indent=2))
    figures(s, summary, gap)
    print(json.dumps({k: summary[k] for k in ("quality", "provenance", "censoring", "catalog")}, indent=1))


def figures(s: pd.DataFrame, summary: dict, gap: np.ndarray) -> None:
    y = s.units_sold.to_numpy()
    n = len(y)
    xs = list(range(n))
    roll = pd.Series(y).rolling(28).mean().to_numpy()
    month_starts = [i for i, d in enumerate(s.date) if d.day == 1 and d.month in (1, 4, 7, 10)]
    labels = [s.date.iloc[i].strftime("%b %Y") for i in month_starts]

    c = Chart("S004 / P0016 daily units sold, Jan 2022 – Jan 2024",
              "No trend and no visible seasonality; the 28-day mean stays near the overall mean",
              ylabel="Units sold per day")
    c.set_scales(0, n - 1, 0, max(y), xticks=month_starts, xticklabels=labels)
    dev0 = int(np.argmax(s.date >= DEV_START))
    ev0 = int(np.argmax(s.date >= EVAL_START))
    c.vspan(dev0, ev0, "Development")
    c.vspan(ev0, n - 1, "Evaluation")
    c.line(xs, y, NEUTRAL, "Daily units", width=1)
    ok = [i for i in xs if not np.isnan(roll[i])]
    c.line(ok, roll[ok], SERIES[0], "28-day rolling mean", width=2)
    c.save(OUT / "series.svg")

    t = summary["series"]["tests"]
    r = t["acf"][1:]
    c = Chart("Autocorrelation of daily demand, lags 1–60",
              f"Dashed lines: ±1.96/√n white-noise band. {t['acf_lags_outside_band_1_60']} of 60 lags fall outside it (≈3 expected by chance)",
              xlabel="Lag (days)", ylabel="Autocorrelation")
    band = t["acf_band_95"]
    c.set_scales(0.5, 60.5, -0.2, 0.2, yticks=[-0.2, -0.1, 0, 0.1, 0.2], xticks=[1, 7, 14, 21, 28, 35, 42, 49, 56])
    c.bars(list(range(1, 61)), r, SERIES[0], 0.6, tips=[f"lag {i}: {v:.3f}" for i, v in enumerate(r, 1)])
    c.hline(band)
    c.hline(-band)
    c.save(OUT / "acf.svg")

    d = summary["series"]["dow"]["groups"]
    order = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    means = [d[k]["mean"] for k in order]
    ci = [d[k]["ci95"] for k in order]
    c = Chart("Mean units sold by day of week, with 95% confidence intervals",
              f"Kruskal–Wallis p = {summary['series']['dow']['kruskal_p']:.2f}: no detectable weekday pattern",
              ylabel="Mean units per day")
    c.set_scales(-0.5, 6.5, 0, max(m + e for m, e in zip(means, ci)), xticks=list(range(7)), xticklabels=order)
    c.bars(list(range(7)), means, SERIES[0], 0.6, tips=[f"{k}: {m:.1f} ± {e:.1f} (n={d[k]['n']})" for k, m, e in zip(order, means, ci)])
    c.errorbars(list(range(7)), [m - e for m, e in zip(means, ci)], [m + e for m, e in zip(means, ci)])
    c.save(OUT / "day_of_week.svg")

    edges = np.arange(0, max(y) + 25, 25)
    counts, _ = np.histogram(y, edges)
    mids = (edges[:-1] + edges[1:]) / 2
    c = Chart("Distribution of daily units sold",
              f"Mean {y.mean():.0f}, median {np.median(y):.0f}, CV {summary['series']['cv']:.2f}. Wide and right-skewed: a point forecast will miss by a lot on most days",
              xlabel="Units sold per day (25-unit bins)", ylabel="Days")
    c.set_scales(0, edges[-1], 0, counts.max(), xticks=list(range(0, int(edges[-1]) + 1, 100)))
    c.bars(list(mids), list(counts), SERIES[0], 25, tips=[f"{int(a)}–{int(b)}: {k} days" for a, b, k in zip(edges[:-1], edges[1:], counts)])
    c.hline(0, MUTED, "")
    c.save(OUT / "distribution.svg")

    edges = np.arange(-12, 23, 1.0)
    counts, _ = np.histogram(gap, edges)
    mids = (edges[:-1] + edges[1:]) / 2
    expected = len(gap) / 30
    c = Chart("Supplied ‘Demand Forecast’ minus actual units sold, all 73,100 rows",
              "Flat between −10 and +20 and empty outside: the column looks like actual demand plus uniform noise",
              xlabel="Demand Forecast − Units Sold (1-unit bins)", ylabel="Rows")
    c.set_scales(-12, 22, 0, max(counts.max(), expected) * 1.05, xticks=list(range(-10, 21, 5)))
    c.bars(list(mids), list(counts), SERIES[0], 1.0, label="Observed rows",
           tips=[f"[{a:.0f}, {b:.0f}): {k:,} rows" for a, b, k in zip(edges[:-1], edges[1:], counts)])
    c.hline(expected, SERIES[1], "5 3", label="Uniform(−10, 20) expectation", width=2)
    c.save(OUT / "demand_forecast_column.svg")


if __name__ == "__main__":
    main()
