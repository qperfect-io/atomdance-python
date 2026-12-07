# Lesson 01: your first scene
#
# A scene holds everything AtomDance draws. Here we put a row of traps in it,
# load atoms into some of them, and open a window to look at the result.
#
# Run it with:  python examples/01_first_scene/main.py

from atomdance import Scene

# A Scene starts empty: no traps, no atoms, a dark background.
scene = Scene()

# Positions are in world units, and by convention 1 unit = 1 µm.
# add_trap(x, y) places an optical trap and returns a handle to it.
traps = [scene.add_trap(x, 0.0) for x in range(0, 10, 2)]

# add_atom accepts a position or a trap. Given a trap, the atom is placed
# at the trap's centre. AtomDance does not link the two: the atom is just
# drawn there, and you decide later what moves it.
for trap in traps[::2]:
    scene.add_atom(trap)

# An atom can also sit anywhere, trapped or not.
scene.add_atom(4.0, 3.0)

# Point the camera at everything, with 2 µm of margin on each side.
scene.fit_to_content(padding=2.0)

# show() opens an interactive window and returns at once; wait() blocks until
# you close it. In the window, drag to pan and scroll to zoom.
scene.show().wait()
