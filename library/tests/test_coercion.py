"""Position, colour and layer arguments take the same forms everywhere."""

import json

import pytest

from atomdance import Color, Sequence


def test_create_trap_array_accepts_2d_points(scene):
    traps = scene.create_trap_array([(0, 0), (1, 2)])
    assert [t.position for t in traps] == [pytest.approx((0, 0, 0)), pytest.approx((1, 2, 0))]


def test_create_grid_lines_docs_call(scene):
    # The call from docs/objects.md: 2D origin and a hex stroke colour.
    grid = scene.create_grid_lines(origin=(0, 0), cols=2, rows=2, stroke_color="#333333")
    assert scene.grid_count == 1
    grid.remove()
    assert scene.grid_count == 0


def test_grid_and_scale_bar_take_3d_points(scene):
    scene.add_grid((0, 0, 1), 2, 2, 1.0)
    scene.add_scale_bar((0, 0, 1), 2.0, label_color="#ff0000")
    assert scene.grid_count == 1
    assert scene.scale_bar_count == 1


def test_numpy_points(scene):
    np = pytest.importorskip("numpy")
    a = scene.add_atom(np.array([1.0, 2.0]))
    assert a.position == pytest.approx((1, 2, 0))
    tw = scene.add_tweezer(0, 0)
    seq = Sequence(1.0)
    seq.move_path(tw, np.array([[1.0, 0.0], [1.0, 1.0]]))
    scene.add_line(np.array([[0.0, 0.0], [1.0, 1.0]]))


@pytest.mark.parametrize("color", ["#ff0000", 0xFF0000FF, (1, 0, 0), Color(1, 0, 0)])
def test_atom_colour_forms(scene, color):
    a = scene.add_atom(0, 0)
    a.set_color(color)
    assert a.color == pytest.approx((1, 0, 0, 1))


def test_color_rejects_five_tuple():
    with pytest.raises(TypeError):
        Color((1, 0, 0, 1, 0))


@pytest.mark.parametrize("layer", ["overlay", "Overlay", "OVERLAY"])
def test_layer_names(scene, layer):
    scene.add_circle(0, 0, layer=layer)
    scene.add_line([(0, 0), (1, 1)], layer=layer)
    scene.add_rect(0, 0, 1, 1, fill="#fff", layer=layer)
    scene.add_text(0, 0, text="x", layer=layer)
    scene.add_arrow((0, 0), (1, 1), layer=layer)
    shapes = [slot["value"] for slot in json.loads(scene.snapshot().to_json())["shapes"] if slot["value"]]
    assert [sh["style"]["layer"] for sh in shapes] == ["Overlay"] * 5
    seq = Sequence(1.0)
    seq.spawn_shape_circle((0, 0), 1.0, layer=layer)


def test_unknown_layer_name_raises_value_error(scene):
    with pytest.raises(ValueError, match="overlay"):
        scene.add_circle(0, 0, layer="foo")


def test_numpy_colour_and_ids(scene):
    np = pytest.importorskip("numpy")
    a = scene.add_atom(0, 0)
    a.set_color(np.array([1.0, 0.0, 0.0]))
    assert a.color == pytest.approx((1, 0, 0, 1))
    t = scene.add_trap(0, 0)
    scene.add_zone_from_traps([np.uint64(t._id)])
