#!/usr/bin/env python3
"""Replay a short keyboard victory twice, with a persistent save between games."""
import tempfile

from common import L, a2test, disk_with
from save_layout import RANGES, areas
from test_input import command, flat
from test_release import check_dos, screen


def snapshot(s):
    ram = s.step('peek:0000:32768').data
    assert len(ram) == 32768
    return {start: ram[addr:addr+count]
            for (start, _), (addr, _, count) in zip(RANGES, areas(L))}


def compare(s, expected):
    actual = snapshot(s)
    diff = {name: [i for i, pair in enumerate(zip(data, actual[name])) if pair[0] != pair[1]]
            for name, data in expected.items() if actual[name] != data}
    assert not diff, diff


def win(s):
    s.step('key:WALK 4 H\\r')
    s.step(L.until('ending_key', 60000))
    page = screen(s)
    assert 'RANGER OUTPOST REACHED' in page, page
    assert 'ROUTE DONE: 100%  LEFT: 0 CELLS' in page, page
    assert 'NATIVE JOURNEY SCORE' not in page, page
    assert 'R: NEW GAME    RETURN: BACK TO DOS' in page, page
    # A stray key at the end of the last command must leave the result up.
    s.step('press:X')
    s.step('wait:30')
    assert screen(s) == page
    return page


def main():
    grid = flat()
    grid[8:10] = bytes((14, 40))
    with tempfile.TemporaryDirectory() as work, a2test.Session(disk_with(work, grid), timeout=900) as s:
        s.step(L.until('idle', 40000))
        start = snapshot(s)
        command(s, 'NATURE 0')
        command(s, 'DRINK WATER 4 OZ')
        command(s, 'REST 15 MIN')
        command(s, 'SAVE')
        assert 'GAME SAVED AND VERIFIED.' in screen(s), screen(s)
        saved = snapshot(s)
        assert saved != start
        page = win(s)
        print('  First victory, restarting from the DOS loader', flush=True)
        s.step('press:R')
        s.step(L.until('idle', 50000))
        compare(s, start)
        command(s, 'RESTORE')
        assert 'GAME RESTORED.' in screen(s), screen(s)
        compare(s, saved)
        assert win(s) == page
        s.step('press:\\r')
        check_dos(s)
        print('  Initial state reset, prior save intact, identical ending, working BASIC')


if __name__ == '__main__':
    main()
