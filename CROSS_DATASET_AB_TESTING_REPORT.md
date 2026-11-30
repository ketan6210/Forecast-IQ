# Cross-dataset comparative forecasting and inventory experiments

Completed November26,2026. All reported model fits and simulations were executed locally. This is a **retrospective offline comparison**, with feature ablations and model-based inventory simulation; it is not randomized production A/B testing. No claims about real users, revenue uplift or realized savings are made.

## Cohorts and chronology

Full descriptive analysis covers913,000 Kaggle and73,100 retail rows. Repeated experiments cover30 series per dataset: three seeded products per each of10 Kaggle stores, six per each of5 retail stores. Seed20261124 and every selected identifier are in the saved protocol. This samples catalog coverage, not30 independent temporal realizations. Results do not establish an all-catalog winner.

Two disjoint28-day development folds precede56 calibration days and28 final-test days. Kaggle earliest development training1686 observations; retail591. Development folds end before calibration. Calibration fits advance in28-day blocks and never use the future block actuals. Final fits use all pre-test observations, including earlier calibration observations; empirical offsets remain based on past prediction errors. Future external predictors are persisted, never read from held-out dates.

kaggle: final test 2017-12-04–2017-12-31; development folds 2017-08-14–2017-09-10, 2017-09-11–2017-10-08.

retail: final test 2023-12-05–2024-01-01; development folds 2023-08-15–2023-09-11, 2023-09-12–2023-10-09.

## Models and controls

A compares development-selected statistical and tree candidates. ETS wins the statistical family on both datasets; LightGBM wins the Kaggle tree family and XGBoost the retail tree family. Selection requires60 successful development folds (30×2); scores are frozen in selection_frozen_before_test.json. B holds LightGBM architecture/hyperparameters fixed: calendar7 +lags1/2/3/7/14/28 versus those13 inputs plus rolling7/14/28 means and sample standard deviations. D adds lag1 observed price, discount-percent, combined holiday/promotion and competitor price; only retail has those fields. Kaggle D is unavailable and skipped. E compares the development-selected tree against the existing compact N-BEATS; no LSTM was added because it is optional and would introduce a new implementation/tuning scope. A separate predefined XGBoost→LightGBM contrast answers consistency. Baselines naive, seasonal naive and moving average are also evaluated.

Tree defaults: LightGBM80 estimators,7leaves,maxdepth3,lr0.05,minchild10,lambda1; XGBoost80 estimators,depth2,lr0.05,minchildweight3,lambda1. Randomseed42 and one thread. No search over final-test results. Statistical orders/components follow the existing diagnostics-based adapters (ARIMA(1,d,1), SARIMA optional(1,0,0,7), conditional additive ETS). N-BEATS3 blocks,3×64 ReLU hidden layers per block, lookback56,horizon28,Adam0.001,MSE,12epochs,batch64,gradientclip1,seed42,CPU. Full feature names, fitted configurations and timing are preserved per fit.

## Hypotheses, estimands and inference

For each forecasting contrast, H0: expected paired absolute-loss difference is zero; H1: it is nonzero. Positive control-minus-treatment favors treatment. Primary metric is pooled WAPE=Σ|actual−prediction|/Σ|actual|. MAE and RMSE are secondary; RMSE worsening above5% and calibrated coverage below70% are exploratory guardrails (nominal coverage80%). A practically beneficial forecast requires at least5% relative WAPE improvement plus both guardrails. These thresholds were stated in the execution protocol, not inferred from favorable results. Primary comparisons use raw point forecasts; calibrated P50 metrics are reported separately so calibration does not silently change the estimand.

Experimental unit is a matched series/date forecast, but uncertainty resamples **whole date vectors across all30 series together**, preserving contemporaneous cross-series dependence. Circular moving blocks of7days,4999 replicates, percentile95%CI; centered-bootstrap two-sided p=(1+count(|bootstrap−observed|≥|observed|))/5000. Block14 sensitivity is reported. The ratio denominator is recomputed for every bootstrap sample. These are approximate small-sample dependent-data procedures, not exact significance tests. Temporal dependence longer than the blocks remains possible. C uses store-level sign-flip sensitivity with conditional assumptions described below. Holm correction covers11 planned primary comparisons: nine forecasting plus two inventory. Block14 sensitivity and actual-test inventory replay are secondary descriptive checks. Reported95%CIs are pointwise, not simultaneous familywise intervals.

## Consolidated forecasting results

All rates are fractions; multiply by100 for percent. Effect is control minus treatment, so negative is worse.

