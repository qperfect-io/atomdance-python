"""Shape animation in sequences, dashes, rounded corners, fonts, AOD tone lines, ripple gates."""

import json
import os

import pytest

from atomdance import AtomDanceError, GateAnimation, Sequence, register_font
from helpers import render_on_black


def _shape(scene, index):
    """The live state of a shape, read from a snapshot (slot 0 is unused)."""
    return json.loads(scene.snapshot().to_json())["shapes"][index]["value"]


def test_sequence_animates_shape_color_keeping_alphas(scene):
    box = scene.add_rect(0, 0, 4, 2, fill=(0, 0, 1, 0.3), stroke="#ffffff", stroke_width=0.1)
    seq = Sequence()
    seq.animate_color(box, "#ff0000", duration=1.0)
    scene.append(seq)

    scene.seek(2.0)
    style = _shape(scene, 1)["style"]
    assert style["fill"] == pytest.approx({"r": 1.0, "g": 0.0, "b": 0.0, "a": 0.3})
    assert style["stroke"]["color"] == pytest.approx({"r": 1.0, "g": 0.0, "b": 0.0, "a": 1.0})

    # Each part starts from its own colour: half way, the stroke is between
    # white and red, not between the fill's blue and red.
    scene.seek(0.5)
    mid = _shape(scene, 1)["style"]
    assert mid["fill"] == pytest.approx({"r": 0.5, "g": 0.0, "b": 0.5, "a": 0.3})
    assert mid["stroke"]["color"] == pytest.approx({"r": 1.0, "g": 0.5, "b": 0.5, "a": 1.0})

    # Seeking back restores the authored colour.
    scene.seek(0.0)
    assert _shape(scene, 1)["style"]["fill"]["b"] == pytest.approx(1.0)


def test_sequence_animates_shape_opacity(scene):
    box = scene.add_rect(0, 0, 4, 2)
    seq = Sequence()
    seq.animate_opacity(box, 0.2, duration=1.0)
    seq.animate_opacity(box, 1.0)  # instant
    scene.append(seq)

    scene.seek(0.5)
    mid = _shape(scene, 1)["style"]["opacity"]
    assert 0.2 < mid < 1.0
    scene.seek(0.999)
    assert _shape(scene, 1)["style"]["opacity"] == pytest.approx(0.2, abs=0.01)
    scene.seek(1.5)
    assert _shape(scene, 1)["style"]["opacity"] == pytest.approx(1.0)


def test_dash_and_corner_radius(scene):
    box = scene.add_rect(0, 0, 4, 2, stroke="#ffffff", stroke_width=0.1,
                         corner_radius=0.5, dash=0.3)
    shape = _shape(scene, 1)
    assert shape["kind"]["Rect"]["corner_radius"] == pytest.approx(0.5)
    assert shape["style"]["stroke"]["dash"] == pytest.approx({"dash": 0.3, "gap": 0.3})

    assert box.set_dash(0.4, 0.1) is box
    assert _shape(scene, 1)["style"]["stroke"]["dash"] == pytest.approx({"dash": 0.4, "gap": 0.1})
    box.set_dash(0)
    assert _shape(scene, 1)["style"]["stroke"]["dash"] is None


def test_add_rect_dash_takes_a_gap_and_needs_a_stroke(scene):
    scene.add_rect(0, 0, 4, 2, stroke="#ffffff", dash=0.3, gap=0.1)
    assert _shape(scene, 1)["style"]["stroke"]["dash"] == pytest.approx({"dash": 0.3, "gap": 0.1})
    # Without a stroke there is nothing to dash: the rect is drawn solid.
    scene.add_rect(0, 0, 4, 2, color="#ffffff", dash=0.3)
    assert _shape(scene, 2)["style"]["stroke"] is None


def test_dash_changes_the_render(scene):
    scene.set_camera_ortho(0.0, 0.0, zoom=3.0)
    box = scene.add_rect(-1, -1, 1, 1, stroke="#ffffff", stroke_width=0.1)
    solid = render_on_black(scene, 96)
    box.set_dash(0.2, 0.2)
    assert render_on_black(scene, 96) != solid


def test_corner_radius_rejects_non_rect(scene):
    circle = scene.add_circle(0, 0, radius=1.0)
    with pytest.raises(AtomDanceError):
        circle.set_corner_radius(0.2)


def test_text_font_and_weight(scene):
    label = scene.add_text(0, 0, text="site 3", font="Inter", weight=700)
    text = _shape(scene, 1)["kind"]["Text"]
    assert (text["font"], text["weight"]) == ("Inter", 700)

    label.set_font()  # back to the bundled default
    text = _shape(scene, 1)["kind"]["Text"]
    assert (text["font"], text["weight"]) == (None, 400)

    box = scene.add_rect(0, 0, 1, 1)
    with pytest.raises(AtomDanceError):
        box.set_font("Inter")


def test_register_font_rejects_missing_and_non_font_files(tmp_path):
    with pytest.raises(AtomDanceError):
        register_font(tmp_path / "missing.ttf")
    junk = tmp_path / "junk.ttf"
    junk.write_bytes(b"not a font")
    with pytest.raises(AtomDanceError):
        register_font(junk)


# CI checks atomdance-rs out next to this repo, so the bundled Inter is there.
INTER = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "atomdance-rs",
    "crates", "atomdance-render", "assets", "Inter-Regular.otf",
)


@pytest.mark.skipif(not os.path.isfile(INTER), reason="atomdance-rs not checked out alongside")
def test_register_font():
    register_font(INTER)


def test_aod_tone_lines_render(scene):
    scene.set_camera_ortho(0.0, 0.0, zoom=3.0)
    aod = scene.add_aod([-1.0, 1.0], [0.0])
    plain = render_on_black(scene, 96)
    assert aod.set_tone_lines() is aod
    lined = render_on_black(scene, 96)
    assert lined != plain
    aod.set_tone_lines(False)
    assert render_on_black(scene, 96) == plain


def test_ripple_gate_animation(scene):
    a = scene.add_trap((0.0, 0.0))
    g = scene.add_gate("X")
    seq = Sequence()
    seq.fire_gate(g, [[a]], duration=1.0)
    scene.append(seq)
    scene.set_camera_ortho(0.0, 0.0, zoom=3.0)
    scene.seek(0.3)

    scene.set_gate_animation(GateAnimation.NONE)
    still = render_on_black(scene, 96)
    scene.set_gate_animation(GateAnimation.RIPPLE, 0.5)
    assert render_on_black(scene, 96) != still
