"""Stopping a running turn from the UI (Phase UI.5): ``chester.cancelmark`` + ``CancelCapability``.

Test-Level 1, with a slow streamed function model instead of a real one. SelmaKit cannot stop
a turn (2026-11-15); the stop comes from inside the run. The points that matter: a model call
in flight is cut, the stop is an ordinary exception (a ``CancelledError`` would end the
gateway's worker), and a marker left from before a run cannot cut off the next one.
"""

from __future__ import annotations

import asyncio
import time

import pytest
from pydantic_ai import Agent
from pydantic_ai.models.function import FunctionModel

from chester import cancelmark
from chester.runtime.cancel import CancelCapability, RunCancelled

SESSION = "ui-agent"


async def _slow(messages, info):
    for i in range(100):
        await asyncio.sleep(0.05)
        yield f"w{i} "


def _run(state: str, *, cancel_after: float | None) -> float:
    """Run one streamed turn, optionally asking to cancel after ``cancel_after`` s; its time."""
    agent = Agent(FunctionModel(stream_function=_slow), deps_type=str,
                  capabilities=[CancelCapability(state)])

    async def go():
        if cancel_after is not None:
            asyncio.get_running_loop().call_later(
                cancel_after, cancelmark.request, SESSION, state)
        start = time.monotonic()
        async with agent.run_stream_events("go", deps=SESSION) as stream:
            async for _event in stream:
                pass
        return time.monotonic() - start

    return asyncio.run(go())


def test_a_model_call_in_flight_is_cut(tmp_path):
    started = time.monotonic()
    with pytest.raises(RunCancelled):  # an ordinary exception, not asyncio.CancelledError
        _run(str(tmp_path), cancel_after=0.3)
    assert time.monotonic() - started < 2.0  # the full stream takes 5 s
    assert not cancelmark.pending(SESSION, str(tmp_path))  # the marker is used up


def test_a_stale_marker_does_not_cut_off_the_next_turn(tmp_path):
    cancelmark.request(SESSION, str(tmp_path))  # pressed just as the previous turn ended
    assert _run(str(tmp_path), cancel_after=None) > 4.0  # ran to its end


def test_the_marker_name_is_safe_for_any_session_key(tmp_path):
    path = cancelmark.marker("telegram:12/../x", str(tmp_path))
    assert path.parent == tmp_path / cancelmark.CANCEL_DIR and "/" not in path.name
