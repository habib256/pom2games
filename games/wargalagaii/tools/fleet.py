"""WARGALAGA II. Native Apple II designs from art/bestiary-v2.png.

Each cell represents two dots. Dots X and Y are on opposite phases of a
single HGR palette. W lights both. Dots may share a byte at any shift.
"""
from pathlib import Path
import sys


def pair(name, text):
    pairs = [line.split() for line in text.strip().splitlines()]
    assert len(pairs) == 8 and all(len(row) == 7 for p in pairs for row in p), name
    a, b = zip(*pairs)
    return name, list(a), list(b)


SMALL = [
    pair('bee', """
WW...WW   ...X...
YY.X.YY   WW.X.WW
.YXXXY.   YYXXXYY
..W.W..   ..W.W..
YYXXXYY   ..XXX..
.Y...Y.   YY...YY
..XXX..   .YXXXY.
...W...   ...W...
"""),
    pair('crab', """
W.....W   .......
X.X.X.X   W.....W
XX...XX   X.X.X.X
.XXXXX.   XX...XX
X.W.W.X   .XXXXX.
X.XXX.X   X.W.W.X
.XX.XX.   X.XXX.X
X.....X   .XX.XX.
"""),
    pair('squid', """
...W...   ...W...
..WXX..   ..WXX..
.XXXXX.   .XXXXX.
X.X.X.X   X.X.X.X
..XXX..   ..XXX..
.Y.X.Y.   YY.X.YY
Y.Y.Y.Y   .Y.X.Y.
W.Y.Y.W   Y.W.W.Y
"""),
    pair('moth', """
XX...XX   .......
XXX.XXX   XX...XX
XWX.XWX   XWX.XWX
.XXWXX.   .XXWXX.
...Y...   ...Y...
.X.Y.X.   XW.Y.WX
XX...XX   .XX.XX.
X.....X   ..X.X..
"""),
    pair('saucer', """
..WWW..   ..WWW..
.XXXXX.   .XXXXX.
XX...XX   XX...XX
WW.Y.WW   WW.W.WW
XX...XX   XX...XX
..WWW..   ..WWW..
.Y...Y.   .W...W.
.W...W.   .......
"""),
    pair('beetle', """
.W...W.   ..W.W..
XX...XX   .X...X.
X..X..X   .X.X.X.
.XXXXX.   ..XXX..
..W.W..   X.W.W.X
XXXXXXX   .XXXXX.
X.XXX.X   X.XXX.X
.X.X.X.   X..X..X
"""),
]


def mirror(text, width, n):
    half = text.split()
    assert len(half) == n, (len(half), n)
    assert all(len(line) == width for line in half), [s for s in half if len(s) != width]
    return [s + s[::-1] for s in half]


BIG = [
    ('hornet', mirror("""
....X ....X ...XX WW... YYWXX .YYXX ..Y..
YY.XX WW.XX ..X.W .XX.. .WW.X .YY.X .W... .W... .....
""", 5, 16), mirror("""
....X ....X ...XX ..... WW.XX YYWXX .YY..
..YXX YY.XX WW..W .XX.. .WW.X .YY.X ..W.. ..W.. .....
""", 5, 16)),
    ('skull', mirror("""
...WW ..WWW .WWWW .WWWW .WWWW .WWWW YW..W YW...
YW.X. .W..W .WWW. ..WWW ..W.W ..... ..WWW ..W.W
""", 5, 16), mirror("""
...WW ..WWW .WWWW .WWWW .WWWW .WWWW XW..W XW...
XW.Y. .W..W .WWW. ..WWW ..W.W ..WWW ..W.W .....
""", 5, 16)),
]

UFO = (0, ['.W...W.', 'W.RRR.W', 'W.RWR.W', 'W.R.R.W',
           'W.RRR.W', '.W...W.', '..WWW..', '.R.R.R.'])

