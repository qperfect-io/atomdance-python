# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Tests for the 2D Axes helper and the scale-bar helper."""

import pytest

from atomdance import Color, Scene


def test_length_scale_roundtrip():
    scene = Scene()
    assert scene.length_scale is None
    scene.length_scale = 1000.0  # 1 unit = 1 mm
    assert scene.length_scale == 1000.0
    scene.length_scale = None
    assert scene.length_scale is None


def test_add_axes_default_shape_count():
    # x-axis: 1 line + 6 ticks + 6 labels
    # y-axis: 1 line + 6 ticks + 5 labels (the zero is skipped at shared origin)
    # Total: 25 shapes.
    scene = Scene()
    scene.length_scale = 1.0
    ax = scene.add_axes(
        origin=(0, 0),
        x_length=10.0,
        y_length=10.0,
        major_spacing=2.0,
    )
    assert len(ax) == 25
    assert len(ax.shapes) == 25


def test_add_axes_rejects_zero_length():
    scene = Scene()
    before = scene.shape_count
    ax = scene.add_axes(origin=(0, 0), x_length=0.0, y_length=0.0,
                        major_spacing=1.0)
    assert len(ax) == 0
    assert scene.shape_count == before


def test_axes_set_xlabel_and_ylabel_adds_shapes():
    scene = Scene()
    ax = scene.add_axes(origin=(0, 0), x_length=4.0, y_length=4.0,
                        major_spacing=2.0)
    n_before = len(ax)
    ax.set_xlabel("x")
    assert len(ax) == n_before + 1
    ax.set_ylabel("y")
    assert len(ax) == n_before + 2
    ax.set_xlabel(None)
    ax.set_ylabel(None)
    assert len(ax) == n_before


def test_axes_set_xticks_replaces_tick_count():
    scene = Scene()
    ax = scene.add_axes(origin=(0, 0), x_length=10.0, y_length=10.0,
                        major_spacing=2.0)
    # Defaults: 1 + 6 + 6 (x) + 1 + 6 + 5 (y) = 25
    assert len(ax) == 25
    ax.set_xticks([0.0, 5.0, 10.0])   # world coords; 3 x-ticks + 3 labels
    # x: 1 + 3 + 3 = 7; y unchanged: 1 + 6 + 5 = 12.
    assert len(ax) == 19
    ax.set_yticks([0.0, 10.0])        # 2 y-ticks, zero still shared → 1 y-label
    # y: 1 + 2 + 1 = 4; x: 7 → total 11.
    assert len(ax) == 11


def test_axes_tick_labels_omit_unit_by_default():
    """Tick labels should be plain numbers; the axis title owns the unit."""
    scene = Scene()
    scene.length_scale = 1.0
    ax = scene.add_axes(origin=(0, 0), x_length=4.0, y_length=4.0,
                        major_spacing=2.0)
    # We don't have a way to read back label text via FFI, but we can
    # spot-check the formatter directly.
    assert ax._format_value(2.0, 2.0) == "2"
    assert ax._format_value(0.0, 2.0) == "0"


def test_axes_ticks_are_world_coordinates():
    """set_xticks([0, 5, 10]) should place ticks at world x = 0, 5, 10
    regardless of origin."""
    scene = Scene()
    ax = scene.add_axes(origin=(-2.0, -2.0),
                        x_length=14.0, y_length=14.0,
                        major_spacing=2.0)
    ax.set_xticks([0.0, 7.0, 14.0])
    assert ax._effective_positions("x") == [0.0, 7.0, 14.0]


def test_axes_set_xticklabels_and_yticklabels():
    scene = Scene()
    ax = scene.add_axes(origin=(0, 0), x_length=4.0, y_length=4.0,
                        major_spacing=2.0)
    ax.set_xticks([0.0, 2.0, 4.0])
    ax.set_xticklabels(["a", "b", "c"])
    ax.set_yticks([0.0, 2.0, 4.0])
    ax.set_yticklabels(["lo", "mid", "hi"])
    # x: 1 + 3 + 3, y: 1 + 3 + 2 (zero label skipped).  Total 13.
    assert len(ax) == 13

    # Mismatched length raises.
    try:
        ax.set_xticklabels(["only", "two"])
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError on mismatched x-tick label count")


