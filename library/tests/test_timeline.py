# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Direct Timeline construction: the hand-built schedule entry point."""

import pytest

import atomdance as ad
from atomdance.color import Color


def test_move_plays_and_is_physical(scene):
    a = scene.add_atom(0.0, 0.0)
    tl = ad.Timeline()
    tl.move(a, (10.0, 0.0), start=0.0, duration=1.0)
    assert tl.total_duration == pytest.approx(1.0, abs=1e-3)

    scene.append(tl)
    scene.advance(0.5)  # midpoint of a symmetric constant-jerk move
    assert a.position[0] == pytest.approx(5.0, abs=0.05)
    scene.advance(1.0)
    assert a.position[0] == pytest.approx(10.0, abs=0.01)


def test_move_is_relative_to_current_position(scene):
    a = scene.add_atom(3.0, 0.0)
    tl = ad.Timeline()
    tl.move(a, (0.0, 4.0), start=0.0, duration=1.0)  # +4 in y from (3,0)
    scene.append(tl)
    scene.advance(1.0)
    assert a.position == pytest.approx((3.0, 4.0, 0.0), abs=0.01)


def test_independent_channels_do_not_conflict(scene):
    a = scene.add_atom(0.0, 0.0)
    tl = ad.Timeline()
    # Motion and Color overlap in time but live on different channels.
    tl.move(a, (5.0, 0.0), start=0.0, duration=2.0)
    tl.animate_color(a, Color.RED, Color.GREEN, start=0.0, duration=2.0)
    # move + color both overlap [0, 2)
    assert tl.ops_count(a, 0.0, 2.0) == 2


def test_touching_segments_at_one_second_are_accepted(scene):
    # Exact integer-nanosecond times written as µs, start and duration
    # converted separately: a 32-bit time saw these overlap by 62.5 ns.
    a = scene.add_atom(0.0, 0.0)
    a_start, a_dur = 999_000_040, 100_034
    tl = ad.Timeline()
    tl.move(a, (1.0, 0.0), start=a_start / 1000, duration=a_dur / 1000)
    tl.move(a, (1.0, 0.0), start=(a_start + a_dur) / 1000, duration=50.0)


def test_overlap_on_same_channel_is_rejected(scene):
    a = scene.add_atom(0.0, 0.0)
    tl = ad.Timeline()
    tl.move(a, (5.0, 0.0), start=0.0, duration=2.0)
    with pytest.raises(ValueError):
        tl.move(a, (6.0, 0.0), start=1.0, duration=2.0)
    # A disjoint, touching segment is allowed.
    tl.move(a, (6.0, 0.0), start=2.0, duration=1.0)
    assert tl.track_duration(a) == pytest.approx(3.0, abs=1e-3)


def test_gap_holds_value(scene):
    a = scene.add_atom(0.0, 0.0)
    tl = ad.Timeline()
    tl.move(a, (4.0, 0.0), start=0.0, duration=1.0)
    # gap from 1.0 to 2.0 (a wait), then resume with another +4 → ends at 8
    tl.move(a, (4.0, 0.0), start=2.0, duration=1.0)
    scene.append(tl)
    scene.advance(1.5)  # inside the gap: holds the first move's end
    assert a.position[0] == pytest.approx(4.0, abs=0.01)
    scene.advance(2.0)
    assert a.position[0] == pytest.approx(8.0, abs=0.01)


def test_intensity_and_visibility_channels(scene):
    t = scene.add_trap(0.0, 0.0)
    tl = ad.Timeline()
    tl.animate_intensity(t, 0.2, 1.0, start=0.0, duration=0.5)
    tl.set_visibility(t, False, at=1.0)
    assert tl.track_duration(t) == pytest.approx(1.0, abs=1e-3)
    scene.append(tl)
    scene.advance(1.1)
    assert t.visible is False


def test_camera_track_plays(scene):
    scene.add_atom(0.0, 0.0)
    scene.set_camera_ortho(0.0, 0.0, zoom=10.0)
    tl = ad.Timeline()
    tl.zoom_camera(10.0, 5.0, start=0.0, duration=1.0)
    assert tl.total_duration == pytest.approx(1.0, abs=1e-3)
    scene.append(tl)
    scene.advance(1.0)  # plays without error; camera channel is on the Camera track