# Half rows. The last six lines keep the side guns and the core in
# separate bytes at all seven horizontal shifts (render.s, boss_band).
PODS = """
..XXX......W
.XXXXX.....W
.XWWWX.....W
.X...X......
..WWW.......
..XXX.......
"""
BOSSES = [
    # Blue ray. Upturned wingtips, amber diamond, white fangs.
    (2, mirror("""
..W......... .X.......... .X.......... X..........X
X.........XX X........XXX XX.......XXX XX......XX..
.XX....XX..Y .XXXXXXX..YY .WXXXXX..WYY .XX..XX..WYY
..X...XX..YY ..XXXXXXX..Y .XXXX...XX.. .XX..XX..XXX
.X....XX..XX X..XX..WW..X ...XX...WW.X ..XXXX..XX.X
..X..X...W.X ..XXXX...W.W
""" + PODS, 12, 28)),
    # Red claw. Open jaws frame the armoured mask.
    (3, mirror("""
...WW....... ..XX........ .XX..W...... XX...X......
XX...X.....X XX..XX....XX .XXXX....XXX .XXX....XX.X
..X....XX..X ..XX..XXXXXX ...XXXX....X ....XX..XX..
.XX..XX..XXX X..X..XX..XX ...XX..XW... .XX.XX..XW..
X....XX..XXX ...X..X...XX ..XXX..XX... ..X.X...XXXX
..XXX...W..W ...X....W..W
""" + PODS, 12, 28)),
    # Moth queen. White-ringed eyespots and long wing tails.
    (0, mirror("""
........Y... .XXXX....Y.. XXXXXX....Y. XX...XX.....
X.WWW.XX..YY X.W.W.XX..Y. X.WWW.XXX..W XX...XXXX.YY
.XXXXXX.X.YY ..XXXX..X..Y ....XXXX.X.Y .......XX.YY
...XXXX..X.Y ..XXXXXXX..Y .XX...XXX.YY .X.WW..XX.YY
.X.WW.XX...Y .XX..XX..X.Y ..XXXX..X..Y ..XXX..X..YY
..XX..X....Y ..XX.......W
""" + PODS, 12, 28)),
    # Doom. Green horns, black eye sockets, bared teeth.
    (1, mirror("""
....X....... ...X........ ..X......... ..X........Y
..XX......YY ..XX.....X.Y ..XXX...XX.Y ...XXX.XXXXY
Y...XXXXX..X .Y...XXX...X .YY...XX.WW. .YYY...X..W.
..YYYY.XX..X ...XX...XXXX .XXX...X..X. XX....X.WW..
X..XX.X.WWWW ..X..XX.W.W. .X...X..W... .X.X....W.W.
..XXX....WWW ..XXX.....WW
""" + PODS, 12, 28)),
]

# Display tints of the nine smaller enemies, in the order of the concept art.
TINTS = (3, 3, 2, 0, 2, 1, 3, 0)


def positions():
    # Native centre and size in colour cells, then centre and zoom on the
    # review sheet. The sheet enlarges the small enemies more than the bosses.
    for i in range(9):
        w, h = (10, 16) if i in (6, 7) else (7, 8)
        yield (25 + i % 3 * 45, 15 + i // 3 * 25, w, h,
               160 + i % 3 * 320, 112 + i // 3 * 224, 11 if w == 10 else 16)
    for i in range(4):
        yield 37 + i % 2 * 66, 104 + i // 2 * 50, 24, 28, 240 + i % 2 * 480, 836 + i // 2 * 320, 9


def gallery(pose=0):
    import sprites as sp
    from title import Page
    page = Page()
    slots = iter(positions())

    def draw(pal, drawing):
        cx, cy, w, h, *_ = next(slots)
        assert len(drawing) == h and all(len(row) == w for row in drawing)
        x0 = cx - len(drawing[0]) // 2
        y0 = cy - len(drawing) // 2
        for y, row in enumerate(drawing):
            for x, ch in enumerate(row):
                if ch != '.':
                    page.cell(y0 + y, x0 + x, ch, pal)
    for i, (_, *frames) in enumerate(SMALL + BIG):
        t = TINTS[i]
        draw(sp.TINTS[t][0], sp.tinted(frames[pose], t))
    draw(*UFO)
    for palette, rows in sp.boss_drawings():
        draw(palette, rows)
    return page


def proof(hgr, path):
    """Enlarge the native scanlines with the repository's HGR decoder."""
    from apple2img import BLACK, hgr_to_rgb, png_write
    rgb = hgr_to_rgb(hgr)
    rows = [[BLACK] * 960 for _ in range(1320)]
    for x, y, w, h, cx, cy, scale in positions():
        left, top = 2 * (x - w // 2), y - h // 2
        ox, oy = cx - w * scale, cy - h * scale // 2
        for r in range(h):
            line = [c for c in rgb[top + r][left:left + 2*w] for _ in range(scale)]
            for dy in range(scale):
                rows[oy + r*scale + dy][ox:ox + len(line)] = line
    png_write(path, rows)


if __name__ == '__main__':
    for phase in range(2):
        pg = gallery(phase)
        path = Path(sys.argv[1]) / ('fleet-' + str(phase))
        path.with_suffix('.hgr').write_bytes(pg.bytes())
        proof(pg.bytes(), path.with_suffix('.png'))
