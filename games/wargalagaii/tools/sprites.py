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

# The 35 falling items (redrawn 2026-12-27), in model.KINDS order: 7 x 13
# cells of two dots, two HGR bytes a line. Every family has its own outline:
# money, gauges, guns, protections, letters, multipliers, medals, games, gems.
# V G B O = violet, green, blue, orange, W white, . unlit; a line of 14 # and .
# gives its dots one by one. Violet and green, or blue and orange, can meet
# in a byte (its palette bit), the four colours on a line: no runtime work.
ICON_H = 13
INKS = {'.': (0, 0), 'W': (1, 1), 'V': (1, 0), 'G': (0, 1), 'B': (1, 0), 'O': (0, 1)}
DIGIT3 = {              # 3 cells x 5 rows
    '1': ['.W.', 'WW.', '.W.', '.W.', 'WWW'], '2': ['WWW', '..W', 'WWW', 'W..', 'WWW'],
    '3': ['WWW', '..W', '.WW', '..W', 'WWW'], '4': ['W.W', 'W.W', 'WWW', '..W', '..W'],
    '5': ['WWW', 'W..', 'WWW', '..W', 'WWW'], '6': ['WWW', 'W..', 'WWW', 'W.W', 'WWW'],
}
LETTERS = {             # 5 cells x 9 rows
    'E': 'WWWWW WWWWW WW... WW... WWWW. WW... WW... WWWWW WWWWW',
    'X': 'WW.WW WW.WW .WWW. .WWW. ..W.. .WWW. .WWW. WW.WW WW.WW',
    'T': 'WWWWW WWWWW ..W.. ..W.. ..W.. ..W.. ..W.. ..W.. ..W..',
    'R': 'WWWW. WW.WW WW.WW WW.WW WWWW. WWW.. WW.W. WW.WW WW.WW',
    'A': '.WWW. WW.WW WW.WW WW.WW WWWWW WWWWW WW.WW WW.WW WW.WW',
}


def letter(ch):
    """EXTRA: a tall white letter between two green rails."""
    return ['GGGGGGG', 'G.....G', *(f'.{row}.' for row in LETTERS[ch].split()), 'G.....G', 'GGGGGGG']


def times(digit, ink):
    """X2, X5: a small x, the digit as tall as the icon, on a coloured bar."""
    rows = [r for r, n in zip(DIGIT3[digit], (2, 2, 2, 3, 2)) for _ in range(n)]
    x = ['...'] * 3 + ['W.W', 'W.W', '.W.', 'W.W', 'W.W'] + ['...'] * 3
    return [f'{a}.{b}' for a, b in zip(x, rows)] + ['.......'] + [ink * 7]


def medal(digit, top, low, ribbon):
    """A rank mark: its own colour, the digit cut out."""
    out = [row.replace('R', ribbon) for row in ('RRRRRRR', '.RRRRR.', '.RRRRR.', '..RRR..')]
    for y, width in enumerate((3, 5, 7, 7, 7, 7, 7, 5, 3)):
        out.append(((top if y < 7 else low) * width).center(7, '.'))
    for y, line in enumerate(DIGIT3[digit], 6):
        row = list(out[y])
        for x, bit in enumerate(line, 2):
            if bit == 'W':
                row[x] = '.'
        out[y] = ''.join(row)
    return out


def gem(value, ink):
    """Points: the value in white over a cut stone."""
    stone = ['.CWWCC.', 'CWWCCCC', 'CCCCCCC', '.CWCCC.', '..CCC..', '...C...']
    return [*value, '.......'] + [row.replace('C', ink) for row in stone] + ['.......']


K3 = ['W.W', 'W.W', 'WW.', 'W.W', 'W.W']
ONE_K = [f'{a}.{b}' for a, b in zip(DIGIT3['1'], K3)]
FIVE_K = [f'{a}.{b}' for a, b in zip(DIGIT3['5'], K3)]
TEN_K = ['##.#####.##.##', '##.##.##.##.##', '##.##.##.####.', '##.##.##.##.##', '##.#####.##.##']

