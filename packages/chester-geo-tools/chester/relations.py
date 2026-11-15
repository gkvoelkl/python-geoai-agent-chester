"""Which prompt used which data, which it produced, which maps bundle which — tied to the cache.

The model of the coming UI (Phase UI, decided 2026-11-14): three things — *data* (a layer in
the GeoCache), *prompts* (one run) and *maps* (a bundle of several data). Data fetched by a
connector is a prompt's **input**, data it computed is its **output**; both are the same
kind of thing and either can be shown as a map or a table.

The relations live **inside the cache** (``<workspace>/geocache/relations.jsonl``) and die
with it. Nothing here hooks into ``geocache``: :func:`load` keeps only what still exists on
disk, so TTL expiry, ``rm``, ``rm all``, ``--prune`` and deleting by hand all work the same
way — a relation goes with its data, a prompt when it has no data left, a map when none of
its layers is left.

Append-only JSON lines, one ``write`` per record (``O_APPEND``), because the agent, team and
code gateways may share one workspace. Pure: no agent stack, the recorder that feeds it is
``chester.runtime.relationlog``.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from chester.geocache import GEOCACHE_DIRNAME, VECTOR_SCAN_EXTS
from chester.geofacts import RASTER_EXTS

STORE_NAME = "relations.jsonl"
GEO_EXTS = frozenset(VECTOR_SCAN_EXTS | RASTER_EXTS)
#: Tools whose ``output`` is a map bundling the layers in their ``layers`` argument.
MAP_TOOLS = frozenset({"render_map"})
#: Result keys that carry a written file: the wrapper tools' ``output``, QGIS's
#: ``results.OUTPUT``, and ``geocode``'s ``boundary`` — missed in the first live run
#: (2026-11-14), the municipal boundary was absent from the graph.
PRODUCED_KEYS = frozenset({"output", "OUTPUT", "boundary"})
#: ``render_map`` styling a map record keeps, with the tool's defaults — so a viewer can
#: colour the map the way Chester did instead of in one flat colour (2026-11-14).
STYLE_DEFAULTS = {"scheme": "NaturalBreaks", "k": 5, "cmap": "YlOrRd"}
#: The answer is kept with its prompt, so a viewer can show the conversation after a reload
#: without reading SelmaKit's sessions; long answers are cut, the data are what count.
MAX_ANSWER_CHARS = 8000
#: Chester-Code's ``run_code`` programs that ran, kept with their prompt so the UI can show
#: the computation beside its data (Phase UI.4/RS); the total is capped, the last one wins.
MAX_PROGRAM_CHARS = 30000
#: How deep :func:`produced_paths` looks into a result (``parts[i].output`` is depth 3).
_MAX_DEPTH = 4


@dataclass(frozen=True)
class Call:
    """One tool call of a run: name, arguments, result (any of them may be partial)."""

    tool: str
    args: dict[str, Any]
    result: Any


@dataclass
class Graph:
    """What :func:`load` returns: only what still exists on disk."""

    prompts: dict[str, dict] = field(default_factory=dict)
    edges: list[dict] = field(default_factory=list)   # {prompt, path, role, tool}
    maps: dict[str, dict] = field(default_factory=dict)

    def datasets(self) -> list[str]:
        """The one list: every path some prompt touched, in first-seen order."""
        return list(dict.fromkeys(e["path"] for e in self.edges))


def store_path(workspace: str | os.PathLike[str]) -> Path:
    return Path(workspace) / GEOCACHE_DIRNAME / STORE_NAME


def _is_geodata(path: str) -> bool:
    return Path(path).suffix.lower() in GEO_EXTS


def locate(path: str, workspace: str | os.PathLike[str]) -> str | None:
    """``path`` as an existing absolute file, trying the spellings the tools accept.

    Not ``resolve_path``: that touches the dataset on read and would extend its TTL every
    time a relation is written or read.
    """
    if not isinstance(path, str) or not path.strip():
        return None
    ws = Path(workspace)
    raw = Path(os.path.expanduser(path.strip()))
    tail = path.strip().split(f"{GEOCACHE_DIRNAME}/", 1)[-1]
    for candidate in (raw, ws / GEOCACHE_DIRNAME / tail, ws / tail,
                      ws / GEOCACHE_DIRNAME / raw.name):
        if candidate.is_file():
            return str(candidate.resolve())
    return None


def argument_paths(args: dict[str, Any]) -> list[str]:
    """Every string in ``args`` that names a geodata file (``*_path``, ``*_paths``, lists)."""
    out: list[str] = []
    for key, value in (args or {}).items():
        if key == "output_path" or key.startswith("output"):
            continue
        values = value if isinstance(value, list) else [value]
        out += [v for v in values if isinstance(v, str) and _is_geodata(v)]
    return out


def produced_paths(result: Any, depth: int = 0) -> list[str]:
    """Every string under a :data:`PRODUCED_KEYS` key in a result, nested ones included."""
    result = _parsed(result)
    if depth > _MAX_DEPTH or (isinstance(result, dict) and result.get("ok") is False):
        return []
    if isinstance(result, list):
        return [p for item in result for p in produced_paths(item, depth + 1)]
    if not isinstance(result, dict):
        return []
    out: list[str] = []
    for key, value in result.items():
        if key in PRODUCED_KEYS and isinstance(value, str):
            out.append(value)
        elif key == "outputs" and isinstance(value, list):
            # A chester-team ressort lists what it wrote here (found in the first live team
            # run, 2026-11-15 — its layers were recorded as merely read).
            out += [v for v in value if isinstance(v, str)]
        elif isinstance(value, dict | list):
            out += produced_paths(value, depth + 1)
    return out


def _parsed(result: Any) -> Any:
    """A result that arrives as JSON text (a persisted session), parsed; else unchanged."""
    if isinstance(result, str) and result.lstrip().startswith("{"):
        try:
            return json.loads(result)
        except ValueError:
            return None
    return result


def _style(args: dict[str, Any]) -> dict | None:
    """The choropleth of a ``render_map`` call — ``None`` when it drew no column."""
    column = args.get("column")
    if not isinstance(column, str) or not column.strip():
        return None
    return {"column": column, **{k: args.get(k) or v for k, v in STYLE_DEFAULTS.items()}}


def _capped(programs: list[str]) -> list[str]:
    """The newest programs that fit :data:`MAX_PROGRAM_CHARS` together, in run order."""
    kept: list[str] = []
    total = 0
    for code in reversed(programs):
        total += len(code)
        if total > MAX_PROGRAM_CHARS and kept:
            break
        kept.append(code[:MAX_PROGRAM_CHARS])
    return kept[::-1]


def _source(path: str) -> str:
    """The provenance sidecar's ``source`` (``connector/…``, ``chester``), or ``""``."""
    try:
        return str(json.loads(Path(path + ".meta.json").read_text()).get("source") or "")
    except (OSError, ValueError, AttributeError):
        return ""


