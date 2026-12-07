# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Low-level ctypes bindings to libatomdance_ffi."""

from __future__ import annotations

import ctypes
import os
import sys
from pathlib import Path

_c_float = ctypes.c_float
_c_double = ctypes.c_double
_c_uint32 = ctypes.c_uint32
_c_uint64 = ctypes.c_uint64
_c_void_p = ctypes.c_void_p

def _find_library() -> ctypes.CDLL:
    """Locate libatomdance_ffi.

    Search order:
    1. ``ATOMDANCE_LIB`` environment variable (exact path).
    2. Bundled shared library next to this file (wheel / installed package).
    3. Walk upward looking for a Cargo ``target/release/`` build, in each
       directory itself or in a sibling ``atomdance-rs/`` checkout.
    """
    env = os.environ.get("ATOMDANCE_LIB")
    if env:
        return ctypes.CDLL(env)

    stem = "atomdance_ffi"
    if sys.platform == "linux":
        name = f"lib{stem}.so"
    elif sys.platform == "darwin":
        name = f"lib{stem}.dylib"
    elif sys.platform == "win32":
        name = f"{stem}.dll"
    else:
        name = f"lib{stem}.so"

    here = Path(__file__).resolve().parent
    bundled = here / name
    if bundled.exists():
        return ctypes.CDLL(str(bundled))

    for ancestor in [here, *here.parents]:
        for root in (ancestor, ancestor / "atomdance-rs"):
            candidate = root / "target" / "release" / name
            if candidate.exists():
                return ctypes.CDLL(str(candidate))

    raise OSError(
        f"Cannot find {name}. Either:\n"
        "  - Set ATOMDANCE_LIB to the path of the shared library, or\n"
        "  - Install atomdance with the bundled library (pip install atomdance), or\n"
        "  - Build from the atomdance-rs repo: cargo build --release -p atomdance-ffi"
    )

_lib = _find_library()


def _sig(name: str, restype, *argtypes) -> None:
    """Declare the C signature of ``_lib.<name>``."""
    fn = getattr(_lib, name)
    fn.restype = restype
    fn.argtypes = list(argtypes)


# Error reporting — structured status codes + thread-local last-error message.
# All FFI calls that can fail clear the last error on entry and set it on
# failure; wrappers should invoke _check() after a call whose outcome matters.

_sig("atomdance_last_status", ctypes.c_int32)
_sig("atomdance_last_error_message", ctypes.c_char_p)
_sig("atomdance_last_error_clear", None)
_sig("atomdance_color_parse", ctypes.c_bool, ctypes.c_char_p, ctypes.POINTER(_c_float))


from atomdance._generated_enums import AtomDanceStatus


# Backwards-compatible module-level aliases (used by _check and historically
# importable).
STATUS_OK = AtomDanceStatus.OK
STATUS_INVALID_HANDLE = AtomDanceStatus.INVALID_HANDLE
STATUS_INVALID_ID = AtomDanceStatus.INVALID_ID
STATUS_INVALID_ARG = AtomDanceStatus.INVALID_ARG
STATUS_LOCKED = AtomDanceStatus.LOCKED
STATUS_GPU_FAILURE = AtomDanceStatus.GPU_FAILURE
STATUS_IO_FAILURE = AtomDanceStatus.IO_FAILURE
STATUS_COMPILE_FAILURE = AtomDanceStatus.COMPILE_FAILURE
STATUS_INTERNAL = AtomDanceStatus.INTERNAL


class AtomDanceError(RuntimeError):
    """Raised when a libatomdance_ffi call sets a non-OK status.

    Attributes:
        status: the :class:`AtomDanceStatus` reported by the library (an
            ``IntEnum``, so it compares equal to its integer code).
        message: human-readable description (may be empty if the library
            recorded only a code).
    """

    def __init__(self, status: int, message: str) -> None:
        try:
            self.status = AtomDanceStatus(int(status))
        except ValueError:  # unknown code from a newer library — keep the int
            self.status = int(status)
        self.message = message
        name = self.status.name if isinstance(self.status, AtomDanceStatus) else f"Status({self.status})"
        super().__init__(f"atomdance error ({name}): {message}")


def _check() -> None:
    """Raise `AtomDanceError` if the last FFI call recorded a non-OK status."""
    status = _lib.atomdance_last_status()
    if status == STATUS_OK:
        return
    raw = _lib.atomdance_last_error_message()
    msg = raw.decode("utf-8", errors="replace") if raw else ""
    _lib.atomdance_last_error_clear()
    raise AtomDanceError(status, msg)


# Function signatures
_sig("atomdance_scene_new", _c_void_p)
_sig("atomdance_scene_destroy", None, _c_void_p)
_sig("atomdance_scene_clear", None, _c_void_p)
_sig("atomdance_scene_clear_poison", ctypes.c_bool, _c_void_p)
_sig("atomdance_scene_add_trap", _c_uint64, _c_void_p, _c_float, _c_float, _c_float, _c_uint32)
_sig("atomdance_scene_remove_trap", None, _c_void_p, _c_uint64)
_sig("atomdance_scene_set_trap_position", None, _c_void_p, _c_uint64, _c_float, _c_float, _c_float)
_sig("atomdance_scene_set_trap_visible", None, _c_void_p, _c_uint64, _c_uint32)
_sig("atomdance_scene_add_atom", _c_uint64, _c_void_p, _c_float, _c_float, _c_float)
_sig("atomdance_scene_remove_atom", None, _c_void_p, _c_uint64)
_sig("atomdance_scene_set_atom_position", None, _c_void_p, _c_uint64, _c_float, _c_float, _c_float)
_sig(
    "atomdance_scene_set_atom_color", None,
    _c_void_p, _c_uint64, _c_float, _c_float, _c_float, _c_float,
)
_sig("atomdance_scene_set_atom_visible", None, _c_void_p, _c_uint64, _c_uint32)

# Granular style builders: build a style by setting only the fields you want,
# then apply it (overrides just those fields). Declared via loops to avoid a
# wall of near-identical signatures.
for _n in ("atomdance_atom_style_new", "atomdance_trap_style_new"):
    _sig(_n, _c_void_p)
for _n in ("atomdance_atom_style_free", "atomdance_trap_style_free"):
    _sig(_n, None, _c_void_p)
for _n in (
    "atomdance_atom_style_set_radius", "atomdance_atom_style_set_opacity",
    "atomdance_atom_style_set_glow", "atomdance_atom_style_set_glow_radius",
    "atomdance_atom_style_set_glow_core", "atomdance_atom_style_set_emission",
    "atomdance_trap_style_set_radius", "atomdance_trap_style_set_opacity",
    "atomdance_trap_style_set_stroke_width", "atomdance_trap_style_set_glow",
    "atomdance_trap_style_set_glow_radius", "atomdance_trap_style_set_glow_core",
):
    _sig(_n, None, _c_void_p, _c_float)
