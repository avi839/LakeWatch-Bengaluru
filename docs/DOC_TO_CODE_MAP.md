# From the LakeWatch implementation document to code

| Document section | Where it lives |
|---|---|
| 2 Science questions SQ1-SQ6 | SQ1 `stats/products.py`; SQ2 `stats/rainfall.py`; SQ3 `stats/changepoint.py`, figure 10; SQ4 ledgers in `stats/products.py`, figure 8; SQ5 figure 13; SQ6 `monitor/` |
| 3 Data and provenance | `ingest/` (download, manifest with SHA-256, lake loader with privacy filter) |
| 4 Tool stack | PySpark (`spark_jobs/`), Parquet via pyarrow, rasterio and GeoPandas (`prepare/`, `ingest/`), FastAPI (`api/`), DuckDB benchmark engine, Typer CLI |
| 5 Architecture and data levels | `prepare/build.py` (L1, L2), `spark_jobs/aggregate.py` (L3), `stats/products.py` (L4) |
| 6 Repository and quality gates | whole tree; `quality/gates.py`; `tests/` |
| 7 Analytics upgrades 1-11 | 1 `stats/fdr.py`; 2 `p_mmk` in `stats/trends.py`; 3 bootstrap in `stats/trends.py`; 4 `stats/changepoint.py`; 5 `stats/rainfall.py`; 6-7 `stats/sensitivity.py`; 8 lake atlas and state figures; 9 `viz/gallery.py` (fig 13); 10 not implemented (Getis-Ord / Moran's I are left as an extension); 11 ledgers |
| 8 Validation and uncertainty | `science/validation.py`; error budget in `docs/METHODS.md` |
| 9 Graph gallery (14 planned) | `viz/gallery.py` builds 17 figures plus the 3 poster charts (P1-P3); `stats/insights.py` writes the sentences; see `docs/POSTER_TO_PROJECT_MAP.md` |
| 10 Dashboard, API, live satellite | `api/main.py`; `monitor/`; frontend is yours |
| 11 How big data helped | `science/benchmark.py`, figure 14 |
| 12 Golden numbers | `config/golden.yaml`, `science/golden.py` |

Not implemented from the document: hot-spot statistics (Getis-Ord, Moran's I), SHAP (a permutation-importance version is used), Delta Lake, Prefect, DVC, TiTiler (the API serves PNG overlays instead). These are listed as extensions, not hidden gaps.
