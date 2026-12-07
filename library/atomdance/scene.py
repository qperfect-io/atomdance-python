# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""High-level Pythonic wrapper around the atomdance C FFI."""

from __future__ import annotations

import ctypes
import contextlib
import functools
import inspect
import json
import math
import numbers
import os
import time
from enum import IntEnum
from typing import Any, List, Optional, Sequence as _Seq, Tuple, Union

from atomdance._ffi import AtomDanceError, _check, _lib
from atomdance.color import Color, _resolve_color
from atomdance.gantt import Gantt

# Cross-language enums come from the core library via `cargo xtask gen-enums`.
# The generator writes _generated_enums.py; edit atomdance-rs/enums.toml to
# change variants, then regenerate. See CONTRIBUTING.md.
from atomdance._generated_enums import (  # noqa: F401
    Anchor,
    AxisKind,
    BudgetKind,
    CcdBackground,
    CcdForeground,
    Curve,
    Easing,
    EventCategory,
    HudCorner,
    GateAnimation,
    Layer,
    MarkerShape,
    Sensor,
    TrapKind,
    ZoneRole,
)

# Public type aliases used across the API surface and re-exported for callers
# who type their own code. A colour is a Color, a hex string/int, or an RGB[A]
# tuple; a position is an (x, y) or (x, y, z) tuple/list.
ColorLike = Union[str, int, Tuple[float, ...], Color]
PositionLike = Union[Tuple[float, ...], List[float]]


def _clear(background) -> Tuple[float, float, float, float]:
    # None asks the renderer for the scene's own background (negative alpha).
    return (0.0, 0.0, 0.0, -1.0) if background is None else _resolve_color(background)


def _take_str(raw, error: str = "atomdance call returned no data") -> str:
    """Decode an owned string from the library and free it. A null pointer
    raises the error the call recorded, else ``RuntimeError(error)``."""
    if not raw:
        _check()
        raise RuntimeError(error)
    try:
        return ctypes.string_at(raw).decode("utf-8")
    finally:
        _lib.atomdance_string_free(raw)


def _take_json(raw) -> Any:
    """Like :func:`_take_str`, parsed as JSON."""
    return json.loads(_take_str(raw))


def _from_json(fn, s: str, what: str):
    """Handle built by ``fn`` from a JSON string; ``ValueError`` on failure."""
    handle = fn(s.encode("utf-8"))
    if not handle:
        _check()
        raise ValueError(f"{what}.from_json: failed to parse JSON")
    return handle


def _to_postcard(fn, h, what: str) -> bytes:
    """Bytes written by ``fn(h, &ptr, &len)``, freed after copying."""
    out_ptr = ctypes.c_void_p()
    out_len = ctypes.c_size_t()
    ok = fn(h, ctypes.byref(out_ptr), ctypes.byref(out_len))
    if not ok or not out_ptr.value:
        _check()
        raise RuntimeError(f"{what}.to_postcard failed")
    try:
        return ctypes.string_at(out_ptr, out_len.value)
    finally:
        _lib.atomdance_bytes_free(out_ptr, out_len.value)


def _from_postcard(fn, data: bytes, what: str):
    """Handle built by ``fn(ptr, len)`` from a postcard buffer; ``ValueError``
    on failure."""
    buf = (ctypes.c_uint8 * len(data)).from_buffer_copy(data)
    handle = fn(ctypes.cast(buf, ctypes.c_void_p), len(data))
    if not handle:
        _check()
        raise ValueError(f"{what}.from_postcard: failed to parse buffer")
    return handle


def _out_floats(fn, n: int, *args) -> Optional[Tuple[float, ...]]:
    """Call ``fn(*args, &f_0, ..., &f_{n-1})`` and return the floats, or
    ``None`` when ``fn`` returns 0."""
    out = [ctypes.c_float() for _ in range(n)]
    ok = fn(*args, *(ctypes.byref(v) for v in out))
    if ok is not None and not ok:
        return None
    return tuple(v.value for v in out)


def _pos(x_or_pos, y=None, z=0.0):
    """Normalize position arguments: accept an (x, y[, z]) sequence (tuple,
    list, numpy row) or separate floats."""
    if not isinstance(x_or_pos, numbers.Real):
        p = x_or_pos
        return float(p[0]), float(p[1]), float(p[2]) if len(p) > 2 else 0.0
    if y is None:
        raise TypeError("Position requires (x, y) or a tuple/list")
    return float(x_or_pos), float(y), float(z)


def _layer(layer) -> int:
    """A :class:`Layer`, its int value, or its name in any case."""
    if not isinstance(layer, str):
        return int(layer)
    try:
        return int(Layer[layer.upper()])
    except KeyError:
        names = ", ".join(m.name.lower() for m in Layer)
        raise ValueError(f"Unknown layer {layer!r}; expected one of: {names}") from None


def _rgba(r_or_color, g=None, b=None, a=1.0) -> Tuple[float, float, float, float]:
    """One colour-like value, or separate ``r, g, b[, a]`` floats."""
    if g is None:
        return _resolve_color(r_or_color)
    return float(r_or_color), float(g), float(b), float(a)


class Frame:
    """An opaque snapshot of scene state."""

    def __init__(self, handle):
        self._h = handle

    def __del__(self):
        if getattr(self, "_h", None):
            _lib.atomdance_snapshot_destroy(self._h)
            self._h = None

    def clone(self) -> "Frame":
        """Return an independent copy of this snapshot."""
        return Frame(_lib.atomdance_snapshot_clone(self._h))

    def to_json(self, *, pretty: bool = False) -> str:
        """Serialise this snapshot to a JSON string.

        Entity IDs (:class:`Trap`, :class:`Atom`, :class:`Shape`) survive the
        round-trip, so handles saved alongside the JSON keep resolving after
        :meth:`Frame.from_json`. Pass ``pretty=True`` for human-readable
        indented JSON.
        """
        return _take_str(_lib.atomdance_snapshot_to_json(self._h, 1 if pretty else 0),
                         "Frame.to_json failed")

    @staticmethod
    def from_json(s: str) -> "Frame":
        """Rebuild a snapshot from a string produced by :meth:`to_json`."""
        return Frame(_from_json(_lib.atomdance_snapshot_from_json, s, "Frame"))

    def to_postcard(self) -> bytes:
        """Serialise this snapshot to a compact binary buffer (postcard wire format).

        Rust-to-Rust only; prefer :meth:`to_json` for cross-language
        archival.
        """
        return _to_postcard(_lib.atomdance_snapshot_to_postcard, self._h, "Frame")

    @staticmethod
    def from_postcard(data: bytes) -> "Frame":
        """Rebuild a snapshot from bytes produced by :meth:`to_postcard`."""
        return Frame(_from_postcard(_lib.atomdance_snapshot_from_postcard, data, "Frame"))


# Ownership kind for entity refs passed to Sequence FFI.
_REF_KIND_SCENE = 0
_REF_KIND_SEQ = 1


def _collect(call, *types, cap=256):
    """Run ``call(*buffers, cap)``, an FFI query that fills one buffer per
    ctypes type in ``types`` up to ``cap`` and returns the count written,
    doubling ``cap`` until every result fits. Returns the count and buffers."""
    while True:
        bufs = [(t * cap)() for t in types]
        n = call(*bufs, cap)
        if n < cap:
            return n, bufs
        cap *= 2


# Scalar style fields per builder kind; each maps to
# ``atomdance_<kind>_style_set_<field>``.
_STYLE_SCALARS = {
    "atom": ("radius", "glow", "glow_radius", "glow_core", "opacity", "emission"),
    "trap": ("radius", "glow", "glow_radius", "glow_core", "stroke_width", "opacity"),
}


@contextlib.contextmanager
def _style_builder(kind: str, *, color=None, shape=None, border_color=None,
                   border_width=None, border=None, **scalars):
    """A native ``kind`` (``"atom"`` or ``"trap"``) style builder with only the
    given fields set, freed on exit. Only atoms take a border."""
    unknown = set(scalars) - set(_STYLE_SCALARS[kind])
    if kind != "atom" and (border_color, border_width, border) != (None, None, None):
        unknown.add("border")
    if unknown:
        raise TypeError(f"unexpected {kind} style keyword(s): {', '.join(sorted(unknown))}")
    b = getattr(_lib, f"atomdance_{kind}_style_new")()
    try:
        def put(field, *args):
            getattr(_lib, f"atomdance_{kind}_style_set_{field}")(b, *args)
        if color is not None:
            put("color", *_resolve_color(color))
        for field, value in scalars.items():
            if value is not None:
                put(field, value)
        if shape is not None:
            put("shape", int(shape))
        if border_color is not None and border_width is not None:
            put("border", *_resolve_color(border_color), float(border_width))
        elif border is not None:
            (br, bg, bb, ba), bw = border
            put("border", br, bg, bb, ba, bw)
        yield b
    finally:
        getattr(_lib, f"atomdance_{kind}_style_free")(b)


def _set_label(fn, h, entity_id, text, color=(1, 1, 1, 1), scale=0.25, anchor=0,
               offset=(0, 0)) -> None:
    """Set (or clear, with ``text=None``) an atom or trap label via ``fn``."""
    r, g, b, a = _resolve_color(color)
    lbl = text.encode("utf-8") if text is not None else None
    fn(h, entity_id, lbl, r, g, b, a, float(scale), int(anchor),
       float(offset[0]), float(offset[1]))
    _check()


def _entity_ref(handle, types: tuple = ()) -> Tuple[int, int]:
    """Extract (kind, id) from an entity handle for Sequence FFI calls.

    Accepts a handle of one of ``types`` (default: Atom, Trap or Shape) or a
    raw ``int`` (assumed scene-owned, of the kind the call expects).
    """
    if isinstance(handle, int):
        return (_REF_KIND_SCENE, int(handle))
    types = types or (Atom, Trap, Shape)
    if not isinstance(handle, types):
        names = ", ".join(t.__name__ for t in types)
        raise TypeError(f"expected one of {names} or an int id, not {type(handle).__name__}")
    kind = getattr(handle, "_kind", _REF_KIND_SCENE)
    return (int(kind), int(handle._id))


# Two entity-code tables cross the FFI. The event/timeline lane uses
# ``_ENTITY_KIND_NAMES`` (0 atom, 1 trap, 2 shape); picking, selection and
# viewer events use ``_pick_entity`` (0 trap, 1 atom, 2 shape).
_ENTITY_KIND_NAMES = {0: "atom", 1: "trap", 2: "shape"}
_ENTITY_KIND_CODES = {name: code for code, name in _ENTITY_KIND_NAMES.items()}


def _pick_entity(scene, code: int, raw_id: int):
    """Handle for a pick/selection type code (0 trap, 1 atom, 2 shape)."""
    return (Trap, Atom, Shape)[min(code, 2)](scene, raw_id)


def _entity_kind(handle) -> int:
    """Event-lane entity code for a handle: 0 atom, 1 trap, 2 shape."""
    if isinstance(handle, Trap):
        return 1
    if isinstance(handle, Shape):
        return 2
    return 0


class SpawnedHandleError(TypeError):
    """Raised when a spawned handle is used where a scene entity is needed.

    A handle from a ``spawn_*`` call names an entity that exists only from its
    spawn time on, so there is no fixed scene entity behind it to read or
    edit. Give it its style, label and role in the spawn call itself, and pass
    the handle to timeline calls (moves, colour changes, :meth:`Sequence.despawn`
    …) to animate it.
    """


def _object_id(handle, cls) -> int:
    """The id of an object handle (an Aod, a Gate, ...), checked to be a ``cls``."""
    if not isinstance(handle, cls):
        raise TypeError(f"expected a {cls.__name__}, not {type(handle).__name__}")
    return handle._id


def _live_id(handle) -> int:
    """The scene id behind a scene-owned handle (or a raw int id); raise for a
    spawned one."""
    if isinstance(handle, numbers.Integral):
        return int(handle)
    if getattr(handle, "_kind", _REF_KIND_SCENE) == _REF_KIND_SEQ:
        raise SpawnedHandleError(
            f"{handle!r} is a spawned handle with no scene entity behind it; "
            "pass its style to the spawn call and use it in timeline calls"
        )
    return handle._id


def _sel_ref(entity) -> Tuple[int, int]:
    """(type code, id) for the selection calls, which take traps and atoms."""
    if isinstance(entity, (Trap, Atom)):
        return (0 if isinstance(entity, Trap) else 1), _live_id(entity)
    raise TypeError(f"only traps and atoms can be selected, not {entity!r}")


def _scene_owned(cls):
    """Make every public method and property of an entity handle class raise
    :class:`SpawnedHandleError` when called on a spawned handle."""
    def guard(fn):
        @functools.wraps(fn)
        def wrapper(self, *args, **kwargs):
            _live_id(self)
            return fn(self, *args, **kwargs)
        return wrapper

    for name, attr in list(vars(cls).items()):
        if name.startswith("_"):
            continue
        if isinstance(attr, property):
            setattr(cls, name, property(guard(attr.fget), attr.fset, attr.fdel, attr.__doc__))
        elif callable(attr):
            setattr(cls, name, guard(attr))
    return cls


# Spawn templates: a spawn call builds its entity on this scratch scene with
# the ordinary add/style calls, the core copies it into the spawn, and the
# template is removed again. Spawned entities so take every option their
# ``add_*`` counterparts take.
_template_scene: Optional["Scene"] = None


def _spawn_from(spawn, build, role=None) -> int:
    """Build a template with ``build(scratch_scene)``, pass it to
    ``spawn(scratch_handle, template_id, role_id)`` and return the spawn id."""
    global _template_scene
    if _template_scene is None:
        _template_scene = Scene()
    t = build(_template_scene)
    try:
        sid = spawn(_template_scene._h, t._id, 0 if role is None else role._id)
        _check()
    finally:
        t.remove()
    return int(sid)


def _with_color_radius(style, color, radius) -> dict:
    """Fold a spawn call's ``color``/``radius`` (``<= 0`` means unset) into its
    style keywords."""
    if color is not None:
        style["color"] = color
    if radius is not None and radius > 0:
        style["radius"] = radius
    return style


def _atom_template(pos, color, radius, style):
    style = _with_color_radius(style, color, radius)

    def build(s):
        a = s.add_atom(pos)
        if style:
            a.set_style(**style)
        return a
    return build


def _trap_template(pos, kind, color, radius, style):
    style = _with_color_radius(style, color, radius)

    def build(s):
        t = s.add_trap(pos, kind=kind if kind is not None else TrapKind.STATIC)
        if style:
            t.set_style(**style)
        return t
    return build


def _rect_template(min_xy, max_xy, fill, stroke, stroke_width, kwargs):
    kwargs.setdefault("layer", Layer.DEFAULT)
    return lambda s: s.add_rect(
        float(min_xy[0]), float(min_xy[1]), float(max_xy[0]), float(max_xy[1]),
        fill=fill, stroke=stroke, stroke_width=stroke_width, **kwargs)


def _circle_template(center, radius, fill, stroke, stroke_width, kwargs):
    cx, cy, cz = _pos(center)
    return lambda s: s.add_circle(
        cx, cy, cz, radius=float(radius),
        fill=fill, stroke=stroke, stroke_width=stroke_width, **kwargs)


# Motion-profile encoding (FFI header):
#   curve_kind: a `Curve` value, or 0xFFFFFFFF for None (use the sequence
#               default); StaPolynomial reads coeffs
#   budget_kind: a `BudgetKind` value (only meaningful for ConstantJerk;
#               Linear/StaPolynomial read budget_value as v_max)
#   duration < 0 → None (unpinned)
_CURVE_NONE = 0xFFFFFFFF


def _coeffs_array(coeffs):
    """Flatten optional ``coeffs`` into a (ctypes float array, length) pair."""
    if not coeffs:
        return None, 0
    arr = (ctypes.c_float * len(coeffs))(*[float(c) for c in coeffs])
    return arr, len(coeffs)


def _profile_args(profile: Optional["Profile"], *, allow_default: bool = True):
    """FFI arguments ``(curve, budget_kind, budget_value, duration, coeffs,
    n_coeffs)`` for a profile; ``None`` selects the sequence default where
    ``allow_default`` is set."""
    if profile is None:
        if not allow_default:
            raise TypeError("profile is required")
        curve, bkind, bval, dur, coeffs = _CURVE_NONE, 0, 0.0, -1.0, None
    else:
        curve, bkind, bval, dur, coeffs = profile._encode()
    return (curve, bkind, bval, dur, *_coeffs_array(coeffs))


def move_duration(distance: float, profile: "Profile") -> float:
    """How long an (unpinned) move of ``distance`` takes under ``profile``,
    computed without a scene. The duration follows the profile's own
    peak/average factor — e.g. ``distance/v_max`` for :class:`Linear`,
    ``1.5·distance/v_peak`` for a velocity-budgeted :class:`ConstantJerk`.

    >>> move_duration(10.0, Linear(v_max=5.0))
    2.0
    >>> move_duration(10.0, ConstantJerk(velocity=5.0))
    3.0
    """
    curve, bkind, bval, _dur, arr, n = _profile_args(profile, allow_default=False)
    return float(
        _lib.atomdance_motion_profile_duration(curve, bkind, bval, arr, n, float(distance))
    )


def set_render_msaa(samples: int) -> bool:
    """Set the MSAA sample count for offscreen rendering (``1`` = off; ``2``/``4``/``8``).

    Anti-aliases the polygon/line geometry in raster renders and snapshots
    (:meth:`Scene.render_to_buffer`, ``_repr_png_``). Takes effect on the next render.
    Returns ``False`` if no GPU is available.
    """
    return bool(_lib.atomdance_render_set_msaa(int(samples)))


def register_font(path: "str | os.PathLike") -> None:
    """Load a font file (``.ttf``/``.otf``) so text shapes can use it by family name.

    The font is available to every scene and renderer in this process. Select
    it with :meth:`Shape.set_font` or the ``font=`` argument of
    :meth:`Scene.add_text`, using the family name stored in the file (e.g.
    ``"Rajdhani"``, not the file name). Raises :class:`AtomDanceError` if the
    file cannot be read or holds no font.

    >>> register_font("fonts/Rajdhani-SemiBold.ttf")
    >>> scene.add_text(0, 12, text="Entangling", font="Rajdhani", weight=600)
    """
    if not _lib.atomdance_register_font_file(os.fsencode(path)):
        _check()


def render_msaa() -> int:
    """The current offscreen MSAA sample count (``1`` = off)."""
    return int(_lib.atomdance_render_msaa())


def supported_msaa() -> "list[int]":
    """MSAA sample counts this GPU supports for offscreen rendering.

    E.g. ``[1, 2, 4, 8]``; always includes ``1`` and ``4``. Pass any of these to
    :func:`set_render_msaa` (other values are clamped to the nearest supported).
    Empty if no GPU is available.
    """
    mask = int(_lib.atomdance_render_msaa_mask())
    return [n for n in (1, 2, 4, 8, 16) if mask & n]


def _waypoints_array(points: "_Seq"):
    """Flatten an iterable of points (tuples/lists, or 2-tuples) into a ctypes
    float array and its length, for the path-move FFI."""
    flat: List[float] = []
    for p in points:
        x, y, z = _pos(p)
        flat += [x, y, z]
    return (ctypes.c_float * len(flat))(*flat), len(flat) // 3


class Profile:
    """Base class for motion profiles used by :meth:`Sequence.move`.

    A profile bundles a *curve* (the trajectory shape) with a *constraint
    budget* (the velocity/acceleration/jerk ceiling that sets the timing) and an
    optional pinned ``duration``. Each move computes its own duration from the
    budget; a pinned ``duration`` is honoured only if it is feasible — too fast
    for the budget and compilation raises :class:`~atomdance._ffi.AtomDanceError`
    (``CompileFailure``) at :meth:`Scene.play` / :meth:`Sequence.duration` time.

    Use a concrete subclass: :class:`Linear`, :class:`ConstantJerk`,
    :class:`MinJerk`, :class:`Smooth7`, or :class:`StaPolynomial`.

    Examples
    --------
    >>> seq.move(tw, (5, 0), profile=ConstantJerk(velocity=5.0))   # budget-driven
    >>> seq.move(tw, (5, 0), profile=Linear(v_max=2.0, duration=2.5))  # pinned, feasible
    >>> seq.move(tw, (5, 0), profile=Linear(v_max=1.0, duration=0.1))  # raises at play()
    """

    # The velocity-budgeted curves (Linear, MinJerk, Smooth7) only set
    # ``_CURVE``; the other profiles override ``__init__`` and ``_encode``.
    _CURVE: int

    def __init__(self, v_max: float, duration: Optional[float] = None) -> None:
        self.v_max = float(v_max)
        self.duration = duration

    def _encode(self):
        """Return ``(curve_kind, budget_kind, budget_value, duration, coeffs)``.

        ``duration`` is a float (``< 0`` means unpinned); ``coeffs`` is a list or
        ``None``."""
        return self._CURVE, BudgetKind.VELOCITY, self.v_max, _dur_or_unpinned(self.duration), None


def _dur_or_unpinned(duration) -> float:
    """A pinned ``duration`` as a float, or ``-1.0`` for unpinned (``None``)."""
    return -1.0 if duration is None else float(duration)


class Linear(Profile):
    """Constant-velocity move (triangular position ramp), capped at ``v_max``.

    >>> seq.move(tw, (4, 0), profile=Linear(v_max=2.0))            # 2 s
    >>> seq.move(tw, (4, 0), profile=Linear(v_max=2.0, duration=3.0))  # slower, pinned
    """

    _CURVE = Curve.LINEAR


class ConstantJerk(Profile):
    """Smooth trapezoidal S-curve. Budgeted by exactly one of ``velocity``,
    ``acceleration``, or ``jerk`` (acceleration is what real transport is usually
    budgeted by).

    >>> seq.move(tw, (5, 0), profile=ConstantJerk(velocity=5.0))
    >>> seq.move(tw, (5, 0), profile=ConstantJerk(acceleration=4.0))
    """

    def __init__(
        self,
        velocity: Optional[float] = None,
        acceleration: Optional[float] = None,
        jerk: Optional[float] = None,
        duration: Optional[float] = None,
    ) -> None:
        set_budgets = [
            (k, v)
            for k, v in (
                (BudgetKind.VELOCITY, velocity),
                (BudgetKind.ACCELERATION, acceleration),
                (BudgetKind.JERK, jerk),
            )
            if v is not None and v > 0.0
        ]
        if len(set_budgets) != 1:
            raise TypeError(
                "ConstantJerk requires exactly one of velocity/acceleration/jerk"
            )
        self._budget_kind, value = set_budgets[0]
        self.value = float(value)
        self.duration = duration

    def _encode(self):
        return (
            Curve.CONSTANT_JERK,
            self._budget_kind,
            self.value,
            _dur_or_unpinned(self.duration),
            None,
        )


class MinJerk(Profile):
    """STA minimum-jerk curve (shortcut-to-adiabaticity), velocity-budgeted.

    >>> seq.move(tw, (5, 0), profile=MinJerk(v_max=5.0))
    """

    _CURVE = Curve.MIN_JERK


class Smooth7(Profile):
    """STA 7th-order smooth curve (continuous up to snap), velocity-budgeted.

    >>> seq.move(tw, (5, 0), profile=Smooth7(v_max=5.0))
    """

    _CURVE = Curve.SMOOTH_7


class StaPolynomial(Profile):
    """STA polynomial curve with explicit ``coeffs``, velocity-budgeted by ``v_max``.

    >>> seq.move(tw, (5, 0), profile=StaPolynomial([10, -15, 6], v_max=5.0))
    """

    def __init__(
        self,
        coeffs: "_Seq",
        v_max: float,
        duration: Optional[float] = None,
    ) -> None:
        self.coeffs = list(coeffs)
        self.v_max = float(v_max)
        self.duration = duration

    def _encode(self):
        return (
            Curve.STA_POLYNOMIAL,
            BudgetKind.VELOCITY,
            self.v_max,
            _dur_or_unpinned(self.duration),
            self.coeffs,
        )


class _Handle:
    """Identity shared by every scene handle: handles to the same object
    compare and hash equal, and ``int(handle)`` is the id sent over FFI."""

    def __init__(self, scene: "Scene", raw_id: int, kind: int = _REF_KIND_SCENE):
        self._scene = scene
        self._id = raw_id
        self._kind = kind

    def __repr__(self) -> str:
        tag = "seq" if self._kind == _REF_KIND_SEQ else "scene"
        return f"{type(self).__name__}({self._id}, {tag})"

    def __int__(self) -> int:
        return self._id

    def __eq__(self, other):
        return (type(other) is type(self) and self._id == other._id
                and self._kind == other._kind)

    def __hash__(self):
        return hash((type(self).__name__, self._kind, self._id))


class _ObjectHandle(_Handle):
    """A first-class scene object; always scene-owned."""

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._id})"

    @property
    def id(self) -> int:
        """The stable u64 handle of this object."""
        return self._id


class _StoredObject(_ObjectHandle):
    """A stored annotation object whose FFI calls are
    ``atomdance_<_PREFIX>_set_color`` / ``_remove``."""

    _PREFIX = ""

    def set_color(self, color: ColorLike):
        """Set the object's colour (every line, fill and label it draws; a
        zone also tints its traps)."""
        r, g, b, a = _resolve_color(color)
        getattr(_lib, f"atomdance_{self._PREFIX}_set_color")(
            self._scene._h, self._id, r, g, b, a)
        _check()
        return self

    def remove(self) -> None:
        """Remove the object and its backing shapes (traps it covers stay)."""
        getattr(_lib, f"atomdance_{self._PREFIX}_remove")(self._scene._h, self._id)
        _check()


@_scene_owned
class Trap(_Handle):
    """Handle to a trap entity in a scene."""

    @property
    def position(self) -> Tuple[float, float, float]:
        """Current (x, y, z) position."""
        p = _out_floats(_lib.atomdance_scene_get_trap_position, 3, self._scene._h, self._id)
        if p is None:
            raise KeyError(f"Invalid trap {self._id}")
        return p

    @property
    def kind(self) -> "TrapKind":
        """Whether this trap is STATIC or DYNAMIC."""
        v = _lib.atomdance_scene_get_trap_kind(self._scene._h, self._id)
        if v == 0xFFFF:
            raise KeyError(f"Invalid trap {self._id}")
        return TrapKind(v)

    @property
    def style(self) -> dict:
        """The trap's displayed style as a dict: every field (``color``,
        ``radius``, ``shape``, ``opacity``, ``label``, ``stroke_width``,
        ``glow``, ``glow_radius``, ``glow_core``) with the theme's trap or
        tweezer defaults filled in for fields never set. Colours are
        ``{"r", "g", "b", "a"}`` dicts.

        .. code-block:: python

            t = scene.add_tweezer((0, 0))
            t.style["radius"]     # the theme's tweezer radius
        """
        return _take_json(_lib.atomdance_scene_trap_style_json(self._scene._h, self._id))

    @property
    def visible(self) -> bool:
        """Whether this trap is visible."""
        v = _lib.atomdance_scene_get_trap_visible(self._scene._h, self._id)
        if v == 0xFFFF:
            raise KeyError(f"Invalid trap {self._id}")
        return bool(v)

    def set_position(self, x_or_pos, y=None, z=0.0) -> "Trap":
        """Instantly reposition this trap."""
        x, y, z = _pos(x_or_pos, y, z)
        _lib.atomdance_scene_set_trap_position(self._scene._h, self._id, x, y, z)
        _check()
        return self

    def set_visibility(self, visible: bool) -> "Trap":
        """Set whether this trap is visible."""
        _lib.atomdance_scene_set_trap_visible(self._scene._h, self._id, int(visible))
        _check()
        return self

    def set_style(self, **kwargs) -> "Trap":
        """Set trap style. Same kwargs as Scene.set_trap_style."""
        self._scene.set_trap_style(self, **kwargs)
        return self

    def move_in(self, x_or_pos, y=None, z=0.0, *, duration: float = 0.3) -> "Trap":
        """Move this trap to a new position over ``duration`` (physical, see
        :meth:`Scene.move_atom_in`)."""
        x, y, z = _pos(x_or_pos, y, z)
        self._scene.move_trap_in(self, x, y, z, duration=duration)
        return self

    def set_label(self, text=None, *, color=(1, 1, 1, 1), scale=0.25, anchor=0, offset=(0, 0)) -> "Trap":
        """Set a label on this trap."""
        _set_label(_lib.atomdance_scene_set_trap_label, self._scene._h, self._id,
                   text, color, scale, anchor, offset)
        return self

    def remove(self) -> None:
        """Remove this trap from the scene."""
        self._scene.remove_trap(self)


