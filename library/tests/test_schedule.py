# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Schedule primitives: physical moves, wait/dwell, and duration queries."""

import pytest

import atomdance as ad


def test_move_in_is_physical_and_timed(scene):
    a = scene.add_atom(0.0, 0.0)
    a.move_in(10.0, 0.0, duration=1.0)
    scene.advance(0.5)  # midpoint of a symmetric constant-jerk move
    assert a.position[0] == pytest.approx(5.0, abs=0.05)
    scene.advance(1.0)
    assert a.position[0] == pytest.approx(10.0, abs=0.01)


def test_sequence_wait_delays_then_resumes(scene):
    a = scene.add_atom(0.0, 0.0)
    seq = ad.Sequence()
    seq.move(a, 4.0, 0.0, profile=ad.Linear(v_max=10.0, duration=1.0))
    seq.wait(a, 2.0)
    seq.move(a, 8.0, 0.0, profile=ad.Linear(v_max=20.0, duration=1.0))
    # 1.0 move + 2.0 idle + 1.0 move = 4.0 total.
    assert seq.duration(scene) == pytest.approx(4.0, abs=1e-3)


def test_wait_all_is_a_timed_barrier(scene):
    a = scene.add_atom(0.0, 0.0)
    b = scene.add_atom(0.0, 0.0)
    seq = ad.Sequence()
    seq.move(a, 10.0, 0.0, profile=ad.Linear(v_max=10.0, duration=3.0))
    seq.move(b, 1.0, 0.0, profile=ad.Linear(v_max=10.0, duration=1.0))
    seq.wait_all(0.5)
    seq.move(b, 1.0, 5.0, profile=ad.Linear(v_max=20.0, duration=1.0))
    # frontier (3.0) + dwell (0.5) + final move (1.0) = 4.5
    assert seq.duration(scene) == pytest.approx(4.5, abs=1e-3)


def test_move_duration_query_is_pure():
    # No scene needed: constant-jerk velocity budget gives T = 1.5 * distance / v_peak.
    assert ad.move_duration(10.0, ad.ConstantJerk(velocity=5.0)) == pytest.approx(3.0, abs=1e-4)
    assert ad.move_duration(10.0, ad.ConstantJerk(acceleration=5.0)) > 0.0
    assert ad.move_duration(10.0, ad.Linear(v_max=5.0)) == pytest.approx(2.0, abs=1e-4)
