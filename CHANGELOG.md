# Changelog

Versions cover both packages in this repo: `atomdance` (`library/`) and
`atomdance-player` (`player/`), released together.

## v1.0.3 - 2026-12-14

### Fixed
- Built against atomdance-rs v1.1.0: atom and trap labels fade with their
  entity, and seeking to a time that rounds down when stored as `f32` reaches
  the segment that starts there.

## v1.0.2 - 2026-12-07

### Fixed
- The release builds against the pinned atomdance-rs v1.0.0, so the wheels
  build and publish. First release on PyPI.

## v1.0.1 - 2026-12-07

Not published: the release build failed.

### Fixed
- The wheels store the native library at the wheel root, so the Linux wheels
  meet the manylinux standard.

## v1.0.0 - 2026-12-07

### Changed
- First stable release, built on atomdance-rs v1.0.0. From here on, breaking
  changes to the Python API come only with a new major version.
- AtomDance is open source under the Apache-2.0 licence, and installs from
  PyPI with `pip install atomdance`.

## v0.24.1 - 2026-12-06

### Changed
- Built on atomdance-rs v0.24.1: every group a gate fire acts on is labelled
  with the gate's name, and translucent dashed strokes no longer overlap
  inside a dash. The docs' live players show a spinner while they load.

## v0.24.0 - 2026-12-03

### Changed
- `Scene.save_png`, the Jupyter display hooks and the player's
  `--export-image` encode PNGs in the core library, so they no longer need
  Pillow.

### Added
- `Sequence.move_to(entity, x_or_pos, y=None, z=0.0, *, profile=None)` moves
  an atom or trap to an absolute position, next to `Sequence.move`, which moves
  by a delta. `Scene.append` raises for an atom whose position is only known at
  playback (bound to an AOD tone, or after a smart `pickup`).
- `Scene.set_camera_perspective(eye, target, up, fov_y)` sets a 3D perspective
  camera; off-screen renders and exports draw through it. `Scene.camera` reads
  the camera back as a dict.
- Custom themes: `Scene.theme` returns the active theme as a dict, and
  `set_theme` / `apply_theme` accept an edited dict as well as a preset name.
  `Scene.set_background(color)` and `Scene.background` set and read the
  background colour.
- `Atom.style` and `Trap.style` read an entity's style as drawn, with role and
  theme defaults filled in.
- Instruction stepping: `Scene.next_instruction(t)`,
  `Scene.prev_instruction(t)`, `Scene.instruction_starts` and
  `Scene.timeline_step_starts`.
- Spawned entities take the same options as added ones: `spawn_atom` takes the
  `set_atom_style` keywords, `label` and `role`; `spawn_trap` the
  `set_trap_style` keywords; `spawn_shape_rect` and `spawn_shape_circle` the
  extra `add_rect` / `add_circle` keywords. New `spawn_shape_polygon`,
  `spawn_shape_line`, `spawn_shape_text` and `spawn_shape_arrow` spawn every
  other shape kind. All of this on `Sequence`, `Timeline` and, with an `_at`
  suffix, `Scene`.
- `SpawnedHandleError`: raised when a spawned handle is used where a scene
  entity is needed (`atom.position`, `atom.set_style`, `scene.set_atom_style`,
  …), in place of reading or editing an unrelated entity.
- `despawn` (on `Sequence` and `Timeline`) and `Scene.despawn_at` work on any
  atom, trap or shape. One from `add_*` is hidden from that time on and comes
  back when seeking earlier. They no longer raise `ValueError` or a compile
  error for scene-owned entities.
- Needs atomdance-rs with the `*_spawn_*_from` and `*_despawn_*_ref` FFI calls.
- `Zone`, `SceneAxis`, `SceneScaleBar`, `SceneGrid` and `SceneWaypoint`
  handles compare and hash equal when they name the same object, and
  `int(handle)` gives its id, like `Aod`, `Gate` and `Group`. Their `repr` is
  now `SceneAxis(3)` rather than `SceneAxis(id=3)` (`Zone` keeps its own).
