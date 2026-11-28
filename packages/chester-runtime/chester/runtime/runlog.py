"""RunLogCapability — an append-only trace of every tool call, written as it happens.

**No tools, no instructions.** It only observes — and must be free to leave switched on.

Why it exists. SelmaKit persists the session at the *end* of a turn, so a long turn is
opaque while it matters most, and a turn that dies (kill, crash, closed browser) leaves
nothing. Not hypothetical: the dialogue turn of 2026-09-03 ran `grass:r.watershed`,
produced a map, hit the request limit and vanished; its only account was the browser.

Why not simply persist the session more often. The session file is the *resume*
artifact — the next turn loads its message history from it — so it must always be a
well-formed message sequence; a tool call without its result is not one. It is also
written with a plain `write_bytes` (selmakit ``session.py:89``), so a crash mid-write
truncates it. Saving it continuously would trade a stale session for a corrupt one.

Two different jobs, therefore two files. The session stays a state to resume from;
this is a log to read. Appending a short line is effectively atomic, there is nothing
to overwrite, and a half-written last line costs a reader one entry — nothing else.

Every hook is ``async`` (a synchronous one fails the run at the *first tool result*:
``object dict can't be used in 'await' expression``) and a strict pass-through, and every
write is wrapped: an observer that can break the run it observes is worse than none.
"""

from __future__ import annotations

import json
import os
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic_ai import RunContext
from pydantic_ai.capabilities import AbstractCapability

#: Cap on a single field. Long enough to identify a call (a bbox, an algorithm id,
#: a parameter dict) and short enough that one tool result cannot bury the file —
#: a `vector_info` on an OSM layer runs to several thousand characters.
_MAX_FIELD = 1200

DEFAULT_LOG_DIR = ".chester/logs/runs"


def _short(value: Any) -> str:
    """A value as a single-line string, truncated with the original length kept."""
    try:
        text = (
            value if isinstance(value, str)
            else json.dumps(value, default=str, ensure_ascii=False)
        )
    except (TypeError, ValueError):
        text = repr(value)
    text = " ".join(text.split())
    if len(text) <= _MAX_FIELD:
        return text
    return f"{text[:_MAX_FIELD]}… (+{len(text) - _MAX_FIELD} chars)"


def _safe_name(session_key: Any) -> str:
    """A session key as a filename — the dashboard's keys are hashes, but `/` and
    `:` appear in the CLI ones (`testprompt:<id>`)."""
    text = str(session_key or "session")
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in text)[:80]


