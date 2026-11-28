"""A spilled tool result is read back in pieces, never all at once (2026-11-28).

Test-Level 1 — no network, no model. The run of 2026-11-27 ended after two read-backs of
41,689 and 33,631 characters: the spill was one line, and a pattern match returned it
whole. A scripted model now fetches a web page as large, spills it, and searches it.
"""

from __future__ import annotations

from pydantic_ai import Agent
from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import FunctionModel
from pydantic_ai_harness.tool_output_limits import LocalFileStore, ToolOutputLimits

from chester.runtime.spill import LINE_CHARS, READ_CHARS, SpillReadCapability, pageable

# A portal page as web_fetch returns it: one dict, the text with real line breaks — the
# kind of page that was searched for "WFS" (2026-11-27).
PAGE = {"url": "https://example.org/biotonnen", "title": "Biotonnen",
        "content": "\n".join(["Menü " * 300] * 40
                             + ["[WFS](https://mapservice.example.org/wfs?TYPENAME=biotonnen)"])}


def test_no_line_of_a_spill_is_longer_than_the_limit():
    lines = pageable(PAGE).splitlines()
    assert max(map(len, lines)) <= LINE_CHARS
    assert any("TYPENAME=biotonnen" in line for line in lines)


def test_a_long_read_back_is_cut_and_says_how_to_read_on():
    import asyncio

    class Tool:
        name = "read_tool_result"

    cut = asyncio.run(SpillReadCapability().after_tool_execute(
        None, call=None, tool_def=Tool(), args={}, result="x" * 50_000))
    assert len(cut) < READ_CHARS + 300 and "offset" in cut


def _script():
    def model(messages, info):
        returns = [p for m in messages for p in getattr(m, "parts", [])
                   if isinstance(p, ToolReturnPart)]
        if not returns:
            return ModelResponse(parts=[ToolCallPart("web_fetch", {"url": PAGE["url"]})])
        if len(returns) == 1:
            handle = str(returns[0].content).split("handle '")[1].split("'")[0]
            return ModelResponse(parts=[ToolCallPart(
                "read_tool_result", {"handle": handle, "pattern": "WFS"})])
        return ModelResponse(parts=[TextPart(str(returns[1].content))])
    return FunctionModel(model)


def test_searching_a_spilled_page_returns_the_line_not_the_page(tmp_path):
    agent = Agent(_script(), capabilities=[
        ToolOutputLimits(store=LocalFileStore(base_dir=tmp_path), serializer=pageable),
        SpillReadCapability()])

    @agent.tool_plain
    def web_fetch(url: str) -> dict:
        return PAGE

    answer = agent.run_sync("Wo gibt es die Biotonnen als WFS?").output
    assert "TYPENAME=biotonnen" in answer
    assert len(answer) < 2 * LINE_CHARS  # was the whole page: ~60,000 characters
