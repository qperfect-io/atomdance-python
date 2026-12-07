# Lesson 19: Gantt chart and HUD
#
# The animation shows where atoms go. A scheduler thinks in lanes instead:
# what the AOD does, when the Rydberg laser fires, when the camera images. A
# Gantt chart puts that program on screen, with the playback cursor running
# across it. A clock and a progress bar tell you where you are in time.
#
# Run it with:  python examples/19_gantt_and_hud/main.py

from atomdance import ConstantJerk, Gantt, HudCorner, Scene, Sequence, move_duration

scene = Scene()

# Times in this scene are microseconds. The label shows up in the clock.
scene.time_unit = ("µs", 1.0)

# Two atoms in a loading column on the left, two traps in a gate column on
# the right.
load_x, gate_x = 0.0, 8.0
rows = [0.0, 2.0]
for y in rows:
    scene.add_trap(load_x, y)
gate_pair = [scene.add_trap(gate_x, y) for y in rows]
atoms = [scene.add_atom(load_x, y) for y in rows]
scene.fit_to_content(padding=2.0)
cz = scene.add_gate("CZ", color="#b07cff")

# The animation: carry both atoms over, entangle them, bring them back, image.
profile = ConstantJerk(velocity=4.0)
gate_time, image_time = 1.0, 0.8

seq = Sequence()
for a in atoms:
    seq.move(a, gate_x - load_x, 0.0, profile=profile)
seq.barrier()
seq.fire_gate(cz, [gate_pair], duration=gate_time)
seq.barrier()
for a in atoms:
    seq.move(a, load_x - gate_x, 0.0, profile=profile)
seq.herald(atoms, duration=image_time)

# The chart: the same program, as a scheduler would list it. AtomDance does
# not check the chart against the animation and nothing moves because of it,
# so its times are yours to get right. Taking them from move_duration, the
# query the sequence itself uses, keeps the bars in line with the motion.
t_move = move_duration(gate_x - load_x, profile)
t_gate = t_move
t_back = t_gate + gate_time
t_image = t_back + t_move

gantt = Gantt()

# add_lane returns the lane and add_op returns it again, so the operations of
# one lane chain. A description shows when you hover the bar in the viewer.
gantt.add_lane("AOD") \
    .add_op(0, t_move, "to gate", description="Carry both atoms to the gate column") \
    .add_op(t_back, t_image, "home", description="Return both atoms to the loading column")

# Without a fill, a lane takes the next colour of the theme.
gantt.add_lane("Rydberg").add_op(
    t_gate, t_gate + gate_time, "CZ", fill="#b07cff",
    description="Entangling pulse on the pair")

# An instant operation (start == end) still shows as a thin bar.
gantt.add_lane("Camera") \
    .add_op(0, 0, "trigger", description="Start of shot") \
    .add_op(t_image, t_image + image_time, "image", fill="#ffb74d",
            description="Fluorescence image of the loading column")

# set_gantt attaches the chart to the scene; it is saved with it. The viewer
# shows it in a panel under the view (press G to hide it).
scene.set_gantt(gantt)

# The HUD is drawn on top of the scene, in screen space, so it stays put when
# the camera moves. The clock reads "t = 1.23 / 7.80 µs"; the progress bar
# fills along the top edge, since the chart strip below takes the bottom one.
scene.set_hud_clock(corner=HudCorner.TOP_LEFT, show_total=True)
scene.set_hud_progress(top=True)

# The viewer's panel does not end up in images and videos. set_hud_gantt
# draws the chart as a strip inside the frame instead, so exports show it.
scene.set_hud_gantt(height=90.0)

scene.play(seq, wait=True)
