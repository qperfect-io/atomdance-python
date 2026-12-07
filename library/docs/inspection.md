# Picking and inspection

Tools for reading a scene back: listing and counting entities, finding them at
a point, selecting them, reacting to clicks in the viewer, and checking a
layout for problems. These are queries and do not change the scene (except
selection, which only changes the highlight).

## Listing and counting

```python
from atomdance import Scene

scene = Scene()
scene.create_trap_grid(cols=4, rows=4, spacing=1.0)
for x in (0.0, 1.0, 3.0):
    scene.add_atom(x, 0.0)

for trap in scene.traps():
    print(trap.position, trap.kind)

for atom in scene.atoms():
    print(atom.position, atom.visible)

print(scene.atom_count, scene.trap_count, scene.shape_count)
```

`traps()` and `atoms()` return handles in creation order. Every object type
has a count method: `aod_count()`, `zone_count()`, `gate_count()`,
`group_count()`, `role_count()`, `axis_count()`, `scale_bar_count()`,
`grid_count()`, `waypoint_count()`. `shape_count` includes the shapes that draw axes, zones and
other objects.

## Picking

`pick` finds the entities near a world position, sorted by distance. It
returns `(type, entity, distance)` tuples, where `type` is `"trap"`, `"atom"`
or `"shape"`:

```python
for kind, entity, dist in scene.pick(1.0, 0.0, radius=0.5):
    print(kind, entity, dist)
```

`nearest_atom(x, y)` returns the closest visible atom and its **squared**
distance, and raises `ValueError` when no atom is visible:

```python
atom, dist_sq = scene.nearest_atom(2.2, 0.1)
print(atom.position, dist_sq ** 0.5)
```

To turn a pixel position into world coordinates first, use
`screen_to_world(sx, sy, viewport_w, viewport_h)`.

## Viewer events

The viewer reports clicks and hovers. Poll them from your script while the
window is open:

```python
import time

viewer = scene.show()
while viewer.is_open:
    event = viewer.poll_event()
    if event is None:
        time.sleep(0.02)          # nothing pending: check again shortly
        continue
    if event["kind"] == "entity_clicked":
        print("clicked", event["entity"])
    elif event["kind"] == "background_clicked":
        print("clicked empty space at", event["world_pos"])
```

The kinds are `"entity_clicked"` and `"entity_hovered"` (with an `"entity"`
handle), `"background_clicked"` (with `"world_pos"`) and `"hover_cleared"`.

## Selection

Selection marks traps and atoms with a highlight ring. It is independent of
picking: you choose what goes in the selection.

```python
atom = scene.atoms()[0]
trap = scene.traps()[0]

scene.select(atom)
scene.toggle_select(trap)
print(scene.is_selected(atom))   # True
print(scene.selected)            # list of selected handles
print(scene.selection_count)     # 2
scene.deselect(trap)
scene.clear_selection()
```

Only traps and atoms can be selected. Style the highlight with
`set_selection_style(color=, ring_width=, expansion=)`.

## Validation

These checks catch layout mistakes before rendering. AtomDance does no
physics, so they are geometric checks, not constraints.

```python
# Pairs closer than a tolerance (likely overlapping):
for a, b, dist in scene.overlapping_atoms(tolerance=0.5):
    print("too close:", a, b, dist)

scene.overlapping_traps(tolerance=0.5)

# Entities outside an expected region (min_x, min_y, max_x, max_y):
scene.atoms_outside(0, 0, 10, 10)
scene.traps_outside(0, 0, 10, 10)
```

The overlap checks return `(a, b, distance)` tuples; the `*_outside` checks
return the offending handles.
