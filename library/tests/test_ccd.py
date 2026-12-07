# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Tests for the fluorescence camera draw mode (`set_ccd`, `ccd_params`, `set_schematic`)."""

from __future__ import annotations

import math
import statistics

import pytest

from atomdance import (
    AtomDanceError,
    CcdBackground,
    CcdForeground,
    CcdParams,
    Scene,
    Sensor,
)
from helpers import render_on_black


# Param construction & defaults

def test_ccdparams_defaults_describe_rb_on_qcmos():
    p = CcdParams()
    assert p.wavelength == pytest.approx(0.780)
    assert p.numerical_aperture == pytest.approx(0.5)
    assert p.psf_sigma is None
    assert p.aberrations == (0.0,) * 8
    assert p.sensor == Sensor.CMOS
    assert p.read_noise == pytest.approx(0.3)
    assert p.white_level == 0.0
    assert p.seed == 0
    assert p.background == CcdBackground.BLACK
    assert p.foreground == CcdForeground.GREEN
    assert p.show_traps is False
    assert p.invert_colors is False


def test_photon_budget():
    p = CcdParams()
    # (1 − cos 30°) / 2 for NA 0.5
    assert p.collection_efficiency == pytest.approx(0.066987, rel=1e-4)
    assert p.photoelectrons_per_atom == pytest.approx(1e6 * 0.02 * 0.066987 * 0.5 * 0.55, rel=1e-4)
    assert p.pixel_size == pytest.approx(4.6 / 15)


def test_emccd_preset():
    p = CcdParams.emccd(exposure=0.05)
    assert p.sensor == Sensor.EMCCD
    assert p.em_gain == pytest.approx(300.0)
    assert p.pixel_size == pytest.approx(0.4)
    assert p.exposure == pytest.approx(0.05)


def test_ccdparams_string_enums():
    p = CcdParams(background="white", foreground="cyan", sensor="emccd")
    assert p.background == CcdBackground.WHITE
    assert p.foreground == CcdForeground.CYAN
    assert p.sensor == Sensor.EMCCD


def test_aberrations_pad_to_eight_and_reject_more():
    assert CcdParams(aberrations=(0.1, 0.2)).aberrations == (0.1, 0.2) + (0.0,) * 6
    with pytest.raises(ValueError):
        CcdParams(aberrations=(0.0,) * 9)


# Scene draw-mode round-trip

def test_scene_starts_in_schematic_mode():
    s = Scene()
    assert s.is_ccd is False
    assert s.ccd_params() is None


def test_set_ccd_then_get_round_trip():
    s = Scene()
    applied = s.set_ccd(
        wavelength=0.852, numerical_aperture=0.55, magnification=40.0,
        transmission=0.3, aberrations=(0.0, 0.05, 0.0, 0.1), focus_z=1.5,
        scattering_rate=2e5, exposure=0.08, sensor="emccd", em_gain=500.0,
        pixel_pitch=13.0, quantum_efficiency=0.4, read_noise=40.0,
        background_level=3.0, well_depth=9000.0, white_level=120.0,
        seed=99, foreground="cyan", show_traps=True, invert_colors=True,
    )
    assert s.is_ccd is True
    got = s.ccd_params()
    for field in CcdParams.__slots__:
        want = getattr(applied, field)
        if isinstance(want, float):
            assert getattr(got, field) == pytest.approx(want, rel=1e-6), field
        elif isinstance(want, tuple):
            assert getattr(got, field) == pytest.approx(want, rel=1e-6), field
        else:
            assert getattr(got, field) == want, field


def test_gaussian_psf_round_trips():
    s = Scene()
    s.set_ccd(psf_sigma=0.7)
    assert s.ccd_params().psf_sigma == pytest.approx(0.7)
    s.set_ccd()
    assert s.ccd_params().psf_sigma is None


def test_set_ccd_kwargs_override_params_argument():
    s = Scene()
    p = CcdParams(exposure=0.01)
    s.set_ccd(p, exposure=0.03)
    assert s.ccd_params().exposure == pytest.approx(0.03)


def test_set_ccd_rejects_unknown_field():
    s = Scene()
    with pytest.raises(TypeError, match="unknown CcdParams field"):
        s.set_ccd(atom_brightness=1.0)


def test_set_schematic_clears_ccd():
    s = Scene()
    s.set_ccd()
    assert s.is_ccd
    s.set_schematic()
    assert s.is_ccd is False
    assert s.ccd_params() is None


# Rendering

def _channel(buf: bytes, width: int, height: int, c: int = 1) -> list[int]:
    return [buf[(y * width + x) * 4 + c] for y in range(height) for x in range(width)]


def test_render_to_buffer_in_ccd_mode_runs():
    s = Scene()
    s.add_atom(0.0, 0.0)
    s.set_ccd(seed=12345)
    buf = s.render_to_buffer(width=128, height=96, background=(0, 0, 0, 1))
    assert len(buf) == 128 * 96 * 4


def test_ccd_seed_zero_is_animated():
    s = Scene()
    s.set_ccd(seed=0, background_level=50)
    assert render_on_black(s) != render_on_black(s), "seed=0 must produce a different frame each call"


