/* Robot Space Station — the board editor, shared by the chip lab and the
 * inside of the drone (docs/SPEC.md). Lab: sources 1-4 are test inputs,
 * sinks 1-4 the chip outputs. Drone: sources are the bumpers N E S W, the
 * claw's hold and the radio heard; the sinks, the thrusters, are shown as
 * motors by where they send the drone (thruster N pushes south: MOTOR S),
 * then the claw and the radio sent. Draw with the pointer and technician
 * hidden. */
#include <string.h>
#include "dhgr.h"
#include "sim.h"
#include "ui.h"
#include "board_ui.h"

/* Layout of the board (color pixels). */
#define GX 14u                  /* grid of COLS x ROWS cells */
#define GY 12u
#define CW 22u
#define CH 26u
#define COLS 5u
#define ROWS 5u
#define BOARD_H 140u
#define PAL_H 10u

#define C_ONE DHGR_ORANGE
#define C_ZERO DHGR_BLUE
#define C_PIN DHGR_GRAY2

static const char *const gate_names[] = {"AND", "OR", "XOR", "NOT", "MEM"};
/* Also used by draw_symbol() in the editor and the electronics course. */
const unsigned char gate_colors[] = {DHGR_GREEN, DHGR_AQUA, DHGR_PINK, DHGR_YELLOW, DHGR_LIGHTBLUE};
static const char in_names[] = "NESWHR";      /* bumpers, HOLDING, RADIO */
static const char out_names[] = "NESWCR";     /* motors (by row), CLAW, RADIO */

unsigned char lab_inputs[4];          /* E1-E4 test values */
unsigned char mode;
unsigned char held_kind;              /* new part in hand (kind), or 0 */
unsigned char held_part = NONE;       /* moved part in hand, or NONE */
unsigned char held_src = NONE;        /* wire start (layout source), or NONE */

/* Screen bookkeeping in low memory (LOWBSS, $1000-$1FFF). */
#pragma bss-name (push, "LOWBSS")
static unsigned char drawn[LAYOUT_IDS];          /* signal colour or NONE */
static unsigned char out_drawn[6], in_drawn[6];
static unsigned char stub_drawn[PARTS * 4u];      /* output pin colors */
static unsigned char x0, y0, x1, y1;  /* points from src_point/sink_point */
static unsigned char gx0[LAYOUT_IDS], gy0[LAYOUT_IDS], gx1[LAYOUT_IDS], gy1[LAYOUT_IDS];
/* bend_x is the vertical column, or NONE for a detour. The first
 * horizontal is on track_y (the source row unless detouring). */
static unsigned char bend_x[LAYOUT_IDS], track_y[LAYOUT_IDS];
static unsigned char active[LAYOUT_IDS];     /* visible wires, in sink order */
#pragma bss-name (pop)
static unsigned char count, trace, level, on_wire;
static char label[4];

/* -- geometry -------------------------------------------------------------- */

static unsigned char __fastcall__ cell_x(unsigned char col) { return GX + col * CW; }
static unsigned char __fastcall__ cell_y(unsigned char row) { return GY + row * CH; }
static unsigned char __fastcall__ term_y(unsigned char k) { return 17u + k * 18u; }
/* The power terminal '+' (source POWER, always 1): the left column's last row. */
#define POWER_ROW 6u
static unsigned char __fastcall__ src_row(unsigned char s) { return s == POWER ? POWER_ROW : s; }
/* The row of sink k, and the sink on row k: in a drone, motor N (row 0)
 * is thruster S; in the lab, chip output k is on row k. */
static unsigned char __fastcall__ sink_row(unsigned char k)
{
    return k < 4u && screen != S_LAB ? k ^ 2u : k;
}
/* Terminals per side: the chip's 4 pins in the lab, 6 in the drone. */
#define TERMS (screen == S_LAB ? 4u : 6u)

/* Pin rows inside a cell. */
static unsigned char in_dy(unsigned char kind, unsigned char k)
{
    if (kind >= K_CHIP0) return 5u + k * 5u;
    if (part_inputs(kind) == 1u) return 12u;
    return k ? 16u : 9u;
}

static unsigned char __fastcall__ out_dy(unsigned char kind, unsigned char k)
{
    return kind >= K_CHIP0 ? (unsigned char)(5u + k * 5u) : 12u;
}

/* Point of a layout source; 0 if not on screen (a part in hand). */
static unsigned char __fastcall__ src_point(unsigned char s)
{
    static unsigned char i, *p;
    if (s < TERMINALS) {
        x0 = 11u; y0 = term_y(src_row(s)) + 5u;
        return 1u;
    }
    i = (unsigned char)(s - TERMINALS) >> 2;
    p = parts + i * 3u;
    if (i == held_part || !p[0] || p[1] >= COLS) return 0u;
    x0 = cell_x(p[1]) + 20u;
    y0 = cell_y(p[2]) + out_dy(p[0], (s - TERMINALS) & 3u);
    return 1u;
}

