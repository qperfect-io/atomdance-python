# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Roles: named atom styles shared by many atoms."""

import pytest

import atomdance as ad
from helpers import render_on_black


def _frame(scene):
    scene.set_camera_ortho(0.0, 0.0, zoom=3.0)
    return render_on_black(scene)


def test_role_restyles_its_atoms(scene):
    a = scene.add_atom(0.0, 0.0)
    plain = _frame(scene)
    ancilla = scene.add_role("ancilla", color="#ff0000", radius=0.6)
    assert scene.role_count == 1
    a.set_role(ancilla)
    red = _frame(scene)
    assert red != plain
    ancilla.set_style(color="#0000ff", radius=0.6)
    assert _frame(scene) not in (plain, red)
    a.set_role(None)
    assert _frame(scene) == plain


def test_atom_override_wins_over_role(scene):
    a = scene.add_atom(0.0, 0.0)
    a.set_style(color="#00ff00")
    role = scene.add_role("data", color="#ff0000")
    a.set_role(role)
    before = _frame(scene)
    # a sets its own colour, so restyling the role's colour changes nothing.
    role.set_style(color="#0000ff")
    assert _frame(scene) == before


def test_removed_role_falls_back(scene):
    a = scene.add_atom(0.0, 0.0)
    plain = _frame(scene)
    role = scene.add_role("ancilla", color="#ff0000")
    a.set_role(role)
    role.remove()
    assert scene.role_count == 0
    assert _frame(scene) == plain
    with pytest.raises(ad.AtomDanceError):
        a.set_role(role)


def test_role_rejects_unknown_style_keyword():
    scene = ad.Scene()
    with pytest.raises(TypeError, match="stroke_width"):
        scene.add_role("data", stroke_width=0.1)  # a trap-only field