@_scene_owned
class Atom(_Handle):
    """Handle to an atom entity in a scene.

    ``_kind`` is 0 for a scene-owned atom (``scene.add_atom(...)``) and 1 for a
    sequence-spawned atom (``sequence.spawn_atom(...)``). Sequence-spawned
    handles are only meaningful when passed back into the same sequence; their
    underlying scene ID changes across seeks.
    """

    @property
    def position(self) -> Tuple[float, float, float]:
        """Current (x, y, z) position."""
        return self._scene.get_atom_position(self)

    @property
    def color(self) -> Tuple[float, float, float, float]:
        """Current (r, g, b, a) colour."""
        c = _out_floats(_lib.atomdance_scene_get_atom_color, 4, self._scene._h, self._id)
        if c is None:
            raise KeyError(f"Invalid atom {self._id}")
        return c

    @property
    def style(self) -> dict:
        """The atom's displayed style as a dict: every field (``color``,
        ``radius``, ``shape``, ``opacity``, ``label``, ``border``, ``glow``,
        ``glow_radius``, ``glow_core``, ``emission``) with role and theme
        defaults filled in for fields the atom does not set. Colours are
        ``{"r", "g", "b", "a"}`` dicts.

        .. code-block:: python

            a = scene.add_atom((0, 0))
            a.set_style(radius=0.5)
            a.style["radius"]     # 0.5
            a.style["color"]      # the theme's atom colour
        """
        return _take_json(_lib.atomdance_scene_atom_style_json(self._scene._h, self._id))

    @property
    def visible(self) -> bool:
        """Whether this atom is visible."""
        v = _lib.atomdance_scene_get_atom_visible(self._scene._h, self._id)
        if v == 0xFFFF:
            raise KeyError(f"Invalid atom {self._id}")
        return bool(v)

    def set_position(self, x_or_pos, y=None, z=0.0) -> "Atom":
        """Move the atom to ``(x, y, z)`` immediately."""
        x, y, z = _pos(x_or_pos, y, z)
        self._scene.set_atom_position(self, x, y, z)
        return self

    def set_color(self, r_or_color, g=None, b=None, a=1.0) -> "Atom":
        """Set the atom's colour immediately. Accepts a ``Color``, hex, name, or ``r, g, b[, a]``."""
        r, g, b, a = _rgba(r_or_color, g, b, a)
        self._scene.set_atom_color(self, r, g, b, a)
        return self

    def set_visibility(self, visible: bool) -> "Atom":
        """Set whether this atom is visible."""
        self._scene.set_atom_visible(self, visible)
        return self

    def set_style(self, **kwargs) -> "Atom":
        """Set atom style. Same kwargs as Scene.set_atom_style."""
        self._scene.set_atom_style(self, **kwargs)
        return self


    def set_role(self, role: Optional["Role"]) -> "Atom":
        """Give the atom a :class:`Role` (a named style), or clear it with
        ``None``. The atom's own style overrides still win over the role."""
        rid = 0 if role is None else role._id
        if not _lib.atomdance_scene_set_atom_role(self._scene._h, self._id, rid):
            _check()
        return self

    def move_in(self, x_or_pos, y=None, z=0.0, *, duration: float = 0.3) -> "Atom":
        """Move this atom to a new position over ``duration`` seconds.

        Physical: a constant-jerk S-curve pinned to ``duration``, not a visual
        easing (see :meth:`Scene.move_atom_in`)."""
        x, y, z = _pos(x_or_pos, y, z)
        self._scene.move_atom_in(self, x, y, z, duration=duration)
        return self

    def animate_color(self, r_or_color, g=None, b=None, a=1.0, *,
                      duration: float = 0.3, easing: Optional["Easing"] = None) -> "Atom":
        """Smoothly transition this atom's colour."""
        r, g, b, a = _rgba(r_or_color, g, b, a)
        self._scene.animate_color(
            self, r, g, b, a, duration=duration,
            easing=easing if easing is not None else Easing.CUBIC_IN_OUT)
        return self

    def set_label(self, text=None, *, color=(1, 1, 1, 1), scale=0.25, anchor=0, offset=(0, 0)) -> "Atom":
        """Set a label on this atom."""
        _set_label(_lib.atomdance_scene_set_atom_label, self._scene._h, self._id,
                   text, color, scale, anchor, offset)
        return self

    def remove(self) -> None:
        """Remove this atom from the scene."""
        self._scene.remove_atom(self)


@_scene_owned
class Shape(_Handle):
    """Handle to a shape entity in a scene."""

    def set_visibility(self, visible: bool) -> "Shape":
        """Set whether this shape is visible."""
        _lib.atomdance_scene_set_shape_visible(self._scene._h, self._id, int(visible))
        _check()
        return self

    def set_fill(self, r_or_color, g=None, b=None, a=1.0) -> "Shape":
        """Set the fill colour. Accepts Color, hex string, (r,g,b[,a]), or None to clear."""
        if r_or_color is None:
            r, g, b, a = 0.0, 0.0, 0.0, 0.0
        else:
            r, g, b, a = _rgba(r_or_color, g, b, a)
        _lib.atomdance_scene_set_shape_fill(self._scene._h, self._id, r, g, b, a)
        _check()
        return self

    def set_stroke(self, r_or_color, g=None, b=None, a=1.0, *, width: float = 0.03) -> "Shape":
        """Set the stroke. Accepts Color, hex string, (r,g,b[,a]), or None to clear.
        ``width`` is in world units."""
        if r_or_color is None:
            _lib.atomdance_scene_set_shape_stroke(self._scene._h, self._id, 0, 0, 0, 0, 0)
            _check()
            return self
        r, g, b, a = _rgba(r_or_color, g, b, a)
        _lib.atomdance_scene_set_shape_stroke(self._scene._h, self._id, r, g, b, a, width)
        _check()
        return self

    def set_opacity(self, opacity: float) -> "Shape":
        """Set shape opacity (0.0 = invisible, 1.0 = fully opaque)."""
        _lib.atomdance_scene_set_shape_opacity(self._scene._h, self._id, opacity)
        _check()
        return self

    def set_dash(self, dash: float, gap: Optional[float] = None) -> "Shape":
        """Dash the stroke: ``dash`` on, ``gap`` off, in world units.

        ``gap`` defaults to ``dash``. ``dash <= 0`` makes the stroke solid
        again. A shape without a stroke is left unchanged, so set the stroke
        first:

        >>> box = scene.add_rect(0, 0, 10, 5, stroke="#4af", stroke_width=0.1)
        >>> box.set_dash(0.5, 0.3)
        """
        gap = dash if gap is None else gap
        _lib.atomdance_scene_set_shape_dash(self._scene._h, self._id, dash, gap)
        _check()
        return self

    def set_corner_radius(self, radius: float) -> "Shape":
        """Round a rectangle's corners, in world units (``0`` = square).

        Raises :class:`AtomDanceError` if the shape is not a rectangle."""
        _lib.atomdance_scene_set_shape_corner_radius(self._scene._h, self._id, radius)
        _check()
        return self

    def set_font(self, family: Optional[str] = None, weight: int = 400) -> "Shape":
        """Set a text shape's font family and weight.

        ``family`` is a font family name; ``None`` selects the bundled Inter.
        Fonts other than Inter must first be loaded with
        :func:`register_font`. ``weight`` is CSS-style: 400 regular, 700 bold.
        Raises :class:`AtomDanceError` if the shape is not text.

        >>> register_font("JetBrainsMono-Regular.ttf")
        >>> scene.add_text(0, 0, text="site 3").set_font("JetBrains Mono")
        """
        fam = family.encode("utf-8") if family is not None else None
        _lib.atomdance_scene_set_shape_font(self._scene._h, self._id, fam, int(weight))
        _check()
        return self

    def remove(self) -> None:
        """Remove this shape from the scene."""
        self._scene.remove_shape(self)


# Deprecated aliases for the pre-0.13 names (to be removed a release after
# 0.13). Prefer `Layer` / `Anchor`, which match the Julia wrapper.
LayerEnum = Layer
AnchorEnum = Anchor

# Deprecated alias. Older code used `MotionProfile.STA_MIN_JERK` /
# `STA_SMOOTH_7`; those names are kept here pointing at the same integer codes.
class MotionProfile(IntEnum):
    """Deprecated alias for :class:`Curve` (kept for back-compat)."""
    CONSTANT_JERK = 0
    LINEAR = 1
    STA_POLYNOMIAL = 2
    MIN_JERK = 3
    SMOOTH_7 = 4
    STA_MIN_JERK = 3
    STA_SMOOTH_7 = 4


# FFI role codes: 0 = none, otherwise the :class:`ZoneRole` value + 1.
def _role_to_ffi(role: "ZoneRole | None") -> int:
    return 0 if role is None else int(role) + 1


def _role_from_ffi(code: int) -> "ZoneRole | None":
    return None if code == 0 else ZoneRole(code - 1)


class Zone(_StoredObject):
    """A zone stored in the scene: a named region over a trap grid, owned by the
    scene, persisted in snapshots/documents, and re-editable after creation.

    Create with :meth:`Scene.add_zone_grid` or :meth:`Scene.add_zone_from_traps`."""

    _PREFIX = "zone"

    def __repr__(self) -> str:
        return f"Zone(id={self._id}, {self.trap_count} traps, {self.cols}x{self.rows})"

    @property
    def trap_count(self) -> int:
        return int(_lib.atomdance_zone_trap_count(self._scene._h, self._id))

    @property
    def cols(self) -> int:
        return int(_lib.atomdance_zone_cols(self._scene._h, self._id))

    @property
    def rows(self) -> int:
        return int(_lib.atomdance_zone_rows(self._scene._h, self._id))

    @property
    def role(self) -> "ZoneRole | None":
        return _role_from_ffi(int(_lib.atomdance_zone_role(self._scene._h, self._id)))

    @role.setter
    def role(self, role: "ZoneRole | None") -> None:
        _lib.atomdance_zone_set_role(self._scene._h, self._id, _role_to_ffi(role))
        _check()

    @property
    def name(self) -> "str | None":
        buf = ctypes.create_string_buffer(256)
        n = _lib.atomdance_zone_get_name(self._scene._h, self._id, buf, 256)
        return buf.value.decode("utf-8") if n else None

    @name.setter
    def name(self, name: "str | None") -> None:
        _lib.atomdance_zone_set_name(self._scene._h, self._id, name.encode("utf-8") if name else None)
        _check()

    def atoms_inside(self) -> "list[Atom]":
        """Visible atoms whose centre lies within the zone's padded area —
        independent of trap membership (e.g. how many atoms are in a readout
        zone)."""
        cap = self._scene.atom_count + 8
        out = (ctypes.c_uint64 * cap)()
        n = _lib.atomdance_zone_atoms_inside(self._scene._h, self._id, out, cap)
        return [Atom(self._scene, out[i]) for i in range(n)]


class SceneAxis(_StoredObject):
    """A stored measured axis (line + ticks + numeric labels), re-editable and
    persisted in snapshots. Create with :meth:`Scene.add_axis`."""

    _PREFIX = "axis"

    def set_spacing(self, spacing: float) -> "SceneAxis":
        """Set the major tick spacing (world units)."""
        _lib.atomdance_axis_set_spacing(self._scene._h, self._id, float(spacing))
        _check()
        return self


class SceneScaleBar(_StoredObject):
    """A stored scale bar (bar + caps + numeric label), re-editable and persisted
    in snapshots. Create with :meth:`Scene.add_scale_bar`."""

    _PREFIX = "scale_bar"

    def set_length(self, length: float) -> "SceneScaleBar":
        """Set the bar length (world units)."""
        _lib.atomdance_scale_bar_set_length(self._scene._h, self._id, float(length))
        _check()
        return self


class SceneGrid(_StoredObject):
    """A stored grid of overlay lines, re-editable and persisted in snapshots.
    Create with :meth:`Scene.add_grid`."""

    _PREFIX = "grid"


class SceneWaypoint(_StoredObject):
    """A stored waypoint — a labelled point of interest drawn as a small dot
    with an optional text label. Re-editable and persisted in snapshots. Create
    with :meth:`Scene.add_waypoint`."""

    _PREFIX = "waypoint"

    def set_position(self, x: float, y: float) -> "SceneWaypoint":
        """Move the waypoint dot to ``(x, y)``."""
        _lib.atomdance_waypoint_set_position(self._scene._h, self._id, float(x), float(y))
        _check()
        return self

    def set_label(self, label: "str | None", *, show: bool = True) -> "SceneWaypoint":
        """Set the label text (``None`` clears it) and whether it is drawn."""
        lbl = label.encode("utf-8") if label else None
        _lib.atomdance_waypoint_set_label(self._scene._h, self._id, lbl, bool(show))
        _check()
        return self

    def set_radius(self, radius: float) -> "SceneWaypoint":
        """Set the dot radius (world units)."""
        _lib.atomdance_waypoint_set_radius(self._scene._h, self._id, float(radius))
        _check()
        return self

    def set_shape(self, shape: MarkerShape) -> "SceneWaypoint":
        """Set the marker shape — any filled :class:`MarkerShape`."""
        _lib.atomdance_waypoint_set_shape(self._scene._h, self._id, int(shape))
        _check()
        return self


class TimelineEvent:
    """A semantic event reported by :meth:`Scene.drain_events`.

    Fired once as playback crosses its ``time`` — never on re-application of
    the same instant, and not retroactively when seeking.

    Attributes
    ----------
    time : float
        Scene-time the event sits at.
    label : str
        The marker / measurement label.
    category : EventCategory
    target : Optional[int]
        The associated entity's key, or ``None`` when the event is untargeted.
    target_kind : Optional[str]
        ``"atom"``, ``"trap"``, or ``"shape"`` when ``target`` is set.
    """

    __slots__ = ("time", "label", "category", "target", "target_kind")

    def __init__(self, time, label, category, target, target_kind):
        self.time = time
        self.label = label
        self.category = category
        self.target = target
        self.target_kind = target_kind

    def __repr__(self) -> str:
        return (
            f"TimelineEvent(time={self.time}, label={self.label!r}, "
            f"category={self.category.name}, target={self.target})"
        )


def _entity_id(kind: str, ref) -> dict:
    """Build a trajectory ``EntityId`` dict from an entity ``kind`` (``"Atom"``
    or ``"Trap"``) and a reference that is either a ``u64`` key (int) or a label
    (str)."""
    if isinstance(ref, str):
        return {"kind": kind, "key": None, "name": ref}
    return {"kind": kind, "key": int(ref), "name": None}


def _positions(points: _Seq) -> List[List[float]]:
    # numpy fast path: an (N, 2) or (N, 3) array converts in one C call rather
    # than a per-point Python loop. Duck-typed so numpy stays optional.
    if getattr(points, "ndim", None) == 2 and hasattr(points, "tolist"):
        if points.shape[1] == 3:
            return points.tolist()
        rows = points.tolist()
        return [[r[0], r[1], r[2] if len(r) > 2 else 0.0] for r in rows]
    out = []
    for p in points:
        out.append(list(_pos(p)))
    return out


def _times(times: _Seq) -> List[float]:
    # numpy fast path for a 1-D array of sample times.
    if getattr(times, "ndim", None) == 1 and hasattr(times, "tolist"):
        return times.tolist()
    return [float(t) for t in times]


class Trajectory:
    """A versioned, serialisable record of sampled entity motion over time —
    the playback surface for external simulators.

    Unlike a :class:`Sequence` (which you *author* and which compiles
    straight-line moves), a trajectory carries the per-entity ``(times,
    positions)`` samples a simulator already produced; :meth:`Scene.play_trajectory`
    interpolates between them linearly. Build one programmatically,
    or load JSON your simulator exported.

    Examples
    --------
    >>> scene = Scene()
    >>> atom = scene.add_atom((0.0, 0.0))
    >>> traj = Trajectory()
    >>> traj.set_units(length="µm", time="µs", time_us=1.0)
    >>> traj.add_atom_track(atom, [0.0, 100.0], [(0.0, 0.0), (5.0, 0.0)])
    >>> traj.add_measurement(100.0, "readout", target=atom)
    >>> scene.play_trajectory(traj)
    """

    SCHEMA_VERSION = 1

    def __init__(self) -> None:
        self.schema_version = self.SCHEMA_VERSION
        self.units = {"length": None, "time": None, "time_us": None}
        self.entities: List[dict] = []
        self.tracks: List[dict] = []
        self.events: List[dict] = []
        self.measurements: List[dict] = []

    def set_units(
        self,
        *,
        length: Optional[str] = None,
        time: Optional[str] = None,
        time_us: Optional[float] = None,
    ) -> "Trajectory":
        """Set the document's units. ``time_us`` is microseconds per scene
        time-unit; the labels are cosmetic."""
        self.units = {
            "length": length,
            "time": time,
            "time_us": None if time_us is None else float(time_us),
        }
        return self

    def add_atom_track(self, atom, times: _Seq, positions: _Seq) -> "Trajectory":
        """Add a sampled path for an atom. ``atom`` is its key (int) or label
        (str); ``times`` and ``positions`` must be equal length."""
        self.tracks.append({
            "target": _entity_id("Atom", atom),
            "times": _times(times),
            "positions": _positions(positions),
        })
        return self

    def add_trap_track(self, trap, times: _Seq, positions: _Seq) -> "Trajectory":
        """Add a sampled path for a trap (tweezer). See :meth:`add_atom_track`."""
        self.tracks.append({
            "target": _entity_id("Trap", trap),
            "times": _times(times),
            "positions": _positions(positions),
        })
        return self

    def add_event(
        self,
        time: float,
        label: str,
        *,
        category: EventCategory = EventCategory.MARKER,
        target=None,
        target_kind: str = "atom",
    ) -> "Trajectory":
        """Add a semantic marker at ``time``. Optionally associate it with an
        entity (``target`` key/label, ``target_kind`` = ``"atom"``/``"trap"``)."""
        self.events.append(self._event(time, label, category, target, target_kind))
        return self

    def add_measurement(
        self, time: float, label: str, *, target=None, target_kind: str = "atom"
    ) -> "Trajectory":
        """Add a measurement point — an event tagged :attr:`EventCategory.MEASUREMENT`."""
        self.measurements.append(
            self._event(time, label, EventCategory.MEASUREMENT, target, target_kind)
        )
        return self

    @staticmethod
    def _event(time, label, category, target, target_kind) -> dict:
        tgt = None
        if target is not None:
            kind = "Trap" if target_kind == "trap" else "Atom"
            tgt = _entity_id(kind, target)
        return {
            "time": float(time),
            "label": str(label),
            "target": tgt,
            "category": EventCategory(category).name.capitalize(),
        }

    def to_dict(self) -> dict:
        """Return the trajectory as a plain ``dict`` (schema version, units, entities, tracks, events, measurements)."""
        return {
            "schema_version": self.schema_version,
            "units": self.units,
            "entities": self.entities,
            "trajectories": self.tracks,
            "events": self.events,
            "measurements": self.measurements,
        }

    def to_json(self) -> str:
        """Serialise to the JSON form :meth:`Scene.play_trajectory` accepts."""
        return json.dumps(self.to_dict())

    @staticmethod
    def from_json(s: str) -> "Trajectory":
        """Rebuild a Trajectory from JSON produced by :meth:`to_json` or a
        simulator export."""
        d = json.loads(s)
        traj = Trajectory()
        traj.schema_version = d.get("schema_version", Trajectory.SCHEMA_VERSION)
        traj.units = d.get("units", {"length": None, "time": None, "time_us": None})
        traj.entities = d.get("entities", [])
        traj.tracks = d.get("trajectories", [])
        traj.events = d.get("events", [])
        traj.measurements = d.get("measurements", [])
        return traj


class CcdParams:
    """Parameters of the fluorescence camera simulation.

    The model follows the light from each atom to the displayed pixel, in
    physical units (1 world unit = 1 µm):

    1. **Emission** — each atom scatters ``scattering_rate`` photons per
       second for ``exposure`` seconds.
    2. **Collection** — the objective collects ``(1 − √(1 − NA²)) / 2`` of
       them, the optics transmit ``transmission`` and the sensor converts
       ``quantum_efficiency``: see :attr:`photoelectrons_per_atom`.
    3. **Imaging** — the light is spread by the point spread function and
       integrated over each sensor pixel (:attr:`pixel_size` =
       ``pixel_pitch / magnification`` in the atom plane). By default the
       PSF is computed from scalar diffraction through the objective's
       pupil, including ``aberrations`` and the atom's distance from the
       focal plane ``focus_z``; pass ``psf_sigma`` for a Gaussian spot of
       measured width instead.
    4. **Detection** — each pixel draws Poisson shot noise around atom light
       plus ``background_level``, then the ``sensor`` adds its noise and the
       result saturates at ``well_depth``.
    5. **Display** — counts ÷ ``white_level`` map linearly to the display,
       like a raw frame in an image viewer.

    The sensor grid is fixed to the atom plane: panning, zooming or rotating
    the view moves the camera image like a photograph.

    Defaults describe ⁸⁷Rb at 780 nm, NA 0.5, a qCMOS camera with 4.6 µm
    pixels at 15× magnification: ≈ 370 photoelectrons per atom in 20 ms.

    Parameters
    ----------
    wavelength : float
        Emission wavelength in µm. Default ``0.780``.
    numerical_aperture : float
        Objective NA. Default ``0.5``.
    magnification : float
        Atom plane → sensor magnification. Default ``15``.
    transmission : float
        Transmission of the imaging path, ``0..1``. Default ``0.5``.
    psf_sigma : float or None
        ``None`` (default) computes the diffraction-limited PSF. A number
        uses a Gaussian spot of that standard deviation in µm, ignoring
        aberrations and focus — useful to match a measured spot width.
    aberrations : sequence of 8 floats
        Zernike coefficients in waves RMS, Noll indices 4–11: defocus,
        oblique astigmatism, vertical astigmatism, vertical coma,
        horizontal coma, vertical trefoil, oblique trefoil, spherical.
        Default all zero.
    focus_z : float
        Height of the focal plane; an atom at ``z`` is defocused by
        ``z − focus_z``. Default ``0``.
    scattering_rate : float
        Photons scattered per atom per second. Default ``1e6``.
    exposure : float
        Exposure time in seconds. Default ``0.02``.
    sensor : Sensor or str
        ``"cmos"`` (default) or ``"emccd"``.
    em_gain : float
        EM gain, used by the EMCCD sensor. Default ``300``.
    pixel_pitch : float
        Physical sensor pixel pitch in µm. Default ``4.6``.
    quantum_efficiency : float
        Sensor quantum efficiency at ``wavelength``. Default ``0.55``.
    read_noise : float
        Read noise in e⁻ RMS (for an EMCCD: the output amplifier's noise
        before dividing by the gain). Default ``0.3``.
    background_level : float
        Mean background photoelectrons per pixel per exposure (stray light,
        dark current, clock-induced charge). Default ``1.0``.
    well_depth : float
        Saturation in e⁻ per pixel. Default ``7000``.
    white_level : float
        Counts shown at full intensity; ``0`` picks one from the expected
        peak of an in-focus atom. Default ``0``.
    seed : int
        ``0`` draws new noise every frame; any other value freezes it.
        Default ``0``.
    background : CcdBackground or str
        ``"black"`` (default) or ``"white"``.
    foreground : CcdForeground or str
        Signal colour channel. Default ``"green"``.
    show_traps : bool
        Overlay traps and tweezers as faint outlines. Default ``False``.
    invert_colors : bool
        Invert the displayed colours (``rgb → 1 − rgb``) as the last step.
        Default ``False``.

    Examples
    --------
    A Cs experiment imaged at 852 nm on an EMCCD, focal plane 1 µm above
    the atoms::

        p = CcdParams.emccd(wavelength=0.852, numerical_aperture=0.55,
                            magnification=40, focus_z=1.0)
        p.pixel_size               # 0.4 µm per pixel
        p.photoelectrons_per_atom  # mean detected e⁻ per atom
    """

    __slots__ = (
        "wavelength", "numerical_aperture", "magnification", "transmission",
        "psf_sigma", "aberrations", "focus_z",
        "scattering_rate", "exposure",
        "sensor", "em_gain", "pixel_pitch", "quantum_efficiency", "read_noise",
        "background_level", "well_depth",
        "white_level", "seed", "background", "foreground", "show_traps",
        "invert_colors",
    )

    def __init__(
        self,
        wavelength: float = 0.780,
        numerical_aperture: float = 0.5,
        magnification: float = 15.0,
        transmission: float = 0.5,
        psf_sigma: Optional[float] = None,
        aberrations: _Seq[float] = (0.0,) * 8,
        focus_z: float = 0.0,
        scattering_rate: float = 1.0e6,
        exposure: float = 0.02,
        sensor: Union[Sensor, str] = Sensor.CMOS,
        em_gain: float = 300.0,
        pixel_pitch: float = 4.6,
        quantum_efficiency: float = 0.55,
        read_noise: float = 0.3,
        background_level: float = 1.0,
        well_depth: float = 7000.0,
        white_level: float = 0.0,
        seed: int = 0,
        background: Union[CcdBackground, str] = CcdBackground.BLACK,
        foreground: Union[CcdForeground, str] = CcdForeground.GREEN,
        show_traps: bool = False,
        invert_colors: bool = False,
    ) -> None:
        self.wavelength = float(wavelength)
        self.numerical_aperture = float(numerical_aperture)
        self.magnification = float(magnification)
        self.transmission = float(transmission)
        self.psf_sigma = None if psf_sigma is None else float(psf_sigma)
        self.aberrations = self._coerce_aberrations(aberrations)
        self.focus_z = float(focus_z)
        self.scattering_rate = float(scattering_rate)
        self.exposure = float(exposure)
        self.sensor = self._coerce_enum(Sensor, sensor)
        self.em_gain = float(em_gain)
        self.pixel_pitch = float(pixel_pitch)
        self.quantum_efficiency = float(quantum_efficiency)
        self.read_noise = float(read_noise)
        self.background_level = float(background_level)
        self.well_depth = float(well_depth)
        self.white_level = float(white_level)
        self.seed = int(seed)
        self.background = self._coerce_enum(CcdBackground, background)
        self.foreground = self._coerce_enum(CcdForeground, foreground)
        self.show_traps = bool(show_traps)
        self.invert_colors = bool(invert_colors)

    @classmethod
    def emccd(cls, **overrides) -> "CcdParams":
        """EMCCD camera in the style of an Andor iXon Ultra 897 (16 µm
        pixels, gain 300, 50 e⁻ output read noise) at 40× magnification
        (0.4 µm pixels), with the default Rb optics and emission."""
        defaults = dict(
            magnification=40.0, sensor=Sensor.EMCCD, em_gain=300.0,
            pixel_pitch=16.0, quantum_efficiency=0.6, read_noise=50.0,
            background_level=2.0, well_depth=2500.0,
        )
        defaults.update(overrides)
        return cls(**defaults)

    @property
    def pixel_size(self) -> float:
        """Sensor pixel size in the atom plane (µm): pitch ÷ magnification."""
        return self.pixel_pitch / self.magnification

    @property
    def collection_efficiency(self) -> float:
        """Fraction of isotropically emitted photons entering the objective."""
        na = min(max(self.numerical_aperture, 0.0), 1.0)
        return (1.0 - math.sqrt(1.0 - na * na)) / 2.0

    @property
    def photoelectrons_per_atom(self) -> float:
        """Mean detected photoelectrons per atom per exposure."""
        return (self.scattering_rate * self.exposure * self.collection_efficiency
                * self.transmission * self.quantum_efficiency)

    @staticmethod
    def _coerce_aberrations(v: _Seq[float]) -> Tuple[float, ...]:
        vals = tuple(float(x) for x in v)
        if len(vals) > 8:
            raise ValueError(f"aberrations takes at most 8 coefficients (Noll 4–11), got {len(vals)}")
        return vals + (0.0,) * (8 - len(vals))

    @staticmethod
    def _coerce_enum(enum, v):
        if isinstance(v, str):
            return enum[v.upper()]
        return enum(int(v))

    def __repr__(self) -> str:
        fields = ", ".join(
            f"{k}={getattr(self, k).name if isinstance(getattr(self, k), IntEnum) else getattr(self, k)!r}"
            for k in self.__slots__
        )
        return f"CcdParams({fields})"


