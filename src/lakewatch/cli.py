"""Command line: python -m lakewatch <command>   (or simply `lakewatch <command>` after `pip install -e .`)."""
from __future__ import annotations

import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

import typer

from lakewatch import __version__
from lakewatch.config import load_config
from lakewatch.log import get_logger

app = typer.Typer(add_completion=False, no_args_is_help=True, help="LakeWatch Bengaluru: big-data (PySpark) satellite observatory for urban lake change.")
log = get_logger()


@app.callback()
def main(ctx: typer.Context, config: Optional[str] = typer.Option(None, "--config", "-c", help="Path to a settings YAML (default: config/settings.yaml)")):
    ctx.obj = load_config(config)


def _cfg(ctx: typer.Context):
    return ctx.obj


@app.command()
def version():
    """Print the version."""
    typer.echo(f"lakewatch {__version__}")


@app.command()
def doctor(ctx: typer.Context):
    """Check Python, Java, packages and that a Spark session starts."""
    cfg = _cfg(ctx)
    ok = True
    typer.echo(f"Python {platform.python_version()} on {platform.system()} ({sys.executable})")
    if not (3, 10) <= sys.version_info[:2] < (3, 13):
        typer.echo("  WARN: Python 3.10 to 3.12 is recommended")
    java = shutil.which("java")
    if java:
        out = subprocess.run([java, "-version"], capture_output=True, text=True)
        typer.echo("Java: " + (out.stderr or out.stdout).splitlines()[0])
    else:
        typer.echo("  FAIL: Java not found. Install JDK 17 (see docs/TROUBLESHOOTING.md)")
        ok = False
    for mod in ("numpy", "pandas", "pyarrow", "scipy", "rasterio", "geopandas", "shapely", "matplotlib", "pyspark", "fastapi", "typer", "plotly", "pymannkendall"):
        try:
            m = __import__(mod)
            typer.echo(f"  ok   {mod} {getattr(m, '__version__', '')}")
        except Exception as exc:
            typer.echo(f"  FAIL {mod}: {exc}")
            ok = False
    typer.echo(f"Settings: {cfg.source}  (project root: {cfg.root})")
    if ok:
        try:
            from lakewatch.spark_jobs.session import get_spark
            spark = get_spark(cfg, "lakewatch-doctor", shuffle_partitions=2)
            n = spark.range(1000).count()
            typer.echo(f"Spark {spark.version}: test job ok ({n} rows)")
            spark.stop()
        except Exception as exc:
            typer.echo(f"  FAIL: Spark could not start: {exc}")
            ok = False
    typer.echo("ALL GOOD" if ok else "Fix the items above, then run doctor again.")
    raise typer.Exit(0 if ok else 1)


@app.command()
def init(ctx: typer.Context):
    """Create the data and output folders."""
    cfg = _cfg(ctx)
    for k in cfg.get("paths"):
        typer.echo(f"  {cfg.path(k)}")


@app.command()
def download(ctx: typer.Context, years: Optional[str] = typer.Option(None, help="e.g. 1988-1995"), dry_run: bool = False):
    """Download the JRC yearly water maps (38 files, about 0.7 GB)."""
    from lakewatch.ingest import download_jrc
    ys = None
    if years:
        a, b = years.split("-")
        ys = list(range(int(a), int(b) + 1))
    download_jrc.run(_cfg(ctx), ys, dry_run)


@app.command()
def validate(ctx: typer.Context):
    """Quality gates on the inputs."""
    from lakewatch.quality import gates
    raise typer.Exit(0 if gates.run(_cfg(ctx)) else 1)


@app.command()
def prepare(ctx: typer.Context, skip_checks: bool = False):
    """Build L1/L2: lake raster, clipped class maps, pixel-year Parquet table."""
    from lakewatch.prepare import build
    from lakewatch.quality import gates
    if not skip_checks and not gates.run(_cfg(ctx)):
        typer.echo("Input checks failed. Fix them or use --skip-checks.")
        raise typer.Exit(1)
    build.run(_cfg(ctx))


@app.command()
def aggregate(ctx: typer.Context):
    """PySpark job: pixel-year table -> lake-year time series (L3)."""
    from lakewatch.spark_jobs import aggregate as agg
    agg.run(_cfg(ctx))


@app.command()
def trends(ctx: typer.Context, engine: Optional[str] = typer.Option(None, help="spark or pandas")):
    """Per-lake trend statistics, change points, window comparisons, ledgers (L4)."""
    from lakewatch.stats import products
    products.run(_cfg(ctx), engine)


@app.command()
def sensitivity(ctx: typer.Context):
    """Re-run the analysis with different choices to see which findings survive."""
    from lakewatch.stats import sensitivity as sens
    sens.run(_cfg(ctx))


