# atomdance-player

The standalone player for [atomdance](../library) scene files. Installs an
`atomdance` command that replays any `.adm` / `.adm.json` scene produced by the
library — interactively, or as an exported image / video — without re-running
the code that built it.

```bash
pip install atomdance-player      # also pulls in the atomdance library
```

## Usage

```bash
atomdance demo.adm                          # play interactively in a window
atomdance demo.adm --info                   # print metadata + timeline summary
atomdance demo.adm --export-image frame.png # render the base frame (PNG)
atomdance demo.adm --export-image frame.svg # ... or SVG
atomdance demo.adm --export-video out.mp4 --fps 60   # needs ffmpeg on PATH
```

`python -m atomdance_player ...` is equivalent to the `atomdance` command.

## Note on naming

This distribution is `atomdance-player`; the importable library distribution is
`atomdance`. The `atomdance` **command** ships here, while the `atomdance`
**import package** is the library — a console script and an import package never
collide. The two distributions are version-locked (`atomdance==<this version>`);
upgrade them together.
