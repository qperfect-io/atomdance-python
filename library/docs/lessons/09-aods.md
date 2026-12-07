# 09 · AODs

An AOD makes a grid of tweezers from two lists of tones, one per axis, and
moves whole rows and columns at once. In this lesson an AOD lifts a row of four
atoms, spreads them apart and sets them down in a wider row.

<div class="atomdance-embed" data-src="lessons/09_aods.adm.json" data-height="320"></div>

## The code

```python
--8<-- "09_aods/main.py"
```

## What happens

- **`add_aod(x_tones, y_tones)`** adds an AOD. It draws a spot at every
  crossing of an x tone and a y tone, so 4 x tones and 1 y tone give a row of
  4 spots. Tones are offsets from the AOD's `anchor`; with the default anchor
  at the origin they are positions. The spots are drawn, not added as traps:
  there are no per-spot handles.
- **`set_enabled(False)`** makes the AOD start off. **`turn_on(aod, x_tones,
  y_tones, duration=)`** switches it on with fresh tones, and
  **`turn_off(aod, duration=)`** switches it off. A duration fades the spots.
- **`aod_pickup(aod)`** grabs one atom per spot, if one sits within `tol`
  (0.5 µm by default). **`aod_release(aod)`** lets go of all of them.
- **Sweeps** move tones by relative deltas over a duration you choose. The
  atoms held by the AOD ride along. `curve=` shapes the motion
  (`Curve.MIN_JERK`, `Curve.LINEAR`, ...) without changing its duration.
- **`set_tone_lines(True)`** draws a faint line along each tone. It makes
  clear that a sweep moves a whole row or column, not single spots.

| Call | Moves |
|------|-------|
| `sweep_x(aod, deltas, duration)` | each x tone by its own delta (one per x tone) |
| `sweep_y(aod, deltas, duration)` | each y tone by its own delta (one per y tone) |
| `sweep(aod, dx, dy, duration)` | both axes at once, in a straight line; `[]` keeps an axis still |

A delta list must have one entry per tone that is on, or the sequence fails to
compile. An x sweep followed by a y sweep traces an L and takes two
durations; `sweep` takes the diagonal in one.

**Tones must not cross.** If one tone moves past its neighbour, two spots pass
through each other and the atoms they hold collide. AtomDance draws whatever
you ask for, so keeping the tone order is up to you. To travel over a loaded
grid, first move the tones into the gaps between rows or columns, as the
first `sweep_y` does here.

## Try it

1. Add a second y tone at `y = 2` with atoms under it, and carry two rows.
2. Replace the diagonal `sweep` with a `sweep_x` and a `sweep_y`, and compare
   the paths and the duration.
3. Change the spread to `[6.0, 2.0, -2.0, -6.0]` and watch the tones cross.

Next: [10 · Zones](10-zones.md) names the regions of the machine.
