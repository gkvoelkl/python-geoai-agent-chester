"""A cancel request for a running agent turn, as a marker file under ``.chester/cancel/``.

SelmaKit's gateway has no way to stop a turn (one worker, one queue; closing the client's
stream does not stop the run — checked 2026-11-15). The UI cannot reach into the gateway
process, but both share the state directory: the UI leaves a marker named after the session,
and ``chester.runtime.cancel`` in the gateway takes it and ends the run. Pure — the UI
(``chester-ui``) imports nothing above chester-geo-tools, so the path logic lives here.
"""

from __future__ import annotations

import re
from pathlib import Path

from chester.geoconfig import STATE_DIR

CANCEL_DIR = "cancel"


def marker(session_key: str, state_dir: str = STATE_DIR) -> Path:
    """The marker file of ``session_key`` — any character outside ``[A-Za-z0-9_.-]`` is ``_``."""
    return Path(state_dir) / CANCEL_DIR / re.sub(r"[^A-Za-z0-9_.-]", "_", session_key)


def request(session_key: str, state_dir: str = STATE_DIR) -> Path:
    path = marker(session_key, state_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()
    return path


def pending(session_key: str, state_dir: str = STATE_DIR) -> bool:
    return marker(session_key, state_dir).exists()


def take(session_key: str, state_dir: str = STATE_DIR) -> bool:
    """True once for a pending request, which it removes; False when there is none."""
    try:
        marker(session_key, state_dir).unlink()
    except FileNotFoundError:
        return False
    return True
