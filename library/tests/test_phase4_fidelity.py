# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Phase 4 fidelity features: velocity-continuous path moves, AOD tone-crossing
validation, and zone roles + atoms_inside."""

import pytest

import atomdance as ad


def test_path_move_passes_through_waypoint_without_stopping():
    s = ad.Scene()
    tw = s.add_tweezer(0.0, 0.0)
    seq = ad.Sequence(max_velocity=5.0)
    seq.move_path(tw, [(4, 0), (4, 4)])
    s.append(seq)

    # Total duration: advance in fine steps, record the tweezer path.
    positions = []
    for _ in range(400):
        positions.append(tw.position)
        if not s.is_animating:
            break
        s.advance(0.02)
    positions.append(tw.position)

    assert tw.position == pytest.approx((4.0, 4.0, 0.0), abs=1e-2), tw.position
    nearest = min(((p[0] - 4.0) ** 2 + p[1] ** 2) ** 0.5 for p in positions)
    assert nearest < 0.15, f"closest approach to corner {nearest}"


def test_path_move_carries_held_atom():
    s = ad.Scene()
    tw = s.add_tweezer(0.0, 0.0)
    a = s.add_atom(0.0, 0.0)
    seq = ad.Sequence(max_velocity=5.0)
    seq.bind(a, tw)
    seq.move_path(tw, [(3, 0), (3, 3)])
    s.append(seq)
    for _ in range(500):
        if not s.is_animating:
            break
        s.advance(0.02)
    assert a.position == pytest.approx((3.0, 3.0, 0.0), abs=1e-2), a.position


def test_zone_role_and_atoms_inside():
    s = ad.Scene()
    zone = s.add_zone_grid((0.0, 0.0), (4.0, 4.0), 2, 2)
    assert zone.role is None
    zone.role = ad.ZoneRole.READOUT
    assert zone.role == ad.ZoneRole.READOUT

    inside = s.add_atom(2.0, 2.0)
    s.add_atom(50.0, 50.0)  # far outside
    found = zone.atoms_inside()
    ids = {int(a) for a in found}
    assert int(inside) in ids
    assert len(ids) == 1
