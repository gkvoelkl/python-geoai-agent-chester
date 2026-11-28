"""The run log keeps the question and the reason a run ended (2026-11-28).

Test-Level 1 — no model. On 2026-11-27 a 21-minute run ended in an error and left neither:
the session is saved only after a successful turn, and the log held tool calls only. A
scripted model now fails the way a full context does; the log must still say what was
asked and why it ended — and the error must still reach the caller.
"""

from __future__ import annotations

import json

import pytest
from pydantic_ai import Agent
from pydantic_ai.messages import ModelResponse, TextPart
from pydantic_ai.models.function import FunctionModel

from chester.runtime.runlog import RunLogCapability
from chester.runtime.runlogview import format_record, last_run


class ContextFull(Exception):
    pass


def _records(tmp_path) -> list[dict]:
    return [json.loads(line) for line in (tmp_path / "ui-agent.jsonl").read_text().splitlines()]


def test_a_failing_run_leaves_its_question_and_its_error(tmp_path):
    def model(messages, info):
        raise ContextFull("request (70123 tokens) exceeds the available context size (65536)")

    agent = Agent(FunctionModel(model), deps_type=str,
                  capabilities=[RunLogCapability(log_dir=str(tmp_path))])
    with pytest.raises(ContextFull):
        agent.run_sync("Erstelle ein GeoPackage mit allen Biotonnen", deps="ui-agent")

    first, last = _records(tmp_path)[0], _records(tmp_path)[-1]
    assert first["kind"] == "prompt" and "Biotonnen" in first["text"]
    assert last["kind"] == "run_error" and "65536" in last["error"]
    assert "⛔" in format_record(last) and "❓" in format_record(first)


def test_the_last_run_starts_at_its_prompt(tmp_path):
    agent = Agent(FunctionModel(lambda m, i: ModelResponse(parts=[TextPart("ok")])),
                  deps_type=str, capabilities=[RunLogCapability(log_dir=str(tmp_path))])
    agent.run_sync("erste Frage", deps="ui-agent")
    agent.run_sync("zweite Frage", deps="ui-agent")
    run = last_run(_records(tmp_path))
    assert run[0]["text"] == "zweite Frage"
    assert not any(r.get("text") == "erste Frage" for r in run)
