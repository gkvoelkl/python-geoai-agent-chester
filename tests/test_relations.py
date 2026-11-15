"""The data relations of Phase UI.1: prompt → input/output data, map → data, tied to the cache.

Test-Level 1 — no model, no network. Decided 2026-11-14: connector data is a prompt's input,
computed data its output; a relation goes with its data, a prompt when it has no data left,
a map when none of its layers is left; clearing the cache leaves nothing.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from pydantic_ai import Agent
from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart
from pydantic_ai.models.function import FunctionModel
from pydantic_ai_harness.code_mode import CodeMode

from chester import relations
from chester.runtime.relationlog import RelationLogCapability

FIXTURES = Path(__file__).parent.parent / "probes" / "fixtures"


def _cache(tmp_path: Path) -> Path:
    """A workspace whose cache holds a connector layer and a district the user had."""
    cache = tmp_path / "geocache"
    cache.mkdir()
    for name in ("stops.gpkg", "district.gpkg"):
        shutil.copy(FIXTURES / name, cache / name)
    shutil.copy(FIXTURES / "district.gpkg", cache / "x_boundary.gpkg")
    for name, source in (("stops.gpkg", "connector/osm"),
                         ("x_boundary.gpkg", "connector/nominatim")):
        (cache / f"{name}.meta.json").write_text(json.dumps({"source": source}))
    return cache


def _run(tmp_path: Path) -> tuple[Path, list[dict]]:
    cache = _cache(tmp_path)
    shutil.copy(cache / "stops.gpkg", cache / "buffer.gpkg")
    (cache / "map.html").write_text("<html/>")
    calls = [
        relations.Call("geocode", {"query": "X"},
                       {"ok": True, "bbox": [1, 2, 3, 4],
                        "boundary": str(cache / "x_boundary.gpkg")}),
        relations.Call("osm_features", {"place": "X", "output_path": "stops.gpkg"},
                       {"ok": True, "output": str(cache / "stops.gpkg")}),
        relations.Call("vector_buffer", {"input_path": "stops.gpkg", "distance": 500,
                                         "output_path": "buffer.gpkg"},
                       {"ok": True, "output": str(cache / "buffer.gpkg")}),
        relations.Call("render_map", {"layers": ["buffer.gpkg", "geocache/district.gpkg"],
                                      "output_path": "map.html"},
                       {"ok": True, "output": str(cache / "map.html")}),
        relations.Call("vector_clip", {"input_path": "stops.gpkg"}, {"ok": False, "error": "x"}),
    ]
    records = relations.records_for_run(calls, prompt_id="r1", text="Puffer um Haltestellen",
                                        agent="agent", model="m", workspace=tmp_path)
    relations.append(tmp_path, records)
    return cache, records


def _roles(graph: relations.Graph) -> dict[str, str]:
    return {Path(e["path"]).name: e["role"] for e in graph.edges}


def test_connector_data_is_input_computed_data_is_output(tmp_path):
    _run(tmp_path)
    graph = relations.load(tmp_path)
    assert _roles(graph) == {"stops.gpkg": "input", "buffer.gpkg": "output",
                             "district.gpkg": "input",  # read by the map, never written
                             "x_boundary.gpkg": "input"}  # geocode's `boundary`
    assert graph.prompts["r1"]["text"] == "Puffer um Haltestellen"
    (m,) = graph.maps.values()
    assert [Path(p).name for p in m["layers"]] == ["buffer.gpkg", "district.gpkg"]
    assert Path(m["id"]).name == "map.html" and "map.html" not in _roles(graph)


def test_a_relation_goes_with_its_data_a_map_with_its_last_layer(tmp_path):
    cache, _ = _run(tmp_path)
    (cache / "buffer.gpkg").unlink()
    graph = relations.load(tmp_path)
    assert "buffer.gpkg" not in _roles(graph)
    assert [Path(p).name for p in next(iter(graph.maps.values()))["layers"]] == ["district.gpkg"]
    (cache / "district.gpkg").unlink()
    assert relations.load(tmp_path).maps == {}
    assert "r1" in relations.load(tmp_path).prompts  # stops.gpkg is still there


def test_clearing_the_cache_leaves_nothing(tmp_path):
    cache, _ = _run(tmp_path)
    for f in cache.glob("*.gpkg"):
        f.unlink()
    graph = relations.load(tmp_path)
    assert (graph.prompts, graph.edges, graph.maps) == ({}, [], {})


def test_the_store_lives_in_the_cache_and_is_not_geodata(tmp_path):
    _run(tmp_path)
    store = relations.store_path(tmp_path)
    assert store.parent.name == "geocache" and store.suffix not in relations.GEO_EXTS


def test_a_run_without_data_adds_nothing(tmp_path):
    calls = [relations.Call("geocode", {"query": "X"}, {"ok": True, "bbox": [1, 2, 3, 4]})]
    assert relations.records_for_run(calls, prompt_id="r", text="t", agent="agent",
                                     model="m", workspace=tmp_path) == []


def test_the_capability_records_a_code_mode_run(tmp_path):
    """The calls inside `run_code` are the run's calls — the coder is recorded like the agent."""
    cache = _cache(tmp_path)
    program = ('s = await osm_features(place="X", output_path="stops.gpkg")\n'
               'b = await vector_buffer(input_path=s["output"], distance=5,'
               ' output_path="buffer.gpkg")')
    turns = iter([ModelResponse(parts=[ToolCallPart("run_code", {"code": program})]),
                  ModelResponse(parts=[TextPart("done")])])
    agent = Agent(FunctionModel(lambda _m, _i: next(turns)), capabilities=[
        CodeMode(tools=["osm_features", "vector_buffer"]),
        RelationLogCapability(workspace=str(tmp_path))])

    @agent.tool_plain
    def osm_features(place: str, output_path: str) -> dict:
        """Stub."""
        return {"ok": True, "output": str(cache / "stops.gpkg")}

    @agent.tool_plain
    def vector_buffer(input_path: str, distance: float, output_path: str) -> dict:
        """Stub."""
        shutil.copy(input_path, cache / "buffer.gpkg")
        return {"ok": True, "output": str(cache / "buffer.gpkg")}

    agent.run_sync("Haltestellen puffern")
    graph = relations.load(tmp_path)
    assert _roles(graph) == {"stops.gpkg": "input", "buffer.gpkg": "output"}
    (prompt,) = graph.prompts.values()
    assert prompt["text"] == "Haltestellen puffern" and prompt["agent"] == "code"
    assert prompt["answer"] == "done"  # the conversation survives a reload of the UI
    assert prompt["programs"] == [program]  # the computation, shown beside the graph