- `Scene.shape_count`, next to `atom_count` and `trap_count`.
- Library discovery also looks for `atomdance-rs/target/release/` next to
  each directory it walks up through, so a sibling `atomdance-rs` release
  build is found without setting `ATOMDANCE_LIB`.

### Changed
- Theme names are resolved by the core library. An unknown name in
  `set_theme` / `apply_theme` raises `AtomDanceError` instead of `ValueError`.
- `GanttLane.add_op` accepts an operation whose start is after its end;
  `Scene.set_gantt` rejects it with `AtomDanceError`, as it already did for
  other invalid times.
- `add_rect(dash=...)` without a `stroke` draws a solid rect instead of
  raising `ValueError`, like `Shape.set_dash` on a stroke-less shape.
- `Timeline` calls on a destroyed timeline raise `AtomDanceError` instead of
  reporting an overlapping segment.
- `Scene.create_grid_lines` returns a stored `SceneGrid` (same as
  `add_grid`) instead of a list of line `Shape` handles.
- `Scene.add_grid` and `Scene.add_scale_bar` accept a 3D point;
  `add_scale_bar` takes a `label_color` (defaults to `color`).
- `atomdance-player --version` reads the version from the installed package
  metadata instead of a hard-coded string.
- `Curve`, `Sensor`, `CcdBackground`, `CcdForeground`, `EventCategory`,
  `ZoneRole`, `AxisKind` and `AtomDanceStatus` come from the generated
  `_generated_enums.py`, so they cannot drift from the library. Names and
  values are unchanged.
- `Scene.create_group` raises `AtomDanceError` (with the core's status and
  message) for an empty member list or a member that is not in the scene,
  instead of `ValueError`.

### Fixed
- `Sequence` methods raise `TypeError` when given the wrong kind of handle:
  an atom where a tweezer is expected (`pickup`, `bind`), a trap where an
  atom or shape is expected (`animate_color`), a `Group`, or a non-`Aod`,
  non-`Gate` or non-`Zone` object. The handle's id used to be read as
  another entity's, so `Sequence.move(group, …)` moved whichever atom shared
  its id. Gate groups reject anything other than atoms, traps and int ids.
- `Group` methods raise `AtomDanceError` on a removed group (`add`,
  `remove_member`, `set_anchor`, `move_in`, `turn_on`, `turn_off`, `pickup`),
  and on a member that would form a cycle or an anchor that is not a member,
  instead of doing nothing. A duplicate `add` and removing a non-member are
  still ignored.
- `Scene.pick`, `overlapping_atoms`, `overlapping_traps`, `atoms_outside`
  and `traps_outside` return every result. They stopped silently at 64 or 256.
- `Sequence.move_to`, `lose` and `herald` return the sequence, so they chain
  like the other mutators.
- `Scene.add_axes` picks its default colours and width from the live theme, so
  hyphenated and alias theme names (`"tight-light"`, `"high_contrast_light"`),
  custom dict themes and loaded scenes get readable axes. Before, any name
  outside a fixed list fell back to near-white axes.
- Position, colour and layer arguments take the same forms everywhere:
  `create_trap_array` accepts 2D points (it read past the buffer),
  `create_grid_lines` accepts a 2D origin and a hex or RGB stroke colour (the
  documented call raised), numpy rows work as points and colours, and every
  `add_*` shape method accepts a layer name in any case (an unknown name raises
  `ValueError`). `Color((r, g, b, a, x))` now raises.
- Calls on a removed AOD, gate, group, role, axis, scale bar, grid, waypoint or
  zone, `set_label` on a removed atom or trap, and `set_fill`, `set_stroke`,
  `set_opacity` and `set_visibility` on a removed shape raise `AtomDanceError`
  (`INVALID_ID`) instead of doing nothing. Code that relied on the silent
  no-op now gets an exception.
