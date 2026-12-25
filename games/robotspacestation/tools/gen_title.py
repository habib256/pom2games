#!/usr/bin/env python3
"""Compile the two square panels in art/orbit.png to Apple II colour cells."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1] / 'dev/tools'))
from apple2img import dhgr_from_colors, hgr_offset, png_read, write_if_changed

WIDTH, HEIGHT = 35, 72              # DHGR colour pixels are roughly twice as wide as tall


def colour(r, g, b):
    """Map the atlas inks to LORES colour numbers (dhgr.h)."""
    if max(r, g, b) < 70:
        return 0
    if r > 165 and g > 165:
        return 15
    if r > b:
        return 9
    if g > 155:
        return 14
    return 6 if b > 175 else 2


def compile_atlas():
    w, h, channels, lines = png_read(ROOT / 'art/orbit.png', raw=True)
    assert w == 2 * h and channels == 3, 'expected two square RGB panels'
    cells = []
    for y in range(HEIGHT):
        row = []
        for x in range(2 * WIDTH):
            # Vote on the dominant ink, preserving hard edges at low resolution.
            counts = [0] * 16
            for sy in range(5):
                line = lines[(10 * y + 2 * sy + 1) * h // (10 * HEIGHT)]
                for sx in range(7):
                    i = 3 * ((14 * x + 2 * sx + 1) * h // (14 * WIDTH))
                    counts[colour(*line[i:i + 3])] += 1
            row.append(counts.index(max(counts)))
        cells.append(row)

    # dhgr_write_block expects alternating aux and main bytes in scanline order.
    main, aux = dhgr_from_colors(cells)
    data = []
    for panel in range(2):
        for y in range(HEIGHT):
            start = hgr_offset(y) + 10 * panel
            data.extend(bank[i] for i in range(start, start + 10) for bank in (aux, main))
    return data


if __name__ == '__main__':
    packed = compile_atlas()
    rows = (','.join(map(str, packed[i:i + 20])) for i in range(0, len(packed), 20))
    write_if_changed(sys.argv[1], 'static const unsigned char orbit[] = {\n' +
                     ',\n'.join(rows) + '\n};\n')
