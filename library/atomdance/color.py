# Copyright (c) 2025-2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import ctypes
from typing import ClassVar, Tuple

from atomdance._ffi import _lib


class Color:
    """RGBA colour with components in [0, 1].

    Construct from floats, hex string, hex int, named preset, or tuple::

        Color(0.5, 0.6, 0.7)          # RGB, alpha defaults to 1
        Color(0.5, 0.6, 0.7, 0.8)     # RGBA
        Color("#4488ff")               # hex string (6 or 8 digits)
        Color(0x4488FFFF)              # hex int (0xRRGGBBAA)
        Color((0.5, 0.6, 0.7))        # tuple of 3 or 4 floats
        Color.RED                      # named preset

    Iterable as ``(r, g, b, a)`` — works anywhere a colour tuple is expected.
    """

    __slots__ = ("r", "g", "b", "a")

    TRANSPARENT: ClassVar[Color]
    WHITE: ClassVar[Color]
    BLACK: ClassVar[Color]
    RED: ClassVar[Color]
    GREEN: ClassVar[Color]
    BLUE: ClassVar[Color]
    YELLOW: ClassVar[Color]
    CYAN: ClassVar[Color]
    MAGENTA: ClassVar[Color]
    ORANGE: ClassVar[Color]
    GRAY: ClassVar[Color]
    DARK_GRAY: ClassVar[Color]
    LIGHT_GRAY: ClassVar[Color]

    def __init__(self, r_or_value=None, g=None, b=None, a=1.0):
        if r_or_value is None:
            self.r, self.g, self.b, self.a = 1.0, 1.0, 1.0, 1.0
            return

        if g is None:
            self.r, self.g, self.b, self.a = _resolve_color(r_or_value)
            return

        self.r = float(r_or_value)
        self.g = float(g)
        self.b = float(b)
        self.a = float(a)

    def with_alpha(self, a: float) -> Color:
        """Return a copy with the given alpha."""
        return Color(self.r, self.g, self.b, a)

    def lerp(self, other: Color, t: float) -> Color:
        """Linearly interpolate toward *other* by factor *t* in [0, 1]."""
        return Color(
            self.r + (other.r - self.r) * t,
            self.g + (other.g - self.g) * t,
            self.b + (other.b - self.b) * t,
            self.a + (other.a - self.a) * t,
        )

    # Iterable as (r, g, b, a) so Color works wherever a tuple is expected.

    def __iter__(self):
        return iter((self.r, self.g, self.b, self.a))

    def __len__(self):
        return 4

    def __getitem__(self, idx):
        return (self.r, self.g, self.b, self.a)[idx]

    def __repr__(self) -> str:
        return f"Color({self.r:.3f}, {self.g:.3f}, {self.b:.3f}, {self.a:.3f})"

    def __eq__(self, other):
        if isinstance(other, Color):
            return (self.r, self.g, self.b, self.a) == (other.r, other.g, other.b, other.a)
        if isinstance(other, (tuple, list)) and len(other) == 4:
            return (self.r, self.g, self.b, self.a) == tuple(other)
        return NotImplemented

    def __hash__(self):
        return hash((self.r, self.g, self.b, self.a))

    @property
    def tuple(self) -> Tuple[float, float, float, float]:
        return (self.r, self.g, self.b, self.a)

    @property
    def rgb(self) -> Tuple[float, float, float]:
        return (self.r, self.g, self.b)


def _parse_hex_string(s: str) -> Tuple[float, float, float, float]:
    """Parse a hex colour string via the core library.

    Delegates to ``atomdance_color_parse`` so wrapper and core stay in
    lockstep. Accepts ``#RRGGBB``, ``#RRGGBBAA`` and ``#RGB`` shorthand
    (leading ``#`` optional; case-insensitive). Preset names (``"red"`` …)
    also work.
    """
    buf = (ctypes.c_float * 4)()
    if not _lib.atomdance_color_parse(s.encode("utf-8"), buf):
        raise ValueError(f"Invalid hex colour: {s}")
    return (float(buf[0]), float(buf[1]), float(buf[2]), float(buf[3]))


def _resolve_color(value) -> Tuple[float, float, float, float]:
    if isinstance(value, Color):
        return value.tuple
    if isinstance(value, str):
        return _parse_hex_string(value)
    if isinstance(value, int):
        return (
            ((value >> 24) & 0xFF) / 255.0,
            ((value >> 16) & 0xFF) / 255.0,
            ((value >> 8) & 0xFF) / 255.0,
            (value & 0xFF) / 255.0,
        )
    # Any 3- or 4-element sequence: tuple, list, numpy row.
    if not isinstance(value, (str, bytes)) and hasattr(value, "__len__"):
        if len(value) == 3:
            return (float(value[0]), float(value[1]), float(value[2]), 1.0)
        if len(value) == 4:
            return (float(value[0]), float(value[1]), float(value[2]), float(value[3]))
    raise TypeError(f"Cannot interpret {value!r} as a colour")


# Presets sourced from the core library so Python and Rust cannot drift.
def _load_preset(name: str) -> Color:
    return Color(_parse_hex_string(name))

for _preset_name in (
    "TRANSPARENT", "WHITE", "BLACK", "RED", "GREEN", "BLUE",
    "YELLOW", "CYAN", "MAGENTA", "ORANGE", "GRAY", "DARK_GRAY", "LIGHT_GRAY",
):
    setattr(Color, _preset_name, _load_preset(_preset_name))
del _preset_name, _load_preset
