#!/usr/bin/env python3
"""Play the packaged DSK across an emulator restart, without injecting state.

a2run exports the written disk. A fresh POM2 process reads it and completes
the trip, including the response to the animal at the time of the save.
"""
from pathlib import Path
import tempfile
import zipfile

from common import HERE, L, a2test, hgr_rows, text_screen
from preview import ARCHIVE, verify
from test_release import check_dos, number, screen, value
from test_save import A, B, AREAS, LOADED, SAVED, SIZE, record


def first_leg(disk, checkpoint):
    steps = [L.until('idle', 30000)]
    for key in ('USE COMPASS', 'LOOK AZ', '68', 'RUN 2 H', 'SAVE', 'SWIM 3 H',
                'RUN 2 H', 'RUN 2 H', 'RUN 2 H', 'SWIM 3 H', 'RUN 2 H', 'SAVE'):
        target = 'input_number_idle' if key == 'LOOK AZ' else 'idle'
        steps += ['key:' + key, 'press:\r', 'wait:1', L.until(target, 70000)]
        if key == 'SAVE':
            steps.append('peek:0400:1024')
    steps += ['peek:2000:8192', *[f'peek:{addr:04X}:{count}' for addr, _, count in AREAS],
              'dsk:' + str(checkpoint)]
    raw = a2test.run(disk, steps, timeout=1800).data
    assert len(raw) == 2048 + 8192 + SIZE
    for offset in (0, 1024):
        page = '\n'.join(text_screen(raw[offset:offset+1024]))
        assert SAVED in page, page
    image = checkpoint.read_bytes()
    before, latest = record(image, A, 1), record(image, B, 2)
    assert before != latest and latest == raw[10240:]
    try:
        verify(image)
    except SystemExit as error:
        assert 'WSAVE.A is not empty' in str(error), error
    else:
        raise AssertionError('The archive would include a player save')
    print('  Two valid saves on the exported DSK. Restarting in POM2.', flush=True)
    return latest, hgr_rows(raw[2048:10240])


def finish(checkpoint, latest, picture):
    with a2test.Session(checkpoint, timeout=900) as s:
        s.step(L.until('idle', 30000))
        for key in ('RESTORE', 'LOOK AZ', '65', 'IGNORE', 'IGNORE', 'IGNORE', 'RUN 2 H'):
            s.step('key:' + key)
            s.step('press:\r')
            s.step('wait:1')
            target = {'LOOK AZ': 'input_number_idle', 'RUN 2 H': 'ending_key'}.get(key, 'idle')
            s.step(L.until(target, 70000))
            if key == 'RESTORE':
                assert LOADED in screen(s), screen(s)
                assert b''.join(s.step(f'peek:{addr:04X}:{count}').data
                                for addr, _, count in AREAS) == latest
                assert hgr_rows(s.step('peek:2000:8192').data) == picture
                assert number(s, 'animal_kind') == 6 and number(s, 'nature_frequency') == 1
                assert round(value(s, 's_elap') * 60) == 600
                print('  Same state, image and bear after cold restore at minute 600.', flush=True)
        assert number(s, 'won') and 'RANGER OUTPOST REACHED' in screen(s), screen(s)
        assert number(s, 'journey_steps', 2) == 130
        assert round(value(s, 's_elap') * 60) == 703
        s.step('wait:2')
        s.step(f'shot:{HERE}/build/preview-victory.png')
        print(screen(s))
        s.step('press:\r')
        check_dos(s)
        print('  Victory, visible DOS prompt and BASIC OK')


def main():
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(ARCHIVE) as archive:
        disk = Path(tmp) / 'stock.dsk'
        disk.write_bytes(archive.read('WILDERNESS.dsk'))
        verify(disk.read_bytes())
        checkpoint = disk.with_name('saved.dsk')
        finish(checkpoint, *first_leg(disk, checkpoint))


if __name__ == '__main__':
    main()
