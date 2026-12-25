#!/usr/bin/env python3
"""Treat only carried water, consuming supplies once. Exercise actual commands."""
import tempfile
from common import L, a2test, disk_with, fp, text_screen
from test_input import flat

FIELDS = [('s_elap', 5, 0), ('water_untreated', 3, 0), ('water_rng', 1, 0),
          ('it_pack_lo', 1, 22), ('it_gnd_lo', 1, 22), ('it_pack_lo', 1, 38),
          ('it_pack_lo', 1, 40), ('it_oz_lo', 1, 40), ('load_used', 2, 0),
          ('injury_active', 1, 11)]
SNAP = [L.peek(name, count, offset) for name, count, offset in FIELDS] + ['peek:0400:1024']


def scenario(disk, commands):
    steps = [L.until('idle', 30000), L.poke('water_rng', 4)]
    for cmd in commands:
        if isinstance(cmd, str):
            steps.extend(['key:' + cmd, 'press:\r', 'wait:1', L.until('idle', 40000)])
        else:
            steps.append(L.poke(*cmd))
        steps.extend(SNAP)
    data = a2test.run(disk, steps, timeout=1000).data
    stride = 1024 + sum(n for _, n, _ in FIELDS)
    assert len(data) == stride * len(commands)
    frames = []
    for pos in range(0, len(data), stride):
        state = data[pos:pos+stride-1024]
        message = '\n'.join(text_screen(data[pos+stride-1024:pos+stride])[20:])
        frames.append((state, message))
    return frames


def refused(before, after, reason):
    assert before[0] == after[0], (before, after)
    assert reason in after[1], after[1]


def main():
    m = flat()
    m[64+40*112+11] |= 128
    with tempfile.TemporaryDirectory() as tmp:
        disk = disk_with(tmp, m)
        frames = scenario(disk, [
            'NATURE 0', 'BOIL WATER', 'DRINK WATER 16 OZ', 'FILL CANTEEN',
            'BOIL WATER', 'BOIL WATER', 'DRINK WATER 4 OZ', 'FILL CANTEEN',
            'DROP WATER', 'BOIL WATER'])
        refused(frames[0], frames[1], 'ALREADY CLEAN')
        raw, clean = frames[3], frames[4]
        assert 'UNTREATED. BOIL WATER' in raw[1] and 'WATER BOILED' in clean[1], (raw, clean)
        a, b = raw[0], clean[0]
        assert abs(fp(b[:5]) - fp(a[:5]) - 1/6) < 1e-6
        assert (a[5], b[5]) == (1, 0)
        assert a[9:11] == b[9:11] and b[9] == 64
        assert a[11:14] == bytes((24, 8, 8)) and b[11:14] == bytes((23, 7, 7))
        assert int.from_bytes(b[14:16], 'little') == int.from_bytes(a[14:16], 'little') - 1
        refused(clean, frames[5], 'ALREADY CLEAN')
        drunk = frames[6][0]
        assert drunk[8] == 4 and drunk[9] == 60 and drunk[-1] == 0
        assert frames[7][0][5] == 1 and frames[8][0][6] == 1
        refused(frames[8], frames[9], 'CARRY WATER')
        print('  Refill, boil, clock, load, drink, recontamination and ground pile OK')
        frames = scenario(disk, [
            'NATURE 0', 'DRINK WATER 16 OZ', 'FILL CANTEEN', 'BOIL FOOD',
            ('it_pack_lo', 0, 40), 'BOIL WATER', ('it_pack_lo', 8, 40),
            ('it_place', 5, 73), 'BOIL WATER', ('it_place', 1, 73),
            ('it_pack_lo', 0, 38), 'BOIL WATER', ('tree_in', 1), 'BOIL WATER'])
        refused(frames[2], frames[3], 'TRY BOIL WATER')
        for index in (5, 8, 11):
            refused(frames[index-1], frames[index], 'NEED UTENSILS')
        refused(frames[12], frames[13], 'DRY LAND')
        print('  Bad noun, empty fuel, hung utensils, no matches and climbing refused atomically OK')


if __name__ == '__main__':
    main()
