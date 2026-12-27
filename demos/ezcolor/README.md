# E-Z Color demos — POM1's TMS9918 demos on the Apple II

*[← demos](../README.md)*

The nine TMS9918 demos of [POM1](https://github.com/habib256/pom1) (Apple-1 +
P-LAB graphic card) on one DOS 3.3 disk, for an Apple II with the **E-Z Color
Graphics Interface** (TMS9918A). The card is found in any slot but 3. The
picture is on the card's own monitor; the Apple screen shows the menu and the
keys. Without the card, a message says so.

```sh
make -C demos/ezcolor        # dist/demos/EZCOLOR.dsk and its WOZ twin
make -C demos/ezcolor run    # POM2, ][+ with the card in slot 4: Display > Card Monitor
make -C demos/ezcolor test
```

| Key | Demo | VDP mode | Keys (ESC = menu) |
| --- | --- | --- | --- |
| 1 | LIFE: Conway's Game of Life, 14 patterns | Graphics I | space pause, `.` step, R restart, other = next pattern |
| 2 | MANDEL: Mandelbrot set, about 5 minutes a picture, then the colours cycle | Graphics II | after the picture: next of 4 zones |
| 3 | PLASMA: 12 effects, 15 s each | Graphics I | |
| 4 | VAGUE: a boat on a wave of tiles | Graphics I | |
| 5 | NYAN: Nyan Cat, 12 frames | Multicolor | |
| 6 | SPLIT: two palettes on one screen (fifth-sprite flag) | Graphics I | |
| 7 | STARS: 32-sprite star field, three speeds | Graphics I | |
| 8 | SCREEN1: text, reverse, character set, sprites, input line (C) | Graphics I | type a line, RETURN; empty line = menu |
| 9 | ANIMALS: four 16x16 sprites on the bitmap screen (C) | Graphics II | |

## How they were ported

Sources: POM1 @ `662486c`, `sketchs/tms9918/demo_*`. The algorithms and data
are unchanged. What differs:

- Every `$CC00`/`$CC01` access goes through the helpers of
  [`ezcolor.asm`](../../dev/lib/apple2/ezcolor.asm), patched to the card's slot
  and padded to POM1's 22 cycles. PLASMA's frame loop keeps its own faster
  store (19 cycles), patched the same way.
- HELLO BLOADs a demo at `$6000` and CALLs it; it returns to the menu.
  [`ezdemo.inc`](src/ezdemo.inc) and [`ezdemo_lib.inc`](src/ezdemo_lib.inc)
  hold the shared start and end.
- SPLIT no longer leaves by itself after 10 s and cannot hang if the flag is missed.
- STARS exists in POM1 only as a program image: `src/stars.s` was rewritten from
  its disassembly.
- The two C demos use the needed part of POM1's `tms9918c` runtime, in
  `src/tms9918c/`.

POM1's two `hello` templates and the Rogue and Galaga diagnostics are not demos
and are left out. Tested on the POM2 core, not on a real card.

## Credits

- MANDEL, PLASMA and the NYAN frames: after J.B. Langston,
  [TMS9918A examples](https://github.com/jblang/TMS9918A). Plasma routines and
  patterns: Cruzer / Camelot.
- C runtime and SCREEN1: Antonino "Nino" Porcino,
  [apple1-videocard-lib](https://github.com/nippur72/apple1-videocard-lib)
  (upstream licence unspecified).
- ANIMALS sprites: SCROLL-O-SPRITES by Quale, CC-BY-3.0.
- POM1 versions and this port: VERHILLE Arnaud, [GPL-3.0](../../LICENSE).
