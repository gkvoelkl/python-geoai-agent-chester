"""RelationLogCapability — after each run, which data the prompt used and produced (Phase UI.1).

Feeds ``chester.relations``: the prompt, one edge per dataset (connector data = input, computed
data = output), one record per map. **No tools, no instructions**, in every agent through
``base_capabilities``.

The calls are collected **as they execute** (``after_tool_execute``), not read back at the
end: in ``after_run`` the context's message list is empty (measured 2026-11-14). The hook also
fires for each call *inside* a ``run_code`` program, so the coder needs no unpacking — and
``run_code``'s own return is skipped, or its nested results would count twice. The team's
ressort returns carry their written paths nested, which ``produced_paths`` finds. The kind of
agent is read off the calls instead of being wired in.

A failed run is recorded too (``on_run_error``): it may have fetched and written files
before it died, and those are in the cache whether or not an answer came.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from pydantic_ai.capabilities import AbstractCapability

from chester import relations

log = logging.getLogger(__name__)
_RESSORT_PREFIX = "ressort_"


def agent_kind(calls: list[relations.Call]) -> str:
    names = {c.tool for c in calls}
    if "run_code" in names:
        return "code"
    return "team" if any(n.startswith(_RESSORT_PREFIX) for n in names) else "agent"


def _prompt_text(prompt: Any) -> str:
    if isinstance(prompt, str):
        return prompt
    if isinstance(prompt, list | tuple):
        return " ".join(p for p in prompt if isinstance(p, str))
    return ""


@dataclass
class RelationLogCapability(AbstractCapability[Any]):
    """Records the run's prompt and its data in ``<workspace>/geocache/relations.jsonl``."""

    workspace: str
    _calls: dict[str, list[relations.Call]] = field(default_factory=dict, repr=False)
    _programs: dict[str, list[str]] = field(default_factory=dict, repr=False)

    def get_instructions(self):
        """Nothing — the model never sees this; it only watches the run."""
        return None

    async def after_tool_execute(self, ctx, *, call, tool_def, args, result):
        content = result if call.tool_name != "run_code" else None  # nested calls came first
        if call.tool_name == "run_code" and isinstance(args, dict) and args.get("code"):
            # Only programs that ran get here; a refused one ends in on_tool_execute_error.
            self._programs.setdefault(str(ctx.run_id or ""), []).append(str(args["code"]))
        self._calls.setdefault(str(ctx.run_id or ""), []).append(
            relations.Call(call.tool_name, dict(args) if isinstance(args, dict) else {}, content))
        return result

    def _record(self, ctx: Any, answer: str) -> None:
        calls = self._calls.pop(str(ctx.run_id or ""), [])
        programs = self._programs.pop(str(ctx.run_id or ""), [])
        try:
            records = relations.records_for_run(
                calls, prompt_id=str(ctx.run_id or ""), text=_prompt_text(ctx.prompt),
                agent=agent_kind(calls), model=getattr(ctx.model, "model_name", "") or "",
                workspace=self.workspace, answer=answer, programs=programs)
            relations.append(self.workspace, records)
        except Exception:  # noqa: BLE001 - bookkeeping must never cost the user the run
            log.exception("relation log failed")

    async def after_run(self, ctx, *, result):
        output = getattr(result, "output", "")
        self._record(ctx, output if isinstance(output, str) else str(output))
        return result

    async def on_run_error(self, ctx, *, error):
        self._record(ctx, f"(the run stopped before an answer: {type(error).__name__}: {error})")
        raise error
