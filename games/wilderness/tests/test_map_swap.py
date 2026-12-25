#!/usr/bin/env python3
"""Reusing the landscape code for a scrolling text map must be transparent."""
import tempfile
from common import DISK, HERE, L, a2test, disk_with, fp, hgr_rows, state, text_screen
from test_input import IDLE, flat, snapshot
from test_thermal import call


def expected_spans():
    code = bytearray()
    for row in range(16, 160):
        addr = 0x2000 + a2test.hgr_offset(row)
        code.extend((0xB9, addr & 255, addr >> 8, 0x05, L['fs'],
                     0x99, addr & 255, addr >> 8))
    return bytes(code)


def check_spans(s):
    expected = expected_spans()
    assert s.step(L.peek('span_rows', len(expected))).data == expected


def check_map(s):
    assert L['span_rows'] == L['__MAPCODE_RUN__']
    start = L['__MAPCODE_LOAD__'] - 0x5800
    code = (HERE / 'build/wildsit.bin').read_bytes()[start:start+96]
    assert len(code) == 96
    assert s.step(L.peek('span_rows', len(code))).data == code


def early_cancel():
    with a2test.Session(DISK) as s:
        s.step(IDLE)
        check_spans(s)
        before = snapshot(s)
        view = hgr_rows(s.step('peek:2000:8192').data)
        for step in ('key:MAP', 'press:\r', L.until('keyboard_wait', 20000)):
            s.step(step)
        check_map(s)
        for step in ('press:\\e', 'wait:1', IDLE):
            s.step(step)
        check_spans(s)
        assert snapshot(s) == before
        assert hgr_rows(s.step('peek:2000:8192').data) == view
        reads = s.step(L.peek('overlay_reads', 2)).data
        s.step('key:WALK 1 H')
        s.step('press:\r')
        s.step(L.until('walk_prepare', 60))
        lines = text_screen(s.step('peek:0400:1024').data)
        assert 'PREPARING... ESC TO STOP.' in '\n'.join(lines[20:]), lines
        assert s.step(L.peek('overlay_reads', 2)).data == reads
        for step in ('press:\\e', 'wait:1', IDLE):
            s.step(step)
        assert snapshot(s) == before
        check_spans(s)
        assert hgr_rows(s.step('peek:2000:8192').data) == view
        lines = text_screen(s.step('peek:0400:1024').data)
        assert 'PREPARING' not in '\n'.join(lines[20:]), lines
        assert s.step(L.peek('travel_reason')).data == b'\x06'


def durations():
    done = f'until:{L["idle"]+3:04X}:30'
    steps = [IDLE, L.peek('overlay_reads', 2)] + call(['prepare_minutes'])
    cases = [(1, n, 60 * n) for n in range(256)]
    cases += [(2, n, n) for n in (0, 1, 59, 60, 255, 256, 1500, 65535)]
    for unit, value, _ in cases:
        steps += [L.poke('input_unit', unit), *L.poke('msgnum', value.to_bytes(2, 'little')),
                  done, L.peek('minutes', 2), L.peek('msgnum', 2), IDLE]
    steps.append(L.peek('overlay_reads', 2))
    result = a2test.run(DISK, steps, timeout=300)
    data = result.data
    values = [int.from_bytes(data[i:i+2], 'little') for i in range(0, len(data), 2)]
    assert values[0] == values[-1]
    assert len(values) == 2 + 2 * len(cases)
    for i, (unit, value, expected) in enumerate(cases):
        assert values[1+2*i:3+2*i] == [expected, value], (unit, value, expected)


def no_overshoot():
    # SITES has already been evicted long before the rangers. Reaching
    # the first eligible cell must stop a long order, including after a
    # change of module caused by a health check.
    terrain = flat()
    terrain[8:10] = bytes((16, 40))
    with tempfile.TemporaryDirectory() as tmp:
        disk = disk_with(tmp, terrain)
        steps = [IDLE, 'key:WALK 4 H', 'press:\r', L.until('ending_key', 30000),
                 L.peek('won'), L.peek('px', 6), L.peek('s_elap', 5),
                 L.peek('journey_halfcells', 2), L.peek('span_rows', 144*8)]
        result = a2test.run(disk, steps, timeout=600)
        assert result.mem(L['won'], 1) == b'\x01'
        assert state(result.mem(L['px'], 6))[:2] == (15*256, 40*256)
        assert abs(fp(result.mem(L['s_elap'], 5))*60 - 90) < 1e-5
        assert result.mem(L['journey_halfcells'], 2) == b'\x0a\x00'
        assert result.mem(L['span_rows'], 144*8) == expected_spans()


if __name__ == '__main__':
    early_cancel()
    durations()
    no_overshoot()
    print('MAP, ESC, early victory, 144 restored HGR spans and 264 resident durations OK')
