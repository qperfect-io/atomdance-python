# 16 · The timeline

A `Sequence` is a list of steps that AtomDance turns into a schedule. A
`Timeline` is that schedule, written by hand: every change has an absolute
start time and an explicit duration.

<div class="atomdance-embed" data-camera="scene" data-src="lessons/16_timeline.adm.json" data-height="260"></div>

## The code

```python
--8<-- "16_timeline/main.py"
```

## What happens

- **Absolute timing.** Each segment carries its own `start` and `duration`.
  Nothing chains: if two things should happen one after the other, you compute
  the times yourself.
- **Tracks and channels.** Each entity has a track, and each track has
  independent channels. The top atom moves and changes colour at the same time
  because motion and colour are separate channels.
- **A gap is a wait.** Between two segments on a channel the value holds. No
  explicit wait is needed.
- **The overlap guard.** Within one channel, segments may not overlap, so the
  value at any time is unambiguous. An overlapping insert raises `ValueError`
  and leaves the timeline unchanged, so you can catch it and reschedule.
- **Moves are relative and physical.** `move` takes a displacement. Its
  `profile` is a `Curve` (shape only), because the duration is fixed: there is
  no budget to apply. Easing applies to colour, opacity, intensity and camera.
- **Queries.** `track_duration(entity)` is when one entity's track ends,
  `total_duration` when the whole timeline ends, and `ops_count(entity, t0, t1)`
  how many of an entity's segments overlap `[t0, t1)`.
- **The camera is a track** with its own `move_camera`, `zoom_camera` and
  `rotate_camera` channels.
- **`scene.append(tl)`** adds the timeline to the end of the scene's schedule,
  exactly like a sequence. It starts no clock.
- **The frame is a function of time.** `seek(t)` shows the state at `t`, going
  forward or back, and never fires events. `advance(dt)` steps forward as the
  viewer does every frame. `cursor` reads the current time.

| Method | Channel |
|--------|---------|
| `move(entity, delta, start=, duration=, profile=)` | atom or trap position |
| `animate_color(atom, frm, to, start=, duration=)` | atom colour |
| `animate_opacity(entity, frm, to, start=, duration=)` | atom or shape opacity |
| `animate_intensity(trap, frm, to, start=, duration=)` | trap intensity |
| `set_visibility(entity, visible, at=)` | instant show or hide |
| `move_camera` / `zoom_camera` / `rotate_camera` | camera |
| `mark(label, at=)` | the events lane |

## Try it

1. Start the bottom atom at `t = 0` and give it `Curve.MIN_JERK`.
2. Add `tl.animate_opacity(bottom, 1.0, 0.0, start=3.0, duration=0.3)` so it
   fades out on arrival.
3. Append the same timeline twice and check that `scene.timeline_duration`
   doubles.

Next: [17 · Trajectories and events](17-trajectories-and-events.md) plays a
simulator's output.
