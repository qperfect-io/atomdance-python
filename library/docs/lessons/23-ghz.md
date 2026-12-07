# 23 · GHZ preparation

The second capstone puts the hardware lessons together. Seven atoms, four data
qubits and three ancillas, are shuttled by an AOD between a storage, an
interaction and a measurement zone, and a constant-depth circuit prepares a
four-qubit GHZ state.

<div class="atomdance-embed" data-src="lessons/23_ghz.adm.json" data-height="380"></div>

## The code

```python
--8<-- "23_ghz/main.py"
```

## The plan

**1. Lay out the zones.** Three columns of traps, each wrapped in a zone with
`add_zone_from_traps` ([10 · Zones](10-zones.md)). In the interaction zone
each data site sits 1 µm below its ancilla site, close enough to entangle; the
pairs are 2 µm apart so they do not disturb each other.

**2. Give the qubits roles.** `add_role` defines one style for data qubits
and one for ancillas, and `atom.set_role` assigns them. You can tell the two kinds
apart at a glance, and restyle all of them in one call.

**3. Define the gate set.** `add_gate` creates the gate types H, CNOT, M and
X once; `fire_gate` then lights many groups of traps at the same time
([11 · Gates](11-gates.md)). A group of one trap is a single-qubit gate, a
pair is a two-qubit gate. Passing `zone=` also makes the zone glow.

**4. Write the two building blocks.** The protocol is made of two kinds of
step, so the script writes each once:

- `carry` turns the AOD on with tones on the sites to pick up, sweeps an
  L-shaped route through a free lane 1 µm short of the destination column,
  releases and turns the AOD off ([09 · AODs](09-aods.md)). Every atom on a
  tone travels together, so three qubits move for the price of one sweep.
- `fire` starts a gate once everything is in place and holds every lane until
  the pulse is over. A gate belongs to no atom, so without the `barrier` and
  `wait_all` ([05 · Timing](05-timing.md)) it would not be ordered against the
  moves around it.

**5. Run the circuit.** With the blocks in place the protocol reads like the
circuit itself: H on the data qubits; ancillas to the interaction zone; two
CNOT blocks, each bringing three data qubits next to the ancillas and back;
the ancillas to the measurement zone; measure and herald; X corrections.
`seq.mark` names the milestones as events
([17 · Trajectories and events](17-trajectories-and-events.md)), and `herald`
flashes a green ring on each measured ancilla.

**6. Present it.** `set_path_preview(atoms=True)` draws each carried atom's
route as a dashed line while it travels ([15 · Paths](15-paths.md)). The HUD
clock and progress bar ([19 · Gantt chart and HUD](19-gantt-and-hud.md)) show
the time in µs. Press `,` and `.` in the viewer to step through the program
one instruction at a time.

## Try it

1. Herald the middle ancilla as a failure: give it its own `seq.herald` call
   with `success=False`.
2. Restyle every ancilla at once with
   `ancilla_role.set_style(color="#ffffff")`.
3. Add a Gantt chart with one lane per gate and one for the AOD, taking the
   times from `seq.duration(scene)` after each step.

Back to the [lessons index](index.md).
