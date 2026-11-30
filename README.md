# LakeWatch Bengaluru

A big-data (PySpark) satellite observatory for 34 years of urban lake change. It turns the Lake 2026 poster analysis into a complete project that runs on your own laptop: download, prepare, Spark aggregation, robust statistics, 17 insight graphs, an API for your frontend, a near-real-time monitor and a validation toolkit.

**Not included:** the frontend. The API in this project is built for it (see `docs/API.md`).

## 1. What you need

| Need | Notes |
|---|---|
| Python 3.10, 3.11 or 3.12 | 3.13 is not supported yet by PySpark |
| Java JDK 17 (21 also works) | PySpark needs it. Check with `java -version` |
| 8 GB RAM recommended, 4 GB minimum | Set `spark.driver_memory` in `config/settings.yaml` (default 4g) |
| About 3 GB free disk | 0.7 GB of tiles plus the pixel-year table |
| VS Code (recommended) | Open this folder; `.vscode/` has debug configurations |

**Windows:** works natively. If Spark gives errors, use WSL2 (Ubuntu) instead; the commands are identical. See `docs/TROUBLESHOOTING.md`.

## 2. Install (5 minutes)

```bash
# in the project folder
python -m venv .venv
# Windows:  .venv\Scripts\activate        Mac/Linux:  source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
python -m lakewatch doctor        # must end with ALL GOOD
```

## 3. Test the install with synthetic data (2-3 minutes, no downloads)

```bash
python -m lakewatch demo
```

This builds fake satellite maps with known answers, runs the whole pipeline and writes figures to `data_demo/figures`. Sample results are already in `examples/demo_outputs/`.

## 4. Run on the real Bengaluru data

1. Copy the lake outline file you used for the poster (the ATREE-CSEI map from OpenCity, `.kml`) into `data/raw/lakes/`. Use the same file so lake ids match the poster.
2. Run everything:

```bash
python -m lakewatch download      # 38 yearly maps, about 0.7 GB (JRC open data server)
python -m lakewatch all           # validate, prepare, Spark aggregate, trends, sensitivity, export, figures, insights, golden check
```

Windows shortcut: `run_all.bat`. Linux/Mac: `./run_all.sh`.

The last step compares your numbers with the poster (`config/golden.yaml`): 136.8 M pixel-year rows, 181 outlines, 173 usable, 115 tested, 25 decline, 22 increase, 68 no clear trend, 13 persistent-loss lakes, and the three window net changes. `python -m lakewatch verify-golden` repeats that check.

**Honest status:** the code was tested end to end on synthetic data with known answers (22 automated tests pass). It could not be run against the real JRC download or the live Sentinel service where it was written, so the golden check is your first real-data proof. If a number differs, `docs/METHODS.md` explains every definition.

## 5. Where things end up

| Folder | Content |
|---|---|
| `data/raw` | Downloaded tiles, your lake file, `manifest.json` (source URL, size, SHA-256 of every file) |
| `data/interim` | L1/L2: lake raster, class maps, the pixel-year Parquet table |
| `data/processed` | L3/L4: `lake_year.parquet`, `lake_trends.csv`, change points, ledgers, `summary.json`, GeoJSON for the API |
| `outputs/figures` | The insight graph gallery (PNG, one interactive Sankey HTML, optional GIF time-lapses) |
| `outputs/INSIGHTS.md` | All headline insights as sentences, computed from the data |
| `logs` | Run logs with timings and row counts |

All columns are described in `docs/DATA_DICTIONARY.md`.

## 6. Commands

| Command | What it does |
|---|---|
| `doctor` | Checks Python, Java, packages and starts a test Spark job |
| `demo` | Whole pipeline on synthetic data |
| `download` | Fetch the JRC yearly maps (`--years 1988-1995`, `--dry-run`) |
| `validate` | Quality gates on inputs |
| `prepare` | Build the lake raster and the 136.8 M row pixel-year table |
| `aggregate` | PySpark job: pixel-year table to lake-year time series |
| `trends` | Theil-Sen, Mann-Kendall, FDR, bootstrap intervals, change points, rainfall adjustment, ledgers |
| `sensitivity` | 8 re-runs with different analysis choices |
| `export` | API-ready GeoJSON and time series |
| `figures` | The graph gallery (`--timelapse` for GIFs) |
| `insights` | Writes every poster insight as sentences computed from your data: `outputs/INSIGHTS.md` |
| `all` | validate, prepare, aggregate, trends, sensitivity, export, figures, insights, golden check |
| `serve` | Start the API at http://127.0.0.1:8000/docs |
| `benchmark` | Time NumPy vs pandas vs DuckDB vs Spark on growing volumes |
| `validation-sample` / `validation-score` | Independent accuracy check against high-resolution imagery |
| `monitor` | Latest Sentinel-2 water per lake (needs `pip install pystac-client`) |
| `verify-golden` | Compare with the poster numbers |

