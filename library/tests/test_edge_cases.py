"""Tests for boundary conditions and robustness."""


import pytest
from atomdance import (
    AtomDanceError,
    Easing,
    LayerEnum,
    MarkerShape,
    Scene,
    Sequence,
)
from helpers import live_value


def test_zero_duration_animation(scene):
    """Animate with duration=0."""
    a = scene.add_atom(0.0, 0.0)
    a.move_in(5.0, 5.0, duration=0.0)
    scene.advance(0.0)
    # With duration=0, the atom should jump immediately
    pos = a.position
    assert pos[0] == pytest.approx(5.0, abs=0.5)
    assert pos[1] == pytest.approx(5.0, abs=0.5)


def test_negative_tick(scene):
    """A negative step keeps the cursor inside the timeline."""
    scene.add_atom(0.0, 0.0).move_in(5.0, 0.0, duration=1.0)
    scene.seek(0.5)
    scene.advance(-1.0)
    assert 0.0 <= scene.cursor <= scene.timeline_duration


def test_large_tick(scene):
    """A huge step clamps to the end of the timeline."""
    a = scene.add_atom(0.0, 0.0)
    a.move_in(5.0, 5.0, duration=1.0)
    scene.advance(1e6)
    assert scene.cursor == pytest.approx(1.0)
    assert a.position == pytest.approx((5.0, 5.0, 0.0))


def test_many_entities(scene):
    """Add 1000 atoms, verify count."""
    for i in range(1000):
        scene.add_atom(float(i), float(i % 100))
    assert scene.atom_count == 1000


def test_add_remove_cycle(scene):
    """Add/remove same entity multiple times."""
    for _ in range(10):
        a = scene.add_atom(0.0, 0.0)
        assert scene.atom_count == 1
        a.remove()
        assert scene.atom_count == 0


def test_animate_after_remove(scene):
    """Operating on a removed entity raises rather than silently no-oping.

    The invalid-id policy: a stale handle surfaces an ``AtomDanceError`` at the
    call site instead of quietly doing nothing, so caller bugs are caught."""
    a = scene.add_atom(0.0, 0.0)
    a.remove()
    with pytest.raises(AtomDanceError):
        a.move_in(5.0, 5.0, duration=1.0)


def test_empty_sequence_play(scene):
    """Appending an empty sequence either succeeds trivially or raises."""
    seq = Sequence()
    try:
        assert scene.append(seq) is scene
    except AtomDanceError:
        pass  # rejecting an empty sequence is also acceptable


def test_sequence_with_only_barriers(scene):
    """Sequence with just barriers."""
    seq = Sequence()
    seq.barrier()
    seq.barrier()
    seq.barrier()
    try:
        assert scene.append(seq) is scene
    except AtomDanceError:
        pass


def test_add_atom_at_z(scene):
    """add_atom with z!=0."""
    a = scene.add_atom(1.0, 2.0, 3.0)
    assert a.position == pytest.approx((1.0, 2.0, 3.0))


def test_shape_zero_dimensions(scene):
    """A zero-area rect is accepted."""
    scene.add_rect(5.0, 5.0, 5.0, 5.0)
    assert scene.shape_count == 1


# Red channel a quarter of the way through a blue -> red tween.
QUARTER_WAY = {"LINEAR": 0.25, "CUBIC_IN_OUT": 0.0625, "CUBIC_IN": 0.015625,
               "CUBIC_OUT": 0.578125, "STEP": 0.0}


@pytest.mark.parametrize("easing", list(Easing))
def test_all_easing_values(easing):
    """Each Easing variant shapes a property tween (easing applies to
    colour/opacity/intensity/camera, not to physical position)."""
    scene = Scene()
    a = scene.add_atom(0.0, 0.0).set_color(0.0, 0.0, 1.0)
    a.animate_color(1.0, 0.0, 0.0, duration=0.1, easing=easing)
    scene.advance(0.025)
    assert a.color[0] == pytest.approx(QUARTER_WAY[easing.name])
    scene.advance(0.1)
    assert a.color == pytest.approx((1.0, 0.0, 0.0, 1.0))