static unsigned char __fastcall__ sink_point(unsigned char s)
{
    static unsigned char i, *p;
    if (s < TERMINALS) {
        x0 = 128u; y0 = term_y(sink_row(s)) + 5u;
        return 1u;
    }
    i = (unsigned char)(s - TERMINALS) >> 2;
    p = parts + i * 3u;
    if (i == held_part || !p[0] || p[1] >= COLS) return 0u;
    x0 = cell_x(p[1]) + 1u;
    y0 = cell_y(p[2]) + in_dy(p[0], (s - TERMINALS) & 3u);
    return 1u;
}

/* -- drawing --------------------------------------------------------------- */

/* A high pin has a bright cap above and below the signal. A low pin
 * is just the thin blue lead. Remove both caps on a falling edge. */
static void pin(unsigned char x, unsigned char y, unsigned char color)
{
    dhgr_fill_rect(x, y - 1u, 2, 3, color == C_ONE ? DHGR_YELLOW : DHGR_BLACK);
    dhgr_fill_rect(x, y, 2, 1, color);
}

/* The trace stays white even on a busy board. Underline its actual
 * level in the key above the board. No underline for an open input. */
static void trace_level(void)
{
    static unsigned char color;
    if (trace == NONE) color = NONE;
    else if (trace & 128u) color = drawn[trace & 127u];
    else color = source_value(trace) ? C_ONE : C_ZERO;
    if (color == level) return;
    level = color;
    if (on_wire) hover_force = 1u;
    begin_draw();
    dhgr_fill_rect(41, 7, 57, 1, DHGR_BLACK);
    if (color != NONE)
        dhgr_fill_rect(color == C_ONE ? 73u : 41u, 7, color == C_ONE ? 24u : 29u, 1, DHGR_WHITE);
}

static void header(void)
{
    dhgr_fill_rect(0, 0, 140, 8, DHGR_BLACK);
    text_at(screen == S_LAB ? T_H_LAB : cur_drone ? T_H_DRONE_B : T_H_DRONE_A, 0, 1);
    dhgr_fill_rect(41, 3, 5, 1, C_ZERO);
    dhgr_puts_small("0 OFF", 47, 1);
    dhgr_fill_rect(73, 3, 5, 1, C_ONE);
    pin(75, 3, C_ONE);
    dhgr_puts_small("1 ON", 79, 1);
    level = NONE;
    trace_level();
    /* A full five-pixel cell must fit even for the last digit of >64. */
    dhgr_puts_small("GATES", 100, 1);
    label[0] = '0' + fl_count / 10u;
    label[1] = '0' + fl_count % 10u;
    label[2] = 0;
    if (BOARD_VALID) dhgr_puts_small(label, 128, 1);
    else dhgr_puts_small(">64", 125, 1);
}

/* Endpoints of a wired sink into x0,y0 (source) and x1,y1; 0 if none. */
static unsigned char __fastcall__ wire_ends(unsigned char sink)
{
    static unsigned char s;
    s = wires[sink];
    if (s == NONE || !sink_point(sink)) return 0u;
    x1 = x0 - 1u; y1 = y0;
    if (!src_point(s)) return 0u;
    ++x0;
    return 1u;
}

/* The cached path starts just beyond each pin, so a change of signal
 * never paints a pin or a component. Going forward, use one vertical
 * between two horizontal runs. If there is no clear column (including
 * feedback), go around the parts on a free row between two verticals. */
static unsigned char pen, painting, stripe;

/* A dry run of paint() probes exactly the runs we draw, including loops.
 * The keyboard moves in steps of two, so allow a one-pixel miss. Exact
 * hits win and the unbroken horizontal wins a tie at a crossing. */
static unsigned char match, rank;
static void probe(unsigned char delta, unsigned char score)
{
    if (!delta) score += 2u;
    else if (delta != 1u && delta != 255u) return;
    if (score > rank) { rank = score; match = painting; }
}

static void horizontal(unsigned char a, unsigned char b, unsigned char y)
{
    static unsigned char x;
    if (a > b) { x = a; a = b; b = x; }
    if (pen == NONE) {
        if (a <= px && px <= b) probe(py - y, 2u);
        return;
    }
    dhgr_fill_rect(a, y, b - a + 1u, 1, pen);
    /* Bright dashes on live wires, signal-coloured dashes on white
     * traces. Anchor to the grid so bridges and branches align. */
    if (stripe)
        for (x = (a + 7u) & 0xF8u; x <= b; x += 8u)
            dhgr_fill_rect(x, y, x < b ? 2u : 1u, 1, stripe);
}

/* At a true crossing the horizontal passes over the vertical, leaving
 * one black pixel on either side. Keep elbows and same-source branches
 * joined. Reapply the gap whenever the lower wire changes colour. */
