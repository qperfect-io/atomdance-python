"""Tests for Atom CRUD and properties."""

import pytest

import atomdance as ad
from atomdance import Atom, Easing


def test_add_atom_coords(scene):
    """add_atom(1.0, 2.0) returns Atom, position correct."""
    a = scene.add_atom(1.0, 2.0)
    assert isinstance(a, Atom)
    assert a.position == pytest.approx((1.0, 2.0, 0.0))


def test_add_atom_at_trap(scene):
    """add_atom(trap) places atom at trap position."""
    t = scene.add_trap(3.0, 4.0, 0.0)
    a = scene.add_atom(t)
    assert isinstance(a, Atom)
    assert a.position == pytest.approx((3.0, 4.0, 0.0))


def test_atom_position(scene):
    """Verify position getter."""
    a = scene.add_atom(5.0, 6.0, 7.0)
    x, y, z = a.position
    assert x == pytest.approx(5.0)
    assert y == pytest.approx(6.0)
    assert z == pytest.approx(7.0)


def test_atom_set_position(scene):
    """set_position, verify."""
    a = scene.add_atom(0.0, 0.0)
    a.set_position(10.0, 20.0, 30.0)
    assert a.position == pytest.approx((10.0, 20.0, 30.0))


def test_atom_color(scene):
    """Default color, then set_color, verify."""
    a = scene.add_atom(0.0, 0.0)
    c = a.color
    assert len(c) == 4
    assert all(0.0 <= v <= 1.0 for v in c)

    a.set_color(1.0, 0.0, 0.5, 0.8)
    c = a.color
    assert c == pytest.approx((1.0, 0.0, 0.5, 0.8), abs=0.01)


def test_atom_visible(scene):
    """Default True, set False, verify."""
    a = scene.add_atom(0.0, 0.0)
    assert a.visible is True

    a.set_visibility(False)
    assert a.visible is False

    a.set_visibility(True)
    assert a.visible is True


def test_atom_remove(scene):
    """Remove, count decreases."""
    a = scene.add_atom(0.0, 0.0)
    assert scene.atom_count == 1
    a.remove()
    assert scene.atom_count == 0


def test_atom_animate_position(scene):
    """Animate doesn't crash, is_animating becomes True."""
    a = scene.add_atom(0.0, 0.0)
    a.move_in(5.0, 5.0, duration=1.0)
    assert scene.is_animating is True


def test_atom_animate_color(scene):
    """animate_color tweens from the current colour with the given easing."""
    a = scene.add_atom(0.0, 0.0).set_color(0.0, 0.0, 1.0)
    a.animate_color(1.0, 0.0, 0.0, 1.0, duration=0.5, easing=Easing.LINEAR)
    scene.advance(0.125)
    assert a.color == pytest.approx((0.25, 0.0, 0.75, 1.0))
    scene.advance(0.375)
    assert a.color == pytest.approx((1.0, 0.0, 0.0, 1.0))


def test_atom_list(scene):
    """Add atoms, scene.atoms() returns list."""
    scene.add_atom(0.0, 0.0)
    scene.add_atom(1.0, 0.0)
    scene.add_atom(2.0, 0.0)
    atoms = scene.atoms()
    assert len(atoms) == 3
    assert all(isinstance(a, Atom) for a in atoms)


def test_nearest_atom(scene):
    """Add atoms at known positions, nearest_atom finds closest."""
    a1 = scene.add_atom(0.0, 0.0)
    a2 = scene.add_atom(10.0, 0.0)
    scene.add_atom(0.0, 10.0)

    nearest, dist2 = scene.nearest_atom(0.5, 0.5)
    # a1 at (0,0) is closest to (0.5, 0.5) — d2 = 0.25+0.25=0.5
    assert nearest == a1
    assert dist2 == pytest.approx(0.5, abs=0.01)

    nearest2, dist2_2 = scene.nearest_atom(9.0, 0.0)
    # a2 at (10,0) is closest to (9,0) — d2 = 1.0
    assert nearest2 == a2
    assert dist2_2 == pytest.approx(1.0, abs=0.01)


