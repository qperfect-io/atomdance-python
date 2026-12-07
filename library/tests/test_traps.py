"""Tests for Trap CRUD and properties."""

import pytest
from atomdance import Trap, TrapKind


def test_add_trap(scene):
    """add_trap returns Trap instance, trap_count==1."""
    t = scene.add_trap(0.0, 0.0)
    assert isinstance(t, Trap)
    assert scene.trap_count == 1


def test_add_tweezer(scene):
    """add_tweezer returns Trap, kind is DYNAMIC."""
    tw = scene.add_tweezer(1.0, 2.0)
    assert isinstance(tw, Trap)
    assert tw.kind == TrapKind.DYNAMIC


def test_trap_position(scene):
    """add_trap(1,2,3), verify position tuple == (1,2,3)."""
    t = scene.add_trap(1.0, 2.0, 3.0)
    pos = t.position
    assert pos == pytest.approx((1.0, 2.0, 3.0))


def test_trap_set_position(scene):
    """set_position, verify new position."""
    t = scene.add_trap(0.0, 0.0)
    t.set_position(5.0, 6.0, 7.0)
    assert t.position == pytest.approx((5.0, 6.0, 7.0))


def test_trap_kind_static(scene):
    """add_trap default kind is STATIC."""
    t = scene.add_trap(0.0, 0.0)
    assert t.kind == TrapKind.STATIC


def test_trap_kind_dynamic(scene):
    """add_trap with kind=DYNAMIC."""
    t = scene.add_trap(0.0, 0.0, kind=TrapKind.DYNAMIC)
    assert t.kind == TrapKind.DYNAMIC


def test_trap_visible(scene):
    """Default visible is True."""
    t = scene.add_trap(0.0, 0.0)
    assert t.visible is True


def test_trap_set_visible(scene):
    """set_visible(False), verify visible==False."""
    t = scene.add_trap(0.0, 0.0)
    t.set_visibility(False)
    assert t.visible is False


def test_trap_remove(scene):
    """Add then remove, trap_count decreases."""
    t = scene.add_trap(0.0, 0.0)
    assert scene.trap_count == 1
    t.remove()
    assert scene.trap_count == 0


def test_trap_list(scene):
    """Add 3 traps, scene.traps() returns list of 3 Traps."""
    scene.add_trap(0.0, 0.0)
    scene.add_trap(1.0, 0.0)
    scene.add_trap(2.0, 0.0)
    traps = scene.traps()
    assert len(traps) == 3
    assert all(isinstance(t, Trap) for t in traps)


def test_create_trap_array(scene):
    """create_trap_array with positions returns correct count."""
    positions = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (2.0, 0.0, 0.0), (0.0, 1.0, 0.0)]
    traps = scene.create_trap_array(positions)
    assert len(traps) == 4
    assert scene.trap_count == 4
    assert all(isinstance(t, Trap) for t in traps)


def test_trap_style_uses_kind_defaults(scene):
    t = scene.add_trap(0.0, 0.0)
    w = scene.add_tweezer(1.0, 0.0)
    theme = scene.theme
    assert t.style["radius"] == pytest.approx(theme["trap_radius"])
    assert w.style["radius"] == pytest.approx(theme["tweezer_radius"])


def test_trap_style_invalid_id_raises(scene):
    from atomdance import AtomDanceError
    t = scene.add_trap(0.0, 0.0)
    t.remove()
    with pytest.raises(AtomDanceError):
        t.style
