# 22 · BEAGLE

The first capstone. Six tweezers take 69 atoms out of a storage zone and write
"BEAGLE" in a text zone, all at once. Nothing here is new API: the lesson is
about planning many parallel moves so that they never get in each other's way.

<div class="atomdance-embed" data-src="lessons/22_beagle.adm.json" data-height="260"></div>

## The code

```python
--8<-- "22_beagle/main.py"
```

## The plan

**1. Lay out the zones on one grid.** Storage and text are two trap grids with
the same spacing and the same 30 columns, built with `create_trap_grid` and
outlined with `add_zone_from_traps` ([03 · Layout and camera](03-layout-and-camera.md),
[10 · Zones](10-zones.md)). Because the columns line up, every route is made
of straight horizontal and vertical legs.

**2. Describe the goal as data.** Each letter is a list of `(col, row)` pixels.
The script turns pixels into target traps with `text[row * COLS + col]`, the
row-by-row order `create_trap_grid` returns.

**3. Split the work so tweezers never meet.** Letter *i* owns a band of five
columns. Its tweezer takes atoms only from the storage columns under the
letter and places them only inside the letter. The bands do not overlap, so
the six tweezers never cross paths and never wait for one another. This is the
main design decision: a good split removes the need for any synchronisation.

**4. Route through the lanes between traps.** Traps sit on the grid; the lines
half a step off it are free. `route` steps sideways into a column lane, runs
along it to the row lane under the target, crosses over, and steps into the
target. `back` brings the empty tweezer to its next atom the same way. No atom
ever flies over an occupied or empty trap.

**5. Let the lanes run in parallel.** Steps on one tweezer run one after
another; steps on different tweezers run side by side
([06 · Many tweezers](06-many-tweezers.md)). So the script simply writes each
tweezer's whole job in turn: `pickup`, `route`, `release`, `back`, repeated
([04 · Your first move](04-first-move.md)). The sequence ends when the busiest
tweezer, the one writing the 13-pixel B, is done.

**6. Shape the motion.** Every trip is a chain of short legs, so the profile
matters: `MinJerk` starts and stops each leg smoothly
([14 · Motion profiles](14-motion-profiles.md)). `seq.duration(scene)` reports
the length before anything plays ([05 · Timing](05-timing.md)).

## Try it

1. Write your own six-letter word. Add the missing letters to `FONT`.
2. Take sources from the bottom storage row first, and compare the printed
   duration with the top-row-first plan.
3. Give one tweezer two letters and remove another tweezer. Which band split
   keeps the tweezers apart now, and how much longer does it take?

Next: [23 · GHZ preparation](23-ghz.md) runs a full protocol with zones, AOD
transport and gates.
