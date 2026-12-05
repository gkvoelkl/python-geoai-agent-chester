"""Smoke test of the UI in a real browser: map, table and graph load, and keep their sizes.

Test-Level 1, but with a browser: Playwright drives the **installed Google Chrome**
(``channel="chrome"``, no browser download); without Playwright or Chrome it skips. The UI
runs against a temporary cache, not the real one.

Why it exists (2026-11-14, all found by eye, none by a test): the map stayed grey (MapLibre's
worker failed to load), a 40-column table made the map 3000 px wide behind a 750 px window,
the table ran under the chat, a long list pushed the whole page up so the chat input moved,
and an overlay hid the end of the graph's chain. Each assertion below is one of these. The
layout changed on 2026-11-15 (chat in the middle, the views as tabs on the right); the
assertions moved with it.
"""

from __future__ import annotations

import json
import shutil
import socket
import threading
import time
from pathlib import Path

import pytest

from chester import relations

sync_api = pytest.importorskip("playwright.sync_api", reason="Playwright is a dev dependency")

FIXTURES = Path(__file__).parent.parent / "probes" / "fixtures"
WIDE = 40  # columns — the table that once made the map 3000 px wide


def _workspace(root: Path) -> Path:
    import geopandas as gpd

    cache = root / "geocache"
    cache.mkdir(parents=True)
    shutil.copy(FIXTURES / "stops.gpkg", cache / "stops.gpkg")
    (cache / "stops.gpkg.meta.json").write_text(json.dumps({"source": "connector/osm"}))
    zones = gpd.read_file(FIXTURES / "zones.gpkg")
    for i in range(WIDE):
        zones[f"attribute_number_{i}"] = i
    zones.to_file(cache / "zones.gpkg")
    (cache / "map.html").write_text("<html/>")
    calls = [
        relations.Call("osm_features", {}, {"ok": True, "output": str(cache / "stops.gpkg")}),
        relations.Call("vector_clip", {"input_path": "stops.gpkg"},
                       {"ok": True, "output": str(cache / "zones.gpkg")}),
        relations.Call("render_map", {"layers": ["stops.gpkg", "zones.gpkg"]},
                       {"ok": True, "output": str(cache / "map.html")}),
    ]
    relations.append(root, relations.records_for_run(
        calls, prompt_id="p1", text="Zonen um Haltestellen", agent="agent", model="m",
        workspace=root, answer="Fertig."))
    return root


