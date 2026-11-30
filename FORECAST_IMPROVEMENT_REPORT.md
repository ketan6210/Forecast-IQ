# Forecasting S004 / P0016: what's achievable, and why

*Rolling-origin backtest, v2 (Nov 26, 2026). Retrospective re-analysis; see [Disclosures](#disclosures).*

## Key findings

- **Daily demand here is unpredictable beyond its level.** It is stationary white noise: Ljung–Box p = 0.78 at lag 14, and no weekday, promotion, price or weather effect. The whole 100-series catalogue looks the same. The dataset also shows clear signs of being synthetic ([EDA](experiments/forecast_improvement/EDA.md)).
- **So the best forecast is roughly a constant.** A constant at the pre-evaluation mean scores **56.9% daily WAPE** on the evaluation weeks. The best of 31 model/window configurations (training-history mean, 56.89%) matches it to within 0.02 points. ETS is 57.0%, XGBoost 61.2%, LightGBM 60.3–68.4%, naive 76.2%.
- **The development-selected model is the training-history median: 57.9% daily WAPE and 19.4% weekly-total WAPE.** It doesn't differ significantly from ETS, the training mean or the moving average. It beats naive by 18.3 points (sign-flip p = 0.027; Holm-adjusted p = 0.11 across four comparisons, with 12 weeks of evidence).
- **The uncertainty intervals are now calibrated.** P10–P90 covers 81.0% of evaluation days against a nominal 80%, with 9.5% of days below and 9.5% above. In v1 it covered 86.9%, P10 was clipped to 0 on 45 of 84 days, and calibration flipped the P50 bias from +20 to −20 units/day.
- **Recommendation:** plan from **weekly totals with calibrated intervals**, use a level forecast (mean, median or ETS) as the production default, and keep tree models as challengers only if real data shows structure. Daily accuracy won't get meaningfully below ~57% on this data, because the limit comes from the data, not the model.

## 1. Data: quality, handling, provenance

Full detail with figures is in **[EDA.md](experiments/forecast_improvement/EDA.md)**. In brief:

| | |
|---|---|
| Quality | 73,100 rows, 100 series × 731 days. **0 nulls, 0 duplicates, 0 missing dates, 0 invalid values.** The application validator returns PASS |
| Missing-data policy | Missing days are flagged and **stop the run**. They are never zero-filled or interpolated unless the user explicitly chooses zero. Price is forward-filled within a series only; nothing is back-filled. Feature nulls are filled with the training-window median. With this file, none of these rules were triggered |
| Leakage guards | Windows are cut by calendar date and every origin is checked: training data ends before the origin. Every lag and rolling feature is shifted ≥ 1 day. Residuals for intervals come only from earlier forecast weeks (unit-tested) |
| Provenance | `Demand Forecast` = actual + Uniform(−10, 20) (KS p = 0.46). `Inventory Level` isn't a stock balance, and sales are a uniform fraction of same-day inventory. Category and region are re-drawn at random each day. **Excluded as features:** `Demand Forecast` and same-day `Inventory Level` would leak the answer |

![Daily demand](experiments/forecast_improvement/eda/series.svg)

## 2. Experiment design

| | |
|---|---|
| Series | Store S004, product P0016, daily, 2022-01-01 to 2024-01-01 |
| Rolling origins | 36 non-overlapping 7-day forecast weeks. **Warm-up** (weeks 1–12, 2023-04-25 to 07-17): residuals for interval calibration only. **Development** (12 weeks, 07-18 to 10-09): choose model, window and calibration. **Evaluation** (12 weeks, 2023-10-10 to 2024-01-01): scored once with the frozen choice |
| Candidates (31) | Naive, seasonal naive, 7-day moving average (these need only the last 7 days), plus training mean, training median, ETS, LightGBM (lags + rolling stats), LightGBM (lags only), LightGBM + lagged price/discount/promo/competitor price, and XGBoost, each with 90 / 180 / 365-day / all-history windows |
| Forecasting | Fit once per origin and forecast 7 days ahead. Tree models are recursive and hold future covariates at their last known value |
| Selection | Lowest pooled **development** daily WAPE |
| Intervals | Empirical quantiles of the configuration's own residuals from the previous K ∈ {4, 8, 12} weeks. P50 is either the point forecast or shifted by the median residual. Both choices are made per configuration on development mean pinball loss |
| Metrics | WAPE, MAE, RMSE, MASE (scale: seasonal-naive MAE before development = 124.2), bias, weekly-total WAPE, pinball loss at P10/P50/P90, coverage, interval width |
| Inference | Paired on the 12 evaluation weeks: **exact sign-flip test** (all 4,096 sign patterns), Holm-adjusted across 4 pre-specified comparators, plus a circular 2-week block-bootstrap 95% interval |

## 3. Results

![WAPE by model](experiments/forecast_improvement/figures/model_wape.svg)

Each model is shown at the training window it picks on development weeks, so no window is chosen with hindsight:

| Model | Window | Dev WAPE | Eval WAPE | Eval weekly WAPE | MASE | Bias (u/day) | Mean pinball | P10–P90 coverage | Corr(forecast, actual) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Training mean | all | 64.7% | 56.9% | 19.1% | 0.65 | +2.6 | 23.8 | 81% | n/a (constant) |
| ETS | 180 | 65.8% | 57.1% | 20.1% | 0.65 | −0.1 | 24.2 | 82% | −0.18 |
| **Training median (selected)** | all | 63.3% | 57.9% | 19.4% | 0.66 | −18.3 | 24.1 | 81% | n/a (constant) |
| 7-day moving average | – | 69.9% | 59.9% | 27.0% | 0.68 | −1.6 | 25.6 | 75% | −0.02 |
| XGBoost | 365 | 65.8% | 61.2% | 23.4% | 0.69 | +20.5 | 25.5 | 82% | −0.10 |
| LightGBM, lags only | all | 66.4% | 62.4% | 20.3% | 0.71 | +10.1 | 27.2 | 71% | −0.23 |
| LightGBM + price/promo | 365 | 67.3% | 62.7% | 24.0% | 0.71 | +22.1 | 25.7 | 80% | −0.10 |
| LightGBM | 365 | 68.2% | 64.3% | 29.1% | 0.73 | +25.8 | 26.5 | 80% | −0.16 |
| Naive (yesterday) | – | 68.7% | 76.2% | 55.7% | 0.86 | −4.2 | 33.5 | 73% | −0.04 |
| Seasonal naive (last week) | – | 82.6% | 85.6% | 27.0% | 0.97 | −1.6 | 35.4 | 73% | −0.20 |

All 31 configurations, with MAE, RMSE and calibration settings: [`results/tables.md`](experiments/forecast_improvement/results/tables.md) and [`results/model_window_summary.csv`](experiments/forecast_improvement/results/model_window_summary.csv).

**How to read this:**

- **Within the same weeks, the ranking holds:** level forecasts (mean, median, ETS) beat moving average, which beats the tree models, which beat naive. Development WAPE is higher than evaluation WAPE for *every* model because development weeks were harder (worst development week 173% for the mean vs 86% in evaluation). Compare models within a period, not across periods.
- **The median won development and the mean won evaluation.** For absolute error the median is the theoretically right constant, and the 1-point gap between them is within noise (block-bootstrap interval −3.2 to +1.6 points). The median's −18 units/day bias is expected: demand is right-skewed, so the median sits below the mean. That's why it trails the mean slightly on weekly totals.
- **The tree models learn noise.** Their forecasts move from day to day, but the correlation with actual demand is −0.10 for XGBoost/365. Adding price and promotion features doesn't help, consistent with the EDA finding of no price or promotion effect.
- **MASE < 1 for every level model** means they beat seasonal naive. That's a low bar here, because last week has no information about this week.

![Forecast vs actual](experiments/forecast_improvement/figures/forecast_vs_actual.svg)

### Daily vs weekly

![Weekly totals](experiments/forecast_improvement/figures/weekly_totals.svg)

Daily misses largely cancel within a week, so weekly-total WAPE is about a third of daily WAPE: **19.4%** for the selected model and 19.1% for the training mean. Weekly totals are the forecast to buy against. Daily stockout risk is handled by safety stock, not by trying to predict which day demand arrives.

### Is the selected model better than the alternatives?

Paired over the 12 evaluation weeks. A positive number means the selected model (training median) has lower error:

| Comparator | WAPE change (pp) | Weeks better | Block-bootstrap 95% | Exact sign-flip p | Holm p |
|---|---:|---:|---:|---:|---:|
| Naive | **+18.3** | 9 / 12 | +8.1 to +28.3 | 0.027 | 0.107 |
| 7-day moving average | +2.0 | 10 / 12 | −2.4 to +5.7 | 0.500 | 1.000 |
| ETS (all history) | −0.9 | 7 / 12 | −3.2 to +1.8 | 0.578 | 1.000 |
| Training mean (all history) | −1.0 | 7 / 12 | −3.2 to +1.6 | 0.502 | 1.000 |

The improvement over naive is large and its bootstrap interval excludes zero. But with only 12 weekly differences, it doesn't survive Holm correction for four comparisons. Selected, ETS and the mean can't be told apart. With 12 weeks, this test only detects differences of several WAPE points, and the true gaps between level forecasts are clearly smaller than that.

## 4. Uncertainty intervals

| | v1 (XGBoost/365) | v2 (selected: training median) |
|---|---:|---:|
| Calibration window | fixed 4 weeks (28 residuals) | 12 weeks (84 residuals), chosen on development |
| P50 | shifted by median residual | the point forecast (chosen on development) |
| P10–P90 coverage (nominal 80%) | 86.9% | **81.0%** |
| Below P10 / above P90 (nominal 10% / 10%) | 6.0% / 7.1% | **9.5% / 9.5%** |
| Days with P10 clipped to 0 | 45 of 84 | **0 of 84** |
| P50 bias (units/day) | −20 (overcorrected from +20) | −18 (median below mean, as expected) |

Coverage is daily and marginal. It isn't a joint guarantee across a week.

## 5. Does this change inventory outcomes?

**Method.** One continuous 84-day lost-sales replay per forecast over the evaluation weeks:
- 300 units of starting stock, weekly review, 3-day lead time
- order-up-to level = (7-day forecast + mean past weekly error) × 10/7, plus z × the standard deviation of the previous 12 weekly errors × √(10/7)
- every policy is sized by its own past errors, measured before each order

The v1 replay restocked to 7 days of average demand every week, which is why everything showed 100% fill.

**The frontier view.** Any single cost number is decided by the assumed costs. With hypothetical holding of 2/unit/year against shortage of 8/unit, the most overstocked policy "wins". So the comparison below is service against stock across service targets from 50% to 99.5%:

![Inventory frontier](experiments/forecast_improvement/figures/inventory_frontier.svg)

| Policy | Avg stock for ≥ 98% fill | for ≥ 99% fill |
|---|---:|---:|
| 7-day moving average | 834 | 1,025 |
| Training median (selected) | 1,006 | 1,127 |
| Training mean, 90 days | 1,027 | 1,155 |
| Training mean, all | 1,099 | 1,178 |
| ETS | 1,097 | 1,253 |
| XGBoost/365 (v1 pick) | 1,265 | not reached |
| Naive | 1,578 | 1,874 |
| *Oracle (knows the next 10 days)* | *426 at 100%* | |

Fill rates are measured from day 4 onward. The first three days, before any order can arrive, cost every policy, the oracle included, the same 302 units.

**How to read this.** The oracle needs about 430 units; realistic policies need 1,000–1,250. That gap of roughly 600–800 units is the cost of demand being unpredictable, and no forecast here closes it. The differences *between* the level forecasts are a single path of 12 order decisions. The ranking changed when the bias term was added to the policy, so don't treat it as a stable ordering. The robust conclusions: XGBoost and naive need more stock for the same service, and the level forecasts are roughly equivalent.

## 6. Recommendations

1. **Production default:** a level forecast (ETS or the training mean) with empirical residual intervals from the last 12 weeks, planned on **weekly totals**. Keep moving average and naive as mandatory baselines on every dashboard.
2. **Don't add model complexity for this data.** It can't help: there's no signal for features to pick up. Re-test tree models only on real data that shows autocorrelation, weekday effects or a promotion response in EDA.
3. **Set the target from costs, not a WAPE threshold.** About 57% daily WAPE is the floor here. Choose safety stock from the stock-vs-service frontier using real holding and shortage costs.
4. **Before using the real version of this data:**
   - confirm how `Demand Forecast`, `Inventory Level`, category and region are produced
   - get true on-hand stock to detect sales censored by stockouts
   - get promotions known in advance as forward-looking inputs
5. **Validate prospectively:** freeze this configuration now and score it on weeks after 2024-01-01 that nobody has looked at.

## Disclosures

- **This is a re-analysis, not a fresh test.** The evaluation weeks (2023-10-10 to 2024-01-01) were scored in v1 and earlier project work. v2 added baselines (training mean and median), a calibration choice and a continuous inventory replay *after* seeing v1. The selection rule is unchanged, and the new baselines are the obvious ones for a stationary series. But the only clean confirmation is future data.
- The bias term in the inventory policy was added after the first v2 replay showed the median forecast under-ordering. It is applied identically to every policy.
- One series, 12 evaluation weeks. All tests are underpowered for small differences.
- Costs are hypothetical. The replay is one demand path.

## What changed from v1, and why

| v1 issue | v2 fix |
|---|---|
| CSV read directly, application validator skipped. Windows cut by row count, so a missing day would silently shift lags and stretch windows | Data goes through `DataValidator` and `prepare_series`. Contiguity is checked and windows are cut by date, with a unit test showing a gap is rejected |
| No constant-level baseline, even though the series has no structure | Training mean and median added, at all four windows |
| Calibration overcorrected P50 (+20 to −20 bias). P10 = 0 on 54% of days. Coverage 86.9% | Calibration window and P50 mode chosen on development. Coverage 81%, P10 never zero. Fixed a bug where one-sided residuals could move P50 away from the point forecast |
| Coverage reported without width or pinball loss | Pinball loss at P10/P50/P90, width, and below/above shares |
| 2-week block bootstrap p-values from 6 blocks | Exact sign-flip test over all 4,096 sign patterns, with the bootstrap kept for intervals only |
| Window-free baselines repeated at 4 windows (12 duplicate rows) | Run once |
| Inventory replay reset to 7 days of average stock every week, giving 100% fill for everything | Continuous 84-day replay from 300 units, plus a stock-vs-service frontier |
| No EDA tests, plots or provenance checks | [EDA.md](experiments/forecast_improvement/EDA.md): stationarity, Ljung–Box, driver tests across 100 series, provenance |
| Dense one-line runner | Readable, documented [`run.py`](experiments/forecast_improvement/run.py) and [unit tests](tests/unit/test_forecast_experiment.py) |

v1 outputs are preserved in [`archive_v1/`](experiments/forecast_improvement/archive_v1/). The tree-model scores reproduce v1 exactly (for example XGBoost/365 = 61.22%), which confirms the new date-based pipeline matches the old one.

## Reproduce

```bash
# macOS: xgboost/lightgbm need OpenMP. The project venv already ships one inside scikit-learn:
export DYLD_LIBRARY_PATH=$PWD/.venv/lib/python3.12/site-packages/sklearn/.dylibs
export RETAIL_CSV=/path/to/retail_store_inventory.csv   # defaults to ~/Downloads/retail_store_inventory.csv

.venv/bin/python experiments/forecast_improvement/eda.py             # ~2 s: eda/
.venv/bin/python experiments/forecast_improvement/run.py             # ~25 s: results/
.venv/bin/python experiments/forecast_improvement/report_figures.py  # figures/ and results/tables.md
.venv/bin/python -m pytest tests/unit/test_forecast_experiment.py
```

Outputs: [`results/selected_model_daily_predictions.csv`](experiments/forecast_improvement/results/selected_model_daily_predictions.csv) (daily actual, point, P10/P50/P90, residual), [`results/backtest_with_quantiles.csv`](experiments/forecast_improvement/results/backtest_with_quantiles.csv) (every configuration × day), [`results/paired_comparisons.json`](experiments/forecast_improvement/results/paired_comparisons.json), [`results/inventory_frontier.csv`](experiments/forecast_improvement/results/inventory_frontier.csv), [`results/protocol.json`](experiments/forecast_improvement/results/protocol.json).

<details><summary>Metric definitions</summary>

- **WAPE** = Σ|actual − forecast| / Σ actual. A WAPE of 57% means absolute errors add up to 57% of volume. It does not mean 43% accuracy.
- **MASE** = MAE / in-sample MAE of a 7-day seasonal naive forecast, measured before development. Below 1 beats that benchmark.
- **Pinball loss** at level τ: the standard loss for a τ-quantile. Lower is better, and it rewards both calibration and sharpness.
- **P10 / P50 / P90**: forecast quantiles. 80% of days should fall between P10 and P90.
- **Bias** = mean(forecast − actual). Positive means over-forecasting.
</details>
