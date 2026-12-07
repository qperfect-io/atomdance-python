# 21 · Shape styling

Shapes can be dashed, rounded, written in any font, and animated in a sequence
like atoms. In this lesson a zone flashes on every global pulse, a gate draws
spreading rings, and an AOD shows its tones as lines across the view.

<div class="atomdance-embed" data-src="lessons/21_shape_styling.adm.json" data-height="240"></div>

## The code

```python
--8<-- "21_shape_styling/main.py"
```

## What happens

- **`add_rect(..., fill=..., stroke=..., stroke_width=...)`** draws a
  rectangle with a separate fill and outline. **`corner_radius`** rounds the
  corners, in µm. **`dash`** and **`gap`** dash the outline: `dash` µm drawn,
  `gap` µm skipped. A dash needs a stroke; on an existing shape use
  `shape.set_dash(dash, gap)` and `shape.set_corner_radius(r)`.
- **`seq.animate_color(shape, ...)`** and **`seq.animate_opacity(shape, ...)`**
  animate a shape just as they animate an atom (lesson 07). A colour change
  keeps the fill's and the stroke's own alpha, so a faint fill stays faint.
  With no `duration` the change is instant: an instant change followed by a
  timed one makes a flash.
- **Fonts.** `add_text(..., font=..., weight=...)` picks the typeface by
  family name, and `weight` is CSS-style (400 regular, 700 bold). The bundled
  font is Inter; **`register_font(path)`** loads any `.ttf` or `.otf` file
  for every scene in the process. `shape.set_font(family, weight)` changes an
  existing label.
- **`aod.set_tone_lines(True)`** draws a faint line across the view along
  each AOD tone. The lines follow the tones through sweeps, so you see which
  rows and columns the AOD addresses.
- **`gate.set_animation(GateAnimation.RIPPLE, 0.5)`** sets how this gate's
  outline moves while it fires. The amplitude is a fraction of the outline's
  size.

    | `GateAnimation` | Outline while firing |
    |---|---|
    | `NONE` | still (the default in every theme) |
    | `GROW` | starts small and eases out to full size |
    | `BOUNCE` | hops up and lands back, in three shrinking bounces |
    | `PULSE` | swells and shrinks twice |
    | `RIPPLE` | replaces the outline with a ring on each target that grows and fades |

    `scene.set_gate_animation(kind, amplitude)` sets it for every gate at once.

!!! note
    A saved document names fonts by family but does not contain the font
    files. The player above draws every label in Inter.

## Try it

1. Change `corner_radius` to `2.5` to turn the zone into a stadium, and set
   `dash` to `0.2` for a dotted line.
2. Make the H pulse flash the atoms' colour too, with `seq.animate_color` on
   each atom.
3. Try `GateAnimation.PULSE` with an amplitude of `0.3`.

Next: [22 · BEAGLE](22-beagle.md) is the first capstone: six tweezers writing
a word.
