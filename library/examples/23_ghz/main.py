# Lesson 23: GHZ preparation (capstone)
#
# A constant-depth GHZ preparation on 7 atoms: 4 data qubits and 3 ancillas,
# staged across a storage, an interaction and a measurement zone. One AOD
# shuttles groups of atoms between the zones, and gates fire on the traps they
# sit in. The ancillas are measured and heralded, and corrections finish the
# state.
#
# Run it with:  python examples/23_ghz/main.py

from atomdance import HudCorner, MarkerShape, Scene, Sequence

scene = Scene()

# Layout: three columns, 6 µm apart.
STORE_X, INTER_X, MEAS_X = -6.0, 0.0, 6.0

# Storage: the 7 qubits stacked 2 apart. Data qubits sit on the even indices
# 0, 2, 4, 6 and ancillas on the odd ones 1, 3, 5.
store_y = [(i - 3) * 2.0 for i in range(7)]
store = [scene.add_trap(STORE_X, y) for y in store_y]

# Interaction: three vertical pairs. Each data site sits 1 below its ancilla
# site, close enough to entangle; the pairs are 2 apart.
anc_slot_y = [-2.5, 0.5, 3.5]
data_slot_y = [-3.5, -0.5, 2.5]
inter_anc = [scene.add_trap(INTER_X, y) for y in anc_slot_y]
inter_data = [scene.add_trap(INTER_X, y) for y in data_slot_y]

# Measurement: one site per ancilla.
meas_y = [-2.0, 0.0, 2.0]
meas = [scene.add_trap(MEAS_X, y) for y in meas_y]

scene.add_zone_from_traps(store, name="storage", color="#4a7bd8")
interaction = scene.add_zone_from_traps(inter_anc + inter_data, name="interaction", color="#9b5de5")
scene.add_zone_from_traps(meas, name="measurement", color="#2bb58a")

# Roles: one style per kind of qubit. Restyling a role restyles every atom
# that has it.
data_role = scene.add_role("data", color="#f2a900")
ancilla_role = scene.add_role("ancilla", color="#8a8fa3", shape=MarkerShape.SQUARE)
atoms = []
for i, y in enumerate(store_y):
    atom = scene.add_atom(STORE_X, y)
    atom.set_role(data_role if i % 2 == 0 else ancilla_role)
    atoms.append(atom)

# The machine's gate set. Each gate's colour tints its outline, its light
# pulse and its name.
h_gate = scene.add_gate("H", color="#3fa7f5")
cnot_gate = scene.add_gate("CNOT", color="#d291ff")
meas_gate = scene.add_gate("M", color="#2bb58a")
x_gate = scene.add_gate("X", color="#ef476f")

# HUD: the time in µs and a progress bar.
scene.time_unit = ("µs", 1.0)
scene.set_hud_clock(corner=HudCorner.TOP_LEFT, show_total=True)
scene.set_hud_progress()

# While the AOD carries a group, draw each atom's whole route ahead of it.
scene.set_path_preview(atoms=True)

# One AOD carries every group. It starts with no tones and switched off; each
# carry turns it on with tones on the sites to pick up.
aod = scene.add_aod([], [], color="#ff5c5c")
aod.set_enabled(False)

scene.fit_to_content(padding=2.0)

seq = Sequence(max_velocity=8.0)


def carry(x0, ys, x1, target_ys):
    """Carry the atoms at (x0, ys) to (x1, target_ys) with the AOD.

    The route is L-shaped so atoms never cross a trap column: sweep x to a
    lane 1 µm before the destination, change y there, then step into the
    column. The barriers around it make each carry one step of the protocol.
    """
    seq.barrier()
    seq.turn_on(aod, [x0], ys)
    # Grab the atom on each tone. The tolerance stays under the 1 µm gap to
    # the nearest other site, so only on-tone atoms are caught.
    seq.aod_pickup(aod, 0.5)
    lane = x1 - (1.0 if x1 > x0 else -1.0)
    seq.sweep_x(aod, [lane - x0], 1.0)
    dys = [b - a for a, b in zip(ys, target_ys)]
    if any(abs(d) > 1e-6 for d in dys):
        seq.sweep_y(aod, dys, 0.5)
    seq.sweep_x(aod, [x1 - lane], 0.5)
    seq.aod_release(aod)
    seq.turn_off(aod)
    seq.barrier()


def fire(gate, groups, duration, zone=None):
    """Fire a gate on groups of traps, then hold until it ends.

    A gate fire belongs to no atom, so it does not advance any lane by itself.
    The barrier starts it once everything is in place; wait_all holds every
    lane until the pulse is over, plus a short pause.
    """
    seq.barrier()
    seq.fire_gate(gate, groups, zone=zone, duration=duration)
    seq.wait_all(0.1)


def singles(traps, indices):
    """One group per trap, for a single-qubit gate."""
    return [[traps[i]] for i in indices]


# Each CNOT pairs a data site with the ancilla site just above it.
cnot_pairs = [[inter_data[j], inter_anc[j]] for j in range(3)]
store_anc_y = [store_y[1], store_y[3], store_y[5]]
data1_y = [store_y[0], store_y[2], store_y[4]]  # qubits 0, 2, 4
data2_y = [store_y[2], store_y[4], store_y[6]]  # qubits 2, 4, 6

# 1. H on every data qubit, in storage. A marker names the step and is
#    reported as an event when playback crosses it (lesson 17).
fire(h_gate, singles(store, [0, 2, 4, 6]), 0.7)
seq.mark("H on data qubits")

# 2. The ancillas move to the interaction zone and stay there.
carry(STORE_X, store_anc_y, INTER_X, anc_slot_y)

# 3. CNOT block 1: data qubits 0, 2, 4 join the ancillas, entangle, go back.
#    Passing the zone makes the whole interaction zone glow during the pulse.
carry(STORE_X, data1_y, INTER_X, data_slot_y)
fire(cnot_gate, cnot_pairs, 1.0, zone=interaction)
seq.mark("CNOT block 1")
carry(INTER_X, data_slot_y, STORE_X, data1_y)

# 4. CNOT block 2: the same with data qubits 2, 4, 6.
carry(STORE_X, data2_y, INTER_X, data_slot_y)
fire(cnot_gate, cnot_pairs, 1.0, zone=interaction)
seq.mark("CNOT block 2")
carry(INTER_X, data_slot_y, STORE_X, data2_y)

# 5. Measure the ancillas, then herald the outcome: a green ring on each one,
#    and a measurement event per atom.
carry(INTER_X, anc_slot_y, MEAS_X, meas_y)
fire(meas_gate, singles(meas, [0, 1, 2]), 0.7)
seq.herald([atoms[1], atoms[3], atoms[5]], success=True, duration=0.6)

# 6. The corrections, here an X on every data qubit, then the data qubits
#    turn green: the GHZ state is ready.
fire(x_gate, singles(store, [0, 2, 4, 6]), 0.6)
for i in [0, 2, 4, 6]:
    seq.animate_color(atoms[i], "#2ec27e", duration=0.4)
seq.mark("GHZ ready")

print(f"The circuit takes {seq.duration(scene):.2f} µs")

scene.play(seq, wait=True)
