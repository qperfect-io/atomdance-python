# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Shared fixtures for the atomdance-player test suite."""

import pytest


@pytest.fixture
def scene_file(tmp_path):
    """Write a small animated scene to disk and return its path."""
    from atomdance import Scene, Sequence

    scene = Scene()
    tw = scene.add_tweezer(-2.0, 0.0)
    atoms = [scene.add_atom(i * 2.0, 0.0) for i in range(3)]

    gather = Sequence(max_velocity=8.0)
    for atom in atoms:
        x, y, _ = atom.position
        gather.teleport(tw, x, y)
        gather.bind(atom, tw)
        gather.move(tw, -x, -y)  # relative: bring it back to the origin
        gather.release(tw)
        gather.barrier()

    # Compile the sequence into the scene's timeline — that timeline is what
    # gets saved. Appending loads it; no window needed.
    scene.append(gather)

    doc = scene.to_document()
    doc.title = "Test scene"
    doc.author = "Test suite"
    doc.length_unit = "µm"

    path = tmp_path / "demo.adm"
    doc.save(str(path))
    return path