- Spawned handles raise `SpawnedHandleError` in every scene call, including
  `Scene.herald`, `create_group`, `Group.add`, `add_zone_from_traps` and gate
  groups; before, some of them used the handle's id as a scene id.
  `Scene.select` and its siblings raise `TypeError` for a shape instead of
  selecting an unrelated atom.
- Docs: examples that passed a target position to `move` (a no-op "move back",
  the rearrangement targets, the gather in the persistence guide).
- `Scene.stop()` keeps the frame at the cursor as its docstring says. It used
  to rewind to the base, like `reset_playback()`.
- Default stroke widths are sized in world units, as they are drawn: 0.03
  for lines, circles, polygons, arrows, spawned shapes and `set_stroke`,
  0.04 for `add_axis` and 0.05 for `add_scale_bar`. They were 1.0, 1.5
  and 2.0, which drew a line or an axis as a band wider than a trap.

## v0.23.0 - 2026-11-27

### Added
- `Sequence.animate_color` and `Sequence.animate_opacity` take shapes as well
  as atoms, so a sequence can flash a zone box on every global pulse. A colour
  change recolours fill and stroke, each starting from its own colour and
  keeping its own alpha.
- `Shape.set_dash(dash, gap)` dashes a shape's stroke and
  `Shape.set_corner_radius(r)` rounds a rectangle; `add_rect` takes them as
  `dash=`, `gap=` and `corner_radius=`, and raises `ValueError` for a dash
  without a stroke.
- `register_font(path)` loads a `.ttf`/`.otf` file, and `Shape.set_font(family,
  weight)` (or `add_text(..., font=, weight=)`) selects it for a text shape.
- `Aod.set_tone_lines()` draws faint lines across the view along each tone.
- `GateAnimation.RIPPLE` replaces a firing gate's outline with a ring on each
  target that grows and fades over the fire.

## v0.22.0 - 2026-11-26

Built on atomdance-rs v0.22.0.

### Added
- `fire_gate` on a `Scene` or a `Sequence` takes atoms as well as traps in its
  groups, and a group may mix both. Name atoms when no trap holds them, for
  example while an AOD carries one next to its partner: the outline follows
  the atoms. Example `20_gate_during_carry`.

## v0.21.0 - 2026-11-20

### Added
- `Scene.show(view_3d=True)` and `Scene.play(..., view_3d=True)` open the
  viewer in its new 3D view: atoms, traps, shapes and labels at their real
  height, navigated like Blender (middle drag orbits, Shift + middle drag
  pans, the wheel zooms; numpad 1/3/7 views, 5 perspective/orthographic, 0
  scene camera). `V` in the window switches between 2D and 3D either way.
- The viewer window gains the rest of atomdance-rs v0.21.0's viewer changes:
  a play/pause button, a scrubber that fits the window, a slightly larger
  UI.

## v0.20.0 - 2026-11-16

### Added
- `Scene.set_path_preview(atoms=, tweezers=, aods=, color=, width=, dash=)`:
  while an entity moves, a dashed line shows its whole route. A carried atom's
  path follows its carrier. Off by default and saved with the scene.
- Example `19_move_paths`; `17_ghz_gates` shows each atom's route while the
  AOD carries it.

### Changed
- **The bundled library is atomdance-rs v0.20.0.** Scenes are saved in
  document format v7, which older releases cannot open; older files still
  load.

## v0.19.0 - 2026-11-07

### Added
- `Gantt`, `GanttLane`, `GanttOp` and `Scene.set_gantt` / `Scene.gantt`: show a
  scheduler's program as lanes of timed operations next to the scene.
- `Scene.set_hud_gantt`: draw the chart into exported videos and images.

### Changed
- **The bundled library is atomdance-rs v0.19.0.** The viewer and
  `atomdance-player` show a scene's Gantt chart in a panel under the view
  (`G` hides it). Scenes are saved in document format v6, which older
  releases cannot open; older files still load.

## v0.18.1 - 2026-11-07

