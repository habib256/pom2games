# lib/hgrc — C HGR runtime (cc65), Apple II version

*[← dev](../../README.md)*

C runtime for native Apple II HGR video, derived from
[POM1](https://github.com/habib256/pom1) (Arnaud Verhille, GPL-3.0).
The API is declared in `hgr.h`: `hgr_*` functions, `HGR_*` constants.
The soft switches are at `$C050-$C057`, the pages at `$2000` and `$4000`.
The text/keyboard base is [`../apple2c`](../apple2c/).

Used by [`../../../snake`](../../../games/snake/) and
[`../../../light3dball`](../../../games/light3dball/). The vector drawing functions go through
[`../gfx`](../gfx/).

**Mandatory rule: ×1 text is always white; only ×2 enlarged lettering
may be coloured.** Use `hgr_puts8` for small white text and reserve
`hgr_puts_color` for ×2 titles. Colouring small glyphs removes
strokes and degrades their legibility. Leave a black margin if the text
sits next to coloured scenery. See also the rule in [`../hgr`](../hgr/README.md).

See [the current measurements](../../bench/README.md) for whole-call
cycles, loaded bytes and frame budgets. Earlier pass-by-pass figures below
describe the layout used at the time. Rebuild the relevant client to
measure the cost of combined features.

## Building as an archive

The assembler kernels are split: initialisation (mode, initial clear,
LORES, line-table switching), clearing, byte rectangles,
pixel rectangles, cells, pixels, colourising, ×1 text, ×2 text,
decimal conversion, bitmap sprites, aligned sprites and preshifted sprites.
The C wrappers follow the same split. The font and the shared
parameters are defined only once, in their own objects.

Compile `HGRC_ALL_SRCS` into an `ar65` archive, then link the program against
that archive. `ld65` extracts only the objects it needs: unused
families take up neither code nor zero page. The per-program exclusion flags
have been removed. The three C demos share a single archive.
Linking all the `.o` files directly would instead pull in every family.

Three objects carry the mode switches: `hgr_mode_asm.s` (`hgr_init`,
`hgr_text_restore`), `hgr_mode_clear_asm.s` (`hgr_init_clear`) and
`hgr_lores_init_asm.s` (`hgr_lores_init`); `hgr_flip_rows` is in
`hgr_rows_asm.s`. Like the other archive members, each one is linked only
if the program calls one of its entry points.

Mutable HGR rows and their native builder live in `hgr_build_rows.s`;
`hgr_row.s` and `hgr_show_page.s` are separate members. Plain drawing
clients omit the page manager and its 50-byte LORES state. Display-only
clients omit all mutable tables. The builder writes all three 64-line thirds together.
Their high bytes match and the low bytes differ by 40 and 80. The cold
call takes 3,783 cycles, a warm call 19. The builder reuses the clear
carry between rows, resetting it after an eight-line wrap. With
`HGRC_ROWLO_FIXED=1` the low bytes come from the immutable table and
the cold call takes 1,357 cycles. The builder writes all six
copies of each high byte together. The fixed high-byte table is a
separate archive member, so this option only requires 192 table bytes.
Neither version uses the C stack. `hgr_row(191)` takes 53 cycles and
returns NULL for every input above 191 without initializing tables. Display takes
29/30 cycles, treats every nonzero page flag as page 2 and retains the
soft-switch sink write. `hgr_set_draw_page` still shifts initialized HGR
and LORES tables synchronously. `test_hgr_rows.py` checks cold bases,
all 256 row inputs, page normalization and display truth values
on II+ and IIe.

`hgr_set_draw_page.s` normalizes the page argument and updates both table
families without a C software stack. A page change flips the 32 distinct
HGR high bytes with XOR $60, writing each result to six positions. It
walks the first 32 scanlines of a third and sets bit 1 for the other 32.
A cold page-2 selection builds the requested page directly in 3,835 cycles.
Selecting the same page takes 66 cycles. A page-2/page-1 round trip takes
2,887 cycles or 3,315 with LORES rows already built. Both row-table
variants are tested on II+ and IIe.
`hgr_lores_state.s` owns the independent 50-byte LORES state: default-page
LORES clients omit HGR rows and page management, saving 388 RAM bytes and
391–420 loaded bytes in the point/read/clear benchmark clients. Explicit
page selection still imports both table families. The row test checks all
256 page arguments before and after LORES initialization, including
synchronous row updates and preservation of the displayed page.

The independent x/7 builders use absolute indexed stores. Columns are
written in two 140-pixel halves, with a difference of 20 columns. Masks and
phases repeat every seven pixels, so each value fills four positions spaced
70 pixels apart. No builder needs a zero-page pointer.

| Builder | Code bytes | Cold cycles | Clobbers |
| --- | ---: | ---: | --- |
| Columns | 35 | 3,090 | A/X/Y |
| Masks | 34 | 1,976 | A/Y |
| Phases | 36 | 1,978 | A/Y |
| All three with `HGRC_X7_FOLDED=1` | 60 | 6,933 | A/X/Y, tmp1 |

`test_hgr_x7_tables.py` verifies every byte at 256 table alignments, guards
on both sides, warm calls and IIe boundary alignments. The folded option
uses the same two halves for all three tables. It saves 45 code bytes and
two BSS bytes if all tables are used. With fewer tables the independent
builders save RAM and cold cycles. See the [option table](../ABI.md#speedram-options).

The C wrappers read `hgr_col7`, `hgr_phase7` and `hgr_mask7` directly.
`hgr_prepare.inc` checks the readiness flags for just the required tables
together. On first use the individual builders still handle partially
prepared tables and the folded x/7 variant.

Warm calls with C arguments take 194 cycles for
`hgr_plot(139,40)` and 207 for `hgr_unplot(279,191)`.
The C point entries link separately. They test y before calling the
shared setup, which retains the low x byte in X on the warm path.
A cold call saves X around the builders and retains y in `tmp2`. The
unchecked entries in `hgr_pixel_raw.s` share address lookup. They alone
need the dedicated `hgr_p_y` parameter, saving one zero-page byte in
C-only clients. Set both parameters before a native call. A program
using both pairs trades 14 bytes for 106 cycles compared with the
intermediate build. `test_hgr_pixels.py` checks cold rejects, first use
at (279,191) and both pages with normal or folded tables.

The preshifted-sprite entries share descriptor validation and read the
descriptor directly through its zero-page pointer. The general entry saves
the mode in the blit block. The dedicated XOR entry links its own row loop
without the general dispatcher or SET/CLEAR code. Compared with `9cc9e50`,
isolated XOR, general and combined clients save 124, 62 and 66 loaded bytes
respectively. A 7×16 XOR takes 1,713 / 1,834 / 1,909 cycles at phases 0/3/6.
The C-stack peaks are three bytes for XOR and five for the general entry.

Phase offsets use the full dimensions before clipping. Phase zero skips
the product. For a smaller factor below ten, setup starts with one copy and
adds the larger factor up to eight times. Otherwise it uses eight binary
steps. Setup takes 173 code bytes. The arithmetic fixture measures 256
cycles for stride 2, height 16, phase 3 and 478 for 255×255, phase 6.
`test_preshift_setup.py` checks 64,260 combinations normally; `--full` or
`make test-preshift-setup-full` checks all 910,350 nonzero dimension/phase/
placement combinations, including 16-bit pointer wrap and preserved tmp4.

Rows are built even for rejected calls. Columns and phases are built only
for a valid descriptor and coordinates. Masked and preshifted sprites
check both readiness flags together before calling the builders. `test_preshift_bounds.py` compares
1,304 paired frames and 160 cold calls per configuration, including every
byte stride/height, all seven phases and modes, both pages and screen
holes. It supports II+ and IIe with normal/folded table builders. The
internal `hgr_xs_run` entry remains available with its existing contract.

`hgr_blit7.s` reads the byte width once and keeps it as the source stride
when the right edge clips the draw. Both blitters use `hgr_blit_frame.inc`
to check the lazy table flags, reject empty or invisible rows before
horizontal setup and load the source pointer. If any table is missing,
the builders still run before validation, including for rejected calls.
A 4-byte × 8-row SET sprite takes 1,361 cycles and a clipped one-byte XOR
takes 387. An isolated byte-aligned client saves 44 loaded bytes against
`9cc9e50`.

`test_hgr_blit7.py` covers 2,164 warm and 18 cold cases,
all visible x coordinates and byte dimensions, all modes (including the
existing CLEAR fallback), source row stride, both pages, palette bits
and screen holes. It supports IIe and folded-table variants.
The byte kernel keeps the scanline in X and counts backwards in Y from
the last visible offset. Width is bounded to 1..40 bytes. SET and CLEAR
share the row address and stride updates. The low-byte address sum never
carries. A stride crossing a page clears carry after incrementing the
high byte, so other rows can reuse the clear flag. A full-page SET takes 171,354
cycles in the [benchmark](../../bench/README.md#hgr-sprites-and-lookup-tables).

Recolouring alternates even/odd column bodies, selecting parity once per
row. With the native wrapper, `hgr_colorize(7,32,140,16,HGR_ORANGE)`
takes 8,609 cycles. The earlier kernel/carrier pass reduced 11,571 to
8,947 cycles and saved 48 bytes: the shared assembly carrier selector
saved 54 loaded bytes and the rectangle loop grew by 6. RAM,
zero page, clipping and byte-granular colouring are unchanged. The selector
also saves 54 bytes in coloured-text clients. `test_hgr_color.py` checks
all 256 selector inputs, rectangles and tinted text on both pages under
NMOS 6502 and 65C02; invalid colours preserve the carrier parameters.

The 16×16 text kernel skips blank rows and expands the two nibbles of
each glyph row into seven-bit fragments. The two 112-byte tables are
indexed by phase and nibble. The high nibble starts eight pixels later,
one bit into the next HGR byte. The shared macro carries the remaining
bits into the tail. Text reuses the same mask on both scanlines.
Opaque HUD cells also paint the background of blank rows.
`test_hgr_text16.py` checks all 256 row patterns and all 96 built-in glyphs
under five carriers, seven phases, both column parities and both pages.

The doubled-text entries in `hgr_text.s` prepare arguments directly, share
one rendering path and retain the white fallback for every color outside
1..4. They save **201 loaded bytes for white / 214 for color** in isolated
clients. C-stack peaks fall **10 → 3 / 11 → 5**, and an empty white string
takes **278 instead of 627 cycles**. RAM and zero page remain unchanged.
The fitting count uses fifteen cells for x=0..8, one for x=256..264, and
bounded subtractions for the middle range, retaining the x index for
column/phase lookup. Tables are still built before coordinate rejection.
`test_hgr_text16_entry.py` checks both C entries over all 65,536 x values,
256 y values, all 256 colors and 240 cold calls, on both CPUs and with
normal/folded tables. Its assembly sink verifies the exact string/font,
position/count and carriers; the rendering oracle checks actual pixels.
The independent `hgr_text16_cells` helper remains available and tested
for all 265 room values, but is no longer linked by these text entries.

`hgr_putu` and `hgr_putu8` share native decimal preparation while retaining
separate archive entries for the two fonts. Six bytes are reserved on the
C stack; the three coordinate bytes move to its new top, freeing their old
slots for the buffer. The text call consumes the coordinates, then the
number entry releases the six-byte buffer. No static buffer or extra RAM
is introduced. Isolated clients save **41 loaded bytes**, C-stack peak
**14 → 9**, with unchanged hardware-stack peaks. Printing 65535 takes
**11,319 / 6,226 cycles** in doubled/native-size text (11,429 / 6,318 before).
`test_hgr_unsigned_entry.py` checks all 65,536 values per font, every x/y
argument bit, caller guards, all 256 stack alignments per entry and real
rendering at decimal boundaries, phases and edges on both CPU models.

`hgr_puti` uses a native seven-byte local buffer and relocates the coordinates
once, like the unsigned entries. The existing text-source pointer retains
the buffer start while the conversion pointer advances past a negative sign.
Unsigned two's-complement negation handles −32768. Its isolated client saves
**74 loaded bytes**, C-stack peak **15 → 10**, with unchanged RAM, zero page
and hardware-stack peaks. Printing −32768 takes **12,325 cycles** (12,469
before), zero **2,622** (2,728), and −1 **3,432** (3,583). The exhaustive entry
test checks all 65,536 signed strings and 1,024 stack alignments, including
both pointer page crossings, on II+/IIe. The pixel test checks 272 scenes
per CPU: signs, zero, decimal boundaries, clipped strings and both pages.

Decimal entries reserve their local frame directly after saving the value
and release it through `addysp`. This follow-up saves another eight bytes
per isolated client and 11–31 cycles on measured warm calls, without
changing stack peaks. The doubled-font unsigned cold call rises from
26,664 to 26,697 cycles (+0.12%); its existing cycle reference is retained.

`hgr_putx` reserves a five-byte local buffer and moves the coordinates
to the top of the C stack. The private `gfx_hex_to_ptr1` entry consumes
the word in `tmp1/tmp2` and leaves the buffer pointer in `ptr1` for text.
The C-stack peak falls from 10 to 8 bytes. Against `6c9f11c`, FFFF takes
7,585 cycles instead of 7,625 and a rejected origin takes 458 instead of
522. The entry test checks all 65,536 strings, 1,024 stack alignments
and 96 rendering scenes on II+ and IIe.

`hgr_putu_field` prepares its decimal buffer and both rendering calls in
assembly. The consumed value slots hold the clamped width and digit count,
so these survive the erase call's scratch clobbers. It still erases
`width*18-2` pixels before printing, aligns on the right when the value fits,
and preserves the historical overflow behavior. Invalid origins and zero
width are rejected before allocation. Isolated clients save **157 loaded
bytes**, C-stack peak **17 → 15** (rejections **13 → 5**), with unchanged
RAM and zero page. Padded/overflow/clipped fields take **12,654 / 13,439 /
3,276 cycles**, previously 13,022 / 13,660 / 3,639. The combined warm HUD
saves 144 bytes and falls **29,029 → 28,372 cycles**.
The entry test checks 131,584 calls, all scalar domains, both rendering
argument lists, scratch lifetime and 512 stack positions on II+/IIe.
The 1,144-scene pixel oracle passes on both CPUs with normal/folded tables,
covering all widths, decimal boundaries, overflow, invalid/clipped origins,
pages and palette. The erase path preserves the conversion pointer used
for the following text call; no global formatting buffer is introduced.

`hgr_text8.s` prepares the 8×8 string entry directly from the cc65
arguments. For x≤273, the fitting count is `(281-x)>>3`. A carry supplies
the ninth bit of the difference. Invalid high bytes and zero counts return
before any table lookup. The string pointer survives lazy initialization
of the row, column and phase tables, including on rejected calls.
`hgr_text8_run.s` handles iteration independently of the glyph blitter.
Compared with `6c9f11c`, the string clients save 12 loaded bytes. The
phase-3 and phase-6 examples take 7,760 and 7,648 cycles. An empty string
takes 241 cycles.

`test_hgr_text8_entry.py` uses an assembly sink to inspect the actual
kernel arguments for all 65,536 x values and 256 y values, plus 30 cold
calls. It checks clipping, fitting counts, string/font pointers and lazy
tables with normal/folded builders on II+ and IIe. The real glyph tests
and integration tests separately verify the rendered pixels and palette.

The 8×8 kernel uses X for the glyph row and omits a redundant upper-byte
mask: an eight-bit row shifted by at most six fits in fourteen bits.
Together with the shared glyph-address helper, this saves 11 code bytes
and 6.1..6.7 % of the cycles for `"APPLE II"` at phases 0/3/6. RAM, zero
page and stack peaks are unchanged. `glyph_addr` itself saves 3 bytes and
takes 54 instead of 61 cycles including JSR/RTS; it preserves X/Y and
handles unaligned font bases. Its test checks 147,456 calls per CPU model,
including incoming carries and 16-bit address wraparound. The 8×8 rendering
test also covers all 256 source row patterns and the screen edges.

The pixel-rectangle kernel shares edge-mask setup for single-byte and
multi-byte rectangles, omits redundant seven-bit masks, and skips interior
counter setup for a single byte. It saves 42 code bytes without changing
RAM, zero page or stack peaks. With the native C-ABI wrappers, the
140×16 fill takes 4,845 cycles and `hgr_cell(1,4,1)` takes 708. `test_hgr_rects.py` checks 752
C/native fills and clears per CPU model: every edge phase, widths of
1..40 bytes, clipping, both pages, palette clearing and untouched holes.

Pixel rectangles now keep their two columns and four edge masks in
`tmp3/tmp4` and `ptr3/ptr4`. This releases six private zero-page bytes;
only the full-byte fill value still needs its own byte. The kernel makes
no calls and leaves the public parameter block intact. Code, cycles, RAM
outside zero page and stack peaks are unchanged in the isolated rectangle,
cell and axis profiles. Cold calls still pass with separate or folded tables.

Byte rectangles (`hgr_fill_rect`) traverse rows backwards with Y as the
offset and pair counter. An odd width enters at the second store; pairs
take 19 instead of 21 cycles. The kernel saves seven code bytes without
changing RAM, zero page or stack peaks. With the native wrapper, a 40×16-byte fill takes 7,097 cycles,
and 39×16 takes 6,985.
`test_hgr_byte_rects.py` checks 2,204 fills per CPU model: all 820 valid
column/width pairs, all 256 fill bytes, clipped/empty rectangles, both
pages, palette bits and untouched screen holes.

The recoloring wrapper is native too (`hgr_colorize.s`), retaining the
same byte-granular effect, clipping and rejected colors. It saves 180
loaded bytes in isolated clients: a one-byte call takes 450 instead of
788 cycles, a clipped call 797 instead of 1,167. The C-stack peak falls
from 10 to 5 bytes and hardware peak from 7 to 6, with unchanged other RAM
and zero page. Cold tests cover the normal and folded table builders;
invalid geometry/colors preserve carrier parameters, and lazy table
initialization still precedes rejection.

The public rectangle/cell wrappers now use native argument loading and
clipping in `hgr_rect.s`, `hgr_pixrect.s` and `hgr_cell.s`. Their isolated
clients save 78, 226 and 25 loaded bytes respectively. A one-byte fill
improves from 406 to 309 cycles; a clipped pixel rectangle from 1,041 to
665. C-stack peaks fall from 5/13/3 to 4/4/2 bytes, and the pixel wrapper's
hardware peak from 9 to 6. Other RAM and zero page are unchanged. Arguments
remain on the software stack through the kernel, then a tail cleanup
avoids an extra hardware-stack byte. `test_hgr_rect_cold.py` verifies valid,
empty and invalid first calls on both pages and CPUs, including all lazy
tables and screen holes. Empty/invalid calls still initialize the same
table families as before.

### Packed bitmaps

`hgr_blit` draws MSB-first data at any pixel position. The C entry computes
`d = 279 - x` once. A borrow rejects an off-screen origin. The existing
column and mask tables then give the destination column `39 - col7[d]`
and the first sentinel `mask7[d]`. The source stride stays
`ceil(width/8)` even when fewer pixels fit.

The kernel shifts each pixel through carry into the accumulator.
One sentinel marks the end of the source byte. A second marks the end
of the seven-pixel destination group, including a shorter first group.
The last partial group is padded with transparent pixels. Each nonempty
group needs a single store, and the palette bit survives all three modes.
The kernel adds the first column to the row address once. Even the
largest row offset plus the last visible column fits in a byte, so each
group advances just the low byte. SET already has Y at offset zero.
Direct calls to `hgr_blit_run` still use `hgr_b_mask = 1 << (x % 7)`.
That adapter and its zero-page byte are in a separate archive member.
A C client using only `hgr_blit` omits both.

`test_hgr_bitmap.py` checks 2,352 warm and 40 cold cases plus six partial
initializations per configuration on II+ and IIe with separate or folded
tables. It covers both pages, all
seven phases, every byte width and source byte value, clipping, palette
bits, screen holes and the CLEAR fallback. The sanitized bus probe in
`test_video_memory.py` counts source reads and destination writes for both
blitters, including padded rows and source pointers crossing a page.

## Integration

`$(DEV)/cc65/apple2.mk` provides `HGRC`, `GFX`, `APPLE2C`, `BUILD`, the tools
and the `$(DISK)` rule; then include `hgrc.mk` and `../apple2c/apple2c.mk`.
The shared rules in `hgrc_build.mk` build `$(BUILD)/hgrc/hgrc.lib`
(`$(HGRC_LIB)`). Example:

```make
DEV ?= ../dev
include $(DEV)/cc65/apple2.mk
include $(HGRC)/hgrc.mk
include $(APPLE2C)/apple2c.mk
DISK := $(DIST)/GAME.dsk
HGRC_EXTRA_SRCS := $(APPLE2C_SRCS)

all: $(DISK)

# Provide the compile rules for crt0_apple2.o ($(A2_CRT0)) and main.o.
$(BUILD)/game.bin: $(BUILD)/crt0_apple2.o $(BUILD)/main.o $(HGRC_LIB)
	$(CL65) -t none -C $(A2_HGR_C_CFG) -o $@ $^

$(DISK): $(BUILD)/game.bin $(DOS33_DEPS)
	@mkdir -p $(DIST)
	$(DOS33) --bin GAME=$(BUILD)/game.bin@$(LOAD)

# After the first target, so that "all" stays the default target.
include $(HGRC)/hgrc_build.mk
```

`HGRC_BUILD`, `HGRC_CFLAGS` and `HGRC_ASMFLAGS` can be customised.
Objects encode their directory and extension in the archive member
name. `config.json` records the options, tools and sources; changing
the flags invalidates the objects without a prior clean. An identical
build leaves the objects and the archive untouched.
The `HGRC_*_SRCS` lists remain available for building an archive
with a subset of families. See the Makefiles of Snake, the demos and
the [HGR example](../../../demos/hgr/Makefile).

## Measured size

Historical before/after comparison for the first split, with cc65 2.18 and `-Oirs`, on
the same game sources (size of the `.bin` file and ZEROPAGE segment of the
`.map` file). This historical measurement includes the IIe video transitions and the assembler
kernels for text, clearing and page flipping. The zero page
includes the program's C runtime.

| Program | Binary before → after | Zero page before → after |
|---|---:|---:|
| Snake | 10 218 → 8 573 bytes | 99 → 80 bytes |
| Bounces | 12 263 → 11 348 bytes | 99 → 79 bytes |
| Animals | 13 139 → 13 121 bytes | 99 → 51 bytes |
| Preshift | 4 611 → 4 247 bytes | 99 → 60 bytes |

Animals mostly gains zero page: the abscissa check and the
restoring of the IIe video soft switches had cost it 76 bytes, which the
assembler kernels took over. The other programs also benefit from
excluding routines that were previously linked for nothing.

## Limits and verification

- `gfx_filled_rect` accepts two inclusive corners, puts them in order,
  clips them to 280×192 and sends the inclusive endpoints to the kernel in
  one pass, including widths above 255 pixels.
- `hgr_fill_pixrect` / `hgr_clear_pixrect` keep an 8-bit width;
  zero draws nothing. These functions reset the palette bit to zero
  in the bytes they touch, even at the edges of the rectangle.
- `hgr_colorize` and `hgr_blit7` reject off-screen abscissas before
  any conversion to an 8-bit column.
- `hgr_blit` reads only the bytes needed for the drawn pixels, including
  when the last line ends exactly on a byte boundary.
- `hgr_sprite_xor` also clips wide source lines, up to
  a stride of 255 bytes, without overflowing the 8-bit column computation.
- The four ASM entries sharing `hgr_sprmask.s` also clip strides
  up to 255 bytes when called directly. `test_sprmask_bounds.py` checks
  both pages, the seven phases and the limits of the save buffer;
  the C engine keeps its 40-byte stride limit.
- `hgr_lores_clear` fills the 960 visible bytes of the drawing page and
  preserves the 64 bytes reserved for peripheral firmware. Its native
  kernel takes 5,442 cycles on page 1 and 5,443 on page 2 in the C
  benchmarks, about 89% less than the former C loop.
- The first LORES point access builds the 24 row addresses in eight
  iterations, one row per screen third at a time. The builder preserves
  Y so the caller can keep the column there. A first write takes 616
  cycles and a first read takes 570. With the table ready, writes take
  167 or 179 cycles and reads take 123 or 132 for even or odd rows,
  respectively. Isolated point clients save 13 loaded bytes over `17a7c46`.
- LORES horizontal/vertical spans and rectangles share a native kernel.
  Fully covered pairs of block rows use two byte stores per iteration.
  Only the unmatched edge nibbles need masking. A 40×48 rectangle takes
  10,714 cycles, down from 12,380 in `17a7c46` and 280,648 in the C loop.
  Horizontal and vertical lines take 1,161 and 1,840 cycles respectively.
  Each wrapper remains an independent archive member. The linker omits
  unused wrappers and the C cell-address helper. RAM and zero page are
  unchanged. `test_lores_spans.py` checks all 40 widths and all four
  combinations of top and bottom row parity on both pages.
- `hgr_lores_init` returns to native 40-column mode after a DHGR or
  80-column display, with `80STORE` off and reads/writes in main
  RAM. Model detection avoids these soft switches on the Apple II+.

`make test-hgr` compiles and runs the routines in **a2run**, on Linux and
macOS. Its 21 steps compare both video pages with a Python model:
256/280-pixel rectangles, limits, pixels, SET/CLEAR/XOR sprites and seven
phases, white/coloured text, numbers, cells, colourising. Four additional scenes check `gfx` cell text on
page 2, the cursor and the numeric conversions. Eighty-one minimal
programs also check that the archive excludes unused kernels and zero-page
blocks. This test is part of `make test` and of CI.

×2 sprite enlargement is available on cc65 with
[`hgr_x2.h`](hgr_x2.h). `hgr_inflate_x2` converts a monochrome source
into a buffer supplied by the caller; `hgr_blit_x2` converts and draws
on demand with an internal 256-byte buffer. These functions are in
`HGRC_X2_SRCS` and the shared archive, extracted only if they are called.
For an animation, convert once at startup, then use `hgr_blit7`
on every frame. Place the sprite at `x = 14*n` to keep its hue.
Banks can also be prepared before compilation.

## DHGR (Apple IIe / IIc)

The [`dhgr.h`](dhgr.h) API provides 560×192 points, 140×192 colours,
segments, rectangles, block transfers, masked sprites and white text.
The DHGR objects are in `HGRC_ALL_SRCS` and the archive; they are extracted
only when a DHGR function is called. `HGRC_DHGR_SRCS` can also be linked
directly. The line-address computation is shared
with HGR in `hgr_layout.h`.

The cc65 entry for `dhgr_plot_color` lives in `dhgr_plot_color.s`.
Projects listing individual sources must include it alongside
`dhgr_plot_color_asm.s` when calling this function. The archive and
`HGRC_DHGR_FILL_SRCS` already include both files. Native lines and
pen-based points can use the pixel kernel without the cc65 adapter.

The native colour and monochrome rectangle entries both clip the
coordinates and release their arguments before calling the shared span
kernel. Rejected rectangles leave the span parameters untouched.

`dhgr_bit_rect` subtracts one from the full 16-bit width. A borrow rejects
zero width, and the remaining offset gives the inclusive right endpoint.
The 17-bit sum saturates at 559. A small rectangle takes 887 cycles and
the last pixel with width 65535 takes 607. Isolated clients save 21 loaded
bytes over `8c8603c`. `test_dhgr_bit_rect_entry.py` checks 328,704 calls per
CPU, including every x with one-pixel and maximal widths, every width at
both screen edges, all y/height pairs, rejected parameter state, scratch
and caller guards, and 1,024 stack placements.

`dhgr_fill_bits` converts zero or nonzero to four identical 0 or 127
pattern bytes. It reads the height, advances the software stack by one
byte and passes the five remaining bytes to `dhgr_bit_rect`, including
for rejected geometry. A small set or clear takes 935 or 936 cycles
respectively. `test_dhgr_fill_bits_entry.py` compares 133,120 calls on
both CPUs. It checks every argument bit, all 256 truth values, raw
forwarding, all four pattern bytes even on invalid geometry, scratch
clobbers, caller guards and 1,024 stack placements.

`dhgr_fill_rect` clips in colour pixels, converts the endpoints to
inclusive bit coordinates and passes the clipped height in X. A colour
client no longer pulls in `dhgr_bit_rect`. An invalid x leaves the pattern
alone. A valid x prepares the pattern even for an empty or off-screen
rectangle. The small and last-pixel cases take 890 and 671 cycles,
down from 1,033 and 813 in `8c8603c`. Both clients save 137 loaded
bytes and their C-stack peaks fall from five bytes to four.
`test_dhgr_fill_color_entry.py` checks 67,840 calls per CPU, including
all 65,536 x/width pairs, every y/height/colour byte, pattern and span
ordering, clipped endpoints, rejected state and 1,024 stack placements.
The same model also passes against the previous two-stage implementation.

Horizontal and vertical DHGR lines each have a native archive entry.
Both set all four monochrome pattern bytes before clipping. Horizontals
pass inclusive endpoints directly to the span kernel. Verticals resolve
the column, mask and bank once with `dhgr_span_split`. Carry retains the
bank while each row masks IRQs for the read, merge and store. The auxiliary
read executes from zero page, and the original IRQ mask is restored on
each row. Vertical-only clients omit the rectangle and span kernels.
Compared with `6c9f11c`, standalone horizontal and vertical programs save
184 and 420 bytes respectively. Forward and reversed short horizontals
both take 848 cycles. The vertical kernel caches the page in zero page
after loading the first scanline into X. The two vertical cases take
1,793 and 1,798 cycles.

`test_dhgr_axes_entry.py` checks 527,104 calls per CPU, including the full
16-bit horizontal endpoint domains against three anchors, every vertical
x and y pair, byte selectors, clipping, rejection, scratch and caller
guards and 2,048 stack placements. `test_gfx_dhgr_lines.py` also checks
the order, bank, value and IRQ mask of monochrome vertical writes.

DHGR state and its four page functions occupy independent archive members.
State itself is split into page, address/bank, pattern, span edges, legacy
parameters and sprite-mask groups. Archive clients reserve only referenced
groups: **5..13 fewer RAM bytes**, with unchanged loaded size, ZP and stacks.
All symbols/types remain available; the all-symbol client still uses 19 BSS
bytes and one DATA byte. Scalar addresses/order are not an ABI.
`test_dhgr_state.py` checks 19 header clients and two explicit source families
on both CPUs, initial values, independent writes, guards and member limits;
`--negative` exercises three fault detectors and `--reference REV` pairs builds.
Draw-page selection takes **25 / 31 cycles** for pages 1 / 2 and **23** for
an invalid selector (previously 93 / 95 / 78), without C-stack use.
Flip retains the old displayed page in Y across two internal calls that
preserve Y, then tail-calls selection: **211 → 88 cycles**, C-stack peak
**2 → 0**, hardware peak **8 → 6**. The two queries retain their original
24 / 25 / 18-cycle paths. Isolated page clients save **63–105 loaded bytes**;
other measured DHGR clients save **41–111**. Clearing rows before mode
initialization saves **409 loaded bytes and 9 zero-page bytes** because it
no longer imports the mode manager. RAM is unchanged. Code placement shifts
some rendering timings: block writing rises **6,615 → 6,678 cycles** and
the colour rectangle **11,790 → 11,809**; the old cycle references remain
in the regression gate. `test_dhgr_pages.py` checks 131,328 state combinations
on both CPU models, initial state, invalid selectors, flip ordering and the
real show/query register contracts. Minimal clients exclude unused page
functions. The full benchmark has **392 cases**, with 78 changed and 314
identical in this pass.

The earlier native conversion of the full-clear and compact-text C entries removed stack slots. `dhgr_clear`
forwards color to pattern preparation and tail-calls clearing without a
local slot: **39 loaded bytes saved**, **112,456 → 112,391 cycles**, C-stack
peak **1 → 0**, hardware peak **11 → 9**. `dhgr_puts_small` stores the two
coordinates, loads the pointer, releases its three argument bytes directly
and tail-calls the string kernel. Its isolated client saves **37 loaded
bytes**; "APPLE II" takes **13,186 instead of 13,220 cycles**, an empty
string **159 instead of 216**, and the last cell **1,499 instead of 1,555**.
C-stack peak falls **4 → 3**; hardware peaks fall by two bytes, including
empty/rejected calls **6 → 4**. RAM and zero page are unchanged.
`test_dhgr_thin_entries.py` checks **132,352 calls per CPU**: all pointers,
x/y pairs and colors, call ordering, callee coordinate changes, scratch
clobbers, guards and 1,024 stack placements. The original C passes the same
fixture. Eight new cases bring the benchmark to **400 cases**; ten change
and 390 remain identical.

The block transfer controller now uses the caller's six argument bytes
throughout. After validation, the width slot stores stride and the byte-x
slot stores a column plus the read/write flag. Each row loads its address
directly from the immutable row tables, with no extra local frame or
per-row argument push. Read and write have separate native archive entries;
a block-only client does not import the byte-address C-ABI helper.
Isolated clients save **323 loaded bytes**, C-stack peak **18 → 6**
(rejections **16 → 6**), hardware peak **11 → 9**; empty/rejected calls fall
to **4 hardware-stack bytes**. RAM and zero page are unchanged.
Reading/writing 8×8 bytes takes **5,664 / 5,328 instead of 6,990 / 6,678
cycles**. Single-byte calls take **500 / 487 instead of 1,132 / 1,115**;
192-row strips **52,440 / 53,592 instead of 71,731 / 72,115**.
`test_dhgr_transfer_entry.py` verifies **526,336 calls per CPU**, including
all bx/width, width/stride and y/height pairs, all pointers, every row's
address/bank/count/buffer, rejection and zero-height side effects, hostile
scratch registers and 2,048 stack placements. The C reference passes the
same fixture. Eighteen new cases bring the benchmark to **418 cases**:
21 improve and 397 remain identical.

The sprite controller is native too. It validates the full color-pixel
extent against stride before right clipping, computes the bank from the
original height, then clips the visible rows. An eight-step product gives
`height * stride`; phase zero skips it. The total phase offset is formed
once and added once to each pointer. Row addresses and pointer advances use
only the nine argument bytes, including the fastcall mask saved on entry.
Isolated clients save **320 loaded bytes** (226 in the partial/opaque
fixtures that already link other runtime helpers), C-stack peak **18 → 9**
(rejections **16 → 9**), with unchanged RAM, zero page and hardware peaks.
The small sprite takes **1,205 instead of 2,272 cycles**; partial/opaque
14×8 sprites **10,442 / 8,331 instead of 12,210 / 10,105**. Phase-0/6
8-row cases fall **5,839 / 6,525 → 4,062 / 4,435**, and a height-255 sprite
clipped to one row **1,999 → 987**.
`test_dhgr_sprite_entry.py` checks **787,456 calls per CPU**: all x/width,
width/stride and y/height pairs, all data/mask pointers, every height/stride
product at all seven phases, every row address/bank/count/pointer, rejected
state, scratch clobbers, guards and 1,024 stack placements. The original C
passes the same fixture. Fourteen new cases bring the benchmark to **432**;
17 improve and 415 remain identical.

DHGR point reads and writes share the private locator `dhgr_locate`.
It rejects invalid y before reading x. A zero mask signals rejection.
For a visible point the carry selects the bank and Y holds the column.
Only auxiliary accesses mask interrupts. The locator and the span kernel
rotate the two high bits of a validated x into the low byte. The high
byte is 0, 1 or 2, so comparing it with 2 supplies the second bit.
Both kernels save two code bytes. Reading an auxiliary or main point
takes 255 or 226 cycles, down from 261 or 232. Setting a bit takes
289 or 252, down from 295 or 258.

The colour kernel merges the old byte and the rotated colour pattern
using one video read per affected byte. The four bank and boundary
cases take 257, 328,
221 and 328 cycles for
x=0..3 at y=191. Each isolated client saves 13 loaded bytes.

`test_dhgr_points.py` checks 694,336 calls on each of the IIe and IIc.
It covers both pages, all selector bytes, invalid coordinates, bank
and IRQ restoration, holes, return values and 2,048 stack placements.

- `dhgr_capabilities()`: bits `DHGR_CAP_EXTENDED` and `DHGR_CAP_AUX_VIDEO`.
  The probe keeps the display and the bytes used in the video holes.
- `dhgr_init()`: returns 1 if the ROM model and auxiliary RAM are suitable,
  0 otherwise. A II/II+ is rejected without touching the IIe soft switches.
  Revision B and the DHGR jumper of a IIe cannot be detected in software.
- `dhgr_draw_page(1/2)` and `dhgr_show_page(1/2)` are independent.
  `dhgr_flip()` shows the drawing page and selects the previously shown page
  for the next drawing. VBL sync belongs to the caller.
- `dhgr_read_block` / `dhgr_write_block`: coordinates in interleaved bytes
  0..79, auxiliary/main order; `stride >= width`. Off-screen parts
  are not transferred. The buffer belongs to the caller.
  The controller loads the buffer once and advances it by the original
  stride between visible rows. The kernel uses X as a countdown and Y as
  a column. After an auxiliary byte only the buffer advances. After a main
  byte Y advances both addresses. Carry distinguishes auxiliary-only raw
  bank values from interleaved rows. The 8×8-byte read and write fixtures
  take 3,761 and 3,393 cycles including C arguments.
- `dhgr_sprite` takes x in **colour pixels** and uses seven precomputed
  shifts. A mask bit of 1 keeps the scenery. Each bank holds
  `stride * height` bytes. The controller applies the phase offset to both
  pointers before bottom clipping. It keeps the incoming mask in scratch
  until validation succeeds, saving two bytes of C stack.
  The kernel indexes the mask and data together. It compensates for Y on
  the screen side after each auxiliary byte. Transparent bytes skip the
  store and opaque ones skip the screen read. Partial and opaque sprites
  take **6,542 and 5,070 cycles** in the eight-row benchmarks.
  `test_dhgr_transfer_native.py` checks every count and bank byte, D/I states,
  palettes, ordered reads and writes, aliases, both CPUs and real VIA IRQs.
  `--negative` tests twelve deliberate faults and `--reference REV` pairs
  sources. A raw count of zero still transfers 256 bytes.
- `dhgr_puts`: opaque white/black text, 8×8 glyphs in **colour pixels**,
  four DHGR bits per font dot, to avoid an artifact tint.
  `"APPLE II"` takes **28,666 cycles** at x=0 including C arguments,
  down from 31,658. Eight spaces take 23,619 instead of 31,651.
  The phase after the fourth pair gives the number of bytes and the
  right mask. At most one low byte has no overlapping predecessor.
  Blank rows skip expansion and still erase through the same masked
  stores. This saves 17 loaded bytes. The string cursor lives in `ptr3`,
  the first column and count in `ptr4`. IRQ masking stays per row,
  with main RAMRD/RAMWRT restored between rows. Tests cover all 255 non-NUL
  input bytes, empty strings, seven phases, both pages/banks and IRQ masks,
  plus right/bottom clipping and untouched pixels and screen holes.
- `dhgr_puts_small` (optional family `HGRC_DHGR_SMALL_TEXT_SRCS`): small opaque white font, **4×5 colour
  pixel** glyphs, five-column advance. Accepts every DHGR alignment,
  converts lower case to upper case and keeps the neighbouring pixels.
  An incomplete cell at the right or bottom edge is not drawn.
  The `dhgr_small_text` benchmark (`"APPLE II"`) takes **12,552 cycles**,
  including C arguments and calls (13,186 before the latest scratch passes).
  The renderer
  prepares the column, ink-table base and edge masks once per glyph, and
  skips auxiliary reads for fully covered bytes. That earlier pass removed
  four code bytes and two BSS bytes. Ink, ink index, first column and byte
  count now use `tmp1..tmp4`, saving another **19 code bytes and four BSS
  bytes**. Tables, zero-page allocation and stack peaks remain unchanged.
  The auxiliary-read trampoline preserves these temporaries, and `ptr4`
  stays intact for the string renderer. The character kernel is non-reentrant.
- `dhgr_small_char`: same font, one character per fast call; set
  `dhgr_small_x` and `dhgr_small_y` for a banner updated progressively.
  Auxiliary accesses are brief and preserve the interrupt state.
  By default, the tables are linked with the library. The assembler option
  `DHGR_SMALL_FONT_EXTERNAL=1` relocates them to `$0800` (or to
  `DHGR_SMALL_FONT_BASE`): the application must then copy the **1,653 bytes**
  of data there before rendering. `dev/tools/build_dhgr_font.py --out font.bin`
  produces a 2 KB image ready to load; `--base` and `--capacity` choose
  its location and size. The base must match the one
  used to assemble the engine.
- `dhgr_small_string`: fast string at coordinates `dhgr_small_x/y`, also used
  by `dhgr_puts_small`. The assembler option `DHGR_SMALL_USE_PROGRESS=1`
  calls the application entry point `dhgr_small_progress` between characters
  to track the VBL; this callback must preserve `ptr4`. No callback is
  required by default. The single-character call stays independent of this tracking.

`dhgr_small_font` exposes the glyphs for enlarged titles: 64 ASCII
characters starting at 32, six bytes per glyph (`DHGR_SMALL_FONT_STRIDE`). The
constants `DHGR_SMALL_ADVANCE` and `DHGR_SMALL_HEIGHT` describe the cell.
The tables `dhgr_row_lo/hi` and `dhgr_color_byte` can be shared with a
sprite engine; the two line tables are contiguous and the column indices
include the bound 140. `dhgr_small_layout.inc` defines their layout
with assembly-time assertions, and `dhgr_layout.inc` centralises the
addressing and masking formulas.

The DHGR objects are split so that the archive links only the functions used.
Consumers that compile the sources directly can choose:

| Make family | Contents |
|---|---|
| `HGRC_DHGR_STATE_SRCS` | Video state, initialisation, auxiliary trampoline and pages |
| `HGRC_DHGR_PIXEL_SRCS` | Monochrome points and pixel reads |
| `HGRC_DHGR_CLEAR_SRCS` | Clearing only, without rectangles or pixel reads |
| `HGRC_DHGR_FILL_SRCS` | Clearing, colour points, and colour/monochrome rectangles |
| `HGRC_DHGR_CORE_SRCS` | The three previous families |
| `HGRC_DHGR_TRANSFER_SRCS` | Blocks and sprites, with shared addressing |
| `HGRC_DHGR_SMALL_TEXT_SRCS` | Small font and fast strings |
| `HGRC_DHGR_SPR_SRCS` | Flicker-free sprite compositor and save-under cursor (opt-in, not in `HGRC_ALL_SRCS`) |

`HGRC_DHGR_SRCS` keeps the historical set of primitives, transfers and
8×8 text. `dhgr_internal.h` centralises the private parameters and prototypes of the
banked primitives. When compiling manually, `dhgr_state.c` provides page
state; `dhgr_address_state.s`, `dhgr_pattern_state.s`, `dhgr_span_state.s`,
`dhgr_legacy_params.s` and `dhgr_sprite_mask_state.s` provide the other
groups. The four page functions have their own assembly files.
Use the family lists above to include their dependencies. The assembler kernels for masked writing, reading,
clearing and scanlines are separate objects. The pixel address and the
colour pattern are shared, while each read, point, rectangle
and clear API keeps its own object. The small-font parameters are
separate from the native wrapper: an assembler HUD does not pull in `dhgr_puts_small`.

Selecting families is not enough to eliminate every unneeded function
if their objects are passed directly to ld65. Building an ar65 archive and
placing it after the application objects lets ld65 extract only the
referenced members and their dependencies. ChromaBreak follows this rule with
`platform.lib`, including for the Apple II, ProDOS and mouse modules. Its test
checks the link map to exclude generic pixels, rectangles and transfers,
8×8 text and unused text wrappers. The library tests also check
81 minimal consumers of the archive.

### Memory contract and transitions

| State | Convention |
|---|---|
| Video pages | `$2000–$3FFF` and `$4000–$5FFF`, each in main and auxiliary |
| Code, C stack, buffers, sources | Outside `$2000–$5FFF`, in main RAM |
| Entry | Main `RAMRD/RAMWRT`, `ALTZP` off, main ROM |
| Primitive exit | Main `RAMRD/RAMWRT`, `80STORE` off, displayed page kept |
| Interrupts | I state kept; banked accesses protected, non-reentrant routines |
| Auxiliary read | Small executable trampoline of **9 zero-page bytes**, installed by init |

The mode keeps `80COL` on and `80STORE` off: `PAGE2` thus selects
the displayed page. `RAMWRT` allows auxiliary writes; the trampoline
reads with `RAMRD` without losing access to the main code. The primitives
cannot be called from an interrupt. Clearing masks IRQs
one 256-byte page at a time (about 1,750 cycles); prefer blocks/segments in
animation.

`hgr_init`, `hgr_init_clear` and `hgr_text_restore` put the IIe soft switches
back into native HGR/text state. `dhgr_text_restore` prepares the ROM text routines.
The C CRT also restores these soft switches on return and on Ctrl-RESET.
An HGR initialisation does not automatically change the HGR **drawing** page:
use `hgr_set_draw_page(1)` if you also want to reset that choice.

### Flicker-free sprites (compositor)

`dhgr_spr_*` (in [`dhgr.h`](dhgr.h)) composes sprites over a background
without erasing anything on screen: each update rebuilds the changed area
in a borrowed buffer, then writes **each changed screen byte once, with its
final value**. Nothing is drawn twice, nothing blinks, on one page (no
double buffering needed). The family is opt-in: add `HGRC_DHGR_SPR_SRCS` to
`HGRC_EXTRA_SRCS` (or to the program's own library sources), next to the
DHGR state and tables (`HGRC_DHGR_SRCS`). Programs that do not ask for it
keep the same archive and binary.

**Group alignment.** Seven colour pixels are 28 dots, exactly four bytes
(aux, main, aux, main) at bank offsets 2g and 2g+1, group g = x/7; a
pixel's four dots are its colour's nibble `DHGR_NIB(c)` = `((c>>1)|(c<<3))&15`
at every position. The compositor therefore works in whole groups: a chunky
**canvas** (one byte per colour pixel, the nibble) of a few groups by a few
rows is packed with a fixed shuffle, `b0 = n0|(n1&7)<<4`,
`b1 = n1>>3|n2<<1|(n3&3)<<5`, `b2 = n3>>2|n4<<2|(n5&1)<<6`,
`b3 = n5>>1|n6<<3`, computed with one 16-byte table `n<<4` and a carry
(~77 cycles a group). A piece holds at most 255 canvas bytes, so one index
register addresses it: rectangles are filled by an unrolled
`sta canvas+k,y` sequence (5 cycles a byte, strips of 8 columns) whose
operands are patched with the canvas address at the first update after
`dhgr_spr_init` (or after an overlay window reloaded the code). A RECTS
shape lying wholly inside the piece is painted without any clipping, one
inside horizontally with its rows clipped only; its rectangles must lie
inside its `w`×`h`.

Packing computes `b3` before `b2`, reusing the shift carry from `n5` and
holding `b3` briefly in `ptr2`. The private blitter destroys this pointer;
its sole caller tail-calls it and the overlay callbacks retain only `ptr1`.
Parallel low/high/offset patch arrays contain 48 bytes instead of 51 and
use one decrement per operand. This saves two code bytes and three table
bytes; cold patching takes 863 instead of 988 cycles. Screen-store order,
IRQ windows and raw `cv_begin` behavior are unchanged.

**Update.** `dhgr_spr_set` / `dhgr_spr_palette` / `dhgr_spr_invalidate` /
`dhgr_spr_overlay` only record. `dhgr_spr_update` collects the damage as
group/row rectangles (each changed slot's old and new boxes, the
invalidations, the overlay's old and new boxes) clipped to the **area**
(`dhgr_spr_area`, widened to whole groups: the compositor never writes
outside it), merges overlapping ones into their bounding box until none
overlap (each entry absorbs every entry it overlaps, scanning them again
after each absorption; an earlier entry absorbs it instead and takes its
place: O(n²) compares, where the first version restarted from the first
entry after each merge, O(n³): 11,000 cycles a frame in the action demo),
and cuts each into canvas pieces. For each piece: background, then
every slot crossing it back to front (slot 0 first), the overlay's bits, and
the write. The write masks IRQs only around each group's two auxiliary
stores (about 30 cycles); RAMWRT is main again before each `plp`.

| Call | Use |
|---|---|
| `dhgr_spr_init(canvas, bytes, groups)` | Borrow `bytes` of main RAM (outside $2000-$5FFF, at most 255 used) only inside `dhgr_spr_update`; pieces of at most `groups` (1..20) groups, a piece of n groups `min(bytes, 255) / (7*n)` rows. Forgets slots, damage, overlay; area = screen, background = black. 0 unless `min(bytes, 255) >= 7*groups` |
| `dhgr_spr_area(x0, y0, x1, y1)` | Inclusive colour-pixel box owned by the compositor, widened to groups. Off-screen/reversed boxes are empty. Set it before invalidating |
| `dhgr_spr_solid(c)` | One-colour background |
| `dhgr_spr_tiles(ox, oy, cell_h, map, map_w, set)` | Tile map: cell (col, row) at `ox+7*col`, `oy+cell_h*row` shows `*set[map[row*map_w+col]]` (any shape kind; NULL draws nothing). Swap a `set` entry (an open door) and invalidate its cells |
| `dhgr_spr_cells(ox, oy, cell_h, paint)` | C callback `paint(col, row)` covering its whole 7×`cell_h` cell with `dhgr_cv_rect` (screen coordinates, clipped to the piece) |
| `dhgr_spr_set(id, shape, x, y, flags)` | Slot `id < DHGR_SPR_MAX`; NULL shape or `DHGR_SPR_HIDDEN` hides, `DHGR_SPR_MIRROR` mirrors. Unchanged arguments do nothing |
| `dhgr_spr_palette(id, four)` | Colours 16..19 of the slot's RECTS shapes (body, lights...) |
| `dhgr_spr_invalidate(x, y, w, h)` | Redraw a box whose background changed |
| `dhgr_spr_overlay(bx, y, w, h, bits, under)` | Byte-domain OR layer above everything (a pointer): recomposed in the area, saved/restored outside it (`under`: 2 × the largest w×h used, w×h ≤ 127). With `DHGR_SPR_OVERLAY_INSIDE` only its part in the area is drawn |
| `dhgr_cursor(bx, y, w, h, bits, under)` | The same save-under cursor without the compositor, drawn at once |
| `dhgr_spr_present()` | `DHGR_SPR_DOUBLE`: at the next VBL edge, show the draw page and draw on the other one (below) |

Shapes (`dhgr_shape_t {kind, w, h, n, data}`, immutable while used):
`DHGR_SHAPE_RECTS` (n × {x, y, w, h, colour} inside the shape's w×h,
colours 16..19 from the slot palette: compact, mirrored by
`x' = w - x - rw`), `DHGR_SHAPE_CHUNKY`
(w×h colours, `DHGR_CLEAR` transparent, mirrorable) and `DHGR_SHAPE_TILE`
(w×h `DHGR_NIB` nibbles, opaque, copied straight, not mirrored).

**Once-per-byte rule.** Every byte of a piece is stored once; pieces of the
merged rectangles are disjoint; the save-under cursor runs one pass over
old ∪ new outside the area (each byte read once — the saved copy where the
old cursor was, else the screen — saved if the new cursor covers it, then
written once). `dev/tests/test_dhgr_spr.py` checks it with a2shot
`storewatch` on every update: the stored (bank, address) set equals the
model's damage, each stored once with its final value; aux stores run with
IRQs masked, main ones not.

The standalone cursor initializes its old and new save-under pointers
and its source pointer once. Each row advances just the active buffers.
The cursor jumps between disjoint row ranges and between disjoint spans
of a row, preserving screen order. Moving a 4×31 cursor from (0,20) to
(76,150) takes 40,134 cycles in `dhgr_cursor_gap_down`, down from 284,998.
The cursor oracle checks both devices and pages, guards, real VIA
interrupts and the exact order of the stores.

The compositor clips one axis at a time. While scanning for overlap it
keeps the active rectangle's right edge in A across disjoint candidates
to its right. A wider box restarts the search at the beginning, since it
can now touch earlier entries. `test_dhgr_merge.py` compares the exact
order of 1,107 lists on each CPU. The canvas patcher shares one address
calculation per offset between the fill and packing instructions, including
both uses of the middle nibble. A cached patch still takes 36 cycles.

**Canvas borrowing.** The canvas is touched only inside `dhgr_spr_update`
(and `dhgr_cv_rect` in a paint callback): 255 bytes are enough (2 groups ×
18 rows, 4 groups × 9 rows), so the start of an idle ProDOS I/O buffer
does. Smaller canvases work (more pieces, a little slower); the test also
runs a 70-byte one.

**Costs** (`dev/bench`, //e, call included; a 10×12 RECTS drone of
Robot Space Station moved one pixel in a room of 7×8 RECTS tiles):

| Case | Cycles | First version |
|---|---:|---:|
| `dhgr_spr_move` (tile map, 2 groups × 12 rows rewritten) | 15,784 | 20,241 |
| `dhgr_spr_move_wide` (same, 3 groups) | 20,553 | 26,184 |
| `dhgr_spr_move_cells` (C `paint` callback) | 18,334 | 22,843 |
| `dhgr_spr_move_solid` (one-colour background) | 10,761 | 14,341 |
| `dhgr_spr_move_chunky` (6×5 CHUNKY ship over TILE tiles) | 9,208 | 10,461 |
| `dhgr_spr_overlay_move` (4×6-byte pointer moved, room recomposed under it) | 11,581 | 20,412 |
| `dhgr_cursor_move` (4×6-byte save-under cursor, one byte and one row) | 6,141 | 9,019 |
| `dhgr_spr_double_move` (`DHGR_SPR_DOUBLE`, one pixel a frame: this move and the previous one rewritten) | 16,459 | — |
| `dhgr_spr_vbl_move` (`DHGR_SPR_VBL`, started at a VBL edge: composed, then written after the next edge) | 21,739 | — |

Robot Space Station erased and redrew the same drone in 35,000-45,000
cycles before it moved to the compositor (2026-10-31: a drone turn went
from 5.0 / 8.0 / 11.4 to 4.1 / 4.2 / 6.3 frames on the //e in missions
1 / 4 / 7). Time of `dhgr_spr_move`: about 4,500 cycles pack + write (24
groups), 6,500 painting (21 rectangles, 290 bytes stored), the rest tiles
walk and bookkeeping. `dhgr_spr_overlay_move` no longer runs the
save-under pass while the pointer stays inside the area.

The bitmap painter and overlay row hook now keep the low source address in
A across repeated additions, storing it once after the loop. Skipping 40
seven-byte source rows saves 234 cycles without extra code. The overlay
hook also loses three code bytes: a 4×31-byte overlay takes 28,080 instead
of 30,882 cycles, and a 4×6 overlay takes 6,465 instead of 6,564. The final
CHUNKY animation measures 9,407 instead of 9,450 cycles. RAM, zero page and
stack peaks are unchanged. The extended compositor model covers tall
CHUNKY/TILE sources crossing a page, mirroring and a 31-row overlay across
all seven build variants, both IIe and IIc, plus VIA interrupt and VBL checks.

The overlay now advances its source pointer between contiguous rows of a
piece, rebuilding it on the first piece row or at overlay-relative row zero.
Its four byte operations are unrolled and keep X untouched. This adds 17
code bytes and saves five BSS bytes, with unchanged zero page and stacks.
Against the preceding packing version, the 4×31 overlay takes **18,498
instead of 27,892 cycles**, the 4×6 overlay 5,566 instead of 6,307, and a
moving overlay 11,872 instead of 13,125. The sole blitter's existing row
order supplies this reuse; no persistent cache or public restriction is
added. `test_dhgr_overlay.py` checks 327,680 raw calls per CPU and public
piece boundaries, rejected rows, source wrap, IRQs and actual code-window
reloads. `--reference PATH_OR_REV` checks an old kernel; `--bench --out PATH`
measures eleven compositor cases separately.

Historical core sizes (6502, 2026-10-31): calls 252 B (`dhgr_spr_set`,
`dhgr_spr_invalidate`, `dhgr_spr_solid`), init + update 872 B, write 304 B
(with the 16-byte table and the 51-byte patch list), canvas painters 532 B:
1,960 B (2,120 B before the 2026-10-31 size pass, 2,473 B in the first
version; the 1.8 KB target is not reached). Members linked when called:
`dhgr_spr_palette` 53 B, `dhgr_spr_area` 64 B, bitmap shapes 392 B
(`dhgr_cv_bitmap.s`: its row loops no longer recompute the canvas row,
`dhgr_spr_move_chunky` −6 %), cells/tiles + `dhgr_cv_rect` 406 B (see the
cell background row setup below), overlay 420 B (`dhgr_spr_overlay.s`: the overlay's damage and OR hooks, called
through `JMP`s that `dhgr_spr_overlay` installs), save-under cursor 750 B
(`dhgr_spr_cursor.s`, also the overlay's part outside the area),
`dhgr_spr_present` 111 B (`dhgr_spr_present.s`). The size pass: one
clipping loop for both axes in piece coordinates and one rectangle loop for
the unclipped and clipped paths (its row offsets patched once per shape),
the area clip as a loop over the four fields, one initialisation loop,
palette and area in members of their own. BSS: 270 B with
`DHGR_SPR_MAX=8` (246 B with 7), plus 63 + 4 + 13 + 14 + 16 + 4 B in the
members. No new zero page: cc65's `ptr1`-`ptr4`/`tmp1`-`tmp4` and the
`aux_read` stub.

| Option (`HGRC_DEFINES` / `-D`) | Effect |
|---|---|
| `DHGR_SPR_MAX` | Slots 1..8 (default 8); BSS −24 B per slot removed. Same value for the program's C and the library |
| `DHGR_SPR_PACK_TABLES` | Accepted, no effect: the single 16-byte table is now the default (faster than the nine tables of the first version) |
| `DHGR_SPR_CODE_SEGMENT` | All code and tables in segment `DHGRSPRCODE` (place it in an overlay window; BSS stays resident). The code is self-modifying and re-patched on every call, so a reloaded overlay is fine |
| `DHGR_SPR_RECTS_ONLY` | No bitmap shapes: `dhgr_cv_bitmap.s` is not linked (−392 B) |
| `DHGR_SPR_OVERLAY_INSIDE` | The overlay is drawn only inside the area (no save-under part, `under` unused): `dhgr_spr_cursor.s` is not linked (−764 B). Robot Space Station draws the pointer's rows outside the room with its own save-under code |
| `DHGR_SPR_DOUBLE` | Two pages (below): +198 B code and +106 B BSS in the update (+86 B in `dhgr_spr_cursor.s` when the overlay leaves the area), `dhgr_spr_present` 111 B, apple2vbl linked. Not with `DHGR_SPR_VBL` |
| `DHGR_SPR_VBL` | One page, the write timed after a VBL edge (below): +260 B code in the update, apple2vbl linked |

**Two pages (`DHGR_SPR_DOUBLE`).** For games that can give up page 2
(Robot Space Station cannot: its overlays live there). Every update draws
on the draw page, which is hidden, then `dhgr_spr_present()` shows it at
the next VBL edge and draws on the other page: nothing is ever stored into
the shown page. The hidden page last received the frame before the shown
one, so an update writes what changed since **that page** was drawn: its
own damage (merged first) joins the damage the other page received
meanwhile (a list kept for the page that has not had it, 22 rectangles,
widened when full), and is kept in turn for the other page. Updates
without a present in between keep adding to that list. The slots' boxes
stay single: the old box of a moving sprite is in the previous frame's
damage. Start with the shown page and the draw page different
(`dhgr_draw_page(2)` after `dhgr_init`) and invalidate the area: both pages
converge after two updates. The overlay's part outside the area is saved
per page: page 1 in `under`, page 2 from `under + 254` (`under`: 254 + 2 ×
the largest w×h). `dhgr_cursor` stays a one-page call. `dhgr_spr_present`
waits for the edge with dev/lib/apple2c/apple2vbl (link `APPLE2C_VBL_SRCS`,
`APPLE2C_FRAME_SRCS` and the mouse): mode 1 (//e) polls `$C019` (the
picture, then the blank: a fresh edge, the flip ~20 cycles after it), mode
2 (a mouse's VBL interrupt: //c, //e with an AppleMouse) waits for the
handler to count a refresh (interrupts enabled), mode 0 calls
`a2_frame_wait` (bounded VBL poll or delay); each wait is bounded (~45,000
cycles) and flips anyway. The edge it waited for is counted in
`a2_vbl_count`. The [action demo](../../../demos/dhgr_action/README.md)'s
frame (five 6×6 enemies and a ship over a tile arena): 63,000-67,000
cycles of work on the //e, a frame every 4 refreshes (15 frames/s).

**VBL-timed write (`DHGR_SPR_VBL`).** For one-page games: when an update's
damage is a single piece that the write can finish ahead of the beam, the
piece is composed first, then the update waits for the next VBL edge and
writes it: each row is stored before the beam starts it (no tear). The
condition, k rows from row y: `LAT + k × (95 + 165 × groups) ≤ 4,550 + 65
× (y + k − 1)` (LAT 100 cycles on the //e, 1,200 on the //c; the 95/165
figures include page crossings): 15 rows of a 2-group sprite at row 20, 12
at row 0. Several pieces, too many rows, the overlay crossing the piece or
no clock: the plain order, no wait. The clock is apple2vbl (`a2_vbl_mode`
1: `$C019` polled by the update itself; 2: the mouse VBL interrupt's count;
0: the plain order). The wait costs up to a refresh: a game that updates
once a frame loses nothing, one that updates several times a frame should
not use it. `test_dhgr_spr.py` checks with `storewatch`'s cycle stamps that
every store of a waiting update comes before the beam reaches its row
(rows 19-191 on the //e, least lead 1,310 cycles). Robot Space Station's
PLAY window has 227 B free after the size pass (162 before): the 260 B of
the option do not fit there.

Contract: fastcall cc65 ABI, non-reentrant, never from an IRQ; main
RAM/ZP on entry and exit; draws on the draw page, display unchanged (but
`dhgr_spr_present`).
The screen outside the area may change only while the overlay is hidden;
change a cursor's w×h only while it is hidden. Background changes inside
the area need `dhgr_spr_invalidate`.

### gfx backends

Link **a single** backend, in addition to the `gfx` algorithms needed:

| Backend | Coordinates | `dhgr_set_color` |
|---|---|---|
| `HGRC_DHGR_COLOR_BACKEND` | 140×192 colour pixels | LORES colour 0..15 |
| `HGRC_DHGR_MONO_BACKEND` | 560×192 bits | 0 = off, other = on |

The backend is still chosen at link time. Monochrome mode produces
artifact colours on a colour monitor. Circles and rectangle outlines use the shared `gfx` algorithms. The
matching DHGR vector list selects a dedicated line kernel. Horizontal
and vertical segments use byte accesses with endpoint masking.

### Tools and verification

- [Asset converter](../../tools/assets/README.md): PNG/PPM, HGR/DHGR,
  sprites, masks, seven phases, preview and memory report.
- The host ×2 conversion declarations are in `hgr_host.h`.
- [Measurements and budgets](../../bench/README.md): CPU cycles, code, ROM, RAM and ZP.
- `make test-hgr`: 21 primitive checks, four `gfx` text scenes,
  24 sprite-engine scenes and 81 minimal archive clients.
- `python3 dev/tests/test_dhgr_spr.py` (in `make test-dhgr`): the
  compositor on //e and //c, seven canvas/option builds (one with
  `DHGR_SPR_OVERLAY_INSIDE`; `double`: `DHGR_SPR_DOUBLE`, both pages
  against a two-page model, the shown page equal to the whole frame
  composed afresh after each present, no store into it; `vbl`:
  `DHGR_SPR_VBL`), 61 or 62 scripted updates each against the model plus
  the storewatch write-once check, a VIA IRQ run, and the VBL timing run
  (each store of a waiting update before the beam reaches its row).
- `python3 dev/tests/test_dhgr_action.py` (`make test-dhgr-action`): the
  [action demo](../../../demos/dhgr_action/README.md) on //e and //c.
- `make test-dhgr`: 21 historical checks + 48 additional checks,
  two pages/banks, two backends, sprites, blocks, text, transitions and II+ rejection.
  The POM2 IIe core in `a2shot` is required (macOS arm64 or Linux x86_64).
- `make test` includes HGR, assets, HGR budgets and MICRO-SOKOBAN on Linux/macOS.

See the [animated demo](../../../demos/dhgr/README.md).

Author: VERHILLE Arnaud. Licence: [GPL-3.0](../../../LICENSE).

## Sprite engine and presentation

Initialization and shape definition use independent native archive members.
The state remains in `hgr_sprengine.c`; its compiled slot count and immutable
damage callback configure the native entries without separate assembler flags.
The compatibility pool remains optional. Host builds retain the original C
entries automatically; `HGR_SPR_C_ENTRY=1` selects them for a target reference.

Across 16 archive-linked clients, pool-only programs save **729 loaded bytes**,
compatibility programs **715**, and initialization-plus-definition programs
**522**. RAM and zero page stay unchanged. Every measured call accelerates:
valid definition **1,362 → 388 cycles**, single-page pool initialization
**9,054 → 7,724**, double-page **11,419 → 10,103**. C-stack peaks fall from
14 to 6 bytes for pool initialization, 15 to 6 for compatibility, and 7 to 1
for a valid definition; its hardware-stack peak falls from 8 to 4.

`test_hgr_spr_control.py` checks complete state, atomic rejections, headers,
stack boundaries, IRQ state and page-call order even when callbacks destroy
all cc65 scratch. `--matrix` covers MAX=1/2/8 and DAMAGE=0/1, native/C and both
CPUs (2,150,272 calls); `--full` exhausts 16-bit pointer and size fields.
`--bench --out PATH` measures the 16 clients and `--reference` selects the
retained C entries, which reproduce the original benchmark exactly.
`make test-hgr-spr-control-full` runs the matrix and full native/C checks.

Sprite movement/hiding/invalidation and shared visibility/change checks
now occupy separate archive members. A standalone control call avoids the
masked renderer and its tables: **1,538 fewer loaded bytes, 571 fewer RAM
bytes and 11 fewer zero-page bytes**, with the same measured call time.
Damage-enabled initialization/definition saves **1,472 loaded bytes, 289
RAM bytes and 11 zero-page bytes**; initialization costs 17 extra placement
cycles and definition is unchanged. Full rendering clients retain their
footprint and stacks. `test_hgr_spr_control.py --archive` verifies 54 member
extractions across MAX=1/2/8 and DAMAGE=0/1; adding `--bench --out PATH`
measures the 53 extraction/render clients. The full native/C state matrix
continues to pass without changing C-owned state or callback layout.

For native non-DAMAGE builds, shape, target positions, activity and history
now live in four ordered C members. Initialization/definition clients omit
**72 more RAM bytes** at MAX=8; standalone move/hide/invalidate omit **48**.
Their loaded size, timings, zero page and stacks stay exactly equal. Full
rendering retains the original member order and BSS layout. C fallback,
host and DAMAGE builds keep their original monolithic backing.
The control oracle compares every named field and can place independent
canaries around each array/scalar (`--matrix --guards`); `--negative-guard`
proves a one-past clear is caught even when all named state still matches.
The regular/guarded MAX/DAMAGE/native/C/CPU matrix checks 4,300,544 calls.

Masked save/restore setup skips the drawing-only data/mask pointer reads.
Row advancement reuses the clear carry from the bounded screen address
calculation; byte loops preserve it, and the drawing path still clears carry
between independent pointer additions. This changes no footprint or stack
usage. Generic save/restore takes **1,727/1,738 instead of 1,783/1,794 cycles**,
and four moving 16-row sprites take **37,115 instead of 37,531**.
The setup oracle covers 1,827,868 calls per CPU. `test_hgr_masked_rows.py`
checks full screen/buffer contents and 17,592 ordered stores, IRQ status and
bank state, with `--reference PATH_OR_REV` and `--bench --out PATH` options.
Unused cc65 scratch has no preservation or output-value guarantee.

The subsequent scratch pass shares `tmp4` between the under-only flag and
phase product, and sets the page in `tmp3` and row in `tmp1` after that
product is finished. `tmp2` remains preserved. Phase zero skips the unused
hint calculation while still clearing the one-call hint. This saves another
**5 code bytes, two BSS bytes and one zero-page byte**, with unchanged stacks.
Generic draw/save/restore takes **2,808/1,708/1,719 cycles**; four moving
16-row sprites take **36,965**. `make test-hgr-masked-full` runs cold setup
on both CPUs with both normal and folded table builders (7,311,472 calls),
then checks ordered writes for both builders.

The frame engine now keeps temporary visibility in cc65 scratch, reads movement
arguments directly from the C stack and advances several save-under slots in
one call. Together these passes save **17 loaded bytes and four RAM bytes**
per engine client, with no extra zero page. A valid move saves 29 measured
cycles; a rejected ID saves 44. The isolated movement clients use one fewer
hardware-stack byte. The four-sprite stress frame takes 37,577 instead of
37,855 cycles; the compact game takes 15,227 instead of 15,244. The shared
pointer helper makes a single advance six cycles longer before placement
effects, while multiple-slot advances avoid repeated calls and memory accesses.
Tests cover all IDs, full coordinate boundaries, undefined shapes, both stacks,
all capacities 1..255 and slot counts 1..8, including pointer wrap on both CPUs.

`hgr_spr_render()` restores then draws the sprites without waiting or displaying.
`hgr_spr_present()` shows the rendered page and selects the other drawing
page when double buffering; when single buffering, it does nothing.
`hgr_spr_update()` keeps the immediate render + present behaviour.
`hgr_get_draw_page()` returns the current drawing page (1 or 2).
The program must wait between render and present if it wants to synchronise the
flip; see [`apple2frame.h`](../apple2c/apple2frame.h) and the [HGR example](../../../demos/hgr/README.md).

With the default eight slots, the static pool reserves 1,536 bytes even when single buffering.
This reservation belongs only to the compatibility object
`hgr_spr_init`. `hgr_spr_init_pool(dbuf, pool, size, count, capacity)`
uses a pool supplied by the caller and does not link that object. It needs
`count * capacity * (dbuf ? 2 : 1)` bytes; count is 1..8 and capacity
1..255 bytes per sprite/page. The HGR example uses this API for three
sprites. An invalid configuration returns zero and keeps the old
engine; backgrounds must be clean before a valid reinitialisation.
`hgr_spr_define()` returns 1 if the definition is accepted, 0 otherwise.
Null pointers, zero dimensions, stride > 40, height > 192 and
`stride * height > capacity` are rejected (96 with the compatibility pool,
1..255 with the external pool). A redefinition still drawn on
a page is rejected, keeping the old definition; hide and restore
each page before redefining. The shape data must stay valid
during these restorations. Do not modify the background under a drawn sprite.

`make test-hgr` adds 24 engine scenes: overlaps, seven phases,
two pages, right/bottom edge, hiding, redefinition and invalid geometries.
The comparisons also cover palette bits and video holes.
The same 24 scenes are run with a 24-byte external pool,
memory guards and invalid configurations. The link map checks
that the compatibility pool is absent.

## HGR tables and lines

The line, column, mask and phase tables are separate objects,
built on demand in RAM. A clear alone pulls in no table;
an aligned blitter reserves neither the masks nor the phases. The initialiser
`hgr_build_tables` remains available to prepare all the tables.
Page selection prepares only the lines. `hgr_row(y)` follows the drawing
page and returns NULL off screen. The masked and XOR sprite kernels
also prepare the X tables when called directly.

`hgr_line` uses an assembler Bresenham for diagonals over 280 pixels,
with the same pixel choices as the old C API. Axis-aligned lines keep the
fast spans. Off-screen endpoints are rejected; no implicit segment
clipping is added. `gfx_line` selects this kernel on HGR. The built-in
DHGR vector lists use separate dot and colour line kernels.
`test_hgr_lines.py` compares 768 lines via `hgr_line` and `gfx_line` against the expected pixels on
both pages, including reversed directions, ties and X >= 256.

Only the minor-axis step needs a decision. All updates to the doubled
Bresenham error are even, so flooring it after division by two preserves
the sign and strict ties. Steep lines fit a biased byte accumulator.
The horizontal direction and delta share cc65 scratch with later work,
saving three BSS bytes. The kernel makes no nested calls. On a
rightward line the column comparison clears carry before the final
column. In that column the mask comparison clears carry until the last
pixel. The error update can use that carry directly. The forward and
reverse diagonals take 19,738 and 19,959 cycles.

The public `hgr_line.s` entry validates both endpoints and prepares the
existing kernel parameters directly. Axis calls reuse the caller's stack
slots and tail-call the horizontal/vertical routines. Reversed horizontal
and long vertical lines take 983 and 9,203 cycles through this entry.

`hgr_hline.s` and `hgr_vline.s` are separate archive members. A client using
only one axis no longer loads the other. Compared with `hgr_geom.c`, isolated
horizontal/vertical clients save **235 / 269 loaded bytes**. Reversed spans
use **4 / 3 C-stack bytes**, down from 7 / 5; RAM, zero page and rendered
hardware-stack peaks are unchanged. The reversed full-width horizontal
falls **1,175 → 918 cycles**, and a clipped one **1,181 → 912**. The full-height
vertical falls **11,401 → 11,302**, reversed **11,485 → 11,311**. Sorting uses
the complete coordinate widths before clipping, so a reversed endpoint at
65535 still clips correctly. Rejected spans do not construct tables.
The axis entry test checks 524,544 parameter cases on both CPUs; 126 cold
rendering cases check both pages, palettes, screen holes and table contents
with normal/folded builders on II+/IIe.

## HGR byte and pixel rectangles

For byte rectangles, `hgr_byte_rect_asm.s` keeps the scanline in X.
Two width bits select the entry into a loop of four backwards stores.
Filling 40 columns on 16 rows takes 6,504 cycles. A 39-column
fill takes 6,408. `test_hgr_byte_rects.py` checks all 820
valid column and width combinations, clipped calls and all fill values.

Pixel rectangles and spans use `hgr_pixrect_asm.s`.
They share the same mask setup for fills and erases. The kernel combines
the masks for a single-byte interval, preserves the palette bit, and
processes interior bytes in groups of four. The entry point into the
group depends on the remainder. X advances to the exclusive end scanline.
The 140×16 rectangle takes 4,421 cycles and a full span 804.
`test_hgr_rects.py`, `test_gfx_outlines.py` and `test_hgr_lines.py` check
the pixels, clipping, holes and both pages.

## DHGR clearing with IRQ servicing

`dhgr_clear_rows(y, rows, color)` fills the visible lines of the drawing
page, clips at 192 and preserves the memory holes. Each line restores
main writes and the caller's IRQ mask before writing the main half.
The measured kernel takes at most 674 cycles per line under a tested
bound of 1,300. Five stores cover eight-byte blocks starting at offsets
0, 8, 16, 24 and 32. For each bank, Y advances eight times and A toggles
between the even and odd patterns using their XOR in `ptr1+1`. Every
row starts at or below offset $D0 and fits on one page. Only the high
bytes of the five operands need patching, always with main writes on.
The public entry clips the two stacked bytes before preparing the pattern
and releases them before calling the row kernel. The subtraction uses
the clear carry from the row bound. Including C arguments, one visible
line takes 913 cycles, 16 lines 11,323 and all
192 lines 133,621. Empty and rejected calls leave the
pattern untouched. The C and hardware stack peaks are 2 and 9 bytes.
`test_dhgr_clear_rows_entry.py` checks 67,072 calls on both CPU models:
all y/count pairs, all colors, exact forwarded arguments, scratch clobbers,
caller guards and 1,024 stack placements. The fixture also passes on the
original C entry.
A test with a Mockingboard VIA timer also checks that periodic IRQs
are actually serviced during both page clears, with checks on
banks, memory guards and pixels. Servicing remains non-reentrant. Use small
slices so that input is also handled between calls.

`dhgr_clear(color)` fills both banks of the drawing page, holes included,
in **102,155 cycles**, down from 109,825. Each 256-byte page uses
separate descending passes over even and odd bytes through eight
absolute stores. The last decrement also tests for the end of the pass.
The kernel patches the operands once per page and uses them in both
banks, auxiliary first. IRQs are masked only for the auxiliary half.
`test_dhgr.py` and `test_dhgr_clear_rows.py`
check the sixteen colours on both pages and banks, holes and display
switches included.

### DHGR span timing

The DHGR span kernel prepares both banks once per call. Each edge stores
an interleaved byte index. Bit zero selects the bank and the remaining
bits give the column. Partial writes keep their right-to-left order.
Each bank then emits whole byte pairs and an optional final byte. The
four pattern bytes occupy `tmp1..tmp4`. Auxiliary setup can reuse `tmp1`
immediately, while `tmp2` holds the last byte until main setup. The
auxiliary read trampoline preserves these temporaries. The kernel also
uses all four cc65 scratch pointers and masks IRQs for one row at a time.
The bank lengths are kept in `ptr4`. Shifting a length puts its low bit
in carry for the final unpaired byte. When there are no whole bytes,
`BIT` on the first edge mask sets V. Otherwise the bank counts are
0..40, so the final subtraction clears V. Without any whole auxiliary
bytes, the kernel checks V. An empty interior finishes immediately.
Otherwise the contiguous interior is a single main byte, so the kernel
writes that byte directly. The 560-dot span takes 1,797 cycles and a
full bit rectangle takes 225,044.
`test_dhgr_spans.py` checks colors, both banks, tall rectangles, clipping,
holes, display state and IRQ masks.
`test_dhgr_span_native.py` checks exact ordered stores, both CPUs, real VIA
IRQs, banks, patterns, stack and code guards. `--negative` validates its
six fault detectors, including the empty-interior branch. With
`--reference`, each kernel uses the coordinate macros from its own
revision. Both CPUs produce the same sequence of
382,336 video stores across 2,520 calls in each run.

| Per CPU | `9cc9e50` | `8c8603c` | `42e4baf` | Current |
| --- | ---: | ---: | ---: | ---: |
| Cycles without IRQs | 14,922,553 | 14,422,643 | 14,374,973 | 14,234,384 |
| Cycles including periodic VIA IRQs | 19,060,728 | 18,379,183 | 18,398,118 | 18,408,184 |
| IRQs serviced | 59,108 | 56,513 | 57,464 | 59,616 |

The probe times the kernel separately from the public cc65 entries.
Against `42e4baf`, 1,572 of the 2,520 calls without IRQs run faster,
946 have the same cost and two take up to 17 extra cycles. With periodic
interrupts 1,465 calls run faster, 648 have the same cost and 407 take
more cycles. Updating the row counter after PLP shortens the masked
section. The IRQ run services 2,152 more interrupts and takes 0.055%
longer overall. Without IRQs the total drops by 0.98%.

The host reference `hgr_inflate_x2` (`hgr_x2.c`) and the target version
(`hgr_x2_target.s` + `hgr_inflate_x2_asm.s`) compute the enlarged strides
without 8-bit truncation; `hgr_x2_target_ref.c` remains the cc65 C reference.
The target transforms each byte with a 16-byte table, with no per-pixel
loop and no division. Reserve `4*wbytes*h` bytes of output, not
overlapping the source; the target rejects sizes above
65535 bytes. `hgr_host.h` remains a compatible include of `hgr_x2.h`.
`hgr_blit_x2` checks the
source size before doubling the dimensions, so as to respect its fixed
buffer even for inputs above 127. `test_hgr_host.py` checks the
colours and memory guards with ASan/UBSan, as well as all 65 536 dimension
pairs of the wrapper. `test_hgr_x2.py` runs the cc65 code and checks
the six colours, widths 127/128/129, 510-byte strides, memory guards, invalid
sizes and clipped drawings on page 2. Both tests are part
of `make test-hgr`.


## Choosing the gfx implementation

`HGRC_VECTOR_SRCS` and the default archive use `gfx_line_hgr.s`, which
routes diagonals to the assembler `hgr_line`. The axis-aligned lines of `gfx_line`
keep their historical span clipping; `hgr_line` rejects any
off-screen endpoint, axis-aligned lines included. Valid diagonal pixels are identical.
For DHGR, match `HGRC_DHGR_MONO_VECTOR_SRCS` or
`HGRC_DHGR_COLOR_VECTOR_SRCS` to the corresponding backend.
`HGRC_GENERIC_VECTOR_SRCS` (`gfx_line.s` and `gfx_rect.s`) remains
available for callbacks and custom geometry. Link only one vector list.
See the [gfx notes](../gfx/README.md) for the selection and tests.

The [minimal examples](../../examples/minimal/README.md) provide the three
integrations: HGR single/double buffering and DHGR ProDOS, with a memory report
computed from the link maps. The shared contracts and units are
in [ABI.md](../ABI.md). The [hardware validation](../HARDWARE.md) protocol
separates emulated results from the physical trials still to be carried out.


## HUD with per-page history

`hgr_hud_field_t` is a state supplied by the caller, 37 bytes on cc65.
`hgr_hud_init(&field,x,y,width)` accepts a box entirely on screen,
width 1..14 cells of 16×16, pitch 18; an invalid input keeps the old
field. `hgr_hud_putu(&field,value)` returns the number of redrawn cells,
0 for an unchanged value, `HGR_HUD_INVALID` (255) if the value does not fit
or the pointer is null. Unlike the historical field, it rejects
numeric overflow without modifying the image or the history.

Both HUD initializers use font-specific native entries and a shared
bounds/store routine. They reject large origins before adding the cell
extent, then check the whole box and write only x/y/width/valid; history
bytes stay intact.
Isolated initialization clients save **287 / 160 loaded bytes** for the
16×16/8×8 formats. A valid origin takes **301 / 290 cycles** instead of
870 / 563; C-stack peaks fall **10 / 8 → 5**, hardware peaks **8 / 7 → 5**,
with unchanged RAM and zero page. HUD update clients save **239 / 134 bytes**.
Code placement changes some composed render timings by up to +0.54%; the
existing cycle references remain in force. `test_hgr_hud_init.py` compares
268,288 calls on both CPUs: all x/y/width domains, exact box edges, NULL,
untouched histories/guards, a state pointer crossing a page and 2,048 stack
placements. The same fixture passes against the original C entries.

The digits are white on a black box whose contents the field owns.
Switching to a shorter value clears the cells that have become empty.
Pages 1 and 2 have their own history. After a clear or an external write
into the box, call `hgr_hud_invalidate(&field,page)`; page 0 invalidates
both. Do not overlay this field on a region of saved sprites without
also managing their background. The state must stay valid while it is in use.

The animated example uses this format; the two minimal HGR examples use
its compact 8×8 variant described below.
`test_hgr_hud.py` compares 168 updates over the seven phases, coloured backgrounds,
both pages, values that get shorter and geometry/overflow rejections.
It also sweeps every valid one-cell horizontal origin (265/273 positions
for 16×16/8×8) and all field widths, including cached +1/+2 and overflow.
On cached +1/+2 updates the controller propagates the carry backwards
through a five-character scratch buffer. It checks overflow before any
write and walks only the changed suffix in display order. The first
changed cell can lie past x=255 even when the field origin is below it.
The tests include right-aligned page-2 fields of every width, carries
through spaces and updates immediately after rejected overflow.
The old fields remain available for drawing without history.


## Sizing the sprite metadata

`HGR_SPR_MAX` is a compile-time limit of 1..8 (8 by default). Passing the
same `-D HGR_SPR_MAX=N` to the program and to its archive sizes the private
arrays and the historical pool. The build signature invalidates the archive if this
flag changes. The engine still accepts a runtime count less than or equal
to this limit. Both page histories remain available.

A two-slot engine reserves 42 bytes of array state against 132 with eight slots:
**90 bytes saved**, independently of the external pool. The 24
regression scenes are also run with this configuration. The three-ball
example compiles program and archive with a three-slot limit, i.e.
75 bytes of metadata saved. The other programs keep the default.

## Incremental rendering and robust presentation

The engine keeps unchanged sprites at the start of the layer list.
From the first modified sprite (position or visibility) on, it restores the
following layers in reverse order, then redraws them in the original order.
This conservative strategy preserves backgrounds when sprites overlap,
without extra collision tables. A completely unchanged page
restores and redraws no sprite. Borrowed shapes remain immutable.
An invisible off-screen move does not force a redraw.

`hgr_spr_present` explicitly selects the engine's page before showing it,
even if the application changed its own page after `render`. It then selects
the other page for the next render. No video state is added when single buffering.
`hgr_spr_invalidate(1/2)` forces the next render of that page; 0 targets both,
other values are ignored. Invalidation does not allow modifying a background
under drawn sprites: hide them and restore the pages before that change.
Histories remain separate per page. The assembly controller computes
stride×height at definition time. After the damage callback it keeps the
slot in `tmp2`, which the masked kernels preserve. The combined draw reuses
the save-under pointer. Restore skips phase setup and drawing pointers.
Widths of two and four bytes use unrolled loops.

`test_sprengine_dirty.py` compares the pixels of both pages and the cost of
still frames, upper/lower layer changes, hiding
and clipping. On POM2 IIe, it also checks the page actually displayed
after the application changes the drawing page.

## Opaque HUD kernel

The compact path `hgr_hud8_init/putu/invalidate` uses a 19-byte
`hgr_hud8_field_t` structure, width 1..5, 8×8 cells, pitch 8.
The whole box must fit on screen: y≤184, x+8×width≤280.
The same cache, return-value, opaque background and overflow rules apply.
X walks the physical rows and Y indexes both the preshifted glyph and
the biased screen pointer. All seven space entries point to one blank
cell. The digit bank holds 1,136 glyph bytes and 154 pointer bytes.
`test_hgr_hud8_native.py` checks 22,281 cells per CPU/IRQ mode, exact
ordered reads and writes, font/framebuffer aliases, page borrows, full
guards and eight fault controls. The extra page-cross read on borrowed
pointers stays in ordinary RAM.

The compact controller keeps its field pointer in `ptr3` through the page
getter, conversion and drawing. The 16×16 controller restores it after
each cell. After `popax`, `tmp1` briefly holds the low byte until the NULL
check. NULL leaves `ptr3` unchanged. The existing scratch and IRQ contract
applies. A cached digit change takes 1,322 cycles in the compact
format and 2,655 in the large format. Cache hits take
264 and 285 respectively. Prepare both pages
before animating.

`test_hgr_hud_controller_native.py --negative` checks 356,544 calls per
source across both formats, two table options, two placements, both CPUs
and four field locations, with real IRQs that save, borrow and restore
scratch. It verifies ordered pixel/cache stores, helper pointer lifetimes,
invalid widths, fields, ABI, stacks and guards; five mutations are rejected.
Targeted IRQ tests also interrupt the live range of `tmp1`.
P is compared completely without IRQs; under IRQs only the SDK's synthetic
B bit is excluded, since differing IRQ counts can change it on a NULL call.
All hardware flags remain checked.

The minimal example uses this format. With IIe double buffering, it spreads drawing
and HUD over two VBL intervals; each step fits in one refresh.
Its POM2 test follows 1 000 presentations per standard, including counter
overflow: two refreshes per frame, i.e. nominally 30/25 FPS.
For a load that may exceed one interval, use the `a2_cadence_*`
scheduler and an IRQ source already owned by the application. See the
contracts in [apple2frame.h](../apple2c/apple2frame.h).

The engine compiled with `-DHGR_SPR_DAMAGE=1` propagates changes through
intersections of old/new boxes, in saved bytes rather than
visible pixels. It can keep isolated still layers,
but adds 32 bytes of BSS to the eight-slot default plus assembler
comparison work. The option stays off by default. Choose it based
on representative scenes. A pending mask tracks changed slots. Each
slot is removed from this mask once and may add previously clean slots
whose saved byte ranges overlap it. This handles transitive chains in
either order. The eight-sprite reverse chain takes
7,816 cycles. The worker uses existing cc65 scratch
and remains non-reentrant. The graph oracle checks 512 states per CPU
including both histories, every invalidation mask, clipping and hidden
or undefined shapes. Integration tests check rendered pages and pool guards.

The digits of the differential field use a dedicated assembler kernel:
it replaces the background and writes the white glyph in the same pass over the lines.
It also clears the two spacing pixels of the inner cells, keeps
the neighbouring pixels and resets the palette of the bytes it touches.
The 16×16 format uses the doubled-row tables. Its second byte column
lies wholly inside the 16/18-pixel cell and can be written directly to
both scanlines. The other columns retain their edge masks. Blank rows
skip glyph expansion and still erase the box.

By default the 16×16 HUD builds an 88-byte bank from the font master
for space and 0–9. Standalone cached digit clients save 703 loaded bytes
against `6c9f11c`. When text already links the complete font, add
`HGRC_AFLAGS += -D HGRC_HUD16_SHARED_FONT=1` as in `demos/hgr` to share
it and save another 94 bytes in a mixed client. Rebuild the archive after
changing this setting. Both layouts use the same pixel tests.
The compact 8×8 HUD retains its preshifted bank and immutable row offsets.
It folds the ASCII bias into the phase table and uses carry to reserve
index zero for the blank cell.

Glyph arguments (`hgr_glyph_params`, five zero-page bytes), string traversal
(`hgr_text_params`, five bytes), and font lookup (`hgr_text_addr`, two bytes)
are separate archive members. Neither numeric HUD needs the string traversal
or font lookup parameters.

The HUD kernels now keep more working state in existing cc65 scratch.
The 8×8 masks and page base use `tmp2..tmp4`, saving another six code bytes
and three BSS bytes. The 16×16 glyph fragments use the same temporaries,
while edge masks and the row counter use `ptr3/ptr4`, saving another 28 code
bytes and seven BSS bytes. The 16×16 controller restores its field pointer after
each cell. Glyph lookup completes before the fragments are initialized.
These kernels remain non-reentrant and document their scratch clobbers.
Neither change adds zero page or stack use.

The tests check 168 updates with decimal carry and wrap and 70 digits placed
against the right and bottom edges, in all seven phases. The same oracle
runs on a2run and POM2 IIe. The examples prepare both HUD
histories before their loop, to move this cost to load time.

The four masked sprite operations are independent archive members with
one shared setup. The first row address is ready after setup. Subsequent
rows share the pointer advance and address calculation. Generic loops
walk backwards and the two- and four-byte paths preserve store order.
Save and restore skip phase arithmetic and preserve the one-call block
hint. Draw and combined save-and-draw consume it. For nonzero phases
without a hint the block calculation loops over the smaller of the full
height and stride, then computes one offset for both data and mask.
A height-255 phase-6 example clipped to one row takes 510 cycles, down
from 3,931 in `6c9f11c`.

| 7-byte × 8-row operation | Cycles | Loaded bytes saved vs `6c9f11c` |
| --- | ---: | ---: |
| Draw | 2,556 | 207 |
| Save | 1,551 | 211 |
| Restore | 1,613 | 157 |
| Save and draw | 2,962 | 115 |

The full setup oracle checks 1,827,868 calls, including every nonzero
stride and height, all seven phases and all 256 hint values. The native
row tests cover both pages, ordered writes and save-under guards on NMOS
and 65C02.

## Optional explicit addressing

`hgr_row_on_page(page,y)` returns an address for page 1/2 and line
0..191, or NULL if an input is invalid. It changes neither the drawing page,
nor the displayed page, nor the historical tables. The immutable offsets take
384 bytes of RODATA in two independent archive members. No mutable line array
is linked by this access alone. It is not an automatic substitute
for the existing kernels that read `hgr_rowhi`.

In assembler, `hgr_fixed_rowlo/hi` expose the offsets (HI without video base).
OR HI with $20/$40 to form the addresses. The data alone
imports no C runtime. `hgr_rowptr_on_page` also offers an
entry point with A=page and Y=line. It returns a pointer in A/X or NULL
for an invalid input. The native entry uses registers only. It shares an
archive member with the C wrapper, which uses `tmp1` and the cc65 stack
pointer.
The native walk and the C wrapper are measured separately: the cost of repeated
C calls does not make a scanline optimisation.

## Real consumer dependencies

The cc65/ca65 `.d` files track transitive includes, including those
of `HGRC_EXTRA_SRCS`. For two-step C compilation, the dependency is
reassigned from the generated assembler to the final object. The tests modify a
nested header and an assembler include located outside the library,
then check the rebuild, the binary change and the following no-op.

## Background rebuilt from a tilemap

`hgr_tilemap_init` validates a borrowed context: a 40×24 map of 960 IDs,
1..256 tiles of 7×8 pixels, eight HGR bytes per tile with their palette.
`hgr_tile_restore(&bg,page,col,row,width,height)` rebuilds a region
in tile coordinates, clipped at right/bottom, without changing the drawing
page or the display. Validation of all IDs precedes any write;
a rejection leaves the image intact. Map and bank must stay valid outside
video memory; an invalid initialisation keeps the old context.

The native restorer reads the six stacked bytes in place and releases them
once on return. It computes the map origin as `(row*5)*8 + col` and validates
the whole clipped region before painting. For counts below 256 it
compares the maximum valid ID directly against each map byte. A count
of 256 accepts every ID. A 12-byte table supplies the doubled low offsets for the
first scanline of each tile-row pair. ROR combines the row parity with
this offset and clears carry. High offsets are computed from the row
and the selected page. This avoids pulling in both 192-byte scanline
tables when no other operation needs them.
Three shifts produce both halves of `ID*8`. The top two ID bits rotate
into the low end of the result, with the third in carry. The kernel uses
these three bits to adjust the source page, and masks them out of the
offset in Y. Restoring a 40×24 map takes 143,356 cycles, down from 149,178.
Y starts at most at 248, so all eight reads fit without wrapping the index.
The underlying tile data can still cross a page. X indexes both the map
and the destination column. The base address comes from the current
context on every call, including after a code reload.

The map operand and tile base are refreshed on each draw. Each tile
row repatches all sixteen screen operand bytes. Code must
be writable main RAM, as required by the native ABI. There is no patch cache.
`test_hgr_tile_rows.py` checks 1,828 calls, 405,904 ordered stores and 610
code reloads, with all pointer alignments, pages, clips, invalid IDs and
main/auxiliary guards. `make test-hgr-tile-full` repeats it under real VIA
IRQs and rejects an intentionally duplicated store. The observer accounts
for pre-step IRQ samples by complementing every legal destination before
each call; executed idempotent/duplicate writes remain detectable.

The initializer accepts a count when the high byte of `count-1` is zero.
It checks four consecutive IDs per iteration for the first three 256-byte
blocks, then two at a time for the 192-byte tail. A count of 256 skips the scan because
every byte is valid. The original pointers stay in the argument slots until
validation succeeds, then the six-byte context is committed. A complete
one-tile scan takes **10,458 cycles** and the 256-ID shortcut takes **310**.
`test_tilemap_init.py` checks 69,120 calls on II+/IIe: all counts, an invalid
ID at every map position, the 64 following bytes excluded from validation,
all ID bytes and count boundaries, all map alignments, NULL combinations,
context/map guards and 1,024 stack placements. The fixture also passes on
the original C implementation.

The application restores all its old/new dirty regions before
drawing the affected layers, and keeps a separate history per page.
This optional backend is used with the masked blitter `hgr_ms_run` (explicit
internal contract in `hgr_internal.h`) to avoid the save-under pool.
The historical engine keeps its saved-background restoration.
The full-page restore takes **149,178 cycles**, a 4×3
region 2,644 and a single tile 677.
The eight-tile scene with two masked draws takes 5,106.
A full page still exceeds one refresh. Budget dirty regions individually.
`test_tilemap.py` checks both pages, clipped/full regions, palette and memory
holes, the 256-count path and atomic rejection on 6502 and 65C02.
The `HGRC_TILEMAP_SRCS` family is extracted only when it is called.

The `HGRC_HEADERS` dependencies also include the `apple2c` headers,
included transitively by `hgr.h`, so that C consumers are recompiled when
the platform contract changes.

### Small drawing setup costs

Measured with cc65 2.18 `-Oirs` after table initialization, using emulator
checkpoints around a single call (including argument setup and checkpoint
return overhead):

| Call | Before | After | Linked fixture size reduction |
| --- | ---: | ---: | ---: |
| `dhgr_fill_bits(3,4,16,1,0)` | 1,680 cycles | 1,428 cycles (1,511 since the pair kernel) | 29 B |
| `dhgr_fill_bits(3,4,16,1,255)` | 1,684 cycles | 1,429 cycles (1,512 since the pair kernel) | 29 B |
| `hgr_blit7(14,10,2,3,bits,HGR_SET)` | 796 cycles | 787 cycles | 6 B |
| `hgr_cell(34,23,1)` | 936 cycles | 903 cycles | 15 B |

The span kernel of 2026-11-03 (pairs prepared once per call, above) costs
these 16-dot spans 83 more cycles of setup; wide fills and long spans gain
15–18 %, and a one-byte interior costs the same per line as before.
Monochrome fill sets its four identical pattern bytes directly. The byte
blit relies on the already-checked pixel coordinate to bound its column.
The cell kernel shifts in the accumulator and shares the high byte of
`x` and `x+5`, since `x` is a multiple of eight. `test_hgr.py` checks the
full 35×24 cell grid on both pages, invalid byte coordinates and screen holes;
`test_dhgr.py` and `test_dhgr_extended.py` cover the monochrome drawing paths.

Tile backgrounds accept the full byte range of map IDs (0..255). Pointer
lookup preserves the ninth bit of `2*id`, including pointers spanning a CPU
page; high IDs no longer alias IDs 0..127. The lookup uses existing `ptr1`
scratch and removes the per-piece patching of two pointer-table loads:
`dhgr_spr_cells.s` CODE shrinks from 395 to 388 bytes, with unchanged BSS
and no new zero-page allocation. `test_dhgr_spr.py` exercises a 256-entry
set with deliberately different shapes across the two halves.

### Cell background row setup

The first cell top is recovered from the division remainder instead of
repeatedly adding the cell height. Callback backgrounds skip tile-map
pointer setup and advancement altogether; tile-map advancement uses Y
rather than a stack save to preserve A. CODE is now 406 bytes (18 more
than the 388-byte full-ID version above), with unchanged BSS and ZP.

With `test_dhgr_spr.py --quick --cycles`, the base IIe/IIc fixture measured:

| Update | Before | After |
| --- | ---: | ---: |
| Full callback background, rows 8..183 | 2,188,186 | 2,137,067 |
| Drone over callback cells | 47,993 | 47,095 |
| Eight sprites over callback cells | 535,812 | 522,546 |
| Eight sprites moved | 491,543 | 479,605 |
| Full tile background | 1,616,850 | 1,614,324 |
| Drone over tiles | 31,345 | 31,386 |

These are whole-update cycles, including code-placement effects: the full
solid-background case changes from 975,240 to 976,825 despite not using
this module's background path. This is a speed/size tradeoff for callback
backgrounds, not a universal speedup. Tests also cover cell heights 5, 7,
13, 31, 191 and 255 with partial rows and late invalidation.

### Text pen advancement

Both sizes stop at the first NUL or the visible cell count and substitute
a space for bytes outside the 96-glyph range. The 8×8 kernel counts
physical scanlines in X and keeps the source offset in Y until a nonblank
row needs a destination address. The doubled pen reuses the phase carry
when adding the column offset. The phase-three text fixtures take
7,770 cycles for native text and 13,169 for
doubled text. `test_hgr.py` checks advancement and clipping on both pages.
`test_hgr_glyphs.py` checks all 96 glyphs at all phases on both pages.
`test_hgr_glyph8_native.py` checks 12,166
calls per CPU/IRQ mode, ordered reads/stores, raw row wrap, framebuffer-font
aliases, complete main/aux guards and seven fault controls (`--negative`).

Native x2 inflation keeps the five-byte caller frame intact. If either
dimension is at most 64, any nonzero byte value for the other dimension
fits the 16,383-byte input limit. The kernel selects two alternating
colour masks and the palette bit once per call. A 16-entry table doubles
each nibble. The two lookups overlap at source bit 3, which contributes
one pixel to each output byte. The palette bit is applied only to nonzero
results. Y alternates between the input column and twice that column.
Carry retains the ninth bit of the doubled offset. Each output window
advances by one page at input column 128, including at the end of a
128-byte source row.
`test_hgr_x2_bytes.py` compares every byte/color pair and all
pointer alignments with a pixel oracle; `--reference` selects the C version.
`test_hgr_x2_entry.py` verifies every dimension pair, both full pointer domains,
the exact extent boundary, hostile scratch and 1,536 stack placements.

`hgr_blit_x2.s` validates the 64-byte source limit with a bounded product,
then forwards the first five argument bytes directly to the converter.
The blit block keeps the mode and doubled dimensions across that call.
The wrapper prepends the buffer and dimensions to the three remaining
coordinate bytes. This keeps the C-stack peak at eight bytes for valid
and rejected draws. The C reference remains available. `test_hgr_blit_x2_entry.py` checks all
size pairs, full x/source words, colors/modes and 2,048 stack placements,
including a backend that destroys every scratch register.
