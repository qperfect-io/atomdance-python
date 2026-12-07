# Lesson 04: your first move
#
# A tweezer is a trap that can move. Here one tweezer picks up an atom,
# carries it across, and drops it into an empty trap.
#
# Run it with:  python examples/04_first_move/main.py

from atomdance import Scene, Sequence

scene = Scene()

# Two static traps 8 µm apart: a loaded source and an empty target.
source = scene.add_trap(0.0, 0.0)
target = scene.add_trap(8.0, 0.0)
atom = scene.add_atom(source)

# A tweezer is a dynamic trap: add_tweezer(x, y) is add_trap with
# kind=TrapKind.DYNAMIC. It starts on top of the source trap.
tw = scene.add_tweezer(0.0, 0.0)

scene.fit_to_content(padding=2.0)

# A Sequence describes what happens over time. Nothing moves while you
# build it; it is compiled into the scene's timeline when you play it.
# max_velocity is the default speed limit for moves, in µm per second.
seq = Sequence(max_velocity=4.0)

# pickup(tw) grabs whatever atom sits under the tweezer when the sequence
# reaches this step. From then on the atom rides with the tweezer.
seq.pickup(tw)

# Moves are relative: (8, 0) means "8 µm to the right of where the tweezer
# is now". The duration follows from the distance and the speed limit, and
# the tweezer accelerates and slows down smoothly at each end.
seq.move(tw, 8.0, 0.0)

# release(tw) lets go. The atom stays where the tweezer left it.
seq.release(tw)

# Then the empty tweezer goes back, and the atom stays in the target trap.
seq.move(tw, -8.0, 0.0)

# The duration is known before anything plays.
print(f"The sequence lasts {seq.duration(scene):.2f} s")

# play() appends the sequence to the scene's timeline and opens a window that
# plays it. In the window: Space plays and pauses, the arrow keys seek and
# change the speed, R rewinds.
scene.play(seq, wait=True)
