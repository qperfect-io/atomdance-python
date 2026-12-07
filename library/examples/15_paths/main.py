# Lesson 15: paths
#
# A move rests at both ends, so a chain of moves stops at every corner.
# move_path goes through all its waypoints in one motion and rests only at
# the last one. A dashed path preview shows where each atom is going.
#
# Run it with:  python examples/15_paths/main.py

import math

from atomdance import Scene, Sequence

scene = Scene()

# Four atoms, one per column, each with a label underneath.
names = ["chained", "move_path", "pause", "teleport"]
atoms = []
for i, name in enumerate(names):
    x = 6.0 * i
    atoms.append(scene.add_atom(x, 0.0))
    scene.add_text(x, -1.5, text=name)
chained, flowing, pausing, jumping = atoms
# Frame where the atoms go, not where they start: the zigzag and the arc reach
# y = 10. zoom is the visible height in world units.
scene.set_camera_ortho(10.0, 4.5, zoom=14.0)

# The preview draws, while an entity moves, its whole route from start to end.
# It reads the timeline, so it can be set before or after the moves, and it is
# saved with the scene. Pass tweezers=True or aods=True to show the carriers'
# routes instead.
scene.set_path_preview(atoms=True)

seq = Sequence(max_velocity=3.0)

# The same zigzag for the first two atoms: up, right, up, left.
def zigzag(x0):
    return [(x0, 2.0), (x0 + 2.0, 4.0), (x0, 6.0)]

# Chained moves: each one ends at rest, so the atom stops at every corner.
# They run back to back with no pause between them, so they still make one
# path in the preview.
for x, y in zigzag(0.0):
    seq.move_to(chained, x, y)

# move_path: one profile over the whole polyline. The atom keeps its speed
# through the corners and rests only at the end. Both atoms reach the top at
# the same moment: the duration depends on the total length, not the corners.
seq.move_path(flowing, zigzag(6.0))

# Waypoints can sample a curve. Here the path continues on a half circle.
arc = [(6.0 + 2.0 * math.sin(a), 8.0 - 2.0 * math.cos(a))
       for a in (math.pi * k / 12 for k in range(1, 13))]
seq.move_path(flowing, arc)

# A pause ends a path. The second leg gets its own path when it starts.
seq.move(pausing, 0.0, 3.0)
seq.wait(pausing, 1.0)
seq.move(pausing, 0.0, 3.0)

# A teleport is not a move, so it splits the path too.
seq.move(jumping, 0.0, 3.0)
seq.teleport(jumping, 20.0, 3.0)
seq.move(jumping, 0.0, 3.0)

scene.play(seq, wait=True)
