"""Figures and Markdown tables for the v2 report, generated from results/ only.

Run after run.py:  python experiments/forecast_improvement/report_figures.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from svgplot import INK, MUTED, NEUTRAL, SERIES, Chart

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
FIG = HERE / "figures"
YELLOW = "#f2a600"
LABEL = {"train_median": "Training median", "train_mean": "Training mean", "ets": "ETS",
         "moving_average": "7-day moving average", "naive": "Naive (yesterday)",
         "seasonal_naive": "Seasonal naive (last week)", "xgboost": "XGBoost", "lightgbm": "LightGBM",
         "lgb_basic": "LightGBM, lags only", "lgb_external": "LightGBM + price/promo"}


def pct(v: float, d: int = 1) -> str:
    return f"{100 * v:.{d}f}%"


def load():
    s = pd.read_csv(RES / "model_window_summary.csv")
    s["window"] = s.window.astype(str)
    bt = pd.read_csv(RES / "backtest_with_quantiles.csv", parse_dates=["date", "origin"])
    bt["window"] = bt.window.astype(int)
    frozen = json.loads((RES / "frozen_selection.json").read_text())
    comps = json.loads((RES / "paired_comparisons.json").read_text())
    inv = json.loads((RES / "inventory_replay.json").read_text())
    frontier = pd.read_csv(RES / "inventory_frontier.csv")
    eda = json.loads((HERE / "eda/eda_summary.json").read_text())
    return s, bt, frozen, comps, inv, frontier, eda


def per_model_dev_choice(s: pd.DataFrame) -> pd.DataFrame:
    """For each model family, the window it would pick on development, with its evaluation score."""
    dev = s[s.stage == "development"].sort_values(["WAPE", "window"]).groupby("model").head(1)
    ev = s[s.stage == "evaluation"].set_index(["model", "window"])
    rows = []
    for r in dev.itertuples():
        e = ev.loc[(r.model, r.window)]
        rows.append(dict(model=r.model, window=r.window, dev_WAPE=r.WAPE, eval_WAPE=e.WAPE,
                         eval_weekly=e.weekly_total_WAPE, eval_MASE=e.MASE, eval_bias=e.bias,
                         eval_pinball=e.pinball_mean, eval_cov=e.coverage_80, eval_width=e.mean_width,
                         eval_corr=e.corr_point_actual, eval_point_std=e.point_std))
    return pd.DataFrame(rows).sort_values("eval_WAPE").reset_index(drop=True)


def fig_forecast(bt: pd.DataFrame, frozen: dict, floor: float) -> None:
    w = 0 if frozen["window"] == "all" else int(frozen["window"])
    ev = bt[bt.stage == "evaluation"]
    sel = ev[(ev.model == frozen["model"]) & (ev.window == w)].sort_values("date")
    xgb = ev[(ev.model == "xgboost") & (ev.window == 365)].sort_values("date")
    ets = ev[(ev.model == "ets") & (ev.window == 0)].sort_values("date")
    xs = list(range(len(sel)))
    ticks = [i for i, d in enumerate(sel.date) if d.day in (1, 15)]
    c = Chart("Evaluation period, Oct 10 2023 – Jan 1 2024: actual demand vs forecasts",
              "The most accurate forecasts are almost flat. Shaded band: selected model's calibrated P10–P90 (81% of days inside)",
              width=860, height=360, ylabel="Units per day")
    c.set_scales(0, len(xs) - 1, 0, max(sel.actual.max(), sel.p90.max()), xticks=ticks,
                 xticklabels=[d.strftime("%b %d") for d in sel.date.iloc[ticks]])
    c.band(xs, sel.p10.tolist(), sel.p90.tolist(), label="Selected P10–P90")
    c.line(xs, sel.actual.tolist(), NEUTRAL, "Actual", width=1.5,
           tips=[f"{d:%a %b %d}: actual {a:.0f}" for d, a in zip(sel.date, sel.actual)])
    c.line(xs, xgb.point.tolist(), SERIES[1], "XGBoost/365 (v1 pick)", width=2)
    c.line(xs, ets.point.tolist(), SERIES[2], "ETS/all", width=2)
    c.line(xs, sel.point.tolist(), SERIES[0], f"{LABEL[frozen['model']]} (selected)", width=2.5,
           tips=[f"{d:%b %d}: P10 {a:.0f} · P50 {b:.0f} · P90 {e:.0f}" for d, a, b, e in zip(sel.date, sel.p10, sel.p50, sel.p90)])
    c.save(FIG / "forecast_vs_actual.svg")


def fig_weekly(bt: pd.DataFrame, frozen: dict) -> None:
    w = 0 if frozen["window"] == "all" else int(frozen["window"])
    ev = bt[bt.stage == "evaluation"]
    def wk(m, win):
        g = ev[(ev.model == m) & (ev.window == win)]
        return g.groupby("week").agg(actual=("actual", "sum"), point=("point", "sum"), start=("date", "min"))
    sel, xgb, ma = wk(frozen["model"], w), wk("xgboost", 365), wk("moving_average", 0)
    xs = list(range(len(sel)))
    c = Chart("Weekly totals in the evaluation period",
              "Bars: actual units per week. Daily misses partly cancel inside a week, so weekly error is roughly a third of daily error",
              width=860, height=340, ylabel="Units per week")
    c.set_scales(-0.6, len(xs) - 0.4, 0, max(sel.actual.max(), xgb.point.max(), ma.point.max()) * 1.05,
                 xticks=xs, xticklabels=[d.strftime("%b %d") for d in sel.start])
    c.bars(xs, sel.actual.tolist(), "#d4d4d4", 0.7, label="Actual",
           tips=[f"Week of {d:%b %d}: {a:.0f} units" for d, a in zip(sel.start, sel.actual)])
    c.line(xs, ma.point.tolist(), SERIES[2], "7-day moving average × 7", width=2)
    c.line(xs, xgb.point.tolist(), SERIES[1], "XGBoost/365", width=2)
    c.line(xs, sel.point.tolist(), SERIES[0], LABEL[frozen["model"]], width=2.5)
    c.dots(xs, sel.point.tolist(), SERIES[0], r=4,
           tips=[f"Week of {d:%b %d}: forecast {p:.0f}, actual {a:.0f}" for d, p, a in zip(sel.start, sel.point, sel.actual)])
    c.save(FIG / "weekly_totals.svg")


def fig_models(table: pd.DataFrame, floor: float) -> None:
    order = table.sort_values("eval_WAPE")
    xs = list(range(len(order)))
    c = Chart("Daily WAPE by model, each at the training window it picks on development weeks",
              f"Dashed line: {pct(floor)}, the evaluation WAPE of a constant equal to the pre-evaluation mean. Lower is better",
              width=860, height=360, ylabel="Daily WAPE (%)")
    vals = list(100 * order.dev_WAPE) + list(100 * order.eval_WAPE)
    c.set_scales(-0.6, len(xs) - 0.4, 50, max(vals) + 2, yticks=[50, 60, 70, 80, 90], xticks=xs,
                 xticklabels=[LABEL[m].replace("Seasonal naive (last week)", "Seasonal naive").replace("LightGBM + price/promo", "LGBM + promo").replace("LightGBM, lags only", "LGBM lags").replace("7-day moving average", "Moving avg").replace("Naive (yesterday)", "Naive").replace("Training ", "Train ") for m in order.model])
    c.hline(100 * floor, MUTED, "5 4")
    c.dots([x - 0.12 for x in xs], list(100 * order.dev_WAPE), SERIES[1], "Development", r=5,
           tips=[f"{LABEL[m]}/{w}: development {pct(v)}" for m, w, v in zip(order.model, order.window, order.dev_WAPE)])
    c.dots([x + 0.12 for x in xs], list(100 * order.eval_WAPE), SERIES[0], "Evaluation", r=5,
           tips=[f"{LABEL[m]}/{w}: evaluation {pct(v)}" for m, w, v in zip(order.model, order.window, order.eval_WAPE)])
    c.save(FIG / "model_wape.svg")


def fig_frontier(frontier: pd.DataFrame) -> list[dict]:
    show = [("train_median/all", SERIES[0]), ("ets/all", SERIES[1]), ("moving_average/all", SERIES[2]), ("xgboost/365", YELLOW)]
    c = Chart("Inventory frontier: average stock carried vs demand filled",
              "84-day continuous replay, 300-unit start, 3-day lead time. Each point is one service target, 50% to 99.5%. Up and left is better",
              width=860, height=380, xlabel="Average units on hand", ylabel="Fill rate after first receipt (%)")
    c.set_scales(350, 1700, 85, 100, yticks=[85, 90, 95, 100], xticks=list(range(400, 1701, 200)))
    needed = []
    for policy, color in show:
        g = frontier[frontier.policy == policy].sort_values("average_stock")
        c.line(g.average_stock.tolist(), list(100 * g.fill_rate_after_first_receipt), color, policy, width=2)
        c.dots(g.average_stock.tolist(), list(100 * g.fill_rate_after_first_receipt), color, r=4,
               tips=[f"{policy} · target {t:.1%}: fill {f:.2%}, avg stock {a:.0f}" for t, f, a in
                     zip(g.service_target, g.fill_rate_after_first_receipt, g.average_stock)])
    for policy in frontier.policy.unique():
        g = frontier[frontier.policy == policy].sort_values("average_stock")
        for target in (0.98, 0.99):
            ok = g[g.fill_rate_after_first_receipt >= target]
            needed.append(dict(policy=policy, fill_target=target,
                               min_average_stock=float(ok.average_stock.min()) if len(ok) else None))
    c.save(FIG / "inventory_frontier.svg")
    return needed


def tables(s, table, frozen, comps, inv, needed, eda) -> str:
    out = ["<!-- generated by report_figures.py; do not edit by hand -->", "",
           "### Per-model result at the development-chosen window", "",
           "| Model | Window | Dev WAPE | Eval WAPE | Eval weekly WAPE | MASE | Bias (u/day) | Mean pinball | P10–P90 coverage | Corr(forecast, actual) |",
           "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in table.itertuples():
        corr = "n/a (constant)" if r.eval_point_std < 1 else f"{r.eval_corr:+.2f}"
        out.append(f"| {LABEL[r.model]} | {r.window} | {pct(r.dev_WAPE)} | {pct(r.eval_WAPE)} | {pct(r.eval_weekly)} | "
                   f"{r.eval_MASE:.2f} | {r.eval_bias:+.1f} | {r.eval_pinball:.1f} | {pct(r.eval_cov, 0)} | {corr} |")
    out += ["", "### Paired comparisons, evaluation weeks (positive = selected model better)", "",
            "| Comparator | WAPE change (pp) | Weeks selected better | Block-bootstrap 95% | Sign-flip p | Holm p |",
            "|---|---:|---:|---:|---:|---:|"]
    for c in comps:
        lo, hi = c["block_bootstrap_95"]
        out.append(f"| {c['comparator']} | {c['WAPE_improvement_pp']:+.2f} | {c['weeks_chosen_better']}/{c['weeks']} | "
                   f"{lo:+.1f} to {hi:+.1f} | {c['sign_flip_p']:.3f} | {c['holm_p']:.3f} |")
    out += ["", "### Inventory replay at a 95% service target", "",
            "| Policy | Fill rate | Fill after first receipt | Lost units | Avg stock | Ending stock | Orders |",
            "|---|---:|---:|---:|---:|---:|---:|"]
    for r in inv:
        out.append(f"| {r['policy']} | {pct(r['fill_rate'])} | {pct(r['fill_rate_after_first_receipt'])} | {r['lost_units']:.0f} | "
                   f"{r['average_stock']:.0f} | {r['ending_stock']:.0f} | {r['orders']} |")
    out += ["", "### Stock needed to reach a fill rate (after first receipt)", "",
            "| Policy | Avg stock for ≥98% | Avg stock for ≥99% |", "|---|---:|---:|"]
    nd = pd.DataFrame(needed).pivot(index="policy", columns="fill_target", values="min_average_stock")
    for p, r in nd.sort_values(0.99, na_position="last").iterrows():
        f = lambda v: "not reached" if pd.isna(v) else f"{v:.0f}"
        out.append(f"| {p} | {f(r[0.98])} | {f(r[0.99])} |")
    out += ["", "### All configurations, evaluation weeks", "",
            "| Model | Window | WAPE | MAE | RMSE | Weekly WAPE | Mean pinball | Coverage | Calibration (weeks, P50) |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    ev = s[s.stage == "evaluation"].sort_values("WAPE")
    for r in ev.itertuples():
        out.append(f"| {LABEL[r.model]} | {r.window} | {pct(r.WAPE, 2)} | {r.MAE:.1f} | {r.RMSE:.1f} | {pct(r.weekly_total_WAPE)} | "
                   f"{r.pinball_mean:.1f} | {pct(r.coverage_80, 0)} | {r.cal_weeks}, {r.cal_mode} |")
    return "\n".join(out) + "\n"


def main() -> None:
    FIG.mkdir(exist_ok=True)
    s, bt, frozen, comps, inv, frontier, eda = load()
    floor = eda["series"]["wape_floor_pre_eval_to_eval"]["out_of_sample_wape_at_train_mean"]
    table = per_model_dev_choice(s)
    fig_forecast(bt, frozen, floor)
    fig_weekly(bt, frozen)
    fig_models(table, floor)
    needed = fig_frontier(frontier)
    (RES / "tables.md").write_text(tables(s, table, frozen, comps, inv, needed, eda))
    print((RES / "tables.md").read_text()[:6000])


if __name__ == "__main__":
    main()