class Viewer:
    """An interactive viewer window driving a :class:`Scene`.

    Returned by :meth:`Scene.show` or :meth:`Scene.play`. The window owns the playback
    clock; the ``Viewer`` holds the transport controls that steer it
    (:meth:`resume`, :meth:`pause`, :meth:`seek`, :meth:`set_speed`). Content is
    appended on the :class:`Scene` — the viewer references the scene, never the
    reverse.

    winit allows one window per process, so a new :meth:`Scene.show` closes any
    open viewer; :func:`current_viewer` returns the process's open viewer.
    """

    def __init__(self, scene: "Scene", handle: Any) -> None:
        self._scene = scene
        self._h = handle

    def __del__(self) -> None:
        if getattr(self, "_h", None):
            _lib.atomdance_viewer_destroy(self._h)
            self._h = None

    @property
    def scene(self) -> "Scene":
        """The scene this viewer is showing."""
        return self._scene

    @property
    def is_open(self) -> bool:
        """``True`` while the window is open."""
        return bool(getattr(self, "_h", None)) and bool(_lib.atomdance_viewer_is_open(self._h))

    def resume(self) -> "Viewer":
        """Start/resume playback; from the end it replays from ``t = 0``."""
        _lib.atomdance_viewer_resume(self._h)
        return self

    def play(self, schedule: Any, *, speed: float = 1.0) -> "Viewer":
        """Append *schedule* (a :class:`Sequence` or :class:`Timeline`) to this
        window's scene and start the clock at *speed*."""
        self._scene.append(schedule)
        self.set_speed(speed)
        self.resume()
        return self

    def pause(self) -> "Viewer":
        """Pause playback, holding the cursor."""
        _lib.atomdance_viewer_pause(self._h)
        return self

    @property
    def is_playing(self) -> bool:
        """``True`` while the clock is running."""
        return bool(_lib.atomdance_viewer_is_playing(self._h))

    def set_speed(self, speed: float) -> "Viewer":
        """Set the window's playback rate."""
        _lib.atomdance_viewer_set_speed(self._h, speed)
        return self

    def seek(self, time_: float) -> "Viewer":
        """Scrub to ``time_`` (scene time-units) and pause there."""
        _lib.atomdance_viewer_seek(self._h, time_)
        return self

    def poll_event(self) -> Optional[dict]:
        """Poll for the next pending window event.

        Returns a dict describing the event, or ``None`` if none is pending.
        Kinds: ``entity_clicked``, ``background_clicked``, ``entity_hovered``,
        ``hover_cleared``.
        """
        if not getattr(self, "_h", None):
            return None
        scene = self._scene
        evt = ctypes.c_uint32()
        etype = ctypes.c_uint32()
        eid = ctypes.c_uint64()
        ex = ctypes.c_float()
        ey = ctypes.c_float()
        ok = _lib.atomdance_viewer_poll_event(
            self._h,
            ctypes.byref(evt), ctypes.byref(etype), ctypes.byref(eid),
            ctypes.byref(ex), ctypes.byref(ey),
        )
        if not ok:
            return None
        kind = evt.value
        if kind == 0:
            return {"kind": "entity_clicked", "entity": _pick_entity(scene, etype.value, eid.value)}
        elif kind == 1:
            return {"kind": "background_clicked", "world_pos": (ex.value, ey.value)}
        elif kind == 2:
            return {"kind": "entity_hovered", "entity": _pick_entity(scene, etype.value, eid.value)}
        elif kind == 3:
            return {"kind": "hover_cleared"}
        return None

    def wait(self) -> None:
        """Block until the user closes the window."""
        while self.is_open:
            time.sleep(0.05)

    def close(self) -> None:
        """Close the window and release its handle."""
        global _CURRENT_VIEWER
        if getattr(self, "_h", None):
            _lib.atomdance_viewer_close(self._h)
            _lib.atomdance_viewer_destroy(self._h)
            self._h = None
        if _CURRENT_VIEWER is self:
            _CURRENT_VIEWER = None

    def __enter__(self) -> "Viewer":
        return self

    def __exit__(self, *exc) -> None:
        """Close the window on leaving a ``with`` block."""
        self.close()


# The process's single viewer (winit: one event loop per process). Held here so
# a Viewer returned by play/show is not garbage-collected — and its window
# closed — just because the caller did not bind it.
_CURRENT_VIEWER: Optional["Viewer"] = None


def current_viewer() -> Optional["Viewer"]:
    """The process's open :class:`Viewer`, or ``None``.

    There is at most one (winit allows a single window per process).
    """
    v = _CURRENT_VIEWER
    return v if (v is not None and v.is_open) else None


