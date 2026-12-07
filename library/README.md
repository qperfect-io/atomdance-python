# AtomDance for Python

AtomDance draws neutral-atom quantum computing scenes: trap arrays, atoms,
moving tweezers, AODs, zones, gates and annotations, still or animated. You
describe what happens; AtomDance renders it in an interactive window, as PNG or
SVG figures, or as video. It is a renderer, not a simulator: it draws what it
is told and does not check the physics.

```bash
pip install atomdance
```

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

- Documentation: <https://qperfect-io.github.io/atomdance-python/>
- Issues: <https://github.com/qperfect-io/atomdance/issues>
- Source: <https://github.com/qperfect-io/atomdance-python>

Licensed under Apache-2.0.
