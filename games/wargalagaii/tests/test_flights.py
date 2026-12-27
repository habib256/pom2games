#!/usr/bin/env python3
"""Lot 16: the dives of each pack, loaded from aux memory between two levels.

Every level's four slots hold the bytes tools/paths.py gives for it; packs
never share a set; no curve leaves an alien short of the bottom."""
import argparse
from pathlib import Path
import sys

GAME = Path(__file__).resolve().parents[1]
ROOT = GAME.parent
sys.path.insert(0, str(GAME / 'tools'))
sys.path.insert(0, str(ROOT.parent / 'dev/tools'))
import a2test  # noqa: E402
import model as M  # noqa: E402
import paths  # noqa: E402


def curves():
    sets = [tuple(sorted(paths.level_dives(4 * p))) for p in range(25)]
    assert len(set(sets)) == 25 and all(len(set(s)) == 4 for s in sets), sets
    assert {k for s in sets for k in s} == set(range(len(M.DIVES))), 'a dive nobody flies'
    for a, b in zip(sets, sets[1:]):
        assert len(set(b) - set(a)) >= 2, (a, b)
    for d in M.DIVES:
        rows = [paths.decode(b)[1] for b in d[:-1]]
        assert M.FORM_Y0 + sum(rows) >= 192 and max(map(abs, rows)) <= 5
    print(f'PASS dives: {len(M.DIVES)} curves, 25 packs, 25 sets, two new dives at least from one pack to the next')


def loaded(disk, L):
    steps = [L.until('main', 3000), L.poke('front_skip', 1), L.until('game_tick', 3000), L.poke('noshop', 1)]
    levels = range(0, 100, 4)
    for level in levels:
        steps += [L.poke('level', level), f'call:{L["setup_level"]:04X}:5']
        steps += [L.peek(f'dive{k}', max(map(len, M.DIVES))) for k in range(4)]
    r = a2test.run(disk, steps, iie=True, timeout=600)
    for n, level in enumerate(levels):
        for k, want in enumerate(paths.level_dives(level)):
            want = bytes(M.DIVES[want])
            got = r.mem(L[f'dive{k}'], max(map(len, M.DIVES)), n)
            assert got[:len(want)] == want, (level + 1, k, got.hex(), want.hex())
    print('PASS dives in memory: the four slots of all 25 packs == tools/paths.py')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--disk', type=Path, default=ROOT.parent / 'dist/WARGALAGAII.po')
    ap.add_argument('--labels', type=Path, default=GAME / 'build/game.lbl')
    a = ap.parse_args()
    curves()
    if a2test.have_a2shot('dives'):
        loaded(a.disk, a2test.labels(a.labels, strip=True))


if __name__ == '__main__':
    main()
