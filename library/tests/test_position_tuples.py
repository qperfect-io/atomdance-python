import pytest
from atomdance import Sequence, TrapKind
from helpers import play_to_end


def test_add_trap_tuple(scene):
    t = scene.add_trap((3.0, 4.0))
    assert abs(t.position[0] - 3.0) < 0.01
    assert abs(t.position[1] - 4.0) < 0.01
    assert abs(t.position[2] - 0.0) < 0.01


def test_add_trap_tuple_3d(scene):
    t = scene.add_trap((1.0, 2.0, 3.0))
    assert abs(t.position[2] - 3.0) < 0.01


def test_add_trap_tuple_with_kind(scene):
    t = scene.add_trap((1.0, 2.0), kind=TrapKind.DYNAMIC)
    assert t.kind == TrapKind.DYNAMIC


def test_add_tweezer_tuple(scene):
    t = scene.add_tweezer((5.0, 6.0))
    assert abs(t.position[0] - 5.0) < 0.01
    assert t.kind == TrapKind.DYNAMIC


def test_add_atom_tuple(scene):
    a = scene.add_atom((7.0, 8.0))
    assert abs(a.position[0] - 7.0) < 0.01


def test_add_atom_list(scene):
    a = scene.add_atom([1.0, 2.0, 3.0])
    assert abs(a.position[0] - 1.0) < 0.01
    assert abs(a.position[2] - 3.0) < 0.01


def test_trap_set_position_tuple(scene):
    t = scene.add_trap(0, 0)
    t.set_position((5.0, 6.0))
    assert abs(t.position[0] - 5.0) < 0.01


def test_atom_set_position_tuple(scene):
    a = scene.add_atom(0, 0)
    a.set_position((3.0, 4.0))
    assert abs(a.position[0] - 3.0) < 0.01


def test_atom_animate_position_tuple(scene):
    a = scene.add_atom(0, 0)
    a.move_in((5.0, 5.0), duration=0.01)
    scene.advance(0.02)
    assert abs(a.position[0] - 5.0) < 0.1


def test_trap_animate_position_tuple(scene):
    t = scene.add_trap(0, 0, kind=TrapKind.DYNAMIC)
    t.move_in((3.0, 3.0), duration=0.01)
    scene.advance(0.02)
    assert abs(t.position[0] - 3.0) < 0.1


def test_sequence_move_tweezer_tuple(scene):
    tw = scene.add_tweezer(0, 0)
    a = scene.add_atom(0, 0)
    seq = Sequence(max_velocity=100.0)
    seq.bind(a, tw)
    seq.move(tw, (5.0, 3.0))
    seq.release(tw)
    play_to_end(scene, seq)
    assert tw.position == pytest.approx((5.0, 3.0, 0.0))
    assert a.position == pytest.approx((5.0, 3.0, 0.0))


def test_sequence_place_atom_tuple(scene):
    a = scene.add_atom(0, 0)
    seq = Sequence()
    seq.teleport(a, (10.0, 20.0))
    play_to_end(scene, seq)
    assert a.position == pytest.approx((10.0, 20.0, 0.0))


def test_sequence_teleport_tweezer_tuple(scene):
    tw = scene.add_tweezer(0, 0)
    seq = Sequence()
    seq.teleport(tw, (7.0, 8.0))
    play_to_end(scene, seq)
    assert tw.position == pytest.approx((7.0, 8.0, 0.0))


def test_sequence_move_atom_tuple(scene):
    a = scene.add_atom(0, 0)
    seq = Sequence()
    seq.move(a, (3.0, 4.0))
    play_to_end(scene, seq)
    assert a.position == pytest.approx((3.0, 4.0, 0.0))


def test_sequence_move_trap_tuple(scene):
    t = scene.add_trap(0, 0, kind=TrapKind.DYNAMIC)
    seq = Sequence()
    seq.move(t, (3.0, 4.0))
    play_to_end(scene, seq)
    assert t.position == pytest.approx((3.0, 4.0, 0.0))


def test_backward_compat_separate_args(scene):
    t = scene.add_trap(1.0, 2.0)
    assert abs(t.position[0] - 1.0) < 0.01
    a = scene.add_atom(3.0, 4.0)
    assert abs(a.position[0] - 3.0) < 0.01
    t.set_position(5.0, 6.0)
    assert abs(t.position[0] - 5.0) < 0.01
