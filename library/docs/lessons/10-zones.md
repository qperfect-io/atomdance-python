# 10 · Zones

A zone names a region of the machine, such as storage, entangling or readout.
In this lesson an AOD carries a row of atoms from one zone to another, and the
scene counts the atoms in each zone before and after.

<div class="atomdance-embed" data-src="lessons/10_zones.adm.json" data-height="300"></div>

## The code

```python
--8<-- "10_zones/main.py"
```

## What happens

- **`add_zone_from_traps(traps, name=, color=)`** wraps traps you already
  have. The zone draws a padded outline with its name and tints its traps.
- **`add_zone_grid(min_xy, max_xy, cols, rows, ...)`** creates a grid of traps
  over a rectangle and a zone around them. Use it when you need the zone but
  not the trap handles.
- **`zone.role`** tags what the zone is for. The renderer draws every role the
  same way; the tag is for your code and for tools that read the scene. Set it
  to `None` to clear it.
- **`zone.atoms_inside()`** lists the visible atoms whose centre lies in the
  zone's outline, at the cursor. It looks at positions, not at the zone's
  traps, so a carried atom counts as soon as it is inside.
- **`scene.append(seq)`** adds the sequence to the timeline without opening a
  window, and **`seek(t)`** moves the cursor. Together they let the script ask
  questions about any moment before it shows the scene.

| `ZoneRole` | Typical use |
|------------|-------------|
| `STORAGE` | atoms waiting between operations |
| `ENTANGLING` | where two-qubit gates run |
| `READOUT` | where atoms are imaged |
| `LOADING` | where atoms are first loaded |

## Try it

1. Carry the top storage row to the readout zone and print the counts again.
2. Print the counts at the middle of the timeline, while the row is between
   zones.
3. Make the storage zone with `add_zone_grid` instead and load its atoms with
   `add_atom(x, y)`.

Next: [11 · Gates](11-gates.md) fires gates on the atoms in a zone.
