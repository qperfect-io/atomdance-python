# 20 · CCD camera

AtomDance can draw a scene as a fluorescence camera would record it, instead
of as circles. In this lesson a partly loaded array is imaged while one atom
moves, with a few atoms out of focus.

<div class="atomdance-embed" data-src="lessons/20_ccd_camera.adm.json" data-height="360"></div>

## The code

```python
--8<-- "20_ccd_camera/main.py"
```

## What happens

- **Camera mode.** Each atom becomes a spot of light spread by the
  objective's point spread function (PSF), integrated over the sensor's
  pixels. Each pixel then gets Poisson shot noise plus the sensor's own noise.
  Traps and tweezers are not imaged: a camera only sees the atoms' light.
- **`set_theme("ccd_fluorescence")`** turns camera mode on with the default
  camera and a matching look. The CCD themes are:

    | Theme | Look |
    |---|---|
    | `ccd_fluorescence` | bright atoms on black, qCMOS sensor |
    | `ccd_fluorescence_on_white` | the same physics on a white page |
    | `ccd_fluorescence_negative` | the frame inverted, dark atoms on white |
    | `ccd_emccd`, `ccd_emccd_on_white`, `ccd_emccd_negative` | the same three looks through an EMCCD camera |

- **`scene.set_ccd(**params)`** sets the camera itself, from the defaults or
  from a `CcdParams`, and **`scene.set_schematic()`** goes back to circles.
  **`ccd_params()`** returns the active parameters, with derived values such
  as `photoelectrons_per_atom` and `pixel_size` (µm per pixel in the atom
  plane).
- **Defocus.** An atom at height `z` is imaged with defocus `z − focus_z`.
  The two upper atoms sit 2 µm above the focus, so their light spreads out.
  `set_ccd(focus_z=2.0)` would bring them into focus and blur the array.
- **No snapping.** The spot follows the atom's exact position, so the moving
  atom glides across pixels instead of jumping between them.

Some parameters worth knowing:

| `set_ccd` keyword | Effect |
|---|---|
| `exposure`, `scattering_rate` | how much light each atom gives: brighter spots, relatively less noise |
| `numerical_aperture`, `wavelength` | spot size (≈ 0.21 λ/NA) and collected light |
| `magnification`, `pixel_pitch` | pixel size in the atom plane |
| `focus_z` | height of the focal plane |
| `aberrations` | Zernike terms Z4–Z11 in waves RMS, e.g. `(0, 0, 0.1, 0, 0.15)` |
| `psf_sigma` | replace the diffraction PSF with a Gaussian of measured width |
| `sensor`, `read_noise`, `em_gain` | `"cmos"` or `"emccd"` and its noise |

[Camera simulation](../camera.md) explains the whole model and how to match a
real experiment.

!!! note
    A saved document keeps whether the scene is in camera mode, through its
    theme, but not the parameters given to `set_ccd`. The player above always
    shows the default camera; run the script to see your own settings.

## Try it

1. Add `scene.set_ccd(aberrations=(0.0, 0.0, 0.0, 0.0, 0.3))` after the theme
   and look at the comet tails of horizontal coma.
2. Lower `exposure` to `0.002` and watch the atoms sink into the noise.
3. Switch to the `"ccd_emccd"` theme and compare the noise.

Next: [21 · Shape styling](21-shape-styling.md) dresses up zones, labels and
gates.
