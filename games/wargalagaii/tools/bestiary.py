"""Draw the 13 enemies from the current Apple II build as a review sheet.

    python3 tools/bestiary.py > build/bestiary.svg
    rsvg-convert build/bestiary.svg -o screenshots/bestiary.png
"""
from itertools import groupby
from pathlib import Path
import sys

import sprites as sp
from apple2img import BLACK, hgr_offset, hgr_to_rgb


def label(x, y, text, size=22, colour='#eff6ff', align='start'):
    print(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" fill="{colour}">{text}</text>')


def box(x, y, w, h, fill):
    print(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>')


def sprite(rows, width, cx, cy, scale, skip=0):
    # Shift zero. Decode neighbouring dots together, including the boundary
    # between two bytes. A boss has a one-cell margin on either side.
    page = bytearray(8192)
    for y, row in enumerate(rows):
        offset = hgr_offset(y)
        page[offset:offset + len(row)] = bytes(row)
    x0, y0 = cx - width * scale // 2, cy - len(rows) * scale // 2
    for y, row in enumerate(hgr_to_rgb(page)[:len(rows)]):
        x = x0
        for rgb, run in groupby(row[skip:skip + width]):
            w = len(list(run)) * scale
            if rgb != BLACK:
                box(x, y0 + y * scale, w, scale, '#%02x%02x%02x' % rgb)
            x += w


def sheet(build):
    # Read the same data the 65C02 copies out of WG2.AUX. Refuse a stale build.
    aux = (build / 'WG2.AUX').read_bytes()
    packs = sp.aux_image()
    assert aux[0x2000:0x2000 + len(packs)] == packs
    assert aux[0x9a00:0x9e00] == sp.boss_image()
    cpu = (build / 'game.bin').read_bytes()
    ufo = sp.shifted(sp.SPRITES['ufo'][1], sp.SPRITES['ufo'][0])[1][0]
    assert bytes(b for row in ufo for b in row) in cpu

    print('<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="1350" viewBox="0 0 1160 1350"'
          ' font-family="Helvetica Neue,Arial,sans-serif" font-weight="bold">')
    sky, muted, amber = '#72d4ff', '#a8bed2', '#ffad53'
    box(0, 0, 1160, 1350, '#050911')
    for i, colour in enumerate(('#ff7e22', '#ffffff', '#2782fe')):
        box(32, 29 + i * 10, 54, 7, colour)
    label(102, 57, 'WARGALAGA II', 39)
    label(1128, 54, 'BESTIAIRE    /    APPLE II', 23, sky, 'end')
    box(32, 80, 1096, 2, '#365068')
    label(34, 119, 'DEUX POSES', 19, muted)
    for col, (name, colour) in enumerate(zip(('VIOLET', 'VERT', 'BLEU', 'ORANGE'),
                                             ('#ff55ff', '#50f070', '#55cfff', '#ff914c'))):
        label(342 + 224 * col, 119, name, 19, colour, 'middle')
    names = ('Abeille', 'Crabe', 'Calmar', 'Papillon', 'Soucoupe', 'Scarabée', 'Frelon', 'Crâne')
    assert len(names) == len(sp.SMALL) + len(sp.BIG)
    for i, name in enumerate(names):
        big = i >= len(sp.SMALL)
        top = 140 + min(i, 6) * 86 + max(i - 6, 0) * 118
        height = 118 if big else 86
        cy = top + height // 2
        box(22, top, 1116, height - 2, '#091322' if i % 2 == 0 else '#060e19')
        label(36, cy + 7, f'{i+1:02}', 22, amber)
        label(84, cy + 8, name, 25)
        for t in range(4):
            x = 342 + 224 * t
            box(x - 112, top + 12, 1, height - 26, '#23344a')
            frames = sp.big_shapes(i - len(sp.SMALL), t) if big else sp.alien_shapes(i, t)
            for pose, dx in enumerate((-55, 55)):
                sprite(frames[pose], 20 if big else 14, x + dx, cy, 5 if big else 6)
    box(22, 892, 1116, 88, '#091322')
    label(36, 944, '09', 22, amber)
    label(84, 944, 'OVNI', 25)
    sprite(ufo, 14, 342, 936, 7)
    label(490, 944, 'Renfort de fin de vague', 23, muted)
    label(32, 1030, 'BOSS', 27, sky)
    label(1128, 1028, 'ENTRAÎNEMENT AU TITRE     /     TOUCHES 1 À 4', 18, muted, 'end')
    for i, name in enumerate(('RAY', 'CLAW', 'MOTH', 'DOOM')):
        cx = 160 + i * 280
        box(cx - 138, 1054, 276, 270, '#091322')
        sprite(sp.boss_shapes(i)[1][0], 48, cx, 1150, 5, 2)
        label(cx - 72, 1266, str(i + 10), 22, amber)
        label(cx - 22, 1266, name, 28)
        label(cx, 1300, f'NIVEAU {25 * (i+1)}', 18, muted, 'middle')
    print('</svg>')


if __name__ == '__main__':
    sheet(Path(sys.argv[1] if len(sys.argv) > 1 else 'build'))
