# 02 · Styling

Every atom and trap draws its colour, size and glow from the scene's theme
unless you set them yourself. In this lesson you override a few of them, add
labels, and switch the theme.

<div class="atomdance-embed" data-src="lessons/02_styling.adm.json" data-height="200"></div>

## The code

```python
--8<-- "02_styling/main.py"
```

## What happens

- **Colours.** Anywhere AtomDance takes a colour you can pass a hex string
  (`"#e8a33d"`, `"#a3e"`, or 8 digits with alpha), an RGB or RGBA tuple with
  components from 0 to 1, a packed integer `0xRRGGBBAA`, or a `Color`.
  `Color` has named presets (`Color.RED`, `Color.BLUE`, `Color.GRAY`, …),
  `with_alpha(a)` for transparency and `lerp(other, t)` to mix two colours.
- **`set_style(...)`** changes only the fields you pass. Atoms take `color`,
  `radius`, `glow`, `opacity`, `shape`, and a border (`border_color` and
  `border_width` together). Traps take `color`, `radius`, `glow`,
  `stroke_width`, `opacity` and `shape`. Every field you leave out keeps
  following the theme.
- **`set_label(text, ...)`** draws text next to an atom or trap. `offset`
  moves it in world units, `scale` sets its size and `color` its colour.
- **`set_theme(name)`** swaps the theme and keeps your overrides: the
  coloured atoms stay coloured, while everything you never styled follows the
  new theme. **`apply_theme(name)`** also clears every override, so all
  entities return to the theme's defaults.
- **`set_background(color)`** sets the background. A theme change replaces
  it, so call it after the theme.
- **`atom.style`** and **`trap.style`** read back the style as drawn, with the
  theme's values filled in for fields you did not set.

## Themes

| Name | Look |
|------|------|
| `dark` | dark background, the default |
| `light` | cream background, darker colours |
| `high_contrast` | vivid colours on pure black |
| `high_contrast_light` | deep colours on pure white |
| `tight_dark`, `tight_light` | like `dark` and `light`, all entities small and the same size, for figures |
| `ccd_fluorescence` | a simulated fluorescence camera image, bright atoms on dark |
| `ccd_fluorescence_on_white` | the same camera image on a white field |
| `ccd_fluorescence_negative` | the camera image with its colours inverted |
| `ccd_emccd`, `ccd_emccd_on_white`, `ccd_emccd_negative` | the three camera looks above with an EMCCD sensor |

Names ignore case, and `-` works in place of `_`. The camera themes are
covered in lesson 20. To build your own theme, read `scene.theme` (a dict),
change the keys you want and pass it back to `set_theme`.

## Try it

1. Replace `set_theme("light")` with `apply_theme("light")` and see which
   styles are lost.
2. Give the traps a different marker with `shape=MarkerShape.SQUARE`
   (import `MarkerShape` from `atomdance`).
3. Start from `scene.theme`, change `"atom_color"` to
   `{"r": 0.9, "g": 0.2, "b": 0.6, "a": 1.0}` and pass it to `set_theme`.
   Only the atoms without their own colour change.

Next: [03 · Layout and camera](03-layout-and-camera.md) places traps in bulk
and frames the view.
