import pytest

from atomdance import Sequence, Color
from helpers import live_value, play_to_end


def test_atom_set_color_preset(scene):
    a = scene.add_atom(0, 0)
    a.set_color(Color.RED)
    assert abs(a.color[0] - 1.0) < 0.01
    assert abs(a.color[1] - 0.0) < 0.01


def test_atom_set_color_hex(scene):
    a = scene.add_atom(0, 0)
    a.set_color("#00ff00")
    assert abs(a.color[1] - 1.0) < 0.01


def test_atom_set_color_tuple3(scene):
    a = scene.add_atom(0, 0)
    a.set_color((0.5, 0.6, 0.7))
    assert abs(a.color[0] - 0.5) < 0.01
    assert abs(a.color[3] - 1.0) < 0.01


def test_atom_set_color_backward_compat(scene):
    a = scene.add_atom(0, 0)
    a.set_color(1.0, 0.0, 0.0)
    assert abs(a.color[0] - 1.0) < 0.01


@pytest.mark.parametrize("color", [Color.BLUE, "#0033ff"])
def test_atom_animate_color_coerces(scene, color):
    a = scene.add_atom(0, 0)
    a.animate_color(color, duration=0.01)
    scene.advance(0.02)
    assert a.color == pytest.approx(tuple(Color(color)))


@pytest.mark.parametrize("args", [(Color.RED,), ("#ff0000",), (1.0, 0.0, 0.0)])
def test_sequence_animate_color(scene, args):
    a = scene.add_atom(0, 0)
    seq = Sequence()
    seq.animate_color(a, *args)
    play_to_end(scene, seq)
    assert a.color == pytest.approx((1.0, 0.0, 0.0, 1.0))


def test_sequence_set_opacity(scene):
    a = scene.add_atom(0, 0)
    seq = Sequence()
    seq.animate_opacity(a, 0.5)
    play_to_end(scene, seq)
    assert a.style["opacity"] == pytest.approx(0.5)


def test_sequence_set_intensity(scene):
    t = scene.add_tweezer(0, 0)
    seq = Sequence()
    seq.animate_intensity(t, 0.5)
    play_to_end(scene, seq)
    assert live_value(scene.snapshot().to_json(), "traps")["intensity"] == pytest.approx(0.5)


def test_animate_intensity(scene):
    t = scene.add_trap(0, 0)
    scene.animate_intensity(t, 0.5, duration=0.01)
    scene.advance(0.02)
    assert live_value(scene.snapshot().to_json(), "traps")["intensity"] == pytest.approx(0.5)
