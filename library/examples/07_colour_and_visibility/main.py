# Lesson 07: colour and visibility
#
# Besides moving, entities change how they look: colour, opacity, brightness,
# whether they are drawn at all. Here a tweezer fades in, carries an atom to a
# trap that lights up for it, and fades out, while a spare atom fades away.
#
# Run it with:  python examples/07_colour_and_visibility/main.py

from atomdance import Color, Easing, Scene, Sequence

scene = Scene()

source = scene.add_trap(0.0, 0.0)
target = scene.add_trap(8.0, 0.0)
atom = scene.add_atom(source)

# A spare atom off to the side, which we will dim and then hide.
spare = scene.add_atom(scene.add_trap(4.0, 2.5))

# The tweezer exists from the start but is hidden until it is turned on.
tw = scene.add_tweezer(0.0, 0.0)
tw.set_visibility(False)

scene.fit_to_content(padding=2.0)

# Scene.animate_* add one change at the current time, here t = 0, with an
# easing that shapes how the value goes from old to new. The atom turns amber
# over 1 s, and at the same time the target trap dims to 30 %. Easing is for
# looks only (colour, opacity, intensity, camera): positions always follow
# a physical motion profile, as in lesson 04.
scene.animate_color(atom, "#e8a33d", duration=1.0, easing=Easing.CUBIC_IN_OUT)
scene.animate_intensity(target, 0.3, duration=1.0, easing=Easing.LINEAR)

# The sequence plays after those changes, because appending a sequence adds
# it at the end of what the scene already has.
seq = Sequence(max_velocity=4.0)

# turn_on puts the tweezer at a position and switches it on; the duration
# fades it in. turn_off switches it off, with an optional fade out.
seq.turn_on(tw, 0.0, 0.0, duration=0.5)
seq.pickup(tw)
seq.move(tw, 8.0, 0.0)

# The target is another entity, so its steps run in parallel with the
# tweezer's: it brightens back to full while the atom is on its way.
seq.animate_intensity(target, 1.0, duration=2.0)

# animate_opacity fades without hiding: the spare atom stays in the scene,
# drawn at 30 %. set_visibility(..., False, fade=...) fades it all the way
# out and then stops drawing it. The wait holds it at 30 % for a while first.
seq.animate_opacity(spare, 0.3, duration=1.0)
seq.wait(spare, 1.5)
seq.set_visibility(spare, False, fade=1.0)

# The atom has no steps of its own yet, so without this barrier its colour
# change would start with the sequence. barrier([tw, atom]) holds it until
# the tweezer arrives; then it turns green and the tweezer lets go and fades.
seq.barrier([tw, atom])
seq.animate_color(atom, Color.GREEN, duration=0.5)
seq.release(tw)
seq.turn_off(tw, duration=0.5)

# Hold the last frame for a moment before the playback ends.
seq.wait_all(1.0)

# The animate_* calls above moved the scene's cursor to t = 1, the end of
# what they added. Append the sequence, rewind to the start and watch it all.
scene.append(seq)
scene.seek(0.0)
scene.show().wait()
