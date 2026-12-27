#!/usr/bin/env python3
"""WARGALAGA II lot 15: the ending and the ships' drawings, on a2shot.

    ending   level 100 cleared in a real game: the shop if there are credits,
             the ending (its texts and numbers, the four bosses), the prize
             == the model; RETURN flies on at level 1 of the next loop, ESC
             retires to GAME BONUSES; a key held or struck during the fight
             does not close it; not in a drill, nor with noshop
    ships    the 7 shifts of each ship and guard built from WG2.AUX ==
             tools/sprites.py; the plain ship again in a drill

    tests/test_ending.py --disk ../../dist/WARGALAGAII.po --labels build/game.lbl
"""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT / 'wargalagaii'
sys.path.insert(0, str(ROOT.parent / 'dev/tools'))
sys.path.insert(0, str(GAME / 'tools'))
sys.path.insert(0, str(GAME / 'tests'))
import a2test
from boot import launch
import model as M
import sprites
from test_front import START, text_at
from hgr_tables import hgr_offset

COLS = (0, 10, 20, 30)
FIELDS = ('level', 'loop', 'lives', 'mult', 'ending', 'rank', 'novas', 'continues')


def won(L, ship=0, credits=0, **put):
    """A real game whose level 100 has just ended (its module taken)."""
    pokes = {'level': 99, 'lkind': M.BOSS, 'drafted': 1, 'clear_t': 1, 'phase': 1, 'mult': 5, 'novas': 123,
             'rank': 7, 'continues': 2, **put}
    return START(L) + ['key:V', 'wait:20'] * ship + ['key:\\r', *launch(L), 'wait:20', L.until('logic_step', 10),
                      *[L.poke(n, v) for n, v in pokes.items()],
                      *[L.poke('score', v, k) for k, v in enumerate((0x50, 0x34, 0x12, 0))],
                      L.poke('grazes', 0x34), L.poke('grazes', 0x12, 1),
                      L.poke('credits', credits), L.poke('credits', 0, 1)]


def look(L):
    return [*[L.peek(n) for n in FIELDS], L.peek('score', 4)]


def check(r, L, k, want):
    got = {n: r.mem(L[n], 1, k)[0] for n in FIELDS}
    got['score'] = int(r.mem(L['score'], 4, k)[::-1].hex())
    assert got == want, (got, want)


