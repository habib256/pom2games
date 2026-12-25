#!/usr/bin/env python3
"""Replay Sierra's full keyboard route. This is a reference-only test."""
import hashlib
import json
import re
from common import HERE, text_screen
from test_adventure import Driver, RANGERS, RIVER_APPROACH, normalized


def main():
    program = HERE / 'build/SIERRA.woz'
    data = HERE / 'build/JOURNEY.dsk'
    out = HERE / 'build/sierra-route'
    out.mkdir(exist_ok=True)
    route = [(cmd, answers, None, None, None) for cmd, answers in RIVER_APPROACH]
    route.extend(RANGERS)
    assert len(RIVER_APPROACH) == 108 and len(route) == 279
    report = dict(status='incomplete', source='Sierra only', checkpoints=[],
                  disks={d.name: hashlib.sha256(d.read_bytes()).hexdigest() for d in (program, data)})
    try:
        with Driver(program, True, out) as game:
            for index, (cmd, answers, x, y, minute) in enumerate(route, 1):
                last = index == len(route)
                game.command(cmd, answers, expect_outpost=last)
                mem = game.observed_state(game.memory())
                state = normalized(mem, True)
                actual = (state['x'], state['y'], round(state['elapsed']*60))
                report['checkpoints'].append(dict(command=cmd, answers=answers, state=state))
                if x is not None:
                    assert actual == (x, y, minute), (index, cmd, actual, (x, y, minute))
                if index % 20 == 0 or index in (108, 114, 168, 235, 278, 279):
                    print(f'{index:03d} {cmd} {actual}', flush=True)
                if last:
                    page = ' '.join(' '.join(text_screen(mem[0x400:0x800])).split())
                    score = re.search(r'FINAL SCORE OF (\d+) POINTS', page)
                    assert score and int(score[1]) == 734 and 'RANGER' in page, page
                    report.update(status='won', score=int(score[1]))
                    game.session.step(f'shot:{out}/outpost.png')
                # The full decoded state goes in the report. Keep a raw log
                # for the current command only, so a failed run is debuggable.
                game.session.out = ''
                game.events.clear()
    finally:
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    print('Sierra only: 279 keyboard commands, 4925 minutes, 734 points at the outpost')


if __name__ == '__main__':
    main()
