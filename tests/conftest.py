"""Shared fixtures: a synthetic demo project (known answers) built once per test session in a temporary folder."""
from pathlib import Path

import pytest

from lakewatch.config import load_config

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def demo_cfg(tmp_path_factory):
    from lakewatch import synth
    from lakewatch.export import products as ex
    from lakewatch.prepare import build
    from lakewatch.spark_jobs import aggregate as agg
    from lakewatch.stats import products, sensitivity
    cfg = load_config(str(ROOT / "config" / "settings_demo.yaml"))
    cfg.root = tmp_path_factory.mktemp("lakewatch_demo")
    cfg.d["analysis"]["bootstrap"]["n"] = 100
    synth.make_demo(cfg)
    build.run(cfg)
    agg.run(cfg)
    products.run(cfg, engine="spark")
    sensitivity.run(cfg)
    ex.run(cfg)
    return cfg