| dataset | experiment | control | treatment | series | test_days | control_WAPE | treatment_WAPE | control_RMSE | treatment_RMSE | control_MAE | treatment_MAE | relative_improvement | p_value | holm_p | CI_low | CI_high | effect_size_daily_paired_dz | significant | practical_success |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| kaggle | A | ets | lightgbm | 30 | 28 | 0.257591 | 0.144191 | 13.661416 | 8.040193 | 11.239881 | 6.291703 | 0.440234 | 0.0002 | 0.0022 | 0.09755 | 0.131685 | 2.882745 | True | True |
| kaggle | B | lgb_basic | lightgbm | 30 | 28 | 0.148577 | 0.144191 | 8.384275 | 8.040193 | 6.483103 | 6.291703 | 0.029523 | 0.0002 | 0.0022 | 0.002052 | 0.006641 | 0.497682 | True | False |
| kaggle | E | lightgbm | nbeats | 30 | 28 | 0.144191 | 0.329542 | 8.040193 | 17.219078 | 6.291703 | 14.3794 | -1.285454 | 0.0002 | 0.0022 | -0.202737 | -0.167979 | -4.846006 | True | False |
| kaggle | Tree comparison | xgboost | lightgbm | 30 | 28 | 0.16645 | 0.144191 | 9.400387 | 8.040193 | 7.262976 | 6.291703 | 0.133729 | 0.0002 | 0.0022 | 0.015904 | 0.027397 | 1.291013 | True | True |
| retail | A | ets | xgboost | 30 | 28 | 0.635116 | 0.675819 | 104.998211 | 111.469148 | 87.02756 | 92.604966 | -0.064088 | 0.0002 | 0.0022 | -0.063183 | -0.017438 | -0.884641 | True | False |
| retail | B | lgb_basic | lightgbm | 30 | 28 | 0.644678 | 0.665267 | 107.183558 | 109.610924 | 88.337801 | 91.159027 | -0.031937 | 0.0124 | 0.062 | -0.037995 | -0.003747 | -0.51884 | False | False |
| retail | E | xgboost | nbeats | 30 | 28 | 0.675819 | 0.662763 | 111.469148 | 110.229063 | 92.604966 | 90.81589 | 0.019319 | 0.4112 | 1.0 | -0.01872 | 0.041394 | 0.276436 | False | False |
| retail | Tree comparison | xgboost | lightgbm | 30 | 28 | 0.675819 | 0.665267 | 111.469148 | 109.610924 | 92.604966 | 91.159027 | 0.015614 | 0.0236 | 0.0944 | 0.001457 | 0.019551 | 0.341913 | False | False |
| retail | D | lightgbm | lgb_external | 30 | 28 | 0.665267 | 0.668282 | 109.610924 | 109.765793 | 91.159027 | 91.572112 | -0.004531 | 0.5262 | 1.0 | -0.011911 | 0.005586 | -0.14528 | False | False |

### Dependence sensitivity and guardrails

| dataset | experiment | block14_p | block14_CI_low | block14_CI_high | control_coverage | treatment_coverage | RMSE_guardrail | coverage_guardrail |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| kaggle | A | 0.0002 | 0.098388 | 0.128914 | 0.560714 | 0.804762 | True | True |
| kaggle | B | 0.0002 | 0.002101 | 0.006588 | 0.841667 | 0.804762 | True | True |
| kaggle | E | 0.0002 | -0.197921 | -0.172419 | 0.804762 | 0.427381 | False | False |
| kaggle | Tree comparison | 0.0002 | 0.018111 | 0.026389 | 0.747619 | 0.804762 | True | True |
| retail | A | 0.0002 | -0.061465 | -0.019974 | 0.822619 | 0.830952 | False | True |
| retail | B | 0.0024 | -0.036766 | -0.004342 | 0.840476 | 0.833333 | True | True |
| retail | E | 0.436 | -0.014114 | 0.040104 | 0.830952 | 0.817857 | True | True |
| retail | Tree comparison | 0.0158 | 0.002103 | 0.018964 | 0.830952 | 0.833333 | True | True |
| retail | D | 0.5222 | -0.011013 | 0.004976 | 0.833333 | 0.839286 | True | True |

A significant negative effect is evidence against the treatment under the assumptions; it is not a success. A small statistically detectable gain can fail the practical5% threshold. No equivalence is proven when p≥0.05.

## Sample size and80% power

