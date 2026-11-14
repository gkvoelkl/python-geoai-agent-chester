"""The UI's HTTP side: a small JSON API over ``chester.ui.data`` and the built frontend.

FastAPI, decided 2026-11-14 together with the Svelte 5 frontend in ``../frontend``. The
frontend is built into ``frontend/dist`` and **checked in**, so running Chester's UI needs
``uv sync`` and nothing else — Node only for whoever works on the frontend.

Routes: ``/api/inventory`` (the one list), ``/api/geojson?key=…``, ``/api/table?key=…``;
everything else is the frontend. Started by ``ui.py`` at the repository root.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from chester.ui import data

#: The built frontend — next to this package, not inside the namespace package.
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

_NOT_BUILT = """<!doctype html><meta charset="utf-8"><title>Chester</title>
<p style="font:16px system-ui;margin:3rem">The frontend is not built: run
<code>npm install &amp;&amp; npm run build</code> in
<code>packages/chester-ui/frontend</code>.</p>"""


def create_app(workspace: str) -> FastAPI:
    app = FastAPI(title="Chester UI", docs_url="/api/docs", openapi_url="/api/openapi.json")

    def _guarded(fn, *args):
        try:
            return fn(workspace, *args)
        except data.UnknownDataset as exc:
            raise HTTPException(404, f"no dataset {exc.args[0]!r} in the cache") from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.get("/api/inventory")
    def inventory() -> dict:
        return data.inventory(workspace)

    @app.get("/api/geojson")
    def geojson(key: str = Query(...)) -> dict:
        return _guarded(data.geojson, key)

    @app.get("/api/table")
    def table(key: str = Query(...), offset: int = 0, limit: int = data.MAX_ROWS) -> dict:
        return _guarded(data.table, key, offset, limit)

    if (DIST / "index.html").is_file():
        app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")
    else:
        @app.get("/", response_class=HTMLResponse)
        def not_built() -> str:
            return _NOT_BUILT

    return app