static unsigned char vx, top_y, bottom_y, over;
#pragma code-name (push, "L8CODE")
static void __fastcall__ bridge(unsigned char y)
{
    if (y <= top_y + 1u || y + 1u >= bottom_y) return;
    dhgr_plot_color(vx, y - 1u, DHGR_BLACK);
    dhgr_plot_color(vx, y, drawn[over] == C_ONE && !(vx & 6u) ? DHGR_YELLOW : drawn[over]);
    dhgr_plot_color(vx, y + 1u, DHGR_BLACK);
}

#pragma code-name (pop)

static void vertical(unsigned char x, unsigned char from, unsigned char to)
{
    static unsigned char k, l, r;
    if (from == to) return;
    if (from < to) { top_y = from; bottom_y = to; }
    else { top_y = to; bottom_y = from; }
    if (pen == NONE) {
        if (top_y <= py && py <= bottom_y) probe(px - x, 1u);
        return;
    }
    vx = x;
    dhgr_fill_rect(x, top_y, 1, bottom_y - top_y + 1u, pen);
    if (stripe)
        for (k = (top_y + 15u) & 0xF0u; k <= bottom_y; k += 16u)
            dhgr_fill_rect(x, k, 1, k + 3u <= bottom_y ? 4u : bottom_y - k + 1u, stripe);
    if (pen == DHGR_BLACK || pen == DHGR_WHITE) return;
    for (k = 0u; k < count; ++k) {
        over = active[k];
        if (wires[over] == wires[painting]) continue;
        l = gx0[over]; r = gx1[over];
        if (l < vx && vx < r) {
            /* A straight run has no elbow, even at its routing midpoint. */
            if (vx < bend_x[over] || gy0[over] == gy1[over]) bridge(track_y[over]);
            else if (vx > bend_x[over]) bridge(gy1[over]);
        } else if (r < vx && vx < l) bridge(track_y[over]);
    }
}

static void __fastcall__ paint(unsigned char s)
{
    static unsigned char x, y;
    painting = s;
    stripe = pen == DHGR_WHITE ? drawn[s] : pen == C_ONE ? DHGR_YELLOW : 0u;
    x = bend_x[s]; y = track_y[s];
    if (x != NONE) {
        if (gy0[s] == gy1[s]) {
            horizontal(gx0[s], gx1[s], y);
            return;
        }
        horizontal(gx0[s], x, gy0[s]);
        vertical(x, gy0[s], gy1[s]);
        horizontal(x, gx1[s], gy1[s]);
    } else {
        vertical(gx0[s], gy0[s], y);
        horizontal(gx0[s], gx1[s], y);
        vertical(gx1[s], y, gy1[s]);
    }
}

/* Scratch during an edit only. The room compositor and ProDOS are idle.
 * Costs are distances in pixels. NONE is impassable. */
extern unsigned char iobuf[1024];
#define TRACKS 144u      /* below the headings, above the toolbox */
#define cols iobuf
#define rows (iobuf + TRACKS)
static unsigned char turn_x, cross_y;     /* candidate route */
static void __fastcall__ reserve_col(unsigned char x)
{
    cols[x] = NONE;
    if (!cols[x - 1u]) cols[x - 1u] = 12u;
    if (!cols[x + 1u]) cols[x + 1u] = 12u;
}

static void __fastcall__ reserve_row(unsigned char y)
{
    if (rows[y] != NONE) rows[y] = 32u;
    if (!rows[y - 1u]) rows[y - 1u] = 10u;
    if (y + 1u < TRACKS && !rows[y + 1u]) rows[y + 1u] = 10u;
}

