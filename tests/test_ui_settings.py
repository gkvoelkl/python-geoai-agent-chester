"""The UI's settings dialog writes Chester's config — checked, backed up, never over a newer edit.

Test-Level 1, on a config in a temporary state directory (never the real one). A broken config
is a gateway that no longer starts, so the checks are the point.
"""

from __future__ import annotations

import json

import pytest

from chester.ui import settings

GOOD = {"model": {"model": "local/qwen3.6-coder"}, "use_qgis": False}


@pytest.fixture
def state(tmp_path):
    (tmp_path / settings.CONFIG_NAME).write_text(json.dumps(GOOD))
    return str(tmp_path)


def test_a_valid_edit_is_written_and_the_old_one_kept(state):
    loaded = settings.read(state)
    edited = json.dumps({**GOOD, "use_qgis": True}, indent=2)
    result = settings.write(edited, loaded["mtime"], state)
    assert json.loads(settings.read(state)["text"])["use_qgis"] is True
    assert json.loads(open(result["backup"]).read()) == GOOD  # the previous version


@pytest.mark.parametrize(("text", "why"), [
    ('{"model": {"model": "x"},', "not valid JSON"),
    ("[1, 2]", "JSON object"),
    ('{"use_qgis": true}', "model"),
    ('{"model": {"model": ""}}', "model"),
])
def test_a_config_that_would_stop_the_gateway_is_refused(state, text, why):
    before = settings.read(state)
    with pytest.raises(ValueError, match=why):
        settings.write(text, before["mtime"], state)
    assert settings.read(state)["text"] == before["text"]  # untouched


def test_an_edit_made_elsewhere_meanwhile_is_not_overwritten(state):
    loaded = settings.read(state)
    path = settings.config_path(state)
    path.write_text(json.dumps({**GOOD, "valid_level": 2}))  # e.g. /valid_level in the chat
    with pytest.raises(settings.Conflict):
        settings.write(json.dumps(GOOD), loaded["mtime"], state)
    assert json.loads(path.read_text())["valid_level"] == 2
