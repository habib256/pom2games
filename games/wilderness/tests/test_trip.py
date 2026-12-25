#!/usr/bin/env python3
"""Keyboard-only victory on the stock generated map. No injected state."""
from common import DISK, HERE, L, a2test
from test_release import check_dos, number, screen, value


TO_BANK = ('USE COMPASS', 'LOOK AZ', '69', 'RUN 2 H')
TO_BEAR = ('SWIM 3 H', 'DRINK WATER 8 OZ', 'RUN 2 H', 'LOOK AZ', '68',
           'RUN 2 H', 'DRINK WATER 8 OZ', 'EAT CHEESE 8 OZ', 'LOOK AZ', '69',
           'RUN 2 H', 'SWIM 3 H', 'LOOK AZ', '67', 'RUN 2 H')
TO_POST = ('IGNORE', 'IGNORE', 'IGNORE', 'LOOK AZ', '73', 'RUN 2 H')
ROUTE = TO_BANK + TO_BEAR + TO_POST


def main():
    if (HERE / 'build/map.args').read_text().split() != ['1985', '4']:
        print('SKIP stock route on custom map (requires SEED=1985 LEVEL=4)')
        return
    with a2test.Session(DISK, timeout=900) as s:
        s.step(L.until('idle', 30000))
        cabin = s.step('peek:7010:3').data
        assert cabin == bytes((1, 56, 30))
        for index, key in enumerate(ROUTE):
            s.step('key:' + key)
            s.step('press:\\r')
            s.step('wait:1')
            targets = ['idle', 'keyboard_wait']
            if key == 'LOOK AZ':
                targets.append('input_number_idle')
            s.step('until:' + ','.join(f'{L[name]:04X}' for name in targets) + ':70000')
            page = screen(s)
            assert s.step('peek:7010:3').data == cabin, (key, page)
            assert not number(s, 'dead') and number(s, 'nature_frequency') == 1
            assert 'A DISCOVERY INTERRUPTS' not in page, (key, page)
            assert bool(number(s, 'won')) == (index == len(ROUTE) - 1), (index, page)
            if index in (3, 14):
                assert 'WATER AHEAD' in page, page
            if key == 'SWIM 3 H':
                assert 'YOU HAVE REACHED LAND' in page, page
            if index == 18:
                assert 'BEAR. SCARE OR IGNORE.' in page, page
                assert number(s, 'animal_kind') == 6
                assert round(value(s, 's_elap') * 60) == 584
            if index in (19, 20):
                assert 'ANIMAL STILL WATCHING YOU.' in page, page
                assert number(s, 'animal_kind') == 6
            if index == 21:
                assert 'THE ANIMAL LEAVES.' in page, page
                assert not number(s, 'animal_kind')
        assert 'RANGER OUTPOST REACHED' in page and 'YOU SURVIVED WILDERNESS' in page
        assert 'WILDLIFE ENCOUNTERS: 1' in page
        assert 'FINAL HEALTH: 76%' in page and 'JOURNEY TIME: 662 MINUTES' in page
        print('  Keyboard trip:', number(s, 'journey_steps', 2), 'steps,',
              round(value(s, 's_elap') * 60), 'minutes')
        s.step('press:\\r')
        check_dos(s)
        print('  Both river crossings, stable cabin, victory, DOS and BASIC OK')


if __name__ == '__main__':
    main()
