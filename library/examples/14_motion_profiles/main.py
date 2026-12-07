# Lesson 14: motion profiles
#
# A move has a length and a duration, but also a shape: how the position fills
# the time in between. Four tweezers carry an atom across the same 10 µm gap,
# each with a different profile, so you can compare the shapes side by side.
#
# Run it with:  python examples/14_motion_profiles/main.py

from atomdance import (
    AtomDanceError, ConstantJerk, Linear, MinJerk, Scene, Sequence, Smooth7,
    move_duration,
)

GAP = 10.0  # µm
V = 4.0     # µm/s

# A profile is a shape plus a budget. Here every shape gets the same velocity
# budget: the tweezer never goes faster than 4 µm/s.
profiles = {
    "linear": Linear(v_max=V),
    "constant jerk": ConstantJerk(velocity=V),
    "min jerk": MinJerk(v_max=V),
    "smooth 7": Smooth7(v_max=V),
}

# move_duration needs no scene: it answers how long a move of that length
# takes when it runs as fast as the budget allows. The smoother shapes spend
# longer speeding up and slowing down, so they take longer for the same peak.
for name, profile in profiles.items():
    print(f"{name:>13}: {move_duration(GAP, profile):.2f} s")

scene = Scene()
lanes = []
for i, name in enumerate(profiles):
    y = -2.0 * i
    tw = scene.add_tweezer(0.0, y)
    scene.add_atom(tw)
    scene.add_trap(GAP, y)
    scene.add_text(-4.0, y, text=name)
    lanes.append(tw)
scene.fit_to_content(padding=2.0)

# A pinned duration makes a move take exactly that long. The budget then only
# checks that the pin is reachable. Pinning every lane to the same 6 s makes
# the atoms leave and arrive together, so the only difference left is the
# shape: watch them spread apart mid-way and meet again at the end.
PINNED = 6.0
for profile in profiles.values():
    profile.duration = PINNED  # the same as passing duration= to the constructor

seq = Sequence(max_velocity=V)
for tw, profile in zip(lanes, profiles.values()):
    seq.pickup(tw)
    seq.move(tw, GAP, 0.0, profile=profile)
    seq.release(tw)

# A pin faster than the budget allows is rejected. 10 µm in 1 s needs 10 µm/s,
# above the 4 µm/s budget. The error comes when the sequence is compiled: here
# by duration(), otherwise by play().
too_fast = Sequence().move(lanes[0], GAP, 0.0, profile=Linear(v_max=V, duration=1.0))
try:
    too_fast.duration(scene)
except AtomDanceError as e:
    print(f"rejected: {e}")

# set_default_profile changes the profile of every later move that does not
# name one. Real transport is usually budgeted by acceleration, so the empty
# tweezers go back under an 8 µm/s² limit.
seq.barrier()
seq.set_default_profile(ConstantJerk(acceleration=8.0))
for tw in lanes:
    seq.move(tw, -GAP, 0.0)

print(f"The sequence lasts {seq.duration(scene):.2f} s")

scene.play(seq, wait=True)