static void __fastcall__ route(unsigned char sink)
{
    static unsigned char i, j, *p, l, r, t, d, left, right, ylo, yhi, mid, best, dist, lo, hi;
    if (x0 <= x1) { left = x0; right = x1; } else { left = x1; right = x0; }
    if (y0 <= y1) { ylo = y0; yhi = y1; } else { ylo = y1; yhi = y0; }
    lo = x0; hi = x1;
    memset(iobuf, 0, 2u * TRACKS);
    for (i = 0u, p = parts; i < PARTS; ++i, p += 3) {
        if (!p[0] || i == held_part || p[1] >= COLS) continue;
        l = cell_x(p[1]) + 1u; r = l + 19u;
        if (l > right || r < left) continue;
        t = cell_y(p[2]);
        if (p[0] >= K_CHIP0) { d = t + 23u; t += 2u; }
        else {
            /* The four schematic gates now carry a name below the symbol. */
            d = t + (p[0] < K_FLIP ? 25u : 19u);
            t += 5u;
        }
        memset(rows + t, NONE, d - t + 1u);
        if (t > yhi || d < ylo) continue;
        memset(cols + l, NONE, 20);
        /* Do not reach a vertical by crossing a part on either pin row. */
        if (y0 >= t && y0 <= d && l <= hi) hi = l - 1u;
        if (y1 >= t && y1 <= d && r >= lo) lo = r + 1u;
    }
    for (i = 0u; i < count; ++i) {
        j = active[i];
        if (wires[j] == wires[sink]) continue;    /* a shared lead is a branch */
        if ((gy0[j] >= ylo || gy1[j] >= ylo || track_y[j] >= ylo)
            && (gy0[j] <= yhi || gy1[j] <= yhi || track_y[j] <= yhi)) {
            if (bend_x[j] == NONE) {
                reserve_col(gx0[j]);
                reserve_col(gx1[j]);
            } else if (gy0[j] != gy1[j]) reserve_col(bend_x[j]);
        }
        if ((gx0[j] + 1u < left && gx1[j] + 1u < left)
            || (gx0[j] > right + 1u && gx1[j] > right + 1u)) continue;
        if (bend_x[j] != NONE) {
            /* Opposite connections must not share the same two long runs. */
            if (gy0[j] == y1 && lo <= bend_x[j]) lo = bend_x[j] + 1u;
            if (gy1[j] == y0 && hi >= bend_x[j]) hi = bend_x[j] - 1u;
            reserve_row(gy1[j]);
        }
        reserve_row(track_y[j]);
    }
    /* Bias ties towards the outside of a bundle of parallel traces. */
    mid = (unsigned char)(((unsigned)lo + hi) >> 1);
    best = NONE;
    for (i = lo; i <= hi; ++i) {
        if (cols[i] == NONE) continue;
        dist = (i < mid ? mid - i : i - mid) + cols[i];
        if (dist < best || (dist == best && y1 < y0)) { best = dist; turn_x = i; }
    }
    if (best != NONE) {
        cross_y = y0;
        return;
    }
    /* The space below the last grid row is always free.
     * Prefer an unused track, then a short detour. */
    mid = (unsigned char)(((unsigned)ylo + yhi) >> 1);
    for (i = 16u; i < TRACKS; ++i) {
        if (rows[i] == NONE) continue;
        dist = (i < mid ? mid - i : i - mid) + rows[i];
        if (dist < best) { best = dist; cross_y = i; }
    }
    turn_x = NONE;
}

static void __fastcall__ erase_wire(unsigned char sink)
{
    pen = DHGR_BLACK;
    paint(sink);
    drawn[sink] = NONE;
}

static unsigned char __fastcall__ signal_color(unsigned char sink)
{
    return source_value(wires[sink]) ? C_ONE : C_ZERO;
}

/* A source lights all its branches. A sink (high bit set) lights only
 * its incoming wire. Draw last, so the trace wins at every crossing. */
#pragma code-name (push, "L8CODE")
static void __fastcall__ highlight(unsigned char on)
{
    static unsigned char k, s;
    if (trace == NONE) return;
    for (k = 0u; k < count; ++k) {
        s = active[k];
        if (trace == wires[s] || trace == (s | 128u)) {
            begin_draw();
            pen = on ? DHGR_WHITE : drawn[s];
            paint(s);
        }
    }
}

#pragma code-name (pop)

/* The output pin k of part i, colored by its value. */
static void draw_stub(unsigned char i, unsigned char k)
{
    static unsigned char *p, v;
    p = parts + i * 3u;
    v = source_value(TERMINALS + (i << 2) + k);
    stub_drawn[(i << 2) + k] = v;
    pin(cell_x(p[1]) + 19u, cell_y(p[2]) + out_dy(p[0], k), v ? C_ONE : C_ZERO);
}

static void __fastcall__ draw_part(unsigned char i)
{
    static unsigned char *p, kind, cx, cy, top, h, k, n, color;
    p = parts + i * 3u;
    kind = p[0];
    if (i == held_part || !kind || p[1] >= COLS) return;
    cx = cell_x(p[1]);
    cy = cell_y(p[2]);
    if (kind < K_FLIP) {
        dhgr_fill_rect(cx + 3u, cy + 6u, 16, 13, DHGR_BLACK);
        sym_x = cx + 3u; sym_y = cy + 6u;
        draw_symbol(kind - 1u);
        dhgr_puts_small(gate_names[kind - 1u], cx + (kind == K_OR ? 6u : 4u), cy + 20u);
    } else {
        if (kind >= K_CHIP0) {
            top = cy + 3u; h = 20u;
            label[0] = ' '; label[1] = 'C'; label[2] = '1' + kind - K_CHIP0;
        } else {
            top = cy + 6u; h = 13u;
        }
        dhgr_fill_rect(cx + 3u, top, 16, h, kind >= K_CHIP0 ? DHGR_VIOLET : gate_colors[K_FLIP - 1u]);
        dhgr_fill_rect(cx + 4u, top + 1u, 14, h - 2u, DHGR_BLACK);
        dhgr_puts_small(kind >= K_CHIP0 ? (const char *)label : gate_names[K_FLIP - 1u], cx + 4u, cy + 10u);
    }
    n = part_inputs(kind);
    for (k = 0u; k < n; ++k) {
        color = drawn[TERMINALS + (i << 2) + k];
        pin(cx + 1u, cy + in_dy(kind, k), color == NONE ? C_PIN : color);
    }
    n = part_outputs(kind);
    for (k = 0u; k < n; ++k) draw_stub(i, k);
}

