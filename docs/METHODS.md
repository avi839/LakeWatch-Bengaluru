# Methods

## Definitions
* **Class map (JRC yearly classification):** 0 = no data or outside the area that ever held water, 1 = not water, 2 = seasonal water, 3 = permanent water. Pixels are about 30 m (0.00025 degrees).
* **Study window:** the bbox in `config/settings.yaml` (Bengaluru: 1,800 x 2,000 pixels = 3.6 M pixels per year). 38 maps x 3.6 M = 136.8 M pixel-year rows.
* **Water cover of a lake in a year:** `water_share = (seasonal + permanent water pixels inside the outline) / (all pixels inside the outline)`. A pixel that never held water in any year counts as land.
* **Ever-wet pixel:** class >= 1 in any year (max class over time). Class 0 on an ever-wet pixel means "no observation that year".
* **Usable lake-year:** good year (city-wide classified share above `min_valid_pct_city`, which drops 1984-87) AND outline has at least `min_lake_pixels` pixels AND missing/ever-wet share <= `max_missing_fraction`.
* **Area:** `area_ha = outline pixels x pixel_area_m2 / 10,000` (default 755 m2 per pixel at about 13 N; the poster used the same value).

## Pipeline levels
| Level | Content | Where |
|---|---|---|
| L0 | Raw tiles and lake file | `data/raw` |
| L1 | Clipped class maps (`classes/YYYY.npy`), lake raster | `data/interim` |
| L2 | Pixel-year Parquet table (row, col, lake_id, cls), partitioned by year | `data/interim/pixels` |
| L3 | Lake-year time series, city yearly totals | `data/processed` |
| L4 | Trends, change points, windows, ledgers, summary | `data/processed` |

## Spark job (`spark_jobs/aggregate.py`)
Scans every pixel (yearly totals), finds ever-wet pixels with a group-by, joins to lake pixels, aggregates per (lake_id, year). Only the small results are collected. Parquet is written with pyarrow, so no Hadoop/winutils is needed on Windows. `spark_jobs/trend_job.py` runs per-lake statistics in parallel with `groupBy(lake_id).applyInPandas`.

## Statistics (per lake, percent of outline vs year)
* **Which lakes are tested:** at least `min_usable_years` usable years and a peak water cover of at least `min_peak_water_share`.
* **Slope:** Theil-Sen (percentage points per year) with the 95% Theil-Sen interval.
* **Significance:** Mann-Kendall via Kendall's tau (`p_mk`). `direction` uses `p_mk < alpha` (the poster definition). `p_mmk` is the Hamed-Rao autocorrelation-corrected version. `q_mk` is the Benjamini-Hochberg false-discovery adjustment; `direction_fdr` uses it.
* **Bootstrap interval:** moving-block bootstrap of the residuals around the Theil-Sen line (block length about n^(1/3)), `bootstrap.n` draws, seeded per lake.
* **Change point:** Pettitt test. `cp_year` is the first year of the new regime.
* **Windows:** early-versus-late mean water cover in three window pairs (`analysis.windows`). Only lakes with early cover >= `min_peak_water_share` are compared. `persistent_loss` = lost more than `loss_threshold_points` in every window. `net_ha = (late - early) x area_ha`, summed.
* **Rainfall adjustment:** the linear effect of a climate index is removed and the trend of what remains is tested. The index is `data/external/rainfall.csv` if present; otherwise the mean water cover of all OTHER lakes (a regional proxy, labelled `rain_adjust_source`).
* **Ledgers:** hectares gained and lost per valley, custodian and ward (first window).

## Sensitivity runs
Permanent water only; minimum 30 and 50 pixels per lake; maximum 10% and 30% missing; outline shrunk and grown by one pixel. Computed with the NumPy aggregator, which is cross-checked against the Spark job in the tests.

## Limits
30 m pixels miss very small lakes (headline charts use lakes of at least `headline_min_area_ha`). Yearly water follows rainfall. Step changes can come from sensor or processing changes (see figure 10). The JRC v1.4 2016-2021 seasonal water may be overestimated (JRC note). Trends are associations: nothing here proves why a lake changed.
