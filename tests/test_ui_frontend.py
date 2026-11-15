"""The checked-in frontend of chester-ui must be built from the sources beside it (Phase UI).

Test-Level 1. Decided 2026-11-14 (UI.0, way a): ``frontend/dist`` is committed so that using
Chester needs no Node. The price is a build that can go stale unnoticed — a ``.svelte`` file
changed, ``npm run build`` forgotten, and the UI silently shows the old code. The build
stamps a hash of its inputs into ``dist/source-hash.txt`` (``vite.config.ts``); this test
recomputes it in Python, **without Node**, so a fresh clone checks it too.

With ``node_modules`` present, ``svelte-check`` runs as well (types, and runes mode, which
``svelte.config.js`` enforces — models write Svelte 4 syntax otherwise).
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
from pathlib import Path

import pytest

FRONTEND = Path(__file__).resolve().parent.parent / "packages" / "chester-ui" / "frontend"
# Mirrors INPUTS in vite.config.ts — change both together.
INPUTS = ("src", "public", "index.html", "package-lock.json", "vite.config.ts", "svelte.config.js")
MAX_LINES = 400


def _files(path: Path) -> list[Path]:
    return sorted(p for p in path.rglob("*") if p.is_file()) if path.is_dir() else [path]


def source_hash(root: Path = FRONTEND) -> str:
    """The same digest as ``sourceHash`` in vite.config.ts: sorted relative paths + bytes."""
    rels = sorted(p.relative_to(root).as_posix() for i in INPUTS for p in _files(root / i))
    digest = hashlib.sha256()
    for rel in rels:
        digest.update(rel.encode() + b"\n")
        digest.update((root / rel).read_bytes())
    return digest.hexdigest()


def test_the_checked_in_build_matches_its_sources():
    stamp = FRONTEND / "dist" / "source-hash.txt"
    assert stamp.is_file(), "frontend/dist is missing — run `npm run build` in the frontend"
    assert stamp.read_text().strip() == source_hash(), (
        "frontend/dist was built from other sources — run `npm run build` in "
        "packages/chester-ui/frontend and commit dist/ with the change")


def test_the_hash_notices_a_changed_source(tmp_path):
    """The check itself: a one-byte change in a component moves the hash."""
    root = tmp_path / "fe"
    root.mkdir()
    for name in INPUTS:
        src = FRONTEND / name
        if src.is_dir():
            shutil.copytree(src, root / name)
        else:
            shutil.copy(src, root / name)
    before = source_hash(root)
    app = root / "src" / "App.svelte"
    app.write_text(app.read_text() + " ")
    assert source_hash(root) != before


def test_frontend_files_stay_under_the_line_cap():
    """The 400-line rule for new files holds for the frontend too, not for the build."""
    big = {p.relative_to(FRONTEND).as_posix(): n for p in _files(FRONTEND / "src")
           if p.suffix in {".svelte", ".ts"} and (n := len(p.read_text().splitlines())) > MAX_LINES}
    assert not big, f"frontend files over {MAX_LINES} lines: {big}"


@pytest.mark.skipif(not (FRONTEND / "node_modules").is_dir() or shutil.which("npm") is None,
                    reason="no node_modules — svelte-check needs the frontend's dev install")
def test_svelte_check_is_clean():
    proc = subprocess.run(["npm", "run", "--silent", "check"], cwd=FRONTEND, capture_output=True,
                          text=True, timeout=300)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
