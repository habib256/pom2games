# lib/physics — integer Verlet physics (asm)

*[← dev](../../README.md)*

Points, distance constraints without a square root and a height-map ground
for the 6502, taken out of DIRTBIKE (2026-10-31) so that other
physics-based games can start from them. Every result is **exact** and
matches the Python package [`dev/tools/verlet`](../../tools/verlet/__init__.py)
bit for bit: design and tune the physics in Python (fast, scriptable, a
solver can search it), generate the constants and tables with
`verlet.emit`, then run the same physics on the 6502.

Units: x is 16.8 (24 bits: world pixels on a long track), y 8.8 (screen
rows, growing downwards) or 16.8 with `VL_Y_HIGH` (a world taller than one
screen); velocities and deltas are signed 8.8, the velocity of a point
being `pos - old pos`. Shifts round down (Python `>>`), except the
heavy-point share and the fixed gain (toward zero).

## Setup

```asm
MUL_TABLES = $0800              ; lib/math, MUL_ACC = 1 if there is a ground
MUL_ACC    = 1
.include "math.inc"
VL_NPOINTS = 3                  ; parameters and switches (below)
VL_NCON    = 3
VL_GRAVITY = $0030
VL_VMAX_X  = $1200
VL_VMAX_Y  = $0800
...                             ; optional: alias vl_* onto your own variables
.include "verlet.inc"           ; AT THE TOP: zero page, points, macros
...
; at the END, after the callers (.ifref), in this order:
.include "verlet_circ.asm"      ; (circle contacts: first; then sqrt.asm below)
.include "verlet_seg.asm"       ; (a segment ground: before verlet_hmap.asm)
.include "verlet_hmap.asm"
.include "verlet_con.asm"
.include "verlet_rot.asm"
.include "verlet.asm"
.include "mul.asm"
```

`apple2.mk` adds `-I $(PHYSICS)` to `A2_INCS` and tracks the files in
`A2_ASM_DEPS`. The program provides the tables (`dev/tools/verlet/emit.py`
writes them from the model, see `dirtbike/tools/physconst.py`):
`vl_con_a`, `vl_con_b` (points of each constraint; bit 7 of `vl_con_b` =
minimum only with `VL_CON_MIN_ONLY`), `vl_con_l2l` / `vl_con_l2h` (rest
length², quarter pixels: `verlet.l2q`), `vl_con_k8` (gain: `verlet.k8`;
not with `VL_CON_FIXED_K`), and with a ground `vl_norm_x` / `vl_norm_y` (31
normals for slopes −15..15 at 64 = 1.0: `verlet.normals`). Each routine is
assembled only when the program references it before the include; an alias
counts as a reference.

## Routines

Cycles measured in a2run (`call:`) on DIRTBIKE-like states, the JSR
included.

| File | Routine | Effect | Cost |
|---|---|---|---|
| `verlet.asm` | `vl_integrate` | point X: `vx = clamp(x−ox, ±VL_VMAX_X)`, `vy = clamp(y−oy+VL_GRAVITY, ±VL_VMAX_Y)`, old := pos, pos += v | ~310 c |
| | `vl_integrate_all` | every point, X = N−1..0 | ~320 c/point |
| | `vl_add_xv` `vl_sub_xv` `vl_add_yv` `vl_sub_yv` | point X ± the signed 8.8 `vl_val` (x sign-extended to 24 bits), keep X | ~30 c |
| | `vl_clamp_vx` / `vl_clamp_vy` | `vl_val = clamp(vl_val, ±VMAX)` | ~25 c |
| | `vl_delta_ab` | `vl_dx`/`vl_dy` = point `vl_cb` − point `vl_ca` (16 bits) | ~60 c |
| | `vl_pair_damp` | `VL_PAIR_DAMP` = n: the relative speed of points `VL_PAIR_B`/`VL_PAIR_A` (1/0) fades by 1/2ⁿ, their common speed stays | ~470 c |
| | `vl_damp` | `vl_vt −= vl_vt >> (8−Y)`, Y = 1..7: friction in a ground hook | ~70 c |
| | `vl_wrap` | `vl_lap_len` > 0 and point `VL_WRAP_POINT` (0) at `vl_lap_len + VL_WRAP_MARGIN` px or beyond: every point moves back a lap, then the `VL_WRAP_AFTER` hook | ~20 c / ~170 c |
| | `vl_rest` / `VL_REST` | old := pos for every point (routine / inline macro) | ~40 c/point |
| | `vl_ceiling` / `VL_CEILING` | no point above `VL_CEILING_CLAMP` (y = old y = it) | ~16 c/point |
| `verlet_con.asm` | `vl_con_pass` | the `VL_NCON` constraints once, in order | ~1,450 c/link |
| | `vl_constrain` | constraint `vl_cur` (see below) | 1,000-1,500 c |
| | `vl_heavy` | the heavy-point share (`VL_CON_HEAVY_*`) | ~90 c |
| | `vl_quarter_abs` | A/X signed → `A = min(|d >> 6|, 180)` (`VL_CON_FAST`: inline in `vl_constrain`) | 36..47 c including JSR/RTS |
| | `vl_square` | A = 0..180 → A/Y = A² from the quarter-square entry at 2A (`VL_CON_FAST`: from `vl_sq_lo`/`vl_sq_hi`) | 26..27 c including JSR/RTS (~20 c FAST) |
| `verlet.asm` | `vl_push` / `vl_push_all` | (`VL_THRUST`) point X / every point but the pinned ones += the push vector `vl_tx`/`vl_ty` (a speed change) | 125 c / 397 c (3 points) |
| `verlet_rot.asm` | `vl_turn_pair` | turn the axis `VL_AXIS_A`→`VL_AXIS_B` (0→1): B += `vl_turn`·(−dy, dx) >> 8, A −= the same | ~650 c |
| | `vl_thrust_axis` / `vl_thrust_perp` | (`VL_THRUST` = n) `vl_tx`/`vl_ty` = the axis (or its perpendicular (−dy, dx)) · `vl_turn` >> (8 + n): with a link of rest length L, L·`vl_turn`/2⁸⁺ⁿ px | 561 c / 620 c (n = 4) |
| | `vl_shift_point` | point `VL_SHIFT_POINT` and its old position += `vl_turn`·axis >> 8 (a move, no speed) | ~580 c |
| | `vl_axis`, `vl_mul_turn` | the axis delta; `vl_val = (A/X · vl_turn) >> 8` | |
| `verlet_hmap.asm` | `vl_height_at` | A = `VL_HEIGHTS[vl_hxh:vl_hxl]` (16-bit index, no wrap), keeps X | ~30 c |
| | `vl_ground` | point X (< `VL_GROUND`) against the ground (below) | ~270 c far, ~400 c near, 2,100-3,100 c in contact |
| `verlet_seg.asm` | `vl_seg_ground` | point X (< `VL_GROUND`) against `VL_GROUND_SEGMENTS` line segments (below); `vl_sgi,X` = the segment | 22 segments: 660 c far, 920 c in a box, 2,640 c flat / 2,840 c wall / 4,210 c 45° / 5,100-5,570 c on a loop in contact |
| | … with `VL_SEG_CACHE` | the point's last segment first | 2,100 c flat / 2,230 c wall / 3,620 c 45° or loop; 6,540 c at a joint |
| | `vl_ground_any` | (`VL_GROUND_KIND`) `vl_ground` or `vl_seg_ground` by the table byte of point X | +9 c |
| `verlet_circ.asm` | `vl_contact_pair` | (`VL_CIRC`) A = the radii sum R: circles `vl_ca`, `vl_cb` pushed apart, a closing speed turned by an impulse (below); C = 1 in contact | 52 c apart, ~475 c near, 2,270 c (separating) - 3,270 c (glancing, closing) in contact |
| | `vl_contact_all` | every pair of the `VL_CIRC` circles (radius 0: left out); `vl_chits` += contacts | ~100 c a pair apart; 6 pairs, 3 in contact: 9,300 c |
| | `vl_contact_box` | point X against the `VL_NBOX` static boxes (closest point, or out through the nearest face); C = 1 in contact | ~60 c a box apart, 2,550 c (inside) - 3,800 c (a corner) in contact |
| | `vl_circ_sleep` | (`VL_CIRC_SLEEP`) point X asleep after 16 slow ticks (`vl_pin,X` = $80) | ~60 c |

