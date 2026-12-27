# WARGALAGA II — work plan

Target: Apple //e enhanced and //c, 128 KB, 65C02, ProDOS, double-buffered
HGR everywhere, 30 fps NTSC (2 refreshes a frame; 25 in PAL, game 17 %
slower, accepted), with or without a Mockingboard, keyboard and joystick (no
mouse), 140 KB disk.
Reasons and memory map: [README](README.md). Rules taken from Warblade:
[docs/warblade-reference.md](docs/warblade-reference.md).

Project model: [CHROMABREAK](../chromabreak/README.md) for the ProDOS boot,
`/RAM`, the //e and //c timing, the joystick read during the wait;
[DIRTBIKE](../dirtbike/README.md) for the bit-exact Python oracle model, the
"rewrite only what changes" rendering and the lots.
Performance threshold: a measured 5 % gain is worth doing.

Legend: `[lib]` = to add or change in `dev/lib` (shared, with its test in
`dev/tests` and its line in the lib's README); `[game]` = specific to the
game, in `wargalagaii/src` or `tools`.

See [CHANGELOG.md](CHANGELOG.md) for completed work.

## Deviations to validate

### Lot 6

- **Deviations to validate**:
  - **Music at 25 Hz** (`MUS_HZ` of `tools/sound.py`, the song's `SPEED`
    follows) instead of PT3's usual 50 Hz: half the CPU. Late frames,
    normal player, 600 frames (measured at lot 6): level 97 — without a
    card 96, PT3 50 Hz 206, 25 Hz 140; level 100 — 56 / 182 / 113; level 1
    (entry waves) — 78 / 114 / 104. A commercial PT3 module (50 Hz) would
    play at half tempo: set `MUS_HZ = 50` back to play one.
  - Check level 97 with ten shots and a Mockingboard on real hardware.
    In emulation, the three starts in `tests/test_long.py` measure 1.2%
    late frames without the card and 3.7% with it. All six stress cases
    pass the 5% limit. The formation moves one row every 3 to 10 steps
    or every 18 steps on stages with seven divers.

### Lot 7

- **Deviations to validate**:
  - 10 items instead of ~12: no new weapons (the game has three: single,
    double, triple; Quad, Plasma, lasers… would need other shots); EXTRA
    TIME, RANK MARKER, LESS SPEED kept.
  - AUTO FIRE buys autofire for the T gauge's maximum duration (90 s), not
    for good.

### Lot 8

- **Deviations to validate**:
  - The skull ends the station as soon as it is turned (Warblade's flag);
    ESC also leaves.
  - The station's time is counted **per grid** (not for the whole
    station).

### Lot 9

- **Deviations to validate**:
  - Title in HGR (no DHGR, decision 1) and menu text in English, like the
    game.
  - The demo follows the autopilot through levels 1, 3, 4, 8 and 25.
    It holds centre on level 8 to avoid diverting into Meteor Storm.
  - ESC in the game goes back to the title, where a record can be made.
    P or button 1 pauses play.
  - `HIGHSCORES` is read once, rewritten after a record, or when leaving
    the title if the controls or difficulty changed.

### Lot 10

- Moving bosses advance one cell every four to sixteen steps. RAY pauses
  for 32 steps between fast sweeps at half health. The 2,643-step demo
  uses the same six-step repeat as A.

### Lot 11

- Deviations to validate: no gems and no Gem Drop; 250 bill → 200 coin;
  prizes now range from 10,000 to 40,000 points, EXTRA covers 0-94 % (the wiki says
  nothing about 76-94); percentage shown at the top, not under the gauge;
  no Random bonus; 3 sizes × 2 frames of rocks, orange, instead of 49
  drawings.

### Modes and records

- Each mode has eight records. A legacy table belongs to the saved mode.
  EASY is the default and M selects all four modes. R keeps the mode and
  the fire setting, including in practice.

### Lot 14

- [ ] Balance by hand: the ships, the modules and the threat after each
      boss were tuned with a simulated pilot (`tools/model.py`), not by
      players. Since lot 15, 60 games a ship give medians of level 17
      (FALCON), 14 (WASP), 25 (BULL) and 16 (MYSTIC) in NORMAL.
- [ ] All twelve modules at level 97 or against DOOM, with a Mockingboard:
      5.0 % and 5.5 % late frames in emulation, above the 5 % goal.

### Lot 15

- [ ] The prize of the ending (100,000 points, no multiplier) and what ESC
      does there (retire with the end bonuses) are my choices.
- [ ] Memory Station now draws its pairs from 32 kinds, six of them rank
      marks.

## Performance and lib

### Lot 2 — remaining

- **Remaining / to watch**:
  - When the next wave arrives while the previous one settles, up to ~16
    aliens fly. The //e cadence test measured one late frame in NTSC
    and one in PAL over 3,200 refreshes (2026-12-26).
  - The worst case with 10 shots (28,000 + logic 3,400) exceeds the 28,060
    that keep 6,000 cycles for the music under IRQ (lot 4). Leads: skip
    the empty byte columns according to the shift, cheaper stars (~2,300
    cycles, ~1,500 planned), alien data read at a fixed address (the pack
    is copied into `cur_alien` since lot 6) with an `LDA abs,X`.
  - Promote the routines to `[lib]` `dev/lib/hgr/` once stable.

## Memory

- Remaining reserves include ZP `$CF`, `$F0-$FF`, `TXT6` (51 bytes),
  aux `$0200-$07FF`, the aux language card and the ends of the `WG2.AUX`
  zones (see README, Memory). Main RAM: 95 bytes free.

## To check on hardware

Remaining:

- [ ] Validation on real machines (//e enhanced + Mockingboard, //c),
      according to `dev/lib/HARDWARE.md`.

- [ ] //c + Mockingboard 4c: detection wakes the card at `$C403` and may
      hide the slot 4 mouse ROM. Is the VBL interrupt of the mouse firmware
      (our //c clock) still usable? Otherwise: clock from the VIA's T1
      timer (regular, not locked to the VBL: possible tearing at the page
      flip).

### Bug hunt (2026-10-23) — open points

  - **Open, low risk**: on //c, `LDA $C070` (joystick) also acknowledges
    the VBL; an interrupt arriving during that access may be lost (one
    late frame) or, in theory, leave ProDOS facing an unclaimed IRQ. Not
    observed in 3,200 refreshes; to check on hardware (as for CHROMABREAK).
  - **Not tested**: //c with a Mockingboard 4c (two IRQ handlers, mouse +
    VIA): a2shot has no //c, the probe has no card.

## Known repository pitfalls

- Keyboard: read `$C000` then acknowledge with `BIT $C010`; on //e reading
  `$C010` also returns "key held" in bit 7.
- `ldx #191 … dex / bpl` never loops (191 > 127): `cpx #$FF / bne`.
- Lib options tested **by value** (`RWTS_SEI`, `DOS_SEI`,
  `MUL_INIT_BOOT`…): `=0` is the same as absent, set `=1` to enable; a few
  remain `.ifdef` (read the module's header).
- Assembler libs guarded by `.ifref`: include them **at the end** of the
  source, after their callers.
- Cycle-counted loops (speaker, wait): `.assert` that they do not cross a
  page (DIRTBIKE: `tone` straddling a page = notes 20 % too long). Fixed
  addresses of fast modules (CHROMABREAK: `spare.s`): a few bytes of shift
  have already cost a frame.
- Starting values: the CRT zeroes the BSS, **not `LOWBSS`**, which the
  application initialises itself (`dev/lib/ABI.md`); a variable that must
  start from a value goes in `DATA` (DIRTBIKE).
- Aux memory: with `RAMRD` on aux, the code itself is read from aux; a loop
  that reads aux data must exist at both addresses (CHROMABREAK copies its
  sprite loop into both banks). Prefer `AUXMOVE` between two levels.
- IRQ: the handler touches neither the cc65 ZP nor its stack, nor the
  graphics switches; the //c mouse firmware sends 60 IRQ/s (VBL clock);
  the Mockingboard 4c is detected before installing it.
- `PREAD` ($FB1E) counts in an 11-cycle loop: an IRQ in the middle
  (Mockingboard music tick ~1,570 cycles) adds ~140 to the reading. Mask it
  (`php / sei … plp`): the shop drifted downward (2026-10-31, `sh_pread`,
  test "stick centred with the music").
- `$C05E/$C05F` set the mouse on //c if IOUDIS is not set (CHROMABREAK):
  do not touch AN3 in HGR.
- POM2 rereads memory at the end of the frame ("beam racing"): a page flip
  too close shows a page being drawn
  (`dev/tools/a2shot/LETTRE_POM2_AFFICHAGE_MANETTE.md`).

## Decisions (questions closed on 2026-10-22)

1. HGR everywhere, fixed screens included; DHGR later.
2. PAL: the game runs 17 % slower, like CHROMABREAK; no per-second speeds.
3. Armour protects from enemy shots only; a collision kills.
4. 140 KB disk.
5. Without a Mockingboard: sound effects in the game, music outside the
   game only.
6. Four precomputed HGR tints for six small and two big aliens. Four boss
   designs, one for each quarter of the game.
7. No mouse as an input; on //c, its firmware serves only as the VBL clock.
8. Left out of the finished game (lot 15), from Warblade: homing missiles of
   the hurry-up ship, the weapons that need other shots (Quad, Super Triple,
   Plasma, Fire Balls, Laser Beam), Game Secret, Gem Drop, the reward for
   marks in rainbow order, a song of its own for each pack (14 themes serve
   them). Dive paths came in lot 16.
   The level formulas stay in `tools/model.py` (no `tools/levels.py`).
   The rank is paid in points at the end instead of being kept on disk.
