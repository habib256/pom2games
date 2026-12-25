#!/usr/bin/env python3
"""In-game fracture actions on generated maps. Hands-on gear and elapsed time."""
import tempfile
from pathlib import Path
from common import DISK, L
from test_save import LOADED, field, minutes, run, same, saved_after_hint


def fractures():
    steps = []
    for index in (1, 2):
        steps.append(L.poke('injury_active', 1, index))
    return steps


def limbs(frame):
    assert field(frame, 'medical_actions', index=2) == b'\0'
    return field(frame, 'injury_treated', 2, 1)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        disk = Path(tmp) / 'treatment.dsk'
        before, leg, repeat, saved, arm, done = run(DISK, [
            '', 'TREAT LEG', 'TREAT LEG', 'SAVE', 'TREAT ARM', 'USE SPLINT'
        ], disk, setup=fractures())
        assert limbs(before) == bytes(2)
        assert minutes(leg) == 30 and limbs(leg) == bytes((0, 1)) and 'LEG SPLINTED' in leg[0], leg[0]
        same(leg, repeat, 'NO UNTREATED FRACTURE')
        saved_after_hint(leg, saved)
        assert minutes(arm) == 60 and limbs(arm) == bytes((1, 1)) and 'ARM SPLINTED' in arm[0], arm[0]
        same(arm, done, 'NO UNTREATED FRACTURE')
        restored, after = run(disk, ['RESTORE', 'USE SPLINT'])
        same(saved, restored, LOADED)
        same(arm, after, 'ARM SPLINTED')
    print('  Independent arm and leg treatment, time, repeat refusal and cold resume OK', flush=True)
    for absent in ((60,), (58, 59)):
        steps = fractures() + [L.poke('it_place', 5, i) for i in absent]
        before, failed = run(DISK, ['', 'MAKE SPLINT'], setup=steps)
        same(before, failed, 'NEED ROPE AND A KNIFE OR AXE')
    # Axe instead of knife. The first automatic splint treats the leg only.
    before, made = run(DISK, ['', 'MAKE SPLINT'], setup=fractures() + [L.poke('it_place', 5, 59)])
    assert limbs(made) == bytes((0, 1)) and minutes(made) == 30
    start, healthy, invalid = run(DISK, ['', 'USE SPLINT', 'MAKE AXE'])
    same(start, healthy, 'NO UNTREATED FRACTURE')
    same(start, invalid, 'NOT IN THIS VERSION')
    print('  Gear checks, axe fallback, automatic priority and invalid requests OK')


if __name__ == '__main__':
    main()