### Fixed
- **The bundled library is atomdance-rs v0.18.1**, whose viewer seeks
  correctly on scenes whose time unit isn't seconds: click or drag the
  timeline bar to seek, Left/Right step by playback time (Shift: 5 % of the
  timeline), and times show the scene's unit. Stepping to the previous or next
  instruction plays the motion in between.

## v0.18.0 - 2026-11-06

### Changed
- **The bundled library is atomdance-rs v0.18.0.** Its C ABI changed, so this
  release needs that library and does not work with older ones.

### Fixed
- **Touching `Timeline` segments are accepted on long programs.** `Timeline`
  segment times and the `track_duration`/`ops_count` times cross to the
  library as 64-bit floats, so a segment that starts exactly where the previous
  one ends is no longer refused as an overlap at large times (before, at one
  second in µs, separately converted values could overlap by 62.5 ns).

## v0.17.0 - 2026-11-04

### Changed
- **The bundled library is atomdance-rs v0.17.0**, built on egui 0.37,
  wgpu 30 and glam 0.34. The Python API is unchanged.
- **Releases are also published to an internal Python index**, alongside this
  project's own registry. The install instructions point there.

## v0.16.0 - 2026-11-03

### Changed
- **The camera mode is a microscope model with physical parameters.**
  `CcdParams` takes the optics (`wavelength`, `numerical_aperture`,
  `magnification`, `transmission`, `psf_sigma`, `aberrations`, `focus_z`),
  the emission (`scattering_rate`, `exposure`) and the sensor (`sensor`,
  `em_gain`, `pixel_pitch`, `quantum_efficiency`, `read_noise`,
  `background_level`, `well_depth`), and reports `pixel_size`,
  `collection_efficiency` and `photoelectrons_per_atom`. The spot is
  computed by diffraction, with aberrations and the defocus of each atom's
  `z`, unless `psf_sigma` asks for a Gaussian; `sensor="emccd"` models the
  gain register's noise. `atom_brightness`, `excess_noise_factor` and the
  old `pixel_size`/`psf_sigma` meanings are gone. `CcdParams.emccd()` is an
  EMCCD preset. New *Camera simulation* docs page. Needs the matching
  atomdance-rs.
- **Counts map linearly to display bytes**, and the image is anchored to the
  atom plane, so it pans, zooms and rotates with the view.

### Added
- **Roles: named atom styles.** `Scene.add_role(name, **style)` returns a
  `Role` (`set_style`, `remove`); `Atom.set_role(role)` applies it. Atoms take
  the role's style under their own overrides, so restyling a role restyles all
  its atoms. `Scene.role_count`.
- **Atom loss and heralding**: `Sequence.lose(atom, fade=0.3)` /
  `Sequence.herald(atoms, success=True, duration=0.5)` and the cursor forms
  `Scene.lose` / `Scene.herald`. A lost atom leaves its carrier, fades out and
  leaves a ghost; a herald flashes a green or red ring. Both emit measurement
  events.
- **HUD**: `Scene.set_hud_clock`, `set_hud_progress` and `set_hud_minimap`
  draw an elapsed-time readout, a progress bar and a minimap with the camera's
  view outlined (a fixed field of view: `region=` or the authored figure), in screen space on top of the scene, in the viewer and in
  exported images and videos. New `HudCorner` enum. Saved with the scene.
- **Animated gate outlines**: `Scene.set_gate_animation(kind, amplitude)` and
  `Gate.set_animation(kind, amplitude)` with the new `GateAnimation` enum
  (`NONE`, `GROW`, `BOUNCE`, `PULSE`). Every built-in theme keeps outlines still.
- **Gate light pulse**: while a gate fires, a soft spot of light in its colour
  swells under each group and fades again, and a lit zone brightens and dims
  with it. The dashed outline stays still.
- **EMCCD camera themes**: `"ccd_emccd"`, `"ccd_emccd_on_white"` and
  `"ccd_emccd_negative"`, the three fluorescence looks with the EMCCD camera
  (`CcdParams.emccd()`).
