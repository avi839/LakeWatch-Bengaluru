"""Download the JRC yearly water-classification tiles (one 10 x 10 degree tile per year, about 10-20 MB each).

Source: JRC Global Surface Water open data server. Method: Pekel et al. (2016), Nature 540:418-422.
File names: yearlyClassification{year}-{row}-{col}.tif for 1984-2020 and yearlyClassification{year}_{row}-{col}.tif for 2021.
"""
from __future__ import annotations

import time
from pathlib import Path

import requests

from lakewatch.geo import find_year_files, resolve_tile_code
from lakewatch.ingest import manifest
from lakewatch.log import get_logger

log = get_logger()


def candidate_urls(cfg, year: int) -> list[tuple[str, str]]:
    base = cfg.get("jrc.base_url").rstrip("/")
    code = resolve_tile_code(cfg)
    out = []
    for sep in cfg.get("jrc.separators", ["-", "_"]):
        name = f"yearlyClassification{year}{sep}{code}.tif"
        out.append((name, f"{base}/yearlyClassification{year}/{name}"))
    return out


def _download(url: str, dest: Path, timeout: int, retries: int) -> bool:
    """Stream a URL to dest (via a .part file). Returns False on 404, raises on other failures."""
    for attempt in range(1, retries + 1):
        try:
            with requests.get(url, stream=True, timeout=timeout) as r:
                if r.status_code == 404:
                    return False
                r.raise_for_status()
                part = dest.with_suffix(".part")
                with open(part, "wb") as fh:
                    for chunk in r.iter_content(1 << 20):
                        fh.write(chunk)
                part.replace(dest)
                return True
        except requests.RequestException as exc:
            log.warning("  attempt %d/%d failed: %s", attempt, retries, exc)
            time.sleep(2 * attempt)
    raise RuntimeError(f"Could not download {url} after {retries} attempts")


def run(cfg, years: list[int] | None = None, dry_run: bool = False) -> dict:
    raw = cfg.path("raw_jrc")
    y0, y1 = cfg.get("jrc.years")
    years = years or list(range(int(y0), int(y1) + 1))
    existing = find_year_files(raw)
    have, missing, fetched = [], [], []
    for y in years:
        if y in existing and existing[y].stat().st_size > 0:
            have.append(y)
            continue
        if dry_run:
            log.info("would download %d: %s", y, candidate_urls(cfg, y)[0][1])
            continue
        done = False
        for name, url in candidate_urls(cfg, y):
            dest = raw / name
            if _download(url, dest, int(cfg.get("jrc.timeout_s", 120)), int(cfg.get("jrc.retries", 3))):
                size = dest.stat().st_size
                manifest.record(cfg, name, url=url, bytes=size, sha256=manifest.sha256_file(dest), year=y)
                log.info("downloaded %d  (%.1f MB)", y, size / 1e6)
                fetched.append(y)
                done = True
                break
        if not done:
            log.warning("no file found on the server for %d", y)
            missing.append(y)
    summary = {"requested": len(years), "already_present": len(have), "downloaded": len(fetched), "missing": missing}
    log.info("download summary: %s", summary)
    return summary
