# 15 · Paths

A move rests at both ends, so a chain of moves stops at every corner. In this
lesson `move_path` goes through the corners without stopping, and a dashed
preview shows where each atom is heading.

<div class="atomdance-embed" data-src="lessons/15_paths.adm.json" data-height="360" data-camera="scene"></div>

## The code

```python
--8<-- "15_paths/main.py"
```

## What happens

- **Chained moves** each start and end at rest. The first atom slows to a stop
  at every corner of the zigzag.
- **`move_path(entity, waypoints)`** uses one profile for the whole polyline.
  The speed stays up through the interior waypoints and the atom rests only at
  the last one. The duration depends on the total length, so both atoms reach
  the top together.
- **Curves** are just many waypoints. The second atom goes on along a half
  circle sampled at 12 points.
- **`set_path_preview(atoms=True)`** draws, while an atom moves, a dashed line
  along its whole route. The preview is computed from the timeline, so there is
  nothing extra to author, and it is saved with the scene.
- **What counts as one path:** moves on one entity with no gap between them.
  Back-to-back moves, like the chain, make one path. A `wait` or a `teleport`
  ends it, and the next move starts a new one.

| Option | Shows |
|--------|-------|
| `atoms=True` | atoms, including while a tweezer, AOD or group carries them |
| `tweezers=True` | the tweezers' own routes |
| `aods=True` | every spot of a sweeping AOD, loaded or not |
| `color=`, `width=`, `dash=` | the line style; `dash=None` draws a solid line |

## Try it

1. Draw the paths as solid orange lines with
   `set_path_preview(atoms=True, color="#ff9800", dash=None)`.
2. Pass `profile=Linear(v_max=3.0)` to the first `move_path` and see the atom
   take the corners at full speed.
3. Carry the second atom with a tweezer and show `tweezers=True` instead.

Next: [16 · The timeline](16-timeline.md) builds a schedule by hand.