ICONS = [
    # credits: a coin, a pile, banknotes, a bag
    ['.......', '..OOO..', '.O...O.', 'O..W..O', 'O.WWW.O', 'O.W...O', 'O.WWW.O', 'O...W.O', 'O.WWW.O',
     'O..W..O', '.O...O.', '..OOO..', '.......'],
    ['.......', '.OOOOO.', 'OWWWWWO', '.OOOOO.', '.......', 'OWWOOOO', '.OOOOO.', '.......', 'OWWOOOO',
     '.OOOOO.', '.......', 'OWWOOOO', '.OOOOO.'],
    ['..GGGGG', '......G', '.GGGG.G', '.....G.', 'GGGGGG.', 'G....G.', 'G.WW.G.', 'GWWWWG.', 'GWWWWG.',
     'G.WW.G.', 'G....G.', 'GGGGGG.', '.......'],
    ['.VV.VV.', '..VVV..', '..WWW..', '.VVVVV.', 'VVVWVVV', 'VVWWWVV', 'VVWVVVV', 'VVWWWVV', 'VVVVWVV',
     'VVWWWVV', 'VVVWVVV', 'VVVVVVV', '.VVVVV.'],
    # gauges: lightning (speed), two cartridges (bullets), an hourglass (time)
    ['...WWO.', '..WWO..', '..WWO..', '.WWO...', '.WWO...', 'WWWWWW.', '.OOWWO.', '...WWO.', '..WWO..',
     '..WO...', '.WWO...', '.WO....', '.O.....'],
    ['.......', '.W...W.', 'WWW.WWW', 'WWW.WWW', '.......', 'WOO.WOO', 'WOO.WOO', 'WOO.WOO', 'WOO.WOO',
     'WOO.WOO', '.......', 'OOO.OOO', '.......'],
    ['BBBBBBB', 'BBBBBBB', '.W...W.', '.WBBBW.', '.WBBBW.', '..WBW..', '...W...', '..WBW..', '.W.B.W.',
     '.WBBBW.', '.WBBBW.', 'BBBBBBB', 'BBBBBBB'],
    # guns: one, two and three shots leave a violet mount; auto fire: a sight
    ['...W...', '...W...', '...W...', '.......', '...W...', '...W...', '.......', '..VVV..', '..VVV..',
     '.VVWVV.', 'VVVWVVV', 'VVVWVVV', 'VV...VV'],
    ['.W...W.', '.W...W.', '.W...W.', '.......', '.W...W.', '.W...W.', '.......', '.V...V.', '.V...V.',
     'VVVWVVV', 'VVWWWVV', 'VVVWVVV', 'VV...VV'],
    ['W..W..W', 'W..W..W', '.W.W.W.', '.W...W.', '...W...', '..WWW..', '.......', 'V..V..V', 'VV.V.VV',
     'VVVWVVV', '.VWWWV.', '.VVWVV.', '..V.V..'],
    ['...W...', '.OOWOO.', 'O..W..O', 'O.....O', 'O.....O', '.......', 'WW.W.WW', '.......', 'O.....O',
     'O.....O', 'O..W..O', '.OOWOO.', '...W...'],
    # armour, life, the skull and its bones
    ['WWWWWWW', 'WBBBBBW', 'WBBWBBW', 'WBBWBBW', 'WBWWWBW', 'WBBWBBW', 'WBBWBBW', 'WBBBBBW', '.WBBBW.',
     '.WBBBW.', '..WBW..', '...W...', '.......'],
    ['.......', '.OO.OO.', 'OOOOOOO', 'OOOWOOO', 'OOOWOOO', 'OWWWWWO', 'OOOWOOO', 'OOOWOOO', '.OOOOO.',
     '.OOOOO.', '..OOO..', '...O...', '.......'],
    ['..WWW..', '.WWWWW.', 'WWWWWWW', 'WOOWOOW', 'WOOWOOW', 'WWW.WWW', '.WWWWW.', '.W.W.W.', '.......',
     'WW...WW', '..WWW..', '..WWW..', 'WW...WW'],
    *(letter(ch) for ch in 'EXTRA'),
    times('2', 'O'), times('5', 'V'),
    # shield: the ship in its bubble; freeze: a snowflake
    ['..GGG..', '.GW..G.', 'GW....G', 'G..W..G', 'G..W..G', 'G.WWW.G', 'G.WWW.G', 'GWWWWWG', 'GW.W.WG',
     'G.....G', 'G.....G', '.G...G.', '..GGG..'],
    ['...W...', '.B.W.B.', '..BWB..', 'W..W..W', '.W.W.W.', '..WWW..', 'BWWWWWB', '..WWW..', '.W.W.W.',
     'W..W..W', '..BWB..', '.B.W.B.', '...W...'],
    # rank marks: six colours; the dark one is hollow and crossed out
    medal('1', 'V', 'V', 'G'), medal('2', 'G', 'G', 'V'), medal('3', 'B', 'B', 'O'), medal('4', 'O', 'O', 'B'),
    medal('5', 'W', 'W', 'O'), medal('6', 'O', 'B', 'W'),
    ['VVVVVVV', '.V...V.', '.V...V.', '..VVV..', '..VVV..', '.V...V.', 'VW...WV', 'V.W.W.V', 'V..W..V',
     'V.W.W.V', 'VW...WV', '.V...V.', '..VVV..'],
    # the two games: a burning rock, a card turned over another
    ['O...O.O', '.O.O.OO', '..OOOOO', '.O.OOWO', '..OOWWO', '.WWWWO.', 'WW.WWO.', 'WWWWWOO', 'W.WWWO.',
     'WWWW.O.', 'WW.WW..', '.WWW...', '.......'],
    ['GGGGG..', 'G.G.G..', 'GG.G...', 'G.WWWWW', 'GGWWWWW', 'G.W...W', 'GGWWW.W', 'GGWW.WW', '..WW.WW',
     '..WWWWW', '..WW.WW', '..WWWWW', '..WWWWW'],
    gem(ONE_K, 'B'), gem(FIVE_K, 'V'), gem(TEN_K, 'O'),
]


