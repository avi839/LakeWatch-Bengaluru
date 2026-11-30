"""Quality gates: cheap checks that stop a run early when inputs are wrong."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import rasterio

from lakewatch.geo import find_year_files, window_for_bbox
from lakewatch.ingest.lakes import find_lake_file, load_lakes
from lakewatch.log import get_logger

log = get_logger()


@dataclass
class Check:
    name: str
    ok: bool
    detail: str
    fatal: bool = True


def inputs(cfg) -> list[Check]:
    checks: list[Check] = []
    y0, y1 = cfg.get("jrc.years")
    expected = list(range(int(y0), int(y1) + 1))
    files = find_year_files(cfg.path("raw_jrc"))
    miss = [y for y in expected if y not in files]
    checks.append(Check("yearly tiles present", not miss and bool(files), f"{len(files)}/{len(expected)} files" + (f"; missing {miss[:6]}" if miss else "")))
    if files:
        shapes, crss, bad = set(), set(), []
        for y, p in files.items():
            try:
                with rasterio.open(p) as src:
                    crss.add(str(src.crs))
                    w = window_for_bbox(src, cfg.bbox)
                    shapes.add((int(w.height), int(w.width)))
                    if w.col_off < 0 or w.row_off < 0 or w.col_off + w.width > src.width or w.row_off + w.height > src.height:
                        bad.append(y)
            except Exception as exc:
                bad.append(f"{y}:{exc}")
        checks.append(Check("tiles open and the bbox is inside every tile", not bad, "ok" if not bad else f"problems: {bad[:5]}"))
        checks.append(Check("all tiles share one CRS and window shape", len(crss) == 1 and len(shapes) == 1, f"crs={sorted(crss)} shapes={sorted(shapes)}"))
    try:
        lakes = load_lakes(cfg, save=False)
        valid = int(lakes.geometry.is_valid.sum())
        checks.append(Check("lake outlines readable", len(lakes) > 0, f"{len(lakes)} polygons from {find_lake_file(cfg).name}"))
        checks.append(Check("lake geometries valid", valid == len(lakes), f"{valid}/{len(lakes)} valid", fatal=False))
        w, s, e, n = cfg.bbox
        b = lakes.total_bounds
        inside = bool(b[0] >= w - 0.2 and b[2] <= e + 0.2 and b[1] >= s - 0.2 and b[3] <= n + 0.2)
        checks.append(Check("lakes overlap the study bbox", inside, f"lake bounds {np.round(b, 3).tolist()} vs bbox {cfg.bbox}", fatal=False))
    except Exception as exc:
        checks.append(Check("lake outlines readable", False, str(exc)))
    return checks


def report(checks: list[Check]) -> bool:
    ok_all = True
    for c in checks:
        mark = "PASS" if c.ok else ("FAIL" if c.fatal else "WARN")
        log.info("[%s] %s: %s", mark, c.name, c.detail)
        if not c.ok and c.fatal:
            ok_all = False
    return ok_all


def run(cfg) -> bool:
    return report(inputs(cfg))
