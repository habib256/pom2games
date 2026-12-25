#!/usr/bin/env python3
"""A long real WALK makes bounded DOS reads, reports progress and terminates."""
import tempfile
import re
from common import HERE, L, a2test, disk_with, fp, state, text_screen
from test_map_swap import check_map, check_spans


def main():
    m = bytearray((HERE / 'build/map.bin').read_bytes())
    m[2:8] = bytes((0, 10, 0, 40, 140, 0))
    m[8:12] = bytes((100, 70, 0, 90))
    m[13:17] = bytes((90, 90, 20, 0))
    m[23] = 100  # Climate outside all encounter ranges; still execute fauna.
    m[64:] = bytes([10]) * 9408
    with tempfile.TemporaryDirectory() as tmp:
        disk = disk_with(tmp, m)
        with a2test.Session(disk) as s:
            s.step(L.until('idle', 20000))
            check_spans(s)
            for step in ('key:WALK', 'press:\r', L.until('number_idle', 6000)):
                s.step(step)
            previous = int.from_bytes(s.step(L.peek('overlay_reads', 2)).data, 'little')
            s.step('key:4\r')
            s.step('wait:1')
            # Native half-cell pace: the health/weather update after step 24
            # slows this flat-ground fixture from 9 to 10 minutes per step.
            # Four minutes remain after step 26, below floor(10/2).
            step_minutes = (9,) * 24 + (10,) * 2
            elapsed = 0
            map_reads = 0
            for step, duration in enumerate(step_minutes, 1):
                elapsed += duration
                cell_x = 10 + step // 2
                s.step(L.until('walk_progress', 6000))
                reads = int.from_bytes(s.step(L.peek('overlay_reads', 2)).data, 'little')
                # The first step loads SIM and TRAVEL. SITES is read only
                # once, at the end of that step. Even though the map keeps
                # scrolling, only a health check or discovery evicts TRAVEL.
                medical_read = int(bool(s.step(L.peek('health_due')).data[0]))
                assert medical_read == int(step in (2, 13, 24))
                expected = 2 * int(step == 1) + int(step == 2) + 2 * medical_read
                if step == 26:
                    # Two wild food draws share one TREE read. Neither
                    # stops generated-map travel or changes the cabin.
                    assert s.step(L.peek('resource_seen')).data == b'\x05'
                    assert s.step(L.peek('overlay_current')).data == b'\x14'
                    expected += 1
                assert reads - previous == expected, (step, previous, reads, expected)
                previous = reads
                assert s.step(L.peek('stepmin')).data == bytes((duration,))
                assert state(s.step(L.peek('px', 6)).data) == (10 * 256 + step * 128, 40 * 256, 140)
                assert int.from_bytes(s.step(L.peek('journey_halfcells', 2)).data, 'little') == step
                assert abs(fp(s.step(L.peek('s_elap', 5)).data) * 60 - elapsed) < 1e-5
                before_page = s.step('peek:0400:1024').data
                before_text = text_screen(before_page)
                before_sim = s.step('peek:2000:8192').data
                vector = s.step('peek:0036:2').data
                profile = s.step(f'pcprof:{L["walk_map_done"]:04X}:6000')
                pcs = {int(a,16): int(c) for a,c in re.findall(r'^pc ([0-9A-F]{4}) (\d+)$', profile.out, re.M)}
                writes = sum(pcs.get(L[label],0)//6 for label in ('topo_store','topo_clear_store'))
                after_page = s.step('peek:0400:1024').data
                check_map(s)
                changes = sum(before_page[o+c] != after_page[o+c]
                              for row in range(20)
                              for o in [a2test.text_offset(row)]
                              for c in range(40))
                assert writes == changes, (step, writes, changes, 'unchanged MAP characters were rewritten')
                assert s.step('peek:0036:2').data == vector, 'MAP must restore the output vector'
                reads = int.from_bytes(s.step(L.peek('overlay_reads', 2)).data, 'little')
                drew_map = step == 1 or step % 2 == 0
                assert reads - previous == int(step == 1), (step, previous, reads)
                map_reads += reads - previous
                if not drew_map:
                    assert not changes and after_page == before_page
                previous = reads
                screen = text_screen(s.step('peek:0400:1024').data)
                assert screen[1].startswith(f'CELL {cell_x},40'), screen
                rows = screen[4:18]
                origin_x = max(0, cell_x - 16)
                assert rows[6][cell_x - origin_x] == 'P', rows
                assert screen[20:] == before_text[20:], ('MAP overwrote the progress area', before_text[20:], screen[20:])
                assert s.step('peek:2000:8192').data == before_sim, 'MAP touched simulation/HGR RAM'
                s.step(L.until('at_goal', 6000))
                screen = text_screen(s.step('peek:0400:1024').data)
                assert f'TRAVELLING: {elapsed} MIN.' in '\n'.join(screen), screen
                assert s.step(L.peek('shown')).data == b'\0'
                s.step('wait:1')
            s.step(L.until('idle', 6000))
            check_spans(s)
            assert map_reads == 1
            assert int.from_bytes(s.step(L.peek('minutes', 2)).data, 'little') == 4
            screen = text_screen(s.step('peek:0400:1024').data)
            assert 'TRAVEL: 236 MINUTES.' in '\n'.join(screen), screen
            # The game stays at the command prompt without more disk work.
            before = s.step(L.peek('overlay_reads', 2)).data
            s.step('wait:600')
            assert s.step(L.peek('overlay_reads', 2)).data == before
    print('WALK 4: 26 half-steps, 14 map updates, one map load, exact changed characters and intact simulation OK')


if __name__ == '__main__':
    main()