/* Row between the buttons and their help line. Read the actual pin
 * colours, so even feedback and the one-turn gate delay are visible. */
#define READ_Y 174u
static unsigned char watch = NONE;
static unsigned char readings[3];

static void digit(unsigned char k, unsigned char x, unsigned char color)
{
    if (readings[k] == color) return;
    readings[k] = color;
    begin_draw();
    label[0] = color == NONE ? '-' : color == C_ONE ? '1' : '0';
    label[1] = 0;
    dhgr_puts_small(label, x, READ_Y);
    dhgr_fill_rect(x, READ_Y + 5u, 5, 1, color == NONE ? C_PIN : color);
}

static void read_gate(void)
{
    static unsigned char n;
    n = watch << 2;
    digit(0, 50, drawn[TERMINALS + n]);
    if (parts[watch * 3u] != K_NOT) digit(1, 100, drawn[TERMINALS + n + 1u]);
    digit(2, 135, stub_drawn[n] ? C_ONE : C_ZERO);
}

static void __fastcall__ watch_gate(unsigned char i)
{
    if (i == watch) return;
    watch = i;
    begin_draw();
    dhgr_fill_rect(0, READ_Y, 140, 6, DHGR_BLACK);
    if (i != NONE) {
        text_at(T_READ_AND - 1u + parts[i * 3u], 0, READ_Y);
        memset(readings, 0, sizeof readings);
        read_gate();
    }
}

/* Source k, or sink k (out) on its row. */
static void draw_terminal(unsigned char k, unsigned char out, unsigned char v)
{
    static unsigned char x, y;
    x = out ? 130u : 1u;
    if (out) k = sink_row(k);
    y = term_y(src_row(k));
    label[0] = k == POWER && !out ? '+' : screen == S_LAB ? '1' + k : out ? out_names[k] : in_names[k];
    label[1] = 0;
    dhgr_fill_rect(x, y, 9, 11, v ? C_ONE : C_ZERO);
    dhgr_puts_small(label, x + 2u, y + 3u);
    pin(out ? 128u : 10u, y + 5u, v ? C_ONE : C_ZERO);
}

static void draw_parts_and_terminals(void)
{
    static unsigned char i;
    for (i = 0u; i < PARTS; ++i) {
        if (!(i & 3u)) ui_latch();
        draw_part(i);
    }
    for (i = 0u; i < TERMS; ++i) {
        out_drawn[i] = sink_value(i);
        draw_terminal(i, 1u, out_drawn[i]);
        in_drawn[i] = values[i];
        draw_terminal(i, 0u, in_drawn[i]);
    }
    draw_terminal(POWER, 0u, 1u);
}

static void grid_dots(void)
{
    static unsigned char occupied[COLS * ROWS], i, c, r, *p;
    memset(occupied, 0, sizeof occupied);
    for (i = 0u, p = parts; i < PARTS; ++i, p += 3)
        if (i != held_part && p[0] && p[1] < COLS) occupied[p[2] * COLS + p[1]] = 1u;
    for (r = 0u, i = 0u; r < ROWS; ++r)
        for (c = 0u; c < COLS; ++c, ++i)
            if (!occupied[i])
                dhgr_plot_color(cell_x(c) + 10u, cell_y(r) + 12u, DHGR_GRAY1);
}

void board_update(void)
{
    static unsigned char i;
    watch_gate(NONE);
    hover_force = 1u;
    /* Even an unrelated part can obstruct a path. Plan in sink order,
     * erasing only changed routes, then restore dots and all crossings. */
    if (screen == S_LAB) memcpy(values, lab_inputs, sizeof lab_inputs);
    count = 0u;
    for (i = 0u; i < LAYOUT_IDS; ++i) {
        if (!wire_ends(i)) {
            if (drawn[i] != NONE) erase_wire(i);
            continue;
        }
        ui_latch();
        route(i);
        if (drawn[i] != NONE && (x0 != gx0[i] || y0 != gy0[i] || x1 != gx1[i] || y1 != gy1[i]
                                || turn_x != bend_x[i] || cross_y != track_y[i])) erase_wire(i);
        gx0[i] = x0; gy0[i] = y0; gx1[i] = x1; gy1[i] = y1;
        bend_x[i] = turn_x; track_y[i] = cross_y;
        drawn[i] = signal_color(i);
        active[count++] = i;
    }
    grid_dots();
    for (i = 0u; i < count; ++i) {
        ui_latch();
        pen = drawn[active[i]];
        paint(active[i]);
    }
    highlight(1u);
    draw_parts_and_terminals();
    header();
}

