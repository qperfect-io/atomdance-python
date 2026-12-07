# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Atom loss and heralding."""

import pytest

import atomdance as ad


def test_lost_atom_stays_while_the_tweezer_moves_on(scene):
    tw = scene.add_tweezer(0.0, 0.0)
    atom = scene.add_atom(0.0, 0.0)
    seq = ad.Sequence()
    seq.bind(atom, tw)
    seq.move(tw, 2.0, 0.0, profile=ad.Linear(v_max=10.0))
    seq.lose(atom, fade=0.2)
    seq.wait_all(0.0)
    seq.move(tw, 3.0, 0.0, profile=ad.Linear(v_max=10.0))
    scene.append(seq)

    scene.seek(scene.timeline_duration)
    assert atom.position[0] == pytest.approx(2.0, abs=1e-4)
    assert not atom.visible
    assert tw.position[0] == pytest.approx(5.0, abs=1e-4)


def test_loss_and_herald_emit_measurement_events(scene):
    a = scene.add_atom(0.0, 0.0)
    b = scene.add_atom(2.0, 0.0)
    seq = ad.Sequence()
    seq.wait(a, 0.1)
    seq.wait(b, 0.1)
    seq.lose(a)
    seq.herald([b], success=False)
    scene.append(seq)
    scene.advance(scene.timeline_duration)
    labels = sorted(e.label for e in scene.drain_events())
    assert labels == ["herald: failure", "loss"]


def test_ghost_and_flash_are_drawn(scene):
    a = scene.add_atom(0.0, 0.0)
    scene.set_camera_ortho(0.0, 0.0, zoom=3.0)

    def red():
        buf = scene.render_to_buffer(96, 96, background=(0, 0, 0, 1))
        return sum(1 for i in range(0, len(buf), 4) if buf[i] > 200 and buf[i] - buf[i + 1] > 40)

    before = red()
    scene.herald([a], success=False, duration=1.0)
    scene.seek(0.2)
    assert red() > before, "failure flash"
    scene.seek(2.0)
    flash_gone = red()
    scene.lose(a, fade=0.0)
    scene.seek(2.5)
    assert red() > flash_gone, "ghost"
