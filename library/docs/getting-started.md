# Getting started

This page installs AtomDance, checks that it works, and points you to what to
read next.

## Installation

### From PyPI

Pre-built wheels for Linux, macOS and Windows bundle the shared library, so no
Rust toolchain is needed:

```bash
pip install atomdance
```

Video export needs `ffmpeg` on your `PATH`.

### From source

You need a Rust toolchain (to build the shared library `libatomdance_ffi`) and
Python 3.9 or later. Clone the Rust core and the Python bindings side by side
and build the library:

```bash
git clone https://github.com/qperfect-io/atomdance-rs.git
git clone https://github.com/qperfect-io/atomdance-python.git
cd atomdance-rs
cargo build --release -p atomdance-ffi
```

This produces `target/release/libatomdance_ffi.so` on Linux (`.dylib` on
macOS, `atomdance_ffi.dll` on Windows).

For development, install the package in editable mode. It finds the library
in the sibling `atomdance-rs` checkout, so a rebuild takes effect without
reinstalling:

```bash
cd ../atomdance-python/library
pip install -e .
```

To build a self-contained install instead, copy the library into the package
before installing:

```bash
cd ../atomdance-python/library
cp ../../atomdance-rs/target/release/libatomdance_ffi.so atomdance/
pip install .
```

### Library discovery

On import, the package looks for `libatomdance_ffi` in this order:

1. **`ATOMDANCE_LIB`**: an environment variable holding the full path to the
   library.
2. **Bundled**: the library next to the package's own files (a wheel install,
   or the copy step above).
3. **Walk upward**: from the package directory up to the filesystem root,
   each directory's `target/release/` and its sibling
   `atomdance-rs/target/release/`.

If the import fails with `OSError: Cannot find libatomdance_ffi...`, point the package
at the library explicitly:

```bash
export ATOMDANCE_LIB="/absolute/path/to/libatomdance_ffi.so"
```

With **direnv**, put that line in the project's `.envrc` and run
`direnv allow`.

## Check that it works

Save this as `check.py` and run it:

```python
from atomdance import Scene

scene = Scene()
trap = scene.add_trap(0.0, 0.0)   # a trap at the origin (1 unit = 1 µm)
scene.add_atom(trap)              # an atom in it
scene.fit_to_content(2.0)         # frame both in view

viewer = scene.show()             # open a window; returns at once
viewer.wait()                     # block until you close it
```

A window opens with a green atom in a blue trap. Close it to end the script.

On a machine without a display, render to a file instead:

```python
scene.save_png("check.png", 640, 480)
```

## What to read next

1. **[Lessons](lessons/index.md)**: start with
   [01 · Your first scene](lessons/01-first-scene.md) and work through Parts 1
   and 2. Each lesson is a short script you run and change, with the same
   script playing live on its page.
2. **Guides**: the topic reference, one page per area. Start from
   [Elements and operations](elements.md), the map of everything a scene can
   hold and every operation on it.
3. **[API reference](api.md)**: every class, method and enum, from the
   docstrings.