A whole DIRTBIKE tick (3 points, 2 constraint passes, 2 ground probes, the
bike's own code) is ~14,400 cycles.

The height-map sampler builds the centre pointer once and reads both
neighbours by indexed addressing, restoring the pointer before continuing.
This saves 25 code bytes. The focused 48-call benchmark saves 95..106 cycles
per call (far: 349 → 254; one contact: 3,220 → 3,114), with hardware-stack
peaks unchanged or two bytes lower. `test_verlet_ground_probes.py` checks all
127 allowed probe distances, page/word boundaries, restored metadata and
flags on both CPUs: 195,072 cases each. Use `--bench --out PATH` for the
integrated model-checked measurements, `--reference PATH` for an old source,
and `--iie` for the second CPU.

Ground rejection now runs after the centre sample, before neighbours and
normal lookup. This reorders the existing code at unchanged size, RAM/ZP
and stack peaks. Compile-time checks retain the old order for overlapping
or unresolved scratch aliases. `test_verlet_ground_early.py` checks 1,114,112
calls per source/CPU, including steep slopes, FAR boundaries and signed
24-bit/base wrap cases; 38 alias fallback profiles remain byte-identical.
Public state, A/X/NZCV/I/D and near-path Y agree; early-reject Y is scratch.
Catapult flying work drops from 10,185/44,207 to 10,128/43,941 cycles
(median/maximum); matched Rope work frames save 198 cycles each.

Whole-pixel speed limits (`0 < VMAX < $8000`, low byte zero) use a
high-byte comparison: the clamp body shrinks **42 → 31 code bytes** and
saves 1..8 cycles per call. Typical positive/negative in-range calls take
**22/23 instead of 30/31 cycles**, including JSR/RTS. Equal X/Y limits
share the same entry with no trampoline, saving **53 loaded bytes** in
Lander, Rope, Halfpipe, Catapult and CUTROPE. Dirtbike's different limits
save **22 CODE bytes**; its fixed MAIN fill keeps the file size unchanged.
Fractional, zero and out-of-range constants retain the original kernel.
X/Y, other scratch and I/D are preserved (D=0); A/NZCV remain scratch.
`test_verlet_clamp.py` checks 144 limits × 65,536 inputs and 144 public
link/export/order/alias configurations per CPU, including unchanged fallback
code. `--reference DIR` selects saved `verlet.inc` and `verlet.asm`;
`--bench --out PATH` adds isolated builds/models/budgets for all six clients
and records source/tool/core identities. `--iie` selects the 65C02.

Real-client gains include Dirtbike's 545 modeled physics ticks each
**44 cycles faster**, Rope swing median **33,280 → 33,167**, and floor
median **38,966.5 → 38,762.5**. Placement costs remain: Halfpipe worst
**28,267 → 28,297**, frozen CUTROPE median/worst **3,712/24,426 →
3,720/24,552**, and some Catapult frames cost up to 70 cycles more despite
a lower flying median (**10,223 → 10,188.5**). All budgets pass.

Rope's floor assertion now observes completed work at `pace`, by replaying
the existing input prefix independently. Its original key/wait timeline and
`>=2` condition stay intact. The older wall-time snapshot could stop inside
integration; every completed tick still matches the independent model.

The speed switches (exact: the same results, the tests run with and
without them), `vl_constrain` on a 12-px fixed-gain link (a2run `call:`):

| | plain link | `VL_Y_HIGH` | pinned end | heavy end | at rest (f = 0) |
|---|---|---|---|---|---|
| off | 974 c | 1,016 c | 950 c | 1,276 c | as moving |
| `VL_CON_SKIP_ZERO` | +2 c | +2 c | +2 c | +2 c | 497 c |
| `VL_CON_FAST` | 684 c | 719 c | 736 c | 1,051 c | as moving |
| both | 688 c | 723 c | 740 c | 1,057 c | 283 c |

The k8 product path: 1,144 → 854 c (`VL_CON_FAST`), 665 / 451 c at rest.
Frames of the examples (median, a whole frame, every switch on, against
lot 1): lander coasting 20,124 → 13,297, engine 22,658 → 16,814; rope
swinging 38,566 → 33,454, floor 47,750 → 39,864; half-pipe 22,758 →
16,297 (`VL_SEG_BUCKETS` −850 of it); catapult flying 11,356 → 11,410
(its contacts gain ~290 a tick with contacts, `vl_square` only; the rest
moves with the code layout).

The switches below measured on a 3-point body (link 12 px, a little
stretched), against the plain code: `vl_constrain` 1,155 c → 986 c with
`VL_CON_FIXED_K` (−169, −15 %, −34 B, no k8 table), +27 c with `VL_PIN`
and no pin (1,130 c with a pinned end), +13 c with `VL_CON_MIN_ONLY`, +42 c
with `VL_Y_HIGH`; `vl_integrate` 295 c → 323 c (`VL_Y_HIGH`), +7 c
(`VL_PIN`, a pinned point ~17 c); `vl_ground` in contact (flat) 2,211 c →
2,281 c, far 276 c → 299 c (`VL_Y_HIGH`). Code: `VL_PIN` +101 B,
`VL_CON_MIN_ONLY` +12 B, `VL_Y_HIGH` +80 B, `vl_thrust_perp` +
`vl_push_all` 162 B.

The low fixed gains `VL_CON_FIXED_K=0..2` restore the high-byte flags before
clamping. Previously, flags from the shifted low byte could turn a positive
coefficient of 3, 7 or 14 into 127 for a 32-pixel link with a 24-pixel rest
length. The correction adds two bytes and two cycles only for K=0..2;
K=3..8 binaries remain identical. `test_verlet_fixed_gain.py` checks all
1,179,648 signed gain inputs per CPU and 7,200 public links under every
FAST/SKIP/PIN/HEAVY/Y_HIGH combination. The test supports `--iie`,
`--reference PATH`, `--expect-bug` for the old source and metadata-rich
`--out PATH` reports. Shipped fixed-gain clients use K=4, 5 or 6.

A subsequent shift pass uses the bound `qx²+qy² <= 64800` to avoid an
impossible carry and repeated writes of the sign byte. Generic constraints
save 10..12 loaded bytes and 24..29 cycles in the focused calls. The pair
shift keeps its 24-byte size; count four takes **86/87 instead of 104/105
cycles**. Fixed-gain K=5..8 shift blocks save 0/1/2/3 bytes and 3/6/9/12
cycles. The K=0..2 correction remains in place. No state, zero page or stack
is added. `test_verlet_constraint_shifts.py` checks all 131,072 signed
stage inputs and 15 counts × 65,536 pair inputs on each CPU, including
legacy count zero and large counts, plus public constraints. Use `--iie`,
`--bench --out PATH` and `--reference DIR` for the paired measurements.
Full fixed-gain/model hashes remain identical for every K and switch set.

Corrections retain the sign in Y instead of staging it in `vl_w2`; the
24-bit subtraction adds its complement. The bounded squared sum also uses
an immediate zero for its top byte before subtracting the rest length.
Focused generic/FAST profiles save another **9/11 loaded bytes and 8..15
cycles**, without state, ZP or stack growth. `test_verlet_corrections.py`
checks 1,966,080 direct corrections and 1,310,440 sum/gain/MINLEN cases per
CPU/source, including absolute aliases, flag results and dirty scratch.
Use `--iie`, `--reference DIR` and `--out PATH` for paired checks. Real-game
placement costs (Lander zone-change maximum +420 cycles, Catapult flying
maximum +4) remain within budgets and are recorded in the bench audit.

The second axis of a free FAST link reuses the signed multiply's prepared
pointers when link-time checks prove that the coefficient and four pointer
lows survive the first product and X correction. Overlapping product slots,
coordinate arrays, heavy scratch, stack/IO operands or complementary-pointer
aliases select the ordinary entry. All 256 possible coordinate indices and
16-bit address wrap are included. No option, allocation or runtime test is
added; shared unsigned linkage also retains the ordinary entry.
In Rope, Lander, Halfpipe and Cutrope this changes one JSR operand byte and
saves **14 cycles per eligible link**. Every recorded hot sample is equal
or faster; Rope's swinging median is **32,788.5 instead of 32,970.5 cycles**.
Dirtbike and Catapult remain byte-identical. `test_verlet_cached_multiply.py
--negative` checks 92 link/alias profiles plus three standalone-helper
configurations, 7,863,416 paired native calls on both CPUs and seven fault
controls; ordinary math clients remain identical.

**Pins** (`VL_PIN`): `vl_pin,X` non-zero (the program sets the table; BSS
is not cleared) pins point X: `vl_integrate` and `vl_push_all` leave it
alone, a link with one pinned end moves the other end by the whole
correction 2c (infinite mass; the heavy point does not apply), both ends
pinned move nothing. The program moves a pinned point itself (x = ox: at
rest). `vl_ground`, `vl_turn_pair`, `vl_shift_point`, `vl_push` ignore
pins.

**Thrust** (`VL_THRUST` = n): `vl_thrust_perp` / `vl_thrust_axis` compute
the push vector once from the axis `VL_AXIS_A`→`VL_AXIS_B` and `vl_turn`
(signed), `vl_push` / `vl_push_all` add it to positions (not to old
positions: a speed change). Pushing every point is a pure translation (a
lander's engine, a boat's propeller); pushing one point turns the body.

**Constraints** (`dev/tools/verlet/constraint.py`): for points a, b at
rest length L, `q = min(|delta >> 6|, 180)` per axis (quarter pixels),
`d8 = clamp((qx² + qy² − l2) >> 3, ±4095)`, `f = clamp((d8·k8) >> 8, ±127)`
≈ (|ab| − L)/L, half per point, times the stiffness; `c = (delta·f) >> 8`,
a += c, b −= c. No square root: the error grows with the stretch, the
links are springs whose stiffness is `k8`. Ranges: |b − a| < 128 px per
axis, a link up to 45 px. With `VL_CON_VARIANTS` = V, the row of the tables
is `vl_cur·V + vl_con_row` (DIRTBIKE: the rider's rest lengths per lean
level, V = 17). With `VL_CON_FIXED_K` = s every link has the gain 2ˢ and
`f = clamp((q² − l2) / 2¹¹⁻ˢ, ±127)` rounded toward zero, without d8 and
the product: a dead band the same on both sides of the rest length (with
the floor of the product, a link a hair short pushes while one a hair long
does not, and a body flying free slowly turns). s = 6 suits links of
9-14 px in two passes (rigid gain 2⁶ = 64 ≈ `k8(11.3 px)`). A rest shape on
the quarter-pixel grid (deltas multiple of 64, e.g. a 6-8-10 triangle) has
no force at all: it falls without turning. `VL_CON_MIN_ONLY`: a link
flagged in bit 7 of `vl_con_b` does nothing while q² ≥ l2 (a minimum
distance: ragdoll limbs, bodies that must not overlap).

**Ground** (`dev/tools/verlet/ground.py`): one row per world pixel. The
slope `h[x+p] − h[x−p]` (p = `VL_PROBE`, a byte difference: keep it
within ±127) clamped to ±`VL_SLOPE_MAX` picks the normal; a point within
`VL_RADIUS` of the ground line is pushed out along it, its speed split
into `vl_vn` (normal) and `vl_vt` (tangent, forward along the ground), a
negative vn bounces (`vn = −vn·VL_BOUNCE/256`), then the speed is rebuilt
(old pos = pos − speed). `vl_gnd,X` = 1 in contact. Ground further than
`VL_FAR` below: no test. The flat ground takes the `mul_dir` short cuts
(×0, ×±64). With `VL_Y_HIGH`, y is signed 24 bits and the ground row is
the height + `VL_GROUND_BASE` (a 16-bit row, default 0): the height map
still holds bytes, the ground lies within rows BASE..BASE+255 of a taller
world (`HeightMap(base=...)`).

Hooks: macros the program defines before `verlet_hmap.asm` (empty
otherwise): `VL_GROUND_ENTER` (A = 0, X = the point, after `vl_gnd,X = 0`),
`VL_GROUND_TANGENT` (in contact, after the bounce, before the rebuild:
change `vl_vt` — traction, brake, `JSR vl_damp`; `vl_cur` = the point, old
position still the tick's), `VL_GROUND_AFTER` (after the rebuild, X = the
point, `vl_vt` final), `VL_WRAP_AFTER` (in `vl_wrap`, after the move). Use
unnamed labels in hooks (or names the routine does not use).

**Segment ground** (`verlet_seg.asm`, `dev/tools/verlet/segments.py`):
the world ground is a list of line segments, so vertical walls, ceilings,
overhangs and loops work (the height map holds one row per column, slopes
up to ±75°). Segment k starts at (x0, y0) (sub-pixel: 16.8 / 8.8), has an
integer normal (nx, ny) (64 = 1.0, pointing to the free side: on the left
of the direction p0 → p1 as seen on the screen) and runs along the tangent
(−ny, nx) for `smax` (8.8); a box in whole pixels rejects it quickly. For
the point's pixel inside a box, `d = (dx·nx + dy·ny) >> 6` (dx, dy = point −
start, 8.8) is a candidate when `−VL_SEG_DEPTH ≤ d < best` (best starts at
`VL_RADIUS`) and `s = (dy·nx − dx·ny) >> 6` lies in 0..smax; the deepest
wins (the first of the scan n−1..0 on a tie), then the resolve is
`vl_ground`'s (push by `VL_RADIUS − d` along the normal, vn / vt, bounce,
the same three hooks, rebuild; `vl_nx`/`vl_ny` = the segment's normal in
the hooks). No end caps: a joint is taken by the neighbour segment; a
point deeper than `VL_SEG_DEPTH` behind a line ignores it (a thin wall seen
from behind). `VL_SEG_CACHE` = m: a point still within its last segment
(`vl_sgi,X`), m or more from its ends, is taken without the scan (set
`vl_sgi` to $FF at start: BSS is not cleared). Limits: 1..128 segments, a
box at most 88 px a side (dx, dy, d, s stay 16-bit: `segments.py` checks,
split longer segments), boxes in pixels 0..65535 (rows 0..255, or 0..32767
with `VL_Y_HIGH`).

