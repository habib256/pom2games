"""Compile the ImageGen atlas to four 24 by 28 Apple II drawings."""
from functools import lru_cache
from pathlib import Path

import apple2img

ART = Path(__file__).resolve().parents[1] / 'art/bosses.png'
WIDTH, HEIGHT, GUN_ROWS = 24, 28, 6


@lru_cache(maxsize=1)
def fleet():
    """Return pairs of HGR palette and colour cells, in practice key order."""
    width, height, channels, lines = apple2img.png_read(ART, raw=True)
    assert channels == 3 and width % 2 == height % 2 == 0
    w, h = width // 2, height // 2

    def boss(q, gun_top, bottom):
        ox, oy = q % 2 * w, q // 2 * h
        pal = int(q < 2)

        def sample(x, y0, y1):
            # Pool the two sides. A one-pixel difference in the source
            # must not cost one eye or leave a gun off-centre.
            white = left = right = 0
            area = 0
            for col in (x, WIDTH - 1 - x):
                x0, x1 = ox + col * w // WIDTH, ox + (col + 1) * w // WIDTH
                area += (x1 - x0) * (y1 - y0)
                for line in lines[oy + y0:oy + y1]:
                    for i in range(3 * x0, 3 * x1, 3):
                        r, g, b = line[i:i + 3]
                        if min(r, g, b) > 160:
                            white += 1
                        elif b > 130:
                            left += 1     # blue or violet
                        elif max(r, g) > 130:
                            right += 1    # orange or green
            if white * 4 >= area:
                return 'W'
            if (left + right) * 5 < area * 2:
                return '.'
            return 'L' if left > right else 'R'

        rows = []
        for lo, hi, count in ((0, gun_top, HEIGHT - GUN_ROWS), (gun_top, bottom, GUN_ROWS)):
            for y in range(count):
                y0, y1 = lo + (hi - lo) * y // count, lo + (hi - lo) * (y + 1) // count
                # Guns disappear separately. In the last six rows the
                # permanent core must stay in bytes 3 and 4 at every shift.
                half = ''.join('.' if lo and (x < 1 or 6 <= x < 11) else sample(x, y0, y1)
                               for x in range(WIDTH // 2))
                if lo and y in (1, 2, 3):
                    # Preserve the cutouts and the narrow collar of the muzzle.
                    shell = 'LRLR'[q]
                    pod = shell + '.' + shell if y == 1 else shell * 3
                    half = '..' + pod + '.' + half[6:]
                rows.append(half + half[::-1])
        return pal, rows

    # Pixel boundaries of each pair of cannons in its half of the sheet.
    return tuple(boss(i, *bounds) for i, bounds in enumerate(
        ((338, 462), (352, 465), (357, 469), (338, 458))))
