"""Overpass with a second server — and an honest answer when all of them are busy.

Measured 2026-11-27 (UI, "Biotonnen in Regensburg"): overpass-api.de answered three
``osm_features`` calls with "502 … server is currently at capacity", and the model
retried at once, each attempt waiting up to three minutes. Twelve minutes went into OSM
before the run moved on. osmnx knows one server (``settings.overpass_url``) and raises
on a busy one.

:func:`query` runs an osmnx call against the configured server first and, only when that
server is *busy* (429/502/503/504), against :data:`MIRRORS` in turn. A refusal of the
query itself (400, a bad tag) is not retried elsewhere — another server would refuse it
too. When every server is busy, :class:`OverpassBusy` says so, and the tool tells the model
not to try again right away.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import TypeVar

#: Public Overpass instances tried after the configured one; checked 2026-11-28.
MIRRORS = ("https://overpass-api.de/api", "https://maps.mail.ru/osm/tools/overpass/api")
#: Status codes that mean "busy", not "wrong query".
BUSY = frozenset({429, 502, 503, 504})

T = TypeVar("T")


class OverpassBusy(Exception):
    """Every Overpass server tried was busy."""

    def __init__(self, tried: list[str]):
        super().__init__(f"all Overpass servers are busy ({', '.join(tried)}). Do not call "
                         "osm_features again in this run: the servers are overloaded, the query "
                         "is not wrong. Tell the user; use other sources or what you have.")
        self.tried = tried


def is_busy(error: BaseException) -> bool:
    """Whether an osmnx error is a busy server (osmnx puts the status in the message)."""
    match = re.search(r"responded:\s*(\d{3})", str(error))
    return bool(match and int(match.group(1)) in BUSY) or "at capacity" in str(error)


def query(call: Callable[[], T]) -> T:
    """``call()`` against the configured server, then each mirror while they are busy."""
    import osmnx as ox
    from osmnx._errors import ResponseStatusCodeError

    configured = ox.settings.overpass_url
    tried: list[str] = []
    try:
        for url in dict.fromkeys((configured, *MIRRORS)):
            ox.settings.overpass_url = url
            try:
                return call()
            except ResponseStatusCodeError as exc:
                if not is_busy(exc):
                    raise
                tried.append(url)
        raise OverpassBusy(tried)
    finally:
        ox.settings.overpass_url = configured
