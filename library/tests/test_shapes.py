"""Tests for all shape types."""

import pytest
from atomdance import Shape, LayerEnum
from helpers import only_shape


def test_add_rect(scene):
    """add_rect returns a Shape spanning the given corners."""
    s = scene.add_rect(1.0, 2.0, 5.0, 6.0)
    assert isinstance(s, Shape)
    rect = only_shape(scene)["kind"]["Rect"]
    assert rect["min"][:2] == [1.0, 2.0]
    assert rect["max"][:2] == [5.0, 6.0]


def test_add_rect_styled(scene):
    """add_rect_styled with fill, stroke, layer."""
    scene.add_rect_styled(
        0.0, 0.0, 5.0, 5.0,
        fill=(0.2, 0.3, 0.4, 0.5),
        stroke=(1.0, 0.0, 1.0, 1.0),
        stroke_width=2.0,
        opacity=0.8,
        layer=LayerEnum.BACKGROUND,
    )
    style = only_shape(scene)["style"]
    assert [style["fill"][k] for k in "rgba"] == pytest.approx([0.2, 0.3, 0.4, 0.5])
    assert [style["stroke"]["color"][k] for k in "rgba"] == pytest.approx([1.0, 0.0, 1.0, 1.0])
    assert style["stroke"]["width"] == pytest.approx(2.0)
    assert style["opacity"] == pytest.approx(0.8)
    assert style["layer"] == "Background"


def test_add_circle(scene):
    scene.add_circle(1.0, 2.0, radius=3.0)
    circle = only_shape(scene)["kind"]["Circle"]
    assert circle["center"][:2] == [1.0, 2.0]
    assert circle["radius"] == 3.0


def test_add_line(scene):
    """add_line with list of (x,y,z) tuples."""
    points = [(0.0, 0.0, 0.0), (1.0, 1.0, 0.0), (2.0, 0.0, 0.0)]
    scene.add_line(points)
    assert only_shape(scene)["kind"]["Line"]["points"] == [list(p) for p in points]


def test_add_text(scene):
    scene.add_text(1.0, 2.0, text="Hello, AtomDance!")
    text = only_shape(scene)["kind"]["Text"]
    assert text["text"] == "Hello, AtomDance!"
    assert text["position"][:2] == [1.0, 2.0]


def test_add_arrow(scene):
    scene.add_arrow(from_pos=(0.0, 1.0, 0.0), to_pos=(5.0, 6.0, 0.0))
    arrow = only_shape(scene)["kind"]["Arrow"]
    assert arrow["from"] == [0.0, 1.0, 0.0]
    assert arrow["to"] == [5.0, 6.0, 0.0]


def test_shape_remove(scene):
    s = scene.add_rect(0.0, 0.0, 1.0, 1.0)
    assert scene.shape_count == 1
    s.remove()
    assert scene.shape_count == 0


def test_multiple_shapes(scene):
    """Removing some shapes leaves the others in place."""
    s1 = scene.add_rect(0.0, 0.0, 1.0, 1.0)
    scene.add_circle(2.0, 2.0, radius=1.0)
    s3 = scene.add_line([(0.0, 0.0, 0.0), (3.0, 3.0, 0.0)])
    scene.add_text(4.0, 4.0, text="test")
    s5 = scene.add_arrow(from_pos=(0.0, 0.0, 0.0), to_pos=(1.0, 1.0, 0.0))

    s1.remove()
    s3.remove()
    s5.remove()
    assert scene.shape_count == 2
