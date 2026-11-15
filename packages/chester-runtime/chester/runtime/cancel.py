"""CancelCapability — ends a running turn when the UI asks (``chester.cancelmark``), Phase UI.5.

SelmaKit cannot stop a turn, and forking it is ruled out. So the stop comes from inside the
run: the UI leaves a marker named after the session, and this capability ends the run at the
next point it can — before a tool call, and **during** a model call, which on a local model
takes up to minutes and would otherwise run to its end. Measured with a streamed model
(2026-11-15): ``wrap_model_request`` is called in stream mode too, and the cancel ends the
call within the poll interval.

The stop is an ordinary :class:`RunCancelled` exception, never ``asyncio.CancelledError``:
the gateway's worker catches ``Exception`` and reports it to the chat, while a
``CancelledError`` would end the worker — and with it every later turn.

A marker left over from before the run (cancel pressed just as the last turn ended) is
cleared in ``before_run``, so it cannot cut off the next question. **No tools, no
instructions.**
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

from pydantic_ai.capabilities import AbstractCapability

from chester import cancelmark

#: How often a model call in flight looks for the marker.
POLL_S = 0.3


class RunCancelled(Exception):  # noqa: N818  # the name reads as what happened, in the chat
    """The user stopped the run from the UI."""


@dataclass
class CancelCapability(AbstractCapability[Any]):
    """Ends the session's run when its cancel marker appears."""

    state_dir: str

    def get_instructions(self):
        """Nothing — the model never sees this; only the user's cancel does."""
        return None

    def _session(self, ctx: Any) -> str | None:
        return ctx.deps if isinstance(ctx.deps, str) else None

    def _stop_if_asked(self, ctx: Any) -> None:
        session = self._session(ctx)
        if session and cancelmark.take(session, self.state_dir):
            raise RunCancelled("Run cancelled from the UI.")

    async def before_run(self, ctx):
        session = self._session(ctx)
        if session:
            cancelmark.take(session, self.state_dir)  # stale: asked before this run began

    async def before_tool_execute(self, ctx, *, call, tool_def, args):
        self._stop_if_asked(ctx)
        return args

    async def wrap_model_request(self, ctx, *, request_context, handler):
        session = self._session(ctx)
        if not session:
            return await handler(request_context)
        task = asyncio.ensure_future(handler(request_context))
        while not task.done():
            if cancelmark.pending(session, self.state_dir):
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                # Always raise once the call is cancelled — even if the marker vanished in
                # between, or the cancelled task would surface as CancelledError.
                cancelmark.take(session, self.state_dir)
                raise RunCancelled("Run cancelled from the UI.")
            await asyncio.wait({task}, timeout=POLL_S)
        return task.result()