- Example `17_ghz_gates`: the composer's GHZ preparation, with gates fired on
  trap groups and in a zone, AOD shuttling, roles, heralding and a HUD.

### Removed
- **Absorption imaging**: `ImagingMode`, `CcdParams.absorption`,
  `CcdParams.cloud_absorption` and the `"ccd_absorption"` theme. Also
  `CcdParams.fluorescence` and `CcdParams.fluorescence_negative`; pass
  `invert_colors=True` instead.

### Fixed
- **Rendered colours were lighter than authored.** `render`, `save_png`,
  `export_video` and the viewer drew colours lighter than the SVG export.
  They now match it.
- **Exports defaulted to a fixed grey background.** `render_to_buffer`,
  `save_png`, `export_svg`, `save_svg`, `export_video` and the notebook preview
  now default to `background=None`, the scene's own background as the viewer
  shows it; `background` also takes any colour spec.
- Zone labels now sit above the drawn outline, irregular zones get the same
  margin as grid zones, and a gate fire is labelled once and glows inside the
  zone's outline.

## v0.15.0 - 2026-09-24

### Added
- **Diagonal AOD sweeps.** `seq.sweep(aod, dx, dy, duration, curve=)` moves the
  x- and y-tones together over one duration, so a diagonal move is one straight
  line instead of `sweep_x` followed by `sweep_y`. Pass an empty list to keep an
  axis still. Needs atomdance-rs v0.15.0.

### Fixed
- **Seeking a scene with `aod_pickup` is fast again**, through the matching
  atomdance-rs fix: a seek no longer grows with the cube of the number of
  pickup cycles, so exporting such a movie is bounded by drawing, not seeking.

## v0.14.2 - 2026-09-17

### Fixed
- **Ten examples ran against removed APIs and failed at scene construction** —
  `move_duration()` was called with `velocity=`/`acceleration=` keywords rather
  than a `Profile` (examples 11, 12, 13), and zone creation still used the
  removed `create_zone_with_grid`/`create_zone_from_traps`/`Zone.trap_at`/
  `Zone.traps` (examples 01, 03, 04, 05, 07, 08, 10). Zones now build with
  `add_zone_grid()`, or `create_trap_grid()` + `add_zone_from_traps()` where the
  trap handles are needed. Example 01's Readout zone loses its convex-hull
  outline, which `add_zone_from_traps()` has no equivalent for.
- **`atomdance-player.__version__` was stuck at 0.11.1** — it now tracks the
  release, like both `pyproject.toml` files.

## v0.14.1 - 2026-09-13

### Fixed
- **`atomdance-player` could not be installed from the v0.14.0 release** — its
  `atomdance==` dependency pin was left at 0.13.1 while both packages moved to
  0.14.0, so `pip install atomdance-player` resolved nothing. The pin now tracks
  the release, and CI fails the build if the two ever disagree again.

## v0.14.0 - 2026-09-13

### Added
- **Selective barriers** — `Sequence.barrier([a, b])` makes just those entities
  wait for each other; `Sequence.barrier([a, b], [c, d])` is one-way (`a`, `b`
  wait for `c`, `d`, which do not wait). `barrier()` is unchanged and still
  global.

## v0.13.1 - 2026-08-27

### Added
- **`Aod.set_style(...)`** — an AOD's spots now take the full trap style, not
  just a colour: `radius`, `shape`, `glow`, `glow_radius`, `glow_core`,
  `stroke_width`, `opacity`, `color`. Only the fields you pass change; the rest
  stay theme-driven. Enlarging tweezers and atoms no longer leaves the AOD spots
  behind. A stale AOD id raises `AtomDanceError`.

## v0.13.0 - 2026-07-16

### Breaking
- **One `Zone` type.** The lightweight client-side `Zone` and its
  `Scene.create_zone_with_grid` / `create_zone_from_traps` are removed; the
  first-class scene-owned zone (was `SceneZone`) is now simply `Zone`. Create it
  with `Scene.add_zone_grid` / `add_zone_from_traps`. It gains `atoms_inside()`
  (previously only on the client-side helper), backed by a new FFI call.