for _n in ("atomdance_atom_style_set_color", "atomdance_trap_style_set_color"):
    _sig(_n, None, _c_void_p, _c_float, _c_float, _c_float, _c_float)
for _n in ("atomdance_atom_style_set_shape", "atomdance_trap_style_set_shape"):
    _sig(_n, None, _c_void_p, _c_uint32)
_sig(
    "atomdance_atom_style_set_border", None,
    _c_void_p, _c_float, _c_float, _c_float, _c_float, _c_float,
)
for _n in ("atomdance_scene_apply_atom_style", "atomdance_scene_apply_trap_style",
           "atomdance_scene_apply_aod_style"):
    _sig(_n, _c_uint32, _c_void_p, _c_uint64, _c_void_p)

# One profile-carrying move per entity, relative (by a delta) and absolute
# (``_to`` a position):
#   (handle, kind, id, x, y, z, curve_kind, budget_kind, budget_value,
#    duration, coeffs*, n_coeffs)
for _n in (
    "atomdance_sequence_move_tweezer",
    "atomdance_sequence_move_atom",
    "atomdance_sequence_move_tweezer_to",
    "atomdance_sequence_move_atom_to",
):
    _sig(
        _n, None,
        _c_void_p, _c_uint32, _c_uint64,
        _c_float, _c_float, _c_float,
        _c_uint32, _c_uint32, _c_float, _c_float,
        ctypes.POINTER(_c_float), _c_uint32,
    )

# Multi-waypoint path moves: same profile tail, (pts*, num_pts) in place of (x, y, z).
for _n in (
    "atomdance_sequence_move_tweezer_path",
    "atomdance_sequence_move_atom_path",
):
    _sig(
        _n, None,
        _c_void_p, _c_uint32, _c_uint64,
        ctypes.POINTER(_c_float), _c_uint32,
        _c_uint32, _c_uint32, _c_float, _c_float,
        ctypes.POINTER(_c_float), _c_uint32,
    )

_sig(
    "atomdance_scene_add_rect", _c_uint64,
    _c_void_p,
    _c_float, _c_float, _c_float, _c_float,  # min/max xy
    _c_float, _c_float, _c_float, _c_float,  # fill rgba
)
_sig("atomdance_scene_remove_shape", None, _c_void_p, _c_uint64)
_sig("atomdance_scene_set_shape_visible", None, _c_void_p, _c_uint64, _c_uint32)
_sig(
    "atomdance_scene_set_shape_fill", None,
    _c_void_p, _c_uint64, _c_float, _c_float, _c_float, _c_float,
)
_sig(
    "atomdance_scene_set_shape_stroke", None,
    _c_void_p, _c_uint64, _c_float, _c_float, _c_float, _c_float, _c_float,
)
_sig("atomdance_scene_set_shape_opacity", None, _c_void_p, _c_uint64, _c_float)
_sig("atomdance_scene_set_shape_dash", None, _c_void_p, _c_uint64, _c_float, _c_float)
_sig("atomdance_scene_set_shape_corner_radius", None, _c_void_p, _c_uint64, _c_float)
_sig("atomdance_scene_set_shape_font", None, _c_void_p, _c_uint64, ctypes.c_char_p, _c_uint32)
_sig("atomdance_register_font_file", ctypes.c_bool, ctypes.c_char_p)
_sig(
    "atomdance_scene_move_atom_in", None,
    _c_void_p, _c_uint64, _c_float, _c_float, _c_float, _c_float,
)
_sig(
    "atomdance_scene_move_trap_in", None,
    _c_void_p, _c_uint64, _c_float, _c_float, _c_float, _c_float,
)
_sig(
    "atomdance_scene_animate_atom_color", None,
    _c_void_p, _c_uint64, _c_float, _c_float, _c_float, _c_float, _c_float, _c_uint32,
)
_sig(
    "atomdance_scene_animate_atom_opacity", None,
    _c_void_p, _c_uint64, _c_float, _c_float, _c_uint32,
)
_sig(
    "atomdance_scene_animate_trap_intensity", None,
    _c_void_p, _c_uint64, _c_float, _c_float, _c_uint32,
)
_sig("atomdance_scene_set_camera_ortho", None, _c_void_p, _c_float, _c_float, _c_float, _c_float)
_sig("atomdance_scene_set_camera_perspective", _c_uint32, _c_void_p, *[_c_float] * 10)
_sig("atomdance_scene_get_camera", _c_uint32, _c_void_p, ctypes.POINTER(_c_float))
_sig("atomdance_scene_fit_to_content", None, _c_void_p, _c_float)
_sig(
    "atomdance_scene_animate_camera", None,
    _c_void_p, _c_float, _c_float, _c_float, _c_float, _c_uint32,
)
_sig("atomdance_scene_set_trajectories", None, _c_void_p, _c_uint32)
_sig("atomdance_scene_clear_trajectories", None, _c_void_p)
_sig("atomdance_scene_advance", None, _c_void_p, _c_float)
_sig("atomdance_scene_is_animating", _c_uint32, _c_void_p)
_sig("atomdance_scene_atom_count", _c_uint32, _c_void_p)
_sig("atomdance_scene_trap_count", _c_uint32, _c_void_p)
_sig(
    "atomdance_scene_get_atom_position", _c_uint32,
    _c_void_p, _c_uint64,
    ctypes.POINTER(_c_float), ctypes.POINTER(_c_float), ctypes.POINTER(_c_float),
)
_sig(
    "atomdance_helpers_create_trap_grid", _c_uint32,
    _c_void_p, _c_uint32, _c_uint32, _c_float, _c_float, _c_float,
    _c_uint32, ctypes.POINTER(_c_uint64), _c_uint32,
)
_sig("atomdance_sequence_new", _c_void_p, _c_float)
_sig("atomdance_sequence_destroy", None, _c_void_p)
_sig("atomdance_sequence_barrier", None, _c_void_p)
_sig("atomdance_sequence_marker", None, _c_void_p, ctypes.c_char_p, _c_uint32)
_sig(
    "atomdance_sequence_marker_for", None,
    _c_void_p, ctypes.c_char_p, _c_uint32, _c_uint32, _c_uint32, _c_uint64,
)
_sig(
    "atomdance_sequence_bind", None,
    _c_void_p,
    _c_uint32, _c_uint64,
    _c_uint32, _c_uint64,
)
_sig("atomdance_sequence_unbind", None, _c_void_p, _c_uint32, _c_uint64)
_sig("atomdance_sequence_pickup", None, _c_void_p, _c_uint32, _c_uint64, _c_float)
_sig("atomdance_sequence_release", None, _c_void_p, _c_uint32, _c_uint64)
_sig(
    "atomdance_sequence_place_atom", None,
    _c_void_p, _c_uint32, _c_uint64, _c_float, _c_float, _c_float,
)
_sig(
    "atomdance_sequence_teleport_tweezer", None,
    _c_void_p, _c_uint32, _c_uint64, _c_float, _c_float, _c_float,
)
_sig(
    "atomdance_sequence_tweezer_on", None,
    _c_void_p, _c_uint32, _c_uint64, _c_float, _c_float, _c_float, _c_float,
)
_sig("atomdance_sequence_tweezer_off", None, _c_void_p, _c_uint32, _c_uint64, _c_float)
_sig(
    "atomdance_sequence_set_color", None,
    _c_void_p, _c_uint32, _c_uint64,
    _c_float, _c_float, _c_float, _c_float, _c_float,
)
_sig("atomdance_sequence_set_opacity", None, _c_void_p, _c_uint32, _c_uint64, _c_float, _c_float)
_sig(
    "atomdance_sequence_set_shape_color", None,
    _c_void_p, _c_uint32, _c_uint64,
    _c_float, _c_float, _c_float, _c_float, _c_float,
)
_sig(
    "atomdance_sequence_set_shape_opacity", None,
    _c_void_p, _c_uint32, _c_uint64, _c_float, _c_float,
)
_sig("atomdance_sequence_set_intensity", None, _c_void_p, _c_uint32, _c_uint64, _c_float, _c_float)

