# Scene objects and annotations

Beyond traps, atoms and shapes, a scene carries higher-level objects that
structure and label it: zones, gates, axes, scale bars, grids and waypoints,
plus screen-space overlays (the HUD) and a Gantt chart of the program. Each
object is one handle that manages its own drawing, is saved with the scene,
and can be edited after creation. See the [capability matrix](elements.md)
for where each operation applies.

## Zones

A `Zone` is a named region over a grid of traps, drawn as a filled area with
an optional label. Use zones for the parts of a machine: storage, entangling
and readout regions.

```python
from atomdance import Scene, ZoneRole

scene = Scene()

# A 4×4 trap grid over the rectangle (0, 0)–(6, 6), with a zone around it.
storage = scene.add_zone_grid((0, 0), (6, 6), cols=4, rows=4, name="storage")
storage.set_color("#3355ff")
storage.role = ZoneRole.STORAGE

scene.add_atom(2.0, 2.0)
print(storage.trap_count, storage.cols, storage.rows)   # 16 4 4
print(len(storage.atoms_inside()))                      # 1
```

`add_zone_from_traps(traps, name=...)` wraps traps you already have instead of
building a new grid. Both default to the same blue; pass
`color=scene.next_zone_color()` to step through the theme's zone colours, so
each zone gets a distinct hue.

- `zone.name` and `zone.role` are read-write properties. The role
  (`ZoneRole.STORAGE`, `ENTANGLING`, `READOUT`, `LOADING`) is a tag for your
  code and for tools; the renderer draws every role the same way.
- `zone.atoms_inside()` returns the visible atoms whose centre lies within the
  zone's area, whether or not they sit in its traps, for example to count the
  atoms in a readout zone.
- `scene.zone_count` counts them; `zone.remove()` deletes one.

See lesson [10 · Zones](lessons/10-zones.md) and [`Zone`](api.md#zone).

## Gates

A gate is a *type* in the machine's gate set: a name and an overlay colour.
It is static configuration; you *fire* it on groups of traps or atoms to draw
its overlay for a moment. Each group is what one simultaneous gate instance
acts on: one member for a 1-qubit gate, a pair for a 2-qubit gate.

```python
from atomdance import Scene, Sequence

scene = Scene()
a, b, c, d = (scene.add_trap(x, 0.0) for x in (0.0, 1.0, 4.0, 5.0))
zone = scene.add_zone_from_traps([a, b, c, d], name="entangling")

cz = scene.add_gate("CZ", color="#88ddff")      # define each gate type once

seq = Sequence()
seq.fire_gate(cz, [[a, b], [c, d]], duration=1.0)    # two CZ pairs at once
seq.fire_gate(cz, [[a, b]], zone=zone, duration=1.0) # also light the zone
scene.append(seq)

# Or fire at the cursor, outside any sequence:
scene.fire_gate(cz, [[c, d]], duration=0.5)
```

The overlay is a dashed outline around each group: a circle around one
member, a stadium around a pair, a circle around three or more. It follows the
members' live positions.

A group can name atoms instead of traps. Do that when an atom sits outside any
trap, for example while an AOD holds it next to its partner: the outline then
follows the atoms wherever they are. A group may also mix traps and atoms.

```python
seq.fire_gate(cz, [[carried, partner]], duration=1.0)   # two atoms
seq.fire_gate(cz, [[trap, carried]], duration=1.0)      # a trap and an atom
```

### Gate animation

While a gate fires, a soft spot of light in the gate's colour swells under
each group and fades again, and a lit zone brightens and dims with it. The
dashed outline stays still unless you pick an animation:

| `GateAnimation` | The outline... |
|---|---|
| `NONE` | stays still (the default in every built-in theme) |
| `GROW` | scales up into place |
| `BOUNCE` | hops up from full size and lands back in shrinking bounces |
| `PULSE` | breathes |
| `RIPPLE` | is replaced by a ring on each member that grows and fades |

The amplitude is a fraction of the outline's size (0.25 means up to 25 %
larger or smaller). Set it for every gate, or override one gate:

```python
from atomdance import GateAnimation

scene.set_gate_animation(GateAnimation.PULSE, 0.3)  # all gates
cz.set_animation(GateAnimation.GROW, 0.4)           # just this one
cz.set_animation()                                  # back to the scene's setting
```

A later theme change resets the scene-wide setting to the theme's.

