"""Tests for Sequence and timeline workflows."""

import pytest

import atomdance as ad
from atomdance import Sequence, ConstantJerk, Linear


def test_sequence_creation():
    """Sequence() and Sequence(max_velocity=10.0)."""
    seq1 = Sequence()
    assert "Sequence" in repr(seq1)

    seq2 = Sequence(max_velocity=10.0)
    assert "Sequence" in repr(seq2)


def test_sequence_pickup_move_drop(scene):
    """Full workflow: create tweezer+atom, pickup, move, drop, play."""
    tw = scene.add_tweezer(0.0, 0.0)
    atom = scene.add_atom(tw)

    seq = Sequence(max_velocity=5.0)
    seq.bind(atom, tw)
    seq.move(tw, 5.0, 0.0)
    seq.release(tw)

    ok = scene.append(seq)
    assert ok is scene
    assert scene.has_timeline is True


def test_sequence_barrier(scene):
    """Pickup two atoms, move, barrier, move again, play."""
    tw1 = scene.add_tweezer(0.0, 0.0)
    tw2 = scene.add_tweezer(0.0, 2.0)
    a1 = scene.add_atom(tw1)
    a2 = scene.add_atom(tw2)

    seq = Sequence(max_velocity=5.0)
    seq.bind(a1, tw1)
    seq.bind(a2, tw2)
    seq.move(tw1, 3.0, 0.0)
    seq.move(tw2, 3.0, 2.0)
    seq.barrier()
    seq.move(tw1, 6.0, 0.0)
    seq.move(tw2, 6.0, 2.0)
    seq.release(tw1)
    seq.release(tw2)

    ok = scene.append(seq)
    assert ok is scene


def test_sequence_selective_barrier(scene):
    """A subset barrier delays only its members; the one-way form spares the
    signallers."""
    a = scene.add_atom(0.0, 0.0)
    b = scene.add_atom(0.0, 2.0)

    # `a` moves 10 units, `b` 1: syncing the pair costs `a`'s full move.
    seq = Sequence(max_velocity=5.0)
    seq.move(a, 10.0, 0.0)
    seq.move(b, 1.0, 2.0)
    seq.barrier([a, b])
    seq.move(b, 1.0, 3.0)
    synced = seq.duration(scene)

    # Same moves, no barrier: `b`'s second move overlaps `a`'s first.
    loose = Sequence(max_velocity=5.0)
    loose.move(a, 10.0, 0.0)
    loose.move(b, 1.0, 2.0)
    loose.move(b, 1.0, 3.0)
    assert synced > loose.duration(scene)

    # One-way: `b` waits for `a`, `a` is not held up, so the total is unchanged.
    one_way = Sequence(max_velocity=5.0)
    one_way.move(a, 10.0, 0.0)
    one_way.barrier([b], [a])
    one_way.move(b, 1.0, 2.0)
    assert one_way.duration(scene) > loose.duration(scene)

    assert scene.append(seq) is scene


def test_sequence_place_atom(scene):
    """place_atom instant positioning."""
    atom = scene.add_atom(0.0, 0.0)

    seq = Sequence()
    seq.teleport(atom, 5.0, 5.0)

    ok = scene.append(seq)
    assert ok is scene


def test_sequence_teleport_tweezer(scene):
    """teleport_tweezer."""
    tw = scene.add_tweezer(0.0, 0.0)

    seq = Sequence()
    seq.teleport(tw, 10.0, 10.0)

    ok = scene.append(seq)
    assert ok is scene


def test_sequence_move_atom_direct(scene):
    """move_atom."""
    atom = scene.add_atom(0.0, 0.0)

    seq = Sequence(max_velocity=5.0)
    seq.move(atom, 5.0, 5.0)

    ok = scene.append(seq)
    assert ok is scene


def test_sequence_move_trap_direct(scene):
    """move_trap."""
    tw = scene.add_tweezer(0.0, 0.0)

    seq = Sequence(max_velocity=5.0)
    seq.move(tw, 5.0, 5.0)

    ok = scene.append(seq)
    assert ok is scene


