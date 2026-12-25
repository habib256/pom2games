# lib/gfx — shared geometry (cc65)

*[← dev](../../README.md)*

The vector layer from [POM1](https://github.com/habib256/pom1)
(`dev/lib/gfx`, GPL-3.0): lines, rectangles, circles, ellipses and numbers, on
an HGR or DHGR backend. The native HGR backend (`gfx_backend_hgr*.s`, with portable C references) calls
[`../hgrc`](../hgrc/). Dimensions and colours depend on the chosen backend.

Compile with `-I dev/lib/hgrc -I dev/lib/apple2c -I dev/lib/gfx`, preferably
into an `ar65` archive so that only the functions actually called get linked
(see [`../hgrc/hgrc_build.mk`](../hgrc/hgrc_build.mk)).

Portable C references are named `*_ref.c` and never share a stem with an
asm file: `cl65 -c x.c` writes its intermediate `x.s` next to the source and
deletes it afterwards, which would destroy a hand-written `x.s`
(`dev/tests/test_build_config.py` checks the whole tree).

## Apple II DHGR

Two native archive families: `HGRC_DHGR_COLOR_BACKEND` (140×192, LORES
colour 0..15) or `HGRC_DHGR_MONO_BACKEND` (560×192, bit 0/1). The matching
`gfx_backend_dhgr_color_ref.c` / `gfx_backend_dhgr_mono_ref.c` files remain portable
references. Link the DHGR library with one matching pair of source lists.

| Mode | Backend | Vectors |
| --- | --- | --- |
| 560 dots | `HGRC_DHGR_MONO_BACKEND` | `HGRC_DHGR_MONO_VECTOR_SRCS` |
| 140 colour cells | `HGRC_DHGR_COLOR_BACKEND` | `HGRC_DHGR_COLOR_VECTOR_SRCS` |

Set the current colour with `dhgr_set_color`. The chosen backend defines
the coordinates. Native blocks and sprites keep their own API in `dhgr.h`.
Rectangles are inclusive, sorted and clipped before their dimensions are computed.

Author: VERHILLE Arnaud. Licence: [GPL-3.0](../../../LICENSE).

## Archive and text

`HGRC_ALL_SRCS` includes the decimal and hexadecimal conversions, independent
native cursor/string members and the HGR text backend: `gfx_utoa`, `gfx_itoa`, `gfx_hexstr`, `gfx_gotoxy`,
`gfx_text`, `gfx_putu`, `gfx_puti` and `gfx_putx` link without any manual addition.
Text uses a 35×24 HGR grid of white 8×8 glyphs on the current drawing
page. Calls wrap at the right edge; the last line does not scroll.
`gfx_cell_color` has no effect with this backend.
There is no cell-based DHGR text backend; use `dhgr_puts`.

The three numeric text entries live in separate archive members (`gfx_putu.s`,
`gfx_puti.s`, `gfx_putx.s` on cc65; matching C references remain available). Plain strings no longer pull in the numeric
formatters; unsigned and hexadecimal text pull in only their own conversion.
With cc65 2.18 `-Oirs`, the minimal archive fixtures in `test_hgr.py` shrink
from 3,051 to 2,689 bytes for plain text, 3,040 to 2,801 for hexadecimal,
and 3,058 to 2,841 for plain text plus an unsigned integer. The test also
checks the excluded archive members and renders all three numeric formats.

The GFX unsigned/signed/hexadecimal text entries use native cc65 wrappers;
the matching C files remain portable references. The value is saved on the
hardware stack only while reserving and passing the 6/7/5-byte local buffer,
then restored before conversion. No persistent buffer or new state is used.
Measured clients save **6 / 3 / 6 loaded bytes** and **two C-stack bytes**,
with unchanged RAM, zero page and hardware-stack peaks. Printing unsigned
zero takes **2,056 instead of 2,129 cycles**, signed −32768 **11,601 instead
of 11,630**, and hex FFFF **7,087 instead of 7,185**. All 17 new cases improve;
the previous 453 remain identical, for **470 cases** in total.
`test_gfx_number_entries.py` checks **199,680 calls per CPU**: every 16-bit
value in all three formats, NUL termination, caller guards, arbitrary text
scratch clobbers and 3,072 stack placements. The C entries pass the same
fixture; the integration fixture renders all formats with the real backend.

The HGR cell backend now has separate native members for dimensions,
glyph forwarding and the color no-op; the single C backend remains a
portable reference. Glyph forwarding writes the two-byte string to cc65's
`ptr4`. The built-in `hgr_puts8` path preserves this word through lazy
table setup, glyph rendering and the final NUL check. It uses the two
argument slots and one additional byte for pixel coordinates, then
tail-calls the renderer. Full 16-bit `column * 8` and wrapped byte
`row * 8` preserve the C behaviour outside the normal grid.
Against the previous stack-based adapter, the glyph program saves 28
loaded bytes and two software stack bytes. An origin glyph takes 1,028
cycles, signed −32768 takes 9,038 and hex FFFF takes 5,496.
The color-only benchmark no longer imports the renderer: **1,874 → 519
loaded bytes**, **1,247 → 297 RAM bytes**, **38 → 26 zero-page bytes**,
**63 → 14 cycles**, C-stack **1 → 0**, hardware peak **6 → 4**.
`test_gfx_glyph_entry.py` checks **197,632 calls per CPU**, all col/row,
char/col and char/row pairs, exact coordinates and two-byte strings,
color no-ops, scratch clobbers, guards and 1,024 stack placements; the C
reference passes too. Minimal clients independently exclude glyph code
from dimensions-only and color-only links. Nine new cases bring the
benchmark to **479**: 26 improve and 453 remain identical.

Manual cc65 builds can use `gfx_text_backend_hgr.s`, `gfx_cell_glyph_hgr.s`
and `gfx_cell_color_hgr.s`; `HGRC_GFX_TEXT_SRCS` selects all three.

The cc65 hexadecimal converter uses `gfx_num_hex.s`; `gfx_num_hex_ref.c` is the
host reference. Both produce uppercase text without leading zeroes and return
the digit count. `test_gfx_hex.py` checks every 16-bit input, the terminating
NUL, return length and buffer guards, including page-crossing buffers.
The assembly member now occupies **64 bytes** (68 before this byte pass,
168 for the original C code and constant data). It skips an empty high byte
and shares a two-nibble conversion, preserving interior zeroes. The ASCII
adjustment has C=0 on both paths, so no extra CLC is needed. No lookup table,
extra scratch, RAM or zero page is introduced. Sharing the helper adds two
hardware-stack bytes to the measured two- to four-digit isolated calls;
C-stack usage stays unchanged.
With cc65 2.18 `-Oirs`, the exhaustive fixture takes **131,796,307 cycles**
instead of 138,079,027 before the earlier nibble pass (238,118,920 for the original C),
including the unchanged C loop and buffer initialization. Its linked binary
then shrank 705 → 702 bytes. The current byte pass further reduces this to
**130,373,216 cycles and 698 bytes**. The full sweep has identical cycle counts on
NMOS 6502 and 65C02 (`--iie`); every value, NUL, return length and buffer
guard is checked on both.

`gfx_u16_digits` returns five ASCII digits, with leading zeros, for an
unsigned value from 0 to 65535. Its static buffer is reused on the next
call. The assembler kernel `gfx_u16_digits.s` is **65C02-only**; the
optional family `HGRC_65C02_NUM_SRCS` selects it without changing the
6502 conversions used on the Apple II+. It preserves carry, overflow and
the interrupt/decimal-mode states; N/Z follow the returned pointer.
Its input and packed digits reuse `ptr1`, `ptr2` and `tmp1`. Only the
six-byte ASCII buffer persists. The four lower decimal digits use BCD
doubling. The fifth digit cannot exceed six, so a binary rotate can collect
its carries. Sixteen iterations discard all previous bits of the scratch
byte. This reduces the code from 87 to 81 bytes and the benchmark from
873 to 790 cycles. An exhaustive 65C02 test covers every input under all four D/I
combinations, C/V preservation, dirty scratch and both stack pointers.

Diagonal segments reject off-screen endpoints; they do not perform full
line clipping. Axis-aligned lines go through the clipped spans. Filled rectangles sort and clip
their corners; circles clip the plotted points. An off-screen centre
is still accepted: arcs near the edge are visible, and circles entirely
to the right of or below the screen are discarded before the drawing loop. X
coordinates are checked before their signed 16-bit conversion.
Circles do not redraw the points shared by the symmetries on the axes and
diagonals; radius zero draws a single point. Rectangles do not redraw
their corners: a point, a horizontal line or a vertical line
uses a single span. Each outline pixel is therefore written exactly once.
Clipping keeps the original edges: a rectangle that overflows does not create
a new edge at the screen border.
`test_gfx_outlines.py` checks 1,792 circles and 625 rectangles with a backend
that rejects repeated writes, then compares 158 cc65 scenes against the expected
pixels on both HGR pages, memory holes included. It is part
of `make test-hgr`.

Measurements from 9 October 2026, cc65 `-Oirs`, HGR on a2run NMOS 6502, warm
tables, arguments and calls included, markers excluded as in `dev/bench`:

| Call | Before (cycles) | After (cycles) |
|---|---:|---:|
| `gfx_circle(140,96,0)` | 8 159 | 1 043 |
| `gfx_circle(140,96,16)` | 89 287 | 86 439 |
| `gfx_circle(140,96,64)` | 340 085 | 339 096 |
| `gfx_circle(5,255,63)` (invisible) | 131 648 | 685 |
| `gfx_rect(10,20,10,20)` | 5 897 | 1 508 |
| `gfx_rect(10,20,50,20)` | 6 097 | 2 018 |

Ellipses with an integer radius of zero reduce to a segment or
a point within their box, without spilling around very narrow shapes.
Boxes entirely to the right of or below the screen are discarded before
the points are computed, without drawing a stray line on the edge.
X corners accept the full 0..65535 range, even for a partially
visible box, without overflowing the centre or the products on cc65.
Offsets are rounded towards zero, including when negative:
the cc65 output matches the host C output. Segment endpoints are clamped
to the screen limits; this behaviour is not full geometric
clipping. Each vertex is computed once and then shared
between its two neighbouring segments.
Low-level HGR primitives may have 8-bit widths;
`gfx_filled_rect` and the HGR spans send inclusive endpoints to the shared
kernel, handling the full width in one pass. The backend choice remains explicit
at link time.

The shared span setup removes the former 255-pixel subdivision and its repeated
clipping/table preparation. Measurements with cc65 2.18 `-Oirs`, a2run NMOS
6502, warm tables, arguments and calls included, markers excluded:

| Call | Before (cycles) | After (cycles) | Linked file reduction |
|---|---:|---:|---:|
| `hgr_hline(7,20,10)` | 1,458 | 568 | 451 B |
| `hgr_hline(0,279,10)` | 3,101 | 1,096 | 451 B |
| `hgr_vline(10,0,191)` | 12,333 | 11,343 | 451 B |
| `gfx_filled_rect(7,10,20,13)` | 1,729 | 865 | 432 B |
| `gfx_filled_rect(0,0,279,191)` | 133,192 | 118,252 | 432 B |

These isolated-client file reductions include compiler helpers no longer
linked; savings in a larger program depend on its other calls. The low-level
`hgr_fill_pixrect(7,10,14,4)` remains at 1,092 cycles and 2,063 loaded bytes.

Since the pair kernel of 2026-11-03 (`hgr_pixrect_asm.s` stores the full
bytes of a line two at a time, counted once per call; see the HGR C
runtime's README), the same calls measure 596, 992, 11,394, 913 and 93,920
cycles, and `hgr_fill_pixrect(7,10,14,4)` 1,141 cycles for 2,091 loaded
bytes: a call with at most one full byte a line pays 30 to 50 cycles of
setup, a wide fill gains 10 to 21 %.


The HGR archive selects `gfx_line_hgr.s` for the 280-pixel assembler
kernel. The two DHGR vector lists above provide fixed-size Bresenham
implementations. All dispatch axes before rejecting a diagonal with
an off-screen endpoint. The 140-cell version forwards axes to the
rectangle entry using the identical argument frame. Diagonals call
the colour kernel directly with a precomputed pen index. The final
coordinate on the major axis stays in `ptr2+1`. The dot kernel borrows
only the low byte of `ptr2` when a pixel crosses banks. The 560-dot
version locates the first bit once, shifts a mask across bank boundaries
and changes row pointers only on vertical steps. Both keep the original
pixel order, including strict ties, and use only the five argument bytes
and volatile scratch. Neither saves a register bank or pushes a fresh
pair of coordinates per pixel.

`test_gfx_dhgr_lines.py` compares 212 lines and 37,000 ordered diagonal
writes for each implementation pair. It checks both pages, auxiliary
and main RAM, palette bits, stack balance, IRQ state and the displayed
page. It includes deltas around 255 and 511 in both directions.

For custom geometry or plot callbacks, choose `HGRC_GENERIC_VECTOR_SRCS`
(`gfx_line.s` and `gfx_rect.s`). Adjacent diagonal endpoints need two
ordered calls to `gfx_plot`.

Longer generic diagonals use a twelve-byte private frame. The error starts
at `−floor(major/2)−1`. Each major step adds the smaller delta. A carry
triggers the minor step and subtraction of the larger delta. Steep lines
fit in one byte. This preserves the strict tie rule and the pixel order
in both directions. The HGR APIs are compared on 768 lines. Tests for
generic lines compare 18,020 ordered traces on each CPU.

Generic lines, circles and ellipses share the save and restore macros in
`gfx_registers.inc`. The current point and working values occupy existing
cc65 register variables between backend calls. The original bytes live in
the private frame. A callback can overwrite all volatile scratch bytes and
can borrow the same registers if it saves and restores them. The tests seed
the register bank with distinct values at each of 256 stack alignments.

`gfx_rect.s` and `gfx_circle.s` provide native outlines for all three backends.
The midpoint circle uses a single loop for interior and clipped outlines.
Its seven-byte frame holds five saved register bytes and the signed decision
value. The loop computes the next decision from the updated coordinates.
`test_gfx_circle_entry.py` checks 73,307 traces including every radius and
centre row, in drawing order.

`gfx_ellipse.s` keeps a ten-byte private frame and emits the same 64
ordered chords as the C reference. Degenerate boxes reuse their argument
slots and tail-call one line. The native loop calls `gfx_ellipse_scale.s`
directly, saving two argument pushes per chord. The C wrapper in
`gfx_ellipse_offset.s` uses the same scaler. When the radius fits one
byte, the rotate takes the ninth sum bit from carry. The wider path handles
radii through 32767. All signed coefficients from −64 through 64 are
checked exhaustively, including truncation toward zero. Matching C geometry
files remain portable references. Define `GFX_ELLIPSE_C_OFFSET` to use the
C scaler in a cc65 reference build.
Current speed, size and stack measurements are in [the benchmark](../../bench/README.md).

Decimal conversion shares the `hgr_utoa` kernel. The signed wrapper lives in
`gfx_num_signed.s`, so unsigned-only clients omit it. With cc65 2.18 `-Oirs`,
the isolated `gfx_utoa(65535)` fixture shrinks by 42 bytes with unchanged
cycles; the signed fixture grows by 3 bytes for the cross-object jump.
`hgr_putu_field(10,20,123,5)` reuses the returned digit count: 44 fewer linked
bytes and 135 fewer cycles (14,835 to 14,700). `test_gfx_decimal.py` checks
all 131,072 signed/unsigned inputs, lengths, NULs and buffer guards.

The ellipse stores one 64-byte sine period in chord order. Cosine uses
the same table with a quarter-turn offset and a six-bit index.
`test_gfx_boundaries.py` verifies all 64 chord endpoints for ordinary,
reversed, degenerate and large boxes at
140-, 280- and 560-pixel screen widths.

The native HGR filled-rectangle entry sorts full-width corners, clips before
inclusive arithmetic, and reuses the caller's five-byte argument frame.
`gfx_clear` is an independent alias of `hgr_clear`; clear-only clients omit
span code and column/mask tables. The portable C reference remains available.

The cc65 archive selects independent native cursor state, `gfx_gotoxy`,
`gfx_putc` and `gfx_text` members. Positioning alone imports no glyph renderer;
character-only clients omit string iteration. Strings keep their iterator
in two hardware-stack bytes across backend calls, with no private C-stack
frame. This remains safe for nested callbacks that destroy all cc65 scratch;
the cursor itself is still shared. `gfx_text_ref.c` remains the portable reference.
String-only clients save 44 loaded bytes and numeric clients 18, with two
fewer C-stack bytes but two more hardware-stack bytes while rendering.
Empty strings take 32 cycles instead of 115. The 128-character benchmark
costs 0.84% more cycles; original limits are retained. `test_gfx_cursor.py`
also checks 2,304 nested traces per CPU (depths 0–8, all pointer alignments,
empty callbacks and scratch clobbers).

The monochrome DHGR archive separates dimensions, pen state/selection and
all drawing entries. Points and axes append the selected pen directly to
the existing C frame. Filled rectangles sort/clip full-width corners before
reusing a six-byte frame. `gfx_clear` maps nonzero values to white without
changing the pen; dimension/pen-only clients omit all drawing kernels.

The color backend likewise separates dimensions, pen selection, points,
axes, filled rectangles and clear. Direct `gfx_hline` and `gfx_vline`
calls clip one axis and pass the result to `dhgr_fill_rect`. Neither
pulls in the GFX rectangle wrapper. Horizontal lines saturate both
16-bit endpoints to 255 before sorting and clipping to 139. Vertical
lines reject an invalid x before narrowing it. Compared with `8c8603c`,
the isolated clients save 234 and 232 bytes respectively. The axis tests
cover 525,568 calls per CPU, including the full x domain in both orders.

`dhgr_color_state.s` owns the color-dot
inputs independently from its renderer. Consumers using basename/vpath
rules must select the native backend `.s` sources explicitly when a C
reference has the same stem; the shared `hgrc_build.mk` already preserves
source paths and extensions for this purpose.
