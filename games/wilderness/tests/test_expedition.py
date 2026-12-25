#!/usr/bin/env python3
"""Two-day playthrough of the packaged disk with five cold restarts.

All commands go through the keyboard. In particular there are no writes to
RAM, no NATURE override and no position, stock or weather adjustments.
"""
from pathlib import Path
import tempfile
import zipfile

from common import L, a2test, hgr_rows, text_screen
from preview import ARCHIVE, verify
from test_save import AREAS, LOADED, SAVED, SIZE, field, minutes, same


# Each tuple ends with a milestone and the command that actually reached it.
LEGS = (
    (521, ('USE COMPASS', 'LOOK AZ', '68', 'WALK 3 H', 'DRINK WATER 8 OZ',
           'FILL CANTEEN', 'BOIL WATER', 'SWIM 3 H', 'DRINK WATER 10 OZ',
           'EAT CHEESE 8 OZ', 'WALK 340 MIN', 'STATUS', 'ESC')),
    (1588, ('ENTER SHELTER', 'DRINK WATER 12 OZ', 'EAT CHEESE 8 OZ', 'REST 14 H',
            'STATUS', 'ESC', 'DRINK WATER 14 OZ', 'EAT EGGS 16 OZ',
            'EXIT SHELTER', 'RUN 3 H', 'STATUS', 'ESC')),
    (1815, ('RUN 1 H', 'DRINK WATER 12 OZ', 'FILL CANTEEN', 'BOIL WATER',
            'EAT CHEESE 8 OZ', 'USE TENT', 'REST 2 H', 'STATUS', 'ESC')),
    (1961, ('EXIT TENT', 'SWIM 3 H', 'DRINK WATER 12 OZ', 'RUN 1 H', 'STATUS', 'ESC')),
    (1997, ('LOOK AZ', '65', 'RUN 2 H', 'STATUS', 'ESC')),
    (2009, ('RUN 1 H',)),
)

MESSAGES = {
    'RESTORE': LOADED, 'SAVE': SAVED, 'ENTER SHELTER': 'INSIDE THE CABIN',
    'FILL CANTEEN': 'UNTREATED. BOIL WATER', 'BOIL WATER': 'WATER BOILED.',
    'SWIM 3 H': 'YOU HAVE REACHED LAND.', 'REST 14 H': 'YOU RESTED 14 HOURS.',
    'USE TENT': 'TENT UP.', 'REST 2 H': 'YOU RESTED 2 HOURS.',
    'WALK 340 MIN': 'BEAR. SCARE OR IGNORE.', 'RUN 2 H': 'BEAR. SCARE OR IGNORE.',
}


def leg(disk, actions, previous, destination):
    keys = (('RESTORE',) if previous else ()) + actions + (('SAVE',) if destination else ())
    steps = [L.until('idle', 30000)]
    for key in keys:
        target = {'LOOK AZ': 'input_number_idle', 'STATUS': 'status_key'}.get(key, 'idle')
        if not destination and key == keys[-1]:
            target = 'ending_key'
        steps += ['press:\\e'] if key == 'ESC' else ['key:' + key, 'press:\\r']
        steps += ['wait:1', L.until(target, 95000), 'peek:0400:1024', 'peek:7010:3']
        if key in ('SAVE', 'RESTORE') or target == 'ending_key':
            steps.append('peek:2000:8192')
            steps.extend(f'peek:{addr:04X}:{count}' for addr, _, count in AREAS)
    if destination:
        steps.append('dsk:' + str(destination))
    data = a2test.run(disk, steps, timeout=1800).data
    for index, key in enumerate(keys):
        page = '\n'.join(text_screen(data[:1024]))
        assert data[1024:1027] == bytes((1, 56, 30)), 'cabin moved'
        data = data[1027:]
        assert MESSAGES.get(key, '') in page, (key, page)
        if key == 'STATUS' and keys[index-1] == 'REST 14 H':
            assert 'DATE MAY7' in page and 'TIME 5:57A' in page, page
        if key in ('SAVE', 'RESTORE') or index == len(keys)-1:
            frame = page, hgr_rows(data[:8192]), data[8192:8192+SIZE]
            data = data[8192+SIZE:]
            assert field(frame, 'nature_frequency') == b'\x01'
            if key == 'RESTORE':
                same(previous, frame, LOADED)
    assert not data
    return frame


def main():
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(ARCHIVE) as archive:
        disk = Path(tmp) / 'stock.dsk'
        image = archive.read('WILDERNESS.dsk')
        verify(image)
        disk.write_bytes(image)
        previous = None
        for i, (expected, actions) in enumerate(LEGS, 1):
            output = disk.with_name(f'stage{i}.dsk') if i < len(LEGS) else None
            previous = leg(disk, actions, previous, output)
            assert minutes(previous) == expected, (i, minutes(previous))
            assert field(previous, 'water_untreated') == b'\0'
            assert field(previous, 'shelter_inside') == bytes([2 if i == 3 else 0])
            assert field(previous, 'animal_kind') == bytes([6 if i in (1, 5) else 0])
            print(f'  Leg {i} at minute {expected} OK', flush=True)
            disk = output
        result = previous[0]
        for line in ('RANGER OUTPOST REACHED', 'TRAVEL STEPS: 130', 'FINAL HEALTH: 82%',
                     'WATER LEFT: 52 OZ', 'FOOD LEFT: 152 OZ', 'WILDLIFE ENCOUNTERS: 2'):
            assert line in result, result
        print('  Two rivers, treated water, cabin, tent, bears, five cold resumes and victory OK')


if __name__ == '__main__':
    main()
