# Lesson 16: the timeline
#
# A Sequence is a list of steps that AtomDance turns into a schedule. A
# Timeline is that schedule, written by hand: you put each change on an
# entity's track at an absolute start time, for an explicit duration.
#
# Run it with:  python examples/16_timeline/main.py

from atomdance import Color, Curve, Scene, Timeline

scene = Scene()

top = scene.add_atom(0.0, 2.0)
bottom = scene.add_atom(0.0, 0.0)
middle = scene.add_trap(6.0, 0.0)
for x, y in [(0.0, 2.0), (12.0, 3.0), (0.0, 0.0), (12.0, 0.0)]:
    scene.add_trap(x, y)
scene.set_camera_ortho(6.0, 1.0, zoom=8.0)

tl = Timeline()

# Nothing chains in a timeline. Each segment says when it starts, so the
# bottom atom leaves at t = 0.8 because we wrote 0.8, not because it follows
# anything. Moves are relative, and the profile is a shape only (a Curve):
# the duration is given, so there is no speed budget to apply.
tl.move(top, (12.0, 0.0), start=0.0, duration=2.5)
tl.move(bottom, (12.0, 0.0), start=0.8, duration=2.5, profile=Curve.LINEAR)

# Each entity's track has independent channels: motion, colour, opacity,
# intensity, visibility. The top atom changes colour while it moves.
tl.animate_color(top, Color.GREEN, Color.RED, start=0.0, duration=1.0)
tl.animate_color(top, Color.RED, Color.WHITE, start=1.0, duration=1.5)

# A gap between two segments is a wait: the trap brightens, holds at full
# with nothing scheduled, then dims as the bottom atom passes over it.
tl.animate_intensity(middle, 0.3, 1.0, start=0.0, duration=0.8)
tl.animate_intensity(middle, 1.0, 0.3, start=2.1, duration=0.6)

# Within one channel, segments may not overlap: the value at any time must
# be unambiguous. An overlapping insert raises, and the timeline is unchanged.
try:
    tl.move(top, (0.0, 1.0), start=1.0, duration=1.0)
except ValueError:
    end = tl.track_duration(top)
    print(f"overlap rejected; scheduling the leg at t = {end:.2f} instead")
    tl.move(top, (0.0, 1.0), start=end, duration=1.0)

# The camera is a track too: zoom out slowly over the whole run.
tl.zoom_camera(8.0, 12.0, start=0.0, duration=tl.total_duration)

# A timeline answers questions before anything plays.
print(f"bottom atom ends at {tl.track_duration(bottom):.2f} s")
print(f"whole timeline ends at {tl.total_duration:.2f} s")
print(f"top atom segments active in [0.5, 1.5): {tl.ops_count(top, 0.5, 1.5)}")

# append adds the timeline to the end of the scene's schedule, like a
# sequence. It starts no clock: the scene now holds a schedule and a cursor.
scene.append(tl)

# The displayed state is a function of the cursor and nothing else. seek
# jumps anywhere, forward or back, and always gives the same frame for the
# same time.
scene.seek(2.05)
print(f"at t = {scene.cursor:.2f} the bottom atom is at x = {bottom.position[0]:.1f}")

# advance(dt) steps the cursor forward by one playback step, which is what
# the viewer does every frame. Seek back to 0 so the viewer starts there.
scene.advance(0.5)
print(f"at t = {scene.cursor:.2f} the bottom atom is at x = {bottom.position[0]:.1f}")
scene.seek(0.0)

# show() opens the viewer, which moves the cursor for you as it plays.
scene.show().wait()