### Added
- **API-polish ergonomics.** `Atom`/`Trap`/`Shape` mutators (`set_color`,
  `set_style`, `move_in`, …) return `self` so they chain like the first-class
  objects. `AtomDanceError.status` is now an `AtomDanceStatus` `IntEnum`
  (exported). New `Scene.stop()` bakes the frame at the current cursor. `Viewer`
  is a context manager (`with scene.play(seq) as v: …` closes the window on
  exit). Ships a `py.typed` marker and public `ColorLike` / `PositionLike`
  aliases. `Trajectory.add_atom_track` / `add_trap_track` take a numpy fast path
  for array inputs.
- **Full `MarkerShape` vocabulary** — the matplotlib marker set (triangles,
  thin-diamond, pentagon, hexagon, star, plus, x, octagon), all filled. Set it
  on any waypoint via `waypoint.set_shape(...)` or `add_waypoint(..., shape=...)`.
- **MSAA controls for offscreen rendering** — `set_render_msaa(samples)`,
  `render_msaa()`, and `supported_msaa()` anti-alias polygon/line geometry in
  `Scene.render` and `_repr_png_`. Counts clamp to what the GPU supports.

### Changed
- **Enum classes renamed `LayerEnum`→`Layer`, `AnchorEnum`→`Anchor`** to match
  the Julia wrapper. The old names remain as deprecated aliases (`Layer is
  LayerEnum`) and will be removed a release after 0.13.
- **Invalid entity ids now raise instead of silently doing nothing.** Moving,
  animating, or removing a stale handle (e.g. after `remove()`), or editing a
  removed zone, raises `AtomDanceError` at the call site rather than no-oping —
  so caller bugs surface immediately. Requires the matching atomdance-rs change.
- **`Scene.play_trajectory` returns `None`.** It raised via `_check()` before
  ever returning `False`, so the bool was vestigial.

### Fixed
- **Jupyter `_repr_html_` for animated scenes.** The inline flipbook called the
  removed `seek_timeline`/`tick` methods and raised `AttributeError` on every
  animated cell; it now uses `seek`/`advance` and caps the preview at 240 frames
  (with a warning) so long protocols no longer produce GB-scale cells.
- **Docs taught removed transport APIs.** The getting-started, tweezers, and
  persistence guides showed `scene.pause()`/`set_speed()`/`stop_timeline()` and a
  `viewer` variable that was never captured. They now capture
  `viewer = scene.play(...)` / `scene.show()`, drive transport through the
  `Viewer`, and use `scene.reset_playback()`. The trajectories guide no longer
  claims recorded paths can be exported (they are a visual overlay only).
- **`__version__` no longer drifts from `pyproject.toml`.** It was hardcoded to a
  stale `0.11.1`; it is now read from the installed distribution metadata.

## v0.12.0 - 2026-07-14

### Changed
- **Playback transport moved onto the viewer.** The scene is now a pure function
  of its cursor: `Scene.append(seq_or_timeline)` loads the schedule (was
  `play`/`play_timeline`), `Scene.seek(t)` scrubs, `Scene.advance(dt)` steps
  (was `tick`), `Scene.reset_playback()`/`commit()` bake or drop it. `Scene.play`
  becomes a one-liner returning a `Viewer`. Transport lives on a real **`Viewer`**
  (was the hollow `Player`): `resume`/`pause`/`is_playing`/`set_speed`/`seek`/
  `close`/`wait`/`poll_event`; module-level `current_viewer()`. The scene no
  longer tracks its viewer; `Scene.close`/`close_viewer`/`is_viewer_open` and
  the scene-level `pause_timeline`/`resume_timeline`/`set_timeline_speed`/
  `seek_timeline`/`is_timeline_playing` are removed.