class Scene:
    """A scene containing traps, atoms, and shapes.

    The scene is the central object in atomdance.  Create entities with
    :meth:`add_trap` / :meth:`add_atom`, mutate them via the returned
    entity handles, and call :meth:`advance` each frame to advance animations.

    Examples
    --------
    >>> scene = Scene()
    >>> trap = scene.add_trap(0.0, 0.0)
    >>> atom = scene.add_atom(trap)       # at trap's position
    >>> atom.move_in(5.0, 3.0, duration=2.0)   # physical move over 2s
    >>> scene.advance(0.016)
    """

    def __init__(self) -> None:
        self._h = _lib.atomdance_scene_new()
        if not self._h:
            raise RuntimeError("Failed to create scene")

    def __del__(self) -> None:
        if getattr(self, "_h", None):
            _lib.atomdance_scene_destroy(self._h)
            self._h = None

    def __repr__(self) -> str:
        cur = current_viewer()
        v = ", viewer open" if (cur is not None and cur.scene is self) else ""
        return f"Scene({self.trap_count} traps, {self.atom_count} atoms{v})"

    def clear(self) -> None:
        """Remove all entities and cancel all animations."""
        _lib.atomdance_scene_clear(self._h)

    def clear_poison(self) -> None:
        """Clear the scene's mutex poison flag after a caught panic.

        A prior FFI call that panicked while holding the scene lock leaves
        the mutex poisoned; subsequent calls then raise
        :class:`AtomDanceError` with ``Locked`` status until this is called.
        Use only when you know the scene is still in a usable state.
        """
        _lib.atomdance_scene_clear_poison(self._h)
        _check()

    # Traps

    def add_trap(
        self,
        x_or_pos,
        y=None,
        z=0.0,
        *,
        kind: TrapKind = TrapKind.STATIC,
    ) -> Trap:
        """Add a trap site and return a handle to it."""
        x, y, z = _pos(x_or_pos, y, z)
        raw = _lib.atomdance_scene_add_trap(self._h, x, y, z, int(kind))
        return Trap(self, raw)

    def add_tweezer(self, x_or_pos, y=None, z=0.0) -> Trap:
        """Add a dynamic tweezer (AOD trap) and return a handle to it."""
        x, y, z = _pos(x_or_pos, y, z)
        return self.add_trap(x, y, z, kind=TrapKind.DYNAMIC)

    def add_aod(
        self,
        x_tones: "_Seq",
        y_tones: "_Seq",
        *,
        anchor=(0.0, 0.0, 0.0),
        color=None,
    ) -> "Aod":
        """Add a first-class AOD and return a handle to it.

        ``x_tones`` / ``y_tones`` are offsets from ``anchor`` (with the default
        anchor they are absolute coordinates). The renderer draws a dynamic
        tweezer at every (x, y) tone crossing. ``color=None`` (the default)
        styles the spots as tweezers — they take the active theme's tweezer
        colour; pass a ``color`` to override.
        """
        ax, ay, az = _pos(anchor)
        xa, nx = _tone_array(x_tones)
        ya, ny = _tone_array(y_tones)
        # color=None → inherit the theme tweezer colour (signalled by alpha < 0).
        r, g, b, a = (0.0, 0.0, 0.0, -1.0) if color is None else _resolve_color(color)
        raw = _lib.atomdance_scene_add_aod(
            self._h, ax, ay, az, xa, nx, ya, ny, r, g, b, a)
        return Aod(self, raw)

    def add_gate(self, name: str, *, color=Color.WHITE) -> "Gate":
        """Define a gate type (the machine's gate set) and return a handle.

        Fire it later with :meth:`Sequence.fire_gate` (a timeline event) or
        :meth:`fire_gate` (instant, at the cursor). ``color`` tints the dashed
        overlay drawn around each fired group.
        """
        r, g, b, a = _resolve_color(color)
        raw = _lib.atomdance_scene_add_gate(self._h, name.encode("utf-8"), r, g, b, a)
        return Gate(self, raw)

    def fire_gate(self, gate: "Gate", groups, *, zone=None, duration: float = 0.0) -> None:
        """Fire ``gate`` at the cursor on ``groups``.

        ``groups`` is a list of groups; every group is lit by one simultaneous
        gate instance. A group's members are traps or atoms, and may mix both.
        Pass ``zone`` to also illuminate a zone for the duration.
        """
        kinds, flat, lens, n = _gate_groups_arrays(groups)
        zid = 0 if zone is None else _live_id(zone)
        _lib.atomdance_scene_fire_gate_members_at(self._h, _object_id(gate, Gate), kinds, flat, lens, n, zid, float(duration))

    def add_role(self, name: str, **style) -> "Role":
        """Define a named atom style and return it.

        ``style`` takes the keywords of :meth:`set_atom_style` (``color``,
        ``radius``, ``shape``, ``opacity``, ``glow``, ``border_color`` +
        ``border_width``, ...). Give atoms the role with :meth:`Atom.set_role`.

        Example::

            data = scene.add_role("data", color="#55dd88")
            ancilla = scene.add_role("ancilla", color="#ff9933", shape=MarkerShape.SQUARE)
        """
        with _style_builder("atom", **style) as b:
            raw = _lib.atomdance_scene_add_role(self._h, name.encode("utf-8"), b)
        return Role(self, raw, name)

    @property
    def role_count(self) -> int:
        """Number of roles defined in the scene."""
        return int(_lib.atomdance_scene_role_count(self._h))

    def lose(self, atom: "Atom", *, fade: float = 0.3) -> None:
        """Lose ``atom`` at the cursor.

        The atom drops off whatever carries it, fades out over ``fade`` and
        leaves a ghost (a dashed ring with a cross) where it was lost. Also
        records a ``"loss"`` measurement event. See :meth:`Sequence.lose`.
        """
        _lib.atomdance_scene_lose_atom_at(self._h, _live_id(atom), float(fade))

    def herald(self, atoms, *, success: bool = True, duration: float = 0.5) -> None:
        """Herald ``atoms`` at the cursor: a ring flash on each
        over ``duration``, in the theme's success or failure colour. Also records
        one measurement event per atom. See :meth:`Sequence.herald`.
        """
        atoms = list(atoms)
        ids = (ctypes.c_uint64 * len(atoms))(*(_live_id(a) for a in atoms))
        _lib.atomdance_scene_herald_at(self._h, ids, len(atoms), int(success), float(duration))

    def create_group(self, members) -> "Group":
        """Group ``members`` (atoms, tweezers, or other groups) so they move
        together and forward commands as one. Anchored to the first member.

        Moving the group (:meth:`Group.move_in`) carries every member through the
        same bind/carry mechanism a tweezer uses to carry an atom — so a tweezer
        in the group carries the atoms it holds (transitive binding), and a group
        nested as a member rides its parent.

        Raises :class:`AtomDanceError` if ``members`` is empty or names an
        entity that is not in the scene.
        """
        kinds, ids, n = _members_arrays(members)
        raw = _lib.atomdance_scene_create_group(self._h, kinds, ids, n)
        _check()
        return Group(self, raw)

    def group_count(self) -> int:
        """Number of groups in the scene."""
        return int(_lib.atomdance_scene_group_count(self._h))

    def remove_trap(self, trap_id) -> None:
        """Remove a trap by id."""
        _lib.atomdance_scene_remove_trap(self._h, _live_id(trap_id))
        _check()

    def set_trap_position(self, trap_id, x: float, y: float, z: float = 0.0) -> None:
        """Instantly reposition a trap."""
        _lib.atomdance_scene_set_trap_position(self._h, _live_id(trap_id), x, y, z)
        _check()

    def set_trap_visible(self, trap_id, visible: bool) -> None:
        """Show or hide a trap."""
        _lib.atomdance_scene_set_trap_visible(self._h, _live_id(trap_id), int(visible))
        _check()

    def set_trap_style(
        self,
        trap_id,
        *,
        color=None,
        radius: Optional[float] = None,
        glow: Optional[float] = None,
        glow_radius: Optional[float] = None,
        glow_core: Optional[float] = None,
        stroke_width: Optional[float] = None,
        opacity: Optional[float] = None,
        shape: Optional[MarkerShape] = None,
        label: Optional[str] = None,
    ) -> None:
        """Override a trap's visual style.

        Only the fields you pass change; everything else keeps its current
        value (unset fields stay theme-driven). Raises if the trap id is invalid.
        """
        tid = _live_id(trap_id)
        with _style_builder(
            "trap", color=color, radius=radius, glow=glow, glow_radius=glow_radius,
            glow_core=glow_core, stroke_width=stroke_width, opacity=opacity, shape=shape,
        ) as b:
            ok = _lib.atomdance_scene_apply_trap_style(self._h, tid, b)
        if not ok:
            _check()
        if label is not None:
            _set_label(_lib.atomdance_scene_set_trap_label, self._h, tid, label)

    # Atoms

    def add_atom(self, x_or_trap_or_pos, y=None, z=0.0) -> Atom:
        """Add an atom and return a handle to it."""
        if isinstance(x_or_trap_or_pos, Trap):
            x, y, z = x_or_trap_or_pos.position
        else:
            x, y, z = _pos(x_or_trap_or_pos, y, z)
        raw = _lib.atomdance_scene_add_atom(self._h, x, y, z)
        return Atom(self, raw)

    def remove_atom(self, atom_id) -> None:
        """Remove an atom by id."""
        _lib.atomdance_scene_remove_atom(self._h, _live_id(atom_id))
        _check()

    # Timeline lifecycle (Animate mode): spawn entities that appear at the
    # cursor and despawn ones that vanish, so the live entity count tracks only
    # what is on screen — useful for load/measure cycles touching many atoms.

    def spawn_atom_at(self, x_or_pos, y=None, z=0.0, *, color=None, radius: float = -1.0,
                      role: Optional["Role"] = None, fade: float = 0.0, **style) -> Atom:
        """Spawn an atom onto the timeline at the cursor: it does not exist
        before this time. ``color`` ``None`` inherits the theme; ``style``
        takes the keywords of :meth:`set_atom_style` (``glow``, ``opacity``,
        ``border_color``, ``label``, …) and ``role`` a :class:`Role`, so a
        spawned atom can look like any added one. ``fade > 0`` ramps opacity
        in. Returns a spawned :class:`Atom` to pass to :meth:`despawn_at`.

        >>> q = scene.spawn_atom_at(2, 0, color="#4af", glow=0.5, label="q0", fade=0.2)
        """
        pos = _pos(x_or_pos, y, z)
        sid = _spawn_from(
            lambda h, i, r: _lib.atomdance_scene_spawn_atom_from_at(self._h, h, i, r, float(fade)),
            _atom_template(pos, color, radius, style), role)
        return Atom(self, sid, kind=_REF_KIND_SEQ)

    def spawn_trap_at(self, x_or_pos, y=None, z=0.0, *, kind: "TrapKind" = None, color=None,
                      radius: float = -1.0, fade: float = 0.0, **style) -> Trap:
        """Trap analogue of :meth:`spawn_atom_at`. ``kind=TrapKind.DYNAMIC`` for
        a tweezer; ``style`` takes the keywords of :meth:`set_trap_style`
        (including ``label``); ``fade > 0`` ramps intensity in."""
        pos = _pos(x_or_pos, y, z)
        sid = _spawn_from(
            lambda h, i, _r: _lib.atomdance_scene_spawn_trap_from_at(self._h, h, i, float(fade)),
            _trap_template(pos, kind, color, radius, style))
        return Trap(self, sid, kind=_REF_KIND_SEQ)

    def _spawn_shape_at(self, build, fade) -> Shape:
        sid = _spawn_from(
            lambda h, i, _r: _lib.atomdance_scene_spawn_shape_from_at(self._h, h, i, float(fade)), build)
        return Shape(self, sid, kind=_REF_KIND_SEQ)

    def spawn_shape_rect_at(self, min_xy, max_xy, *, fill=(0.0, 0.0, 0.0, 0.0), stroke=(1.0, 1.0, 1.0, 1.0),
                            stroke_width: float = 0.03, fade: float = 0.0, **kwargs) -> Shape:
        """Spawn a rectangle at the cursor. Other keywords are those of
        :meth:`add_rect` (``opacity``, ``layer``, ``corner_radius``, ``dash``,
        …). See :meth:`spawn_atom_at`."""
        return self._spawn_shape_at(_rect_template(min_xy, max_xy, fill, stroke, stroke_width, kwargs), fade)

    def spawn_shape_circle_at(self, center, radius: float, *, fill=(0.0, 0.0, 0.0, 0.0),
                              stroke=(1.0, 1.0, 1.0, 1.0), stroke_width: float = 0.03,
                              fade: float = 0.0, **kwargs) -> Shape:
        """Spawn a circle at the cursor. Other keywords are those of
        :meth:`add_circle`. See :meth:`spawn_atom_at`."""
        return self._spawn_shape_at(_circle_template(center, radius, fill, stroke, stroke_width, kwargs), fade)

    def spawn_shape_polygon_at(self, vertices, *, fade: float = 0.0, **kwargs) -> Shape:
        """Spawn a polygon at the cursor; takes the arguments of :meth:`add_polygon`."""
        return self._spawn_shape_at(lambda s: s.add_polygon(vertices, **kwargs), fade)

    def spawn_shape_line_at(self, points, *, fade: float = 0.0, **kwargs) -> Shape:
        """Spawn a polyline at the cursor; takes the arguments of :meth:`add_line`."""
        return self._spawn_shape_at(lambda s: s.add_line(points, **kwargs), fade)

    def spawn_shape_text_at(self, x: float, y: float, z: float = 0.0, *, fade: float = 0.0, **kwargs) -> Shape:
        """Spawn a text label at the cursor; takes the arguments of :meth:`add_text`."""
        return self._spawn_shape_at(lambda s: s.add_text(x, y, z, **kwargs), fade)

    def spawn_shape_arrow_at(self, from_pos, to_pos, *, fade: float = 0.0, **kwargs) -> Shape:
        """Spawn an arrow at the cursor; takes the arguments of :meth:`add_arrow`."""
        return self._spawn_shape_at(lambda s: s.add_arrow(from_pos, to_pos, **kwargs), fade)

    def despawn_at(self, entity, *, fade: float = 0.0) -> None:
        """Make an atom, trap or shape go away at the cursor, whatever its
        origin. A spawned entity no longer exists past this time. One from
        ``add_*`` is hidden instead: it stays in the scene, and seeking before
        this time shows it again (use :meth:`remove_atom` etc. to delete it at
        all times). ``fade > 0`` ramps opacity (traps: intensity) out first."""
        k, i = _entity_ref(entity)
        fn = (_lib.atomdance_scene_despawn_atom_ref_at,
              _lib.atomdance_scene_despawn_trap_ref_at,
              _lib.atomdance_scene_despawn_shape_ref_at)[_entity_kind(entity)]
        fn(self._h, k, i, float(fade))
        _check()

    def set_atom_position(self, atom_id, x: float, y: float, z: float = 0.0) -> None:
        """Instantly reposition an atom. Raises if the atom id is invalid."""
        _lib.atomdance_scene_set_atom_position(self._h, _live_id(atom_id), x, y, z)
        _check()

    def set_atom_color(
        self, atom_id, r_or_color, g=None, b=None, a: float = 1.0,
    ) -> None:
        """Set atom colour. Accepts a :class:`Color`, hex string/int, or RGB[A]
        tuple — or separate ``r, g, b[, a]`` floats (each 0–1), like the entity
        handle's :meth:`Atom.set_color`. Raises if the atom id is invalid."""
        r, g, b, a = _rgba(r_or_color, g, b, a)
        _lib.atomdance_scene_set_atom_color(self._h, _live_id(atom_id), r, g, b, a)
        _check()

    def set_atom_visible(self, atom_id, visible: bool) -> None:
        """Show or hide an atom."""
        _lib.atomdance_scene_set_atom_visible(self._h, _live_id(atom_id), int(visible))
        _check()

    def set_atom_style(
        self,
        atom_id,
        *,
        color=None,
        radius: Optional[float] = None,
        glow: Optional[float] = None,
        glow_radius: Optional[float] = None,
        glow_core: Optional[float] = None,
        opacity: Optional[float] = None,
        emission: Optional[float] = None,
        shape: Optional[MarkerShape] = None,
        border_color=None,
        border_width: Optional[float] = None,
        border: Optional[Tuple[Tuple[float, float, float, float], float]] = None,
        label: Optional[str] = None,
    ) -> None:
        """Override an atom's visual style.

        Only the fields you pass change; everything else keeps its current
        value (and fields never set stay theme-driven). ``emission`` scales the
        atom's brightness in CCD draw mode (1.0 = full). Set a border with
        ``border_color`` + ``border_width`` (both required together); the
        ``border=((r, g, b, a), width)`` nested-tuple form still works. Raises
        if the atom id is invalid.
        """
        aid = _live_id(atom_id)
        with _style_builder(
            "atom", color=color, radius=radius, glow=glow, glow_radius=glow_radius,
            glow_core=glow_core, opacity=opacity, emission=emission, shape=shape,
            border_color=border_color, border_width=border_width, border=border,
        ) as b:
            ok = _lib.atomdance_scene_apply_atom_style(self._h, aid, b)
        if not ok:
            _check()
        if label is not None:
            _set_label(_lib.atomdance_scene_set_atom_label, self._h, aid, label)

    def get_atom_position(self, atom_id) -> Tuple[float, float, float]:
        """Return ``(x, y, z)`` of an atom."""
        aid = _live_id(atom_id)
        p = _out_floats(_lib.atomdance_scene_get_atom_position, 3, self._h, aid)
        if p is None:
            raise KeyError(f"Unknown atom id {atom_id}")
        return p

    # Shapes

    def add_rect(
        self,
        min_x: float,
        min_y: float,
        max_x: float,
        max_y: float,
        *,
        color=None,
        fill=None,
        stroke=None,
        stroke_width: float = 0.0,
        opacity: float = 1.0,
        layer="background",
        corner_radius: float = 0.0,
        dash: Optional[float] = None,
        gap: Optional[float] = None,
    ) -> Shape:
        """Add a rectangle and return a handle to it.

        For a simple filled rect, pass ``color``. For full control, use
        ``fill``, ``stroke``, ``stroke_width``, ``opacity``, ``layer``.
        ``corner_radius`` rounds the corners (see :meth:`Shape.set_corner_radius`);
        ``dash`` and ``gap`` dash the stroke, ``gap`` defaulting to ``dash``
        (see :meth:`Shape.set_dash`). A dash needs a ``stroke``: without one
        the rect is drawn solid, as :meth:`Shape.set_dash` leaves a stroke-less
        shape unchanged.
        """
        if fill is not None or stroke is not None:
            fr, fg, fb, fa = _resolve_color(fill) if fill is not None else (0, 0, 0, 0)
            sr, sg, sb, sa = _resolve_color(stroke) if stroke is not None else (0, 0, 0, 0)
            sw = stroke_width if stroke is not None and stroke_width > 0 else (0.03 if stroke is not None else 0.0)
            raw = _lib.atomdance_scene_add_rect_styled(
                self._h, min_x, min_y, max_x, max_y,
                fr, fg, fb, fa, sr, sg, sb, sa,
                sw, opacity, _layer(layer),
            )
        else:
            c = color if color is not None else (1.0, 1.0, 1.0, 0.1)
            r, g, b, a = _resolve_color(c)
            raw = _lib.atomdance_scene_add_rect(
                self._h, min_x, min_y, max_x, max_y, r, g, b, a,
            )
        shape = Shape(self, raw)
        if corner_radius > 0:
            shape.set_corner_radius(corner_radius)
        if dash is not None:
            shape.set_dash(dash, gap)
        return shape

    def add_rect_styled(
        self,
        min_x: float,
        min_y: float,
        max_x: float,
        max_y: float,
        *,
        fill=(0.0, 0.0, 0.0, 0.0),
        stroke=(1.0, 1.0, 1.0, 1.0),
        stroke_width: float = 0.03,
        opacity: float = 1.0,
        layer: Layer = Layer.DEFAULT,
    ) -> Shape:
        """Add a styled rectangle and return a handle to it."""
        fr, fg, fb, fa = _resolve_color(fill)
        sr, sg, sb, sa = _resolve_color(stroke)
        raw = _lib.atomdance_scene_add_rect_styled(
            self._h, min_x, min_y, max_x, max_y,
            fr, fg, fb, fa, sr, sg, sb, sa,
            stroke_width, opacity, _layer(layer),
        )
        return Shape(self, raw)

    def remove_shape(self, shape_id) -> None:
        """Remove a shape from the scene."""
        _lib.atomdance_scene_remove_shape(self._h, _live_id(shape_id))
        _check()

    def add_circle(
        self,
        cx: float,
        cy: float,
        cz: float = 0.0,
        *,
        radius: float = 1.0,
        fill: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0),
        stroke: Tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
        stroke_width: float = 0.03,
        opacity: float = 1.0,
        layer: Layer = Layer.DEFAULT,
    ) -> Shape:
        """Add a circle shape and return a handle to it."""
        fr, fg, fb, fa = _resolve_color(fill)
        sr, sg, sb, sa = _resolve_color(stroke)
        raw = _lib.atomdance_scene_add_circle(
            self._h, cx, cy, cz, radius,
            fr, fg, fb, fa, sr, sg, sb, sa,
            stroke_width, opacity, _layer(layer),
        )
        return Shape(self, raw)

    def add_line(
        self,
        points: List[Tuple[float, float, float]],
        *,
        fill: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0),
        stroke: Tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
        stroke_width: float = 0.03,
        opacity: float = 1.0,
        layer: Layer = Layer.DEFAULT,
    ) -> Shape:
        """Add a polyline and return a handle to it.

        Parameters
        ----------
        points : list of (x, y) or (x, y, z) tuples
            Vertices of the polyline. 2D points are placed at z=0.
        """
        arr, n = _waypoints_array(points)
        fr, fg, fb, fa = _resolve_color(fill)
        sr, sg, sb, sa = _resolve_color(stroke)
        raw = _lib.atomdance_scene_add_line(
            self._h, arr, n,
            fr, fg, fb, fa, sr, sg, sb, sa,
            stroke_width, opacity, _layer(layer),
        )
        return Shape(self, raw)

    def add_polygon(
        self,
        vertices: "list[tuple[float, float]] | list[tuple[float, float, float]]",
        *,
        fill: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0),
        stroke: Tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
        stroke_width: float = 0.03,
        opacity: float = 1.0,
        layer: "str | Layer" = Layer.DEFAULT,
    ) -> Shape:
        """Add a filled polygon and return a handle to it.

        Parameters
        ----------
        vertices : list of (x, y) or (x, y, z) tuples
            Polygon vertices in order. 2D vertices are placed at z=0.
        """
        arr, n = _waypoints_array(vertices)
        fr, fg, fb, fa = _resolve_color(fill)
        sr, sg, sb, sa = _resolve_color(stroke)
        raw = _lib.atomdance_scene_add_polygon(
            self._h, arr, n,
            fr, fg, fb, fa, sr, sg, sb, sa,
            stroke_width, opacity, _layer(layer),
        )
        return Shape(self, raw)

    def add_text(
        self,
        x: float,
        y: float,
        z: float = 0.0,
        *,
        text: str = "",
        anchor: Anchor = Anchor.CENTER,
        rotation: float = 0.0,
        scale: float = 0.0,
        fill: Tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
        stroke: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0),
        stroke_width: float = 0.0,
        opacity: float = 1.0,
        layer: Layer = Layer.OVERLAY,
        font: Optional[str] = None,
        weight: int = 400,
    ) -> Shape:
        """Add a text label and return a handle to it.

        ``font`` and ``weight`` pick the typeface (see :meth:`Shape.set_font`);
        the default is the bundled Inter at regular weight.

        `rotation` is counter-clockwise in radians around the text position.
        `0` (default) is horizontal; `math.pi / 2` makes the text read bottom-to-top
        (useful for Y-axis labels). `scale` is the text height in world units;
        `0` (default) uses the renderer's default size.
        """
        fr, fg, fb, fa = _resolve_color(fill)
        sr, sg, sb, sa = _resolve_color(stroke)
        raw = _lib.atomdance_scene_add_text(
            self._h, x, y, z, text.encode('utf-8'), int(anchor), rotation, scale,
            fr, fg, fb, fa, sr, sg, sb, sa,
            stroke_width, opacity, _layer(layer),
        )
        shape = Shape(self, raw)
        if font is not None or weight != 400:
            shape.set_font(font, weight)
        return shape

    def add_arrow(
        self,
        from_pos: Tuple[float, float, float],
        to_pos: Tuple[float, float, float],
        *,
        fill: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0),
        stroke: Tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
        stroke_width: float = 0.03,
        opacity: float = 1.0,
        layer: Layer = Layer.DEFAULT,
    ) -> Shape:
        """Add an arrow shape and return a handle to it.

        ``from_pos``/``to_pos`` accept ``(x, y)`` or ``(x, y, z)``; 2D points
        are placed at z=0.
        """
        fx, fy, fz = _pos(from_pos)
        tx, ty, tz = _pos(to_pos)
        fr, fg, fb, fa = _resolve_color(fill)
        sr, sg, sb, sa = _resolve_color(stroke)
        raw = _lib.atomdance_scene_add_arrow(
            self._h, fx, fy, fz, tx, ty, tz,
            fr, fg, fb, fa, sr, sg, sb, sa,
            stroke_width, opacity, _layer(layer),
        )
        return Shape(self, raw)

    def apply_theme(self, name: "str | dict" = "dark") -> None:
        """Apply a visual theme and reset every entity style override.

        Equivalent to :meth:`set_theme` followed by clearing any per-field
        colour, radius, glow etc. overrides on existing atoms and traps.
        Use :meth:`set_theme` instead if you want to preserve overrides.

        Parameters
        ----------
        name : str
            Theme name. Options:

            - ``"dark"`` — dark background, blue ring traps, red tweezer, green atoms
            - ``"light"`` — cream background, same layout with darker colours
            - ``"high_contrast"`` / ``"high-contrast"`` — vivid primaries on pure black
            - ``"high_contrast_light"`` / ``"high-contrast-light"`` — deep primaries on pure white
            - ``"tight_dark"`` / ``"tight-dark"`` — dark, all entities same small size
            - ``"tight_light"`` / ``"tight-light"`` — cream, all entities same small size
            - ``"ccd_fluorescence"`` — bright atoms on dark, full CCD noise chain
            - ``"ccd_fluorescence_on_white"`` — fluorescence physics on a white
              field (hue-preserving stylisation, *not* RGB inversion)
            - ``"ccd_fluorescence_negative"`` — fluorescence frame put through
              the RGB-inversion filter (magenta atoms on near-white)
            - ``"ccd_emccd"``, ``"ccd_emccd_on_white"``,
              ``"ccd_emccd_negative"`` — the three looks above imaged by an
              EMCCD camera (:meth:`CcdParams.emccd`)

            Legacy aliases: ``"classic"`` → dark, ``"ccd"`` → ccd_fluorescence,
            ``"ccd_dark"`` → ccd_fluorescence,
            ``"ccd_light"`` → ccd_fluorescence_on_white,
            ``"ccd_fluorescence_inverted"`` → ccd_fluorescence_on_white
            (renamed in 0.11; the old name was confusable with ``_negative``).

            Names are case-insensitive and ``-`` works in place of ``_``.
            An unknown name raises :class:`AtomDanceError` and leaves the
            theme unchanged.

            A dict applies a custom theme; see :attr:`theme`.
        """
        if isinstance(name, dict):
            ok = _lib.atomdance_scene_apply_theme_json(self._h, json.dumps(name).encode("utf-8"))
        else:
            ok = _lib.atomdance_scene_apply_theme_name(self._h, name.encode("utf-8"))
        if not ok:
            _check()

    def set_theme(self, name: "str | dict" = "dark") -> None:
        """Swap the active theme without touching per-entity overrides.

        Entities that use the theme default for a given field (color, radius,
        glow…) automatically pick up the new theme. Entities with an explicit
        override (e.g. an ancilla atom you coloured red, or a fading trap)
        keep their overrides. Sequence-spawned atoms also track the new theme.

        See :meth:`apply_theme` for the variant that additionally clears every
        override.

        Parameters
        ----------
        name : str or dict
            Theme name (see :meth:`apply_theme` for the full list), or a custom
            theme dict (see :attr:`theme`).
        """
        if isinstance(name, dict):
            ok = _lib.atomdance_scene_set_theme_json(self._h, json.dumps(name).encode("utf-8"))
        else:
            ok = _lib.atomdance_scene_set_theme_name(self._h, name.encode("utf-8"))
        if not ok:
            _check()

    @property
    def theme(self) -> dict:
        """The active theme as a dict, one key per theme field.

        Edit it and pass it back to :meth:`set_theme` (keeps per-entity
        overrides) or :meth:`apply_theme` (clears them) to use a custom theme.
        Colours are ``{"r", "g", "b", "a"}`` dicts with components in
        ``[0, 1]``. Every key must be present; start from a preset.

        .. code-block:: python

            scene.set_theme("light")
            theme = scene.theme
            theme["atom_color"] = {"r": 0.8, "g": 0.1, "b": 0.1, "a": 1.0}
            theme["atom_radius"] = 0.4
            scene.set_theme(theme)     # atoms without overrides turn red

        Raises:
            AtomDanceError: (on set) a key is missing or has the wrong type.
        """
        return _take_json(_lib.atomdance_scene_theme_json(self._h))

    def set_background(self, color: ColorLike) -> "Scene":
        """Set the background colour. A later :meth:`set_theme` or
        :meth:`apply_theme` replaces it with the theme's background.

        .. code-block:: python

            scene.set_background("#101820")
        """
        r, g, b, a = _resolve_color(color)
        _lib.atomdance_scene_set_background(self._h, r, g, b, a)
        return self

    @property
    def background(self) -> Tuple[float, float, float, float]:
        """The background colour as ``(r, g, b, a)``."""
        return _out_floats(_lib.atomdance_scene_get_background, 4, self._h)

    def next_zone_color(self) -> "tuple[float, float, float]":
        """Advance the theme's zone colour cycle and return the next ``(r, g, b)``.

        Successive zones created without an explicit colour step through this
        cycle, so each gets a distinct overlay hue. The position is part of the
        scene and is preserved across :meth:`snapshot` / :meth:`restore`.
        """
        return _out_floats(_lib.atomdance_scene_next_zone_color, 3, self._h)

    # Draw mode (CCD camera simulation)

    def set_schematic(self) -> None:
        """Switch the scene back to schematic rendering (atoms as circles, etc.).

        Inverse of :meth:`set_ccd`. Does not change the active theme — only
        the rendering mode. Theme-driven CCD parameters from
        :meth:`set_theme` with a CCD theme (such as ``"ccd_fluorescence"``) are dropped
        until the theme is re-applied.
        """
        _lib.atomdance_scene_set_draw_mode_default(self._h)

    def set_ccd(self, params: Optional[CcdParams] = None, **overrides) -> CcdParams:
        """Switch the scene to the fluorescence camera simulation.

        Either pass a fully populated :class:`CcdParams`, or pass keyword
        overrides on top of the defaults — or both, in which case the
        keywords override fields of the supplied params.

        Returns the effective :class:`CcdParams` that was applied.

        Examples
        --------
        Default camera (Rb, NA 0.5, qCMOS)::

            scene.set_ccd()

        A brighter, longer exposure on an EMCCD::

            scene.set_ccd(CcdParams.emccd(), exposure=0.05, foreground="cyan")

        Focus 2 µm above the atom plane, with some coma::

            scene.set_ccd(focus_z=2.0, aberrations=(0, 0, 0, 0, 0.1))

        Edit-then-reapply::

            p = scene.ccd_params()
            p.scattering_rate *= 2
            scene.set_ccd(p)
        """
        params = CcdParams() if params is None else params
        for k, v in overrides.items():
            if k not in CcdParams.__slots__:
                raise TypeError(f"unknown CcdParams field: {k!r}")
            setattr(params, k, v)
        # Re-run the constructor's coercions on whatever was set.
        params = CcdParams(**{k: getattr(params, k) for k in CcdParams.__slots__})
        ab = (ctypes.c_float * 8)(*params.aberrations)
        _lib.atomdance_scene_set_draw_mode_ccd(
            self._h,
            params.wavelength, params.numerical_aperture, params.magnification,
            params.transmission,
            0 if params.psf_sigma is None else 1,
            0.0 if params.psf_sigma is None else params.psf_sigma,
            ab, params.focus_z,
            params.scattering_rate, params.exposure,
            int(params.sensor), params.em_gain,
            params.pixel_pitch, params.quantum_efficiency, params.read_noise,
            params.background_level, params.well_depth,
            params.white_level, params.seed,
            int(params.background), int(params.foreground),
            int(params.show_traps), int(params.invert_colors),
        )
        return params

    def ccd_params(self) -> Optional[CcdParams]:
        """Return the active :class:`CcdParams`, or ``None`` if the scene
        is in schematic mode."""
        f = [ctypes.c_float() for _ in range(4)]          # optics
        psf_id, sigma = ctypes.c_uint32(), ctypes.c_float()
        ab = (ctypes.c_float * 8)()
        focus, rate, exposure = ctypes.c_float(), ctypes.c_float(), ctypes.c_float()
        sensor_id, gain = ctypes.c_uint32(), ctypes.c_float()
        g = [ctypes.c_float() for _ in range(6)]          # sensor + white level
        seed, bid, fid, st, inv = (ctypes.c_uint32() for _ in range(5))
        ok = _lib.atomdance_scene_get_ccd_params(
            self._h,
            *(ctypes.byref(x) for x in f),
            ctypes.byref(psf_id), ctypes.byref(sigma), ab,
            ctypes.byref(focus), ctypes.byref(rate), ctypes.byref(exposure),
            ctypes.byref(sensor_id), ctypes.byref(gain),
            *(ctypes.byref(x) for x in g),
            ctypes.byref(seed), ctypes.byref(bid), ctypes.byref(fid),
            ctypes.byref(st), ctypes.byref(inv),
        )
        if not ok:
            return None
        return CcdParams(
            wavelength=f[0].value, numerical_aperture=f[1].value,
            magnification=f[2].value, transmission=f[3].value,
            psf_sigma=sigma.value if psf_id.value == 1 else None,
            aberrations=tuple(ab), focus_z=focus.value,
            scattering_rate=rate.value, exposure=exposure.value,
            sensor=Sensor(sensor_id.value),
            em_gain=gain.value if sensor_id.value == 1 else 300.0,
            pixel_pitch=g[0].value, quantum_efficiency=g[1].value,
            read_noise=g[2].value, background_level=g[3].value,
            well_depth=g[4].value, white_level=g[5].value,
            seed=seed.value,
            background=CcdBackground(bid.value),
            foreground=CcdForeground(fid.value),
            show_traps=bool(st.value), invert_colors=bool(inv.value),
        )

    @property
    def is_ccd(self) -> bool:
        """``True`` if the scene is currently in CCD draw mode."""
        return bool(_lib.atomdance_scene_get_draw_mode_kind(self._h) == 1)

    # Length scale (axis / scale-bar label formatting)

    @property
    def length_scale(self) -> Optional[float]:
        """Physical length scale in **micrometres per scene coordinate unit**, or
        ``None`` when unset.

        When set, axis and scale-bar labels read in a human-friendly unit
        (nm/µm/mm/m chosen by magnitude) — e.g. with ``length_scale = 1000.0``
        (1 unit = 1 mm) a 10-unit axis ticks every ``"1 mm"``. Positions
        themselves stay in dimensionless scene coordinates."""
        v = float(_lib.atomdance_scene_length_scale(self._h))
        return v if v > 0.0 else None

    @length_scale.setter
    def length_scale(self, micrometers_per_unit: Optional[float]) -> None:
        _lib.atomdance_scene_set_length_scale(
            self._h, float(micrometers_per_unit) if micrometers_per_unit else 0.0,
        )

    @property
    def time_scale(self) -> float:
        """Scene time-units advanced per wall-clock second during :meth:`advance`.

        At ``1.0`` one time-unit elapses per real second (a 120 µs trajectory,
        times in µs, would take 120 s). Raise it to compress a long protocol
        into a watchable span — e.g. ``30.0`` plays that run in ~4 s. Distinct
        from the per-playback ``speed`` passed to :meth:`play`."""
        return float(_lib.atomdance_scene_time_scale(self._h))

    @time_scale.setter
    def time_scale(self, scale: float) -> None:
        _lib.atomdance_scene_set_time_scale(self._h, float(scale))

    @property
    def time_unit(self) -> Optional[Tuple[str, float]]:
        """The time unit as ``(label, microseconds_per_time_unit)`` or ``None``.

        The label (e.g. ``"µs"``) is cosmetic; the microsecond value records the
        physical convention a trajectory was authored in. Assign a ``(label,
        microseconds)`` tuple to set, or ``None`` to clear."""
        buf = ctypes.create_string_buffer(64)
        us = ctypes.c_float(0.0)
        n = _lib.atomdance_scene_get_time_unit(self._h, buf, 64, ctypes.byref(us))
        if not n:
            return None
        return buf.value.decode("utf-8"), float(us.value)

    @time_unit.setter
    def time_unit(self, value: Optional[Tuple[str, float]]) -> None:
        if value is None:
            _lib.atomdance_scene_set_time_unit(self._h, None, 0.0)
            return
        label, microseconds = value
        _lib.atomdance_scene_set_time_unit(
            self._h, label.encode("utf-8") if label else None, float(microseconds)
        )

    # HUD

    def set_hud_clock(
        self,
        enabled: bool = True,
        *,
        corner: HudCorner = HudCorner.TOP_LEFT,
        size: float = 18.0,
        decimals: int = 2,
        show_total: bool = False,
        color: Optional[ColorLike] = None,
    ) -> None:
        """Show an elapsed-time readout, e.g. ``t = 12.50 µs``, in a corner.

        The HUD is drawn in screen space on top of the scene, in the live
        viewer and in exported images and videos, and is saved with the scene.
        The unit comes from :attr:`time_unit`.

        Args:
            enabled: ``False`` removes the clock.
            corner: Viewport corner to pin it to.
            size: Text height in pixels.
            decimals: Digits after the decimal point.
            show_total: Also show the total duration, ``t = 12.50 / 40.00 µs``.
            color: Text colour. ``None`` picks white or black, whichever
                contrasts with the background.

        Example::

            scene.time_unit = ("µs", 1.0)
            scene.set_hud_clock(corner=HudCorner.TOP_RIGHT, show_total=True)
        """
        r, g, b, a = _resolve_color(color) if color is not None else (0.0, 0.0, 0.0, 0.0)
        _lib.atomdance_scene_set_hud_clock(
            self._h, int(enabled), int(corner), float(size), int(decimals), int(show_total), r, g, b, a
        )

    def set_hud_progress(
        self,
        enabled: bool = True,
        *,
        top: bool = False,
        thickness: float = 4.0,
        color: Optional[ColorLike] = None,
    ) -> None:
        """Show a progress bar that fills as playback advances.

        Args:
            enabled: ``False`` removes the bar.
            top: Draw along the top edge instead of the bottom one.
            thickness: Bar thickness in pixels.
            color: Fill colour; the unfilled track is the same colour, faded.
                ``None`` contrasts with the background.

        Example::

            scene.set_hud_progress(color="#4fc3f7")
        """
        r, g, b, a = _resolve_color(color) if color is not None else (0.0, 0.0, 0.0, 0.0)
        _lib.atomdance_scene_set_hud_progress(self._h, int(enabled), int(top), float(thickness), r, g, b, a)

    def set_hud_minimap(
        self,
        enabled: bool = True,
        *,
        corner: HudCorner = HudCorner.BOTTOM_RIGHT,
        size: float = 160.0,
        color: Optional[ColorLike] = None,
        region: Optional[Tuple[Tuple[float, float], Tuple[float, float]]] = None,
    ) -> None:
        """Show a small map of the scene with the camera's view outlined.

        The map has a fixed field of view: ``region``, or the whole figure as
        authored (every trap, atom and shape before playback moves anything).
        Traps and atoms appear as dots, and the outline of the camera's view
        moves across the map as the camera pans and zooms.

        Args:
            enabled: ``False`` removes the minimap.
            corner: Viewport corner to pin it to.
            size: Length of the panel's longer side, in pixels.
            color: Colour of the view outline. ``None`` contrasts with the
                background.
            region: The world rectangle the map shows, as
                ``((min_x, min_y), (max_x, max_y))``. ``None`` frames the
                authored figure with a small margin.

        Example::

            scene.set_camera_ortho(0.0, 0.0, zoom=8.0)  # look at a detail ...
            scene.set_hud_minimap()                     # ... and keep the overview
            scene.set_hud_minimap(region=((-20, -10), (20, 10)))  # a fixed patch
        """
        r, g, b, a = _resolve_color(color) if color is not None else (0.0, 0.0, 0.0, 0.0)
        (x0, y0), (x1, y1) = region if region is not None else ((0.0, 0.0), (0.0, 0.0))
        _lib.atomdance_scene_set_hud_minimap(
            self._h, int(enabled), int(corner), float(size), r, g, b, a,
            float(x0), float(y0), float(x1), float(y1),
        )

    def set_hud_gantt(
        self,
        enabled: bool = True,
        *,
        top: bool = False,
        height: float = 120.0,
        window: Optional[float] = None,
    ) -> None:
        """Draw the scene's Gantt chart as a strip along an edge, with a line
        at the cursor.

        This is how the chart gets into exported images and videos; the
        interactive player shows it in its own panel instead. The clock and
        minimap move out of the strip's way. Nothing is drawn until a chart
        is set with :meth:`set_gantt`.

        Args:
            enabled: ``False`` removes the strip.
            top: Draw along the top edge instead of the bottom one.
            height: Strip height in pixels, shared by all lanes.
            window: Span of scene time shown at once; the strip scrolls to
                keep the cursor in view. ``None`` fits the whole program.

        Example::

            scene.set_gantt(gantt)
            scene.set_hud_gantt(window=20.0)  # the 20 µs around the cursor
        """
        _lib.atomdance_scene_set_hud_gantt(
            self._h, int(enabled), int(top), float(height), float(window) if window is not None else 0.0
        )

    # Move-path previews

    def set_path_preview(
        self,
        *,
        atoms: bool = False,
        tweezers: bool = False,
        aods: bool = False,
        color: Optional[ColorLike] = None,
        width: float = 0.05,
        dash: Optional[tuple] = (0.3, 0.2),
    ) -> None:
        """Draw a dashed line along the route each selected entity is moving.

        The paths come from the timeline; there is nothing to author. A move is
        a run of motions on one entity with no pause between them: a lift, a
        slide and a lower scheduled back to back make one path. The path
        appears in full when the move starts and disappears when it ends. A
        pause or a teleport starts a new path. Paths are drawn under the traps
        and atoms, and the setting is saved with the scene.

        Call with no selection to turn the preview off.

        Args:
            atoms: Paths of atoms, including the moves they make while held by
                a tweezer, an AOD tone or a group.
            tweezers: Paths of tweezers (dynamic traps).
            aods: Paths of every spot of a sweeping AOD, loaded or not.
            color: Line colour. ``None`` draws the default line: thin, dashed
                and contrasting with the background (``width`` and ``dash`` are
                then ignored).
            width: Line width in world units (µm).
            dash: ``(on, off)`` dash lengths in world units; ``None`` draws a
                solid line.

        Example::

            # Show where each atom is going while it moves.
            scene.set_path_preview(atoms=True)
            # The same, as a solid orange line.
            scene.set_path_preview(atoms=True, color="#ff9800", dash=None)
            # Turn it off.
            scene.set_path_preview()
        """
        r, g, b, a = _resolve_color(color) if color is not None else (0.0, 0.0, 0.0, 0.0)
        on, off = dash if dash is not None else (0.0, 0.0)
        _lib.atomdance_scene_set_path_preview(
            self._h, int(atoms), int(tweezers), int(aods), r, g, b, a, float(width), float(on), float(off)
        )

    # Gantt chart

    def set_gantt(self, gantt: Optional[Gantt]) -> None:
        """Show ``gantt`` alongside the scene; ``None`` removes the chart.

        The chart is saved with the scene. See :class:`Gantt`.

        Raises:
            AtomDanceError: An operation has a non-finite time or starts after
                it ends. The current chart is kept.
        """
        s = (gantt or Gantt()).to_json()
        if not _lib.atomdance_scene_set_gantt_json(self._h, s.encode("utf-8")):
            _check()

    @property
    def gantt(self) -> Gantt:
        """The chart set with :meth:`set_gantt`; empty when there is none."""
        return Gantt.from_json(
            _take_str(_lib.atomdance_scene_gantt_json(self._h), "Scene.gantt failed"))

    def set_gate_animation(self, kind: GateAnimation, amplitude: float = 0.25) -> None:
        """Set how gate outlines move while a gate fires.

        Applies to every gate that has no override of its own
        (:meth:`Gate.set_animation`). Every built-in theme keeps outlines still
        (:attr:`GateAnimation.NONE`); the light pulse under a firing gate is
        drawn either way. Changing the theme afterwards replaces this setting.

        Args:
            kind: The motion: ``NONE``, ``GROW``, ``BOUNCE``, ``PULSE`` or ``RIPPLE``.
            amplitude: Strength as a fraction of the outline's size (0.25 =
                up to 25 % larger or smaller).

        Example::

            scene.set_gate_animation(GateAnimation.GROW, 0.4)
        """
        _lib.atomdance_scene_set_gate_animation(self._h, int(kind), float(amplitude))

    # Axes and scale bars

    def add_axes(
        self,
        origin=(0.0, 0.0),
        *,
        x_length: float,
        y_length: float,
        major_spacing: float,
        x_major_spacing: Optional[float] = None,
        y_major_spacing: Optional[float] = None,
        color=None,
        stroke_width: Optional[float] = None,
        tick_length: float = 0.3,
        label_color=None,
        label_decimals: Optional[int] = None,
        layer: "Layer" = None,
        frame: str = "L",
    ) -> "Axes":
        """Draw a 2D coordinate frame — perpendicular x and y axes sharing
        ``origin`` — and return an :class:`Axes` handle.

        Each axis carries evenly-spaced ticks and numeric labels; the
        duplicate tick-label at the shared origin is suppressed.  Tick
        positions are expressed in **world coordinates** (matplotlib-style),
        and default tick labels are plain numbers — put the unit in the
        axis title, e.g. ``set_ylabel("y [µm]")``.  Customise the x and
        y axes independently::

            ax = scene.add_axes(origin=(0, 0), x_length=10, y_length=6,
                                major_spacing=2)
            ax.set_xlabel("x [µm]")
            ax.set_ylabel("y [µm]")
            ax.set_xticks([0, 5, 10])                 # world x values
            ax.set_xticklabels(["start", "mid", "end"])

        ``x_major_spacing`` / ``y_major_spacing`` override per-axis spacing;
        otherwise both inherit ``major_spacing``.  If ``color``,
        ``stroke_width``, or ``label_color`` is left as ``None``, defaults
        are picked from the scene's current theme — call
        :meth:`apply_theme` before :meth:`add_axes` to keep the palette
        consistent.

        ``frame`` controls the surrounding geometry: ``"L"`` (default)
        draws only the bottom and left sides — matplotlib's open-axis
        style; ``"box"`` closes the frame into a rectangle by also
        drawing the top and right sides, with ticks mirrored on those
        edges but unlabelled (matplotlib's ``box`` style).

        The :attr:`Axes.shapes` property exposes every backing Shape;
        iterating over the :class:`Axes` yields those shapes in drawing
        order.
        """
        layer_val = layer if layer is not None else Layer.FOREGROUND
        return Axes(
            self,
            origin=origin,
            x_length=float(x_length),
            y_length=float(y_length),
            x_major_spacing=float(x_major_spacing if x_major_spacing is not None else major_spacing),
            y_major_spacing=float(y_major_spacing if y_major_spacing is not None else major_spacing),
            color=color,
            stroke_width=stroke_width,
            tick_length=float(tick_length),
            label_color=label_color,
            label_decimals=label_decimals,
            layer=layer_val,
            frame=frame,
        )

    # First-class (stored) zones — owned by the scene, persisted, re-editable.

    def add_zone_grid(
        self,
        min_xy: "tuple[float, float]",
        max_xy: "tuple[float, float]",
        cols: int,
        rows: int,
        *,
        name: "str | None" = None,
        color=(0.3, 0.5, 1.0, 1.0),
    ) -> "Zone":
        """Create a stored :class:`Zone` with a ``cols``×``rows`` trap grid
        over the rectangle ``min_xy``–``max_xy``."""
        r, g, b, a = _resolve_color(color)
        lbl = name.encode("utf-8") if name else None
        zid = _lib.atomdance_zone_create_grid(
            self._h, lbl,
            float(min_xy[0]), float(min_xy[1]), float(max_xy[0]), float(max_xy[1]),
            int(cols), int(rows), r, g, b, a,
        )
        return Zone(self, int(zid))

    def add_zone_from_traps(
        self,
        traps,
        *,
        name: "str | None" = None,
        color=(0.3, 0.5, 1.0, 1.0),
    ) -> "Zone":
        """Create a stored :class:`Zone` wrapping existing traps."""
        ids = [_live_id(t) for t in traps]
        arr = (ctypes.c_uint64 * len(ids))(*ids)
        r, g, b, a = _resolve_color(color)
        lbl = name.encode("utf-8") if name else None
        zid = _lib.atomdance_zone_from_traps(self._h, lbl, arr, len(ids), r, g, b, a)
        return Zone(self, int(zid))

    @property
    def zone_count(self) -> int:
        """Number of stored zones."""
        return int(_lib.atomdance_zone_count(self._h))

    # First-class standard objects: stored Axis / ScaleBar / Grid.

    def add_axis(
        self,
        origin: "tuple[float, float]",
        *,
        kind: AxisKind = AxisKind.CORNER,
        width: float = 5.0,
        height: float = 5.0,
        spacing: float = 1.0,
        relative: bool = False,
        color=(1.0, 1.0, 1.0, 1.0),
        stroke_width: float = 0.04,
        tick_length: float = 0.2,
        tick_side: float = -1.0,
        label_decimals: "int | None" = None,
        layer: Layer = Layer.FOREGROUND,
    ) -> "SceneAxis":
        """Create a stored :class:`SceneAxis` anchored at its bottom-left
        ``origin``. ``label_decimals=None`` auto-picks from the spacing."""
        r, g, b, a = _resolve_color(color)
        aid = _lib.atomdance_axis_create(
            self._h, float(origin[0]), float(origin[1]), int(kind),
            float(width), float(height), float(spacing), bool(relative),
            r, g, b, a, float(stroke_width), float(tick_length), float(tick_side),
            -1 if label_decimals is None else int(label_decimals), _layer(layer),
        )
        return SceneAxis(self, int(aid))

    def add_scale_bar(
        self,
        center: "tuple[float, float]",
        length: float,
        *,
        color=(1.0, 1.0, 1.0, 1.0),
        stroke_width: float = 0.05,
        cap_length: float = 0.25,
        label_color=None,
        label_offset: float = 0.45,
        layer: Layer = Layer.OVERLAY,
    ) -> "SceneScaleBar":
        """Create a stored horizontal :class:`SceneScaleBar` of total ``length``
        centred at ``center`` (``(x, y)`` or ``(x, y, z)``). The label uses
        ``label_color``, which defaults to ``color``."""
        r, g, b, a = _resolve_color(color)
        lr, lg, lb, la = (r, g, b, a) if label_color is None else _resolve_color(label_color)
        bid = _lib.atomdance_scale_bar_create(
            self._h, *_pos(center), float(length),
            r, g, b, a, float(stroke_width), float(cap_length),
            lr, lg, lb, la, float(label_offset), _layer(layer),
        )
        return SceneScaleBar(self, int(bid))

    def add_grid(
        self,
        origin: "tuple[float, float]",
        cols: int,
        rows: int,
        spacing: float,
        *,
        color=(0.25, 0.25, 0.25, 0.25),
        stroke_width: float = 0.02,
    ) -> "SceneGrid":
        """Create a stored :class:`SceneGrid` of ``cols``×``rows`` cells from the
        bottom-left ``origin`` (``(x, y)`` or ``(x, y, z)``)."""
        r, g, b, a = _resolve_color(color)
        gid = _lib.atomdance_grid_create(
            self._h, *_pos(origin), int(cols), int(rows), float(spacing),
            r, g, b, a, float(stroke_width),
        )
        return SceneGrid(self, int(gid))

    def add_waypoint(
        self,
        position: "tuple[float, float]",
        label: "str | None" = None,
        *,
        show_label: "bool | None" = None,
        color=(1.0, 1.0, 1.0, 1.0),
        radius: float = 0.08,
        shape: MarkerShape = MarkerShape.CIRCLE,
        layer: Layer = Layer.OVERLAY,
    ) -> "SceneWaypoint":
        """Create a stored :class:`SceneWaypoint` — a small marker at ``position``
        with an optional text ``label``. ``show_label`` defaults to drawing the
        label whenever one is given (pass ``False`` for a named-but-bare dot).
        ``shape`` is any filled :class:`MarkerShape`."""
        if show_label is None:
            show_label = label is not None
        r, g, b, a = _resolve_color(color)
        lbl = label.encode("utf-8") if label else None
        wid = _lib.atomdance_waypoint_create(
            self._h, float(position[0]), float(position[1]), lbl, bool(show_label),
            r, g, b, a, float(radius), _layer(layer),
        )
        wp = SceneWaypoint(self, int(wid))
        if shape != MarkerShape.CIRCLE:
            wp.set_shape(shape)
        return wp

    @property
    def axis_count(self) -> int:
        """Number of stored axes."""
        return int(_lib.atomdance_axis_count(self._h))

    @property
    def scale_bar_count(self) -> int:
        """Number of stored scale bars."""
        return int(_lib.atomdance_scale_bar_count(self._h))

    @property
    def grid_count(self) -> int:
        """Number of stored grids."""
        return int(_lib.atomdance_grid_count(self._h))

    @property
    def waypoint_count(self) -> int:
        """Number of stored waypoints."""
        return int(_lib.atomdance_waypoint_count(self._h))

    # Animation

    def move_atom_in(
        self,
        atom_id,
        x: float,
        y: float,
        z: float = 0.0,
        *,
        duration: float = 0.3,
    ) -> None:
        """Move an atom to a new position over ``duration`` seconds.

        Position is physical: the move follows a constant-jerk S-curve pinned
        to ``duration``, never a visual easing. (Easing applies only to colour,
        opacity, intensity, and camera.)
        """
        _lib.atomdance_scene_move_atom_in(self._h, _live_id(atom_id), x, y, z, duration)
        _check()

    def animate_color(
        self,
        atom_id,
        r_or_color,
        g=None,
        b=None,
        a: float = 1.0,
        *,
        duration: float = 0.3,
        easing: Easing = Easing.CUBIC_IN_OUT,
    ) -> None:
        """Smoothly transition an atom's colour. Accepts a :class:`Color`, hex
        string/int, or RGB[A] tuple — or separate ``r, g, b[, a]`` floats."""
        r, g, b, a = _rgba(r_or_color, g, b, a)
        _lib.atomdance_scene_animate_atom_color(
            self._h, _live_id(atom_id), r, g, b, a, duration, int(easing),
        )
        _check()

    def animate_opacity(
        self,
        atom_id,
        opacity: float,
        *,
        duration: float = 0.3,
        easing: Easing = Easing.CUBIC_IN_OUT,
    ) -> None:
        """Smoothly transition an atom's opacity."""
        _lib.atomdance_scene_animate_atom_opacity(
            self._h, _live_id(atom_id), opacity, duration, int(easing),
        )
        _check()

    def move_trap_in(
        self,
        trap_id,
        x: float,
        y: float,
        z: float = 0.0,
        *,
        duration: float = 0.3,
    ) -> None:
        """Move a trap to a new position over ``duration`` (physical, see
        :meth:`move_atom_in`)."""
        _lib.atomdance_scene_move_trap_in(self._h, _live_id(trap_id), x, y, z, duration)
        _check()

    def animate_intensity(
        self,
        trap_id,
        intensity: float,
        *,
        duration: float = 0.3,
        easing: Easing = Easing.CUBIC_IN_OUT,
    ) -> None:
        """Smoothly animate a trap's intensity."""
        _lib.atomdance_scene_animate_trap_intensity(
            self._h, _live_id(trap_id), intensity, duration, int(easing),
        )
        _check()

    # Camera

    def set_camera_ortho(
        self,
        center_x: float = 0.0,
        center_y: float = 0.0,
        zoom: float = 10.0,
        rotation: float = 0.0,
    ) -> None:
        """Set the 2-D orthographic camera."""
        _lib.atomdance_scene_set_camera_ortho(self._h, center_x, center_y, zoom, rotation)

    def set_camera_perspective(
        self,
        eye: PositionLike,
        target: PositionLike = (0.0, 0.0, 0.0),
        up: PositionLike = (0.0, 0.0, 1.0),
        fov_y: float = math.pi / 4,
    ) -> "Scene":
        """Set a 3-D perspective camera looking from ``eye`` at ``target``.

        ``up`` is the direction that points up on screen and ``fov_y`` the
        vertical field of view in radians. :meth:`render_to_buffer` and the
        image exports draw through this camera; :meth:`set_camera_ortho`
        returns to the flat view.

        .. code-block:: python

            scene.add_atom((0, 0, 0))
            scene.add_atom((0, 0, 4))           # a second layer above
            scene.set_camera_perspective(eye=(12, -12, 10), target=(0, 0, 2))
            rgba = scene.render_to_buffer(640, 480)

        Raises:
            AtomDanceError: A value is not finite, ``fov_y`` is outside
                ``(0, pi)``, ``eye`` equals ``target``, or ``up`` is parallel
                to the view direction. The camera is unchanged.
        """
        e, t, u = _pos(eye), _pos(target), _pos(up)
        if not _lib.atomdance_scene_set_camera_perspective(self._h, *e, *t, *u, float(fov_y)):
            _check()
        return self

    @property
    def camera(self) -> dict:
        """The scene camera as a dict.

        Orthographic: ``{"mode": "orthographic", "center": (x, y), "zoom",
        "rotation"}``. Perspective: ``{"mode": "perspective", "eye", "target",
        "up"`` (``(x, y, z)`` tuples) ``, "fov_y"}``.
        """
        p = (ctypes.c_float * 10)()
        mode = _lib.atomdance_scene_get_camera(self._h, p)
        _check()
        if mode == 0:
            return {"mode": "orthographic", "center": (p[0], p[1]), "zoom": p[2], "rotation": p[3]}
        return {"mode": "perspective", "eye": tuple(p[0:3]), "target": tuple(p[3:6]),
                "up": tuple(p[6:9]), "fov_y": p[9]}

    def fit_to_content(self, padding: float = 1.0) -> None:
        """Auto-zoom to show all entities."""
        _lib.atomdance_scene_fit_to_content(self._h, padding)

    def move_camera(
        self,
        center_x: float,
        center_y: float,
        *,
        zoom: float = 0.0,
        duration: float = 0.5,
        easing: Easing = Easing.CUBIC_IN_OUT,
    ) -> None:
        """Smoothly pan/zoom the camera.

        Parameters
        ----------
        center_x, center_y : float
            Target camera center in world coordinates.
        zoom : float
            Target zoom level (world units visible per screen height).
            Pass 0 to keep the current zoom.
        duration : float
            Transition time in seconds.
        easing : Easing
            Interpolation curve.
        """
        _lib.atomdance_scene_animate_camera(
            self._h, center_x, center_y, zoom, duration, int(easing),
        )

    # Trajectories

    def enable_trajectories(self, enabled: bool = True) -> None:
        """Enable or disable trajectory recording.

        When enabled, each atom's position is sampled as playback advances
        and rendered as a fading trail behind the atom.
        """
        _lib.atomdance_scene_set_trajectories(self._h, int(enabled))

    def clear_trajectories(self) -> None:
        """Clear all recorded trajectories."""
        _lib.atomdance_scene_clear_trajectories(self._h)

    # Tick / query

    def advance(self, dt: float) -> None:
        """Advance the cursor by *dt* (time-scaled) scene time-units as a
        playback step, firing any events crossed. For host-driven loops; a
        :class:`Viewer` drives itself."""
        _lib.atomdance_scene_advance(self._h, dt)

    @property
    def is_animating(self) -> bool:
        """``True`` while any animation is in progress."""
        return bool(_lib.atomdance_scene_is_animating(self._h))

    @property
    def atom_count(self) -> int:
        return _lib.atomdance_scene_atom_count(self._h)

    @property
    def trap_count(self) -> int:
        return _lib.atomdance_scene_trap_count(self._h)

    @property
    def shape_count(self) -> int:
        """Number of shapes in the scene, including those backing stored
        objects such as axes, zones and waypoints."""
        return _lib.atomdance_scene_shape_count(self._h)

    @property
    def aod_count(self) -> int:
        """Number of first-class AODs in the scene."""
        return _lib.atomdance_scene_aod_count(self._h)

    @property
    def gate_count(self) -> int:
        """Number of gate types in the scene."""
        return _lib.atomdance_scene_gate_count(self._h)

    def traps(self) -> List[Trap]:
        """Return a list of all trap handles in the scene."""
        n = self.trap_count
        if n == 0:
            return []
        buf = (ctypes.c_uint64 * n)()
        count = _lib.atomdance_scene_get_entity_ids(self._h, 0, buf, n)
        return [Trap(self, buf[i]) for i in range(count)]

    def atoms(self) -> List[Atom]:
        """Return a list of all atom handles in the scene."""
        n = self.atom_count
        if n == 0:
            return []
        buf = (ctypes.c_uint64 * n)()
        count = _lib.atomdance_scene_get_entity_ids(self._h, 1, buf, n)
        return [Atom(self, buf[i]) for i in range(count)]

    def nearest_atom(self, x: float, y: float) -> Tuple[Atom, float]:
        """Find the nearest visible atom to (x, y).

        Returns ``(atom, squared_distance)``.
        Raises ``ValueError`` if there are no visible atoms.
        """
        out_id = ctypes.c_uint64()
        out_d2 = ctypes.c_float()
        ok = _lib.atomdance_scene_nearest_atom(
            self._h, x, y, ctypes.byref(out_id), ctypes.byref(out_d2))
        if not ok:
            raise ValueError("No visible atoms")
        return (Atom(self, out_id.value), out_d2.value)

    # Snapshots

    def snapshot(self) -> "Frame":
        """Take a snapshot of the current scene state."""
        return Frame(_lib.atomdance_snapshot_create(self._h))

    def restore(self, snapshot: "Frame") -> None:
        """Restore the scene to a previously captured snapshot."""
        _lib.atomdance_snapshot_restore(self._h, snapshot._h)

    # Documents

    def to_document(self) -> "Document":
        """Capture this scene's serialisable state — base frame + timeline —
        as a :class:`Document` ready to save."""
        return Document(_lib.atomdance_document_from_scene(self._h))

    def save(self, path: str) -> None:
        """Save the scene to ``path``.  Format follows the extension:
        ``.adm.json`` / ``.json`` → JSON, anything else (``.adm``) → postcard."""
        self.to_document().save(path)

    @staticmethod
    def load(path: str) -> "Scene":
        """Load a scene from a saved document at ``path``, paused at t=0."""
        return Document.load(path).to_scene()

    # Hit-testing

    def pick(self, x: float, y: float, radius: float = 0.5) -> List:
        """Find entities near a world position.

        Returns a list of ``(entity_type_str, entity, distance)`` tuples,
        sorted by distance.
        """
        n, (types_buf, ids_buf, dists_buf) = _collect(
            functools.partial(_lib.atomdance_scene_pick, self._h, float(x), float(y), float(radius)),
            ctypes.c_uint32, ctypes.c_uint64, ctypes.c_float,
        )
        results = []
        for i in range(n):
            e = _pick_entity(self, types_buf[i], ids_buf[i])
            results.append((type(e).__name__.lower(), e, dists_buf[i]))
        return results

    def screen_to_world(
        self,
        screen_x: float,
        screen_y: float,
        viewport_w: float,
        viewport_h: float,
    ) -> Tuple[float, float]:
        """Convert screen coordinates to world coordinates."""
        return _out_floats(
            _lib.atomdance_scene_screen_to_world, 2, self._h, float(screen_x),
            float(screen_y), float(viewport_w), float(viewport_h))

    # Validation

    def overlapping_atoms(self, tolerance: float = 0.5) -> List:
        """Find pairs of atoms closer than *tolerance*.

        Returns a list of ``(atom_a, atom_b, distance)`` tuples.
        """
        n, (id1, id2, dists) = _collect(
            functools.partial(_lib.atomdance_scene_overlapping_atoms, self._h, float(tolerance)),
            ctypes.c_uint64, ctypes.c_uint64, ctypes.c_float,
        )
        return [(Atom(self, id1[i]), Atom(self, id2[i]), dists[i]) for i in range(n)]

    def overlapping_traps(self, tolerance: float = 0.5) -> List:
        """Find pairs of traps closer than *tolerance*.

        Returns a list of ``(trap_a, trap_b, distance)`` tuples.
        """
        n, (id1, id2, dists) = _collect(
            functools.partial(_lib.atomdance_scene_overlapping_traps, self._h, float(tolerance)),
            ctypes.c_uint64, ctypes.c_uint64, ctypes.c_float,
        )
        return [(Trap(self, id1[i]), Trap(self, id2[i]), dists[i]) for i in range(n)]

    def atoms_outside(
        self, min_x: float, min_y: float, max_x: float, max_y: float,
    ) -> List[Atom]:
        """Return atoms outside the given rectangle."""
        n, (ids,) = _collect(
            functools.partial(
                _lib.atomdance_scene_atoms_outside_rect,
                self._h, float(min_x), float(min_y), float(max_x), float(max_y),
            ),
            ctypes.c_uint64,
        )
        return [Atom(self, ids[i]) for i in range(n)]

    def traps_outside(
        self, min_x: float, min_y: float, max_x: float, max_y: float,
    ) -> List[Trap]:
        """Return traps outside the given rectangle."""
        n, (ids,) = _collect(
            functools.partial(
                _lib.atomdance_scene_traps_outside_rect,
                self._h, float(min_x), float(min_y), float(max_x), float(max_y),
            ),
            ctypes.c_uint64,
        )
        return [Trap(self, ids[i]) for i in range(n)]

    # Selection

    def select(self, entity) -> None:
        """Add an entity to the selection."""
        _lib.atomdance_scene_select(self._h, *_sel_ref(entity))

    def deselect(self, entity) -> None:
        """Remove an entity from the selection."""
        _lib.atomdance_scene_deselect(self._h, *_sel_ref(entity))

    def toggle_select(self, entity) -> None:
        """Toggle an entity's selection state."""
        _lib.atomdance_scene_toggle_select(self._h, *_sel_ref(entity))

    def clear_selection(self) -> None:
        """Deselect all entities."""
        _lib.atomdance_scene_clear_selection(self._h)

    def is_selected(self, entity) -> bool:
        """Check whether an entity is selected."""
        return bool(_lib.atomdance_scene_is_selected(self._h, *_sel_ref(entity)))

    @property
    def selection_count(self) -> int:
        """Number of currently selected entities."""
        return _lib.atomdance_scene_selection_count(self._h)

    @property
    def selected(self) -> List:
        """List of currently selected entities."""
        n = self.selection_count
        if n == 0:
            return []
        types_buf = (ctypes.c_uint32 * n)()
        ids_buf = (ctypes.c_uint64 * n)()
        count = _lib.atomdance_scene_get_selected(self._h, types_buf, ids_buf, n)
        return [_pick_entity(self, types_buf[i], ids_buf[i]) for i in range(count)]

    def set_selection_style(
        self, *, color=(1, 0.9, 0, 1), ring_width: float = 0.06, expansion: float = 0.1,
    ) -> None:
        """Configure the visual style of the selection highlight."""
        c = _resolve_color(color)
        _lib.atomdance_scene_set_selection_style(
            self._h, c[0], c[1], c[2], c[3], float(ring_width), float(expansion),
        )

    # Helpers

    def create_trap_grid(
        self,
        cols: int,
        rows: int,
        spacing: float = 1.0,
        origin: Tuple[float, float] = (0.0, 0.0),
        kind: TrapKind = TrapKind.STATIC,
    ) -> List[Trap]:
        """Create a rectangular ``cols × rows`` grid of traps on a uniform lattice.

        Traps are placed at ``origin + (col, row) * spacing`` in row-major order.
        Pass ``kind=TrapKind.DYNAMIC`` for tweezers. Returns the list of trap
        handles in creation order.
        """
        cap = cols * rows
        out = (ctypes.c_uint64 * cap)()
        _lib.atomdance_helpers_create_trap_grid(
            self._h, cols, rows, spacing, origin[0], origin[1],
            int(kind), out, cap,
        )
        return [Trap(self, v) for v in out]

    def create_trap_array(
        self,
        positions: List[Tuple[float, float, float]],
        kind: TrapKind = TrapKind.STATIC,
    ) -> List[Trap]:
        """Create traps at arbitrary positions. Returns list of trap handles."""
        arr, n = _waypoints_array(positions)
        out = (ctypes.c_uint64 * n)()
        _lib.atomdance_helpers_create_trap_array(
            self._h, arr, n, int(kind), out,
        )
        return [Trap(self, v) for v in out]

    def create_grid_lines(
        self,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        cols: int = 8,
        rows: int = 8,
        spacing: float = 1.0,
        stroke_color: Tuple[float, float, float, float] = (0.25, 0.25, 0.25, 0.25),
        stroke_width: float = 0.02,
    ) -> "SceneGrid":
        """Create a stored grid of overlay lines. Same as :meth:`add_grid`, with
        defaults for every argument; returns the :class:`SceneGrid`."""
        return self.add_grid(origin, cols, rows, spacing, color=stroke_color, stroke_width=stroke_width)

    def create_trap_tensor_grid(
        self,
        x_positions: List[float],
        y_positions: List[float],
        x_intensities: Optional[List[float]] = None,
        y_intensities: Optional[List[float]] = None,
        kind: TrapKind = TrapKind.STATIC,
    ) -> List[Trap]:
        """Create a tensor-product trap grid from two coordinate lists.

        Places a trap at every ``x × y`` crossing (column-major). Each trap's
        intensity is the product of its column and row intensities, defaulting
        to ``1.0``. Pass ``kind=TrapKind.DYNAMIC`` for tweezers. Returns the
        list of trap handles.
        """
        nx, ny = len(x_positions), len(y_positions)
        xp = (ctypes.c_float * nx)(*x_positions)
        yp = (ctypes.c_float * ny)(*y_positions)
        xi = (ctypes.c_float * nx)(*x_intensities) if x_intensities else None
        yi = (ctypes.c_float * ny)(*y_intensities) if y_intensities else None
        cap = nx * ny
        out = (ctypes.c_uint64 * cap)()
        count = _lib.atomdance_helpers_create_trap_tensor_grid(
            self._h, xp, nx, yp, ny, xi, yi, int(kind), out, cap,
        )
        return [Trap(self, v) for v in out[:count]]

    # Timeline schedule

    def append(self, schedule: Union["Sequence", "Timeline"]) -> "Scene":
        """Append a :class:`Sequence` or :class:`Timeline` to the session.

        A sequence is compiled against the schedule's end-state, so chained
        calls continue from one another — the whole session is one timeline you
        can scrub, replay, and export. Appending only extends the schedule; it
        starts no clock. Watch it with :meth:`show` / :meth:`play`, or step the
        cursor with :meth:`seek` / :meth:`advance`.

        Raises
        ------
        AtomDanceError
            If a sequence failed to compile (e.g. a referenced entity does not
            exist, or the sequence is empty).
        """
        if isinstance(schedule, Sequence):
            ok = bool(_lib.atomdance_scene_append(self._h, schedule._h))
        else:  # Timeline
            ok = bool(_lib.atomdance_scene_append_timeline(self._h, schedule._h))
        if not ok:
            _check()
            raise AtomDanceError("append failed")
        return self

    def play(
        self,
        sequence: "Sequence",
        *,
        speed: float = 1.0,
        wait: bool = False,
        view_3d: bool = False,
    ) -> "Viewer":
        """Convenience one-liner: :meth:`append` *sequence*, open a
        :class:`Viewer`, and start playing. Returns the viewer — steer it with
        :meth:`Viewer.pause` / :meth:`Viewer.seek` / :meth:`Viewer.set_speed`.

        Pass ``wait=True`` to block until the window closes, and
        ``view_3d=True`` to open in the 3D view (see :meth:`show`). For
        headless work (export, tests) use :meth:`append` +
        :meth:`export_video` or :meth:`seek` instead.
        """
        self.append(sequence)
        v = self.show(view_3d=view_3d)
        v.set_speed(speed)
        v.resume()
        if wait:
            v.wait()
        return v

    def play_trajectory(self, trajectory: Union["Trajectory", str]) -> None:
        """Play a :class:`Trajectory` (or its JSON string) by interpolating the
        sampled positions — the playback path for simulator output.

        The document's units are adopted (time unit always; length label only
        when the scene has none). Tracks that don't resolve to a live entity are
        skipped silently. Call :meth:`advance` to play; seek/reset behave as for
        a played sequence.

        Raises
        ------
        AtomDanceError
            If the JSON is invalid or its schema version is unsupported.
        """
        s = trajectory if isinstance(trajectory, str) else trajectory.to_json()
        if not _lib.atomdance_scene_play_trajectory_json(self._h, s.encode("utf-8")):
            _check()

    def drain_events(self) -> List["TimelineEvent"]:
        """Return the timeline events crossed since the last call.

        Events fire once as :meth:`advance` moves past them — poll this each
        frame to react to markers and measurement points."""
        raw = _lib.atomdance_scene_drain_events(self._h)
        if not raw:
            _check()
            return []
        out: List[TimelineEvent] = []
        for e in _take_json(raw):
            entity = e.get("target_entity", -1)
            target = None if entity < 0 else e.get("target_id")
            out.append(TimelineEvent(
                time=e["time"],
                label=e["label"],
                category=EventCategory(e["category"]),
                target=target,
                target_kind=_ENTITY_KIND_NAMES.get(entity),
            ))
        return out

    def reset_playback(self) -> "Scene":
        """Drop the timeline and rewind to the base figure, clearing trajectories.

        The inverse of :meth:`append`. (:meth:`clear` instead removes every
        entity.)
        """
        _lib.atomdance_scene_reset_playback(self._h)
        return self

    def commit(self) -> "Scene":
        """Bake the timeline's end-state into a fresh base and clear history.

        Spawned entities become permanent scene-owned entities. Use this to keep
        a long interactive session bounded — subsequent :meth:`append` calls
        start from the committed figure.
        """
        _lib.atomdance_scene_commit(self._h)
        return self

    def stop(self) -> "Scene":
        """Bake the frame at the *current* cursor into a fresh base and clear the
        timeline. Like :meth:`commit`, but freezes where playback is now instead
        of fast-forwarding to the end.
        """
        _lib.atomdance_scene_stop(self._h)
        return self

    @property
    def cursor(self) -> float:
        """Current cursor in scene time-units (0 with no timeline)."""
        return _lib.atomdance_scene_cursor(self._h)

    def seek(self, time_: float) -> "Scene":
        """Move the cursor to *time_* and recompute the displayed frame.

        A silent scrub — crossing an event does not fire it. Transport
        (play/pause/speed) belongs to the :class:`Viewer`; this is the scene's
        own cursor.

        Edits at the cursor (``teleport``, ``*_at``, ``fire_gate``) only extend
        the schedule. They show after the next seek, so call
        ``scene.seek(scene.cursor)`` after a batch of edits.
        """
        _lib.atomdance_scene_seek(self._h, time_)
        return self

    @property
    def instruction_starts(self) -> List[float]:
        """Start times of the timeline's instructions, sorted and distinct.

        Every operation start, event and barrier step counts; operations that
        start together count once. Empty with no timeline.
        """
        return self._times(_lib.atomdance_scene_instruction_starts)

    @property
    def timeline_step_starts(self) -> List[float]:
        """Start times of the timeline's barrier-delimited steps."""
        return self._times(_lib.atomdance_scene_timeline_step_starts)

    def _times(self, fn) -> List[float]:
        n = fn(self._h, None, 0)
        buf = (ctypes.c_float * n)()
        fn(self._h, buf, n)
        return list(buf)

    def next_instruction(self, t: Optional[float] = None) -> Optional[float]:
        """Time of the next instruction start after ``t`` (default: the
        cursor), or the timeline end once past the last one. ``None`` at the
        end or with no timeline.

        Step a schedule one instruction at a time:

        .. code-block:: python

            scene.append(seq)
            while (t := scene.next_instruction()) is not None:
                scene.seek(t)
                scene.save_png(f"step_{t:.2f}.png")
        """
        return self._step(_lib.atomdance_scene_next_instruction, t)

    def prev_instruction(self, t: Optional[float] = None) -> Optional[float]:
        """Time of the last instruction start before ``t`` (default: the
        cursor). ``None`` at or before the first one."""
        return self._step(_lib.atomdance_scene_prev_instruction, t)

    def _step(self, fn, t: Optional[float]) -> Optional[float]:
        out = ctypes.c_float()
        found = fn(self._h, self.cursor if t is None else float(t), ctypes.byref(out))
        return out.value if found else None

    @property
    def has_timeline(self) -> bool:
        """``True`` if a timeline is loaded."""
        return bool(_lib.atomdance_scene_has_timeline(self._h))

    @property
    def timeline_progress(self) -> float:
        """Normalised progress ``[0, 1]``."""
        return _lib.atomdance_scene_timeline_progress(self._h)

    @property
    def timeline_duration(self) -> float:
        """Total timeline duration in scene time-units."""
        return _lib.atomdance_scene_timeline_duration(self._h)

    # Viewer

    def show(self, *, view_3d: bool = False) -> "Viewer":
        """Open an interactive viewer window on this scene and return its
        :class:`Viewer`. A previously open window is closed first (one window
        per process).

        The window runs on a background thread and owns the playback clock — it
        renders the scene and advances its cursor each frame, so you never step
        it yourself. Mutations and further :meth:`append` calls are picked up
        live. Inspired by ``matplotlib.pyplot.show()`` and ``Makie.display()``.

        With ``view_3d=True`` the window opens in its 3D view: atoms and traps
        at their real ``z`` over a floor grid, navigated like Blender (middle
        drag orbits, Shift + middle drag pans, the wheel zooms; numpad 1/3/7
        look from the front, right and top). Press ``V`` in the window to
        switch between 2D and 3D at any time.

        .. code-block:: python

            scene = Scene()
            scene.add_atom((0, 0, 0))
            scene.add_atom((0, 0, 4))   # a second layer, 4 µm higher
            scene.show(view_3d=True)
        """
        global _CURRENT_VIEWER
        if _CURRENT_VIEWER is not None:
            _CURRENT_VIEWER.close()
        open_viewer = _lib.atomdance_viewer_open_3d if view_3d else _lib.atomdance_viewer_open
        handle = open_viewer(self._h)
        if not handle:
            _check()
            raise RuntimeError("Failed to open viewer window")
        v = Viewer(self, handle)
        _CURRENT_VIEWER = v
        return v

    def render_to_buffer(
        self,
        width: int = 1920,
        height: int = 1080,
        *,
        background: Optional[Tuple[float, float, float, float]] = None,
    ) -> bytes:
        """Render the current scene to an RGBA pixel buffer (off-screen).

        Parameters
        ----------
        width, height : int
            Output image dimensions in pixels.
        background : colour, optional
            Clear colour. ``None`` (the default) uses the scene's background,
            as the viewer does.

        Returns
        -------
        bytes
            Raw RGBA pixel data, ``width * height * 4`` bytes.
        """
        buf_len = width * height * 4
        buf = (ctypes.c_uint8 * buf_len)()
        out_len = ctypes.c_uint32(0)
        cr, cg, cb, ca = _clear(background)
        ok = _lib.atomdance_scene_render_to_buffer(
            self._h, width, height, cr, cg, cb, ca,
            buf, ctypes.byref(out_len),
        )
        if not ok:
            _check()
            raise RuntimeError("Off-screen rendering failed")
        return bytes(buf[:out_len.value])

    def save_png(
        self,
        path: str,
        width: int = 1920,
        height: int = 1080,
        *,
        background: Optional[Tuple[float, float, float, float]] = None,
    ) -> None:
        """Render the scene and save as a PNG file."""
        with open(path, "wb") as f:
            f.write(self._png_bytes(width, height, background))

    def _png_bytes(self, width: int, height: int, background=None) -> bytes:
        cr, cg, cb, ca = _clear(background)
        out_ptr = ctypes.c_void_p()
        out_len = ctypes.c_size_t()
        ok = _lib.atomdance_scene_render_png(
            self._h, width, height, cr, cg, cb, ca,
            ctypes.byref(out_ptr), ctypes.byref(out_len),
        )
        if not ok or not out_ptr.value:
            _check()
            raise RuntimeError("Off-screen rendering failed")
        try:
            return ctypes.string_at(out_ptr, out_len.value)
        finally:
            _lib.atomdance_bytes_free(out_ptr, out_len.value)

    def export_svg(
        self,
        width: float = 800,
        height: float = 600,
        *,
        background: Optional[Tuple[float, float, float, float]] = None,
    ) -> str:
        """Export the scene as an SVG string.

        Returns a self-contained SVG suitable for publication figures.
        """
        r, g, b, a = _clear(background)
        return _take_str(_lib.atomdance_scene_export_svg(self._h, width, height, r, g, b, a),
                         "SVG export failed")

    def save_svg(
        self,
        path: str,
        width: float = 800,
        height: float = 600,
        *,
        background: Optional[Tuple[float, float, float, float]] = None,
    ) -> None:
        """Export the scene and save as an SVG file."""
        svg = self.export_svg(width, height, background=background)
        with open(path, "w") as f:
            f.write(svg)

    def export_video(
        self,
        path: str,
        *,
        width: int = 1920,
        height: int = 1080,
        fps: int = 60,
        duration: float = 0.0,
        speed: float = 1.0,
        background: Optional[Tuple[float, float, float, float]] = None,
    ) -> None:
        """Render the active timeline to a video file.

        Requires ffmpeg on ``PATH``.

        Parameters
        ----------
        path : str
            Output file path (e.g. ``"output.mp4"``).
        width, height : int
            Frame dimensions.
        fps : int
            Frames per second.
        duration : float
            Override duration in seconds. 0 = use timeline duration.
        speed : float
            Playback speed multiplier.
        background : colour, optional
            Clear colour. ``None`` (the default) uses the scene's background.
        """
        cr, cg, cb, ca = _clear(background)
        ok = _lib.atomdance_scene_export_video(
            self._h, path.encode("utf-8"),
            width, height, fps,
            float(duration), float(speed),
            cr, cg, cb, ca,
        )
        if not ok:
            _check()
            raise RuntimeError(
                "Video export failed (no active timeline, or ffmpeg not found)"
            )

    # Jupyter display

    def _repr_png_(self) -> bytes:
        """Jupyter PNG display hook."""
        return self._png_bytes(800, 600)

    def _repr_html_(self) -> str:
        """Jupyter HTML display hook — shows an animated sequence if one is active."""
        import base64

        if not self.has_timeline or self.timeline_duration <= 0:
            png = self._repr_png_()
            b64 = base64.b64encode(png).decode()
            return f'<img src="data:image/png;base64,{b64}" />'

        w, h, fps = 600, 450, 30
        bg = None  # the scene's own background
        total = self.timeline_duration
        MAX_FRAMES = 240  # frames are base64-embedded in the cell; cap the size
        n_frames = max(1, int(total * fps))
        if n_frames > MAX_FRAMES:
            import warnings
            warnings.warn(
                f"Animation is {n_frames} frames at {fps} fps; capping the inline "
                f"preview to {MAX_FRAMES}. Use scene.play() for full-rate playback.",
                stacklevel=2,
            )
            n_frames = MAX_FRAMES
        dt = total / n_frames

        frames_b64 = []
        saved_cursor = self.cursor  # displaying must not move the live cursor
        self.seek(0.0)
        for i in range(n_frames + 1):
            if i:
                self.advance(dt)
            frames_b64.append(base64.b64encode(self._png_bytes(w, h, bg)).decode())
        self.seek(saved_cursor)  # leave playback where we found it

        import uuid
        uid = uuid.uuid4().hex[:8]
        frames_js = ",\n".join(f'"{f}"' for f in frames_b64)
        return f"""
<div>
<img id="anim_{uid}" width="{w}" height="{h}" src="data:image/png;base64,{frames_b64[0]}" />
<div>
<button onclick="document.getElementById('ctrl_{uid}').playing=true">Play</button>
<button onclick="document.getElementById('ctrl_{uid}').playing=false">Pause</button>
<input id="ctrl_{uid}" type="range" min="0" max="{len(frames_b64)-1}" value="0" style="width:{w}px"
  oninput="document.getElementById('anim_{uid}').src='data:image/png;base64,'+frames_{uid}[this.value]" />
</div>
<script>
var frames_{uid} = [{frames_js}];
document.getElementById('ctrl_{uid}').playing = true;
(function loop_{uid}() {{
  var ctrl = document.getElementById('ctrl_{uid}');
  if (ctrl && ctrl.playing) {{
    var v = parseInt(ctrl.value) + 1;
    if (v >= frames_{uid}.length) v = 0;
    ctrl.value = v;
    document.getElementById('anim_{uid}').src = 'data:image/png;base64,' + frames_{uid}[v];
  }}
  setTimeout(loop_{uid}, {int(1000/fps)});
}})();
</script>
</div>"""


