"""chester-ui's JSON side: the one list, its roles and maps, and the reads it allows (UI.2).

Test-Level 1 — no model, no network, no browser. The cache holds a connector layer and a
computed one; one prompt connects them and a map bundles both.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from fastapi.testclient import TestClient

from chester import relations
from chester.ui.server import create_app

FIXTURES = Path(__file__).parent.parent / "probes" / "fixtures"


def _with_timestamps(path: Path) -> None:
    """OSM layers carry a timestamp column; the first chat run failed on exactly that."""
    import geopandas as gpd
    import pandas as pd

    gdf = gpd.read_file(path)
    gdf["timestamp"] = pd.Timestamp("2026-11-14T20:02:00")
    gdf.to_file(path)


def _workspace(tmp_path: Path) -> Path:
    cache = tmp_path / "geocache"
    cache.mkdir()
    for name in ("stops.gpkg", "zones.gpkg", "district.gpkg"):
        shutil.copy(FIXTURES / name, cache / name)
    _with_timestamps(cache / "zones.gpkg")
    (cache / "stops.gpkg.meta.json").write_text(json.dumps({"source": "connector/osm"}))
    (cache / "map.html").write_text("<html/>")
    calls = [
        relations.Call("osm_features", {}, {"ok": True, "output": str(cache / "stops.gpkg")}),
        relations.Call("vector_clip", {"input_path": "stops.gpkg"},
                       {"ok": True, "output": str(cache / "zones.gpkg")}),
        relations.Call("render_map", {"layers": ["stops.gpkg", "zones.gpkg"]},
                       {"ok": True, "output": str(cache / "map.html")}),
    ]
    relations.append(tmp_path, relations.records_for_run(
        calls, prompt_id="p1", text="t", agent="agent", model="m", workspace=tmp_path))
    return tmp_path


def test_the_one_list_carries_roles_prompts_and_maps(tmp_path):
    client = TestClient(create_app(str(_workspace(tmp_path))))
    inv = client.get("/api/inventory").json()
    roles = {d["name"]: d["role"] for d in inv["datasets"]}
    assert roles == {"stops": "input", "zones": "output", "district": None}
    assert inv["prompts"]["p1"]["text"] == "t"
    by_name = {d["dataset"]: d["name"] for d in inv["datasets"]}
    assert {(by_name[e["dataset"]], e["role"]) for e in inv["edges"]} == {
        ("stops", "input"), ("zones", "output")}  # the graph's edges, per prompt
    (m,) = inv["maps"]
    by_key = {d["dataset"]: d["name"] for d in inv["datasets"]}
    assert [by_key[k] for k in m["datasets"]] == ["stops", "zones"]


def test_geojson_ids_and_table_rows_name_the_same_feature(tmp_path):
    client = TestClient(create_app(str(_workspace(tmp_path))))
    key = next(d["dataset"] for d in client.get("/api/inventory").json()["datasets"]
               if d["name"] == "zones")
    fc = client.get("/api/geojson", params={"key": key}).json()
    rows = client.get("/api/table", params={"key": key}).json()["rows"]
    assert [f["id"] for f in fc["features"]] == [r["_id"] for r in rows]
    lon, lat = fc["features"][0]["geometry"]["coordinates"][0][0][:2]
    assert -180 <= lon <= 180 and -90 <= lat <= 90  # the browser gets EPSG:4326
    assert rows[0]["name"] == fc["features"][0]["properties"]["name"]


def test_only_cache_datasets_can_be_read(tmp_path):
    """The API is no file reader: a path that is not in the inventory is a 404."""
    client = TestClient(create_app(str(_workspace(tmp_path))))
    for key in ("../../etc/passwd", str(FIXTURES / "zones.gpkg"), "geocache/map.html"):
        assert client.get("/api/table", params={"key": key}).status_code == 404, key


def test_classes_are_mapclassifys_as_render_map_draws_them(tmp_path):
    import geopandas as gpd
    import mapclassify

    ws = _workspace(tmp_path)
    zones = ws / "geocache" / "zones.gpkg"
    gdf = gpd.read_file(zones)
    gdf["hoehe"] = [331.0, 352.5, 389.0]
    gdf.to_file(zones)
    client = TestClient(create_app(str(ws)))
    key = next(d["dataset"] for d in client.get("/api/inventory").json()["datasets"]
               if d["name"] == "zones")
    got = client.get("/api/classes", params={"key": key, "column": "hoehe", "k": 2}).json()
    assert got["bins"] == list(mapclassify.NaturalBreaks(gdf["hoehe"], k=2).bins)
    assert got["min"] == 331.0
    # no column, or one value only: no choropleth — as `render_map` draws a plain colour
    assert client.get("/api/classes", params={"key": key, "column": "nope"}).json() is None
