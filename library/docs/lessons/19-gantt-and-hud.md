# 19 · Gantt chart and HUD

A Gantt chart shows the program behind an animation as lanes of timed
operations, with the playback cursor running across them. The HUD adds a clock
and a progress bar. Both are saved with the scene.

<div class="atomdance-embed" data-src="lessons/19_gantt_and_hud.adm.json" data-height="320"></div>

## The code

```python
--8<-- "19_gantt_and_hud/main.py"
```

## What happens

- **`Gantt()`** is a chart: a list of lanes, each a list of operations.
  **`add_lane(name)`** returns the new lane, and **`add_op(start, end, title,
  description=..., fill=..., stroke=..., text=...)`** appends an operation and
  returns the lane again, so calls chain.
- **The chart is only drawn.** AtomDance does not compare it with the
  animation, and nothing moves because of it. What a lane means is up to you.
  Computing its times with `move_duration`, the same query the sequence uses,
  keeps the bars in line with what moves on screen.
- **`scene.set_gantt(gantt)`** attaches the chart. `set_gantt(None)` removes
  it, and `scene.gantt` reads it back.
- **The viewer's Gantt panel** appears under the view whenever the scene has a
  chart:

    | Action | Effect |
    |---|---|
    | click or drag | seek |
    | hover a bar | show its description |
    | Ctrl + wheel | zoom the time axis |
    | Shift + wheel | pan |
    | double-click | fit the whole program |
    | G | hide or show the panel |

- **`scene.time_unit = ("µs", 1.0)`** names the time unit. The label is what
  the clock prints; the number records how many µs one time unit is.
- **`set_hud_clock(corner=..., show_total=True)`** pins an elapsed-time
  readout to a corner. **`set_hud_progress(top=...)`** draws a bar that fills
  as playback advances.
- **`set_hud_gantt(height=...)`** draws the chart as a strip inside the frame.
  The viewer's panel is not part of the picture, so this strip is how the
  chart gets into images and videos (lesson 18). `window=` makes the strip
  scroll, showing only that much time around the cursor.

The HUD is drawn in screen space: it stays in place while the camera pans and
zooms. Press H in the viewer to hide it.

## Try it

1. Add a lane `"SLM"` with an operation that lasts the whole program.
2. Call `scene.set_hud_gantt(height=90.0, window=3.0)` and watch the strip
   scroll.
3. Change `velocity` in the profile. The animation and the chart both stretch,
   because both take their times from `move_duration`.

Next: [20 · CCD camera](20-ccd-camera.md) renders the scene as a fluorescence
image.