class Sequence:
    """A declarative sequence of tweezer movements and entity lifecycle events.

    Consecutive moves on the same entity chain automatically. Use
    :meth:`barrier` to synchronise all entities before continuing.
    :meth:`spawn_atom` / :meth:`despawn` materialize and remove
    entities mid-playback so memory stays bounded to the currently-live
    count (use for large entity pools where only a subset is active at
    a time).

    Parameters
    ----------
    max_velocity : float
        Default peak velocity for position moves (world units / second).

    Examples
    --------
    >>> seq = Sequence(max_velocity=5.0)
    >>> seq.pickup(tw)                     # tweezer grabs the atom under it
    >>> seq.move_to(tw, 5.0, 3.0)          # carry it to (5, 3)
    >>> seq.release(tw)                    # let go
    >>> seq.barrier()                      # wait for all tweezers
    >>> sa = seq.spawn_atom((0, 0), fade=0.3)   # fade-in mid-playback
    >>> seq.move(sa, (3, 0))               # by (3, 0)
    >>> seq.despawn(sa, fade=0.3)     # fade-out, then remove
    >>> scene.play(seq, speed=0.5)
    """

    def __init__(self, max_velocity: float = 5.0) -> None:
        self._h = _lib.atomdance_sequence_new(max_velocity)

    def __del__(self) -> None:
        if getattr(self, "_h", None):
            _lib.atomdance_sequence_destroy(self._h)
            self._h = None

    def __repr__(self) -> str:
        return "Sequence(…)"

    def to_json(self, *, pretty: bool = False) -> str:
        """Serialise this sequence (declarative program) to JSON.

        A sequence saved and reloaded via :meth:`from_json` compiles against
        the same scene and produces the same timeline.
        """
        return _take_str(_lib.atomdance_sequence_to_json(self._h, 1 if pretty else 0),
                         "Sequence.to_json failed")

    @staticmethod
    def from_json(s: str) -> "Sequence":
        """Rebuild a Sequence from a JSON string produced by :meth:`to_json`."""
        return Sequence._from_handle(
            _from_json(_lib.atomdance_sequence_from_json, s, "Sequence"))

    def to_postcard(self) -> bytes:
        """Serialise this sequence to a compact binary buffer (postcard wire format).

        Rust-to-Rust. Use :meth:`to_json` for cross-language archival.
        """
        return _to_postcard(_lib.atomdance_sequence_to_postcard, self._h, "Sequence")

    @staticmethod
    def from_postcard(data: bytes) -> "Sequence":
        """Rebuild a Sequence from bytes produced by :meth:`to_postcard`."""
        return Sequence._from_handle(
            _from_postcard(_lib.atomdance_sequence_from_postcard, data, "Sequence"))

    @staticmethod
    def _from_handle(handle) -> "Sequence":
        seq = Sequence.__new__(Sequence)
        seq._h = handle
        return seq

    # Binding (explicit) + capture (smart)

    def bind(self, atom_id, tweezer_id) -> None:
        """Bind an atom to a trap or tweezer (explicit, no scan).

        From this point the atom keeps its current offset and rides every
        tweezer displacement (via :meth:`move`) until :meth:`unbind`.
        Both ids may be scene-owned or sequence-spawned handles. To grab
        whichever atom happens to sit under the tweezer, use :meth:`pickup`.
        """
        ak, aid = _entity_ref(atom_id, (Atom,))
        tk, tid = _entity_ref(tweezer_id, (Trap,))
        _lib.atomdance_sequence_bind(self._h, ak, aid, tk, tid)

    def unbind(self, atom_id) -> None:
        """Release an atom's current binding. It stays where it is."""
        ak, aid = _entity_ref(atom_id, (Atom,))
        _lib.atomdance_sequence_unbind(self._h, ak, aid)

    def pickup(self, tweezer_id, tol: float = 0.5) -> None:
        """Smart pickup: at playback the tweezer grabs whatever atom sits within
        ``tol`` of its position.

        Resolved against live positions, so editing earlier moves changes who is
        grabbed. Use :meth:`bind` to name an atom directly instead. Given an AOD,
        routes to :meth:`aod_pickup` (one atom per occupied tone).
        """
        if isinstance(tweezer_id, Aod):
            return self.aod_pickup(tweezer_id, tol)
        tk, tid = _entity_ref(tweezer_id, (Trap,))
        _lib.atomdance_sequence_pickup(self._h, tk, tid, float(tol))

    def release(self, tweezer_id) -> None:
        """Release whatever the tweezer is holding. Given an AOD, routes to
        :meth:`aod_release` (releases every atom it holds)."""
        if isinstance(tweezer_id, Aod):
            return self.aod_release(tweezer_id)
        tk, tid = _entity_ref(tweezer_id, (Trap,))
        _lib.atomdance_sequence_release(self._h, tk, tid)

    def _move_fns(self, entity):
        """Resolve ``(ref_kind, id, move_fn, path_fn, move_to_fn)`` for a move on
        ``entity``."""
        rk, rid = _entity_ref(entity, (Atom, Trap))
        if _entity_kind(entity) == 0:
            return (rk, rid, _lib.atomdance_sequence_move_atom,
                    _lib.atomdance_sequence_move_atom_path, _lib.atomdance_sequence_move_atom_to)
        return (rk, rid, _lib.atomdance_sequence_move_tweezer,
                _lib.atomdance_sequence_move_tweezer_path, _lib.atomdance_sequence_move_tweezer_to)

    def move(
        self,
        entity,
        dx_or_delta,
        dy=None,
        dz=0.0,
        *,
        profile: Optional[Profile] = None,
    ) -> None:
        """Move an atom or trap by a relative delta ``(dx, dy, dz)``.

        Dispatches on ``entity``: atoms move directly; traps (and tweezers,
        which are dynamic traps) move with any bound atom riding along. The move
        is *relative* — the delta is added to the entity's position at the
        cursor, so moves compose under timeline editing and chain after the
        entity's previous instruction. ``seq.move(tw, 0, 0)`` does not move
        anything; to go to a position use :meth:`move_to`.

        ``profile`` is a :class:`Profile` object (e.g. ``ConstantJerk(velocity=5)``,
        ``Linear(v_max=2.0)``, or a pinned ``Linear(v_max=2.0, duration=3.0)``).
        Each profile carries its own constraint budget; a pinned ``duration`` too
        fast for that budget raises at :meth:`Scene.play` / :meth:`Sequence.duration`
        time. Pass ``profile=None`` (the default) to use the sequence default set
        via :meth:`set_default_profile` (constant-jerk at the sequence's velocity
        when unset).

        >>> seq.move(tw, (5, 0), profile=ConstantJerk(velocity=5.0))  # budget-driven
        >>> seq.move(tw, (5, 0), profile=Linear(v_max=2.0, duration=2.5))  # pinned
        """
        x, y, z = _pos(dx_or_delta, dy, dz)
        rk, rid, fn, _path, _to = self._move_fns(entity)
        fn(self._h, rk, rid, x, y, z, *_profile_args(profile))

    def move_to(
        self,
        entity,
        x_or_pos,
        y=None,
        z=0.0,
        *,
        profile: Optional[Profile] = None,
    ) -> None:
        """Move an atom or trap to the absolute position ``(x, y, z)``.

        The animated counterpart of :meth:`teleport`, and the absolute
        counterpart of :meth:`move`: the sequence works out the delta from
        where the entity stands after its earlier instructions (moves,
        teleports, turn-ons), so the move animates exactly like a :meth:`move`
        with that delta. A tweezer carries any bound atom along; ``profile``
        works as in :meth:`move`. Moving to the current position is a
        zero-length move.

        An atom bound to a tweezer with :meth:`bind` still lands on the target.
        An atom whose position is only decided during playback — bound to an
        AOD tone, or after any smart :meth:`pickup` earlier in the sequence —
        cannot be moved with ``move_to``: :meth:`Scene.append` raises. Use
        :meth:`move` for those.

        >>> seq.move(tw, 4, 0)      # by +4 in x
        >>> seq.move_to(tw, 0, 0)   # back to the origin
        >>> seq.move_to(tw, (2, 3), profile=Linear(v_max=2.0, duration=2.5))
        """
        x, y, z = _pos(x_or_pos, y, z)
        rk, rid, _move, _path, fn = self._move_fns(entity)
        fn(self._h, rk, rid, x, y, z, *_profile_args(profile))

    def move_path(
        self, entity, waypoints: "_Seq", *, profile: Optional[Profile] = None,
    ) -> None:
        """Move an atom or trap through ``waypoints`` as one velocity-continuous
        path — a single speed profile over the whole polyline, so it rests only
        at the endpoints, never at an interior waypoint. The last waypoint is the
        destination. ``profile`` is a :class:`Profile` object as in :meth:`move`
        (``None`` → the sequence default)."""
        rk, rid, _move, fn, _to = self._move_fns(entity)
        pts, npts = _waypoints_array(waypoints)
        fn(self._h, rk, rid, pts, npts, *_profile_args(profile))

    def move_x(self, entity, dx: float, *, profile: Optional[Profile] = None) -> None:
        """Single-axis :meth:`move` — displace by ``dx`` along x only.
        A distinct, common motion worth its own verb."""
        self.move(entity, dx, 0.0, 0.0, profile=profile)

    def move_y(self, entity, dy: float, *, profile: Optional[Profile] = None) -> None:
        """Single-axis :meth:`move` — displace by ``dy`` along y only."""
        self.move(entity, 0.0, dy, 0.0, profile=profile)

    # Instant / teleport

    def teleport(self, entity, x_or_pos, y=None, z=0.0) -> None:
        """Instantly set an entity's position (zero duration, no animation).

        Dispatches on ``entity``: atoms jump alone; traps/tweezers take any
        bound atom along. :meth:`move_to` is the animated version."""
        x, y, z = _pos(x_or_pos, y, z)
        rk, rid = _entity_ref(entity, (Atom, Trap))
        if _entity_kind(entity) == 0:
            _lib.atomdance_sequence_place_atom(self._h, rk, rid, x, y, z)
        else:
            _lib.atomdance_sequence_teleport_tweezer(self._h, rk, rid, x, y, z)

    def turn_on(self, entity, *args, duration: float = 0.0) -> None:
        """Turn a tweezer or AOD on. ``duration > 0`` fades it in.

        For a tweezer pass the target position (it teleports there and becomes
        active): ``turn_on(tweezer, x, y)`` or ``turn_on(tweezer, (x, y))``.
        For an AOD pass the tone offsets: ``turn_on(aod, x_tones, y_tones)``
        (turning on an already-on AOD just resets its tones)."""
        if isinstance(entity, Aod):
            x_tones, y_tones = args
            xa, nx = _tone_array(x_tones)
            ya, ny = _tone_array(y_tones)
            _lib.atomdance_sequence_aod_turn_on(self._h, _object_id(entity, Aod), xa, nx, ya, ny, float(duration))
        else:
            x, y, z = _pos(*args)
            tk, tid = _entity_ref(entity, (Trap,))
            _lib.atomdance_sequence_tweezer_on(self._h, tk, tid, x, y, z, float(duration))

    def turn_off(self, entity, *, duration: float = 0.0) -> None:
        """Turn a tweezer or AOD off (``duration > 0`` fades it out)."""
        if isinstance(entity, Aod):
            _lib.atomdance_sequence_aod_turn_off(self._h, _object_id(entity, Aod), float(duration))
        else:
            tk, tid = _entity_ref(entity, (Trap,))
            _lib.atomdance_sequence_tweezer_off(self._h, tk, tid, float(duration))

    # Synchronisation

    def barrier(self, entities=None, after=None) -> None:
        """Insert a synchronisation barrier.

        ``barrier()`` is global: every entity waits for the slowest before any
        subsequent instruction begins.

        ``barrier([a, b])`` is a barrier over a subset — ``a`` and ``b`` wait
        for each other, everything else flows past unblocked.

        ``barrier([a, b], [c, d])`` is one-way: ``a`` and ``b`` resume only once
        ``c`` and ``d`` have reached the barrier; ``c`` and ``d`` do not wait.

        Only atoms, traps and shapes are addressable (as for :meth:`wait`); an
        AOD's frontier is reached through an atom it carries, or through the
        global barrier.
        """
        if entities is None and after is None:
            _lib.atomdance_sequence_barrier(self._h)
            return
        wk, wr, wi, nw = _any_ref_arrays(entities or ())
        sk, sr, si, ns = _any_ref_arrays(after or ())
        _lib.atomdance_sequence_barrier_between(self._h, wk, wr, wi, nw, sk, sr, si, ns)

    def wait(self, target, duration: float) -> None:
        """Idle one entity for ``duration`` — a gap in its timeline.

        Lets a later instruction on this entity start after a delay (e.g. so it
        begins partway through another entity's move)."""
        ek = _entity_kind(target)
        rk, rid = _entity_ref(target)
        _lib.atomdance_sequence_wait(self._h, ek, rk, rid, duration)

    def wait_all(self, duration: float) -> None:
        """Timed barrier: sync all entities to the frontier, then idle ``duration``."""
        _lib.atomdance_sequence_wait_all(self._h, duration)

    def mark(
        self,
        label: str,
        *,
        category: EventCategory = EventCategory.MARKER,
        target=None,
        target_kind: str = "atom",
    ) -> None:
        """Place a semantic marker at the current cursor.

        Reported through :meth:`Scene.drain_events` when playback crosses it —
        the hook for mid-circuit readout, measurement snapshots, or logging.
        Optionally associate it with an entity (``target`` is its key,
        ``target_kind`` = ``"atom"``/``"trap"``/``"shape"``)."""
        enc = label.encode("utf-8") if label else None
        cat = int(EventCategory(category))
        if target is None:
            _lib.atomdance_sequence_marker(self._h, enc, cat)
            return
        # An entity handle carries its own kind and (ref_kind, id) — resolve it
        # the way wait() does, so a sequence-spawned target isn't mis-resolved as
        # scene-owned. A raw int falls back to target_kind + a scene ref.
        if isinstance(target, int):
            entity_kind = _ENTITY_KIND_CODES.get(target_kind, 0)
            rk, rid = _REF_KIND_SCENE, int(target)
        else:
            entity_kind = _entity_kind(target)
            rk, rid = _entity_ref(target)
        _lib.atomdance_sequence_marker_for(self._h, enc, cat, entity_kind, rk, rid)

    def duration(self, scene: "Scene") -> float:
        """Total time this sequence compiles to against ``scene``, in seconds.

        Answers "how long will this program take?" before playing. Raises if
        the sequence fails to compile against the scene."""
        d = _lib.atomdance_sequence_duration(self._h, scene._h)
        if d < 0.0:
            _check()
        return float(d)

    def animate_color(
        self,
        atom_id,
        r_or_color,
        g=None,
        b=None,
        a=1.0,
        *,
        duration: float = 0.0,
    ) -> None:
        """Change an atom's or a shape's colour. ``duration`` ≤ 0 means instant.

        A shape's fill and stroke both take the new colour, each keeping its
        own alpha, so a translucent zone stays translucent. Flash a zone on a
        global pulse:

        >>> seq.animate_color(zone_box, "#ff4040", duration=0.1)
        >>> seq.animate_color(zone_box, "#4080ff", duration=0.3)
        """
        r, g, b, a = _rgba(r_or_color, g, b, a)
        ak, aid = _entity_ref(atom_id, (Atom, Shape))
        fn = (_lib.atomdance_sequence_set_shape_color if isinstance(atom_id, Shape)
              else _lib.atomdance_sequence_set_color)
        fn(self._h, ak, aid, r, g, b, a, duration)

    def animate_opacity(
        self,
        atom_id,
        opacity: float,
        *,
        duration: float = 0.0,
    ) -> None:
        """Change an atom's or a shape's opacity. ``duration`` ≤ 0 means instant."""
        ak, aid = _entity_ref(atom_id, (Atom, Shape))
        fn = (_lib.atomdance_sequence_set_shape_opacity if isinstance(atom_id, Shape)
              else _lib.atomdance_sequence_set_opacity)
        fn(self._h, ak, aid, opacity, duration)

    def animate_intensity(
        self,
        trap_id,
        intensity: float,
        *,
        duration: float = 0.0,
    ) -> None:
        """Change a trap's intensity. ``duration`` ≤ 0 means instant."""
        tk, tid = _entity_ref(trap_id, (Trap,))
        _lib.atomdance_sequence_set_intensity(self._h, tk, tid, intensity, duration)

    # Lifecycle — spawn, despawn, show, hide.

    def spawn_atom(self, x_or_pos, y=None, z=0.0, *, color=None, radius: float = -1.0,
                   role: Optional["Role"] = None, fade: float = 0.0, **style) -> "Atom":
        """Queue an atom to be materialized into the scene at the current
        sequence cursor. Returns a sequence-owned :class:`Atom` handle.

        ``color`` defaults to ``None``, which means the atom inherits the
        scene theme's atom color. ``style`` takes the keywords of
        :meth:`Scene.set_atom_style` (``glow``, ``opacity``, ``label``, …) and
        ``role`` a :class:`Role` of the scene the sequence plays on.
        ``fade`` > 0 runs a paired opacity 0 → 1 ramp over that duration.

        >>> ancilla = scene.add_role("ancilla", color="#f93")
        >>> a = seq.spawn_atom(0, 0, role=ancilla, label="a1", fade=0.3)
        >>> seq.move(a, (5, 0))
        """
        pos = _pos(x_or_pos, y, z)
        sid = _spawn_from(
            lambda h, i, r: _lib.atomdance_sequence_spawn_atom_from(self._h, h, i, r, float(fade)),
            _atom_template(pos, color, radius, style), role)
        return Atom(None, sid, kind=_REF_KIND_SEQ)

    def spawn_trap(self, x_or_pos, y=None, z=0.0, *, kind: "TrapKind" = None, color=None,
                   radius: float = -1.0, fade: float = 0.0, **style) -> "Trap":
        """Queue a trap to materialize. Returns a sequence-owned :class:`Trap`.

        ``color`` defaults to ``None``, which means the trap inherits the
        scene theme's trap color. ``style`` takes the keywords of
        :meth:`Scene.set_trap_style` (including ``label``).
        """
        pos = _pos(x_or_pos, y, z)
        sid = _spawn_from(
            lambda h, i, _r: _lib.atomdance_sequence_spawn_trap_from(self._h, h, i, float(fade)),
            _trap_template(pos, kind, color, radius, style))
        return Trap(None, sid, kind=_REF_KIND_SEQ)

    def _spawn_shape(self, build, fade) -> "Shape":
        sid = _spawn_from(
            lambda h, i, _r: _lib.atomdance_sequence_spawn_shape_from(self._h, h, i, float(fade)), build)
        return Shape(None, sid, kind=_REF_KIND_SEQ)

    def spawn_shape_rect(self, min_xy, max_xy, *, fill=(0.0, 0.0, 0.0, 0.0), stroke=(1.0, 1.0, 1.0, 1.0),
                         stroke_width: float = 0.03, fade: float = 0.0, **kwargs) -> "Shape":
        """Queue a rectangle to materialize. Other keywords are those of
        :meth:`Scene.add_rect` (``opacity``, ``layer``, ``corner_radius``,
        ``dash``, …)."""
        return self._spawn_shape(_rect_template(min_xy, max_xy, fill, stroke, stroke_width, kwargs), fade)

    def spawn_shape_circle(self, center, radius: float, *, fill=(0.0, 0.0, 0.0, 0.0),
                           stroke=(1.0, 1.0, 1.0, 1.0), stroke_width: float = 0.03,
                           fade: float = 0.0, **kwargs) -> "Shape":
        """Queue a circle to materialize. Other keywords are those of
        :meth:`Scene.add_circle`."""
        return self._spawn_shape(_circle_template(center, radius, fill, stroke, stroke_width, kwargs), fade)

    def spawn_shape_polygon(self, vertices, *, fade: float = 0.0, **kwargs) -> "Shape":
        """Queue a polygon to materialize; takes the arguments of :meth:`Scene.add_polygon`."""
        return self._spawn_shape(lambda s: s.add_polygon(vertices, **kwargs), fade)

    def spawn_shape_line(self, points, *, fade: float = 0.0, **kwargs) -> "Shape":
        """Queue a polyline to materialize; takes the arguments of :meth:`Scene.add_line`."""
        return self._spawn_shape(lambda s: s.add_line(points, **kwargs), fade)

    def spawn_shape_text(self, x: float, y: float, z: float = 0.0, *, fade: float = 0.0, **kwargs) -> "Shape":
        """Queue a text label to materialize; takes the arguments of :meth:`Scene.add_text`."""
        return self._spawn_shape(lambda s: s.add_text(x, y, z, **kwargs), fade)

    def spawn_shape_arrow(self, from_pos, to_pos, *, fade: float = 0.0, **kwargs) -> "Shape":
        """Queue an arrow to materialize; takes the arguments of :meth:`Scene.add_arrow`."""
        return self._spawn_shape(lambda s: s.add_arrow(from_pos, to_pos, **kwargs), fade)

    def despawn(self, entity, *, fade: float = 0.0) -> None:
        """Make an atom, trap or shape go away from the cursor on, whatever its
        origin. A spawned entity no longer exists past this point. One from
        ``add_*`` is hidden instead: it stays in the scene, and seeking before
        this point shows it again (use :meth:`Scene.remove_atom` etc. to delete
        it at all times). ``fade > 0`` ramps opacity/intensity out first."""
        k, i = _entity_ref(entity)
        fn = (_lib.atomdance_sequence_despawn_atom,
              _lib.atomdance_sequence_despawn_trap,
              _lib.atomdance_sequence_despawn_shape)[_entity_kind(entity)]
        fn(self._h, k, i, fade)

    def set_visibility(self, entity, visible: bool, *, fade: float = 0.0) -> None:
        """Set an atom/trap/shape's visibility during the sequence. ``fade > 0``
        ramps opacity/intensity — in when showing, out before hiding."""
        k, i = _entity_ref(entity)
        ek = _entity_kind(entity)
        if visible:
            fn = (_lib.atomdance_sequence_show_atom,
                  _lib.atomdance_sequence_show_trap,
                  _lib.atomdance_sequence_show_shape)[ek]
        else:
            fn = (_lib.atomdance_sequence_hide_atom,
                  _lib.atomdance_sequence_hide_trap,
                  _lib.atomdance_sequence_hide_shape)[ek]
        fn(self._h, k, i, fade)

    # Camera

    def move_camera(
        self,
        x: float,
        y: float,
        *,
        duration: float = 0.0,
        easing: Easing = Easing.CUBIC_IN_OUT,
    ) -> None:
        """Pan the camera center to ``(x, y)`` during the sequence.

        ``duration`` ≤ 0 means instant; ``easing`` is the acceleration profile
        (default ``CUBIC_IN_OUT``)."""
        _lib.atomdance_sequence_set_camera_center(self._h, x, y, duration, int(easing))

    def zoom_camera(
        self,
        zoom: float,
        *,
        duration: float = 0.0,
        easing: Easing = Easing.CUBIC_IN_OUT,
    ) -> None:
        """Zoom the camera to ``zoom`` (world-units visible per screen height)
        during the sequence. ``duration`` ≤ 0 means instant."""
        _lib.atomdance_sequence_set_camera_zoom(self._h, zoom, duration, int(easing))

    def rotate_camera(
        self,
        rotation: float,
        *,
        duration: float = 0.0,
        easing: Easing = Easing.CUBIC_IN_OUT,
    ) -> None:
        """Rotate the camera to ``rotation`` radians during the sequence.
        ``duration`` ≤ 0 means instant."""
        _lib.atomdance_sequence_set_camera_rotation(self._h, rotation, duration, int(easing))

    # AOD

    def fire_gate(self, gate: "Gate", groups, *, zone=None, duration: float = 0.0) -> None:
        """Fire ``gate`` on ``groups`` over ``duration`` (a timeline event).

        ``groups`` is a list of groups; every group is lit by one simultaneous
        gate instance — one member for a 1-qubit gate, a pair for a 2-qubit
        gate. Members are traps or atoms, and a group may mix both. Name atoms
        when no trap holds them, for example while an AOD carries one next to
        its partner: the outline follows the atoms. Pass ``zone`` to also
        illuminate an enclosing zone.
        """
        kinds, flat, lens, n = _gate_groups_arrays(groups)
        if zone is None:
            _lib.atomdance_sequence_gate_members(self._h, _object_id(gate, Gate), kinds, flat, lens, n, float(duration))
        else:
            zid = zone if isinstance(zone, numbers.Integral) else _object_id(zone, Zone)
            _lib.atomdance_sequence_gate_members_in_zone(
                self._h, _object_id(gate, Gate), kinds, flat, lens, n, zid, float(duration))

    def lose(self, atom, *, fade: float = 0.3) -> None:
        """Lose ``atom``: it drops off whatever carries it, fades out over
        ``fade`` and leaves a ghost (a dashed ring with a cross, in the theme's
        failure colour) where it was lost. Also emits a ``"loss"`` measurement
        event.

        The loss happens at the atom's own point in the sequence. A
        :meth:`pickup` does not advance that point (the sequence does not know
        which atom it grabs), so add a :meth:`wait_all` before losing an atom
        picked up that way.

        Example::

            seq.bind(atom, tweezer)
            seq.move(tweezer, 10.0, 0.0)
            seq.lose(atom)                 # dropped after the move ...
            seq.move(tweezer, 10.0, 0.0)   # ... the tweezer goes on alone
        """
        k, i = _entity_ref(atom, (Atom,))
        _lib.atomdance_sequence_lose(self._h, k, i, float(fade))

    def herald(self, atoms, *, success: bool = True, duration: float = 0.5) -> None:
        """Herald ``atoms``: once all of them are free, flash a ring on each for
        ``duration``, in the theme's success (green) or failure (red) colour.
        The atoms wait out the flash. Also emits one measurement event per
        atom, labelled ``"herald: success"`` or ``"herald: failure"``.

        Example::

            seq.herald([a, b], success=True)    # both made it
            seq.herald([c], success=False)      # c did not
        """
        refs = [_entity_ref(a, (Atom,)) for a in atoms]
        kinds = (ctypes.c_uint32 * len(refs))(*(k for k, _ in refs))
        ids = (ctypes.c_uint64 * len(refs))(*(i for _, i in refs))
        _lib.atomdance_sequence_herald(self._h, kinds, ids, len(refs), int(success), float(duration))

    def sweep_x(
        self,
        aod: "Aod",
        deltas: "_Seq",
        duration: float,
        *,
        curve: Curve = Curve.CONSTANT_JERK,
        coeffs: Optional["_Seq"] = None,
    ) -> None:
        """Sweep the AOD x-tones by per-tone relative ``deltas`` over ``duration``,
        shaped by ``curve`` (atoms held on the tones inherit it).

        A sweep is timed by its explicit ``duration``; ``curve`` is the
        trajectory *shape* only (a :class:`Curve`), with no constraint budget.
        ``coeffs`` supplies the polynomial coefficients for
        :attr:`Curve.STA_POLYNOMIAL`. ``deltas`` must have one entry per live
        x-tone, or the sequence fails to compile.

        >>> seq.sweep_x(aod, [0.5, -0.5], duration=1.0, curve=Curve.MIN_JERK)
        """
        da, n = _tone_array(deltas)
        arr, nc = _coeffs_array(coeffs)
        _lib.atomdance_sequence_aod_sweep_x(
            self._h, _object_id(aod, Aod), da, n, float(duration), int(curve), arr, nc
        )

    def sweep_y(
        self,
        aod: "Aod",
        deltas: "_Seq",
        duration: float,
        *,
        curve: Curve = Curve.CONSTANT_JERK,
        coeffs: Optional["_Seq"] = None,
    ) -> None:
        """Sweep the AOD y-tones by per-tone relative ``deltas`` over ``duration``,
        shaped by ``curve``. See :meth:`sweep_x`.

        ``deltas`` must have one entry per live y-tone, or the sequence fails
        to compile."""
        da, n = _tone_array(deltas)
        arr, nc = _coeffs_array(coeffs)
        _lib.atomdance_sequence_aod_sweep_y(
            self._h, _object_id(aod, Aod), da, n, float(duration), int(curve), arr, nc
        )

    def sweep(
        self,
        aod: "Aod",
        dx: "_Seq",
        dy: "_Seq",
        duration: float,
        *,
        curve: Curve = Curve.CONSTANT_JERK,
        coeffs: Optional["_Seq"] = None,
    ) -> None:
        """Sweep the x-tones by ``dx`` and the y-tones by ``dy`` together over
        ``duration``, shaped by ``curve``. See :meth:`sweep_x`.

        The two deflectors move at the same time, so a diagonal move is one
        straight line taking one ``duration`` (an x sweep followed by a y sweep
        traces an L and takes two). Pass an empty list to keep an axis still.
        Each non-empty list must have one entry per live tone on its axis.

        >>> seq.sweep(aod, [3.0], [3.0], duration=1.0)  # one diagonal move
        """
        xa, nx = _tone_array(dx)
        ya, ny = _tone_array(dy)
        arr, nc = _coeffs_array(coeffs)
        _lib.atomdance_sequence_aod_sweep(
            self._h, _object_id(aod, Aod), xa, nx, ya, ny, float(duration), int(curve), arr, nc
        )

    def bind_tone(self, atom, aod: "Aod", xi: int, yi: int) -> None:
        """Bind ``atom`` to the AOD tone crossing ``(xi, yi)`` (explicit, no scan).

        The atom keeps its current offset and rides that tone's sweeps (via
        :meth:`sweep_x` / :meth:`sweep_y` / :meth:`sweep`) until :meth:`unbind`
        or :meth:`aod_release`. Tone indices are 0-based. ``atom`` may be
        scene-owned or sequence-spawned. The AOD analogue of :meth:`bind`."""
        ak, aid = _entity_ref(atom, (Atom,))
        _lib.atomdance_sequence_bind_tone(self._h, ak, aid, _object_id(aod, Aod), int(xi), int(yi))

    def aod_pickup(self, aod: "Aod", tol: float = 0.5) -> None:
        """Smart pickup on an AOD: at playback it grabs one atom per occupied
        tone sitting within ``tol`` of that tone.

        Resolved against live positions. Use :meth:`bind_tone` to bind a specific
        atom to a specific tone instead. The AOD analogue of :meth:`pickup`."""
        _lib.atomdance_sequence_aod_pickup(self._h, _object_id(aod, Aod), float(tol))

    def aod_release(self, aod: "Aod") -> None:
        """Release every atom this AOD is holding, whether grabbed by
        :meth:`aod_pickup` or bound with :meth:`bind_tone`. AOD analogue of
        :meth:`release`."""
        _lib.atomdance_sequence_aod_release(self._h, _object_id(aod, Aod))

    # Motion profiles

    def set_default_profile(self, profile: Profile) -> None:
        """Set the default motion profile used by every subsequent
        ``move``/``move_path`` whose ``profile`` is left ``None``.

        ``profile`` is a :class:`Profile` object. A pinned ``duration`` is
        unusual for a default (moves differ in distance), but allowed.

        >>> seq.set_default_profile(ConstantJerk(acceleration=4.0))
        >>> seq.move(tw, (5, 0))   # uses the default
        """
        _lib.atomdance_sequence_set_default_profile(
            self._h, *_profile_args(profile, allow_default=False)
        )


