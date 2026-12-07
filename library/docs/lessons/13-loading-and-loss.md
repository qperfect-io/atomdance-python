# 13 · Loading and loss

Atoms come and go during an experiment. In this lesson atoms appear in some
traps of a row, a tweezer loses its atom while filling a gap, and two images
herald the result.

<div class="atomdance-embed" data-src="lessons/13_loading_and_loss.adm.json" data-height="200"></div>

## The code

```python
--8<-- "13_loading_and_loss/main.py"
```

## What happens

- **`seq.spawn_atom(x, y, ...)`** adds an atom from that point of the
  sequence on. Before it, the atom does not exist: seeking back removes it. It
  takes the style keywords of `set_atom_style`, a `role=` and a `fade=`, and returns a
  handle the later steps take like any other.
- **`add_role(name, ...)`** defines a named atom style. Give it to atoms with
  `role=` or `atom.set_role(role)`, and restyle every atom that has it in one
  place.
- **`seq.lose(atom)`** drops the atom from whatever carries it, fades it out
  and leaves a ghost, a dashed ring with a cross, where it was lost.
- **`seq.herald(atoms, success=)`** flashes a ring on each atom: green for
  success, red for failure. The colours come from the theme.
- **`seq.despawn(entity, fade=)`** ends an entity from that point on. A
  spawned atom leaves the scene. An atom from `add_atom` is hidden instead,
  and seeking back shows it again.
- **Events.** `lose` and `herald` also record measurement events (`"loss"`,
  `"herald: success"`, `"herald: failure"`). Read them back with
  `scene.drain_events()` as playback crosses them.

| You want | Use |
|----------|-----|
| an atom that exists only for part of the timeline | `spawn_atom` / `despawn` |
| an atom that is always there but sometimes not drawn | `set_visibility` (lesson 07) |
| an atom that disappears because something went wrong | `lose` |

A loss happens at the atom's own point in the sequence. A smart `pickup` does
not move that point forward, because the sequence does not know which atom it
grabs. This lesson uses `bind`, which names the atom. With `pickup`, put a
`wait_all` before `lose`.

## Try it

1. Load all five traps and change the first herald to show one failure.
2. Remove the `lose` and herald success on all three atoms at the end.
3. Spawn the atoms with `spawn_atom(..., label="q0")` and so on, to number
   them.

Next: [14 · Motion profiles](14-motion-profiles.md) shapes how things move.
