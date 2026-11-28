"""Reading back a spilled tool result without flooding the context (2026-11-28).

``ToolOutputLimits`` (pydantic-ai-harness) moves a return over 10,000 characters to a file
and gives the model a preview plus ``read_tool_result``. Two library defaults defeated that
on a 64k-token local model. Measured 2026-11-27, UI, "Biotonnen in Regensburg": the run
searched open-data portals for twenty minutes and then ended in an error instead of an
answer, right after two read-backs returned 41,689 and 33,631 characters — on top of a
~30k-token system prompt.

1. **One line.** Without a serializer, a structured return is spilled as compact JSON —
   the whole value on one line, a web page's text included (its newlines are escaped
   inside the string). ``read_tool_result(pattern=…)`` returns every matching *line*, so
   any match returned the whole payload, and ``offset``/``limit`` had nothing to page.
   :func:`pageable` writes one field per line, unescapes the line breaks of long strings
   and wraps what is still long, so a line is at most :data:`LINE_CHARS`.
2. **50,000 characters.** The read-back's own cap, and its returns are exempt from the
   limits. :class:`SpillReadCapability` cuts a read-back to :data:`READ_CHARS` and says how
   to read on.

Both live here, not in SelmaKit or the library: they encode what fits *Chester's* context.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pydantic_ai.capabilities import AbstractCapability
from pydantic_ai_harness.tool_output_limits import READ_TOOL_NAME, indented_json

#: Longest line a spilled payload keeps — one pattern match returns at most this.
LINE_CHARS = 1_000
#: Most characters one read-back hands the model (~3k tokens).
READ_CHARS = 12_000


def _wrap(line: str) -> list[str]:
    if len(line) <= LINE_CHARS:
        return [line]
    # A long JSON string is usually text: its escaped line breaks are the natural cut.
    parts = line.replace("\\r\\n", "\\n").split("\\n")
    return [p[i:i + LINE_CHARS] for p in parts for i in range(0, max(len(p), 1), LINE_CHARS)]


def pageable(value: object) -> str:
    """Serializer for ``ToolOutputLimits``: indented JSON, no line over :data:`LINE_CHARS`.

    The text is for reading, not for parsing back — a wrapped string is no longer one JSON
    value, but every line can be found by ``pattern`` and paged by ``offset``/``limit``.
    """
    return "\n".join(part for line in indented_json(value).splitlines() for part in _wrap(line))


@dataclass
class SpillReadCapability(AbstractCapability[Any]):
    """Caps what ``read_tool_result`` hands back at :data:`READ_CHARS`."""

    def get_instructions(self):
        """Nothing — the cut explains itself where it happens."""
        return None

    async def after_tool_execute(self, ctx: Any, *, call, tool_def, args, result):
        if getattr(tool_def, "name", "") != READ_TOOL_NAME or not isinstance(result, str):
            return result
        if len(result) <= READ_CHARS:
            return result
        return (result[:READ_CHARS] + f"\n[… cut at {READ_CHARS:,} of {len(result):,} characters "
                "to keep the context free. Read on with a larger `offset`, a smaller `limit`, "
                "or a narrower `pattern`.]")