def records_for_run(  # noqa: PLR0913  # each keyword is one field of the prompt record;
        # a bundling object would only move them, not reduce them
        calls: Iterable[Call], *, prompt_id: str, text: str, agent: str,
                    model: str, workspace: str | os.PathLike[str],
                    when: str | None = None, answer: str = "",
                    programs: list[str] | None = None) -> list[dict]:
    """The records one run adds: its prompt, one edge per dataset, one record per map.

    A file the run wrote is **input** when a connector wrote it (sidecar ``source:
    connector/…``) and **output** otherwise; a file it only read is input. A dataset gets
    one edge per prompt — written beats read, so a layer produced and then reused stays
    output.
    """
    roles: dict[str, tuple[str, str]] = {}
    maps: list[dict] = []
    team_maps: list[str] = []
    for call in calls:
        for raw in produced_paths(call.result):
            path = locate(raw, workspace)
            if path is None:
                continue
            if call.tool not in MAP_TOOLS and path.lower().endswith(".html"):
                team_maps.append(path)  # a ressort's map: which layers it shows is not visible
            if call.tool in MAP_TOOLS or not _is_geodata(path):
                if call.tool in MAP_TOOLS:
                    layers = [p for p in (locate(a, workspace) for a in argument_paths(call.args))
                              if p is not None]
                    maps.append({"kind": "map", "id": path, "prompt": prompt_id,
                                 "layers": list(dict.fromkeys(layers)),
                                 "style": _style(call.args)})
                continue
            role = "input" if _source(path).startswith("connector/") else "output"
            roles[path] = (role, call.tool)
        for raw in argument_paths(call.args):
            path = locate(raw, workspace)
            if path is not None and path not in roles:
                roles[path] = ("input", call.tool)
    # The orchestrator sees a ressort's map but not the `render_map` call inside it, so the
    # layers are inferred — this run's data — and say so; a viewer may show one too many.
    maps += [{"kind": "map", "id": m, "prompt": prompt_id, "layers": list(roles),
              "style": None, "layers_inferred": True} for m in dict.fromkeys(team_maps)]
    if not roles and not maps:
        return []
    when = when or datetime.now(UTC).isoformat(timespec="seconds")
    return [
        {"kind": "prompt", "id": prompt_id, "ts": when, "text": text, "agent": agent,
         "model": model, "answer": answer[:MAX_ANSWER_CHARS],
         "programs": _capped(programs or [])},
        *({"kind": "edge", "prompt": prompt_id, "path": p, "role": r, "tool": t}
          for p, (r, t) in roles.items()),
        *maps,
    ]


def append(workspace: str | os.PathLike[str], records: list[dict]) -> None:
    """Append ``records``, one ``write`` per line so parallel gateways do not interleave."""
    if not records:
        return
    path = store_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        for record in records:
            os.write(fd, (json.dumps(record, ensure_ascii=False) + "\n").encode())
    finally:
        os.close(fd)


def load(workspace: str | os.PathLike[str]) -> Graph:
    """The relations still backed by files: dead edges, prompts and maps are left out."""
    graph = Graph()
    try:
        lines = store_path(workspace).read_text(encoding="utf-8").splitlines()
    except OSError:
        return graph
    prompts: dict[str, dict] = {}
    seen: set[tuple[str, str]] = set()
    for line in lines:
        try:
            rec = json.loads(line)
        except ValueError:
            continue  # a torn last line from a crash costs that line, not the store
        kind = rec.get("kind")
        if kind == "prompt":
            prompts[rec["id"]] = {k: v for k, v in rec.items() if k != "kind"}
        elif kind == "edge" and Path(rec.get("path", "")).is_file():
            if (rec["prompt"], rec["path"]) not in seen:
                seen.add((rec["prompt"], rec["path"]))
                graph.edges.append({k: v for k, v in rec.items() if k != "kind"})
        elif kind == "map":
            layers = [p for p in rec.get("layers") or [] if Path(p).is_file()]
            if layers:
                graph.maps[rec["id"]] = {**{k: v for k, v in rec.items() if k != "kind"},
                                         "layers": layers}
    alive = {e["prompt"] for e in graph.edges} | {m["prompt"] for m in graph.maps.values()}
    graph.prompts = {k: v for k, v in prompts.items() if k in alive}
    return graph
