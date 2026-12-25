#!/usr/bin/env python3
"""Pitch, sleep, pack, and resume under canvas on the generated disk."""
from pathlib import Path
import tempfile
from common import DISK, L, a2test, fp, text_screen
from test_save import LOADED, SAVED, field, minutes, run, same


def travel(work):
    disk = work / 'inside.dsk'
    commands = ['NATURE 0', 'WALK 9 MIN', 'NATURE 100', 'USE TENT', 'VIEW', 'DROP TENT',
                'WALK 1 H', 'REST 2 H', 'SAVE', 'EXIT SHELTER', 'DROP TENT', 'USE TENT']
    _, _, outside, tent, view, drop, walk, rested, saved, packed, ground, missing = run(DISK, commands, disk)
    assert 'TENT UP. 10 MINUTES' in tent[0], tent[0]
    assert field(tent, 'shelter_inside') == b'\x02'
    assert minutes(tent) == minutes(outside)+10
    assert field(outside, 'px', 4) == field(tent, 'px', 4)
    assert field(tent, 'it_place', index=9) == field(outside, 'it_place', index=9)
    same(tent, view, 'INSIDE YOUR TENT')
    same(tent, drop, 'EXIT TENT BEFORE MOVING IT')
    same(tent, walk, 'EXIT SHELTER BEFORE TRAVELLING')
    assert minutes(rested) == minutes(tent)+120 and field(rested, 'animal_kind') == bytes(1)
    assert field(rested, 'nature_frequency') == bytes([100])
    same(rested, saved, SAVED)
    assert field(packed, 'shelter_inside') == bytes(1) and minutes(packed) == minutes(rested)
    assert field(ground, 'it_place', index=9) == bytes(1)
    same(ground, missing, 'CARRY THE TENT FIRST')
    restored, exit_tent, again = run(disk, ['RESTORE', 'EXIT TENT', 'ENTER TENT'])
    same(rested, restored, LOADED)
    same(packed, exit_tent)
    assert field(again, 'shelter_inside') == b'\x02' and minutes(again) == minutes(packed)+10
    print('  Pitch, held tent, protected rest, cold resume, two exits and re-entry OK', flush=True)


def guards():
    steps = [L.until('idle', 30000)]
    for name in ('tree_in', 'animal_kind'):
        steps += [L.poke(name, 6 if name == 'animal_kind' else 1),
                  'key:USE TENT', 'press:\r', 'wait:1', L.until('idle', 30000),
                  L.peek('shelter_inside'), L.peek('s_elap', 5), L.peek(name),
                  'peek:0400:1024', L.poke(name, 0)]
    r = a2test.run(DISK, steps, timeout=600)
    for i, (name, value, message) in enumerate((('tree_in', 1, 'DRY GROUND'),
                                                ('animal_kind', 6, 'ANIMAL FIRST'))):
        assert r.mem(L['shelter_inside'], 1, i) == b'\0'
        assert fp(r.mem(L['s_elap'], 5, i)) == 0
        assert r.mem(L[name], 1) == bytes([value])
        page = '\n'.join(text_screen(r.mem(0x400, 1024, i)))
        assert message in page, page
    print('  Cannot pitch in a tree or erase an encounter OK')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        travel(Path(tmp))
    guards()
