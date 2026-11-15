"""The chat beside map and table: a pass-through to a running Chester gateway (Phase UI.3).

The UI never builds an agent (decided 2026-11-14) — it talks to the gateways the user already
starts (``./start.sh``, ``./start_team.sh``, ``./start_code.sh``) over SelmaKit's web chat:
``POST /webchat/stream`` with ``{user_id, text}``, answered by server-sent events (``chunk``,
``tool``, ``tool_result``, ``thinking``, ``file``, ``done``, ``error``). This module only finds
the gateways and forwards the stream, so the browser talks to one origin.

Ports come from the config, read as plain JSON: ``channels.webchat.port`` for the agent,
``team.webchat_port`` and ``code.webchat_port`` for the others — the same defaults their
gateways use. What a run produces reaches the UI through the cache and its relations, not
through this stream: after ``done`` the frontend reloads the inventory.
"""

from __future__ import annotations

import json
import socket
from collections.abc import AsyncIterator
from pathlib import Path

import httpx

from chester.geoconfig import CONFIG_NAME, STATE_DIR

AGENTS = {  # kind → (label, where the port sits in the config, default port)
    "agent": ("Chester", ("channels", "webchat", "port"), 8000),
    "team": ("Chester-Team", ("team", "webchat_port"), 8100),
    "code": ("Chester-Code", ("code", "webchat_port"), 8200),
}
HOST = "127.0.0.1"
#: How long one turn may run before the pass-through gives up (Chester runs take minutes).
TURN_TIMEOUT_S = 1800
#: Sessions this process already switched to ``/verbose on``. SelmaKit sends a tool call's
#: arguments (the plan of ``write_plan``) and tool results only in verbose mode; the UI turns
#: it on for its own session through the chat command — the public way, no session files.
_VERBOSE: set[str] = set()


async def _ensure_verbose(client: httpx.AsyncClient, url: str, user_id: str) -> None:
    if user_id in _VERBOSE:
        return
    body = {"user_id": user_id, "text": "/verbose on", "user_name": "UI"}
    async with client.stream("POST", url, json=body) as response:
        async for _chunk in response.aiter_raw():
            pass  # a command answers at once; drain it so the turn after it starts clean
    _VERBOSE.add(user_id)


def _config(state_dir: str = STATE_DIR) -> dict:
    try:
        return json.loads((Path(state_dir) / CONFIG_NAME).read_text())
    except (OSError, ValueError):
        return {}


def port(kind: str, config: dict | None = None) -> int:
    _label, path, default = AGENTS[kind]
    node: object = _config() if config is None else config
    for part in path:
        node = node.get(part) if isinstance(node, dict) else None
    return int(node) if isinstance(node, int | str) and str(node).isdigit() else default


def _listening(p: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex((HOST, p)) == 0


def agents(config: dict | None = None) -> list[dict]:
    """The three gateways, each with its port and whether something answers there."""
    cfg = _config() if config is None else config
    return [{"kind": k, "label": label, "port": port(k, cfg), "up": _listening(port(k, cfg))}
            for k, (label, _path, _default) in AGENTS.items()]


def session_key(kind: str, session: str = "ui") -> str:
    """The gateway session the UI's chat runs in — also the name of its cancel marker."""
    return f"{session}-{kind}"


def cancel(kind: str) -> str:
    """Ask the running turn of ``kind`` to stop (``chester.runtime.cancel`` in the gateway)."""
    from chester import cancelmark

    return str(cancelmark.request(session_key(kind)))


async def stream(kind: str, text: str, session: str = "ui") -> AsyncIterator[bytes]:
    """Forward one turn to the gateway of ``kind``; its events, byte for byte.

    A gateway that is not running becomes one ``error`` event instead of an exception, so the
    chat can say which start script is missing.
    """
    url = f"http://{HOST}:{port(kind)}/webchat/stream"
    body = {"user_id": session_key(kind, session), "text": text, "user_name": "UI"}
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(TURN_TIMEOUT_S, connect=3)) as client:
            await _ensure_verbose(client, url, body["user_id"])
            async with client.stream("POST", url, json=body) as response:
                async for chunk in response.aiter_raw():
                    yield chunk
    except httpx.ConnectError:
        label = AGENTS[kind][0]
        message = f"{label} is not running on port {port(kind)} — start its gateway first."
        yield f"data: {json.dumps({'type': 'error', 'message': message})}\n\n".encode()