### Added
- **Waypoints** — `Scene.add_waypoint((x, y), label=None, ...)` returns a
  `SceneWaypoint`: a small dot with an optional text label (`set_label`,
  `set_position`, `set_color`, `set_radius`, `remove`), plus a `waypoint_count`
  property. Persists in snapshots like the other first-class objects.

## v0.11.1

### Fixed
- `atomdance-player` now requires `atomdance==0.11.1` (was pinned to an older
  version, which left the player uninstallable alongside the current library).

## v0.11.0

### Added
- **Spawn/despawn on the timeline** — `Scene.spawn_atom_at`/`spawn_trap_at`/
  `spawn_shape_rect_at`/`spawn_shape_circle_at` spawn an entity onto the timeline
  at the cursor (it does not exist before that time); `Scene.despawn_at(entity)`
  ends a spawned entity's life. `fade > 0` ramps in/out. Keeps the live entity
  count to what is on screen — fit for load/measure cycles touching many atoms.
  The hand-built `Timeline` gains the same: `Timeline.spawn_atom`/`spawn_trap`/
  `spawn_shape_rect`/`spawn_shape_circle` (with absolute `time`) and
  `Timeline.despawn(entity, at=…)`.
- **Groups** — `Scene.create_group(members)` returns a `Group`: an ensemble of
  atoms, tweezers, or nested groups that move together. `Group.move_in` moves
  the whole group (members ride via carry — a tweezer carries its atoms, a
  nested group rides its parent); `add`/`remove_member`/`set_anchor` edit
  membership; `turn_on`/`turn_off`/`pickup` forward to the group's tweezers;
  `anchor_position` reads the anchor.

### Fixed
- `Sequence.mark` resolved an entity handle as scene-owned (hardcoded ref kind),
  mis-targeting sequence-spawned atoms; it now derives the kind + ref like
  `wait` does (a raw int still falls back to `target_kind`).
- The `Scene` docstring example called a nonexistent `atom.animate_position`;
  fixed to `atom.move_in(...)`. Stale `:meth:` cross-refs (`move_tweezer`,
  `aod_sweep_x/y`) updated to `move`/`sweep_x`/`sweep_y`.
- `_repr_html_` no longer parks the live playback cursor at the timeline end as
  a display side effect (saves and restores it).
- `Scene.set_atom_color` / `Scene.animate_color` now accept a `Color`, hex
  string/int, or RGB[A] tuple (not just separate floats), matching the entity
  handle methods.

### Changed
- **AOD spots inherit the theme tweezer colour by default.** `Scene.add_aod`
  now defaults `color=None` — spots resolve through the active theme (red in
  the dark theme) instead of a hardcoded white; pass a `color` to override.

### Breaking
- **More verbs, one per concept.** `turn_on`/`turn_off` (on a tweezer or AOD,
  replacing `tweezer_on`/`tweezer_off` + `aod_turn_on`/`aod_turn_off`);
  `sweep_x`/`sweep_y` (replacing `aod_sweep_x`/`aod_sweep_y`); `despawn(entity)`
  (replacing `despawn_atom`/`despawn_trap`/`despawn_shape`); `set_visibility`
  (replacing entity `set_visible`, Timeline `visibility`, and Sequence
  `show_*`/`hide_*` — pass a bool); `mark` (replacing Sequence `marker` and
  Timeline `event`); `fire_gate(..., zone=)` (replacing `gate`/`gate_in_zone`).
- **Property animations are verbs, consistent across Scene/Sequence/Timeline.**
  `animate_color` / `animate_opacity` / `animate_intensity` everywhere (was
  Scene `animate_atom_color`/`animate_atom_opacity`/`animate_trap_intensity`,
  Sequence `set_color`/`set_opacity`/`set_intensity`, Timeline
  `color`/`opacity`/`intensity`). Camera ops are `move_camera`/`zoom_camera`/
  `rotate_camera` on Timeline too (was `camera_center`/`camera_zoom`/
  `camera_rotation`) and Scene `animate_camera` → `move_camera`. `move_x`/
  `move_y` single-axis shortcuts restored on `Sequence`. Entity-handle instant
  setters (`atom.set_color`, …) are unchanged.
