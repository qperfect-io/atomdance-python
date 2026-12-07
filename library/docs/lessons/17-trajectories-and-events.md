# 17 · Trajectories and events

A simulator already knows where every atom is at every instant. In this lesson
you hand AtomDance those samples as a `Trajectory`, play them back, and react
to the events along the way.

<div class="atomdance-embed" data-src="lessons/17_trajectories_and_events.adm.json" data-height="340"></div>

## The code

```python
--8<-- "17_trajectories_and_events/main.py"
```

## What happens

- **`Trajectory`** is a plain document: units, one track of `(times,
  positions)` samples per entity, and events. `to_json` and `from_json`
  convert it, so a simulator can export one and you replay it with
  `scene.play_trajectory(json_string)`.
- **`add_atom_track(atom, times, positions)`** adds the samples for one atom;
  `add_trap_track` does the same for a trap. Both lists must have the same
  length, and numpy arrays work too. A track can name its entity by label
  instead of by handle.
- **`set_units`** records what the numbers mean. `time_us` is how many
  microseconds one time-unit is; the labels are only for display.
- **`play_trajectory`** appends the samples to the timeline. Between samples
  the position is interpolated linearly. No motion profile is applied: the
  samples already carry the shape. Tracks that name no live entity are skipped.
- **`time_scale`** is how many time-units pass per second of playback. The run
  is 120 µs long, so at `30` it plays in 4 s. It is saved with the scene.
- **`enable_trajectories(True)`** draws a fading trail behind each atom as
  playback advances. `clear_trajectories()` removes them.
- **Events.** `add_event` places a marker; `add_measurement` places a
  measurement, optionally on one atom. In a sequence or timeline, `mark` does
  the same.
- **`drain_events()`** returns the events crossed by `advance` since the last
  call, each once, with `time`, `label`, `category` and `target`. `seek` does
  not fire events. This is the hook for mid-circuit readout or logging.

!!! note
    A saved document does not keep the `enable_trajectories` setting, so the player
    above shows no trails. Run the script to see them.

## Try it

1. Lower `n` in `simulate` to 4 and see the straight segments between samples.
2. Set `time_scale` to `10` and check how long the run now takes.
3. Write `traj.to_json()` to a file, read it back with `Trajectory.from_json`,
   and play that instead.

Next: [18 · Camera moves and video](18-video.md) animates the camera and
exports an MP4.
