# lib/apple2 — Apple II equates + shared primitives (asm)

*[← dev](../../README.md)*

Assembly primitives for the Apple II: hardware equates, text, keyboard,
timing, sound, joystick and DOS commands. `hgr.asm` initialises native
video; `exit.asm` restores the zero page to hand control back to DOS cleanly.

**Neighbours:** [`../apple2c/`](../apple2c/) is the C mirror;
[`../hgr/`](../hgr/) provides HGR text and sprites.

## Files

- **`apple2.inc`** — hardware + ROM + DOS equates, the `APPLE2_PREAMBLE`
  (`BRUN` program) and `APPLE2_PREAMBLE_CALL` (program launched by `CALL`, which
  leaves the stack alone) macros.
- **`zp.inc`** — the 8 shared ZP bytes (`tmp`, `tmp2`, `print_ptr_*`,
  `mul_*`, `prng_*`), at the start of the ZEROPAGE segment.
- **`print.asm`** — `print_str_ax`: ASCIIZ string via COUT.
- **`print_num.asm`** — `print_byte_dec`: byte as three digits via COUT
  (`byte_to_dec` conversion from `lib/math/dec.asm`, included by the file).
- **`kbd.asm`** — `wait_key` (blocking), `poll_key` (non-blocking) and
  `kbd_upcase` (lower case → upper case folding).