The sample is constrained by available history. Approximate planning uses development paired losses averaged into eight7-day blocks, standard deviation s, and a target absolute loss reduction δ=5% of control development MAE. Required independent blocks ≈ceil[((z0.975+z0.8)s/δ)²], minimum2. The approximate80%-power minimum detectable MAE effect for the four final weekly blocks is(z0.975+z0.8)s/√4. This uses unadjustedα0.05 and estimated variance from very few blocks; Holm and stronger dependence require more information. These figures do **not** certify80% achieved power and are not post-hoc observed-power calculations. Thousands of series-days do not create thousands of independent temporal replications.

| dataset | experiment | pilot_week_blocks | power_target_MAE_reduction | approx_required_independent_week_blocks | approx_required_days | available_final_week_blocks | approx_80pct_power_MDE_MAE |
| --- | --- | --- | --- | --- | --- | --- | --- |
| kaggle | A | 8 | 0.343166 | 19 | 133 | 4 | 0.738371 |
| kaggle | B | 8 | 0.331338 | 2 | 14 | 4 | 0.201687 |
| kaggle | E | 8 | 0.330142 | 16 | 112 | 4 | 0.659684 |
| kaggle | Tree comparison | 8 | 0.330878 | 5 | 35 | 4 | 0.345218 |
| retail | A | 8 | 4.461765 | 2 | 14 | 4 | 2.467167 |
| retail | B | 8 | 4.48163 | 2 | 14 | 4 | 2.935007 |
| retail | E | 8 | 4.669736 | 3 | 21 | 4 | 3.864564 |
| retail | Tree comparison | 8 | 4.669736 | 2 | 14 | 4 | 1.790673 |
| retail | D | 8 | 4.696037 | 2 | 14 | 4 | 1.602863 |

## All evaluated models on the fixed final window

| dataset | model | series | raw_WAPE | raw_MAE | raw_RMSE | calibrated_WAPE | coverage | interval_width |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| kaggle | naive | 30 | 0.292063 | 12.744048 | 16.288215 | 0.22522 | 0.841667 | 35.1 |
| kaggle | seasonal_naive | 30 | 0.309688 | 13.513095 | 17.682888 | 0.318773 | 0.665476 | 32.328571 |
| kaggle | moving_average | 30 | 0.270323 | 11.795408 | 15.027464 | 0.270931 | 0.646429 | 30.985714 |
| kaggle | ets | 30 | 0.257591 | 11.239881 | 13.661416 | 0.270162 | 0.560714 | 23.752995 |
| kaggle | arima | 30 | 0.341707 | 14.910214 | 18.270513 | 0.301261 | 0.571429 | 30.710153 |
| kaggle | sarima | 30 | 0.296694 | 12.946113 | 16.133915 | 0.274359 | 0.590476 | 28.267001 |
| kaggle | lightgbm | 30 | 0.144191 | 6.291703 | 8.040193 | 0.155496 | 0.804762 | 23.159019 |
| kaggle | xgboost | 30 | 0.16645 | 7.262976 | 9.400387 | 0.184389 | 0.747619 | 23.665219 |
| kaggle | nbeats | 30 | 0.329542 | 14.3794 | 17.219078 | 0.331474 | 0.427381 | 23.937761 |
| kaggle | lgb_basic | 30 | 0.148577 | 6.483103 | 8.384275 | 0.153088 | 0.841667 | 24.213467 |
| retail | naive | 30 | 0.875206 | 119.92619 | 150.379884 | 0.931357 | 0.67619 | 313.733333 |
| retail | seasonal_naive | 30 | 0.837014 | 114.692857 | 145.362642 | 0.851836 | 0.810714 | 339.195238 |
| retail | moving_average | 30 | 0.667326 | 91.441156 | 111.600856 | 0.6902 | 0.783333 | 302.071429 |
| retail | ets | 30 | 0.635116 | 87.02756 | 104.998211 | 0.629763 | 0.822619 | 297.058222 |
| retail | arima | 30 | 0.634053 | 86.88188 | 105.122104 | 0.62829 | 0.82619 | 297.384074 |
| retail | sarima | 30 | 0.634053 | 86.88188 | 105.122104 | 0.62829 | 0.82619 | 297.384074 |
| retail | lightgbm | 30 | 0.665267 | 91.159027 | 109.610924 | 0.643166 | 0.833333 | 292.98188 |
| retail | xgboost | 30 | 0.675819 | 92.604966 | 111.469148 | 0.639928 | 0.830952 | 297.909751 |
| retail | nbeats | 30 | 0.662763 | 90.81589 | 110.229063 | 0.658353 | 0.817857 | 298.882053 |
| retail | lgb_basic | 30 | 0.644678 | 88.337801 | 107.183558 | 0.633777 | 0.840476 | 301.719412 |
| retail | lgb_external | 30 | 0.668282 | 91.572112 | 109.765793 | 0.643246 | 0.839286 | 297.310778 |

