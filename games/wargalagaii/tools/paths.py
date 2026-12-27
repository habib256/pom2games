#!/usr/bin/env python3
"""WARGALAGA II flight paths -> src/paths.inc.

Curves are drawn with a turtle in screen dots (x right, y down, heading in
degrees, 0 = right, 90 = down), sampled once per logic step and quantised
with the error carried over, so the sum of the steps lands where the curve
does. One step is one byte: high nibble dx in CELLS (two dots), low nibble
dy in rows, both signed 4-bit (-7..7). $80 ends a path. No trigonometry at
run time; a path flown on the right half is mirrored (dx negated).

Entry paths start at an absolute place (cell x, row y; rows 192-255 stand
for -64..-1, above the screen). Dive paths are relative: they start where
the alien sits in the formation, rising a little before they turn down.

    tools/paths.py            write src/paths.inc (if changed)
    tools/paths.py --check    fail if src/paths.inc is stale
"""
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1] / 'dev/tools'))
from fonts import write_if_changed  # noqa: E402
OUT = ROOT / 'src/paths.inc'
END = 0x80


def fly(start, heading, segments):
    """Segments: (steps, speed, turn degrees over the segment). -> dots."""
    x, y = start
    out = []
    for steps, speed, turn in segments:
        for _ in range(steps):
            heading += turn / steps
            x += speed * math.cos(math.radians(heading))
            y += speed * math.sin(math.radians(heading))
            out.append((x, y))
    return out


# Lot 10: the curves were drawn for the 280 dots of the whole screen; the
# field between the walls is 224 dots wide (model.FIELD_CELLS): x shrinks.
SX = 224 / 280


def quantise(start, points):
    """Dots -> step bytes; start is in dots too."""
    qx, qy = round(start[0] * SX / 2), round(start[1])
    steps = []
    for x, y in points:
        nx, ny = round(x * SX / 2), round(y)
        dx, dy = nx - qx, ny - qy
        assert -7 <= dx <= 7 and -7 <= dy <= 7, (dx, dy)
        steps.append((dx & 15) << 4 | (dy & 15))
        qx, qy = nx, ny
    assert END not in steps
    return steps


# Entry: from above the left third, down and to the right, one loop in the
# middle of the screen, then up towards the formation (homing finishes).
ENTRY_START = (40, -20)
ENTRY = fly(ENTRY_START, 75, [(26, 4, 0), (36, 4, -330), (10, 4, 0)])

# Two curved arcs per route. Keep the two mirrored leaders distinct even at
# a crossover: identical X and Y would XOR both silhouettes out of the picture.
def entrance(*arcs):
    points = []
    x, y = ENTRY_START
    for steps, x1, y1, x2, y2, x3, y3 in arcs:
        for i in range(1, steps + 1):
            t = i / steps
            u = 1 - t
            px = u**3*x + 3*u*u*t*x1 + 3*u*t*t*x2 + t**3*x3
            py = u**3*y + 3*u*u*t*y1 + 3*u*t*t*y2 + t**3*y3
            if round(px * SX / 2) == 52:
                px = 127.5 if px < 130 else 132.5
            points.append((px, py))
        x, y = x3, y3
    return points


ENTRIES = [
    # Cross like scissors, dive towards the shoulders and bank back in.
    entrance((27, 38, 38, 208, 55, 207, 100), (21, 206, 145, 95, 108, 90, 62)),
    # Two outward hooks, a low pass, then a nearly vertical climb.
    entrance((29, 0, 42, 23, 122, 70, 122), (18, 110, 122, 124, 80, 84, 48)),
    ENTRY,
    # A double crossing for the third squadron.
    entrance((24, 38, 38, 201, 12, 186, 73), (26, 179, 127, 35, 112, 47, 55)),
]
STAGE_ROUTES = (0, 3, 1, 0, 2, 1, 3, 2)


def entries():
    return [quantise(ENTRY_START, points) + [END] for points in ENTRIES]


def entry_index(level, wave):
    return (STAGE_ROUTES[level % 8] + wave) % 4

