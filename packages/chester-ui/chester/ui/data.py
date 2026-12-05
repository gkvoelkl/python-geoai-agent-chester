"""What the UI shows: the cache's datasets joined with their prompts and maps (Phase UI.2).

The one list of the design (2026-11-14): every dataset in the GeoCache, each with the prompts
that used it as input or produced it as output (``chester.relations``), plus the maps that
bundle several of them. A dataset no prompt touched — user data, or a run from before the
relation log — is listed with no role.

Reads go **only** through the inventory: a key that is not a cache dataset is refused, so the
HTTP surface cannot be turned into a file reader. No agent stack — this package talks to the
agents over HTTP and imports nothing above ``chester-geo-tools``.
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any

from chester import relations
from chester.geocache import GeoCache

#: Features sent to the browser per layer; a larger layer is cut and says so.
MAX_FEATURES = 5000
#: Rows per table request.
MAX_ROWS = 1000


class UnknownDataset(KeyError):
    """The key names no dataset in the cache inventory."""


def _abs(workspace: str, rel: str) -> str:
    return os.path.realpath(os.path.join(workspace, rel))


def _name(row: dict) -> str:
    """The file's stem, plus the layer when a container holds a differently named one."""
    stem = Path(row["path"]).stem
    return stem if row["layer"] in (None, stem) else f"{stem} · {row['layer']}"


def inventory(workspace: str) -> dict[str, Any]:
    """Datasets (with role and prompts), maps (with their dataset keys) and prompts."""
    rows = GeoCache.from_config(workspace).list()
    graph = relations.load(workspace)
    by_path: dict[str, list[dict]] = {}
    for edge in graph.edges:
        by_path.setdefault(os.path.realpath(edge["path"]), []).append(edge)
    key_of: dict[str, str] = {}
    datasets = []
    for row in rows:
        path = _abs(workspace, row["path"])
        key_of.setdefault(path, row["dataset"])
        edges = by_path.get(path, [])
        roles = {e["role"] for e in edges}
        datasets.append({
            **row,
            "name": _name(row),
            # Written beats read: a layer some prompt computed is that prompt's output.
            "role": "output" if "output" in roles else ("input" if roles else None),
            "prompts": list(dict.fromkeys(e["prompt"] for e in edges)),
            "tool": next((e["tool"] for e in edges), None),
        })
    maps = [{"id": m["id"], "name": Path(m["id"]).stem, "prompt": m["prompt"],
             "style": m.get("style"), "layers_inferred": bool(m.get("layers_inferred")),
             "datasets": [key_of[os.path.realpath(p)] for p in m["layers"]
                          if os.path.realpath(p) in key_of]}
            for m in graph.maps.values()]
    # Per prompt, not per dataset: one layer can be one prompt's output and the next one's input.
    edges = [{"prompt": e["prompt"], "dataset": key_of[os.path.realpath(e["path"])],
              "role": e["role"], "tool": e["tool"]}
             for e in graph.edges if os.path.realpath(e["path"]) in key_of]
    return {"datasets": datasets, "maps": [m for m in maps if m["datasets"]],
            "prompts": graph.prompts, "edges": edges}


def _row(workspace: str, key: str) -> dict:
    for row in GeoCache.from_config(workspace).list():
        if row["dataset"] == key:
            return row
    raise UnknownDataset(key)


def _read(workspace: str, key: str):
    import geopandas as gpd

    row = _row(workspace, key)
    if row["kind"] != "vector":
        raise ValueError(f"{key} is a raster — no features to read")
    path = _abs(workspace, row["path"])
    return row, gpd.read_file(path, layer=row["layer"]) if row["layer"] else gpd.read_file(path)


def _plain(value: Any) -> Any:
    """A cell value JSON can carry: NaN → None, timestamps and the rest → text."""
    if value is None or isinstance(value, bool | int | str):
        return value
    if isinstance(value, float):
        return None if math.isnan(value) or math.isinf(value) else value
    if hasattr(value, "item"):  # numpy scalars
        return _plain(value.item())
    return str(value)


