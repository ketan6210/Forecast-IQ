# ForecastIQ — consolidated experiment and learning report

Completed November 26, 2026. Offline evidence; no production performance guarantee.

# Additional dataset analysis

Completed November26,2026. The user confirmed the intended file has **73,100 rows**, not approximately7,000. Source: user-provided Downloads/retail_store_inventory.csv; original publisher, collection mechanism and real-business provenance are not independently established. The Kaggle-named local input is the existing Store Item dataset in data/imports; no new external dataset was downloaded.

## Verified datasets

| dataset | rows | columns | series_count | date_min | date_max | mean | median | variance | std | zero_fraction | duplicate_rows | duplicate_keys |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| kaggle | 913000 | 4 | 500 | 2013-01-01 | 2017-12-31 | 52.250287 | 47.0 | 829.505873 | 28.801144 | 1e-06 | 0 | 0 |
| retail | 73100 | 15 | 100 | 2022-01-01 | 2024-01-01 | 136.46487 | 107.0 | 11863.437048 | 108.919406 | 0.004925 | 0 | 0 |

Retail: five stores,20 products,100 combinations,731 consecutive daily observations each. Kaggle:10 stores,50 products,500 combinations,1826 consecutive daily observations each. No missing dates, missing cells, negative targets or duplicate keys in the source files. Variance and standard deviation use ddof=1. Aggregate descriptive moments pool unlike series and should not substitute for series-level diagnostics.

## kaggle columns and values

```json
{
  "column_names": [
    "date",
    "store_id",
    "product_id",
    "units_sold"
  ],
  "dtypes": {
    "date": "object",
    "store_id": "int64",
    "product_id": "int64",
    "units_sold": "int64"
  },
  "missing": {
    "date": 0,
    "store_id": 0,
    "product_id": 0,
    "units_sold": 0
  },
  "demand_quantiles": {
    "0.0": 0.0,
    "0.01": 10.0,
    "0.1": 20.0,
    "0.25": 30.0,
    "0.5": 47.0,
    "0.75": 70.0,
    "0.9": 93.0,
    "0.99": 135.0,
    "1.0": 231.0
  },
  "categorical_values": {}
}
```

## retail columns and values

```json
{
  "column_names": [
    "Date",
    "Store ID",
    "Product ID",
    "Category",
    "Region",
    "Inventory Level",
    "Units Sold",
    "Units Ordered",
    "Demand Forecast",
    "Price",
    "Discount",
    "Weather Condition",
    "Holiday/Promotion",
    "Competitor Pricing",
    "Seasonality"
  ],
  "dtypes": {
    "Date": "object",
    "Store ID": "object",
    "Product ID": "object",
    "Category": "object",
    "Region": "object",
    "Inventory Level": "int64",
    "Units Sold": "int64",
    "Units Ordered": "int64",
    "Demand Forecast": "float64",
    "Price": "float64",
    "Discount": "int64",
    "Weather Condition": "object",
    "Holiday/Promotion": "int64",
    "Competitor Pricing": "float64",
    "Seasonality": "object"
  },
  "missing": {
    "Date": 0,
    "Store ID": 0,
    "Product ID": 0,
    "Category": 0,
    "Region": 0,
    "Inventory Level": 0,
    "Units Sold": 0,
    "Units Ordered": 0,
    "Demand Forecast": 0,
    "Price": 0,
    "Discount": 0,
    "Weather Condition": 0,
    "Holiday/Promotion": 0,
    "Competitor Pricing": 0,
    "Seasonality": 0
  },
  "demand_quantiles": {
    "0.0": 0.0,
    "0.01": 1.0,
    "0.1": 19.0,
    "0.25": 49.0,
    "0.5": 107.0,
    "0.75": 203.0,
    "0.9": 302.0,
    "0.99": 434.0,
    "1.0": 499.0
  },
  "categorical_values": {
    "Store ID": [
      "S001",
      "S002",
      "S003",
      "S004",
      "S005"
    ],
    "Product ID": [
      "P0001",
      "P0002",
      "P0003",
      "P0004",
      "P0005",
      "P0006",
      "P0007",
      "P0008",
      "P0009",
      "P0010",
      "P0011",
      "P0012",
      "P0013",
      "P0014",
      "P0015",
      "P0016",
      "P0017",
      "P0018",
      "P0019",
      "P0020"
    ],
    "Category": [
      "Groceries",
      "Toys",
      "Electronics",
      "Furniture",
      "Clothing"
    ],
    "Region": [
      "North",
      "South",
      "West",
      "East"
    ],
    "Weather Condition": [
      "Rainy",
      "Sunny",
      "Cloudy",
      "Snowy"
    ],
    "Seasonality": [
      "Autumn",
      "Summer",
      "Winter",
      "Spring"
    ]
  }
}
```