def test_axes_theme_controls_default_colour():
    """When color/label_color/stroke_width are omitted, Axes picks them up
    from the most recently applied theme on the scene."""
    scene = Scene()
    scene.apply_theme("dark")
    ax = scene.add_axes(origin=(0, 0), x_length=4.0, y_length=4.0,
                        major_spacing=2.0)
    # Picked dark-theme colour (~near white).
    assert ax._color[0] > 0.5

    scene2 = Scene()
    scene2.apply_theme("light")
    ax2 = scene2.add_axes(origin=(0, 0), x_length=4.0, y_length=4.0,
                          major_spacing=2.0)
    # Light theme uses dark stroke/text.
    assert ax2._color[0] < 0.5


@pytest.mark.parametrize("theme, light, width", [
    ("dark", False, 0.04), ("light", True, 0.04),
    ("tight-light", True, 0.03), ("high_contrast_light", True, 0.04),
    ("ccd_fluorescence", False, 0.03), ("ccd_fluorescence_on_white", True, 0.03),
    ("ccd_fluorescence_negative", True, 0.03), ("ccd_emccd_negative", True, 0.03),
])
def test_axes_defaults_follow_every_theme_name(theme, light, width):
    scene = Scene()
    scene.apply_theme(theme)
    ax = scene.add_axes(origin=(0, 0), x_length=4.0, y_length=4.0, major_spacing=2.0)
    assert (ax._color[0] < 0.5) == light
    assert ax._stroke_width == pytest.approx(width)


def test_axes_defaults_follow_a_dict_theme():
    scene = Scene()
    scene.apply_theme("dark")
    theme = scene.theme
    theme["background"] = {"r": 1.0, "g": 1.0, "b": 1.0, "a": 1.0}
    scene.set_theme(theme)
    ax = scene.add_axes(origin=(0, 0), x_length=4.0, y_length=4.0, major_spacing=2.0)
    assert ax._color[0] < 0.5


def test_add_axes_box_frame_adds_sides_and_mirror_ticks():
    scene = Scene()
    l_ax = scene.add_axes(origin=(0, 0), x_length=10.0, y_length=10.0,
                          major_spacing=2.0)
    l_count = len(l_ax)

    box_ax = scene.add_axes(origin=(0, 0), x_length=10.0, y_length=10.0,
                            major_spacing=2.0, frame="box")
    # Box adds: 2 closing lines + 6 x-mirror ticks + 6 y-mirror ticks = 14.
    assert len(box_ax) == l_count + 14
    assert box_ax.frame == "box"


def test_add_axes_rejects_unknown_frame():
    scene = Scene()
    try:
        scene.add_axes(origin=(0, 0), x_length=4.0, y_length=4.0,
                       major_spacing=2.0, frame="circle")
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError on unknown frame")


def test_axes_set_frame_toggles_sides():
    scene = Scene()
    ax = scene.add_axes(origin=(0, 0), x_length=10.0, y_length=10.0,
                        major_spacing=2.0)
    n_l = len(ax)
    ax.set_frame("box")
    assert ax.frame == "box"
    assert len(ax) == n_l + 14
    ax.set_frame("L")
    assert ax.frame == "L"
    assert len(ax) == n_l


def test_add_scale_bar_is_stored():
    scene = Scene()
    bar = scene.add_scale_bar(center=(0, 0), length=10.0, color=Color.YELLOW)
    assert scene.scale_bar_count == 1
    bar.remove()
    assert scene.scale_bar_count == 0


def test_axes_keep_a_width_when_the_theme_grid_has_none():
    scene = Scene()
    theme = scene.theme
    theme["grid_width"] = 0.0
    scene.set_theme(theme)
    ax = scene.add_axes(origin=(0, 0), x_length=4.0, y_length=4.0, major_spacing=2.0)
    assert ax._stroke_width > 0