# Bonus levels (lot 6): the same way in, then out through the bottom (the
# alien never seats: it escapes when it leaves the screen).
FLYPAST = fly(ENTRY_START, 75, [(26, 4, 0), (36, 4, -330), (44, 4, 0)])

DIVE_START = (0, 0)
SLOTS = 4                        # dives a level draws from (logic.s dive)
DIVE_DROP = 176                  # rows that take the top seat (row 20) off the screen
TURN = (10, 3, -180)             # up, outwards and down again: every dive's take-off
# Slot 0, on every level: loop dive, turn outwards and down, drift back to
# the middle.
DIVE_LOOP = [(12, 3, -180), (20, 4, -20), (40, 4, 0)]
# Lot 16: the library a pack's three other dives come from (aux memory,
# loaded by logic.s flight_load between two levels). Positive turns go
# outwards (left for the left half), negative ones to the middle.
LIBRARY = [
    ('oval', [TURN, (14, 4, 0), (12, 4, -180), (5, 4, 0), (12, 4, -180), (50, 4, 0)]),
    ('zigzag', [TURN, (4, 4, 25)] + [(8, 4, -50 * (-1) ** k) for k in range(8)]),
    ('diagonal', [TURN, (8, 4, -30), (24, 4, 0), (10, 4, 70), (30, 4, 0)]),
    ('low loop', [TURN, (16, 4, 0), (30, 4, -360), (30, 4, 0)]),
    ('stoop', [(10, 2, -180), (8, 2, 0), (40, 5, 0)]),
    ('snake', [TURN, (6, 4, -65), (14, 4, 130), (14, 4, -130), (14, 4, 130), (7, 4, -65), (20, 4, 0)]),
    ('stairs', [TURN, (6, 4, 0), (4, 4, -90), (7, 4, 0), (4, 4, 90), (8, 4, 0), (4, 4, -90), (7, 4, 0),
                (4, 4, 90), (40, 4, 0)]),
    ('sweep', [TURN, (17, 4, 0), (8, 4, -80), (12, 4, 0), (8, 4, 80), (40, 4, 0)]),
    ('corkscrew', [TURN, (5, 4, 0), (15, 4, -360), (12, 4, 0), (15, 4, 360), (40, 4, 0)]),
    ('hook', [(10, 3, 180), (12, 4, 55), (6, 4, 0), (12, 4, -100), (40, 4, 45)]),
]


def off_screen(steps):
    """Up to the step that has left the screen from any seat: the rest is never flown."""
    drop = 0
    for k, b in enumerate(steps):
        drop += decode(b)[1]
        if drop >= DIVE_DROP:
            return steps[:k + 1]
    raise AssertionError(f'dive too short: {drop} rows')


def dive(segments):
    return off_screen(quantise(DIVE_START, fly(DIVE_START, -90, segments))) + [END]


LAST_SET = {4, 5, 9}             # stoop, snake, hook


def flights():
    """Each pack's library dives (b, c, (b + c) mod 10): 25 different sets,
    at least two dives new after each pack; the first pack flies the three
    classics, the last one the shortest dives: its sky is the fullest, and a
    long dive keeps more ships up (late frames, test_long.py)."""
    n = len(LIBRARY)
    used, sets, last = [0] * n, [], ()
    for pack in range(25):
        best = None
        for b in range(1, n):
            for c in range(b + 1, n):
                s = {b, c, (b + c) % n}
                if len(s) < 3 or s in [x[1] for x in sets] or len(s & set(last)) > 1:
                    continue
                key = (max(used[k] for k in s), sum(used[k] for k in s), b, c)
                if pack == 0 and s != {1, 2, 3} or (pack == 24) != (s == LAST_SET):
                    continue
                if best is None or key < best[0]:
                    best = key, (b, c), s
        assert best, pack
        _, pair, last = best
        for k in last:
            used[k] += 1
        sets.append((pair, last))
    return [pair for pair, _ in sets]


