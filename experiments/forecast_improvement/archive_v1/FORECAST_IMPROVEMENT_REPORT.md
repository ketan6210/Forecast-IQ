# Forecast improvement experiment — S004 / P0016

Completed November 26, 2026. These are measured retrospective results, not promised future accuracy.

## What was tested

Eight models × four training windows (90, 180, 365 days and all available history), across 24 nonoverlapping seven-day forecast weeks: 768 model/week fits. Each forecast uses observations strictly before its seven-day forecast window. The first 12 weeks select the configuration; the later 12 weeks evaluate it. Evaluation covers October 10, 2023–January 1, 2024, 84 daily observations. These dates have partly been examined in earlier project work, so this is not a pristine prospective experiment.

Selection used development WAPE only: XGBoost with 365 days won at 65.75%. Evaluation predictions were computed in the same experiment; the selection function did not use their scores. This is an offline experiment and does not replace the application's live champion.

## Outcome

| Model | Evaluation daily WAPE | Interpretation |
|---|---:|---|
| ETS, all history | 57.03% | Best observed evaluation result; retrospective comparison |
| Moving average | 59.91% | Simple baseline |
| XGBoost, 365 days | 61.22% | Configuration selected on development weeks |
| LightGBM, all history | 66.23% | More complex did not mean more accurate |
| Naive | 76.20% | Repeat last observed demand |
| Seasonal naive | 85.64% | Repeat prior week's demand |

The selected XGBoost model reduced WAPE by 14.98 percentage points versus naive (19.66% relative reduction), but did not beat moving average or ETS. The earlier approximately 45% score used a different evaluation period/run; these results do not demonstrate improvement from 45% to 61%.

WAPE = sum(abs(actual − prediction)) / sum(abs(actual)). Its ideal is 0%, but no universal acceptable threshold applies. WAPE of 45% means absolute errors sum to 45% of observed volume; it does not mean 55% accuracy. Daily WAPE around 57–61% is substantial error and calls for uncertainty-aware, reviewed replenishment rather than precise daily promises.

## Uncertainty in model comparisons

Paired bootstrap comparisons preserve two-week blocks across the 12 evaluation weeks; 9,999 resamples, Holm correction for three comparisons. Positive differences mean XGBoost improves on the comparator.

| Comparator | WAPE improvement, percentage points | Pointwise 95% interval | Holm p |
|---|---:|---:|---:|
| Naive | +14.98 | +4.11 to +25.57 | 0.0156 |
| Moving average | −1.31 | −8.03 to +4.56 | 0.6885 |
| ETS | −4.19 | −8.42 to −1.08 | 0.0544 |

The ETS pointwise interval and Holm result use different multiplicity standards; they are not contradictory. Twelve weeks provide limited evidence, and block choices matter. Do not promote ETS based on this test and call the same test independent validation; lock the choice and test later data.

## Daily demand versus weekly planning

The selected model's weekly-total WAPE was 23.39%, compared with its daily WAPE of 61.22%. ETS weekly-total WAPE was 19.40%. Aggregation allows day-level over- and under-predictions to cancel. Weekly purchasing may therefore be easier than predicting exactly which day demand occurs, but this does not remove daily stockout risk.

Pre-origin residual calibration changed the selected model's P50 WAPE to 60.55%. P10–P90 covered 86.90% of evaluation observations, compared with nominal 80%. These are daily marginal bounds, not a joint guarantee across a week. There are 28 prior residuals per calibration origin, so tail estimation is limited. Ordered nonnegative quantiles are checked in the exported CSV.

P10 is a low-demand quantile, P50 the median, P90 a high-demand quantile. P50 is not necessarily the arithmetic mean. Their ideal values depend on demand; lower quantiles are not automatically better. A negative signed residual means overprediction when residual = actual − forecast. Negative SHAP contributions reduce a model prediction relative to its reference; they are not negative demand or evidence of a causal effect.

## What the inventory replay showed

Historical-mean policy average weekly illustrative cost: $56.72. Selected-forecast policy: $56.17, about 0.97% lower. Both filled 100% of demand with zero lost units in these particular replays. Average stock was 653.65 versus 639.24 units.

This is weak evidence of business improvement: each seven-day replay resets to seven days of historical-average stock, which is generous, and costs are hypothetical (unit cost 10, annual unit holding cost 2, ordering cost 20, shortage cost 8). It is not the user's 300-unit starting-stock simulation, not a continuous real operation, and does not demonstrate fewer stockouts or realized savings. A production decision needs continuous replay with real starting stock, supplier arrival dates, lead times and costs.

## Changes that were tested

