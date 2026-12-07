# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Cross-wrapper conformance.

Builds a canonical scene and asserts its serialization matches the shared
golden file. The Julia wrapper builds the identical scene and checks the same
golden, so any Python/Julia divergence — color resolution, vertex handling,
enum values, defaults — fails in one wrapper's CI. Regenerate the golden with
``conformance_scene.json`` only after reconciling both wrappers.
"""

import pathlib

import atomdance as ad

GOLDEN = pathlib.Path(__file__).parent / "conformance_scene.json"


def build_canonical(s: ad.Scene) -> None:
    """Construction must stay byte-identical to the Julia counterpart."""
    s.add_trap(0.0, 0.0)
    s.add_atom(1.0, 0.0)
    s.add_circle(2.0, 0.0, radius=0.5, fill="#ff8800", stroke="#101020")
    s.add_polygon([(0, 0), (2, 0), (1, 2)], fill=(0.2, 0.4, 0.8))  # 2D verts + 3-tuple
    s.add_line([(0, 0), (1, 1), (2, 0)], stroke=0x33CC55FF)        # 2D pts + hex int
    s.add_arrow((0, 0), (3, 3), stroke="#ffffff")                 # 2D pts
    s.add_text(0.0, 1.5, text="Q0", fill="#eeeeee")


def test_conformance_scene_matches_golden():
    s = ad.Scene()
    build_canonical(s)
    got = s.snapshot().to_json(pretty=True)
    if not got.endswith("\n"):
        got += "\n"
    assert got == GOLDEN.read_text(), (
        "scene serialization drifted from the cross-wrapper golden; "
        "reconcile Python and Julia, then regenerate conformance_scene.json"
    )
