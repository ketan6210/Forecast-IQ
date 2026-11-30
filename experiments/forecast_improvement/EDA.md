# Exploratory data analysis: retail inventory dataset, series S004 / P0016

Every number below comes from `eda/eda_summary.json`, written by [`eda.py`](eda.py). The raw file is checked with the application's own `DataValidator`, so the data-quality results match what the product reports for the same upload.

## Summary

1. **The data is clean.** There are no nulls, duplicates, missing dates or invalid values, so nothing had to be filled in. The missing-data handling below is the policy that *would* apply. It was never triggered.
2. **Demand behaves like independent random draws around a constant.** S004/P0016 shows no autocorrelation, trend, weekday pattern, seasonality, or price, promotion or weather effect. The whole catalogue looks the same: each test comes out significant in about 5% of the 100 series, which is the false-positive rate expected when there is no effect at all.
3. **The dataset looks synthetic.** The supplied `Demand Forecast` column equals actual demand plus Uniform(−10, 20) noise. `Inventory Level` doesn't behave like a real stock balance. Category and region labels are reassigned at random from day to day. Taken together, the realistic ceiling for daily accuracy is the error of a constant forecast, about **57% WAPE**.

## 1. Data quality and how missing data is handled

| Check | Result |
|---|---|
| Rows × columns | 73,100 × 15 |
| Series | 100 (5 stores × 20 products), 731 days each, 2022-01-01 to 2024-01-01 |
| Validator status | PASS, no warnings |
| Nulls, any column | 0 |
| Blank strings | 0 |
| Exact duplicate rows | 0 |
| Duplicate store/product/date keys | 0 |
| Series with missing calendar days | 0 |
| Negative units / non-positive prices | 0 / 0 |
| Zero-demand days | 0.49% of rows |

**How missing data would be handled.** These rules are in the application (`backend/app/data/validator.py`, `preprocessing.py`, `frequency.py`) and are now used by the experiment too:

| Situation | Treatment | Why |
|---|---|---|
| Missing store or product ID, invalid date, timestamp with a time of day | Rejected | Can't be assigned to a series or day |
| Negative sales, non-positive price, non-0/1 promotion flag, discount outside [0, 1] | Rejected | Invalid values, not missing ones |
| Exact duplicate rows | Dropped and counted in the report | Harmless repeats |
| Two different values for the same store/product/date | Rejected | Ambiguous. The user must aggregate or fix them |
| Missing calendar day | Series is put back on a full daily calendar and the day is **flagged** (`observation_missing`). The experiment then **stops** | A missing day may be a stockout, a closure or lost data. Filling it with zero or interpolating would invent demand |
| Missing demand treated as zero | Only if the user explicitly chooses it (`missing_policy="zero"`) | Zero is a business claim, not a default |
| Price, category, region gaps | Forward-filled within the same series only. Never back-filled | Back-filling would copy future values into the past |
| Promotion or holiday gaps | Left missing | Yesterday's promotion is not evidence of today's |
| Feature nulls created by lags and rolling windows | The first 28 days of each training window are dropped. Any remaining feature nulls are filled with the **training-window median**, which is then reused at forecast time | No statistic is computed from data the model shouldn't see |

The experiment also checks that dates are strictly consecutive, and it cuts training windows by **calendar date**. The original v1 runner (now in `archive_v1/`) read the CSV directly and cut windows by row count. That only worked because this file happens to have no gaps.

## 2. The forecast series

![S004/P0016 daily demand](eda/series.svg)

| Statistic | Value |
|---|---:|
| Mean / median | 143.3 / 123 units |
| Std dev / coefficient of variation | 107.7 / 0.75 |
| Min / max | 0 / 465 |
| Variance-to-mean ratio | 80.9 (Poisson would be ≈ 1) |
| Skew / excess kurtosis | 0.73 / −0.34 |
| 5th / 95th percentile | 13 / 356 |

![Distribution](eda/distribution.svg)

### No trend, and stationary

- Linear trend +5.6 units/year (Spearman trend test p = 0.36).
- ADF test rejects a unit root (p < 0.001). KPSS does not reject stationarity (p ≥ 0.10).

### No memory

![ACF](eda/acf.svg)