This is a descriptive leaderboard. Selecting a new production model from it would turn this final window into development evidence and require another evaluation period. Each dataset can have a different winner, and the champion can vary by series.

## Inventory experiment C

Control: stationary historical last90-day mean with z0.95×historical sample σ×√3 safety stock, lead demand3×mean and7-day target. Treatment: chosen tree calibrated forecast, forecast-derived lead demand and sampled95th-percentile buffer. Same policy engine, receipts-before-demand and orders-after-demand timing, fixed3-day lead, whole-unit orders, no initial receipts/backorders. Starting inventory=ceil(7×historical90-day mean). No EOQ is used because annual demand is not supplied.

**Illustrative assumptions, not business facts:** USD unitcost10, annual holding2/unit, ordering20/order, shortage8/unfilled unit; service95%,coverage7days. Both arms receive exactly the same500 neutral demand paths sampled in circular7-day blocks from observed56-day pre-test demand. The generator does not use either model forecast. Same block indices across series retain common date movement. Actual28-day test replay is a separate secondary scenario. No purchasing-capital cost, profit, supplier disruptions or real customer substitution is modeled.

| dataset | scenario | control_cost | treatment_cost | relative_improvement | control_fill_rate | treatment_fill_rate | control_expected_lost_units | treatment_expected_lost_units | control_average_inventory | treatment_average_inventory | control_probability_any_stockout | treatment_probability_any_stockout | p_value | CI_low | CI_high | practical_success |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| kaggle | historical_block_bootstrap | 147.590674 | 380.683504 | -1.57932 | 0.99982 | 0.983644 | 0.2386 | 29.661533 | 179.123867 | 130.345793 | 0.035 | 0.764333 | 0.001953 | -303.595281 | -172.648375 | False |
| kaggle | actual_test_replay | 118.966553 | 128.266393 | -0.078172 | 1.0 | 0.999327 | 0.0 | 0.833333 | 219.366667 | 171.317857 | 0.0 | 0.1 | 0.039062 | -17.539836 | -2.053388 | False |
| retail | historical_block_bootstrap | 428.616697 | 442.757254 | -0.032991 | 0.993819 | 0.993976 | 26.622 | 25.226133 | 621.764402 | 595.42829 | 0.2512 | 0.2422 | 0.8125 | -140.610268 | 106.27641 | False |
| retail | actual_test_replay | 513.407529 | 500.010221 | 0.026095 | 0.992039 | 0.992466 | 37.533333 | 32.366667 | 620.539286 | 598.380952 | 0.266667 | 0.233333 | 0.9375 | -321.620716 | 330.422633 | False |

Inventory p-values enumerate all2^store_count sign flips of paired mean store cost differences; CIs resample store means4999times. These are **exploratory sensitivity statistics conditional on independent/exchangeable store effects**, not definitive production evidence. Shared market shocks and the common generator can violate that assumption. Only5retail stores give a minimum two-sided exact p of0.0625, so this design cannot reject at0.05 even with unanimous direction.500 simulation paths are numerical integration, not500 independent businesses. No claim of adequate power or confirmed economic superiority is made.

| dataset | scenario | store_clusters | minimum_possible_two_sided_p | approx_stores_for_80pct_power | effect_size_store_paired_dz |
| --- | --- | --- | --- | --- | --- |
| kaggle | historical_block_bootstrap | 10 | 0.001953 | 1782 | -2.096543 |
| kaggle | actual_test_replay | 10 | 0.001953 | 38 | -0.718995 |
| retail | historical_block_bootstrap | 5 | 0.0625 | 407 | -0.091741 |
| retail | actual_test_replay | 5 | 0.0625 | 2202 | 0.031164 |

## Learning curves and overfitting

![Learning curves](experiments/cross_dataset/learning_curves.png)

Both PNG and standalone SVG are saved. Each curve averages30 series; plotted mean series WAPE is not pooled WAPE. Training uses20/40/60/80/100% of each available prefix, retaining the latest observations. Final and development dates remain fixed. Same LightGBM parameters and features at every fraction.300series/window rows record observations, in-sample training MAE/RMSE/WAPE, validation metrics, final metrics and elapsed fit-plus-prediction time. Training errors are teacher-forced supervised fits while holdouts are recursive, so a train/test gap cannot be attributed solely to overfitting. Different prefix lengths also change the recency mix.

