# pom2games

**New games for the Apple II — motocross, shoot'em up, survival, brick-breakers,
dungeons, pinball and more. Play them right now in your browser.**

[![build](https://github.com/habib256/pom2games/actions/workflows/build.yml/badge.svg)](https://github.com/habib256/pom2games/actions/workflows/build.yml)
[![latest release](https://img.shields.io/github/v/release/habib256/pom2games?label=latest%20release)](https://github.com/habib256/pom2games/releases)
[![licence: GPL-3.0](https://img.shields.io/badge/licence-GPL--3.0-blue.svg)](LICENSE)

<p align="center">
  <a href="https://habib256.github.io/pom2/wasm/?preset=ii%2B&url=https://raw.githubusercontent.com/habib256/pom2games/main/dist/DIRTBIKE.dsk"><img src="games/dirtbike/screenshots/demo1.gif" width="560" alt="DIRTBIKE: the demo rider jumps a hill in pixel-smooth HGR scrolling"></a>
</p>

Every **▶ Play** link below boots the game in
[POM2 for the web](https://habib256.github.io/pom2/wasm/) on the right machine:
nothing to download, nothing to type. Free software (GPL-3.0), written in 6502
assembly and C; DIRTBIKE and ChromaBreak are tested on a real //e.

[Games](games/) · [Technical demos](demos/) · [Development kit](dev/) · [Game disks](dist/) · [Demo disks](dist/demos/)

## 🆕 Just released

<table>
<tr>
<td align="center" width="33%"><img src="games/dirtbike/screenshots/demo1.gif" width="260" alt="DIRTBIKE demo"></td>
<td align="center" width="33%"><img src="games/chromabreak/screenshots/demo1.gif" width="260" alt="ChromaBreak demo"></td>
<td align="center" width="33%"><img src="games/micro-sokoban/screenshots/1.3/demo1.gif" width="260" alt="MICRO-SOKOBAN demo"></td>
</tr>
<tr>
<td align="center"><b>🏍️ DIRTBIKE 1.1</b><br>Motocross with real physics, now with paddles<br><a href="https://habib256.github.io/pom2/wasm/?preset=ii%2B&url=https://raw.githubusercontent.com/habib256/pom2games/main/dist/DIRTBIKE.dsk">▶ Play</a> · <a href="https://github.com/habib256/pom2games/releases/tag/dirtbike-1.1">release</a></td>
<td align="center"><b>🌈 ChromaBreak 1.1</b><br>16-colour brick-breaker, smooth joystick<br><a href="https://habib256.github.io/pom2/wasm/?preset=iie&url=https://raw.githubusercontent.com/habib256/pom2games/main/dist/CHROMABREAK.po">▶ Play</a> · <a href="https://github.com/habib256/pom2games/releases/tag/chromabreak-1.1">release</a></td>
<td align="center"><b>📦 MICRO-SOKOBAN 1.3</b><br>454 puzzles, sturdier saves<br><a href="https://habib256.github.io/pom2/wasm/?preset=ii%2B&url=https://raw.githubusercontent.com/habib256/pom2games/main/dist/MICRO-SOKOBAN.dsk">▶ Play</a> · <a href="https://github.com/habib256/pom2games/releases/tag/micro-sokoban-1.3">release</a></td>
</tr>
</table>

## 🎮 All the games

| | Game | Machine | |
|---|---|---|---|
| 🏍️ | [**DIRTBIKE**](games/dirtbike/README.md) — side-view motocross, 30 tracks, flips and wheelies | II+ 48 KB | [▶ Play](https://habib256.github.io/pom2/wasm/?preset=ii%2B&url=https://raw.githubusercontent.com/habib256/pom2games/main/dist/DIRTBIKE.dsk) |
| 👾 | [**WARGALAGA II**](games/wargalagaii/README.md) — Warblade-style shooter, 100 levels, bosses, Mockingboard | //e or //c 128 KB | [▶ Play](https://habib256.github.io/pom2/wasm/?preset=iie&url=https://raw.githubusercontent.com/habib256/pom2games/main/dist/WARGALAGAII.po) |
| 🤖 | [**ROBOT SPACE STATION**](games/robotspacestation/README.md) — program maintenance drones from the inside: logic gates, chips you burn, twenty missions | //e or //c 128 KB, mouse | [▶ Play](https://habib256.github.io/pom2/wasm/?preset=iie&url=https://raw.githubusercontent.com/habib256/pom2games/main/dist/ROBOTSTATION.po) |
| 🏔️ | [**NEOWILDERNESS XL**](games/neowilderness/README.md) — *Wilderness* (1985) reborn in 16-colour 3D | //e or //c 128 KB | [▶ Play](https://habib256.github.io/pom2/wasm/?preset=iie&url=https://raw.githubusercontent.com/habib256/pom2games/main/dist/NEOWILDERNESSXL.po) |
| 🌈 | [**CHROMABREAK**](games/chromabreak/README.md) — 60 sectors in double hi-res at 30 fps | //e or //c 128 KB | [▶ Play](https://habib256.github.io/pom2/wasm/?preset=iie&url=https://raw.githubusercontent.com/habib256/pom2games/main/dist/CHROMABREAK.po) |
| 🧱 | [**ARKABREAKOUT**](games/arkabreakout/README.md) — ChromaBreak squeezed into 48 KB HGR | II+ 48 KB | [▶ Play](https://habib256.github.io/pom2/wasm/?preset=ii%2B&url=https://raw.githubusercontent.com/habib256/pom2games/main/dist/ARKABREAKOUT.dsk) |
| 💡 | [**LIGHT3DBALL**](games/light3dball/README.md) — keep the ball alive down a 3D corridor | II+ 48 KB | [▶ Play](https://habib256.github.io/pom2/wasm/?preset=ii%2B&url=https://raw.githubusercontent.com/habib256/pom2games/main/dist/LIGHT3DBALL.dsk) |
| 🐉 | [**MAZE3D**](games/maze3d/README.md) — wire-frame dungeon crawler, a dragon at the bottom | II+ 48 KB | [▶ Play](https://habib256.github.io/pom2/wasm/?preset=ii%2B&url=https://raw.githubusercontent.com/habib256/pom2games/main/dist/MAZE3D.dsk) |
| 🗡️ | [**ROGUE**](games/rogue/README.md) — roguelike from POM1: 13 floors, a demon, sounds (on a Mockingboard if present); on the E-Z Color (TMS9918A) card in any slot, or in double hi-res | II+ 48 KB + E-Z Color, or //e //c 128 KB | [disk](dist/ROGUE.dsk) |
| 📦 | [**MICRO-SOKOBAN**](games/micro-sokoban/README.md) — 454 Microban puzzles and a tutorial | II+ 48 KB | [▶ Play](https://habib256.github.io/pom2/wasm/?preset=ii%2B&url=https://raw.githubusercontent.com/habib256/pom2games/main/dist/MICRO-SOKOBAN.dsk) |
| ♟️ | [**CHESS**](games/chess/README.md) — play the computer, a friend, or watch | II+ 48 KB | [▶ Play](https://habib256.github.io/pom2/wasm/?preset=ii%2B&url=https://raw.githubusercontent.com/habib256/pom2games/main/dist/CHESS.dsk) |
| 🎯 | [**PINBALL**](games/pinball/README.md) — Bill Budge's Pinball Construction Set, with mouse | II+ 48 KB or //c | [▶ Play](https://habib256.github.io/pom2/wasm/?preset=ii%2B&url=https://raw.githubusercontent.com/habib256/pom2games/main/dist/PINBALL.dsk) |
| 🐍 | [**SNAKE**](games/snake/README.md) — the classic, five levels, in 9.5 KB of C | II+ 48 KB | [▶ Play](https://habib256.github.io/pom2/wasm/?preset=ii%2B&url=https://raw.githubusercontent.com/habib256/pom2games/main/dist/SNAKE.dsk) |

<table><tr>
<td><img src="games/wargalagaii/screenshots/demo.png" width="200" alt="WARGALAGA II"></td>
<td><img src="games/neowilderness/screenshots/sierra-nevada.png" width="200" alt="NEOWILDERNESS XL"></td>
<td><img src="games/maze3d/screenshots/game.png" width="200" alt="MAZE3D"></td>
<td><img src="games/pinball/screenshots/editor.png" width="200" alt="PINBALL"></td>
<td><img src="games/robotspacestation/screenshots/drone.png" width="200" alt="ROBOT SPACE STATION"></td>
<td><img src="games/rogue/screenshots/dungeon.png" width="200" alt="ROGUE on the E-Z Color card"></td>
</tr></table>

## 💾 On a real Apple II or another emulator

Take the disks from the [Releases](https://github.com/habib256/pom2games/releases)
or from [`dist/`](dist/): `.dsk` files are DOS 3.3 floppies for an Apple II+
or later, `.po` files are ProDOS volumes for an enhanced //e or //c with 128 KB.
They boot in AppleWin, MAME or Virtual ][, from a floppy or a floppy
emulator. On **MiSTer**, use the `.woz` twins in [`dist/woz/`](dist/woz/).

## Technical demos

[Graphics, audio and physics demos](demos/) have their own build and test targets.
Try [HGR](dist/demos/HGR.dsk) on the II+ or [DHGR](dist/demos/DHGR.dsk) on a 128 KB //e or //c.
Their [WOZ images](dist/demos/woz/) are separate from the game disks.
For a first assembly or C project, start with [Hello or the minimal examples](dev/examples/).

## Apple II applications

[MB Tracker](https://github.com/habib256/tool4pom2/tree/main/mbtracker)
and [Logo](https://github.com/habib256/tool4pom2/tree/main/logo) now live in
[tool4pom2](https://github.com/habib256/tool4pom2), including their
[bootable disks and WOZ images](https://github.com/habib256/tool4pom2/tree/main/images).
The games still share the AYS audio engine and graphics libraries under `dev/`.

## 🛠️ For developers

Everything builds from source with [cc65](https://cc65.github.io/), Python 3 and a
C/C++ compiler (`fhpack` for the LZ4FH titles, `a2run` for the tests);
the shared libraries, the headless emulator `a2shot` and the test harness live
in [`dev/`](dev/). Each game folder has its own `README.md`, most also a
`TODO.md`.

    make                 # games, demos and Hello
    make games           # games only
    make demos           # graphics, audio and physics
    make test-games      # fast tests for games
    make test-demos      # tests for all nine demos
    make -C games/chess run    # build one game and run it in POM2
    make test            # fast tests (make test-all: both tiers, about an hour)
    make check           # rebuild those disks, fail if dist/ does not match

The [WILDERNESS II+](games/wilderness/README.md) build uses local drawings
and works offline. `make -C games/wilderness preview` creates a playtest
archive in `games/wilderness/build/`. Comparisons with the 1985 game use
separate reference files. NEOWILDERNESS XL still fetches the original
assets on its first build. Only the XL disk is in `dist/`.

Builds are byte-for-byte reproducible on macOS and Linux; CI runs `make check`
and `make test-all` on every push.

## Licences and credits

Code: GPL-3.0 ([LICENSE](LICENSE)), VERHILLE Arnaud. Pinball Construction Set:
Bill Budge (1982, his MIT-licensed sources in [`games/pinball/upstream/`](games/pinball/upstream/)).
*Wilderness*: Electric Transit (1985). Inspirations: *Dirt Bike* (Brad Quick),
*The Light Corridor*. Microban levels:
David W. Skinner. Chess pieces: cc65-Chess (Stefan Wessels, Oliver Schmidt,
Frank Gebhart). Sprites: SCROLL-O-SPRITES by Quale (CC-BY-3.0; also ROGUE's
tiles and sprites), ROGUE's demon: Hexany Ives' Monster Menagerie (CC0).
E-Z Color Graphics Interface: Steve Ciarcia (BYTE, August 1982). Font:
Beautiful Boot, Michael Pohoreski.

The Apple II ROMs (`dev/tools/a2shot/roms/`) and DOS 3.3 system tracks
(`dev/tools/dos33_system.bin`) are works of Apple Computer, Inc., taken from
POM2 where they are already published. `dev/tools/a2shot/sdk/` contains the
compiled POM2 core (GPL-3.0).