- Ljung–Box p = 0.56 (lag 7), 0.78 (lag 14), 0.74 (lag 28).
- 3 of 60 autocorrelation lags fall outside the 95% white-noise band, about what chance would produce.
- Spearman correlation between yesterday's and today's demand: 0.007.

That's why lag features, rolling means and recursive tree models have nothing to learn. The past only tells you the level and spread.

### No calendar or driver effects

![Day of week](eda/day_of_week.svg)

| Possible driver | Test | p-value | Comment |
|---|---|---:|---|
| Day of week | Kruskal–Wallis | 0.40 | Means range 133–155, within noise |
| Month | Kruskal–Wallis | 0.65 | |
| Holiday/Promotion | Kruskal–Wallis | 0.61 | 145.6 with promotion vs 141.1 without |
| Discount level (0–20%) | Kruskal–Wallis | 0.35 | |
| Weather | Kruskal–Wallis | 0.83 | |
| `Seasonality` column | Kruskal–Wallis | 0.052 | One borderline result out of six tests; not significant after any correction |
| Price | Spearman ρ = −0.004 | 0.91 | No price response |
| Competitor price | Spearman ρ = −0.007 | 0.84 | |

### Is S004/P0016 just unlucky? No. The whole catalogue looks the same

From `eda/per_series_diagnostics.csv` (100 series):

| Test, p < 0.05 | Share of series | Expected if no effect exists |
|---|---:|---:|
| Ljung–Box autocorrelation, lag 14 | 5% | 5% |
| Promotion effect (Mann–Whitney) | 5% | 5% |
| Day-of-week effect (Kruskal–Wallis) | 6% | 5% |

Median lag-1 autocorrelation is −0.003 (largest absolute value 0.10). Median price–demand Spearman ρ is −0.0006.

## 3. Provenance: signs that the data is synthetic

### The supplied `Demand Forecast` column is actual demand plus uniform noise

![Demand Forecast minus actual](eda/demand_forecast_column.svg)

| | Observed | Uniform(−10, 20) |
|---|---:|---:|
| Min / max | −10.0 / 20.0 | −10 / 20 |
| Mean | 5.030 | 5.000 |
| Std dev | 8.661 | 8.660 |
| Kolmogorov–Smirnov vs uniform | D = 0.0032, p = 0.46 | |

Its correlation with actual demand is 0.997. It is computed *from* the outcome, so it must never be a feature and it isn't a meaningful benchmark either.

### `Inventory Level` is not a stock position

- Sold ≤ inventory on 100% of rows, and the sold/inventory ratio has quantiles 0.10, 0.25, 0.50, 0.75, 0.90 at the 10/25/50/75/90th percentiles. That's a uniform fraction of the same day's inventory.
- For S004/P0016: inventory lag-1 autocorrelation is 0.007. Same-day inventory correlates 0.62 with sales; **previous-day** inventory correlates 0.01.
- The stock-balance check `inv_t = inv_(t−1) − sold_(t−1) + ordered_(t−1)` misses by a standard deviation of 172 units.

So same-day `Inventory Level` would leak the answer as a feature, and it can't be used to detect stockout censoring. Sales capped by stock (sold = inventory) occur on only 0.5% of rows.

### Inconsistent dimensions

All 20 products appear under more than one category (up to 5), and all 5 stores under more than one region. Every store/product/day has exactly one row, so this isn't duplication. Within a series, the category changes on 80% of consecutive days and the region on 75%. Those are exactly the rates for drawing uniformly at random among 5 categories (1 − 1/5) and 4 regions (1 − 1/4). Category and region can't be used for grouping or hierarchy here.

## 4. What this means for forecasting

If daily demand is independent draws from a fixed distribution, nothing predicts tomorrow better than a well-estimated constant. For absolute error the best constant is the median; the mean is close behind.

| Constant forecast, fitted on data before 2023-10-10 | WAPE on the evaluation weeks |
|---|---:|
| Mean (143.7) | **56.9%** |
| Median (122) | 57.9% |

That's the realistic floor for daily WAPE here. Any model scoring meaningfully below it on these dates should be checked for leakage. Weekly totals are far more predictable, about 19% WAPE, because independent daily errors partly cancel over a week.
