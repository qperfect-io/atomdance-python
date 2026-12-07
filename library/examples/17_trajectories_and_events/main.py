# Lesson 17: trajectories and events
#
# A simulator already knows where every atom is at every instant. Instead of
# describing the moves again, hand AtomDance the samples as a Trajectory and
# it plays them back. Events mark the moments that matter, such as a readout.
#
# Run it with:  python examples/17_trajectories_and_events/main.py

import math

from atomdance import EventCategory, Scene, Trajectory

scene = Scene()

# Two atoms in a storage row, 4 µm apart. The "simulator" below swaps them
# while lifting them 12 µm into an entangling row.
SPACING = 4.0
a0 = scene.add_atom(0.0, 0.0)
a1 = scene.add_atom(SPACING, 0.0)
for x in (0.0, SPACING):
    scene.add_trap(x, 0.0)
    scene.add_trap(x, 3 * SPACING)
scene.fit_to_content(padding=SPACING)


def simulate(x0, x1, bow, duration=120.0, n=24):
    """Stand-in for simulator output: sampled times (µs) and positions (µm)."""
    times, positions = [], []
    for i in range(n + 1):
        f = i / n
        e = 0.5 - 0.5 * math.cos(math.pi * f)
        times.append(duration * f)
        positions.append((x0 + (x1 - x0) * e + bow * math.sin(math.pi * f),
                          3 * SPACING * e))
    return times, positions


# A Trajectory is a plain document: units, one track of samples per entity,
# and events. It serialises to JSON (to_json / from_json), so a simulator can
# write one and you load it here. Tracks name entities by handle or by label.
traj = Trajectory()
# Times are in µs: one scene time-unit is one microsecond.
traj.set_units(length="µm", time="µs", time_us=1.0)
traj.add_atom_track(a0, *simulate(0.0, SPACING, bow=1.5))
traj.add_atom_track(a1, *simulate(SPACING, 0.0, bow=-1.5))

# Events sit at a time on the timeline. A marker labels a moment; a
# measurement is a marker that means "read out here", optionally on one atom.
traj.add_event(60.0, "halfway")
traj.add_measurement(120.0, "readout", target=a0)

# play_trajectory appends the samples to the scene's timeline. Between
# samples the position is interpolated linearly: the samples already carry
# the shape, so no motion profile is applied.
scene.play_trajectory(traj)

# The run lasts 120 µs. time_scale is how many time-units pass per second of
# playback, so at 30 the run plays in 4 s.
scene.time_scale = 30.0

# Draw a fading trail behind each atom as it plays.
scene.enable_trajectories(True)

# Events fire when playback crosses them, and drain_events() returns each one
# once. Step through the run as a viewer would (advance takes wall-clock
# seconds, scaled by time_scale) and print them as they come.
for _ in range(40):
    scene.advance(0.1)
    for event in scene.drain_events():
        kind = "measurement" if event.category == EventCategory.MEASUREMENT else "marker"
        print(f"t = {event.time:5.1f} µs  {kind}: {event.label}")

# seek does not fire events: it only shows the state at a time.
scene.seek(0.0)
scene.show().wait()
