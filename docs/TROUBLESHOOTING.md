# Troubleshooting

**`doctor` says Java not found.** Install JDK 17 (for example Temurin 17), reopen the terminal, and check `java -version`. If it is installed but not found, set `JAVA_HOME` to its folder.

**Spark errors on Windows** (winutils, native-io, "Python worker failed", "Connection refused"). This project never writes with Spark, so winutils is not needed. Make sure you run commands from the activated virtual environment (the one where you installed requirements). If problems continue, use WSL2: install Ubuntu from the Microsoft Store, install Python and JDK 17 inside it, and run the same commands in the WSL terminal.

**Out of memory.** Lower `spark.driver_memory` only if your RAM is small; raise it if you have more. Set `l2.scope: lakes_only` in `config/settings.yaml` to shrink the pixel table (you lose the whole-window yearly totals and the "136.8 M rows" scale demonstration).

**Python 3.13.** Use 3.10 to 3.12.

**`rasterio` or `geopandas` will not install.** Update pip (`python -m pip install -U pip`); wheels exist for Python 3.10-3.12 on Windows, Mac and Linux. Conda users: `conda install -c conda-forge rasterio geopandas`.

**download: "no file found on the server for YEAR".** Check `jrc.tile_code` and `jrc.base_url`; run `python -m lakewatch download --dry-run` to see the exact URLs. The server is run by the European Commission; retry later if it is down.

**"No lake outline file found".** Copy the .kml/.kmz/.geojson file into `data/raw/lakes/`.

**Golden check differs.** Differences of a lake or two usually come from a different lake file or pixel-area value. Compare `data/processed/summary.json` with `config/golden.yaml` and see `docs/METHODS.md`.

**monitor finds no scenes or fails.** It needs internet and `pip install pystac-client`. Run `--dry-run` and compare the asset names printed with `monitor.assets` in the settings. This stage could not be tested against the live service when the project was written.

**API returns 503.** Run the pipeline first (`python -m lakewatch all` or `demo`), then restart `serve`.