def test_sequence_move_to_lands_on_target(scene):
    """move_to goes to an absolute position; move goes by a delta."""
    tw = scene.add_tweezer(1.0, 0.0)
    atom = scene.add_atom(1.0, 0.0)

    seq = Sequence(max_velocity=5.0)
    seq.bind(atom, tw)
    seq.move(tw, 4.0, 0.0)  # by +4: tweezer and atom at (5, 0)
    seq.move_to(tw, (2.0, 3.0), profile=Linear(v_max=10.0, duration=1.0))
    seq.release(tw)
    seq.move_to(atom, 2.0, 3.0)  # already there: a zero-length move
    seq.move_to(tw, 0.0, 0.0)  # back to the origin, empty

    scene.append(seq)
    scene.seek(scene.timeline_duration)
    assert scene.get_atom_position(atom) == pytest.approx((2.0, 3.0, 0.0), abs=1e-3)
    assert tw.position == pytest.approx((0.0, 0.0, 0.0), abs=1e-3)


def test_sequence_move_to_after_smart_pickup_raises(scene):
    """An atom position decided at playback cannot be targeted with move_to."""
    tw = scene.add_tweezer(0.0, 0.0)
    atom = scene.add_atom(0.0, 0.0)

    seq = Sequence(max_velocity=5.0)
    seq.pickup(tw)
    seq.move(tw, 3.0, 0.0)
    seq.release(tw)
    seq.move_to(atom, 0.0, 2.0)
    with pytest.raises(ad.AtomDanceError):
        scene.append(seq)


def test_sequence_move_atom_acceleration_bound(scene):
    """An acceleration-bounded atom move derives a different duration than a
    velocity-bounded one over the same distance."""
    atom = scene.add_atom(0.0, 0.0)

    by_velocity = Sequence(max_velocity=10.0)
    by_velocity.move(atom, 8.0, 0.0, profile=ad.ConstantJerk(velocity=10.0))

    by_acceleration = Sequence(max_velocity=10.0)
    by_acceleration.move(atom, 8.0, 0.0, profile=ad.ConstantJerk(acceleration=20.0))

    assert by_velocity.duration(scene) != by_acceleration.duration(scene)


def test_sequence_set_color(scene):
    """set_color during sequence."""
    atom = scene.add_atom(0.0, 0.0)

    seq = Sequence()
    seq.animate_color(atom, 1.0, 0.0, 0.0, 1.0, duration=0.5)

    ok = scene.append(seq)
    assert ok is scene


def test_timeline_play(scene):
    """play() returns True."""
    tw = scene.add_tweezer(0.0, 0.0)
    atom = scene.add_atom(tw)

    seq = Sequence(max_velocity=5.0)
    seq.bind(atom, tw)
    seq.move(tw, 5.0, 0.0)
    seq.release(tw)

    result = scene.append(seq)
    assert result is scene


def test_timeline_properties(scene):
    """After play, has_timeline==True, timeline_duration>0."""
    tw = scene.add_tweezer(0.0, 0.0)
    atom = scene.add_atom(tw)

    seq = Sequence(max_velocity=5.0)
    seq.bind(atom, tw)
    seq.move(tw, 5.0, 0.0)
    seq.release(tw)

    scene.append(seq)
    assert scene.has_timeline is True
    assert scene.timeline_duration > 0.0


def test_timeline_cursor(scene):
    """Headless cursor control: advance and seek.

    Transport (pause/resume/speed) lives on the Viewer window, not the headless
    scene, so it is exercised in viewer tests. Headless drives the cursor with
    advance (playback step) and seek (scrub).
    """
    tw = scene.add_tweezer(0.0, 0.0)
    atom = scene.add_atom(tw)

    seq = Sequence(max_velocity=5.0)
    seq.bind(atom, tw)
    seq.move(tw, 5.0, 0.0)
    seq.release(tw)

    scene.append(seq)
    scene.advance(0.1)
    assert scene.cursor > 0.0
    scene.seek(0.0)
    assert scene.cursor == 0.0


def test_timeline_reset(scene):
    """reset_playback."""
    tw = scene.add_tweezer(0.0, 0.0)
    atom = scene.add_atom(tw)

    seq = Sequence(max_velocity=5.0)
    seq.bind(atom, tw)
    seq.move(tw, 5.0, 0.0)
    seq.release(tw)

    scene.append(seq)
    scene.reset_playback()
    assert scene.has_timeline is False


def test_timeline_advance(scene):
    """Advancing the cursor steps playback (speed is a Viewer concern)."""
    tw = scene.add_tweezer(0.0, 0.0)
    atom = scene.add_atom(tw)

    seq = Sequence(max_velocity=5.0)
    seq.bind(atom, tw)
    seq.move(tw, 5.0, 0.0)
    seq.release(tw)

    scene.append(seq)
    scene.advance(0.1)
    scene.advance(0.1)
    assert scene.cursor > 0.0


