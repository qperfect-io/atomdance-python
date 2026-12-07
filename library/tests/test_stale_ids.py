"""Calls on removed objects and spawned handles raise instead of doing nothing."""

import pytest

import atomdance as ad


def _stale(obj):
    obj.remove()
    return obj


def test_removed_objects_raise(scene):
    t = scene.add_trap(0, 0)
    objects = {
        "aod": scene.add_aod([0.0], [0.0]),
        "gate": scene.add_gate("CZ"),
        "group": scene.create_group([scene.add_atom(0, 0)]),
        "role": scene.add_role("data"),
        "axis": scene.add_axis((0, 0)),
        "scale_bar": scene.add_scale_bar((0, 0), 1.0),
        "grid": scene.add_grid((0, 0), 2, 2, 1.0),
        "waypoint": scene.add_waypoint((0, 0)),
        "zone": scene.add_zone_from_traps([t]),
    }
    for name, obj in objects.items():
        _stale(obj)
        with pytest.raises(ad.AtomDanceError) as e:
            obj.remove()
        assert e.value.status == ad.AtomDanceStatus.INVALID_ID, name
        if name in ("axis", "scale_bar", "grid", "waypoint", "zone"):
            with pytest.raises(ad.AtomDanceError):
                obj.set_color("#ff0000")


def test_stale_object_setters_raise(scene):
    aod = _stale(scene.add_aod([0.0], [0.0]))
    gate = _stale(scene.add_gate("CZ"))
    wp = _stale(scene.add_waypoint((0, 0)))
    for call in (lambda: aod.set_color("#fff"), lambda: aod.set_enabled(True),
                 lambda: gate.set_name("X"), lambda: wp.set_radius(0.1)):
        with pytest.raises(ad.AtomDanceError):
            call()


def test_stale_label_raises(scene):
    a = scene.add_atom(0, 0)
    a2 = ad.Atom(scene, a._id)
    a.remove()
    with pytest.raises(ad.AtomDanceError):
        a2.set_label("q0")


def test_spawned_handles_raise_in_scene_calls(scene):
    sa = scene.spawn_atom_at(0.0, 0.0)
    t = scene.add_trap(0, 0)
    for call in (lambda: scene.herald([sa]), lambda: scene.create_group([sa]),
                 lambda: scene.add_zone_from_traps([sa])):
        with pytest.raises(ad.SpawnedHandleError):
            call()
    group = scene.create_group([t])
    with pytest.raises(ad.SpawnedHandleError):
        group.add(sa)


def test_select_rejects_shapes(scene):
    shape = scene.add_circle(0, 0)
    with pytest.raises(TypeError):
        scene.select(shape)


def test_removed_shape_setters_raise(scene):
    sh = scene.add_circle(0, 0)
    sh.remove()
    for call in (lambda: sh.set_fill("#f00"), lambda: sh.set_stroke(None),
                 lambda: sh.set_opacity(0.5), lambda: sh.set_visibility(False)):
        with pytest.raises(ad.AtomDanceError):
            call()


def test_group_membership_misses_are_ignored(scene):
    a = scene.add_atom(0, 0)
    group = scene.create_group([a])
    group.add(a)  # duplicate
    group.remove_member(scene.add_atom(1, 0))  # not a member


def test_stale_group_calls_raise(scene):
    a = scene.add_atom(0, 0)
    group = _stale(scene.create_group([scene.add_atom(1, 0)]))
    for call in (lambda: group.add(a), lambda: group.remove_member(a),
                 lambda: group.set_anchor(a), lambda: group.move_in((1, 0), duration=1.0),
                 lambda: group.turn_on(), lambda: group.turn_off(), lambda: group.pickup()):
        with pytest.raises(ad.AtomDanceError) as e:
            call()
        assert e.value.status == ad.AtomDanceStatus.INVALID_ID


def test_group_cycle_and_foreign_anchor_raise(scene):
    a, b = scene.add_atom(0, 0), scene.add_atom(1, 0)
    inner = scene.create_group([a])
    outer = scene.create_group([inner])
    with pytest.raises(ad.AtomDanceError) as e:
        inner.add(outer)
    assert e.value.status == ad.AtomDanceStatus.INVALID_ARG
    with pytest.raises(ad.AtomDanceError) as e:
        inner.set_anchor(b)
    assert e.value.status == ad.AtomDanceStatus.INVALID_ARG