# Lifecycle — spawn/despawn/show/hide.

# Spawns copy a template entity built on a scratch scene (role id 0 = none).
_sig(
    "atomdance_sequence_spawn_atom_from", _c_uint64,
    _c_void_p, _c_void_p, _c_uint64, _c_uint64, _c_float,
)
_sig("atomdance_sequence_spawn_trap_from", _c_uint64, _c_void_p, _c_void_p, _c_uint64, _c_float)
_sig("atomdance_sequence_spawn_shape_from", _c_uint64, _c_void_p, _c_void_p, _c_uint64, _c_float)
_sig("atomdance_sequence_despawn_atom", None, _c_void_p, _c_uint32, _c_uint64, _c_float)
_sig("atomdance_sequence_despawn_trap", None, _c_void_p, _c_uint32, _c_uint64, _c_float)
_sig("atomdance_sequence_despawn_shape", None, _c_void_p, _c_uint32, _c_uint64, _c_float)
_sig("atomdance_sequence_show_atom", None, _c_void_p, _c_uint32, _c_uint64, _c_float)
_sig("atomdance_sequence_show_trap", None, _c_void_p, _c_uint32, _c_uint64, _c_float)
_sig("atomdance_sequence_show_shape", None, _c_void_p, _c_uint32, _c_uint64, _c_float)
_sig("atomdance_sequence_hide_atom", None, _c_void_p, _c_uint32, _c_uint64, _c_float)
_sig("atomdance_sequence_hide_trap", None, _c_void_p, _c_uint32, _c_uint64, _c_float)
_sig("atomdance_sequence_hide_shape", None, _c_void_p, _c_uint32, _c_uint64, _c_float)

# Lifecycle — spawn/despawn directly on the live timeline at the cursor
# (Animate-mode). Spawn returns a sequence-owned SeqXxxId for a later despawn.

_sig(
    "atomdance_scene_spawn_atom_from_at", _c_uint64,
    _c_void_p, _c_void_p, _c_uint64, _c_uint64, _c_float,
)
_sig("atomdance_scene_spawn_trap_from_at", _c_uint64, _c_void_p, _c_void_p, _c_uint64, _c_float)
_sig("atomdance_scene_spawn_shape_from_at", _c_uint64, _c_void_p, _c_void_p, _c_uint64, _c_float)

# Despawn takes (ref kind, id): a spawned entity goes away, a scene-owned one is hidden.
_sig("atomdance_scene_despawn_atom_ref_at", None, _c_void_p, _c_uint32, _c_uint64, _c_float)
_sig("atomdance_scene_despawn_trap_ref_at", None, _c_void_p, _c_uint32, _c_uint64, _c_float)
_sig("atomdance_scene_despawn_shape_ref_at", None, _c_void_p, _c_uint32, _c_uint64, _c_float)
_sig(
    "atomdance_sequence_set_camera_center", None,
    _c_void_p, _c_float, _c_float, _c_float, _c_uint32,
)
_sig("atomdance_sequence_set_camera_zoom", None, _c_void_p, _c_float, _c_float, _c_uint32)
_sig("atomdance_sequence_set_camera_rotation", None, _c_void_p, _c_float, _c_float, _c_uint32)
_sig("atomdance_scene_append", _c_uint32, _c_void_p, _c_void_p)

# Direct Timeline construction
_c_bool = ctypes.c_bool
_f32p = ctypes.POINTER(_c_float)

_sig("atomdance_timeline_new", _c_void_p)
_sig("atomdance_timeline_destroy", None, _c_void_p)
_sig(
    "atomdance_timeline_move", _c_bool,
    _c_void_p, _c_uint32, _c_uint32, _c_uint64, _c_double, _c_double,
    _c_float, _c_float, _c_float,
    _c_uint32, _f32p, _c_uint32,
)
_sig(
    "atomdance_timeline_color", _c_bool,
    _c_void_p, _c_uint32, _c_uint64, _c_double, _c_double,
    _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_float, _c_float, _c_uint32,
)
_sig(
    "atomdance_timeline_opacity", _c_bool,
    _c_void_p, _c_uint32, _c_uint32, _c_uint64, _c_double, _c_double,
    _c_float, _c_float, _c_uint32,
)
_sig(
    "atomdance_timeline_intensity", _c_bool,
    _c_void_p, _c_uint32, _c_uint64, _c_double, _c_double,
    _c_float, _c_float, _c_uint32,
)
_sig(
    "atomdance_timeline_visibility", _c_bool,
    _c_void_p, _c_uint32, _c_uint32, _c_uint64, _c_double, _c_uint32,
)
_sig(
    "atomdance_timeline_camera_center", _c_bool,
    _c_void_p, _c_double, _c_double, _c_float, _c_float, _c_float, _c_float, _c_uint32,
)
_sig(
    "atomdance_timeline_camera_zoom", _c_bool,
    _c_void_p, _c_double, _c_double, _c_float, _c_float, _c_uint32,
)
_sig(
    "atomdance_timeline_camera_rotation", _c_bool,
    _c_void_p, _c_double, _c_double, _c_float, _c_float, _c_uint32,
)
_sig("atomdance_timeline_event", None, _c_void_p, _c_float, ctypes.c_char_p, _c_uint32)

# Direct-timeline lifecycle: spawn returns a SeqXxxId for a later despawn.

