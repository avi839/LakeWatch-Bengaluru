# Every poster insight and graph, and where it lives in the project

The final posters are in `poster/` (36 x 48 in organisers' template, A1, A4). Everything they show is produced by this project.

| On the poster | Project output | Command that makes it |
|---|---|---|
| 136.8 M pixel-year records processed in PySpark | `data/processed/summary.json` (`pixel_year_rows`), insight "Scale", `logs/aggregate_run.json` | `aggregate` |
| 181 outlines, 173 usable, 115 trend-tested | `summary.json`, insight "From outlines to tested lakes", figure 15 | `trends` |
| 25 decline, 22 increase, 68 no clear trend; about 6 of 47 could be chance | `summary.json`, insight "Winners and losers", figures 01, 02 | `trends` |
| 13 lakes lost more than 20 points in all three windows | `lake_trends.csv` (`persistent_loss`), `window_changes.parquet`, insight "Lakes that lose water however you slice it" | `trends` |
| Satellite before/after panels (Rampura, Doddanekundi, Ulsoor) | `P3_before_after_poster_lakes.png`, `06_before_after_panels.png`, time-lapse GIFs (`figures --timelapse`), API `/layers/{year}.png` | `figures` |
| City-wide trend map | `05_trend_map.png`, API `/lakes.geojson` | `figures`, `export` |
| Chart "Who is winning, who is losing" (lakes of 10 ha or more, significant trends) | `P1_winners_and_losers.png`; with confidence intervals: `03_ranked_trends_ci.png` | `figures` |
| Chart "Three decline, three gain: year by year" | `P2_year_by_year.png`; with uncertainty ribbons: `11_uncertainty_ribbons.png`; all lakes: `04_lake_atlas.png` | `figures` |
| Region-wide water chart and 5.7 to 4.1 km2 | `17_region_water.png`, `city_yearly.parquet`, insight "Region-wide surface water" | `aggregate`, `figures` |
| Steepest decliners and gainers (10 ha or more) | insight "Steepest trends", `lake_trends.csv` | `trends`, `insights` |
| Net change flips sign with the window (+108, +10, minus 116 ha) | `summary.json` (`window_net_change_ha`), insight "The net change depends on the comparison period" | `trends` |
| Limitations: rainfall-driven years (1991), step changes around 2004 and 2007-10, small lakes | insights "Dry and wet years", "Step changes"; figures 09, 10; `analysis.headline_min_area_ha` | `insights` |
| Study area and method flow (38 maps, 1988-2021, 1,800 x 2,000 pixels) | `window.json`, `study_years.json`, `docs/METHODS.md` | `prepare` |
| Causes of shrinkage and climate effects (+1,028% urban area, 98% encroached, 33 to 41 C, ...) | NOT computed here: they come from published studies, listed with their sources in `docs/LITERATURE.md`. This project maps where water is lost; it does not test causes. | - |

**One file with all the sentences:** `python -m lakewatch insights` writes `outputs/INSIGHTS.md` and `data/processed/insights.json` (also served at `/insights`). All numbers in it are computed from your data.
