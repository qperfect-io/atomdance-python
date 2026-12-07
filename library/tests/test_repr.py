# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Tests for the Jupyter display hooks (`_repr_png_`, `_repr_html_`)."""

from __future__ import annotations

import warnings

import pytest

from atomdance import Scene


def test_repr_png_still():
    scene = Scene()
    scene.add_atom((0.0, 0.0))
    png = scene._repr_png_()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"


def test_repr_html_still_when_no_timeline():
    scene = Scene()
    scene.add_atom((0.0, 0.0))
    assert "<img" in scene._repr_html_()


def test_repr_html_animated_preserves_cursor():
    """The flipbook scrubs the cursor to render frames; it must restore it."""
    scene = Scene()
    a = scene.add_atom((0.0, 0.0))
    scene.move_atom_in(a, 20.0, 0.0, duration=0.5)
    scene.seek(0.2)
    html = scene._repr_html_()
    assert "base64" in html
    assert scene.cursor == pytest.approx(0.2)


def test_repr_html_caps_long_animation():
    """A long animation is capped to a bounded frame count with a warning."""
    scene = Scene()
    a = scene.add_atom((0.0, 0.0))
    scene.move_atom_in(a, 400.0, 0.0, duration=20.0)  # 600 frames at 30 fps
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        scene._repr_html_()
    assert any("capping" in str(w.message) for w in caught)
