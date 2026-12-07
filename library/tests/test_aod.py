"""Tests for the first-class Aod object."""

import pytest
from atomdance import Aod, AtomDanceError, MarkerShape, Sequence
from helpers import live_value, play_to_end


def _aod(scene):
    """The single AOD in the scene, as serialized in a snapshot."""
    return live_value(scene.snapshot().to_json(), "aods")


def test_aod_creation(scene):
    """add_aod returns an Aod and bumps the AOD count."""
    aod = scene.add_aod([-1.0, 1.0], [0.0])
    assert isinstance(aod, Aod)
    assert scene.aod_count == 1


def test_aod_count_multiple(scene):
    scene.add_aod([0.0], [0.0])
    scene.add_aod([-1.0, 1.0], [-1.0, 1.0])
    assert scene.aod_count == 2


def test_aod_remove(scene):
    aod = scene.add_aod([0.0], [0.0])
    assert scene.aod_count == 1
    aod.remove()
    assert scene.aod_count == 0


def test_aod_set_enabled(scene):
    """set_enabled toggles the base flag and chains."""
    aod = scene.add_aod([0.0], [0.0])
    assert aod.set_enabled(False) is aod
    assert _aod(scene)["enabled"] is False
    aod.set_enabled(True)
    assert _aod(scene)["enabled"] is True


def test_aod_set_tones(scene):
    aod = scene.add_aod([0.0], [0.0])
    assert aod.set_tones([-2.0, 0.0, 2.0], [1.0]) is aod
    assert _aod(scene)["x_tones"] == [-2.0, 0.0, 2.0]
    assert _aod(scene)["y_tones"] == [1.0]


def test_aod_turn_on_off_at(scene):
    """Instant turn-on/turn-off at the cursor."""
    aod = scene.add_aod([0.0], [0.0])
    aod.turn_off_at()
    scene.seek(0.0)
    assert _aod(scene)["enabled"] is False
    aod.turn_on_at([-1.0, 1.0], [0.0])
    scene.seek(0.0)
    assert _aod(scene)["enabled"] is True
    assert _aod(scene)["x_tones"] == [-1.0, 1.0]


def test_aod_anchor_and_color(scene):
    """anchor and color kwargs reach the AOD."""
    scene.add_aod([0.0], [0.0], anchor=(2.0, 1.0), color="#FF8800")
    aod = _aod(scene)
    assert aod["anchor"] == [2.0, 1.0, 0.0]
    assert aod["style"]["color"] == pytest.approx({"r": 1.0, "g": 0x88 / 255, "b": 0.0, "a": 1.0})


def test_aod_set_style_fields_and_chains(scene):
    """set_style takes every TrapStyle field and chains."""
    aod = scene.add_aod([0.0, 2.0], [0.0])
    assert aod.set_style(radius=0.5) is aod
    aod.set_style(
        color="#FF8800", glow=1.0, glow_radius=2.0, glow_core=0.3,
        stroke_width=0.05, opacity=0.4, shape=MarkerShape.SQUARE,
    )
    style = _aod(scene)["style"]
    assert style["color"] == pytest.approx({"r": 1.0, "g": 0x88 / 255, "b": 0.0, "a": 1.0})
    assert (style["glow"], style["glow_radius"], style["glow_core"]) == pytest.approx((1.0, 2.0, 0.3))
    assert (style["stroke_width"], style["opacity"]) == pytest.approx((0.05, 0.4))
    assert style["shape"] == "Square"


def test_aod_set_style_on_stale_id_raises(scene):
    aod = scene.add_aod([0.0], [0.0])
    aod.remove()
    with pytest.raises(AtomDanceError):
        aod.set_style(radius=1.0)


def test_aod_set_style_radius_reaches_the_renderer(scene):
    """A larger spot radius paints more non-background pixels."""
    aod = scene.add_aod([0.0], [0.0])
    lit = []
    for radius in (0.2, 1.0):
        aod.set_style(radius=radius)
        buf = scene.render_to_buffer(width=64, height=64, background=(0, 0, 0, 1))
        lit.append(sum(1 for i in range(0, len(buf), 4) if buf[i:i + 3] != b"\x00\x00\x00"))
    assert lit[1] > lit[0], f"radius had no effect on the render: {lit}"


def test_sequence_aod_sweep_x(scene):
    """Sweeping the x-tones by per-tone deltas plays."""
    aod = scene.add_aod([-1.0, 1.0], [0.0])
    seq = Sequence(max_velocity=5.0)
    seq.sweep_x(aod, [0.5, -0.5], duration=1.0)
    play_to_end(scene, seq)
    assert _aod(scene)["x_tones"] == pytest.approx([-0.5, 0.5])


def test_sequence_aod_sweep_y(scene):
    aod = scene.add_aod([0.0], [-1.0, 1.0])
    seq = Sequence(max_velocity=5.0)
    seq.sweep_y(aod, [0.5, -0.5], duration=1.0)
    play_to_end(scene, seq)
    assert _aod(scene)["y_tones"] == pytest.approx([-0.5, 0.5])


