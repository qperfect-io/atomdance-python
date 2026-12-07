# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Phase 3 wrapper features: trajectory playback, time scale / unit, semantic
markers, and the timeline-event drain."""


import pytest

import atomdance as ad


class _FakeArray:
    """Minimal duck-typed stand-in for a numpy array (ndim/shape/tolist), so the
    fast path can be tested without a hard numpy dependency."""
    def __init__(self, data, ndim, shape):
        self._data, self.ndim, self.shape = data, ndim, shape

    def tolist(self):
        return self._data


def test_add_track_numpy_fast_path():
    """An (N, 3) / (N, 2) positions array and a 1-D times array take the
    vectorised `tolist` path (2-column input is padded to z=0)."""
    s = ad.Scene()
    a = s.add_atom((0.0, 0.0))
    traj = ad.Trajectory()
    traj.add_atom_track(
        a,
        _FakeArray([0.0, 1.0], 1, (2,)),
        _FakeArray([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]], 2, (2, 3)),
    )
    traj.add_trap_track(
        s.add_trap((0.0, 0.0)),
        _FakeArray([0.0, 1.0], 1, (2,)),
        _FakeArray([[2.0, 3.0], [4.0, 5.0]], 2, (2, 2)),  # 2-col → padded
    )
    assert traj.tracks[0]["times"] == [0.0, 1.0]
    assert traj.tracks[0]["positions"] == [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]]
    assert traj.tracks[1]["positions"] == [[2.0, 3.0, 0.0], [4.0, 5.0, 0.0]]


def test_trajectory_interpolates_between_samples():
    s = ad.Scene()
    a = s.add_atom(0.0, 0.0)
    traj = ad.Trajectory()
    traj.add_atom_track(a, [0.0, 2.0, 4.0], [(0, 0), (4, 0), (4, 4)])
    s.play_trajectory(traj)

    s.advance(1.0)  # halfway along the first segment
    assert a.position == pytest.approx((2.0, 0.0, 0.0), abs=1e-4)
    s.advance(2.0)  # halfway along the second segment
    assert a.position == pytest.approx((4.0, 2.0, 0.0), abs=1e-4)
    s.advance(5.0)  # past the end — snaps to the last sample
    assert a.position == pytest.approx((4.0, 4.0, 0.0), abs=1e-4)


def test_trajectory_json_roundtrip_plays():
    s = ad.Scene()
    a = s.add_atom(0.0, 0.0)
    traj = ad.Trajectory()
    traj.set_units(length="µm", time="µs", time_us=1.0)
    traj.add_atom_track(a, [0.0, 1.0], [(0, 0), (10, 0)])
    restored = ad.Trajectory.from_json(traj.to_json())
    assert restored.units["time"] == "µs"
    s.play_trajectory(restored)
    s.advance(0.5)
    assert a.position == pytest.approx((5.0, 0.0, 0.0), abs=1e-4)


def test_play_trajectory_adopts_time_unit():
    s = ad.Scene()
    a = s.add_atom(0.0, 0.0)
    traj = ad.Trajectory().set_units(time="µs", time_us=2.0)
    traj.add_atom_track(a, [0.0, 1.0], [(0, 0), (1, 0)])
    s.play_trajectory(traj)
    label, us = s.time_unit
    assert label == "µs"
    assert us == pytest.approx(2.0)


def test_time_scale_roundtrips_and_stretches():
    s = ad.Scene()
    a = s.add_atom(0.0, 0.0)
    s.time_scale = 0.5
    assert s.time_scale == pytest.approx(0.5)
    traj = ad.Trajectory()
    traj.add_atom_track(a, [0.0, 2.0], [(0, 0), (2, 0)])
    s.play_trajectory(traj)
    s.advance(2.0)  # 2 wall-seconds * 0.5 = 1.0 scene-time
    assert a.position == pytest.approx((1.0, 0.0, 0.0), abs=1e-4)


def test_events_drain_once_and_carry_metadata():
    s = ad.Scene()
    a = s.add_atom(0.0, 0.0)
    traj = ad.Trajectory()
    traj.add_atom_track(a, [0.0, 4.0], [(0, 0), (4, 0)])
    traj.add_measurement(1.0, "readout", target=a)
    s.play_trajectory(traj)

    s.advance(0.5)
    assert s.drain_events() == []
    s.advance(1.0)  # crosses t=1.0
    fired = s.drain_events()
    assert len(fired) == 1
    assert fired[0].label == "readout"
    assert fired[0].category == ad.EventCategory.MEASUREMENT
    assert fired[0].target == int(a)
    assert fired[0].target_kind == "atom"
    s.advance(1.0)  # no re-fire
    assert s.drain_events() == []


def test_event_category_survives_json_roundtrip():
    """Pin the event wire formats end to end: a trajectory serialised to JSON,
    reloaded, and played still drains events with the right category and label.
    (The JSON path encodes the category as a string; the drain path as a u32 —
    this guards them staying in lockstep.)"""
    s = ad.Scene()
    a = s.add_atom(0.0, 0.0)
    traj = ad.Trajectory()
    traj.add_atom_track(a, [0.0, 4.0], [(0, 0), (4, 0)])
    traj.add_measurement(1.0, "readout", target=a)
    traj.add_event(2.0, "arrived")  # default category MARKER

    restored = ad.Trajectory.from_json(traj.to_json())
    s.play_trajectory(restored)

    s.advance(1.5)  # cross t=1.0
    fired = s.drain_events()
    assert [(e.label, e.category) for e in fired] == [
        ("readout", ad.EventCategory.MEASUREMENT)
    ]
    assert fired[0].target == int(a)

    s.advance(1.0)  # cross t=2.0
    fired = s.drain_events()
    assert [(e.label, e.category) for e in fired] == [
        ("arrived", ad.EventCategory.MARKER)
    ]


def test_unsupported_schema_raises():
    s = ad.Scene()
    traj = ad.Trajectory()
    traj.schema_version = 999
    with pytest.raises(ad.AtomDanceError):
        s.play_trajectory(traj)


def test_sequence_marker_fires_through_drain():
    s = ad.Scene()
    tw = s.add_tweezer(0.0, 0.0)
    a = s.add_atom(0.0, 0.0)
    seq = ad.Sequence()
    seq.bind(a, tw)
    seq.move(tw, (5.0, 0.0), profile=ad.ConstantJerk(velocity=5.0))
    seq.mark("arrived", category=ad.EventCategory.MEASUREMENT)
    seq.release(tw)
    s.append(seq)

    # Advance well past the move; the marker sits at the end of it.
    fired = []
    for _ in range(200):
        s.advance(0.05)
        fired.extend(s.drain_events())
    labels = [e.label for e in fired]
    assert labels.count("arrived") == 1
