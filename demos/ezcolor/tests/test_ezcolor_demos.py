#!/usr/bin/env python3
"""EZCOLOR.dsk on POM2's E-Z Color card (a2shot, silicon-strict access window).

From the HELLO menu, every demo: starts, names the card's slot on the Apple
screen, sets the VDP registers it should, moves (or draws) in VRAM, loses no
VDP access, and ESC comes back to the menu with the picture blanked. Then the
keys of LIFE, a line typed in SCREEN1, all nine in one session, other slots,
a //e, and no card. Pictures: build/tests/*.png. Skipped without a2shot,
except the no-card page (a2run).
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

DEMO = Path(__file__).resolve().parents[1]
ROOT = DEMO.parents[1]
sys.path.insert(0, str(ROOT / 'dev/tools'))
import a2test  # noqa: E402

DISK = ROOT / 'dist/demos/EZCOLOR.dsk'
OUT = DEMO / 'build/tests'
BOOT = ['wait:1500']
ESC = 'press:\\e'
MENU = 'E-Z COLOR DEMOS - FROM POM1'
G1 = [0x00, 0xC0, 0x06, 0x80, 0x00, 0x36, 0x07, 0x01]
# name: words on the Apple screen, registers, VRAM range that must change
DEMOS = {
    'LIFE': ('B3/S23', G1, (0x1800, 0x300)),
    'MANDEL': ('MANDELBROT', [0x02, 0xC0, 0x0E, 0xFF, 0x03, 0x76, 0x03, 0xF1], (0x2000, 0x1800)),
    'PLASMA': ('12 EFFECTS', G1, (0x1800, 0x300)),
    'VAGUE': ('BOAT', [0x00, 0xC2, 0x06, 0x80, 0x00, 0x36, 0x07, 0x05], (0x1960, 0x60)),
    'NYAN': ('MULTICOLOR', [0x00, 0xC8, 0x06, 0x00, 0x00, 0x36, 0x03, 0x04], (0x0000, 0x600)),
    'SPLIT': ('TWO PALETTES', G1, None),
    'STARS': ('STAR FIELD', G1, (0x1B00, 0x80)),
    'SCREEN1': ('CHARACTER SET', [0x00, 0xC0, 0x0E, 0x80, 0x00, 0x76, 0x03, 0x25], None),
    'ANIMALS': ('WOLF', [0x02, 0xC2, 0x0E, 0xFF, 0x03, 0x76, 0x03, 0xC1], (0x3B00, 0x10)),
}
c = a2test.Checker('EZCOLOR')


def pom2(steps, slot=4, **kw):
    return a2test.run(DISK, steps, emulator=a2test.A2SHOT, ezcolor=slot, **kw)


def one(item):
    k, name = item
    area = DEMOS[name][2]
    vpeek = [f'vpeek:{area[0]:04X}:{area[1]}'] if area else []
    start = BOOT + [f'press:{k}', 'wait:900']
    a = pom2(start + ['text', 'vregs', f'vshot:{OUT / (name.lower() + ".png")}'] + vpeek)
    b = pom2(start + ['wait:67'] + vpeek + [ESC, 'wait:60', 'text', 'vregs'])
    return name, a, b


def screen1_row(r, row):
    return r.vmem(0x3800 + 32 * row, 32).decode('latin-1')


def main():
    r = a2test.run(DISK, BOOT + ['press:1', 'wait:300', 'text', 'key: ', 'wait:60', 'text'])
    s = r.text_screens()
    c.check('no card: explained, a key goes back to the menu',
            'NO E-Z COLOR CARD FOUND' in s[0] and MENU in s[1])
    if not a2test.have_a2shot('the demos on POM2'):
        return c.done()
    OUT.mkdir(parents=True, exist_ok=True)

    with ThreadPoolExecutor(4) as pool:
        for name, a, b in pool.map(one, enumerate(DEMOS, 1)):
            words, regs, area = DEMOS[name]
            page = a.text_screens()[0]
            c.check(f'{name}: starts, slot named', words in page and 'CARD IN SLOT 4' in page, page)
            c.check(f'{name}: registers', a.vregs == regs, a.vregs)
            if area:
                c.check(f'{name}: the picture changes', a.vmem(*area) != b.vmem(*area))
            c.check(f'{name}: no lost VDP access', a.vdp_dropped == 0 and b.vdp_dropped == 0,
                    (a.vdp_dropped, b.vdp_dropped))
            c.check(f'{name}: ESC, back to the menu, picture blanked',
                    MENU in b.text_screens()[0] and not b.vregs[1] & 0x40, b.vregs)

    # LIFE: next pattern (the glider is number 6), pause, step, lower case r
    r = pom2(BOOT + ['press:1', 'wait:400'] + [s for _ in range(6) for s in ('press:K', 'wait:40')]
             + ['press: ', 'wait:40', 'vpeek:1800:768', 'text', 'wait:120'])
    r2 = pom2(BOOT + ['press:1', 'wait:400'] + [s for _ in range(6) for s in ('press:K', 'wait:40')]
              + ['press: ', 'wait:160', 'press:.', 'wait:60', 'vpeek:1800:768', 'press:r', 'wait:60', 'text'])
    one_, two = r.vmem(0x1800, 768), r2.vmem(0x1800, 768)
    c.check('LIFE: glider of 5 cells, SPACE pauses, . steps once',
            sum(one_) == 5 and sum(two) == 5 and one_ != two and 'PAUSE' in r.text_screens()[0])
    c.check('LIFE: r restarts the pattern', 'RESEED > GLIDER' in r2.text_screens()[0], r2.text_screens()[0])

    # SCREEN1: a line with a correction, then an empty line leaves
    r = pom2(BOOT + ['press:8', 'wait:700'] + a2test.keys('ABX', 10) + ['press:\x08', 'wait:10']
             + a2test.keys('C', 10) + ['press:\\r', 'wait:300', 'vpeek:3800:768',
                                       'press:\\r', 'wait:120', 'text'])
    c.check('SCREEN1: the typed line comes back', any("you wrote: 'ABC'" in screen1_row(r, k) for k in range(24)),
            [screen1_row(r, k) for k in range(24)])
    c.check('SCREEN1: an empty line leaves, nothing lost',
            MENU in r.text_screens()[0] and r.vdp_dropped == 0, r.vdp_dropped)

    # all nine in one session, then ESC at the menu: BASIC still sound
    steps = [s for k in range(1, 10) for s in (f'press:{k}', 'wait:900', 'text', ESC, 'wait:90', 'text')]
    r = pom2(BOOT + steps + [ESC, 'wait:30', 'key:PRINT FRE(0)', 'press:\\r', 'wait:60', 'text'], timeout=300)
    s = r.text_screens()
    c.check('nine demos in a row, the menu after each',
            all(DEMOS[n][0] in s[2 * i] and MENU in s[2 * i + 1] for i, n in enumerate(DEMOS)))
    c.check('ESC at the menu: BASIC prompt, no error', ']' in s[-1] and 'ERROR' not in s[-1], s[-1])
    c.check('nine demos in a row: no lost VDP access', r.vdp_dropped == 0, r.vdp_dropped)

    for slot in (1, 2, 5, 7):
        r = pom2(BOOT + ['press:3', 'wait:600', 'text', 'vregs'], slot=slot)
        c.check(f'slot {slot}: PLASMA finds the card',
                f'CARD IN SLOT {slot}' in r.text_screens()[0] and r.vregs == G1 and r.vdp_dropped == 0)
    r = pom2(BOOT + ['press:9', 'wait:900', 'text', 'vregs'], iie=True)
    c.check('Apple //e: ANIMALS', 'WOLF' in r.text_screens()[0]
            and r.vregs == DEMOS['ANIMALS'][1] and r.vdp_dropped == 0)
    return c.done()


if __name__ == '__main__':
    sys.exit(main())
