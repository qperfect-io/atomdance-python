# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Move-path previews: dashed lines along the route an entity is moving."""

import atomdance as ad
from helpers import lit


def _staple(scene):
    # A tweezer carries an atom up, across and down, with no pause between.
    tw = scene.add_tweezer(0.0, 0.0)
    atom = scene.add_atom(0.0, 0.0)
    seq = ad.Sequence()
    seq.bind(atom, tw)
    seq.move(tw, 0.0, 2.0)
    seq.move(tw, 5.0, 0.0)
    seq.move(tw, 0.0, -2.0)
    seq.unbind(atom)
    scene.append(seq)
    scene.set_camera_ortho(2.5, 1.0, zoom=20.0)
    return scene


def test_paths_draw_while_moving_and_turn_off(scene):
    _staple(scene)
    scene.seek(0.1)
    black = (0, 0, 0, 1)
    base = lit(scene.render_to_buffer(160, 120, background=black))
    # A thick solid line, so it covers whole pixels at this size.
    scene.set_path_preview(atoms=True, color="#ffffff", dash=None, width=0.3)
    assert lit(scene.render_to_buffer(160, 120, background=black)) > base
    scene.set_path_preview()
    assert lit(scene.render_to_buffer(160, 120, background=black)) == base


def test_no_path_once_the_move_is_over(scene):
    _staple(scene)
    scene.set_path_preview(atoms=True, tweezers=True)
    scene.seek(scene.timeline_duration)
    with_preview = scene.render_to_buffer(160, 120)
    scene.set_path_preview()
    assert scene.render_to_buffer(160, 120) == with_preview


def test_path_preview_survives_save_and_load(scene, tmp_path):
    _staple(scene)
    scene.set_path_preview(atoms=True, color="#ff9800", dash=None, width=0.1)
    path = tmp_path / "paths.atomdance"
    scene.save(str(path))
    loaded = ad.Scene.load(str(path))
    loaded.seek(0.1)
    scene.seek(0.1)
    assert loaded.render_to_buffer(160, 120) == scene.render_to_buffer(160, 120)