`gate.set_name(...)`, `gate.set_color(...)` and `gate.remove()` edit a gate
type; `scene.gate_count` counts them. See lessons
[11 · Gates](lessons/11-gates.md) (including gates on atoms during an AOD
carry) and [23 · GHZ preparation](lessons/23-ghz.md), and
[`Gate`](api.md#gate).

## Axes

`add_axes` draws a matplotlib-style coordinate frame: perpendicular x and y
axes sharing an origin, each with evenly spaced ticks and numeric labels.
Tick positions are world coordinates.

```python
ax = scene.add_axes(origin=(0, 0), x_length=10, y_length=6, major_spacing=2)
ax.set_xlabel("x [µm]")
ax.set_ylabel("y [µm]")
ax.set_xticks([0, 5, 10])
ax.set_xticklabels(["start", "mid", "end"])
```

`frame="L"` (the default) draws the bottom and left sides only; `frame="box"`
closes the rectangle, and `ax.set_frame(...)` switches later.
`x_major_spacing` / `y_major_spacing` set the spacing per axis. If `color`,
`stroke_width` or `label_color` is left unset, the axes take their colours
from the current theme, so set the theme first. The calls chain;
`ax.shapes` lists the backing shapes and `ax.remove()` deletes them.

For a single measured axis stored as one object, use `add_axis(origin,
kind=AxisKind.HORIZONTAL | VERTICAL | CORNER, width=, height=, spacing=)`. It
returns a `SceneAxis`; change its tick spacing with `set_spacing(...)`. With
`scene.length_scale` set, its labels read in physical units (see
[units](elements.md#units-and-time)).

## Scale bars

`add_scale_bar` draws a horizontal bar of a known length, with end caps and a
label:

```python
bar = scene.add_scale_bar((2, -1), length=5, color="white")
bar.set_length(2)          # restyle later
```

It returns a `SceneScaleBar`; `set_length(...)` and `set_color(...)` restyle
it and `remove()` deletes it. The default stroke width suits µm-scale scenes;
pass a wider `stroke_width` for large ones.

## Grids

`add_grid` lays down a rectangular grid of overlay lines as a background
reference:

```python
grid = scene.add_grid((0, 0), cols=8, rows=8, spacing=1.0,
                      color="#333333", stroke_width=0.02)
```

It returns a `SceneGrid`: recolour it with `grid.set_color(...)` or drop it
with `grid.remove()`. `create_grid_lines(...)` is the same call with a default
for every argument. For a grid of *traps* rather than lines, use
`create_trap_grid(cols, rows, spacing, origin)`.

## Waypoints

A waypoint marks a point of interest: a small dot with an optional label.

```python
from atomdance import MarkerShape

home = scene.add_waypoint((4, 4), "home", shape=MarkerShape.DIAMOND)
home.set_position(5, 4).set_radius(0.12)
```

It returns a `SceneWaypoint` with `set_position`, `set_label(text,
show=)`, `set_radius`, `set_shape`, `set_color` and `remove`.

## HUD: clock, progress bar and minimap

The HUD is a set of screen-space overlays: an elapsed-time clock, a progress
bar and a minimap. It is drawn in the viewer (`H` hides it) and in PNG and
video exports, but not in SVG, and is saved with the scene.

```python
from atomdance import HudCorner

scene.time_unit = ("µs", 1.0)                      # the clock's unit
scene.set_hud_clock(corner=HudCorner.TOP_RIGHT, show_total=True)
scene.set_hud_progress(color="#4fc3f7")
scene.set_hud_minimap(corner=HudCorner.BOTTOM_RIGHT)

scene.set_hud_minimap(False)                       # remove it again
```

The clock reads `t = 12.50 µs` (or `t = 12.50 / 40.00 µs` with
`show_total=True`); `decimals` and `size` set its format. The minimap's field
of view is fixed: the whole figure as authored, or a `region=((min_x, min_y),
(max_x, max_y))` you give. The outline of the camera's view moves across it
as the camera pans and zooms, which keeps the overview while the camera
looks at a detail.

## Gantt chart

When the scene plays a scheduled program, attach the schedule itself as a
Gantt chart: lanes of timed operations, in whatever terms your scheduler uses
(zones, AODs, lasers, qubits). AtomDance does not interpret it; it draws it
with the playback cursor running across it. The viewer shows it in a panel
under the view (`G` hides it), where you can click to seek and hover a bar for
its description. The chart is saved with the scene.

```python
from atomdance import Gantt

gantt = Gantt()
aod = gantt.add_lane("AOD 0")
aod.add_op(0.0, 2.0, "pick").add_op(2.0, 5.0, "move", description="row 0 → entangling zone")
gantt.add_lane("Rydberg").add_op(6.0, 6.2, "CZ", fill="#b07cff")
scene.set_gantt(gantt)          # times are scene time, like the cursor
```

An operation's `fill` defaults to the theme's zone colours, one per lane;
`stroke` and `text` set the outline and title colours. `scene.set_gantt(None)`
removes the chart, and `scene.gantt` reads it back.

To put the chart into exported images and videos, turn on its HUD strip.
Without a `window` it fits the whole program; with one it scrolls to follow
the cursor.

```python
scene.set_hud_gantt(window=20.0)   # the 20 µs around the cursor
```

See lesson [19 · Gantt chart and HUD](lessons/19-gantt-and-hud.md).
