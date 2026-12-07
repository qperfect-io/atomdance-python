# 05 · Timing

Every step in a sequence has a start time and a duration. In this lesson three
tweezers move at different speeds and start times, line up, and come back
together.

<div class="atomdance-embed" data-src="lessons/05_timing.adm.json" data-height="220"></div>

## The code

```python
--8<-- "05_timing/main.py"
```

## What happens

- **Lanes.** Each atom and tweezer has its own lane in the sequence. Steps on
  the same entity run one after another; steps on different entities run at
  the same time. Nothing waits for another lane unless you say so.
- **`Sequence(max_velocity=v)`** sets the default peak speed of every move.
- **`profile=ConstantJerk(velocity=v)`** sets the peak speed of one move.
  Lesson 14 covers the other profiles.
- **Duration from distance.** A move speeds up and slows down smoothly, so its
  average speed is below the peak. With the default profile a move of
  distance `d` at peak speed `v` lasts `1.5 · d / v`: 12 µm at 4 µm/s is 4.5 s.
- **`move_duration(distance, profile)`** answers that without a scene.
  **`seq.duration(scene)`** compiles the whole sequence and returns its
  length.
- **`wait(entity, t)`** leaves a gap of `t` seconds in one lane.
- **`barrier()`** makes every lane wait for the slowest one. Pass a list,
  `barrier([a, b])`, to synchronise only those entities.
- **`wait_all(t)`** is a barrier followed by a pause of `t` seconds on every
  lane.
- **`scene.time_scale`** is the number of scene seconds that pass per real
  second during playback. It changes how fast the scene plays, not the
  durations you compute.

## The schedule

| Time (s) | Top | Middle | Bottom |
|----------|-----|--------|--------|
| 0 | pickup, move (4.5 s) | pickup, move (2.25 s) | pickup, wait 1 s |
| 1 | | | move (4.5 s) |
| 5.5 | release | release | release |
| 5.5–6 | pause | pause | pause |
| 6 | move back (4.5 s) | move back (4.5 s) | move back (4.5 s) |
| 10.5 | end | | |

## Try it

1. Remove the `barrier()` and watch each tweezer release its atom as soon as
   it arrives.
2. Replace `seq.wait(bottom, 1.0)` with `seq.wait(bottom, 3.0)` and predict
   the new total before you run it.
3. Make the middle tweezer return at half the default speed. Which lane now
   decides when the sequence ends?

Next: [06 · Many tweezers](06-many-tweezers.md) moves many tweezers at once
without collisions.
