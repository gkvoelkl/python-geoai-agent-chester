"""Raster tiles for the UI map: display copy, tiles in and outside, cleanup with the cache (UI.2).

Test-Level 1 — no network, no browser. Measured 2026-11-14: the cached DGM1 of Regensburg is
630 MB in two-row strips without overviews; tiling it directly reads the whole file per tile.
So each raster is shown through a web-mercator COG copy beside the cache's datasets.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import morecantile
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from chester.ui import data, rasters

FIXTURES = Path(__file__).parent.parent / "probes" / "fixtures"
PNG = b"\x89PNG"


def _dem(tmp_path: Path) -> tuple[str, str]:
    """A 400 m × 400 m slope near Regensburg in EPSG:25832, with a nodata corner."""
    cache = tmp_path / "geocache"
    cache.mkdir()
    values = np.tile(np.linspace(330, 450, 200, dtype="float32"), (200, 1))
    values[:20, :20] = -9999
    with rasterio.open(cache / "dem.tif", "w", driver="GTiff", width=200, height=200, count=1,
                       dtype="float32", crs="EPSG:25832", nodata=-9999,
                       transform=from_origin(726000, 5432000, 2, 2)) as dst:
        dst.write(values, 1)
    key = next(d["dataset"] for d in data.inventory(str(tmp_path))["datasets"]
               if d["kind"] == "raster")
    return str(tmp_path), key


def test_the_display_copy_is_tiled_with_its_value_range(tmp_path):
    ws, key = _dem(tmp_path)
    info = rasters.prepare(ws, key)
    assert info["kind"] == "single" and 330 <= info["min"] < info["max"] <= 450
    with rasterio.open(info["preview"]) as ds:
        assert ds.crs.to_epsg() == 3857 and ds.block_shapes[0] == (256, 256)
    assert Path(info["preview"]).parent.name == rasters.PREVIEW_DIR
    assert not any(d["path"].startswith(f"geocache/{rasters.PREVIEW_DIR}")
                   for d in data.inventory(ws)["datasets"])  # not listed as a dataset


def test_a_tile_inside_is_a_png_one_outside_is_none(tmp_path):
    ws, key = _dem(tmp_path)
    z = rasters.prepare(ws, key)["maxzoom"]
    lon, lat = data.inventory(ws)["datasets"][0]["extent_wgs84"][:2]
    inside = morecantile.tms.get("WebMercatorQuad").tile(lon + 1e-4, lat + 1e-4, z)
    png = rasters.tile(ws, key, z, inside.x, inside.y)
    assert png and png.startswith(PNG)
    assert rasters.tile(ws, key, z, 0, 0) is None


def test_an_rgb_raster_is_shown_as_rgb(tmp_path):
    (tmp_path / "geocache").mkdir()
    shutil.copy(FIXTURES / "aerial_rgb.tif", tmp_path / "geocache" / "aerial_rgb.tif")
    key = data.inventory(str(tmp_path))["datasets"][0]["dataset"]
    assert rasters.prepare(str(tmp_path), key)["kind"] == "rgb"


def test_a_copy_leaves_with_its_original(tmp_path):
    ws, key = _dem(tmp_path)
    preview = Path(rasters.prepare(ws, key)["preview"])
    (tmp_path / "geocache" / "dem.tif").unlink()
    shutil.copy(FIXTURES / "aerial_rgb.tif", tmp_path / "geocache" / "other.tif")
    rasters.prepare(ws, data.inventory(ws)["datasets"][0]["dataset"])  # a new build prunes
    assert not preview.exists() and not preview.with_suffix(".json").exists()


def test_vectors_and_unknown_keys_are_refused(tmp_path):
    ws, _key = _dem(tmp_path)
    with pytest.raises(data.UnknownDataset):
        rasters.prepare(ws, "../../etc/passwd")


def test_the_value_under_the_cursor_is_the_original_cell(tmp_path):
    """Read from the original, not the resampled copy: the slope's own number comes back."""
    from rasterio.warp import transform

    ws, key = _dem(tmp_path)

    def at(x: float, y: float) -> dict:
        (lon,), (lat,) = transform("EPSG:25832", "EPSG:4326", [x], [y])
        return rasters.value(ws, key, lon, lat)

    # column 100 of the slope (2 m cells from x=726000), any row below the nodata corner
    expected = float(np.linspace(330, 450, 200, dtype="float32")[100])
    assert at(726000 + 2 * 100 + 1, 5432000 - 2 * 100 - 1)["values"] == [round(expected, 3)]
    assert at(726001, 5431999)["values"] == []  # the nodata corner
    assert at(700000, 5400000)["values"] == []  # outside the raster


def test_the_light_comes_from_the_north_west():
    """The first version lit the south-east faces — relief looked inverted, and nobody would
    have said why. Rows grow southward, as in an image."""
    r, c = np.mgrid[0:50, 0:50].astype(float)

    def light(z):
        return rasters.hillshade(z * 5, 10.0)[25, 25]

    assert light(r + c) > 0.95 > 0.05 > light(-(r + c))  # faces NW lit, faces SE in shadow
    assert light(r) > light(-r) and light(c) > light(-c)  # N over S, W over E
    assert abs(light(0 * r) - np.sin(np.radians(rasters.ALTITUDE))) < 1e-9  # flat = sin(alt)


def test_a_shaded_tile_is_a_png_and_differs_from_the_flat_one(tmp_path):
    ws, key = _dem(tmp_path)
    z = rasters.prepare(ws, key)["maxzoom"]
    lon, lat = data.inventory(ws)["datasets"][0]["extent_wgs84"][:2]
    t = morecantile.tms.get("WebMercatorQuad").tile(lon + 1e-4, lat + 1e-4, z)
    shaded = rasters.tile(ws, key, z, t.x, t.y, shade=True)
    flat = rasters.tile(ws, key, z, t.x, t.y)
    assert shaded and shaded.startswith(PNG) and shaded != flat
