"""Settings loader: YAML file merged over built-in defaults. Relative paths resolve against the project root."""
from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any

import yaml

DEFAULTS: dict[str, Any] = {
    "paths": {"raw_jrc": "data/raw/jrc", "raw_lakes": "data/raw/lakes", "external": "data/external",
              "interim": "data/interim", "processed": "data/processed", "figures": "outputs/figures", "logs": "logs"},
    "study_area": {"name": "Bengaluru", "bbox": [77.35, 12.75, 77.85, 13.20], "city_centre": [77.5946, 12.9716]},
    "grid": {"pixel_size_deg": 0.00025},
    "jrc": {"base_url": "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GSWE/YearlyClassification/LATEST/tiles",
            "tile_code": "auto", "years": [1984, 2021], "separators": ["-", "_"], "timeout_s": 120, "retries": 3},
    "lakes": {"file": "auto", "name_field": "Name", "valley_field": "Valley", "custodian_field": "Custodian",
              "ward_field": "Ward_Name", "ward_no_field": "Ward_Numbe", "source_area_field": "Aream3"},
    "l2": {"scope": "all"},
    "analysis": {"study_years": "auto", "min_valid_pct_city": 1.0, "pixel_area_m2": 755.0, "min_lake_pixels": 15,
                 "max_missing_fraction": 0.2, "min_usable_years": 20, "min_peak_water_share": 0.05, "alpha": 0.05,
                 "headline_min_area_ha": 10, "loss_threshold_points": 20,
                 "windows": [[1988, 1997, 2012, 2021], [1988, 2000, 2010, 2021], [1992, 2001, 2015, 2021]],
                 "engine": "spark", "bootstrap": {"enabled": True, "n": 500, "seed": 42}},
    "spark": {"master": "local[*]", "driver_memory": "4g", "shuffle_partitions": 32, "ui_enabled": False},
    "rainfall": {"file": "data/external/rainfall.csv", "year_column": "year", "value_column": "rain_mm"},
    "validation": {"sample_size": 40, "seed": 7},
    "figures": {"timelapse_gif": False, "featured_lakes": "auto"},
    "monitor": {"stac_url": "https://earth-search.aws.element84.com/v1", "collection": "sentinel-2-l2a",
                "assets": {"green": "green", "swir": "swir16", "scl": "scl"}, "max_cloud_percent": 40,
                "days_back": 60, "mndwi_threshold": 0.0, "min_valid_fraction": 0.8},
}


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


class Config:
    """Dictionary-like settings with dotted access: cfg.get('analysis.alpha')."""

    def __init__(self, data: dict, root: Path, source: str = "defaults"):
        self.d = data
        self.root = Path(root).resolve()
        self.source = source

    def get(self, dotted: str, default: Any = None) -> Any:
        cur: Any = self.d
        for part in dotted.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return default
            cur = cur[part]
        return cur

    def path(self, key: str, create: bool = True) -> Path:
        """Folder from the `paths` section, resolved against the project root."""
        rel = self.get(f"paths.{key}")
        if rel is None:
            raise KeyError(f"paths.{key} is not defined in the settings")
        p = Path(rel)
        p = p if p.is_absolute() else self.root / p
        if create:
            p.mkdir(parents=True, exist_ok=True)
        return p

    def resolve(self, rel: str) -> Path:
        p = Path(rel)
        return p if p.is_absolute() else self.root / p

    @property
    def bbox(self) -> list[float]:
        return [float(v) for v in self.get("study_area.bbox")]


def find_config(explicit: str | None = None) -> Path | None:
    if explicit:
        return Path(explicit)
    env = os.environ.get("LAKEWATCH_CONFIG")
    if env:
        return Path(env)
    for cand in (Path.cwd() / "config" / "settings.yaml", Path(__file__).resolve().parents[2] / "config" / "settings.yaml"):
        if cand.exists():
            return cand
    return None


def load_config(explicit: str | None = None) -> Config:
    path = find_config(explicit)
    if path is None or not path.exists():
        return Config(copy.deepcopy(DEFAULTS), Path.cwd(), "built-in defaults")
    with open(path, "r", encoding="utf-8") as fh:
        user = yaml.safe_load(fh) or {}
    root = path.resolve().parent.parent
    return Config(_merge(DEFAULTS, user), root, str(path))