def test_atom_count_property(scene):
    """Verify atom_count matches."""
    assert scene.atom_count == 0
    scene.add_atom(0.0, 0.0)
    assert scene.atom_count == 1
    scene.add_atom(1.0, 1.0)
    assert scene.atom_count == 2

def test_spawn_despawn_at_cursor(scene):
    """Imperative Animate-mode lifecycle: spawn an atom onto the timeline at the
    cursor and despawn it later, with fades giving the timeline extent."""
    sa = scene.spawn_atom_at((2.0, 0.0), fade=1.0)
    scene.seek(0.5)
    assert len(list(scene.atoms())) == 1

    scene.seek(1.0)
    scene.despawn_at(sa, fade=0.5)
    scene.seek(1.5)
    assert len(list(scene.atoms())) == 0
    scene.seek(0.7)
    assert len(list(scene.atoms())) == 1


def test_despawn_at_hides_scene_owned(scene):
    """Despawning an added atom/trap/shape hides it from the cursor on; it
    stays in the scene, so seeking earlier shows it again."""
    a = scene.add_atom(0.0, 0.0)
    t = scene.add_trap(1.0, 0.0)
    s = scene.add_circle(0.0, 0.0, radius=1.0)
    for e in (a, t, s):
        scene.despawn_at(e, fade=1.0)  # fades over 0..1, then hidden
    scene.seek(0.5)
    assert a.visible and t.visible  # mid-fade: still there
    scene.seek(1.5)
    assert not a.visible and not t.visible
    assert scene.atom_count == 1 and scene.trap_count == 1
    scene.seek(0.2)
    assert a.visible and t.visible


def test_spawn_at_takes_full_style(scene):
    """A spawned atom takes the style keywords, label and role of an added one;
    every shape kind can be spawned."""
    import json
    role = scene.add_role("data", color="#f93")
    scene.spawn_atom_at(1.0, 0.0, glow=0.5, radius=0.3, label="q0", role=role, fade=1.0)
    scene.spawn_trap_at(2.0, 0.0, kind=ad.TrapKind.DYNAMIC, label="tw", fade=1.0)
    scene.spawn_shape_polygon_at([(0, 0), (1, 0), (0, 1)], fill="#4af")
    scene.spawn_shape_line_at([(0, 0), (2, 2)], stroke_width=0.1)
    scene.spawn_shape_text_at(0.0, 2.0, text="hello", scale=0.5)
    scene.spawn_shape_arrow_at((0, 0), (1, 1))
    scene.spawn_shape_rect_at((0, 0), (1, 1), corner_radius=0.2)
    scene.seek(0.5)
    frame = json.loads(scene.snapshot().to_json())
    text = json.dumps(frame)
    assert '"q0"' in text and '"tw"' in text and '"hello"' in text
    assert scene.atom_count == 1 and scene.trap_count == 1
    atoms = [e["value"] for e in frame["atoms"] if e["value"]]
    assert atoms[0]["style"]["glow"] == 0.5 and atoms[0]["role"] is not None
    assert sum(1 for e in frame["shapes"] if e["value"]) == 5


def test_spawned_handle_methods_raise(scene):
    """Methods that need a scene entity raise a typed error on a spawned handle."""
    import pytest
    sa = scene.spawn_atom_at(0.0, 0.0, fade=1.0)
    with pytest.raises(ad.SpawnedHandleError):
        sa.position
    with pytest.raises(ad.SpawnedHandleError):
        sa.set_label("q0")
    with pytest.raises(ad.SpawnedHandleError):
        scene.set_atom_style(sa, glow=1.0)


def test_atom_style_reads_resolved_values(scene):
    a = scene.add_atom(0.0, 0.0)
    style = a.style
    assert style["radius"] == pytest.approx(scene.theme["atom_radius"])
    a.set_style(radius=0.5)
    assert a.style["radius"] == pytest.approx(0.5)


def test_atom_style_invalid_id_raises(scene):
    from atomdance import AtomDanceError
    a = scene.add_atom(0.0, 0.0)
    a.remove()
    with pytest.raises(AtomDanceError):
        a.style
