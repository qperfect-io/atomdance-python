# Contributing to atomdance-python

The Python wrapper around atomdance. It speaks to the Rust core through
`ctypes` against `libatomdance_ffi.{so,dylib,dll}`; no Python code is
compiled, only loaded.

The library is a **renderer, not a simulator**: the controller (your
Python code) builds and mutates a `Scene`, and the library draws what it
is told. No physics validation, no gate scheduling, no atom-trap
bookkeeping. The wrapper exists to make that API ergonomic from
Python — tuple positions, hex colours, chainable mutators — without
adding semantics on top.

If you have the sibling `atomdance-rs/` repo checked out, its
`CONTRIBUTING.md` is authoritative for Rust-side conventions, the FFI
ABI rules, and the enum codegen workflow.

## Reporting issues and contributing

Bug reports, questions and pull requests are welcome.

- **Issues:** all AtomDance repositories share one tracker,
  <https://github.com/qperfect-io/atomdance/issues>. Include the AtomDance
  version, your OS and GPU, and a minimal script that reproduces the problem.
- **Pull requests:** open them against `main` of the repository you change.
  Development happens in a private repository, so a maintainer applies your
  change there and it ships in the next release. Your authorship is kept in
  the commit.
- **Sign-off:** every commit needs a `Signed-off-by` line (`git commit -s`). It
  certifies that you wrote the change or have the right to submit it, under the
  [Developer Certificate of Origin](https://developercertificate.org).
- **Licence:** contributions are licensed under Apache-2.0, the same as the
  project.
- **Commits:** Conventional Commits, short: `fix: handle empty schedule`.
- **Security:** report vulnerabilities privately, as described in
  [SECURITY.md](../SECURITY.md).

### Maintainers: pushing to the public mirror

The public repository receives only `main` and the release tags on it. Set this
up once per clone, with the mirror as the `public` remote:

```sh
git config core.hooksPath .githooks
git config remote.public.push refs/heads/main:refs/heads/main
```

Then publish a release with `git push public main vX.Y.Z`. The `pre-push` hook
refuses any other branch, and any tag that is not on `main`.

---

## Project layout

```
atomdance-python/
├── pyproject.toml              setuptools + Python version floor
├── uv.lock                     canonical lockfile (we use uv)
├── mkdocs.yml                  MkDocs Material + mkdocstrings
├── atomdance/
│   ├── __init__.py             re-exports the public surface
│   ├── scene.py                high-level Pythonic wrapper (Scene, Trap…)
│   ├── color.py                Color parsing (hex, tuple, presets)
│   ├── _ffi.py                 ctypes bindings + AtomDanceError
│   └── _generated_enums.py     GENERATED — do not edit by hand
├── docs/                       MkDocs markdown sources
├── examples/                   numbered, runnable tutorials
└── tests/                      pytest suite
```

## Recommended dev layout

Clone every atomdance repo you plan to touch under a single parent
folder called `atomdance-project/`:

```
atomdance-project/
├── atomdance-rs/       ← Rust core; FFI library lives here
├── atomdance-python/   ← this repo
├── atomdance-julia/    ← sibling Julia wrapper
├── atomdance-web/      ← sibling WASM wrapper
└── atomdance-games/    ← sibling games / demos
```

You can develop the wrapper in isolation with a prebuilt wheel, but
the normal workflow — editing the wrapper against a fresh build of
the core — expects `atomdance-rs/` to sit next to this repo so that
the library-discovery walk finds its release build.

---

## Prerequisites

- Python at or above the floor declared in `pyproject.toml`
  (`requires-python`). The CI test matrix exercises several newer
  versions on top of that floor; check `.gitlab-ci.yml` for the
  currently tested set.
- `uv` for dependency management (`uv.lock` is committed).
- A built `libatomdance_ffi.{so,dylib,dll}` from the sibling
  `atomdance-rs/` checkout, **or** a wheel with the library bundled.

---

## Library discovery

Every entry point calls into the Rust FFI. `atomdance/_ffi.py` finds
the shared library in this order:

1. **`ATOMDANCE_LIB` environment variable** — absolute path to the
   library. Overrides everything else. This is what CI sets.
2. **Bundled wheel** — packaged `*.so` / `*.dylib` / `*.dll` inside
   the `atomdance` package (set by `[tool.setuptools.package-data]`).
3. **Walking upward from the package** looking for
   `target/release/libatomdance_ffi.*` in each directory and in a sibling
   `atomdance-rs/` checkout. With the repos side by side, a
   `cargo build --release -p atomdance-ffi` in `atomdance-rs/` is all the
   tests need.

If you need to force a specific library during development:

```bash
export ATOMDANCE_LIB=/path/to/libatomdance_ffi.so
```

---

## Build, test, run

```bash
# Build the sibling FFI first (one-off; rebuild when Rust changes).
( cd ../atomdance-rs && cargo build --release -p atomdance-ffi )

# Editable install with test extras.
uv pip install -e ".[test]"
# or: pip install -e ".[test]"

# Point at the freshly built library (conftest.py does this for you,
# but the example scripts don't).
export ATOMDANCE_LIB=$(pwd)/../atomdance-rs/target/release/libatomdance_ffi.so

# Run the full suite.
pytest tests/ -v

# Run a single test module.
pytest tests/test_sequence.py -v

# Run a lesson.
python examples/01_first_scene/main.py

# Serve the docs locally.
uv pip install -e ".[docs]"
mkdocs serve
```

---

## What CI runs

`.gitlab-ci.yml` has three stages:

| Stage     | Job         | Command                                          |
|-----------|-------------|--------------------------------------------------|
| `test`    | `test`      | `pytest tests/ -v` across the matrix of Python versions declared in `.gitlab-ci.yml` |
| `publish` | `publish`   | `python -m build --wheel`, then `twine upload`   |
| `pages`   | `docs:build`| `mkdocs build`                                   |
| `pages`   | `pages`     | `mkdocs build -d public` (tags only)             |

CI rebuilds `libatomdance_ffi.so` from a branch-matched clone of
`atomdance-rs` before every job, so pushing a Python-side change that
depends on a Rust-side change will fail **unless the Rust commit is
already on the matching branch** in the sibling repo. The recipe:

1. Push the Rust change first on a branch with the same name.
2. Then push the Python change on the same branch name.

Publish runs on version tags `v*.*.*`. Docs are built for devel and
MRs; the public pages deploy on the same version tags.

---

## Obligatory checks before you open a PR

The project does not ship a linter config, but please still run:

```bash
# If you add ruff/black yourself locally:
ruff check atomdance tests examples
ruff format atomdance tests examples

# Type-check, if you have mypy:
mypy atomdance
```

Minimum bar that CI enforces:

- [ ] `pytest tests/ -v` green on at least one supported interpreter.
- [ ] `mkdocs build` succeeds if you changed `docs/` or any
      docstrings that appear in the API reference.

---

## Coding conventions

### Module layout

- `atomdance/__init__.py` re-exports the **entire** public surface. If
  you are adding a new public type or function, it must be reachable
  as `from atomdance import YourThing` — if it isn't listed in
  `__all__`, it isn't public.
- `atomdance/scene.py` is the high-level wrapper. Keep the Pythonic
  sugar (tuples, chaining, `with` blocks) here. Do not reach into
  `ctypes` from user code — go through `_ffi.py`.
- `atomdance/_ffi.py` is the only file that touches `ctypes` directly.
  When you add an FFI call:
  1. Declare `argtypes` and `restype` on `_lib.atomdance_foo_bar`.
  2. Wrap it with `_check()` if it can fail.
  3. Export a typed Python helper from `scene.py` that mirrors the
     Rust-side API.
- `atomdance/_generated_enums.py` is **generated** from
  `../atomdance-rs/enums.toml`. Never edit it by hand. Regenerate
  with `( cd ../atomdance-rs && cargo xtask gen-enums )`.

### Style

- **`from __future__ import annotations`** at the top of every module
  with type hints, so forward references just work.
- **Full type hints on every public function.** Use `Union[...]` (or
  `X | Y` on Py3.10+, consistent within a file), `Optional[T]`,
  `Tuple[float, float, float]`.
- **Google-style docstrings** with `Args:` / `Returns:` / `Raises:`
  sections. Include a runnable code example in the ```` ```python ````
  block on any method a user is expected to call.
- **Chainable mutators return `self`** so user code can `.set_color(…)
  .set_label(…)`. Side-effecting methods that return a new object (e.g.
  `Scene.snapshot()`) are named noun-style; in-place ones are verb-style.
- **`snake_case`** everywhere. Enum values follow Rust: see the
  naming overrides in `../atomdance-rs/enums.toml` (`LayerEnum` /
  `AnchorEnum` on the Python side to avoid clashing with common
  imports).
- **Errors**: raise `AtomDanceError` (from `atomdance._ffi`) at the
  wrapper layer. Don't let ctypes return codes leak into user code.
  Range checks that the Rust side cannot signal structurally (because
  the FFI lacks structured errors today) stay in Python.

### Color

`Color` accepts all of these; keep it that way:

- `"#RRGGBB"`, `"#RRGGBBAA"`, `"#RGB"`
- `0xRRGGBBAA`
- `(r, g, b)` / `(r, g, b, a)` floats in `[0, 1]`
- A `Color` instance
- A named preset (`RED`, `BLUE`, …)

Duplicating this logic on both wrappers is a known smell; consolidating
into the core is on the roadmap. Until that lands, changes here must be
mirrored in Julia (`../atomdance-julia/…/color`).

### Positions

Any function that takes a position accepts **either** `(x, y)`,
`(x, y, z)`, or separate arguments. If you are adding a new
position-accepting API, use the `_normalize_position(...)` helper in
`scene.py` — don't reinvent the parsing.

---

## Examples are lessons

The `examples/` directory is the curriculum: each `NN_slug/main.py` is one
lesson, and `docs/lessons/NN-slug.md` is its page, with the script playing
live and its source included. `docs/lessons/index.md` lists them in order.
Lessons build on each other, so a lesson uses only what earlier ones taught
plus its own new idea.

A lesson script:

- starts with a `# Lesson NN: title` comment, what it shows, and a
  `Run it with:` line;
- runs top to bottom with no arguments and no `if __name__ == "__main__":`
  guard; comments explain why and what to notice;
- ends by showing the scene, `scene.play(seq, wait=True)` or
  `scene.show().wait()`.

The docs build runs every lesson with `docs/scripts/export_lessons.py`,
which replaces `show`/`play` with a recorder and saves the last scene shown
to `docs/assets/atomdance/lessons/<NN_slug>.adm.json` for the page's player.
So everything the reader should see has to be in that scene, and the
animation should last a few seconds so it loops well. Check a lesson with:

```bash
python docs/scripts/export_lessons.py NN_slug
```

A lesson page has a one- or two-sentence intro, the player
(`<div class="atomdance-embed" data-src="lessons/NN_slug.adm.json"></div>`),
the code (`--8<-- "NN_slug/main.py"`), "What happens", "Try it" and a link to
the next lesson. The Julia lessons mirror the Python ones one to one; change
both together.

Checklist when adding or changing a lesson:

- [ ] `export_lessons.py NN_slug` prints `saved NN_slug`.
- [ ] Listed in `docs/lessons/index.md`, `examples/README.md` and the
      `Lessons` nav in `mkdocs.yml`.
- [ ] New public API used by the lesson has a unit test under `tests/`.
- [ ] The Julia lesson of the same number is updated.

---

## Tests

The suite lives under `tests/` with shared fixtures in `conftest.py`:

- `scene` — fresh empty `Scene`, auto-closed after the test.
- `scene_with_traps` — a `Scene` pre-populated with a 3×3 trap grid.

`conftest.py` **also sets `ATOMDANCE_LIB` to the sibling
`atomdance-rs/target/release/libatomdance_ffi.so` by default**, so
`pytest` just works in a normal monorepo checkout once you have built
the FFI release library. Override with `ATOMDANCE_LIB=…` if you are
testing a specific build.

### Style

```python
def test_scene_creation(scene):
    """Scene() succeeds and the counters start at zero."""
    assert scene.trap_count() == 0
    assert scene.atom_count() == 0
```

- One behaviour per test. Long multi-phase tests rot faster than short ones.
- Use the fixture — never instantiate `Scene()` by hand in a test if
  `scene` will do; the fixture handles cleanup.
- Assert state, not calls. We test behaviour, not implementation.
- **Never mock the FFI layer.** The whole point of this suite is to
  validate the C-ABI round trip. If you need to simulate an error,
  feed the real FFI a bad argument.

### When to add a test

- Any new public API in `scene.py` / `_ffi.py`.
- Any enum added to `enums.toml` (round-trip through `atomdance_*`
  APIs that consume or return it).
- Any FFI signature change (regression test for the bug that will
  eventually happen when someone skips the lockstep update).

---

## Docs

The docs site is MkDocs Material with mkdocstrings auto-pulling
Python docstrings for the API reference. Structure:

```
docs/
├── index.md            landing + quick-example
├── getting-started.md  install + first scene
├── tweezers.md         sequence / AOD walkthrough
└── api.md              mkdocstrings-rendered API reference
```

When you add a public type or function:

- [ ] Google-style docstring with at least one example.
- [ ] If it deserves a tutorial (most do), add a section to the
      appropriate page under `docs/`. New page? Add it to the
      `nav:` block in `mkdocs.yml`.
- [ ] `mkdocs build` without warnings.

Planned: end-to-end wrapper walkthroughs (building a register, scrubbing
a sequence, embedding a viewer in Jupyter).

---

## Enum sync — the short version

If you are about to add an `Easing` / `MarkerShape` / `Layer` / etc.
variant:

- **Do not edit `_generated_enums.py`.**
- Edit `../atomdance-rs/enums.toml`, run `cargo xtask gen-enums`,
  commit the regenerated file here together with the manifest change.
- If the new enum requires Python import adjustments, touch
  `atomdance/__init__.py` and `atomdance/scene.py`.

Full workflow lives in `../atomdance-rs/CONTRIBUTING.md`.

---

## Versioning

The wrapper follows [**Semantic Versioning 2.0.0**](https://semver.org/spec/v2.0.0.html):
`MAJOR.MINOR.PATCH`, bumped on:

- **MAJOR** — incompatible API change. Removing or renaming a public
  name in `atomdance/__init__.py`, changing a function signature in
  a breaking way, changing observable behaviour.
- **MINOR** — backwards-compatible addition. New public class,
  function, or keyword argument; new enum variant surfaced from the
  core.
- **PATCH** — backwards-compatible fix. Bug fix, docstring change,
  non-observable refactor.

Pre-1.0, `0.MINOR.PATCH` is the same shape but MINOR may still break
things — we try to signal breakage via a MINOR bump all the same.

Bump the version in both places that carry it:

- `[project].version` in `pyproject.toml`
- `__version__` in `atomdance/__init__.py`

Releases are cut by tagging `v<MAJOR>.<MINOR>.<PATCH>` and pushing;
CI builds and uploads the wheel.

## Commit hygiene

- **Conventional Commits:** `feat(scope)`, `fix(scope)`,
  `docs(scope)`. Scope is usually `scene`, `ffi`, `examples`, `docs`.
- **Co-author trailer** for AI-assisted work:
  `Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>`.
- Cross-repo change? Commit this repo and `atomdance-rs` separately,
  same branch name, reference the Rust SHA in the Python commit body.

---

## Pull request checklist

- [ ] `pytest tests/ -v` green locally.
- [ ] `mkdocs build` green (if docs or public docstrings changed).
- [ ] Added / updated examples for any new feature.
- [ ] Public API has a Google-style docstring with an example.
- [ ] `__all__` / `__init__.py` updated for new exports.
- [ ] If the change touches the FFI layer: matching `atomdance-rs`
      and `atomdance-julia` commits, all three test suites run.
- [ ] Copyright header on any new file:
      ```
      # Copyright (c) 2025-2026 QPerfect SAS
      # SPDX-License-Identifier: Apache-2.0
      ```

---

## Troubleshooting

**`OSError: libatomdance_ffi.so: cannot open shared object file`.**
Either build it (`cd ../atomdance-rs && cargo build --release -p
atomdance-ffi`) or export `ATOMDANCE_LIB`.

**`pytest` collects no tests.** You are probably running from the
wrong directory; `cd` into `atomdance-python/` and retry.

**`OSError: symbol not found` after a pull.** The FFI and the wrapper
drifted. Rebuild the FFI and, if the failure persists, open an issue:
the lockstep update for this API was missed.

**`mkdocs` complains about undocumented symbols.** You exported
something from `__init__.py` without a docstring. Add one, or remove
it from `__all__`.