| dataset | fraction | development_training_observations | final_training_observations | training_metrics_wape | validation_metrics_wape | final_metrics_wape | final_metrics_rmse | final_metrics_mae | training_seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| kaggle | 0.2 | 337.0 | 359.0 | 0.09439 | 0.131133 | 0.337715 | 15.848256 | 14.377955 | 0.108816 |
| kaggle | 0.4 | 674.0 | 719.0 | 0.106284 | 0.119273 | 0.18058 | 8.826868 | 7.275131 | 0.116865 |
| kaggle | 0.6 | 1011.0 | 1078.0 | 0.112125 | 0.117873 | 0.16188 | 7.962122 | 6.427063 | 0.112484 |
| kaggle | 0.8 | 1348.0 | 1438.0 | 0.115546 | 0.11804 | 0.158793 | 7.782773 | 6.315001 | 0.11489 |
| kaggle | 1.0 | 1686.0 | 1798.0 | 0.119461 | 0.119398 | 0.161084 | 7.764831 | 6.291703 | 0.132395 |
| retail | 0.2 | 118.0 | 140.0 | 0.350554 | 0.736133 | 0.681999 | 112.732384 | 91.894934 | 0.122542 |
| retail | 0.4 | 236.0 | 281.0 | 0.447281 | 0.766887 | 0.692516 | 112.946874 | 93.411527 | 0.115407 |
| retail | 0.6 | 354.0 | 421.0 | 0.49602 | 0.735314 | 0.679956 | 109.720321 | 91.60507 | 0.124055 |
| retail | 0.8 | 472.0 | 562.0 | 0.524257 | 0.745431 | 0.686651 | 110.078762 | 92.141178 | 0.127188 |
| retail | 1.0 | 591.0 | 703.0 | 0.543172 | 0.742812 | 0.676732 | 108.800184 | 91.159027 | 0.120234 |

## Cross-dataset robustness:13 answers

1. Which performs best? The final-window descriptive leaderboard above gives observed scores; development-selected families were ETS vs LightGBM on Kaggle and ETS vs XGBoost on retail. No universal winner is established.

2. Does LightGBM consistently beat XGBoost? Consult the direct paired contrast: direction and adjusted significance differ between datasets; consistency cannot be asserted from one favorable catalog.

3. Do statistical methods win with limited data? Retail ETS outperforms its selected tree in this comparison, but retail also differs in variability and seasonality. This does not isolate sample size.

4. Do extra features help both? B directly tests this. Benefits are not uniform; raw additions may hurt. Feature count is not a quality score.

5. Does complexity cause overfitting? Training/validation gaps and poor final performance are warning signs, not proof that complexity alone caused the gap. Recursive forecasting, distribution change and noise also matter.

6. How does history influence performance? Read the fixed-date learning curves; more history can help, plateau or hurt if older dynamics differ. No guaranteed monotonic improvement.

7. How does variability matter? Retail has highly variable demand and little detected weekly autocorrelation; Kaggle has weekly structure. This makes daily prediction harder in retail, but this is descriptive association.

8. Does calibration differ? Coverage and widths are directly reported by dataset/model. Nominal80% is not a finite-data guarantee; errors are pooled across forecast leads and refits.

9. Are inventory benefits consistent? C reports simulation and replay separately. An apparent saving under example costs is not realized savings and can reverse under different costs or arrival assumptions.

10. Are improvements statistically significant? See Holm-adjusted p-values, block sensitivity and limited temporal replication. The assumptions limit strength of claims, especially inventory.

11. Are they practically meaningful? Five-percent relative gain plus guardrails is the stated screen. Small significant differences can fail it; important-looking differences with wide intervals remain uncertain.

12. Can results generalize? At most to related conditions represented by these sampled stores, products and historical dates, pending independent replication.

13. What prevents generalization? Two datasets, one short final period each, unknown retail provenance, inconsistent metadata, subset catalog sampling, selected model settings, simulation assumptions and prior historical-result exposure.

## Reproducibility and status

All appropriate A/B/D/E fits and C simulations described above were executed; Kaggle D is unavailable; LSTM optional and not implemented. Scripts: experiments/cross_dataset/run_experiments.py, summarize.py and complete_analysis.py. Protocol, selection, raw outputs and source hashes persist. Run with the existing Python environment and documented DYLD_LIBRARY_PATH workaround on this Mac. Plotting packages were installed only under /private/tmp/forecastiq-plot-libs; app dependencies were not changed. Times are machine-specific and include prediction where labeled. No original CSV, live forecast model or application database was modified by the experiment runner. No GitHub push was performed.

Original source files are prerequisites for rerunning; source paths and hashes are in the JSON. Each report is a snapshot of executed offline evidence, not a claim of statistical certainty or deployment success.