_sig(
    "atomdance_timeline_spawn_atom_from", _c_uint64,
    _c_void_p, _c_void_p, _c_uint64, _c_uint64, _c_float, _c_float,
)
_sig(
    "atomdance_timeline_spawn_trap_from", _c_uint64,
    _c_void_p, _c_void_p, _c_uint64, _c_float, _c_float,
)
_sig(
    "atomdance_timeline_spawn_shape_from", _c_uint64,
    _c_void_p, _c_void_p, _c_uint64, _c_float, _c_float,
)
_sig(
    "atomdance_timeline_despawn_atom_ref", None,
    _c_void_p, _c_uint32, _c_uint64, _c_float, _c_float,
)
_sig(
    "atomdance_timeline_despawn_trap_ref", None,
    _c_void_p, _c_uint32, _c_uint64, _c_float, _c_float,
)
_sig(
    "atomdance_timeline_despawn_shape_ref", None,
    _c_void_p, _c_uint32, _c_uint64, _c_float, _c_float,
)
_sig("atomdance_timeline_total_duration", _c_float, _c_void_p)
_sig("atomdance_timeline_track_duration", _c_double, _c_void_p, _c_uint32, _c_uint32, _c_uint64)
_sig(
    "atomdance_timeline_ops_count", _c_uint32,
    _c_void_p, _c_uint32, _c_uint32, _c_uint64, _c_double, _c_double,
)
_sig("atomdance_scene_append_timeline", _c_uint32, _c_void_p, _c_void_p)
_sig("atomdance_scene_stop", None, _c_void_p)
_sig("atomdance_scene_reset_playback", None, _c_void_p)
_sig("atomdance_scene_seek", None, _c_void_p, _c_float)
_sig("atomdance_scene_has_timeline", _c_uint32, _c_void_p)
_sig("atomdance_scene_timeline_progress", _c_float, _c_void_p)
_sig("atomdance_scene_timeline_duration", _c_float, _c_void_p)
_sig("atomdance_scene_commit", None, _c_void_p)
_sig("atomdance_scene_cursor", _c_float, _c_void_p)
_sig(
    "atomdance_scene_instruction_starts", _c_uint32,
    _c_void_p, ctypes.POINTER(_c_float), _c_uint32,
)
_sig(
    "atomdance_scene_timeline_step_starts", _c_uint32,
    _c_void_p, ctypes.POINTER(_c_float), _c_uint32,
)
_sig("atomdance_scene_next_instruction", _c_uint32, _c_void_p, _c_float, ctypes.POINTER(_c_float))
_sig("atomdance_scene_prev_instruction", _c_uint32, _c_void_p, _c_float, ctypes.POINTER(_c_float))
_sig("atomdance_scene_apply_theme_name", _c_uint32, _c_void_p, ctypes.c_char_p)
_sig("atomdance_scene_set_theme_name", _c_uint32, _c_void_p, ctypes.c_char_p)

# Owned heap string: c_void_p so it can be freed with atomdance_string_free.
_sig("atomdance_scene_theme_json", _c_void_p, _c_void_p)
_sig("atomdance_scene_set_theme_json", _c_uint32, _c_void_p, ctypes.c_char_p)
_sig("atomdance_scene_apply_theme_json", _c_uint32, _c_void_p, ctypes.c_char_p)
_sig("atomdance_scene_set_background", None, _c_void_p, _c_float, _c_float, _c_float, _c_float)
_sig("atomdance_scene_get_background", None, _c_void_p, *[ctypes.POINTER(_c_float)] * 4)
_sig(
    "atomdance_scene_next_zone_color", None,
    _c_void_p,
    ctypes.POINTER(_c_float), ctypes.POINTER(_c_float), ctypes.POINTER(_c_float),
)

# Draw mode (independent of theme).
_sig("atomdance_scene_set_draw_mode_default", None, _c_void_p)
_sig(
    "atomdance_scene_set_draw_mode_ccd", None,
    _c_void_p,
    _c_float, _c_float, _c_float, _c_float,   # wavelength, NA, magnification, transmission
    _c_uint32, _c_float,                      # psf_id, psf_sigma
    ctypes.POINTER(_c_float), _c_float,       # aberrations[8], focus_z
    _c_float, _c_float,                       # scattering_rate, exposure
    _c_uint32, _c_float,                      # sensor_id, em_gain
    _c_float, _c_float, _c_float, _c_float, _c_float,  # pitch, QE, read noise, background, well
    _c_float, _c_uint32,                      # white_level, seed
    _c_uint32, _c_uint32, _c_uint32, _c_uint32,  # background, foreground, show_traps, invert
)
_sig("atomdance_scene_get_draw_mode_kind", _c_uint32, _c_void_p)
_sig(
    "atomdance_scene_set_hud_clock", None,
    _c_void_p, _c_uint32, _c_uint32, _c_float, _c_uint32, _c_uint32,
    _c_float, _c_float, _c_float, _c_float,
)
_sig(
    "atomdance_scene_set_hud_progress", None,
    _c_void_p, _c_uint32, _c_uint32, _c_float, _c_float, _c_float, _c_float, _c_float,
)
_sig(
    "atomdance_scene_set_hud_minimap", None,
    _c_void_p, _c_uint32, _c_uint32, _c_float, _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_float, _c_float,
)
_sig(
    "atomdance_scene_set_path_preview", None,
    _c_void_p, _c_uint32, _c_uint32, _c_uint32,          # atoms, tweezers, aods
    _c_float, _c_float, _c_float, _c_float,             # rgba (all zero = default line)
    _c_float, _c_float, _c_float,                       # width, dash, gap
)
_sig("atomdance_scene_set_hud_gantt", None, _c_void_p, _c_uint32, _c_uint32, _c_float, _c_float)
_sig("atomdance_scene_set_gantt_json", _c_uint32, _c_void_p, ctypes.c_char_p)
# Owned heap string: c_void_p so it can be freed with atomdance_string_free.
_sig("atomdance_scene_gantt_json", _c_void_p, _c_void_p)
_sig(
    "atomdance_scene_get_ccd_params", _c_uint32,
    _c_void_p,
    ctypes.POINTER(_c_float), ctypes.POINTER(_c_float), ctypes.POINTER(_c_float), ctypes.POINTER(_c_float),
    ctypes.POINTER(_c_uint32), ctypes.POINTER(_c_float),
    ctypes.POINTER(_c_float), ctypes.POINTER(_c_float),
    ctypes.POINTER(_c_float), ctypes.POINTER(_c_float),
    ctypes.POINTER(_c_uint32), ctypes.POINTER(_c_float),
    ctypes.POINTER(_c_float), ctypes.POINTER(_c_float), ctypes.POINTER(_c_float), ctypes.POINTER(_c_float), ctypes.POINTER(_c_float),
    ctypes.POINTER(_c_float), ctypes.POINTER(_c_uint32),
    ctypes.POINTER(_c_uint32), ctypes.POINTER(_c_uint32), ctypes.POINTER(_c_uint32), ctypes.POINTER(_c_uint32),
)
_sig(
    "atomdance_scene_add_rect_styled", _c_uint64,
    _c_void_p,
    _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_uint32,
)
_sig(
    "atomdance_scene_add_circle", _c_uint64,
    _c_void_p,
    _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_uint32,
)
_sig(
    "atomdance_scene_add_line", _c_uint64,
    _c_void_p, ctypes.POINTER(_c_float), _c_uint32,
    _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_uint32,
)
_sig(
    "atomdance_scene_add_text", _c_uint64,
    _c_void_p, _c_float, _c_float, _c_float,
    ctypes.c_char_p, _c_uint32, _c_float, _c_float,  # ..., anchor, rotation, scale
    _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_uint32,
)
_sig(
    "atomdance_scene_add_polygon", _c_uint64,
    _c_void_p, ctypes.POINTER(_c_float), _c_uint32,
    _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_uint32,
)
_sig(
    "atomdance_scene_add_arrow", _c_uint64,
    _c_void_p,
    _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_float, _c_uint32,
)

