"""Tests for groups — ensembles of entities that move together."""

import pytest
from atomdance import AtomDanceError, Group


def test_create_group_and_count(scene):
    a = scene.add_atom(0.0, 0.0)
    b = scene.add_atom(2.0, 0.0)
    g = scene.create_group([a, b])
    assert isinstance(g, Group)
    assert scene.group_count() == 1


def test_create_group_rejects_empty(scene):
    with pytest.raises(AtomDanceError):
        scene.create_group([])


def test_create_group_rejects_removed_member(scene):
    a = scene.add_atom(0.0, 0.0)
    scene.remove_atom(a)
    with pytest.raises(AtomDanceError):
        scene.create_group([a])


def test_move_carries_all_members(scene):
    a = scene.add_atom(0.0, 0.0)
    b = scene.add_atom(2.0, 0.0)
    g = scene.create_group([a, b])
    g.move_in((0.0, 5.0), duration=1.0)
    scene.seek(1.0)
    # Both shift by the group's full delta, keeping their spacing.
    assert a.position == pytest.approx((0.0, 5.0, 0.0), abs=1e-3)
    assert b.position == pytest.approx((2.0, 5.0, 0.0), abs=1e-3)


def test_nested_group_carries_inner_members(scene):
    a = scene.add_atom(0.0, 0.0)
    inner = scene.create_group([a])
    outer = scene.create_group([inner])
    # Moving the outer group rides the inner group, which carries its atom.
    outer.move_in((4.0, 0.0), duration=1.0)
    scene.seek(1.0)
    assert a.position == pytest.approx((4.0, 0.0, 0.0), abs=1e-3)


def test_anchor_tracks_move(scene):
    a = scene.add_atom(0.0, 0.0)
    g = scene.create_group([a])
    g.move_in((0.0, 0.0, 4.0), duration=1.0)
    scene.seek(1.0)
    assert g.anchor_position == pytest.approx((0.0, 0.0, 4.0), abs=1e-3)


def test_sequence_rejects_group(scene):
    from atomdance import Sequence
    tw = scene.add_tweezer(5.0, 0.0)
    g = scene.create_group([tw])
    seq = Sequence(4.0)
    # A group has no sequence steps; it must not be read as an atom id.
    with pytest.raises(TypeError):
        seq.move(g, 1.0, 0.0)
    with pytest.raises(TypeError):
        seq.barrier([tw, g])
