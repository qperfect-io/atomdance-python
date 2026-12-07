# Lesson 13: loading and loss
#
# Atoms come and go during an experiment: they are loaded into traps, lost in
# transport, and imaged to check which ones are still there. Here atoms
# appear in some traps of a row, a tweezer tries to fill a gap and loses its
# atom on the way, and an image heralds the result.
#
# Run it with:  python examples/13_loading_and_loss/main.py

from atomdance import Scene, Sequence

scene = Scene()

# Five empty traps. No atom exists when the timeline starts.
xs = [0.0, 2.0, 4.0, 6.0, 8.0]
for x in xs:
    scene.add_trap(x, 0.0)

# A role is a named atom style, shared by every atom that has it.
loaded = scene.add_role("loaded", color="#f2a900")

tw = scene.add_tweezer(6.0, 0.0)
scene.fit_to_content(padding=2.0)

seq = Sequence(max_velocity=4.0)
seq.wait_all(0.5)

# Loading is random: say traps 0, 1 and 3 caught an atom. spawn_atom adds an
# atom from this point of the sequence on; before it, the atom does not exist
# at all. It takes the same style options as add_atom, here a role and a
# fade-in. It returns a handle that later steps take like any other.
atoms = [seq.spawn_atom(xs[i], 0.0, role=loaded, fade=0.4) for i in (0, 1, 3)]
seq.wait_all(0.4)

# An image tells which atoms are there. herald flashes a ring on each atom,
# green for success and red for failure, and records a measurement event.
seq.herald(atoms, success=True, duration=0.6)

# The tweezer takes the atom from trap 3 to fill the gap at trap 2. Halfway
# there, the atom is lost: lose drops it from the tweezer, fades it out and
# leaves a ghost where it was. The tweezer goes on alone.
mover = atoms[2]
seq.bind(mover, tw)
seq.move(tw, -1.0, 0.0)
seq.lose(mover)
seq.move(tw, -1.0, 0.0)
seq.barrier()

# A second image finds trap 2 still empty. Herald the failure on the atoms
# that are left: the rearrangement did not give a full row.
seq.herald(atoms[:2], success=False, duration=0.6)
seq.wait_all(0.5)

# End of the shot: the traps switch off and the atoms are gone. despawn
# removes a spawned atom from this point on, so the timeline ends with the
# same empty row it started with.
for atom in atoms[:2]:
    seq.despawn(atom, fade=0.4)

print(f"The sequence lasts {seq.duration(scene):.2f} s")

scene.play(seq, wait=True)
