# AtomDance for Python

AtomDance draws neutral-atom quantum computing scenes: trap arrays, atoms,
moving tweezers, AODs, zones, gates and annotations, still or animated. You
describe what happens; AtomDance renders it in an interactive window, as PNG
or SVG figures, or as video.

AtomDance is a **renderer, not a simulator**. It does no physics and checks
no physical constraints: an atom sits in a trap because you put it there, and
moves because you moved it. Your code, or the simulator or compiler you
already use, decides what happens; AtomDance shows it.

These are the Python bindings to the Rust core. The same scenes can be built
from Julia, and a saved scene plays back in any of them.

## A short taste

```python
from atomdance import Scene, Sequence

# Two static traps 8 µm apart, an atom in the left one,
# and a tweezer sitting on top of it.
scene = Scene()
left = scene.add_trap(0.0, 0.0)
scene.add_trap(8.0, 0.0)
scene.add_atom(left)
tw = scene.add_tweezer(0.0, 0.0)
scene.fit_to_content(2.0)

# A sequence is a recipe: grab the atom, carry it 8 µm right, let go.
seq = Sequence(max_velocity=10.0)   # speed limit in µm per second
seq.pickup(tw)
seq.move(tw, 8.0, 0.0)
seq.release(tw)

scene.play(seq, wait=True)          # open a window and play it
```

## Where to go

1. **[Getting started](getting-started.md)**: install the package and check
   that it works.
2. **[Lessons](lessons/index.md)**: a hands-on course from an empty scene to
   full protocols. Each lesson is a short script with a live player.
3. **Guides**: the topic reference.
    - [Elements and operations](elements.md): everything a scene holds, and
      what you can do to each; styling, themes and units.
    - [Scene objects and annotations](objects.md): zones, gates, axes, scale
      bars, grids, waypoints, the HUD and Gantt charts.
    - [Tweezers and sequences](tweezers.md): animation: sequences, timing,
      motion profiles, carrying, AODs, groups, loss and hand-built timelines.
    - [Trajectories](trajectories.md): playing simulator output and timeline
      events.
    - [Camera simulation](camera.md): rendering the scene as a fluorescence
      camera image.
    - [Picking and inspection](inspection.md): querying, picking, selecting
      and validating a scene.
    - [Saving, replaying and exporting](persistence.md): `.adm` files, the
      `atomdance` player, images, video and notebooks.
4. **[API reference](api.md)**: every public class, method and enum.
