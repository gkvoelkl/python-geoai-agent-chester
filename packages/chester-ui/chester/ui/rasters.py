"""Raster tiles for the UI map: a display copy per raster, tiles from it with rio-tiler (UI.2).

Chester's rasters are written for analysis, not for viewing: ``dgm1_regensburg.tif`` (measured
2026-11-14) is 12381×12676 float32 in strips two rows high, with **no overviews** — every tile
at a small scale would read the whole 630 MB. So each raster gets one **display copy**, a
Cloud-Optimized GeoTIFF in the web-mercator tiling scheme with overviews, under
``geocache/_ui_previews/`` (an ``_`` directory, which the inventory skips). The original is
never touched. A copy whose original is gone is deleted on the next :func:`prepare` — the
previews leave with the cache like everything else.

Single-band rasters (DEM, indices) are stretched between their 2nd and 98th percentile and
coloured; three or more bands are shown as RGB — ``uint8`` (DOP) as is, anything wider
(``uint16`` satellite bands) stretched per band the same way.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
from pathlib import Path

import numpy as np

from chester.geocache import GEOCACHE_DIRNAME
from chester.ui import data

PREVIEW_DIR = "_ui_previews"
COLORMAP = "terrain"
_locks: dict[str, threading.Lock] = {}
_guard = threading.Lock()


def _preview_dir(workspace: str) -> Path:
    return Path(workspace) / GEOCACHE_DIRNAME / PREVIEW_DIR


def _source(workspace: str, key: str) -> Path:
    row = data._row(workspace, key)  # raises UnknownDataset for anything not in the cache
    if row["kind"] != "raster":
        raise ValueError(f"{key} is not a raster")
    return Path(data._abs(workspace, row["path"]))


def _stem(src: Path) -> str:
    """Name of the copy: the original's path, size and mtime — a rewrite makes a new copy."""
    st = src.stat()
    return hashlib.sha1(f"{src}|{st.st_size}|{st.st_mtime_ns}".encode()).hexdigest()[:16]


def _prune(workspace: str) -> None:
    for info in _preview_dir(workspace).glob("*.json"):
        try:
            source = json.loads(info.read_text())["source"]
        except (OSError, ValueError, KeyError):
            source = ""
        if not source or not Path(source).is_file():
            for p in (info, info.with_suffix(".tif")):
                p.unlink(missing_ok=True)


def _build(src: Path, dst: Path) -> dict:
    import rasterio
    from rasterio.shutil import copy as rio_copy

    with rasterio.open(src) as ds:
        rgb, stretch = ds.count >= 3, ds.dtypes[0] != "uint8"
    tmp = dst.with_suffix(".part.tif")
    rio_copy(src, tmp, driver="COG", TILING_SCHEME="GoogleMapsCompatible", COMPRESS="DEFLATE",
             OVERVIEWS="AUTO", RESAMPLING="BILINEAR" if not rgb else "AVERAGE",
             BLOCKSIZE=256, NUM_THREADS="ALL_CPUS")
    os.replace(tmp, dst)
    ranges = [_range(dst, band) for band in ((1, 2, 3) if rgb else (1,))]
    return {"source": str(src), "kind": "rgb" if rgb else "single",
            "min": ranges[0][0], "max": ranges[0][1],
            "ranges": ranges if stretch or not rgb else None}