def test_timeline_progress(scene):
    """After play and tick, progress > 0."""
    tw = scene.add_tweezer(0.0, 0.0)
    atom = scene.add_atom(tw)

    seq = Sequence(max_velocity=5.0)
    seq.bind(atom, tw)
    seq.move(tw, 5.0, 0.0)
    seq.release(tw)

    scene.append(seq)
    scene.advance(0.5)
    assert scene.timeline_progress > 0.0


def test_sequence_motion_profile(scene):
    """set_default_profile with different profiles."""
    tw = scene.add_tweezer(0.0, 0.0)
    atom = scene.add_atom(tw)

    seq = Sequence(max_velocity=5.0)
    seq.set_default_profile(ConstantJerk(velocity=5.0))
    seq.bind(atom, tw)
    seq.move(tw, 5.0, 0.0)
    seq.release(tw)

    ok = scene.append(seq)
    assert ok is scene

    scene.reset_playback()
    seq2 = Sequence(max_velocity=5.0)
    seq2.set_default_profile(Linear(v_max=5.0))
    seq2.bind(atom, tw)
    seq2.move(tw, 0.0, 0.0)
    seq2.release(tw)

    ok2 = scene.append(seq2)
    assert ok2 is scene


def test_pinned_duration_too_fast_raises(scene):
    """A pinned duration that demands a velocity above the profile budget is
    rejected at play/compile time with a clear CompileFailure."""
    atom = scene.add_atom(0.0, 0.0)
    seq = Sequence(max_velocity=5.0)
    # 5 units in 0.1 s needs v ≈ 50 ≫ the 1.0 velocity budget.
    seq.move(atom, 5.0, 0.0, profile=Linear(v_max=1.0, duration=0.1))
    with pytest.raises(ad.AtomDanceError) as exc:
        seq.duration(scene)
    assert "infeasible" in exc.value.message


def test_pinned_duration_feasible_plays(scene):
    """A pinned duration the budget can satisfy is honoured exactly."""
    atom = scene.add_atom(0.0, 0.0)
    seq = Sequence(max_velocity=5.0)
    seq.move(atom, 5.0, 0.0, profile=Linear(v_max=10.0, duration=2.0))
    assert seq.duration(scene) == pytest.approx(2.0, abs=1e-3)
    scene.append(seq)


def test_budget_driven_move_works(scene):
    """A budget-driven ConstantJerk move derives its own duration and plays."""
    atom = scene.add_atom(0.0, 0.0)
    seq = Sequence(max_velocity=5.0)
    seq.move(atom, 5.0, 0.0, profile=ConstantJerk(velocity=5.0))
    assert seq.duration(scene) > 0.0
    scene.append(seq)


def test_spawn_atom_materializes_during_playback(scene):
    from atomdance import Sequence

    seq = Sequence(max_velocity=5.0)
    sa = seq.spawn_atom((0, 0))
    seq.move(sa, (3, 0))

    assert len(list(scene.atoms())) == 0
    scene.append(seq)
    scene.advance(0.001)  # cross Spawn@0
    assert len(list(scene.atoms())) == 1

    scene.advance(10.0)  # run to completion
    atoms = list(scene.atoms())
    assert len(atoms) == 1
    handle = atoms[0]; pos = handle.position
    assert abs(pos[0] - 3.0) < 0.05


def test_spawn_despawn_cycle_bounded(scene):
    from atomdance import Sequence

    seq = Sequence(max_velocity=5.0)
    for i in range(20):
        sa = seq.spawn_atom((i, 0))
        seq.move(sa, (i + 0.1, 0))
        seq.despawn(sa)
        seq.barrier()

    scene.append(seq)
    dur = scene.timeline_duration
    steps = 200
    dt = dur / steps
    max_seen = 0
    for _ in range(steps):
        scene.advance(dt)
        n = len(list(scene.atoms()))
        if n > max_seen:
            max_seen = n
    assert max_seen <= 1
    scene.advance(0.1)
    assert len(list(scene.atoms())) == 0


def test_despawn_scene_owned_hides(scene):
    from atomdance import Sequence

    a = scene.add_atom((0, 0))
    s = scene.add_rect(0, 0, 1, 1)
    seq = Sequence(max_velocity=5.0)
    seq.wait_all(1.0)
    seq.despawn(a, fade=0.5)
    seq.despawn(s)
    scene.append(seq)
    scene.seek(1.25)
    assert a.visible  # mid-fade
    scene.seek(2.0)
    assert not a.visible
    assert scene.atom_count == 1
    scene.seek(0.5)
    assert a.visible