/* Before a part leaves its cell: blank the cell (wires are redrawn after). */
static void __fastcall__ erase_part(unsigned char i)
{
    static unsigned char *p;
    p = parts + i * 3u;
    if (p[1] >= COLS) return;
    dhgr_fill_rect(cell_x(p[1]) + 1u, cell_y(p[2]) + 2u, 20, 23, DHGR_BLACK);
}

void board_draw(void)
{
    static unsigned char y;
    for (y = BOARD_TOP; y < BOARD_TOP + BOARD_H; y += 20u) {
        ui_latch();
        dhgr_clear_rows(y, 20, DHGR_BLACK);
    }
    memset(drawn, NONE, sizeof drawn);
    trace = NONE;
    text_at(T_H_TOOLBOX, 0, 145);
    if (screen == S_LAB) {
        text_at(T_H_INPUTS, 0, 10);
        text_at(T_H_OUTPUTS, 105, 10);
    } else {
        text_at(T_H_SENSORS, 0, 10);
        text_at(T_H_MOTORS, 110, 10);
        dhgr_fill_rect(DOOR_X, DOOR_Y, DOOR_W, 3, DHGR_YELLOW);
    }
    board_update();
}

void board_palette(void)
{
    static unsigned char i, x;
    dhgr_fill_rect(0, PAL_Y, 140, PAL_H, DHGR_BLACK);
    for (i = 0u; i < 5u; ++i) {
        x = i * PAL_GATE_W;
        dhgr_fill_rect(x, PAL_Y, PAL_GATE_W - 1u, PAL_H, gate_colors[i]);
        dhgr_puts_small(gate_names[i], x + (i == K_OR - 1u ? 3u : 1u), PAL_Y + 2u);
    }
    label[1] = 0;
    for (i = 0u; i < CHIPS; ++i) {
        x = PAL_CHIP_X + i * PAL_CHIP_W;
        dhgr_fill_rect(x, PAL_Y, PAL_CHIP_W - 1u, PAL_H, chip_count[i] ? DHGR_VIOLET : DHGR_GRAY1);
        label[0] = '1' + i;
        dhgr_puts_small(label, x + 1u, PAL_Y + 2u);
    }
}

/* After a turn or a switch, update only the wires, pins and terminals
 * whose value changed, then the level of the current trace. */
void board_refresh(void)
{
    static unsigned char i, k, n, v, *p, changed;
    changed = 0u;
    for (k = 0u; k < count; ++k) {
        i = active[k];
        pen = signal_color(i);
        if (drawn[i] != pen) {
            begin_draw();
            drawn[i] = pen;
            paint(i);
            if (i >= TERMINALS) pin(gx1[i] + 1u, gy1[i], pen);
            changed = 1u;
        }
    }
    if (changed) highlight(1u);
    for (i = 0u, p = parts; i < PARTS; ++i, p += 3) {
        if (i == held_part || !p[0] || p[1] >= COLS) continue;
        n = part_outputs(p[0]);
        for (k = 0u; k < n; ++k)
            if (stub_drawn[(i << 2) + k] != source_value(TERMINALS + (i << 2) + k)) {
                begin_draw();
                draw_stub(i, k);
            }
    }
    for (i = 0u; i < TERMS; ++i) {
        v = sink_value(i);
        if (out_drawn[i] != v) {
            begin_draw();
            out_drawn[i] = v;
            draw_terminal(i, 1u, v);
        }
        v = values[i];
        if (in_drawn[i] != v) {
            begin_draw();
            in_drawn[i] = v;
            draw_terminal(i, 0u, v);
        }
    }
    if (trace != NONE) trace_level();
    if (watch != NONE) read_gate();
}

void board_recompile(void)
{
    board_compile();
    board_update();
}

/* -- what the pointer is on ----------------------------------------------- */

/* board_hit(): what is at x, y; hit_n its number (terminal, layout pin,
 * part, palette slot), hit_c, hit_r the cell. */
#define H_NONE 0u
#define H_SOURCE 1u             /* a source terminal (hit_n: its number) */
#define H_TOGGLE 2u             /* lab: the box of input hit_n (0 / 1) */
#define H_SINK 3u               /* a sink terminal (hit_n: the sink) */
#define H_PIN_IN 4u             /* hit_n: the layout sink id */
#define H_PIN_OUT 5u            /* hit_n: the layout source id */
#define H_PART 6u               /* hit_n: the part */
#define H_CELL 7u               /* a free cell hit_c, hit_r */
#define H_GATE 8u               /* palette: gate kind hit_n */
#define H_CHIP 9u               /* palette: chip hit_n */
static unsigned char hit_n, hit_c, hit_r;

