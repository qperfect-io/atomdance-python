# 04 · Your first move

A tweezer is a trap that moves. In this lesson one tweezer picks up an atom,
carries it 8 µm to the right and drops it into an empty trap.

<div class="atomdance-embed" data-src="lessons/04_first_move.adm.json" data-height="200"></div>

## The code

```python
--8<-- "04_first_move/main.py"
```

## What happens

- **`add_tweezer(x, y)`** adds a dynamic trap. It is drawn differently from a
  static trap, and it is the kind of trap that sequences move.
- **`Sequence(max_velocity=...)`** is a recipe of steps. Building it changes
  nothing in the scene. The speed limit is in µm per second of scene time.
- **`pickup(tw)`** grabs the atom under the tweezer at that moment of the
  sequence. While the atom is held it follows the tweezer.
- **`move(tw, dx, dy)`** moves by a displacement, not to an absolute position.
  The duration comes from the distance and the speed limit, and the motion
  speeds up and slows down smoothly, like a real tweezer.
- **`release(tw)`** lets go of the atom where it is.
- **`seq.duration(scene)`** tells you how long the sequence lasts before you
  play it.
- **`scene.play(seq, wait=True)`** appends the sequence to the scene's timeline,
  opens the viewer and blocks until you close it.

Steps on the same tweezer run one after another. Steps on different entities
run in parallel unless you synchronise them. Lesson 05 covers this.

## The viewer

| Key | Action |
|-----|--------|
| Space | play / pause |
| ← / → | seek |
| ↑ / ↓ | faster / slower |
| R | rewind to the start |
| H | show or hide the HUD |
| Esc | close |

## Try it

1. Halve `max_velocity` and check the printed duration.
2. Replace the last `move` with `seq.teleport(tw, 0.0, 0.0)`. A teleport is
   instant: use it when the motion itself does not matter.
3. Add a third trap at `(16, 0)` and carry the atom on to it.

Next: [05 · Timing](05-timing.md) controls when each step happens.
