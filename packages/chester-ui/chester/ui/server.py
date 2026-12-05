"""The UI's HTTP side: a small JSON API over ``chester.ui.data`` and the built frontend.

FastAPI, decided 2026-11-14 together with the Svelte 5 frontend in ``../frontend``. The
frontend is built into ``frontend/dist`` and **checked in**, so running Chester's UI needs
``uv sync`` and nothing else — Node only for whoever works on the frontend.

Routes: ``/api/inventory`` (the one list), ``/api/geojson?key=…``, ``/api/table?key=…``,
``/api/raster?key=…`` (builds the display copy, ``chester.ui.rasters``) and
``/api/tiles/{z}/{x}/{y}.png?key=…``, ``/api/download?key=…`` (the file itself),
``/api/city`` and ``/api/city/{name}`` (LoD2 shells for the 3D tab, ``chester.ui.city3d``),
``/api/agents`` and ``POST /api/chat`` (UI.3, ``chester.ui.chat``), ``GET/PUT
/api/settings`` (``chester.ui.settings``); everything else is the frontend. Started by
``ui.py`` at the repository root.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from chester.ui import chat, city3d, data, rasters, settings

#: The built frontend — next to this package, not inside the namespace package.
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

_NOT_BUILT = """<!doctype html><meta charset="utf-8"><title>Chester</title>
<p style="font:16px system-ui;margin:3rem">The frontend is not built: run
<code>npm install &amp;&amp; npm run build</code> in
<code>packages/chester-ui/frontend</code>.</p>"""


def _http(fn, workspace: str, *args):
    """``fn(workspace, *args)``, its refusals as HTTP errors: unknown key 404, wrong kind 422."""
    try:
        return fn(workspace, *args)
    except data.UnknownDataset as exc:
        raise HTTPException(404, f"no dataset {exc.args[0]!r} in the cache") from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


def _mount_frontend(app: FastAPI) -> None:
    if (DIST / "index.html").is_file():
        app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")
        return

    @app.get("/", response_class=HTMLResponse)
    def not_built() -> str:
        return _NOT_BUILT


class SettingsIn(BaseModel):
    text: str
    mtime: int


class ChatIn(BaseModel):
    agent: str = "agent"
    text: str = ""


def create_app(workspace: str) -> FastAPI:
    app = FastAPI(title="Chester UI", docs_url="/api/docs", openapi_url="/api/openapi.json")
    _data_routes(app, workspace)
    _city_routes(app, workspace)
    _file_routes(app, workspace)
    _chat_routes(app)
    _settings_routes(app)
    _mount_frontend(app)
    return app


def _settings_routes(app: FastAPI) -> None:
    @app.get("/api/settings")
    def read_settings() -> dict:
        return settings.read()

    @app.put("/api/settings")
    def write_settings(incoming: SettingsIn) -> dict:
        try:
            return settings.write(incoming.text, incoming.mtime)
        except settings.Conflict as exc:
            raise HTTPException(409, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc


def _chat_routes(app: FastAPI) -> None:
    @app.get("/api/agents")
    def agents() -> list[dict]:
        return chat.agents()

    @app.post("/api/cancel")
    def cancel_turn(incoming: ChatIn) -> dict:
        if incoming.agent not in chat.AGENTS:
            raise HTTPException(422, f"unknown agent {incoming.agent!r}")
        return {"marker": chat.cancel(incoming.agent)}

    @app.post("/api/chat")
    def chat_turn(incoming: ChatIn) -> StreamingResponse:
        if incoming.agent not in chat.AGENTS:
            raise HTTPException(422, f"unknown agent {incoming.agent!r}")
        return StreamingResponse(chat.stream(incoming.agent, incoming.text),
                                 media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


def _file_routes(app: FastAPI, workspace: str) -> None:
    @app.get("/api/download")
    def download(key: str = Query(...)) -> Response:
        body, name = _http(data.download, workspace, key)
        if isinstance(body, Path):
            return FileResponse(body, filename=name)
        return Response(body, media_type="application/zip",
                        headers={"Content-Disposition": f'attachment; filename="{name}"'})


def _city_routes(app: FastAPI, workspace: str) -> None:
    @app.get("/api/city")
    def city_models() -> list[dict]:
        return city3d.models(workspace)

    @app.get("/api/city/{name}")
    def city_mesh(name: str) -> dict:
        try:
            return city3d.mesh(workspace, name)
        except KeyError as exc:
            raise HTTPException(404, f"no city model {name!r} in the cache") from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc


def _data_routes(app: FastAPI, workspace: str) -> None:
    def _guarded(fn, *args):
        return _http(fn, workspace, *args)

    @app.get("/api/inventory")
    def inventory() -> dict:
        return data.inventory(workspace)

    @app.get("/api/geojson")
    def geojson(key: str = Query(...)) -> dict:
        return _guarded(data.geojson, key)

    @app.get("/api/table")
    def table(key: str = Query(...), offset: int = 0, limit: int = data.MAX_ROWS) -> dict:
        return _guarded(data.table, key, offset, limit)

    @app.get("/api/classes")
    def classes(key: str, column: str, scheme: str = "NaturalBreaks", k: int = 5) -> dict | None:
        return _guarded(data.classes, key, column, scheme, k)

    @app.get("/api/raster")
    def raster(key: str = Query(...)) -> dict:
        info = _guarded(rasters.prepare, key)
        return {k: v for k, v in info.items() if k not in ("preview", "source")}

    @app.get("/api/value")
    def value(key: str, lon: float, lat: float) -> dict:
        return _guarded(rasters.value, key, lon, lat)

    @app.get("/api/tiles/{z}/{x}/{y}.png")
    def tile(z: int, x: int, y: int, key: str = Query(...), shade: bool = False) -> Response:
        png = _guarded(rasters.tile, key, z, x, y, shade)
        if png is None:
            return Response(status_code=204)
        return Response(png, media_type="image/png", headers={"Cache-Control": "max-age=3600"})
