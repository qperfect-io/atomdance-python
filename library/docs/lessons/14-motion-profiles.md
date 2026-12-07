# 14 · Motion profiles

A move's profile sets how the position fills the time between start and end.
In this lesson four tweezers cross the same gap with four different profiles.

<div class="atomdance-embed" data-src="lessons/14_motion_profiles.adm.json" data-height="300"></div>

## The code

```python
--8<-- "14_motion_profiles/main.py"
```

## What happens

- **A profile is a shape plus a budget.** The shape is the curve the position
  follows; the budget is the limit the move must respect, which sets how long
  it takes.
- **The shapes** go from abrupt to gentle. Real transport favours the smooth
  ones: a gentle start and stop is less likely to heat or drop the atom.

  | Profile | Budget | Shape |
  |---------|--------|-------|
  | `Linear(v_max)` | velocity | constant speed, abrupt start and stop |
  | `ConstantJerk(...)` | one of `velocity`, `acceleration`, `jerk` | smooth S-curve (the default) |
  | `MinJerk(v_max)` | velocity | minimum-jerk polynomial, gentler ends |
  | `Smooth7(v_max)` | velocity | 7th-order polynomial, the gentlest ends |

- **`move_duration(distance, profile)`** tells you how long a move takes when
  it runs as fast as the budget allows. With the same peak speed, the smoother
  shapes take longer: 2.5 s, 3.75 s, 4.69 s and 5.47 s for 10 µm at 4 µm/s.
- **A pinned duration** (`duration=` on the profile) makes the move take
  exactly that long. Pinning all four lanes to 6 s makes the atoms leave and
  arrive together, so you see only the difference in shape.
- **An infeasible pin** is one the budget cannot reach. It raises
  `AtomDanceError` when the sequence is compiled, by `duration()` or `play()`,
  not when you add the move.
- **`set_default_profile`** sets the profile of every later move that does not
  pass one. Without it, a sequence uses `ConstantJerk` at its `max_velocity`.
  `ConstantJerk(acceleration=...)` budgets by acceleration, which is how real
  transport is usually specified.

## Try it

1. Pin the moves to 5 s and read the error: which profile can no longer make it?
2. Give the return moves `ConstantJerk(jerk=20.0)` and compare the duration.
3. Make a sequence with `Linear(v_max=4.0)` and check that `seq.duration(scene)`
   matches `move_duration`.

Next: [15 · Paths](15-paths.md) moves through several waypoints without stopping.
