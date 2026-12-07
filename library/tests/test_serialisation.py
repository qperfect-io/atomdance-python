# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Tests for JSON snapshot and sequence serialisation."""

import pytest

from atomdance import AtomDanceError, Scene, Sequence, Frame, TrapKind


def test_snapshot_json_roundtrip_preserves_state():
    scene = Scene()
    scene.length_scale = 1000.0  # 1 unit = 1 mm
    trap = scene.add_trap((1.0, 2.0), kind=TrapKind.STATIC)
    atom = scene.add_atom((3.0, 4.0))

    snap = scene.snapshot()
    s = snap.to_json()
    assert isinstance(s, str)

    # Rebuild snapshot from the string and restore into a fresh scene.
    restored = Frame.from_json(s)
    scene2 = Scene()
    scene2.restore(restored)

    assert scene2.length_scale == 1000.0
    assert scene2.atom_count == 1
    assert scene2.trap_count == 1
    # Slotmap preserves keys across serde, so the ids from the original scene
    # still resolve to the same entities in the restored one.
    trap_ids = [int(t) for t in scene2.traps()]
    atom_ids = [int(a) for a in scene2.atoms()]
    assert int(trap) in trap_ids
    assert int(atom) in atom_ids


def test_snapshot_pretty_json_contains_newlines():
    scene = Scene()
    scene.add_atom((0, 0))
    snap = scene.snapshot()
    pretty = snap.to_json(pretty=True)
    assert "\n" in pretty


def test_snapshot_from_json_rejects_garbage():
    with pytest.raises((AtomDanceError, ValueError)):
        Frame.from_json("{not json at all}")


def test_sequence_json_roundtrip_compiles_to_same_timeline():
    scene = Scene()
    tw = scene.add_trap((0, 0), kind=TrapKind.DYNAMIC)
    atom = scene.add_atom((0, 0))

    seq = Sequence(max_velocity=5.0)
    seq.bind(atom, tw)
    seq.move(tw, (6.0, 0.0))
    seq.release(tw)

    s = seq.to_json()
    seq2 = Sequence.from_json(s)

    # Both sequences compile and play cleanly against the same scene.
    assert scene.append(seq)
    duration1 = scene.timeline_duration
    scene.reset_playback()

    assert scene.append(seq2)
    duration2 = scene.timeline_duration
    scene.reset_playback()

    assert abs(duration1 - duration2) < 1e-4


def test_snapshot_postcard_roundtrip_preserves_state():
    scene = Scene()
    scene.length_scale = 1000.0
    trap = scene.add_trap((1.0, 2.0), kind=TrapKind.STATIC)
    atom = scene.add_atom((3.0, 4.0))

    snap = scene.snapshot()
    data = snap.to_postcard()
    assert isinstance(data, bytes) and len(data) > 0
    # Postcard is more compact than JSON for the same scene.
    assert len(data) < len(snap.to_json())

    restored = Frame.from_postcard(data)
    scene2 = Scene()
    scene2.restore(restored)

    assert scene2.length_scale == 1000.0
    assert int(trap) in [int(t) for t in scene2.traps()]
    assert int(atom) in [int(a) for a in scene2.atoms()]


def test_sequence_postcard_roundtrip_compiles_to_same_timeline():
    scene = Scene()
    tw = scene.add_trap((0, 0), kind=TrapKind.DYNAMIC)
    atom = scene.add_atom((0, 0))

    seq = Sequence(max_velocity=5.0)
    seq.bind(atom, tw)
    seq.move(tw, (6.0, 0.0))
    seq.release(tw)

    data = seq.to_postcard()
    seq2 = Sequence.from_postcard(data)

    assert scene.append(seq)
    d1 = scene.timeline_duration
    scene.reset_playback()
    assert scene.append(seq2)
    d2 = scene.timeline_duration
    scene.reset_playback()
    assert abs(d1 - d2) < 1e-4


def test_snapshot_from_postcard_rejects_garbage():
    with pytest.raises((AtomDanceError, ValueError)):
        Frame.from_postcard(b"\x00\x01\x02not a valid postcard buffer")
