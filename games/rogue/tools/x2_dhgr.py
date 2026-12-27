#!/usr/bin/env python3
"""ROGUE.DHGR, the game view: big cells of native double hi-res pictures.

    python3 tools/x2_dhgr.py src/video_x2_data.inc [--png DIR]

The layout is POM1's ROGUE X2 (sketchs/gen2/game_rogue_x2, HGR on the
Apple-1): the 16 x 10 map is not shown whole, but through a window of big
cells CENTRE-LOCKED on the hero, who always sits in the middle cell; the
window hangs past the map edges (off-map cells are black); every move
scrolls it by one cell, a free action (bump, rest, dagger flight) keeps it.

On the //e double hi-res screen (140 x 192 colour pixels):

  - a cell = 14 x 32 colour pixels = exactly two groups of 7 pixels (4
    bytes each, aux / main interleaved): byte-aligned blits, no shifting;
  - the window = 9 x 5 cells (126 x 160 pixels, groups 1..18, lines
    0..159), the hero in cell (4, 2): truly centred;
  - the pictures are src/gfx/dhgr_art.txt: every pixel of the 14 x 32 its
    own colour among 16, the sprites with a mask and a black outline;
  - lines 160..191 (text rows 20..23, the HUD) and every full-page screen
    (title, briefing, bag, help, death, victory) stay the halved TMS
    picture of tools/tiles_dhgr.py; the title's "ROGUE" becomes a big
    banner (BANNER below).

The back-end (src/video_x2.asm) derives everything from the core's virtual
TMS9918 screen (docs/VIDEO_API.md):

  - game or full-page screen: a name >= 32 (text) in rows 0..19 = a page;
  - the camera: sprite 0 when it is the hero (name 0, on the 16-pixel
    grid, above row 20): window column 0 = hero column - 4, row 0 = hero
    row - 2 (else the last camera);
  - a cell's picture (tile_code): from its 4 names. All 0: unseen, black;
    0, 1, 2, 3: lit floor. A wall whose south neighbour is seen and is not
    a wall shows its FACE (bricks, a torch or a skull on some: VARIANT), any other
    wall its TOP;
  - its sprites: the entries on the 16-pixel grid above row 20 (the HUD
    icons are below), the two front ones (lower entry = in front, as on
    the chip) per cell: name / 4 -> the picture (the boss = 4 cells);
    colour 8 (the core's "hit" red) on anything but the boss -> the "hit"
    slash over it.

Data (video_x2_data.inc, byte-stable): segment ART, copied to auxiliary
memory at start: each picture 256 bytes (byte column k, 0..7, line r at
32 k + r: the screen's own bytes), tiles then sprites; then the sprites'
masks, 64 bytes each (32 left halves, 32 right; bit 6 = left pixel).
render_screen() is the model the tests compare both DHGR pages with.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1] / 'dev/tools'))
sys.path.insert(0, str(ROOT / 'tools'))
from apple2img import png_write, dhgr_from_colors, dhgr_to_rgb  # noqa: E402
from fonts import asm_bytes, write_if_changed  # noqa: E402
import tiles_dhgr  # noqa: E402

VW, VH = 9, 5               # window, cells
HERO_VC, HERO_VR = 4, 2     # the hero's cell in it
CW, CH = 14, 32             # a cell, colour pixels x lines
X0 = 7                      # first pixel of the window (group 1)
MAP_W, MAP_H = 16, 10

# DHGR colour numbers (LORES numbering, apple2img.PALETTE):
# 0 black 1 magenta 2 dark blue 3 purple 4 dark green 5 grey 6 medium blue
# 7 light blue 8 brown 9 orange 10 grey 11 pink 12 green 13 yellow 14 aqua
# 15 white

# pictures of dhgr_art.txt: tile code 1.. (0 = black), sprite code 1..
TILES = ['floor', 'wall_cap', 'wall_face', 'wall_torch', 'stairs', 'door', 'rubble', 'pit',
         'wall_skull']
SPRITES = ['hero', 'undead', 'ghost', 'death', 'ration', 'skeleton', 'dagger', 'potion', 'scroll',
           'sword', 'tunic', 'amulet', 'troll', 'torch', 'boss_tl', 'boss_tr', 'boss_bl', 'boss_br',
           'hit']
FLOOR, CAP, FACE, TORCH, SKULL = 1, 2, 3, 4, 9
# TMS tile (name / 4) -> code; 0 and 1: tile_code(). Gold and potion tiles are
# reserved in the core, never on the map: plain floor.
TILE_CODE = [0, CAP, 5, 6, 7, 8, FLOOR, FLOOR]
# wall faces, by (map column XOR map row): bricks, a torch or a skull on them
VARIANT = [FACE, FACE, FACE, TORCH, FACE, SKULL, FACE, FACE, TORCH, FACE, FACE, SKULL, FACE, FACE, TORCH, FACE]
BOSS0 = 14                  # first boss quarter (name 56)
HIT = 19                    # the slash's sprite code


# the title's banner: "ROGUE" in the TMS font, each TMS pixel 2 colour
# pixels x 4 lines, rows 3..6 (lines 24..55), x = 30..109 (groups 4..15)
BANNER_TEXT = 'ROGUE'
BANNER_ROW, BANNER_COL = 4, 13      # where the core writes it (title_table)
BANNER_Y0, BANNER_G0, BANNER_NG = 24, 4, 12
BANNER_X = 2                        # its first pixel in group BANNER_G0
BANNER_INK = [13, 13, 13, 9, 9, 9, 1, 1]    # per glyph row: yellow, orange, red


# ------------------------------------------------------------------ assets

def load_art(path):
    """dhgr_art.txt -> {name: rows of text}."""
    art, rows = {}, None
    for n, line in enumerate(path.read_text().splitlines(), 1):
        if line.startswith(';') or not line:
            continue
        if line.startswith('@'):
            rows = art.setdefault(line[1:], [])
        elif rows is None or set(line) - set('.0123456789abcdef'):
            raise SystemExit(f'{path.name}:{n}: {line!r}')
        else:
            rows.append(line)
    for name, rows in art.items():
        w, h = (28, 64) if name == 'boss' else (CW, CH)
        if len(rows) != h or any(len(r) != w for r in rows):
            raise SystemExit(f'{path.name}: {name} is not {w} x {h}')
    return art


def picture(rows):
    """Text rows -> rows of colour numbers, None = see-through; the black
    outline added."""
    px = [[None if c == '.' else int(c, 16) for c in r] for r in rows]
    h, w = len(px), len(px[0])

    def lit(y, x):
        return 0 <= y < h and 0 <= x < w and bool(px[y][x])
    return [[0 if c is None and (lit(y, x - 1) or lit(y, x + 1) or lit(y - 1, x) or lit(y + 1, x))
             else c for x, c in enumerate(r)] for y, r in enumerate(px)]


def load():
    chars, _, _ = tiles_dhgr.load_inputs(ROOT / 'src')
    art = {name: picture(rows) for name, rows in load_art(ROOT / 'src/gfx/dhgr_art.txt').items()}
    boss = art.pop('boss')
    for i, q in enumerate(('tl', 'tr', 'bl', 'br')):
        art['boss_' + q] = [r[CW * (i % 2):][:CW] for r in boss[CH * (i // 2):][:CH]]
    tiles = [[[0] * CW for _ in range(CH)]] + [art[n] for n in TILES]
    if any(c is None for t in tiles for r in t for c in r):
        raise SystemExit('dhgr_art.txt: a see-through pixel in a tile')
    sprites = [art[n] for n in SPRITES]
    banner = []
    for gr in range(8):
        bits = [0] * (7 * BANNER_NG)
        for i, ch in enumerate(BANNER_TEXT):
            g = chars[8 * ord(ch) + gr]
            for k in range(8):
                if g >> (7 - k) & 1:
                    x = BANNER_X + 16 * i + 2 * k
                    bits[x] = bits[x + 1] = 1
        banner.append(bits)
    return dict(tiles=tiles, sprites=sprites, banner=banner,
                tdata=tiles_dhgr.load_data()[1])


# ------------------------------------------------------------------ model

def is_page(names):
    """A full-page screen (text in the map rows), else the game view."""
    return any(n >= 32 for n in names[:640])


def banner_on(names):
    row = names[32 * BANNER_ROW:32 * BANNER_ROW + 32]
    c = BANNER_COL
    return bytes(row[c:c + len(BANNER_TEXT)]) == BANNER_TEXT.encode() and \
        row[c - 1] == 0 and row[c + len(BANNER_TEXT)] == 0


def hero_cam(sat):
    """The camera (window column 0, row 0 in map cells) from sprite 0, or None."""
    y, x, name, col = sat[0:4]
    if y == 0xD0 or y >= 160 or name != 0 or (y | x) & 15:
        return None
    return (x >> 4) - HERO_VC, (y >> 4) - HERO_VR


def tile_code(names, mc, mr):
    """The picture of map cell (mc, mr): 0 black, else 1 + its TILES index."""
    at = 64 * mr + 2 * mc
    t = names[at] >> 2
    if t == 0:
        return FLOOR if names[at + 1] else 0        # 0, 1, 2, 3: lit floor
    if t != 1:
        return TILE_CODE[t]
    if mr == MAP_H - 1:
        return CAP
    south = names[at + 64] >> 2
    if south == 1 or (south == 0 and not names[at + 65]):
        return CAP
    return VARIANT[mc ^ mr]


def cell_keys(names, sat, cam):
    """45 (tile code, front sprite, back sprite) keys, row by row; sprite
    codes: 0 none, else name / 4 + 1, + $40 for a hit."""
    cc, cr = cam
    keys = []
    spr = [[] for _ in range(VW * VH)]
    for i in range(32):
        y, x, name, col = sat[4 * i:4 * i + 4]
        if y == 0xD0:
            break
        if y >= 160 or (y | x) & 15 or col & 15 == 0 or name >= 72:
            continue
        vc, vr = (x >> 4) - cc, (y >> 4) - cr
        if 0 <= vc < VW and 0 <= vr < VH:
            code = (name >> 2) + 1
            if col & 15 == 8 and name >> 2 < BOSS0:
                code |= 0x40
            if len(spr[vr * VW + vc]) < 2:
                spr[vr * VW + vc].append(code)
    for vr in range(VH):
        for vc in range(VW):
            mc, mr = cc + vc, cr + vr
            t = 0
            if 0 <= mc < MAP_W and 0 <= mr < MAP_H:
                t = tile_code(names, mc, mr)
            s = spr[vr * VW + vc] + [0, 0]
            keys.append((t, s[0], s[1]))
    return keys


def render_cell(key, data):
    """14 x 32 colour pixels of one cell."""
    t, sa, sb = key
    px = [list(r) for r in data['tiles'][t]]
    for code in (sb, sa):
        for c in ([code & 0x3F] if code else []) + ([HIT] if code & 0x40 else []):
            for y, r in enumerate(data['sprites'][c - 1]):
                for x, ink in enumerate(r):
                    if ink is not None:
                        px[y][x] = ink
    return px


def render_screen(names, sat, data, cam=None):
    """192 rows of 140 DHGR colour numbers: what each page must show for
    this virtual screen. cam: the back-end's camera when sprite 0 is not
    the hero (the last one it saw). Returns (pixels, 'page' / 'game', cam)."""
    px = tiles_dhgr.render(names, sat, data['tdata'])
    if is_page(names):
        if banner_on(names):
            for gr in range(8):
                ink = BANNER_INK[gr]
                for y in range(4):
                    line = px[BANNER_Y0 + 4 * gr + y]
                    line[:] = [0] * 140
                    for i, b in enumerate(data['banner'][gr]):
                        if b:
                            line[7 * BANNER_G0 + i] = ink
        return px, 'page', cam
    cam = hero_cam(sat) or cam or (0, 0)
    for y in range(160):
        px[y] = [0] * 140
    for i, key in enumerate(cell_keys(names, sat, cam)):
        vr, vc = divmod(i, VW)
        for y, row in enumerate(render_cell(key, data)):
            px[32 * vr + y][X0 + CW * vc:X0 + CW * (vc + 1)] = row
    return px, 'game', cam


# ------------------------------------------------------------------ output

def picture_bytes(px):
    """14 x 32 pixels -> its 256 bytes (byte column k, line r at 32 k + r)."""
    cols = [[0] * CH for _ in range(8)]
    for y, r in enumerate(px):
        for x, c in enumerate(r):
            for d in range(4):
                if tiles_dhgr.nib(c or 0) >> d & 1:
                    k, bit = divmod(4 * x + d, 7)
                    cols[k][y] |= 1 << bit
    return sum(cols, [])


def mask_bytes(px):
    """14 x 32 pixels -> its 64 mask bytes: 32 left halves, 32 right ones."""
    return [sum(1 << (6 - i) for i in range(7) if r[x0 + i] is not None)
            for x0 in (0, 7) for r in px]


def pixel_masks():
    """x2_pm + 7 j + p: the dots of pixel p (0..6) in byte j of its group."""
    pm = [0] * 28
    for p in range(7):
        for d in range(4):
            s = 4 * p + d
            pm[7 * (s // 7) + p] |= 1 << (s % 7)
    return pm


def inc_text(data):
    nib = tiles_dhgr.nib
    out = ['; video_x2_data.inc -- GENERATED by tools/x2_dhgr.py. DO NOT EDIT.',
           '; Pictures: src/gfx/dhgr_art.txt.',
           '', '.segment "LCDATA"', '']

    def table(label, values, comment=None):
        if comment:
            out.append(f'; {comment}')
        out.append(f'{label}:')
        out.append(asm_bytes(values, per_line=16).rstrip('\n'))

    table('x2_tmap', TILE_CODE, 'TMS tile (name / 4) -> picture code (0, 1: x2_frame)')
    table('x2_var', VARIANT, 'a wall face, by map column XOR map row')
    table('x2_pm', pixel_masks(), 'x2_pm + 7 j + p: the dots of pixel p in byte j of a group')
    ban = []
    for gr in range(8):
        bits = data['banner'][gr]
        ban += [sum(bits[7 * g + i] << (6 - i) for i in range(7)) for g in range(BANNER_NG)]
    table('x2_ban', ban, f'the title banner: 8 rows x {BANNER_NG} groups (bit 6 = left)')
    table('x2_bink', [nib(c) for c in BANNER_INK], 'its ink per row')
    out += ['', '.segment "ART"', '; to auxiliary memory (rogue_dhgr.s): tile codes 1.., sprite codes 1..: 256',
            '; bytes a picture; then the sprites\' masks: 64 bytes each', 'x2_art_load:']
    for name, px in list(zip(TILES, data['tiles'][1:])) + list(zip(SPRITES, data['sprites'])):
        out += [f'; {name}', asm_bytes(picture_bytes(px), per_line=16).rstrip('\n')]
    for name, px in zip(SPRITES, data['sprites']):
        out += [f'; {name}: mask', asm_bytes(mask_bytes(px), per_line=16).rstrip('\n')]
    out += ['x2_art_end:', f'X2_NTILES = {len(TILES)}', f'X2_NSPR = {len(SPRITES)}']
    return '\n'.join(out) + '\n'


# ------------------------------------------------------------------ previews

def mock(data):
    names, sat = tiles_dhgr.mock_screen()
    return render_screen(names, sat, data)[0]


def atlas(data):
    px = [[0] * 140 for _ in range(192)]
    items = data['tiles'][1:] + data['sprites'][:14] + data['sprites'][18:]
    for i, pic in enumerate(items):
        ox, oy = 1 + (i % 8) * 17, 2 + (i // 8) * 36
        for y, r in enumerate(pic):
            for k, c in enumerate(r):
                px[oy + y][ox + k] = c or 0
    for i in range(4):
        for y, r in enumerate(data['sprites'][BOSS0 + i]):
            for k, c in enumerate(r):
                px[118 + 32 * (i // 2) + y][56 + 14 * (i % 2) + k] = c or 0
    return px


def write_previews(out, data):
    out.mkdir(parents=True, exist_ok=True)
    rgb = lambda px: dhgr_to_rgb(*dhgr_from_colors(px))  # noqa: E731
    png_write(out / 'dhgr_x2_mock.png', rgb(mock(data)), scale=(4, 2))
    png_write(out / 'dhgr_x2_atlas.png', rgb(atlas(data)), scale=(4, 2))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('out')
    ap.add_argument('--png', type=Path)
    args = ap.parse_args(argv)
    data = load()
    write_if_changed(args.out, inc_text(data))
    if args.png:
        write_previews(args.png, data)


if __name__ == '__main__':
    main()
