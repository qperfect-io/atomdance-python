# 12 · Groups

A group is a set of atoms, tweezers or other groups that move together. In this
lesson three tweezers each hold an atom; a group of two sits inside a group of
three, and moving either group moves everything inside it.

<div class="atomdance-embed" data-src="lessons/12_groups.adm.json" data-height="360"></div>

## The code

```python
--8<-- "12_groups/main.py"
```

## What happens

- **`create_group(members)`** groups atoms, tweezers and other groups. A group
  cannot contain itself, directly or through another group.
- **`group.move_in(delta, duration=)`** moves the whole group by a
  displacement over a fixed duration. Every member rides the move.
- **Carrying passes through.** A tweezer in a group carries the atom it holds,
  and a group inside a group rides its parent. Moving `column` moves `pair`,
  which moves its tweezers, which move their atoms.
- **Moving an inner group** moves only its own members. The top tweezer is not
  in `pair`, so it stays put.
- **Groups are moved with scene calls, not `Sequence` steps.** `move_in` adds
  to the timeline at the scene's cursor, so the script seeks to
  `scene.timeline_duration` before each move to start it after the previous
  one. A `Sequence` appended afterwards continues from where the groups left
  everything.
- **`seek(0.0)`** rewinds before `show()`, so the viewer starts at the
  beginning.

| Group method | Does |
|--------------|------|
| `add(member)` / `remove_member(member)` | change the members |
| `move_in(delta, duration=)` | move every member |
| `turn_on()` / `turn_off()` | switch every tweezer in the group |
| `pickup(tol=)` | every tweezer grabs the atom under it |
| `anchor_position` | where the group's anchor is at the cursor |

## Try it

1. Add a free atom, held by no tweezer, to `column` with `column.add(atom)`,
   and check that it moves too.
2. Move `column` once more at the end, after the release, and see which atoms
   follow.
3. Replace the `Sequence` pickups with `column.pickup()` at the start.

Next: [13 · Loading and loss](13-loading-and-loss.md) adds and removes atoms
during playback.