# Default profile: (handle, curve_kind, budget_kind, budget_value, duration, coeffs*, n_coeffs)
_sig(
    "atomdance_sequence_set_default_profile", None,
    _c_void_p, _c_uint32, _c_uint32, _c_float, _c_float,
    ctypes.POINTER(_c_float), _c_uint32,
)
_sig(
    "atomdance_sequence_barrier_between", None,
    _c_void_p,
    ctypes.POINTER(_c_uint32), ctypes.POINTER(_c_uint32), ctypes.POINTER(_c_uint64), _c_uint32,
    ctypes.POINTER(_c_uint32), ctypes.POINTER(_c_uint32), ctypes.POINTER(_c_uint64), _c_uint32,
)
_sig("atomdance_sequence_wait", None, _c_void_p, _c_uint32, _c_uint32, _c_uint64, _c_float)
_sig("atomdance_sequence_wait_all", None, _c_void_p, _c_float)
_sig("atomdance_sequence_duration", _c_float, _c_void_p, _c_void_p)

# Unpinned move duration under a profile, no scene:
#   (curve_kind, budget_kind, budget_value, coeffs*, n_coeffs, distance)
_sig(
    "atomdance_motion_profile_duration", _c_float,
    _c_uint32, _c_uint32, _c_float, ctypes.POINTER(_c_float), _c_uint32, _c_float,
)

# First-class AOD. Tones are offsets from the anchor; spots render at every
# (x, y) tone crossing as dynamic tweezers. Tone arrays cross as *f32 + length.
_sig(
    "atomdance_scene_add_aod", _c_uint64,
    _c_void_p,
    _c_float, _c_float, _c_float,                 # anchor xyz
    _f32p, _c_uint32,                             # x_tones, num_x
    _f32p, _c_uint32,                             # y_tones, num_y
    _c_float, _c_float, _c_float, _c_float,       # color rgba
)
_sig("atomdance_scene_remove_aod", _c_bool, _c_void_p, _c_uint64)
_sig("atomdance_scene_aod_count", _c_uint32, _c_void_p)
_sig("atomdance_scene_aod_set_enabled", _c_bool, _c_void_p, _c_uint64, _c_bool)
_sig(
    "atomdance_scene_aod_set_tones", _c_bool,
    _c_void_p, _c_uint64, _f32p, _c_uint32, _f32p, _c_uint32,
)
_sig(
    "atomdance_scene_aod_turn_on_at", None,
    _c_void_p, _c_uint64, _f32p, _c_uint32, _f32p, _c_uint32, _c_float,
)
_sig("atomdance_scene_aod_turn_off_at", None, _c_void_p, _c_uint64, _c_float)
_sig("atomdance_scene_aod_set_visible", _c_bool, _c_void_p, _c_uint64, _c_bool)
_sig("atomdance_scene_aod_set_tone_lines", _c_bool, _c_void_p, _c_uint64, _c_bool)
_sig(
    "atomdance_scene_aod_set_color", _c_bool,
    _c_void_p, _c_uint64, _c_float, _c_float, _c_float, _c_float,
)
_sig(
    "atomdance_scene_animate_aod_color", None,
    _c_void_p, _c_uint64, _c_float, _c_float, _c_float, _c_float, _c_float,
)
_sig("atomdance_scene_aod_visible_at", None, _c_void_p, _c_uint64, _c_bool)
_sig(
    "atomdance_sequence_aod_turn_on", None,
    _c_void_p, _c_uint64, _f32p, _c_uint32, _f32p, _c_uint32, _c_float,
)

# AOD sweeps take a CURVE (shape only), no budget:
#   (handle, id, deltas*, num, duration, curve_kind, coeffs*, n_coeffs)
_sig(
    "atomdance_sequence_aod_sweep_x", None,
    _c_void_p, _c_uint64, _f32p, _c_uint32, _c_float, _c_uint32, _f32p, _c_uint32,
)
_sig(
    "atomdance_sequence_aod_sweep_y", None,
    _c_void_p, _c_uint64, _f32p, _c_uint32, _c_float, _c_uint32, _f32p, _c_uint32,
)

# Combined sweep: (handle, id, dx*, num_dx, dy*, num_dy, duration, curve_kind, coeffs*, n_coeffs)
_sig(
    "atomdance_sequence_aod_sweep", None,
    _c_void_p, _c_uint64, _f32p, _c_uint32, _f32p, _c_uint32, _c_float,
    _c_uint32, _f32p, _c_uint32,
)
_sig("atomdance_sequence_aod_turn_off", None, _c_void_p, _c_uint64, _c_float)
_sig(
    "atomdance_sequence_bind_tone", None,
    _c_void_p, _c_uint32, _c_uint64, _c_uint64, _c_uint32, _c_uint32,
)
_sig("atomdance_sequence_aod_pickup", None, _c_void_p, _c_uint64, _c_float)
_sig("atomdance_sequence_aod_release", None, _c_void_p, _c_uint64)