def geojson(workspace: str, key: str) -> dict:
    """The layer in EPSG:4326 as a FeatureCollection, cut at :data:`MAX_FEATURES`.

    Each feature carries ``id`` = its row index, the same number :func:`table` gives the
    row, so a click on the map and a click in the table name the same thing.
    """
    _row_, gdf = _read(workspace, key)
    total = len(gdf)
    gdf = gdf.head(MAX_FEATURES)
    if gdf.crs is not None and gdf.crs.to_epsg() != 4326:
        gdf = gdf.to_crs(4326)
    # `default=str`: OSM layers carry timestamps, which plain JSON cannot hold — found on the
    # first chat run (2026-11-14), the pharmacy layer answered 500 and stayed off the map.
    collection = json.loads(gdf.to_json(drop_id=True, to_wgs84=False, default=str))
    for i, feature in enumerate(collection["features"]):
        feature["id"] = i
    collection["total"] = total
    collection["truncated"] = total > MAX_FEATURES
    return collection


def table(workspace: str, key: str, offset: int = 0, limit: int = MAX_ROWS) -> dict:
    """The attribute table: columns, rows (without geometry), total count."""
    _row_, gdf = _read(workspace, key)
    attrs = gdf.drop(columns=gdf.geometry.name)
    limit = max(1, min(limit, MAX_ROWS))
    page = attrs.iloc[offset:offset + limit]
    columns = [str(c) for c in attrs.columns]
    rows = [{"_id": int(offset + i), **{c: _plain(v) for c, v in zip(columns, rec, strict=True)}}
            for i, rec in enumerate(page.itertuples(index=False, name=None))]
    return {"columns": columns, "rows": rows, "total": len(attrs), "offset": offset}


def classes(workspace: str, key: str, column: str, scheme: str = "NaturalBreaks",
            k: int = 5) -> dict | None:
    """Class breaks of ``column`` the way Chester's ``render_map`` draws them (mapclassify).

    ``None`` when the layer lacks the column, it is not numeric, or it holds one value — the
    same cases in which ``render_map`` draws a plain colour instead of a choropleth.
    """
    import mapclassify
    import pandas as pd

    _row_, gdf = _read(workspace, key)
    if column not in gdf.columns:
        return None
    values = pd.to_numeric(gdf[column], errors="coerce").dropna()
    if values.nunique() < 2:
        return None
    k = max(2, min(int(k), 9, values.nunique()))
    try:
        result = getattr(mapclassify, scheme)(values, k=k)
    except (AttributeError, TypeError, ValueError):
        scheme, result = "Quantiles", mapclassify.Quantiles(values, k=k)
    return {"column": column, "scheme": scheme, "min": float(values.min()),
            "bins": [float(b) for b in result.bins]}


#: A shapefile is several files; the download bundles every one sharing the stem.
SHAPEFILE_PARTS = (".shp", ".shx", ".dbf", ".prj", ".cpg", ".qix", ".sbn", ".sbx", ".shp.xml")


def download(workspace: str, key: str) -> tuple[Path | bytes, str]:
    """The file behind ``key`` to download: ``(path or zip bytes, file name)`` (2026-12-05).

    Only cache datasets (``_row`` refuses anything else). A single-file format goes out as
    it lies in the cache — a GeoPackage with all its layers. A shapefile is a zip of its
    parts plus the provenance sidecar, since ``.shp`` alone opens nowhere.
    """
    path = Path(_abs(workspace, _row(workspace, key)["path"]))
    if path.suffix.lower() != ".shp":
        return path, path.name
    import io
    import zipfile

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as bundle:
        for part in [*(path.with_suffix(s) for s in SHAPEFILE_PARTS),
                     path.with_name(path.name + ".meta.json")]:
            if part.is_file():
                bundle.write(part, part.name)
    return buffer.getvalue(), f"{path.stem}.zip"