def _range(path: Path, band: int) -> list[float]:
    """2nd and 98th percentile of one band, read from the smallest overview."""
    import rasterio

    with rasterio.open(path) as ds:
        level = ds.overviews(band)[-1] if ds.overviews(band) else 1
        sample = ds.read(band, masked=True, out_shape=(max(1, ds.height // level),
                                                       max(1, ds.width // level)))
    values = sample.compressed()
    low, high = np.percentile(values, [2, 98]).tolist() if values.size else [0.0, 1.0]
    return [round(low, 3), round(high, 3)]


def prepare(workspace: str, key: str) -> dict:
    """Make sure the display copy exists; its kind, value range and zoom range."""
    from rio_tiler.io import Reader

    src = _source(workspace, key)
    folder = _preview_dir(workspace)
    folder.mkdir(parents=True, exist_ok=True)
    dst = folder / f"{_stem(src)}.tif"
    with _guard:
        lock = _locks.setdefault(str(dst), threading.Lock())
    with lock:  # two tiles asking at once must not build the copy twice
        info_path = dst.with_suffix(".json")
        if not (dst.is_file() and info_path.is_file()):
            _prune(workspace)
            info_path.write_text(json.dumps(_build(src, dst)))
        info = json.loads(info_path.read_text())
    with Reader(str(dst)) as r:
        info.update(minzoom=r.minzoom, maxzoom=r.maxzoom, preview=str(dst))
    return info


def tile(workspace: str, key: str, z: int, x: int, y: int, shade: bool = False) -> bytes | None:
    """One 256-px PNG tile, transparent where the raster has no data; None outside it.

    ``shade`` lays a hillshade over a single-band raster (a DEM reads as relief, not as
    colour bands).
    """
    from rio_tiler.colormap import cmap
    from rio_tiler.errors import TileOutsideBounds
    from rio_tiler.io import Reader

    info = prepare(workspace, key)
    if shade and info["kind"] == "single":
        return _shaded_tile(info, z, x, y)
    with Reader(info["preview"]) as r:
        try:
            img = r.tile(x, y, z, indexes=(1, 2, 3) if info["kind"] == "rgb" else (1,))
        except TileOutsideBounds:
            return None
    # A copy built before per-band ranges existed carries only min/max (single band).
    ranges = info.get("ranges") or ([[info["min"], info["max"]]] if info["kind"] == "single"
                                    else None)
    if ranges:
        img.rescale(in_range=tuple(tuple(r) for r in ranges))
    if info["kind"] == "rgb":
        return img.render(img_format="PNG")
    return img.render(img_format="PNG", colormap=cmap.get(COLORMAP))


def value(workspace: str, key: str, lon: float, lat: float) -> dict:
    """The raster's values at a WGS84 point, read from the **original**, not the display copy.

    The copy is reprojected and resampled for viewing; a number under the cursor should be the
    measured one. ``values`` is empty outside the raster or on nodata.
    """
    import rasterio
    from rasterio.warp import transform

    src = _source(workspace, key)
    with rasterio.open(src) as ds:
        (x,), (y,) = transform("EPSG:4326", ds.crs, [lon], [lat])
        row, col = ds.index(x, y)
        if not (0 <= row < ds.height and 0 <= col < ds.width):
            return {"values": []}
        window = rasterio.windows.Window(col, row, 1, 1)
        cell = ds.read(window=window, masked=True)[:, 0, 0]
    if np.ma.is_masked(cell) and cell.mask.all():
        return {"values": []}
    return {"values": [round(float(v), 3) for v in cell.filled(np.nan)]}


#: Light from the north-west, 45° up — the cartographic convention; a little vertical
#: exaggeration so flat country (the Danube valley) does not vanish.
AZIMUTH, ALTITUDE, Z_FACTOR = 315.0, 45.0, 1.5
_WEB_MERCATOR_WORLD = 2 * 20037508.342789244


def hillshade(elevation: np.ndarray, ground_m: float) -> np.ndarray:
    """Illumination 0…1 of a height grid with square cells of ``ground_m`` metres."""
    dy, dx = np.gradient(elevation * Z_FACTOR, ground_m)
    slope = np.pi / 2 - np.arctan(np.hypot(dx, dy))
    aspect = np.arctan2(-dx, dy)
    # With rows growing southward and this aspect convention, the light angle *is* the azimuth;
    # the first try added 90° and lit the south-east faces (caught by the test below).
    az, alt = np.radians(AZIMUTH), np.radians(ALTITUDE)
    shaded = np.sin(alt) * np.sin(slope) + np.cos(alt) * np.cos(slope) * np.cos(az - aspect)
    return np.clip(np.nan_to_num(shaded, nan=1.0), 0.0, 1.0)


def _shaded_tile(info: dict, z: int, x: int, y: int) -> bytes | None:
    """Colour by height, darkened by the hillshade. Read with a one-pixel buffer, so the
    slope at a tile's edge sees its neighbour and the tiles meet without seams."""
    import morecantile
    from rio_tiler.colormap import apply_cmap, cmap
    from rio_tiler.errors import TileOutsideBounds
    from rio_tiler.io import Reader
    from rio_tiler.utils import render

    with Reader(info["preview"]) as r:
        try:
            img = r.tile(x, y, z, indexes=(1,), buffer=1)
        except TileOutsideBounds:
            return None
    band = img.array[0]
    elevation = band.filled(np.nan).astype("float64")
    lat = morecantile.tms.get("WebMercatorQuad").ul(x, y + 0.5, z).y
    ground = _WEB_MERCATOR_WORLD / (256 * 2**z) * np.cos(np.radians(lat))
    light = hillshade(elevation, ground)[1:-1, 1:-1]
    low, high = (info.get("ranges") or [[info["min"], info["max"]]])[0]
    scaled = np.clip((elevation[1:-1, 1:-1] - low) / max(high - low, 1e-9) * 255, 0, 255)
    rgb, _alpha = apply_cmap(np.nan_to_num(scaled).astype("uint8")[None], cmap.get(COLORMAP))
    shaded = (rgb[:3].astype("float64") * (0.45 + 0.55 * light)).astype("uint8")
    valid = (~np.ma.getmaskarray(band)[1:-1, 1:-1]).astype("uint8") * 255
    return render(shaded, mask=valid, img_format="PNG")
