import pytest

from lakewatch.geo import haversine_km, tile_code_for_bbox, utm_epsg


def test_bengaluru_tile_code_matches_the_real_file_name():
    assert tile_code_for_bbox([77.35, 12.75, 77.85, 13.20]) == "0000240000-0001000000"


def test_other_tile():
    # 10-20 N, 0-10 E tile: row (80-20)/10*40000 = 240000, col (0+180)/10*40000 = 720000
    assert tile_code_for_bbox([2.0, 12.0, 3.0, 13.0]) == "0000240000-0000720000"


def test_bbox_across_tiles_is_rejected():
    with pytest.raises(ValueError):
        tile_code_for_bbox([79.5, 12.0, 80.5, 13.0])


def test_utm_and_distance():
    assert utm_epsg(77.6, 13.0) == 32643
    assert abs(float(haversine_km(77.0, 13.0, 78.0, 13.0)) - 108.4) < 1.0
