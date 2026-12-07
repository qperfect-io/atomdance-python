# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""First-class (stored) zone objects via the FFI."""

from atomdance import Scene, ZoneRole


def test_add_zone_grid_creates_traps_and_persists():
    scene = Scene()
    z = scene.add_zone_grid((0.0, 0.0), (4.0, 2.0), cols=3, rows=2, name="storage")
    assert scene.zone_count == 1
    assert z.trap_count == 6
    assert z.cols == 3 and z.rows == 2

    # Survives a snapshot/restore round trip.
    snap = scene.snapshot()
    s2 = Scene()
    s2.restore(snap)
    assert s2.zone_count == 1


def test_zone_name_roundtrip_keeps_traps():
    scene = Scene()
    z = scene.add_zone_grid((0.0, 0.0), (4.0, 4.0), cols=2, rows=2, name="storage")
    assert z.name == "storage"
    z.name = "readout"
    assert z.name == "readout"
    # Editing a zone never changes its (independent) traps.
    assert z.trap_count == 4


def test_zone_role_roundtrip():
    scene = Scene()
    z = scene.add_zone_grid((0.0, 0.0), (2.0, 2.0), cols=2, rows=2)
    assert z.role is None
    z.role = ZoneRole.ENTANGLING
    assert z.role == ZoneRole.ENTANGLING
    z.role = None
    assert z.role is None


def test_zone_remove():
    scene = Scene()
    z = scene.add_zone_grid((0.0, 0.0), (2.0, 2.0), cols=2, rows=2)
    z.remove()
    assert scene.zone_count == 0


def test_zone_from_traps():
    scene = Scene()
    t0 = scene.add_trap((0.0, 0.0))
    t1 = scene.add_trap((2.0, 0.0))
    z = scene.add_zone_from_traps([t0, t1], name="readout")
    assert z.trap_count == 2
    assert scene.zone_count == 1
