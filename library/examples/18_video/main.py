# Lesson 18: camera moves and video
#
# A tweezer carries an atom from a large "Earth" grid to a small "Moon" grid
# and back. The camera follows: it zooms out for the trip, zooms in and tilts
# on arrival, and returns to where it started. Optionally the whole animation
# is written to an MP4 file.
#
# Run it with:  python examples/18_video/main.py
# Export with:  python examples/18_video/main.py --mp4 earth_moon.mp4

import argparse

from atomdance import Scene, Sequence

# The only option: where to write the video. Without it the script just
# plays the scene in a window.
parser = argparse.ArgumentParser()
parser.add_argument("--mp4", metavar="PATH", help="also export the animation to an MP4 file")
args = parser.parse_args()

scene = Scene()

# Earth: a 3x3 grid on the left. Moon: a 2x2 grid far to the right.
earth = scene.create_trap_grid(cols=3, rows=3, spacing=2.0, origin=(0.0, 0.0))
moon = scene.create_trap_grid(cols=2, rows=2, spacing=2.0, origin=(16.0, 1.0))
scene.add_zone_from_traps(earth, name="Earth", color="#4a7bd8")
scene.add_zone_from_traps(moon, name="Moon", color="#c8c89a")

# The atom starts in Earth's top-left trap, with a tweezer on it.
atom = scene.add_atom(0.0, 4.0)
tw = scene.add_tweezer(0.0, 4.0)

# The camera has three views. zoom is how many µm fit in the screen height,
# so a larger zoom shows more. The scene starts on the Earth view.
EARTH = (2.0, 2.0, 8.0)
SYSTEM = (9.0, 3.0, 16.0)
MOON = (17.0, 2.0, 6.0)
scene.set_camera_ortho(*EARTH)

seq = Sequence(max_velocity=8.0)


def look_at(view, duration, rotation=0.0):
    """Animate the camera to (x, y, zoom) and a rotation in radians.

    Centre, zoom and rotation are separate camera lanes, so the three
    changes run at the same time, in parallel with the tweezer.
    """
    x, y, zoom = view
    seq.move_camera(x, y, duration=duration)
    seq.zoom_camera(zoom, duration=duration)
    seq.rotate_camera(rotation, duration=duration)


seq.pickup(tw)

# Outbound: zoom out to see both grids while the tweezer climbs above the
# traps, crosses, and comes down into Moon's top-left trap. move_to takes
# absolute positions, so each corner of the route reads as a point.
look_at(SYSTEM, 1.5)
for x, y in [(0.0, 6.0), (16.0, 6.0), (16.0, 3.0)]:
    seq.move_to(tw, x, y)

# A barrier waits for every lane, the camera included. Then the camera closes
# in on the Moon and tilts by about 10 degrees while the atom rests.
seq.barrier()
look_at(MOON, 1.5, rotation=0.17)
seq.wait_all(1.0)

# Home: the same route backwards, and the camera back to the Earth view. The
# last frame matches the first, so the animation loops cleanly.
look_at(SYSTEM, 1.5)
for x, y in [(16.0, 6.0), (0.0, 6.0), (0.0, 4.0)]:
    seq.move_to(tw, x, y)
seq.barrier()
look_at(EARTH, 1.5)
seq.release(tw)

print(f"The animation lasts {seq.duration(scene):.2f} s")

if args.mp4:
    # export_video renders the scene's timeline frame by frame, without a
    # window, and pipes the frames to ffmpeg, which must be on your PATH.
    # speed=0.5 plays the animation at half speed, so the file is twice as long.
    scene.append(seq)
    scene.export_video(args.mp4, width=1280, height=720, fps=30, speed=0.5)
    print(f"Saved {args.mp4}")
else:
    scene.play(seq, wait=True)
