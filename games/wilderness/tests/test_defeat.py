#!/usr/bin/env python3
"""Play the packaged WOZ to natural exhaustion. Check the report and BASIC."""
import math
from pathlib import Path
import tempfile
import zipfile

from common import HERE, L, a2test
from preview import ARCHIVE
from test_release import check_dos, number, screen, value


def main():
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(ARCHIVE) as archive:
        disk = Path(tmp) / 'WILDERNESS.woz'
        disk.write_bytes(archive.read(disk.name))
        with a2test.Session(disk, timeout=1800) as s:
            s.step(L.until('idle', 30000))
            s.step('key:WAIT 255 H\\r')
            s.step(L.until('ending_key', 180000))
            assert number(s, 'dead') == 1 and not number(s, 'won')
            assert number(s, 'nature_frequency') == 1 and not number(s, 'journey_steps', 2)
            elapsed = round(60 * value(s, 's_elap'))
            assert elapsed == 3990
            kept = [max(0, math.floor(100 * (1-(value(s, 's_def'+key)/tol)**2)))
                    for key, tol in zip('wfr', (190.5, 480, 68))]
            assert list(s.step(L.peek('health_keep', 3)).data) == kept
            thermal = value(s, 's_therm_factor')
            medical = value(s, 's_injury_factor')
            expected = 7.866609670221806 * math.prod(p/100 for p in kept) * thermal * medical
            assert abs(expected-value(s, 's_health')) < 1e-5 and expected < .3
            page = screen(s)
            for line in ('LOST IN THE WILDERNESS', 'HEALTH TOO LOW.', 'HEALTH PENALTIES (%)',
                         f'WATER {100-kept[0]}  FOOD {100-kept[1]}  REST {100-kept[2]}',
                         f'BODY TEMP {100-round(100*thermal)}  MEDICAL {100-round(100*medical)}',
                         'JOURNEY TIME: 3990 MINUTES', 'FINAL HEALTH: 3%',
                         'ROUTE DONE: 0%  LEFT: 67 CELLS',
                         'R: NEW GAME    RETURN: BACK TO DOS'):
                assert line in page, page
            s.step('wait:2')
            s.step(f'shot:{HERE}/build/preview-defeat.png')
            print('\n'.join(line.rstrip() for line in page.splitlines() if line.strip()))
            s.step('press:\\r')
            check_dos(s)
            print('  WOZ natural defeat, factors, visible DOS prompt and BASIC OK')


if __name__ == '__main__':
    main()
