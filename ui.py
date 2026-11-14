"""Chester UI — the cache, its prompts and maps in the browser (Phase UI).

    uv run ui.py                 # http://127.0.0.1:8800
    uv run ui.py --port 8801 --open

Reads Chester's workspace (``.chester/workspace``) and needs no running agent for that; the
chat beside the map (UI.3) will talk to a running gateway over HTTP.
"""

from __future__ import annotations

import argparse
import webbrowser

import uvicorn

from chester.ui.server import create_app
from chester.workspace import DEFAULT_WORKSPACE


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8800)
    parser.add_argument("--workspace", default=DEFAULT_WORKSPACE)
    parser.add_argument("--open", action="store_true", help="open the browser")
    args = parser.parse_args(argv)
    if args.open:
        webbrowser.open(f"http://{args.host}:{args.port}")
    uvicorn.run(create_app(args.workspace), host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