def test_play_timeline_chains_after_play(scene):
    a = scene.add_atom(0.0, 0.0)
    seq = ad.Sequence()
    seq.move(a, 5.0, 0.0, profile=ad.Linear(v_max=10.0, duration=1.0))
    scene.append(seq)
    tl = ad.Timeline()
    tl.move(a, (5.0, 0.0), start=0.0, duration=1.0)
    scene.append(tl)
    # appended after the sequence: total session is 2.0s
    assert scene.timeline_duration == pytest.approx(2.0, abs=1e-2)


def test_spawn_despawn_in_direct_timeline(scene):
    """A hand-built timeline can spawn and despawn entities by absolute time."""
    tl = ad.Timeline()
    a = tl.spawn_atom((1.0, 0.0), time=1.0)
    tl.despawn(a, at=2.0)

    scene.append(tl)
    scene.seek(0.5)
    assert len(list(scene.atoms())) == 0
    scene.seek(1.5)
    assert len(list(scene.atoms())) == 1
    scene.seek(2.0)
    assert len(list(scene.atoms())) == 0


def test_timeline_despawn_hides_scene_owned(scene):
    a = scene.add_atom(0.0, 0.0)
    t = scene.add_trap(1.0, 0.0)
    tl = ad.Timeline()
    tl.despawn(a, at=1.0, fade=0.5).despawn(t, at=1.0)
    scene.append(tl)
    scene.seek(1.25)
    assert a.visible  # mid-fade
    assert not t.visible
    scene.seek(2.0)
    assert not a.visible
    scene.seek(0.5)
    assert a.visible and t.visible


def test_timeline_spawn_takes_full_style(scene):
    import json
    role = scene.add_role("data", color="#f93")
    tl = ad.Timeline()
    tl.spawn_atom((1.0, 0.0), label="q0", glow=0.4, role=role, time=0.0)
    tl.spawn_shape_text(0.0, 1.0, text="note", time=0.0)
    tl.spawn_shape_polygon([(0, 0), (1, 0), (0, 1)], time=0.0)
    tl.spawn_shape_line([(0, 0), (1, 1)], time=0.0)
    tl.spawn_shape_arrow((0, 0), (1, 0), time=0.0)
    scene.append(tl)
    scene.seek(0.0)
    frame = json.loads(scene.snapshot().to_json())
    text = json.dumps(frame)
    assert '"q0"' in text and '"note"' in text
    assert scene.atom_count == 1
    assert sum(1 for e in frame["shapes"] if e["value"]) == 4


def test_instruction_stepping(scene):
    a = scene.add_atom(0.0, 0.0)
    assert scene.next_instruction() is None
    assert scene.instruction_starts == []
    seq = ad.Sequence()
    seq.move(a, 1.0, 0.0, profile=ad.Linear(v_max=10.0, duration=1.0))
    seq.move(a, 1.0, 0.0, profile=ad.Linear(v_max=10.0, duration=1.0))
    scene.append(seq)
    assert scene.instruction_starts == pytest.approx([0.0, 1.0])
    stops = []
    while (t := scene.next_instruction()) is not None:
        scene.seek(t)
        stops.append(t)
    assert stops == pytest.approx([1.0, 2.0])  # the last stop is the end
    assert scene.prev_instruction() == pytest.approx(1.0)
    assert scene.prev_instruction(0.0) is None


def test_stop_bakes_frame_at_cursor(scene):
    tw = scene.add_tweezer(0.0, 0.0)
    seq = ad.Sequence()
    seq.move(tw, 4.0, 0.0, profile=ad.Linear(v_max=4.0, duration=1.0))
    scene.append(seq)
    scene.seek(0.5)
    x_mid = tw.position[0]
    assert scene.stop() is scene
    assert not scene.has_timeline
    assert tw.position[0] == pytest.approx(x_mid)


def test_null_handle_is_not_reported_as_an_overlap(scene):
    a = scene.add_atom(0.0, 0.0)
    tl = ad.Timeline()
    h, tl._h = tl._h, None
    try:
        with pytest.raises(ad.AtomDanceError):
            tl.move(a, (1.0, 0.0), start=0.0, duration=1.0)
    finally:
        tl._h = h
