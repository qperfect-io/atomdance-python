"""Tests for animation and tick."""

import pytest
from atomdance import Easing


def test_is_animating_after_animate(scene):
    """Animate atom position, is_animating==True."""
    a = scene.add_atom(0.0, 0.0)
    a.move_in(5.0, 5.0, duration=1.0)
    assert scene.is_animating is True


def test_animation_completes(scene):
    """Animate 1s, tick(2.0), is_animating==False."""
    a = scene.add_atom(0.0, 0.0)
    a.move_in(5.0, 5.0, duration=1.0)
    assert scene.is_animating is True
    scene.advance(2.0)
    assert scene.is_animating is False


def test_animation_updates_position(scene):
    """Animate atom from A to B (1s linear), tick(0.5), position midway."""
    a = scene.add_atom(0.0, 0.0)
    a.move_in(10.0, 0.0, duration=1.0)

    scene.advance(0.5)
    pos = a.position
    # After 0.5s of a 1.0s linear animation from (0,0) to (10,0),
    # x should be approximately 5.0
    assert pos[0] == pytest.approx(5.0, abs=0.5)
    assert pos[1] == pytest.approx(0.0, abs=0.1)


def test_easing_enum_values():
    """Verify Easing.LINEAR==0, CUBIC_IN_OUT==1, etc."""
    assert Easing.LINEAR == 0
    assert Easing.CUBIC_IN_OUT == 1
    assert Easing.CUBIC_IN == 2
    assert Easing.CUBIC_OUT == 3
    assert Easing.STEP == 4


def test_multiple_animations(scene):
    """Animate two atoms, both move."""
    a1 = scene.add_atom(0.0, 0.0)
    a2 = scene.add_atom(0.0, 10.0)

    a1.move_in(10.0, 0.0, duration=1.0)
    a2.move_in(10.0, 10.0, duration=1.0)

    scene.advance(0.5)

    p1 = a1.position
    p2 = a2.position
    assert p1[0] == pytest.approx(5.0, abs=0.5)
    assert p2[0] == pytest.approx(5.0, abs=0.5)
    assert p2[1] == pytest.approx(10.0, abs=0.5)


def test_trajectories_enable_disable(scene):
    """enable_trajectories, tick, clear_trajectories."""
    a = scene.add_atom(0.0, 0.0)
    scene.enable_trajectories(True)
    a.move_in(5.0, 5.0, duration=0.5)
    scene.advance(0.1)
    scene.advance(0.1)
    scene.clear_trajectories()
    scene.enable_trajectories(False)