## Target and features

Target is Units Sold (retail), units_sold (canonical Kaggle). Date/store/product identify observations, not independent randomized subjects. Retail numerical fields include Inventory Level, Units Sold, Units Ordered, Demand Forecast, Price, Discount, Holiday/Promotion and Competitor Pricing. Categorical fields include Category, Region, Weather Condition and Seasonality, plus identifiers. Discount is in percentage points and is retained as such in the experiment, not silently passed to the canonical0–1 discount field. Holiday/Promotion is one combined binary flag; its two causes cannot be separated. Price and competitor price are historically recorded; whether future values were known is unproven. The experiment therefore uses only lagged observed values, persisted from the forecast origin. Inventory and Units Ordered may reflect contemporaneous decisions; Demand Forecast has unknown generation provenance and differs from actuals only by−10 to+20 units across the file. All are excluded from predictors. Categorical future labels are not treated as known future information.

## Quality and suitability

All five store IDs have more than one Region; all20 product IDs have more than one Category. These inconsistencies limit real-business interpretation. The data might be generated or anonymized, but that is not verified. Correlation with the existing Demand Forecast does not establish legitimate forecasting skill. Outliers are flagged using |y−median| >3.5×1.4826×MAD; when MAD=0 the rule flags none. They are retained because large sales may be real. Weekly seasonality uses ACF(7)>0.25 with at least21 observations, not a significance test. Trend uses normalized linear slope exceeding±0.1, not a causal/time-series stationarity test. ACF/PACF are calculated independently per series, never on concatenated stores. All500 Kaggle series meet the weekly heuristic; zero retail series meet it. Retail trends:14 upward,65 flat,21 downward; Kaggle500 upward. This makes size alone an inadequate explanation for performance differences.

## Every retail series

