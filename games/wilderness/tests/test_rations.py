#!/usr/bin/env python3
"""Check ration aging and both outcomes of a meal on a synthetic comparison disk."""
import tempfile

from common import L, a2test, disk_with, fp, text_screen
from test_geography import river
from test_thermal import call


def meals(disk):
    # Give food 33 an unusual two-byte lifetime. Follow actual EAT commands,
    # setting only the age, the next draw and the clock interval between trials.
    cases = ((256, 4096, False), (257, 4095, False),
             (257, 4096, True), (600, 4096, True))
    idle = L.until('idle', 60000)
    steps = [idle]
    for age, seed, _ in cases:
        steps += L.poke('native_food_age', age.to_bytes(2, 'little'))
        steps += L.poke('weather_seed', seed.to_bytes(4, 'little'))
        steps += [L.poke('health_period', 240), 'key:EAT BOLOGNA 1 OZ\r', 'wait:1', idle,
                  L.peek('it_pack_lo', 1, 33), L.peek('s_eaten', 5), L.peek('s_elap', 5),
                  L.peek('injury_active', 1, 10), L.peek('injury_since', 5, 50),
                  L.peek('s_last', 5, 5), 'peek:0400:1024']
    r = a2test.run(disk, steps, timeout=600)
    calories = 1000
    for i, (_, _, sick) in enumerate(cases):
        calories += 0 if sick else 80
        assert r.mem(L['it_pack_lo']+33, 1, i) == bytes([15-i])
        assert fp(r.mem(L['s_eaten'], 5, i)) == calories
        assert abs(fp(r.mem(L['s_elap'], 5, i))*60 - 2*(i+1)) < .0001
        assert bool(r.mem(L['injury_active']+10, 1, i)[0]) == sick
        onset = fp(r.mem(L['injury_since']+50, 5, i))
        assert abs(onset - (i/30+.034 if sick else 0)) < .00001
        assert abs(fp(r.mem(L['s_last']+5, 5, i)) - (min(i, 1)/30+.034)) < .00001
        assert ('SPOILED FOOD' in '\n'.join(text_screen(r.mem(0x400, 1024, i)))) == sick
    print('  EAT: fresh, expiry boundary, failed and repeated meal, stock and onset OK')


def aging(disk):
    # This isolated timing check enters the real health routine, including
    # the WATER and MEDICAL switches. Each interval starts at zero minutes.
    cases = ((29, 0), (30, 1), (30, 2), (89, 3), (90, 5), (270, 10))
    steps = [L.until('idle', 30000)] + call(['health'])
    for minutes, _ in cases:
        steps += L.poke('health_minutes', minutes.to_bytes(2, 'little'))
        steps += [f'until:{L["idle"]+3:04X}:30000', L.peek('native_food_age', 2),
                  L.until('idle')]
    r = a2test.run(disk, steps, timeout=600)
    for i, (minutes, age) in enumerate(cases):
        actual = int.from_bytes(r.mem(L['native_food_age'], 2, i), 'little')
        assert actual == age, (minutes, actual, age)
    print('  Rations age once per health interval, including periods over 255 minutes OK')


if __name__ == '__main__':
    times = bytearray(b'\xff'*30)
    times[20:22] = (257).to_bytes(2, 'little')
    with tempfile.TemporaryDirectory() as tmp:
        synthetic = disk_with(tmp, river()+times)
        meals(synthetic)
        aging(synthetic)