@dataclass
class RunLogCapability(AbstractCapability[Any]):
    """Appends one JSONL line per tool call, tool result and model reply, live."""

    log_dir: str = DEFAULT_LOG_DIR
    _started: dict[str, float] = field(default_factory=dict, repr=False)

    def get_instructions(self):
        """Nothing, by design: it observes the run, and a model told it is watched pays
        prompt tokens for it and starts writing *for* the log."""
        return None

    # ── writing ─────────────────────────────────────────────────────────

    def _write(self, session_key: Any, record: dict) -> None:
        """Append one line. Never raises — a log must not be able to fail a run."""
        try:
            directory = Path(self.log_dir)
            directory.mkdir(parents=True, exist_ok=True)
            record = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), **record}
            line = json.dumps(record, ensure_ascii=False, default=str) + "\n"
            # Open per line and let the OS append: two writers (gateway and a CLI
            # run sharing a session key) then interleave whole lines instead of
            # overwriting each other, and nothing is held open across a long tool.
            with open(directory / f"{_safe_name(session_key)}.jsonl", "a", encoding="utf-8") as fh:
                fh.write(line)
                fh.flush()
                os.fsync(fh.fileno())
        except OSError:
            pass

    # ── hooks ───────────────────────────────────────────────────────────

    async def before_run(self, ctx: RunContext[Any]) -> None:
        """Record the question; :meth:`on_run_error` records why a run failed (2026-11-28:
        a run died after 21 min and neither survived — the session is saved only on success)."""
        prompt = ctx.prompt if isinstance(ctx.prompt, str) else " ".join(
            p for p in (ctx.prompt or []) if isinstance(p, str))
        self._write(ctx.deps, {"kind": "prompt", "text": _short(prompt)})

    async def on_run_error(self, ctx: RunContext[Any], *, error: BaseException):
        """Write why the run ended, then re-raise — observing, never deciding."""
        usage = getattr(ctx, "usage", None)
        self._write(ctx.deps, {"kind": "run_error", "error": _short(f"{type(error).__name__}: "
                                                                    f"{error}"),
                               "requests": getattr(usage, "requests", None),
                               "input_tokens": getattr(usage, "input_tokens", None)})
        raise error

    async def after_model_request(self, ctx: RunContext[Any], *, request_context, response):
        """Record what the model *said*, not only what it called.

        Added 2026-09-04 after the third text-level failure of the day went
        unrecorded: a turn that had finished a map degenerated into repeating the
        link endlessly, and — because the session is only written when a turn ends —
        aborting it left no trace at all. Tool calls alone cannot show that: this run
        made 21 of them and every one succeeded.

        `repeats` is the point of the entry. It counts the most frequent non-empty
        line, so a degenerate reply is visible as a number instead of needing the
        full text: a healthy answer sits at 1-2, the loop above would have been in
        the hundreds. Ollama has no `max_tokens` here and SelmaKit's ModelConfig
        exposes none, so nothing stops such a generation on its own.
        """
        parts = [
            getattr(p, "content", "")
            for p in getattr(response, "parts", [])
            if getattr(p, "part_kind", "") == "text"
        ]
        text = "".join(x for x in parts if isinstance(x, str)).strip()
        if not text:
            return response
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        repeats = max(Counter(lines).values()) if lines else 0
        self._write(
            ctx.deps,
            {"kind": "text", "chars": len(text), "repeats": repeats, "text": _short(text)},
        )
        return response

    async def on_tool_validate_error(self, ctx: RunContext[Any], *, call, tool_def, args, error):
        """A call that fails already at argument validation.

        The blind spot that cost a whole protocol on 2026-09-05: `before_tool_execute`
        fires only **after** validation. When a run's first call was faulty — here
        `write_plan` with `"id": 1` where a string is required — the log file was never
        created, and from outside the run looked as if it had used no tool. Exactly
        wrong: it had tried.

        **Must re-raise.** The contract is the same as for `on_tool_execute_error`: a
        return value would count as validated arguments and run the faulty call.
        """
        self._write(
            ctx.deps,
            {
                "kind": "invalid",
                "tool": getattr(tool_def, "name", "?"),
                "args": _short(args),
                "error": _short(str(error)),
            },
        )
        raise error

    async def before_tool_execute(self, ctx: RunContext[Any], *, call, tool_def, args):
        """Record that a call *started* — so a hanging tool is visible as such."""
        self._started[getattr(call, "tool_call_id", "") or ""] = time.monotonic()
        self._write(ctx.deps, {"kind": "call", "tool": tool_def.name, "args": _short(args)})
        return args

    async def after_tool_execute(self, ctx: RunContext[Any], *, call, tool_def, args, result):
        self._write(
            ctx.deps,
            {
                "kind": "result",
                "tool": tool_def.name,
                "seconds": self._elapsed(call),
                "result": _short(result),
            },
        )
        return result

    async def on_tool_execute_error(self, ctx: RunContext[Any], *, call, tool_def, args, error):
        """A raising tool never reaches `after_tool_execute` — without this, the log
        would show a call that simply stops, indistinguishable from a hang.

        **Must re-raise.** The contract is "return any value to suppress the error
        and use it as the tool result": returning ``None`` here would silently
        swallow every tool failure and hand the model ``None`` instead. Logging an
        error is an observation; deciding what happens to it is not this
        capability's business.
        """
        self._write(
            ctx.deps,
            {
                "kind": "error",
                "tool": tool_def.name,
                "seconds": self._elapsed(call),
                "error": _short(f"{type(error).__name__}: {error}"),
            },
        )
        raise error

    def _elapsed(self, call) -> float | None:
        started = self._started.pop(getattr(call, "tool_call_id", "") or "", None)
        return round(time.monotonic() - started, 2) if started else None
