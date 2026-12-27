#!/usr/bin/env python3
"""WARGALAGA II sprites -> src/sprites.inc (HGR, 7 pre-shifts, black background).

A drawing is a grid of CELLS, two HGR dots wide. A sprite moves by whole
cells (2 dots), so its left dot always sits on an even screen column:

    .  black            W  both dots: white
    L  left dot only    R  right dot only
    X  the tint's dot (aliens): L or R, chosen by the tint

With palette bit 0 the left dot shows violet and the right one green; with
bit 7 set, blue and orange (one palette per sprite: one byte cannot mix
them). Alien tints: 0 violet, 1 green, 2 blue, 3 orange.

Seven shifts (cell x mod 7) cover a 14-dot group of two bytes; each shift is
stored with the same byte width, starting at byte (2*shift)//7 of the group,
rows top to bottom, bytes left to right. Aliens have two animation frames:
the table for shift s and frame f is entry 2*s+f.

    tools/sprites.py            write src/sprites.inc (if changed)
    tools/sprites.py --check    fail if src/sprites.inc is stale
    tools/sprites.py --png F    preview sheet of every drawing and tint
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1] / 'dev/tools'))
import apple2img
import fleet
from fleet import SMALL, BIG
import fonts
from fonts import write_if_changed
OUT = ROOT / 'src/sprites.inc'
FIELD_COL = 4                   # model.FIELD_COL: the left wall's bytes

# Hand-pixelled from art/fleet.png at the final HGR cell size. Keep the
# wing notches and engine tips within the tested BOMB_HULL columns.
SPRITES = {
    'ship': (1, [
        '...W...',
        '...W...',
        '..WWW..',
        '..WLL..',
        'W.LLL.W',
        'L.LLL.L',
        'LWWLWWL',
        'WWLWLWW',
        'W.R.R.W',
        '..R.R..',
    ]),
    # Keep the white fuselage visible inside a green arc while protected.
    'guard': (0, [
        '..RWR..',
        '.R.W.R.',
        'R.WWW.R',
        'R.WLL.R',
        'R.LLL.R',
        'R.LLL.R',
        'RWWLWWR',
        'RW.W.WR',
        '.RW.WR.',
        '..R.R..',
    ]),
    'shot': (0, [               # one byte wide: see ONE_BYTE
        'W',
        'W',
        'W',
        'W',
        'W',
        'W',
    ]),
    'ufo': fleet.UFO,
    'bomb': (0, ['L', 'W', 'W', 'W']),  # actual one-byte masks in bomb_rows
}


# Lot 15: a drawing per ship (model.SHIPS' order; the first is 'ship'), all
# filling BOMB_HULL. The guard's arc goes round the same fuselage.
SHIPS = [SPRITES['ship'][1], [      # WASP: a swept orange dart
    '...R...',
    '...W...',
    '..RWR..',
    '..WWW..',
    '..RRR..',
    '..WWW..',
    '.RRRRR.',
    'RRWWWRR',
    'R.R.R.R',
    '..L.L..',
], [                                # BULL: a broad blue hull between two guns
    '...L...',
    'W..L..W',
    'W.WWW.W',
    'L.LWL.L',
    'L.LWL.L',
    'L.WLW.L',
    'LWLLLWL',
    'LWWWWWL',
    'W.L.L.W',
    '..R.R..',
], [                                # MYSTIC: a white crescent, an orange eye
    '...R...',
    '...W...',
    '..WRW..',
    '..RRR..',
    'R.WRW.R',
    'W.LLL.W',
    'WWLLLWW',
    '.WWWWW.',
    '..W.W..',
    '..L.L..',
]]
GUARD_ARC = ['..R.R..', '.R...R.', *['R.....R'] * 6, '.R...R.', '..R.R..']


def ship_guard(k):
    """Ship k inside the arc (palette 0: its orange dots turn violet)."""
    if not k:
        return SPRITES['guard'][1]
    return [''.join(a if a != '.' else c.replace('R', 'L') if 0 < x < 6 else '.'
                    for x, (a, c) in enumerate(zip(arc, row))) for arc, row in zip(GUARD_ARC, SHIPS[k])]


def ship_shapes(k):
    """-> the 7 shifts of ship k, those of its guard."""
    return (shifted(SHIPS[k], SPRITES['ship'][0])[1], shifted(ship_guard(k), SPRITES['guard'][0])[1])


def ships_image():
    """WG2.AUX: shift 0 of each ship, then of its guard, 30 bytes each. The
    65C02 builds the other shifts (combat.s, ship_load)."""
    return bytes(b for k in range(len(SHIPS)) for shapes in ship_shapes(k) for row in shapes[0] for b in row)


def bomb_rows(shift, kind=0, pulse=False):
    """Single HGR byte per row. The collision cell stays on the nose."""
    tip = min(5, 2 * shift % 7)
    body = 15 << max(0, min(3, tip - 1))
    if kind == 1:  # aimed: isolated odd dots in palette 1 are orange
        dot = 2 * shift % 7
        orange = dot + 1 if dot < 6 else 5
        head = 1 << orange
        shoulder = head | (head >> 2) | ((head << 2) & 127)
        if pulse:
            shoulder |= (head >> 4) | ((head << 4) & 127)
        return [[128 | (shoulder if pulse else head)], [128 | shoulder],
                [128 | shoulder], [128 | head]]
    if kind == 2:  # barrage: broad white cap and a staggered fork
        start = int(tip >= 3)
        trail = (0b100001 if pulse else 0b001100) << start
        return [[trail], [63 << start], [63 << start], [body]]
    return [[3 << tip], [body], [body], [3 << tip]]


def ray_flare(shift):
    """The upper half of the luminous eight-row opening, two bytes wide."""
    return [[(v << (2 * shift % 7)) >> bit & 127 for bit in (0, 7)]
            for v in (0x18, 0x3c, 0x7e, 0xff)]


# Alien: white flash, expanding orange shock front, scattered hot fragments.
BOOM = (1, [
    '...W...', '.R.W.R.', '..WWW..', 'RWWWWWR',
    '.WWWWW.', '..WWW..', '.R.W.R.', '...W...',
], [
    '...R...', '.RWWWR.', '.W...W.', 'RW...WR',
    'RW...WR', '.W...W.', '.RWWWR.', '...R...',
], [
    'R...W..', '..R...R', '.....R.', 'W......',
    '......W', '.R.....', 'R...R..', '..W...R',
])
SHIPBOOM = (1, [
    '...W...', 'R..W..R', '.RWWWR.', 'WWWWWWW', '.WWWWW.',
    '.WWWWW.', 'WWWWWWW', '.RWWWR.', 'R..W..R', '...W...',
], [
    '.W...R.', '...R...', 'R....WW', '..R....', 'W..R...',
    '.....RW', '.R.....', 'WW..R..', '...R...', 'R.....W',
])

# The Meteor Storm rock (lot 8): a small alien's size and table, tumbling
# (two frames), in tint ROCK_TINT; WG2.AUX after the big aliens, copied to
# cur_alien for the storm.
ROCK = ([
    '.WWWX..',
    'WWXWWX.',
    'WWWWWXX',
    'XWWWXWX',
    'WWXWWWX',
    'XWWWWX.',
    '.XXXX..',
    '.......',
], [
    '.XWWW..',
    'XWWWXW.',
    'WWXWWWX',
    'WWWWWXX',
    'XWWXWWX',
    'XXWWWX.',
    '.XXXX..',
    '.......',
])
ROCK_TINT = 3
# Lot 11, Warblade's rocks of every size: a small one in the same box
# (cur_alien2: its drawing inside cells 1-5, rows 1-6, the hit box) and a
# big one in a big alien's (cur_big, two-tone), WG2.AUX after the boss.
SMALL_ROCK = ([
    '.......',
    '..WWX..',
    '.WWXWW.',
    '.XWWWX.',
    '.WWXWW.',
    '..XWX..',
    '.......',
    '.......',
], [
    '.......',
    '..XWW..',
    '.WWWXW.',
    '.WXWWW.',
    '.XWWWX.',
    '..WWX..',
    '.......',
    '.......',
])
BIG_ROCK = ([
    '...WWWX...',
    '..WWXWWWX.',
    '.WWWWWXWWX',
    'WWXWWWWWWX',
    'WWWWYYWWXX',
    'XWWWYYWWWX',
    'WWWWWWWXWX',
    'WXWWWWWWWX',
    'WWWWWXWWYX',
    'XWWYWWWWWX',
    'WWWYYWWXWX',
    '.WWWWWWWXX',
    '.XWWXWWWX.',
    '..XWWWWX..',
    '...XXXX...',
    '..........',
], [
    '...XWWW...',
    '.XWWWXWW..',
    'XWWXWWWWW.',
    'XWWWWWWXWW',
    'XXWWYYWWWW',
    'XWWWYYWWWX',
    'XWXWWWWWWW',
    'XWWWWWWWXW',
    'XYWWXWWWWW',
    'XWWWWWYWWX',
    'XWXWWYYWWW',
    'XXWWWWWWW.',
    '.XWWWXWWX.',
    '..XWWWWX..',
    '...XXXX...',
    '..........',
])

# Clipped to the shift's start byte (a shot is one byte wide, so at shift 3
# only its left dot shows): half the cost of a two-byte sprite.
ONE_BYTE = {'shot', 'bomb'}

TINTS = ((0, 'L'), (0, 'R'), (1, 'L'), (1, 'R'))   # violet, green, blue, orange

GUN_ROWS = len(fleet.PODS.split())
BOSS_HEIGHT = len(fleet.BOSSES[0][1])
BOSS_WIDTH = len(fleet.BOSSES[0][1][0])

# Items from art/loot.png. Native 7 x 13 drawings use the same order as
# model.KINDS. Each line is a pair of HGR bytes. A ribbon can therefore
# have a different palette from the gold below it, with no runtime work.
# X is the item's colour, W a white highlight, . an unlit cell.
ICON_H = 13
COLOURS = {'violet': (0, 'L'), 'green': (0, 'R'), 'blue': (1, 'L'), 'orange': (1, 'R')}
FONT5 = {               # 5 cells x 7 rows, strokes one cell (2 dots) wide
    'S': ['.WWWW', 'W....', 'W....', '.WWW.', '....W', '....W', 'WWWW.'],
    'B': ['WWWW.', 'W...W', 'W...W', 'WWWW.', 'W...W', 'W...W', 'WWWW.'],
    'T': ['WWWWW', '..W..', '..W..', '..W..', '..W..', '..W..', '..W..'],
    'E': ['WWWWW', 'W....', 'W....', 'WWWW.', 'W....', 'W....', 'WWWWW'],
    'X': ['W...W', 'W...W', '.W.W.', '..W..', '.W.W.', 'W...W', 'W...W'],
    'R': ['WWWW.', 'W...W', 'W...W', 'WWWW.', 'W.W..', 'W..W.', 'W...W'],
    'A': ['.WWW.', 'W...W', 'W...W', 'WWWWW', 'W...W', 'W...W', 'W...W'],
    '2': ['.WWW.', 'W...W', '....W', '..WW.', '.W...', 'W....', 'WWWWW'],
    '5': ['WWWWW', 'W....', 'WWWW.', '....W', '....W', 'W...W', '.WWW.'],
}
DIGIT3 = {              # 3 cells x 5 rows, cut out of a medal
    '1': ['.W.', 'WW.', '.W.', '.W.', 'WWW'], '2': ['WWW', '..W', 'WWW', 'W..', 'WWW'],
    '3': ['WWW', '..W', '.WW', '..W', 'WWW'], '4': ['W.W', 'W.W', 'WWW', '..W', '..W'],
    '5': ['WWW', 'W..', 'WWW', '..W', 'WWW'], '6': ['WWW', 'W..', 'WWW', 'W.W', 'WWW'],
}
DOLLAR = ['.W.', 'WWW', 'W..', 'WWW', '..W', 'WWW', '.W.']
DIGIT3['0'] = ['WWW', 'W.W', 'W.W', 'W.W', 'WWW']
DIGIT3['K'] = ['W.W', 'WW.', 'W..', 'WW.', 'W.W']


def stamp(shape, glyph, top, ink='.'):
    """Carve a centred glyph or light it against a hollow field."""
    out = list(shape)
    for y, line in enumerate(glyph, top):
        left = (7 - len(line)) // 2
        row = list(out[y])
        for x, bit in enumerate(line, left):
            if bit == 'W':
                row[x] = ink
        out[y] = ''.join(row)
    return out


COIN = ['..XXX..', '.WWXXX.', 'XWXXXXX'] + ['XXXXXXX'] * 7 + ['XXXXXWX', '.XXXWX.', '..XXX..']
CELL = ['..XWX..', '.XWWWX.', '.......'] + ['XXXXXXX'] * 7 + ['.......', '.XWWWX.', '..XXX..']
BADGE = ['.......', '.WXXXX.', 'X.....X'] + ['X.....X'] * 7 + ['X.....X', '.XXXXW.', '.......']
GEM = ['..XXX..', '.WWXXX.', 'XWXXXXX', 'XXXXXXX', 'WXXXXXW', 'XXXXXXX',
       '.XXXXX.', '.XXXXX.', '.XXXXX.', '.XXXXX.', '..XXX..', '...X...', '.......']


def weapon(lines):
    # The unlit centre isolates the missile count from the purple wings.
    rim = ['.......', '.WXXXX.', 'X.....X', 'X.....X', 'X.....X', 'X.....X',
           'X.....X', 'X.....X', 'X.....X', '.X...X.', '..X.X..', '...X...', '.......']
    return stamp(rim, lines, 2, 'W')


def medal(digit):
    body = ['XW...WX', '.XW.WX.', '..XWX..', '...X...', '..XXX..', '.WXXXX.',
            'XWXXXXX', 'XXXXXXX', 'XXXXXXX', 'XXXXXXX', 'XXXXXXX', '.XXXXX.', '..XXX..']
    return stamp(body, DIGIT3[digit], 6)


def chip(top):
    # Stack the value over K. In 10K the leading 1 takes only one cell.
    rim = ['..XWX..', '.WWWWW.', 'XWWWWWX', 'WWWWWWW', 'XWWWWWX', '.WWWWW.',
           'XWXXXWX', '.WWWWW.', 'XWWWWWX', 'WWWWWWW', 'XWWWWWX', '.WWWWW.', '..XWX..']
    value = DIGIT3[top] if len(top) == 1 else ['W.' + row for row in DIGIT3['0']]
    return stamp(stamp(rim, value, 1), DIGIT3['K'], 7)


ICON_SHAPES = [
    *((colour, stamp(COIN, DOLLAR, 3)) for colour in ('green', 'orange', 'blue', 'violet')),
    *(('blue', stamp(CELL, FONT5[ch], 3)) for ch in 'SBT'),
    ('violet', weapon(['..W..', '..W..', '..W..', '..W..', '.WWW.', '..W..', '.....', '..W..'])),
    ('violet', weapon(['.W.W.', '.W.W.', '.W.W.', '.W.W.', '.W.W.', '.W.W.', '.....', '.W.W.'])),
    ('violet', weapon(['..W..', '..W..', 'W.W.W', 'W.W.W', 'W.W.W', 'W.W.W', '.....', '..W..'])),
    ('violet', weapon(['..W..', '.....', 'W...W', '..W..', '.....', 'W...W', '..W..'])),
    ('blue', [  # armour
        '.......', 'WWXXXXX', 'XWXXXXX', 'XXX.XXX', 'XXX.XXX', 'X.....X', 'XXX.XXX',
        'XXX.XXX', '.XXXXX.', '.XXXWX.', '..XWX..', '...X...', '.......']),
    ('orange', [  # life
        '.......', '.......', '.XX.XX.', 'XWWXXWX', 'XWXXXXX', 'XXXXXXX', 'XXXXXXX',
        '.XXXXX.', '.XXXXX.', '..XXX..', '...X...', '.......', '.......']),
    ('white', [
        '.......', '..WWW..', '.WWWWW.', 'WWWWWWW', 'WWWWWWW', 'W..W..W', 'W..W..W',
        'WW...WW', '.WW.WW.', '.WWWWW.', '.W.W.W.', '.W.W.W.', '.......']),
    *(('green', stamp(BADGE, FONT5[ch], 3, 'W')) for ch in 'EXTRA'),
    *(('orange', stamp(GEM, DIGIT3[ch], 4)) for ch in '25'),
    ('green', [  # force field
        '..XXX..', '.W...X.', 'X.....X', 'X..W..X', 'X..W..X', 'X.W.W.X', 'X.WWW.X',
        'XWW.WWX', 'X.....X', '.X...W.', '..XXX..', '.......', '.......']),
    ('blue', [
        '...W...', '.X.W.X.', '..WWW..', 'W..W..W', 'WW.W.WW', '..WWW..', 'XWW.WWX',
        '..WWW..', 'WW.W.WW', 'W..W..W', '..WWW..', '.X.W.X.', '...W...']),
    *(('orange', medal(str(i + 1))) for i in range(6)),
    ('violet', [  # cursed medal
        'XW...WX', '.XW.WX.', '..X.X..', '...X...', '..XXX..', '.X...X.', 'X.....X',
        'XW...WX', 'X.X.X.X', 'X.....X', 'X.....X', '.X...X.', '..XXX..']),
    ('orange', [  # meteor
        '......X', '....X.X', '...X.WX', '...XWX.', '.XWWXX.', '.XXXX.X', 'XWX.XX.',
        'XWXXXX.', 'XX.X.X.', 'XXXXX..', '.XXX...', '.......', '.......']),
    ('green', [
        '.XXXXX.', 'XWWXXXX', 'XW...XX', 'X.XXX.X', 'XXXXX.X', 'XXXX.XX', 'XXX.XXX',
        'XXX.XXX', 'XXXXXXX', 'XXX.XXX', 'XXXXXWX', '.XXXXX.', '.......']),
    ('blue', chip('1')), ('violet', chip('5')), ('orange', chip('10')),
]
RIBBONS = ('blue', 'green', 'violet', 'blue', 'green', 'violet')


def icon_lines(k):
    colour, rows = ICON_SHAPES[k]
    assert len(rows) == ICON_H and all(len(r) == 7 for r in rows), k
    for y, r in enumerate(rows):
        tint = RIBBONS[k - 23] if 23 <= k <= 28 and y < 3 else colour
        palette, side = COLOURS.get(tint, (0, 'L'))
        yield palette, r.replace('X', side)


def icon_bytes(k):
    """Icon k (model.KINDS order): ICON_H rows of 2 bytes."""
    out = []
    for palette, row in icon_lines(k):
        line = dots(row)
        out.append([palette << 7 | sum(line[7 * b + i] << i for i in range(7)) if any(line[7 * b:7 * b + 7])
                    else 0 for b in range(2)])
    return out


# The game links one small design and tint for now (lot 6: packs in aux RAM).
GAME_SMALL = (0, 0)


def alien_shapes(design, tint):
    """The 14 entries (shift*2 + frame) of a small alien, rows of bytes."""
    _, a, b = SMALL[design]
    frames = [shifted(tinted(f, tint), TINTS[tint][0])[1] for f in (a, b)]
    # A palette bit alone would flip the colours underneath a transparent
    # wing. Zero also lets the EOR renderer skip that byte entirely.
    return [[[b if b & 0x7F else 0 for b in row] for row in frames[f][s]]
            for s in range(7) for f in range(2)]


def combo_table(combo):
    """Bytes of design combo // 4, tint combo % 4, entry after entry."""
    return bytes(b for entry in alien_shapes(combo // 4, combo % 4) for row in entry for b in row)


def rock_shapes():
    """The 14 entries (shift*2 + frame) of the rock."""
    frames = [shifted(tinted(f, ROCK_TINT), TINTS[ROCK_TINT][0])[1] for f in ROCK]
    return [frames[f][s] for s in range(7) for f in range(2)]


def small_rock_shapes():
    frames = [shifted(tinted(f, ROCK_TINT), TINTS[ROCK_TINT][0])[1] for f in SMALL_ROCK]
    return [frames[f][s] for s in range(7) for f in range(2)]


def big_rock_shapes():
    frames = [shifted(tinted(f, ROCK_TINT), TINTS[ROCK_TINT][0])[1] for f in BIG_ROCK]
    return [frames[f][s] for s in range(7) for f in range(2)]


def storm_image():
    """WG2.AUX after the boss (lot 11): the small rock's table, the big one's."""
    return bytes(b for shapes in (small_rock_shapes(), big_rock_shapes())
                 for entry in shapes for row in entry for b in row)


def big_shapes(design, tint):
    """The 14 entries (shift*2 + frame) of a big alien (10 cells, 4 bytes)."""
    _, a, b = BIG[design]
    frames = [shifted(tinted(f, tint), TINTS[tint][0])[1] for f in (a, b)]
    return [frames[f][s] for s in range(7) for f in range(2)]


def boss_drawings():
    """The same native drawings on the title and in all four fights."""
    return [(TINTS[t][0], tinted(rows, t)) for t, rows in fleet.BOSSES]


def boss_shapes(quarter):
    """-> (bytes a row, the 7 shifts' rows of bytes) of the boss with an
    empty cell on each side: drawn with STA at cell x - 1, it wipes where
    it was a cell away (render.s boss_draw)."""
    palette, rows = boss_drawings()[quarter]
    drawing = ['.' + r + '.' for r in rows]
    nb = max((2 * s % 7 + 2 * len(drawing[0]) + 6) // 7 for s in range(7))
    shapes = shifted(drawing, palette, nb)[1]
    # (a byte without a dot: 0, not the palette bit alone, which its STA
    # would leave behind as a non-black byte: no star there)
    return nb, [[[b if b & 0x7F else 0 for b in row] for row in shape] for shape in shapes]


def boss_image():
    """One unshifted boss per 256-byte page. The 65C02 builds the other shifts."""
    return b''.join(bytes(b for row in boss_shapes(q)[1][0] for b in row).ljust(256, b'\0')
                    for q in range(4))


def big_table(combo):
    return bytes(b for entry in big_shapes(combo // 4, combo % 4) for row in entry for b in row)


def aux_image():
    """WG2.AUX: the 24 small tables, the 8 big ones, then the rock."""
    return b''.join(combo_table(c) for c in range(len(SMALL) * len(TINTS))) + \
        b''.join(big_table(c) for c in range(len(BIG) * len(TINTS))) + \
        bytes(b for entry in rock_shapes() for row in entry for b in row)


def tinted(drawing, tint):
    """X -> the tint's dot; Y -> the palette's other dot."""
    side = TINTS[tint][1]
    other = {'L': 'R', 'R': 'L'}[side]
    return [r.replace('X', side).replace('Y', other) for r in drawing]


def dots(row):
    """Cell string -> list of dots (0/1), two per cell."""
    out = []
    for c in row:
        out += {'.': (0, 0), 'W': (1, 1), 'L': (1, 0), 'R': (0, 1)}[c]
    return out


def shifted(drawing, palette, nbytes=None):
    """-> (byte width, [7 lists of rows of bytes])."""
    assert all(len(r) == len(drawing[0]) for r in drawing)
    # Shift s starts at dot 2*s % 7; one byte: a dot left rather than cut
    # (fit), shots and bombs stay white.
    ph = apple2img.preshift7([dots(r) for r in drawing], 2 * len(drawing[0]), nbytes, palette,
                             step=2, fit=nbytes == 1)
    return len(ph[0][0]), ph


def table(out, name, frames, palette):
    """Shift-major tables: entry 2*s+f (or s with one frame)."""
    shapes = [shifted(f, palette, 1 if name in ONE_BYTE else None) for f in frames]
    nbytes = shapes[0][0]
    entries = [(s, f) for s in range(7) for f in range(len(frames))]
    labels = [f'{name}_s{s}' + (f'f{f}' if len(frames) > 1 else '') for s, f in entries]
    up = name.upper()
    out.append(f'{up}_W = {nbytes}              ; bytes per row')
    out.append(f'{up}_H = {len(frames[0])}')
    out.append(f'{up}_CELLS = {len(frames[0][0])}')
    if name in ONE_BYTE:
        if name == 'bomb':
            frames = [(0, False), (1, False), (1, True), (2, False), (2, True)]
            for r in (0, 1, 3):
                out.append(f'bomb_row{r}:')
                for kind, pulse in frames:
                    out.append('        .byte ' + ','.join(
                        f'${bomb_rows(s, kind, pulse)[r][0]:02X}' for s in range(7)))
            out.append('ray_flare:')
            for s in range(7):
                out.append('        .byte ' + ','.join(str(b) for row in ray_flare(s) for b in row))
        else:
            out.append('shot_pat: .byte ' + ','.join(f'${shapes[0][1][s][0][0]:02X}' for s in range(7)))
        return  # the unrolled column blitters use masks, no sprite pointers
    out.append(f'{name}_lo: .lobytes ' + ','.join(labels))
    out.append(f'{name}_hi: .hibytes ' + ','.join(labels))
    for (s, f), label in zip(entries, labels):
        out.append(f'{label}:')
        for row in shapes[f][1][s]:
            out.append('        .byte ' + ','.join(f'${b:02X}' for b in row))


def emit():
    out = ['; Generated by tools/sprites.py -- do not edit.']
    out.append('; cell x (0..111, two dots each, cell 0 at byte FIELD_COL: lot 10) -> byte column of the shift start, shift')
    out.append('cell_byte:')
    for i in range(0, 112, 14):
        out.append('        .byte ' + ','.join(str(FIELD_COL + 2 * (c // 7) + (2 * (c % 7) >= 7)) for c in range(i, i + 14)))
    out.append('cell_shift:')
    for i in range(0, 112, 14):
        out.append('        .byte ' + ','.join(str(c % 7) for c in range(i, i + 14)))
    for name, (palette, drawing) in SPRITES.items():
        table(out, name, [drawing], palette)
    # Small aliens: every design x tint in WG2.AUX (aux memory); the game
    # copies the current pack's table to cur_alien (lot 6).
    out.append(f'ALIEN_W = {ALIEN_BYTES}              ; bytes per row')
    out.append(f'ALIEN_H = {len(SMALL[0][1])}')
    out.append(f'ALIEN_CELLS = {len(SMALL[0][1][0])}')
    out.append(f'ALIEN_TABLE = {ALIEN_TABLE}          ; bytes: 7 shifts x 2 frames x rows x width')
    out.append(f'NCOMBOS = {len(SMALL) * len(TINTS)}')
    out.append('AUX_BASE = $0800              ; aux memory: WG2.AUX (combat.s first, the PT3 score at $1000)')
    out.append('AUX_PACKS = $3000             ; the alien packs (2026-10-30: were at $2000)')
    out.append(f'BIG_W = {BIG_BYTES}')
    out.append(f'BIG_TABLE = {BIG_TABLE}')
    out.append(f'NBIG = {len(BIG) * len(TINTS)}')
    out.append(f'AUX_BIG = AUX_PACKS + {ALIEN_TABLE * len(SMALL) * len(TINTS)}')
    entry = BIG_TABLE // 14
    out.append('big_lo: .lobytes ' + ','.join(f'cur_big+{entry * e}' for e in range(14)))
    out.append('big_hi: .hibytes ' + ','.join(f'cur_big+{entry * e}' for e in range(14)))
    out.append(f'AUX_ROCK = AUX_BIG + {BIG_TABLE * len(BIG) * len(TINTS)}')
    out.append(f'AUX_SIZE = {len(aux_image())}')
    table(out, 'boom', list(BOOM[1:]), BOOM[0])
    # boss_check builds the seven shifts from one copy in WG2.AUX.
    nb = (2 * (BOSS_WIDTH + 2) + 6 + 6) // 7
    size = nb * BOSS_HEIGHT
    out.append(f'BOSS_W = {nb}')
    out.append(f'BOSS_H = {BOSS_HEIGHT}')
    out.append(f'GUN_ROWS = {GUN_ROWS}')
    out.append(f'BOSS_CELLS = {BOSS_WIDTH}')
    out.append(f'BOSS_SHIFT = {size}             ; bytes a shift')
    places = [f'iobuf+{size * k}' for k in range(4)] + [f'cur_big+{size * k}' for k in range(3)]
    out.append('boss_lo: .lobytes ' + ','.join(places))
    out.append('boss_hi: .hibytes ' + ','.join(places))
    out.append(f'.assert 4 * BOSS_SHIFT <= 1024 && 3 * BOSS_SHIFT <= BIG_TABLE, error, "the boss\'s shifts"')
    table(out, 'shipboom', list(SHIPBOOM[1:]), SHIPBOOM[0])
    # Flying things share one pointer table: alien entries, then explosion
    # entries (render.s keeps the entry it drew, to EOR it away).
    out.append(f'; objects: {2 * ICON_H} bytes each (2 a row), in model.KINDS order')
    out.append(f'NKINDS = {len(ICON_SHAPES)}')
    out.append(f'ICON_H = {ICON_H}')
    out.append('.pushseg')
    out.append('.segment "HIDATA"                ; resident at $1C40 (game.cfg)')
    out.append('icons:')
    for k in range(len(ICON_SHAPES)):
        out.append('        .byte ' + ','.join(f'${b:02X}' for row in icon_bytes(k) for b in row)
                   + f'   ; {ICON_SHAPES[k][0]}')
    out.append('.popseg')
    out.append('icon_lo: .lobytes ' + ','.join(f'icons+{2 * ICON_H * k}' for k in range(len(ICON_SHAPES))))
    out.append('icon_hi: .hibytes ' + ','.join(f'icons+{2 * ICON_H * k}' for k in range(len(ICON_SHAPES))))
    out.append('BOOM_ENTRY = 14')
    entry = ALIEN_TABLE // 14
    # (lot 10b: then the second species' entries, from DESIGN2 = 28)
    fly = ([f'cur_alien+{entry * e}' for e in range(14)] + [f'boom_s{s}f{f}' for s in range(7) for f in range(2)]
           + [f'cur_alien2+{entry * e}' for e in range(14)]
           + [f'boom_s{s}f2' for s in range(7) for _ in range(2)])
    out.append('fly_lo: .lobytes ' + ','.join(fly))
    out.append('fly_hi: .hibytes ' + ','.join(fly))
    return '\n'.join(out) + '\n'


# --- preview ----------------------------------------------------------------
RGB = {('L', 0): (0xC0, 0x40, 0xFF), ('R', 0): (0x40, 0xE0, 0x40),
       ('L', 1): (0x40, 0x90, 0xFF), ('R', 1): (0xFF, 0x80, 0x20)}


def png(path, scale=4):
    sheets = []                         # (palette, drawing)
    for _, a, b in SMALL + BIG:
        for t in range(4):
            sheets += [(TINTS[t][0], tinted(a, t)), (TINTS[t][0], tinted(b, t))]
    sheets += [(p, d) for p, d in SPRITES.values()]
    sheets += [(BOOM[0], d) for d in BOOM[1:]] + [(SHIPBOOM[0], SHIPBOOM[1]), (SHIPBOOM[0], SHIPBOOM[2])]
    sheets += list(boss_drawings())
    sheets += [(TINTS[ROCK_TINT][0], tinted(f, ROCK_TINT)) for f in ROCK]
    per_row, cw, ch = 8, 26, 30          # cells per slot (the boss: 24 x 28)
    rows = (len(sheets) + per_row - 1) // per_row
    w, h = per_row * cw * 2 * scale, rows * ch * scale
    pix = [[(0, 0, 0)] * w for _ in range(h)]
    for k, (palette, d) in enumerate(sheets):
        ox, oy = (k % per_row) * cw * 2 * scale, (k // per_row) * ch * scale
        for y, row in enumerate(d):
            for c, ch_ in enumerate(row):
                if ch_ == '.':
                    continue
                cols = {'W': (0, 1), 'L': (0,), 'R': (1,)}[ch_]
                for half in cols:
                    rgb = (255, 255, 255) if ch_ == 'W' else RGB[(ch_, palette)]
                    for yy in range(scale):
                        for xx in range(scale):
                            pix[oy + y * scale + yy][ox + (2 * c + half) * scale + xx] = rgb
    write_png(path, pix)


def write_png(path, pix):
    """pix: rows of (r, g, b), all the same length (walls.py too)."""
    apple2img.png_write(path, pix)


ALIEN_BYTES = 3
ALIEN_TABLE = 14 * 8 * ALIEN_BYTES
BIG_BYTES = 4
BIG_TABLE = 14 * 16 * BIG_BYTES


def main():
    assert len(combo_table(0)) == ALIEN_TABLE and len(big_table(0)) == BIG_TABLE
    if '--aux' in sys.argv:
        Path(sys.argv[sys.argv.index('--aux') + 1]).write_bytes(aux_image())
        return
    if '--boss' in sys.argv:
        Path(sys.argv[sys.argv.index('--boss') + 1]).write_bytes(boss_image())
        return
    if '--storm' in sys.argv:
        Path(sys.argv[sys.argv.index('--storm') + 1]).write_bytes(storm_image())
        return
    if '--ships' in sys.argv:
        Path(sys.argv[sys.argv.index('--ships') + 1]).write_bytes(ships_image())
        return
    assert len(ships_image()) == 240 and all(len(s) == 10 and all(len(r) == 7 for r in s) for s in SHIPS)
    for _, a, b in SMALL:
        assert len(a) == len(b) == 8 and all(len(r) == 7 for r in a + b)
    for _, a, b in BIG:
        assert len(a) == len(b) == 16 and all(len(r) == 10 for r in a + b)
    assert all(len(f) == 8 and all(len(r) == 7 for r in f) for f in ROCK + SMALL_ROCK)
    assert all(len(f) == 16 and all(len(r) == 10 for r in f) for f in BIG_ROCK)
    assert len(storm_image()) == ALIEN_TABLE + BIG_TABLE
    if '--png' in sys.argv:
        png(sys.argv[sys.argv.index('--png') + 1])
        return
    text = emit()
    if '--check' in sys.argv:
        if OUT.read_text() != text:
            sys.exit(f'{OUT} is stale: run tools/sprites.py')
        return
    write_if_changed(OUT, text)


if __name__ == '__main__':
    main()