# Gates — gate types + firing. Groups cross as a flat u64 trap-id array plus a
# per-group u32 length array.
_u64p = ctypes.POINTER(_c_uint64)
_u32p = ctypes.POINTER(_c_uint32)
_sig(
    "atomdance_scene_add_gate", _c_uint64,
    _c_void_p, ctypes.c_char_p, _c_float, _c_float, _c_float, _c_float,
)
_sig("atomdance_scene_remove_gate", _c_bool, _c_void_p, _c_uint64)
_sig("atomdance_scene_gate_count", _c_uint32, _c_void_p)
_sig("atomdance_scene_gate_set_name", _c_bool, _c_void_p, _c_uint64, ctypes.c_char_p)
_sig(
    "atomdance_scene_gate_set_color", _c_bool,
    _c_void_p, _c_uint64, _c_float, _c_float, _c_float, _c_float,
)
_sig("atomdance_scene_add_role", _c_uint64, _c_void_p, ctypes.c_char_p, _c_void_p)
_sig("atomdance_scene_set_role_style", _c_uint32, _c_void_p, _c_uint64, _c_void_p)
_sig("atomdance_scene_remove_role", _c_uint32, _c_void_p, _c_uint64)
_sig("atomdance_scene_role_count", _c_uint32, _c_void_p)
_sig("atomdance_scene_set_atom_role", _c_uint32, _c_void_p, _c_uint64, _c_uint64)
_sig("atomdance_sequence_lose", None, _c_void_p, _c_uint32, _c_uint64, _c_float)
_sig(
    "atomdance_sequence_herald", None,
    _c_void_p, ctypes.POINTER(_c_uint32), ctypes.POINTER(_c_uint64), _c_uint32, _c_uint32, _c_float,
)
_sig("atomdance_scene_lose_atom_at", None, _c_void_p, _c_uint64, _c_float)
_sig(
    "atomdance_scene_herald_at", None,
    _c_void_p, ctypes.POINTER(_c_uint64), _c_uint32, _c_uint32, _c_float,
)
_sig("atomdance_scene_set_gate_animation", None, _c_void_p, _c_uint32, _c_float)
_sig("atomdance_scene_gate_set_animation", _c_bool, _c_void_p, _c_uint64, _c_uint32, _c_float)
# The *_members variants tag each id with a kind (0 = atom, 1 = trap).
_sig(
    "atomdance_scene_fire_gate_members_at", None,
    _c_void_p, _c_uint64, _u32p, _u64p, _u32p, _c_uint32, _c_uint64, _c_float,
)
_sig(
    "atomdance_sequence_gate_members", None,
    _c_void_p, _c_uint64, _u32p, _u64p, _u32p, _c_uint32, _c_float,
)
_sig(
    "atomdance_sequence_gate_members_in_zone", None,
    _c_void_p, _c_uint64, _u32p, _u64p, _u32p, _c_uint32, _c_uint64, _c_float,
)

# Groups — ensembles that move together. A member crosses as a (kind, id) pair:
# kind 0 = atom, 1 = trap, 2 = group. A member list is parallel u32 kind + u64 id
# arrays.
_sig("atomdance_scene_create_group", _c_uint64, _c_void_p, _u32p, _u64p, _c_uint32)
_sig("atomdance_scene_add_to_group", _c_bool, _c_void_p, _c_uint64, _c_uint32, _c_uint64)
_sig("atomdance_scene_remove_from_group", _c_bool, _c_void_p, _c_uint64, _c_uint32, _c_uint64)
_sig("atomdance_scene_set_group_anchor", _c_bool, _c_void_p, _c_uint64, _c_uint32, _c_uint64)
_sig("atomdance_scene_remove_group", _c_bool, _c_void_p, _c_uint64)
_sig("atomdance_scene_group_count", _c_uint32, _c_void_p)
_sig(
    "atomdance_scene_move_group_in", None,
    _c_void_p, _c_uint64, _c_float, _c_float, _c_float, _c_float,
)
_sig("atomdance_scene_group_turn_on_at", None, _c_void_p, _c_uint64, _c_float)
_sig("atomdance_scene_group_turn_off_at", None, _c_void_p, _c_uint64, _c_float)
_sig("atomdance_scene_group_pickup_at", None, _c_void_p, _c_uint64, _c_float)
_sig(
    "atomdance_scene_group_anchor_position", _c_bool,
    _c_void_p, _c_uint64, ctypes.POINTER(_c_float),
)
_sig(
    "atomdance_helpers_create_trap_array", _c_uint32,
    _c_void_p, ctypes.POINTER(_c_float), _c_uint32, _c_uint32, ctypes.POINTER(_c_uint64),
)
_sig(
    "atomdance_helpers_create_trap_tensor_grid", _c_uint32,
    _c_void_p,
    ctypes.POINTER(_c_float), _c_uint32,
    ctypes.POINTER(_c_float), _c_uint32,
    ctypes.POINTER(_c_float), ctypes.POINTER(_c_float),
    _c_uint32,
    ctypes.POINTER(_c_uint64), _c_uint32,
)
_sig("atomdance_scene_shape_count", _c_uint32, _c_void_p)
_sig("atomdance_scene_set_length_scale", None, _c_void_p, _c_float)
_sig("atomdance_scene_length_scale", _c_float, _c_void_p)

# Time unit / scale (Phase 3 — trajectory playback)
_sig("atomdance_scene_set_time_scale", None, _c_void_p, _c_float)
_sig("atomdance_scene_time_scale", _c_float, _c_void_p)
_sig("atomdance_scene_set_time_unit", None, _c_void_p, ctypes.c_char_p, _c_float)
_sig(
    "atomdance_scene_get_time_unit", _c_uint32,
    _c_void_p, ctypes.c_char_p, _c_uint32, ctypes.POINTER(_c_float),
)

# Trajectory playback. Returns 1 on success, 0 on failure.
_sig("atomdance_scene_play_trajectory_json", _c_uint32, _c_void_p, ctypes.c_char_p)

# Drain crossed events as a heap JSON string (free with atomdance_string_free).
_sig("atomdance_scene_drain_events", _c_void_p, _c_void_p)

# JSON serialisation. to_json returns a heap-allocated C string that the
# caller must free with atomdance_string_free; use c_void_p (not c_char_p)
# so ctypes does not auto-convert and lose the raw pointer we need to free.
_sig("atomdance_snapshot_to_json", _c_void_p, _c_void_p, _c_uint32)
_sig("atomdance_snapshot_from_json", _c_void_p, ctypes.c_char_p)
_sig("atomdance_sequence_to_json", _c_void_p, _c_void_p, _c_uint32)
_sig("atomdance_sequence_from_json", _c_void_p, ctypes.c_char_p)
_sig("atomdance_string_free", None, _c_void_p)

# Postcard serialisation. to_postcard writes (ptr, len) into out-params and
# returns 1 on success; free the buffer with atomdance_bytes_free(ptr, len).
_sig("atomdance_bytes_free", None, _c_void_p, ctypes.c_size_t)
_sig(
    "atomdance_snapshot_to_postcard", _c_uint32,
    _c_void_p, ctypes.POINTER(_c_void_p), ctypes.POINTER(ctypes.c_size_t),
)
_sig("atomdance_snapshot_from_postcard", _c_void_p, _c_void_p, ctypes.c_size_t)
_sig(
    "atomdance_sequence_to_postcard", _c_uint32,
    _c_void_p, ctypes.POINTER(_c_void_p), ctypes.POINTER(ctypes.c_size_t),
)
_sig("atomdance_sequence_from_postcard", _c_void_p, _c_void_p, ctypes.c_size_t)

