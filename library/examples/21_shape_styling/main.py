# Lesson 21: shape styling
#
# Four atoms sit in an entangling zone drawn as a dashed, rounded outline.
# Each global pulse (H, R, CZ, DD) lights the zone up in the pulse's colour
# and fades it out. The CZ also fires a gate drawn as rings spreading out from
# each atom, and an AOD above the zone draws lines along its tones while it
# sweeps.
#
# Run it with:  python examples/21_shape_styling/main.py
#
# Fonts: set RAJDHANI_FONT and JETBRAINS_MONO_FONT to .ttf/.otf files to use
# them for the zone label and the qubit names. Without them the labels use the
# bundled Inter.

import os

from atomdance import Anchor, GateAnimation, Scene, Sequence, register_font


def font_from_env(var, family):
    """Register the font file named by $var and return its family name.

    Returns None, which selects the bundled Inter, when the variable is unset.
    A text shape names its font by family (the name stored in the file), not
    by file name, so the family is passed in alongside.
    """
    path = os.environ.get(var)
    if not path:
        return None
    register_font(path)
    return family


ZONE_FONT = font_from_env("RAJDHANI_FONT", "Rajdhani")
SITE_FONT = font_from_env("JETBRAINS_MONO_FONT", "JetBrains Mono")

scene = Scene()

XS = [0.0, 3.0, 8.0, 11.0]

# The entangling zone: a faint fill, a white stroke dashed 0.8 on, 0.4 off,
# and corners rounded with a 1 µm radius. It rests at opacity 0.3; the pulses
# below light it up.
zone = scene.add_rect(-2.0, -2.5, 13.0, 2.5,
                      fill=(1, 1, 1, 0.08), stroke="#ffffff", stroke_width=0.15,
                      opacity=0.3, corner_radius=1.0, dash=0.8, gap=0.4)

# weight is CSS-style: 400 is regular, 600 semi-bold, 700 bold.
scene.add_text(-2.0, 3.2, text="ENTANGLING", anchor=Anchor.BOTTOM_LEFT,
               scale=0.9, font=ZONE_FONT, weight=600)

# One atom per site, each named in a monospaced font.
traps = [scene.add_trap(x, 0.0) for x in XS]
for i, x in enumerate(XS):
    scene.add_atom(x, 0.0)
    scene.add_text(x, -1.4, text=f"q{i}", scale=0.5, font=SITE_FONT)

# An AOD parked above the zone. Tone lines run across the whole view along
# each x and y tone, so a sweep reads as the deflector addressing new columns.
aod = scene.add_aod([0.0, 3.0], [7.0], color="#ff5c5c")
aod.set_tone_lines(True)

# The CZ draws rings that spread out from each target, up to 50 % of the
# outline's size, instead of a still outline.
cz = scene.add_gate("CZ", color="#d291ff")
cz.set_animation(GateAnimation.RIPPLE, 0.5)

scene.fit_to_content(padding=4.0)

seq = Sequence(max_velocity=8.0)

PULSE = 1.0
for name, color in [("H", "#3fa7f5"), ("R", "#ffb347"), ("CZ", "#d291ff"), ("DD", "#7ee081")]:
    # A flash is an instant change followed by a timed one: snap the zone to
    # the pulse colour at full opacity, then fade back over the pulse. Shapes
    # take animate_color and animate_opacity just like atoms.
    seq.animate_color(zone, color)
    seq.animate_opacity(zone, 1.0)
    seq.animate_opacity(zone, 0.3, duration=PULSE)
    if name == "CZ":
        seq.fire_gate(cz, [traps[0:2], traps[2:4]], duration=PULSE)
    if name == "DD":
        # The AOD columns slide over the second pair during the DD pulse.
        seq.sweep_x(aod, [8.0, 8.0], PULSE)
    # Every lane waits for the slowest one, then all rest 0.3 before the next
    # pulse, so the pulses, the gate and the sweep stay in step.
    seq.wait_all(0.3)

print(f"The schedule takes {seq.duration(scene):.2f} s")

scene.play(seq, wait=True)
