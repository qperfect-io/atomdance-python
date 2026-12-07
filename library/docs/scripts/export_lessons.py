"""Prepare the live players for the docs: the web player and one saved scene per example.

Each example is written for a reader: it builds a scene and ends with
``scene.play(...)`` or ``scene.show()``. Here those calls append the
schedule and return a stand-in viewer instead of opening a window, and the
last scene shown is saved as ``docs/assets/atomdance/lessons/<example>.adm.json``.
Examples that never show a scene get no player.

The player itself (``embed.js`` and the WASM build of ``@qperfect/atomdance``) is
copied from ``$ATOMDANCE_WEB_PKG``, or from a sibling ``atomdance-web/pkg``
checkout when that is unset.

Usage: python docs/scripts/export_lessons.py [EXAMPLE ...]

With example names (directory names under ``examples/``), only those are
exported and the player is not copied.
"""

import os
import runpy
import shutil
import sys
import tempfile
from pathlib import Path

from atomdance import Scene

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "docs" / "assets" / "atomdance"
PLAYER_FILES = ["embed.js", "atomdance_web.js", "atomdance_web_bg.wasm"]


class _Viewer:
    """Accepts every viewer call a lesson makes and does nothing."""

    def __init__(self, scene):
        self._scene = scene

    def play(self, schedule, **_):
        self._scene.append(schedule)
        return self

    def __getattr__(self, _name):
        return lambda *a, **k: self


shown = []


def _show(self, **_):
    shown.append(self)
    return _Viewer(self)


def _play(self, sequence, **_):
    self.append(sequence)
    return _show(self)


def find_web_pkg():
    if env := os.environ.get("ATOMDANCE_WEB_PKG"):
        return Path(env)
    for d in ROOT.parents:
        if (d / "atomdance-web" / "pkg" / "embed.js").exists():
            return d / "atomdance-web" / "pkg"
    sys.exit("no web player: set ATOMDANCE_WEB_PKG to a built @qperfect/atomdance package")


def copy_player():
    pkg = find_web_pkg()
    for name in PLAYER_FILES:
        shutil.copy(pkg / name, ASSETS / name)


def export_lessons(only=()):
    out = ASSETS / "lessons"
    out.mkdir(parents=True, exist_ok=True)
    Scene.show = _show
    Scene.play = _play
    failed = []
    cwd = os.getcwd()
    # Examples that write files (PNG, SVG, video) write them here, not into the repo.
    os.chdir(tempfile.mkdtemp())
    try:
        for script in sorted((ROOT / "examples").glob("*/main.py")):
            if only and script.parent.name not in only:
                continue
            shown.clear()
            sys.argv = [str(script)]
            try:
                runpy.run_path(str(script), run_name="__main__")
            except Exception as e:  # noqa: BLE001 (report every broken example, not only the first)
                failed.append(f"{script.parent.name}: {e!r}")
                continue
            if shown:
                shown[-1].save(str(out / f"{script.parent.name}.adm.json"))
                print(f"saved {script.parent.name}")
    finally:
        os.chdir(cwd)
    if failed:
        sys.exit("examples failed:\n  " + "\n  ".join(failed))


if __name__ == "__main__":
    ASSETS.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) == 1:
        copy_player()
    export_lessons(sys.argv[1:])
