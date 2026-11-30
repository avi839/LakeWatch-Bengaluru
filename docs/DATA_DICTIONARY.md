# Data dictionary

## data/interim
* `pixels/year=YYYY/part-0.parquet`: `row` (int16), `col` (int16), `lake_id` (0 = outside all lakes), `cls` (0-3). `year` comes from the folder name.
* `lake_raster.npy`: lake id per pixel (int16). `classes/YYYY.npy`: class map per year (int8). `window.json`: bbox, shape, transform, years, row counts.
* `lakes_clean.geojson`, `lakes_attrs.csv`: lake_id, name, valley, custodian, ward, ward_no, source_area_m2, lon, lat, dist_centre_km, n_pix, area_ha.

## data/processed
**lake_year.parquet** (one row per lake and year): lake_id, year, n_pix, water, seasonal, permanent, missing, ever_n, miss_frac, water_share, perm_share, usable.

**city_yearly.parquet**: year, n, nodata, seasonal, permanent, valid_pct, perm_km2, seas_km2, tot_km2.

**lake_trends.parquet / .csv** (one row per lake): lake_id, name, valley, custodian, ward, ward_no, lon, lat, dist_centre_km, n_pix, area_ha, usable_years, peak_share; n_years, first_year, last_year, mean_pct, max_pct; slope_pp_yr, slope_lo, slope_hi (Theil-Sen and 95% interval); tau, p_mk, p_mmk, q_mk, q_mmk; boot_lo, boot_hi; cp_year, cp_p, step_before, step_after; early_share, late_share, change_pp, change_ha (first window); tested; direction (decline / increase / none / not tested, using p_mk); direction_fdr; persistent_loss; status; adj_slope, adj_lo, adj_hi, adj_p, rain_beta, rain_r2, rain_adjust_source.

**window_changes.parquet**: lake_id, early, late (shares 0-1), change_pp, net_ha, window, window_label.
**changepoints.csv**: lake_id, name, area_ha, cp_year, cp_p, step_before, step_after.
**ledger_valley.csv / ledger_custodian.csv / ledger_ward.csv**: group, n_lakes, n_decline, n_increase, loss_ha, gain_ha, net_change_ha.
**sensitivity.csv**: variant, lakes_tested, sig_decline, sig_increase, persistent_loss, net_change_ha_window1.
**summary.json**: all headline counts (poster numbers), plus FDR counts, window net changes, region-wide water in km2, study years.
**insights.json**: list of {id, title, text, figures[], data} (also `outputs/INSIGHTS.md`).
**study_years.json**: years with usable satellite data. **layers_info.json**: bounds, shape, years, class legend. **timeseries.json**: per lake years, water_pct, permanent_pct, usable. **lakes_trends.geojson**: lake polygons with the trend columns.
**validation_sample.csv / validation_scores.json**, **benchmark_results.csv**, **monitoring_observations.parquet / monitoring_status.csv** (optional stages).
