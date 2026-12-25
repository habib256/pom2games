#!/usr/bin/env python3
"""Verify Sierra storm onsets independently of the wind and wetness model."""
import argparse
from itertools import product

from common import DISK, HERE, L, a2test
from gendata import fp as encode
from test_thermal import call, poke
from test_weather_cycle import probe_disk


# t=0 clear, 226 cloudy, 250 rain, 255 snow. The front starts at 231.
CASES = list(product((0, 226, 250, 255), range(4), (0, 1), (0, 1)))


def original():
    module = (HERE / 'build/re_env/ch/t0As0C.bin').read_bytes()
    rng = (HERE / 'build/re/smalldos_lo.bin').read_bytes()[0x21:0x9D]
    disk = probe_disk(HERE / 'build/re_front_event', module,
                      bytes.fromhex('20 B6 58 20 1D 5A 4C 00 08'), [('RNG', rng, 0x0321)])
    steps = ['until:0800:20000', 'poke:00D4:00', 'poke:60A1:00']
    for addr, data in ((0x4C9D, encode(231)), (0x4CA2, encode(-150)),
                       (0x4BFE, bytes((125, 0, 100, 0))), (0x4B7F, bytes(2)),
                       (0x4C43, encode(3.5)), (0x03B9, (1).to_bytes(4, 'little'))):
        steps += a2test.pokes(addr, data)
    for t, sky, shelter, night in CASES:
        steps += a2test.pokes(0xF6, encode(t))
        ice = -40 if t == 255 else 40
        steps += a2test.pokes(0x4C0C, ice.to_bytes(2, 'little', signed=True))
        steps += [f'poke:4B49:{255 if night else 1:02X}', f'poke:4B4C:{sky:02X}',
                  f'poke:4B07:{sky+1:02X}', f'poke:0D5E:{shelter:02X}',
                  f'poke:4B9B:{22 if t == 255 else 42:02X}', 'poke:0D9C:00',
                  'until:0806:1000', 'peek:4B4C:1', 'peek:0D9C:1', 'until:0800:1000']
    data = a2test.run(disk, steps, emulator=a2test.A2SHOT, timeout=900).data
    assert len(data) == 2*len(CASES)
    return list(zip(data[::2], data[1::2]))


def port():
    idle = L.until('idle', 30000)
    steps = [idle] + call(['env_hour']) + [f'until:{L["idle"]+3:04X}:6000', idle]
    steps += call(['weather_front', 'weather_conditions'])
    steps += poke('weather_start', 231) + poke('weather_previous', -150)
    cases = [(t, sky, shelter, night, 1, 0, 0) for t, sky, shelter, night in CASES]
    # Travel, generated journeys, short actions and an existing encounter.
    cases += [(250, 1, 0, 0, native, act, alert) for native, act, alert in
              ((1, 1, 0), (0, 0, 0), (0, 1, 0), (1, 2, 0), (1, 1, 1))]
    for t, sky, shelter, night, native, act, alert in cases:
        steps += poke('weather_clock', t)
        steps += [L.poke('weather_sky', sky), L.poke('shelter_inside', shelter),
                  L.poke('night', night), L.poke('airtemp', 22 if t == 255 else 42),
                  f'poke:7025:{native:02X}', L.poke('act', act), L.poke('fauna_alert', alert),
                  f'until:{L["idle"]+6:04X}:6000', L.peek('weather_sky'),
                  L.peek('fauna_alert'), idle]
    data = a2test.run(DISK, steps, emulator=a2test.A2SHOT, timeout=900).data
    assert len(data) == 2*len(cases)
    assert data[-10:] == bytes((2, 12, 2, 0, 2, 0, 2, 0, 2, 1)), data[-10:]
    assert set(data[1::2][:-5]) == {0, 12}
    return [(sky, int(event == 12)) for sky, event in zip(data[:-10:2], data[1:-10:2])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original', action='store_true')
    args = parser.parse_args()
    values = port()
    expected = [((0, 226, 250, 255).index(t), int(t >= 250 and sky < 2))
                for t, sky, _, _ in CASES]
    assert values == expected, [(c, a, b) for c, a, b in zip(CASES, values, expected) if a != b]
    if args.original:
        native = original()
        assert native == values, [(c, a, b) for c, a, b in zip(CASES, native, values) if a != b]
    print('  64 sky transitions, 16 storm alerts, 5 priority and mode checks OK' +
          (' (64 transitions compared to original ROM)' if args.original else ''))


if __name__ == '__main__':
    main()
