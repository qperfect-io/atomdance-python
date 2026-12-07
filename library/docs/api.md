# API reference

Every public name exported by the `atomdance` package, generated from the
docstrings. Import them from the package root: `from atomdance import Scene`.

Wherever a colour is expected you can pass a hex string, a preset name, an
RGB or RGBA tuple, a packed `0xRRGGBBAA` integer or a [`Color`](#color)
(the `ColorLike` type alias). Wherever a position is expected you can pass a
tuple or list of 2 or 3 numbers (`PositionLike`), and most calls also take
separate `x, y[, z]` arguments.

## Scene

The central object that owns all traps, atoms, shapes, objects and the
timeline.

::: atomdance.scene.Scene

---

## Entity handles

Handles carry a reference to their scene and expose properties and mutation
methods directly. They are returned by `Scene.add_trap`, `Scene.add_atom`, the
shape constructors, and queries such as `Scene.traps()`.

### Trap

::: atomdance.scene.Trap

### Atom

::: atomdance.scene.Atom

### Shape

::: atomdance.scene.Shape

---

## Sequence

::: atomdance.scene.Sequence

---

## Motion profiles

A move's timing comes from a `Profile`: a trajectory *shape* paired with a
*constraint budget* and an optional pinned `duration`. See
[Motion profiles](tweezers.md#motion-profiles).

::: atomdance.scene.Profile

::: atomdance.scene.Linear

::: atomdance.scene.ConstantJerk

::: atomdance.scene.MinJerk

::: atomdance.scene.Smooth7

::: atomdance.scene.StaPolynomial

::: atomdance.scene.move_duration

---

## Timeline

::: atomdance.scene.Timeline

---

## Trajectories and events

::: atomdance.scene.Trajectory

::: atomdance.scene.TimelineEvent

---

## Viewer

::: atomdance.scene.Viewer

::: atomdance.scene.current_viewer

---

## Frame

::: atomdance.scene.Frame

---

## Document

::: atomdance.scene.Document

---

## Aod

::: atomdance.scene.Aod

---

## Gate

::: atomdance.scene.Gate

---

## Group

::: atomdance.scene.Group

---

## Role

::: atomdance.scene.Role

---

## Zone

::: atomdance.scene.Zone

---

## Annotations

::: atomdance.scene.Axes

::: atomdance.scene.SceneAxis

::: atomdance.scene.SceneScaleBar

::: atomdance.scene.SceneGrid

::: atomdance.scene.SceneWaypoint

---

## Gantt

::: atomdance.gantt.Gantt

::: atomdance.gantt.GanttLane

::: atomdance.gantt.GanttOp

---

## Camera simulation

See [Camera simulation](camera.md).

::: atomdance.scene.CcdParams

::: atomdance.scene.Sensor

::: atomdance.scene.CcdBackground

::: atomdance.scene.CcdForeground

---

## Color

::: atomdance.color.Color

---

## Enums

### TrapKind

::: atomdance.scene.TrapKind

### Easing

Interpolation of colour, opacity, intensity and camera changes. Positions
use a [`Profile`](#motion-profiles) or a [`Curve`](#curve) instead.

::: atomdance.scene.Easing

### Curve

Trajectory shape for AOD sweeps (`Sequence.sweep_x` / `sweep_y` / `sweep`)
and `Timeline.move`. `MotionProfile` is a deprecated alias.

::: atomdance.scene.Curve

### MarkerShape

::: atomdance.scene.MarkerShape

### Layer

Draw-order layer for shapes. `LayerEnum` is an alias.

::: atomdance.scene.Layer

### Anchor

Text anchor for `Scene.add_text`. `AnchorEnum` is an alias.

::: atomdance.scene.Anchor

### AxisKind

::: atomdance.scene.AxisKind

### ZoneRole

::: atomdance.scene.ZoneRole

### HudCorner

::: atomdance.scene.HudCorner

### GateAnimation

::: atomdance.scene.GateAnimation

### EventCategory

Category of a timeline event (`Sequence.mark`, `Timeline.mark`,
`Trajectory.add_event`).

::: atomdance.scene.EventCategory

---

## Rendering settings and fonts

::: atomdance.scene.set_render_msaa

::: atomdance.scene.render_msaa

::: atomdance.scene.supported_msaa

::: atomdance.scene.register_font

---

## Errors

::: atomdance._ffi.AtomDanceError

::: atomdance._ffi.AtomDanceStatus

::: atomdance.scene.SpawnedHandleError
