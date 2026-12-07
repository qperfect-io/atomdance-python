# 06 · Many tweezers

Real rearrangements run several tweezers at once. In this lesson two tweezers
cross paths in a shared corridor and one gives way, while a third works on its
own and holds nobody up.

<div class="atomdance-embed" data-src="lessons/06_many_tweezers.adm.json" data-height="300"></div>

## The code

```python
--8<-- "06_many_tweezers/main.py"
```

## What happens

- **Lanes.** Every tweezer has its own lane in the sequence. Steps in one lane
  run one after another; lanes run side by side. The three pickups all happen
  at `t = 0`, and the third tweezer's move overlaps everything the other two
  do.
- **Right of way with `wait`.** The first two paths cross in the corridor. The
  first tweezer goes straight through; the second steps out, then
  `wait(second, 1.6)` holds it back just long enough to follow the first down
  the corridor at a safe distance. Its move starts while the first is still
  moving, which a barrier cannot express.
- **Routing.** Each carry steps into the gap between columns before it travels,
  so an atom never passes over an occupied trap. AtomDance does not check
  this: the paths are yours to plan.
- **`barrier([a, b])`** synchronises only the listed entities. The first two
  tweezers release and step out together; the third is not listed, so it keeps
  going and they do not wait for it. A plain `barrier()` would hold them until
  the third had finished too.

| Call | Who waits |
|------|-----------|
| `wait(tw, dt)` | `tw` idles for `dt`, nobody else |
| `barrier()` | every lane waits for the slowest |
| `barrier([a, b])` | `a` and `b` wait for each other |
| `barrier([a], [b])` | `a` waits for `b`; `b` does not wait |

## Try it

1. Shorten the wait to `0.8` and watch the two atoms come too close in the
   corridor.
2. Replace `seq.barrier([first, second])` with `seq.barrier()` and compare the
   printed duration.
3. Let the second tweezer wait until the first has arrived, with
   `seq.barrier([second], [first])` in place of the `wait`, and compare.

Next: [07 · Colour and visibility](07-colour-and-visibility.md) animates how
things look, not where they are.
