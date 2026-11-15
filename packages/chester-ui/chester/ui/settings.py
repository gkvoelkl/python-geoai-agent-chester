"""Edit Chester's config (``.chester/chester.json``) from the UI — what the dashboard's dialog did.

Since ``./start.sh`` starts this UI instead of SelmaKit's dashboard (2026-11-15), its settings
dialog had to come along. Kept deliberately plain: the file as text, checked before it is
written, because a broken config is a gateway that no longer starts.

- **Checked**: a JSON object with a ``model.model`` string — the one field without which no
  agent is built. Anything deeper is SelmaKit's to validate when the gateway reads it.
- **Backed up**: the previous version goes to ``chester.json.bak-ui`` first.
- **Atomic**: written to a temporary file and moved over, so an interrupted write cannot
  leave half a config.
- **No lost edits**: the save carries the modification time it was loaded with; if the file
  changed since (``/valid_level``, the dashboard, an editor), the save is refused.

The config takes effect when a gateway starts — the UI says so; it restarts nothing.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from chester.geoconfig import CONFIG_NAME, STATE_DIR

BACKUP_SUFFIX = ".bak-ui"


class Conflict(RuntimeError):
    """The file changed since it was loaded."""


def config_path(state_dir: str = STATE_DIR) -> Path:
    return Path(state_dir) / CONFIG_NAME


def read(state_dir: str = STATE_DIR) -> dict:
    path = config_path(state_dir)
    return {"path": str(path), "text": path.read_text(encoding="utf-8"),
            "mtime": path.stat().st_mtime_ns}


def check(text: str) -> dict:
    """The parsed config, or ``ValueError`` saying what is wrong with it."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        where = f"line {exc.lineno}, column {exc.colno}"
        raise ValueError(f"not valid JSON — {where}: {exc.msg}") from exc
    if not isinstance(data, dict):
        raise ValueError("the config must be a JSON object")
    model = data.get("model")
    if not isinstance(model, dict) or not isinstance(model.get("model"), str) or not model["model"]:
        raise ValueError('"model": {"model": "provider/name"} is missing — no agent could be built')
    return data


def write(text: str, mtime: int, state_dir: str = STATE_DIR) -> dict:
    """Check, back up, write atomically; refuse when the file changed since ``mtime``."""
    check(text)
    path = config_path(state_dir)
    if path.stat().st_mtime_ns != mtime:
        raise Conflict("the config changed since it was loaded — reload and apply the edit again")
    backup = path.with_name(path.name + BACKUP_SUFFIX)
    backup.write_bytes(path.read_bytes())
    tmp = path.with_name(path.name + ".tmp-ui")
    tmp.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")
    os.replace(tmp, path)
    return {**read(state_dir), "backup": str(backup)}
