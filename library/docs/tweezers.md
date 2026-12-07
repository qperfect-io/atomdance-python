# Tweezers and sequences

This page covers animation: how a scene changes over time. It explains the
timeline model, the `Sequence` you script moves with, carrying atoms with
tweezers, AODs and groups, motion profiles, loss and spawning, and the
hand-built `Timeline`.

## The model

In a neutral-atom machine, atoms sit in static traps. To rearrange them,
movable tweezers pick atoms up, carry them and drop them. AtomDance models
this with:

- **Static traps** (`TrapKind.STATIC`): fixed sites.
- **Tweezers** (`TrapKind.DYNAMIC`): traps that move and carry atoms.
- **AODs**: grids of tweezer spots that move by sweeping their tones.
- **Groups**: ensembles of atoms and tweezers that move as one.

A scene has a **base**, how it looks before anything happens, and a
**timeline** of what happens to it. The frame you see at time `t` is the base
with the timeline applied up to `t`, so seeking backwards and forwards always
shows the same picture for the same time, and never changes the base.

You add to the timeline in three ways:

- a **`Sequence`**: a list of steps (pick up, move, release, wait, ...) that
  AtomDance schedules for you. This is the usual way.
- a **`Timeline`**: segments you place at explicit start times, for full
  control. See [building a timeline by hand](#building-a-timeline-by-hand).
- **timed calls on the scene**: `atom.move_in(...)`, `scene.animate_color(...)`
  and the like add one step at the cursor. See
  [animating without a sequence](#animating-without-a-sequence).

## Building a sequence

A `Sequence` is a recipe. Building it changes nothing in the scene; appending
it to a scene compiles it into the timeline. Steps on the **same entity**
chain: each starts when the previous one finishes. Steps on **different
entities** run in parallel.

```python
from atomdance import Scene, Sequence

scene = Scene()
scene.create_trap_grid(cols=6, rows=6, spacing=1.0)

tw1 = scene.add_tweezer(1.0, 0.0)
tw2 = scene.add_tweezer(3.0, 0.0)
a1 = scene.add_atom(tw1)              # an atom under each tweezer
a2 = scene.add_atom(tw2)

seq = Sequence(max_velocity=5.0)      # default speed limit, µm per second

seq.bind(a1, tw1)                     # tw1 holds a1 from here on
seq.bind(a2, tw2)

seq.move_to(tw1, (1.0, 3.0))          # tw1 carries a1 up to (1, 3)...
seq.move_to(tw2, (3.0, 3.0))          # ...while tw2 carries a2 in parallel

seq.barrier()                         # wait for both moves to finish

seq.move(tw1, 1.0, 0.0)               # by (1, 0): bring the atoms together
seq.move(tw2, -0.5, 0.0)              # by (-0.5, 0)
seq.barrier()

seq.release(tw1)                      # let both atoms go
seq.release(tw2)

print(seq.duration(scene))            # how long it takes, before playing
viewer = scene.play(seq, speed=0.5)   # append, open a window, play at half speed
```

`max_velocity` (default 5) sets the peak speed of every move that does not
name its own [motion profile](#motion-profiles).

See lessons [04 · Your first move](lessons/04-first-move.md) and
[06 · Many tweezers](lessons/06-many-tweezers.md).

### Carrying: bind, pickup and release

`bind(atom, tweezer)` makes the tweezer hold that atom. The atom keeps its
current offset from the tweezer (no snapping) and follows every move of the
tweezer until released. `release(tweezer)` lets go of whatever the tweezer
holds, where it is; `unbind(atom)` releases one atom.

The smart `pickup(tweezer, tol=0.5)` grabs whichever atom is within `tol` of
the tweezer when that step plays, instead of naming one. It is resolved
against live positions, so editing earlier moves changes which atom it grabs.

Carrying composes: a tweezer can be carried by a [group](#groups), and an atom
on that tweezer rides along.

### Moving: by a delta or to a position

There are two animated moves, and they read their coordinates differently:

- `seq.move(entity, dx, dy)` moves **by** `(dx, dy)`, a displacement added to
  wherever the entity is at that point of the sequence. `move_x` and `move_y`
  move along one axis.
- `seq.move_to(entity, x, y)` moves **to** `(x, y)`, an absolute position.

Both take a position as separate numbers or a tuple, work on atoms, traps and
tweezers, and carry any held atom along. `seq.teleport(entity, x, y)` jumps
there instantly.

```python
tw = scene.add_tweezer(3.0, 0.0)

seq = Sequence()
seq.move(tw, 4.0, 0.0)       # by (4, 0): the tweezer is now at (7, 0)
seq.move_to(tw, 3.0, 0.0)    # back to (3, 0)
seq.move(tw, 0.0, 0.0)       # by (0, 0): does not move
seq.teleport(tw, 5.0, 5.0)   # instant jump
```

`move_to` works out the displacement from the entity's position after its
earlier steps. It cannot target an atom whose position is only decided during
playback: one held by an AOD spot, or any atom after a smart `pickup` earlier
in the sequence. `scene.append` raises `AtomDanceError` in that case; use
`move` instead. An atom attached with `bind` is fine.

Moves are physical: the position always follows a motion profile that speeds
up and slows down smoothly, never a visual easing.

### Multi-waypoint paths

`seq.move_path(entity, waypoints)` moves through a list of points as one
smooth path: one speed profile over the whole route, so the entity rests only
at the ends. A chain of `move` calls instead stops at every corner.

```python
seq.move_path(tw, [(4.0, 6.0), (7.0, 6.0), (7.0, 3.0)])   # last point is the destination
```

### Path previews

`scene.set_path_preview` draws a dashed line along the route each selected
entity is moving, read from the timeline. Moves scheduled back to back (lift,
slide, lower) make one path, shown in full from the start of the first move to
the end of the last; a pause or a teleport starts a new one. An atom held by a
tweezer, an AOD or a group follows its carrier's moves.

```python
scene.set_path_preview(atoms=True)                                 # where each atom is going
scene.set_path_preview(tweezers=True, color="#ff9800", dash=None)  # solid tweezer routes
scene.set_path_preview(aods=True)                                  # every spot of a sweeping AOD
scene.set_path_preview()                                           # off
```

The setting is saved with the scene. See lesson
[15 · Paths](lessons/15-paths.md).

### Synchronising: barriers and waits

A barrier makes entities wait for the slowest one before going on:

```python
tw1, tw2, tw3 = (scene.add_tweezer(x, 8.0) for x in (0.0, 2.0, 4.0))

seq = Sequence()
seq.move(tw1, 5.0, 0.0)            # tw1 starts at t = 0
seq.move(tw2, 1.0, 0.0)            # tw2 starts at t = 0 (shorter move)
seq.barrier()                      # everyone waits for tw1
seq.move(tw1, 0.0, 5.0)            # starts after the barrier
```

Pass a list to synchronise a subset; the rest of the scene flows past:

```python
seq.barrier([tw1, tw2])            # tw1 and tw2 wait for each other only
```

Pass two lists for a one-way barrier: the first group waits for the second,
the second does not wait.

```python
seq.barrier([tw1], [tw2, tw3])     # tw1 resumes once tw2 and tw3 arrive
```

`seq.wait(entity, duration)` idles one entity: a gap on its lane, so its next
step starts later. `seq.wait_all(duration)` is a timed barrier: everyone
synchronises, then everyone idles for `duration`.

See lesson [05 · Timing](lessons/05-timing.md).

### Colour, opacity, intensity and visibility

```python
seq.animate_color(a1, "#ff3333")               # instant red
seq.animate_color(a1, "#33ff66", duration=0.3) # fade to green over 0.3
seq.animate_opacity(a1, 0.5, duration=0.3)     # atoms and shapes
seq.animate_intensity(tw1, 0.5, duration=0.3)  # traps and tweezers
seq.set_visibility(a1, False, fade=0.2)        # fade out, then hide
```

`animate_color` and `animate_opacity` also take a shape; a shape's fill and
stroke both change colour, each keeping its own alpha.

A tweezer can be switched on and off: `seq.turn_on(tw, x, y)` teleports it to
`(x, y)` and switches it on, and `seq.turn_off(tw)` switches it off. Pass
`duration=` to fade.

See lesson [07 · Colour and visibility](lessons/07-colour-and-visibility.md).

### Camera

The camera centre, zoom and rotation can be animated from a sequence. Each
has its own lane, so a pan and a zoom with the same duration run together. A
global `barrier()` synchronises the camera lanes with every entity.

```python
from atomdance import Easing

seq.move_camera(5.0, 3.0, duration=1.0)     # pan to (5, 3)
seq.zoom_camera(20.0, duration=1.0)         # zoom out, at the same time
seq.barrier()
seq.rotate_camera(0.5, duration=0.5, easing=Easing.LINEAR)   # radians
```

Camera moves default to `Easing.CUBIC_IN_OUT`. See lesson
[18 · Camera moves and video](lessons/18-video.md).

### Markers

`seq.mark(label)` places an event at the current point of the sequence.
Playback reports it once when it crosses it; see
[events](trajectories.md#events-during-playback).

```python
seq.mark("rearranged")
```

## Groups

A group is an ensemble of atoms, tweezers or other groups that move together.
Create one with `scene.create_group(members)`; it is anchored to its first
member.

```python
from atomdance import Scene

scene = Scene()
tw = scene.add_tweezer(0.0, 0.0)
held = scene.add_atom(tw)
free = scene.add_atom(2.0, 0.0)

g = scene.create_group([tw, free])
g.pickup()                             # each tweezer in the group grabs the atom under it
g.move_in((0.0, 5.0), duration=1.0)    # members, and what they hold, shift up by 5 µm
scene.seek(1.0)
print(g.anchor_position)               # (0.0, 5.0, 0.0)
print(held.position)                   # (0.0, 5.0, 0.0): carried by the tweezer
```

`move_in` moves the whole group by one displacement, from the cursor. Every
member rides it through the same mechanism a tweezer uses to carry an atom, so
carrying is transitive: a tweezer in the group carries the atoms it holds, and
a group nested as a member rides its parent.

- **Membership**: `group.add(member)`, `group.remove_member(member)`,
  `group.set_anchor(member)`. Adding a member that would form a cycle raises
  `AtomDanceError`.
- **Tweezer commands**: `group.turn_on()`, `group.turn_off()` and
  `group.pickup(tol=0.1)` apply to every tweezer in the group.
- **Query / remove**: `scene.group_count()`, `group.anchor_position`,
  `group.remove()` (the members stay).

See lesson [12 · Groups](lessons/12-groups.md) and [`Group`](api.md#group).

## AODs

An `Aod` is a grid of tweezer spots defined by tones: an `anchor` plus lists
of `x_tones` and `y_tones` offsets, with a spot at every crossing
`(anchor + x_tones[i], anchor + y_tones[j])`. It is a drawn overlay: it
creates no trap entities. A **sweep** shifts the tones by per-tone
displacements over an explicit `duration`, shaped by a `Curve`; atoms held on
a spot move with it.

```python
from atomdance import Scene, Sequence, Curve

scene = Scene()
scene.create_trap_grid(cols=8, rows=8, spacing=1.0)

# 4×2 spots: x at 1..4, y at 1 and 2
aod = scene.add_aod([1.0, 2.0, 3.0, 4.0], [1.0, 2.0])
row = [scene.add_atom(x, 1.0) for x in (1.0, 2.0, 3.0, 4.0)]

seq = Sequence()
seq.turn_on(aod, [1.0, 2.0, 3.0, 4.0], [1.0, 2.0])

# Hold each bottom-row atom on its (xi, 0) spot.
for xi, atom in enumerate(row):
    seq.bind_tone(atom, aod, xi, 0)

# Shift every x tone by +1.5 over one time unit; the atoms ride along.
seq.sweep_x(aod, [1.5, 1.5, 1.5, 1.5], duration=1.0, curve=Curve.MIN_JERK)

seq.aod_release(aod)                  # let go of every held atom
seq.turn_off(aod)
scene.append(seq)
```

| Method | Description |
|---|---|
| `scene.add_aod(x_tones, y_tones, anchor=, color=)` | Create an AOD |
| `aod.set_tones(x_tones, y_tones)`, `aod.set_enabled(on)` | Base tones and on/off state |
| `aod.set_color`, `set_style`, `set_visibility`, `set_tone_lines` | Appearance |
| `seq.turn_on(aod, x_tones, y_tones, duration=)` | Turn on with these tones (fade with `duration`) |
| `seq.sweep_x(aod, deltas, duration, curve=)` | Shift the x tones, one delta per tone |
| `seq.sweep_y(aod, deltas, duration, curve=)` | Shift the y tones |
| `seq.sweep(aod, dx, dy, duration, curve=)` | Shift both axes at once, along a straight diagonal |
| `seq.bind_tone(atom, aod, xi, yi)` | Hold an atom on spot `(xi, yi)` |
| `seq.aod_pickup(aod, tol=0.5)` | Smart: grab one atom per occupied spot |
| `seq.aod_release(aod)` | Release every atom the AOD holds |
| `seq.turn_off(aod, duration=)` | Turn off |
| `aod.turn_on_at`, `aod.turn_off_at`, `aod.animate_color`, `aod.visible_at` | The same, at the cursor, outside a sequence |

A sweep needs one delta per live tone on its axis; `sweep` takes an empty list
to keep an axis still. `pickup` and `release` given an AOD route to
`aod_pickup` and `aod_release`.

See lesson [09 · AODs](lessons/09-aods.md).

## Loss and heralding

`lose` marks an atom as lost: it drops off whatever carries it, fades out and
leaves a ghost (a dashed ring with a cross) where it was lost. `herald`
flashes a ring on atoms, green for success and red for failure. Both colours
come from the theme. Each emits measurement events (`"loss"`,
`"herald: success"`, `"herald: failure"`), which you read back with
[`scene.drain_events()`](trajectories.md#events-during-playback).

```python
a, b, c = (scene.add_atom(x, -2.0) for x in (0.0, 2.0, 4.0))
tw = scene.add_tweezer(0.0, -2.0)

seq = Sequence()
seq.bind(a, tw)
seq.move(tw, 10.0, 0.0)
seq.lose(a, fade=0.3)                 # dropped after the move
seq.herald([b], success=True)         # this one made it
seq.herald([c], success=False)        # this one did not
```

A loss happens at the atom's own point in the sequence. A smart `pickup` does
not advance that point (the sequence does not know which atom it grabs), so
put a `wait_all` before losing an atom picked up that way. `scene.lose(atom)`
and `scene.herald(atoms)` do the same at the cursor, outside a sequence.

## Spawning and despawning

`seq.spawn_atom`, `seq.spawn_trap` and `seq.spawn_shape_*` add an entity from
the current point of the sequence on. Unlike `add_atom`, which only
places an atom, they also take style keywords, `label` and `role`, plus `fade`, and return a handle that later
steps take like any other. `seq.despawn` ends any atom, trap or shape from the
current point on: a spawned one leaves the scene, an added one is hidden.

```python
q = seq.spawn_atom(0, 0, label="q0", glow=0.5, fade=0.3)
seq.move(q, (4, 0))
seq.despawn(q, fade=0.3)
```

See [lifetime](elements.md#lifetime) for how `remove`, `set_visibility`,
`lose` and `despawn` differ, and lesson
[13 · Loading and loss](lessons/13-loading-and-loss.md).

## Motion profiles

A move's timing comes from a **`Profile`**: a trajectory *shape* paired with a
*budget* (a velocity, acceleration or jerk ceiling) and an optional pinned
`duration`.

| Profile | Budget | Shape |
|---|---|---|
| `Linear(v_max)` | `v_max` | Constant velocity, abrupt ends |
| `ConstantJerk(velocity= / acceleration= / jerk=)` | exactly one of the three | Smooth S-curve (the default) |
| `MinJerk(v_max)` | `v_max` | Minimum-jerk polynomial |
| `Smooth7(v_max)` | `v_max` | 7th-order smooth polynomial |
| `StaPolynomial(coeffs, v_max)` | `v_max` | Your own polynomial |

A move with no pinned duration runs as fast as its budget allows: the duration
follows from the distance and the shape. At the same peak speed, `Linear` is
fastest (`distance / v`); `ConstantJerk` takes 1.5×, `MinJerk` about 1.9× and
`Smooth7` about 2.2× as long, because they speed up and slow down more
gently. Real atom transport is usually budgeted by acceleration.

```python
from atomdance import ConstantJerk, Linear, MinJerk, move_duration

seq = Sequence()
seq.set_default_profile(MinJerk(v_max=5.0))       # for every move without its own
seq.move(tw, 5.0, 3.0)                            # uses the default

seq.move(tw, 5.0, 3.0, profile=ConstantJerk(acceleration=4.0))  # per move

# A pinned duration: arrive in exactly 3 time units.
seq.move(tw, 5.0, 0.0, profile=Linear(v_max=2.0, duration=3.0))

# How long would an unpinned move take? No scene needed.
print(move_duration(10.0, ConstantJerk(velocity=5.0)))   # 3.0
```

A pinned duration too fast for its budget, such as
`Linear(v_max=1.0, duration=0.1)` over 5 µm, raises `AtomDanceError` when the
sequence is appended or its duration queried.

AOD sweeps and `Timeline` moves take a `Curve` instead of a `Profile`: the
shape only, since their duration is always given explicitly.

See lesson [14 · Motion profiles](lessons/14-motion-profiles.md).

## Playing and stepping

`scene.append(seq)` compiles the sequence onto the end of the scene's
timeline and starts nothing. Sequences chain: each one compiles from where
the previous one ended. `scene.play(seq)` appends, opens the viewer and starts
it; pass `wait=True` to block until the window closes, `view_3d=True` to open
in 3D.

```python
scene.append(seq)                    # extend the schedule
viewer = scene.show()                # watch it
```

Both raise `AtomDanceError` if the sequence fails to compile, for example when
it names an entity that is not in the scene.

### Transport

The viewer owns the playback clock. Steer it through the `Viewer` that `show`
and `play` return:

```python
viewer.pause()
viewer.resume()
viewer.set_speed(2.0)        # twice as fast
viewer.seek(0.5)             # jump to t = 0.5 and pause
print(viewer.is_playing)
```

In the window, Space plays and pauses, ←/→ seek, ↑/↓ change speed and R
rewinds; `,` and `.` (or Page Up / Page Down) step to the previous or next
instruction start.

### Driving the cursor yourself

Without a window, move the scene's cursor yourself. `seek(t)` shows time `t`
silently; `advance(dt)` steps forward as playback does, firing any events it
crosses. Do not advance a scene that a viewer is showing: the viewer already
does.

```python
scene.seek(0.0)
while scene.cursor < scene.timeline_duration:
    scene.advance(1 / 30)                  # one frame at 30 fps

print(scene.timeline_duration, scene.timeline_progress, scene.has_timeline)
```

`scene.next_instruction()` returns the next instruction start after the
cursor (the timeline end after the last one, then `None`);
`scene.prev_instruction()` goes back, and `scene.instruction_starts` lists
them all. Step a program one instruction at a time:

```python
scene.seek(0.0)
while (t := scene.next_instruction()) is not None:
    scene.seek(t)                          # one frame per instruction
    scene.save_png(f"step_{t:.2f}.png")
```

### Ending a timeline

- `scene.reset_playback()` drops the timeline and rewinds to the base.
- `scene.stop()` makes the frame at the cursor the new base and drops the
  timeline.
- `scene.commit()` does the same with the frame at the end of the timeline;
  spawned entities become ordinary ones. Use it to keep a long interactive
  session small.

## Animating without a sequence

The scene and its handles have timed calls that add one step at the cursor,
for quick interactive work:

```python
from atomdance import Easing

atom = scene.add_atom(0.0, 0.0)
atom.move_in(5.0, 5.0, duration=0.5)            # to (5, 5), physical profile
atom.animate_color("#ff3333", duration=0.2)     # colour over 0.2
scene.animate_opacity(atom, 0.5, duration=0.3)
scene.animate_intensity(tw, 0.5, duration=0.3)
scene.move_camera(5.0, 5.0, zoom=3.0, duration=1.0, easing=Easing.CUBIC_OUT)
```

`move_in` goes **to** a position (unlike `Sequence.move`, which goes **by** a
displacement) and follows a constant-jerk profile pinned to `duration`.
Colour, opacity, intensity and camera changes take an `Easing`:

| Easing | Progress |
|---|---|
| `Easing.LINEAR` | Constant rate |
| `Easing.CUBIC_IN_OUT` | Smooth start and end (the default) |
| `Easing.CUBIC_IN` | Smooth start |
| `Easing.CUBIC_OUT` | Smooth end |
| `Easing.STEP` | Jumps at the end |

## Building a timeline by hand

A `Sequence` is a list of steps that AtomDance schedules. A `Timeline` is the
schedule itself, built directly. A sequence chains each step after the
previous one; a timeline is a set of per-entity tracks, each split into
independent channels (motion, colour, opacity, intensity, visibility, and the
camera's centre, zoom and rotation). You place each segment on a channel at an
absolute `start` for an explicit `duration`; nothing chains for you.

```python
from atomdance import Color, Scene, Timeline

scene = Scene()
atom = scene.add_atom(0.0, 0.0)
trap = scene.add_trap(6.0, 0.0)

tl = Timeline()
tl.move(atom, (12.0, 0.0), start=0.0, duration=2.5)                     # motion, relative
tl.animate_color(atom, Color.GREEN, Color.RED, start=0.0, duration=1.0) # colour, same time
tl.animate_intensity(trap, 0.3, 1.0, start=0.5, duration=0.8)           # a trap channel
tl.mark("arrived", at=2.5)                                              # events lane

scene.append(tl)
```

Channels are independent: the atom moves *and* changes colour from `t = 0`.
Each channel holds one value at a time, so inserting a segment that overlaps
another **on the same channel** raises `ValueError`. A gap between segments is
a wait. Like a sequence, an appended timeline goes on the end of the scene's
timeline, so later `append` calls chain.

A timeline move takes a relative `delta` and a shape-only `Curve`
(`profile=Curve.CONSTANT_JERK` by default), since its duration is given.

| Method | Channel |
|---|---|
| `tl.move(entity, delta, start=, duration=, profile=)` | atom or trap motion |
| `tl.animate_color(atom, frm, to, start=, duration=, easing=)` | atom colour |
| `tl.animate_opacity(entity, frm, to, start=, duration=)` | atom or shape opacity |
| `tl.animate_intensity(trap, frm, to, start=, duration=)` | trap intensity |
| `tl.set_visibility(entity, visible, at=)` | instant show or hide |
| `tl.spawn_atom(..., time=)`, `spawn_trap`, `spawn_shape_*`, `despawn(entity, at=)` | entity lifetime |
| `tl.move_camera(frm, to, start=, duration=)` | camera pan |
| `tl.zoom_camera(frm, to, start=, duration=)` | camera zoom |
| `tl.rotate_camera(frm, to, start=, duration=)` | camera rotation |
| `tl.mark(label, at=, category=)` | events lane |

Because a timeline is the schedule itself, you can check it before playing a
frame:

```python
print(tl.total_duration)              # latest end across all tracks and events
print(tl.track_duration(atom))        # when one entity's track ends
print(tl.ops_count(atom, 1.0, 3.0))   # segments of an entity overlapping [1, 3)
```

See lesson [16 · The timeline](lessons/16-timeline.md).
