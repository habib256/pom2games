#!/usr/bin/env python3
"""TOPO displays its disk's global terrain; MAP keeps the live local map."""
import tempfile
from common import HERE, L, DISK, a2test, disk_with, hgr_rows, text_screen
from graphical_topo import render
import mkmap

IDLE = L.until('idle', 20000)


def check_markers(data):
    """Read the actual HGR bits, independent of the renderer's label placement."""
    page = hgr_rows(render(data), stop=160)
    assert not any(b & 0x80 for b in page)
    rows = [sum(b << (7*i) for i, b in enumerate(page[pos:pos+40]))
            for pos in range(0, len(page), 40)]
    # Each row of ink is eight pixels wide, enclosed in two pixels of black.
    markers = [(data[3] + data[2]/256, data[5] + data[4]/256, 'fc0303030303fc'),
               (data[8], data[9], '3fc3c33f33c3c3')]
    if data[16]:
        markers.append((data[17], data[18], 'c3c3c3ffc3c3c3'))
    for x, y, glyph in markers:
        sx, sy = round(28 + 2*x), round(155 - y*150/83)
        assert (rows[sy] >> sx) & 3 == 3, ('site missing', x, y)
        expected = [0, 0, *[b << 2 for b in bytes.fromhex(glyph)], 0, 0]
        assert any(all((rows[top+i] >> left) & 0xfff == b for i, b in enumerate(expected))
                   for top in range(max(4, sy-13), min(147, sy+4))
                   for left in range(max(28, sx-14), min(241, sx+5))), (glyph, x, y)


def all_levels(data):
    for level in range(1, 11):
        world = mkmap.Map(1985, level)
        grid = mkmap.map_bin(world.h, world.water, world.start, world.goal,
                             0, level, woods=world.forest)
        check_markers(grid)
    # The outpost can be close to the frame. Include the extreme corners.
    for x in (0, 111):
        for y in (0, 83):
            corner = bytearray(data)
            corner[8:10] = bytes([x, y])
            check_markers(corner)
    print('  Site dots and contrasting C/H/R labels on ten levels and all four corners OK')


def screens(disk, mapdata):
    with a2test.Session(disk) as s:
        s.step(IDLE)
        state = [s.step(L.peek(name, count)).data for name,count in
                 (('px',6),('s_hour',5),('s_health',5),('it_place',76))]
        view = s.step('peek:2000:8192').data
        for command, exit_key in (('TOPO','\\e'),('T','\\r'),('TOPO',' ')):
            s.step(f'key:{command}')
            s.step('press:\\r')
            s.step(L.until('graphical_topo_key',20000))
            assert s.step('peek:2000:8192').data == render(mapdata)
            legend = text_screen(s.step('peek:0400:1024').data)[20:]
            assert [row.strip() for row in legend] == [
                'TOPO NORTH UP 400 FT CONTOURS', 'C CRASH H CABIN R RANGERS',
                'MAP SHOWS YOUR POSITION (P)', 'ESC/RETURN/SPACE: VIEW'], legend
            s.step(f'press:{exit_key}')
            s.step(IDLE)
            assert hgr_rows(s.step('peek:2000:8192').data) == hgr_rows(view)
            assert state == [s.step(L.peek(name,count)).data for name,count in
                             (('px',6),('s_hour',5),('s_health',5),('it_place',76))]
        s.step('key:MAP')
        s.step('press:\\r')
        s.step(L.until('topo_key',20000))
        assert text_screen(s.step('peek:0400:1024').data)[0].startswith('MAP P YOU')
        assert hgr_rows(s.step('peek:2000:8192').data) == hgr_rows(view)
        s.step('press:\\e')
        s.step(IDLE)
    print('  TOPO/T: global HGR, repeated open/close, three exit keys; MAP: local text; state/view preserved: OK')


if __name__ == '__main__':
    data = (HERE/'build/map.bin').read_bytes()
    all_levels(data)
    screens(DISK, data)
    alternate = bytearray(data)
    alternate[64:64+9408] = bytes((x//4 + y//6) | (128 if 45 <= x <= 48 else 0)
                                      for y in range(84) for x in range(112))
    assert render(alternate) != render(data)
    with tempfile.TemporaryDirectory() as tmp:
        screens(disk_with(tmp,alternate), alternate)
    print('Graphical TOPO and local MAP: OK')
