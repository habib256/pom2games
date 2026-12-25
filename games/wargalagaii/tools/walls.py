#!/usr/bin/env python3
"""Pack the eight ImageGen emblems in art/panels.png for WG2.AUX at WALL_AUX.

Each column covers 25 levels. Top row: the fighter on the left. Bottom
row: the helmet on the right. Each clasp doubles as a HUD separator.
The two sets of four HGR bytes share the same 512-byte tile as before.

    tools/walls.py --aux F      write the 4 textures (WALL_TILE bytes each)
    tools/walls.py --png F      preview, the four pairs side by side
"""
from functools import lru_cache
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sprites
import apple2img

ART = Path(__file__).resolve().parents[1] / 'art/panels.png'
WALL_H = 64
WALL_CELLS = 14                 # four HGR bytes per side
WALL_TILE = WALL_H * 8
QUARTERS = [(1, 'L'), (1, 'R'), (0, 'L'), (0, 'R')]  # blue, orange, violet, green


@lru_cache(maxsize=1)
def panels():
    """Compile both rows of the atlas to 14-cell HGR scanlines."""
    width, height, channels, lines = apple2img.png_read(ART, raw=True)
    assert channels == 3 and width == height and height % 2 == 0, 'expected a square RGB sheet'
    panel_h = height // 2
    split = round(panel_h * 58 / 627)  # gap below the horizontal clasp
    cols = WALL_CELLS * len(QUARTERS)

    def coverage(x, y0, y1):
        x0, x1 = x * width // cols, (x + 1) * width // cols
        lit = white = 0
        for line in lines[y0:y1]:
            for i in range(3 * x0, 3 * x1, 3):
                rgb = line[i:i + 3]
                lit += max(rgb) > 128
                white += min(rgb) > 160
        return lit, white, (x1 - x0) * (y1 - y0)

    def panel(q, dot, side):
        rows = []
        base = side * panel_h
        for top, bottom, count in ((0, split, 6), (split, panel_h, WALL_H - 8)):
            for y in range(count):
                y0 = base + top + (bottom - top) * y // count
                y1 = base + top + (bottom - top) * (y + 1) // count
                # Pool opposite halves of each symmetric insignia before
                # quantisation. A sub-cell alignment error must not cost an
                # eye, thruster or rail at this resolution.
                half = ''
                for x in range(WALL_CELLS // 2):
                    left = coverage(q * WALL_CELLS + x, y0, y1)
                    right = coverage((q + 1) * WALL_CELLS - x - 1, y0, y1)
                    lit, white, area = (a + b for a, b in zip(left, right))
                    # Preserve thin rails and noses. Keep a dark gap
                    # between the fighter's twin white exhausts.
                    colour = lit * 2 >= area if x else lit * 5 >= area * 2
                    if side == 0 and x == WALL_CELLS // 2 - 1:
                        colour = lit * 3 >= area
                    highlight = white * (4 if side else 2) >= area
                    half += 'W' if highlight else dot if colour else '.'
                rows.append(half + half[::-1])
        gap = '.' * WALL_CELLS
        return [gap, *rows[:6], gap, *rows[6:]]

    return [[panel(q, dot, side) for side in (0, 1)] for q, (_, dot) in enumerate(QUARTERS)]


def wall_cells(quarter, side):
    return panels()[quarter][side]


def tile(quarter):
    """-> WALL_H rows of 8 bytes (left wall, right wall)."""
    palette = QUARTERS[quarter][0]
    walls = [wall_cells(quarter, s) for s in (0, 1)]
    out = []
    for y in range(WALL_H):
        row = []
        for w in walls:
            d = sprites.dots(w[y])
            row += [palette << 7 | sum(d[7 * b + i] << i for i in range(7)) for b in range(4)]
        out.append(row)
    return out


def aux_image():
    return b''.join(bytes(b for row in tile(q) for b in row) for q in range(len(QUARTERS)))


def png(path, scale=3):
    pix = []
    for y in range(WALL_H):
        line = []
        for q in range(len(QUARTERS)):
            palette, _ = QUARTERS[q]
            for w in (wall_cells(q, 0), wall_cells(q, 1)):
                for ch in w[y]:
                    rgb = (0, 0, 0) if ch == '.' else (255, 255, 255) if ch == 'W' \
                        else sprites.RGB[(ch, palette)]
                    line += [rgb] * (2 * scale)
                line += [(40, 40, 40)] * (2 * scale)
        pix += [line] * scale
    sprites.write_png(path, pix)


def main():
    assert len(aux_image()) == len(QUARTERS) * WALL_TILE
    if '--aux' in sys.argv:
        Path(sys.argv[sys.argv.index('--aux') + 1]).write_bytes(aux_image())
    elif '--png' in sys.argv:
        png(sys.argv[sys.argv.index('--png') + 1])
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
