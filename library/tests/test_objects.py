"""First-class standard objects: stored Axis / ScaleBar / Grid."""

import atomdance as ad


def test_axis_create_edit_remove_persist():
    s = ad.Scene()
    ax = s.add_axis((0.0, 0.0), kind=ad.AxisKind.CORNER, width=5.0, height=4.0, spacing=1.0)
    assert s.axis_count == 1
    ax.set_color("#00ff00").set_spacing(0.5)
    # Round-trips through a snapshot (the object + its backing shapes persist).
    s2 = ad.Scene()
    s2.restore(s.snapshot())
    assert s2.axis_count == 1
    ax.remove()
    assert s.axis_count == 0


def test_scale_bar_create_edit_remove():
    s = ad.Scene()
    bar = s.add_scale_bar((1.0, 1.0), 3.0, color="#ff8800")
    assert s.scale_bar_count == 1
    bar.set_length(2.0).set_color((1.0, 1.0, 1.0, 1.0))
    bar.remove()
    assert s.scale_bar_count == 0


def test_grid_create_remove():
    s = ad.Scene()
    g = s.add_grid((0.0, 0.0), 4, 3, 1.0)
    assert s.grid_count == 1
    g.set_color((0.5, 0.5, 0.5, 0.5))
    g.remove()
    assert s.grid_count == 0


def test_waypoint_create_edit_remove_persist():
    s = ad.Scene()
    wp = s.add_waypoint((2.0, 1.0), "A", color="#ff0000", radius=0.1)
    bare = s.add_waypoint((0.0, 0.0))  # a nameless dot
    assert s.waypoint_count == 2
    wp.set_label("start").set_color((1.0, 1.0, 1.0, 1.0)).set_position(3.0, 3.0).set_radius(0.05)
    # Round-trips through a snapshot (the object + its backing shapes persist).
    s2 = ad.Scene()
    s2.restore(s.snapshot())
    assert s2.waypoint_count == 2
    wp.remove()
    bare.remove()
    assert s.waypoint_count == 0


def test_stored_object_identity():
    s = ad.Scene()
    t = s.add_trap(0, 0)
    for obj in (s.add_axis((0.0, 0.0)), s.add_scale_bar((0.0, 0.0), 1.0),
                s.add_grid((0.0, 0.0), 2, 2, 1.0), s.add_waypoint((0.0, 0.0)),
                s.add_zone_from_traps([t])):
        twin = type(obj)(s, obj.id)
        assert twin == obj and hash(twin) == hash(obj)
        assert int(obj) == obj.id
        assert len({obj, twin}) == 1


def test_handles_of_different_types_differ():
    s = ad.Scene()
    t, a = s.add_trap(0, 0), s.add_atom(0, 0)
    assert int(t) == int(a)  # both are the first key of their slotmap
    assert t != a
    assert ad.Trap(s, int(t)) == t