- Training windows: tested 90, 180, 365 and all history. More history did not consistently win.
- Model complexity: tested naive, seasonal naive, moving average, ETS, LightGBM, XGBoost, basic LightGBM and external-feature LightGBM.
- Feature engineering: calendar, demand lags and rolling statistics; the external variant adds lagged price, discount, promotion and competitor price with origin-known/persisted future inputs. It does not use realized future covariates or the supplied Demand Forecast column.
- Weekly aggregation: measured alongside daily errors.
- Inventory consequences: measured in the limited replay described above.

No feature or model is guaranteed to improve this data. The external-feature variant did not produce a convincing general improvement in the separate cross-dataset experiment. Data provenance remains important: all retail products appear under multiple categories, stores under multiple regions, and the supplied Demand Forecast field tracks actual demand unusually closely. These observations warrant checking source construction and field availability; they do not establish causation or prove leakage by themselves.

## Practical next decision

Use simple baselines as mandatory competitors. Keep the current production configuration unchanged by this experiment, run ETS and moving average alongside it on newly arriving data, and judge them using daily/weekly errors plus continuous inventory cost and service. Investigate stockouts that hide unmet demand, promotions known in advance, product/store keys and data provenance before increasing model complexity. Set the acceptable error target through the business cost of shortages and excess stock rather than a universal WAPE cutoff.

## Complete evaluation table

| Model | Training days | WAPE | MAE, units | RMSE, units | Weekly-total WAPE |
|---|---:|---:|---:|---:|---:|
| ets | all | 57.03% | 80.30 | 96.86 | 19.40% |
| ets | 180 | 57.11% | 80.42 | 97.26 | 20.11% |
| ets | 365 | 57.34% | 80.75 | 97.13 | 20.45% |
| ets | 90 | 57.95% | 81.59 | 98.86 | 22.50% |
| moving_average | 365 | 59.91% | 84.36 | 101.81 | 26.97% |
| moving_average | 180 | 59.91% | 84.36 | 101.81 | 26.97% |
| moving_average | 90 | 59.91% | 84.36 | 101.81 | 26.97% |
| moving_average | all | 59.91% | 84.36 | 101.81 | 26.97% |
| lightgbm | 180 | 60.27% | 84.87 | 104.08 | 26.02% |
| lgb_basic | 365 | 60.51% | 85.21 | 103.22 | 21.76% |
| lgb_external | 180 | 61.06% | 85.97 | 104.71 | 26.13% |
| xgboost | 365 | 61.22% | 86.20 | 102.97 | 23.39% |
| xgboost | 180 | 62.04% | 87.35 | 106.30 | 25.95% |
| lgb_basic | 180 | 62.28% | 87.69 | 104.09 | 24.83% |
| lgb_basic | all | 62.38% | 87.84 | 103.97 | 20.26% |
| lgb_basic | 90 | 62.53% | 88.05 | 102.44 | 25.72% |
| lgb_external | 365 | 62.71% | 88.30 | 105.58 | 24.02% |
| lightgbm | 365 | 64.32% | 90.57 | 108.99 | 29.12% |
| xgboost | all | 64.36% | 90.62 | 107.11 | 27.95% |
| lightgbm | 90 | 64.93% | 91.43 | 109.73 | 28.33% |
| lightgbm | all | 66.23% | 93.25 | 108.54 | 31.75% |
| xgboost | 90 | 66.48% | 93.61 | 113.69 | 29.27% |
| lgb_external | 90 | 68.06% | 95.84 | 115.61 | 35.15% |
| lgb_external | all | 68.39% | 96.31 | 111.31 | 30.27% |
| naive | all | 76.20% | 107.30 | 133.76 | 55.72% |
| naive | 365 | 76.20% | 107.30 | 133.76 | 55.72% |
| naive | 180 | 76.20% | 107.30 | 133.76 | 55.72% |
| naive | 90 | 76.20% | 107.30 | 133.76 | 55.72% |
| seasonal_naive | 365 | 85.64% | 120.60 | 150.89 | 26.97% |
| seasonal_naive | 180 | 85.64% | 120.60 | 150.89 | 26.97% |
| seasonal_naive | 90 | 85.64% | 120.60 | 150.89 | 26.97% |
| seasonal_naive | all | 85.64% | 120.60 | 150.89 | 26.97% |

## Reproducible evidence

- [Daily actuals, predictions and quantiles](experiments/forecast_improvement/selected_model_daily_predictions.csv)
- [All model/window metrics](experiments/forecast_improvement/model_window_summary.csv)
- [Protocol](experiments/forecast_improvement/protocol.json)
- [Runner](experiments/forecast_improvement/run.py)
- [Paired comparisons](experiments/forecast_improvement/paired_comparisons.json)
- [Inventory replay](experiments/forecast_improvement/inventory_replay.json)