Use `python -m lakewatch <command> --help` for options. Another settings file: `python -m lakewatch -c my_settings.yaml all`.

## 7. The insight graphs (outputs/figures) and the poster

Every insight and graph on the Lake 2026 posters is reproduced here: see `docs/POSTER_TO_PROJECT_MAP.md`. The charts exactly as shown on the poster are `P1_winners_and_losers.png`, `P2_year_by_year.png` and `P3_before_after_poster_lakes.png`; the poster sentences are in `outputs/INSIGHTS.md`. The final posters are in `poster/`.

P1-P3 the poster charts, 01 lake barcode heatmap, 02 slope chart, 03 ranked trends with confidence intervals, 04 lake atlas of all lakes, 05 trend map, 06 before and after panels, 07 state changes (bars and Sankey), 08 loss ledger by valley, custodian and ward, 09 rainfall versus water cover and climate-adjusted trends, 10 change-point timeline with Landsat sensor events, 11 uncertainty ribbons, 12 Lorenz curve of loss, 13 driver associations, 14 benchmark, 15 data quality, 16 sensitivity matrix, 17 region-wide water.

## 8. Optional upgrades

* **Rainfall file:** put `year,rain_mm` rows in `data/external/rainfall.csv` (template next to it, from IMD, CHIRPS or ERA5; check each source's licence). Without it the climate adjustment uses a regional proxy and says so.
* **JRC v1.5:** JRC publishes a newer version (to 2024) that corrects an overestimation of seasonal water in 2016-2021. Re-run in a second settings file pointing `jrc.base_url` at that data and compare using `sensitivity`. Check the JRC download page for the current access method.
* **Live monitor:** `pip install pystac-client`, then `python -m lakewatch monitor --dry-run` and read the asset names it prints before the first full run.
* **Benchmark and ML figure:** `pip install duckdb scikit-learn` (already in requirements.txt).

## 9. Data credits and licences

* JRC Global Surface Water yearly classification: Pekel J-F, Cottam A, Gorelick N, Belward AS (2016). High-resolution mapping of global surface water and its long-term changes. Nature 540:418-422.
* Lake outlines: ATREE-CSEI via OpenCity (CC BY).
* Councillor names and phone numbers in the lake file are deliberately dropped by the loader.
* Check the terms of any satellite basemap before publishing a map with it.

## 10. Citing

Shanmukha. LakeWatch Bengaluru: a big-data satellite observatory for 34 years of urban lake change (2026).

## 11. Deploy on Render (frontend + API)

The repo ships a Render Blueprint (`render.yaml`) that creates both services:

| Service | Type | What it runs |
|---|---|---|
| `lakewatch-api` | Docker web service | `deploy/render/Dockerfile`: FastAPI over the committed `data/processed`, `deploy/render/layers` and `outputs/figures`. No PySpark in the image. |
| `lakewatch-frontend` | Static site | `frontend/` built with Vite, published from `dist`. |

1. Push this folder to GitHub: `git push -u origin main`.
2. In Render: **New → Blueprint**, pick `avi839/LakeWatch-Bengaluru`, then **Apply**. `VITE_API_URL` is filled in from the API service URL automatically.
3. The API opens at `https://<api-service>.onrender.com/docs`, the site at `https://<frontend-service>.onrender.com`.

The API is read-only (GET only) and accepts any origin by default. To restrict it, set `LAKEWATCH_CORS_ORIGINS` on the API service to your frontend URL. To publish new numbers, re-run the pipeline locally, commit the refreshed `data/processed`, `deploy/render/layers` and `outputs/figures`, and let Render redeploy.
