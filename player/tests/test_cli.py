# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Tests for the atomdance-player CLI (non-GUI paths only)."""

import shutil

import pytest

from atomdance_player import cli


def _run(argv):
    """Invoke the CLI, returning its exit code (0 on success)."""
    return cli.main(argv)


# --- argument parsing / metadata --------------------------------------------

def test_help_exits_zero(capsys):
    with pytest.raises(SystemExit) as exc:
        _run(["--help"])
    assert exc.value.code == 0
    assert "Play or export" in capsys.readouterr().out


def test_version_exits_zero(capsys):
    with pytest.raises(SystemExit) as exc:
        _run(["--version"])
    assert exc.value.code == 0
    assert "atomdance-player" in capsys.readouterr().out


def test_info(scene_file, capsys):
    assert _run([str(scene_file), "--info"]) == 0
    out = capsys.readouterr().out
    assert "Test scene" in out          # title
    assert "Timeline" in out            # timeline duration line
    assert "Format version" in out


# --- error handling ----------------------------------------------------------

def test_missing_file(tmp_path):
    with pytest.raises(SystemExit) as exc:
        _run([str(tmp_path / "nope.adm")])
    assert "no such file" in str(exc.value)


def test_corrupt_file_exits_cleanly(tmp_path):
    # A garbage buffer must fail with a clean SystemExit, not an uncaught
    # AtomDanceError traceback.
    bad = tmp_path / "bad.adm"
    bad.write_bytes(b"definitely not a document")
    with pytest.raises(SystemExit) as exc:
        _run([str(bad)])
    assert "cannot load" in str(exc.value)


def test_future_version_exits_cleanly(scene_file, tmp_path):
    # Bump the format version past what this build supports; loading must exit
    # cleanly rather than traceback.
    from atomdance import Document
    js = Document.load(str(scene_file)).to_json(pretty=True)
    cur = Document.FORMAT_VERSION
    bumped = js.replace(
        f'"format_version": {cur}', f'"format_version": {cur + 99}'
    )
    assert bumped != js
    future = tmp_path / "future.adm.json"
    future.write_text(bumped)
    with pytest.raises(SystemExit) as exc:
        _run([str(future)])
    assert "cannot load" in str(exc.value)


# --- image export ------------------------------------------------------------

def test_export_svg(scene_file, tmp_path):
    out = tmp_path / "frame.svg"
    assert _run([str(scene_file), "--export-image", str(out)]) == 0
    assert out.exists() and out.stat().st_size > 0
    assert out.read_text().lstrip().startswith("<")


def test_export_png(scene_file, tmp_path):
    out = tmp_path / "frame.png"
    try:
        rc = _run([str(scene_file), "--export-image", str(out), "--width", "320",
                   "--height", "240"])
    except RuntimeError as exc:
        # No usable GPU adapter on this runner — render-to-buffer is unavailable.
        pytest.skip(f"no render adapter: {exc}")
    assert rc == 0
    assert out.exists() and out.stat().st_size > 0


# --- video export ------------------------------------------------------------

@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not on PATH")
def test_export_video(scene_file, tmp_path):
    out = tmp_path / "out.mp4"
    try:
        rc = _run([str(scene_file), "--export-video", str(out), "--fps", "30",
                   "--width", "320", "--height", "240"])
    except SystemExit as exc:
        pytest.skip(f"video export unavailable: {exc}")
    assert rc == 0
    assert out.exists() and out.stat().st_size > 0