def ending(disk, L):
    g = M.Game(99)
    g.remix, g.mult, g.novas, g.rank, g.continues, g.score, g.drafted = 1, 5, 123, 7, 2, 123450, 1
    g.teleported()
    assert g.ending and (g.level, g.loop) == (0, 1)
    g.ending_exit()
    want = {n: getattr(g, n) for n in FIELDS} | {'score': g.score}
    assert g.score == 223450
    for ship, credits in ((0, 0), (2, 0x99)):
        want['lives'] = M.SHIPS[ship][1]
        shop = [L.until('sh_loop', 600), 'wait:20', 'key:\\e'] if credits else []
        # a stray key struck while the bosses fall: ignored
        r = a2test.run(disk, [*won(L, ship, credits), *shop, L.until('ending_screen', 600), 'wait:60', 'key:\\r',
                              L.until('en_loop', 900), 'wait:30', *look(L), 'peek:2000:8192',
                              'key:\\r', L.until('game_tick', 600), 'wait:120', L.peek('game_over'), L.peek('phase'),
                              *look(L), L.peek('ship_s0', 210)], iie=True, timeout=300)
        check(r, L, 0, want)
        page = r.mem(0x2000, 8192)
        for line, col, text in ((1, 5, 'DOOM FALLS. THE GALAXY IS FREE'), (12, 23, M.SHIPS[ship][0].ljust(6)),
                                (13, 21, '  223450'), (14, 27, ' 7'), (15, 25, '1234'), (16, 26, '123'),
                                (17, 27, ' 2'), (18, 26, '  1'), (22, 5, 'RETURN  FLY ON')):
            assert text_at(page, line, col, text), (ship, line, text)
        for q, name in enumerate(('RAY ', 'CLAW', 'MOTH', 'DOOM')):
            assert text_at(page, 7, COLS[q] + 3, name), name
            rows = sprites.boss_shapes(q)[1][0]
            assert all(page[hgr_offset(24 + y) + COLS[q]:][:9] == bytes(row) for y, row in enumerate(rows)), name
        assert r.mem(L['game_over'], 1) == r.mem(L['phase'], 1) == b'\0'
        assert r.mem(L['ending'], 1, 1) == b'\0' and r.mem(L['level'], 1, 1) == b'\0' and r.mem(L['loop'], 1, 1) == b'\1'
    r = a2test.run(disk, [*won(L), L.until('en_loop', 1800), 'wait:20', 'key:\\e', L.until('front_main', 600),
                          *look(L), L.until('fb_wait', 900), 'peek:2000:8192'], iie=True, timeout=300)
    want['lives'] = 3
    check(r, L, 0, want)
    # an ordinary level, a boss, the last but one: no ending (2026-12-26: a
    # misplaced label showed it after every level; found by review)
    for level in (0, 24, 98):
        r = a2test.run(disk, [*won(L, level=level, lkind=M.level_kind(level)), 'wait:200', L.peek('ending'),
                              L.peek('level'), L.peek('loop'), L.peek('score', 4)], iie=True, timeout=300)
        assert r.mem(L['ending'], 1) == b'\0' and r.mem(L['score'], 4)[2] < 0x20, ('no ending', level + 1)
        assert r.mem(L['level'], 1)[0] == level + 1 and r.mem(L['loop'], 1) == b'\0', level
    # not in a drill (its game ends), nor when the tests close every screen
    for put in ({'practice': 1}, {'noshop': 1}, {'remix': 0}):
        r = a2test.run(disk, [*won(L, **put), 'wait:200', L.peek('ending'), L.peek('score', 4)], iie=True, timeout=300)
        assert r.mem(L['ending'], 1) == b'\0' and r.mem(L['score'], 4)[2] < 0x20, put
    print('PASS ending: level 100 (after the shop too), texts, bosses and prize == model; '
          'RETURN flies on to loop 1, ESC retires to the bonuses; not in a drill')


def flat(shapes):
    return bytes(b for shape in shapes for row in shape for b in row)


def drawings(disk, L):
    seen = set()
    for k, (name, *_) in enumerate(M.SHIPS):
        r = a2test.run(disk, START(L) + ['key:V', 'wait:20'] * k + ['wait:10', 'peek:2000:8192', 'key:\\r', *launch(L),
                       L.peek('ship_s0', 210), L.peek('guard_s0', 210)], iie=True)
        ship, guard = sprites.ship_shapes(k)
        assert r.mem(L['ship_s0'], 210) == flat(ship), name
        assert r.mem(L['guard_s0'], 210) == flat(guard), name + ' guard'
        seen.add(flat(ship))
        page = r.mem(0x2000, 8192)
        if k:                        # (drawn once V has been pressed or the menu shown)
            assert all(page[hgr_offset(134 + y) + 30:][:3] == bytes(row) for y, row in enumerate(ship[0])), name
    assert len(seen) == 4
    r = a2test.run(disk, START(L) + ['key:V', 'wait:20', 'key:1', L.until('game_tick', 600), L.peek('ship_s0', 210)],
                   iie=True)
    assert r.mem(L['ship_s0'], 210) == flat(sprites.ship_shapes(0)[0]), 'a drill: the plain ship'
    for k, rows in enumerate(sprites.SHIPS):       # the hull that can be hit is drawn
        for x, (top, bottom) in enumerate(M.BOMB_HULL, M.SHIP_HIT_X0):
            assert all(rows[y][x] != '.' for y in range(top, bottom + 1)), (k, x)
    print('PASS ships: 4 drawings, 7 shifts and guards == tools/sprites.py, on the title too; hull drawn; '
          'the plain one in a drill')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--disk', type=Path, default=ROOT.parent / 'dist/WARGALAGAII.po')
    ap.add_argument('--labels', type=Path, default=GAME / 'build/game.lbl')
    a = ap.parse_args()
    if not a2test.have_a2shot('ending'):
        return
    L = a2test.labels(a.labels, strip=True)
    drawings(a.disk, L)
    ending(a.disk, L)


if __name__ == '__main__':
    main()
