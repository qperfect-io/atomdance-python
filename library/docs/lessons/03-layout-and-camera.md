# 03 · Layout and camera

Real trap arrays have hundreds of sites. In this lesson you create traps in
bulk, add an axis, a scale bar and grid lines, and set the camera by hand.

<div class="atomdance-embed" data-camera="scene" data-src="lessons/03_layout_and_camera.adm.json" data-height="340"></div>

## The code

```python
--8<-- "03_layout_and_camera/main.py"
```

## What happens

- **`create_trap_grid(cols, rows, spacing, origin)`** places a rectangular
  grid of traps and returns their handles in row-major order: the trap at
  column `c` and row `r` is `traps[r * cols + c]`, with row 0 at the bottom.
  Pass `kind=TrapKind.DYNAMIC` to get a grid of tweezers instead.
- **`create_trap_array(positions)`** creates one trap per `(x, y, z)` position,
  for any layout that is not a grid.
- **`add_grid(origin, cols, rows, spacing)`** draws faint lines. It counts
  cells, not lines, so a grid over 6 trap columns has 5 cells.
- **`add_axis(origin, kind, width, height, spacing)`** draws a measured axis
  from its bottom-left corner, with a tick every `spacing` units.
  `AxisKind.CORNER` draws both axes; `HORIZONTAL` and `VERTICAL` draw one.
- **`add_scale_bar(center, length)`** draws a bar of a known length.
- **`length_scale`** is the number of µm in one world unit. The axis and the
  scale bar use it to print real lengths, picking nm, µm or mm by size.
  Positions stay plain numbers.
- **`set_camera_ortho(center_x, center_y, zoom, rotation)`** sets the 2D
  camera. `zoom` is the number of world units that fit in the window's height,
  so a smaller zoom shows less and looks closer. `rotation` is in radians,
  counter-clockwise.
- **`scene.camera`** returns the current camera as a dict.
  `fit_to_content(padding)` sets the same values for you, framing everything
  in the scene.

## Try it

1. Change `spacing` to `2.0`. The grid, the axis ticks and the checkerboard
   follow, but the readout column and the axis size do not: fix them too.
2. Set `rotation=math.pi / 2` and see how the view turns.
3. Set `scene.length_scale = 1000.0` (one unit is now 1 mm) and read the new
   labels.

Next: [04 · Your first move](04-first-move.md) makes a tweezer carry an atom.
