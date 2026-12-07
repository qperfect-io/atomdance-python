# Lesson 06: many tweezers
#
# Several tweezers work at once, each in its own lane. Here two of them cross
# paths in a shared corridor, so one gives way to the other, while a third
# runs its own long errand and holds nobody up.
#
# Run it with:  python examples/06_many_tweezers/main.py

from atomdance import ConstantJerk, Scene, Sequence

scene = Scene()

# Three rows of traps. The top and middle rows face each other across an
# empty corridor at y = 2; the bottom row is for an independent job.
for x in [0.0, 2.0, 4.0, 6.0, 8.0]:
    scene.add_trap(x, 4.0)
    scene.add_trap(x, 0.0)
    scene.add_trap(x, -3.0)

# Two loaded traps in the top-left, one in the bottom row, and a tweezer on
# each of them.
for x, y in [(0.0, 4.0), (2.0, 4.0), (0.0, -3.0)]:
    scene.add_atom(x, y)
first = scene.add_tweezer(0.0, 4.0)
second = scene.add_tweezer(2.0, 4.0)
third = scene.add_tweezer(0.0, -3.0)

scene.fit_to_content(padding=2.0)

seq = Sequence(max_velocity=4.0)
for tw in (first, second, third):
    seq.pickup(tw)

# The first tweezer goes to the far end of the middle row, the second to the
# trap next to it. Both step 1 µm to the right (into the gap between columns,
# so they never fly over a trap), drop into the corridor, ride it, and drop
# into their target.
#
# Their paths cross: the first starts on the left and ends on the right. If
# both left at once they would meet in the corridor. The first tweezer has
# right of way and goes straight through.
seq.move(first, 1.0, 0.0)
seq.move(first, 0.0, -2.0)
seq.move(first, 7.0, 0.0)
seq.move(first, 0.0, -2.0)

# The second tweezer steps out at the same time, then waits. wait() leaves a
# gap in its lane only, so it holds back long enough for the first to get
# past and then follows it down the corridor while the first is still moving.
# A barrier could only make it wait until the first had finished.
seq.move(second, 1.0, 0.0)
seq.wait(second, 1.6)
seq.move(second, 0.0, -2.0)
seq.move(second, 3.0, 0.0)
seq.move(second, 0.0, -2.0)

# Meanwhile the third tweezer carries its atom along the bottom row at half
# the speed. Nothing links it to the other two, so it runs in parallel.
seq.move(third, 8.0, 0.0, profile=ConstantJerk(velocity=2.0))

# barrier([a, b]) synchronises only the tweezers you list. The first two
# release together as soon as both have arrived; the third is not part of
# the barrier, so they do not wait for it.
seq.barrier([first, second])
for tw in (first, second):
    seq.release(tw)
    seq.move(tw, 0.0, -1.0)  # step out of the trap, both at once

# The third tweezer finishes on its own.
seq.release(third)

print(f"the whole sequence: {seq.duration(scene):.2f} s")

scene.play(seq, wait=True)
