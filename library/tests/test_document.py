# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Tests for saving/loading scenes as documents (.adm / .adm.json files)."""

import pytest

from atomdance import AtomDanceError, Document, Scene, Sequence, TrapKind


def _build_scene():
    """A scene playing a compiled timeline — the shape a real save captures."""
    scene = Scene()
    scene.length_scale = 1.0
    tw = scene.add_trap((0.0, 0.0), kind=TrapKind.DYNAMIC)
    atom = scene.add_atom((0.0, 0.0))

    seq = Sequence(max_velocity=5.0)
    seq.bind(atom, tw)
    seq.move(tw, (6.0, 0.0))
    seq.release(tw)
    scene.append(seq)

    doc = scene.to_document()
    doc.title = "demo"
    doc.author = "tester"
    doc.length_unit = "µm"
    return doc, scene, tw, atom


def test_document_format_version_matches_class_constant():
    doc = Scene().to_document()
    assert doc.format_version == Document.FORMAT_VERSION
    assert doc.format_version >= 1


def test_document_metadata_roundtrip():
    doc, _, _, _ = _build_scene()
    assert doc.title == "demo"
    assert doc.author == "tester"
    assert doc.length_unit == "µm"
    doc.title = None
    assert doc.title is None


def test_static_scene_has_no_animation_but_still_saves(tmp_path):
    scene = Scene()
    atom = scene.add_atom((1.0, 2.0))
    path = tmp_path / "static.adm"
    scene.save(str(path))

    loaded = Scene.load(str(path))
    assert int(atom) in [int(a) for a in loaded.atoms()]
    assert loaded.timeline_duration == 0


def test_to_scene_preserves_ids_and_duration():
    doc, scene, tw, atom = _build_scene()
    before = scene.timeline_duration

    restored = doc.to_scene()
    assert int(tw) in [int(t) for t in restored.traps()]
    assert int(atom) in [int(a) for a in restored.atoms()]
    assert abs(restored.timeline_duration - before) < 1e-3


def test_scene_save_load_json_roundtrip(tmp_path):
    doc, scene, tw, atom = _build_scene()
    before = scene.timeline_duration
    path = tmp_path / "demo.adm.json"
    scene.save(str(path))

    loaded = Scene.load(str(path))
    assert int(tw) in [int(t) for t in loaded.traps()]
    assert int(atom) in [int(a) for a in loaded.atoms()]
    assert abs(loaded.timeline_duration - before) < 1e-3


def test_scene_save_load_postcard_roundtrip(tmp_path):
    doc, _, tw, atom = _build_scene()
    path = tmp_path / "demo.adm"
    doc.save(str(path))

    raw = path.read_bytes()
    assert len(raw) > 0
    # Binary should be smaller than the pretty JSON of the same document.
    assert len(raw) < len(doc.to_json(pretty=True).encode("utf-8"))

    loaded = Document.load(str(path)).to_scene()
    assert int(tw) in [int(t) for t in loaded.traps()]
    assert int(atom) in [int(a) for a in loaded.atoms()]
    assert loaded.timeline_duration > 0


def test_document_clone_is_independent():
    doc, _, _, _ = _build_scene()
    other = doc.clone()
    other.title = "different"
    assert doc.title == "demo"
    assert other.title == "different"


def test_document_from_postcard_rejects_garbage():
    with pytest.raises((AtomDanceError, ValueError)):
        Document.from_postcard(b"definitely not a document")


def test_document_from_json_rejects_unsupported_format_version():
    doc, _, _, _ = _build_scene()
    js = doc.to_json()
    # Replace the version with one greater than this build supports. Pretty
    # JSON puts a space after the colon, compact does not — handle both.
    cur = Document.FORMAT_VERSION
    bumped = js.replace(
        f'"format_version": {cur}', f'"format_version": {cur + 99}'
    ).replace(
        f'"format_version":{cur}', f'"format_version":{cur + 99}'
    )
    assert bumped != js, "test setup: failed to find format_version field"
    with pytest.raises((AtomDanceError, ValueError)):
        Document.from_json(bumped)