def test_sequence_spawn_takes_full_style(scene):
    import json
    from atomdance import Sequence

    role = scene.add_role("ancilla", color="#f93")
    seq = Sequence(max_velocity=5.0)
    sa = seq.spawn_atom((0, 0), role=role, label="a1", border_color="#fff", border_width=0.05)
    seq.spawn_trap((1, 0), label="tw", glow=0.3)
    seq.spawn_shape_text(0, 2, text="step 1")
    seq.spawn_shape_arrow((0, 0), (1, 0))
    seq.spawn_shape_polygon([(0, 0), (1, 0), (0, 1)])
    seq.spawn_shape_line([(0, 0), (1, 1)])
    seq.move(sa, (1, 0))
    scene.append(seq)
    scene.seek(0.0)
    frame = json.loads(scene.snapshot().to_json())
    text = json.dumps(frame)
    assert '"a1"' in text and '"tw"' in text and '"step 1"' in text
    assert scene.atom_count == 1 and scene.trap_count == 1


def test_hide_show_scene_atom(scene):
    from atomdance import Sequence

    a = scene.add_atom((0, 0))
    assert a.visible
    seq = Sequence(max_velocity=5.0)
    seq.set_visibility(a, False)
    seq.animate_color(a, (1, 0, 0, 1), duration=1.0)
    seq.set_visibility(a, True)

    scene.append(seq)
    scene.advance(0.5)  # past Hide, before Show
    assert not a.visible

    scene.advance(2.0)  # past Show
    assert a.visible


def test_play_appends_and_continues(scene):
    """A second play() appends, seeded from the first segment's end-state."""
    tw = scene.add_tweezer(0.0, 0.0)
    s1 = Sequence(max_velocity=5.0)
    s1.move(tw, 5.0, 0.0)
    scene.append(s1)
    d1 = scene.timeline_duration

    s2 = Sequence(max_velocity=5.0)
    s2.move(tw, 0.0, 5.0)  # relative: (5,0) -> (5,5)
    scene.append(s2)
    assert scene.timeline_duration > d1, "append extends the session timeline"

    scene.seek(scene.timeline_duration)  # append leaves the cursor put; go to the end
    pos = tw.position
    assert abs(pos[0] - 5.0) < 0.05 and abs(pos[1] - 5.0) < 0.05, pos


def test_commit_and_cursor(scene):
    """commit() bakes the end-state and clears the timeline."""
    tw = scene.add_tweezer(0.0, 0.0)
    s = Sequence(max_velocity=5.0)
    s.move(tw, 4.0, 0.0)
    scene.append(s)

    scene.commit()
    assert scene.has_timeline is False
    assert scene.cursor == 0.0
    pos = tw.position
    assert abs(pos[0] - 4.0) < 0.05, pos


def test_every_mutator_chains(scene):
    tw = scene.add_tweezer(0, 0)
    a = scene.add_atom(0, 0)
    seq = Sequence(1.0)
    assert seq.move_to(tw, 1, 0).lose(a).herald([a]).wait_all(1.0) is seq


def test_every_public_method_declares_its_return():
    # Chaining wraps the methods annotated `-> None`; a mutator without an
    # annotation would silently not chain.
    import inspect
    missing = [n for n, f in vars(Sequence).items()
               if not n.startswith("_") and inspect.isfunction(f)
               and "return" not in f.__annotations__]
    assert missing == []


def test_profile_none_is_rejected_where_there_is_no_default():
    # A move may leave `profile` unset (it takes the sequence default), but a
    # duration query and the default itself need a concrete profile.
    with pytest.raises(TypeError):
        ad.move_duration(10.0, None)
    with pytest.raises(TypeError):
        Sequence().set_default_profile(None)


def test_sequence_rejects_the_wrong_handle_kind(scene):
    # Each call checks the handle kind, so an id is never read as another kind's.
    atom = scene.add_atom(0.0, 0.0)
    tw = scene.add_tweezer(0.0, 0.0)
    aod = scene.add_aod([0.0], [0.0])
    seq = Sequence(4.0)
    with pytest.raises(TypeError):
        seq.pickup(atom)
    with pytest.raises(TypeError):
        seq.bind(tw, atom)
    with pytest.raises(TypeError):
        seq.animate_color(tw, "#ff0000")
    with pytest.raises(TypeError):
        seq.aod_pickup(tw)
    with pytest.raises(TypeError):
        seq.fire_gate(aod, [[tw]])