@app.command()
def export(ctx: typer.Context):
    """Write API-ready files (GeoJSON, per-lake time series JSON)."""
    from lakewatch.export import products as ex
    ex.run(_cfg(ctx))


@app.command()
def figures(ctx: typer.Context, timelapse: bool = False):
    """Build the insight graph gallery into outputs/figures."""
    from lakewatch.viz import gallery
    gallery.run(_cfg(ctx), timelapse=timelapse)


@app.command()
def insights(ctx: typer.Context):
    """Write every poster insight (and more) as sentences computed from your data: outputs/INSIGHTS.md."""
    from lakewatch.stats import insights as ins
    ins.run(_cfg(ctx))


@app.command("verify-golden")
def verify_golden(ctx: typer.Context):
    """Compare results with the Lake 2026 poster numbers (real data only)."""
    from lakewatch.science import golden
    raise typer.Exit(0 if golden.verify(_cfg(ctx)) else 1)


@app.command()
def benchmark(ctx: typer.Context):
    """Time NumPy vs pandas vs (DuckDB) vs Spark on growing data volumes."""
    from lakewatch.science import benchmark as bm
    bm.run(_cfg(ctx))


@app.command("validation-sample")
def validation_sample(ctx: typer.Context):
    """Draw a stratified sample of lakes and dates for manual checking against high-resolution imagery."""
    from lakewatch.science import validation
    validation.make_sample(_cfg(ctx))


@app.command("validation-score")
def validation_score(ctx: typer.Context):
    """Score the filled-in validation sheet."""
    from lakewatch.science import validation
    validation.score(_cfg(ctx))


@app.command()
def monitor(ctx: typer.Context, dry_run: bool = False):
    """Near-real-time monitor: latest Sentinel-2 water per lake (needs internet and `pip install pystac-client`)."""
    from lakewatch.monitor import sentinel
    sentinel.run(_cfg(ctx), dry_run=dry_run)


@app.command()
def serve(ctx: typer.Context, host: str = "127.0.0.1", port: int = 8000):
    """Start the API (docs at http://127.0.0.1:8000/docs). Your frontend talks to this."""
    import uvicorn
    from lakewatch.api.main import create_app
    uvicorn.run(create_app(_cfg(ctx)), host=host, port=port)


@app.command("all")
def run_all(ctx: typer.Context, golden: bool = typer.Option(True, help="check against the poster numbers at the end")):
    """validate -> prepare -> aggregate -> trends -> sensitivity -> export -> figures -> insights -> golden check."""
    cfg = _cfg(ctx)
    from lakewatch.export import products as ex
    from lakewatch.prepare import build
    from lakewatch.quality import gates
    from lakewatch.science import golden as gold
    from lakewatch.spark_jobs import aggregate as agg
    from lakewatch.stats import products, sensitivity as sens
    from lakewatch.viz import gallery
    if not gates.run(cfg):
        typer.echo("Input checks failed.")
        raise typer.Exit(1)
    build.run(cfg)
    agg.run(cfg)
    products.run(cfg)
    sens.run(cfg)
    ex.run(cfg)
    gallery.run(cfg)
    from lakewatch.stats import insights as ins
    ins.run(cfg)
    if golden:
        gold.verify(cfg)
    typer.echo(f"\nDONE.  Figures: {cfg.path('figures')}   Data products: {cfg.path('processed')}\nStart the API:  python -m lakewatch serve")


@app.command()
def demo(ctx: typer.Context, keep: bool = False):
    """Run the whole pipeline on synthetic data (no downloads, about 1-2 minutes) to check your installation."""
    from lakewatch.config import find_config
    here = Path(__file__).resolve().parents[2] / "config" / "settings_demo.yaml"
    cfg = load_config(str(here)) if here.exists() else _cfg(ctx)
    from lakewatch import synth
    from lakewatch.export import products as ex
    from lakewatch.prepare import build
    from lakewatch.spark_jobs import aggregate as agg
    from lakewatch.stats import products, sensitivity as sens
    from lakewatch.viz import gallery
    t = synth.make_demo(cfg)
    log.info("demo data written to %s", cfg.path("raw_jrc").parent.parent)
    build.run(cfg)
    agg.run(cfg)
    s = products.run(cfg)
    sens.run(cfg)
    ex.run(cfg)
    gallery.run(cfg)
    from lakewatch.stats import insights as ins
    ins.run(cfg)
    typer.echo(json.dumps({k: s[k] for k in ("lakes_trend_tested", "significant_decline", "significant_increase", "no_clear_trend", "persistent_loss_lakes")}, indent=2))
    typer.echo(f"Demo finished. Figures: {cfg.path('figures')}")
