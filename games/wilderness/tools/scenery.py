#!/usr/bin/env python3
"""Original pixel art for the II+ port. No image files or external packages.

Coordinates are pairs of HGR dots horizontally, scanlines vertically. The
widths and bottom scanlines are the projection contract in src/project.s.
Each drawing uses its own local origin at the top left.
"""
from pathlib import Path
import struct
import sys

CLEAR, BLACK, PURPLE, GREEN, WHITE = range(-1, 4)


class Sprite:
    def __init__(self, width, height, bottom):
        self.rows = [[CLEAR] * width for _ in range(height)]
        self.bottom = bottom

    def line(self, ink, *points):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            n = max(abs(x1-x0), abs(y1-y0), 1)
            for i in range(n+1):
                x = x0 + ((x1-x0)*i + n//2)//n
                y = y0 + ((y1-y0)*i + n//2)//n
                self.rows[y][x] = ink

    def fill(self, ink, *points):
        # Even-odd scanline fill followed by the pixel boundary.
        closed = (*points, points[0])
        for y in range(len(self.rows)):
            xs = sorted(x0 + (x1-x0)*(y-y0)//(y1-y0)
                        for (x0, y0), (x1, y1) in zip(closed, closed[1:])
                        if min(y0, y1) <= y < max(y0, y1))
            for a, b in zip(xs[::2], xs[1::2]):
                self.rows[y][a:b+1] = [ink] * (b-a+1)
        self.line(ink, *closed)

    def box(self, ink, x0, y0, x1, y1):
        for y in range(y0, y1+1):
            self.rows[y][x0:x1+1] = [ink] * (x1-x0+1)

    def encode(self):
        # Column pointers are relative to the width byte. Each column
        # begins at the lowest painted pixel and walks up the screen.
        width = len(self.rows[0])
        data = bytearray([width]) + bytearray(2*(width+1))
        assert any(c != CLEAR for c in self.rows[-1])
        for x, column in enumerate(zip(*reversed(self.rows), strict=True)):
            struct.pack_into('<H', data, 1+2*x, len(data))
            visible = [i for i, pixel in enumerate(column) if pixel != CLEAR]
            start = visible[0] if visible else 0
            data.append(191-self.bottom+start)
            codes = []
            for pixel in column[start:visible[-1]+1] if visible else ():
                if pixel <= BLACK:
                    codes.extend((0, pixel+1))
                else:
                    codes.append(pixel)
            codes.extend([0] * (-len(codes) % 4))
            for i in range(0, len(codes), 4):
                data.append(sum(c << (2*j) for j, c in enumerate(codes[i:i+4])))
        struct.pack_into('<H', data, 1+2*width, len(data))
        if len(data) > 2048:
            raise ValueError(f'oversized sprite: {len(data)} bytes')
        return bytes(data)


def wreck():
    # A bent propeller, crushed cowling and a split wing in the foreground.
    s = Sprite(119, 68, 158)
    p, l = s.fill, s.line
    p(BLACK, (41, 46), (55, 42), (97, 48), (88, 55), (62, 52))
    l(GREEN, (70, 52), (87, 53), (89, 51))
    # Tail fin and horizontal stabilizer.
    p(BLACK, (11, 30), (5, 0), (14, 1), (29, 27), (24, 34))
    p(WHITE, (12, 27), (6, 2), (13, 3), (26, 26))
    p(PURPLE, (8, 8), (16, 8), (18, 12), (9, 12))
    l(BLACK, (10, 7), (14, 25))
    p(BLACK, (0, 29), (20, 24), (35, 29), (12, 34), (0, 32))
    l(WHITE, (1, 30), (20, 26), (31, 29))
    # The far wing is still attached.
    p(BLACK, (61, 30), (103, 14), (118, 15), (118, 19), (88, 34))
    p(WHITE, (66, 29), (104, 16), (116, 17), (86, 31))
    l(PURPLE, (105, 16), (108, 20))
    # Fuselage and canopy.
    p(BLACK, (12, 25), (47, 21), (58, 12), (74, 12), (86, 25),
      (94, 29), (99, 38), (96, 50), (86, 54), (52, 48), (15, 33))
    p(WHITE, (14, 26), (47, 23), (59, 14), (73, 14), (85, 27),
      (93, 30), (96, 36), (93, 45), (67, 43), (18, 32))
    p(PURPLE, (16, 29), (52, 28), (94, 37), (93, 42), (49, 33), (17, 30))
    for x in (51, 60, 69):
        p(BLACK, (x, 25), (x+5, 16), (x+9, 16), (x+6, 26))
        l(GREEN, (x+2, 24), (x+5, 19))
    p(BLACK, (76, 26), (78, 20), (83, 27))
    l(BLACK, (47, 22), (44, 32), (51, 36), (49, 45))
    l(WHITE, (76, 46), (90, 48), (93, 46))
    # Torn near wing. Leave a strip of ground visible across the break.
    p(BLACK, (58, 33), (82, 37), (68, 53), (62, 50), (58, 56),
      (57, 50), (48, 52), (50, 47), (39, 49))
    p(WHITE, (59, 35), (79, 38), (68, 50), (61, 47), (59, 51),
      (57, 47), (51, 49), (54, 45), (44, 47))
    l(BLACK, (75, 38), (64, 47))
    l(PURPLE, (59, 38), (69, 40))
    p(BLACK, (45, 53), (51, 52), (48, 57), (60, 55), (45, 67), (23, 64), (23, 60))
    p(WHITE, (44, 55), (41, 58), (54, 57), (44, 64), (25, 61))
    l(PURPLE, (29, 61), (46, 62))
    # Propeller hub and blades.
    p(BLACK, (91, 23), (94, 24), (101, 38), (108, 56), (104, 54), (97, 39))
    l(WHITE, (92, 24), (99, 38), (105, 52))
    p(BLACK, (96, 36), (102, 36), (103, 41), (98, 44), (96, 42))
    l(PURPLE, (98, 39), (101, 39), (100, 41))
    return s


def cabin():
    # Split-log walls, gabled porch, two shutters, stone chimney and steps.
    s = Sprite(61, 67, 152)
    p, l, b = s.fill, s.line, s.box
    b(BLACK, 42, 1, 47, 19)
    b(PURPLE, 43, 3, 45, 15)
    b(BLACK, 41, 0, 48, 3)
    l(WHITE, (42, 1), (47, 1))
    p(BLACK, (3, 29), (18, 4), (56, 23), (56, 58), (31, 65), (3, 62))
    p(PURPLE, (5, 28), (18, 9), (31, 28), (31, 61), (5, 59))
    for y in range(31, 60, 5):
        l(BLACK, (5, y), (31, y+1))
        l(WHITE, (6, y+1), (10, y+1))
        l(PURPLE, (34, y), (55, y-4))
    # Roof ridge and staggered courses of shingles.
    p(BLACK, (0, 30), (16, 3), (43, 7), (60, 27), (59, 31), (32, 35), (17, 12), (1, 35))
    p(GREEN, (18, 5), (42, 9), (58, 26), (34, 30))
    for i in range(4):
        l(BLACK, (22+i*3, 11+i*5), (45+i*3, 12+i*4))
    l(WHITE, (1, 30), (16, 5), (33, 31), (58, 28))
    b(BLACK, 15, 22, 19, 28)
    b(WHITE, 16, 24, 18, 25)
    for x in (7, 23, 40):
        b(BLACK, x-1, 36, x+5, 48)
        b(WHITE, x, 37, x+4, 45)
        b(BLACK, x+2, 37, x+2, 45)
        b(BLACK, x, 41, x+4, 41)
        b(GREEN, x-1, 47, x+5, 47)
    b(BLACK, 14, 35, 21, 61)
    b(WHITE, 15, 36, 20, 37)
    b(GREEN, 16, 39, 19, 58)
    b(WHITE, 19, 49, 19, 50)
    b(BLACK, 12, 60, 23, 66)
    b(WHITE, 13, 60, 22, 60)
    b(WHITE, 12, 63, 23, 63)
    return s


def bear():
    # Black bear in profile. The low muzzle points left, with the forepaw raised.
    s = Sprite(39, 51, 168)
    p, l = s.fill, s.line
    p(BLACK, (1, 21), (4, 17), (6, 9), (8, 8), (9, 3), (11, 3),
      (12, 8), (17, 3), (24, 1), (32, 4), (36, 12), (36, 23),
      (34, 33), (36, 47), (35, 50), (28, 50), (28, 47), (30, 44),
      (28, 36), (25, 30), (19, 32), (16, 29), (14, 45), (15, 50),
      (7, 50), (7, 47), (10, 43), (10, 28), (6, 29), (2, 27), (0, 23))
    p(BLACK, (14, 26), (20, 28), (22, 38), (20, 45), (16, 44), (16, 40), (17, 38))
    p(BLACK, (29, 28), (27, 45), (21, 45), (21, 42), (23, 39), (23, 28))
    p(BLACK, (35, 11), (38, 10), (38, 15), (35, 17))
    p(PURPLE, (14, 9), (22, 3), (31, 5), (35, 13), (31, 10), (30, 14), (26, 10), (19, 9))
    l(WHITE, (14, 9), (19, 5), (23, 4))
    p(PURPLE, (3, 22), (6, 19), (7, 25), (4, 27), (2, 25))
    l(WHITE, (3, 21), (5, 20))
    l(BLACK, (3, 24), (6, 24))
    l(PURPLE, (10, 5), (10, 8))
    l(WHITE, (7, 15), (8, 15))
    l(PURPLE, (10, 24), (14, 18), (16, 21))
    l(PURPLE, (15, 26), (13, 36), (12, 43))
    l(PURPLE, (32, 20), (29, 27), (32, 38))
    l(PURPLE, (19, 31), (20, 38))
    for x in (8, 10, 29, 31):
        l(WHITE, (x, 49), (x, 49))
    return s


def cougar():
    # Mountain lion looking back, with the tail curved over its haunches.
    s = Sprite(52, 43, 151)
    p, l = s.fill, s.line
    p(BLACK, (12, 16), (6, 21), (2, 20), (0, 14), (0, 6), (3, 0), (6, 0),
      (6, 4), (3, 7), (3, 14), (5, 16), (11, 10))
    l(PURPLE, (2, 6), (1, 13), (3, 18), (6, 18), (12, 12))
    p(BLACK, (8, 16), (13, 6), (18, 5), (27, 10), (37, 10), (40, 4),
      (40, 1), (44, 5), (48, 2), (48, 8), (49, 12), (51, 14), (50, 20),
      (44, 21), (41, 28), (42, 38), (44, 39), (44, 42), (38, 42),
      (36, 29), (32, 26), (24, 23), (20, 26), (21, 35), (24, 36),
      (24, 40), (18, 40), (15, 30), (12, 37), (15, 39), (15, 42),
      (7, 42), (9, 29))
    p(BLACK, (34, 22), (35, 30), (30, 37), (32, 40), (26, 40), (30, 23))
    p(PURPLE, (9, 17), (14, 8), (18, 7), (27, 12), (37, 12), (41, 7), (47, 8),
      (48, 13), (42, 18), (39, 26), (40, 38), (38, 32), (37, 25),
      (31, 22), (22, 20), (17, 26), (17, 17), (14, 26), (10, 34), (11, 25))
    l(WHITE, (13, 12), (16, 9), (21, 11))
    l(WHITE, (21, 21), (31, 23), (35, 25))
    l(WHITE, (42, 18), (46, 15), (49, 16), (48, 18), (45, 18))
    l(BLACK, (44, 11), (46, 12))
    l(WHITE, (45, 13), (45, 13))
    l(BLACK, (40, 8), (43, 12))
    l(WHITE, (10, 40), (13, 40))
    l(WHITE, (40, 40), (42, 40))
    return s


def rattlesnake():
    s = Sprite(33, 40, 150)
    p, l = s.fill, s.line
    p(BLACK, (7, 32), (12, 22), (7, 13), (6, 6), (11, 0), (17, 1), (20, 7),
      (19, 11), (13, 11), (17, 22), (14, 31))
    l(GREEN, (10, 29), (14, 22), (8, 9), (11, 4), (17, 4))
    l(WHITE, (15, 6), (16, 6))
    l(PURPLE, (19, 9), (23, 9), (25, 7))
    l(PURPLE, (23, 9), (25, 11))
    l(WHITE, (11, 12), (12, 14))
    p(BLACK, (19, 34), (26, 27), (29, 11), (31, 9), (32, 13), (28, 33))
    for y in range(13, 27, 4):
        x = 30-(y-13)//4
        l(WHITE, (x, y), (x+1, y+1))
    p(BLACK, (0, 33), (4, 27), (11, 25), (24, 25), (30, 30), (30, 36),
      (24, 39), (9, 39), (2, 37))
    for x, y, width in ((6, 29, 18), (2, 33, 25), (8, 37, 18)):
        l(GREEN, (x, y), (x+3, y-2), (x+width-2, y-2), (x+width, y))
        for i in range(x+3, x+width-1, 4):
            l(WHITE, (i, y-2), (i+1, y))
    return s


SPRITES = (wreck, bear, cougar, rattlesnake, cabin)


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for draw in SPRITES:
        (folder / (draw.__name__ + '.bin')).write_bytes(draw().encode())


if __name__ == '__main__':
    main(Path(sys.argv[1]))