# Make every Sequence mutator chainable: `seq.move(...).pickup(...).barrier()`,
# mirroring Timeline/Aod/Gate (which already return self). A mutator is any
# public method annotated `-> None`, so new ones chain without a list to update;
# queries and spawns (duration, spawn_*) keep their return values.
def _chainable(method):
    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        method(self, *args, **kwargs)
        return self
    return wrapper


for _name, _fn in list(vars(Sequence).items()):
    # Annotations are strings here (`from __future__ import annotations`).
    if (not _name.startswith("_") and inspect.isfunction(_fn)
            and _fn.__annotations__.get("return") == "None"):
        setattr(Sequence, _name, _chainable(_fn))
del _name, _fn


class Timeline:
    """A hand-built schedule — the second authoring entry point alongside
    :class:`Sequence`.

    A :class:`Sequence` is a *list of instructions* compiled into a schedule;
    a ``Timeline`` *is* the schedule, built directly. You place each segment on
    an entity's channel at an absolute ``start`` for an explicit ``duration``
    and have full control over timing and overlap. Channels are independent
    (an atom can move and change colour at once) but single-valued within
    themselves: inserting a segment that overlaps another **on the same
    channel** raises :class:`ValueError`. A gap between segments is a wait.

    Moves are *physical* — pinned to their stated duration and shaped by a
    motion profile (constant-jerk by default), never a visual easing. Easing
    applies only to colour / opacity / intensity / camera channels.

    Build against entities the scene already owns, then append it::

        tl = Timeline()
        tl.move(atom, (10, 0), start=0.0, duration=2.0)          # relative move
        tl.animate_color(atom, RED, GREEN, start=0.0, duration=1.0)
        tl.zoom_camera(20.0, 12.0, start=0.5, duration=1.5)
        scene.append(tl)

    Like a :class:`Sequence`, :meth:`Scene.append` adds the timeline to the
    end of the session's schedule, so later ``append`` calls chain.
    """

    def __init__(self) -> None:
        self._h = _lib.atomdance_timeline_new()

    def __del__(self) -> None:
        if getattr(self, "_h", None):
            _lib.atomdance_timeline_destroy(self._h)
            self._h = None

    def __repr__(self) -> str:
        return f"Timeline(duration={self.total_duration:.3f}s)"

    @staticmethod
    def _track(entity) -> "tuple[int, int, int]":
        """(track_kind, ref_kind, id) for an entity handle."""
        ref_kind, ident = _entity_ref(entity)
        return _entity_kind(entity), ref_kind, ident

    @staticmethod
    def _check_inserted(ok: bool, channel: str) -> None:
        if not ok:
            _check()  # a null handle, not an overlap
            raise ValueError(
                f"Timeline.{channel}: segment overlaps an existing one on the "
                f"same channel (channels are single-valued in time)"
            )

    def move(self, entity, delta, *, start: float, duration: float,
             profile: "Curve" = Curve.CONSTANT_JERK,
             coeffs: "Optional[_Seq]" = None) -> "Timeline":
        """Insert a physical move of an atom or trap on its Motion channel.

        The move is *relative*: ``delta`` (a ``(dx, dy, dz)`` tuple) is added to
        the entity's position when the segment plays, so moves compose without
        tracking absolute targets. A timeline move pins its own ``duration``, so
        ``profile`` is a shape-only :class:`Curve` (not a budgeted
        :class:`Profile`). For :attr:`Curve.STA_POLYNOMIAL` pass ``coeffs``.

        >>> tl.move(atom, (10, 0), start=0.0, duration=2.0, profile=Curve.MIN_JERK)
        """
        tk, rk, ident = Timeline._track(entity)
        dx, dy, dz = _pos(delta)
        arr, n = _coeffs_array(coeffs)
        ok = _lib.atomdance_timeline_move(
            self._h, tk, rk, ident, float(start), float(duration),
            dx, dy, dz, int(profile), arr, n,
        )
        Timeline._check_inserted(ok, "move")
        return self

    def animate_color(self, atom, frm, to, *, start: float, duration: float,
              easing: "Easing" = Easing.CUBIC_IN_OUT) -> "Timeline":
        """Insert an atom colour transition on the Color channel."""
        _, rk, ident = Timeline._track(atom)
        fr, fg, fb, fa = _resolve_color(frm)
        tr, tg, tb, ta = _resolve_color(to)
        ok = _lib.atomdance_timeline_color(
            self._h, rk, ident, float(start), float(duration),
            fr, fg, fb, fa, tr, tg, tb, ta, int(easing),
        )
        Timeline._check_inserted(ok, "color")
        return self

    def animate_opacity(self, entity, frm: float, to: float, *, start: float,
                duration: float, easing: "Easing" = Easing.CUBIC_IN_OUT) -> "Timeline":
        """Insert an opacity transition for an atom or shape."""
        tk, rk, ident = Timeline._track(entity)
        ok = _lib.atomdance_timeline_opacity(
            self._h, tk, rk, ident, float(start), float(duration),
            float(frm), float(to), int(easing),
        )
        Timeline._check_inserted(ok, "opacity")
        return self

    def animate_intensity(self, trap, frm: float, to: float, *, start: float,
                  duration: float, easing: "Easing" = Easing.CUBIC_IN_OUT) -> "Timeline":
        """Insert a trap intensity transition on the Intensity channel."""
        _, rk, ident = Timeline._track(trap)
        ok = _lib.atomdance_timeline_intensity(
            self._h, rk, ident, float(start), float(duration),
            float(frm), float(to), int(easing),
        )
        Timeline._check_inserted(ok, "intensity")
        return self

    def set_visibility(self, entity, visible: bool, *, at: float) -> "Timeline":
        """Flip an entity's visibility instantaneously at time ``at``."""
        tk, rk, ident = Timeline._track(entity)
        ok = _lib.atomdance_timeline_visibility(
            self._h, tk, rk, ident, float(at), int(bool(visible)),
        )
        Timeline._check_inserted(ok, "set_visibility")
        return self

    # Lifecycle: a spawned entity does not exist before its ``time`` (and, once
    # despawned, vanishes after) — so the live entity count tracks only what is
    # on screen. The returned handle is sequence-owned: reference it in later
    # segments (move/color/…) and in :meth:`despawn`.

    def spawn_atom(self, x_or_pos, y=None, z=0.0, *, color=None, radius: float = -1.0,
                   role: Optional["Role"] = None, time: float = 0.0, fade: float = 0.0,
                   **style) -> Atom:
        """Spawn an atom onto the timeline at ``time``. ``color`` ``None``
        inherits the theme; ``style`` takes the keywords of
        :meth:`Scene.set_atom_style` (``glow``, ``label``, …) and ``role`` a
        :class:`Role`; ``fade > 0`` ramps opacity in. Returns the spawned
        :class:`Atom`."""
        pos = _pos(x_or_pos, y, z)
        sid = _spawn_from(
            lambda h, i, r: _lib.atomdance_timeline_spawn_atom_from(self._h, h, i, r, float(time), float(fade)),
            _atom_template(pos, color, radius, style), role)
        return Atom(None, sid, kind=_REF_KIND_SEQ)

    def spawn_trap(self, x_or_pos, y=None, z=0.0, *, kind: "TrapKind" = None, color=None,
                   radius: float = -1.0, time: float = 0.0, fade: float = 0.0, **style) -> Trap:
        """Trap analogue of :meth:`spawn_atom`. ``kind=TrapKind.DYNAMIC`` for a
        tweezer; ``style`` takes the keywords of :meth:`Scene.set_trap_style`;
        ``fade > 0`` ramps intensity in."""
        pos = _pos(x_or_pos, y, z)
        sid = _spawn_from(
            lambda h, i, _r: _lib.atomdance_timeline_spawn_trap_from(self._h, h, i, float(time), float(fade)),
            _trap_template(pos, kind, color, radius, style))
        return Trap(None, sid, kind=_REF_KIND_SEQ)

    def _spawn_shape(self, build, time, fade) -> Shape:
        sid = _spawn_from(
            lambda h, i, _r: _lib.atomdance_timeline_spawn_shape_from(self._h, h, i, float(time), float(fade)),
            build)
        return Shape(None, sid, kind=_REF_KIND_SEQ)

    def spawn_shape_rect(self, min_xy, max_xy, *, fill=(0.0, 0.0, 0.0, 0.0),
                         stroke=(1.0, 1.0, 1.0, 1.0), stroke_width: float = 0.03,
                         time: float = 0.0, fade: float = 0.0, **kwargs) -> Shape:
        """Spawn a rectangle at ``time``. Other keywords are those of
        :meth:`Scene.add_rect`. See :meth:`spawn_atom`."""
        return self._spawn_shape(_rect_template(min_xy, max_xy, fill, stroke, stroke_width, kwargs), time, fade)

    def spawn_shape_circle(self, center, radius: float, *, fill=(0.0, 0.0, 0.0, 0.0),
                           stroke=(1.0, 1.0, 1.0, 1.0), stroke_width: float = 0.03,
                           time: float = 0.0, fade: float = 0.0, **kwargs) -> Shape:
        """Spawn a circle at ``time``. Other keywords are those of
        :meth:`Scene.add_circle`. See :meth:`spawn_atom`."""
        return self._spawn_shape(_circle_template(center, radius, fill, stroke, stroke_width, kwargs), time, fade)

    def spawn_shape_polygon(self, vertices, *, time: float = 0.0, fade: float = 0.0, **kwargs) -> Shape:
        """Spawn a polygon at ``time``; takes the arguments of :meth:`Scene.add_polygon`."""
        return self._spawn_shape(lambda s: s.add_polygon(vertices, **kwargs), time, fade)

    def spawn_shape_line(self, points, *, time: float = 0.0, fade: float = 0.0, **kwargs) -> Shape:
        """Spawn a polyline at ``time``; takes the arguments of :meth:`Scene.add_line`."""
        return self._spawn_shape(lambda s: s.add_line(points, **kwargs), time, fade)

    def spawn_shape_text(self, x: float, y: float, z: float = 0.0, *, time: float = 0.0,
                         fade: float = 0.0, **kwargs) -> Shape:
        """Spawn a text label at ``time``; takes the arguments of :meth:`Scene.add_text`."""
        return self._spawn_shape(lambda s: s.add_text(x, y, z, **kwargs), time, fade)

    def spawn_shape_arrow(self, from_pos, to_pos, *, time: float = 0.0, fade: float = 0.0,
                          **kwargs) -> Shape:
        """Spawn an arrow at ``time``; takes the arguments of :meth:`Scene.add_arrow`."""
        return self._spawn_shape(lambda s: s.add_arrow(from_pos, to_pos, **kwargs), time, fade)

    def despawn(self, entity, *, at: float, fade: float = 0.0) -> "Timeline":
        """Make an atom, trap or shape go away at time ``at``, whatever its
        origin. A spawned entity no longer exists past ``at``. One from
        ``add_*`` is hidden instead: it stays in the scene, and seeking before
        ``at`` shows it again. ``fade > 0`` ramps out first."""
        k, i = _entity_ref(entity)
        fn = (_lib.atomdance_timeline_despawn_atom_ref,
              _lib.atomdance_timeline_despawn_trap_ref,
              _lib.atomdance_timeline_despawn_shape_ref)[_entity_kind(entity)]
        fn(self._h, k, i, float(at), float(fade))
        return self

    def move_camera(self, frm, to, *, start: float, duration: float,
                      easing: "Easing" = Easing.CUBIC_IN_OUT) -> "Timeline":
        """Pan the orthographic camera centre from ``frm`` to ``to``."""
        fx, fy = _pos(frm)[:2]
        tx, ty = _pos(to)[:2]
        ok = _lib.atomdance_timeline_camera_center(
            self._h, float(start), float(duration), fx, fy, tx, ty, int(easing),
        )
        Timeline._check_inserted(ok, "move_camera")
        return self

    def zoom_camera(self, frm: float, to: float, *, start: float, duration: float,
                    easing: "Easing" = Easing.CUBIC_IN_OUT) -> "Timeline":
        """Transition camera zoom (world units per screen height)."""
        ok = _lib.atomdance_timeline_camera_zoom(
            self._h, float(start), float(duration), float(frm), float(to), int(easing),
        )
        Timeline._check_inserted(ok, "zoom_camera")
        return self

    def rotate_camera(self, frm: float, to: float, *, start: float, duration: float,
                        easing: "Easing" = Easing.CUBIC_IN_OUT) -> "Timeline":
        """Transition camera rotation (radians)."""
        ok = _lib.atomdance_timeline_camera_rotation(
            self._h, float(start), float(duration), float(frm), float(to), int(easing),
        )
        Timeline._check_inserted(ok, "rotate_camera")
        return self

    def mark(self, label: str, *, at: float,
              category: "EventCategory" = EventCategory.MARKER) -> "Timeline":
        """Push a semantic marker onto the global events lane at time ``at``."""
        _lib.atomdance_timeline_event(
            self._h, float(at), label.encode("utf-8"), int(category),
        )
        return self

    @property
    def total_duration(self) -> float:
        """Latest end across every track and event."""
        return float(_lib.atomdance_timeline_total_duration(self._h))

    def track_duration(self, entity) -> float:
        """Latest end of one entity's track."""
        tk, rk, ident = Timeline._track(entity)
        return float(_lib.atomdance_timeline_track_duration(self._h, tk, rk, ident))

    def ops_count(self, entity, frm: float, to: float) -> int:
        """How many of an entity's segments overlap the window ``[frm, to)``."""
        tk, rk, ident = Timeline._track(entity)
        return int(_lib.atomdance_timeline_ops_count(self._h, tk, rk, ident, float(frm), float(to)))