static unsigned char __fastcall__ terminal_row(unsigned char y)
{
    static unsigned char k;
    for (k = 0u; k <= POWER_ROW; ++k)
        if ((unsigned char)(y - term_y(k)) < 11u) return k;
    return NONE;
}

static unsigned char board_hit(unsigned char x, unsigned char y)
{
    static unsigned char k, kind, n, lx, ly;
    if (y >= PAL_Y && y < PAL_Y + PAL_H) {
        if (x < PAL_CHIP_X) { hit_n = 1u + x / PAL_GATE_W; return H_GATE; }
        hit_n = (x - PAL_CHIP_X) / PAL_CHIP_W;
        return hit_n < CHIPS ? H_CHIP : H_NONE;
    }
    if (y < GY || y >= GY + ROWS * CH) return H_NONE;
    if (x < GX || x >= GX + COLS * CW) {
        k = terminal_row(y);
        if (k == POWER_ROW && x < GX) { hit_n = POWER; return H_SOURCE; }
        if (k >= TERMS) return H_NONE;
        if (x >= GX) { hit_n = sink_row(k); return H_SINK; }
        hit_n = k;
        return screen == S_LAB && x < 10u ? H_TOGGLE : H_SOURCE;
    }
    x -= GX; y -= GY;
    hit_c = x / CW; hit_r = y / CH;
    lx = x % CW; ly = y % CH;
    hit_n = part_at(hit_c, hit_r);
    if (hit_n == NONE || hit_n == held_part) return H_CELL;
    kind = parts[hit_n * 3u];
    if (lx <= 3u) {
        n = part_inputs(kind);
        for (k = 0u; k < n; ++k)
            if ((unsigned char)(ly - in_dy(kind, k) + 2u) <= 4u) {
                hit_n = TERMINALS + (hit_n << 2) + k;
                return H_PIN_IN;
            }
    } else if (lx >= 18u) {
        n = part_outputs(kind);
        for (k = 0u; k < n; ++k)
            if ((unsigned char)(ly - out_dy(kind, k) + 2u) <= 4u) {
                hit_n = TERMINALS + (hit_n << 2) + k;
                return H_PIN_OUT;
            }
    }
    return H_PART;
}

/* Probe the part or wire at the pointer, then return the help text. */
unsigned char board_hover(void)
{
    static unsigned char h, kind, next, i, gate;
    h = board_hit(px, py);
    next = NONE;
    gate = NONE;
    on_wire = 0u;
    if (h == H_PART) gate = hit_n;
    if (h == H_PIN_IN || h == H_PIN_OUT) gate = (hit_n - TERMINALS) >> 2;
    if (gate != NONE && parts[gate * 3u] > K_FLIP) gate = NONE;
    /* A wire may run through the margin of an occupied cell. Probing
     * never changes what a click does, nor does it take over a pin. */
    if ((h == H_CELL || h == H_NONE || h == H_PART) && py >= 16u && py < TRACKS) {
        rank = 0u;
        pen = NONE;
        for (i = 0u; i < count && rank < 4u; ++i) paint(active[i]);
        if (rank) {
            next = match | 128u;
            gate = NONE;
            on_wire = 1u;
        }
    }
    watch_gate(gate);
    if (h == H_SOURCE || h == H_TOGGLE || h == H_PIN_OUT) next = hit_n;
    if (h == H_SINK || h == H_PIN_IN) next = hit_n | 128u;
    if (next != trace) {
        highlight(0u);
        trace = next;
        trace_level();
        highlight(1u);
    }
    if (on_wire) return level == C_ONE ? T_WIRE_ON : T_WIRE_OFF_LEVEL;
    switch (h) {
    case H_SOURCE:
        if (hit_n == POWER) return T_POWER;
        return screen == S_LAB ? T_LAB_PIN : T_SENS_N + hit_n;
    case H_TOGGLE: return T_LAB_IN;
    case H_SINK: return screen == S_LAB ? T_LAB_OUT : T_MOT_N + sink_row(hit_n);
    case H_PIN_OUT: return T_PIN_OUT;
    case H_PIN_IN:
        kind = parts[((hit_n - TERMINALS) >> 2) * 3u];
        if (kind == K_FLIP) return (hit_n & 3u) ? T_PIN_RESET : T_PIN_SET;
        return T_PIN_IN;
    case H_PART:
        kind = parts[hit_n * 3u];
        return kind >= K_CHIP0 ? T_PART_CHIP : T_PART_AND - 1u + kind;
    case H_GATE: return T_PART_AND - 1u + hit_n;
    case H_CHIP: return chip_count[hit_n] ? T_PART_CHIP : T_CHIP_EMPTY;
    }
    return 0u;
}

/* -- clicks ---------------------------------------------------------------- */

static void click_source(unsigned char s)
{
    held_kind = 0u;
    held_src = s;
    msg(T_G_WIRE);
}

