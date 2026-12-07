# Lesson 05: timing
#
# Every step in a sequence has a start and a duration. Here three tweezers
# carry atoms across at different speeds and start times, then line up and
# come back together.
#
# Run it with:  python examples/05_timing/main.py

from atomdance import ConstantJerk, Scene, Sequence, move_duration

scene = Scene()

# Three rows, each with a loaded trap on the left, an empty trap 12 µm to the
# right, and a tweezer on top of the loaded trap.
tweezers = []
for y in (4.0, 2.0, 0.0):
    scene.add_atom(scene.add_trap(0.0, y))
    scene.add_trap(12.0, y)
    tweezers.append(scene.add_tweezer(0.0, y))
top, middle, bottom = tweezers

scene.fit_to_content(padding=2.0)

# max_velocity is the default peak speed of every move, in µm/s.
seq = Sequence(max_velocity=4.0)

# Each entity has its own lane. Steps on the same tweezer run one after
# another; steps on different tweezers run at the same time. So the three
# pickups all happen at t = 0.
for tw in tweezers:
    seq.pickup(tw)

# The top tweezer moves at the default speed.
seq.move(top, 12.0, 0.0)

# The middle one covers the same distance with a peak speed of 8 µm/s, set
# for this move only, and arrives first.
seq.move(middle, 12.0, 0.0, profile=ConstantJerk(velocity=8.0))

# The bottom one idles for 1 s before it leaves. wait() leaves a gap in one
# lane and does not hold up the others.
seq.wait(bottom, 1.0)
seq.move(bottom, 12.0, 0.0)

# barrier() makes every lane wait for the slowest one, here the bottom
# tweezer. The releases below all happen at the same moment.
seq.barrier()
for tw in tweezers:
    seq.release(tw)

# wait_all() is a barrier followed by a pause: everything holds still for
# 0.5 s, then the empty tweezers go back together.
seq.wait_all(0.5)
for tw in tweezers:
    seq.move(tw, -12.0, 0.0)

# Durations follow from distance and speed, so you can work them out before
# playing. move_duration needs no scene; seq.duration compiles the whole
# sequence against this scene.
print(f"one 12 µm move at 4 µm/s: {move_duration(12.0, ConstantJerk(velocity=4.0)):.2f} s")
print(f"one 12 µm move at 8 µm/s: {move_duration(12.0, ConstantJerk(velocity=8.0)):.2f} s")
print(f"the whole sequence: {seq.duration(scene):.2f} s")

# Durations are in scene seconds. time_scale sets how many scene seconds pass
# per real second during playback: 2.0 plays everything twice as fast without
# changing any duration.
scene.time_scale = 2.0

scene.play(seq, wait=True)
