# pom2games

**New games for the Apple II.** Play the three [released games](#released-games)
in your browser or follow the [games in development](#games-in-development).

[![build](https://github.com/habib256/pom2games/actions/workflows/build.yml/badge.svg)](https://github.com/habib256/pom2games/actions/workflows/build.yml)
[![latest release](https://img.shields.io/github/v/release/habib256/pom2games?label=latest%20release)](https://github.com/habib256/pom2games/releases)
[![licence: GPL-3.0](https://img.shields.io/badge/licence-GPL--3.0-blue.svg)](LICENSE)

## Released games

Click a screenshot or **▶ Play in POM2** to start the game in your browser.
POM2 loads the released disk automatically.

| ChromaBreak 1.1 | Micro-Sokoban 1.3 | Dirt Bike 1.1 |
|:---:|:---:|:---:|
| [<img src="games/chromabreak/screenshots/demo1.gif" width="260" alt="Play ChromaBreak in POM2">][play-chromabreak] | [<img src="games/micro-sokoban/screenshots/1.3/demo1.gif" width="260" alt="Play Micro-Sokoban in POM2">][play-micro-sokoban] | [<img src="games/dirtbike/screenshots/demo1.gif" width="260" alt="Play Dirt Bike in POM2">][play-dirtbike] |
| [**▶ Play in POM2**][play-chromabreak] | [**▶ Play in POM2**][play-micro-sokoban] | [**▶ Play in POM2**][play-dirtbike] |
| Smash bricks across 60 sectors in 16 colours. | Push crates onto their targets in 454 Microban puzzles. | Race the clock and land jumps on 30 motocross tracks. |
| Press `K` to start with the keyboard. Use the arrow keys to move the paddle. | Press `Space` to start. Use the arrow keys to move and push. | Hold `A` to accelerate. Lean with `J` and `L` and brake with `Space`. |
| [Controls](games/chromabreak/README.md#controls) · [Release](https://github.com/habib256/pom2games/releases/tag/chromabreak-1.1) | [Controls](games/micro-sokoban/README.md#controls) · [Release](https://github.com/habib256/pom2games/releases/tag/micro-sokoban-1.3) | [Controls](games/dirtbike/README.md#controls) · [Release](https://github.com/habib256/pom2games/releases/tag/dirtbike-1.1) |

[play-chromabreak]: https://habib256.github.io/pom2/wasm/?preset=iic-pal&disk=bundled_disks/CHROMABREAK.po
[play-micro-sokoban]: https://habib256.github.io/pom2/wasm/?preset=iic-pal&disk=bundled_disks/MICRO-SOKOBAN.dsk
[play-dirtbike]: https://habib256.github.io/pom2/wasm/?preset=iic-pal&disk=bundled_disks/DIRTBIKE.dsk

### On a real Apple II or another emulator

Download the disk from the game's **Release** link above. ChromaBreak (`.po`)
requires an enhanced Apple //e or //c with 128 KB. Micro-Sokoban and Dirt Bike
(`.dsk`) run on an Apple II+ with 48 KB or later. Dirt Bike and ChromaBreak
have also been tested on a real //e.

## Games in development

**These games have no public release yet and are not available to play online.**
Each title links to the project's development notes.

| Project | Description | Target machine |
|---|---|---|
| [ARKABREAKOUT](games/arkabreakout/README.md) | A 48 KB version of ChromaBreak in hi-res | II+ 48 KB |
| [CHESS](games/chess/README.md) | Chess against the computer or a friend, with a spectator mode | II+ 48 KB |
| [CUTROPE](games/cutrope/README.md) | Cut ropes and bounce candy into a frog's mouth across 25 levels | II+ 48 KB |
| [LIGHT3DBALL](games/light3dball/README.md) | Keep a ball in play down a 3D corridor | II+ 48 KB |
| [MAZE3D](games/maze3d/README.md) | A wireframe dungeon with a dragon at the bottom | II+ 48 KB |
| [NEOWILDERNESS XL](games/neowilderness/README.md) | A 16-colour 3D adaptation of *Wilderness* (1985) | //e or //c 128 KB |
| [PINBALL](games/pinball/README.md) | Bill Budge's Pinball Construction Set with mouse support | II+ 48 KB or //c |
| [ROBOT SPACE STATION](games/robotspacestation/README.md) | Wire logic gates inside maintenance drones to complete 20 missions | //e or //c 128 KB, mouse |
| [ROGUE](games/rogue/README.md) | Explore 13 dungeon floors and face a demon | II+ 48 KB with E-Z Color, or //e or //c 128 KB |
| [SNAKE](games/snake/README.md) | Five levels of classic Snake in 9.5 KB of C | II+ 48 KB |
| [WARGALAGA II](games/wargalagaii/README.md) | A space shooter with 100 levels, bosses and Mockingboard audio | //e or //c 128 KB |
| [WILDERNESS II+](games/wilderness/README.md) | Survive a plane crash and navigate to the ranger station | II+ 48 KB |

<table><tr>
<td><img src="games/wargalagaii/screenshots/demo.png" width="200" alt="WARGALAGA II"></td>
<td><img src="games/neowilderness/screenshots/sierra-nevada.png" width="200" alt="NEOWILDERNESS XL"></td>
<td><img src="games/maze3d/screenshots/game.png" width="200" alt="MAZE3D"></td>
<td><img src="games/pinball/screenshots/editor.png" width="200" alt="PINBALL"></td>
<td><img src="games/robotspacestation/screenshots/drone.png" width="200" alt="ROBOT SPACE STATION"></td>
<td><img src="games/rogue/screenshots/dungeon.png" width="200" alt="ROGUE on the E-Z Color card"></td>
</tr></table>

## Technical demos

[Graphics, audio and physics demos](demos/) have their own build and test targets.
Try [HGR](dist/demos/HGR.dsk) on the II+ or [DHGR](dist/demos/DHGR.dsk) on a 128 KB //e or //c.
With an E-Z Color card (TMS9918A), try the [nine demos from POM1](demos/ezcolor/) on [EZCOLOR](dist/demos/EZCOLOR.dsk).
Their [WOZ images](dist/demos/woz/) are separate from the game disks.
For a first assembly or C project, start with [Hello or the minimal examples](dev/examples/).

## Apple II applications

[MB Tracker](https://github.com/habib256/tool4pom2/tree/main/mbtracker)
and [Logo](https://github.com/habib256/tool4pom2/tree/main/logo) now live in
[tool4pom2](https://github.com/habib256/tool4pom2), including their
[bootable disks and WOZ images](https://github.com/habib256/tool4pom2/tree/main/images).
The games still share the AYS audio engine and graphics libraries under `dev/`.

## 🛠️ For developers

The [games](games/) are written in 6502 assembly and C. Build them with
[cc65](https://cc65.github.io/), Python 3 and a C/C++ compiler.
The [development kit](dev/) includes the shared libraries, the headless
emulator `a2shot`, the test harness, `fhpack` for LZ4FH titles and `a2run` for tests.

[`dist/`](dist/) contains development builds, including [WOZ images for MiSTer](dist/woz/).
For published versions, use the [release links](#released-games) above.

    make                 # games, demos and Hello
    make games           # games only
    make demos           # graphics, audio and physics
    make test-games      # fast tests for games
    make test-demos      # tests for all ten demos
    make -C games/dirtbike run    # build one game and run it in POM2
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
