# 18 · Camera moves and video

The camera can be animated like anything else in a sequence. In this lesson it
follows an atom on a round trip between two grids, and the result can be
written to an MP4 file.

<div class="atomdance-embed" data-camera="scene" data-src="lessons/18_video.adm.json" data-height="300"></div>

## The code

```python
--8<-- "18_video/main.py"
```

## What happens

- **`set_camera_ortho(x, y, zoom)`** sets the view the scene starts with.
  `zoom` is the height of the view in µm: a larger value shows more.
- **`seq.move_camera(x, y, duration=...)`**, **`seq.zoom_camera(zoom, ...)`**
  and **`seq.rotate_camera(radians, ...)`** animate the camera's centre, zoom
  and rotation. Each one is its own lane, so calls made together run at the
  same time, and they run in parallel with the tweezer.
- **Easing.** Camera moves are visual, not physical, so they take an `easing`
  (default `Easing.CUBIC_IN_OUT`) instead of a motion profile. Positions of
  atoms and tweezers never use easing.
- **`seq.barrier()`** waits for the camera lanes too. Here it makes the camera
  close in on the Moon only once the atom has arrived.
- **`move_to(tw, x, y)`** moves to an absolute position, which keeps a route
  of corners readable.
- **`scene.export_video(path, ...)`** renders the timeline frame by frame
  without a window and pipes the frames to `ffmpeg`. `ffmpeg` must be
  installed and on your `PATH`, or the export fails. Call `scene.append(seq)`
  first: the export walks the scene's timeline.

| `export_video` argument | Meaning |
|---|---|
| `width`, `height` | frame size in pixels |
| `fps` | frames per second of the file |
| `speed` | playback rate: `0.5` gives a file twice as long as the animation |
| `duration` | override the length in scene time; `0` uses the whole timeline |
| `background` | clear colour; `None` uses the scene's background |

The export draws exactly what the viewer draws, HUD included (lesson 19).

## Try it

1. Run the script with `--mp4 earth_moon.mp4` and open the file.
2. Pass `easing=Easing.LINEAR` to the camera calls and compare the motion.
3. Remove the first `seq.barrier()`: the camera now flies to the Moon while
   the atom is still on its way.

Next: [19 · Gantt chart and HUD](19-gantt-and-hud.md) shows the program and
the time on screen.
