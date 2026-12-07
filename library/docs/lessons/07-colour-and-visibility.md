# 07 · Colour and visibility

Entities change how they look as well as where they are. In this lesson a
tweezer fades in, carries an atom to a trap that lights up for it and fades
out again, while a spare atom dims and disappears.

<div class="atomdance-embed" data-src="lessons/07_colour_and_visibility.adm.json" data-height="240"></div>

## The code

```python
--8<-- "07_colour_and_visibility/main.py"
```

## What happens

- **`scene.animate_color`, `animate_intensity`, `animate_opacity`** add one
  change to the scene's timeline at the current time, with a `duration` and an
  `easing`. Changes on different entities, or on different properties of one
  entity, overlap freely.
- **Appending after them.** `scene.append(seq)` adds the sequence at the end
  of the timeline, so it starts once the two scene animations are done. The
  scene animations also moved the cursor to their end, t = 1, so the script
  seeks back to 0 before showing: `scene.play(seq)` would start from t = 1
  and skip them.
- **In a sequence**, `seq.animate_color`, `animate_opacity` and
  `animate_intensity` are steps in the entity's lane like any other, and take
  part in `wait` and `barrier`. They change at a constant rate (linear easing);
  a `duration` of 0 makes the change instant.
- **Intensity** is a trap's brightness, from 0 to 1. Opacity is an atom's or a
  shape's transparency, from 0 to 1.
- **`set_visibility(entity, False, fade=...)`** fades the entity out and then
  stops drawing it; `True` fades it back in. A hidden entity is still in the
  scene: seeking back shows it again.
- **`turn_on(tw, x, y, duration=...)`** places a tweezer and switches it on,
  fading it in over the duration. **`turn_off(tw, duration=...)`** fades it out
  and switches it off. A tweezer that is off is not drawn.
- **Positions are physical.** Moves always follow a motion profile, never an
  easing. Easing only shapes colour, opacity, intensity and the camera.

| Easing | Shape |
|--------|-------|
| `Easing.LINEAR` | constant rate |
| `Easing.CUBIC_IN_OUT` | slow start and end (the default) |
| `Easing.CUBIC_IN` | slow start |
| `Easing.CUBIC_OUT` | slow end |
| `Easing.STEP` | jumps at the end |

## Try it

1. Change the amber transition to `Easing.STEP` and watch it jump.
2. Delete the `barrier([tw, atom])` line and see when the atom turns green.
3. Bring the spare atom back at the end with
   `seq.set_visibility(spare, True, fade=1.0)`.

Next: [08 · Saving and exporting](08-saving-and-exporting.md) keeps a scene in
a file and turns any moment of it into an image.
