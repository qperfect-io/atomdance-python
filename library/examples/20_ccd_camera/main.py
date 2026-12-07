# Lesson 20: CCD camera
#
# Instead of circles, draw the image a fluorescence camera would record: each
# atom becomes a diffraction-limited spot of photoelectrons on a pixelated
# sensor, with shot noise and sensor noise. Here a partly loaded array is
# imaged while a tweezer drags one atom along a row, and two atoms sit in a
# second plane above the focus.
#
# Run it with:  python examples/20_ccd_camera/main.py

from atomdance import Scene, Sequence

scene = Scene()

# A 4x4 array, 3 µm apart, with a few sites left empty as after a real
# loading shot. The camera images atoms only.
traps = scene.create_trap_grid(cols=4, rows=4, spacing=3.0, origin=(0.0, 0.0))
empty = {1, 6, 11, 12}
atoms = [scene.add_atom(t) for i, t in enumerate(traps) if i not in empty]

# Two atoms 2 µm above the array. The camera focuses on z = 0, so they come
# out defocused: their light spreads into wider, dimmer spots.
scene.add_atom(1.5, 11.0, 2.0)
scene.add_atom(7.5, 11.0, 2.0)

# A CCD theme switches the scene to camera mode with the default camera
# (⁸⁷Rb at 780 nm, an NA 0.5 objective, a qCMOS sensor at 15x) and matching
# colours. "ccd_emccd" images the same scene through an EMCCD camera.
scene.set_theme("ccd_fluorescence")

# The parameters are physical, so the camera can tell you what it expects.
# set_ccd(...) changes them; ccd_params() reads them back.
params = scene.ccd_params()
print(f"{params.photoelectrons_per_atom:.0f} photoelectrons per atom, "
      f"{params.pixel_size:.2f} µm per pixel")

scene.fit_to_content(padding=2.0)

# A tweezer drags the bottom-left atom right by half a site and back. Watch
# the spot: atoms are never snapped to the pixel grid, so it glides smoothly
# across the pixels while the noise flickers from frame to frame.
tw = scene.add_tweezer(0.0, 0.0)
seq = Sequence(max_velocity=0.5)
seq.pickup(tw)
seq.move(tw, 1.5, 0.0)
seq.move(tw, -1.5, 0.0)
seq.release(tw)

scene.play(seq, wait=True)
