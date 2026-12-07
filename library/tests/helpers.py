# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Helpers shared by the test modules (import with ``from helpers import ...``)."""

import json


def lit(buf) -> int:
    """Number of pixels in an RGBA buffer that are not pure black."""
    return sum(1 for i in range(0, len(buf), 4) if buf[i:i + 3] != b"\x00\x00\x00")


def render_on_black(scene, size: int = 64) -> bytes:
    """Render a ``size`` x ``size`` RGBA frame on an opaque black background."""
    return bytes(scene.render_to_buffer(size, size, background=(0, 0, 0, 1)))


def live_value(snapshot_json, collection):
    """The single non-null entity value in a snapshot collection."""
    data = json.loads(snapshot_json)
    values = [slot["value"] for slot in data[collection] if slot["value"]]
    assert len(values) == 1
    return values[0]


def only_shape(scene):
    """The single shape in the scene, as serialized in a snapshot."""
    return live_value(scene.snapshot().to_json(), "shapes")


def play_to_end(scene, seq):
    """Append ``seq`` and show the end of the timeline."""
    scene.append(seq).seek(scene.timeline_duration)
