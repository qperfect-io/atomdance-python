# 01 · Your first scene

A scene holds everything AtomDance draws: traps, atoms, shapes and the camera.
In this lesson you build one and look at it in a window.

<div class="atomdance-embed" data-src="lessons/01_first_scene.adm.json" data-height="240"></div>

## The code

```python
--8<-- "01_first_scene/main.py"
```

## What happens

- **`Scene()`** starts empty. Every later call adds to it or changes it.
- **`add_trap(x, y)`** places a trap and returns a handle. You keep handles in
  ordinary Python variables and lists, and pass them back to the scene to
  change or move what they point to.
- **`add_atom(trap)`** places an atom at the trap's centre. The scene does not
  remember that the atom sits in that trap: AtomDance draws what you tell it,
  and does not simulate physics.
- **Units.** Positions are in world units, and 1 unit is 1 µm by convention.
  The y axis points up.
- **`fit_to_content(padding)`** frames everything in view. Without it the
  camera stays at the origin with its default zoom.
- **`show()`** opens the viewer and returns at once, so your script keeps
  running. **`wait()`** blocks until the window closes.

## Try it

1. Put the atoms in the odd traps instead of the even ones.
2. Add a second row of traps at `y = 2`.
3. Change `padding` and see how the framing changes.

Next: [02 · Styling](02-styling.md) gives the scene colours and labels.
