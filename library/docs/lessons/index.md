# Lessons

The lessons take you from an empty scene to every major feature of AtomDance.
Each one is a short script in `examples/` that you can run, read and change,
plus a page like this one with the same script playing live.

Do them in order. Parts 1 and 2 cover what nearly every user needs: once you
are done with them you can build, animate, save and export any scene. The
later parts are independent, so pick the ones you need.

To run a lesson, install the package (see [Getting started](../getting-started.md))
and run its script from the repository's `library/` directory:

```bash
python examples/01_first_scene/main.py
```

## Part 1 · Scenes

| Lesson | You learn |
|--------|-----------|
| [01 · Your first scene](01-first-scene.md) | `Scene`, traps, atoms, units, the viewer |
| [02 · Styling](02-styling.md) | colours, labels, sizes, themes and per-entity overrides |
| [03 · Layout and camera](03-layout-and-camera.md) | trap grids, framing, camera zoom and rotation, axes, scale bars |

## Part 2 · Animation

| Lesson | You learn |
|--------|-----------|
| [04 · Your first move](04-first-move.md) | tweezers, `Sequence`, pickup, move, release, play |
| [05 · Timing](05-timing.md) | speed limits, durations, `wait`, `barrier`, `wait_all` |
| [06 · Many tweezers](06-many-tweezers.md) | parallel lanes, synchronisation, right of way |
| [07 · Colour and visibility](07-colour-and-visibility.md) | animating colour, opacity and intensity, showing and hiding, tweezer on/off |
| [08 · Saving and exporting](08-saving-and-exporting.md) | documents, replay, PNG and SVG at any time |

## Part 3 · Hardware

| Lesson | You learn |
|--------|-----------|
| [09 · AODs](09-aods.md) | tone arrays, sweeps, carrying a row of atoms |
| [10 · Zones](10-zones.md) | zones, roles, counting the atoms inside |
| [11 · Gates](11-gates.md) | gate types, firing on traps and atoms, gates in a zone |
| [12 · Groups](12-groups.md) | moving ensembles together, nested carries |
| [13 · Loading and loss](13-loading-and-loss.md) | spawning and removing atoms, loss, heralding |

## Part 4 · Schedules

| Lesson | You learn |
|--------|-----------|
| [14 · Motion profiles](14-motion-profiles.md) | profile shapes and budgets |
| [15 · Paths](15-paths.md) | multi-waypoint moves, path previews |
| [16 · The timeline](16-timeline.md) | building and inspecting a `Timeline` by hand |
| [17 · Trajectories and events](17-trajectories-and-events.md) | playing simulator output, markers, events |

## Part 5 · Presentation

| Lesson | You learn |
|--------|-----------|
| [18 · Camera moves and video](18-video.md) | animated camera, MP4 export |
| [19 · Gantt chart and HUD](19-gantt-and-hud.md) | the program as a chart, clock and progress bar |
| [20 · CCD camera](20-ccd-camera.md) | rendering a fluorescence image |
| [21 · Shape styling](21-shape-styling.md) | dashes, rounded corners, fonts, animated shapes |

## Capstones

| Lesson | You learn |
|--------|-----------|
| [22 · BEAGLE](22-beagle.md) | six tweezers writing a word: planning many parallel moves |
| [23 · GHZ preparation](23-ghz.md) | a full protocol with zones, AOD transport and gates |
