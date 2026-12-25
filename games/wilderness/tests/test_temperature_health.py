#!/usr/bin/env python3
"""Untreated heat and cold losses in the game and T0B/S0D."""
import argparse

from common import DISK, HERE, L, a2test, fp
from gendata import fp as encode
from test_thermal import call, poke
from test_weather_cycle import probe_disk


CASES = [85 + k/4 for k in range(109)] + [98.6, 98.253607, 97.2755, 97.727]


def original():
    module = (HERE / 'build/re_surv/m0BD.bin').read_bytes()
    # Use the same entry as test_medical. Silence messages in this isolated
    # ROM probe, with no modification to the condition or health arithmetic.
    disk = probe_disk(HERE / 'build/re_temperature_health', module,
                      bytes.fromhex('20 50 58 4C 00 08'), [('QUIET', b'\x60', 0x4D2A)])
    steps = ['until:0800:20000']
    for temp in CASES:
        steps += a2test.pokes(0x4C70, encode(temp))
        steps += a2test.pokes(0x48A8, bytes([100])*6)
        steps += ['until:0803:1000', 'peek:48AC:2', 'until:0800:1000']
    data = a2test.run(disk, steps, emulator=a2test.A2SHOT, timeout=900).data
    assert len(data) == 2*len(CASES)
    return list(zip(data[::2], data[1::2]))


def port():
    idle = L.until('idle', 30000)
    done = f'until:{L["idle"]+3:04X}:6000'
    steps = [idle] + call(['env_hour']) + [done, idle] + call(['thermal_condition'])
    for temp in CASES:
        steps += poke('s_body', temp) + [done, L.peek('s_therm_factor', 5), idle]
    data = a2test.run(DISK, steps, timeout=900).data
    assert len(data) == 5*len(CASES)
    return [fp(data[i:i+5]) for i in range(0, len(data), 5)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original', action='store_true')
    args = parser.parse_args()
    expected, native_expected = [], []
    for temp in CASES:
        losses = (int(2.7 * max(0, 98.6-temp)**2), int(1.2 * max(0, temp-98.6)**2))
        expected.append(tuple(max(0, 100-loss) for loss in losses))
        # T0B/S0D keeps the low byte. At extreme cold a loss >255 can
        # restore health. Keep saturation in the port even for those inputs.
        native_expected.append(tuple(max(0, 100-(loss & 255)) for loss in losses))
    wrapped = [t for t, a, b in zip(CASES, expected, native_expected) if a != b]
    assert wrapped == [87.25, 87.5, 87.75, 88, 88.25, 88.5, 88.75]
    if args.original:
        observed = original()
        assert observed == native_expected, [
            (t, a, b) for t, a, b in zip(CASES, native_expected, observed) if a != b]
    values = port()
    for temp, factors, value in zip(CASES, expected, values):
        assert abs(100*value - min(factors)) < 1e-5, (temp, factors, value)
    print(f'  {len(CASES)} body temperatures, whole-point penalties and saturation OK' +
          (' (106 matches and 7 confirmed original overflows)' if args.original else ''))


if __name__ == '__main__':
    main()
