# Lesson 12: groups
#
# A group is a set of atoms, tweezers or other groups that move as one. Here
# three tweezers hold three atoms. Two tweezers form a pair, the pair and the
# third tweezer form a column, and moving either group moves everything in it.
#
# Run it with:  python examples/12_groups/main.py

from atomdance import Scene, Sequence

scene = Scene()

# Three tweezers in a column, each on top of an atom.
tweezers = [scene.add_tweezer(0.0, y) for y in (0.0, 2.0, 4.0)]
for tw in tweezers:
    scene.add_atom(tw)

# A few static traps mark where the atoms end up.
for x, y in [(4.0, -2.0), (4.0, 0.0), (4.0, 4.0)]:
    scene.add_trap(x, y)

scene.fit_to_content(padding=2.0)

# Each tweezer picks up its atom, as in lesson 04.
seq = Sequence()
for tw in tweezers:
    seq.pickup(tw)
scene.append(seq)

# create_group takes atoms, tweezers or groups. The pair holds the bottom two
# tweezers; the column holds the pair and the top tweezer. A group can sit
# inside another group, but never inside itself.
pair = scene.create_group(tweezers[:2])
column = scene.create_group([pair, tweezers[2]])

# Groups are not Sequence steps: you move them with scene calls that add to
# the timeline at the scene's cursor. Seek to the end of the timeline first,
# so each move starts when the previous one has finished.
#
# move_in moves the group by a displacement over a fixed duration. Every
# member rides along: the column carries the pair, the pair carries its
# tweezers, and each tweezer carries the atom it holds.
scene.seek(scene.timeline_duration)
column.move_in((4.0, 0.0), duration=2.0)

# Moving the inner group moves only its own members: the pair steps down
# into the static traps, and the top tweezer stays where it is.
scene.seek(scene.timeline_duration)
pair.move_in((0.0, -2.0), duration=1.0)

# Back in a Sequence, release the atoms into the traps. A sequence appended
# to the scene continues from where the groups left everything.
seq = Sequence()
for tw in tweezers:
    seq.release(tw)
    seq.move(tw, -2.0, 0.0)
scene.append(seq)

print(f"The timeline lasts {scene.timeline_duration:.2f} s")

# Rewind and watch.
scene.seek(0.0)
scene.show().wait()
