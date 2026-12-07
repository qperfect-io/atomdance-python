# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Phase 2 wrapper features: builder-based styling, per-atom emission,
acceleration/jerk-limited moves, and InvalidId errors on stale ids."""


import pytest

import atomdance as ad
from helpers import live_value


def test_stale_setter_raises():
    s = ad.Scene()
    a = s.add_atom(0, 0)
    s.remove_atom(a)
    with pytest.raises(ad.AtomDanceError):
        s.set_atom_position(a, 1.0, 1.0)


def test_set_style_is_not_lossy():
    # Setting one field must not reset the others — the builder applies only
    # the fields you pass.
    s = ad.Scene()
    a = s.add_atom(0, 0)
    a.set_style(emission=0.3, color="#ff0000")
    a.set_style(glow=0.9)  # partial update; must succeed without clobbering

    style = live_value(s.snapshot().to_json(), "atoms")["style"]
    # The partial glow update kept the earlier emission and colour intact.
    assert style["glow"] == pytest.approx(0.9)
    assert style["emission"] == pytest.approx(0.3)
    assert style["color"]["r"] == pytest.approx(1.0)
    assert style["color"]["g"] == pytest.approx(0.0)
    assert style["color"]["b"] == pytest.approx(0.0)


def test_acceleration_and_jerk_budgeted_moves():
    s = ad.Scene()
    tw = s.add_tweezer(0, 0)
    seq = ad.Sequence(5.0)
    seq.move(tw, (5, 0), profile=ad.ConstantJerk(acceleration=4.0))
    seq.move(tw, (5, 5), profile=ad.ConstantJerk(jerk=2.0))
    seq.move(tw, (0, 0), profile=ad.ConstantJerk(velocity=3.0))
    assert seq.duration(s) > 0.0