def test_sequence_aod_diagonal_sweep(scene):
    """A combined sweep moves both axes at once: one duration, a straight path."""
    aod = scene.add_aod([0.0], [0.0])
    atom = scene.add_atom(0.0, 0.0)
    seq = Sequence(max_velocity=5.0)
    seq.bind_tone(atom, aod, 0, 0)
    seq.sweep(aod, [4.0], [2.0], duration=1.0)
    assert seq.duration(scene) == pytest.approx(1.0)
    scene.append(seq)
    scene.seek(0.5)
    x, y, _ = atom.position
    assert y == pytest.approx(0.5 * x, abs=1e-4)
    scene.seek(1.0)
    assert atom.position[:2] == pytest.approx((4.0, 2.0), abs=1e-4)


def test_sequence_aod_turn_on_then_sweep(scene):
    """turn_on sets tones; a subsequent sweep over those tones plays."""
    aod = scene.add_aod([0.0], [0.0])
    seq = Sequence(max_velocity=5.0)
    seq.turn_on(aod, [-1.0, 1.0], [0.0])
    seq.sweep_x(aod, [0.5, -0.5], duration=1.0)
    play_to_end(scene, seq)
    assert _aod(scene)["x_tones"] == pytest.approx([-0.5, 0.5])


def test_sequence_aod_turn_off(scene):
    aod = scene.add_aod([-1.0, 1.0], [0.0])
    seq = Sequence(max_velocity=5.0)
    seq.turn_off(aod)
    play_to_end(scene, seq)
    assert _aod(scene)["enabled"] is False


def test_sequence_turn_on_already_on_resets_tones(scene):
    """Turning on an already-on AOD just resets its tones — not an error."""
    aod = scene.add_aod([0.0], [0.0])
    seq = Sequence(max_velocity=5.0)
    seq.turn_on(aod, [-1.0, 1.0], [0.0])
    play_to_end(scene, seq)
    assert _aod(scene)["enabled"] is True
    assert _aod(scene)["x_tones"] == [-1.0, 1.0]


def test_sequence_sweep_off_array_is_error(scene):
    """Sweeping an AOD that is off fails to compile."""
    aod = scene.add_aod([-1.0, 1.0], [0.0])
    aod.set_enabled(False)
    seq = Sequence(max_velocity=5.0)
    seq.sweep_x(aod, [0.5, -0.5], duration=1.0)
    with pytest.raises(AtomDanceError):
        scene.append(seq)


def test_sequence_turn_off_off_array_is_error(scene):
    """Turning off an AOD that is already off fails to compile."""
    aod = scene.add_aod([-1.0, 1.0], [0.0])
    aod.set_enabled(False)
    seq = Sequence(max_velocity=5.0)
    seq.turn_off(aod)
    with pytest.raises(AtomDanceError):
        scene.append(seq)


def test_aod_color_and_visibility(scene):
    """set_visible / set_color (base) and animate_color / visible_at (timeline)."""
    aod = scene.add_aod([-1.0, 1.0], [0.0])

    def state():
        aod_ = _aod(scene)
        return aod_["visible"], tuple(aod_["style"]["color"][k] for k in "rgba")

    # Base, design-mode edits.
    assert aod.set_visibility(False) is aod
    assert aod.set_color("#ff0000") is aod
    assert state() == (False, (1.0, 0.0, 0.0, 1.0))
    aod.set_visibility(True)

    # Drive a timeline so the cursor advances, then exercise the timeline edits.
    seq = Sequence(max_velocity=5.0)
    seq.sweep_x(aod, [0.5, -0.5], duration=1.0)
    scene.append(seq)
    assert aod.animate_color("#00ff00", duration=0.0) is aod
    scene.seek(0.0)
    assert state() == (True, (0.0, 1.0, 0.0, 1.0))
    assert aod.animate_color((0.0, 0.0, 1.0), duration=0.5) is aod
    scene.seek(0.5)
    assert state() == (True, (0.0, 0.0, 1.0, 1.0))
    assert aod.visible_at(False) is aod
    scene.seek(0.5)
    assert state()[0] is False


def test_sequence_aod_pickup_drop_rides_tone(scene):
    """An atom picked up at a tone rides that tone's sweep, then is released."""
    # 2x1 grid: tone (0,0) sits at (0,0), tone (1,0) at (2,0).
    aod = scene.add_aod([0.0, 2.0], [0.0])
    atom = scene.add_atom(0.0, 0.0)

    seq = Sequence(max_velocity=5.0)
    seq.bind_tone(atom, aod, 0, 0)
    seq.sweep_x(aod, [3.0, 0.0], duration=1.0)  # tone 0 -> +3, tone 1 fixed
    seq.aod_release(aod)
    scene.append(seq)

    scene.seek(seq.duration(scene))
    x, y, _z = atom.position
    assert x == pytest.approx(3.0, abs=0.05)
    assert y == pytest.approx(0.0, abs=0.05)


def test_sequence_sweep_wrong_delta_count_is_error(scene):
    """A sweep whose delta count != live tone count fails to compile."""
    aod = scene.add_aod([-1.0, 1.0], [0.0])  # 2 x-tones
    seq = Sequence(max_velocity=5.0)
    seq.sweep_x(aod, [0.5], duration=1.0)  # only 1 delta
    with pytest.raises(AtomDanceError):
        scene.append(seq)