static void click_sink(unsigned char s)
{
    if (held_src != NONE) {
        wires[s] = held_src;
        held_src = NONE;
    } else if (!held_kind && held_part == NONE && wires[s] != NONE) {
        wires[s] = NONE;
        msg(T_WIRE_OFF);
    } else {
        return;
    }
    board_recompile();
}

static void click_cell(void)
{
    static unsigned char i;
    if (held_part != NONE) {
        parts[held_part * 3u + 1u] = hit_c;
        parts[held_part * 3u + 2u] = hit_r;
        held_part = NONE;
        board_update();
    } else if (held_kind) {
        i = part_place(held_kind, hit_c, hit_r);
        if (i == NONE) {
            msg(T_FULL);
        } else if (!board_compile()) {
            part_remove(i);
            board_recompile();
            msg(T_TOO_MANY);
        } else {
            board_update();
        }
    }
}

static void click_part(unsigned char i)
{
    if (!held_kind && held_part == NONE) {
        held_part = i;
        held_src = NONE;
        erase_part(i);
        /* Keep the layout valid while the editor hides the part in hand. */
        msg(T_IN_HAND);
        board_update();
    } else {
        msg(T_OCCUPIED);
    }
}

/* Only the lab can request a chip slot for BURN or OPEN. */
#pragma code-name (push, "FRONTCODE")
static void __fastcall__ lab_slot(unsigned char c)
{
    if (mode == M_BURN) {
        mode = M_EDIT;
        if (!board_burn(c)) {
            msg(T_CHIP_MAX);
            return;
        }
        board_compile();
        board_palette();
        board_update();
        sfx(SFX_BURN);
        msg(board_saved() ? T_BURNED : T_BURNED_NS);
        return;
    }
    if (!chip_count[c]) {
        msg(T_CHIP_EMPTY);
        return;
    }
    mode = M_EDIT;
    memcpy(parts, chip_layout[c], sizeof parts);
    memcpy(wires, chip_layout[c] + sizeof parts, sizeof wires);
    held_kind = 0u;
    msg(T_OPENED);
    board_compile();
    board_draw();
}
#pragma code-name (pop)

static void click_palette(unsigned char h)
{
    static unsigned char c;
    if (held_part != NONE) {
        if (h != H_CHIP || (mode != M_BURN && mode != M_OPEN)) {
            part_remove(held_part);
            held_part = NONE;
            msg(T_THROWN);
            board_recompile();
            return;
        }
        /* The slot answers BURN/OPEN. Put the lifted part back first. */
        held_part = NONE;
        board_update();
    }
    held_src = NONE;
    if (h == H_GATE) {
        held_kind = hit_n;
        msg(T_G_PLACE);
        return;
    }
    c = hit_n;
    if (mode == M_BURN || mode == M_OPEN) {
        lab_slot(c);
        return;
    }
    if (!chip_count[c]) {
        msg(T_CHIP_EMPTY);
        return;
    }
    held_kind = K_CHIP0 + c;
    msg(T_G_PLACE);
}

void board_click(unsigned char x, unsigned char y)
{
    static unsigned char h;
    h = board_hit(x, y);
    switch (h) {
    case H_GATE: case H_CHIP: click_palette(h); break;
    case H_SOURCE: case H_PIN_OUT: click_source(hit_n); break;
    case H_SINK: case H_PIN_IN: click_sink(hit_n); break;
    case H_TOGGLE:
        /* Switches drive wires immediately. Gates still wait for STEP. */
        lab_inputs[hit_n] ^= 1u;
        values[hit_n] = lab_inputs[hit_n];
        board_refresh();
        break;
    case H_CELL: click_cell(); break;
    case H_PART: click_part(hit_n); break;
    }
}

/* ESC and older saves with a part left in hand both need a free cell. */
void __fastcall__ board_return_part(unsigned char i)
{
    static unsigned char c, r;
    parts[i * 3u + 1u] = NONE;
    for (r = 0u; r < ROWS; ++r)
        for (c = 0u; c < COLS; ++c)
            if (part_at(c, r) == NONE) {
                parts[i * 3u + 1u] = c;
                parts[i * 3u + 2u] = r;
                return;
            }
}

void board_drop(void)
{
    if (held_part != NONE) {
        board_return_part(held_part);
        held_part = NONE;
        board_update();
    }
    held_kind = 0u;
    held_src = NONE;
    mode = M_EDIT;
    msg(T_EMPTY_HANDS);
}

#pragma code-name (push, "FRONTCODE")
void board_clear_all(void)
{
    board_clear();
    held_kind = 0u; held_part = NONE; held_src = NONE;
    board_compile();
    board_draw();
}
#pragma code-name (pop)

/* Parts on the board (for the guidance line). */
unsigned char board_parts(void)
{
    static unsigned char i, n;
    for (i = 0u, n = 0u; i < PARTS; ++i) n += parts[i * 3u] != 0u;
    return n;
}
