# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Tests for structured FFI error reporting."""

import pytest

from atomdance import AtomDanceError, Scene, Sequence
from atomdance._ffi import (
    STATUS_COMPILE_FAILURE,
    STATUS_OK,
    _check,
    _lib,
)


def test_status_is_ok_when_nothing_failed():
    """A fresh thread (or after a clear) reports STATUS_OK with no message."""
    _lib.atomdance_last_error_clear()
    assert _lib.atomdance_last_status() == STATUS_OK
    assert _lib.atomdance_last_error_message() is None
    _check()  # should not raise


def test_compile_failure_surfaces_as_typed_exception():
    """Compiling a sequence that references an unknown atom raises."""
    scene = Scene()
    seq = Sequence(max_velocity=5.0)
    # Reference an atom id that was never added to the scene. The sequence
    # API takes an Atom-like object; fake one by reaching into the wrapper.
    from atomdance import Atom
    ghost = Atom(scene, raw_id=0xDEADBEEFDEADBEEF)
    seq.move(ghost, (1.0, 2.0))
    with pytest.raises(AtomDanceError) as exc_info:
        scene.append(seq)
    assert exc_info.value.status == STATUS_COMPILE_FAILURE
    assert exc_info.value.message  # non-empty message
    # After check() runs, the last error must be cleared so the next call
    # starts fresh.
    assert _lib.atomdance_last_status() == STATUS_OK


def test_invalid_handle_sets_status_but_does_not_crash(capsys):
    """Calling an FFI entry with a null handle records the error and no-ops."""
    _lib.atomdance_last_error_clear()
    # bypass the Scene wrapper and call directly with null
    _lib.atomdance_scene_advance(None, 0.016)
    assert _lib.atomdance_last_status() != STATUS_OK
    msg = _lib.atomdance_last_error_message()
    assert msg is not None
    assert b"null" in msg.lower()
    _lib.atomdance_last_error_clear()
