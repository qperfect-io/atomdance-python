# Lesson 02: styling
#
# Every atom and trap takes its look from the scene's theme, field by field,
# unless you override that field. Here we colour, size and label a few
# entities, then switch the theme and see which changes survive.
#
# Run it with:  python examples/02_styling/main.py

from atomdance import Color, Scene

scene = Scene()

# A row of five loaded traps.
traps = [scene.add_trap(x, 0.0) for x in range(0, 10, 2)]
atoms = [scene.add_atom(trap) for trap in traps]

# A colour can be written in several ways. Each of these works anywhere
# AtomDance asks for a colour.
atoms[0].set_style(color="#e8a33d")                  # hex string
atoms[1].set_style(color=(0.2, 0.5, 1.0))            # RGB tuple, each 0 to 1
atoms[2].set_style(color=Color.RED)                  # named preset
atoms[3].set_style(color=Color("#a3e").with_alpha(0.5))  # Color object, half transparent

# Size, glow and border are separate fields. The last atom is bigger, has
# no glow, and gets a dark outline.
atoms[4].set_style(radius=0.45, glow=0.0, border_color="#222222", border_width=0.08)

# A label is drawn next to its entity. The offset is in world units.
for i, atom in enumerate(atoms):
    atom.set_label(f"q{i}", color="#333333", scale=0.35, offset=(0.0, -0.9))

# Traps have their own style. Make the middle trap larger and green.
traps[2].set_style(color="#2a9d5c", radius=0.7)

# Swap to the light theme. set_theme keeps every field you set above, so the
# coloured atoms stay coloured; the fields you never touched (the other atoms'
# size and glow, the other traps) follow the new theme.
# apply_theme("light") would also clear your overrides and start fresh.
scene.set_theme("light")

# A theme change also resets the background, so set yours after it.
scene.set_background("#f3f0e8")

scene.fit_to_content(padding=2.0)
scene.show().wait()
