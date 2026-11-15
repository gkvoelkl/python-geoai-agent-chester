"""chester-ui's 3D shells: a CityJSON in the cache becomes a mesh on the basemap (2026-11-15).

Test-Level 1 — no network, no browser. One 10 × 10 m box building, 20 m tall, standing at
330 m above sea level in Regensburg (EPSG:25832): it must arrive standing on 0, as tall as it
is in web-mercator metres, and only by a name the cache actually holds.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from chester.ui import city3d
from chester.ui.server import create_app

X, Y, GROUND, HEIGHT = 726600.0, 5433650.0, 330.0, 20.0


def _box() -> dict:
    corners = [(X, Y), (X + 10, Y), (X + 10, Y + 10), (X, Y + 10)]
    vertices = [[x, y, GROUND] for x, y in corners] + [[x, y, GROUND + HEIGHT] for x, y in corners]
    walls = [[[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i]] for i in range(4)]
    surfaces = [[[3, 2, 1, 0]], *walls, [[4, 5, 6, 7]]]
    return {
        "type": "CityJSON", "version": "1.1",
        "metadata": {"referenceSystem": "https://www.opengis.net/def/crs/EPSG/0/25832",
                     "geographicalExtent": [X, Y, GROUND, X + 10, Y + 10, GROUND + HEIGHT]},
        "CityObjects": {"DEBY_LOD2_1": {"type": "Building", "geometry": [{
            "type": "MultiSurface", "lod": "2", "boundaries": surfaces,
            "semantics": {"surfaces": [{"type": "GroundSurface"}, {"type": "WallSurface"},
                                       {"type": "RoofSurface"}],
                          "values": [0, 1, 1, 1, 1, 2]}}]}},
        "vertices": vertices,
    }


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    cache = tmp_path / "geocache"
    cache.mkdir()
    (cache / "street_3d.cityjson").write_text(json.dumps(_box()))
    (cache / "street_3d.cityjson.meta.json").write_text(json.dumps({"licence": "LoD2 © BY"}))
    return tmp_path


def test_models_lists_the_cityjson_with_its_wgs84_extent(workspace):
    [model] = city3d.models(str(workspace))
    assert model["name"] == "street_3d" and model["buildings"] == 1
    assert model["licence"] == "LoD2 © BY"
    w, s, e, n = model["bbox"]
    assert 12.09 < w < e < 12.11 and 49.01 < s < n < 49.02  # Regensburg, not UTM metres


def test_the_mesh_stands_on_zero_and_keeps_its_height(workspace):
    mesh = city3d.mesh(str(workspace), "street_3d")
    xyz = np.asarray(mesh["positions"]).reshape(-1, 3)
    assert len(xyz) % 3 == 0 and len(mesh["colours"]) == len(mesh["positions"])
    assert xyz[:, 2].min() == pytest.approx(0)
    # Mercator metres are ground metres / cos(lat): 20 m at 49° N reads ~30.5.
    lat = math.radians(49.014)
    assert xyz[:, 2].max() == pytest.approx(HEIGHT / math.cos(lat), rel=1e-3)
    assert np.ptp(xyz[:, 0]) == pytest.approx(10 / math.cos(lat), rel=0.05)
    assert mesh["parts"] == [["DEBY_LOD2_1", 0, len(xyz)]]
    assert mesh["buildings"] == 1


def test_only_cache_files_are_read(workspace):
    client = TestClient(create_app(str(workspace)))
    assert client.get("/api/city").json()[0]["name"] == "street_3d"
    assert client.get("/api/city/street_3d").status_code == 200
    assert client.get("/api/city/nope").status_code == 404
    assert client.get("/api/city/..%2Fgeocache%2Fstreet_3d").status_code == 404
