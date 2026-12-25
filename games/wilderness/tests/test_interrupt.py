#!/usr/bin/env python3
"""Interrupt rest at real health intervals, with the same effects as a shorter request."""
from common import DISK, L, a2test, hgr_rows, text_screen
from test_save import AREAS, same, minutes


def trial(verb, pause_after=0, stop=None):
    with a2test.Session(DISK, timeout=600) as s:
        s.step(L.until('idle', 30000))
        s.step('key:NATURE 0\\r')
        s.step('wait:1')
        s.step(L.until('idle', 30000))
        s.step('key:' + verb + (' 24 H' if pause_after else f' {stop} MIN'))
        s.step('press:\\r')
        s.step('wait:1')
        previous = 0
        for interval in range(pause_after):
            s.step(L.until('rest_progress', 50000))
            elapsed = int.from_bytes(s.step(L.peek('msgnum', 2)).data, 'little')
            lines = text_screen(s.step('peek:0400:1024').data)
            assert elapsed > previous and f'{elapsed} MIN. ESC TO STOP.' in lines[21], lines[20:]
            previous = elapsed
            if interval + 1 < pause_after:
                s.step('wait:1')
        if pause_after:
            s.step('press:\\e')
        s.step(L.until('idle', 60000))
        screen = '\n'.join(text_screen(s.step('peek:0400:1024').data)[20:])
        visible = hgr_rows(s.step('peek:2000:8192').data)
        data = b''.join(s.step(f'peek:{addr:04X}:{count}').data for addr, _, count in AREAS)
        frame = screen, visible, data
        elapsed = previous if pause_after else stop
        result = 'WAITED' if verb == 'WAIT' else 'RESTED'
        assert minutes(frame) == elapsed, (minutes(frame), elapsed, screen)
        assert f'YOU {result} {elapsed} MINUTES.' in screen, screen
        assert 'ESC TO STOP.' not in screen
        return frame


if __name__ == '__main__':
    for action, count in [('SLEEP', 1), ('WAIT', 2), ('REST', 5)]:
        stopped = trial(action, count)
        elapsed = minutes(stopped)
        print(f'  {action} stopped at interval {count}, {elapsed} minutes', flush=True)
        same(stopped, trial(action, stop=elapsed))
    print('  Partial rest, sleep and wait agree with explicit durations including survival and HGR')
