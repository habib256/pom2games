#!/usr/bin/env python3
"""WARGALAGA II long tests (make test-long, a few minutes more).

Autopilot (tools/autopilot.py, on the model): level 1 and all four bosses can be
finished from a new game (3 lives, no armour), the boss of level 100 too.
Worst levels (a2shot, //e): the hardest levels played by a cheating player
(invulnerable, triple shot, 10 shots, autofire) for FRAMES frames; the late
frames (shown a refresh after their deadline) stay under LATE_MAX with or
without Mockingboard music. Logic advances by refresh pairs.

    tests/test_long.py [--frames N]
"""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT / 'wargalagaii'
sys.path.insert(0, str(ROOT.parent / 'dev/tools'))
sys.path.insert(0, str(GAME / 'tools'))
import a2test
from boot import boot
import autopilot
import model as M
import test_game

# The trajectory depends on the very first shot. Pool the same three
# starts for each scene, and hold both sound configurations to 5%.
LATE_MAX = 0.05
# All twelve modules at once (lot 14) put more on the screen: more pickups,
# more explosions a second. 5.0-5.6 % measured at level 97 with the music.
LATE_MODULES = 0.07
OFFSETS = (300, 304, 308)  # refreshes before the measure
WORST = ((96, 'level 97: 7 divers, fastest bombs'), (24, 'boss of level 25'),
         (99, 'boss of level 100'))


def word(data):
    return int.from_bytes(data, 'little')


def autopilots():
    for level in (1, 25, 50, 75, 100):
        ok, steps, lives = autopilot.play(level - 1)
        assert ok, f'level {level}: the autopilot did not finish it ({steps} steps)'
        print(f'PASS autopilot: level {level} finished in {steps} steps, {lives} lives left')


def worst(disk, L, start, why, frames, mockingboard=False, mods=0):
    late = count = 0
    for offset in OFFSETS:
        steps = [L.until('main', 3000), L.poke('front_skip', 1), L.poke('start_level', start),
                 L.until('game_tick', 3000), L.poke('weapon', 2), L.poke('shot_limit', 10), L.poke('noshop', 1),
                 L.poke('mods', mods & 255), L.poke('mods', mods >> 8, 1), f'wait:{offset}']
        steps += [L.peek('late_count', 2), L.peek('frame_count', 2)]
        for k in range(frames // 20):
            steps += [L.poke('invul_t', 60), L.poke('fire_held', 0x80), L.poke('autofire_t', 255),
                      'press:' + ' <> '[k % 4].replace('<', '\\<').replace('>', '\\>'), 'wait:40']
        steps += [L.peek('late_count', 2), L.peek('frame_count', 2)]
        r = a2test.run(disk, steps, iie=True, mockingboard=mockingboard, timeout=1200)
        late += word(r.mem(L['late_count'], 2, 1)) - word(r.mem(L['late_count'], 2, 0))
        count += word(r.mem(L['frame_count'], 2, 1)) - word(r.mem(L['frame_count'], 2, 0))
    why += (', all the modules' if mods else '') + (', Mockingboard' if mockingboard else '')
    assert 0 < count and 0 <= late <= (LATE_MODULES if mods else LATE_MAX) * count, f'{why}: {late} late frames out of {count}'
    print(f'PASS worst level, {why}: {late} late frames out of {count} ({len(OFFSETS)} starts)')


def stick_response(disk, L, mockingboard):
    """Alternate full throws and centre every frame while fighting boss 100.
    Compare the sample available to the next tick to the commanded position.
    An interrupted or unfinished paddle read can legitimately keep the last
    value. Check that the //e also gets fresh samples on late frames."""
    steps = [L.until('main', 3000), L.poke('front_skip', 1), L.poke('start_level', 99),
             L.until('game_tick', 3000), L.poke('weapon', 2), L.poke('shot_limit', 10),
             L.poke('noshop', 1), L.poke('joy_mode', 1), 'wait:300', L.until('game_tick', 10),
             L.poke('s_level', 5), 'btn:0,1']
    moves = ([1, 0] * 10 + [-1, 0] * 10) * 10
    for k, x in enumerate(moves):
        if k % 80 == 0:
            steps += [L.poke('invul_t', 200), L.poke('autofire_t', 255)]
        steps += [f'joy:{x},0', L.until('sound_done', 10), L.peek('joy_x'),
                  L.peek('timing_refreshes'), L.until('game_tick', 10)]
    r = a2test.run(disk, steps, iie=True, mockingboard=mockingboard, timeout=600)
    previous = 83
    missed = late_changes = late_reads = 0
    for k, x in enumerate(moves):
        want = 83 + 82 * x       # a2shot counts 1, 83, 165
        got = r.mem(L['joy_x'], 1, k)[0]
        assert got in (previous, want), (k, previous, want, got)
        missed += got != want
        if previous != want and r.mem(L['timing_refreshes'], 1, k)[0] > 2:
            late_changes += 1
            late_reads += got == want
        previous = got
    assert missed < len(moves) // 10, (mockingboard, missed)
    assert late_changes < 2 or late_reads, (mockingboard, late_changes)
    print(f'PASS stick under load, Mockingboard {mockingboard}: {missed}/{len(moves)} stale positions, '
          f'{late_reads}/{late_changes} changes sampled on late frames')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--disk', type=Path, default=ROOT.parent / 'dist/WARGALAGAII.po')
    ap.add_argument('--labels', type=Path, default=GAME / 'build/game.lbl')
    ap.add_argument('--frames', type=int, default=600)
    a = ap.parse_args()
    autopilots()
    if not a2test.have_a2shot('worst levels'):
        return
    L = a2test.labels(a.labels, strip=True)
    # the last loop: level 100 of loop 255 shot through, loop 255 again
    # (bug hunt 6: 255 + 1 was loop 0, the game easy again)
    game, seen = test_game.level_oracle(a.disk, L, 99, 6300, every=30, seed=3, cheats=[('loop', 255)])
    assert seen[0] == (99, 255) and seen[1:] and all(p == 255 for l, p in seen), seen
    print(f'PASS level oracle, loop 255: levels {[l + 1 for l, p in seen]} of loop 255 == model')
    for mockingboard in (False, True):
        stick_response(a.disk, L, mockingboard)
        for start, why in WORST:
            worst(a.disk, L, start, why, a.frames, mockingboard)
            worst(a.disk, L, start, why, a.frames, mockingboard, M.MODS_ALL)


if __name__ == '__main__':
    main()
