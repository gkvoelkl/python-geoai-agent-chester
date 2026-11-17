"""WebAccessCapability — the line Chester draws around SelmaKit's web tools, and their failures.

The **tools** (`duckduckgo_search`, `web_fetch`) come from SelmaKit's default capabilities;
wiring them a second time breaks every run on a name conflict (see ``wiring.py``). What
SelmaKit cannot know stays here: the instruction that web text is a hint, never a
measurement — and since 2026-11-17 what happens when the web does not answer.

Measured 2026-11-17, UI, prompt "which ALKIS field holds the building use? e.g.
31001_1000": the model searched twice, DuckDuckGo found nothing and its client **raised**
(`DDGSException: No results found.`). A raising tool ends the whole run, so the user got
that exception text instead of an answer — although the model knew the answer, and even
"I cannot reach ALKIS data" would have been one. Twice in a row, same ending.

So a failing web tool returns its failure as a **result**: ``ok: false``, the reason, and
what to do instead. Only the web tools: their failures are the outside world's (no hits,
rate limits, a dead host), not defects. A raising geo tool is a bug and must stay loud.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pydantic_ai.capabilities import AbstractCapability

#: The tools whose exceptions are answers about the web, not about Chester.
WEB_TOOLS = frozenset({"duckduckgo_search", "web_fetch"})

INSTRUCTIONS = """\
## Reading the web

`duckduckgo_search(query)` and `web_fetch(url)` are available and **read-only** —
they retrieve, they never submit anything.

Reach for them when the answer is documentation or provenance, not geometry:
- the parameters of a library or an algorithm you are unsure of — but when a tool
  can tell you its own schema, ask the tool first: it knows the installed version,
  a web page knows some version,
- the licence, the update cycle or the service endpoint of a data source,
- a term or a code you need to resolve before you can query for it.

Do **not** use them to obtain geodata or numbers that Chester has a tool for. A
figure copied from a web page has no CRS, no provenance sidecar and no way to be
validated; `fetch_boundaries`, `stats_table` and `osm_features` bring theirs with
them. Web text is a hint about where to look, never the measurement itself.

A search with no hits or an unreachable page comes back as `ok: false`. That ends the
search, not the answer: say what you could not reach, then answer from what you know
— marked as your own knowledge, not as a looked-up fact.
"""


@dataclass
class WebAccessCapability(AbstractCapability[Any]):
    """The web instruction, and web-tool failures turned into results."""

    def get_instructions(self) -> str:
        return INSTRUCTIONS

    async def on_tool_execute_error(self, ctx: Any, *, call, tool_def, args, error):
        if getattr(tool_def, "name", "") not in WEB_TOOLS:
            raise error
        return {
            "ok": False,
            "error": f"{type(error).__name__}: {error}",
            "hint": "The web gave nothing here. Do not retry the same query more than once; "
                    "say what could not be found and answer from your own knowledge, marked "
                    "as such.",
        }
