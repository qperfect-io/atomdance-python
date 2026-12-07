# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""HUD: clock, progress bar and minimap drawn in screen space."""

import pytest

import atomdance as ad
from helpers import lit


def _timed_scene(scene):
    a = scene.add_atom(0.0, 0.0)
    seq = ad.Sequence()
    seq.move(a, 4.0, 0.0, profile=ad.Linear(v_max=10.0))
    scene.append(seq)
    return scene


def test_each_hud_part_draws_and_can_be_removed(scene):
    _timed_scene(scene)
    scene.seek(0.2)
    black = (0, 0, 0, 1)
    base = lit(scene.render_to_buffer(160, 120, background=black))
    for show in (scene.set_hud_clock, scene.set_hud_progress, scene.set_hud_minimap):
        show()
        on = lit(scene.render_to_buffer(160, 120, background=black))
        assert on > base, f"{show.__name__} drew nothing"
        show(False)
        assert lit(scene.render_to_buffer(160, 120, background=black)) == base


def test_progress_bar_grows_with_cursor(scene):
    _timed_scene(scene)
    scene.set_hud_progress(color="#ff0000", thickness=6.0)

    def red_pixels():
        buf = scene.render_to_buffer(200, 100, background=(0, 0, 0, 1))
        return sum(1 for i in range(0, len(buf), 4) if buf[i] > 200 and buf[i + 1] < 50)

    scene.seek(0.1)
    early = red_pixels()
    scene.seek(0.35)
    assert red_pixels() > early


def test_hud_survives_save_and_load(scene, tmp_path):
    _timed_scene(scene)
    scene.set_hud_clock(corner=ad.HudCorner.BOTTOM_RIGHT)
    path = tmp_path / "hud.atomdance"
    scene.save(str(path))
    loaded = ad.Scene.load(str(path))
    loaded.seek(0.2)
    scene.seek(0.2)
    assert loaded.render_to_buffer(160, 120) == scene.render_to_buffer(160, 120)


def test_minimap_region_changes_the_map(scene):
    scene.add_atom(0.0, 0.0)
    scene.set_hud_minimap()
    auto = scene.render_to_buffer(160, 120, background=(0, 0, 0, 1))
    scene.set_hud_minimap(region=((-20, -5), (20, 5)))
    assert scene.render_to_buffer(160, 120, background=(0, 0, 0, 1)) != auto


def test_exports_default_to_the_scene_background(scene):
    scene.apply_theme("light")
    buf = scene.render_to_buffer(8, 8)
    assert all(c > 200 for c in buf[:3])


def _gantt():
    gantt = ad.Gantt()
    gantt.add_lane("AOD 0").add_op(0.0, 2.0, "move", description="row 2 to the gate zone")
    gantt.add_lane("Rydberg").add_op(2.5, 3.0, "CZ", fill="#b07cff", stroke="white")
    return gantt


def test_gantt_round_trips_through_the_scene(scene):
    assert scene.gantt.lanes == []
    scene.set_gantt(_gantt())
    back = scene.gantt
    assert [lane.name for lane in back.lanes] == ["AOD 0", "Rydberg"]
    cz = back.lanes[1].ops[0]
    assert (cz.start, cz.end, cz.title) == (2.5, 3.0, "CZ")
    assert tuple(cz.fill) == pytest.approx(tuple(ad.Color("#b07cff"))) and cz.text is None
    assert back.lanes[0].ops[0].description == "row 2 to the gate zone"
    scene.set_gantt(None)
    assert scene.gantt.lanes == []


def test_gantt_rejects_backwards_ops(scene):
    gantt = ad.Gantt()
    gantt.add_lane("x").add_op(2.0, 1.0, "bad")
    with pytest.raises(ad.AtomDanceError):
        scene.set_gantt(gantt)


def test_gantt_strip_draws_once_a_chart_is_set(scene):
    _timed_scene(scene)
    black = (0, 0, 0, 1)
    base = lit(scene.render_to_buffer(200, 150, background=black))
    scene.set_hud_gantt(height=60)
    assert lit(scene.render_to_buffer(200, 150, background=black)) == base, "no chart, no strip"
    scene.set_gantt(_gantt())
    assert lit(scene.render_to_buffer(200, 150, background=black)) > base
    scene.set_hud_gantt(False)
    assert lit(scene.render_to_buffer(200, 150, background=black)) == base
