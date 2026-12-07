# Lesson 22: BEAGLE (capstone)
#
# Six tweezers take atoms from a storage zone and write "BEAGLE" in a text
# zone above it, one tweezer per letter, all working at once. The interesting
# part is the plan: which tweezer takes which atom, and which route it flies,
# so that six tweezers can run in parallel without ever crossing a trap or
# each other.
#
# Run it with:  python examples/22_beagle/main.py

from atomdance import MinJerk, Scene, Sequence

scene = Scene()

SP = 1.5        # trap spacing, µm
H = SP / 2      # half a step: the lanes between trap rows and columns
COLS = 30       # both grids are 30 columns wide, so their columns line up

# Two zones on one column grid: storage (3 rows) below, text (5 rows) above.
# create_trap_grid returns handles row by row: the trap at (col, row) is
# traps[row * COLS + col], with row 0 at the bottom.
storage = scene.create_trap_grid(cols=COLS, rows=3, spacing=SP, origin=(0.0, 0.0))
text = scene.create_trap_grid(cols=COLS, rows=5, spacing=SP, origin=(0.0, 5 * SP))
scene.add_zone_from_traps(storage, name="Storage")
scene.add_zone_from_traps(text, name="Text", color=(0.8, 0.5, 0.3))

# Fill the storage zone with atoms.
atoms = [scene.add_atom(t) for t in storage]

# Each letter is 4 pixels wide and 5 tall, as (col, row) with row 0 at the
# bottom. Letters sit 5 columns apart: 4 for the glyph and 1 for the space.
FONT = {
    "B": [(0, 0), (1, 0), (2, 0), (0, 1), (3, 1), (0, 2), (1, 2), (2, 2),
          (0, 3), (3, 3), (0, 4), (1, 4), (2, 4)],
    "E": [(0, 0), (1, 0), (2, 0), (3, 0), (0, 1), (0, 2), (1, 2), (2, 2),
          (0, 3), (0, 4), (1, 4), (2, 4), (3, 4)],
    "A": [(0, 0), (3, 0), (0, 1), (3, 1), (0, 2), (1, 2), (2, 2), (3, 2),
          (0, 3), (3, 3), (1, 4), (2, 4)],
    "G": [(1, 0), (2, 0), (0, 1), (3, 1), (0, 2), (2, 2), (3, 2), (0, 3),
          (1, 4), (2, 4)],
    "L": [(0, 0), (1, 0), (2, 0), (3, 0), (0, 1), (0, 2), (0, 3), (0, 4)],
}
WORD = "BEAGLE"
WIDTH = 5


def xy(trap):
    x, y, _ = trap.position
    return x, y


# The plan. Letter i owns the 5-column band from column 5i: its tweezer takes
# atoms only from the storage columns under the letter and places them only in
# the text columns of the letter. Bands never overlap, so the six tweezers
# never meet, and no tweezer needs to wait for another.
jobs = []
for i, ch in enumerate(WORD):
    band = range(i * WIDTH, (i + 1) * WIDTH)
    # Sources: the band's storage sites, top row first, so the trips are short.
    sources = [storage[row * COLS + col] for row in (2, 1, 0) for col in band]
    targets = [text[row * COLS + i * WIDTH + col] for col, row in FONT[ch]]
    jobs.append(list(zip(sources, targets)))

# Each tweezer starts on the first atom it will move.
tweezers = [scene.add_tweezer(*xy(job[0][0])) for job in jobs]

scene.fit_to_content(padding=2.0)


def route(seq, tw, frm, to):
    """Fly tw from site frm to site to without passing over any trap.

    Traps sit on the grid; the lanes half a step off it are free. The route
    steps into the column lane right of frm, runs along it to the row lane
    under the target, crosses to the target's column, and steps up into it.
    """
    (fx, fy), (tx, ty) = xy(frm), xy(to)
    for x, y in [(fx + H, fy), (fx + H, ty - H), (tx, ty - H), (tx, ty)]:
        seq.move_to(tw, x, y)


def back(seq, tw, frm, to):
    """The empty tweezer's way back: the same lanes in the other direction."""
    (fx, fy), (tx, ty) = xy(frm), xy(to)
    for x, y in [(fx, fy - H), (tx + H, fy - H), (tx + H, ty), (tx, ty)]:
        seq.move_to(tw, x, y)


seq = Sequence()
# A minimum-jerk profile limited to 60 µm/s: smooth starts and stops, which
# matter here because every trip is a chain of short legs.
seq.set_default_profile(MinJerk(v_max=60.0))

# Steps on one tweezer run one after another; steps on different tweezers run
# in parallel. So building each tweezer's whole job in turn is enough: the
# six lanes play side by side, and the sequence lasts as long as the longest.
for tw, job in zip(tweezers, jobs):
    for k, (src, dst) in enumerate(job):
        if k > 0:
            back(seq, tw, job[k - 1][1], src)
        seq.pickup(tw)
        route(seq, tw, src, dst)
        seq.release(tw)

used = sum(len(job) for job in jobs)
print(f"{used} atoms moved by {len(tweezers)} tweezers in {seq.duration(scene):.1f} s")

scene.play(seq, wait=True)
