"""A failing web search is an answer for the model, not the end of the run (2026-11-17).

Test-Level 1 — no network, no model: a scripted ``FunctionModel`` calls a search tool that
raises exactly what DuckDuckGo's client raised in the UI (``No results found.``). With
``WebAccessCapability`` the run goes on and the model gets ``ok: false``; a raising geo tool
still ends the run — that is a bug and must stay loud.
"""

from __future__ import annotations

import pytest
from pydantic_ai import Agent
from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import FunctionModel

from chester.runtime.webaccess import WebAccessCapability


class DDGSException(Exception):  # noqa: N818  # the name the real client raises
    pass


def _script(tool: str):
    def model(messages, info):
        returns = [p for m in messages for p in getattr(m, "parts", [])
                   if isinstance(p, ToolReturnPart)]
        if not returns:
            return ModelResponse(parts=[ToolCallPart(tool, {"query": "ALKIS 31001_1000"})])
        return ModelResponse(parts=[TextPart(f"seen: {returns[0].content}")])
    return FunctionModel(model)


def _agent(tool: str) -> Agent:
    agent = Agent(_script(tool), capabilities=[WebAccessCapability()])

    @agent.tool_plain(name=tool)
    def search(query: str) -> list:
        raise DDGSException("No results found.")

    return agent


def test_a_search_without_hits_comes_back_as_a_result():
    result = _agent("duckduckgo_search").run_sync("Welches ALKIS-Feld enthält die Nutzung?")
    assert "'ok': False" in result.output
    assert "No results found." in result.output


def test_a_raising_geo_tool_still_ends_the_run():
    with pytest.raises(DDGSException):
        _agent("osm_features").run_sync("x")


def test_the_instruction_says_to_answer_anyway():
    text = WebAccessCapability().get_instructions()
    assert "ok: false" in text and "own knowledge" in text