- **`delay.asm`** — `delay_ms_a`: ~A milliseconds at 1.0205 MHz.
- **`hgr.asm`** — `hgr_init`, `hgr_init_clear`, `hgr_page1/2`, `text_restore`,
  `native_video` (on IIe/IIc, resets the 80STORE/80COL/RAMRD/
  RAMWRT/DHGR switches to native video before any mode change; nothing on II+),
  and the `HGR_CLEAR_LOOP` macro (8 KB from page X with byte A, eight
  self-modified absolute STAs per pass, ~46,000 cycles, no zero page) shared
  by `hgr_init_clear`, `clear_hgr` (lib/hgr) and `hgr_clear` (C).
  `HGR_CLEAR_LOOP 8` runs 8 groups of 8 pages instead of 4: both HGR pages
  ($2000-$5FFF from X = $20) in one loop, ~92,000 cycles, 74 bytes (the
  physics examples' `clear_pages`); without an argument the macro is
  byte-identical to the 4-group loop. The macro is defined in `hgr.asm`, so
  a routine that uses it goes after `.include "hgr.asm"`.
- **`exit.asm`** — `apple2_zp_save`, `apple2_exit`, `apple2_return`;
  on IIe/c, turns off RAMRD/RAMWRT, 80STORE, 80 columns and DHGR before
  restoring the RESET vector and the zero page in main memory.
  Entry assumes code and stack in the main bank; the extended
  switches are not touched on II/II+. The text window and the cursor are
  kept: restore its width if the program changed it for 80 columns.
  `APPLE2_EXIT_HOOK` (defined before the include) names a routine called
  after the restore, before returning to DOS (also on Ctrl-RESET).
  `apple2_reboot` (`.ifref`), for a program that took DOS's memory and
  cannot return to it: native screen, the quit mark "QU" at
  `EXIT_REBOOT_MARK` (the disk's HELLO checks it and ends at the prompt),
  `JMP $Cn00` of the boot drive's slot (`DOS_IOB_SLOT`, 0 → 6), read when
  it runs, or latched at start by `APPLE2_REBOOT_INIT` (apple2.inc) when DOS
  is overwritten later. `EXIT_REBOOT_IIE` adds the //e/c switch reset (LC
  ROM, RAMRD/RAMWRT main, 80COL and DHGR off) for a //e-only program;
  `EXIT_REBOOT_ONLY = 1` assembles that routine alone, in the segment
  current at the include (no ZP snapshot, no BSS). ROGUE.DHGR (latched,
  IIE, mark `$0FFE`, included after `plat_quit`, which falls into it),
  DIRTBIKE (read at quit: RWTS stays; mark `$8000`, in its menu overlay).
  `APPLE2_SOFTEV target` (apple2.inc) points Ctrl-RESET at any routine.
- **`sound.asm`** — `tone`: square-wave beep on the speaker.
- **`auxmem.asm`** — 128 KB //e / //c (65C02): `aux_store`,
  `aux_fetch_pages`, `aux_fetch_chunked` and the `AUXMOVE` macro; see
  [Auxiliary memory](#auxiliary-memory-auxmemasm).
- **`auxdetect.asm`** — `aux_detect` (`.ifref`, NMOS, safe on a II /
  II+): C = 1 when 128 KB of auxiliary RAM answers (//e extended 80-column
  card, //c), a write test through 80STORE + HIRES + PAGE2 that a 1 KB card
  and a 64 KB //e fail; `aux_detect_probe` = the test without the ROMID1
  check; `AUX_DETECT_RESTORE = 1` puts the three bytes back. ROGUE's
  launcher (byte-identical to its old `has_128k`). C counterpart:
  `_dhgr_capabilities` in `../hgrc/dhgr_asm.s` (cc65, `ptr1`).
- **`duet.asm`** — two voices on the speaker (time sharing, 33 cycles
  per pass, self-modified counts), assembled under `.org DUET_BASE` in its
  own page: `DUET_PLAY` (A = melody, X = bass, Y = slices),
  `DUET_KEYS`, `DUET_SLICE`. ARKABREAKOUT ($1300) and CHROMABREAK ($0310).
- **`mb_irq.asm`** — Mockingboard music on the VIA's timer 1 interrupt
  (ProDOS `ALLOC_INTERRUPT` or an own `$03FE`/`$FFFE` vector): `mb_irq_start`,
  `mb_irq_stop`, shadowed AY writes `mb_put` / `mb_forget`, `mb_hush` before
  disk I/O; see [Mockingboard music service](#mockingboard-music-service-mb_irqasm).
  WARGALAGA II (extracted from it, byte-identical).
- **`ezcolor.inc`** / **`ezcolor.asm`** — the E-Z Color Graphics Interface
  (TMS9918A card): `ez_detect`, VDP access helpers patched to the slot,
  fills/copies, VBL macros; see [E-Z Color (TMS9918A) card](#e-z-color-tms9918a-card).
  The drivers above it: [`../tms9918/`](../tms9918/README.md).
- **`aysong.asm`** — the AYS song player (`ays_init`, `ays_tick`, `ays_stop`,
  `ays_mute`, `ays_pos`, `ays_set_pos`), 3 or 6 voices, bit-exact with
  `dev/tools/audio/aysong.py`; format in [AYSONG_FORMAT.md](AYSONG_FORMAT.md);
  see [AYS song player](#ays-song-player-aysongasm).
- **`vapor.asm`** — `vapor_mark`, `vapor_sync`, `vapor_count`: the vapor
  lock, a frame sync through the floating bus on a II, II+ or //e (SNAKE);
  `vapor_mark_both`, `vapor_pace_init`, `vapor_pace` (`.ifref`): page
  flips in the vertical blank at a constant tick rate (the dev/examples
  lander, rope, catapult, halfpipe).
  See [Vapor lock](#vapor-lock-frame-sync-on-a-ii--ii).
- **`joy.asm`** — `read_stick`, `stick_dir`: joystick (two paddles);
  `read_stick_fast` (DIRTBIKE) returns as soon as both timers have
  run out (0.1-2.8 ms instead of 6 ms), on its own scale (~0..80, centre
  ~40): calibrate on the rest position. `joy_x`/`joy_y`/`joy_cnt` may
  be zero-page aliases. `stick_key` turns the stick and its buttons into
  one-shot key events (CHESS); `joy_buttons` gives held and newly pressed
  buttons.
  `read_stick_x` reads the X axis alone in the Monitor's PREAD loop (11
  cycles a count): `joy_x` = 0..255, ~128 centred, the ROM's scale — 35/11
  ≈ 3.2 times `read_stick_fast`'s counts, so a dead zone or a gain tuned
  on `read_stick_fast` is multiplied by 3.2 (the dev/examples: `JOY_DEAD`
  12 → 38 for lander and halfpipe, 4 → 13 for rope, whose pin now follows
  128 + d instead of 128 + 3 d; catapult's power d / 2 + 8 → d / 8 + d / 32
  + 8, its "moved" threshold 5 → 16). It costs what the X timer lasts
  (~11 · count + 20 cycles, ~1,430 centred): it no longer waits for a Y
  timer that runs longer than X's, and counts 3.2 times finer, but the RC
  time itself stays — with a centred stick a frame costs what it did with
  `read_stick_fast` (~1,450). C = 1 (255) when the timer still runs after
  255 counts: no stick, or pushed past the full scale; detect the stick
  with `read_stick_fast` (a 255 × 35-cycle window) at start, as the
  examples do, then take the rest position with `read_stick_x`.
  `python3 dev/tests/test_joy_x.py`.
- **`rwts.asm`** — `rwts_read`, `rwts_write`, `rwts_cmd`, `rwts_read_tslist`,
  `rwts_find_file`: DOS 3.3 sectors directly through RWTS (without reading the
  catalog at run time: `dev/tools/dos33patch.py` writes the T/S lists
  or the sectors into the program after the disk is built; DOS's IOB, boot
  drive, `RWTS_RETRIES` attempts, zero page kept with `RWTS_KEEP_ZP`,
  interrupts masked during each access with `RWTS_SEI`, for
  programs that enable them, such as the //c mouse),
  with no zero page of its own. The IOB address is requested from `$03E3` on the first
  call and then kept: `$03E3` reads it from the file manager's memory,
  which a game may later reclaim (DIRTBIKE). Used by DIRTBIKE
  and MICRO-SOKOBAN. `rwts_sectors` (A = 1 read / 2 write, X = count)
  reads or writes a save file's data sectors listed in the program's
  `RWTS_SEC_T` / `RWTS_SEC_S` tables (`dos33patch.py --sectors`), pages from
  `rwts_page` up (45 B); `rwts_write_tslist` writes a file in place through
  its T/S list, bounded by `rwts_count` (66 B). DIRTBIKE's `hof_read` /
  `hof_save` / `hof_sector` stay its own: 57 B against 16 + 45 with
  `rwts_sectors` (+4 B of resident RAM it does not have).
- **`initials.asm`** — `ini_key`: high-score initials entry, one key at a
  time (letters, ←/→ and DELETE, ↑/↓ cycle the letter, RETURN/ESC end:
  C = 1); `INI_LEN` (3), `INI_CHARS`/`INI_CHARS_N` (default A-Z without a
  table), `INI_DELETE`. The stick comes in through `stick_key` and a
  `STICK_KEYS` table of KC_* codes. 122 B; unchanged letters at the final cursor and
  single-character sets return “no change”, avoiding redundant redraws. DIRTBIKE (hof.inc: its
  38-letter ring `hof_chars`, `ini_buf`/`ini_pos` = `last_ini`/`hpos`, its
  stick path through `stick_menu`; −15 B). Candidates: MICRO-SOKOBAN
  (score_hof.inc), ARKABREAKOUT (records.inc).
- **`tune.asm`** — `tune_start`/`tune_stop`/`tune_tick`/`tune_play`: one
  voice, one ~1/60 s tick per call (a `tone` slice, the note's last tick
  silent, rests through WAIT), events `.byte ticks, half_period, toggles`,
  0 = end; loops or plays once. `TUNE_MUTE` (a byte, 0 = notes silent,
  tempo kept), `TUNE_REST_WAIT` (79). 2 B ZP `tune_ptr`, 3 B BSS, 116 B.
  From DIRTBIKE's title.inc, which uses it (`TUNE_MUTE = snd_on`, byte for
  byte the same code). `dev/tools/audio/tune.py` encodes the events from
  note text; DIRTBIKE's `tools/music.py` keeps its songs.
- **`savehdr.asm`** — `magic_check` / `magic_put`: a save file's leading
  magic (A/Y = the data, X = the magic's last byte in the program's
  `MAGIC_TABLE`, `MAGIC_LEN` = 4) compared after a load (C = 0 equal) or
  written before a save; 24 + 19 B, a 9-byte site instead of 28 / 20.
  No user: MAZE3D tried it and went back (its score check runs from
  resident CODE before the overlay holding the other sites is loaded:
  +38 B of scarce main RAM).
- **`lz4fh.asm`** — `lz4fh_unpack`: fhpack/LZ4FH decompression into an aligned
  8 KB area (notably the HGR pages). Inputs `lz4fh_src/dst`, configurable
  scratch; code in RAM (`LZ4FH_HERE=1`: in the caller's current segment,
  an overlay, instead of `CODE`), stream validated at build time. A format error
  drops into the Monitor, as in the upstream decoder. Provenance and
  Apache-2.0 licence kept in `lz4fh-NOTICE.txt` / `lz4fh-LICENSE.txt`.
  The copied length remains in Y, eliminating one scratch store/reload:
  **187 instead of 190 code bytes and four cycles saved per match**. The
  legacy length slot stays allocated, so RAM/ZP/layout contracts remain.
  Enter D=0. `test_lz4fh_native.py` covers every match length, overlapping
  copies, literal/input/output boundaries, full 8K pages, default and borrowed
  scratch, both CPUs and complete RAM/code/stack guards; `--negative` validates
  five fault detectors and `--reference REV` compares historical sources.
  The subsequent pair-copy loop trades 16 bytes for speed: the current
  kernel is **203 bytes**, with unchanged scratch and stack. Dirtbike and
  Wargalaga titles decode about **8.5% / 11.6% faster**; a full 8K match
  workload saves 20,160 cycles. Five negative controls now include parity
  and carry handling. The 256-placement study finds a few shortest matches
  costing one extra cycle; real title cases all improve.
- **`mockingboard.asm`** — `mb_detect`, `mb_init`, `mb_write`, `mb_silence`,
  `mb_timer_start`, `mb_tick`, `mb_stop`; see
  [Mockingboard](#mockingboard-two-ays-and-a-polled-timer).
- **`rgb.asm`** — `rgb_col140`, `rgb_hgr`, `rgb_dhgr`; see
  [RGB](#rgb-le-chat-mauve--video-7).
- **`pt3/`** — PT3 decoder; see
  [PT3 decoder](#pt3-decoder-pt3-wargalaga-ii-2026-10-23).
- **`dos.asm`** — `dos_cmd_*`, `disk_protected`: DOS 3.3 commands (BLOAD,
  BSAVE…) from a BRUN program; assumes `exit.asm`. Additions are
  bounded to `DOS_CMD_MAX-1` characters; the two hexadecimal digits are
  added together or rejected. An overflow returns carry=1 and prevents
  the partial command from running until the next `dos_cmd_new`.
  `DOS_SEI = 1` masks IRQs during `dos_cmd_run` (RWTS does not tolerate
  interrupts: programs that do `CLI`, the //c mouse). `disk_protected`
  reads the slot of DOS's last access from its IOB (`$B7E9`, 48 KB DOS).
- **`fm.asm`** — DOS 3.3 files by name through the file manager (`$03D6`):
  `fm_open` (A/Y = name, X = type to create or `FM_MUST_EXIST`; C = 0 and
  A = 6 when it created the file), `fm_read` / `fm_write` (A/Y = address,
  `fm_len` = count), `fm_seek`, `fm_close`, and by name `fm_delete`,
  `fm_lock`, `fm_unlock`, `fm_verify`. Errors come back as C = 1, A = the
  file manager's code (4 protected, 5 end of data, 6 not found, 9 disk
  full, 10 locked, 12 no free DOS buffer): DOS prints nothing and the
  program keeps running, where a `dos.asm` command would stop it at the
  `]` prompt. Each open file borrows one of DOS's MAXFILES buffers
  (`fm_file` is the handle); no fixed DOS address (`$03DC`, `$03D2`,
  `$03E3`). The file manager's WRITE range writes one byte more than its
  length: `fm_write` asks for `fm_len` − 1. Needs nothing in the zero
  page and writes `$26`-`$49` (measured list in the header);
  `FM_KEEP_ZP`, `FM_SEI` as in `rwts.asm`. 387 B for open/write/close,
  437 B with everything, 27 B of variables. `fm_bload` / `fm_bsave` (A/Y =
  name, `fm_hdr` = address + length) are BLOAD / BSAVE of a whole binary
  file: 475 B for both, all included; `fm_bload_retry` calls the program's
  `FM_RETRY_HOOK` after a failure (message, key, try again: ARKABREAKOUT). C mirror: `../apple2c/apple2fm.h`
  (`a2_fm_*`). ARKABREAKOUT and MAZE3D (every file: `dos.asm` gone), SNAKE
  through the C mirror.
  `python3 dev/tests/test_fm.py` (write-protected and full disks too).

`sound.asm`, `joy.asm` and `dos.asm` were taken out of MICRO-SOKOBAN so the other games (sounds,
joystick, saving in their `TODO.md`) share the same code; their C
mirror is in [`../apple2c/`](../apple2c/) (`apple2game.h`, `apple2dos.h`).

**Include after the callers.** The legacy primitives are wrapped in `.ifref`: a routine
is only assembled if the code preceding the include references it. Games
therefore put the `.include`s at the end of the source (LOGO too, which exports `wait_key` to
another module). A C object that aliases a routine to an import
(`hgr_init = _hgr_init`) skips it (`.ifndef`), see `../hgrc/hgr_mode_clear_asm.s`.

## Routines

| Routine | Module | Input | Output | Clobbers | ZP |
|---|---|---|---|---|---|
| `print_str_ax` | `print.asm` | A=lo, X=hi (ASCIIZ) | — | A, Y | `print_ptr_*` |
| `print_byte_dec` | `print_num.asm` | A = byte | "DDD" | A, X, Y | — |
| `wait_key` | `kbd.asm` | — | A = key & $7F, upper case | A | — |
| `poll_key` | `kbd.asm` | — | A = key or 0, Z updated | A | — |
| `kbd_upcase` | `kbd.asm` | A = key | A = upper case, Z/N updated | A | — |
| `delay_ms_a` | `delay.asm` | A = ms (0 → 256) | — | A, X, Y | — |
| `hgr_init` | `hgr.asm` | — | GRAPHICS + HIRES + PAGE1 + full screen | A | — |
| `hgr_init_clear` | `hgr.asm` | — | same, page 1 cleared before the switch (`HGR_CLEAR_ROUTINE` to replace it) | A, X, Y | — |
| `hgr_page1` / `hgr_page2` | `hgr.asm` | — | displayed page | A | — |
| `text_restore` | `hgr.asm` | — | TEXT + full screen + PAGE1 | A | — |
| `native_video` | `hgr.asm` | — | IIe/IIc (ROM `$FBB3` = `$06`): RAMRD/RAMWRT main, 80STORE, 80COL and DHGR off; called by `hgr_init`, `hgr_init_clear` and `text_restore` | A | — |
| `apple2_zp_save` | `exit.asm` | — | copies $00-$FF (256 B of BSS, or `apple2_zp_buf` defined by the program before the include), RESET → `apple2_exit` | A, X | — |
| `apple2_exit` | `exit.asm` | — | RESET vector and ZP restored (text window and cursor `$20-$29` kept), text screen, `JMP $03D0` | all | — |
| `apple2_return` | `exit.asm` | — | same restore, then `RTS` to the BASIC `CALL` (program launched by `BLOAD` + `CALL`) | all | — |
| `apple2_reboot` | `exit.asm` | `EXIT_REBOOT_MARK`, `EXIT_REBOOT_IIE`, `EXIT_REBOOT_ONLY`; slot latched by `APPLE2_REBOOT_INIT` or read from `DOS_IOB_SLOT` | `SEI`, (//e/c switches), "QU" at the mark, `LOWSCR` + `TXTSET`, `JMP $Cn00` (0 → slot 6); no stack or ZP needed (fit for SOFTEV); 10 B + 10 (mark) + 15 (IIE) + 18 (slot read) | A | — |
| `tone` | `sound.asm` | A = toggles (0 → 256), X = half-period (0 → 256); 12 + 5·X cycles per toggle, pitch 1.02 MHz / (2·(12 + 5·X)): ~2.4 kHz at `$28`, ~526 Hz at `$C0`, ~397 Hz at `$FF` | — | A, X, Y | — |
| `read_stick` | `joy.asm` | — | `joy_x`, `joy_y` = 0 (left / up) … ~60 (centre) … ~120; ~6 ms; an open axis (timer never finishes) is centred at 60; C = 1 if both are (nothing plugged in) | A, X, Y | — |
| `read_stick_fast` | `joy.asm` | — | `joy_x`, `joy_y` = counts of 35 cycles (33-34 once the other axis has finished), ~40 at centre; stops as soon as both timers have finished; C = 1 after 255 passes (nothing plugged in) | A, X, Y | — |
| `read_stick_x` | `joy.asm` | — | `joy_x` alone = PREAD counts (11 cycles: 0..255, ~128 centred, ×35/11 ≈ 3.2 against `read_stick_fast`); returns when the X timer runs out (~11·count + 20 cycles); C = 1 and 255 after 255 counts (no stick, or past full scale); `joy_y` untouched; 24 B (22 with a zero-page `joy_x`) | A, X | — |
| `vapor_mark` | `vapor.asm` | — | `VAPOR_BYTE` ($80) in the first 24 bytes of HGR line 191 (page `VAPOR_PAGE`, 1) | A, X | — |
| `vapor_sync` | `vapor.asm` | marker on the shown page, HGR on | C = 0: the beam is on line 191 (VBL next); C = 1 within 65537 polls (~0.8 s): no floating bus or no marker | A, X, Y | — |
| `vapor_count` | `vapor.asm` | same | A = low, X = high: one frame in 13-cycle polls (~1303 NTSC, ~1553 PAL at 1 MHz); C = 1, 0 on failure | A, X, Y | — |
| `vapor_mark_both` | `vapor.asm` | — | `VAPOR_BYTE` in the first 24 bytes of HGR line 191 of both pages (`.ifref`, 14 B) | A, X | — |
| `vapor_pace_init` | `vapor.asm` | marker on the shown page, HGR on | `vapor_count` kept for `vapor_pace` (`vp_frame`, `vp_half`); C = 1: no floating bus (do not call `vapor_pace`) | A, X, Y | — |
| `vapor_pace` | `vapor.asm` | A = N frames a tick, X / Y = the work since the last return in polls (cycles / 13, ± half a frame); `vapor_pace_init` done | C = 0: the beam on line 191, N frames after the last return (k frames when the work took k > N): flip now, same phase to a poll; C = 1: no sync | A, X, Y | — |
| `stick_dir` | `joy.asm` | `joy_x`, `joy_y` | A = `JOY_NONE` (0, Z = 1) / `JOY_UP` / `JOY_DOWN` / `JOY_LEFT` / `JOY_RIGHT`; dead zone `JOY_LO`–`JOY_HI` (30–90, define before the include to change it); vertical wins | A | — |
| `stick_key` | `joy.asm` | `STICK_KEYS` (optional 6-byte table: UP, DOWN, LEFT, RIGHT, B0, B1) | one-shot events: X = 1..4 (`stick_dir`), 5 = button 0, 6 = button 1, each on its own edge (a press; a change to a non-centre direction, so releasing a button under a held direction fires nothing); button 0 > button 1 > direction, the loser fires on the next call; A = `STICK_KEYS[X-1]` (A = X without a table), or A = 0 / Z = 1 when nothing new; no stick (C = 1 from the reader): no button read. State `stick_key_last` (1 B, zero it at start) + `stick_key_btn` (2 B, no init needed), BSS or caller's ZP. 50 B with the table + `read_stick` + `stick_dir`; `STICK_KEY_FAST` (`read_stick_fast`), `STICK_KEY_REPEAT = n` (held direction every n calls, +21 B, +1 B BSS). User: CHESS (`STICK_KEYS`, no repeat) | A, X, Y | — |
| `joy_buttons` | `joy.asm` | — | A = buttons held (bit 0 = 0, bit 1 = 1, Z from A), X = newly pressed; state `joy_btn_last` (1 B); 25 B; reads the buttons even without a stick | A, X, Y | — |
| `dos_cmd_new` | `dos.asm` | — | command buffer emptied | A | — |
| `dos_cmd_add` | `dos.asm` | A = lo, Y = hi (ASCIIZ) | string appended | A, X, Y | — |
| `dos_cmd_hex` | `dos.asm` | A = byte | two hexadecimal digits appended | A, X | — |
| `dos_cmd_run` | `dos.asm` | buffer | DOS runs the command, with DOS's zero page put back meanwhile | all | — |
| `dos_cmd_line` | `dos.asm` | A = lo, Y = hi (ASCIIZ) | `dos_cmd_new` + `dos_cmd_add` + `dos_cmd_run` (8 B, `.ifref`; a 7-byte site instead of 13): arkabreakout, maze3d | all | — |
| `disk_protected` | `dos.asm` | — | C = 1 if the disk of DOS's last access is write-protected (slot × 16 read from DOS's IOB, `$B7E9`) | A, X | — |
| `aux_detect` | `auxdetect.asm` | main RAM code/stack outside `$0400-$07FF` / `$2000-$3FFF` | C = 1: 128 KB aux RAM (`ROMID1` = `$06`, then `$A5` at aux `$2000` and `$5A` at aux `$0400` read back after `$00` at main `$2000`); II / II+: C = 0 after reading `$FBB3` only, no switch touched. Exit: 80STORE off, PAGE1, LORES; main `$2000` = 0 and the two aux bytes left written (`AUX_DETECT_RESTORE = 1`: put back, Y = 1/0, 95 B, 135 cycles). 64 B, 82 cycles found, 79/83 not, 17 on a II+. `aux_detect_probe`: without the ROMID1 check. C twin: `_dhgr_capabilities` (`../hgrc/dhgr_asm.s`). ROGUE's launcher | A, X (+ Y with RESTORE) | — |

## apple2.inc — public symbols

| Symbol | Address | Role |
|---|---|---|
| `KBD` / `KBDSTRB` | `$C000` / `$C010` | keyboard latch (bit 7 = key) / acknowledge |
| `SPKR` | `$C030` | speaker |
| `TXTCLR` `TXTSET` | `$C050` `$C051` | graphics / text |
| `MIXCLR` `MIXSET` | `$C052` `$C053` | full screen / 4 lines of text |
| `LOWSCR` `HISCR` | `$C054` `$C055` | page 1 / page 2 |
| `LORES` `HIRES` | `$C056` `$C057` | low / high resolution |
| `BUTN0-2`, `PADDL0-1`, `PTRIG` | `$C061-$C070` | joystick |
| `TEXT1` `HGR1` `HGR2` | `$0400` `$2000` `$4000` | video memory |
| `COUT` `CROUT` `PRBYTE` `PRHEX` | `$FDED` `$FD8E` `$FDDA` `$FDE3` | Monitor output |
| `HOME` `VTAB` `RDKEY` `BELL` `WAIT` `SETTXT` | … | other Monitor routines |
| `CH` `CV` | `$24` `$25` | text cursor |
| `DOSWARM` `SOFTEV` | `$03D0` `$03F2` | return to DOS / RESET vector |
| `STORE80OFF/ON` `RAMRDOFF` `RAMWRTOFF` `COL80OFF/ON` `DHIRES_ON/OFF` | `$C000-$C00D`, `$C05E-$C05F` | IIe/IIc switches (DHGR, `native_video`) |
| `RAMRDON` `RAMWRTON` `ALTZPOFF/ON` `ALTCHAROFF/ON` | `$C003` `$C005` `$C008-$C009` `$C00E-$C00F` | IIe/IIc switches (write): aux reads / writes, aux ZP + stack + LC, MouseText set |
| `RD80STORE` `RDVBLBAR` | `$C018` `$C019` | IIe/IIc status (bit 7): 80STORE on; //e vertical blank when 0 (the //c: its VBL interrupt flag) |
| `LCRAM2` `ROMIN` `LCROM` `LCBANK2` | `$C080-$C083` | language card, bank 2: read RAM / read ROM + write RAM / read ROM / read + write RAM (writes: two reads) |
| `LCRAM1` `ROMIN1` `LCROM1` `LCBANK1` | `$C088-$C08B` | the same with bank 1 at `$D000` |
| `ROMID1` `ROMID2` | `$FBB3` `$FBC0` | ROM id bytes: `$06` = //e or //c; then `$EA` //e, `$E0` enhanced, `$00` //c |
| `INIT` `SETVID` `SETKBD` | `$FB2F` `$FE93` `$FE89` | Monitor: text screen + full window, PR#0, IN#0 |
| `AUXMOVE_ROM` | `$C311` | //e/c firmware AUXMOVE (not `AUXMOVE`: `auxmem.asm`'s macro) |
| `DOS_IOB_SLOT` | `$B7E9` | 48 KB DOS 3.3 IOB: slot × 16 of the last drive (the boot drive until a disk command) |
| `APPLE2_SOFTEV target` / `APPLE2_REBOOT_INIT` | macros | Ctrl-RESET → target (15 B) / latch the boot slot into `apple2_reboot` (18 B) |
| `KC_LEFT` `KC_RIGHT` `KC_UP` `KC_DOWN` `KC_RET` `KC_ESC` `KC_SPACE` | 7 bits | codes returned by `kbd.asm` |

The key codes have the `KC_` prefix on purpose: games often have their
own `KEY_*`.

## Zero page

On the Apple II, the zero page belongs to the Monitor (`$20-$4F`), DOS and Applesoft (`$50-$FF`): the
pool simply occupies the start of the ZEROPAGE segment, which
`dev/cc65/apple2_hgr.cfg` places at `$50`. COUT, HOME and RDKEY therefore keep
working. A program that returns to DOS calls `apple2_zp_save` first
thing, and exits through `apple2_exit`. In between, Ctrl-RESET also goes through
`apple2_exit`: otherwise DOS would take over with the game's zero page,
including on Applesoft's CHRGET routine (`$B1-$C8`).

## Sound, joystick, DOS

```asm
        LDA #$30                ; short high beep: $30 toggles, period $28
        LDX #$28
        JSR tone

        JSR read_stick          ; joystick -> joy_x / joy_y
        JSR stick_dir           ; A = JOY_UP.. or 0
        BEQ @centre
        LDA BUTN0               ; button 0: bit 7 = 1 while it is held down
        BMI @feu

        JSR dos_cmd_new         ; "BSAVE SCORE,A$1000,L$04"
        LDA #<str_bsave         ; .byte "BSAVE SCORE,A$1000,L$", 0
        LDY #>str_bsave
        JSR dos_cmd_add
        LDA #$04
        JSR dos_cmd_hex         ; appends "04"
        JSR disk_protected      ; write-protected disk: DOS would stop the game
        BCS @pas_de_sauvegarde  ; on WRITE PROTECTED, so skip
        JSR dos_cmd_run
```

During `dos_cmd_run`, DOS gets back the zero page saved at startup by
`apple2_zp_save` (mandatory before the first command); the program's own
is set aside in 256 bytes of BSS and then put back. A program that
uses only a range of the zero page can define `DOS_ZP_START` and
`DOS_ZP_LEN` before the include: only that range is then saved for
the program, while DOS always keeps its full snapshot. The length must
be 1 to 256 and the range must stay within `$00–$FF`; the assembler rejects
invalid configurations. A DOS error (missing
file…) stops the program at the prompt: the `Makefile` puts every file read
on the disk, and `disk_protected` is tested before writing. MICRO-SOKOBAN
uses this for its level packs (`BLOAD`), `MICROSAVE` and `MICROHOF`.

`DOS_CMD_MAX` sets the size of the command buffer (40 bytes by default).
The append loop keeps its destination index in X, saving two code bytes
and four cycles per copied character. Reserving the final NUL bounds the
copy to 255 characters even with a 256-byte buffer, so Y cannot wrap.
`test_dos_append.py` checks registers/carry, index, overflow, guards, stack
and all cc65 scratch against an independent model: 690 routine cases,
or 27,450 across both CPUs and all capacities with `--full`.
The 18 C binary-command preparation profiles all accelerate by 52..146
cycles with unchanged RAM, zero page and stack peaks. These measurements
exclude device I/O; `test_dosbin.py --dos-reference PATH` selects an old
builder independently of its existing binary-wrapper `--reference` option.
`dos_cmd_run` keeps the buffer and its length: the command can be repeated,
or text and hexadecimal digits appended to it after it has run.
With `DOS_CMD_WORKBSS = 1`, this buffer and its index live in the program's
`WORKBSS` segment rather than `BSS`, to free up room next to the code.
With `DOS_LOWBSS = 1`, the buffer and the page-zero copy (`DOS_ZP_LEN`
bytes, 256 by default) go to `LOWBSS` (`$1000-$1FFF` in
`dev/cc65/apple2_hgr_c.cfg`): SNAKE sets it (`HGRC_AFLAGS += -D DOS_LOWBSS=1`)
because its `$6000` area is full. Default 0: `BSS`, binaries unchanged.

## Example

```asm
.include "apple2.inc"
.include "zp.inc"

.segment "CODE"
main:   APPLE2_PREAMBLE
        JSR apple2_zp_save
        LDA TXTSET
        JSR HOME
        LDA #<msg
        LDX #>msg
        JSR print_str_ax
        JSR wait_key
        JMP apple2_exit

msg:    .byte "HELLO!", $0D, 0

.include "print.asm"
.include "kbd.asm"
.include "exit.asm"
```

    ca65 -t none -I dev/lib/apple2 -o hello.o hello.s
    ld65 -C dev/cc65/apple2_hgr.cfg -o hello.bin hello.o      # BRUN at $6000
    python3 dev/tools/dos33.py --master dos33_master.dsk --out HELLO.dsk \
        --bas HELLO=hello.bas --bin HELLOBIN=hello.bin@0x6000

Full example: [`../../examples/hello`](../../examples/hello).

Author: VERHILLE Arnaud. Licence: [GPL-3.0](../../../LICENSE).

## Vapor lock: frame sync on a II / II+

The II and II+ have no VBL flag, and the //e's `$C019` is not on a //c or a
IIgs the same way. But a soft switch that drives no data (`$C050-$C05F`)
reads back the **floating bus**: the byte the video scanner fetched on that
cycle. `vapor.asm` puts a marker in HGR line 191 and polls `TXTCLR` until the
beam reads it: one lock a frame, on the last line shown, within one poll
poll (2026-10-24, from SNAKE; `dev/tests/test_vapor.py`).

- **Where the marker goes.** The scanner also fetches memory in blanking
  (MAME's `scanner_address`): the horizontal blanking of lines 255 and 261
  (in VBL; 311 on PAL) reads bytes 16-39 of line 191, that of line 63 its
  bytes 24-39. So only bytes 0-23 carry the marker, and two reads 9 cycles
  apart must both see it: on line 191 they always do, in those blankings the
  second falls past it, and a lone `$80` elsewhere cannot fake a lock. Mark
  the shown page again after each clear; draw nothing in `$3FD0-$3FE7`.
- **Ordinary polls take 13 cycles**. At a low-counter rollover, an extra
  sample splits the interval into 12 then 15 cycles. The former 17-cycle
  rollover gap could see the marker too late for its second read. The
  regression test varies entry timing over 4,096 waits and checks that none
  loses a video frame.
- **PAL and accelerators.** `vapor_count` measures a frame in polls: ~1303 on
  a 1 MHz NTSC machine, ~1553 on PAL (20280-cycle frames, ratio 1.19), several
  times more with an accelerator card. A program can tell 50 Hz from 60 (a
  ratio of 1.1-1.3) and keep the same pace in seconds.
- **No floating bus** (//c, IIgs) or no marker: `vapor_sync` gives up within
  65537 polls, long enough for an accelerated frame; test once at start and
  keep another pace (SNAKE falls back to its spin loop).
- **Checked on** a2run (which now emulates the floating bus, NTSC) and POM2
  (II+ NTSC and PAL, enhanced //e): a lock every 17030 / 20280 cycles, at the
  same point of the frame within 6 cycles.
- **A tick every N frames: `vapor_pace`** (2026-11-01, the physics
  examples). A program that draws the hidden page and flips calls
  `vapor_mark_both` after each clear (the marker on row 191 of both
  pages: the shown one always has it; draw nothing below row 190 and the
  flip, which follows line 191, never tears), `vapor_pace_init` once
  (`vapor_count`, the frame kept in polls; C = 1: no floating bus, run
  unpaced), then each tick `vapor_pace` with A = N and X / Y = an
  estimate of the tick's work in polls (cycles / 13), and flips when it
  returns. It waits for line 191, adds the polls that took, k =
  round((estimate + polls) / frame) frames have gone (at least 1), and
  waits again while k < N. The estimate may be off by half a frame
  (± 8,515 cycles): a base per state of the program and terms for what
  varies (a sound, a clear, the balls awake, the objects redrawn); for
  work longer than N frames, any estimate of N − ½ frames or more does.
  The first wait enters the poll loop directly (`vapor_sync_in`: the beam
  may be on the marker when the work ends; `vapor_sync` would let that
  line go and lose a frame), and the path after the last wait is the same
  whatever k was, so the flips keep their phase: in a2run 34,060 or 51,090
  cycles apart within one poll, on line 193-194. The poll loop must stay
  within a page (14-cycle polls would put the estimate, in 13s, off by
  7 %): an `lderror` assert says so. 102 + 23 B, 8 B of BSS (+ 95 B of
  `vapor_sync` / `vapor_count`, 14 B `vapor_mark_both`). POM2's //c (`a2shot --iic`) has a floating
  bus (a frame of 1305 polls) where a real //c has none; the examples'
  tests simulate that by clearing the marker before `vapor_pace_init`.

## RGB Le Chat Mauve / Video-7

[`rgb.asm`](rgb.asm), extracted from A2FileCmd's video routines, arms the
COL140 register with two AN3 pulses while 80COL is 1. The routines are self-contained,
with no zero page and no framebuffer copy; include them after the callers.

- `rgb_col140`: on IIe/c, arms COL140 and DHGR without changing the displayed page,
  the text/graphics mode, MIXED or the RAM banks. Call it after the
  existing DHGR initialisation. Returns A=1, X=0; on II/II+, A=0 and no
  switch is touched.
- `rgb_hgr`: HGR page 1, full screen, main banks on IIe/c.
  Also works on II/II+. Does not clear the screen.
- `rgb_dhgr`: colour DHGR page 1, full screen, main banks,
  80STORE off. The caller checks that extended auxiliary RAM is present
  before this call. On II/II+, returns A=0 without changing the video.

The mode entry points return A=1, X=0 on success. All of them clobber A and
X; Y and the IRQ mask are preserved. Code and stack must be in the main
bank. Program the RGB register on entering the mode, without repeating the
pulses on page or MIXED changes. Exit to text
is still handled by `text_restore` / `dhgr_text_restore`.

## Mockingboard: two AYs and a polled timer

[`mockingboard.asm`](mockingboard.asm) extracts A2FileCmd's card detection and
AY access (`src/mb_probe.s`, helpers from `src/plugins/duet.s`).
It uses only 6502 instructions, three zero-page bytes
(`mb_ptr`, `mb_probe_old`, each of which can be aliased), and a small resident state.
It depends neither on the file manager nor on a music player.

| Entry | Contract |
|---|---|
| `mb_detect` | Searches slots 7..1, except 3; initialises both AYs; A=slot or 0. |
| `mb_init` | A=slot 1..7 except 3; initialises the VIA directions and resets both AYs; A=slot, or 0 if invalid. |
| `mb_write` | X=AY register 0..15, A=value; `mb_chip` selects the first (0) or second (1) chip. |
| `mb_silence` | Sets the three volumes to zero on both AYs; keeps `mb_chip`. |
| `mb_timer_start` | A=low byte, X=high byte of the T1 reload value. Free-running timer, T1 IRQ masked. |
| `mb_tick` | A=1 if an expiry is observed and acknowledged; otherwise A=0. Never blocks. |
| `mb_stop` | Silences the six voices, disables polling, restores the saved ACR and T1 IRQ enable bit. |

Option `MB_FAST_WRITE = 1` (define it before the include; default 0, byte-identical
to the code without the option): `mb_write` stores to absolute `$Cn00`/`$Cn01`
(`$Cn80`/`$Cn81`) operands that `mb_init` patches for the slot, instead of
rebuilding `mb_ptr` and storing through it: about 55 cycles a write instead of
about 110, same contract. WARGALAGA II uses it (music and effects every
frame); `dev/tests/test_rgb_mockingboard.py` runs its Mockingboard checks on
both variants.

The fast writer's slot patch uses six offsets shared by its symmetric
halves. Timer setup retains its high reload byte in X and borrows the probe
scratch for the low byte only under SEI. Together these save **23 loaded
bytes and two BSS bytes** in fast clients. Timer setup is eight cycles faster
(six for absolute scratch); init costs 66..72 more cycles. MBTracker's mean
tick remains 1,717, with a one-cycle increase in the measured maximum.
`test_mockingboard_native.py` checks every reload, both active/I states,
IRQ scratch borrowing, all slot/link/flag combinations, exact VIA protocol,
registers, guards and stack, including the native 65C02 VIA model. The module's
existing non-reentrant contract and caller IRQ masks remain unchanged.

`mb_init` selects the first chip. Operations before initialisation or
after a detection that found no card are harmless. A register outside 0..15 is
ignored. Return values are tested in A (`CMP #0`), without assuming the
state of the Z flag. Every entry point may clobber A/X/Y; the hardware
transactions preserve the IRQ mask. Call with D=0, main code/stack/ZP
and ROM visible. No language card or auxiliary bank switching is done.

The program must own both AYs and the first VIA's T1 timer:
no other player or IRQ handler may use them at the same time.
A new detection or an initialisation with a valid slot automatically
restores the previous timer and silences its voices before starting again.
An invalid slot keeps the current session. Call `mb_stop` before
quitting. The timer's previous counter and period are not restored;
missed expiries are merged in the IFR flag. The other
IER bits are not changed by the polling service.

On //c, detection wakes the Mockingboard 4c at `$C403`. This wake-up can
hide the slot 4 mouse ROM: detect the Mockingboard **before** initialising
the mouse. The module provides the hardware access; no PT3 player is linked.

```asm
        JSR mb_detect
        CMP #0
        BEQ sans_carte
        LDX #7                  ; mixer: tone channels on, noise off
        LDA #$38
        JSR mb_write
        LDX #8                  ; voice A volume
        LDA #8
        JSR mb_write
        ; Also program voice A's period registers 0/1.
        ; ...
        JSR mb_stop             ; before handing control back
sans_carte:
        ; ...
.include "mockingboard.asm"
```

`make test-hardware` runs the ASM modules on the 6502 core with a simulated
RGB/VIA/AY bus and traces the accesses: RGB pulse order,
II+/IIe/IIc paths, slots, no card, 4c wake-up, two AYs, six volumes,
IRQ mask and timer state. Tests on physical cards are still to be done.

## Mockingboard music service (`mb_irq.asm`)

[`mb_irq.asm`](mb_irq.asm) (2026-10-31, extracted from WARGALAGA II's
`src/sound.s`, which stays byte-identical) calls the program's tick routine
on the interrupt of the first VIA's timer 1, free running at `MB_IRQ_HZ`:
the music keeps its tempo whatever the frame rate. It needs
`mockingboard.asm` (anywhere in the program). `.ifref` routines, included
after the callers; several includes are fine (each assembles what was
referenced before it: WG includes it four times so every routine stays
where it was). 65C02 or NMOS: the CPU the source is assembled for picks
the instructions. A music program's ProDOS / DOS choice is an option.

| Entry | Contract |
|---|---|
| `mb_irq_start` | Card required (`mb_detect` ≠ 0), after `mb_forget`. Patches the handler for `mb_irq_slot`, hooks the interrupt (ProDOS `ALLOC_INTERRUPT`, or the vector at `MB_IRQ_VECTOR`, the old one kept for the chain), T1 free running at `MB_IRQ_PERIOD`, its IRQ enabled, `CLI`. `mb_irq_n` ≠ 0 = installed (ProDOS: the interrupt number; 0: the MLI refused, timer left off). `mb_irq_rts` is its final `RTS`. |
| `mb_irq_stop` | Both chips silent, T1 and its interrupt off (`mb_stop`), the interrupt released (`DEALLOC_INTERRUPT` / the old vector back). Harmless if never started. |
| `mb_put` | X = register 0..15, A = value, `mb_chip` = chip: written only if `mb_shadow` differs. Keeps X. |
| `mb_forget` | Every shadow `$FF`: the next `mb_put` of each register writes. |
| `mb_hush` | If `mb_irq_slot` ≠ 0, under SEI: chip 1's three volumes to 0 and its shadows forgotten (both chips with `MB_IRQ_HUSH_BOTH`). Before disk I/O: ProDOS's Disk II driver masks interrupts ~1 s, a note would hang. |
| `mb_irq_handler` | The interrupt routine: `CLD`; not timer 1 → not ours (ProDOS `SEC`/`RTS`, vector: on to the old vector); else T1 acknowledged, [`jsr _a2_vbl_scan`], `inc mb_irq_ticks`, [nothing more if the `MB_IRQ_GATE` byte is 0], `mb_chip` saved, the tick, `mb_chip` restored, [`_a2_vbl_scan`]. |

Tick modes: by default `mb_chip = 0`, then `jsr MB_IRQ_TICK`, which writes
what it wants (`mb_put`, either chip). With `MB_IRQ_FRAME = addr` the
handler calls the tick, then flushes the 14-byte frame at `addr` to chip 1
through the shadows inline (R13 whenever it is not `$FF`: PT3's frame in
WG). The handler owns the chip(s) its tick writes; the main program writes
only the other one (`mb_write` masks interrupts, `mb_chip` is restored).

Options (before the first include): `MB_IRQ_PRODOS` (1 default; 0 = own
vector), `MB_IRQ_VECTOR` (`$03FE` default: the II+ ROM's handler saved A at
`$45`, the handler keeps X/Y and returns with `LDA $45`/`RTI` — on the
enhanced //e the ROM restores A/X/Y itself after that `RTI`, so the same
exit works; or `$FFFE`
with the language card's RAM banked in: raw entry, A/X/Y saved; the program
enables LC writes around `mb_irq_start`/`mb_irq_stop`), `MB_IRQ_HZ` (50) /
`MB_IRQ_PERIOD` (latch, default `1020484 / MB_IRQ_HZ - 2`), `MB_IRQ_TICK`
(required), `MB_IRQ_FRAME`, `MB_IRQ_GATE`, `MB_IRQ_SCAN`,
`MB_IRQ_HUSH_BOTH`, `MB_IRQ_SPLIT` (the handler only where the program
references `mb_irq_handler`). Storage, aliased if defined first: `mb_shadow`
(32 B: chip 1 at 0..15, chip 2 at 16..31), `mb_irq_n`, `mb_irq_ticks` (not
cleared: BSS), `mb_irq_old` (vector mode), `mb_irq_ptr` (2 ZP: `mb_ptr` if
mockingboard.asm came first), `mb_irq_slot` (default `mb_slot`). Code, hook
mode: 169 B (ProDOS, 65C02) to 203 B (vector, NMOS); handler overhead ~60
cycles + the tick.

```asm
MB_IRQ_PRODOS = 0               ; a DOS 3.3 program: the $03FE vector
MB_IRQ_TICK = ays_tick          ; the song player below
        jsr mb_detect
        cmp #0
        beq no_card
        jsr mb_forget
        lda #<song
        ldy #>song
        jsr ays_init
        jsr mb_irq_start        ; 50 ticks a second from here
        ...
        jsr mb_hush             ; before a disk access
        ...
        jsr mb_irq_stop         ; before quitting
.include "mb_irq.asm"           ; first: aysong.asm then writes through mb_shadow
.include "aysong.asm"
.include "mockingboard.asm"
```

`dev/tests/test_mb_irq.py` (a2shot, Mockingboard in slot 4): 60 ticks at
50 Hz, the AY writes decoded from the VIA stores, registers kept across the
interrupts, the stop, the vector given back, `mb_hush`; `$03FE` on the //e
(NMOS and 65C02 builds) and the //c (Mockingboard 4c), `$FFFE` on the //e
and the II+ (a2shot's II+ ROM sends IRQs to the monitor, `$FF59`, so the
`$03FE` path is not testable there); then the AYS demo played by `ays_tick`
under the interrupt, its AY bus writes equal to the Python model's. The
ProDOS mode is WARGALAGA II's (`make -C games/wargalagaii test`).

## AYS song player (`aysong.asm`)

[`aysong.asm`](aysong.asm) plays an AYS song ([AYSONG_FORMAT.md](AYSONG_FORMAT.md));
`dev/tools/audio/aysong.py` encodes songs (text, JSON or dataclasses; `--asm`
for `.byte` tables) and its `Player.tick()` gives the same registers tick
for tick. NMOS 6502 (`AYSONG_CPU65C02 = 1`: a few 65C02 forms). `.ifref`,
include after the callers, after `mb_irq.asm` if the program has it.

| Entry | Contract |
|---|---|
| `ays_init` | A/Y = song (low/high). Registers reset (0, R7 = `$3F`, R13 = `$FF`), every voice off with instrument 1, mute 0, order 0 row 0. Call with the tick stopped or under SEI. |
| `ays_tick` | One tick: the row when due, effects, instrument macros, the frame in `ays_regs` (chip 1 at 0..13, chip 2 at 16..29), then the registers that differ from `ays_out` through `AYSONG_WRITE` (R13 when not `$FF`). |
| `ays_stop` | Every voice off, no more rows (the next ticks write silence). |
| `ays_mute` | A = mask, bit v = voice v silent (volume 0; it keeps playing). |
| `ays_pos` | A = order index, X = the next row to be read. |
| `ays_set_pos` | A = order index, X = row (masks interrupts itself): voices off until their next note, the rows before skipped (instrument prefixes kept); the next tick reads the row. Also a restart after `ays_stop`. |

All clobber A/X/Y; D = 0; one song at a time. Options: `AYSONG_VOICES`
(3 default: one chip; 6: both chips; a 6-voice song under a
3-voice player plays its first chip), `AYSONG_CPU65C02`,
`AYSONG_FAST_PERIODS` (a 96-note period table, 192 B, instead of the 12-note
table and shifts with a per-voice cache: ~25 cycles less a tick on average,
~230 at note starts), `AYSONG_WRITE` (a macro: X = register, A = value,
Y = chip; keep X; default `sty mb_chip`/`jsr mb_write`). Zero page: 5 bytes
at `ays_zp` (define it first to place them). BSS: `ays_regs` and `ays_out`
16 B a chip (`ays_out` = `mb_shadow` when `mb_irq.asm` came first, so
`mb_hush` / `mb_forget` make the player write again), 22 B of song state,
19 B a voice (16 with the fast periods).

Measured (`dev/tests/test_aysong.py`, a2run, `mb_write` to a card with
`MB_FAST_WRITE`): code + tables 1,082 B (3 voices; 1,160 B for 6; 65C02 −4
B; fast periods +116 B). Cycles a tick, 3 voices (demo): mean ~1,320,
~950 without writes, ~90 a register written; the worst row ticks (a new
pattern, three notes, ten writes) ~3,600 (fast periods: ~3,370); 6 voices:
mean ~985 (worst measured before the off-voice change: ~5,300). The first tick after `ays_init` / `mb_hush`
writes all 13 registers (~1,200 cycles of writes).

An off voice jumps directly to the zero-volume path, bypassing the retained
volume offset. When introduced, this changed one JMP operand and no allocation
or address. The six-voice profile above fell from 1,190 to **985 mean cycles**;
paired MBTracker gameplay ticks fell from 1,884 to **1,752** (−7%), maximum
2,829 → 2,724. `test_aysong_silent.py` checks 744 cases across both CPUs,
period modes, three/six voices, retained offsets and IRQ masks, with exact
register/shadow state, guards and fixed cycle ceilings.

Cached period rounding cannot carry out of its low byte for the twelve
base periods and seven shifted octaves. Assembly assertions enforce that
bound; dropping the impossible carry tail saves **four code bytes** and
three cycles per rounded cache miss. Fast-period code is unchanged.
All 96 notes and cache hits/misses are tested against full 16-bit rounding
on both CPUs. That pass's deterministic cold MBTracker profile measured 5,170
cycles for its first tick, at most 2,716 afterwards, mean 1,717: 4..8 cycles
saved per sampled call. The profiler masks IRQs only during manual timing; separate
playback tests validate normal IRQ operation and ordered register writes.

The active-volume path no longer retests the voice's on bit: off voices
already bypass it, and instrument initialization preserves bit 7. This
removes **five code/loaded bytes** with unchanged RAM, ZP and stack peaks.
`test_aysong_volume.py` checks 780,288 paired ticks across both CPUs and all
voice/period configurations, observes every arrival at the removed guard,
and rejects three mutations using an independent volume/mixer oracle.
MBTracker's 150-tick sample changes from 5,170 to **5,158** cycles cold,
2,717 to **2,711** maximum afterwards, and 1,717.980 to **1,716.607** mean.
Of those ticks, 49 improve, seven stay equal and 94 silent ticks cost one
placement cycle. Synthetic layouts can cost up to 12 cycles per tick;
the local saving is six cycles per active voice, before placement effects.

MB TRACKER builds it with `AYSONG_VOICES = 6`, `AYSONG_CPU65C02 = 1` and
`mb_irq.asm`'s `MB_IRQ_HUSH_BOTH = 1`; [test_mbt.py](https://github.com/habib256/tool4pom2/blob/main/mbtracker/tests/test_mbt.py) measures
the six-voice song above and separately checks real interrupt playback.
PT3 modules convert to AYS with `dev/tools/audio/pt3import.py` (what maps,
what is reported lost: its docstring; `dev/tests/test_pt3_import.py` checks
`pt3play.py`, its Python PT3 player, against `pt3/` under a2run).

## E-Z Color (TMS9918A) card

Steve Ciarcia's E-Z Color Graphics Interface (BYTE, August 1982): a TMS9918A
with 16 KB of VRAM and its own video output, in any slot n. `$C0n0` is the
VDP data port (VRAM read/write, auto-increment), `$C0n1` the register port
(status read; address and register writes, two bytes each). The card decodes
A0 alone (BYTE 8/82, figure 4: A0 on the VDP's MODE pin), so every even
`$C0nX` is the data port and every odd one the register port: a generic scan
of `$C0n0-$C0nF` touches the VDP (each even read advances the VRAM address,
each odd read clears F and the byte flip-flop). The library only uses
`$C0n0`/`$C0n1`. `/INT` goes through jumper JP2 (see **Interrupt** below);
there is no slot ROM. Not
validated on real hardware ([HARDWARE.md](../HARDWARE.md)); emulated by
POM2 (2026-10-31, `src/EzColorCard.cpp`, not yet in the vendored SDK, see
[the letter](../../tools/a2shot/LETTRE_POM2_EZCOLOR.md)) and by
`a2run --ezcolor=N`.

`.include "ezcolor.inc"` at the top (equates, macros, the 4 + 2 bytes of
storage), `.include "ezcolor.asm"` **last** — after
[`../tms9918/`](../tms9918/README.md)'s files, which call its helpers: every
routine is `.ifref`-guarded, and the site list `ez_detect` patches is closed
at the end of that file.

| Entry | Contract |
|---|---|
| `ez_detect` | Out: A = slot 1..7, Z = 0; or A = 0, Z = 1. Sets `ez_slot`, `ez_slotx` (slot×16), patches every helper. A/X/Y clobbered, IRQ mask preserved (SEI inside) |
| `ez_data_w` | A → data port (`STA $C0n0`), then the pad: 22 cycles store to store when chained. A/X/Y and flags preserved |
| `ez_data_r` | data port → A (N/Z as LDA), same pad; X/Y preserved |
| `ez_ctrl_w` | A → register port, same pad; A/X/Y and flags preserved |
| `ez_status` / `ez_status_bit` | status → A (N = F) / `BIT` it (N = F, V = 5S, A kept); the read clears F, 5S, C and the byte flip-flop. No pad |
| `ez_set_reg` | A = value, X = register 0..7; A clobbered |
| `ez_vram_addr_w` / `ez_vram_addr_r` | A = address low, X = high (masked to `$3F`); the read form prefetches. A clobbered |
| `ez_fill` / `ez_fill_blank` | A = byte, `ez_count` (ZP, 16-bit ≤ `$8000`) bytes at the write address: 27 / 9 cycles a byte. A kept, X/Y clobbered |
| `ez_copy` / `ez_copy_blank` | `ez_count` bytes from `(ez_ptr)`: 32 / 14 cycles a byte; `ez_ptr+1` advances by count/256 |
| `ez_read` | `ez_count` bytes from the read address to `(ez_ptr)`, padded |
| `ez_pad18` | `JSR` = 18 cycles, registers and flags preserved (POM1's `tms9918_pad18`) |
| `EZ_WRT_DATA_REG` / `EZ_WRT_DATA_VAL v` | POM1's `WRT_DATA_REG` / `WRT_DATA_VAL`: `JSR ez_data_w` (3 bytes against 6, same 22 cycles) |
| `EZ_WAIT_VBLANK` / `EZ_WAIT_VBLANK_SAFE` / `EZ_WAIT_5S` | Frame flag (unbounded / ~65,536 polls then gives up) and fifth-sprite polls; A kept (the SAFE form keeps A/X/Y). Unnamed labels only: `@cheap` locals survive |
| `EZ_DATA` = `$C080`, `EZ_CTRL` = `$C081` | `LDA EZ_DATA,X` / `LDA EZ_CTRL,X` with X = `ez_slotx` (4 cycles). **Loads only** |

**Two access styles.** The helpers' absolute operands (`STA $C0F0` in the
source) are rewritten by `ez_detect` to the slot's `$C0n0` / `$C0n1`, so a
store is a plain absolute `STA` (MB_FAST_WRITE's idea); calling them costs
the pad that the silicon contract demands anyway. Indexed access keeps X =
`ez_slotx` and is for **loads only**: the NMOS 6502's `STA abs,X` (and
`STA (zp),Y`) reads its target one cycle before writing it. On `$C0n0` that
dummy read is a VRAM read: the address advances and the byte lands one
further. On `$C0n1` it is a status read: it resets the control flip-flop (a
two-byte command then decodes wrong) and clears F. a2run models the dummy
read, so a test catches an indexed store. (Patching a site needs a symbol;
ca65 ends `@cheap` local scopes at any symbol assignment, so the patched
sites live only inside `ezcolor.asm` and programs reach them through the
helpers.)

**Silicon-strict contract** (POM1, validated on a Replica-1's TMS9918A):
at least 18 cycles between back-to-back VRAM accesses (data port, or a read
address setup, which prefetches) while the display is on and the beam is in
the 192 active lines: a 22-cycle store-to-store gap. The register port's
writes do not touch VRAM. With the display blanked (R1 bit 6 = 0) or in
vertical blanking, the chip serves the CPU every ~2 µs: `ez_fill_blank` /
`ez_copy_blank` (9 / 14 cycles a byte). The VDP's frame is 262 lines of 342
clocks of its own 10.7386 MHz crystal: 17,067 CPU cycles (59.92 Hz), not the
Apple's 17,030 nor NTSC's 17,062. `a2run` counts the accesses closer
than 16 cycles in the active display and prints `vdp_fast_writes=N`
(programs keep it 0). `a2shot --ezcolor=N` runs POM2's own card (SDK
ba7f04da, silicon-strict window from openMSX's slot tables: 8 cycles apart
never lose a byte in Graphics I/II) and prints `vdp_dropped=N`; the
`vregs` step shows the counter.

**Detection.** No register reads `$FF` on this card (every `$C0nX` is a VDP
port), so `ez_detect` proves a VDP by its VRAM, without side effects:
slots 7, 5, 4, 2, 1, 6, then 3 with `EZ_DETECT_SKIP3 = 0`
(`EZ_DETECT_ORDER`: your own zero-terminated list). `EZ_DETECT_BOOT_SLOT`
names a byte whose bits 4-6 hold a slot never probed: `$B7E9` (DOS 3.3's
IOB, slot×16) or `$BF30` (ProDOS `DEVNUM`, DSSS0000). Per candidate the
helpers are patched to it, then: status read; read address `$3FFC`, four
reads saved; write address `$3FFC`, `$A5 $5A $3C $C3`; read address, four
reads compared; on a match the saved bytes are written back (VRAM as
before). Every access is 18+ cycles after the previous one. An empty slot
answers the floating bus and a latching card its last value, so four
different bytes reject both. Per card:

- **Disk II**: `$C0n0`/`$C0n1` are phase 0 off/on. The probe toggles phase
  0 and always ends on a `$C0n0` access (a failed compare reads it, a found
  card is written there), so phase 0 is left off. The stepper only moves
  while the drive is enabled; skip the boot slot (`EZ_DETECT_BOOT_SLOT`) and
  do not probe within a second of a disk access, while the controller still
  holds the motor on.
- **AppleMouse II** (6821 at `$C0n0-$C0n3`), **Videx-type 80-column cards**
  (CRTC at `$C0n0/$C0n1`, which is why slot 3 is skipped by default),
  clocks or other cards with writable registers there: the probe writes
  them. Detect first, then initialise those cards, or leave their slot out
  of `EZ_DETECT_ORDER`.
- **Mockingboard** (registers in `$Cn00`), ROM-only cards, empty slots:
  `$C0nX` ignored, safe.
- **//c**: no slots; do not call `ez_detect` (`$FBC0` = 0).

**Interrupt.** With R1 bit 5 the frame flag pulls `/INT` low until the
status is read. Where it goes depends on jumper JP2: on the published card
(BYTE 8/82, figure 4) to bus pin 29, **NMI**, POM2's default since
`2f42a747`; MAME, POM2 1.2.1 and `a2run` by default send it to the IRQ;
without the jumper there is none.
`a2run --ezcolor-int=irq|nmi|open` and `a2shot --ezcolor-int=...` (POM2's
`setEzColorInterrupt`) pick the wiring. The library and ROGUE never set R1
bit 5: they poll F (`EZ_WAIT_VBLANK_SAFE`), which works with any wiring
(`rogue/tests/test_rogue_pom2.py` replays a game under NMI and open: same
VRAM). A program that wants the frame interrupt must work with both:

- One handler for both vectors: NMI through `$FFFA` → `$03FB` (put a `JMP`
  there), IRQ through `$FFFE` → ROM → `$03FE`. The II / II+ ROM (`$FA40`)
  saves A at `$45` and leaves its restoring to the handler; the enhanced //e
  ROM pushes A, X and Y, and takes back control at the handler's `RTI` to
  restore them itself (no `$45` on that path). Point `$03FB` at a stub
  `STA $45` that falls into the IRQ handler, and end it with `LDA $45 /
  RTI`: right on the II+ IRQ and on the NMI, harmless on the //e IRQ
  (the ROM restores A after it). It must read the status to release `/INT`.
- SEI does not mask an NMI, so `EZ_PAIR_SEI = 1` (the library's control pairs
  under SEI) only protects the IRQ wiring. A status read that splits a
  main-line control pair resets the flip-flop and the pair decodes wrong.
  The recipe tested on a2run and POM2 (`t_pairs` in `dev/tests/test_ezcolor.py`,
  ][+ and //e, the three wirings): around every pair `PHP / SEI / INC busy`
  … `DEC busy / PLP`; a handler that finds `busy` set skips the status read
  and sets `pend`; after the pair the main program reads the status itself
  when `pend` is set (it re-arms the edge). A single data access needs no
  guard. Without the guard, under NMI, 2 KB of address + data pairs come out
  with 6 bytes misplaced; with it, none.
- The NMI is edge-triggered: one per frame, and none at all after a handler
  that never reads the status (an IRQ would re-enter at once instead).
- The VDP runs on its own crystal (17,067 cycles a frame, 59.92 Hz, phase
  drifting against the CPU): never time a VDP effect on `$C019` or the Apple
  video, PAL or NTSC.

```asm
.include "apple2.inc"
.include "tms9918.inc"          ; ezcolor.inc + POM1's macros, driver ZP
        JSR     ez_detect
        BEQ     no_card
        JSR     init_vdp_g1     ; dev/lib/tms9918/tms9918m1.asm
        WAIT_VBLANK
        ; ...
.include "tms9918m1.asm"
.include "tms9918_pad.asm"
.include "ezcolor.asm"          ; last
```

Size: `ez_detect` with the primitives it needs and `ez_patch`: 213 B; every
helper referenced: ~500 B. Tests: `dev/tests/test_ezcolor.py` (`make test-hgr`).

## PT3 decoder: `pt3/` (WARGALAGA II, 2026-10-23)

[`pt3/pt3.s`](pt3/pt3.s) is Vince Weaver's pt3_lib 0.5 decoder, used under
its 0BSD option ([`pt3/pt3_lib-NOTICE.txt`](pt3/pt3_lib-NOTICE.txt): upstream
revision, what changed). Local corrections in `pt3_lib_core.s` make the
conversion option apply to noise too, preserve full 16-bit envelopes and signed
sample offsets, and fix amplitude slides and vibrato countdowns.
The optional fixed-note-table specialization also changes `pt3_lib_init.s`
while retaining byte-identical output for the general configuration.
`pt3_zp.inc` puts its 32 zero-page bytes at `PT3_ZP` (outside ProDOS's
`$FA-$FF`); `pt3.s` keeps decoding only: `pt3_init_song`, then `pt3_tick`
fills `AY_REGISTERS..+13` for one AY (R13 `$FF` = unchanged) and loops.
No IRQ installation, slot patching or AY writes: the program owns those
(the policy below). The 1.77 MHz conversion is off unless
`PT3_FREQ_CONVERSION = 1` (zero and undefined both disable it).
`test_pt3_registers.py` executes all 32 noise periods, all 4,096 tone periods
on each channel, and all 65,536 envelope periods with conversion enabled
and disabled. `test_pt3_notes.py` covers amplitude bounds, vibrato, all note/ornament
pairs, and signed sample envelope offsets. Its compatibility model follows
[Vortex Tracker's engine](https://github.com/oisee/vti/blob/master/trfuncs.pas),
including the historical byte wrap before ornament clipping. Removing the
unintended noise conversion and three redundant tone loads saves 22 bytes
and 34 cycles in the disabled conversion path, separately from the other
correctness changes. Include it from a module of its own (its labels
are many). Size: ~1.7 KB code, 448 bytes of tables, ~570 bytes of init.
Measured in WARGALAGA II: 1 450-2 400 cycles a tick (mean 1 570) for a
two-voice song. That game links it with its song for aux `$6000` and calls
it through bank-switching trampolines from its timer 1 handler
(`wargalagaii/src/music.s`, `sound.s`).

`PT3_FIXED_NOTE_TABLE=-1` (the default) selects the module's table at runtime.
For an immutable module, 0..3 omit unused table generators. Table 1 saves
**231 code bytes** (2,701 → 2,470 in the isolated default fixture), with no
extra RAM/ZP or per-tick work. Initialize with the tick source stopped or
masked. Fixed-table init returns C=0 on success; a mismatched header returns
C=1, sets DONE, produces a silent register buffer (R7=$3F, R13=$FF), and
makes ticks no-ops. The caller still flushes hardware registers. A matching
reinitialization restores playback; the existing writable-code contract applies.

Wargalaga validates its generated header against the option in `music.s`.
Its reader+song region shrinks 3,158 → 2,902 bytes, freeing 256 bytes of
headroom inside the padded music region; WG2.AUX size stays unchanged.
All 2,000 sampled ticks retain exact cycles/registers; init saves eight cycles.
`test_pt3_fixed.py` checks default byte identity, all tables/headers, both
CPUs and storage/conversion modes, silent failure, six-cycle no-op ticks,
reinitialization and producer/header disagreement before writes.

## PT3 extension: feasibility and proposed scope (2026-10-22 notes)

PT3 music support can be added as an optional module, at no cost
to games that do not link it. The hardware is already covered by
`mockingboard.asm`; the decoder is now `pt3/` (above).
The preferred base, after examining A2FileCmd, is its **corrected ca65 port
of the GROUiK / French Touch player** (`src/plugins/ppt3/`), a translation of
S.V. Bulba's ZX player with Ivan Roshin's table generators,
published under GPL-3.0-or-later. A2FileCmd keeps the ACME original, tests
the identity of the unadapted port, separates decoding from AY writes and adds
checks on reads, stack, command stream duration as well as
frequency corrections. Its documented report compares 400 songs
over 3,000 ticks: 394 give the same registers as its corrected pt3_lib,
with six explained differences; this result does not demonstrate a CPU gain.

Do not copy its AUX driver as is: its trampoline forces LORES, masks
IRQs during decoding and puts the engine at AUX `$2000` and the song at
AUX `$4000`. Those areas belong to our games' DHGR pages. Plan a
main RAM placement or an AUX one outside video, move the constants and measure
the cost of the protections. Its current image costs 4,813 bytes plus 613
bytes of variables/tables, excluding song and driver. This makes the choice of
GROUiK relevant for reusing the already-tested adaptation, without presuming
that it is smaller or faster. Vince Weaver remains an alternative.

[Vince Weaver's player](https://github.com/deater/dos33fsprogs/tree/1871fc43b57cc8cf4b2353ae115d0ca84a1a33ea/music/pt3_lib)
is a ca65/6502 base: its decoder produces the AY registers separately
from writing them to the hardware. Its licence offers 0BSD or GPL-2.0-only;
choose the 0BSD option for an adaptation in this GPL-3.0 repository.

Proposed architecture: a singleton decoder with initialisation of a
resident song, decoding of one tick, pause/resume, loop and stop; cc65
wrappers; then an AY output using the existing backend. The
envelope register R13 must not be rewritten when the decoder returns `$FF`:
that marker keeps the current envelope. The upstream player duplicates three
voices across the two AYs; this does not provide six independent voices.

The [upstream README](https://github.com/deater/dos33fsprogs/blob/1871fc43b57cc8cf4b2353ae115d0ca84a1a33ea/music/pt3_lib/README.pt3_lib)
claims about 3 KB plus the song, 26 ZP bytes and typically 10–15 %
of the CPU at 50 Hz. These are upstream estimates, not measurements in our games.
It requires a song aligned on 256 bytes and contains self-modifying code.
Its fixed ZP addresses will have to become ld65 allocations; its compiled
song address will have to be adapted to the chosen API. The conversion of
Spectrum/Mockingboard AY frequencies and the music timing must be
explicit: a 50 Hz music tick must not depend on the game's FPS.

Keep IRQs under the application's responsibility, like the existing
frame pacing. Do not import the upstream player's IRQ installation, slot patches or
//c ROM workarounds. `mb_tick` polling can serve
a first example, but merges missed expiries. For steady
music in game, the player will have to use dedicated scratch,
preserve the interrupted context and share the timers with frame pacing and
the mouse according to an explicit policy. Graphics calls stay out of IRQs.

Before integrating into a game: measure the maximum cycles per tick, the ZP,
both stacks and the song's place in the ld65 map; compare the AY
frames against a reference and test end/loop/pause, R13, no card, DOS/ProDOS
exit and interrupts during DHGR rendering. The current
`test_game_cadence.py` test validates a simple AY service during play, without
demonstrating the CPU budget of a PT3 decoder. Start with a standalone
II+/IIe example before choosing a game and adding the //c path.

## Auxiliary memory (`auxmem.asm`)

128 KB //e / //c, 65C02. Include it after the callers (`.ifref`), in the
segment the code goes in; it can be included again (another segment, or
first at the top of the source for the `AUXMOVE` macro): each routine is
assembled once, where it is first both referenced and not yet defined.
Entry: main RAMRD/RAMWRT, main zero page and stack (ALTZP off), 80STORE
off; exit the same, the I flag restored. Not for an IRQ handler.

| Routine | Input | Effect | Cost |
|---|---|---|---|
| `aux_store` | A = pages (0 = 256), X = first aux page, Y = first main page | main → aux, RAMWRT aux, interrupts masked for the whole copy | 35 B; ~14 cycles a byte; ZP `auxmem_src`/`auxmem_dst` (2+2, define them first to alias) |
| `aux_fetch_pages` | A = pages, X = first aux page, Y = first main page | aux → main; RAMRD aux hides the code in main RAM, so the page loop runs from a 16-byte stub copied to the zero page at each call (`auxmem_zcopy`); interrupts masked one page at a time (~3,600 cycles) | 36 B + 16 B template; 16 ZP bytes (`AUXMEM_ZP = addr` to place/alias them) |
| `aux_fetch_chunked` | A/Y = aux source (low/high); `auxmem_fdst`, `auxmem_flen` | aux → main any length through the ROM's AUXMOVE (`$C311`), `AUXMEM_FETCH_CHUNK` bytes (64) at a time under SEI; `AUXMEM_FETCH_SCAN = 1`: `jsr _a2_vbl_scan` between chunks | 109 B (112 with the scan); ~36 cycles a byte; consumes `auxmem_fdst`/`auxmem_flen`, scratch `auxmem_fsrc` (2) and `auxmem_fn` (1), BSS unless defined first |
| `aux_store_chunked` | A/Y = main source (low/high); `auxmem_fdst` (aux), `auxmem_flen` | main → aux, the same routine the other way (the direction patched in at each call; X clobbered); referencing both before inclusion adds 8 B; a store first referenced by a later include adds a 14 B wrapper; `aux_fetch_chunked` alone stays byte-identical | 105 B for both in MB TRACKER (`auxmem_fsrc` = `ptr1`, `auxmem_fn` = `tmp1`: zero page; `AUXMEM_FETCH_CHUNK = 128`) |
| `AUXMOVE first, last, dest, dir [, jmp]` | constants or labels; `dir` = `AUX_TO_MAIN` / `MAIN_TO_AUX` | macro: the ROM's AUXMOVE of first..last (inclusive) to dest; `jmp` = tail call | 28 B (`$3C-$3F`, `$42/$43`); the ROM leaves I alone |

C: `apple2aux.h` (dev/lib/apple2c): `aux_store(pages, aux_page)` (a macro
over `aux_store_packed(pages | aux_page << 8)`: one argument in A/X, no C
stack) from the main page `aux_store_src` (`$20` at first), in
`$(APPLE2C_AUX_SRCS)` (`apple2aux.s`, on cc65's `ptr1`/`ptr2`), and
`aux_fetch_pages(pages, aux_page, main_page)` in `$(APPLE2C_AUXFETCH_SRCS)`
(`apple2auxfetch.s`; its C entry costs 9 B, assembly callers `jsr
aux_fetch_pages` directly). Make both objects depend on
`$(APPLE2C_AUX_DEPS)`. ProDOS files go straight into aux with
`prodos_load_aux` (dev/lib/prodos, on `aux_store`).

Users: ROBOT SPACE STATION (`aux_store` for the text bank and the overlays at
boot, `aux_fetch_pages` for its overlay switches: `src/overlay.s`, 11 B),
WARGALAGA II (`AUXMOVE` ×3, `aux_fetch_chunked` with `AUXMEM_FETCH_SCAN = 1`
as its `aux_fetch`, included in place so that `pack_check` falls into it:
byte-identical; `aux_store` under `prodos_load_aux` at boot), MB TRACKER
(`aux_store_chunked` / `aux_fetch_chunked` with `AUXMEM_FETCH_CHUNK = 128`
under its `aux_put` / `aux_get`, the four variables its own: `src/mbt_asm.s`,
−17 B against its copy loop).
`dev/tests/test_prodos_file.py` (`make test-tools`) runs `aux_store` (via
`prodos_load_aux`), `aux_fetch_pages`, `aux_fetch_chunked` and `AUXMOVE`
on an enhanced //e.

### Pattern: an aux trampoline at the same address in both banks

Code that must run with RAMRD/RAMWRT aux for a while (a player whose song
and code live in aux, called from an IRQ) can be entered through a short
trampoline copied to the **same address in main and aux** (WARGALAGA II,
`src/sound.s`: `tramp_install` puts its `TRAMP` segment at `$1FE0` of both
banks, AUXMOVE main → aux after a main copy):

```asm
tr_tick:
        sta $C005                ; RAMWRT aux
        sta $C003                ; RAMRD aux: the next fetch comes from the
        jsr pt3_tick             ; aux copy, the same bytes, so it goes on
        sta $C002                ; RAMRD main (the next fetch: main again,
        sta $C004                ; the same bytes)
        rts
```

Switching RAMRD swaps the bytes under the PC; since both copies are equal,
execution continues seamlessly. Rules: interrupts masked (or the caller is
the IRQ handler) while the banks are switched; zero page and stack stay
main (no ALTZP), so the aux code can use them; the called code and its data
live in aux at their run addresses; the trampoline's bytes must be
identical in both banks (install it again after anything overwrites
either copy). This is a pattern to
copy, not a library routine: its address, the entries and the ZP are the
program's.

## Keyboard entry sharing

`wait_key` and `poll_key` share the pending-key strobe, strip and uppercase
tail. Linking both saves eight code bytes; either alone saves three.
Polling saves one cycle without a key and two with a key; wait alone saves
three, while combined wait keeps its cost. Uppercase-only and unused
includes remain byte-identical. No zero-page or stack space is added.
`test_kbd.py` checks 40,960 register/flag cases including D=1, 61,440 exact
port-access cases, and 192 queued hardware keys on II+/IIe, with renamed
entries and repeated empty polling. The strobe is accessed exactly once
per pending key and never for an empty poll.
