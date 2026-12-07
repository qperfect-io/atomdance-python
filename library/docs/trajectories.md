# Trajectories

A trajectory is a record of sampled motion over time: per-entity
`(times, positions)` samples that a simulator or controller already produced.
Playing it moves each entity linearly between its samples.

This is the counterpart to a [sequence](tweezers.md). A sequence is something
you *author*: AtomDance works out each move's timing and shape from a motion
profile. A trajectory is something you *import*: the samples already carry the
exact path, so AtomDance only connects them.

## Replaying a simulator path

Build a `Trajectory`, add a track per entity, then play it:

```python
from atomdance import Scene, Trajectory

scene = Scene()
atom = scene.add_atom((0.0, 0.0))

traj = Trajectory()
traj.set_units(length="µm", time="µs", time_us=1.0)   # times below are in µs
traj.add_atom_track(atom, [0.0, 50.0, 100.0], [(0.0, 0.0), (2.0, 1.0), (5.0, 0.0)])
traj.add_measurement(100.0, "readout", target=atom)

scene.play_trajectory(traj)
scene.seek(50.0)
print(atom.position)        # (2.0, 1.0, 0.0)
```

- `add_atom_track(atom, times, positions)` and `add_trap_track(trap, ...)`
  take an entity handle, its integer key, or its label. `times` and
  `positions` must have the same length.
- `add_event(time, label, category=)` and
  `add_measurement(time, label, target=)` annotate the timeline; playback
  reports them as [events](#events-during-playback).
- `set_units` records the length and time unit labels and how many
  microseconds one time unit is. Playing the trajectory sets the scene's
  `time_unit` from it (and its length label when the scene has none).

Tracks that name an entity not in the scene are skipped without an error.

A trajectory serialises to JSON, so a simulator can write one and you replay
it directly:

```python
text = traj.to_json()                       # what a simulator would write
traj = Trajectory.from_json(text)           # and how you read it back
```

`play_trajectory` also takes the JSON string directly. Like `append`, it adds
to the end of the scene's timeline, so calling it twice plays the two
trajectories one after the other.

Simulator times are often in µs, far shorter than a watchable playback. Set
`scene.time_scale` to play many time units per second, for example
`scene.time_scale = 30.0` to play 30 µs per second (see
[units and time](elements.md#units-and-time)).

## Events during playback

Markers (`Sequence.mark`, `Timeline.mark`, `Trajectory.add_event`),
measurements, losses and heralds are events on the timeline. Playback reports
each one once when the cursor crosses it, through `drain_events()`, which
returns the `TimelineEvent`s crossed since the last call. Each has `time`,
`label`, `category` (`EventCategory.MARKER`, `MEASUREMENT` or `CUSTOM`) and an
optional `target` key with its `target_kind`.

`advance` fires the events it crosses; `seek` is a silent scrub and fires
none. Poll `drain_events` each frame to react to markers and measurements:

```python
scene.seek(0.0)
while scene.cursor < scene.timeline_duration:
    scene.advance(1.0)
    for ev in scene.drain_events():
        print(ev.time, ev.label, ev.category.name)   # 100.0 readout MEASUREMENT
```

## Trails

The scene can draw a fading trail behind each atom as the timeline plays, so
the path an atom took stays visible:

```python
scene.enable_trajectories(True)   # record and draw a trail behind each atom
scene.seek(0.0)
for _ in range(100):
    scene.advance(1.0)            # trails grow as playback advances
scene.clear_trajectories()        # remove the trails
```

Trails are drawn only; they cannot be exported as data. To show where an
entity *will* go rather than where it has been, use
[path previews](tweezers.md#path-previews).

See lesson [17 · Trajectories and events](lessons/17-trajectories-and-events.md).