# Document — the serialisable projection of a scene: base frame + timeline + metadata.
_sig("atomdance_document_format_version", _c_uint32)
_sig("atomdance_document_from_scene", _c_void_p, _c_void_p)
_sig("atomdance_document_destroy", None, _c_void_p)
_sig("atomdance_document_clone", _c_void_p, _c_void_p)
_sig("atomdance_document_get_frame", _c_void_p, _c_void_p)
_sig("atomdance_document_load_into_scene", _c_uint32, _c_void_p, _c_void_p)
_sig("atomdance_document_set_metadata", _c_uint32, _c_void_p, _c_uint32, ctypes.c_char_p)
_sig("atomdance_document_get_metadata", _c_void_p, _c_void_p, _c_uint32)
_sig("atomdance_document_get_format_version", _c_uint32, _c_void_p)
_sig("atomdance_document_to_json", _c_void_p, _c_void_p, _c_uint32)
_sig("atomdance_document_from_json", _c_void_p, ctypes.c_char_p)
_sig(
    "atomdance_document_to_postcard", _c_uint32,
    _c_void_p, ctypes.POINTER(_c_void_p), ctypes.POINTER(ctypes.c_size_t),
)
_sig("atomdance_document_from_postcard", _c_void_p, _c_void_p, ctypes.c_size_t)

# First-class zone objects.
_sig(
    "atomdance_zone_create_grid", _c_uint64,
    _c_void_p,
    ctypes.c_char_p,                          # label (nullable)
    _c_float, _c_float, _c_float, _c_float,   # min xy, max xy
    _c_uint32, _c_uint32,                     # cols, rows
    _c_float, _c_float, _c_float, _c_float,   # color rgba
)
_sig(
    "atomdance_zone_from_traps", _c_uint64,
    _c_void_p, ctypes.c_char_p,
    ctypes.POINTER(_c_uint64), _c_uint32,     # trap ids, count
    _c_float, _c_float, _c_float, _c_float,
)
_sig("atomdance_zone_count", _c_uint32, _c_void_p)
_sig("atomdance_zone_remove", ctypes.c_bool, _c_void_p, _c_uint64)
_sig("atomdance_zone_set_name", ctypes.c_bool, _c_void_p, _c_uint64, ctypes.c_char_p)
_sig("atomdance_zone_get_name", _c_uint32, _c_void_p, _c_uint64, ctypes.c_char_p, _c_uint32)
_sig(
    "atomdance_zone_set_color", ctypes.c_bool,
    _c_void_p, _c_uint64, _c_float, _c_float, _c_float, _c_float,
)
_sig("atomdance_zone_set_role", ctypes.c_bool, _c_void_p, _c_uint64, _c_uint32)
for _g in ("trap_count", "cols", "rows", "role"):
    _sig(f"atomdance_zone_{_g}", _c_uint32, _c_void_p, _c_uint64)

# First-class standard objects: stored Axis / ScaleBar / Grid.
_sig(
    "atomdance_axis_create", _c_uint64,
    _c_void_p,
    _c_float, _c_float,                       # origin xy
    _c_uint32,                                # kind
    _c_float, _c_float,                       # width, height
    _c_float,                                 # major spacing
    ctypes.c_bool,                            # relative
    _c_float, _c_float, _c_float, _c_float,   # color rgba
    _c_float, _c_float, _c_float,             # stroke width, tick length, tick side
    ctypes.c_int32,                           # label decimals (<0 = auto)
    _c_uint32,                                # layer
)
_sig("atomdance_axis_remove", ctypes.c_bool, _c_void_p, _c_uint64)
_sig("atomdance_axis_count", _c_uint32, _c_void_p)
_sig(
    "atomdance_axis_set_color", ctypes.c_bool,
    _c_void_p, _c_uint64, _c_float, _c_float, _c_float, _c_float,
)
_sig("atomdance_axis_set_spacing", ctypes.c_bool, _c_void_p, _c_uint64, _c_float)
_sig(
    "atomdance_scale_bar_create", _c_uint64,
    _c_void_p,
    _c_float, _c_float, _c_float,             # center xyz
    _c_float,                                 # length
    _c_float, _c_float, _c_float, _c_float,   # color rgba
    _c_float, _c_float,                       # stroke width, cap length
    _c_float, _c_float, _c_float, _c_float,   # label rgba
    _c_float,                                 # label offset
    _c_uint32,                                # layer
)
_sig("atomdance_scale_bar_remove", ctypes.c_bool, _c_void_p, _c_uint64)
_sig("atomdance_scale_bar_count", _c_uint32, _c_void_p)
_sig(
    "atomdance_scale_bar_set_color", ctypes.c_bool,
    _c_void_p, _c_uint64, _c_float, _c_float, _c_float, _c_float,
)
_sig("atomdance_scale_bar_set_length", ctypes.c_bool, _c_void_p, _c_uint64, _c_float)
_sig(
    "atomdance_grid_create", _c_uint64,
    _c_void_p,
    _c_float, _c_float, _c_float,             # origin xyz
    _c_uint32, _c_uint32,                     # cols, rows
    _c_float,                                 # spacing
    _c_float, _c_float, _c_float, _c_float,   # color rgba
    _c_float,                                 # stroke width
)
_sig("atomdance_grid_remove", ctypes.c_bool, _c_void_p, _c_uint64)
_sig("atomdance_grid_count", _c_uint32, _c_void_p)
_sig(
    "atomdance_grid_set_color", ctypes.c_bool,
    _c_void_p, _c_uint64, _c_float, _c_float, _c_float, _c_float,
)
_sig(
    "atomdance_waypoint_create", _c_uint64,
    _c_void_p,
    _c_float, _c_float,                       # position xy
    ctypes.c_char_p,                          # label (nullable)
    ctypes.c_bool,                            # show label
    _c_float, _c_float, _c_float, _c_float,   # color rgba
    _c_float,                                 # dot radius
    _c_uint32,                                # layer
)
_sig("atomdance_waypoint_remove", ctypes.c_bool, _c_void_p, _c_uint64)
_sig("atomdance_waypoint_count", _c_uint32, _c_void_p)
_sig("atomdance_waypoint_set_position", ctypes.c_bool, _c_void_p, _c_uint64, _c_float, _c_float)
_sig(
    "atomdance_waypoint_set_label", ctypes.c_bool,
    _c_void_p, _c_uint64, ctypes.c_char_p, ctypes.c_bool,
)
_sig(
    "atomdance_waypoint_set_color", ctypes.c_bool,
    _c_void_p, _c_uint64, _c_float, _c_float, _c_float, _c_float,
)
_sig("atomdance_waypoint_set_radius", ctypes.c_bool, _c_void_p, _c_uint64, _c_float)
_sig("atomdance_waypoint_set_shape", ctypes.c_bool, _c_void_p, _c_uint64, _c_uint32)
_sig("atomdance_render_set_msaa", ctypes.c_bool, _c_uint32)
_sig("atomdance_render_msaa", _c_uint32)
_sig("atomdance_render_msaa_mask", _c_uint32)
_sig("atomdance_viewer_open", _c_void_p, _c_void_p)
_sig("atomdance_viewer_open_3d", _c_void_p, _c_void_p)
_sig("atomdance_viewer_close", None, _c_void_p)
_sig("atomdance_viewer_is_open", _c_uint32, _c_void_p)
_sig("atomdance_viewer_destroy", None, _c_void_p)

