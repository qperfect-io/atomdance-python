# Lesson 10: zones
#
# A zone names a region of the machine: where atoms are stored, entangled or
# read out. Here three zones share one plane, an AOD carries a row of atoms
# from storage into the entangling zone, and the scene counts the atoms in
# each zone before and after.
#
# Run it with:  python examples/10_zones/main.py

from atomdance import Scene, Sequence, ZoneRole

scene = Scene()

# Storage: a 3x2 grid of traps, every one loaded. create_trap_grid returns
# the handles row by row, so the first three are the bottom row.
storage_traps = scene.create_trap_grid(cols=3, rows=2, spacing=2.0, origin=(0.0, 0.0))
for trap in storage_traps:
    scene.add_atom(trap)

# add_zone_from_traps wraps traps you already have. The zone draws a padded
# outline with its name above it, and tints its traps with its colour.
storage = scene.add_zone_from_traps(storage_traps, name="storage", color="#4a7bd8")

# add_zone_grid makes its own cols x rows grid of traps over a rectangle.
# Use it when you only need the zone, not the trap handles.
entangling = scene.add_zone_grid((10.0, 0.0), (14.0, 0.0), 3, 1,
                                 name="entangling", color="#9b5de5")
readout = scene.add_zone_grid((10.0, 6.0), (14.0, 6.0), 3, 1,
                              name="readout", color="#2bb58a")

# A role says what a zone is for. It is a tag for your code and for tools
# that read the scene; the renderer draws every zone the same way.
storage.role = ZoneRole.STORAGE
entangling.role = ZoneRole.ENTANGLING
readout.role = ZoneRole.READOUT

aod = scene.add_aod([], [])
aod.set_enabled(False)

scene.fit_to_content(padding=2.0)

# Carry the bottom storage row to the entangling zone. The row first lifts
# into the gap between the storage rows, so it never passes over a loaded
# trap, then slides across and drops into place.
seq = Sequence()
seq.turn_on(aod, [0.0, 2.0, 4.0], [0.0], duration=0.3)
seq.aod_pickup(aod)
seq.sweep_y(aod, [1.0], 0.6)
seq.sweep_x(aod, [10.0, 10.0, 10.0], 2.0)
seq.sweep_y(aod, [-1.0], 0.6)
seq.aod_release(aod)
seq.turn_off(aod, duration=0.3)

# Append the sequence so the scene has a timeline to look at, without
# opening a window yet.
scene.append(seq)

# atoms_inside() lists the atoms whose centre lies in the zone's outline, at
# the current cursor. It looks at positions, not at which traps the zone
# owns, so it counts carried and untrapped atoms too.
for when, t in [("before", 0.0), ("after", scene.timeline_duration)]:
    scene.seek(t)
    counts = ", ".join(f"{z.name} {len(z.atoms_inside())}"
                       for z in (storage, entangling, readout))
    print(f"{when}: {counts}")

# Rewind and watch the move.
scene.seek(0.0)
scene.show().wait()