@pytest.fixture(scope="module")
def ui_url(tmp_path_factory):
    import uvicorn

    from chester.ui.server import DIST, create_app

    if not (DIST / "index.html").is_file():
        pytest.skip("frontend not built")
    ws = _workspace(tmp_path_factory.mktemp("ui"))
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(create_app(str(ws)), host="127.0.0.1", port=port,
                                           log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch(channel="chrome", headless=True)
        except Exception as exc:  # noqa: BLE001 - no Chrome here is a skip, not a failure
            pytest.skip(f"Google Chrome not available: {exc}")
        yield b
        b.close()


def _box(page, selector: str) -> dict:
    return page.eval_on_selector(selector, "e => e.getBoundingClientRect().toJSON()")


def test_map_table_and_graph_keep_their_place(ui_url, browser):
    page = browser.new_page(viewport={"width": 1440, "height": 800})
    errors: list[str] = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    page.goto(ui_url)
    page.get_by_role("button", name="zones").first.click()

    # Layout since 2026-11-15: list | chat | views (Karte, Tabelle, Zusammenhang as tabs).
    main, chat = _box(page, "main"), _box(page, "aside.chat")
    assert chat["right"] <= main["left"] + 1  # the chat sits between list and views
    page.wait_for_selector(".maplibregl-map")
    map_box = _box(page, ".maplibregl-map")
    assert 200 < map_box["width"] <= main["width"] + 1, map_box   # not 3000 px behind 750

    page.get_by_role("button", name="Tabelle").click()
    page.wait_for_selector(".row", timeout=10000)
    table = _box(page, "section")
    assert main["left"] - 1 <= table["left"] and table["right"] <= main["right"] + 1
    assert page.eval_on_selector("textarea", "e => e.getBoundingClientRect().bottom") <= 800
    assert page.evaluate("document.scrollingElement.scrollTop") == 0  # the page did not shift
    assert page.locator(".row").count() == 3  # the zones fixture's features

    page.locator(".row").first.click()
    assert page.locator(".row.sel").count() == 1  # row ↔ feature selection holds

    page.get_by_role("button", name="Zusammenhang").click()
    page.wait_for_selector(".svelte-flow__node", timeout=10000)
    assert page.locator(".svelte-flow__node").count() >= 4  # input, prompt, output, map
    graph = _box(page, ".svelte-flow")
    assert graph["right"] <= main["right"] + 1

    worker = [e for e in errors if "Worker failed" in e or "is not iterable" in e]
    assert not worker, worker  # the grey-map and missing-field failures
    page.close()


def test_the_dark_theme_can_be_chosen(ui_url, browser):
    page = browser.new_page()
    page.goto(f"{ui_url}/?theme=dark")
    page.wait_for_selector("aside button")
    assert page.evaluate("document.documentElement.dataset.theme") == "dark"
    bg = page.evaluate("getComputedStyle(document.body).backgroundColor")
    assert bg == "rgb(11, 15, 20)", bg  # --color-canvas of the dark theme
    page.close()


def test_arrow_keys_recall_earlier_prompts(ui_url, browser):
    """↑ brings back the last prompt, ↓ returns to the unsent draft — as in a shell."""
    page = browser.new_page()
    page.goto(ui_url)
    box = page.locator("textarea")
    page.wait_for_selector("text=Zonen um Haltestellen")  # the fixture's prompt, from the cache
    box.click()
    box.type("mein Entwurf")
    box.press("ArrowUp")
    assert box.input_value() == "Zonen um Haltestellen"
    box.press("ArrowDown")
    assert box.input_value() == "mein Entwurf"
    page.close()


def test_column_borders_can_be_dragged(ui_url, browser):
    """List | chat | views: the borders move with the mouse, stop at a minimum width, and the
    widths survive a reload (2026-11-15)."""
    page = browser.new_page(viewport={"width": 1440, "height": 800})
    page.goto(ui_url)
    page.wait_for_selector("aside.chat")
    chat = _box(page, "aside.chat")
    page.mouse.move(chat["right"], 400)
    page.mouse.down()
    page.mouse.move(chat["right"] + 120, 400, steps=5)
    page.mouse.up()
    wider = _box(page, "aside.chat")
    assert abs(wider["width"] - (chat["width"] + 120)) <= 2, (chat, wider)
    page.mouse.move(wider["right"], 400)
    page.mouse.down()
    page.mouse.move(0, 400, steps=5)  # far past the left edge
    page.mouse.up()
    assert _box(page, "aside.chat")["width"] >= 319  # the chat keeps its minimum
    page.reload()
    page.wait_for_selector("aside.chat")
    assert abs(_box(page, "aside.chat")["width"] - 320) <= 2  # remembered
    page.close()


def test_verbose_is_the_uis_own_switch(ui_url, browser):
    """`/verbose` toggles the details in the chat — handled by the UI, never sent to the
    gateway, whose session stays verbose for the plan (2026-11-15)."""
    page = browser.new_page()
    sent: list[str] = []
    page.on("request", lambda r: r.url.endswith("/api/chat") and sent.append(r.post_data or ""))
    page.goto(ui_url)
    box = page.locator("textarea")
    box.click()
    box.type("/verbose")  # on by default; the bare command only reports, never toggles
    box.press("Enter")
    page.wait_for_selector("text=Details an")
    box.type("/verbose off")
    box.press("Enter")
    page.wait_for_selector("text=Details aus.")
    box.type("/verbose on")
    box.press("Enter")
    page.wait_for_selector("text=Details an: Werkzeuge >> nth=1")
    assert sent == []  # nothing went to the gateway
    page.close()
