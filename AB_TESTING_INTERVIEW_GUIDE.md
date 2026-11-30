# A/B testing interview guide

Created for the completed ForecastIQ experiments; no prior guide was found. Answers distinguish measured evidence from assumptions.

## 1. What business question does this project answer?

How much demand to plan for, how uncertain it is, and how replenishment timing and stock buffers affect service and cost.

## 2. What was the additional dataset?

The user-confirmed retail_store_inventory.csv: 73,100 rows, 100 store/product series, 731 daily observations each. It was not a 7,000-row file.

## 3. What was the comparison dataset?

Kaggle store-item sales: 913,000 rows and 500 store/item series. Different duration and demand patterns confound simple size comparisons.

## 4. Did you model every series?

EDA covered all 600 series. Cross-dataset model experiments sampled 30 per dataset with a fixed stratified seed; conclusions are limited to that sample.

## 5. What does WAPE mean?

Sum of absolute prediction errors divided by total absolute actual demand. Lower is better; zero is perfect. It is undefined when the denominator is zero.

## 6. Is 45% WAPE 55% accuracy?

No. It describes error volume relative to demand volume. Subtracting it from 100 does not create a general accuracy probability.

## 7. What is a good WAPE?

There is no universal cutoff. Compare against credible baselines on identical dates and quantify the costs of remaining errors.

## 8. How do MAE and RMSE differ?

MAE measures typical absolute error in units. RMSE puts more weight on large misses because errors are squared before averaging.

## 9. What is MASE?

MAE divided by an in-training naive or seasonal-naive error scale. Below one beats that scale; it is not necessarily a direct comparison to the baseline on the test dates.

## 10. Why report bias?

Signed average error reveals persistent over- or underprediction that absolute metrics conceal. State the sign convention.

## 11. What is P50?

The predicted median. Approximately half of comparable outcomes should fall below it for a well-calibrated continuous distribution; ties affect discrete demand.

## 12. What are P10 and P90?

The 10th and 90th demand percentiles. Together they target central 80% marginal coverage; they do not bound every possible outcome.

## 13. Is 95% coverage always better than 80%?

Not for an intended 80% interval. Excess coverage can indicate unnecessarily wide bounds; evaluate interval width and quantile loss too.

## 14. Why use pinball loss?

It scores quantile forecasts with asymmetric penalties appropriate to each quantile. Lower is better; compare the same quantile across models.

## 15. Can daily P90 values be summed into a total P90?

Generally no. The total distribution depends on dependence between days. Simulate coherent paths or model aggregate demand directly.

## 16. What is a champion model?

The candidate selected by a predefined validation rule for a particular series/run. It need not be the most complex model or remain best forever.

## 17. Why can moving average beat neural models?

Weak predictable signal, limited effective history, noisy targets and estimation error can favor a simple stable predictor.

## 18. How was temporal leakage prevented?

Each forecast origin uses earlier observations only; preprocessing is fit on training data, future demand lags are recursive, and realized future covariates are excluded.

## 19. Can I train December 1 and test December 1–17?

Yes if the training cutoff excludes all demand being evaluated, typically training through November 30 for forecasts starting December 1.

## 20. Why not randomly split daily rows?

Random splitting can expose future patterns and adjacent observations to training. Walk-forward evaluation reproduces the information available at forecast time.

## 21. Why separate development and evaluation?

Model choice on the same observations used to advertise performance produces optimistic selection bias.

## 22. What did the 24-week extension find?

XGBoost/365 won development but scored 61.22% evaluation WAPE; moving average scored 59.91% and ETS 57.03%. Complexity did not reliably win.

## 23. Did you improve the earlier 45% score?

No such claim is supported. It came from different dates/run conditions; comparable-period measurements are required.

## 24. Why are weekly totals easier?

Daily errors can offset across a week. Selected-model weekly-total WAPE was 23.39% versus 61.22% daily, but daily stockouts remain possible.

## 25. What is the statistical experimental unit?

It depends on the contrast. Dates and stores may be correlated; 500 simulation paths are not 500 independent businesses.

## 26. Why use block bootstrap?

Resampling contiguous time blocks retains some temporal dependence. Joint date resampling also retains contemporaneous dependence across series.

## 27. What does a p-value mean?

Under the null and the resampling assumptions, how unusual a statistic at least as extreme would be. It is not the probability the null is true.

## 28. What does a confidence interval mean?

It describes uncertainty under a repeated-sampling procedure and its assumptions. A pointwise interval does not automatically control a family of comparisons.

## 29. Why use Holm correction?

Testing many hypotheses increases false-positive opportunities. Holm adjusts the comparison family while allowing different individual evidence strengths.

## 30. What does 80% power mean?

Under a specified effect, variability, dependence and test, an 80% chance of rejecting a false null. Running an experiment does not guarantee that power.

## 31. Why is power limited here?

The final cross-dataset test contains only 28 days, approximately four weekly blocks. Many rows and many simulation paths do not create independent time evidence.

## 32. What is a minimum detectable effect?

The smallest specified effect a design can detect with chosen power and significance under its assumptions; it depends on effective sample size and noise.

## 33. How did you address hyperparameter tuning?

Cross-dataset experiments used documented fixed settings and development-only family selection; the extension compared predefined history windows. Neither is an exhaustive search.

## 34. What did the learning curves test?

Fractions of earlier training history while preserving validation/test dates. This isolates within-dataset training-size changes better than comparing two unrelated datasets.

## 35. Is the supplied Demand Forecast column safe?

Its unusually close relationship with actual demand raises provenance concerns. It was excluded; availability before the forecast origin must be established before use.

## 36. Do SHAP effects imply causality?

No. They explain a fitted model relative to its reference. A positive price contribution does not establish that raising prices increases real demand.

## 37. Why might external features fail to help?

They may contain weak signal, noisy coding, unavailable future values or unstable relationships. Persisting covariates is a practical assumption, not knowledge of future prices.

## 38. What is inventory position?

On-hand plus on-order minus backorders. It differs from physical stock available now; late arrivals cannot prevent earlier shortages.

## 39. How do service metrics differ?

Fill rate measures units immediately served; stockout-free periods count time periods; cycle service counts qualifying cycles. Their denominators differ.

## 40. Why does a 95% target not guarantee 95% fill?

The target may concern a different service definition, and forecast error, starting shortages, arrival timing and assumptions affect achieved service.

## 41. What did the extension show about inventory cost?

Approximately 0.97% lower illustrative weekly cost, with both policies at 100% fill under generous reset stock. This is not demonstrated real savings or stockout reduction.

## 42. What should be done before deployment?

Lock the candidate, evaluate later untouched dates, continuously replay actual inventory and receipts, supply real costs, and monitor both demand errors and service outcomes.

## 43. Was this a live randomized A/B test?

No. It was paired offline forecasting and simulated/replayed inventory comparison. A live causal test needs randomized operational units and interference-aware design.

## 44. How would you present the result honestly?

The platform supports reproducible comparisons and decision analysis, but simpler models remained competitive and no guaranteed production improvement or achieved 80% power was established.
