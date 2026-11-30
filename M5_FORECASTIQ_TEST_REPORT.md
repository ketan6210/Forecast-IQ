# ForecastIQ test on the M5 dataset

Completed November 26, 2026.

## Result

ForecastIQ was tested on the supplied M5 files using a strict rolling time split. ETS was selected using the development periods. On the later held-out periods it achieved **33.03% WAPE**, **8.06 units MAE**, and **11.74 units RMSE**.

This is a useful improvement over the simple seasonal-naive baseline at 38.59% WAPE. It is not accurate enough to treat every item/day estimate as certain, and it is not the official full-catalog M5 competition score.

| Model | Development WAPE | Held-out WAPE | Held-out MAE | Held-out RMSE | Prediction bias per item/day |
|---|---:|---:|---:|---:|---:|
| XGBoost | 37.03% | **32.40%** | **7.90** | **11.66** | +1.81 |
| LightGBM | 36.34% | 32.69% | 7.97 | 11.86 | +1.72 |
| ETS | **35.60%** | 33.03% | 8.06 | 11.74 | +0.89 |
| Moving average | 37.69% | 34.40% | 8.39 | 12.39 | -0.29 |
| Seasonal naive | 40.73% | 38.59% | 9.41 | 14.18 | +0.23 |
| Naive | 51.59% | 46.90% | 11.44 | 17.49 | +2.91 |

ETS is the honest selected result because it won before the evaluation periods were scored. XGBoost happened to have the lowest evaluation WAPE, but selecting it after seeing those results would turn the evaluation set into another selection set. It should be locked and tested on a later untouched period before being called the new champion.

## Experimental design

- Source: `sales_train_evaluation.csv`, 30,490 item/store series and 1,941 observed days from January 29, 2011 through May 22, 2016.
- Sample: 30 series, one for every combination of 10 stores and 3 categories.
- Within each store/category cell, the item with the highest volume during the 90 days before the first forecast origin was selected. No scored holdout day was used to select the cohort.
- Training window: the 365 days before each forecast origin.
- Forecast horizon: 28 days.
- Development: February 1–March 27, 2016, two consecutive 28-day forecasts.
- Evaluation: March 28–May 22, 2016, two later 28-day forecasts.
- Evaluation observations: 30 series × 56 days = 1,680 item/day predictions and 40,978 actual units.
- Models: naive, seasonal naive, 28-day moving average, ETS, LightGBM and XGBoost.
- All model fits completed; there were zero error rows.

The calendar and sell-price files were inspected as part of the supplied M5 package. This diagnostic tests ForecastIQ's demand/calendar model behavior and does not use future event or price values. The submission file is a competition output template and is not needed when evaluating against the known historical actuals.

## Robustness of the selected ETS result

The following intervals come from resampling the 30 item/store series 20,000 times. A positive difference means ETS had lower WAPE than the comparator.

| Comparator | ETS WAPE improvement | 95% bootstrap interval | Series won by ETS |
|---|---:|---:|---:|
| Naive | +13.87 percentage points | +8.68 to +19.72 | 25 of 30 |
| Seasonal naive | +5.56 points | +3.05 to +8.16 | 25 of 30 |
| Moving average | +1.37 points | -2.91 to +4.76 | 17 of 30 |
| LightGBM | -0.34 points | -3.79 to +2.61 | 15 of 30 |
| XGBoost | -0.63 points | -3.80 to +2.63 | 15 of 30 |

The evidence supports ETS over naive and seasonal-naive forecasting in this active-item sample. It does not clearly separate ETS from moving average, LightGBM or XGBoost. Those intervals describe variation across sampled series; the selected active-item cohort and common calendar shocks limit generalization.

## Business interpretation

A WAPE of 33.03% means the sum of ETS's absolute item/day errors was about 33% of total observed unit demand. It does not mean 66.97% probability of being correct. Across the sample, its typical absolute error was about 8 units per item/day.

The model predicted 42,468 units against 40,978 actual units, an aggregate overprediction of about 1,490 units, or 3.64%. Aggregate bias can look small while individual daily errors remain large because over- and underpredictions cancel.

For a business owner, the result supports these decisions:

1. Use ETS as the provisional forecast for this sampled active-item segment because it won the predefined development comparison and beat both basic baselines on held-out data.
2. Keep an uncertainty or safety-stock buffer; 33% WAPE is too high for exact day-level purchasing without protection against error.
3. Test XGBoost prospectively. Its held-out WAPE was 32.40%, but that advantage was observed after selection and was only 0.63 percentage points better than ETS.
4. Segment intermittent and low-volume products separately. This test deliberately selected active items and cannot describe the long tail of M5 products.
5. Before an inventory claim, replay actual stock, receipts, lead times, holding costs and shortage costs. Forecast improvement by itself does not prove lower inventory cost or fewer stockouts.

## Scope limitations

This is a reproducible diagnostic sample, not an official M5 benchmark. Official M5 evaluation uses hierarchical weighted RMSSE across 42,840 aggregated series. This test reports the project's operational metrics on 30 bottom-level active series. It does not establish performance for all 30,490 item/store series, inactive products, aggregate hierarchy levels, or a live randomized business experiment.

## Reproducible files

- Experiment protocol: `experiments/m5_test/protocol.json`
- Complete item/day actuals and predictions: `experiments/m5_test/daily_predictions.csv`
- Development and evaluation metrics: `experiments/m5_test/model_summary.csv`
- Held-out comparison table: `experiments/m5_test/evaluation_results.csv`
- Frozen development selection: `experiments/m5_test/frozen_selection.json`
- Runner: `experiments/m5_test/run.py`
