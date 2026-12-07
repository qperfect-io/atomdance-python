# Elements and operations

This page is the map of the library: every kind of thing you can put on a
scene (an *element*) and every kind of thing you can do to it (an
*operation*). It also covers what applies to every element: colours, styles,
themes, roles, units and lifetime.

Read a **row** of the matrix to see everything you can do to one element.
Read a **column** to see how one operation behaves across elements. Exact
signatures live in the [API reference](api.md); this page explains what each
operation means and where it applies.

## Capability matrix

| Element | Create | Query | Remove | Move | Colour | Opacity / intensity | Visibility | Style / label | Carry | Activate | Select / pick |
|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|
| [Trap](#trap) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | | | ✓ |
| [Tweezer](#tweezer) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| [Atom](#atom) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | carried | | ✓ |
| [Shape](#shape) | ✓ | | ✓ | | fill / stroke, animated | opacity, animated | ✓ | ✓ | | | pick |
| [Aod](#aod) | ✓ | ✓ | ✓ | sweep | ✓ | fade | ✓ | ✓ | ✓ | ✓ | |
| [Zone](#zone) | ✓ | ✓ | ✓ | | ✓ | | | name / role | | | |
| [Axes, scale bars, grids, waypoints](#annotations) | ✓ | | ✓ | | ✓ | | | ✓ | | | |
| [Gate](#gate) | ✓ | ✓ | ✓ | | ✓ | | | name / animation | | fire | |
| [Group](#group) | ✓ | ✓ | ✓ | ✓ | | | | members | carrier | forwarded | |
| [Camera](#camera) | configured | ✓ | | pan / zoom / rotate | | | | | | | |

A blank cell means the operation does not apply to that element. Notes such as
"sweep" mark an operation that applies in a specific form, explained in the
element's section below.

Most operations come in two forms. A **direct** call (`atom.set_color(...)`,
`trap.set_position(...)`) edits the scene's base: how it looks at every time.
A **timed** call (`seq.move(...)`, `seq.animate_color(...)`, or the
`move_in` / `animate_*` methods on the scene and handles) adds a step to the
scene's timeline, so it happens at a point in time and you can seek back
before it. [Tweezers and sequences](tweezers.md) covers the timed form.

## Elements

### Trap

A fixed optical site that can hold an atom. Add one with `add_trap(x, y, z=0)`,
or many at once with `create_trap_grid(cols, rows, spacing, origin)`,
`create_trap_array(positions)` or `create_trap_tensor_grid(x_positions,
y_positions)` (a trap at every crossing, with optional per-row and per-column
intensities). A trap is `TrapKind.STATIC` unless you ask for a
[tweezer](#tweezer).

- **Move**: `trap.set_position(...)` (instant) or `trap.move_in(...,
  duration=)` (animated, to an absolute position).
- **Style / label**: `trap.set_style(color=, radius=, shape=, glow=, ...)`,
  `trap.set_label(text)`.
- **Intensity**: `scene.animate_intensity(trap, intensity, duration=)`, or
  `seq.animate_intensity(trap, ...)` in a sequence.
- **Visibility**: `trap.set_visibility(...)`, or `seq.set_visibility(trap,
  visible, fade=)` in a sequence.
- **Query**: `trap.position`, `trap.kind`, `trap.visible`, `trap.style`.
- **Select / pick**: `scene.select(trap)`, `scene.pick(x, y, radius)`.

See [`Trap`](api.md#trap) and lesson
[03 · Layout and camera](lessons/03-layout-and-camera.md).

### Tweezer

A `TrapKind.DYNAMIC` trap: an optical tweezer that moves and carries atoms. Add
one with `add_tweezer(x, y, z=0)`. It is drawn differently from a static trap. A
tweezer has every trap operation, plus:

- **Carry**: in a sequence, `bind(atom, tweezer)` then `release(tweezer)`, or
  the smart `pickup(tweezer)` to grab whichever atom is under it. The atom
  keeps its offset from the tweezer and follows it until released.
- **Move in a sequence**: `seq.move(tweezer, dx, dy)` moves **by** a
  displacement, `seq.move_to(tweezer, x, y)` moves **to** a position. Both
  carry any held atom along. They work the same on a static trap or an atom.
- **Activate**: `seq.turn_on(tweezer, x, y, duration=)` teleports the tweezer
  to `(x, y)` and switches it on; `seq.turn_off(tweezer, duration=)` switches
  it off. A non-zero duration fades.

See [Tweezers and sequences](tweezers.md) and lesson
[04 · Your first move](lessons/04-first-move.md).

### Atom

A particle drawn at a position. Add with `add_atom(x, y, z=0)`, or
`add_atom(trap)` to place it at a trap's position. The scene does not record
which trap an atom sits in.

- **Move**: `atom.set_position(...)` (instant), `atom.move_in(...,
  duration=)` (animated, to an absolute position), or `seq.move` / `move_to`
  in a sequence.
- **Colour**: `atom.set_color(...)` (instant) or `atom.animate_color(...,
  duration=)`.
- **Opacity**: `scene.animate_opacity(atom, opacity, duration=)`, or
  `seq.animate_opacity(atom, ...)`.
- **Style / label**: `atom.set_style(...)`, `atom.set_label(...)`, or a shared
  named style with a [role](#roles).
- **Loss / herald**: `seq.lose(atom)` and `seq.herald(atoms, success=)`; see
  [loss and heralding](tweezers.md#loss-and-heralding).
- **Carried**: an atom is what a tweezer, an AOD spot or a group carries.
- **Query**: `atom.position`, `atom.color`, `atom.visible`, `atom.style`.
- **Select / pick**: `scene.select(atom)`, `scene.pick(...)`,
  `scene.nearest_atom(x, y)`.

See [`Atom`](api.md#atom).

### Shape

A drawn primitive. One constructor per kind: `add_rect`, `add_circle`,
`add_polygon`, `add_line`, `add_text`, `add_arrow`. Each takes a `layer`
(`"background"`, `"default"`, `"foreground"`, `"overlay"`, or a `Layer`) that
fixes the draw order: background shapes, then traps, then atoms, then
foreground and overlay shapes, then text.

- **Colour**: `shape.set_fill(...)`, `shape.set_stroke(..., width=)`; in a
  sequence, `seq.animate_color(shape, ..., duration=)` recolours fill and
  stroke, each keeping its own alpha.
- **Opacity**: `shape.set_opacity(...)`; in a sequence,
  `seq.animate_opacity(shape, opacity, duration=)`.
- **Visibility**: `shape.set_visibility(...)`.
- **Style**: `shape.set_dash(dash, gap)` dashes the stroke;
  `shape.set_corner_radius(r)` rounds a rectangle (also `add_rect(...,
  corner_radius=, dash=)`); `shape.set_font(family, weight)` picks a text
  shape's typeface (also `add_text(..., font=, weight=)`). Load a font file
  first with `register_font(path)`; the bundled default is Inter.
- Shapes have no position operation; the geometry is set at creation.

See [`Shape`](api.md#shape) and lesson
[21 · Shape styling](lessons/21-shape-styling.md).

### Aod

An acousto-optic deflector: a grid of tweezer spots defined by tones. Add with
`add_aod(x_tones, y_tones, anchor=(0, 0, 0))`. It draws one spot at each
`(anchor + x_tones[i], anchor + y_tones[j])`. It draws spots only; it creates
no trap entities and has no per-spot handles.

- **Tones**: `aod.set_tones(x_tones, y_tones)`.
- **Activate**: `aod.turn_on_at(...)` / `aod.turn_off_at(duration=)` at the
  cursor, or `seq.turn_on(aod, x_tones, y_tones)` / `seq.turn_off(aod)` in a
  sequence. `aod.set_enabled(...)` sets the base state.
- **Move (sweep)**: in a sequence, `sweep_x(aod, deltas, duration)` and
  `sweep_y(...)` shift the tones; `sweep(aod, dx, dy, duration)` moves both
  axes at once along a straight diagonal.
- **Carry**: `bind_tone(atom, aod, xi, yi)` holds an atom on one spot (or
  `aod_pickup(aod)` grabs one atom per occupied spot); `aod_release(aod)`
  releases them.
- **Colour / visibility**: `aod.set_color(...)`, `aod.animate_color(...)`,
  `aod.set_visibility(...)`, `aod.visible_at(...)`.
- **Tone lines**: `aod.set_tone_lines(True)` draws faint lines across the view
  along each tone, following them through sweeps.
- **Style**: `aod.set_style(radius=, shape=, glow=, ...)`. Spots are drawn as
  tweezers, so they take a trap's style fields; unset fields come from the
  theme's tweezer entries.

See [AODs](tweezers.md#aods) and [`Aod`](api.md#aod).

### Zone

A named region over a grid of traps, drawn as a filled area with an optional
label and a role (storage, entangling, readout, loading). Create with
`add_zone_grid(...)` or `add_zone_from_traps(...)`. See
[Zones](objects.md#zones).

### Annotations

Axes, scale bars, grids and waypoints label a figure. Each is one handle that
manages its own shapes. See [Scene objects and annotations](objects.md).

### Gate

A gate *type* in the machine's gate set: a name and an overlay colour. You
*fire* it on groups of traps or atoms to draw its overlay for a moment. See
[Gates](objects.md#gates).

### Group

An ensemble of atoms, tweezers or other groups that move together. Create
with `create_group(members)`; `group.move_in(delta, duration=)` moves them all
by one displacement. See [Groups](tweezers.md#groups).

### Camera

The view. Set the flat orthographic camera with
`set_camera_ortho(center_x, center_y, zoom, rotation)`, where `zoom` is the
number of world units visible across the screen height. Frame everything with
`fit_to_content(padding)`. Read the camera back with `scene.camera`.

- **Pan / zoom / rotate**: `scene.move_camera(x, y, zoom=, duration=)`, or in a
  sequence `seq.move_camera(...)`, `seq.zoom_camera(...)`,
  `seq.rotate_camera(...)`.
- **3D**: atoms and traps have a `z` coordinate. `scene.show(view_3d=True)`
  opens the viewer in its 3D view, with atoms and traps at their real height
  over a floor grid (press `V` to switch between 2D and 3D). For images,
  `set_camera_perspective(eye, target, up, fov_y)` sets a perspective camera
  that `render_to_buffer` and the image exports draw through;
  `set_camera_ortho` returns to the flat view.

```python
scene.add_atom((0, 0, 0))
scene.add_atom((0, 0, 4))                          # a second layer, 4 µm above
scene.set_camera_perspective(eye=(12, -12, 10), target=(0, 0, 2))
print(scene.camera["mode"])                        # "perspective"
scene.set_camera_ortho(zoom=20)                    # back to the flat view
```

See lessons [03 · Layout and camera](lessons/03-layout-and-camera.md) and
[18 · Camera moves and video](lessons/18-video.md).

## Colours

Anywhere a colour is expected you can pass a hex string (`"#4488ff"`,
`"#48f"`, `"#4488ff80"` with alpha), a preset name (`"red"`), an RGB or RGBA tuple with components
from 0 to 1, a packed integer `0xRRGGBBAA`, or a `Color`:

```python
from atomdance import Color

Color.RED                        # named presets: RED, GREEN, BLUE, ORANGE, GRAY, ...
Color("#4488ff")                 # hex string
Color(0.5, 0.6, 0.7)             # RGB floats, alpha 1
Color(0x4488FFFF)                # packed RGBA integer

faded = Color.RED.with_alpha(0.5)
purple = Color.RED.lerp(Color.BLUE, 0.5)   # halfway between the two
r, g, b, a = Color.RED                     # a Color unpacks like a tuple
```

## Styles and themes

The scene owns a **theme** that sets every element's default look: atom,
trap and tweezer colours and sizes, the background, label and zone colours,
and the draw mode. An atom's or trap's style is a set of per-field overrides
on top of it. A field you never set follows the theme, so colouring one atom
red still leaves its radius and glow to the theme.

```python
atom.set_style(color="#ff3333", radius=0.25)   # override two fields
print(atom.style["glow"])                      # the theme's value, filled in
```

Two calls change the theme:

```python
# set_theme keeps per-entity overrides: the red atom stays red,
# everything else follows the new theme.
scene.set_theme("light")

# apply_theme also clears every override: a full reset to the theme.
scene.apply_theme("dark")
```

The built-in themes are `"dark"` (the default), `"light"`,
`"high_contrast"`, `"high_contrast_light"`, `"tight_dark"` and
`"tight_light"` (every entity the same small size, for publication figures),
and the camera looks `"ccd_fluorescence"`, `"ccd_fluorescence_on_white"`,
`"ccd_fluorescence_negative"` and their EMCCD versions `"ccd_emccd"`,
`"ccd_emccd_on_white"`, `"ccd_emccd_negative"`. The camera themes switch the
scene to the [camera simulation](camera.md). Names are case-insensitive and
`-` works in place of `_`.

Labels set with `set_label` are white unless you pass `color=`, whatever the
theme. On a light theme, give them a dark colour:

```python
scene.set_theme("light")
atom.set_label("q0", color="#222222")
```

### Custom themes

`scene.theme` returns the active theme as a dict with one key per field.
Change what you need and pass the dict back to `set_theme` or `apply_theme`:

```python
scene.set_theme("light")                  # start from a preset
theme = scene.theme
theme["atom_color"] = {"r": 0.8, "g": 0.1, "b": 0.1, "a": 1.0}
theme["atom_radius"] = 0.4
scene.set_theme(theme)                    # atoms without overrides turn red
```

Every key must be present, so always start from `scene.theme`. A dict with a
missing key or a wrong type raises `AtomDanceError` and leaves the theme as it
was.

To change only the background, use `scene.set_background("#101820")`, and read
it back with `scene.background`. A later theme change replaces it with the
theme's background.

### Roles

A role is a named atom style shared by many atoms, such as "data" and
"ancilla". Restyle the role and every atom that has it follows. An atom's own
overrides still win over its role, and fields neither sets come from the
theme.

```python
from atomdance import MarkerShape

ancillas = [scene.add_atom(x, 2.0) for x in (0.0, 2.0, 4.0)]
ancilla = scene.add_role("ancilla", color="#ff9933", shape=MarkerShape.SQUARE)
for a in ancillas:
    a.set_role(ancilla)

ancilla.set_style(color="#33ccff")   # every ancilla turns blue
ancillas[0].set_role(None)           # back to the theme's look
```

A role is not the same as a zone's role (`ZoneRole`), which tags what a zone
is for.

See lesson [02 · Styling](lessons/02-styling.md).

## Units and time

Positions are plain numbers in world units. By convention 1 unit is 1 µm, and
the y axis points up. Three scene properties attach physical meaning:

- **`scene.length_scale`**: micrometres per world unit, or `None`. When set,
  axis and scale-bar labels read in a fitting unit (nm, µm, mm, m). Positions
  themselves do not change.
- **`scene.time_unit`**: a `(label, microseconds_per_time_unit)` tuple, such
  as `("µs", 1.0)`, or `None`. The HUD clock shows the label.
- **`scene.time_scale`**: scene time-units played per wall-clock second
  (default 1). Raise it to watch a long protocol in a few seconds: at `30.0`,
  a 120 µs protocol with times in µs plays in 4 s. The per-playback `speed` of
  `play` multiplies on top.

```python
scene.length_scale = 1.0            # 1 unit = 1 µm, so labels read in µm
scene.time_unit = ("µs", 1.0)       # timeline times are microseconds
scene.time_scale = 30.0             # play 30 µs per second
```

A saved document also carries a `length_unit` label in its metadata; see
[Saving and replaying](persistence.md#working-with-the-document-directly).

## Lifetime

One rule decides when an atom, trap or shape exists:

- **`add_*`**: the entity exists from the start.
- **`spawn_*`**: it exists from the spawn time on (`seq.spawn_atom`,
  `timeline.spawn_atom(time=)`, `scene.spawn_atom_at` at the cursor). A spawned
  atom takes its style keywords, `label` and `role` in the spawn call itself
  (`add_atom` takes none; style an added atom afterwards); every shape kind can be spawned
  (`spawn_shape_rect`, `_circle`, `_polygon`, `_line`, `_text`, `_arrow`).
- **`despawn`**: it is gone from that time on, whatever its origin
  (`seq.despawn`, `timeline.despawn(at=)`, `scene.despawn_at`).

```python
from atomdance import Scene, Sequence

scene = Scene()
old_atom = scene.add_atom(-2.0, 0.0)
data = scene.add_role("data", color="#44aaff")

seq = Sequence()
q = seq.spawn_atom(0, 0, role=data, label="q0", glow=0.5, fade=0.3)
seq.move(q, (4, 0))
seq.despawn(q, fade=0.3)          # spawned: leaves the scene
seq.despawn(old_atom, fade=0.3)   # added: hidden from here on
scene.append(seq)
```

There are four ways to make an entity go away. Pick by what should happen when
you seek back in time:

| Verb | Meaning |
|---|---|
| `remove_*` / `handle.remove()` | Edits the base scene: gone at all times. |
| `set_visibility` | Still exists, not drawn. Showing it again brings it back. |
| `lose` | The loss effect: drops off its carrier, fades out, leaves a ghost marker and a `"loss"` event. |
| `despawn` / `despawn_at` | Gone from this time on. Seeking earlier shows it again. |

`despawn` works on any atom, trap or shape. A spawned one leaves the scene, so
it costs no memory once gone. An added one stays in the scene and is hidden
instead, so it still counts in `atom_count` and `atoms()`, with `visible`
false. Picking, `nearest_atom`, zone `atoms_inside`, overlap checks, smart
`pickup`, gate overlays and trajectory trails all skip hidden entities, so for
those it behaves as gone. If it was being carried when despawned, it keeps
following its carrier while hidden (use `lose` to drop it off).

A handle returned by a spawn call has no fixed scene entity behind it, so
methods that read or edit one (`atom.position`, `atom.set_style`, ...) raise
`SpawnedHandleError`. Pass styling to the spawn call and the handle to
timeline calls.

See lesson [13 · Loading and loss](lessons/13-loading-and-loss.md).

## Operations

A short definition of each column. The element sections above list the exact
method for each element; this is the cross-element view.

- **Create**: add the element to the scene and get a handle (`add_*`,
  `create_*`). Atoms, traps and shapes can also join mid-timeline with
  `spawn_*` (see [lifetime](#lifetime)).
- **Query**: read state. Scene-level: `traps()`, `atoms()`, `*_count`,
  `nearest_atom(x, y)`, `pick(x, y, radius)`; see
  [Picking and inspection](inspection.md).
- **Remove**: delete the element at all times (`remove_*` /
  `handle.remove()`). `despawn` ends an atom, trap or shape from a point in
  the timeline instead.
- **Move**: change position. Instant via `set_position` (or `seq.teleport`
  in a sequence); animated via `move_in(..., duration=)` or, in a sequence,
  `move` (by a displacement) and `move_to` (to a position). Moves follow a
  physical motion profile, never a visual easing. An AOD moves by *sweeping*
  its tones.
- **Colour**: set or animate colour. Atoms and traps take one colour; shapes
  split into fill and stroke; AODs and zones recolour their spots or area.
- **Opacity / intensity**: fade an element (atom or shape opacity, an AOD's
  on/off fade) or ramp a trap's intensity.
- **Visibility**: show or hide. Instant via `set_visibility`; in a sequence
  via `seq.set_visibility(entity, visible, fade=)`.
- **Style / label**: appearance besides colour (radius, glow, border, marker
  shape, dashes, ticks) and text labels.
- **Carry**: bind an atom to a tweezer (`bind` / `release`, or smart
  `pickup`), to an AOD spot (`bind_tone` / `aod_release`, or smart
  `aod_pickup`), or into a [group](tweezers.md#groups), so it follows the
  carrier's motion.
- **Activate**: turn a tweezer or AOD on or off, with an optional fade.
- **Select / pick**: mark traps and atoms as selected (`select` / `deselect` /
  `toggle_select`), or hit-test the scene at a point (`pick`, which also
  finds shapes).
- **Fire**: draw a [gate](objects.md#gates)'s overlay on groups of traps or
  atoms for a duration.

Operations on the scene as a whole, such as building
[sequences and timelines](tweezers.md), [saving and
exporting](persistence.md), and [camera simulation](camera.md), have their
own pages.
