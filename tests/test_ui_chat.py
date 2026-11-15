"""The UI's chat is a pass-through to a running gateway — ports, forwarding, a missing gateway.

Test-Level 1 — no model, no gateway: the gateway is a mock transport. Decided 2026-11-14: the
UI never builds an agent; it forwards SelmaKit's web-chat stream (``POST /webchat/stream``).
"""

from __future__ import annotations

import asyncio
import json
import socket

import httpx

from chester.ui import chat


def _collect(agen) -> bytes:
    async def run():
        return b"".join([part async for part in agen])
    return asyncio.run(run())


def test_ports_come_from_the_config_with_the_gateways_defaults():
    config = {"channels": {"webchat": {"port": 8010}}, "code": {"webchat_port": 8210}}
    assert chat.port("agent", config) == 8010
    assert chat.port("code", config) == 8210
    assert chat.port("team", config) == 8100  # not configured → the team gateway's default


def test_a_gateway_that_is_not_running_becomes_one_error_event(monkeypatch):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        free = s.getsockname()[1]  # closed again when the block ends — nothing listens there
    monkeypatch.setattr(chat, "port", lambda kind, config=None: free)
    body = _collect(chat.stream("code", "hallo")).decode()
    event = json.loads(body.removeprefix("data: ").strip())
    assert event["type"] == "error" and "Chester-Code" in event["message"]


def test_the_stream_is_forwarded_unchanged_with_its_session(monkeypatch):
    sse = b'data: {"type": "chunk", "text": "Hallo"}\n\ndata: {"type": "done"}\n\n'
    seen: dict = {}

    def gateway(request: httpx.Request) -> httpx.Response:
        seen["url"], seen["body"] = str(request.url), json.loads(request.content)
        return httpx.Response(200, stream=httpx.ByteStream(sse),
                              headers={"content-type": "text/event-stream"})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(chat.httpx, "AsyncClient",
                        lambda **kw: real_client(transport=httpx.MockTransport(gateway), **kw))
    monkeypatch.setattr(chat, "port", lambda kind, config=None: 8200)
    assert _collect(chat.stream("code", "Puffer um Schulen")) == sse
    assert seen["url"] == "http://127.0.0.1:8200/webchat/stream"
    assert seen["body"]["user_id"] == "ui-code" and seen["body"]["text"] == "Puffer um Schulen"


def test_the_ui_session_is_switched_to_verbose_once(monkeypatch):
    """Only verbose streams carry `write_plan`'s plan and the tool results (✓/✗) — the UI
    turns it on for its own session with the chat command, once, and hides the reply."""
    texts: list[str] = []

    def gateway(request: httpx.Request) -> httpx.Response:
        texts.append(json.loads(request.content)["text"])
        reply = b'data: {"type": "chunk", "text": "Verbose on"}\n\n' if texts[-1] == "/verbose on" \
            else b'data: {"type": "chunk", "text": "ok"}\n\n'
        return httpx.Response(200, stream=httpx.ByteStream(reply))

    real_client = httpx.AsyncClient
    monkeypatch.setattr(chat.httpx, "AsyncClient",
                        lambda **kw: real_client(transport=httpx.MockTransport(gateway), **kw))
    monkeypatch.setattr(chat, "port", lambda kind, config=None: 8000)
    monkeypatch.setattr(chat, "_VERBOSE", set())
    first = _collect(chat.stream("agent", "eins", session="t"))
    _collect(chat.stream("agent", "zwei", session="t"))
    assert texts == ["/verbose on", "eins", "zwei"]
    assert b"Verbose on" not in first  # the command's reply is drained, not shown
