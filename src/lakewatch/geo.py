"""Grid and tile geometry for the JRC Global Surface Water 10 x 10 degree tiles (30 m, EPSG:4326)."""
from __future__ import annotations

import math
import re
from pathlib import Path

import numpy as np

PIXELS_PER_TILE = 40000      # pixels along one side of a 10-degree tile
TILE_DEG = 10
ORIGIN_LAT = 80              # JRC tiles start at 80 N
ORIGIN_LON = -180


def tile_code_for_bbox(bbox: list[float]) -> str:
    """File-name code of the single tile that contains the bbox.

    JRC names tiles by pixel offsets from the top-left corner (80 N, 180 W): row offset - column offset.
    Bengaluru (12.75-13.20 N, 77.35-77.85 E) -> 0000240000-0001000000 (the 70-80 E, 10-20 N tile).
    """
    west, south, east, north = bbox
    tile_top = math.ceil(north / TILE_DEG) * TILE_DEG
    tile_left = math.floor(west / TILE_DEG) * TILE_DEG
    if south < tile_top - TILE_DEG or east > tile_left + TILE_DEG:
        raise ValueError("The bbox spans more than one 10 x 10 degree JRC tile; use a smaller bbox.")
    row = int(round((ORIGIN_LAT - tile_top) / TILE_DEG * PIXELS_PER_TILE))
    col = int(round((tile_left - ORIGIN_LON) / TILE_DEG * PIXELS_PER_TILE))
    return f"{row:010d}-{col:010d}"


def resolve_tile_code(cfg) -> str:
    code = str(cfg.get("jrc.tile_code", "auto"))
    return tile_code_for_bbox(cfg.bbox) if code == "auto" else code


def window_for_bbox(src, bbox: list[float]):
    """Pixel window (rasterio Window) of the bbox inside an open raster dataset."""
    from rasterio.windows import Window

    west, south, east, north = bbox
    r0, c0 = src.index(west, north)
    r1, c1 = src.index(east, south)
    return Window(c0, r0, c1 - c0, r1 - r0)


_YEAR_RE = re.compile(r"yearlyClassification(\d{4})[-_]")


def find_year_files(raw_dir: Path) -> dict[int, Path]:
    """Map year -> downloaded JRC tile path."""
    out: dict[int, Path] = {}
    for p in sorted(Path(raw_dir).glob("yearlyClassification*.tif")):
        m = _YEAR_RE.match(p.name)
        if m:
            out[int(m.group(1))] = p
    return out


def utm_epsg(lon: float, lat: float) -> int:
    zone = int((lon + 180) // 6) + 1
    return (32600 if lat >= 0 else 32700) + zone


def haversine_km(lon1, lat1, lon2, lat2):
    """Great-circle distance in km (works on numpy arrays)."""
    lon1, lat1, lon2, lat2 = map(np.radians, (lon1, lat1, lon2, lat2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(a))
