"""Tests for first-class gate types and firing."""

from atomdance import Gate, Sequence
from helpers import lit, live_value, render_on_black


def test_add_gate(scene):
    cz = scene.add_gate("CZ", color="#88ddff")
    assert isinstance(cz, Gate)
    assert scene.gate_count == 1


def test_gate_count_multiple_and_remove(scene):
    cz = scene.add_gate("CZ")
    scene.add_gate("RZ")
    assert scene.gate_count == 2
    cz.remove()
    assert scene.gate_count == 1


def test_gate_edit(scene):
    g = scene.add_gate("CZ")
    g.set_name("RY").set_color("#00ff00")  # chains
    gate = live_value(scene.snapshot().to_json(), "gates")
    assert gate["name"] == "RY"
    assert gate["style"]["color"] == {"r": 0.0, "g": 1.0, "b": 0.0, "a": 1.0}


def test_sequence_gate_fires(scene):
    a = scene.add_trap((0.0, 0.0))
    b = scene.add_trap((1.0, 0.0))
    cz = scene.add_gate("CZ")
    seq = Sequence()
    seq.fire_gate(cz, [[a, b]], duration=1.0)  # one pair
    scene.append(seq)
    assert scene.timeline_duration > 0.0  # the fire extends the timeline


def test_sequence_gate_many_groups(scene):
    traps = [scene.add_trap((float(i), 0.0)) for i in range(6)]
    cz = scene.add_gate("CZ")
    seq = Sequence()
    seq.fire_gate(cz, [[traps[0], traps[1]], [traps[2], traps[3]], [traps[4], traps[5]]], duration=1.0)
    scene.append(seq)
    assert scene.timeline_duration > 0.0


def test_fire_gate_at_cursor(scene):
    c = scene.add_trap((0.0, 0.0))
    x = scene.add_gate("X")
    seq = Sequence()
    seq.wait_all(0.5)
    scene.append(seq)
    scene.fire_gate(x, [[c]], duration=0.3)  # Animate-mode op at cursor 0
    # The outline is lit only while the fire lasts.
    scene.seek(0.1)
    during = lit(render_on_black(scene))
    scene.seek(0.4)
    assert during > lit(render_on_black(scene))


def test_gate_animation_changes_the_outline(scene):
    from atomdance import GateAnimation

    a = scene.add_trap((0.0, 0.0))
    g = scene.add_gate("X")
    seq = Sequence()
    seq.fire_gate(g, [[a]], duration=1.0)
    scene.append(seq)
    scene.set_camera_ortho(0.0, 0.0, zoom=3.0)
    scene.seek(0.05)  # early in the fire, where the animations differ most

    def frame():
        return scene.render_to_buffer(96, 96, background=(0, 0, 0, 1))

    scene.set_gate_animation(GateAnimation.NONE)
    still = frame()
    scene.set_gate_animation(GateAnimation.GROW, 0.5)
    assert frame() != still
    g.set_animation(GateAnimation.NONE)  # the gate's own setting wins
    assert frame() == still
    g.set_animation()  # back to the scene's
    assert frame() != still


def test_gate_on_atoms_draws_an_outline(scene):
    # No traps at all: the outline can only come from the atom members.
    a = scene.add_atom((0.0, 0.0))
    b = scene.add_atom((2.0, 0.0))
    cz = scene.add_gate("CZ")
    seq = Sequence()
    seq.fire_gate(cz, [[a, b]], duration=1.0)
    seq.wait_all(1.0)
    scene.append(seq)
    scene.set_camera_ortho(1.0, 0.0, zoom=3.0)

    def frame(t):
        scene.seek(t)
        return scene.render_to_buffer(96, 96, background=(0, 0, 0, 1))

    assert frame(0.5) != frame(1.5)  # lit while it fires, gone after


def test_gate_groups_mix_traps_and_atoms(scene):
    t = scene.add_trap((0.0, 0.0))
    a = scene.add_atom((2.0, 0.0))
    cz = scene.add_gate("CZ")
    seq = Sequence()
    seq.fire_gate(cz, [[t, a]], duration=1.0)
    scene.append(seq)
    scene.fire_gate(cz, [[a], [t]], duration=0.5)
    assert scene.timeline_duration > 0.0


def test_gate_groups_reject_groups(scene):
    import pytest

    a = scene.add_atom((0.0, 0.0))
    grp = scene.create_group([a])
    with pytest.raises(TypeError):
        Sequence().fire_gate(scene.add_gate("X"), [[grp]], duration=1.0)