def test_all_marker_shapes(scene):
    """Test each MarkerShape in set_style."""
    for shape in MarkerShape:
        a = scene.add_atom(0.0, 0.0)
        a.set_style(shape=shape)
        style = live_value(scene.snapshot().to_json(), "atoms")["style"]
        # JSON serialises the variant in PascalCase (RING -> "Ring",
        # TRIANGLE_UP -> "TriangleUp").
        expected = shape.name.title().replace("_", "")
        assert style["shape"] == expected
        a.remove()


def test_all_layers(scene):
    """Test each LayerEnum in add_rect_styled."""
    for layer in LayerEnum:
        s = scene.add_rect_styled(
            0.0, 0.0, 1.0, 1.0,
            fill=(0.5, 0.5, 0.5, 0.5),
            layer=layer,
        )
        style = live_value(scene.snapshot().to_json(), "shapes")["style"]
        # JSON serialises the variant in PascalCase (FOREGROUND -> "Foreground").
        assert style["layer"] == layer.name.capitalize()
        s.remove()


def test_trap_style_all_kwargs(scene):
    """set_trap_style with every possible kwarg."""
    t = scene.add_trap(0.0, 0.0)
    t.set_style(
        color=(0.1, 0.2, 0.3, 0.4),
        radius=0.5,
        glow=1.0,
        glow_radius=2.0,
        glow_core=0.5,
        stroke_width=0.1,
        opacity=0.8,
        shape=MarkerShape.RING,
        label="trap0",
    )

    style = live_value(scene.snapshot().to_json(), "traps")["style"]
    assert style["color"]["r"] == pytest.approx(0.1)
    assert style["color"]["g"] == pytest.approx(0.2)
    assert style["color"]["b"] == pytest.approx(0.3)
    assert style["color"]["a"] == pytest.approx(0.4)
    assert style["radius"] == pytest.approx(0.5)
    assert style["glow"] == pytest.approx(1.0)
    assert style["glow_radius"] == pytest.approx(2.0)
    assert style["glow_core"] == pytest.approx(0.5)
    assert style["stroke_width"] == pytest.approx(0.1)
    assert style["opacity"] == pytest.approx(0.8)
    assert style["shape"] == "Ring"
    assert style["label"]["text"] == "trap0"


def test_atom_style_all_kwargs(scene):
    """set_atom_style with every possible kwarg."""
    a = scene.add_atom(0.0, 0.0)
    a.set_style(
        color=(0.9, 0.1, 0.2, 1.0),
        radius=0.25,
        glow=0.8,
        glow_radius=1.5,
        glow_core=0.4,
        opacity=0.9,
        shape=MarkerShape.CROSS,
        border=((1.0, 1.0, 0.0, 1.0), 0.03),
        label="atom0",
    )

    style = live_value(scene.snapshot().to_json(), "atoms")["style"]
    assert style["color"]["r"] == pytest.approx(0.9)
    assert style["color"]["g"] == pytest.approx(0.1)
    assert style["color"]["b"] == pytest.approx(0.2)
    assert style["color"]["a"] == pytest.approx(1.0)
    assert style["radius"] == pytest.approx(0.25)
    assert style["glow"] == pytest.approx(0.8)
    assert style["glow_radius"] == pytest.approx(1.5)
    assert style["glow_core"] == pytest.approx(0.4)
    assert style["opacity"] == pytest.approx(0.9)
    assert style["shape"] == "Cross"
    assert style["border"]["color"]["r"] == pytest.approx(1.0)
    assert style["border"]["color"]["g"] == pytest.approx(1.0)
    assert style["border"]["color"]["b"] == pytest.approx(0.0)
    assert style["border"]["width"] == pytest.approx(0.03)
    assert style["label"]["text"] == "atom0"
