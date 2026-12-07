# Lesson 09: AODs
#
# An AOD (acousto-optic deflector) makes a whole grid of tweezers from two
# lists of tones, one per axis. Here an AOD lifts a row of four atoms out of
# their traps, spreads them apart and sets them down in a wider row.
#
# Run it with:  python examples/09_aods/main.py

from atomdance import Curve, Scene, Sequence

scene = Scene()

# Source: four loaded traps 2 µm apart. Target: four empty traps 4 µm apart.
source_x = [0.0, 2.0, 4.0, 6.0]
target_x = [-1.0, 3.0, 7.0, 11.0]
for x in source_x:
    scene.add_atom(scene.add_trap(x, 0.0))
for x in target_x:
    scene.add_trap(x, 6.0)

# An AOD draws a spot at every crossing of an x tone and a y tone: four x
# tones and one y tone make a row of four spots. Tones are offsets from the
# AOD's anchor, which defaults to the origin, so here they are positions.
# The AOD starts off; the sequence turns it on.
aod = scene.add_aod(source_x, [0.0])
aod.set_enabled(False)

# Faint lines along each tone show which rows and columns the AOD addresses.
aod.set_tone_lines(True)

scene.fit_to_content(padding=2.0)

seq = Sequence()

# Turn on with the tones right on the atoms, fading in over 0.3 s, then grab
# one atom per spot. From here every sweep carries the atoms with it.
seq.turn_on(aod, source_x, [0.0], duration=0.3)
seq.aod_pickup(aod)

# A sweep moves tones by relative deltas over a fixed duration. sweep_y takes
# one delta per y tone: moving the single y tone lifts the whole row.
seq.sweep_y(aod, [3.0], 1.0)

# sweep_x takes one delta per x tone, so each column moves by its own amount.
# The spots spread about the centre, from 2 µm to 4 µm apart. curve shapes
# the motion; the duration stays the one you give.
seq.sweep_x(aod, [-3.0, -1.0, 1.0, 3.0], 1.5, curve=Curve.MIN_JERK)

# sweep moves both axes at once: one straight diagonal in one duration.
# An empty list keeps that axis still. This step slides the row up and to
# the right, onto the target traps.
seq.sweep(aod, [2.0, 2.0, 2.0, 2.0], [3.0], 1.0)

# Let go of the atoms and fade the AOD out.
seq.aod_release(aod)
seq.turn_off(aod, duration=0.3)

# Tones must keep their order. A delta list that moved tone 0 past tone 1
# would drive two spots through each other, and the atoms they carry would
# collide. AtomDance draws whatever you ask, so keeping the order is your
# job. The spread above is safe: each tone moves right by more than the one
# on its left.

print(f"The sequence lasts {seq.duration(scene):.2f} s")

scene.play(seq, wait=True)