def test_a_run_that_dies_still_records_what_it_fetched(tmp_path):
    """The files are in the cache whether or not an answer came — so is their prompt."""
    import pytest

    cache = _cache(tmp_path)
    turns = iter([ModelResponse(parts=[ToolCallPart("osm_features", {"place": "X"})])])

    def model(_m, _i):
        try:
            return next(turns)
        except StopIteration:
            raise RuntimeError("model gone") from None

    agent = Agent(FunctionModel(model), capabilities=[RelationLogCapability(str(tmp_path))])

    @agent.tool_plain
    def osm_features(place: str) -> dict:
        """Stub."""
        return {"ok": True, "output": str(cache / "stops.gpkg")}

    with pytest.raises(RuntimeError):
        agent.run_sync("Haltestellen holen")
    graph = relations.load(tmp_path)
    assert _roles(graph) == {"stops.gpkg": "input"}
    assert "model gone" in next(iter(graph.prompts.values()))["answer"]


def test_a_map_keeps_how_chester_coloured_it(tmp_path):
    """`render_map(column=…)` is a choropleth — the viewer needs column, scheme, k and cmap."""
    cache = _cache(tmp_path)
    (cache / "m.html").write_text("<html/>")
    calls = [relations.Call("render_map", {"layers": ["district.gpkg"], "column": "hoehe",
                                           "k": 7}, {"ok": True, "output": str(cache / "m.html")}),
             relations.Call("render_map", {"layers": ["district.gpkg"]},
                            {"ok": True, "output": str(cache / "m.html")})]
    styled, plain = (r for r in relations.records_for_run(
        calls, prompt_id="p", text="t", agent="agent", model="m", workspace=tmp_path)
        if r["kind"] == "map")
    assert styled["style"] == {"column": "hoehe", "scheme": "NaturalBreaks", "k": 7,
                               "cmap": "YlOrRd"}
    assert plain["style"] is None


def test_a_team_ressort_reports_its_files_under_outputs(tmp_path):
    """First live team run (2026-11-15): the ressort's layers came out as merely read and its
    map was missing — a ressort lists what it wrote under `outputs`, a list."""
    cache = _cache(tmp_path)
    shutil.copy(cache / "stops.gpkg", cache / "pharmacies.gpkg")
    (cache / "map.html").write_text("<html/>")
    calls = [
        relations.Call("ressort_data", {"task": "…"},
                       {"ok": True, "ressort": "data",
                        "outputs": [str(cache / "stops.gpkg"), str(cache / "pharmacies.gpkg")]}),
        relations.Call("ressort_output", {"task": "…"},
                       {"ok": True, "ressort": "output", "outputs": [str(cache / "map.html")]}),
    ]
    records = relations.records_for_run(calls, prompt_id="t", text="Apotheken", agent="team",
                                        model="m", workspace=tmp_path)
    relations.append(tmp_path, records)
    graph = relations.load(tmp_path)
    assert _roles(graph) == {"stops.gpkg": "input", "pharmacies.gpkg": "output"}
    (m,) = graph.maps.values()
    assert m["layers_inferred"] is True  # the orchestrator never sees the render_map call
    assert {Path(p).name for p in m["layers"]} == {"stops.gpkg", "pharmacies.gpkg"}