def data():
    entry = quantise(ENTRY_START, ENTRY) + [END]
    dives = [dive(DIVE_LOOP)] + [dive(d) for _, d in LIBRARY]
    start = (round(ENTRY_START[0] * SX / 2), round(ENTRY_START[1]) & 0xFF)
    return start, entry, dives


FLIGHTS = flights()


def level_dives(level):
    """Indexes into data()'s dives of a level's four slots."""
    b, c = FLIGHTS[level // 4]
    return 0, 1 + b, 1 + c, 1 + (b + c) % len(LIBRARY)


def flypast():
    return quantise(ENTRY_START, FLYPAST) + [END]


def decode(byte):
    dx, dy = byte >> 4, byte & 15
    return dx - 16 if dx > 7 else dx, dy - 16 if dy > 7 else dy


def emit():
    start, entry, dives = data()
    slot = max(len(d) for d in dives[1:])
    out = ['; Generated by tools/paths.py -- do not edit.',
           f'ENTRY_X0 = {start[0]}',
           f'ENTRY_Y0 = {start[1]}',
           f'NDIVES = {SLOTS}',
           f'FLY_SLOT = {slot}               ; bytes a slot, NLIBRARY dives in aux',
           f'NLIBRARY = {len(LIBRARY)}',
           'entry_lo: .lobytes ' + ','.join(f'entry{k}' for k in range(4)),
           'entry_hi: .hibytes ' + ','.join(f'entry{k}' for k in range(4)),
           'stage_routes: .byte ' + ','.join(map(str, STAGE_ROUTES)),
           'flib_lo: .lobytes ' + ','.join(f'fly{k}' for k in range(len(LIBRARY))),
           'flib_hi: .hibytes ' + ','.join(f'fly{k}' for k in range(len(LIBRARY))),
           '.pushseg', '.segment "FLIGHTS"      ; aux memory: logic.s flight_load']
    for k, steps in enumerate(dives[1:]):
        out.append(f'fly{k}:    ; {LIBRARY[k][0]}')
        for i in range(0, len(steps), 16):
            out.append('        .byte ' + ','.join(f'${b:02X}' for b in steps[i:i + 16]))
    out += ['.segment "FLIGHT"',
            'dive_lo: .lobytes ' + ','.join(f'dive{k}' for k in range(SLOTS)),
            'dive_hi: .hibytes ' + ','.join(f'dive{k}' for k in range(SLOTS)), 'dive0:']
    for i in range(0, len(dives[0]), 16):
        out.append('        .byte ' + ','.join(f'${b:02X}' for b in dives[0][i:i + 16]))
    for k in range(1, SLOTS):
        if k == SLOTS - 1:
            out.append('.popseg')    # last slot in main: $0200 is full
        out.append(f'dive{k}: .res FLY_SLOT')
    for name, steps in [('flypast', flypast())] + [(f'entry{k}', d) for k, d in enumerate(entries())]:
        if name == 'entry2':
            out.append('entry:')    # legacy default pointer for cleared state
        out.append(f'{name}:')
        for i in range(0, len(steps), 16):
            out.append('        .byte ' + ','.join(f'${b:02X}' for b in steps[i:i + 16]))
    return '\n'.join(out) + '\n'


def main():
    _, entry, dives = data()
    for points in ENTRIES:
        assert all(0 <= x <= 266 and -20 <= y < 160 for x, y in points)
        assert all(round(x * SX / 2) != 52 for x, _ in points), 'mirrored sprites cancel at centre'
        assert len(points) < 256
    for d in dives:                        # a dive must leave the screen
        assert sum(decode(b)[1] for b in d[:-1]) >= 192 - 20, 'dive too short'
        rise = min(0, min(sum(decode(b)[1] for b in d[:k]) for k in range(len(d))))
        assert rise > -16, 'a dive may not climb above the HUD into rows 192+'
    text = emit()
    if '--check' in sys.argv:
        if OUT.read_text() != text:
            sys.exit(f'{OUT} is stale: run tools/paths.py')
        return
    write_if_changed(OUT, text)


if __name__ == '__main__':
    main()