- **`Sequence` move verbs are unified.** One `seq.move(entity, delta, …)`
  dispatches on the entity (atoms move directly; traps/tweezers carry any bound
  atom), with timing via `duration=` (pinned) or `velocity=`/`acceleration=`/
  `jerk=` (bounded) and an optional `profile=`. `move_path(entity, …)` replaces
  the per-type path moves, and `teleport(entity, pos)` the instant ones. Removed:
  `move_atom`/`move_trap`/`move_tweezer` (+ `_x`/`_y`/`_in`/`_path`/
  `_with_profile`), `place_atom`, `teleport_tweezer`. Camera verbs are
  `move_camera`/`zoom_camera`/`rotate_camera` (was `set_camera_center`/`_zoom`/
  `_rotation`). `Scene` live moves and entity `.move_in()` are unchanged.
- **Trap helpers are uniform.** `Scene.create_aod_grid` is renamed
  `Scene.create_trap_tensor_grid`; both it and `Scene.create_trap_grid` now
  take `kind=TrapKind.STATIC` (pass `DYNAMIC` for tweezers) and return the list
  of `Trap` handles instead of a count — matching `create_trap_array`.

## v0.10.0

Breaking change (pre-1.0). Tracks atomdance-rs v0.10.0: first-class scene
objects, AOD-as-shape, and the gate timeline lane.

### Breaking
- **AOD is a drawn overlay, not a trap manager.** `AodArray` is removed. Create
  AODs with `Scene.add_aod(...)`, which returns a first-class `Aod` (tone-defined
  spots: `anchor` + `x_tones` / `y_tones`); sweep and turn on/off act on the
  handle.

### Added
- **First-class scene objects**, owned by the scene, persisted in snapshots and
  re-editable: stored `Aod` (`add_aod`), zones (`add_zone_grid` /
  `add_zone_from_traps` → `SceneZone`), `add_axis` / `add_scale_bar` / `add_grid`
  (→ `SceneAxis` / `SceneScaleBar` / `SceneGrid`), and gates (`add_gate` →
  `Gate`).
- **Gate firing**: `Sequence.gate` / `Sequence.gate_in_zone` (and
  `Scene.fire_gate`) light trap groups, rendering dashed enclosing overlays.
- **Motion-bounded moves**: `Scene.move_atom_in` / `move_trap_in` and the
  `Sequence.move_*_in` family accept `velocity`, `acceleration`, or `jerk` to
  bound a move. New example `16_move_profiles`.
- `Timeline` — the direct schedule-authoring entry point alongside `Sequence`.
  Place `move` / `color` / `opacity` / `intensity` / `visibility` / camera /
  `event` segments at absolute start + duration; query with `total_duration`,
  `track_duration`, `ops_count`; overlapping a single channel raises. Play with
  `Scene.play_timeline`. New examples `14_timeline_direct`, `15_timeline_inspect`.

### Changed
- Zone labels render at a fixed text size instead of scaling with trap spacing.

## v0.9.0

Breaking change (pre-1.0). Tracks the atomdance-rs schedule redesign.

### Changed
- **Positions are physical.** `animate_*position` is removed; move entities
  with `Scene.move_atom_in` / `move_trap_in`, the handle method `.move_in`, or
  `Sequence.move_*_in`. Easing now applies only to colour / opacity /
  intensity / camera.
- Repository reorganised into `library/` (the `atomdance` package) and
  `player/` (the standalone `atomdance-player` CLI).

### Added
- `Sequence.wait` / `wait_all` — idle/dwell and a timed barrier.
- `Sequence.move_tweezer_in` / `move_atom_in` / `move_trap_in` —
  explicit-duration physical moves.
- `Sequence.duration(scene)` and module-level `move_duration` — duration queries.
- `Scene.animate_atom_opacity`.
- Examples `11_schedule`, `12_wait_and_sync`, `13_timing`.
