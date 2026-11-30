"""Compare your results with the Lake 2026 poster numbers (real Bengaluru data only)."""
from __future__ import annotations

import json

import yaml

from lakewatch.log import get_logger

log = get_logger()


def verify(cfg) -> bool:
    gp = cfg.root / "config" / "golden.yaml"
    sp = cfg.path("processed") / "summary.json"
    if not gp.exists() or not sp.exists():
        log.error("Need config/golden.yaml and data/processed/summary.json (run: lakewatch trends)")
        return False
    g = yaml.safe_load(gp.read_text())
    exp, tol = g["expected"], g["tolerance"]
    s = json.loads(sp.read_text())
    from lakewatch.geo import find_year_files
    s["tiles_downloaded"] = len(find_year_files(cfg.path("raw_jrc")))
    rows = []

    def chk(name, got, want, t):
        ok = got is not None and abs(float(got) - float(want)) <= t
        rows.append(ok)
        log.info("[%s] %-28s expected %-10s got %s", "PASS" if ok else "DIFF", name, want, got)

    chk("tiles downloaded", s.get("tiles_downloaded"), exp["tiles_downloaded"], 0)
    chk("pixel-year rows", s.get("pixel_year_rows"), exp["pixel_year_rows"], 0)
    for k_exp, k_got in (("lake_outlines", "lake_outlines"), ("lakes_with_usable_data", "lakes_with_usable_data"), ("lakes_trend_tested", "lakes_trend_tested"),
                         ("significant_decline", "significant_decline"), ("significant_increase", "significant_increase"),
                         ("no_clear_trend", "no_clear_trend"), ("persistent_loss_lakes", "persistent_loss_lakes")):
        chk(k_exp, s.get(k_got), exp[k_exp], tol["counts_abs"])
    for i, want in enumerate(exp["window_net_change_ha"]):
        got = s["window_net_change_ha"][i] if i < len(s.get("window_net_change_ha", [])) else None
        chk(f"net change window {i + 1} (ha)", got, want, tol["net_ha_abs"])
    chk("permanent water early (km2)", s.get("perm_water_km2_early"), exp["perm_water_km2_early"], tol["km2_abs"])
    chk("permanent water late (km2)", s.get("perm_water_km2_late"), exp["perm_water_km2_late"], tol["km2_abs"])
    log.info("golden check: %d of %d match", sum(rows), len(rows))
    return all(rows)
