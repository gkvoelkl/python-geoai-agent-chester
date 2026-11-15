"""The LoD2 shells for the UI's 3D view: CityJSON in the cache → a triangle mesh (2026-11-15).

The 3D tab first raised footprints by their height column — boxes, not the buildings
(“Quader von der Grundfläche”). The real shells, with roofs, are in the ``.cityjson`` that
``fetch_cityjson`` leaves in the cache. This turns one into what the browser draws with
three.js inside MapLibre: one triangle soup in **web-mercator metres around a centre**, so
the browser places it exactly on the basemap (a UTM offset would turn Regensburg by the
2.3° meridian convergence of zone 32). Heights are scaled by 1/cos(lat) to match.

Each building stands on 0: the basemap has no terrain, and LoD2 heights are above sea level
(Regensburg's ground is ~330 m). The triangulation is ``chester.cityexport``'s — the same
as the standalone 3D page.

Only files the cache directory holds are read (:func:`models` is the allow-list).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from chester.geocache import GeoCache

#: Triangles sent to the browser; a larger model is refused — narrow the area.
MAX_TRIANGLES = 400_000


def _files(workspace: str) -> list[Path]:
    root = GeoCache.from_config(workspace).geocache_dir
    return sorted(root.glob("*.cityjson")) if root.is_dir() else []


def _epsg(cj: dict) -> int | None:
    from chester.cityexport import _epsg_from_dict

    return _epsg_from_dict(cj)


def models(workspace: str) -> list[dict]:
    """Every CityJSON in the cache with its WGS84 extent — what the 3D tab may draw."""
    from pyproj import Transformer

    out = []
    for path in _files(workspace):
        try:
            cj = json.loads(path.read_text(encoding="utf-8"))
            x0, y0, _, x1, y1, _ = cj["metadata"]["geographicalExtent"]
            to_wgs = Transformer.from_crs(_epsg(cj) or 4326, 4326, always_xy=True)
            (w, e), (s, n) = zip(*(to_wgs.transform(x, y) for x, y in ((x0, y0), (x1, y1))),
                                 strict=True)
        except (OSError, ValueError, KeyError, TypeError):
            continue  # not a readable model: the 3D tab falls back to the footprints
        meta = path.with_name(path.name + ".meta.json")
        licence = json.loads(meta.read_text()).get("licence", "") if meta.is_file() else ""
        buildings = sum(o.get("type") == "Building" for o in cj["CityObjects"].values())
        out.append({"name": path.stem, "bbox": [w, s, e, n], "licence": licence,
                    "buildings": buildings})
    return out


def mesh(workspace: str, name: str) -> dict:
    """The model ``name`` as ``{centre, positions, colours, buildings, parts}``.

    ``centre`` is web-mercator (EPSG:3857) x/y; ``positions`` are x, y, z per vertex in
    mercator metres relative to it, three vertices per triangle; ``colours`` RGB 0–255 per
    vertex (roof, wall, ground as in the standalone page).
    """
    import numpy as np
    from pyproj import Transformer

    from chester.cityexport import _SURFACE_RGB, _decompress_vertices, building_surfaces

    path = next((p for p in _files(workspace) if p.stem == name), None)
    if path is None:
        raise KeyError(name)
    cj = json.loads(path.read_text(encoding="utf-8"))
    verts = np.asarray(_decompress_vertices(cj))
    if not len(verts):
        raise ValueError(f"{name} holds no vertices")
    origin = verts.mean(axis=0)
    per_building: dict[str, list] = {}
    for oid, pts, tris, stype in building_surfaces(cj, origin):
        pts = np.asarray(pts)
        per_building.setdefault(oid, []).append((pts[np.asarray(tris).ravel()], stype))
    n_tris = sum(len(p) for parts in per_building.values() for p, _ in parts) // 3
    if n_tris > MAX_TRIANGLES:
        raise ValueError(f"{name} has {n_tris} triangles (limit {MAX_TRIANGLES}) — narrow the area")

    to_merc = Transformer.from_crs(_epsg(cj) or 4326, 3857, always_xy=True)
    cx, cy = to_merc.transform(origin[0], origin[1])
    lat = math.radians(Transformer.from_crs(3857, 4326, always_xy=True).transform(cx, cy)[1])
    stretch = 1 / math.cos(lat)  # mercator metres per ground metre at this latitude
    positions, colours, ranges = [], [], []
    for oid, parts in per_building.items():
        start = len(positions) // 3
        ground = min(float(p[:, 2].min()) for p, _ in parts)
        for pts, stype in parts:
            mx, my = to_merc.transform(pts[:, 0] + origin[0], pts[:, 1] + origin[1])
            xyz = np.column_stack([np.asarray(mx) - cx, np.asarray(my) - cy,
                                   (pts[:, 2] - ground) * stretch])
            positions.extend(np.round(xyz, 3).ravel().tolist())
            colours.extend(_SURFACE_RGB.get(stype, _SURFACE_RGB[None]) * len(pts))
        ranges.append([oid, start, len(positions) // 3 - start])
    # ``parts`` are [GML id, first vertex, vertex count] per building. A footprint layer's
    # ``gml_id`` joins them: the 3D tab draws the selected buildings, each once — as its
    # shell, and only the rest as a raised footprint.
    return {"name": name, "centre": [cx, cy], "positions": positions, "colours": colours,
            "buildings": len(per_building), "parts": ranges}