def test_ccd_fixed_seed_is_reproducible():
    s = Scene()
    s.set_ccd(seed=4242, background_level=50)
    assert render_on_black(s) == render_on_black(s)


def test_counts_map_linearly_to_display_bytes():
    """A flat background of λ e⁻ shown with white level W reads λ/W·255 on
    average: the display is linear, with no gamma curve."""
    s = Scene()
    s.set_ccd(seed=1, background_level=100.0, read_noise=0.0, white_level=400.0)
    g = _channel(render_on_black(s, 128), 128, 128)
    assert statistics.mean(g) == pytest.approx(255 * 100 / 400, rel=0.03)


def test_emccd_doubles_shot_noise():
    """Same mean signal, twice the variance: the EMCCD excess noise factor."""
    def variance(sensor: str) -> float:
        s = Scene()
        s.set_ccd(seed=11, background_level=50.0, read_noise=0.0, em_gain=1000.0,
                  sensor=sensor, white_level=255.0)
        return statistics.pvariance(_channel(render_on_black(s, 128), 128, 128))
    assert variance("emccd") / variance("cmos") == pytest.approx(2.0, rel=0.1)


def test_well_depth_saturates():
    s = Scene()
    s.add_atom(0.0, 0.0)
    s.set_ccd(seed=7, exposure=1.0, well_depth=200.0, white_level=200.0)
    assert max(_channel(render_on_black(s), 64, 64)) == 255


def test_defocus_dims_the_peak():
    def peak(z: float) -> int:
        s = Scene()
        s.add_atom(0.0, 0.0, z)
        s.set_ccd(seed=3, read_noise=0.0, background_level=0.0, white_level=60.0)
        return max(_channel(render_on_black(s, 96), 96, 96))
    assert peak(0.0) > peak(3.0)


def test_show_traps_overlay_is_visible():
    s = Scene()
    s.add_trap(0.0, 0.0)
    s.set_ccd(seed=42, show_traps=False)
    no_overlay = render_on_black(s)
    s.set_ccd(seed=42, show_traps=True)
    assert no_overlay != render_on_black(s)


def test_subpixel_atom_position_changes_image():
    s = Scene()
    atom = s.add_atom(0.0, 0.0)
    s.set_ccd(seed=99, read_noise=0.0)
    a = render_on_black(s, 128)
    atom.set_position(0.1 * s.ccd_params().pixel_size, 0.0)
    assert a != render_on_black(s, 128), "sub-pixel shift must alter the image"


def test_invert_colors_is_the_byte_negative():
    base = Scene()
    base.add_atom(0.0, 0.0)
    base.set_ccd(seed=4242)
    a = render_on_black(base)
    base.set_ccd(seed=4242, invert_colors=True)
    b = render_on_black(base)
    for i in range(0, len(a), 4):
        for c in range(3):
            assert a[i + c] + b[i + c] == 255
        assert a[i + 3] == b[i + 3] == 255


# Themes

@pytest.mark.parametrize(
    "theme_name,background,invert",
    [
        ("ccd_fluorescence", CcdBackground.BLACK, False),
        ("ccd_fluorescence_on_white", CcdBackground.WHITE, False),
        ("ccd_fluorescence_negative", CcdBackground.BLACK, True),
        ("ccd_dark", CcdBackground.BLACK, False),
        ("ccd_light", CcdBackground.WHITE, False),
        ("ccd_fluorescence_inverted", CcdBackground.WHITE, False),
        ("ccd_emccd", CcdBackground.BLACK, False),
        ("ccd_emccd_on_white", CcdBackground.WHITE, False),
        ("ccd_emccd_negative", CcdBackground.BLACK, True),
    ],
)
def test_ccd_themes(theme_name, background, invert):
    s = Scene()
    s.add_atom(0.0, 0.0)
    s.set_theme(theme_name)
    p = s.ccd_params()
    assert p is not None
    assert p.background == background
    assert p.invert_colors is invert
    # The atom shows up against the field on some channel.
    s.set_ccd(p, seed=1)
    buf = render_on_black(s)
    assert any(
        max(abs(v - statistics.median(ch)) for v in ch) > 20
        for ch in (_channel(buf, 64, 64, c) for c in range(3))
    )


def test_ccd_emccd_theme_uses_the_emccd_camera():
    s = Scene()
    s.set_theme("ccd_emccd")
    p = s.ccd_params()
    want = CcdParams.emccd()
    assert p.sensor == Sensor.EMCCD
    assert p.em_gain == pytest.approx(want.em_gain)
    assert p.pixel_size == pytest.approx(want.pixel_size)


def test_absorption_theme_is_gone():
    with pytest.raises(AtomDanceError):
        Scene().set_theme("ccd_absorption")


def test_invalid_values_do_not_crash():
    s = Scene()
    s.add_atom(0.0, 0.0)
    s.set_ccd(well_depth=0.0, numerical_aperture=2.0, magnification=0.0, quantum_efficiency=-1.0)
    buf = render_on_black(s, 32)
    assert len(buf) == 32 * 32 * 4
    assert not any(math.isnan(v) for v in buf)
