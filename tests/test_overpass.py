"""Overpass: a busy server hands over to a mirror, a wrong query does not (2026-11-28).

Test-Level 1 — no network. On 2026-11-27 overpass-api.de answered "502 … at capacity"
three times, and the model retried at once each time. The error texts below are the
ones osmnx raised then.
"""

from __future__ import annotations

import osmnx as ox
import pytest
from osmnx._errors import ResponseStatusCodeError

from chester import overpass

BUSY = ("'overpass-api.de' responded: 502 Bad Gateway # 502 Gateway Timeout This Overpass "
        "API server is currently at capacity.")
BAD = "'overpass-api.de' responded: 400 Bad Request — parse error: line 1"


def test_a_busy_server_hands_over_to_the_next():
    seen = []

    def call():
        seen.append(ox.settings.overpass_url)
        if len(seen) == 1:
            raise ResponseStatusCodeError(BUSY)
        return "features"

    configured = ox.settings.overpass_url
    assert overpass.query(call) == "features"
    assert len(seen) == 2 and seen[0] != seen[1]
    assert ox.settings.overpass_url == configured  # the global setting is restored


def test_a_wrong_query_is_not_sent_to_the_mirrors():
    seen = []

    def call():
        seen.append(ox.settings.overpass_url)
        raise ResponseStatusCodeError(BAD)

    with pytest.raises(ResponseStatusCodeError):
        overpass.query(call)
    assert len(seen) == 1


def test_all_busy_says_not_to_retry():
    def call():
        raise ResponseStatusCodeError(BUSY)

    with pytest.raises(overpass.OverpassBusy) as caught:
        overpass.query(call)
    assert len(caught.value.tried) == len(set(overpass.MIRRORS) | {ox.settings.overpass_url})
    assert "Do not call osm_features again" in str(caught.value)


def test_osm_features_reports_busy_servers_without_raising(tmp_path, monkeypatch):
    from chester.osmtools import build_tools

    def busy(*args, **kwargs):
        raise ResponseStatusCodeError(BUSY)

    monkeypatch.setattr(ox, "features_from_bbox", busy)
    osm_features = next(t for t in build_tools(str(tmp_path)) if t.__name__ == "osm_features")
    out = osm_features(tags={"amenity": "waste_basket"}, output_path="x.gpkg",
             bbox=[12.09, 49.01, 12.10, 49.02])
    assert out["ok"] is False and out["retry"] is False and "busy" in out["error"]
