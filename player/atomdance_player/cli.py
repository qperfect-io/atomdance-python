# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Command-line player for atomdance ``.adm`` / ``.adm.json`` scene files.

Loads a saved :class:`~atomdance.Document`, rebuilds it onto a fresh
:class:`~atomdance.Scene`, and either plays its timeline in an interactive
viewer window (the default) or renders it to an image / video without
re-running the code that produced it.
"""

import argparse
import sys
from typing import List, Optional

from atomdance import AtomDanceError, Document, Scene
from atomdance import __version__ as _lib_version

from . import __version__


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="atomdance",
        description="Play or export a saved atomdance scene (.adm / .adm.json).",
    )
    p.add_argument("file", help="path to a .adm or .adm.json scene file")
    p.add_argument(
        "--info",
        action="store_true",
        help="print the scene's metadata and timeline summary, then exit",
    )
    p.add_argument(
        "--export-image",
        metavar="PATH",
        help="render the base frame to PATH (.png or .svg) instead of playing",
    )
    p.add_argument(
        "--export-video",
        metavar="PATH",
        help="render the timeline to a video file (needs ffmpeg on PATH)",
    )
    p.add_argument(
        "--fps", type=int, default=60, help="frames per second for --export-video"
    )
    p.add_argument(
        "--width", type=int, default=1920, help="output width in pixels"
    )
    p.add_argument(
        "--height", type=int, default=1080, help="output height in pixels"
    )
    p.add_argument(
        "--version",
        action="version",
        version=f"atomdance-player {__version__} (atomdance {_lib_version})",
    )
    return p


def _die(message: str) -> "None":
    """Print an error to stderr and exit non-zero."""
    raise SystemExit(f"atomdance: {message}")


def _load_document(path: str) -> Document:
    try:
        return Document.load(path)
    except FileNotFoundError:
        _die(f"no such file: {path}")
    except OSError as exc:
        _die(f"cannot read {path}: {exc}")
    except (ValueError, AtomDanceError) as exc:
        # Bad format, or a document written by a newer format version — the FFI
        # surfaces the latter as AtomDanceError, the parse helpers as ValueError.
        _die(f"cannot load {path}: {exc}")


def _print_info(doc: Document, scene: Scene) -> None:
    fields = [
        ("Title", doc.title),
        ("Author", doc.author),
        ("Length unit", doc.length_unit),
        ("Created", doc.created_at),
        ("App version", doc.app_version),
        ("Format version", doc.format_version),
    ]
    for label, value in fields:
        if value is not None:
            print(f"{label + ':':16}{value}")
    print(
        f"{'Frame:':16}"
        f"{scene.trap_count} traps, "
        f"{scene.atom_count} atoms"
    )
    print(f"{'Timeline:':16}{scene.timeline_duration:.2f}s")


def _export_image(scene: Scene, path: str, width: int, height: int) -> None:
    if path.lower().endswith(".svg"):
        scene.save_svg(path, width, height)
    else:
        scene.save_png(path, width, height)
    print(f"wrote {path}")


def _export_video(scene: Scene, path: str, fps: int, width: int, height: int) -> None:
    if scene.timeline_duration <= 0:
        _die("this scene has no timeline to render to video")
    try:
        # The timeline is already loaded; export_video renders it as a pure
        # function of time.
        scene.export_video(path, width=width, height=height, fps=fps)
    except Exception as exc:  # FFI surfaces ffmpeg/render failures here.
        _die(f"video export failed (is ffmpeg on PATH?): {exc}")
    print(f"wrote {path}")


def _play_interactive(scene: Scene) -> None:
    viewer = scene.show()
    viewer.resume()  # play the loaded timeline from t=0
    print("Close the viewer window to exit.")
    viewer.wait()


def main(argv: Optional[List[str]] = None) -> int:
    args = _build_parser().parse_args(argv)

    doc = _load_document(args.file)
    scene = doc.to_scene()

    if args.info:
        _print_info(doc, scene)
        return 0

    if args.export_image:
        _export_image(scene, args.export_image, args.width, args.height)
        return 0

    if args.export_video:
        _export_video(scene, args.export_video, args.fps, args.width, args.height)
        return 0

    _play_interactive(scene)
    return 0


if __name__ == "__main__":
    sys.exit(main())
