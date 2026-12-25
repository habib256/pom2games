#!/usr/bin/env python3
"""Regressions on the generated-map branch, independent of the Sierra fixtures."""
from pathlib import Path
import tempfile

from common import DISK, L, a2test, disk_with, fp, state, text_screen
from test_input import IDLE, command, flat
from test_journey import status
from test_thermal import poke


def number(s, name, size=1):
    return int.from_bytes(s.step(L.peek(name, size)).data, 'little')


def value(s, name, offset=0):
    return fp(s.step(L.peek(name, 5, offset)).data)


def screen(s):
    return '\n'.join(text_screen(s.step('peek:0400:1024').data))


def check_dos(s):
    # Reaching quit alone misses a prompt at CV=24, outside the text page.
    s.step(L.until('quit', 6000))
    s.step('wait:120')
    assert '\n]' in screen(s), screen(s)
    assert s.step('peek:0025:1').data[0] < 24
    s.step('key:PRINT 13+29\\r')
    s.step('wait:90')
    assert '42' in (line.strip() for line in screen(s).splitlines()), screen(s)


def exits():
    for result in ('dead', 'won', 'quit'):
        with a2test.Session(DISK, timeout=600) as s:
            s.step(IDLE)
            if result == 'quit':
                s.step('key:QUIT')
                s.step('press:\\r')
                s.step(L.until('wait_key', 6000))
                s.step('press:Y')
            else:
                # Isolate the ending screen. test_trip plays through to the goal.
                s.step(L.poke(result, 1))
                s.step('press:\\r')
                s.step(L.until('ending_key', 20000))
                assert 'R: NEW GAME    RETURN: BACK TO DOS' in screen(s)
                assert 'NATIVE JOURNEY SCORE:' not in screen(s)
                s.step('press:\\r')
            check_dos(s)
    print('  Visible DOS prompt and working BASIC after defeat, victory and QUIT')


def calendar():
    with a2test.Session(DISK, timeout=600) as s:
        s.step(IDLE)
        command(s, 'REST 410 MIN')
        assert 'DATE MAY6' in status(s)
        command(s, 'REST 1 MIN')
        page = status(s)
        assert 'DATE MAY6' in page and 'TIME 1:51P' in page, page
        # The clock and the elapsed counter come from the same integer minutes.
        for days, expected in ((1, 'MAY7'), (26, 'JUN1'), (239, 'DEC31'),
                               (240, 'JAN1'), (299, 'MAR1'), (365, 'MAY6')):
            for name, amount in [('s_elap', days * 24 - 7), ('s_hour', 0)]:
                for step in poke(name, amount):
                    s.step(step)
            phase = value(s, 's_date')
            page = status(s)
            assert 'DATE ' + expected + ' ' in page and 'TIME 12:00A' in page, page
            assert value(s, 's_date') == phase
    print('  Civil midnight, month/year rollover, non-leap February and seasonal phase')


def rest(disk, frequency, inside, seed, expect_snake):
    with a2test.Session(disk, timeout=600) as s:
        s.step(IDLE)
        command(s, 'WALK 18 MIN')
        command(s, f'NATURE {frequency}')
        if inside:
            command(s, 'ENTER SHELTER')
        # At the crash a separate guard excludes all stationary encounters.
        assert state(s.step(L.peek('px', 6)).data)[:2] == (11 * 256, 40 * 256)
        assert number(s, 'shelter_inside') == inside and not number(s, 'animal_kind')
        for step in L.poke('weather_seed', seed.to_bytes(4, 'little')):
            s.step(step)
        for step in poke('s_defr', 10):
            s.step(step)
        command(s, 'REST 2 H' if expect_snake else 'REST 30 MIN')
        elapsed = value(s, 's_elap')
        assert abs(elapsed - .8) < 1e-5, (elapsed, screen(s))
        assert abs(value(s, 's_last', 10) - elapsed) < 1e-5
        assert number(s, 'animal_kind') == (8 if expect_snake else 0), screen(s)
        assert number(s, 'journey_encounters', 2) == int(expect_snake)
        assert ('RATTLESNAKE. MOVE OR IGNORE.' if expect_snake else
                'YOU RESTED 30 MINUTES.') in screen(s), screen(s)
        return value(s, 's_defr')


def effort(disk, verb, cold):
    with a2test.Session(disk, timeout=600) as s:
        s.step(IDLE)
        if not cold:
            # The stock first journey starts shivering. That surcharge
            # applies for more minutes when walking, up to the first update.
            s.step(L.poke('thermal_mode', 0))
        before = value(s, 's_spent')
        command(s, verb + ' 2 H')
        assert number(s, 'journey_steps', 2) == 3, screen(s)
        assert 'WATER AHEAD' in screen(s)
        return (round(value(s, 's_elap') * 60), round(value(s, 's_spent') - before),
                value(s, 's_metabolic'))


def main():
    exits()
    calendar()
    terrain = flat()
    terrain[16:19] = bytes([1, 11, 40])
    terrain[23] = 31
    terrain[64 + 40 * 112 + 12] = 138
    with tempfile.TemporaryDirectory() as tmp:
        disk = disk_with(Path(tmp), terrain)
        credit = rest(disk, 0, False, 1, False)
        rest(disk, 100, True, 1, False)
        interrupted = rest(disk, 1, False, 1, True)
        assert abs(credit - interrupted) < 1e-5, (credit, interrupted)
        rest(disk, 1, False, 4321, False)
        rest(disk, 100, False, 4321, True)
        print('  Shelter, NATURE 0/1/100, species message and partial rest away from crash')
        for cold in (False, True):
            walk, run = (effort(disk, verb, cold) for verb in ('WALK', 'RUN'))
            assert run[0] * 3 == walk[0] and run[2] == 4 * walk[2], (walk, run)
            if not cold:
                assert run[1] > walk[1], (walk, run)
                neutral = walk, run
            else:
                assert walk[1] > neutral[0][1] and run[1] > neutral[1][1]
            print('  Three steps (minutes, kcal, base rate), cold start:', cold, walk, run)


if __name__ == '__main__':
    main()