def icon_row(row):
    """A line's two bytes: 7 dots each, bit 7 their palette."""
    if len(row) == 14:
        line, inks = [int(c == '#') for c in row], ['W'] * 14
    else:
        assert len(row) == 7, row
        line, inks = [d for c in row for d in INKS[c]], [c for c in row for _ in range(2)]
    used = [{ink for ink, dot in zip(inks[b:b + 7], line[b:b + 7]) if dot} - {'W'} for b in (0, 7)]
    out = []
    for b, inked in enumerate(used):
        assert not (inked & set('VG') and inked & set('BO')), f'{row}: two palettes in a byte'
        value = sum(dot << i for i, dot in enumerate(line[7 * b:7 * b + 7]))
        # a white byte takes its neighbour's palette: no stray fringe between
        out.append(value and bool((inked or used[1 - b]) & set('BO')) << 7 | value)
    return out


def icon_bytes(k):
    """Icon k (model.KINDS order): ICON_H rows of 2 bytes."""
    assert len(ICONS[k]) == ICON_H, k
    return [icon_row(row) for row in ICONS[k]]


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
    out.append(f'NKINDS = {len(ICONS)}')
    out.append(f'ICON_H = {ICON_H}')
    out.append('.pushseg')
    out.append('.segment "HIDATA"                ; resident at $1C40 (game.cfg)')
    out.append('icons:')
    for k in range(len(ICONS)):
        out.append('        .byte ' + ','.join(f'${b:02X}' for row in icon_bytes(k) for b in row)
                   + f'   ; {k}')
    out.append('.popseg')
    out.append('icon_lo: .lobytes ' + ','.join(f'icons+{2 * ICON_H * k}' for k in range(len(ICONS))))
    out.append('icon_hi: .hibytes ' + ','.join(f'icons+{2 * ICON_H * k}' for k in range(len(ICONS))))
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
