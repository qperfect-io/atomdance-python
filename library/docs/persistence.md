# Saving, replaying and exporting

A prepared scene, with its whole animation, saves to one self-contained file
that replays in Python, Julia or the standalone `atomdance` player. A scene
also renders to images, SVG figures and video, and displays inline in
Jupyter.

## The model

A **`Document`** is what gets saved: the scene's base `Frame` (entities,
camera, theme, background, HUD and other settings) plus the timeline that
animates it, plus a metadata header (title, author, length unit, format
version). Saving a scene saves its document; loading rebuilds the scene from
it. One file holds one animation.

A `Sequence` is not saved. `scene.append(seq)` compiles it into the scene's
timeline, and the compiled timeline is what the file holds. So the workflow is
always: build the scene, `append` (or `play`) its sequences, then `save`.

| Level | Captures | Use |
|---|---|---|
| [`Frame`](api.md#frame) | one static moment: entities, camera, theme, background | checkpoints in memory |
| [`Document`](api.md#document) | base `Frame` + timeline + metadata | a replayable file (`.adm`) |

!!! tip "Which format?"

    * **postcard** (`.adm`): compact binary, fast to read. The default.
    * **JSON** (`.adm.json` or `.json`): readable and diff-friendly, for
      version control and hand-editing. Larger.

Entity IDs survive a round-trip, so handles you saved alongside a scene keep
pointing at the same traps, atoms and shapes after reloading.

## Saving a scene

`scene.save(path)` picks the format from the extension: `.adm.json` or `.json`
for JSON, anything else (typically `.adm`) for postcard.

```python
from atomdance import Scene, Sequence

scene = Scene()
tw = scene.add_tweezer(-2.0, 0.0)
atoms = [scene.add_atom(i * 2.0, 0.0) for i in range(5)]

# Gather the atoms at the origin, one at a time.
seq = Sequence(max_velocity=8.0)
for atom in atoms:
    x, y, _ = atom.position
    seq.teleport(tw, x, y)
    seq.bind(atom, tw)
    seq.move_to(tw, 0.0, 0.0)   # carry the atom to the origin
    seq.release(tw)
    seq.barrier()

scene.append(seq)               # compile into the timeline, no window
scene.save("demo.adm")          # postcard
scene.save("demo.adm.json")     # JSON
```

## Loading a scene

`Scene.load(path)` returns a new scene, paused at `t = 0`:

```python
scene = Scene.load("demo.adm")
viewer = scene.show()
viewer.set_speed(0.5)           # optional
viewer.resume()                 # start playing
```

## Working with the document directly

Go through `Document` to set the metadata before saving, or read it after
loading:

```python
from atomdance import Document

doc = scene.to_document()           # or Document.from_scene(scene)
doc.title = "Atom gather demo"
doc.author = "Quantum Team"
doc.length_unit = "µm"              # a label stored in the file
doc.app_version = "my-app/1.0"
doc.save("demo.adm")

doc = Document.load("demo.adm")
print(doc.title, doc.author, doc.length_unit, doc.created_at)
scene = doc.to_scene()              # a new scene, paused at t = 0
```

`doc.length_unit` is only a label in the file's header. The scene's
`length_scale`, which scales axis and scale-bar labels, is separate and saved
with the scene itself (see [units and time](elements.md#units-and-time)).

`doc.load_into(scene)` loads into an existing scene in place; `doc.frame()`
returns a copy of the base frame; `doc.clone()` makes an independent copy.

The document also round-trips in memory:

```python
same = Document.from_json(doc.to_json())          # JSON (pretty by default)
same = Document.from_postcard(doc.to_postcard())  # binary
```

Every document carries a `format_version` that loading checks. A file
written by a newer version than this build supports raises `ValueError`
instead of loading wrongly:

```python
print(Document.FORMAT_VERSION)    # highest version this build reads
print(doc.format_version)         # the version stored in this document
```

## Snapshots

`scene.snapshot()` captures the current state as a `Frame`, and
`scene.restore(frame)` puts it back, with the same entity IDs. Use them as
in-memory checkpoints while building a scene. A frame holds no timeline, so
restoring one also drops the scene's timeline, trails and selection. A frame
also serialises with
`to_json` / `from_json` and `to_postcard` / `from_postcard`.

```python
checkpoint = scene.snapshot()
scene.add_atom(9.0, 9.0)            # try something
scene.restore(checkpoint)           # and undo it
```

## Playing a saved file

The `atomdance` player is a standalone command in the separate
`atomdance-player` package. Installing it pulls in this library:

```bash
pip install atomdance-player
```

It plays any `.adm` or `.adm.json` file and exports PNG, SVG and MP4 without
re-running the code that made it:

```bash
atomdance demo.adm                                   # play in a window
atomdance demo.adm --info                            # print metadata and a timeline summary
atomdance demo.adm --export-image frame.png          # the base frame as PNG (or .svg)
atomdance demo.adm --export-video out.mp4 --fps 60   # the animation (needs ffmpeg)
```

`--width` and `--height` set the export size (default 1920×1080). The
`atomdance` command (package `atomdance-player`) and the `atomdance` library
are version-locked, so upgrade them together.

## Exporting images

Every export draws the scene as it is at the cursor, through the scene camera.
Seek first to export another moment.

```python
scene.seek(1.0)                                  # the frame at t = 1
scene.save_png("frame.png", 1920, 1080)          # raster, on the GPU
scene.save_svg("frame.svg", 800, 600)            # vector, for papers
svg = scene.export_svg()                         # the SVG as a string
rgba = scene.render_to_buffer(800, 600)          # raw RGBA bytes, 800 × 600 × 4
```

`render_to_buffer` returns `width × height × 4` bytes, row by row. All four
take `background=` to override the clear colour; by default they use the
scene's background. SVG export leaves out the HUD and the camera simulation.

Raster exports draw shapes without multisample anti-aliasing by default.
`set_render_msaa(4)` turns on 4× MSAA for every later render in the process
(`supported_msaa()` lists the counts the GPU offers, `render_msaa()` reads
the current one, `1` turns it off).

To turn the buffer into an image yourself, for example with Pillow:

```python
from PIL import Image

img = Image.frombytes("RGBA", (800, 600), rgba)
```

## Exporting video

`export_video` renders the whole timeline to a video file through `ffmpeg`,
which must be on your `PATH`:

```python
scene.export_video("out.mp4", width=1280, height=720, fps=60, speed=1.0)
```

`speed` scales playback (`2.0` makes a video half as long) and `duration`
overrides the length in seconds. The video includes the HUD; see
[HUD](objects.md#hud-clock-progress-bar-and-minimap) to add a clock, progress
bar, minimap or Gantt strip.

## Jupyter

A `Scene` displays inline when it is the value of a notebook cell. Without a
timeline it shows a PNG; with one, an animated player with play, pause and a
scrub bar. The player embeds its frames in the notebook (at most 240), so
for long animations export a video instead.

```python
scene   # the last expression in a cell displays it
```

See lessons [08 · Saving and exporting](lessons/08-saving-and-exporting.md)
and [18 · Camera moves and video](lessons/18-video.md).
