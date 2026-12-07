# Lesson 11: gates
#
# A gate is drawn as a dashed outline around the qubits it acts on, for as
# long as it runs. Here a single-qubit gate fires on a row of trapped atoms,
# an AOD brings a second row down next to them, and a two-qubit gate fires on
# each pair while the AOD still holds its atoms.
#
# Run it with:  python examples/11_gates/main.py

from atomdance import Scene, Sequence

scene = Scene()

XS = [0.0, 6.0, 12.0]

# Bottom row: atoms in static traps, inside an entangling zone.
traps = [scene.add_trap(x, 0.0) for x in XS]
partners = [scene.add_atom(trap) for trap in traps]
zone = scene.add_zone_from_traps(traps, name="entangling", color="#9b5de5")

# Top row: atoms the AOD will carry. They sit in no trap.
carried = [scene.add_atom(x, 8.0) for x in XS]
aod = scene.add_aod([], [])
aod.set_enabled(False)

# add_gate defines a gate type: a name and a colour. It draws nothing until
# you fire it. Define your machine's gate set once and fire it many times.
sx_gate = scene.add_gate("√X", color="#3fa7f5")
cz_gate = scene.add_gate("CZ", color="#d291ff")

scene.fit_to_content(padding=3.0)

seq = Sequence(max_velocity=8.0)

# fire_gate takes a list of groups: each group is one gate instance, and all
# of them run at the same time. One member per group for a single-qubit gate.
# Here each member is a trap: the outline is drawn around the trap.
seq.fire_gate(sx_gate, [[t] for t in traps], duration=1.0)

# A gate moves no atom, so nothing else waits for it. wait_all holds every
# entity until the gate is done, plus a short pause.
seq.wait_all(0.2)

# Carry the top row down until each atom sits 2 µm above its partner.
seq.turn_on(aod, XS, [8.0], duration=0.3)
seq.aod_pickup(aod)
seq.sweep_y(aod, [-6.0], 1.5)
seq.wait_all(0.2)

# A CZ on each pair. The carried atoms are in no trap, so the groups name the
# atoms themselves, and the outlines follow them. zone= also lights up the
# zone while the gate runs.
seq.fire_gate(cz_gate, [[c, p] for c, p in zip(carried, partners)],
              zone=zone, duration=1.0)
seq.wait_all(0.2)

# A group may mix a trap and an atom: the middle trap and the atom above it.
seq.fire_gate(cz_gate, [[traps[1], carried[1]]], duration=1.0)
seq.wait_all(0.2)

# Carry the top row back up and let go.
seq.sweep_y(aod, [6.0], 1.5)
seq.aod_release(aod)
seq.turn_off(aod, duration=0.3)

print(f"The sequence lasts {seq.duration(scene):.2f} s")

scene.play(seq, wait=True)