def _any_ref_arrays(entities):
    """Pack entity handles into the (kinds, ref_kinds, ids, count) arrays the
    barrier FFI takes."""
    ent = list(entities)
    kinds = (ctypes.c_uint32 * len(ent))(*(_entity_kind(e) for e in ent))
    refs = [_entity_ref(e) for e in ent]
    ref_kinds = (ctypes.c_uint32 * len(ent))(*(r[0] for r in refs))
    ids = (ctypes.c_uint64 * len(ent))(*(r[1] for r in refs))
    return kinds, ref_kinds, ids, len(ent)


def _tone_array(tones: "_Seq"):
    """Pack a tone/delta iterable into a ctypes float array and its length."""
    vals = [float(t) for t in tones]
    return (ctypes.c_float * len(vals))(*vals), len(vals)


def _gate_groups_arrays(groups):
    """Pack gate groups into (u32 kinds, flat u64 ids, u32 per-group lens, count).

    Each group is an iterable of traps or atoms; a raw int is a trap id.
    """
    kinds, flat, lens = [], [], []
    for g in groups:
        members = list(g)
        lens.append(len(members))
        for m in members:
            if not isinstance(m, (Atom, Trap, numbers.Integral)):
                raise TypeError(f"a gate group takes traps and atoms, not {type(m).__name__}")
            kinds.append(0 if isinstance(m, Atom) else 1)
            flat.append(_live_id(m))
    return (
        (ctypes.c_uint32 * len(kinds))(*kinds),
        (ctypes.c_uint64 * len(flat))(*flat),
        (ctypes.c_uint32 * len(lens))(*lens),
        len(lens),
    )


def _member_kind(obj) -> int:
    """Group-member kind tag: 0 = atom, 2 = group, 1 = trap (the default)."""
    if isinstance(obj, Atom):
        return 0
    if isinstance(obj, Group):
        return 2
    return 1


def _members_arrays(members):
    """Pack group members into parallel (u32 kind, u64 id) arrays + count.

    Each member is an :class:`Atom`, :class:`Trap`, or :class:`Group` handle.
    """
    members = list(members)
    kinds = (ctypes.c_uint32 * len(members))(*[_member_kind(m) for m in members])
    ids = (ctypes.c_uint64 * len(members))(*[_live_id(m) for m in members])
    return kinds, ids, len(members)


class Aod(_ObjectHandle):
    """Handle to a first-class AOD in a scene.

    An AOD carries ``x_tones`` and ``y_tones`` — offsets from its ``anchor``
    that run along world x and y. The renderer draws a dynamic tweezer at every
    (x, y) tone crossing. ``enabled`` is the base on/off state; the timeline
    evolves it via turn-on (set tones, instant), :meth:`Sequence.sweep_x` /
    :meth:`Sequence.sweep_y` / :meth:`Sequence.sweep` (per-tone relative deltas
    over a duration), and turn-off.

    Create with :meth:`Scene.add_aod`. Mutating methods return ``self`` so they
    chain.

    Examples
    --------
    >>> scene = Scene()
    >>> aod = scene.add_aod([-1.0, 1.0], [0.0])      # 2×1 spots at y=0
    >>> seq = Sequence()
    >>> seq.sweep_x(aod, [0.5, -0.5], duration=1.0)
    >>> scene.play(seq)
    """

    def remove(self) -> "Aod":
        """Remove this AOD from the scene."""
        _lib.atomdance_scene_remove_aod(self._scene._h, self._id)
        _check()
        return self

    def set_enabled(self, enabled: bool) -> "Aod":
        """Set the base on/off flag (a design-mode edit, not timed)."""
        _lib.atomdance_scene_aod_set_enabled(self._scene._h, self._id, bool(enabled))
        _check()
        return self

    def set_tones(self, x_tones: "_Seq", y_tones: "_Seq") -> "Aod":
        """Set the base tone offsets (a design-mode edit, not timed)."""
        xa, nx = _tone_array(x_tones)
        ya, ny = _tone_array(y_tones)
        _lib.atomdance_scene_aod_set_tones(self._scene._h, self._id, xa, nx, ya, ny)
        _check()
        return self

    def turn_on_at(self, x_tones: "_Seq", y_tones: "_Seq", *, duration: float = 0.0) -> "Aod":
        """Turn this AOD on at the cursor with new tones. ``duration > 0`` fades in.

        Turning on an already-on AOD just resets its tones (not an error)."""
        xa, nx = _tone_array(x_tones)
        ya, ny = _tone_array(y_tones)
        _lib.atomdance_scene_aod_turn_on_at(self._scene._h, self._id, xa, nx, ya, ny, float(duration))
        return self

    def turn_off_at(self, *, duration: float = 0.0) -> "Aod":
        """Turn this AOD off at the cursor. ``duration > 0`` fades out."""
        _lib.atomdance_scene_aod_turn_off_at(self._scene._h, self._id, float(duration))
        return self

    def set_visibility(self, visible: bool) -> "Aod":
        """Set the base visibility flag (a design-mode edit, not timed)."""
        _lib.atomdance_scene_aod_set_visible(self._scene._h, self._id, bool(visible))
        _check()
        return self

    def set_tone_lines(self, on: bool = True) -> "Aod":
        """Draw faint lines across the view along each tone (a design-mode edit).

        The lines follow the tones through sweeps, which shows the rows and
        columns the AOD addresses."""
        _lib.atomdance_scene_aod_set_tone_lines(self._scene._h, self._id, bool(on))
        _check()
        return self

    def set_color(self, color: ColorLike) -> "Aod":
        """Set the base spot colour (a design-mode edit, not timed).

        ``color`` is a hex string, (r, g, b[, a]) tuple, or :class:`Color`."""
        r, g, b, a = _resolve_color(color)
        _lib.atomdance_scene_aod_set_color(self._scene._h, self._id, r, g, b, a)
        _check()
        return self

    def set_style(
        self,
        *,
        color: Optional[ColorLike] = None,
        radius: Optional[float] = None,
        glow: Optional[float] = None,
        glow_radius: Optional[float] = None,
        glow_core: Optional[float] = None,
        stroke_width: Optional[float] = None,
        opacity: Optional[float] = None,
        shape: Optional[MarkerShape] = None,
    ) -> "Aod":
        """Override the spot style (a design-mode edit, not timed).

        Spots are drawn as tweezers, so this takes the same fields as
        :meth:`Scene.set_trap_style`. Only the fields you pass change; the rest
        stay theme-driven (resolved from the theme's ``tweezer_*`` entries).

        >>> scene = Scene()
        >>> aod = scene.add_aod([-1.0, 1.0], [0.0])
        >>> aod.set_style(radius=0.5, glow=1.0)      # bigger, glowing spots
        Aod(...)
        """
        with _style_builder(
            "trap", color=color, radius=radius, glow=glow, glow_radius=glow_radius,
            glow_core=glow_core, stroke_width=stroke_width, opacity=opacity, shape=shape,
        ) as b:
            ok = _lib.atomdance_scene_apply_aod_style(self._scene._h, self._id, b)
        if not ok:
            _check()
        return self

    def animate_color(self, color, duration: float = 0.0) -> "Aod":
        """Transition the spot colour on the timeline Color channel.

        ``duration`` 0 sets the colour instantly at the cursor; a positive
        value tweens to it. ``color`` accepts a hex string, (r, g, b[, a])
        tuple, or :class:`Color`."""
        r, g, b, a = _resolve_color(color)
        _lib.atomdance_scene_animate_aod_color(
            self._scene._h, self._id, r, g, b, a, float(duration))
        return self

    def visible_at(self, visible: bool) -> "Aod":
        """Instantly flip this AOD's visibility at the cursor (timeline)."""
        _lib.atomdance_scene_aod_visible_at(self._scene._h, self._id, bool(visible))
        return self


class Role:
    """A named atom style, such as ``"data"`` or ``"ancilla"``.

    Atoms given a role (:meth:`Atom.set_role`) take every style field the role
    sets, unless the atom overrides that field itself; fields neither sets come
    from the theme. Restyling the role restyles all its atoms at once. Create
    with :meth:`Scene.add_role`.

    Example::

        ancilla = scene.add_role("ancilla", color="#ff9933", radius=0.2)
        for a in ancillas:
            a.set_role(ancilla)
        ancilla.set_style(color="#33ccff")   # every ancilla turns blue
    """

    __slots__ = ("_scene", "_id", "name")

    def __init__(self, scene: "Scene", raw_id: int, name: str):
        self._scene = scene
        self._id = raw_id
        self.name = name

    def __repr__(self) -> str:
        return f"Role({self.name!r})"

    def set_style(self, **style) -> "Role":
        """Replace the role's style. Takes the style keywords of
        :meth:`Scene.set_atom_style` (``color``, ``radius``, ``shape``,
        ``opacity``, ``glow``, ``glow_radius``, ``glow_core``, ``emission``,
        ``border_color`` + ``border_width``); fields not given fall back to the
        theme."""
        with _style_builder("atom", **style) as b:
            ok = _lib.atomdance_scene_set_role_style(self._scene._h, self._id, b)
        if not ok:
            _check()
        return self

    def remove(self) -> None:
        """Remove the role. Its atoms keep their own overrides and fall back to
        the theme for the rest."""
        _lib.atomdance_scene_remove_role(self._scene._h, self._id)
        _check()


class Gate(_ObjectHandle):
    """Handle to a gate *type* in a scene (e.g. ``"CZ"``, the machine's gate set).

    A gate is static config — a name and a dashed-overlay colour. You *fire* it
    on groups of traps or atoms, either as a timeline event
    (:meth:`Sequence.fire_gate`) or instantly at the cursor
    (:meth:`Scene.fire_gate`). Each group is lit by one simultaneous gate
    instance — one member for a 1-qubit gate, a pair for a 2-qubit gate.

    Create with :meth:`Scene.add_gate`. Mutating methods return ``self``.

    Examples
    --------
    >>> scene = Scene()
    >>> a = scene.add_trap((0.0, 0.0)); b = scene.add_trap((1.0, 0.0))
    >>> cz = scene.add_gate("CZ", color="#88ddff")
    >>> seq = Sequence()
    >>> seq.fire_gate(cz, [[a, b]], duration=1.0)   # fire CZ on the pair
    >>> scene.play(seq)
    """

    def remove(self) -> "Gate":
        """Remove this gate type from the scene."""
        _lib.atomdance_scene_remove_gate(self._scene._h, self._id)
        _check()
        return self

    def set_name(self, name: str) -> "Gate":
        """Rename the gate type."""
        _lib.atomdance_scene_gate_set_name(self._scene._h, self._id, name.encode("utf-8"))
        _check()
        return self

    def set_color(self, color=Color.WHITE) -> "Gate":
        """Set the gate's overlay colour."""
        r, g, b, a = _resolve_color(color)
        _lib.atomdance_scene_gate_set_color(self._scene._h, self._id, r, g, b, a)
        _check()
        return self

    def set_animation(
        self, kind: Optional[GateAnimation] = None, amplitude: Optional[float] = None
    ) -> "Gate":
        """Override how this gate's outline moves while it fires.

        Args:
            kind: A :class:`GateAnimation`, or ``None`` to follow the scene
                (see :meth:`Scene.set_gate_animation`).
            amplitude: Strength as a fraction of the outline's size, or
                ``None`` to follow the scene.

        Example::

            cz.set_animation(GateAnimation.PULSE, 0.3)   # CZ breathes
            h.set_animation(GateAnimation.NONE)          # H stays still
        """
        k = 0xFFFFFFFF if kind is None else int(kind)
        amp = -1.0 if amplitude is None else float(amplitude)
        _lib.atomdance_scene_gate_set_animation(self._scene._h, self._id, k, amp)
        _check()
        return self


