# Lesson 03: layout and camera
#
# Real arrays have hundreds of sites, so you place traps in bulk. Here we
# build a storage grid and a readout column, add a measuring axis, a scale
# bar and background grid lines, and point the camera at the result.
#
# Run it with:  python examples/03_layout_and_camera/main.py

from atomdance import AxisKind, Scene

scene = Scene()

# Positions are plain numbers. length_scale says how many µm one unit is, so
# the axis and the scale bar can print real lengths. 1.0 is the usual
# convention: 1 unit = 1 µm.
scene.length_scale = 1.0

# A 6 x 4 grid of traps, 3 µm apart, with its bottom-left trap at the origin.
cols, rows, spacing = 6, 4, 3.0
storage = scene.create_trap_grid(cols=cols, rows=rows, spacing=spacing, origin=(0.0, 0.0))

# The grid comes back in row-major order: the trap at (col, row) is
# storage[row * cols + col], with row 0 at the bottom. Load a checkerboard.
for row in range(rows):
    for col in range(cols):
        if (row + col) % 2 == 0:
            scene.add_atom(storage[row * cols + col])

# For any other layout, list the positions and create them in one call.
readout = scene.create_trap_array([(22.0, y, 0.0) for y in (0.0, 4.5, 9.0)])

# Faint lines on the storage lattice, one cell per trap spacing.
scene.add_grid((0.0, 0.0), cols=cols - 1, rows=rows - 1, spacing=spacing)

# A corner axis (an x and a y axis sharing an origin) with a tick every trap
# spacing. Its origin sits one spacing below and left of the first trap, so
# the ticks line up with the trap columns and rows.
scene.add_axis((-spacing, -spacing), kind=AxisKind.CORNER, width=27.0, height=15.0,
               spacing=spacing)

# A scale bar centred at (21, -5.5) marks 5 µm. Its label comes from length_scale.
scene.add_scale_bar((21.0, -5.5), length=5.0)

# fit_to_content() would frame all of this for you. Set the camera yourself
# when you want a specific view: the centre is a world position, zoom is how
# many world units fit in the window's height, and rotation turns the view
# counter-clockwise, in radians.
scene.set_camera_ortho(center_x=11.0, center_y=3.0, zoom=22.0, rotation=0.0)

# scene.camera reads the camera back as a dict.
print(scene.camera)

scene.show().wait()
