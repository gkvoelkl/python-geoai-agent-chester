"""chester-ui: every dataset in the left column can be downloaded (2026-12-05).

Test-Level 1 — no network, no browser. A GeoPackage goes out as it lies in the cache; a
shapefile as a zip of all its parts (``.shp`` alone opens nowhere); a key that is not a
cache dataset is refused, so the route cannot read arbitrary files.
"""

from __future__ import annotations

import io
import json
import shutil
import zipfile
from pathlib import Path

import geopandas as gpd
from fastapi.testclient import TestClient

from chester.ui.server import create_app

FIXTURES = Path(__file__).parent.parent / "probes" / "fixtures"


def _client(tmp_path: Path) -> TestClient:
    cache = tmp_path / "geocache"
    cache.mkdir()
    shutil.copy(FIXTURES / "stops.gpkg", cache / "stops.gpkg")
    gpd.read_file(FIXTURES / "zones.gpkg").to_file(cache / "zones.shp")
    (cache / "zones.shp.meta.json").write_text(json.dumps({"source": "chester"}))
    return TestClient(create_app(str(tmp_path)))


def _key(client: TestClient, stem: str) -> str:
    return next(d["dataset"] for d in client.get("/api/inventory").json()["datasets"]
                if Path(d["path"]).stem == stem)


def test_a_geopackage_comes_as_it_is(tmp_path):
    client = _client(tmp_path)
    reply = client.get("/api/download", params={"key": _key(client, "stops")})
    assert reply.status_code == 200
    assert reply.content == (tmp_path / "geocache" / "stops.gpkg").read_bytes()
    assert 'filename="stops.gpkg"' in reply.headers["content-disposition"]


def test_a_shapefile_comes_as_a_zip_with_all_its_parts(tmp_path):
    client = _client(tmp_path)
    reply = client.get("/api/download", params={"key": _key(client, "zones")})
    assert reply.status_code == 200
    assert 'filename="zones.zip"' in reply.headers["content-disposition"]
    names = set(zipfile.ZipFile(io.BytesIO(reply.content)).namelist())
    assert {"zones.shp", "zones.shx", "zones.dbf", "zones.prj", "zones.shp.meta.json"} <= names


def test_only_cache_datasets_can_be_downloaded(tmp_path):
    client = _client(tmp_path)
    for key in ("../pyproject.toml", "geocache/../../etc/passwd", "nope.gpkg::x"):
        assert client.get("/api/download", params={"key": key}).status_code == 404