class Group(_ObjectHandle):
    """Handle to a group — an ensemble of entities that move together.

    A group's members are :class:`Atom`, :class:`Trap` (tweezer), or other
    :class:`Group` handles. :meth:`move_in` moves the whole group by one
    displacement; every member rides it (a tweezer carries the atoms it holds,
    a nested group rides its parent). Tweezer commands forward to the group's
    tweezers: :meth:`turn_on`, :meth:`turn_off`, :meth:`pickup`.

    Create with :meth:`Scene.create_group`. Mutating methods return ``self``.

    Examples
    --------
    >>> scene = Scene()
    >>> a = scene.add_atom((0.0, 0.0)); b = scene.add_atom((2.0, 0.0))
    >>> g = scene.create_group([a, b])
    >>> g.move_in((0.0, 5.0), duration=1.0)   # both atoms shift up together
    >>> scene.seek(1.0)
    """

    def add(self, member) -> "Group":
        """Add a member (atom, tweezer, or group). Ignored if it duplicates an
        existing member; raises `AtomDanceError` if it would form a cycle."""
        _lib.atomdance_scene_add_to_group(
            self._scene._h, self._id, _member_kind(member), _live_id(member))
        _check()
        return self

    def remove_member(self, member) -> "Group":
        """Remove a member. Removing the anchor re-anchors to the next member;
        removing the last member removes the group. Ignored if ``member`` is
        not in the group."""
        _lib.atomdance_scene_remove_from_group(
            self._scene._h, self._id, _member_kind(member), _live_id(member))
        _check()
        return self

    def set_anchor(self, member) -> "Group":
        """Anchor the group to ``member`` (an editor draws an × there). The
        member must already belong to the group; otherwise this raises
        `AtomDanceError`."""
        _lib.atomdance_scene_set_group_anchor(
            self._scene._h, self._id, _member_kind(member), _live_id(member))
        _check()
        return self

    def move_in(self, x_or_delta, y=None, z=0.0, *, duration: float) -> "Group":
        """Move the whole group by a relative displacement over ``duration``,
        from the cursor. Accepts ``(dx, dy[, dz])`` or separate coordinates."""
        dx, dy, dz = _pos(x_or_delta, y, z)
        _lib.atomdance_scene_move_group_in(self._scene._h, self._id, dx, dy, dz, float(duration))
        _check()
        return self

    def turn_on(self, *, duration: float = 0.0) -> "Group":
        """Turn on every tweezer in the group (each in place), optional fade."""
        _lib.atomdance_scene_group_turn_on_at(self._scene._h, self._id, float(duration))
        _check()
        return self

    def turn_off(self, *, duration: float = 0.0) -> "Group":
        """Turn off every tweezer in the group, optional fade."""
        _lib.atomdance_scene_group_turn_off_at(self._scene._h, self._id, float(duration))
        _check()
        return self

    def pickup(self, tol: float = 0.1) -> "Group":
        """Smart-pickup on every tweezer: each grabs the atom within ``tol``."""
        _lib.atomdance_scene_group_pickup_at(self._scene._h, self._id, float(tol))
        _check()
        return self

    @property
    def anchor_position(self):
        """The anchor's current ``(x, y, z)`` position, or ``None`` if the group
        is gone. Tracks the group's moves at the cursor."""
        out = (ctypes.c_float * 3)()
        if not _lib.atomdance_scene_group_anchor_position(self._scene._h, self._id, out):
            return None
        return (out[0], out[1], out[2])

    def remove(self) -> "Group":
        """Remove this group (members are unaffected)."""
        _lib.atomdance_scene_remove_group(self._scene._h, self._id)
        _check()
        return self


# Document
#
# Indices match the Rust FFI metadata field encoding.
_DOCUMENT_META_FIELDS = {
    "title": 0,
    "author": 1,
    "length_unit": 2,
    "created_at": 3,
    "app_version": 4,
}


def _document_format_version() -> int:
    """Highest document format version this build understands."""
    return int(_lib.atomdance_document_format_version())


class Document:
    """A saved AtomDance scene: base frame + timeline + metadata.

    A document is the serialisable projection of a :class:`Scene` — the
    authored base :class:`Frame` and the timeline that animates it, plus a
    block of metadata (title, author, length unit, format version, …).  Saves
    to a single file: ``.adm`` (binary, compact) or ``.adm.json``
    (human-readable).  Build one with :meth:`Scene.to_document` (or
    :meth:`Document.from_scene`); load one back with :meth:`Scene.load`.

    Examples
    --------
    >>> scene = Scene()
    >>> # ... populate scene, then script it ...
    >>> seq = Sequence(max_velocity=5.0)
    >>> # ... build sequence ...
    >>> scene.play(seq)  # sequence -> timeline
    >>> scene.save("demo.adm")
    >>>
    >>> # Later, replay it:
    >>> scene2 = Scene.load("demo.adm")
    """

    FORMAT_VERSION = _document_format_version()

    def __init__(self, handle):
        # Documents are produced by Scene.to_document / Document.from_* — there
        # is no meaningful empty document to construct directly.
        if not handle:
            _check()
            raise RuntimeError("Document: null handle")
        self._h = handle

    def __del__(self):
        if getattr(self, "_h", None):
            _lib.atomdance_document_destroy(self._h)
            self._h = None

    def __repr__(self) -> str:
        return f"Document(title={self.title!r}, format_version={self.format_version})"

    @staticmethod
    def from_scene(scene: "Scene") -> "Document":
        """Capture ``scene``'s serialisable state (base frame + timeline)."""
        return scene.to_document()

    def clone(self) -> "Document":
        """Return an independent copy of this document."""
        return Document(_lib.atomdance_document_clone(self._h))

    @property
    def format_version(self) -> int:
        """On-disk format version stored in this document's metadata."""
        return int(_lib.atomdance_document_get_format_version(self._h))

    # Frame and scene

    def frame(self) -> "Frame":
        """Cloned copy of the document's base frame."""
        return Frame(_lib.atomdance_document_get_frame(self._h))

    def load_into(self, scene: "Scene") -> None:
        """Load this document into ``scene`` in place, paused at t=0."""
        ok = _lib.atomdance_document_load_into_scene(self._h, scene._h)
        if not ok:
            _check()
            raise RuntimeError("Document.load_into failed")

    def to_scene(self) -> "Scene":
        """Build a fresh scene from this document, paused at t=0."""
        scene = Scene()
        self.load_into(scene)
        return scene

    # Metadata

    def _get_meta(self, field: str) -> Optional[str]:
        idx = _DOCUMENT_META_FIELDS[field]
        raw = _lib.atomdance_document_get_metadata(self._h, idx)
        return _take_str(raw) if raw else None

    def _set_meta(self, field: str, value: Optional[str]) -> None:
        idx = _DOCUMENT_META_FIELDS[field]
        v = None if value is None else value.encode("utf-8")
        ok = _lib.atomdance_document_set_metadata(self._h, idx, v)
        if not ok:
            _check()
            raise RuntimeError(f"Document.set {field} failed")

    @property
    def title(self) -> Optional[str]: return self._get_meta("title")
    @title.setter
    def title(self, v: Optional[str]) -> None: self._set_meta("title", v)

    @property
    def author(self) -> Optional[str]: return self._get_meta("author")
    @author.setter
    def author(self, v: Optional[str]) -> None: self._set_meta("author", v)

    @property
    def length_unit(self) -> Optional[str]: return self._get_meta("length_unit")
    @length_unit.setter
    def length_unit(self, v: Optional[str]) -> None: self._set_meta("length_unit", v)

    @property
    def created_at(self) -> Optional[str]: return self._get_meta("created_at")
    @created_at.setter
    def created_at(self, v: Optional[str]) -> None: self._set_meta("created_at", v)

    @property
    def app_version(self) -> Optional[str]: return self._get_meta("app_version")
    @app_version.setter
    def app_version(self, v: Optional[str]) -> None: self._set_meta("app_version", v)

    # Serialisation

    def to_json(self, *, pretty: bool = True) -> str:
        """Serialise to a JSON string (defaults to pretty-printed)."""
        return _take_str(_lib.atomdance_document_to_json(self._h, 1 if pretty else 0),
                         "Document.to_json failed")

    @staticmethod
    def from_json(s: str) -> "Document":
        """Rebuild a document from JSON.  Raises ``ValueError`` on parse error
        or if the file's format version exceeds this build's."""
        return Document(_from_json(_lib.atomdance_document_from_json, s, "Document"))

    def to_postcard(self) -> bytes:
        """Serialise to compact binary (the on-disk ``.adm`` format, postcard wire format)."""
        return _to_postcard(_lib.atomdance_document_to_postcard, self._h, "Document")

    @staticmethod
    def from_postcard(data: bytes) -> "Document":
        """Rebuild a document from a binary buffer."""
        return Document(_from_postcard(_lib.atomdance_document_from_postcard, data, "Document"))

    # File helpers

    def save(self, path: str) -> None:
        """Write to ``path``.  Format is chosen by extension: ``.adm.json``
        or ``.json`` → JSON, anything else (typically ``.adm``) → postcard."""
        p = str(path)
        if p.endswith(".adm.json") or p.endswith(".json"):
            with open(p, "w", encoding="utf-8") as f:
                f.write(self.to_json(pretty=True))
        else:
            with open(p, "wb") as f:
                f.write(self.to_postcard())

    @staticmethod
    def load(path: str) -> "Document":
        """Read a document from ``path``.  Format is detected from extension."""
        p = str(path)
        if p.endswith(".adm.json") or p.endswith(".json"):
            with open(p, "r", encoding="utf-8") as f:
                return Document.from_json(f.read())
        with open(p, "rb") as f:
            return Document.from_postcard(f.read())



# ---- Theme-driven defaults for Axes -----------------------------------------
#
# The Rust-side Theme doesn't (yet) expose axis-specific colours, so Axes
# picks a sensible palette from this tiny lookup, keyed on the theme name
# last applied with Scene.apply_theme.  If a user applies a different theme
# *after* creating the Axes, the axes keep their original colours — call
# apply_theme before add_axes to keep them in sync.

def _axes_defaults(scene) -> dict:
    """Axis colours and width for the scene's live theme."""
    t = scene.theme
    bg = t["background"]
    # The negative CCD presets keep a dark background but draw it inverted.
    light = (0.2126 * bg["r"] + 0.7152 * bg["g"] + 0.0722 * bg["b"] > 0.5) != t["ccd_invert_colors"]
    if light:
        stroke = label = (0.15, 0.15, 0.17, 1.0)
    else:
        stroke, label = (0.88, 0.88, 0.90, 1.0), (0.92, 0.92, 0.94, 1.0)
    # A custom theme may set grid_width to 0; keep the axes drawn.
    return {"stroke": stroke, "label": label, "width": 2.0 * t["grid_width"] or 0.04}


class Axes:
    """A 2D coordinate frame — perpendicular x and y axes sharing an origin.

    Created by :meth:`Scene.add_axes`.  Both axes are drawn as lines with
    evenly-spaced ticks; the duplicate tick-label at the shared origin is
    suppressed so there's only one ``0`` in the frame.

    Customise the x and y axes independently matplotlib-style:

    - :meth:`set_xlabel` / :meth:`set_ylabel` — axis titles
    - :meth:`set_xticks` / :meth:`set_yticks` — tick positions
    - :meth:`set_xticklabels` / :meth:`set_yticklabels` — tick label text

    Each call tears down and rebuilds the shapes it owns, so repeated
    calls are safe.  Colours, stroke widths, and label tints default to
    theme-appropriate values drawn from the scene's last-applied theme.

    Iterating over an :class:`Axes` yields every backing :class:`Shape`
    in drawing order (line → ticks → tick labels → axis titles); the
    :attr:`shapes` property returns the same list.
    """

    def __init__(
        self,
        scene: "Scene",
        *,
        origin,
        x_length: float,
        y_length: float,
        x_major_spacing: float,
        y_major_spacing: float,
        color=None,
        stroke_width: Optional[float] = None,
        tick_length: float = 0.3,
        label_color=None,
        label_decimals: Optional[int] = None,
        layer: "Layer" = None,
        frame: str = "L",
    ):
        self._scene = scene
        ox, oy, oz = _pos(origin)
        self._origin: Tuple[float, float, float] = (ox, oy, oz)
        self._x_length = float(x_length)
        self._y_length = float(y_length)
        self._x_major_spacing = float(x_major_spacing)
        self._y_major_spacing = float(y_major_spacing)

        if frame not in ("L", "box"):
            raise ValueError(
                f'frame must be "L" or "box" (got {frame!r})'
            )
        self._frame: str = frame

        # Resolve theme-backed defaults (explicit kwargs still win).
        defaults = _axes_defaults(scene)
        self._color = color if color is not None else defaults["stroke"]
        self._label_color = label_color if label_color is not None else defaults["label"]
        self._stroke_width = float(stroke_width) if stroke_width is not None else defaults["width"]
        self._tick_length = float(tick_length)
        self._label_decimals = label_decimals
        self._layer = layer if layer is not None else Layer.FOREGROUND

        # Per-axis customisation (``None`` = use the default rule).
        self._x_tick_positions: Optional[List[float]] = None
        self._y_tick_positions: Optional[List[float]] = None
        self._x_tick_labels: Optional[List[str]] = None
        self._y_tick_labels: Optional[List[str]] = None
        self._x_axis_label: Optional[str] = None
        self._y_axis_label: Optional[str] = None
        self._x_axis_label_offset: Optional[float] = None
        self._y_axis_label_offset: Optional[float] = None
        # Y titles read bottom-to-top by default so they sit along the axis
        # (matches the matplotlib convention). Override via set_ylabel / set_xlabel.
        self._x_axis_label_rotation: float = 0.0
        self._y_axis_label_rotation: float = math.pi / 2

        # Backing shape handles.
        self._x_line_shape: Optional[Shape] = None
        self._y_line_shape: Optional[Shape] = None
        # Frame="box" adds the opposite sides as plain lines (no labels).
        self._top_line_shape: Optional[Shape] = None
        self._right_line_shape: Optional[Shape] = None
        self._x_tick_shapes: List[Shape] = []
        self._y_tick_shapes: List[Shape] = []
        # Mirror ticks on the closing sides when frame="box".
        self._x_mirror_tick_shapes: List[Shape] = []
        self._y_mirror_tick_shapes: List[Shape] = []
        self._x_tick_label_shapes: List[Shape] = []
        self._y_tick_label_shapes: List[Shape] = []
        self._x_axis_label_shape: Optional[Shape] = None
        self._y_axis_label_shape: Optional[Shape] = None

        if self._x_length > 0 and self._x_major_spacing > 0:
            self._build_axis_line("x")
            self._build_axis_ticks("x")
        if self._y_length > 0 and self._y_major_spacing > 0:
            self._build_axis_line("y")
            self._build_axis_ticks("y")
        if self._frame == "box":
            self._build_box_sides()

    # ---- public API ----------------------------------------------------

    @property
    def shapes(self) -> List[Shape]:
        """All backing Shape handles in drawing order."""
        out: List[Shape] = []
        if self._x_line_shape is not None:
            out.append(self._x_line_shape)
        if self._y_line_shape is not None:
            out.append(self._y_line_shape)
        if self._top_line_shape is not None:
            out.append(self._top_line_shape)
        if self._right_line_shape is not None:
            out.append(self._right_line_shape)
        out.extend(self._x_tick_shapes)
        out.extend(self._y_tick_shapes)
        out.extend(self._x_mirror_tick_shapes)
        out.extend(self._y_mirror_tick_shapes)
        out.extend(self._x_tick_label_shapes)
        out.extend(self._y_tick_label_shapes)
        if self._x_axis_label_shape is not None:
            out.append(self._x_axis_label_shape)
        if self._y_axis_label_shape is not None:
            out.append(self._y_axis_label_shape)
        return out

    @property
    def frame(self) -> str:
        """Current frame style: ``"L"`` or ``"box"``."""
        return self._frame

    def set_frame(self, style: str) -> "Axes":
        """Switch between ``"L"`` and ``"box"``; rebuilds the sides/ticks."""
        if style not in ("L", "box"):
            raise ValueError(f'frame must be "L" or "box" (got {style!r})')
        if style == self._frame:
            return self
        self._frame = style
        # Tear down the closing sides and mirror ticks (they'll be rebuilt
        # below if switching to "box").
        for s in (self._top_line_shape, self._right_line_shape):
            if s is not None:
                s.remove()
        self._top_line_shape = None
        self._right_line_shape = None
        for s in self._x_mirror_tick_shapes:
            s.remove()
        for s in self._y_mirror_tick_shapes:
            s.remove()
        self._x_mirror_tick_shapes = []
        self._y_mirror_tick_shapes = []
        # Rebuild sides + mirror ticks to match the new style.
        if self._frame == "box":
            self._build_box_sides()
            # Rebuilding ticks re-emits mirror ticks for the new frame.
            if self._x_length > 0:
                self._build_axis_ticks("x")
            if self._y_length > 0:
                self._build_axis_ticks("y")
        return self

    def __iter__(self):
        return iter(self.shapes)

    def __len__(self):
        return len(self.shapes)

    def set_xlabel(self, text: Optional[str], *,
                   offset: Optional[float] = None,
                   rotation: Optional[float] = None) -> "Axes":
        """Set the x-axis title.  Pass ``None`` to remove it.

        ``rotation`` (radians CCW) defaults to ``0`` (horizontal)."""
        self._x_axis_label = text
        if offset is not None:
            self._x_axis_label_offset = float(offset)
        if rotation is not None:
            self._x_axis_label_rotation = float(rotation)
        self._rebuild_axis_title("x")
        return self

    def set_ylabel(self, text: Optional[str], *,
                   offset: Optional[float] = None,
                   rotation: Optional[float] = None) -> "Axes":
        """Set the y-axis title.  Pass ``None`` to remove it.

        ``rotation`` (radians CCW) defaults to ``π/2`` so the title reads
        bottom-to-top along the axis. Pass ``0`` for a horizontal title."""
        self._y_axis_label = text
        if offset is not None:
            self._y_axis_label_offset = float(offset)
        if rotation is not None:
            self._y_axis_label_rotation = float(rotation)
        self._rebuild_axis_title("y")
        return self

    def set_xticks(self, positions) -> "Axes":
        """Set custom x-tick positions in **world coordinates** (like
        matplotlib).  Each value is the world-space x where the tick
        should sit on the x-axis line.  Pass ``None`` to restore the
        default spacing from :meth:`Scene.add_axes`."""
        self._set_ticks("x", positions)
        return self

    def set_yticks(self, positions) -> "Axes":
        """Set custom y-tick positions in **world coordinates** (like
        matplotlib).  Each value is the world-space y where the tick
        should sit on the y-axis line.  Pass ``None`` to restore the
        default spacing from :meth:`Scene.add_axes`."""
        self._set_ticks("y", positions)
        return self

    def set_xticklabels(self, labels) -> "Axes":
        """Set per-tick labels on the x-axis (one per current tick).
        Pass ``None`` to restore auto-formatted numeric labels."""
        self._set_tick_labels("x", labels)
        return self

    def set_yticklabels(self, labels) -> "Axes":
        """Set per-tick labels on the y-axis (one per current tick).
        Pass ``None`` to restore auto-formatted numeric labels."""
        self._set_tick_labels("y", labels)
        return self

    def remove(self) -> None:
        """Remove every shape belonging to these axes."""
        self._remove_all()

    # ---- internals -----------------------------------------------------

    def _axis_data(self, which: str):
        """Geometry parameters for the requested axis.

        Tick labels are emitted with :attr:`Anchor.CENTER`, so the
        wgpu + SVG backends both centre the glyph box on the label
        position.  The offset scale sits the centre a small multiple of
        ``tick_length`` off the axis line — enough for the tick and the
        label to clear each other with a visible gap.
        """
        if which == "x":
            return dict(
                direction=(1.0, 0.0),
                perp=(0.0, -1.0),               # ticks point down
                length=self._x_length,
                spacing=self._x_major_spacing,
                tick_anchor=Anchor.CENTER,
                tick_offset_scale=2.0,
            )
        else:
            return dict(
                direction=(0.0, 1.0),
                perp=(-1.0, 0.0),               # ticks point left
                length=self._y_length,
                spacing=self._y_major_spacing,
                tick_anchor=Anchor.CENTER,
                # Slightly larger than x to leave room for multi-digit
                # tick labels ("100", "-5.5") whose width extends toward
                # the axis line on the y side.
                tick_offset_scale=2.6,
            )

    def _effective_positions(self, which: str) -> List[float]:
        """Tick positions in *world* coordinates (matches matplotlib).

        For the x-axis these are world-space x values along the axis line;
        for the y-axis, world-space y values.  Defaults step from the axis
        origin by ``major_spacing`` up to ``origin + length``.
        """
        override = (self._x_tick_positions if which == "x"
                    else self._y_tick_positions)
        if override is not None:
            return list(override)
        d = self._axis_data(which)
        spacing = d["spacing"]
        length = d["length"]
        ox, oy, _ = self._origin
        base = ox if which == "x" else oy
        out: List[float] = []
        eps = spacing * 1e-4
        w = base
        end = base + length
        while w <= end + eps:
            out.append(w)
            w += spacing
        return out

    @staticmethod
    def _auto_decimals(spacing: float) -> int:
        s = abs(spacing)
        if s >= 1.0:
            return 0
        if s >= 0.1:
            return 1
        if s >= 0.01:
            return 2
        if s >= 1e-3:
            return 3
        return 4

    def _format_value(self, value: float, spacing: float) -> str:
        # Tick labels are plain numbers — units belong on the axis title
        # (e.g. ``set_xlabel("x [µm]")``) so they don't repeat on every
        # tick.  The scale bar reads physical units from
        # :attr:`Scene.length_scale`.
        dec = self._label_decimals
        if dec is None:
            dec = self._auto_decimals(spacing)
        s = f"{value:.{dec}f}"
        if set(s) <= {"-", "0", "."} and "-" in s:
            s = s.lstrip("-")
        return s

    def _build_axis_line(self, which: str) -> None:
        d = self._axis_data(which)
        ox, oy, oz = self._origin
        dx, dy = d["direction"]
        end = (ox + dx * d["length"], oy + dy * d["length"], oz)
        shape = self._scene.add_line(
            [(ox, oy, oz), end],
            stroke=_resolve_color(self._color),
            stroke_width=self._stroke_width,
            layer=self._layer,
        )
        if which == "x":
            self._x_line_shape = shape
        else:
            self._y_line_shape = shape

    def _build_axis_ticks(self, which: str) -> None:
        d = self._axis_data(which)

        # Tear down previous ticks & labels for this axis.
        tick_list = self._x_tick_shapes if which == "x" else self._y_tick_shapes
        label_list = self._x_tick_label_shapes if which == "x" else self._y_tick_label_shapes
        mirror_list = (self._x_mirror_tick_shapes if which == "x"
                       else self._y_mirror_tick_shapes)
        for s in tick_list:
            s.remove()
        for s in label_list:
            s.remove()
        for s in mirror_list:
            s.remove()
        tick_list.clear()
        label_list.clear()
        mirror_list.clear()

        ox, oy, oz = self._origin
        dx, dy = d["direction"]
        px, py = d["perp"]
        stroke_rgba = _resolve_color(self._color)
        label_rgba = _resolve_color(self._label_color)
        anchor = d["tick_anchor"]
        lbl_scale = d["tick_offset_scale"]

        positions = self._effective_positions(which)
        override = (self._x_tick_labels if which == "x"
                    else self._y_tick_labels)

        # Shared-origin detection: ticks are in world coords, so the base
        # of the axis is at (ox, oy) and the shared origin is the tick
        # whose world coordinate equals ox (for x) or oy (for y).
        shared_threshold = max(self._x_major_spacing, self._y_major_spacing) * 1e-3

        for i, w in enumerate(positions):
            # World location of the tick base, then the tip.
            if which == "x":
                bx, by = w, oy
            else:
                bx, by = ox, w
            tx = bx + px * self._tick_length
            ty = by + py * self._tick_length
            tick_list.append(self._scene.add_line(
                [(bx, by, oz), (tx, ty, oz)],
                stroke=stroke_rgba, stroke_width=self._stroke_width,
                layer=self._layer,
            ))

            # In "box" mode, mirror the tick to the opposite side.  The
            # mirror base sits on the closing edge; the tip points inward
            # (same length, opposite perpendicular direction).
            if self._frame == "box":
                if which == "x":
                    mbx, mby = w, oy + self._y_length
                else:
                    mbx, mby = ox + self._x_length, w
                mtx = mbx + (-px) * self._tick_length
                mty = mby + (-py) * self._tick_length
                mirror_list.append(self._scene.add_line(
                    [(mbx, mby, oz), (mtx, mty, oz)],
                    stroke=stroke_rgba, stroke_width=self._stroke_width,
                    layer=self._layer,
                ))

            # Suppress the duplicate label on the y-axis at the shared
            # origin: the x-axis already labels the same point.
            if which == "y" and abs(w - oy) < shared_threshold:
                continue

            lx = bx + px * (self._tick_length * lbl_scale)
            ly = by + py * (self._tick_length * lbl_scale)
            if override is not None and i < len(override):
                text = override[i]
            else:
                text = self._format_value(w, d["spacing"])
            label_list.append(self._scene.add_text(
                lx, ly, z=oz, text=text, anchor=anchor,
                fill=label_rgba, layer=self._layer,
            ))

    def _build_box_sides(self) -> None:
        """Draw the top and right sides that close an ``"L"`` into a box."""
        if self._x_length <= 0 or self._y_length <= 0:
            return
        ox, oy, oz = self._origin
        stroke_rgba = _resolve_color(self._color)
        top_pts = [
            (ox, oy + self._y_length, oz),
            (ox + self._x_length, oy + self._y_length, oz),
        ]
        right_pts = [
            (ox + self._x_length, oy, oz),
            (ox + self._x_length, oy + self._y_length, oz),
        ]
        self._top_line_shape = self._scene.add_line(
            top_pts, stroke=stroke_rgba,
            stroke_width=self._stroke_width, layer=self._layer,
        )
        self._right_line_shape = self._scene.add_line(
            right_pts, stroke=stroke_rgba,
            stroke_width=self._stroke_width, layer=self._layer,
        )

    def _set_ticks(self, which: str, positions) -> None:
        if positions is None:
            if which == "x":
                self._x_tick_positions = None
            else:
                self._y_tick_positions = None
        else:
            ps = [float(p) for p in positions]
            if which == "x":
                self._x_tick_positions = ps
                if (self._x_tick_labels is not None
                        and len(self._x_tick_labels) != len(ps)):
                    self._x_tick_labels = None
            else:
                self._y_tick_positions = ps
                if (self._y_tick_labels is not None
                        and len(self._y_tick_labels) != len(ps)):
                    self._y_tick_labels = None
        self._build_axis_ticks(which)

    def _set_tick_labels(self, which: str, labels) -> None:
        if labels is None:
            if which == "x":
                self._x_tick_labels = None
            else:
                self._y_tick_labels = None
        else:
            labs = [str(s) for s in labels]
            positions = self._effective_positions(which)
            if len(labs) != len(positions):
                raise ValueError(
                    f"set_{which}ticklabels expects {len(positions)} labels "
                    f"(got {len(labs)}); call set_{which}ticks(...) first, "
                    "or pass one label per existing tick."
                )
            if which == "x":
                self._x_tick_labels = labs
            else:
                self._y_tick_labels = labs
        self._build_axis_ticks(which)

    def _rebuild_axis_title(self, which: str) -> None:
        if which == "x":
            shape = self._x_axis_label_shape
            text = self._x_axis_label
            offset = self._x_axis_label_offset
        else:
            shape = self._y_axis_label_shape
            text = self._y_axis_label
            offset = self._y_axis_label_offset

        if shape is not None:
            shape.remove()
            if which == "x":
                self._x_axis_label_shape = None
            else:
                self._y_axis_label_shape = None

        if text is None:
            return

        d = self._axis_data(which)
        if offset is None:
            offset = self._tick_length * 5.0

        ox, oy, oz = self._origin
        dx, dy = d["direction"]
        px, py = d["perp"]
        length = d["length"]
        # Mid-point along the axis.
        mx = ox + dx * length * 0.5
        my = oy + dy * length * 0.5
        lx = mx + px * offset
        ly = my + py * offset

        title_rotation = (
            self._x_axis_label_rotation if which == "x" else self._y_axis_label_rotation
        )
        new_shape = self._scene.add_text(
            lx, ly, z=oz, text=text, anchor=Anchor.CENTER,
            rotation=title_rotation,
            fill=_resolve_color(self._label_color),
            layer=self._layer,
        )
        if which == "x":
            self._x_axis_label_shape = new_shape
        else:
            self._y_axis_label_shape = new_shape

    def _remove_all(self) -> None:
        for s in self.shapes:
            s.remove()
        self._x_line_shape = None
        self._y_line_shape = None
        self._top_line_shape = None
        self._right_line_shape = None
        self._x_tick_shapes = []
        self._y_tick_shapes = []
        self._x_mirror_tick_shapes = []
        self._y_mirror_tick_shapes = []
        self._x_tick_label_shapes = []
        self._y_tick_label_shapes = []
        self._x_axis_label_shape = None
        self._y_axis_label_shape = None