# Viewer transport
_sig("atomdance_viewer_resume", None, _c_void_p)
_sig("atomdance_viewer_pause", None, _c_void_p)
_sig("atomdance_viewer_is_playing", _c_uint32, _c_void_p)
_sig("atomdance_viewer_set_speed", None, _c_void_p, _c_float)
_sig("atomdance_viewer_seek", None, _c_void_p, _c_float)
_sig(
    "atomdance_scene_render_to_buffer", _c_uint32,
    _c_void_p, _c_uint32, _c_uint32,
    ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
    ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(_c_uint32),
)
_sig(
    "atomdance_scene_render_png", _c_uint32,
    _c_void_p, _c_uint32, _c_uint32,
    ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
    ctypes.POINTER(_c_void_p), ctypes.POINTER(ctypes.c_size_t),
)
_sig(
    "atomdance_scene_export_video", _c_uint32,
    _c_void_p, ctypes.c_char_p,
    _c_uint32, _c_uint32, _c_uint32,
    ctypes.c_double, ctypes.c_double,
    ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
)
_sig(
    "atomdance_scene_get_trap_position", _c_uint32,
    _c_void_p, _c_uint64, ctypes.POINTER(_c_float), ctypes.POINTER(_c_float), ctypes.POINTER(_c_float),
)
_sig("atomdance_scene_get_trap_kind", _c_uint32, _c_void_p, _c_uint64)
_sig("atomdance_scene_get_trap_visible", _c_uint32, _c_void_p, _c_uint64)
_sig("atomdance_scene_get_atom_visible", _c_uint32, _c_void_p, _c_uint64)
_sig(
    "atomdance_scene_get_atom_color", _c_uint32,
    _c_void_p, _c_uint64, ctypes.POINTER(_c_float), ctypes.POINTER(_c_float), ctypes.POINTER(_c_float), ctypes.POINTER(_c_float),
)

# Owned heap strings: c_void_p so they can be freed with atomdance_string_free.
_sig("atomdance_scene_atom_style_json", _c_void_p, _c_void_p, _c_uint64)
_sig("atomdance_scene_trap_style_json", _c_void_p, _c_void_p, _c_uint64)
_sig(
    "atomdance_scene_get_entity_ids", _c_uint32,
    _c_void_p, _c_uint32, ctypes.POINTER(_c_uint64), _c_uint32,
)
_sig(
    "atomdance_scene_nearest_atom", _c_uint32,
    _c_void_p, _c_float, _c_float, ctypes.POINTER(_c_uint64), ctypes.POINTER(_c_float),
)

# Returns an owned heap pointer the caller must free with atomdance_string_free.
# Use c_void_p (not c_char_p, which auto-copies and drops the pointer → leak).
_sig(
    "atomdance_scene_export_svg", _c_void_p,
    _c_void_p, _c_float, _c_float,
    _c_float, _c_float, _c_float, _c_float,
)

# (atomdance_string_free declared above alongside JSON entry points)

# Snapshots

_sig("atomdance_snapshot_create", _c_void_p, _c_void_p)
_sig("atomdance_snapshot_restore", None, _c_void_p, _c_void_p)
_sig("atomdance_snapshot_clone", _c_void_p, _c_void_p)
_sig("atomdance_snapshot_destroy", None, _c_void_p)

# Hit-testing

_sig(
    "atomdance_scene_pick", _c_uint32,
    _c_void_p, _c_float, _c_float, _c_float,
    ctypes.POINTER(_c_uint32), ctypes.POINTER(_c_uint64), ctypes.POINTER(_c_float),
    _c_uint32,
)
_sig(
    "atomdance_scene_screen_to_world", _c_uint32,
    _c_void_p, _c_float, _c_float, _c_float, _c_float,
    ctypes.POINTER(_c_float), ctypes.POINTER(_c_float),
)

# Validation

_sig(
    "atomdance_scene_overlapping_atoms", _c_uint32,
    _c_void_p, _c_float,
    ctypes.POINTER(_c_uint64), ctypes.POINTER(_c_uint64), ctypes.POINTER(_c_float),
    _c_uint32,
)
_sig(
    "atomdance_scene_overlapping_traps", _c_uint32,
    _c_void_p, _c_float,
    ctypes.POINTER(_c_uint64), ctypes.POINTER(_c_uint64), ctypes.POINTER(_c_float),
    _c_uint32,
)
_sig(
    "atomdance_scene_atoms_outside_rect", _c_uint32,
    _c_void_p, _c_float, _c_float, _c_float, _c_float,
    ctypes.POINTER(_c_uint64), _c_uint32,
)
_sig(
    "atomdance_zone_atoms_inside", _c_uint32,
    _c_void_p, _c_uint64, ctypes.POINTER(_c_uint64), _c_uint32,
)
_sig(
    "atomdance_scene_traps_outside_rect", _c_uint32,
    _c_void_p, _c_float, _c_float, _c_float, _c_float,
    ctypes.POINTER(_c_uint64), _c_uint32,
)

# Selection

_sig("atomdance_scene_select", None, _c_void_p, _c_uint32, _c_uint64)
_sig("atomdance_scene_deselect", None, _c_void_p, _c_uint32, _c_uint64)
_sig("atomdance_scene_toggle_select", None, _c_void_p, _c_uint32, _c_uint64)
_sig("atomdance_scene_clear_selection", None, _c_void_p)
_sig("atomdance_scene_is_selected", _c_uint32, _c_void_p, _c_uint32, _c_uint64)
_sig("atomdance_scene_selection_count", _c_uint32, _c_void_p)
_sig(
    "atomdance_scene_get_selected", _c_uint32,
    _c_void_p, ctypes.POINTER(_c_uint32), ctypes.POINTER(_c_uint64), _c_uint32,
)
_sig(
    "atomdance_scene_set_selection_style", None,
    _c_void_p, _c_float, _c_float, _c_float, _c_float, _c_float, _c_float,
)

# Entity label styling

_sig(
    "atomdance_scene_set_trap_label", None,
    _c_void_p, _c_uint64, ctypes.c_char_p,
    _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_uint32, _c_float, _c_float,
)
_sig(
    "atomdance_scene_set_atom_label", None,
    _c_void_p, _c_uint64, ctypes.c_char_p,
    _c_float, _c_float, _c_float, _c_float,
    _c_float, _c_uint32, _c_float, _c_float,
)

# Viewer events

_sig(
    "atomdance_viewer_poll_event", _c_uint32,
    _c_void_p,
    ctypes.POINTER(_c_uint32), ctypes.POINTER(_c_uint32), ctypes.POINTER(_c_uint64),
    ctypes.POINTER(_c_float), ctypes.POINTER(_c_float),
)
