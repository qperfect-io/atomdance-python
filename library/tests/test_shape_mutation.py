import pytest
from atomdance import Color
from helpers import only_shape


def _rgba(c):
    return (c["r"], c["g"], c["b"], c["a"])


def test_shape_set_visible(scene):
    s = scene.add_rect(0, 0, 10, 10)
    s.set_visibility(False)
    assert only_shape(scene)["visible"] is False
    s.set_visibility(True)
    assert only_shape(scene)["visible"] is True


@pytest.mark.parametrize("args, expected", [
    ((1.0, 0.0, 0.0, 0.5), (1.0, 0.0, 0.0, 0.5)),
    ((Color.RED,), (1.0, 0.0, 0.0, 1.0)),
    (("#00ff00",), (0.0, 1.0, 0.0, 1.0)),
])
def test_shape_set_fill(scene, args, expected):
    s = scene.add_rect(0, 0, 10, 10)
    assert s.set_fill(*args) is s
    assert _rgba(only_shape(scene)["style"]["fill"]) == pytest.approx(expected)


def test_shape_set_fill_none(scene):
    s = scene.add_rect(0, 0, 10, 10, fill=Color.RED)
    s.set_fill(None)
    assert only_shape(scene)["style"]["fill"] is None


@pytest.mark.parametrize("args, width, expected", [
    ((1.0, 0.5, 0.0), 2.0, (1.0, 0.5, 0.0, 1.0)),
    ((Color.WHITE,), 3.0, (1.0, 1.0, 1.0, 1.0)),
])
def test_shape_set_stroke(scene, args, width, expected):
    s = scene.add_rect(0, 0, 10, 10)
    s.set_stroke(*args, width=width)
    stroke = only_shape(scene)["style"]["stroke"]
    assert _rgba(stroke["color"]) == pytest.approx(expected)
    assert stroke["width"] == pytest.approx(width)


def test_shape_set_stroke_none(scene):
    s = scene.add_rect(0, 0, 10, 10, stroke=Color.WHITE)
    s.set_stroke(None)
    assert only_shape(scene)["style"]["stroke"] is None


def test_shape_set_opacity(scene):
    s = scene.add_rect(0, 0, 10, 10)
    for opacity in (0.5, 0.0, 1.0):
        s.set_opacity(opacity)
        assert only_shape(scene)["style"]["opacity"] == pytest.approx(opacity)


def test_add_rect_with_fill_stroke(scene):
    scene.add_rect(0, 0, 10, 10, fill=Color.BLUE, stroke=Color.WHITE)
    style = only_shape(scene)["style"]
    assert _rgba(style["fill"]) == pytest.approx(tuple(Color.BLUE))
    assert _rgba(style["stroke"]["color"]) == pytest.approx((1.0, 1.0, 1.0, 1.0))


def test_add_rect_with_color(scene):
    scene.add_rect(0, 0, 10, 10, color=(0.5, 0.5, 0.5, 0.3))
    assert _rgba(only_shape(scene)["style"]["fill"]) == pytest.approx((0.5, 0.5, 0.5, 0.3))
