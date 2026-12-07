# Copyright (c) 2026 QPerfect SAS
# SPDX-License-Identifier: Apache-2.0

"""Gantt charts: a program shown as lanes of timed operations next to the scene."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import List, Optional

from atomdance.color import Color, _resolve_color


def _color_json(value) -> Optional[dict]:
    if value is None:
        return None
    r, g, b, a = _resolve_color(value)
    return {"r": r, "g": g, "b": b, "a": a}


def _as_color(value) -> Optional[Color]:
    return None if value is None else Color(*_resolve_color(value))


def _color_from_json(value) -> Optional[Color]:
    return None if value is None else Color(value["r"], value["g"], value["b"], value["a"])


@dataclass
class GanttOp:
    """One operation on a lane, from ``start`` to ``end`` in scene time.

    Attributes:
        start, end: Times on the scene's clock (the one the cursor runs on).
        title: Short name, drawn inside the bar when it fits.
        description: Longer text shown when hovering the bar in the player.
        fill: Bar colour. ``None`` cycles through the theme's zone colours
            by lane.
        stroke: Outline colour. ``None`` draws no outline.
        text: Title colour. ``None`` picks black or white to contrast with
            the fill.
    """

    start: float
    end: float
    title: str
    description: str = ""
    fill: Optional[Color] = None
    stroke: Optional[Color] = None
    text: Optional[Color] = None


@dataclass
class GanttLane:
    """A named row of operations, drawn in the order they were added."""

    name: str
    ops: List[GanttOp] = field(default_factory=list)

    def add_op(
        self,
        start: float,
        end: float,
        title: str,
        *,
        description: str = "",
        fill=None,
        stroke=None,
        text=None,
    ) -> "GanttLane":
        """Append an operation and return the lane, so calls chain.

        Colours accept anything :class:`Color` does (``"#4fc3f7"``,
        ``(1, 0, 0)``, a :class:`Color`, ...). An operation whose ``start``
        is after its ``end`` is rejected by :meth:`Scene.set_gantt`.
        """
        self.ops.append(GanttOp(float(start), float(end), title, description,
                                _as_color(fill), _as_color(stroke), _as_color(text)))
        return self


@dataclass
class Gantt:
    """Lanes of timed operations, shown alongside the scene.

    AtomDance only draws the chart: the player shows it in a panel under the
    view with the playback cursor running across it, and
    :meth:`Scene.set_hud_gantt` draws it into exported videos. What a lane or
    an operation means is up to you.

    Example::

        gantt = ad.Gantt()
        gantt.add_lane("AOD 0").add_op(0, 40, "move", description="row 2 → entangling zone")
        gantt.add_lane("Rydberg").add_op(45, 46, "CZ", fill="#b07cff")
        scene.set_gantt(gantt)
    """

    lanes: List[GanttLane] = field(default_factory=list)

    def add_lane(self, name: str) -> GanttLane:
        """Append an empty lane and return it."""
        lane = GanttLane(name)
        self.lanes.append(lane)
        return lane

    def to_json(self) -> str:
        """The chart in the JSON shape the engine reads."""
        return json.dumps({"lanes": [
            {"name": lane.name, "ops": [
                {"start": op.start, "end": op.end, "title": op.title, "description": op.description,
                 "style": {"fill": _color_json(op.fill), "stroke": _color_json(op.stroke), "text": _color_json(op.text)}}
                for op in lane.ops
            ]}
            for lane in self.lanes
        ]})

    @staticmethod
    def from_json(s: str) -> "Gantt":
        """Rebuild a chart from :meth:`to_json` output."""
        lanes = []
        for lane in json.loads(s)["lanes"]:
            ops = []
            for op in lane.get("ops", []):
                style = op.get("style") or {}
                ops.append(GanttOp(op["start"], op["end"], op["title"], op.get("description", ""),
                                   _color_from_json(style.get("fill")), _color_from_json(style.get("stroke")),
                                   _color_from_json(style.get("text"))))
            lanes.append(GanttLane(lane["name"], ops))
        return Gantt(lanes)