Choose the normals: a contact decomposes and rebuilds the speed through
the normal, so a normal of length L scales the speed by L²/4096 each tick
in contact (the 45° normal (45, −45) loses 1.1 % a tick; (50, −40), 4,100,
gains 0.1 %): `segments.near_normal()` picks the integer normal within a
few units of 4096 nearest the direction (within 2°), and
`SegmentGround.from_polyline()` places each segment's end on its exact
tangent (8.8 corners) so the joints meet. A joint where the ground turns
by θ costs a rolling point 1 − cos θ of its speed (the part into the next
segment is removed, as at a landing): a 16-segment loop (22.5°) keeps
~28 % of the speed a lap, 7-segment quarters (≤ 15°) ~83 % a quarter. A
game pumps it back (a tangent hook: demos/halfpipe), or uses more
segments (the cost of a scan is ~30 cycles a segment out of its box).

**Circle contacts** (`verlet_circ.asm`, `dev/tools/verlet/contact.py`):
points 0..`VL_CIRC`−1 are circles of radius `vl_rad,X` (BSS, set by the
program) in units of 2^Q/256 px (`VL_CIRC_Q` = Q, 4..6, default 5: an
eighth of a pixel); a pair's radii add up to R ≤ 127 units (Q = 5: 15.9
px). For a pair a, b: d = b − a (x 24 bits, y 17 bits — the borrow is the
sign — or 24 with `VL_Y_HIGH`, so no wrap at 256 px or rows), a whole-pixel
test first (|Δ px| mod 256 > ⌈R⌉: out, ~52 cycles), then q = |d| >> Q per
axis, q² = qx² + qy² (quarter squares) against R², s = `isqrt16`(q²), the
penetration R − s and the normal n = q · ⌈2¹⁴/s⌉ >> 8 (64 = 1.0, exactly
64 on an axis: `mul_dir`'s short cuts; (0, −64) for s = 0). Each point
and its old position move by half of (pen·|n|) >> (6 − Q) along n (no
speed from the push); then the relative speed along n, vn = (v_b − v_a)·n
>> 6, if closing (vn < 0) gets the impulse j = m + (m·e >> 8), m = −vn,
e = `VL_CIRC_BOUNCE` when m > `VL_CIRC_VMIN` (else j = m: inelastic), half
each, through the old positions. A pinned point does not move (the other
takes all); `VL_CIRC_HEAVY` = n: a point flagged in `vl_cheavy` takes
half − half>>n against a light one. Error: no approximation of the root —
the distance is within a unit (Q = 5: 1/8 px), the normal within 1/64 per
component; a linearised push ((q² − R²)/2R², the constraint code's) would
be 2.7 times too weak at half the radius, which a fast hit reaches.
`vl_contact_box`: static boxes `vl_box_x0`/`y0`/`x1`/`y1` (program
tables, whole pixels, edges included, the point at x < 256 px, y < 256
rows): the closest point of each box gives q, s, n and the whole push to
the point; the centre inside (or within a unit) leaves through the nearest
face (top, left, right, bottom first on ties) to exactly r from it; the
speed splits into vn, vt like the ground's, a closing vn bounces (above
VMIN) or stops, `VL_CIRC_FRICTION` = f takes vt >> f, then the speed is
rebuilt. Keep VMAX ≤ $2000 (vn in 16 bits). **Sleep** (`VL_CIRC_SLEEP` =
v, with `VL_PIN`): `vl_circ_sleep` puts a free point slow on both axes
(≤ v) for `VL_CIRC_SLEEP_TICKS` (16) ticks in a row to sleep: `vl_pin,X` =
$80, at rest; `vl_integrate`, `vl_push_all`, `vl_contact_box` skip it, a
pair treats it as pinned, and a closing speed above v wakes it (pin 0).
A gentle contact leaves it asleep: a sleeping ball is the ground of an
awake one, a resting stack stays asleep. With one pass of equal masses a
ball resting on another keeps ~2g of speed: choose v above it. Waking a
whole stack when one of it wakes (a sleeper under nothing would float) is
the program's rule (demos/catapult: per group).

The sleep speed check compares signed ranges directly: nonnegative `v <= T`,
negative `v >= -T`, for supported thresholds 1..32767. The private helper
shrinks **26 → 24 code bytes**; at Catapult's threshold $21 its call costs
**28 → 27 cycles** for positive speeds and **45 → 28** for negative speeds.
No RAM or stack is added. X/Y and I/D are preserved; `w0/w1` now retain
signed speed rather than its absolute value, within their scratch contract.
The real Catapult test with the current keyboard measures flying work at
**10,250.5 → 10,223 median**, **44,251 → 44,219 worst cycles**; individual
frame changes range from −122 to +1 due to placement. Aiming and CUTROPE
are unchanged. `test_verlet_sleep.py` validates 1,703,936 full velocity
states, 294,903 boundaries covering every supported threshold, and 11,940
public-state/guard cases per source/CPU. `--reference PATH --bench --out PATH`
records old/new costs and real-game budgets; `--iie` checks the 65C02.

## Zero page and variables

Each slot is allocated by `verlet.inc` unless the program defined the name
first (the `math.inc` pattern: alias `vl_val = val` onto its own scratch;
DIRTBIKE aliases all of them, so its addresses and the tests' snapshot
block did not move).

| Tier | When | Zero page |
|---|---|---|
| 7 B | always | `vl_val` (2), `vl_vx` (2), `vl_w0`, `vl_w1`, `vl_w2` |
| +13 = 20 B | `VL_NCON`, `VL_GROUND` or `VL_ROTATE` defined | `vl_dx` (2), `vl_dy` (2), `vl_ca`, `vl_cb`, `vl_cur`, `vl_qx`, `vl_fcoef`, `vl_pen` (2), `vl_vn` (2) |
| +13 = 33 B | `VL_GROUND` defined | `vl_vy` (2), `vl_vt` (2), `vl_nx`, `vl_ny`, `vl_tptr` (2), `vl_hxl`, `vl_hxh`, `vl_hgt`, `vl_hm2`, `vl_hp2` |
| +4 | `VL_THRUST` defined (it also opens the 20-byte tier) | `vl_tx` (2), `vl_ty` (2) |
| +10 (+4) | `VL_CIRC` defined (it also opens the 20-byte tier) | `vl_qy`, `vl_crad`, `vl_cnx`, `vl_cny`, `vl_csnx`, `vl_csny`, `vl_csgn`, `vl_cflag`, `vl_cj` (2); without a ground also `vl_vy` (2), `vl_vt` (2) |

BSS: the points as a structure of arrays, `VL_NPOINTS` bytes each, in this
order: `vl_xf vl_xl vl_xh vl_yf vl_yh [vl_yu] vl_oxf vl_oxl vl_oxh vl_oyf
vl_oyh [vl_oyu]` (10 N bytes, 12 N with `VL_Y_HIGH`); `vl_pin` (`VL_PIN`);
`vl_gnd` (`VL_GROUND` bytes); `vl_turn` (tier 2); `vl_con_row`,
`vl_cidx` (`VL_CON_VARIANTS`); `vl_squashed` (`VL_CON_MINLEN_POINT`);
`vl_rad`, `vl_chits`, `vl_cheavy` (`VL_CIRC_HEAVY`), `vl_still`
(`VL_CIRC_SLEEP`) with `VL_CIRC`. DATA:
`vl_lap_len` (word, 0 = no wrap) with `VL_WRAP_MARGIN`.

## Parameters and switches

Parameters: `VL_NPOINTS` (1..51), `VL_NCON`, `VL_GRAVITY`, `VL_VMAX_X`,
`VL_VMAX_Y`; ground: `VL_GROUND` (the first points that can touch it),
`VL_HEIGHTS` (address), `VL_RADIUS`, `VL_PROBE`, `VL_SLOPE_MAX`, `VL_FAR`
(whole rows), `VL_BOUNCE` (0..127); `VL_WRAP_MARGIN`, `VL_WRAP_POINT` (0);
`VL_AXIS_A`/`VL_AXIS_B` (0/1), `VL_SHIFT_POINT`; `VL_PAIR_A`/`VL_PAIR_B`
(0/1).

Switches (undefined = off, the plain code; their values matter, so `= 0`
is not "off"):

| Switch | Effect | DIRTBIKE |
|---|---|---|
| `VL_INTEGRATE_LEFTWALL` = wall | `vl_integrate`: a point left of the wall (16.8, whole px < 256, x taken unsigned) stops there (x = ox = wall); +32 B | `LEFT_WALL` (16 px) |
| `VL_CEILING_CLAMP` = row | the ceiling of `VL_CEILING` / `vl_ceiling` (whole rows) | `CEILING` (row 8) |
| `VL_CON_VARIANTS` = V | rest length and gain per variant row: `vl_cur·V + vl_con_row` (+ `vl_con_nl`, N bytes) | 17 lean levels |
| `VL_CON_HEAVY_POINT` = p, `VL_CON_HEAVY_SHIFT` = n | a link whose b is p moves p by c − c′ and a by c + c′, c′ = c >> n toward zero: p weighs (2ⁿ+1)/(2ⁿ−1) of a | rider, n = 3 (9/7) |
| `VL_CON_MINLEN_POINT` = p, `VL_CON_MINLEN` = l2q | a link whose b is p with qx²+qy² < l2q sets `vl_squashed` | the rider squashed: a crash |
| `VL_PAIR_DAMP` = n | assembles `vl_pair_damp` | `SPIN_DAMP` (4) |
| `.define VL_ROT_SEG "SEG"` | `vl_shift_point`, `vl_axis` in that segment | `TXTC4` (text page) |
| `.define VL_MULTURN_SEG "SEG"` | `vl_mul_turn` in that segment | `TXTC7` |
| `VL_PIN` | `vl_pin` (N B): pinned points (above) | — (lander, rope) |
| `VL_CON_FIXED_K` = s | every link's gain 2ˢ, shifts, no k8 table: −169 c a link | — (lander, rope) |
| `VL_CON_MIN_ONLY` | links flagged in bit 7 of `vl_con_b` only push | — |
| `VL_CON_SKIP_ZERO` | speed, exact: `vl_constrain` returns once f = 0 (every correction, plain, heavy or pinned, is then 0): +5 B, +2 c a link with f ≠ 0, −480 to −520 c a link at f = 0 (974 / 1,016 → 497 c; with `VL_CON_FAST` 684 / 719 → 283 c); f = 0 in 81 % of the lander's links, 68 % of the half-pipe's, 7 % / 31 % of the rope's (swinging / floor) | — (the four examples) |
| `VL_CON_FAST` | speed, exact: in `vl_constrain` `vl_delta_ab`, `vl_quarter_abs` (4h + (lo >> 6) from the delta's bytes), the squares (`vl_sq_lo`/`vl_sq_hi`: x², x = 0..180, 362 B RODATA, `.repeat`-generated) and the add/sub helpers of a plain link inline; `vl_square` reads the same table (the circle contacts too): fixed gain 974 → 684 c a plain link (−290; 1,016 → 719 with `VL_Y_HIGH`), −214 c pinned, −225 c heavy; −70 B of code in a plain program (the helpers no longer assembled) to +57 B (pins, heavy point), + the 362 B table | — (the four examples) |
| `VL_THRUST` = n | assembles `vl_thrust_axis`/`_perp`, `vl_push`, `vl_push_all` (+4 B zero page) | — (lander) |
| `VL_Y_HIGH`, `VL_GROUND_BASE` = row | y 16.8 (`vl_yu`, `vl_oyu`), the ground base row: +80 B, +28 c an integration | — (lander) |
| `VL_GROUND_SEGMENTS` = n, `VL_SEG_DEPTH` = 8.8 | the segment ground `vl_seg_ground` (`verlet_seg.asm`; needs `VL_GROUND`): the `vl_sg_*` tables (14 B a segment, 16 with `VL_Y_HIGH`), `vl_sgi` (`VL_GROUND` B BSS), no zero page of its own (the ground tier's height-map scratch): 803 B, 835 B with `VL_Y_HIGH` | — (halfpipe) |
| `VL_SEG_CACHE` = m (8.8) | `vl_seg_ground` tries the point's last segment first: +270 B | — (halfpipe) |
| `VL_SEG_BUCKETS` | speed, exact: the scan tries only the segments of the point's pixel column (2^shift px; `segments.py` emits the macro `VL_SEG_BUCKET_TABLES`, expanded by `verlet_seg.asm`: `vl_sg_bko`, `vl_sg_bkl`, in the same n−1..0 order); +41 B code + the tables (halfpipe: 33 columns of 8 px, 110 B); 22 segments: 660 → 137 c far, 920 → 528 c in a box, −360 to −520 c a contact; halfpipe `phys_tick` −740 c (in the air) | — (halfpipe) |
| `VL_GROUND_KIND` = table | assembles `vl_ground_any`: per point, 0 = the height map, else the segments (both grounds in one program) | — |
| `VL_CIRC` = n, `VL_CIRC_Q` = 4..6 (5) | circle contacts (`verlet_circ.asm`; needs `isqrt16` — `sqrt.asm`, `sqrt_init` — and `MUL_ACC`): 941 B pairs, 1,039 B boxes (`VL_NBOX`), 1,762 B both, + 256 B reciprocals | — (catapult) |
| `VL_CIRC_BOUNCE` = e, `VL_CIRC_VMIN` = 8.8 | restitution e/256 of a closing speed above VMIN (pairs and boxes) | — (catapult) |
| `VL_CIRC_HEAVY` = n | `vl_cheavy` (n B): heavy circles against light ones | — (catapult) |
| `VL_CIRC_FRICTION` = f | boxes: vt −= vt >> f | — (catapult) |
| `VL_CIRC_SLEEP` = v, `VL_CIRC_SLEEP_TICKS` (16) | `vl_circ_sleep`, `vl_still`; sleepers are `vl_pin` = $80 (`VL_PIN`); every switch together: 2,252 B | — (catapult) |

`dev/lib/ABI.md` lists them with the other library options. The DIRTBIKE
switches and hooks are in `dirtbike/src/physics.inc`.

## DIRTBIKE, the first user

`dirtbike/src/physics.inc` keeps the bike: the order of a tick (integrate,
brake in the air, spin damping, turn, rider shift, constraints, ground,
constraints again, held brake, ceiling, crash tests, wrap), the ground
hooks (traction, brake, engine brake, rolling loss, spokes, spin) and the
crash tests. `dirtbike/tools/physics.py` is a `verlet.Points` subclass in
the same way. The move was checked in two steps: the generic routines
reordered by hand first (`make test` green), then the library in their
place: `build/dirtbike.bin`, `build/menu.bin`, `dirtbike.lbl` and
`dist/DIRTBIKE.dsk` byte-identical to the reordered build. The Python side
was compared every tick with the frozen model over the 30 solutions and
the test scripts (46,735 ticks, full state), and `tools/solver.py` runs as
fast as before.

## What other games need

| Game | Covered | Still needed |
|---|---|---|
| Ski, sled, mountain bike, buggy (a chassis on a hilly height map) | everything DIRTBIKE uses | its own tick and hooks |
| Ragdoll / stuntman falling down stairs | points, links (up to 45 px), heavy points, ground, squash alarm, minimum-only links (`VL_CON_MIN_ONLY`: joints that only push), pins | joint angle limits; several bodies (one point set today) |
| Rope, chain, bridge, hanging cargo | `vl_integrate_all`, `vl_con_pass`, `VL_PIN`, fixed-gain links (`VL_CON_FIXED_K`), a heavy end, a floor: [`demos/rope`](../../../demos/rope/README.md) | a rope's own self-contact (links crossing: `VL_CIRC` on the rope points) |
| Lunar lander, jetpack | points, links, ground, `VL_THRUST` (`vl_thrust_perp` + `vl_push_all`), `VL_Y_HIGH` + `VL_GROUND_BASE`, `vl_pair_damp` against the spin: [`demos/lander`](../../../demos/lander/README.md) | — |
| Half-pipe, loop, skate park | the segment ground (`VL_GROUND_SEGMENTS`: walls, overhangs, loops), a pump in the tangent hook, `vl_turn_pair` in the air: [`demos/halfpipe`](../../../demos/halfpipe/README.md) | moving segments (platforms, a rotating loop); curved segments or speed-keeping joints (a polygon loses 1 − cos θ a joint) |
| Marble, rolling ball | points, ground, tangent hook, marbles against each other and against blocks (`VL_CIRC`, `vl_contact_box`), sleep | a rolling hook (angular speed from `vl_vt`), friction between marbles (pairs are frictionless), boxes beyond x 255 |
| Catapult, Angry Birds-like | a pinned arm released by `vl_thrust_perp`, circle contacts (pairs, static boxes, restitution, a heavy projectile, sleep): [`demos/catapult`](../../../demos/catapult/README.md) | bodies that are not circles (a plank: two circles and a link, or box-box contacts), moving boxes, waking a whole stack in the library, a second contact pass for tall stacks |
| Boat on waves | points, ground hooks, `VL_THRUST` (the propeller) | a moving height map (`VL_HEIGHTS` re-pointed or rebuilt each tick) and buoyancy instead of a hard push |

## Tests

`dev/tests/test_verlet.py` (in `make test-hgr`): configuration 1 (3
points, every switch, ground hooks) runs 1,130 single calls from random and
edge states — clamps and sign edges of `vl_integrate`, q = 180 / d8 ±4095
/ f ±127 / negative heavy rounding / squash alarm / variants in
`vl_constrain`, `vl_ground` on every slope −15..15 (and beyond the clamp),
the flat short cut, far above and below — and compares each with
`dev/tools/verlet`; configuration 2 is a 5-point rope (`VL_NPOINTS = 5`,
`VL_NCON = 4`, no ground, no switch, the library's own 20-byte zero page)
for 300 ticks; configuration 3 (4 points, `VL_Y_HIGH` with a ground base,
`VL_PIN`, `VL_CON_FIXED_K`, `VL_CON_MIN_ONLY`, `VL_THRUST`) runs 1,020
single calls the same way (y across the 256-row boundaries and above row
0, each pin case of a link, the ground far above and below in 24 bits);
configuration 4 is a pinned 8-point rope of fixed-gain links (its end
pinned for a while) for 320 ticks; configuration 5 a 3-point lander in a
16.8 world, its thrust and turns from an autopilot run on the model, 850
ticks down to the ground; the five configurations run four times: the speed
switches off, `VL_CON_SKIP_ZERO`, `VL_CON_FAST`, both (the same snapshots
against the same model); a model check that f = 0 moves nothing on the
plain, heavy and pinned paths; then each switch, left out and defined. `dev/tools/verlet/
harness.py` is the generic driver (input script, tick label, snapshot
blocks) for a game's own model-vs-6502 test.

`dev/tests/test_verlet_quarter_abs.py` exhausts every signed input on each
CPU (`--iie`), retaining X, the legacy Y sign result, I/D and the hardware
stack. Arithmetic flags are scratch. The generic helper uses
`4*signed(high)+(low>>6)` and clamps early: 38 code bytes instead of 54,
36..47 cycles including JSR/RTS. `--bench --out report.json` also measures
twelve model-checked constraints under all four speed-switch settings;
`--reference old-verlet_con.asm` repeats them against a saved source.
Non-FAST clients save 16 loaded bytes and 71..99 cycles per measured
constraint; both FAST binaries and their timings remain identical.

`test_verlet_helpers.py` checks the direct square lookup and register-held
high bytes in the heavy-point and damping shifts. Each CPU covers 874
square cases and 1,179,648 shift calls, including heavy shifts 0..8 (zero
retains its legacy 256 iterations) and damping's documented 1..7 plus
neighbor values. Shift results/registers/flags match the reference exactly.
The helpers save 7/2/1 code bytes respectively; their representative calls
take 26..27/112/105 cycles instead of 52/128/114. `--bench --out report.json`
adds integrated constraints; `--reference DIR` loads saved assembly files.

`dev/tests/test_verlet_seg.py` (in `make test-halfpipe-example`): 22
segments (a floor, a 45° slope, a vertical wall and a ceiling in one
polyline, a 76° slope, a lone plank, a closed 16-segment loop at x
570..630: 16-bit boxes) and 632 single `vl_seg_ground` calls placed along
every segment (around its ends, both sides, deep behind it, far away, the
hooks) == `segments.py`; 3 points riding the loop for 600 ticks, one of
them going round; the same with `VL_Y_HIGH` + `VL_SEG_CACHE` (rows
270..430, a wall across row 256, points above row 0, `vl_sgi` inputs) and
with the cache alone; `VL_GROUND_KIND` (60 calls, height map and segments);
`VL_SEG_BUCKETS`: the three worlds again (calls and rides) and 20,000
random probes where the bucket scan (Python) == `probe_at`'s full scan,
every pixel column's list checked against the boxes; the switch errors;
`--cycles` prints the costs above (and with the buckets).

`vl_integrate_all` tests each point's current pin in its own loop and
calls the shared free-point body. An all-only PIN client saves one code
byte; clients also calling/exporting the individual entry cost five more.
Direct-only and no-PIN builds are unchanged, with no extra memory or stack.
CUTROPE's three played levels save roughly 108..164 median work cycles;
CATAPULT's flying median falls from 10,294 to 10,204 cycles. A synthetic
22-link CUTROPE stress layout costs about 0.2% more in other linked loops.
`test_verlet_integrate_all.py` verifies all pin-byte pairs, ordered public
state, registers, scratch, IRQ mask and stack on both CPUs, with count and
configuration boundary cases; it supports reference-source reports.

The current integrator finishes Y before X. The fractional velocity
stays in Y while the subtraction propagates the borrow. A gravity
constant in 0..255 then needs only a conditional increment of the
high byte. X velocity reaches `vl_add_xv` in `vl_val`, with the same
copy in `vl_vx` on return. With no left wall the integrator falls through
to the shared X addition. No scratch, stack or table space was added.

| Call on either CPU | Previous cycles | Current cycles | Code bytes saved |
| --- | ---: | ---: | ---: |
| One free point, direct call with pins enabled | 310 | 288 | 15 |
| Four free points, no pins | 1,245 | 1,157 | 15 |
| 51 free points, pins enabled | 16,078 | 14,926 | 15 |
| 51 free points, wide Y and left wall | 18,947 | 17,918 | 12 |
| Same wide case, all points pinned | 625 | 625 | 12 |
| Four wide points, gravity −48 | 1,331 | 1,264 | 13 |

These costs include JSR and RTS. `test_verlet_integrate_all.py` compares
262,144 pin combinations and 88 boundary calls per CPU, including
signed wraparound and fractional carries. Use `--reference PATH` for
a saved `verlet.asm`, `--iie` for the 65C02 and `--out PATH` for the
cycle arrays and state digests. The optional `--bench` builds private
copies with each client's Makefile, including CUTROPE's AppleMouse
object and level sectors.

In `vl_damp`, OR with $7F converts a negative high byte to $FF while
retaining its sign bit. The other path loads zero. This removes two
code bytes and saves two cycles for nonnegative inputs or four for
negative inputs. `test_verlet_helpers.py --only shifts --bench` checks
all 65,536 inputs for each count from 0 to 8, including both neighbours
of the documented 1..7 range.

On the same II+ disk fixtures the 22-link stress median falls from
69,248 to 68,694 cycles. The worst tick across the six sampled levels
falls from 30,748 to 30,564. The frozen-state median rises from 3,677
to 3,684 and its worst tick rises from 24,501 to 24,519. CATAPULT's
flying median falls from 10,158 to 10,117.5 and its worst tick from
43,860 to 43,726. Six of 2,598 ticks exceed three refreshes in both builds.

With `VL_PIN`, `vl_contact_all` skips pairs whose two points are pinned
before entering the contact helper. It reloads both pins for every pair,
since an earlier collision can wake either point. This adds ten code bytes
and no RAM, zero page or stack; no-pin builds and single-pair calls are
unchanged. `test_verlet_contact_all.py` checks 438,532 public states per CPU,
including ordered wakes; `--bench` measures an actual CATAPULT disk. Its
median flying work falls from 11,339 to 10,294 cycles, with the same model
and passing cadence budget. The aiming path gains one placement cycle.

`dev/tests/test_verlet_contact.py` (`make test-verlet-contact`):
configuration A (4 circles, y 8.8, Q = 5, restitution, VMIN, heavy points,
pins, friction, sleep, 3 boxes) runs 1,460 single calls — 700
`vl_contact_pair` (head-on, glancing, a resting stack, coincident centres,
fast and deep hits, the fast path far apart, across the 256-px and
256-row wraps and at the 128-px edge, radii up to R = 127, every pin, sleep
and heavy case: 20 wakes), 150 `vl_contact_all` (clusters of 4, a radius
0), 450 `vl_contact_box` (faces, corners, inside, within a unit, far,
beyond x 255) and 160 `vl_circ_sleep` — and compares points, pins, sleep
counters, `vl_chits` and C with `contact.py`; configuration B (`VL_Y_HIGH`,
Q = 6, no switch) 1,300 calls the same way; configuration C a stack of 3
on a box and a ball rolling into it, 300 ticks (A, B and C again with
`VL_CON_FAST`: `vl_square` from the square table); then the switches and the
code sizes; `--cycles` prints the costs above.

Author: VERHILLE Arnaud. Licence: [GPL-3.0](../../../LICENSE).