| dataset | store | sku | n | start | end | mean | median | variance | std | cv | zero_fraction | missing_dates | trend | trend_slope_per_period | seasonality_detected | outlier_count | acf7 | pacf7 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| retail | S001 | P0001 | 731 | 2022-01-01 | 2024-01-01 | 137.30643 | 109.0 | 11704.612822 | 108.187859 | 0.78793 | 0.005472 | 0 | flat | -0.001972 | False | 0 | 0.023817 | 0.02494 |
| retail | S001 | P0002 | 731 | 2022-01-01 | 2024-01-01 | 131.038304 | 105.0 | 10881.247846 | 104.31322 | 0.796051 | 0.00684 | 0 | downward | -0.055747 | False | 1 | 0.010778 | 0.011469 |
| retail | S001 | P0003 | 731 | 2022-01-01 | 2024-01-01 | 141.440492 | 115.0 | 11494.246796 | 107.211225 | 0.757995 | 0.004104 | 0 | flat | 0.017561 | False | 0 | -0.000942 | -0.00469 |
| retail | S001 | P0004 | 731 | 2022-01-01 | 2024-01-01 | 140.904241 | 107.0 | 12914.985338 | 113.644117 | 0.806534 | 0.005472 | 0 | flat | 0.015529 | False | 0 | -0.080203 | -0.077956 |
| retail | S001 | P0005 | 731 | 2022-01-01 | 2024-01-01 | 133.129959 | 104.0 | 11528.074868 | 107.368873 | 0.806497 | 0.001368 | 0 | flat | 0.006632 | False | 6 | -0.008288 | -0.001682 |
| retail | S001 | P0006 | 731 | 2022-01-01 | 2024-01-01 | 130.673051 | 99.0 | 11884.327204 | 109.015261 | 0.83426 | 0.002736 | 0 | flat | -0.005039 | False | 8 | 0.004378 | 0.006115 |
| retail | S001 | P0007 | 731 | 2022-01-01 | 2024-01-01 | 137.823529 | 110.0 | 12365.194843 | 111.198898 | 0.806821 | 0.008208 | 0 | downward | -0.041327 | False | 0 | 0.00282 | -0.000853 |
| retail | S001 | P0008 | 731 | 2022-01-01 | 2024-01-01 | 137.132695 | 110.0 | 11815.482368 | 108.699045 | 0.792656 | 0.00684 | 0 | flat | 0.009892 | False | 2 | -0.003281 | -0.011151 |
| retail | S001 | P0009 | 731 | 2022-01-01 | 2024-01-01 | 131.436389 | 103.0 | 11467.583277 | 107.086803 | 0.814742 | 0.002736 | 0 | upward | 0.049532 | False | 0 | -0.021397 | -0.02012 |
| retail | S001 | P0010 | 731 | 2022-01-01 | 2024-01-01 | 132.361149 | 102.0 | 11218.277612 | 105.916371 | 0.800207 | 0.010944 | 0 | upward | 0.031703 | False | 4 | 0.004797 | 0.000568 |
| retail | S001 | P0011 | 731 | 2022-01-01 | 2024-01-01 | 132.492476 | 102.0 | 12078.592752 | 109.902651 | 0.829501 | 0.008208 | 0 | upward | 0.034657 | False | 7 | 0.061289 | 0.061166 |
| retail | S001 | P0012 | 731 | 2022-01-01 | 2024-01-01 | 128.391245 | 100.0 | 10453.074115 | 102.240276 | 0.796318 | 0.005472 | 0 | flat | 0.012849 | False | 3 | -0.003221 | -0.005421 |
| retail | S001 | P0013 | 731 | 2022-01-01 | 2024-01-01 | 132.874145 | 105.0 | 11916.148522 | 109.161113 | 0.821538 | 0.00684 | 0 | flat | -0.001045 | False | 4 | -0.020929 | -0.023199 |
| retail | S001 | P0014 | 731 | 2022-01-01 | 2024-01-01 | 136.621067 | 109.0 | 12247.227446 | 110.667192 | 0.81003 | 0.008208 | 0 | upward | 0.030821 | False | 3 | 0.017151 | 0.017725 |
| retail | S001 | P0015 | 731 | 2022-01-01 | 2024-01-01 | 137.886457 | 107.0 | 12724.752844 | 112.804046 | 0.818094 | 0.00684 | 0 | flat | -0.006388 | False | 0 | -0.047691 | -0.034181 |
| retail | S001 | P0016 | 731 | 2022-01-01 | 2024-01-01 | 132.932969 | 102.0 | 11564.621528 | 107.53893 | 0.808971 | 0.00684 | 0 | upward | 0.03789 | False | 8 | -0.002613 | -0.004589 |
| retail | S001 | P0017 | 731 | 2022-01-01 | 2024-01-01 | 136.4487 | 106.0 | 11873.453187 | 108.965376 | 0.798581 | 0.005472 | 0 | upward | 0.030768 | False | 2 | 0.038123 | 0.039971 |
| retail | S001 | P0018 | 731 | 2022-01-01 | 2024-01-01 | 138.816689 | 109.0 | 11902.18005 | 109.097113 | 0.785908 | 0.002736 | 0 | flat | -0.005842 | False | 3 | 0.031996 | 0.029469 |
| retail | S001 | P0019 | 731 | 2022-01-01 | 2024-01-01 | 134.730506 | 107.0 | 12000.46289 | 109.546624 | 0.81308 | 0.008208 | 0 | flat | -0.011172 | False | 4 | -0.018571 | -0.015176 |
| retail | S001 | P0020 | 731 | 2022-01-01 | 2024-01-01 | 138.363885 | 110.0 | 12375.560557 | 111.245497 | 0.804007 | 0.001368 | 0 | downward | -0.035708 | False | 0 | 0.039334 | 0.0329 |
| retail | S002 | P0001 | 731 | 2022-01-01 | 2024-01-01 | 145.005472 | 112.0 | 12899.115039 | 113.574271 | 0.783241 | 0.002736 | 0 | flat | 0.019078 | False | 0 | -0.043976 | -0.037445 |
| retail | S002 | P0002 | 731 | 2022-01-01 | 2024-01-01 | 128.786594 | 97.0 | 11246.800971 | 106.050936 | 0.823463 | 0.001368 | 0 | flat | -0.012335 | False | 8 | 0.001114 | 0.00206 |
| retail | S002 | P0003 | 731 | 2022-01-01 | 2024-01-01 | 133.005472 | 101.0 | 12396.19723 | 111.338211 | 0.837095 | 0.002736 | 0 | flat | 0.017815 | False | 6 | 0.027381 | 0.027662 |
| retail | S002 | P0004 | 731 | 2022-01-01 | 2024-01-01 | 138.426813 | 112.0 | 11804.058677 | 108.646485 | 0.784866 | 0.001368 | 0 | downward | -0.033884 | False | 1 | -0.028578 | -0.024844 |
| retail | S002 | P0005 | 731 | 2022-01-01 | 2024-01-01 | 132.571819 | 104.0 | 10906.973944 | 104.436459 | 0.787773 | 0.002736 | 0 | flat | 0.004079 | False | 2 | 0.040041 | 0.035974 |
| retail | S002 | P0006 | 731 | 2022-01-01 | 2024-01-01 | 133.266758 | 103.0 | 11034.447921 | 105.04498 | 0.788231 | 0.005472 | 0 | downward | -0.03764 | False | 5 | -0.057629 | -0.057041 |
| retail | S002 | P0007 | 731 | 2022-01-01 | 2024-01-01 | 137.621067 | 101.0 | 12717.454843 | 112.771693 | 0.819436 | 0.00684 | 0 | flat | 0.008444 | False | 4 | 0.025506 | 0.028883 |
| retail | S002 | P0008 | 731 | 2022-01-01 | 2024-01-01 | 128.898769 | 97.0 | 11416.888368 | 106.84984 | 0.828944 | 0.005472 | 0 | upward | 0.030263 | False | 9 | -0.003433 | -0.004394 |
| retail | S002 | P0009 | 731 | 2022-01-01 | 2024-01-01 | 144.153215 | 118.0 | 12638.620329 | 112.421619 | 0.779876 | 0.002736 | 0 | flat | -0.0077 | False | 0 | 0.019022 | 0.021697 |
| retail | S002 | P0010 | 731 | 2022-01-01 | 2024-01-01 | 135.447332 | 101.0 | 12739.39551 | 112.868931 | 0.833305 | 0.001368 | 0 | flat | -0.009008 | False | 8 | 0.028543 | 0.036615 |
| retail | S002 | P0011 | 731 | 2022-01-01 | 2024-01-01 | 135.629275 | 109.0 | 11813.466484 | 108.689772 | 0.801374 | 0.001368 | 0 | flat | 0.007371 | False | 2 | -0.009026 | -0.003384 |
| retail | S002 | P0012 | 731 | 2022-01-01 | 2024-01-01 | 140.257182 | 111.0 | 12494.383082 | 111.778276 | 0.796952 | 0.0 | 0 | flat | 0.018488 | False | 1 | -0.031087 | -0.029328 |
| retail | S002 | P0013 | 731 | 2022-01-01 | 2024-01-01 | 134.221614 | 102.0 | 11280.679587 | 106.210544 | 0.791307 | 0.002736 | 0 | downward | -0.020624 | False | 6 | 0.035567 | 0.035666 |
| retail | S002 | P0014 | 731 | 2022-01-01 | 2024-01-01 | 134.406293 | 106.0 | 11027.896344 | 105.013791 | 0.781316 | 0.004104 | 0 | flat | -0.00754 | False | 1 | -0.029994 | -0.023041 |
| retail | S002 | P0015 | 731 | 2022-01-01 | 2024-01-01 | 130.787962 | 101.0 | 10816.246759 | 104.001186 | 0.795189 | 0.00684 | 0 | downward | -0.019675 | False | 2 | 0.022461 | 0.023917 |
| retail | S002 | P0016 | 731 | 2022-01-01 | 2024-01-01 | 138.247606 | 108.0 | 11752.594772 | 108.409385 | 0.784168 | 0.00684 | 0 | flat | 0.002775 | False | 1 | -0.028982 | -0.025097 |
| retail | S002 | P0017 | 731 | 2022-01-01 | 2024-01-01 | 132.310534 | 101.0 | 11334.428094 | 106.463271 | 0.804647 | 0.010944 | 0 | flat | -0.013425 | False | 2 | 0.037003 | 0.03632 |
| retail | S002 | P0018 | 731 | 2022-01-01 | 2024-01-01 | 140.194254 | 114.0 | 12429.129337 | 111.486005 | 0.795225 | 0.010944 | 0 | flat | 0.010707 | False | 0 | -0.04011 | -0.042838 |
| retail | S002 | P0019 | 731 | 2022-01-01 | 2024-01-01 | 131.826265 | 100.0 | 11541.549227 | 107.431603 | 0.814948 | 0.005472 | 0 | flat | -0.00244 | False | 8 | -0.005616 | -0.010256 |
| retail | S002 | P0020 | 731 | 2022-01-01 | 2024-01-01 | 144.108071 | 119.0 | 12890.545839 | 113.53654 | 0.787857 | 0.004104 | 0 | flat | -0.001887 | False | 0 | -0.004293 | 0.00221 |
| retail | S003 | P0001 | 731 | 2022-01-01 | 2024-01-01 | 129.439124 | 100.0 | 11311.874029 | 106.357294 | 0.821678 | 0.00684 | 0 | flat | -0.004594 | False | 3 | 0.013473 | 0.014483 |
| retail | S003 | P0002 | 731 | 2022-01-01 | 2024-01-01 | 142.749658 | 118.0 | 12537.733133 | 111.972019 | 0.784394 | 0.00684 | 0 | upward | 0.02294 | False | 0 | -0.01862 | -0.015648 |
| retail | S003 | P0003 | 731 | 2022-01-01 | 2024-01-01 | 126.615595 | 99.0 | 10589.867099 | 102.90708 | 0.812752 | 0.004104 | 0 | flat | -0.007152 | False | 0 | -0.02342 | -0.031082 |
| retail | S003 | P0004 | 731 | 2022-01-01 | 2024-01-01 | 132.229822 | 103.0 | 11001.169027 | 104.886458 | 0.793213 | 0.00684 | 0 | flat | 0.001704 | False | 1 | 0.008243 | -0.000191 |
| retail | S003 | P0005 | 731 | 2022-01-01 | 2024-01-01 | 144.19699 | 121.0 | 11955.226895 | 109.33996 | 0.758268 | 0.004104 | 0 | downward | -0.035909 | False | 0 | -0.016264 | -0.016726 |
| retail | S003 | P0006 | 731 | 2022-01-01 | 2024-01-01 | 139.771546 | 107.0 | 13018.653217 | 114.099313 | 0.816327 | 0.001368 | 0 | downward | -0.027662 | False | 0 | 0.021562 | 0.025973 |
| retail | S003 | P0007 | 731 | 2022-01-01 | 2024-01-01 | 138.801642 | 110.0 | 12273.953751 | 110.787877 | 0.798174 | 0.001368 | 0 | flat | 0.00296 | False | 2 | -0.02194 | -0.02091 |
| retail | S003 | P0008 | 731 | 2022-01-01 | 2024-01-01 | 133.876881 | 105.0 | 12046.949205 | 109.758595 | 0.819847 | 0.005472 | 0 | flat | -0.012637 | False | 1 | -0.003333 | 0.007452 |
| retail | S003 | P0009 | 731 | 2022-01-01 | 2024-01-01 | 140.467852 | 114.0 | 12704.476705 | 112.714137 | 0.802419 | 0.001368 | 0 | flat | 0.011811 | False | 0 | 0.011101 | 0.000851 |
| retail | S003 | P0010 | 731 | 2022-01-01 | 2024-01-01 | 136.008208 | 106.0 | 11951.487604 | 109.322859 | 0.803796 | 0.009576 | 0 | upward | 0.021628 | False | 1 | 0.05623 | 0.057321 |
| retail | S003 | P0011 | 731 | 2022-01-01 | 2024-01-01 | 138.703146 | 114.0 | 11799.104908 | 108.623685 | 0.783138 | 0.005472 | 0 | flat | 0.016847 | False | 2 | 0.003575 | 0.002442 |
| retail | S003 | P0012 | 731 | 2022-01-01 | 2024-01-01 | 137.522572 | 108.0 | 12523.452572 | 111.908233 | 0.813744 | 0.00684 | 0 | downward | -0.040582 | False | 1 | -0.004914 | -0.009367 |
| retail | S003 | P0013 | 731 | 2022-01-01 | 2024-01-01 | 147.030096 | 123.0 | 12679.549778 | 112.603507 | 0.765853 | 0.004104 | 0 | flat | 0.000592 | False | 0 | -0.013319 | -0.007683 |
| retail | S003 | P0014 | 731 | 2022-01-01 | 2024-01-01 | 143.896033 | 117.0 | 12774.35356 | 113.023686 | 0.785454 | 0.00684 | 0 | flat | 0.005498 | False | 0 | -0.039151 | -0.043939 |
| retail | S003 | P0015 | 731 | 2022-01-01 | 2024-01-01 | 138.329685 | 112.0 | 11666.593898 | 108.012008 | 0.78083 | 0.010944 | 0 | flat | 0.006881 | False | 0 | -0.008868 | -0.012315 |
| retail | S003 | P0016 | 731 | 2022-01-01 | 2024-01-01 | 141.779754 | 109.0 | 12466.821288 | 111.654921 | 0.787524 | 0.0 | 0 | flat | -0.004663 | False | 3 | -0.039964 | -0.040359 |
| retail | S003 | P0017 | 731 | 2022-01-01 | 2024-01-01 | 143.045144 | 123.0 | 11615.637685 | 107.775868 | 0.75344 | 0.002736 | 0 | flat | 0.01218 | False | 0 | -0.012682 | -0.010949 |
| retail | S003 | P0018 | 731 | 2022-01-01 | 2024-01-01 | 132.02052 | 103.0 | 11729.521496 | 108.302915 | 0.820349 | 0.005472 | 0 | upward | 0.019002 | False | 6 | -0.025161 | -0.026753 |
| retail | S003 | P0019 | 731 | 2022-01-01 | 2024-01-01 | 142.987688 | 115.0 | 12365.412177 | 111.199875 | 0.777688 | 0.008208 | 0 | flat | 0.013301 | False | 0 | -0.004734 | -0.006627 |
| retail | S003 | P0020 | 731 | 2022-01-01 | 2024-01-01 | 137.554036 | 108.0 | 11773.548788 | 108.505985 | 0.788824 | 0.005472 | 0 | flat | 0.006428 | False | 3 | -0.009941 | -0.008645 |
| retail | S004 | P0001 | 731 | 2022-01-01 | 2024-01-01 | 138.536252 | 109.0 | 12314.092862 | 110.968882 | 0.80101 | 0.004104 | 0 | flat | -0.013215 | False | 3 | 0.004741 | 0.003295 |
| retail | S004 | P0002 | 731 | 2022-01-01 | 2024-01-01 | 130.4487 | 108.0 | 10700.732639 | 103.444346 | 0.792989 | 0.004104 | 0 | downward | -0.026912 | False | 3 | 0.025005 | 0.028101 |
| retail | S004 | P0003 | 731 | 2022-01-01 | 2024-01-01 | 129.187415 | 95.0 | 11547.177156 | 107.457792 | 0.831798 | 0.004104 | 0 | downward | -0.022046 | False | 5 | 0.009488 | 0.010713 |
| retail | S004 | P0004 | 731 | 2022-01-01 | 2024-01-01 | 131.072503 | 106.0 | 11474.034462 | 107.11692 | 0.817234 | 0.010944 | 0 | downward | -0.027897 | False | 1 | 0.036565 | 0.03547 |
| retail | S004 | P0005 | 731 | 2022-01-01 | 2024-01-01 | 137.221614 | 111.0 | 11466.827532 | 107.083274 | 0.780367 | 0.008208 | 0 | downward | -0.029666 | False | 0 | -0.002872 | -0.00672 |
| retail | S004 | P0006 | 731 | 2022-01-01 | 2024-01-01 | 141.103967 | 113.0 | 11758.457669 | 108.436422 | 0.768486 | 0.004104 | 0 | flat | 0.008843 | False | 1 | 0.00062 | -0.006187 |
| retail | S004 | P0007 | 731 | 2022-01-01 | 2024-01-01 | 130.381669 | 100.0 | 11201.515773 | 105.837214 | 0.811749 | 0.009576 | 0 | downward | -0.029406 | False | 14 | 0.005918 | 0.007448 |
| retail | S004 | P0008 | 731 | 2022-01-01 | 2024-01-01 | 134.570451 | 106.0 | 11435.56592 | 106.937206 | 0.794656 | 0.001368 | 0 | flat | 0.005263 | False | 0 | 0.013367 | 0.013264 |
| retail | S004 | P0009 | 731 | 2022-01-01 | 2024-01-01 | 134.596443 | 99.0 | 12658.112261 | 112.508276 | 0.835893 | 0.004104 | 0 | upward | 0.019793 | False | 5 | -0.043534 | -0.050535 |
| retail | S004 | P0010 | 731 | 2022-01-01 | 2024-01-01 | 137.794802 | 108.0 | 12350.401672 | 111.132361 | 0.806506 | 0.004104 | 0 | downward | -0.034236 | False | 10 | 0.007492 | 0.011023 |
| retail | S004 | P0011 | 731 | 2022-01-01 | 2024-01-01 | 139.738714 | 113.0 | 11368.49191 | 106.62313 | 0.763018 | 0.001368 | 0 | flat | -0.000455 | False | 2 | -0.0045 | -0.005976 |
| retail | S004 | P0012 | 731 | 2022-01-01 | 2024-01-01 | 131.774282 | 105.0 | 10807.681858 | 103.960001 | 0.788925 | 0.001368 | 0 | flat | -0.001676 | False | 7 | 0.020054 | 0.007873 |
| retail | S004 | P0013 | 731 | 2022-01-01 | 2024-01-01 | 131.393981 | 102.0 | 10990.592512 | 104.836027 | 0.797875 | 0.005472 | 0 | downward | -0.024124 | False | 3 | -0.041909 | -0.046017 |
| retail | S004 | P0014 | 731 | 2022-01-01 | 2024-01-01 | 142.139535 | 115.0 | 12320.185983 | 110.996333 | 0.780897 | 0.004104 | 0 | flat | -0.01635 | False | 0 | 0.013169 | 0.016343 |
| retail | S004 | P0015 | 731 | 2022-01-01 | 2024-01-01 | 137.70725 | 111.0 | 11707.582673 | 108.201584 | 0.785736 | 0.004104 | 0 | upward | 0.025883 | False | 1 | 0.026636 | 0.026821 |
| retail | S004 | P0016 | 731 | 2022-01-01 | 2024-01-01 | 143.333789 | 123.0 | 11598.858295 | 107.697996 | 0.751379 | 0.002736 | 0 | flat | 0.015351 | False | 0 | -0.02379 | -0.018758 |
| retail | S004 | P0017 | 731 | 2022-01-01 | 2024-01-01 | 135.599179 | 110.0 | 11583.654191 | 107.627386 | 0.793717 | 0.004104 | 0 | flat | 0.006165 | False | 0 | 0.024589 | 0.023275 |
| retail | S004 | P0018 | 731 | 2022-01-01 | 2024-01-01 | 128.622435 | 101.0 | 10757.166838 | 103.716763 | 0.806366 | 0.00684 | 0 | flat | -0.00165 | False | 8 | 0.048636 | 0.045328 |
| retail | S004 | P0019 | 731 | 2022-01-01 | 2024-01-01 | 136.522572 | 102.0 | 12226.556682 | 110.573761 | 0.80993 | 0.00684 | 0 | flat | 0.00342 | False | 1 | -0.005308 | 0.000912 |
| retail | S004 | P0020 | 731 | 2022-01-01 | 2024-01-01 | 135.839945 | 111.0 | 11388.997635 | 106.719247 | 0.785625 | 0.009576 | 0 | flat | 0.015951 | False | 3 | -0.003825 | -0.018667 |
| retail | S005 | P0001 | 731 | 2022-01-01 | 2024-01-01 | 131.05472 | 99.0 | 11428.775084 | 106.905449 | 0.815731 | 0.005472 | 0 | flat | 0.017085 | False | 14 | 0.0329 | 0.027216 |
| retail | S005 | P0002 | 731 | 2022-01-01 | 2024-01-01 | 134.318741 | 108.0 | 11194.973607 | 105.806302 | 0.787726 | 0.001368 | 0 | upward | 0.022542 | False | 0 | 0.014435 | 0.007383 |
| retail | S005 | P0003 | 731 | 2022-01-01 | 2024-01-01 | 144.5513 | 118.0 | 12527.379214 | 111.925775 | 0.774298 | 0.002736 | 0 | flat | 0.000919 | False | 0 | 0.037596 | 0.039037 |
| retail | S005 | P0004 | 731 | 2022-01-01 | 2024-01-01 | 135.206566 | 107.0 | 12495.202477 | 111.781942 | 0.826749 | 0.008208 | 0 | flat | 0.006276 | False | 2 | -0.02363 | -0.028172 |
| retail | S005 | P0005 | 731 | 2022-01-01 | 2024-01-01 | 141.864569 | 115.0 | 11188.347387 | 105.774985 | 0.745605 | 0.0 | 0 | flat | 0.013128 | False | 3 | 0.036618 | 0.037816 |
| retail | S005 | P0006 | 731 | 2022-01-01 | 2024-01-01 | 135.254446 | 105.0 | 11487.291333 | 107.178782 | 0.792423 | 0.008208 | 0 | upward | 0.026829 | False | 3 | 0.014435 | 0.02207 |
| retail | S005 | P0007 | 731 | 2022-01-01 | 2024-01-01 | 138.437756 | 108.0 | 12516.457422 | 111.876974 | 0.808139 | 0.001368 | 0 | flat | -0.014731 | False | 1 | 0.035889 | 0.030985 |
| retail | S005 | P0008 | 731 | 2022-01-01 | 2024-01-01 | 133.870041 | 102.0 | 12365.540622 | 111.200452 | 0.83066 | 0.002736 | 0 | flat | 0.003222 | False | 13 | -0.032316 | -0.033301 |
| retail | S005 | P0009 | 731 | 2022-01-01 | 2024-01-01 | 136.194254 | 108.0 | 11616.617008 | 107.780411 | 0.791373 | 0.002736 | 0 | downward | -0.040657 | False | 1 | -0.029786 | -0.023043 |
| retail | S005 | P0010 | 731 | 2022-01-01 | 2024-01-01 | 137.552668 | 107.0 | 11981.217428 | 109.458748 | 0.795759 | 0.00684 | 0 | downward | -0.03803 | False | 2 | -0.05902 | -0.058364 |
| retail | S005 | P0011 | 731 | 2022-01-01 | 2024-01-01 | 136.55814 | 111.0 | 11558.386684 | 107.509938 | 0.787283 | 0.004104 | 0 | flat | 0.008541 | False | 0 | 0.057983 | 0.061023 |
| retail | S005 | P0012 | 731 | 2022-01-01 | 2024-01-01 | 134.653899 | 104.0 | 11746.125255 | 108.379543 | 0.804875 | 0.004104 | 0 | flat | 0.012092 | False | 3 | -0.085267 | -0.082107 |
| retail | S005 | P0013 | 731 | 2022-01-01 | 2024-01-01 | 139.321477 | 112.0 | 11515.952675 | 107.312407 | 0.77025 | 0.002736 | 0 | flat | -0.00881 | False | 2 | 0.070508 | 0.071616 |
| retail | S005 | P0014 | 731 | 2022-01-01 | 2024-01-01 | 137.358413 | 106.0 | 12358.00835 | 111.166579 | 0.809318 | 0.004104 | 0 | downward | -0.021537 | False | 0 | 0.046383 | 0.044711 |
| retail | S005 | P0015 | 731 | 2022-01-01 | 2024-01-01 | 149.246238 | 117.0 | 13381.703667 | 115.679314 | 0.77509 | 0.004104 | 0 | downward | -0.023317 | False | 0 | -0.004884 | -0.004981 |
| retail | S005 | P0016 | 731 | 2022-01-01 | 2024-01-01 | 139.290014 | 114.0 | 12449.351393 | 111.576662 | 0.801038 | 0.005472 | 0 | flat | -0.003018 | False | 0 | -0.011581 | -0.007595 |
| retail | S005 | P0017 | 731 | 2022-01-01 | 2024-01-01 | 137.288646 | 106.0 | 11797.71246 | 108.617275 | 0.79116 | 0.002736 | 0 | flat | -0.007246 | False | 1 | 0.02456 | 0.032559 |
| retail | S005 | P0018 | 731 | 2022-01-01 | 2024-01-01 | 134.150479 | 102.0 | 12055.160887 | 109.795997 | 0.818454 | 0.00684 | 0 | flat | -0.007572 | False | 7 | -0.014251 | -0.016839 |
| retail | S005 | P0019 | 731 | 2022-01-01 | 2024-01-01 | 135.053352 | 106.0 | 11806.560163 | 108.657996 | 0.804556 | 0.005472 | 0 | flat | 0.004956 | False | 4 | -0.02206 | -0.023814 |
| retail | S005 | P0020 | 731 | 2022-01-01 | 2024-01-01 | 138.673051 | 110.0 | 12352.258711 | 111.140716 | 0.801459 | 0.00684 | 0 | flat | -0.006781 | False | 4 | -0.028451 | -0.023254 |

Full lag0–60 ACF/PACF arrays and outlier dates are saved in CROSS_DATASET_EXPERIMENT_RESULTS.json; all600 series summaries are in experiments/cross_dataset/all_series_diagnostics.csv. Historical availability supports the tested models, including N-BEATS (591 earliest retail training observations), but eligibility is not proof of suitability or predictive signal.


---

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


---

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

- [Daily actuals, predictions and quantiles](experiments/forecast_improvement/archive_v1/selected_model_daily_predictions.csv)
- [All model/window metrics](experiments/forecast_improvement/archive_v1/model_window_summary.csv)
- [Protocol](experiments/forecast_improvement/archive_v1/protocol.json)
- [Runner](experiments/forecast_improvement/archive_v1/run.py)
- [Paired comparisons](experiments/forecast_improvement/archive_v1/paired_comparisons.json)
- [Inventory replay](experiments/forecast_improvement/archive_v1/inventory_replay.json)


---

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
