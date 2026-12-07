# 08 · Saving and exporting

A scene and its whole timeline fit in one file that you can load and play
again without the code that built it. In this lesson you save the transport
from lesson 04, load it back, and export a still image of any moment.

<div class="atomdance-embed" data-src="lessons/08_saving_and_exporting.adm.json" data-height="200"></div>

## The code

```python
--8<-- "08_saving_and_exporting/main.py"
```

## What happens

- **`scene.append(seq)`** compiles the sequence into the scene's timeline
  without opening a window. The file stores that timeline, not the `Sequence`:
  a sequence is only a way to write one.
- **`scene.save(path)`** writes the scene's starting frame and its timeline.
  The extension picks the format (see the table below).
- **`scene.to_document()`** returns a `Document`, the object a file holds. Set
  its `title`, `author`, `length_unit`, `created_at` or `app_version` before
  you save it with `doc.save(path)`. AtomDance does not use these fields
  itself. `doc.format_version` is set for you, and loading a file written by a
  newer format raises an error.
- **`Document.load(path)`** reads a file and keeps its metadata;
  **`Scene.load(path)`** goes straight to a scene, paused at `t = 0`.
  `doc.to_scene()` does the same from a document you already have.
- **`seek(t)`** shows the scene as it is at time `t`. Everything you export
  afterwards shows that moment.
- **`save_png(path, width, height)`** renders the scene on the GPU and writes a
  PNG.
- **`save_svg(path, width, height)`** writes vector graphics, good for papers
  and slides. `export_svg(...)` returns the same SVG as a string.

| Extension | Format |
|-----------|--------|
| `.adm` | compact binary, small and fast to load |
| `.adm.json` | the same content as readable JSON, good for diffs and version control |

The live players on these pages are `.adm.json` files saved this way.

## Try it

1. Export one PNG per second of the timeline with a loop over `seek`.
2. Compare the sizes of `transport.adm` and `transport.adm.json`.
3. Open `transport.adm.json` in an editor, find the `title` and change it,
   then load the file again and print `doc.title`.

Next: [09 · AODs](09-aods.md) moves whole rows of atoms with one device.
