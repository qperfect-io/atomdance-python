"""Tests for camera operations."""

import pytest
from atomdance import Easing, Scene


def test_fit_to_content(scene):
    """fit_to_content centres the camera on the entities' bounding box."""
    scene.add_trap(0.0, 0.0)
    scene.add_trap(10.0, 10.0)
    scene.add_atom(5.0, 5.0)
    scene.fit_to_content(padding=2.0)
    assert scene.camera["center"] == pytest.approx((5.0, 5.0))
    assert scene.camera["zoom"] > 10.0


def test_fit_to_content_empty(scene):
    """On an empty scene fit_to_content leaves the camera alone."""
    before = scene.camera
    scene.fit_to_content()
    assert scene.camera == before


def test_move_camera(scene):
    """move_camera eases the centre and zoom to the target over `duration`."""
    scene.add_trap(0.0, 0.0)
    scene.move_camera(5.0, 5.0, zoom=15.0, duration=1.0, easing=Easing.CUBIC_IN_OUT)
    scene.advance(0.5)
    assert scene.camera["center"] == pytest.approx((2.5, 2.5))
    scene.advance(0.6)
    assert scene.camera["center"] == pytest.approx((5.0, 5.0))
    assert scene.camera["zoom"] == pytest.approx(15.0)


@pytest.mark.parametrize("alias, name", [("classic", "dark"), ("fluorescence", "ccd_fluorescence")])
def test_apply_theme_legacy_alias(scene, alias, name):
    ref = Scene()
    ref.set_theme(name)
    scene.apply_theme(alias)
    assert scene.theme == ref.theme


def test_high_contrast_themes(scene):
    """Both high-contrast variants resolve. The light one paints white,
    the dark one black (checked via the serialized theme background)."""
    import json

    scene.apply_theme("high_contrast_light")
    bg = json.loads(scene.snapshot().to_json())["theme"]["background"]
    assert (bg["r"], bg["g"], bg["b"]) == (1.0, 1.0, 1.0)

    scene.apply_theme("high_contrast")
    bg = json.loads(scene.snapshot().to_json())["theme"]["background"]
    assert (bg["r"], bg["g"], bg["b"]) == (0.0, 0.0, 0.0)


def test_perspective_camera_round_trips(scene):
    scene.set_camera_perspective(eye=(0, -10, 10), target=(0, 0, 0), up=(0, 0, 1), fov_y=0.8)
    cam = scene.camera
    assert cam["mode"] == "perspective"
    assert cam["eye"] == pytest.approx((0, -10, 10))
    assert cam["up"] == pytest.approx((0, 0, 1))
    assert cam["fov_y"] == pytest.approx(0.8)
    scene.set_camera_ortho(1.0, 2.0, zoom=5.0)
    assert scene.camera == {"mode": "orthographic", "center": pytest.approx((1, 2)),
                            "zoom": pytest.approx(5.0), "rotation": pytest.approx(0.0)}


def test_perspective_camera_rejects_degenerate_view(scene):
    from atomdance import AtomDanceError
    with pytest.raises(AtomDanceError):
        scene.set_camera_perspective(eye=(0, 0, 10), target=(0, 0, 0), up=(0, 0, 1))
    with pytest.raises(AtomDanceError):
        scene.set_camera_perspective(eye=(0, -10, 10), fov_y=4.0)
    assert scene.camera["mode"] == "orthographic"


def test_perspective_camera_changes_render(scene):
    for x in range(-2, 3):
        scene.add_atom(float(x), 0.0, 0.0)
    scene.set_camera_ortho(zoom=8.0)
    ortho = scene.render_to_buffer(160, 120)
    scene.set_camera_perspective(eye=(6, -6, 4), target=(0, 0, 0))
    persp = scene.render_to_buffer(160, 120)
    assert persp != ortho
    # The atoms are in view, not just a blank frame.
    assert len({persp[i:i + 4] for i in range(0, len(persp), 4)}) > 1


def test_custom_theme_set_and_apply(scene):
    a = scene.add_atom(0.0, 0.0)
    b = scene.add_atom(1.0, 0.0).set_color("#0000ff")
    theme = scene.theme
    theme["atom_color"] = {"r": 1.0, "g": 0.0, "b": 0.0, "a": 1.0}
    theme["atom_radius"] = 0.4
    scene.set_theme(theme)
    assert scene.theme == theme
    assert a.color == pytest.approx((1, 0, 0, 1))
    assert b.color == pytest.approx((0, 0, 1, 1))   # override kept
    scene.apply_theme(theme)
    assert b.color == pytest.approx((1, 0, 0, 1))   # override cleared
    assert a.style["radius"] == pytest.approx(0.4)


def test_custom_theme_rejects_incomplete_dict(scene):
    from atomdance import AtomDanceError
    before = scene.theme
    with pytest.raises(AtomDanceError):
        scene.set_theme({"atom_radius": 1.0})
    assert scene.theme == before


def test_background_colour(scene):
    scene.set_background("#ff0000")
    assert scene.background == pytest.approx((1, 0, 0, 1))
    scene.set_theme("light")
    assert scene.background == pytest.approx(tuple(scene.theme["background"][k] for k in "rgba"))


def test_theme_names_resolve_in_the_core(scene):
    from atomdance import AtomDanceError
    ref = Scene()
    scene.set_theme("Tight-Light")
    ref.set_theme("tight_light")
    assert scene.theme == ref.theme
    scene.apply_theme("ccd-light")  # legacy alias
    ref.set_theme("ccd_fluorescence_on_white")
    assert scene.theme == ref.theme
    with pytest.raises(AtomDanceError):
        scene.set_theme("sepia")
    assert scene.theme == ref.theme
